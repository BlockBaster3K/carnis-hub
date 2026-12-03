#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РЕДИЗАЙН 3 хоррор-блоков под Carnis 4.11.0 (запрос Директора):
  pustule_cluster (скопление пустул), neural_moss (нервный мох), sinew_spikes (сухожильные шипы).

Цель: многократно лучше текущих (7/6/11 примитивов), бюджет ~40 кубов на блок,
соответствующие текстуры (непрерывные flesh-рампы + сухожилия/вены + рубцы заражения
вокруг каждого выступа + циан-эмиссив) и анимации.

Канон (см. 00-board/prompts/external_ai_artist_onboarding.md):
  * ЦИАН #00FFFF только на нервах/синапсах/почках; оранжевого нет.
  * Healthy base под наростом; у основания каждого выступа — рубец-мост 2–4 текселя (≥3 цвета).
  * Альфа {0,255}; тексель 1:1 (здесь 2 текселя/юнит для HD); 0 висящих кубов; 0 UV-overlap/overflow.
  * GeckoLib-конвенции; loop замкнут; плотные ключи; gecko=True при рендере.

Drop-in: identifier и jar-имена костей/анимаций сохранены где возможно.
  pustule_cluster: geometry.carnis.pustule_cluster, анимации idle/pulse/burst (контроллер "pustules", AGE/BURST).
  neural_moss:     geometry.carnis.nerve_moss, idle/pulse (контроллер сейчас пуст — Интегратор подключит).
  sinew_spikes:    geometry.carnis.sinew_spikes — NEW GeckoLib (был ванильный) — Интегратор конвертирует блок.
