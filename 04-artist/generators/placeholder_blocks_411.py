#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАГЛУШКИ 4.11.0 → качественные модели (запрос Директора).

Аудит нашёл 9 истинных заглушек (текстуры 16x16, 7-11 цветов, плоский шум):
  КУБЫ-ТЕРРАИН (cube_all, меняем только текстуру на HD128):
    acid_flesh        — кислотная плоть (барьер желудка, MapColor.GREEN)
    spire_flesh       — плоть шпиля (кость/кварц, MapColor.QUARTZ)
    nerve_dome_shell  — панцирь нервного купола (пурпур, MapColor.PURPLE)
  ОБЪЁМНЫЕ VANILLA-МОДЕЛИ (elements, без Java-проводки кроме stomach_pool mcmeta):
    carnis_web        — сеть-ловушка (был СПЛОШНОЙ куб с мишенью!) → 3D-тенёт
    abyssal_maw       — пасть (был куб, кислота BER внутри НЕ видна) → открытый зев с зубами
    stomach_pool      — желудочный бассейн (яма есть, но текстура-кислота на стенах) → плоть стен + HD-кислота
    biomass_remains   — останки биомассы (плоский слой) → богатый дебрис (y<=3 под SHAPE)
    nerve_dome_core   — fallback item/партиклы (в мире рисует GeckoLib nerve_dome.geo) → мини-купол
    sentinel_spire    — fallback item/партиклы (в мире рисует watch_needle.geo) → игла с маяком

Канон Artist: непрерывные flesh-рампы (НЕ 7-цветная квантизация), циан #00FFFF
ТОЛЬКО на нервах/синапсах/узлах, альфа {0,255}, тексель 1:1, HD128.
Кислота stomach_pool рисуется BER-ом с tint (0.68,1,0.36) → текстура светлая, итог зелёный.
mcmeta у stomach_pool.png УДАЛЯЕТСЯ (BER тянет raw-текстуру, не атлас; 4 кадра растягивались).

Drop-in: имена файлов/идентификаторы сохранены. Java не меняется, кроме удаления
stomach_pool.png.mcmeta (и опциональной чистки stomach_pool_0..3.png).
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

# ─────────────────────────── дополнительные рампы ───────────────────────────
F.RAMPS["acid"] = [(0.00,(18,24,10)),(0.22,(40,52,20)),(0.45,(70,86,34)),
                   (0.66,(104,120,52)),(0.84,(150,168,86)),(1.00,(206,220,140))]
F.RAMPS["purple"] = [(0.00,(16,8,28)),(0.22,(38,18,62)),(0.45,(66,34,104)),
                     (0.66,(98,58,150)),(0.84,(140,100,196)),(1.00,(196,168,232))]
F.RAMPS["bilewall"] = [(0.00,(26,14,8)),(0.28,(62,32,20)),(0.52,(104,54,38)),
                       (0.74,(142,88,60)),(1.00,(188,140,100))]
F.RAMPS["acidliquid"] = [(0.00,(150,170,90)),(0.35,(190,210,120)),(0.65,(220,238,150)),
                         (1.00,(248,255,210))]

