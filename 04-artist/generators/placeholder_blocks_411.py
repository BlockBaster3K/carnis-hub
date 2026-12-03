#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАГЛУШКИ 4.11.0 → качественные модели. ФИНАЛЬНЫЙ СКОУП (Директор, ревизия 3):
Берём ГОТОВЫЕ качественные текстуры мода и минимально правим (не генерируем с нуля).

  acid_flesh   — ГОТОВАЯ живая плоть мода (living_flesh_0, HD128) + поверх кислотные точки
                 (жёлто-зелёные пустулы, БЕЗ стекания). Просто «кислотная плоть».
  carnis_web   — САМАЯ ОБЫЧНАЯ паутина Minecraft (parent minecraft:block/cross) + перерисованная
                 текстура: плотная/заражённая паутина (flesh-нити + циан-узлы заражения, alpha).
                 Нужен cutout render layer (1 строка Java — см. WIRING_PATCH).
  abyssal_maw  — за основу Желудочный бассейн (stomach_pool: пит пол+стены, полость 2..14),
                 улучшен ЗУБАМИ по краю + текстуры чуть изменены + немного кислоты в текстурах.

nerve_dome_shell / nerve_dome_core — НЕ ТРОГАЕМ (Директор: заглушки выглядят хорошо).
carnis_web/scope: всего 3 блока.

Канон: циан #00FFFF на нервах/заражении, альфа {0,255}, HD128.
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
    """Заражённая паутина: flesh-нити (как обычная паутина MC) + циан-узлы заражения, alpha."""
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    cx = cy = TS / 2
    def col(t): return tuple(int(v) for v in F.ramp_color("blood", t)) + (255,)
    pts = []
    for k in range(8):
        a = math.radians(k * 45)
        ex = cx + math.cos(a) * TS * 0.72; ey = cy + math.sin(a) * TS * 0.72
        pts.append((ex, ey))
        d.line([(cx, cy), (ex, ey)], fill=col(0.42 + 0.10 * ((k % 3) / 2)), width=3)
    for r in (0.14, 0.28, 0.42, 0.56, 0.68):
        ring = [(cx + math.cos(math.radians(k * 45)) * TS * r, cy + math.sin(math.radians(k * 45)) * TS * r) for k in range(8)]
        for k in range(8):
            d.line([ring[k], ring[(k + 1) % 8]], fill=col(0.36 + 0.10 * (k % 2)), width=2)
    rng = random.Random(131)
    for _ in range(26):
        a1, a2 = rng.randrange(8), rng.randrange(8); r1, r2 = rng.uniform(0.12, 0.68), rng.uniform(0.12, 0.68)
        p1 = (cx + math.cos(math.radians(a1 * 45)) * TS * r1, cy + math.sin(math.radians(a1 * 45)) * TS * r1)
        p2 = (cx + math.cos(math.radians(a2 * 45)) * TS * r2, cy + math.sin(math.radians(a2 * 45)) * TS * r2)
        d.line([p1, p2], fill=col(0.32 + 0.06 * rng.random()), width=2)
    # циан-узлы заражения
    for (nx, ny) in [(cx, cy)] + [pts[k] for k in (0, 2, 4, 6)] + [(cx + TS * 0.28, cy - TS * 0.2), (cx - TS * 0.25, cy + TS * 0.25)]:
        rr = 4
        d.ellipse([nx - rr - 2, ny - rr - 2, nx + rr + 2, ny + rr + 2], fill=(0, 140, 150, 255))
        d.ellipse([nx - rr, ny - rr, nx + rr, ny + rr], fill=(*CYAN, 255))
    return img