"""
from __future__ import annotations
import json, sys, math, random
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
import flesh_palette as F

CYAN = (0, 255, 255)
TEX_SCALE = 2          # текселей на модель-юнит (HD)
TS = 128               # атлас

# материалы → индекс рампы. nerve/sclera дают светлую основу под циан-эмиссив.
NAMES = ["flesh", "flesh2", "bone", "blood", "sclera", "brown", "sinew", "infection"]
MAT = {m: i for i, m in enumerate(NAMES)}
F.RAMPS["flesh2"] = [(0.00,(14,8,14)),(0.20,(40,18,30)),(0.40,(70,28,46)),(0.60,(104,44,64)),
                     (0.80,(150,80,92)),(1.00,(196,132,128))]
F.RAMPS["sinew"] = [(0.00,(40,26,18)),(0.30,(96,66,44)),(0.55,(150,116,78)),(0.78,(196,168,120)),(1.00,(228,208,168))]
# infection — радиальный рубец: центр сырая плоть → край здоровая кожа (мост skin→skin_mid→skin_flesh→flesh)
F.RAMPS["infection"] = [(0.00,(60,16,24)),(0.30,(110,30,42)),(0.55,(150,52,60)),(0.78,(186,96,96)),(1.00,(214,150,138))]


def C(cubes, bone, parent, o, s, mat, inf=0.03, pivot=None, jitter=0.0, rot=None):
    rng = random.Random(sum(ord(ch) for ch in bone) * 7 + len(cubes) * 13 + 5)
    oo = [round(x + (rng.uniform(-jitter, jitter) if jitter else 0), 3) for x in o]
    d = dict(bone=bone, parent=parent, pivot=pivot or [oo[0]+s[0]/2, oo[1]+s[1]/2, oo[2]+s[2]/2],
             origin=oo, size=[round(x, 3) for x in s], mat=mat, inf=round(inf + (len(cubes) % 5)*0.004, 4))
    if rot: d["rot"] = rot
    cubes.append(d)


def assemble(cubes, groups, ident, ts=TS):
    bones = [dict(name=n, parent=p, pivot=pv) for n, p, pv in groups]
    for c in cubes:
        bd = dict(name=c["bone"], parent=c["parent"], pivot=c["pivot"],
                  cubes=[dict(origin=c["origin"], size=c["size"], inflate=c["inf"],
                              uv={f: {"uv": [0, 0], "uv_size": [1, 1]} for f in gr.FACES})])
        if c.get("rot"): bd["rotation"] = c["rot"]
        bones.append(bd)
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {
        "identifier": ident, "texture_width": ts, "texture_height": ts,
        "visible_bounds_width": 3, "visible_bounds_height": 3, "visible_bounds_offset": [0, 0.5, 0]}, "bones": bones}]}


def allocate_uv(doc, scale=TEX_SCALE):
    rects = []
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            fs = gr.face_sizes(c["size"])
            for f in gr.FACES:
                w, h = fs[f]
                if w > 0 and h > 0:
                    rects.append(((b["name"], f), int(math.ceil(w*scale)), int(math.ceil(h*scale))))
    ts = doc["minecraft:geometry"][0]["description"]
    placed, used, overflow = gr.pack_uv(rects, ts["texture_width"], ts["texture_height"], pad=1)
    lookup = {}
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            for f in gr.FACES:
                if (b["name"], f) in placed:
                    u, v, w, h = placed[(b["name"], f)]
                    c["uv"][f] = {"uv": [u, v], "uv_size": [w, h]}
                    lookup[(b["name"], f)] = (u, v, w, h)
    return lookup, overflow, gr.uv_overlap(placed)


def paint(lookup, cubes, W, H):
    """Непрерывная покраска: рампы + сухожилия/вены/fbm; infection — радиальный рубец."""
    tone = np.full((H, W), np.nan); rid = np.zeros((H, W), int)
    matby = {c["bone"]: c["mat"] for c in cubes}
    rng = random.Random(1234)
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = matby.get(bn, "flesh"); salt = rng.randint(0, 9999)
        cx, cy = (w-1)/2, (h-1)/2; rad = max(cx, cy) or 1
        for yy in range(h):
            for xx in range(w):
                px, py = u+xx, v+yy
                if not (0 <= px < W and 0 <= py < H): continue
                vf = yy/max(h-1, 1)
                if mat == "infection":
                    # радиальный рубец: центр (сырая плоть, t≈0.15) → край (кожа, t≈0.95)
                    d = math.hypot(xx-cx, yy-cy)/rad
                    t = 0.15 + 0.80*min(1.0, d)
                    t += (F.fbm(px*0.5, py*0.5, salt)-0.5)*0.12
                    if F.vein(px, py, salt+50, scale=0.3) > 0.6: t -= 0.18   # вены от центра
                elif mat == "bone":
                    t = 0.45 + 0.45*(1-vf) + (F.fbm(px*0.6, py*0.6, salt)-0.5)*0.18
                    if F.fbm(px*1.4, py*1.4, salt+5) > 0.76: t -= 0.22       # трещины
                elif mat == "sinew":
                    t = 0.35 + 0.45*F.sinew(px, py, salt, freq=1.1) + (F.fbm(px*0.3, py*0.3, salt+9)-0.5)*0.15
                elif mat == "blood":
                    t = 0.3 + 0.35*F.sinew(px, py, salt) + (F.fbm(px*0.3, py*0.3, salt+9)-0.5)*0.2
                    if F.vein(px, py, salt+50) > 0.55: t -= 0.2
                elif mat == "sclera":
                    t = 0.55 + 0.3*F.fbm(px*0.35, py*0.35, salt) + (F.sinew(px, py, salt)-0.5)*0.1
                elif mat == "brown":
                    sw = F.sinew(px, py, salt, freq=0.7); mot = F.fbm(px*0.3, py*0.3, salt+9)
                    t = 0.3 + 0.34*sw + 0.14*(1-vf) + (mot-0.5)*0.16
                    if F.vein(px, py, salt+50, scale=0.22) > 0.6: t += 0.18   # нервная жила светлее
                else:  # flesh / flesh2
                    sw = F.sinew(px, py, salt); mot = F.fbm(px*0.3, py*0.3, salt+9); vn = F.vein(px, py, salt+50)
                    t = 0.28 + 0.34*sw + 0.16*(1-vf) + (mot-0.5)*0.16
                    if vn > 0.55: t -= 0.22*vn
                tone[py, px] = max(0, min(1, t)); rid[py, px] = MAT[mat]
    return F.flesh_tex(tone, rid, W, H, names=NAMES)


def emissive(lookup, ops, W, H):
    e = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ep = e.load()
    for op in ops:
        kind = op[0]
        if kind == "rect":
            _, bn, f, fx, fy, fw, fh = op
            if (bn, f) not in lookup: continue
            u, v, w, h = lookup[(bn, f)]; x0 = u+int(fx*w); y0 = v+int(fy*h)
            for yy in range(y0, y0+max(1, int(fh*h))):
                for xx in range(x0, x0+max(1, int(fw*w))):
                    if 0 <= xx < W and 0 <= yy < H: ep[xx, yy] = CYAN+(255,)
        elif kind == "line":
            _, bn, f, fx, fy0, fy1 = op
            if (bn, f) not in lookup: continue
            u, v, w, h = lookup[(bn, f)]; xx = u+int(fx*w)
            for yy in range(v+int(fy0*h), v+int(fy1*h)):
                if 0 <= xx < W and 0 <= yy < H: ep[xx, yy] = CYAN+(255,)
        elif kind == "full":
            _, bn, f = op
            if (bn, f) not in lookup: continue
            u, v, w, h = lookup[(bn, f)]
            for yy in range(v, v+h):
                for xx in range(u, u+w):
                    if 0 <= xx < W and 0 <= yy < H: ep[xx, yy] = CYAN+(255,)
    return e


def kf(tv): return {f"{t:.3f}": [round(x, 4) for x in v] for t, v in tv}
def kfsc(tv): return {f"{t:.3f}": [round(x, 4) for x in v] for t, v in tv}


def floating_check(cubes):
    boxes = [(c["bone"], c["origin"], [c["origin"][k]+c["size"][k] for k in range(3)]) for c in cubes]
    def ov(a, b): return all(min(a[2][k], b[2][k]) > max(a[1][k], b[1][k])+1e-6 for k in range(3))
    return [n for n, lo, hi in boxes if not any(ov((n, lo, hi), ob) for ob in boxes if ob[0] != n)]


# ─────────────────────────── PUSTULE CLUSTER ───────────────────────────
def build_pustule():
    cubes = []; groups = [("root", None, [0, 0, 0])]
    # здоровая основа-холм (несколько кубов, не плоская плита)
    C(cubes, "base_core", "root", [-7, 0, -7], [14, 1.6, 14], "flesh", 0.02)
    C(cubes, "base_mound", "root", [-5.5, 1.4, -5.5], [11, 1.4, 11], "flesh", 0.04)   # top=2.8
    C(cubes, "base_lobe_l", "root", [-7.5, 0.6, -3], [3, 2.4, 7], "flesh2", 0.05)
    C(cubes, "base_lobe_r", "root", [4.5, 0.6, -4], [3.5, 2.2, 8], "flesh", 0.05)
    groups.append(("base", "root", [0, 2, 0]))
    # 6 пустул разного размера/возраста: inflamed_base (рубец) + sac + tip (+node)
    pust = [(-3.5, -3.0, 3.4, 3.6), (2.8, -2.2, 2.8, 3.0), (-1.0, 2.6, 2.4, 2.6),
            (4.0, 3.2, 2.0, 2.2), (-4.5, 3.4, 1.7, 1.9), (0.5, -4.6, 1.5, 1.7),
            (-6.0, -5.0, 1.3, 1.4), (5.5, 0.5, 1.2, 1.3)]
    glow = []
    for i, (x, z, w, h) in enumerate(pust, 1):
        bn = f"pustule_{i}"
        groups.append((bn, "root", [x, 2.8, z]))
        # inflamed base — радиальный рубец заражения вокруг выступа (на поверхности холма)
        # высота варьируется по индексу → вершины соседних рубцов не компланарны (нет z-fighting)
        C(cubes, f"{bn}_base", bn, [x-w/2-0.6, 2.6, z-w/2-0.6], [w+1.2, 0.85+i*0.035, w+1.2], "infection", 0.02)
        # мешок пустулы (swell)
        C(cubes, f"{bn}_sac", bn, [x-w/2, 3.1, z-w/2], [w, h, w], "flesh", 0.05, jitter=0.04)
        # вершина/головка (сырая плоть, блик)
        C(cubes, f"{bn}_tip", bn, [x-w*0.28, 3.1+h-0.3, z-w*0.28], [w*0.56, 0.9, w*0.56], "sclera", 0.06)
        # нервный узелок на вершине (циан) — у 3 крупных
        if i <= 3:
            C(cubes, f"{bn}_node", bn, [x-0.4, 3.1+h+0.5, z-0.4], [0.8, 0.7, 0.8], "sclera", 0.07)
            for f in ("up", "north", "south", "east", "west"):
                glow.append(("full", f"{bn}_node", f))
    # вены-тяжи между пустулами (blood)
    for i, (x, z, dx, dz) in enumerate([(-1, 0, 5, 0.7), (0, -1, 0.7, 5), (-3, 1, 4, 0.6), (1, 2, 0.6, 3)], 1):
        C(cubes, f"vein_{i}", "root", [x, 2.7, z], [dx, 0.5, dz], "blood", 0.03)
    # костяные осколки, прорезавшие кожу
    for i, (x, z, h) in enumerate([(5.2, -4.5, 2.4), (-5.6, -1.0, 1.9), (3.0, 5.0, 1.6)], 1):
        C(cubes, f"shard_{i}", "root", [x, 2.7, z], [0.7, h, 0.7], "bone", 0.04, rot=[0, 0, 8 if i % 2 else -8])
    # анимации: idle (дыхание), pulse (throbbing age3), burst (сдулись)
    anims = {}
    def swell(bones, amp, T, phase=0.0):
        b = {}
        for i, bn in enumerate(bones):
            ph = phase + i*0.6
            b[bn] = {"scale": kfsc([(t, [1+amp*0.5*(1-math.cos(2*math.pi*t/T+ph)),
                                          1+amp*(0.5-0.5*math.cos(2*math.pi*t/T+ph)),
                                          1+amp*0.5*(1-math.cos(2*math.pi*t/T+ph))]) for t in np.linspace(0, T, int(T*12)+1)])}
        return b
    pbones = [f"pustule_{i}" for i in range(1, 9)]
    anims["animation.pustule_cluster.idle"] = {"animation_length": 2.0, "loop": True, "bones": swell(pbones, 0.05, 2.0)}
    anims["animation.pustule_cluster.pulse"] = {"animation_length": 0.8, "loop": True, "bones": swell(pbones, 0.14, 0.8)}
    burst = {}
    for i, bn in enumerate(pbones):
        burst[bn] = {"scale": kfsc([(0, [1, 1, 1]), (0.12, [1.18, 0.7, 1.18]), (0.4, [0.82, 0.42, 0.82]), (1.0, [0.7, 0.34, 0.7])]),
                     "position": kf([(0, [0, 0, 0]), (0.4, [0, -0.6, 0]), (1.0, [0, -1.0, 0])])}
    anims["animation.pustule_cluster.burst"] = {"animation_length": 1.0, "loop": False, "bones": burst}
    return cubes, groups, anims, glow, "geometry.carnis.pustule_cluster"


# ─────────────────────────── NEURAL MOSS ───────────────────────────
def build_moss():
    cubes = []; groups = [("root", None, [0, 0, 0])]
    # ковёр-подложка: несколько неровных плит (не одна плоская), бесшовный верх
    C(cubes, "carpet_a", "root", [-8, 0, -8], [16, 1.0, 16], "brown", 0.0)
    C(cubes, "carpet_b", "root", [-7, 0.8, -7], [14, 0.7, 14], "brown", 0.02)
    C(cubes, "carpet_lip_n", "root", [-8, 0.2, -8.6], [16, 0.9, 1.0], "brown", 0.03)
    C(cubes, "carpet_lip_s", "root", [-8, 0.2, 7.6], [16, 0.9, 1.0], "brown", 0.03)
    glow = []
    # нервные жилы-тяжи, расходящиеся от центра (циан по верху)
    strands = [("strand_1", -6, -1, 12, 0.7, 0), ("strand_2", -1, -6, 0.7, 12, 0),
               ("strand_3", -5, -5, 9, 0.6, 45), ("strand_4", -5, 4, 9, 0.6, -45),
               ("strand_5", -3, -2, 6, 0.5, 20), ("strand_6", -2, -4, 0.5, 7, -20)]
    for si, (bn, x, z, dx, dz, rot) in enumerate(strands):
        sy = 1.2 + si*0.05   # разный уровень жил → пересечения не компланарны (нет z-fighting)
        groups.append((bn, "root", [x+dx/2, sy+0.3, z+dz/2]))
        C(cubes, bn+"_seg", bn, [x, sy, z], [dx, 0.6, dz], "brown", 0.03, rot=[0, rot, 0] if rot else None)
        glow.append(("full", bn+"_seg", "up"))
    # сенсорные почки на пересечениях (бульба + циан-вершина)
    buds = [(-1, -1, 1.6), (3, 2, 1.3), (-4, 3, 1.2), (2, -4, 1.1), (-3, -3, 1.0), (4, -2, 0.9)]
    for i, (x, z, s) in enumerate(buds, 1):
        bn = f"bud_{i}"; groups.append((bn, "root", [x, 1.5, z]))
        C(cubes, f"{bn}_bulb", bn, [x-s/2, 1.3, z-s/2], [s, s*0.9, s], "sclera", 0.04)
        C(cubes, f"{bn}_tip", bn, [x-s*0.25, 1.3+s*0.85, z-s*0.25], [s*0.5, 0.5, s*0.5], "sclera", 0.05)
        for f in ("up", "north", "south", "east", "west"): glow.append(("full", f"{bn}_tip", f))
    # микро-ростки (вертикальные нити)
    for i, (x, z, h) in enumerate([(5, 5, 1.8), (-6, -5, 1.5), (6, -6, 1.3), (-5, 6, 1.6), (0, 6, 1.2), (6, 0, 1.4)], 1):
        bn = f"sprout_{i}"; groups.append((bn, "root", [x, 1.2, z]))
        C(cubes, bn+"_seg", bn, [x-0.25, 1.1, z-0.25], [0.5, h, 0.5], "brown", 0.04)
        C(cubes, f"{bn}_tip", bn, [x-0.3, 1.1+h-0.2, z-0.3], [0.6, 0.4, 0.6], "sclera", 0.05)
        glow.append(("full", f"{bn}_tip", "up"))
    # ризоиды по краю
    for i, (x, z) in enumerate([(-7.6, 0), (7.2, 1), (0, -7.6), (1, 7.2)], 1):
        C(cubes, f"rhizoid_{i}", "root", [x, 0.85, z], [0.6, 0.7, 0.6], "brown", 0.02)
    # анимации: idle (бегущая волна по жилам), pulse (сигнал-вспышка почек)
    anims = {}
    idle = {}
    for i, (bn, *_ ) in enumerate(strands):
        ph = i*0.5
        idle[bn] = {"scale": kfsc([(t, [1, 1+0.18*max(0, math.sin(2*math.pi*t/3.0 - ph)), 1]) for t in np.linspace(0, 3.0, 37)])}
    for i in range(1, 7):
        bn = f"bud_{i}"; ph = i*0.7
        idle[bn] = {"scale": kfsc([(t, [1+0.06*math.sin(2*math.pi*t/3.0+ph)]*3) for t in np.linspace(0, 3.0, 37)])}
    for i in range(1, 7):
        bn = f"sprout_{i}"; ph = i*0.9
        idle[bn] = {"rotation": kf([(t, [3*math.sin(2*math.pi*t/3.0+ph), 0, 3*math.cos(2*math.pi*t/3.0+ph)]) for t in np.linspace(0, 3.0, 37)])}
    anims["animation.nerve_moss.idle"] = {"animation_length": 3.0, "loop": True, "bones": idle}
    pulse = {}
    for i in range(1, 7):
        bn = f"bud_{i}"; ph = i*0.35
        pulse[bn] = {"scale": kfsc([(t, [1+0.22*max(0, math.sin(2*math.pi*t/1.2 - ph))]*3) for t in np.linspace(0, 1.2, 16)])}
    anims["animation.nerve_moss.pulse"] = {"animation_length": 1.2, "loop": True, "bones": pulse}
    return cubes, groups, anims, glow, "geometry.carnis.nerve_moss"


# ─────────────────────────── SINEW SPIKES ───────────────────────────
def build_spikes():
    cubes = []; groups = [("root", None, [0, 0, 0])]
    # fleshy base mound
    C(cubes, "base_core", "root", [-7.5, 0, -7.5], [15, 1.6, 15], "flesh", 0.02)
    C(cubes, "base_mound", "root", [-6, 1.2, -6], [12, 1.4, 12], "flesh", 0.04)
    C(cubes, "base_lobe", "root", [-7, 0.4, -2], [3, 1.8, 6], "flesh2", 0.05)
    glow = []
    # 6 шипов: inflamed_base (рубец) + sinew_wrap + bone_shaft (2 сегмента) + tip
    spikes = [(-4, -4, 6.5, 0), (3.5, -3, 7.5, 6), (-1, 3, 5.5, -5),
              (4.5, 3.5, 4.8, 8), (-5, 2.5, 5.0, -7), (0.5, -5, 4.2, 4)]
    for i, (x, z, h, tilt) in enumerate(spikes, 1):
        bn = f"spike_{i}"; groups.append((bn, "root", [x, 2.0, z]))
        C(cubes, f"{bn}_base", bn, [x-1.3, 1.8, z-1.3], [2.6, 1.0, 2.6], "infection", 0.02)
        C(cubes, f"{bn}_wrap", bn, [x-1.0, 2.4, z-1.0], [2.0, 1.6, 2.0], "sinew", 0.04)
        # костяной ствол, 2 сегмента (сужается), наклон
        C(cubes, f"{bn}_shaft", bn, [x-0.7, 3.6, z-0.7], [1.4, h*0.6, 1.4], "bone", 0.03, rot=[tilt, 0, tilt*0.6])
        C(cubes, f"{bn}_upper", bn, [x-0.45, 3.6+h*0.55, z-0.45], [0.9, h*0.4, 0.9], "bone", 0.04, rot=[tilt, 0, tilt*0.6])
        C(cubes, f"{bn}_tip", bn, [x-0.25, 3.6+h*0.92, z-0.25], [0.5, 1.0, 0.5], "sclera", 0.05, rot=[tilt, 0, tilt*0.6])
        # нервный узел у основания шипа (циан) — у 3
        if i <= 3:
            C(cubes, f"{bn}_node", bn, [x-1.4, 2.2, z-1.4], [0.7, 0.6, 0.7], "sclera", 0.06)
            for f in ("up", "north", "south"): glow.append(("full", f"{bn}_node", f))
    # сухожильные тяжи между шипами
    for i, (x, z, dx, dz) in enumerate([(-2, 0, 5, 0.6), (0, -2, 0.6, 5), (-3, 2, 4, 0.5)], 1):
        C(cubes, f"sinew_{i}", "root", [x, 2.5, z], [dx, 0.6, dz], "sinew", 0.03)
    # костяные осколки в основании
    for i, (x, z) in enumerate([(5.5, -5, ), (-5.5, -4), (5, 5), (-4, 5.5)], 1):
        C(cubes, f"shard_{i}", "root", [x, 1.6, z], [0.8, 1.4, 0.8], "bone", 0.04, rot=[0, 0, 10 if i % 2 else -10])
    # анимации: idle (лёгкое покачивание), thrust (шипы вздымаются при срабатывании)
    anims = {}
    idle = {}
    for i, (x, z, h, tilt) in enumerate(spikes, 1):
        bn = f"spike_{i}"; ph = i*0.8
        idle[bn] = {"rotation": kf([(t, [1.5*math.sin(2*math.pi*t/2.4+ph), 0, 1.5*math.cos(2*math.pi*t/2.4+ph)]) for t in np.linspace(0, 2.4, 29)])}
    anims["animation.sinew_spikes.idle"] = {"animation_length": 2.4, "loop": True, "bones": idle}
    thrust = {}
    for i, (x, z, h, tilt) in enumerate(spikes, 1):
        bn = f"spike_{i}"; d = i*0.03
        thrust[bn] = {"position": kf([(0, [0, 0, 0]), (0.1+d, [0, 1.6, 0]), (0.35+d, [0, 0.3, 0]), (0.7, [0, 0, 0])]),
                      "rotation": kf([(0, [0, 0, 0]), (0.1+d, [-3, 0, -2]), (0.7, [0, 0, 0])])}
    anims["animation.sinew_spikes.thrust"] = {"animation_length": 0.7, "loop": False, "bones": thrust}
    return cubes, groups, anims, glow, "geometry.carnis.sinew_spikes"


MODELS = {"pustule_cluster": build_pustule, "neural_moss": build_moss, "sinew_spikes": build_spikes}


def build_one(name):
    cubes, groups, anims, glow, ident = MODELS[name]()
    doc = assemble(cubes, groups, ident)
    lookup, overflow, overlap = allocate_uv(doc)
    tex = paint(lookup, cubes, TS, TS)
    e = emissive(lookup, glow, TS, TS)
    fl = floating_check(cubes)
    (ART/f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART/f"textures/{name}.png"); e.save(ART/f"textures/{name}_glowmask.png"); e.save(ART/f"textures/{name}_e.png")
    (ART/f"animations/{name}.animation.json").write_text(json.dumps({"format_version": "1.8.0", "animations": anims}, ensure_ascii=False, indent=2))
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    gpx = sum(1 for p in e.get_flattened_data() if p[3] > 0); gc = {p[:3] for p in e.get_flattened_data() if p[3] > 0}
    alphas = {p[3] for p in tex.get_flattened_data()}
    print(f"{name}: cubes={len(cubes)} bones={len(groups)} tex={TS} overflow={overflow} overlap={overlap} "
          f"colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%} glow_px={gpx} glow={gc} floating={fl} alphas={sorted(alphas)}")
    return dict(cubes=len(cubes), overflow=overflow, overlap=overlap, floating=fl, colors=len(cnt))


if __name__ == "__main__":
    for n in MODELS: build_one(n)