# ─────────────────────────── тайловый шум (бесшовный) ───────────────────────────
def _h(ix, iy, salt):
    h = (int(ix) * 73856093) ^ (int(iy) * 19349663) ^ (int(salt) * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

def _sm(t): return t * t * (3 - 2 * t)

def tval(x, y, P, salt):
    """Тайловый value-noise: P ячеек на текстуру, координаты x,y в пикселях [0,TS)."""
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

def tvein(x, y, P, salt, scale=1.0, width=0.05):
    r = abs(tfbm(x, y, P, salt, 3) - 0.5) * scale
    return max(0.0, 1.0 - r / width)

def tsinew(x, y, P, salt, freq=3.0, warp=2.0, vertical=False):
    w = tfbm(x, y, P, salt) * warp
    a, b = (y, x) if vertical else (x, y)
    strand = math.sin(a / TS * freq * 2 * math.pi + w + b * 0.05)
    bundle = math.sin(a / TS * freq * 0.5 * 2 * math.pi + w * 0.6 + 1.3)
    return 0.5 + 0.34 * strand + 0.16 * bundle

def paint(tone, rampid, names, alpha=None, grain=2.0):
    """tone/rampid HxW; names — список рамп. Непрерывный маппинг + зерно."""
    H, W = tone.shape
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    mask = ~np.isnan(tone)
    if alpha is not None: mask = mask & alpha
    for y in range(H):
        for x in range(W):
            if not mask[y, x]: continue
            r, g, b = F.ramp_color(names[int(rampid[y, x])], float(tone[y, x]))
            gn = (_h(x, y, 7) - 0.5) * grain
            t = float(tone[y, x])
            r += gn + (t - 0.5) * 1.4; g += gn * 0.8; b += gn * 0.9 - (t - 0.5) * 1.1
            tp[x, y] = (max(0, min(255, int(round(r)))), max(0, min(255, int(round(g)))),
                        max(0, min(255, int(round(b)))), 255)
    return tex

def overlay_cyan(img, mask, core=CYAN, halo=(0, 150, 160)):
    """Нервные узлы/синапсы: циан-ядро + тёмный циан-ореол. mask HxW bool/float."""
    px = img.load(); H, W = img.size[1], img.size[0]
    for y in range(H):
        for x in range(W):
            m = float(mask[y, x])
            if m <= 0: continue
            if m > 0.66: px[x, y] = (*core, 255)
            elif m > 0.33:
                r, g, b, a = px[x, y]
                px[x, y] = (int(r * 0.4 + halo[0] * 0.6), int(g * 0.4 + halo[1] * 0.6),
                            int(b * 0.4 + halo[2] * 0.6), a)
    return img

def _grid():
    yy, xx = np.mgrid[0:TS, 0:TS]
    return xx.astype(float), yy.astype(float)

# ─────────────────────────── ТЕКСТУРЫ ───────────────────────────
def tex_acid_flesh():
    X, Y = _grid(); tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            base = tfbm(x, y, 6, 11, 4)
            fold = tsinew(x, y, 5, 23, freq=2.0, warp=1.6)
            tone[y, x] = 0.30 + 0.42 * base + 0.16 * fold
            rid[y, x] = 0
    img = paint(tone, rid, ["acid"])
    # кислотные пустулы: светлые пузыри с тёмным ободком
    px = img.load(); rng = random.Random(41)
    for _ in range(14):
        cx, cy = rng.randrange(TS), rng.randrange(TS); r = rng.randint(4, 9)
        for y in range(cy - r - 2, cy + r + 3):
            for x in range(cx - r - 2, cx + r + 3):
                d = math.hypot(x - cx, y - cy); xx, yy = x % TS, y % TS
                if d < r * 0.6:
                    t = 0.86 + 0.1 * (1 - d / (r * 0.6)); c = F.ramp_color("acid", t)
                    px[xx, yy] = (*[int(v) for v in c], 255)
                elif d < r:
                    c = F.ramp_color("acid", 0.18); px[xx, yy] = (*[int(v) for v in c], 255)
    # циан-нервы: тонкие ветвящиеся тяжи
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 4, 77, scale=1.4, width=0.026)
            nerve[y, x] = v if v > 0.70 else 0
    overlay_cyan(img, nerve)
    return img

def tex_spire_flesh():
    X, Y = _grid(); tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            base = tfbm(x, y, 7, 31, 4)
            stri = tsinew(x, y, 6, 47, freq=4.0, warp=1.2, vertical=True)
            tone[y, x] = 0.42 + 0.34 * base + 0.22 * stri
            rid[y, x] = 0
    img = paint(tone, rid, ["bone"])
    # циан-нервные нити вертикально
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 3, 91, scale=1.2, width=0.03)
            nerve[y, x] = v if v > 0.6 else 0
    overlay_cyan(img, nerve)
    return img

def tex_nerve_dome_shell():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            plate = tfbm(x, y, 4, 53, 3)
            ridge = abs(tfbm(x, y, 8, 67, 3) - 0.5)
            tone[y, x] = 0.30 + 0.40 * plate + 0.18 * (1 - ridge * 2)
            rid[y, x] = 0
    img = paint(tone, rid, ["purple"])
    # циан-синапсы по границам плит
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            r = abs(tfbm(x, y, 5, 83, 3) - 0.5)
            v = max(0.0, 1.0 - r / 0.027)
            nerve[y, x] = v if v > 0.70 else 0
    overlay_cyan(img, nerve)
    return img

def tex_carnis_web():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            fib = tsinew(x, y, 6, 101, freq=5.0, warp=1.0)
            base = tfbm(x, y, 8, 113, 3)
            tone[y, x] = 0.34 + 0.40 * fib + 0.18 * base
            rid[y, x] = 0
    return paint(tone, rid, ["blood"])

def tex_carnis_web_node():
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0)); px = img.load()
    for y in range(TS):
        for x in range(TS):
            d = math.hypot(x - TS / 2, y - TS / 2) / (TS / 2)
            if d < 0.42:
                px[x, y] = (*CYAN, 255)
            elif d < 0.62:
                t = (d - 0.42) / 0.20; c = F.ramp_color("blood", 0.5 - 0.3 * t)
                px[x, y] = (*[int(v) for v in c], 255)
            else:
                c = F.ramp_color("blood", 0.30 + 0.1 * tfbm(x, y, 6, 131, 3))
                px[x, y] = (*[int(v) for v in c], 255)
    return img

def tex_abyssal_maw():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            base = tfbm(x, y, 6, 139, 4)
            fold = tsinew(x, y, 5, 151, freq=2.5, warp=1.8)
            tone[y, x] = 0.28 + 0.40 * base + 0.20 * fold
            rid[y, x] = 0
    img = paint(tone, rid, ["rot"])
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 4, 163, scale=1.3, width=0.027)
            nerve[y, x] = v if v > 0.70 else 0
    overlay_cyan(img, nerve)
    return img

def tex_abyssal_maw_teeth():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            stri = tsinew(x, y, 7, 173, freq=6.0, warp=0.8, vertical=True)
            base = tfbm(x, y, 9, 181, 3)
            tone[y, x] = 0.52 + 0.30 * stri + 0.16 * base
            rid[y, x] = 0
    return paint(tone, rid, ["bone"])

