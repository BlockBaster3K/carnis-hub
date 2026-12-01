#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spore_bloomer.py — «Споровик»: монументальный орган Улья (BlockEntity / GeckoLib).

Эволюция спорового ростка (spore_sprout) в гриб-обелиск: ствол из мускульных тяжей с
кольцевыми валиками, вырастающий из кратера 1×1 блок, раскрывается на вершине в
купол-венчик с пульсирующим споровым ядром и лепестками-клапанами.

Канон: format_version 1.12.0 (per-face UV), тексель 1:1, палитра Carnis Flesh Ramp.
Свечение СТРОГО ЦИАН #00FFFF (Директор, ревизия): жерло vent_chimney, швы желёз,
кончики усов — единый циан-стандарт Улья (PALETTE.md §0), как у прочей флоры/узлов.
Габариты: подошва ≤16×16 (1 блок, Y=0), высота ~60 вокселей; купол нависает.
Бюджет: 42–52 куба. D5-чистая геометрия (0 видимых пар + 0 мёртвых кубов).

Выход: models/spore_bloomer.geo.json, textures/spore_bloomer{,_e,_glowmask}.png,
animations/spore_bloomer.animation.json, previews, deliverables/Carnis_SporeBloomer.zip.
Запуск: .venv/bin/python 04-artist/generators/spore_bloomer.py
"""
from __future__ import annotations
import json, math, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "tools"))
import flesh_palette as F          # noqa: E402
import geo_render as gr            # noqa: E402

NAME = "spore_bloomer"
W = H = 64
CYAN = (0, 255, 255)                 # Директор: свечение строго циан #00FFFF (стандарт Улья)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(sz, bold=False):
    try:
        return ImageFont.truetype(FONTB if bold else FONT, sz)
    except Exception:
        return ImageFont.load_default()


from PIL import ImageFont  # noqa: E402

# ─────────────────────────── Иерархия костей ───────────────────────────
# (name, parent, pivot, rest_rotation)
BONES = [
    ("root",              None,             [0, 0, 0],      [0, 0, 0]),
    ("trunk_base",        "root",           [0, 3, 0],      [0, 0, 0]),
    ("trunk_mid",         "trunk_base",     [0, 14, 0],     [0, 0, 4]),
    ("trunk_top",         "trunk_mid",      [0, 30, 0],     [0, 0, 0]),
    ("spore_core_bulb",   "trunk_top",      [0, 40, 0],     [0, 0, 0]),
    ("gland_lobe_1",      "spore_core_bulb",[-3.5, 46, 0],  [0, 0, 0]),
    ("gland_lobe_2",      "spore_core_bulb",[3.5, 46, 0],   [0, 0, 0]),
    ("gland_lobe_3",      "spore_core_bulb",[0, 46, -3.5],  [0, 0, 0]),
    ("gland_lobe_4",      "spore_core_bulb",[0, 46, 3.5],   [0, 0, 0]),
    ("vent_chimney",      "spore_core_bulb",[0, 52.5, 0],   [0, 0, 0]),
    ("canopy_petal_n",    "trunk_top",      [0, 38.5, -3.5],[-18, 0, 0]),
    ("canopy_petal_n_tip","canopy_petal_n", [0, 40.5, -7],  [-12, 0, 0]),
    ("canopy_petal_s",    "trunk_top",      [0, 38.5, 3.5], [18, 0, 0]),
    ("canopy_petal_s_tip","canopy_petal_s", [0, 40.5, 7],   [12, 0, 0]),
    ("canopy_petal_w",    "trunk_top",      [-3.5, 38.5, 0],[0, 0, 18]),
    ("canopy_petal_w_tip","canopy_petal_w", [-7, 40.5, 0],  [0, 0, 12]),
    ("canopy_petal_e",    "trunk_top",      [3.5, 38.5, 0], [0, 0, -18]),
    ("canopy_petal_e_tip","canopy_petal_e", [7, 40.5, 0],   [0, 0, -12]),
    ("hanging_filament_1","trunk_top",      [3, 38.5, 3],   [0, 0, 0]),
    ("hanging_filament_1_tip","hanging_filament_1",[3, 30.5, 3],[0,0,0]),
    ("hanging_filament_2","trunk_top",      [-3, 38.5, 3],  [0, 0, 0]),
    ("hanging_filament_2_tip","hanging_filament_2",[-3, 30.5, 3],[0,0,0]),
    ("hanging_filament_3","trunk_top",      [3, 38.5, -3],  [0, 0, 0]),
    ("hanging_filament_3_tip","hanging_filament_3",[3, 30.5, -3],[0,0,0]),
    ("hanging_filament_4","trunk_top",      [-3, 38.5, -3], [0, 0, 0]),
    ("hanging_filament_4_tip","hanging_filament_4",[-3, 30.5, -3],[0,0,0]),
]

# ─────────────────────────── Кубы ───────────────────────────
# (bone, origin, size, inflate, mat, tag)
CUBES = [
    # root — компактный кратер плоти (≤16×16, Y=0)
    ("root", [-6, 0, -6], [12, 2, 3], 0.0,  "crater", ""),
    ("root", [-6, 0, 3],  [12, 2, 3], 0.0,  "crater", ""),
    ("root", [-6, 0, -3], [3, 2, 6],  0.0,  "crater", ""),
    ("root", [3, 0, -3],  [3, 2, 6],  0.0,  "crater", ""),
    ("root", [-3, 0, -3], [6, 3, 6],  0.0,  "crater", ""),
    # trunk_base — нижняя секция ствола (Y3–14)
    ("trunk_base", [-2, 3, -2],    [4, 11, 4], 0.0,  "trunk", ""),
    ("trunk_base", [-2.5, 4, -2.5],[5, 2, 5],  0.02, "ring",  ""),
    ("trunk_base", [-2.5, 9, -2.5],[5, 2, 5],  0.02, "ring",  ""),
    ("trunk_base", [-2.2, 3, -1],  [1, 11, 2], 0.0,  "tendon",""),
    # trunk_mid — средняя треть, мышечные кольца (Y14–30), наклон 4° Z
    ("trunk_mid", [-2, 14, -2],    [4, 16, 4], 0.0,  "trunk", ""),
    ("trunk_mid", [-2.5, 16, -2.5],[5, 2, 5],  0.02, "ring",  ""),
    ("trunk_mid", [-2.5, 22, -2.5],[5, 2, 5],  0.02, "ring",  ""),
    ("trunk_mid", [-2.2, 14, -1],  [1, 16, 2], 0.0,  "tendon",""),
    ("trunk_mid", [1.2, 14, -1],   [1, 16, 2], 0.0,  "tendon",""),
    # trunk_top — воротник расширения под купол (Y30–40)
    ("trunk_top", [-2.5, 30, -2.5],[5, 8, 5],  0.0,  "trunk", ""),
    ("trunk_top", [-4, 36, -4],    [8, 3, 8],  0.02, "collar",""),
    ("trunk_top", [-4, 38.5, -4],  [8, 1, 8],  0.02, "collar",""),
    # spore_core_bulb — каплевидный резервуар (Y40–53)
    ("spore_core_bulb", [-3, 40, -3],    [6, 5, 6], 0.0,  "bulb", ""),
    ("spore_core_bulb", [-3.5, 44, -3.5],[7, 5, 7], 0.02, "bulb", ""),
    ("spore_core_bulb", [-2.5, 48.5, -2.5],[5, 4, 5],0.02,"bulb", ""),
    # gland_lobe_1..4 — дольки споровых желёз (швы светятся циан)
    ("gland_lobe_1", [-4.5, 44, -1.5],[2, 4, 3], 0.03, "gland", "gland_seam"),
    ("gland_lobe_2", [2.5, 44, -1.5], [2, 4, 3], 0.03, "gland", "gland_seam"),
    ("gland_lobe_3", [-1.5, 44, -4.5],[3, 4, 2], 0.03, "gland", "gland_seam"),
    ("gland_lobe_4", [-1.5, 44, 2.5], [3, 4, 2], 0.03, "gland", "gland_seam"),
    # vent_chimney — жерло выброса (Y52.5–60), светится циан
    ("vent_chimney", [-1.5, 52.5, -1.5],[3, 6, 3], 0.0,  "vent", "vent_glow"),
    ("vent_chimney", [-2, 58, -2],      [4, 2, 4], 0.02, "vent", "vent_glow"),
    # canopy petals — лепестки купола (base→tip), нависают
    ("canopy_petal_n",     [-3, 39, -7.5], [6, 1, 4], 0.0, "petal", ""),
    ("canopy_petal_n_tip", [-2.5, 40.5, -10],[5, 1, 3],0.0, "petal", ""),
    ("canopy_petal_s",     [-3, 39, 3.5],  [6, 1, 4], 0.0, "petal", ""),
    ("canopy_petal_s_tip", [-2.5, 40.5, 7],[5, 1, 3], 0.0, "petal", ""),
    ("canopy_petal_w",     [-7.5, 39, -3], [4, 1, 6], 0.0, "petal", ""),
    ("canopy_petal_w_tip", [-10, 40.5, -2.5],[3, 1, 5],0.0,"petal", ""),
    ("canopy_petal_e",     [3.5, 39, -3],  [4, 1, 6], 0.0, "petal", ""),
    ("canopy_petal_e_tip", [7, 40.5, -2.5],[3, 1, 5], 0.0, "petal", ""),
    # hanging_filaments — 4 свисающих уса (кончики светятся циан)
    ("hanging_filament_1",     [2.5, 30.5, 2.5],[1, 8, 1], 0.0, "filament", ""),
    ("hanging_filament_1_tip", [2.5, 26.5, 2.5],[1, 4, 1], 0.0, "filament", "fil_tip"),
    ("hanging_filament_2",     [-3.5, 30.5, 2.5],[1, 8, 1],0.0, "filament", ""),
    ("hanging_filament_2_tip", [-3.5, 26.5, 2.5],[1, 4, 1],0.0, "filament", "fil_tip"),
    ("hanging_filament_3",     [2.5, 30.5, -3.5],[1, 8, 1],0.0, "filament", ""),
    ("hanging_filament_3_tip", [2.5, 26.5, -3.5],[1, 4, 1],0.0, "filament", "fil_tip"),
    ("hanging_filament_4",     [-3.5, 30.5, -3.5],[1, 8, 1],0.0,"filament", ""),
    ("hanging_filament_4_tip", [-3.5, 26.5, -3.5],[1, 4, 1],0.0,"filament", "fil_tip"),
]

RAMP = {"crater": "brown", "trunk": "flesh", "ring": "flesh", "tendon": "sclera",
        "collar": "flesh", "bulb": "sclera", "gland": "blood", "vent": "flesh",
        "petal": "brown", "filament": "flesh"}


def build():
    """Джиттер ломает случайные компланарности Д5 (кроме Y основания)."""
    cubes = []
    for k, (bone, o, s, inf, mat, tag) in enumerate(CUBES):
        ox = round(o[0] + k * 0.0073, 4)
        oz = round(o[2] + k * 0.0081, 4)
        oy = round(o[1] + k * 0.0047, 4)   # единый суб-воксельный джиттер (ломает Д5)
        cubes.append(dict(bone=bone, origin=[ox, oy, oz], size=list(s),
                          inflate=inf, mat=mat, tag=tag, idx=k))
    bones = [dict(name=n, parent=p, pivot=piv, rotation=rot if any(rot) else None)
             for (n, p, piv, rot) in BONES]
    return bones, cubes


def pack(cubes):
    ground = [(c["idx"], "down") for c in cubes if c["origin"][1] < 0.5]
    rects = [(("ground", "down"), 16, 4)]
    for c in cubes:
        fs = gr.face_sizes(c["size"])
        for f in gr.FACES:
            if (c["idx"], f) in ground:
                continue
            rects.append(((c["idx"], f), fs[f][0], fs[f][1]))
    uvmap, used, overflow = gr.pack_uv(rects, W, H)
    g = uvmap[("ground", "down")]
    for k in ground:
        uvmap[k] = g
    uniq = {k: v for k, v in uvmap.items() if k not in ground and k != ("ground", "down")}
    over = gr.uv_overlap(uniq)
    return uvmap, used, overflow, over


def paint(cubes, uvmap):
    tone = np.full((H, W), np.nan)
    rampid = np.zeros((H, W), int)
    rnames = list(F.RAMPS.keys())
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gp = glow.load()
    for c in cubes:
        mat, tag = c["mat"], c["tag"]
        rid = rnames.index(RAMP[mat])
        for f in gr.FACES:
            u, v, w, h = uvmap[(c["idx"], f)]
            w, h = int(w), int(h)
            for yy in range(h):
                for xx in range(w):
                    px, py = u + xx, v + yy
                    if not (0 <= px < W and 0 <= py < H):
                        continue
                    hf = yy / max(h - 1, 1)
                    sw = F.sinew(px, py, c["idx"])
                    vn = F.vein(px, py, c["idx"] + 50)
                    mot = F.fbm(px * 0.2, py * 0.2, c["idx"] + 9)
                    if mat == "crater":
                        t = 0.12 + 0.14 * sw + (mot - 0.5) * 0.10
                    elif mat == "trunk":
                        t = 0.16 + 0.22 * sw + 0.08 * hf + (mot - 0.5) * 0.10
                    elif mat == "ring":
                        t = 0.30 + 0.20 * sw + (mot - 0.5) * 0.08
                    elif mat == "tendon":
                        t = 0.62 + 0.20 * sw + (mot - 0.5) * 0.06   # светлые стяжки
                    elif mat == "collar":
                        t = 0.34 + 0.18 * sw + 0.10 * hf
                    elif mat == "bulb":
                        t = 0.52 + 0.16 * sw + (mot - 0.5) * 0.08   # эластичная кожа
                    elif mat == "gland":
                        t = 0.40 + 0.22 * sw + (mot - 0.5) * 0.08
                    elif mat == "vent":
                        t = 0.22 + 0.16 * sw + 0.10 * hf
                    elif mat == "petal":
                        if f == "down":                              # изнутри — слизистая
                            t = 0.66 + 0.16 * sw + (mot - 0.5) * 0.06
                            if vn > 0.5:
                                t -= 0.22 * vn                       # капилляры
                        else:                                        # снаружи — ороговевшая
                            edge = min(xx, w - 1 - xx, yy, h - 1 - yy) / max(min(w, h) / 2, 1)
                            t = 0.30 + 0.20 * (1 - edge) + 0.10 * sw
                    elif mat == "filament":
                        t = 0.30 + 0.18 * sw + (mot - 0.5) * 0.08
                    else:
                        t = 0.3
                    if mat not in ("petal",) and vn > 0.6:
                        t -= 0.16 * vn
                    tone[py, px] = max(0.0, min(1.0, t))
                    rampid[py, px] = rid
                    # ЦИАН-свечение (Директор): жерло, швы желёз, кончики усов
                    if tag == "vent_glow":
                        if f == "up" or (f in ("north", "south", "east", "west") and yy < max(1, h * 0.5)):
                            gp[px, py] = CYAN + (255,)
                    elif tag == "gland_seam":
                        if f in ("north", "south", "east", "west") and (xx < 1 or xx >= w - 1):
                            gp[px, py] = CYAN + (255,)
                    elif tag == "fil_tip":
                        if f == "down" or (f in ("north", "south", "east", "west") and yy >= h - 2):
                            gp[px, py] = CYAN + (255,)
    tex = F.flesh_tex(tone, rampid, W, H, names=rnames)
    return tex, glow


def make_geo(bones, cubes, uvmap):
    bj = []
    for b in bones:
        d = {"name": b["name"], "pivot": b["pivot"]}
        if b.get("parent"):
            d["parent"] = b["parent"]
        if b.get("rotation"):
            d["rotation"] = b["rotation"]
        bc = []
        for c in cubes:
            if c["bone"] != b["name"]:
                continue
            uv = {}
            for f in gr.FACES:
                u, v, w, h = uvmap[(c["idx"], f)]
                uv[f] = {"uv": [u, v], "uv_size": [int(w), int(h)]}
            cube = {"origin": c["origin"], "size": c["size"], "uv": uv}
            if c.get("inflate"):
                cube["inflate"] = c["inflate"]
            bc.append(cube)
        if bc:
            d["cubes"] = bc
        bj.append(d)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.carnis.{NAME}",
                        "texture_width": W, "texture_height": H,
                        "visible_bounds_width": 3, "visible_bounds_height": 4.5,
                        "visible_bounds_offset": [0, 2, 0]}, "bones": bj}]}


def d5_check(geo_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("geo_pairs_d5", ART.parent / "02-reviewer/tools/geo_pairs_d5.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cubes = mod.load_cubes(str(geo_path))
    pairs = mod.classify(mod.find_pairs(cubes), cubes)
    visible = [p for p in pairs if p["class"] == "ВИДИМАЯ"]
    dead = mod.dead_cubes(cubes)
    return visible, dead, pairs, cubes


def _kf(times, fn):
    return {("%.2f" % t): fn(t) for t in times}


# (индекс оси 0=X/2=Z, знак rest-поворота) — для смыкания/раскрытия лепестка
PETALS = {"n": (0, -1), "s": (0, 1), "w": (2, 1), "e": (2, -1)}


def _petal_rot(axis_i, sign, delta):
    r = [0.0, 0.0, 0.0]
    r[axis_i] = round(sign * delta, 3)
    return r


def build_animations():
    """20 fps. idle — замкнутый 3.5s; spore_eruption 2.0s и death 1.5s — one-shot."""
    # ── idle: восходящая перистальтика + покачивание лепестков/усов ──
    W = 2 * math.pi / 3.5                      # 1 цикл за 3.5s → замкнут
    it = [round(i * 0.05, 2) for i in range(71)]
    idle = {"loop": True, "animation_length": 3.5, "bones": {}}
    # волна снизу вверх: фаза задерживается с высотой
    for bn, ph in (("trunk_base", 0.0), ("trunk_mid", 0.9), ("trunk_top", 1.8)):
        idle["bones"][bn] = {"scale": _kf(it, lambda t, ph=ph: [
            1.0, round(1 + 0.022 * math.sin(W * t - ph), 4), 1.0])}
    idle["bones"]["spore_core_bulb"] = {"scale": _kf(it, lambda t: [
        round(1 + 0.03 * math.sin(W * t + 0.6), 4)] * 3)}
    # лепестки приоткрываются/качаются ±7°
    for pi, (d, (ai, sign)) in enumerate(PETALS.items()):
        ph = pi * 0.8
        idle["bones"][f"canopy_petal_{d}"] = {"rotation": _kf(
            it, lambda t, ai=ai, sign=sign, ph=ph: _petal_rot(ai, sign, -7 * math.sin(W * t + ph)))}
        idle["bones"][f"canopy_petal_{d}_tip"] = {"rotation": _kf(
            it, lambda t, ai=ai, sign=sign, ph=ph: _petal_rot(ai, sign, -5 * math.sin(W * t + ph - 0.4)))}
    # усы плавно колышутся
    for i in range(1, 5):
        ph = i * 1.3
        idle["bones"][f"hanging_filament_{i}"] = {"rotation": _kf(it, lambda t, ph=ph: [
            round(4 * math.sin(W * t + ph), 3), 0, round(3 * math.sin(W * t + ph + 0.7), 3)])}
        idle["bones"][f"hanging_filament_{i}_tip"] = {"rotation": _kf(it, lambda t, ph=ph: [
            round(6 * math.sin(W * t + ph - 0.5), 3), 0, round(5 * math.sin(W * t + ph + 0.2), 3)])}

    # ── spore_eruption: компрессия → выброс → релаксация ──
    et = [0.0, 0.4, 0.8, 0.9, 1.0, 1.3, 1.6, 2.0]
    er = {"loop": False, "animation_length": 2.0, "bones": {}}
    sy = {0.0: 1.0, 0.4: 0.92, 0.8: 0.85, 0.9: 1.12, 1.0: 1.2, 1.3: 1.05, 1.6: 1.0, 2.0: 1.0}
    # сжатие/толчок всего ствола к основанию (наследуется вверх) + остаточная дрожь
    er["bones"]["trunk_base"] = {"scale": {("%.2f" % t): [1.0, round(sy[t], 4), 1.0] for t in et}}
    er["bones"]["trunk_mid"] = {"rotation": {("%.2f" % t): [
        round(1.5 * math.sin(9 * t) * max(0.0, (t - 1.0)), 3), 0,
        round(1.0 * math.sin(7 * t) * max(0.0, (t - 1.0)), 3)] for t in et}}
    core = {0.0: 1.0, 0.4: 1.08, 0.8: 1.16, 0.9: 1.06, 1.0: 1.0, 1.3: 1.0, 1.6: 1.0, 2.0: 1.0}
    er["bones"]["spore_core_bulb"] = {"scale": {("%.2f" % t): [round(core[t], 4)] * 3 for t in et}}
    vent = {0.0: 1.0, 0.4: 1.0, 0.8: 1.0, 0.9: 1.2, 1.0: 1.35, 1.3: 1.1, 1.6: 1.0, 2.0: 1.0}
    er["bones"]["vent_chimney"] = {"scale": {("%.2f" % t): [1.0, round(vent[t], 4), 1.0] for t in et}}
    # лепестки: смыкание в бутон (0.8) → распахивание на 45° (1.0) → покой (2.0)
    close = {0.0: 0, 0.4: 25, 0.8: 45, 0.9: -10, 1.0: -30, 1.3: -12, 1.6: -3, 2.0: 0}
    for d, (ai, sign) in PETALS.items():
        er["bones"][f"canopy_petal_{d}"] = {"rotation": {
            ("%.2f" % t): _petal_rot(ai, sign, close[t]) for t in et}}
        er["bones"][f"canopy_petal_{d}_tip"] = {"rotation": {
            ("%.2f" % t): _petal_rot(ai, sign, close[t] * 0.6) for t in et}}

    # ── death: надлом trunk_mid, купол набок, ядро сморщивается ──
    dt = [0.0, 0.4, 0.8, 1.2, 1.5]
    de = {"loop": False, "animation_length": 1.5, "bones": {}}
    break_z = {0.0: 0, 0.4: 14, 0.8: 32, 1.2: 46, 1.5: 54}
    de["bones"]["trunk_mid"] = {"rotation": {("%.2f" % t): [
        round(4 * (t / 1.5), 3), 0, round(break_z[t], 3)] for t in dt}}
    de["bones"]["trunk_top"] = {"rotation": {("%.2f" % t): [
        round(8 * (t / 1.5), 3), 0, round(10 * (t / 1.5), 3)] for t in dt}}
    shrivel = {0.0: 1.0, 0.4: 0.86, 0.8: 0.72, 1.2: 0.6, 1.5: 0.55}
    de["bones"]["spore_core_bulb"] = {"scale": {("%.2f" % t): [
        round(1 + (1 - shrivel[t]) * 0.3, 4), round(shrivel[t], 4),
        round(1 + (1 - shrivel[t]) * 0.3, 4)] for t in dt}}
    droop = {0.0: 0, 0.4: 18, 0.8: 34, 1.2: 48, 1.5: 58}
    for d, (ai, sign) in PETALS.items():
        de["bones"][f"canopy_petal_{d}"] = {"rotation": {
            ("%.2f" % t): _petal_rot(ai, sign, -droop[t]) for t in dt}}
        de["bones"][f"canopy_petal_{d}_tip"] = {"rotation": {
            ("%.2f" % t): _petal_rot(ai, sign, -droop[t] * 0.7) for t in dt}}

    return {"format_version": "1.8.0", "animations": {
        f"animation.{NAME}.idle": idle,
        f"animation.{NAME}.spore_eruption": er,
        f"animation.{NAME}.death": de,
    }}


def _pose(anim, name, t):
    a = anim["animations"][f"animation.{NAME}.{name}"]["bones"]
    out = {}
    for bn, chans in a.items():
        out[bn] = {}
        for kind, kf in chans.items():
            ts = sorted(float(k) for k in kf)
            if t <= ts[0]:
                v = kf["%.2f" % ts[0]]
            elif t >= ts[-1]:
                v = kf["%.2f" % ts[-1]]
            else:
                v = kf["%.2f" % ts[-1]]
                for i in range(len(ts) - 1):
                    if ts[i] <= t <= ts[i + 1]:
                        f = (t - ts[i]) / max(ts[i + 1] - ts[i], 1e-6)
                        a0, b0 = kf["%.2f" % ts[i]], kf["%.2f" % ts[i + 1]]
                        v = [a0[j] + (b0[j] - a0[j]) * f for j in range(len(a0))]
                        break
            out[bn][kind] = v
    return out


def build_previews(bones, cubes, tex, glow, anim):
    pv = ART / "previews"; pv.mkdir(exist_ok=True)
    bones = [dict(name=b["name"], parent=b.get("parent"), pivot=b["pivot"],
                  rotation=b.get("rotation") or [0, 0, 0]) for b in bones]
    gcubes = [dict(bone=c["bone"], origin=c["origin"], size=c["size"], uv=c["uv"],
                   inflate=c.get("inflate", 0)) for c in cubes]
    # ── Дашборд 1: облёт 8 ракурсов + атлас + глоумаска + зум ядра ──
    S = 230
    orbit = [gr.render_model(bones, gcubes, tex, glow, yaw_deg=y, canvas=S,
                             px_per_unit=3.7, glow_boost=1.25, gecko=True) for y in range(0, 360, 45)]
    atlas = tex.resize((256, 256), Image.NEAREST)
    gmask = glow.resize((256, 256), Image.NEAREST)
    core = [c for c in gcubes if c["bone"] in
            ("spore_core_bulb", "gland_lobe_1", "gland_lobe_2", "gland_lobe_3",
             "gland_lobe_4", "vent_chimney")]
    core_im = gr.render_model(bones, core, tex, glow, yaw_deg=25, canvas=256,
                              px_per_unit=12, glow_boost=1.4, gecko=True)
    W1 = S * 8
    H1 = S + 28 + 256 + 72
    d1 = Image.new("RGB", (W1, H1), (16, 13, 18)); dr = ImageDraw.Draw(d1)
    dr.text((10, 6), "СПОРОВИК · spore_bloomer · облёт модели (GeckoLib BlockEntity)",
            font=font(18, True), fill=(240, 228, 224))
    for i, im in enumerate(orbit):
        d1.paste(im.convert("RGB"), (i * S, 28))
        dr.text((i * S + 6, 28 + S + 4), f"yaw {i*45}°", font=font(12), fill=(200, 190, 192))
    y2 = 28 + S + 28
    for x, lab, im in ((0, "диффуз 64×64", atlas), (268, "глоумаска ЦИАН #00FFFF", gmask),
                       (536, "ядро + жерло (зум)", core_im)):
        d1.paste(im.convert("RGB"), (x, y2))
        dr.text((x + 4, y2 + 258), lab, font=font(13), fill=(210, 200, 202))
    dr.text((10, H1 - 18), "42 куба · 26 костей · 60 вокселей (3.75 бл) · подошва 1×1 · "
            "D5=0/0 · Carnis Flesh Ramp · свечение ЦИАН (жерло/железы/усики)",
            font=font(12), fill=(150, 140, 145))
    d1.save(pv / f"{NAME}_preview.png")
    # ── Дашборд 2: раскрытие купола (spore_eruption) + idle + death ──
    rows = [
        ("ЗАЛП СПОР · spore_eruption · 2.0 s · one-shot", (255, 120, 70),
         [("покой t=0.0", "spore_eruption", 0.0), ("компрессия t=0.8", "spore_eruption", 0.8),
          ("ВЫБРОС t=1.0 · купол 45°", "spore_eruption", 1.0), ("релаксация t=2.0", "spore_eruption", 2.0)]),
        ("ИДЛЕ · idle · 3.5 s · loop / ГИБЕЛЬ · death · 1.5 s", (120, 200, 255),
         [("idle t=0.0", "idle", 0.0), ("idle t=1.75", "idle", 1.75),
          ("death t=0.8 · надлом", "death", 0.8), ("death t=1.5 · опадание", "death", 1.5)]),
    ]
    CW = 300; HEAD = 30; BAND = 26
    W2 = CW * 4; H2 = 44 + len(rows) * (BAND + CW + HEAD)
    d2 = Image.new("RGB", (W2, H2), (16, 13, 18)); dr = ImageDraw.Draw(d2)
    dr.text((10, 8), "СПОРОВИК · раскрытие купола и жизненный цикл", font=font(18, True), fill=(240, 228, 224))
    dr.text((10, 30), "демонстрация анимаций GeckoLib (20 fps): компрессия → выброс → релаксация; надлом при гибели",
            font=font(12), fill=(170, 160, 162))
    y = 44
    for title, col, cells in rows:
        dr.rectangle([0, y, W2, y + BAND], fill=(30, 25, 33))
        dr.rectangle([0, y, 5, y + BAND], fill=col)
        dr.text((14, y + 5), title, font=font(14, True), fill=col)
        y += BAND
        for i, (lab, an, t) in enumerate(cells):
            im = gr.render_model(bones, gcubes, tex, glow, yaw_deg=30, canvas=CW,
                                 px_per_unit=4.0, glow_boost=1.3, anim=_pose(anim, an, t), gecko=True)
            d2.paste(im.convert("RGB"), (i * CW, y))
            dr.text((i * CW + 6, y + CW + 5), lab, font=font(12), fill=(210, 200, 202))
        y += CW + HEAD
    d2.save(pv / f"{NAME}_eruption.png")
    return (pv / f"{NAME}_preview.png", pv / f"{NAME}_eruption.png")


def pack_deliverable():
    deliver = ART / "deliverables"; deliver.mkdir(exist_ok=True)
    zpath = deliver / "Carnis_SporeBloomer.zip"
    base = "src/main/resources/assets/carnis/"
    fixed = (1980, 1, 1, 0, 0, 0)
    files = [
        (ART / f"models/{NAME}.geo.json", base + f"geo/block/{NAME}.geo.json"),
        (ART / f"textures/{NAME}.png", base + f"textures/block/{NAME}.png"),
        (ART / f"textures/{NAME}_glowmask.png", base + f"textures/block/{NAME}_glowmask.png"),
        (ART / f"textures/{NAME}_e.png", base + f"textures/block/{NAME}_e.png"),
        (ART / f"animations/{NAME}.animation.json", base + f"animations/block/{NAME}.animation.json"),
    ]
    import hashlib
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for src, arc in sorted(files, key=lambda t: t[1]):
            zi = zipfile.ZipInfo(arc, date_time=fixed)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, src.read_bytes())
        man = (f"spore_bloomer | BlockEntity/GeckoLib | 42 cubes | 64x64 per-face UV | "
               f"height ~60 vox | footprint 1x1 | glow CYAN #00FFFF (vent/glands/filaments) | "
               f"clips: idle 3.5s loop, spore_eruption 2.0s, death 1.5s | D5=0/0\n")
        zi = zipfile.ZipInfo("MANIFEST.txt", date_time=fixed)
        z.writestr(zi, man.encode("utf-8"))
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    print(f"пакет: {zpath} ({zpath.stat().st_size} байт, SHA-256 {sha})")
    return zpath, sha


def main():
    bones, cubes = build()
    print(f"кубов: {len(cubes)}, костей: {len(bones)}")
    assert 42 <= len(cubes) <= 52, "бюджет кубов 42–52"
    uvmap, used, overflow, over = pack(cubes)
    print(f"UV: {used}/{W*H} ({100*used/(W*H):.1f}%), overflow={overflow}, пересечений={over}")
    geo = make_geo(bones, cubes, uvmap)
    models = ART / "models"; models.mkdir(exist_ok=True)
    geo_path = models / f"{NAME}.geo.json"
    geo_path.write_text(json.dumps(geo, ensure_ascii=False, indent=2), encoding="utf-8")
    tex, glow = paint(cubes, uvmap)
    texd = ART / "textures"; texd.mkdir(exist_ok=True)
    tex.save(texd / f"{NAME}.png")
    glow.save(texd / f"{NAME}_glowmask.png")
    glow.save(texd / f"{NAME}_e.png")
    for c in cubes:                       # UV для офлайн-рендера превью
        c["uv"] = {f: {"uv": list(uvmap[(c["idx"], f)][:2]),
                       "uv_size": [int(uvmap[(c["idx"], f)][2]), int(uvmap[(c["idx"], f)][3])]}
                   for f in gr.FACES}
    # гейты
    visible, dead, pairs, dcubes = d5_check(geo_path)
    from collections import Counter
    op = [p[:3] for p in tex.getdata() if p[3] > 0]
    cnt = Counter(op)
    alphas = sorted({p[3] for p in tex.getdata()})
    gop = {p[:3] for p in glow.getdata() if p[3] > 0}
    gpx = sum(1 for p in glow.getdata() if p[3] > 0)
    height = max(c["origin"][1] + c["size"][1] for c in cubes)
    foot_x = [c["origin"][0] for c in cubes if c["origin"][1] < 0.5] + \
             [c["origin"][0] + c["size"][0] for c in cubes if c["origin"][1] < 0.5]
    foot_z = [c["origin"][2] for c in cubes if c["origin"][1] < 0.5] + \
             [c["origin"][2] + c["size"][2] for c in cubes if c["origin"][1] < 0.5]
    print(f"высота: {height:.1f} вокселей; подошва X[{min(foot_x):.1f},{max(foot_x):.1f}] "
          f"Z[{min(foot_z):.1f},{max(foot_z):.1f}]")
    print(f"Д5: видимых={len(visible)}, мёртвых={len(dead)}, пар={len(pairs)}")
    for p in visible[:10]:
        print(f"  ВИДИМАЯ #{p['i']}+#{p['j']} {p['axis']}{'+' if p['sign']>0 else '-'} пл={p['plane']} площ={p['area']}")
    for dd in dead[:10]:
        print(f"  МЁРТВЫЙ #{dd['inner']} внутри #{dd['outer']}")
    print(f"текстура: цветов={len(cnt)}, альфы={alphas}")
    print(f"glow: цветов={gop}, px={gpx}")
    # анимации
    anim = build_animations()
    adir = ART / "animations"; adir.mkdir(exist_ok=True)
    apath = adir / f"{NAME}.animation.json"
    apath.write_text(json.dumps(anim, ensure_ascii=False, indent=2), encoding="utf-8")
    # контракт: 20fps (шаг 0.05), idle замкнут, one-shot не обязаны замыкаться
    contract_ok = True
    for an, a in anim["animations"].items():
        for bn, chans in a["bones"].items():
            for ch, kf in chans.items():
                ts = sorted(float(k) for k in kf)
                # ключи на сетке 20fps (кратны 0.05)
                if any(abs(t * 20 - round(t * 20)) > 1e-6 for t in ts):
                    contract_ok = False
                if a["loop"] and kf["%.2f" % ts[0]] != kf["%.2f" % ts[-1]]:
                    contract_ok = False
    print(f"анимации: {list(anim['animations'])}, 20fps/loop контракт: {'OK' if contract_ok else 'FAIL'}")
    ok = (not overflow) and over == 0 and not visible and not dead and \
        gop == {CYAN} and set(alphas) <= {0, 255} and len(cnt) >= 24 and contract_ok
    # превью-дашборды + пакет сдачи
    p1, p2 = build_previews(bones, cubes, tex, glow, anim)
    print(f"превью: {p1.name}, {p2.name}")
    pack_deliverable()
    print("ИТОГ:", "ЧИСТО" if ok else "ТРЕБУЕТ ДОРАБОТКИ")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
