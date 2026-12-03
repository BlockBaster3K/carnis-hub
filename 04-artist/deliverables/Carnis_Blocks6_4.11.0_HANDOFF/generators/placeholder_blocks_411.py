#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАГЛУШКИ 4.11.0 → качественные модели. ФИНАЛЬНЫЙ СКОУП (Директор, ревизия 3):
Берём ГОТОВЫЕ качественные текстуры мода и минимально правим (не генерируем с нуля).

  acid_flesh   — ГОТОВАЯ живая плоть мода (living_flesh_0, HD128) + поверх кислотные точки
                 (жёлто-зелёные пустулы, БЕЗ стекания). Просто «кислотная плоть».
  carnis_web   — САМАЯ ОБЫЧНАЯ паутина Minecraft: ГОТОВАЯ ванильная cobweb.png 16x16
                 (parent minecraft:block/cross) + ЧАСТИЧНАЯ перекраска (заражение с одного края,
                 белые нетронутые нити видны) + 3 циан-узла. Cutout render layer (1 строка Java).
  abyssal_maw  — за основу Желудочный бассейн: ГОТОВАЯ текстура stomach_pool_0 16x16 + минимальные
                 правки (немного кислоты) + КЛЫКИ из слоновой кости (porous_bone 16x16) по краю.

nerve_dome_shell / nerve_dome_core — НЕ ТРОГАЕМ (Директор: заглушки выглядят хорошо).
Скоуп: всего 3 блока.