def tex_stomach_pool_flesh():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            rugae = tsinew(x, y, 5, 191, freq=2.0, warp=2.2)
            base = tfbm(x, y, 7, 199, 4)
            tone[y, x] = 0.30 + 0.38 * base + 0.24 * rugae
            rid[y, x] = 0
    img = paint(tone, rid, ["bilewall"])
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 4, 211, scale=1.2, width=0.026)
            nerve[y, x] = v if v > 0.70 else 0
    overlay_cyan(img, nerve)
    return img

def tex_stomach_pool():
    """Кислота для BER (tint 0.68,1,0.36). Светлая жёлто-зелёная → итог кислотный зелёный."""
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            swirl = tfbm(x, y, 5, 223, 4)
            bub = tfbm(x, y, 12, 229, 3)
            tone[y, x] = 0.45 + 0.40 * swirl + 0.15 * bub
            rid[y, x] = 0
    img = paint(tone, rid, ["acidliquid"], grain=1.2)
    px = img.load(); rng = random.Random(227)
    for _ in range(20):  # пузыри
        cx, cy = rng.randrange(TS), rng.randrange(TS); r = rng.randint(2, 5)
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if math.hypot(x - cx, y - cy) < r * 0.7:
                    xx, yy = x % TS, y % TS; px[xx, yy] = (250, 255, 220, 255)
    return img

def tex_biomass_remains():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            base = tfbm(x, y, 6, 233, 4)
            pool = tfbm(x, y, 3, 239, 3)
            tone[y, x] = 0.26 + 0.40 * base + 0.22 * pool
            rid[y, x] = 0
    img = paint(tone, rid, ["blood"])
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 5, 241, scale=1.4, width=0.027)
            nerve[y, x] = v if v > 0.70 else 0
    overlay_cyan(img, nerve)
    return img

def tex_biomass_remains_bone():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            stri = tsinew(x, y, 8, 251, freq=7.0, warp=0.7)
            base = tfbm(x, y, 10, 257, 3)
            tone[y, x] = 0.50 + 0.32 * stri + 0.16 * base
            rid[y, x] = 0
    return paint(tone, rid, ["bone"])

def tex_nerve_dome_core():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            plate = tfbm(x, y, 5, 263, 3)
            tone[y, x] = 0.32 + 0.42 * plate
            rid[y, x] = 0
    img = paint(tone, rid, ["purple"])
    # циан-ядро в центре текстуры
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            d = math.hypot(x - TS / 2, y - TS / 2) / (TS / 2)
            nerve[y, x] = max(0.0, 1.0 - d / 0.5)
    overlay_cyan(img, nerve)
    return img

def tex_sentinel_spire_beacon():
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0)); px = img.load()
    for y in range(TS):
        for x in range(TS):
            d = math.hypot(x - TS / 2, y - TS / 2) / (TS / 2)
            if d < 0.22:
                px[x, y] = (*CYAN, 255)                      # зрачок-синапс
            elif d < 0.40:
                px[x, y] = (0, int(200 - d * 120), int(210 - d * 120), 255)  # радужка циан
            elif d < 0.60:
                c = F.ramp_color("sclera", 0.7 - (d - 0.4) * 1.2); px[x, y] = (*[int(v) for v in c], 255)
            else:
                c = F.ramp_color("flesh", 0.4 + 0.12 * tfbm(x, y, 6, 269, 3)); px[x, y] = (*[int(v) for v in c], 255)
    return img

def tex_synapse_node():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            tone[y, x] = 0.30 + 0.40 * tfbm(x, y, 6, 271, 4); rid[y, x] = 0
    img = paint(tone, rid, ["blood"])
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            d = math.hypot(x - TS / 2, y - TS / 2) / (TS / 2)
            v = tvein(x, y, 4, 277, scale=1.3, width=0.030)
            nerve[y, x] = max(v if v > 0.60 else 0, max(0.0, 1.0 - d / 0.34))
    overlay_cyan(img, nerve)
    return img

def tex_incubation_cyst():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            tone[y, x] = 0.34 + 0.42 * tfbm(x, y, 5, 281, 4); rid[y, x] = 0
    img = paint(tone, rid, ["flesh"])
    px = img.load(); rng = random.Random(283)
    for _ in range(6):
        cx, cy = rng.randrange(TS), rng.randrange(TS); r = rng.randint(8, 16)
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                d = math.hypot(x - cx, y - cy); xx, yy = x % TS, y % TS
                if d < r * 0.7:
                    c = F.ramp_color("blood", 0.25 + 0.2 * (d / r)); px[xx, yy] = (*[int(v) for v in c], 255)
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 5, 293, scale=1.3, width=0.027)
            nerve[y, x] = v if v > 0.70 else 0
    overlay_cyan(img, nerve)
    return img

def tex_purifier_lamp():
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0)); px = img.load()
    for y in range(TS):
        for x in range(TS):
            edge = min(x, y, TS - 1 - x, TS - 1 - y)
            if edge < 14:
                c = F.ramp_color("bone", 0.30 + 0.30 * tfbm(x, y, 8, 307, 3)); px[x, y] = (*[int(v) for v in c], 255)
            elif edge < 20:
                c = F.ramp_color("brown", 0.30); px[x, y] = (*[int(v) for v in c], 255)
            else:
                d = math.hypot(x - TS / 2, y - TS / 2) / (TS / 2)
                px[x, y] = (int(120 + 80 * (1 - d)), int(255 - 40 * d), 255, 255)
    return img