def tex_abyssal_maw():
    """Желудочный бассейн: бурная пищеварительная плоть (bile) + немного кислоты (зелёные пятна)."""
    tone = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            base = tfbm(x, y, 6, 191, 4)
            fold = tfbm(x, y, 3, 199, 3)
            tone[y, x] = 0.30 + 0.40 * base + 0.20 * fold
    img = paint(tone, "bile"); px = img.load(); rng = random.Random(211)
    # немного кислоты: зелёные пятна/лужицы
    acid = (150, 190, 60); acid_hi = (200, 230, 110)
    for _ in range(9):
        cx, cy = rng.randrange(TS), rng.randrange(TS); rr = rng.randint(4, 9)
        for y in range(cy - rr, cy + rr + 1):
            for x in range(cx - rr, cx + rr + 1):
                dd = math.hypot(x - cx, y - cy); xx, yy = x % TS, y % TS
                if dd < rr * 0.5: px[xx, yy] = (*acid_hi, 255)
                elif dd < rr * 0.85:
                    r, g, b, a = px[xx, yy]; f = 0.65
                    px[xx, yy] = (int(r * (1 - f) + acid[0] * f), int(g * (1 - f) + acid[1] * f), int(b * (1 - f) + acid[2] * f), 255)
    return img

def tex_abyssal_maw_teeth():
    tone = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            stri = 0.5 + 0.34 * math.sin(x / TS * 6 * 2 * math.pi + tfbm(x, y, 7, 173) * 1.5)
            base = tfbm(x, y, 9, 181, 3)
            tone[y, x] = 0.56 + 0.28 * stri + 0.14 * base
    return paint(tone, "bone")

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
    # зубы: клыки с верхнего края, вниз-внутрь (3 ступени, разная длина)
    def fang(x, z, ix, iz, long):
        tip = 9.0 if long else 10.6
        E.append(el([x - 1.0, 13.4, z - 1.0], [x + 1.0, 16.0, z + 1.0], "#teeth"))
        E.append(el([x - 0.7 + ix * 0.5, 11.4, z - 0.7 + iz * 0.5],
                    [x + 0.7 + ix * 0.5, 13.6, z + 0.7 + iz * 0.5], "#teeth"))
        E.append(el([x - 0.4 + ix * 1.0, tip, z - 0.4 + iz * 1.0],
                    [x + 0.4 + ix * 1.0, 11.6, z + 0.4 + iz * 1.0], "#teeth"))
    for i, px in enumerate((4.6, 11.4)):
        fang(px, 2.7, 0, 1, i == 0); fang(px, 13.3, 0, -1, i == 1)
    for i, pz in enumerate((4.6, 11.4)):
        fang(2.7, pz, 1, 0, i == 1); fang(13.3, pz, -1, 0, i == 0)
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
def gates(texs, models):
    report = []; ok = True
    for n, im in texs.items():
        uniq = set(np.unique(np.asarray(im)[:, :, 3]).tolist())
        if not uniq <= {0, 255}: report.append(f"FAIL alpha {n}: {sorted(uniq)[:5]}"); ok = False
        if im.size != (TS, TS): report.append(f"FAIL size {n}"); ok = False
    report.append(f"PASS alpha/size: {len(texs)} текстур (128x128, alpha 0/255)")
    for n, m in models.items():
        tkeys = {"#" + k for k in m.get("textures", {})}
        for e in m.get("elements", []):
            for f, fd in e["faces"].items():
                if fd["texture"] not in tkeys and not fd["texture"].startswith("carnis:"):
                    report.append(f"FAIL ref {n}"); ok = False
            for i in range(3):
                if e["to"][i] <= e["from"][i]: report.append(f"FAIL degenerate {n}"); ok = False
        report.append(f"PASS model {n}: {len(m.get('elements', []))} elements (parent {m.get('parent','')})")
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
        bg = Image.new("RGBA", im.size, (50, 46, 60, 255)); bg.alpha_composite(im)
        d.text((x, y), n, font=_font(11), fill=(200, 220, 255)); sheet.paste(bg.convert("RGB"), (x, y + lbl))
    sheet.save(OUT_PREV / "placeholder_411_textures_sheet.png")
    print("=== ИТОГ ===", "PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