Канон: циан #00FFFF на нервах/заражении, альфа {0,255}.
Размеры: acid_flesh HD128; carnis_web = ванильные 16; abyssal_maw/teeth = 16 (стиль бассейна).
"""
from __future__ import annotations
import json, sys, math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
import flesh_palette as F

TS = 128
CYAN = (0, 255, 255)
OUT_MODELS = ART / "models" / "block"
OUT_TEX = ART / "textures" / "block"
OUT_PREV = ART / "previews"
SRC = ROOT / ".scratch/v411/src411/src/main/resources/assets/carnis"
for d in (OUT_MODELS, OUT_TEX, OUT_PREV):
    d.mkdir(parents=True, exist_ok=True)

def _h(ix, iy, salt):
    h = (int(ix) * 73856093) ^ (int(iy) * 19349663) ^ (int(salt) * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

def _sm(t): return t * t * (3 - 2 * t)

def tval(x, y, P, salt):
    fx = x / TS * P; fy = y / TS * P
    xi, yi = math.floor(fx), math.floor(fy)
    u, v = _sm(fx - xi), _sm(fy - yi)
    w = lambda a, b: _h(a % P, b % P, salt)
    a, b, c, d = w(xi, yi), w(xi + 1, yi), w(xi, yi + 1), w(xi + 1, yi + 1)
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v

def tfbm(x, y, P, salt, octaves=4):
    s = 0.0; amp = 0.5; norm = 0.0; p = P
    for o in range(octaves):
        s += amp * tval(x, y, p, salt + o * 17); norm += amp
        amp *= 0.5; p *= 2
    return s / norm

def paint(tone, names, grain=2.0):
    H, W = tone.shape
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    for y in range(H):
        for x in range(W):
            r, g, b = F.ramp_color(names, float(tone[y, x]))
            gn = (_h(x, y, 7) - 0.5) * grain; t = float(tone[y, x])
            r += gn + (t - 0.5) * 1.4; g += gn * 0.8; b += gn * 0.9 - (t - 0.5) * 1.1
            tp[x, y] = (max(0, min(255, int(round(r)))), max(0, min(255, int(round(g)))),
                        max(0, min(255, int(round(b)))), 255)
    return tex

# ─────────────────────────── ТЕКСТУРЫ ───────────────────────────
def tex_acid_flesh():
    """ГОТОВАЯ живая плоть мода (living_flesh_0) + кислотные точки поверх (без стекания)."""
    base = Image.open(SRC / "textures/block/living_flesh_0.png").convert("RGBA")
    if base.size != (TS, TS): base = base.resize((TS, TS), Image.LANCZOS)
    img = base.copy(); px = img.load(); rng = random.Random(41)
    acid_core = (196, 230, 70); acid_hi = (240, 255, 170); acid_rim = (110, 140, 40)
    # кислотные точки-пустулы разного размера
    for _ in range(30):
        cx, cy = rng.randrange(TS), rng.randrange(TS); rr = rng.randint(2, 5)
        for y in range(cy - rr - 1, cy + rr + 2):
            for x in range(cx - rr - 1, cx + rr + 2):
                d = math.hypot(x - cx, y - cy); xx, yy = x % TS, y % TS
                if d < rr * 0.45: px[xx, yy] = (*acid_hi, 255)
                elif d < rr * 0.8: px[xx, yy] = (*acid_core, 255)
                elif d < rr: px[xx, yy] = (*acid_rim, 255)
    # несколько более крупных кислотных пятен
    for _ in range(5):
        cx, cy = rng.randrange(TS), rng.randrange(TS); rr = rng.randint(6, 9)
        for y in range(cy - rr - 1, cy + rr + 2):
            for x in range(cx - rr - 1, cx + rr + 2):
                d = math.hypot(x - cx, y - cy); xx, yy = x % TS, y % TS
                if d < rr * 0.5: px[xx, yy] = (*acid_core, 255)
                elif d < rr * 0.85:
                    r, g, b, a = px[xx, yy]; f = 0.6
                    px[xx, yy] = (int(r * (1 - f) + acid_core[0] * f), int(g * (1 - f) + acid_core[1] * f),
                                  int(b * (1 - f) + acid_core[2] * f), 255)
                elif d < rr: px[xx, yy] = (*acid_rim, 255)
    return img

def tex_carnis_web():
    """ВАНИЛЬНАЯ паутина Minecraft 16x16 (готовый cobweb.png) + ЧАСТИЧНАЯ перекраска.
    Белые нетронутые участки остаются видны; заражённые нити — flesh-красные, 3 циан-узла."""
    base = Image.open(ROOT / "04-artist/reference/vanilla/cobweb.png").convert("RGBA")  # 16x16
    img = base.copy(); px = img.load(); W, H = img.size
    rng = random.Random(73)
    reds = [(150, 28, 32), (176, 44, 44), (128, 20, 28), (196, 60, 52)]
    # заражение наступает с одного края (диагональ x+y), противоположные нити остаются БЕЛЫМИ
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a == 0: continue
            n = tfbm(x * 8, y * 8, 4, 501, 3)
            boundary = 14.0 + (n - 0.5) * 7.0   # шумная диагональ
            if (x + y) > boundary:
                c = reds[rng.randrange(len(reds))]
                shade = (r + g + b) / 3 / 255
                c = tuple(max(0, min(255, int(v * (0.7 + 0.5 * shade)))) for v in c)
                px[x, y] = (*c, 255)
    # циан-узлы заражения (#00FFFF) на ближайших нитях
    for (nx, ny) in [(8, 8), (5, 11), (11, 5)]:
        best = None; bd = 99
        for y in range(H):
            for x in range(W):
                if px[x, y][3] > 0:
                    dd = (x - nx) ** 2 + (y - ny) ** 2
                    if dd < bd: bd = dd; best = (x, y)
        if best: px[best] = (*CYAN, 255)
    return img

def tex_abyssal_maw():
    """ГОТОВАЯ текстура Желудочного бассейна (stomach_pool_0, 16x16) + МИНИМАЛЬНЫЕ правки:
    несколько кислотных пятен + пара тёмных «ран». Основа остаётся нетронутой."""
    base = Image.open(SRC / "textures/block/stomach_pool_0.png").convert("RGBA")  # 16x16
    img = base.copy(); px = img.load(); W, H = img.size; rng = random.Random(211)
    acid = (120, 180, 50); acid_hi = (170, 215, 80)
    for _ in range(3):   # «немножко кислоты» — мелкие пятна
        cx, cy = rng.randrange(W), rng.randrange(H); rr = rng.choice([1, 1, 1])
        for y in range(cy - rr, cy + rr + 1):
            for x in range(cx - rr, cx + rr + 1):
                if math.hypot(x - cx, y - cy) <= rr + 0.3:
                    xx, yy = x % W, y % H
                    px[xx, yy] = (*(acid_hi if (x == cx and y == cy) else acid), 255)
    for _ in range(3):
        x, y = rng.randrange(W), rng.randrange(H)
        r, g, b, a = px[x, y]; px[x, y] = (int(r * 0.6), int(g * 0.6), int(b * 0.6), 255)
    return img

def tex_abyssal_maw_teeth():
    """Кость 16x16 из ГОТОВОЙ porous_bone_block (HD мода), осветлённая до слоновой кости."""
    base = Image.open(SRC / "textures/block/porous_bone_block.png").convert("RGBA").resize((16, 16), Image.NEAREST)
    img = base.copy(); px = img.load()
    tr, tg, tb = 232, 226, 204; f = 0.45
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            px[x, y] = (int(r * (1 - f) + tr * f), int(g * (1 - f) + tg * f), int(b * (1 - f) + tb * f), 255)
    return img

TEXTURES = {
    "acid_flesh": tex_acid_flesh, "carnis_web": tex_carnis_web,
    "abyssal_maw": tex_abyssal_maw, "abyssal_maw_teeth": tex_abyssal_maw_teeth,
}

# ─────────────────────────── VANILLA-МОДЕЛИ ───────────────────────────
def el(frm, to, tex, rot=None, uv=None):
    faces = {}
    for f in ("down", "up", "north", "south", "west", "east"):
        t = tex[f] if isinstance(tex, dict) else tex
        fd = {"texture": t}
        if uv and f in uv: fd["uv"] = uv[f]
        faces[f] = fd
    e = {"from": [round(v, 3) for v in frm], "to": [round(v, 3) for v in to], "faces": faces}
    if rot: e["rotation"] = rot
    return e

def model(textures, elements, parent="minecraft:block/block"):
    return {"parent": parent, "textures": textures, "elements": elements}

def cube_all(name):
    return {"parent": "minecraft:block/cube_all", "textures": {"all": f"carnis:block/{name}"}}

def build_carnis_web():
    # самая обычная паутина Minecraft (cross = две диагональные плоскости)
    return {"parent": "minecraft:block/cross",
            "textures": {"particle": "carnis:block/carnis_web", "cross": "carnis:block/carnis_web"}}

def build_abyssal_maw():
    """Желудочный бассейн (пит) + зубы по краю. Полость 2..14 — кислота BER видна."""
    E = []; T = {"particle": "carnis:block/abyssal_maw", "flesh": "carnis:block/abyssal_maw",
                "teeth": "carnis:block/abyssal_maw_teeth"}
    # точная геометрия stomach_pool
    E.append(el([0, 0, 0], [16, 3, 16], "#flesh"))
    E.append(el([0, 3, 0], [2, 16, 16], "#flesh"))
    E.append(el([14, 3, 0], [16, 16, 16], "#flesh"))
    E.append(el([2, 3, 0], [14, 16, 2], "#flesh"))
    E.append(el([2, 3, 14], [14, 16, 16], "#flesh"))
    # КЛЫКИ: 3 на сторону (равномерно 4/8/12), свисают с края вниз-внутрь, острое сужение.
    # Слоновая кость (#teeth), ступенчатый наклон к центру полости.
    def fang(cx, cz, dx, dz, long):
        tip_y = 9.2 if long else 10.4
        # база смещена внутрь (+0.2) и вверх (+0.2): ни одна грань НЕ компланарна стене
        # (иначе z-fighting с наружной/внутренней/верхней гранью стены).
        segs = [(1.00, 0.2, 13.6, 16.2), (0.55, 0.7, 11.6, 13.8), (0.22, 1.4, tip_y, 11.8)]
        for half, shift, y0, y1 in segs:
            mx = cx + dx * shift; mz = cz + dz * shift
            E.append(el([mx - half, y0, mz - half], [mx + half, y1, mz + half], "#teeth"))
    for i, c in enumerate((4.0, 8.0, 12.0)):
        fang(c, 1.0, 0, 1, i != 1)      # северная стена
        fang(c, 15.0, 0, -1, i != 1)    # южная
        fang(1.0, c, 1, 0, i != 1)      # западная
        fang(15.0, c, -1, 0, i != 1)    # восточная
    return model(T, E)

MODELS = {
    "acid_flesh": lambda: cube_all("acid_flesh"),
    "carnis_web": build_carnis_web,
    "abyssal_maw": build_abyssal_maw,
}

# ─────────────────────────── VANILLA-ПРЕВЬЮ ───────────────────────────
def _default_uv(frm, to, face):
    x0, y0, z0 = frm; x1, y1, z1 = to
    if face in ("up", "down"): return [x0, z0, x1, z1]
    if face in ("north", "south"): return [x0, 16 - y1, x1, 16 - y0]
    return [z0, 16 - y1, z1, 16 - y0]

def render_vanilla(model_dict, tex_images, yaw=35.0, canvas=340, px=13.0):
    refs = {}
    for k, v in model_dict.get("textures", {}).items():
        if k == "particle": continue
        refs["#" + k] = v.split("/")[-1]
    names = sorted(set(refs.values()))
    if not names:
        names = sorted({v.split("/")[-1] for v in model_dict["textures"].values()})
        refs = {"#all": names[0]}
    atlas = Image.new("RGBA", (TS * len(names), TS), (0, 0, 0, 0)); off = {}
    for i, n in enumerate(names):
        atlas.paste(tex_images[n].convert("RGBA").resize((TS, TS), Image.NEAREST), (i * TS, 0)); off[n] = i * TS
    elements = model_dict.get("elements", [])
    parent = model_dict.get("parent", "")
    if not elements and "cross" in parent:
        # ванильная паутина: две диагональные плоскости (тонкие боксы для превью), rescale
        elements = [
            {"from": [0.8, 0, 7.9], "to": [15.2, 16, 8.1],
             "rotation": {"angle": 45, "axis": "y", "origin": [8, 8, 8], "rescale": True},
             "faces": {"north": {"texture": "#cross"}, "south": {"texture": "#cross"}}},
            {"from": [7.9, 0, 0.8], "to": [8.1, 16, 15.2],
             "rotation": {"angle": 45, "axis": "y", "origin": [8, 8, 8], "rescale": True},
             "faces": {"west": {"texture": "#cross"}, "east": {"texture": "#cross"}}},
        ]
    if not elements: elements = [el([0, 0, 0], [16, 16, 16], "#all")]
    bones = []; cubes = []
    for idx, e in enumerate(elements):
        frm, to = e["from"], e["to"]; size = [to[i] - frm[i] for i in range(3)]
        rot = e.get("rotation"); euler = [0, 0, 0]; pivot = [(frm[i] + to[i]) / 2 for i in range(3)]
        if rot:
            euler[{"x": 0, "y": 1, "z": 2}[rot["axis"]]] = rot["angle"]; pivot = rot.get("origin", pivot)
            if rot.get("rescale"):
                a = math.radians(rot["angle"]); s = 1 / (abs(math.cos(a)) + abs(math.sin(a)))
                frm = [pivot[i] + (frm[i] - pivot[i]) * s for i in range(3)]
                size = [sz * s for sz in size]
        bn = f"e{idx}"; bones.append({"name": bn, "parent": None, "pivot": pivot, "rotation": euler})
        uv = {}
        for f in gr.FACES:
            fd = e["faces"].get(f)
            if not fd: continue
            short = refs.get(fd["texture"], fd["texture"].split("/")[-1])
            u1, v1, u2, v2 = fd.get("uv", _default_uv(e["from"], e["to"], f))
            uv[f] = {"uv": [off[short] + u1 / 16 * TS, v1 / 16 * TS],
                     "uv_size": [(u2 - u1) / 16 * TS, (v2 - v1) / 16 * TS]}
        cubes.append({"bone": bn, "origin": frm, "size": size, "uv": uv, "inflate": 0})
    return gr.render_model(bones, cubes, atlas, yaw_deg=yaw, canvas=canvas, px_per_unit=px, gecko=False, edges=True)

# ─────────────────────────── ГЕЙТЫ ───────────────────────────
_FACE_AXIS = {"down": (1, -1), "up": (1, 1), "north": (2, -1), "south": (2, 1), "west": (0, -1), "east": (0, 1)}

def coplanar_conflicts(m):
    """Ищем z-fighting: две однонаправленные грани в одной плоскости с перекрытием.
    Повёрнутые элементы пропускаем (пасть/бассейн без rotation)."""
    planes = {}
    for ei, e in enumerate(m.get("elements", [])):
        if e.get("rotation"): continue
        f, t = e["from"], e["to"]
        for face, fd in e["faces"].items():
            ax, sign = _FACE_AXIS[face]
            coord = t[ax] if sign > 0 else f[ax]
            if ax == 1: rect = (f[0], f[2], t[0], t[2])
            elif ax == 2: rect = (f[0], f[1], t[0], t[1])
            else: rect = (f[2], f[1], t[2], t[1])
            planes.setdefault((ax, sign, round(coord, 4)), []).append((ei, face, rect))
    bad = []
    for key, lst in planes.items():
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, b = lst[i][2], lst[j][2]
                ox = min(a[2], b[2]) - max(a[0], b[0]); oy = min(a[3], b[3]) - max(a[1], b[1])
                if ox > 1e-6 and oy > 1e-6:
                    bad.append((key, lst[i][0], lst[j][0]))
    return bad

def gates(texs, models):
    report = []; ok = True
    # размеры: acid_flesh HD128; carnis_web = ванильные 16; abyssal_maw/teeth = 16 (стиль бассейна)
    want = {"acid_flesh": (TS, TS), "carnis_web": (16, 16), "abyssal_maw": (16, 16), "abyssal_maw_teeth": (16, 16)}
    for n, im in texs.items():
        uniq = set(np.unique(np.asarray(im)[:, :, 3]).tolist())
        if not uniq <= {0, 255}: report.append(f"FAIL alpha {n}: {sorted(uniq)[:5]}"); ok = False
        if im.size != want.get(n, (TS, TS)): report.append(f"FAIL size {n}: {im.size}"); ok = False
    report.append(f"PASS alpha/size: {len(texs)} текстур (acid_flesh 128²; web/maw/teeth 16²; alpha 0/255)")
    for n, m in models.items():
        tkeys = {"#" + k for k in m.get("textures", {})}
        for e in m.get("elements", []):
            for f, fd in e["faces"].items():
                if fd["texture"] not in tkeys and not fd["texture"].startswith("carnis:"):
                    report.append(f"FAIL ref {n}"); ok = False
            for i in range(3):
                if e["to"][i] <= e["from"][i]: report.append(f"FAIL degenerate {n}"); ok = False
        cc = coplanar_conflicts(m)
        if cc: report.append(f"FAIL z-fighting {n}: {len(cc)} компланарных пар, напр. {cc[:2]}"); ok = False
        report.append(f"PASS model {n}: {len(m.get('elements', []))} elements (parent {m.get('parent','')})"
                      + ("" if cc else ", z-fighting: нет"))
    for n, im in texs.items():
        a = np.asarray(im); rgb = a[:, :, :3]
        cyanish = (rgb[:, :, 0] < 80) & (rgb[:, :, 1] > 150) & (rgb[:, :, 2] > 150) & (a[:, :, 3] > 0)
        if cyanish.any():
            bad = rgb[cyanish]
            if ((bad[:, 0] != 0) | (bad[:, 1] != 255) | (bad[:, 2] != 255)).any():
                report.append(f"FAIL cyan {n}: не #00FFFF"); ok = False
    report.append("PASS cyan: заражение/нервы только #00FFFF")
    return ok, report

def _font(sz=13):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)

def before_after(name, before_img, after_img, out):
    W = 340; H = 400
    sheet = Image.new("RGB", (W * 2 + 30, H), (18, 16, 22)); d = ImageDraw.Draw(sheet)
    d.text((12, 8), f"{name} — ДО (заглушка)", font=_font(14), fill=(255, 150, 150))
    d.text((W + 24, 8), f"{name} — ПОСЛЕ", font=_font(14), fill=(150, 255, 200))
    sheet.paste(before_img.convert("RGB"), (10, 34)); sheet.paste(after_img.convert("RGB"), (W + 20, 34))
    sheet.save(out)

def load_before(name, texs):
    mp = SRC / "models/block" / f"{name}.json"
    m = json.load(open(mp)) if mp.exists() else {"textures": {"all": f"carnis:block/{name}"}}
    src_tex = {}
    for k, v in m.get("textures", {}).items():
        short = v.split("/")[-1]; p = SRC / "textures/block" / f"{short}.png"
        if p.exists(): src_tex[short] = Image.open(p).convert("RGBA")
    if "elements" not in m and "cross" not in m.get("parent", ""):
        short = m["textures"]["all"].split("/")[-1]
        src_tex[short] = Image.open(SRC / "textures/block" / f"{short}.png").convert("RGBA")
        m = {"textures": {"all": f"carnis:block/{short}"}, "elements": [el([0, 0, 0], [16, 16, 16], "#all")]}
    return render_vanilla(m, src_tex, canvas=340, px=13.0)

def main():
    print("=== Текстуры ===")
    texs = {}
    for n, fn in TEXTURES.items():
        im = fn(); texs[n] = im; im.save(OUT_TEX / f"{n}.png"); print(f"  {n}.png")
    print("=== Модели ===")
    models = {}
    for n, fn in MODELS.items():
        m = fn(); models[n] = m
        json.dump(m, open(OUT_MODELS / f"{n}.json", "w"), indent=2, ensure_ascii=False)
        print(f"  {n}.json: {len(m.get('elements', []))} elements, parent {m.get('parent','')}")
    ok, rep = gates(texs, models)
    print("=== Гейты ==="); [print("  " + l) for l in rep]
    print("=== Превью ===")
    for n in MODELS:
        before = load_before(n, texs)
        after = render_vanilla(models[n], texs, canvas=340, px=13.0)
        after.save(OUT_PREV / f"placeholder_411_{n}.png")
        before_after(n, before, after, OUT_PREV / f"placeholder_411_{n}_before_after.png")
        print(f"  {n}")
    cols = 4; cell = 128; pad = 8; lbl = 22
    rows = (len(texs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + lbl + pad) + 36), (18, 16, 22))
    d = ImageDraw.Draw(sheet); d.text((pad, 8), "4.11.0 — финальный скоуп (3 блока)", font=_font(14), fill=(240, 235, 245))
    for i, (n, im) in enumerate(texs.items()):
        r, c = divmod(i, cols); x = pad + c * (cell + pad); y = 36 + r * (cell + lbl + pad)
        disp = im.resize((cell, cell), Image.NEAREST)
        bg = Image.new("RGBA", (cell, cell), (50, 46, 60, 255)); bg.alpha_composite(disp)
        d.text((x, y), f"{n} {im.width}²", font=_font(11), fill=(200, 220, 255)); sheet.paste(bg.convert("RGB"), (x, y + lbl))
    sheet.save(OUT_PREV / "placeholder_411_textures_sheet.png")
    print("=== ИТОГ ===", "PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