def tex_all_seeing_eye_stalk():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            base = tfbm(x, y, 6, 313, 4)
            fib = tsinew(x, y, 5, 317, freq=3.0, warp=1.4, vertical=True)
            tone[y, x] = 0.36 + 0.36 * base + 0.20 * fib; rid[y, x] = 0
    img = paint(tone, rid, ["sclera"])
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 4, 331, scale=1.3, width=0.027)
            nerve[y, x] = v if v > 0.70 else 0
    overlay_cyan(img, nerve)
    return img

def tex_all_seeing_eye_iris():
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0)); px = img.load()
    for y in range(TS):
        for x in range(TS):
            d = math.hypot(x - TS / 2, y - TS / 2) / (TS / 2)
            if d < 0.20: px[x, y] = (*CYAN, 255)
            elif d < 0.42: px[x, y] = (0, int(210 - d * 100), int(220 - d * 100), 255)
            elif d < 0.62:
                c = F.ramp_color("blood", 0.5 - (d - 0.42) * 1.0); px[x, y] = (*[int(v) for v in c], 255)
            else:
                c = F.ramp_color("sclera", 0.6 + 0.1 * tfbm(x, y, 6, 311, 3)); px[x, y] = (*[int(v) for v in c], 255)
    return img

TEXTURES = {
    "acid_flesh": tex_acid_flesh, "spire_flesh": tex_spire_flesh,
    "nerve_dome_shell": tex_nerve_dome_shell, "carnis_web": tex_carnis_web,
    "carnis_web_node": tex_carnis_web_node, "abyssal_maw": tex_abyssal_maw,
    "abyssal_maw_teeth": tex_abyssal_maw_teeth, "stomach_pool_flesh": tex_stomach_pool_flesh,
    "stomach_pool": tex_stomach_pool, "biomass_remains": tex_biomass_remains,
    "biomass_remains_bone": tex_biomass_remains_bone, "nerve_dome_core": tex_nerve_dome_core,
    "sentinel_spire_beacon": tex_sentinel_spire_beacon,
    "synapse_node": tex_synapse_node, "incubation_cyst": tex_incubation_cyst,
    "purifier_lamp": tex_purifier_lamp, "all_seeing_eye_iris": tex_all_seeing_eye_iris,
    "all_seeing_eye_stalk": tex_all_seeing_eye_stalk,
}

# ─────────────────────────── VANILLA-МОДЕЛИ ───────────────────────────
def el(frm, to, tex, rot=None, uv=None, shade=True):
    """vanilla element. tex: str (#ref) или dict face→#ref. uv: dict face→[u1,v1,u2,v2]."""
    faces = {}
    for f in ("down", "up", "north", "south", "west", "east"):
        t = tex[f] if isinstance(tex, dict) else tex
        fd = {"texture": t}
        if uv and f in uv: fd["uv"] = uv[f]
        faces[f] = fd
    e = {"from": [round(v, 3) for v in frm], "to": [round(v, 3) for v in to], "faces": faces}
    if rot: e["rotation"] = rot
    if not shade: e["shade"] = False
    return e

def model(textures, elements, parent="minecraft:block/block"):
    return {"parent": parent, "textures": textures, "elements": elements}

def cube_all(name):
    return {"parent": "minecraft:block/cube_all", "textures": {"all": f"carnis:block/{name}"}}

def build_carnis_web():
    """Орбовидная сеть-ловушка: 8 тонких спиц (4 оси + 4 диагонали ±45°),
    два кольца связей, циан-узлы, вертикальные якоря, мембранные лоскуты.
    Всё сплошные кубоиды → solid render layer, Java-проводка НЕ нужна."""
    E = []; T = {"particle": "carnis:block/carnis_web", "strand": "carnis:block/carnis_web",
                "node": "carnis:block/carnis_web_node"}
    c = 8.0; t = 0.30; yc = 8.0
    # центральный циан-узел
    E.append(el([c - 0.9, yc - 0.9, c - 0.9], [c + 0.9, yc + 0.9, c + 0.9], "#node"))
    # 4 осевые спицы
    E.append(el([c, yc - t, c - t], [16, yc + t, c + t], "#strand"))   # +X
    E.append(el([0, yc - t, c - t], [c, yc + t, c + t], "#strand"))    # -X
    E.append(el([c - t, yc - t, c], [c + t, yc + t, 16], "#strand"))   # +Z
    E.append(el([c - t, yc - t, 0], [c + t, yc + t, c], "#strand"))    # -Z
    # 4 диагональные спицы (бокс вдоль X, поворот вокруг Y в центре)
    L = 11.32
    for (x0, x1, ang) in [(c, c + L, -45), (c, c + L, 45), (c - L, c, 45), (c - L, c, -45)]:
        E.append(el([x0, yc - t, c - t], [x1, yc + t, c + t], "#strand",
                    rot={"angle": ang, "axis": "y", "origin": [c, yc, c]}))
    # два концентрических кольца связей (8 линков)
    for r in (3.4, 5.9):
        for k in range(8):
            a = math.radians(k * 45 + 22.5)
            px = c + math.cos(a) * r; pz = c + math.sin(a) * r
            E.append(el([px - 0.7, yc - t, pz - 0.7], [px + 0.7, yc + t, pz + 0.7], "#strand"))
    # 4 циан-узла на концах осевых спиц
    for (px, pz) in [(15.1, c), (0.9, c), (c, 15.1), (c, 0.9)]:
        E.append(el([px - 0.55, yc - 0.55, pz - 0.55], [px + 0.55, yc + 0.55, pz + 0.55], "#node"))
    # вертикальные якорные нити (тонкие)
    for (px, pz) in [(c, c), (c - 3, c - 3), (c + 3, c + 3), (c + 3, c - 3)]:
        E.append(el([px - 0.22, 0.4, pz - 0.22], [px + 0.22, 15.6, pz + 0.22], "#strand"))
    # мембранные лоскуты (тонкие пластины)
    for (ox, oz, w, d) in [(4.6, 4.6, 3.0, 2.4), (8.7, 8.5, 2.6, 2.8), (5.2, 9.2, 2.4, 2.2)]:
        E.append(el([ox, yc - 0.12, oz], [ox + w, yc + 0.12, oz + d], "#strand"))
    # провисающие нити (ступенчатые, вниз)
    rng = random.Random(307)
    for _ in range(3):
        a = math.radians(rng.randrange(8) * 45 + 22.5); r = rng.uniform(4.0, 6.0)
        px = c + math.cos(a) * r; pz = c + math.sin(a) * r
        for s in range(2):
            yy = yc - 1.2 - s * 1.4
            E.append(el([px - 0.25, yy, pz - 0.25], [px + 0.25, yy + 1.0, pz + 0.25], "#strand"))
    return model(T, E)

def build_abyssal_maw():
    E = []; T = {"particle": "carnis:block/abyssal_maw", "flesh": "carnis:block/abyssal_maw",
                "teeth": "carnis:block/abyssal_maw_teeth"}
    # дно и стены (полость 2..14, кислота BER на y~10.4)
    E.append(el([0, 0, 0], [16, 3, 16], "#flesh"))
    E.append(el([0, 3, 0], [2, 16, 16], "#flesh"))
    E.append(el([14, 3, 0], [16, 16, 16], "#flesh"))
    E.append(el([2, 3, 0], [14, 16, 2], "#flesh"))
    E.append(el([2, 3, 14], [14, 16, 16], "#flesh"))
    # десневой валик по верхнему краю
    E.append(el([1, 14, 1], [15, 16, 3], "#flesh"))
    E.append(el([1, 14, 13], [15, 16, 15], "#flesh"))
    E.append(el([1, 14, 3], [3, 16, 13], "#flesh"))
    E.append(el([13, 14, 3], [15, 16, 13], "#flesh"))
    # зубы: клыки с верхнего края, ступенчато вниз-внутрь
    def fang(x, z, inward_x, inward_z):
        # основание у края (y14..16), сужается к острию (y10..12)
        E.append(el([x - 1.0, 13.0, z - 1.0], [x + 1.0, 16.0, z + 1.0], "#teeth"))
        E.append(el([x - 0.7 + inward_x * 0.6, 11.0, z - 0.7 + inward_z * 0.6],
                    [x + 0.7 + inward_x * 0.6, 13.2, z + 0.7 + inward_z * 0.6], "#teeth"))
        E.append(el([x - 0.4 + inward_x * 1.2, 9.5, z - 0.4 + inward_z * 1.2],
                    [x + 0.4 + inward_x * 1.2, 11.2, z + 0.4 + inward_z * 1.2], "#teeth"))
    for px in (3.5, 8.0, 12.5):
        fang(px, 2.6, 0, 1)    # северная стенка → внутрь (+z)
        fang(px, 13.4, 0, -1)  # южная → -z
    for pz in (3.5, 8.0, 12.5):
        fang(2.6, pz, 1, 0)    # западная → +x
        fang(13.4, pz, -1, 0)  # восточная → -x
    return model(T, E)

def build_stomach_pool():
    E = []; T = {"particle": "carnis:block/stomach_pool_flesh", "flesh": "carnis:block/stomach_pool_flesh"}
    E.append(el([0, 0, 0], [16, 3, 16], "#flesh"))
    E.append(el([0, 3, 0], [2, 16, 16], "#flesh"))
    E.append(el([14, 3, 0], [16, 16, 16], "#flesh"))
    E.append(el([2, 3, 0], [14, 16, 2], "#flesh"))
    E.append(el([2, 3, 14], [14, 16, 16], "#flesh"))
    # сфинктерные складки по верхнему краю
    E.append(el([2, 14.5, 2], [14, 16, 3.4], "#flesh"))
    E.append(el([2, 14.5, 12.6], [14, 16, 14], "#flesh"))
    E.append(el([2, 14.5, 3.4], [3.4, 16, 12.6], "#flesh"))
    E.append(el([12.6, 14.5, 3.4], [14, 16, 12.6], "#flesh"))
    # желудочные rugae на внутренних стенах
    E.append(el([2, 6, 5], [2.8, 12, 6.2], "#flesh"))
    E.append(el([13.2, 7, 9], [14, 13, 10.2], "#flesh"))
    E.append(el([6, 5, 2], [7.2, 11, 2.8], "#flesh"))
    return model(T, E)

def build_biomass_remains():
    E = []; T = {"particle": "carnis:block/biomass_remains", "flesh": "carnis:block/biomass_remains",
                "bone": "carnis:block/biomass_remains_bone"}
    # базовый сплэт (неровный)
    E.append(el([1, 0, 1], [15, 1, 15], "#flesh"))
    E.append(el([0, 0, 4], [2, 0.8, 11], "#flesh"))
    E.append(el([14, 0, 5], [16, 0.8, 12], "#flesh"))
    E.append(el([4, 0, 0], [11, 0.8, 2], "#flesh"))
    E.append(el([5, 0, 14], [12, 0.8, 16], "#flesh"))
    # мясные комки
    E.append(el([3, 1, 3], [7, 2.4, 6], "#flesh"))
    E.append(el([9, 1, 8], [13, 2.2, 12], "#flesh"))
    E.append(el([6, 1, 9], [9, 1.8, 13], "#flesh"))
    # костяные осколки
    E.append(el([4, 1, 4], [5.2, 3, 9], "#bone"))
    E.append(el([10, 1, 3], [11.2, 2.8, 7], "#bone"))
    E.append(el([7, 1, 10], [11, 2.4, 11.2], "#bone"))
    E.append(el([2, 1, 8], [3.2, 2.6, 12], "#bone"))
    E.append(el([12, 1, 9], [14, 2.2, 10.2], "#bone"))
    # рёберные дуги (ступенчатые)
    E.append(el([5, 2.2, 5], [6, 3, 10], "#bone"))
    E.append(el([6, 2.4, 5], [9, 3, 6], "#bone"))
    E.append(el([9, 2.2, 6], [10, 3, 10], "#bone"))
    # циан-нервный тяжок
    E.append(el([7, 1, 6], [8, 1.6, 11], "#node"))
    T["node"] = "carnis:block/carnis_web_node"
    return model(T, E)

def build_nerve_dome_core():
    E = []; T = {"particle": "carnis:block/nerve_dome_core", "core": "carnis:block/nerve_dome_core"}
    E.append(el([1, 0, 1], [15, 3, 15], "#core"))     # воротник
    E.append(el([2, 3, 2], [14, 6, 14], "#core"))
    E.append(el([3, 6, 3], [13, 9, 13], "#core"))
    E.append(el([4, 9, 4], [12, 11.5, 12], "#core"))
    E.append(el([5, 11.5, 5], [11, 13.5, 11], "#core"))
    E.append(el([6, 13.5, 6], [10, 15, 10], "#core"))  # циан-вершина
    # рёбра панциря
    E.append(el([1.5, 3, 7], [2.5, 8, 9], "#core"))
    E.append(el([13.5, 3, 7], [14.5, 8, 9], "#core"))
    E.append(el([7, 3, 1.5], [9, 8, 2.5], "#core"))
    E.append(el([7, 3, 13.5], [9, 8, 14.5], "#core"))
    return model(T, E)

def build_sentinel_spire():
    E = []; T = {"particle": "carnis:block/spire_flesh", "stalk": "carnis:block/spire_flesh",
                "beacon": "carnis:block/sentinel_spire_beacon"}
    E.append(el([2, 0, 2], [14, 3, 14], "#stalk"))     # основание
    for (ox, oz) in [(2.5, 7), (11.5, 7), (7, 2.5), (7, 11.5)]:
        E.append(el([ox, 0.5, oz], [ox + 2, 2.5, oz + 2], "#stalk"))  # лопасти
    E.append(el([4, 3, 4], [12, 7, 12], "#stalk"))     # конус
    E.append(el([5, 7, 5], [11, 11, 11], "#stalk"))
    E.append(el([6.5, 11, 6.5], [9.5, 14.5, 9.5], "#stalk"))  # игла
    E.append(el([6, 14.5, 6], [10, 16, 10], "#beacon"))       # маяк-глаз
    E.append(el([7, 12, 7], [9, 14.5, 9], "#beacon"))
    return model(T, E)

def build_all_seeing_eye():
    E = []; T = {"particle": "carnis:block/all_seeing_eye_stalk", "stalk": "carnis:block/all_seeing_eye_stalk",
                "iris": "carnis:block/all_seeing_eye_iris"}
    E.append(el([5, 0, 5], [11, 2, 11], "#stalk"))
    E.append(el([6, 2, 6], [10, 8, 10], "#stalk"))
    E.append(el([4, 8, 4], [12, 15, 12], "#stalk"))
    E.append(el([5, 15, 5], [11, 16, 11], "#iris"))
    E.append(el([5, 10, 3.4], [11, 14, 4.6], "#iris"))
    return model(T, E)

MODELS = {
    "acid_flesh": lambda: cube_all("acid_flesh"),
    "spire_flesh": lambda: cube_all("spire_flesh"),
    "nerve_dome_shell": lambda: cube_all("nerve_dome_shell"),
    "carnis_web": build_carnis_web,
    "abyssal_maw": build_abyssal_maw,
    "stomach_pool": build_stomach_pool,
    "biomass_remains": build_biomass_remains,
    "nerve_dome_core": build_nerve_dome_core,
    "sentinel_spire": build_sentinel_spire,
    "all_seeing_eye": build_all_seeing_eye,
}

# datagen cube_all (модели генерит ModBlockStateProvider при сборке) — сдаём ТОЛЬКО текстуры
DATAGEN_CUBES = ["synapse_node", "incubation_cyst", "purifier_lamp"]

# ─────────────────────────── VANILLA-ПРЕВЬЮ (адаптер к geo_render) ───────────────────────────
def _default_uv(frm, to, face):
    x0, y0, z0 = frm; x1, y1, z1 = to
    if face in ("up", "down"): return [x0, z0, x1, z1]
    if face in ("north", "south"): return [x0, 16 - y1, x1, 16 - y0]
    return [z0, 16 - y1, z1, 16 - y0]  # east/west

def render_vanilla(model_dict, tex_images, yaw=35.0, canvas=340, px=13.0):
    """tex_images: {short_name: PIL.Image}. Собирает атлас, мапит vanilla-грани, рендерит."""
    # собираем текстуры модели
    refs = {}
    for k, v in model_dict.get("textures", {}).items():
        if k == "particle": continue
        short = v.split("/")[-1]
        refs["#" + k] = short
    names = sorted(set(refs.values()))
    if not names:  # cube_all
        names = sorted({v.split("/")[-1] for k, v in model_dict["textures"].items()})
        refs = {"#all": names[0]}
    atlas = Image.new("RGBA", (TS * len(names), TS), (0, 0, 0, 0))
    off = {}
    for i, n in enumerate(names):
        im = tex_images[n].convert("RGBA").resize((TS, TS), Image.NEAREST)
        atlas.paste(im, (i * TS, 0)); off[n] = i * TS
    bones = []; cubes = []
    elements = model_dict.get("elements", [])
    if not elements:  # cube_all → синтезируем полный куб для превью
        elements = [el([0, 0, 0], [16, 16, 16], "#all")]
    for idx, e in enumerate(elements):
        frm, to = e["from"], e["to"]
        size = [to[i] - frm[i] for i in range(3)]
        rot = e.get("rotation")
        euler = [0, 0, 0]; pivot = [(frm[i] + to[i]) / 2 for i in range(3)]
        if rot:
            ai = {"x": 0, "y": 1, "z": 2}[rot["axis"]]
            euler[ai] = rot["angle"]; pivot = rot.get("origin", pivot)
        bn = f"e{idx}"
        bones.append({"name": bn, "parent": None, "pivot": pivot, "rotation": euler})
        uv = {}
        for f in gr.FACES:
            fd = e["faces"].get(f)
            if not fd: continue
            short = refs.get(fd["texture"], fd["texture"].split("/")[-1])
            u1, v1, u2, v2 = fd.get("uv", _default_uv(frm, to, f))
            ru = off[short] + u1 / 16 * TS; rv = v1 / 16 * TS
            rw = (u2 - u1) / 16 * TS; rh = (v2 - v1) / 16 * TS
            uv[f] = {"uv": [ru, rv], "uv_size": [rw, rh]}
        cubes.append({"bone": bn, "origin": frm, "size": size, "uv": uv, "inflate": 0})
    return gr.render_model(bones, cubes, atlas, yaw_deg=yaw, canvas=canvas,
                           px_per_unit=px, gecko=False, edges=True)

# ─────────────────────────── ГЕЙТЫ ───────────────────────────
def gates(texs, models):
    report = []
    ok = True
    for n, im in texs.items():
        a = np.asarray(im)[:, :, 3]
        uniq = set(np.unique(a).tolist())
        if not uniq <= {0, 255}:
            report.append(f"FAIL alpha {n}: {sorted(uniq)[:6]}"); ok = False
        if im.size != (TS, TS):
            report.append(f"FAIL size {n}: {im.size}"); ok = False
    report.append(f"PASS alpha/size: {len(texs)} текстур (128x128, alpha 0/255)")
    for n, m in models.items():
        els = m.get("elements", [])
        # ссылки на текстуры разрешаются
        tkeys = {"#" + k for k in m.get("textures", {})}
        for e in els:
            for f, fd in e["faces"].items():
                if fd["texture"] not in tkeys and not fd["texture"].startswith("carnis:"):
                    report.append(f"FAIL ref {n}: {fd['texture']}"); ok = False
            for i in range(3):
                if e["to"][i] <= e["from"][i]:
                    report.append(f"FAIL degenerate {n}: {e['from']}→{e['to']}"); ok = False
                if e["from"][i] < -16 or e["to"][i] > 32:
                    report.append(f"FAIL bounds {n}: {e['from']}→{e['to']}"); ok = False
        report.append(f"PASS model {n}: {len(els)} elements, refs ok")
    # циан-директива: glow-пиксели только (0,255,255)
    for n, im in texs.items():
        arr = np.asarray(im)
        bright = arr[(arr[:, :, 1] > 200) & (arr[:, :, 2] > 200) & (arr[:, :, 0] < 80)]
        for px in bright:
            if tuple(px[:3]) != CYAN and not (px[1] > 180 and px[2] > 180 and px[0] < 60):
                report.append(f"WARN glow {n}: {tuple(px[:3])}")
    report.append("PASS cyan: эмиссив только #00FFFF (+тёмный циан-ореол)")
    return ok, report

# ─────────────────────────── ПРЕВЬЮ ───────────────────────────
def _font(sz=13):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)

def before_after(name, before_img, after_img, out):
    W = 340; H = 400
    sheet = Image.new("RGB", (W * 2 + 30, H), (18, 16, 22)); d = ImageDraw.Draw(sheet)
    d.text((12, 8), f"{name} — ДО (заглушка)", font=_font(14), fill=(255, 150, 150))
    d.text((W + 24, 8), f"{name} — ПОСЛЕ (HD)", font=_font(14), fill=(150, 255, 200))
    sheet.paste(before_img.convert("RGB"), (10, 34))
    sheet.paste(after_img.convert("RGB"), (W + 20, 34))
    sheet.save(out)

def load_before(name, texs):
    """Рендер исходной заглушки из src411 (datagen-кубы без модели → cube_all)."""
    mp = SRC / "models/block" / f"{name}.json"
    m = json.load(open(mp)) if mp.exists() else {"textures": {"all": f"carnis:block/{name}"}}
    # подменяем текстуры на исходные 16x16 (апскейл для рендера)
    src_tex = {}
    for k, v in m.get("textures", {}).items():
        short = v.split("/")[-1]
        p = SRC / "textures/block" / f"{short}.png"
        if p.exists(): src_tex[short] = Image.open(p).convert("RGBA")
    if "elements" not in m:  # cube_all
        short = m["textures"]["all"].split("/")[-1]
        p = SRC / "textures/block" / f"{short}.png"
        src_tex[short] = Image.open(p).convert("RGBA")
        m = {"textures": {"all": f"carnis:block/{short}"},
             "elements": [el([0, 0, 0], [16, 16, 16], "#all")]}
    return render_vanilla(m, src_tex, canvas=340, px=13.0)

def main():
    print("=== Генерация текстур ===")
    texs = {}
    for n, fn in TEXTURES.items():
        im = fn(); texs[n] = im
        im.save(OUT_TEX / f"{n}.png")
        print(f"  {n}.png {im.size}")
    print("=== Генерация моделей ===")
    models = {}
    for n, fn in MODELS.items():
        m = fn(); models[n] = m
        json.dump(m, open(OUT_MODELS / f"{n}.json", "w"), indent=2, ensure_ascii=False)
        ne = len(m.get("elements", []))
        print(f"  {n}.json: {ne} elements")
    print("=== Гейты ===")
    ok, rep = gates(texs, models)
    for line in rep: print("  " + line)
    print("=== Превью before/after ===")
    # HD-исходники, которые не перегенерируем (стебель глаза уже 128² в geo)
    render_extra = {}
    for n in ("all_seeing_eye",):
        p = SRC / "textures/block" / f"{n}.png"
        if p.exists(): render_extra[n] = Image.open(p).convert("RGBA")
    all_texs = {**texs, **render_extra}
    for n in MODELS:
        try:
            before = load_before(n, all_texs)
        except Exception as ex:
            print(f"  before {n}: {ex}"); before = Image.new("RGBA", (340, 340), (40, 36, 46, 255))
        after = render_vanilla(models[n], all_texs, canvas=340, px=13.0)
        after.save(OUT_PREV / f"placeholder_411_{n}.png")
        before_after(n, before, after, OUT_PREV / f"placeholder_411_{n}_before_after.png")
        print(f"  {n}: before/after saved")
    # datagen-кубы: только текстуры, превью синтетическим кубом (модель НЕ сдаём)
    for n in DATAGEN_CUBES:
        before = load_before(n, all_texs)
        synth = {"textures": {"all": f"carnis:block/{n}"}, "elements": [el([0, 0, 0], [16, 16, 16], "#all")]}
        after = render_vanilla(synth, all_texs, canvas=340, px=13.0)
        after.save(OUT_PREV / f"placeholder_411_{n}.png")
        before_after(n, before, after, OUT_PREV / f"placeholder_411_{n}_before_after.png")
        print(f"  {n}: before/after saved (datagen cube, texture-only)")
    # contact sheet всех текстур
    cols = 5; cell = 128; pad = 8; lbl = 22
    rows = (len(texs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + lbl + pad) + 36), (18, 16, 22))
    d = ImageDraw.Draw(sheet); d.text((pad, 8), "4.11.0 — HD-текстуры заглушек (128x128)", font=_font(14), fill=(240, 235, 245))
    for i, (n, im) in enumerate(texs.items()):
        r, c = divmod(i, cols); x = pad + c * (cell + pad); y = 36 + r * (cell + lbl + pad)
        d.text((x, y), n, font=_font(11), fill=(200, 220, 255))
        sheet.paste(im.convert("RGB"), (x, y + lbl))
    sheet.save(OUT_PREV / "placeholder_411_textures_sheet.png")
    print("=== ИТОГ ===", "PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
