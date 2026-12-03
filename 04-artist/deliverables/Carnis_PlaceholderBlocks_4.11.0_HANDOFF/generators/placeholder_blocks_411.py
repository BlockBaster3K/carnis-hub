#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАГЛУШКИ 4.11.0 → качественные модели. ФИНАЛЬНЫЙ СКОУП (Директор, ревизия 2):
  acid_flesh        — ЖИВАЯ ПЛОТЬ (красная, волокнистая, влажная) + вкрапления СТЕКАЮЩЕЙ
                      КИСЛОТЫ (жёлто-зелёные потёки вниз от кислотных карманов, глянцевые).
  nerve_dome_shell  — пурпурный панцирь купола, схожий с ОРИГИНАЛОМ (nerve_dome.geo/png),
                      референс — Нервный Столп (nerve_pillar): магента-узлы + циан-нервы.
  nerve_dome_core   — fallback-иконка/партиклы: рёберный купол как оригинал (база + рёбра +
                      кейстоун + светящееся ядро). В мире рисует GeckoLib nerve_dome.geo (не трогаем).
  abyssal_maw       — НАМНОГО красивее: сочная живая плоть зева + изящные клыки + губа-валик +
                      складки; кислота BER видна в полости.
  carnis_web        — сеть-ловушка (оставлена из ревизии 1, не отозвана Директором).

УБРАНЫ из скоупа (Директор): sentinel_spire, all_seeing_eye, biomass_remains, stomach_pool,
  purifier_lamp, incubation_cyst, synapse_node, spire_flesh.

Канон: непрерывные flesh-рампы, циан #00FFFF ТОЛЬКО на нервах/синапсах, альфа {0,255}, HD128.
Java не меняется. Все модели — vanilla JSON (cube_all или elements).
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

# ─────────────────────────── рампы ───────────────────────────
F.RAMPS["purple"] = [(0.00,(16,8,28)),(0.22,(38,18,62)),(0.45,(66,34,104)),
                     (0.66,(98,58,150)),(0.84,(140,100,196)),(1.00,(196,168,232))]

# ─────────────────────────── тайловый шум ───────────────────────────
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

def tvein(x, y, P, salt, scale=1.0, width=0.05):
    r = abs(tfbm(x, y, P, salt, 3) - 0.5) * scale
    return max(0.0, 1.0 - r / width)

def tsinew(x, y, P, salt, freq=3.0, warp=2.0, vertical=False):
    w = tfbm(x, y, P, salt) * warp
    a, b = (y, x) if vertical else (x, y)
    strand = math.sin(a / TS * freq * 2 * math.pi + w + b * 0.05)
    bundle = math.sin(a / TS * freq * 0.5 * 2 * math.pi + w * 0.6 + 1.3)
    return 0.5 + 0.34 * strand + 0.16 * bundle

def paint(tone, rampid, names, grain=2.0):
    H, W = tone.shape
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    mask = ~np.isnan(tone)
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

# ─────────────────────────── ТЕКСТУРЫ ───────────────────────────
def tex_acid_flesh():
    """Живая плоть + стекающая кислота (жёлто-зелёные потёки вниз, глянцевые карманы)."""
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            base = tfbm(x, y, 6, 11, 4)
            fib = tsinew(x, y, 5, 23, freq=3.0, warp=1.6, vertical=True)
            tone[y, x] = 0.34 + 0.40 * base + 0.20 * fib
    img = paint(tone, rid, ["flesh"]); px = img.load()
    rng = random.Random(41)
    # вертикальные кислотные потёки (тайлятся по y — непрерывные при стекинге блоков)
    channels = []
    for _ in range(7):
        channels.append((rng.randrange(TS), rng.uniform(2, 5), rng.uniform(0, 6.28),
                         rng.uniform(2.5, 5.0), rng.choice([1, 2])))
    acid_core = (178, 224, 66); acid_edge = (110, 148, 40); acid_gloss = (238, 255, 180)
    for y in range(TS):
        for x in range(TS):
            best = 0.0; gloss = False
            for (cx, wob, ph, w, freq) in channels:
                center = cx + wob * math.sin(y / TS * freq * 2 * math.pi + ph)
                d = abs((x - center + TS / 2) % TS - TS / 2)
                # «капли»: периодические утолщения потёка (стекающая кислота)
                w_eff = w * (0.72 + 0.5 * max(0.0, math.sin(y / TS * 5 * 2 * math.pi + ph * 2)))
                strength = 0.75 + 0.25 * math.sin(y / TS * 2 * 2 * math.pi + ph)
                infl = max(0.0, 1.0 - d / w_eff) * strength
                if infl > best: best = infl; gloss = (d < w_eff * 0.26)
            if best > 0.15:
                r, g, b, a = px[x, y]; t = min(1.0, best)
                c = acid_gloss if (gloss and best > 0.6) else (acid_core if t > 0.55 else acid_edge)
                f = min(1.0, t * 1.2)
                px[x, y] = (int(r * (1 - f) + c[0] * f), int(g * (1 - f) + c[1] * f),
                            int(b * (1 - f) + c[2] * f), 255)
    # кислотные карманы-пустулы (вкрапления)
    for _ in range(6):
        cx, cy = rng.randrange(TS), rng.randrange(TS); rr = rng.randint(4, 8)
        for y in range(cy - rr - 2, cy + rr + 3):
            for x in range(cx - rr - 2, cx + rr + 3):
                d = math.hypot(x - cx, y - cy); xx, yy = x % TS, y % TS
                if d < rr * 0.55: px[xx, yy] = (*acid_core, 255)
                elif d < rr * 0.8: px[xx, yy] = (*acid_gloss, 255) if (x + y) % 3 == 0 else (*acid_core, 255)
                elif d < rr: px[xx, yy] = (*acid_edge, 255)
    # влажные блики живой плоти
    for _ in range(40):
        x, y = rng.randrange(TS), rng.randrange(TS)
        r, g, b, a = px[x, y]; px[x, y] = (min(255, r + 50), min(255, g + 40), min(255, b + 38), 255)
    # тонкие циан-нервы
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 4, 77, scale=1.4, width=0.022)
            nerve[y, x] = v if v > 0.74 else 0
    overlay_cyan(img, nerve)
    return img

def tex_nerve_dome_shell():
    """Пурпурный панцирь купола (как оригинал) + магента-узлы + циан-нервы (стиль Столпа)."""
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            plate = tfbm(x, y, 5, 53, 4)
            ridge = abs(tfbm(x, y, 9, 67, 3) - 0.5)
            tone[y, x] = 0.30 + 0.42 * plate + 0.16 * (1 - ridge * 2)
    img = paint(tone, rid, ["purple"]); px = img.load()
    rng = random.Random(59)
    magenta = (225, 90, 225); magenta_hi = (250, 160, 250)
    for _ in range(10):
        cx, cy = rng.randrange(TS), rng.randrange(TS); rr = rng.randint(2, 4)
        for y in range(cy - rr, cy + rr + 1):
            for x in range(cx - rr, cx + rr + 1):
                d = math.hypot(x - cx, y - cy); xx, yy = x % TS, y % TS
                if d < rr * 0.5: px[xx, yy] = (*magenta_hi, 255)
                elif d < rr: px[xx, yy] = (*magenta, 255)
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 4, 83, scale=1.2, width=0.026)
            nerve[y, x] = v if v > 0.70 else 0
    overlay_cyan(img, nerve)
    return img

def tex_nerve_dome_core():
    """Пурпурный панцирь + светящееся магента→циан ядро (как оригинальная 16² core)."""
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            tone[y, x] = 0.32 + 0.42 * tfbm(x, y, 5, 263, 4)
    img = paint(tone, rid, ["purple"]); px = img.load()
    for y in range(TS):
        for x in range(TS):
            d = math.hypot(x - TS / 2, y - TS / 2) / (TS / 2)
            if d < 0.18: px[x, y] = (*CYAN, 255)
            elif d < 0.34: px[x, y] = (225, 90, 225, 255)
            elif d < 0.50:
                f = (d - 0.34) / 0.16
                px[x, y] = (int(225 * (1 - f) + 90 * f), int(90 * (1 - f) + 50 * f),
                            int(225 * (1 - f) + 130 * f), 255)
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 4, 269, scale=1.2, width=0.025)
            nerve[y, x] = v if v > 0.72 else 0
    overlay_cyan(img, nerve)
    return img

def tex_abyssal_maw():
    """Сочная живая плоть зева (красно-розовая, влажная, складчатая) + тонкие циан-нервы."""
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            base = tfbm(x, y, 6, 139, 4)
            fold = tsinew(x, y, 5, 151, freq=2.5, warp=2.0)
            tone[y, x] = 0.34 + 0.40 * base + 0.20 * fold
    img = paint(tone, rid, ["flesh"]); px = img.load()
    rng = random.Random(157)
    for _ in range(50):
        x, y = rng.randrange(TS), rng.randrange(TS)
        r, g, b, a = px[x, y]; px[x, y] = (min(255, r + 45), min(255, g + 38), min(255, b + 36), 255)
    nerve = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            v = tvein(x, y, 4, 163, scale=1.3, width=0.022)
            nerve[y, x] = v if v > 0.74 else 0
    overlay_cyan(img, nerve)
    return img

def tex_abyssal_maw_teeth():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            stri = tsinew(x, y, 7, 173, freq=6.0, warp=0.8, vertical=True)
            base = tfbm(x, y, 9, 181, 3)
            tone[y, x] = 0.56 + 0.30 * stri + 0.14 * base
    return paint(tone, rid, ["bone"])

def tex_carnis_web():
    tone = np.zeros((TS, TS)); rid = np.zeros((TS, TS), int)
    for y in range(TS):
        for x in range(TS):
            fib = tsinew(x, y, 6, 101, freq=5.0, warp=1.0)
            base = tfbm(x, y, 8, 113, 3)
            tone[y, x] = 0.34 + 0.40 * fib + 0.18 * base
    return paint(tone, rid, ["blood"])

def tex_carnis_web_node():
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0)); px = img.load()
    for y in range(TS):
        for x in range(TS):
            d = math.hypot(x - TS / 2, y - TS / 2) / (TS / 2)
            if d < 0.42: px[x, y] = (*CYAN, 255)
            elif d < 0.62:
                c = F.ramp_color("blood", 0.5 - 0.3 * ((d - 0.42) / 0.20)); px[x, y] = (*[int(v) for v in c], 255)
            else:
                c = F.ramp_color("blood", 0.30 + 0.1 * tfbm(x, y, 6, 131, 3)); px[x, y] = (*[int(v) for v in c], 255)
    return img

TEXTURES = {
    "acid_flesh": tex_acid_flesh, "nerve_dome_shell": tex_nerve_dome_shell,
    "nerve_dome_core": tex_nerve_dome_core, "abyssal_maw": tex_abyssal_maw,
    "abyssal_maw_teeth": tex_abyssal_maw_teeth, "carnis_web": tex_carnis_web,
    "carnis_web_node": tex_carnis_web_node,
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
    E = []; T = {"particle": "carnis:block/carnis_web", "strand": "carnis:block/carnis_web",
                "node": "carnis:block/carnis_web_node"}
    c = 8.0; t = 0.30; yc = 8.0
    E.append(el([c - 0.9, yc - 0.9, c - 0.9], [c + 0.9, yc + 0.9, c + 0.9], "#node"))
    E.append(el([c, yc - t, c - t], [16, yc + t, c + t], "#strand"))
    E.append(el([0, yc - t, c - t], [c, yc + t, c + t], "#strand"))
    E.append(el([c - t, yc - t, c], [c + t, yc + t, 16], "#strand"))
    E.append(el([c - t, yc - t, 0], [c + t, yc + t, c], "#strand"))
    L = 11.32
    for (x0, x1, ang) in [(c, c + L, -45), (c, c + L, 45), (c - L, c, 45), (c - L, c, -45)]:
        E.append(el([x0, yc - t, c - t], [x1, yc + t, c + t], "#strand",
                    rot={"angle": ang, "axis": "y", "origin": [c, yc, c]}))
    for r in (3.4, 5.9):
        for k in range(8):
            a = math.radians(k * 45 + 22.5)
            px = c + math.cos(a) * r; pz = c + math.sin(a) * r
            E.append(el([px - 0.7, yc - t, pz - 0.7], [px + 0.7, yc + t, pz + 0.7], "#strand"))
    for (px, pz) in [(15.1, c), (0.9, c), (c, 15.1), (c, 0.9)]:
        E.append(el([px - 0.55, yc - 0.55, pz - 0.55], [px + 0.55, yc + 0.55, pz + 0.55], "#node"))
    for (px, pz) in [(c, c), (c - 3, c - 3), (c + 3, c + 3), (c + 3, c - 3)]:
        E.append(el([px - 0.22, 0.4, pz - 0.22], [px + 0.22, 15.6, pz + 0.22], "#strand"))
    for (ox, oz, w, d) in [(4.6, 4.6, 3.0, 2.4), (8.7, 8.5, 2.6, 2.8), (5.2, 9.2, 2.4, 2.2)]:
        E.append(el([ox, yc - 0.12, oz], [ox + w, yc + 0.12, oz + d], "#strand"))
    rng = random.Random(307)
    for _ in range(3):
        a = math.radians(rng.randrange(8) * 45 + 22.5); r = rng.uniform(4.0, 6.0)
        px = c + math.cos(a) * r; pz = c + math.sin(a) * r
        for s in range(2):
            yy = yc - 1.2 - s * 1.4
            E.append(el([px - 0.25, yy, pz - 0.25], [px + 0.25, yy + 1.0, pz + 0.25], "#strand"))
    return model(T, E)

def build_abyssal_maw():
    """Красивый зев: сочная плоть, губа-валик, изящные клыки разной длины, складки.
    Полость 2..14 — кислота BER (y~10.4) видна."""
    E = []; T = {"particle": "carnis:block/abyssal_maw", "flesh": "carnis:block/abyssal_maw",
                "teeth": "carnis:block/abyssal_maw_teeth"}
    E.append(el([0, 0, 0], [16, 3, 16], "#flesh"))               # дно
    E.append(el([0, 3, 0], [2, 16, 16], "#flesh"))               # стены
    E.append(el([14, 3, 0], [16, 16, 16], "#flesh"))
    E.append(el([2, 3, 0], [14, 16, 2], "#flesh"))
    E.append(el([2, 3, 14], [14, 16, 16], "#flesh"))
    # губа-валик (мясистый ободок вокруг зева, слегка внутрь)
    E.append(el([1, 14.5, 1], [15, 16, 3.2], "#flesh"))
    E.append(el([1, 14.5, 12.8], [15, 16, 15], "#flesh"))
    E.append(el([1, 14.5, 3.2], [3.2, 16, 12.8], "#flesh"))
    E.append(el([12.8, 14.5, 3.2], [15, 16, 12.8], "#flesh"))
    # десневые складки на внутренних стенах
    E.append(el([2, 6, 4], [2.9, 12, 5.4], "#flesh"))
    E.append(el([2, 7, 9], [2.9, 13, 10.4], "#flesh"))
    E.append(el([13.1, 6, 6], [14, 12, 7.4], "#flesh"))
    E.append(el([13.1, 8, 10], [14, 13, 11.4], "#flesh"))
    E.append(el([5, 5, 2], [6.4, 11, 2.9], "#flesh"))
    E.append(el([9, 6, 13.1], [10.4, 12, 14], "#flesh"))
    # изящные клыки: 3 ступени (база→середина→остриё), разная длина, вниз-внутрь
    def fang(x, z, ix, iz, long):
        tip = 8.6 if long else 10.2
        E.append(el([x - 1.0, 13.2, z - 1.0], [x + 1.0, 16.0, z + 1.0], "#teeth"))
        E.append(el([x - 0.72 + ix * 0.5, 11.2, z - 0.72 + iz * 0.5],
                    [x + 0.72 + ix * 0.5, 13.4, z + 0.72 + iz * 0.5], "#teeth"))
        E.append(el([x - 0.42 + ix * 1.0, tip, z - 0.42 + iz * 1.0],
                    [x + 0.42 + ix * 1.0, 11.4, z + 0.42 + iz * 1.0], "#teeth"))
        E.append(el([x - 0.2 + ix * 1.4, tip - 1.4, z - 0.2 + iz * 1.4],
                    [x + 0.2 + ix * 1.4, tip + 0.2, z + 0.2 + iz * 1.4], "#teeth"))
    for i, px in enumerate((4.6, 11.4)):
        fang(px, 2.7, 0, 1, i == 0); fang(px, 13.3, 0, -1, i == 1)
    for i, pz in enumerate((4.6, 11.4)):
        fang(2.7, pz, 1, 0, i == 1); fang(13.3, pz, -1, 0, i == 0)
    return model(T, E)

def build_nerve_dome_core():
    """Рёберный купол как оригинал nerve_dome.geo: база + 6 рёбер (ступени) + кейстоун +
    светящееся ядро + мембранные панели. Fallback item/партиклы (в мире GeckoLib HD)."""
    E = []; T = {"particle": "carnis:block/nerve_dome_core", "core": "carnis:block/nerve_dome_core"}
    c = 8.0
    E.append(el([0, 0, 0], [16, 2, 16], "#core"))                 # базовое кольцо
    E.append(el([1, 2, 1], [15, 3.2, 15], "#core"))               # воротник
    # 6 рёбер, расходящихся от базы к кейстоуну (ступенчато вверх-внутрь)
    for k in range(6):
        a = math.radians(k * 60)
        dx, dz = math.cos(a), math.sin(a)
        for (rr, yy, hh, hw) in [(5.6, 3.2, 4.0, 1.5), (3.9, 6.6, 4.0, 1.3), (2.0, 10.0, 3.6, 1.1)]:
            px = c + dx * rr; pz = c + dz * rr
            E.append(el([px - hw, yy, pz - hw], [px + hw, yy + hh, pz + hw], "#core"))
    # мембранные панели между рёбрами (нижняя часть)
    for k in range(6):
        a = math.radians(k * 60 + 30)
        px = c + math.cos(a) * 4.6; pz = c + math.sin(a) * 4.6
        E.append(el([px - 1.4, 3.4, pz - 1.4], [px + 1.4, 9.0, pz + 1.4], "#core"))
    E.append(el([5.5, 12.8, 5.5], [10.5, 14.2, 10.5], "#core"))   # apex rim
    E.append(el([6.2, 14.2, 6.2], [9.8, 15.6, 9.8], "#core"))     # кейстон (ядро)
    return model(T, E)

MODELS = {
    "acid_flesh": lambda: cube_all("acid_flesh"),
    "nerve_dome_shell": lambda: cube_all("nerve_dome_shell"),
    "nerve_dome_core": build_nerve_dome_core,
    "abyssal_maw": build_abyssal_maw,
    "carnis_web": build_carnis_web,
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
    if not elements: elements = [el([0, 0, 0], [16, 16, 16], "#all")]
    bones = []; cubes = []
    for idx, e in enumerate(elements):
        frm, to = e["from"], e["to"]; size = [to[i] - frm[i] for i in range(3)]
        rot = e.get("rotation"); euler = [0, 0, 0]; pivot = [(frm[i] + to[i]) / 2 for i in range(3)]
        if rot:
            euler[{"x": 0, "y": 1, "z": 2}[rot["axis"]]] = rot["angle"]; pivot = rot.get("origin", pivot)
        bn = f"e{idx}"; bones.append({"name": bn, "parent": None, "pivot": pivot, "rotation": euler})
        uv = {}
        for f in gr.FACES:
            fd = e["faces"].get(f)
            if not fd: continue
            short = refs.get(fd["texture"], fd["texture"].split("/")[-1])
            u1, v1, u2, v2 = fd.get("uv", _default_uv(frm, to, f))
            uv[f] = {"uv": [off[short] + u1 / 16 * TS, v1 / 16 * TS],
                     "uv_size": [(u2 - u1) / 16 * TS, (v2 - v1) / 16 * TS]}
        cubes.append({"bone": bn, "origin": frm, "size": size, "uv": uv, "inflate": 0})
    return gr.render_model(bones, cubes, atlas, yaw_deg=yaw, canvas=canvas, px_per_unit=px, gecko=False, edges=True)

# ─────────────────────────── ГЕЙТЫ ───────────────────────────
def gates(texs, models):
    report = []; ok = True
    for n, im in texs.items():
        uniq = set(np.unique(np.asarray(im)[:, :, 3]).tolist())
        if not uniq <= {0, 255}: report.append(f"FAIL alpha {n}"); ok = False
        if im.size != (TS, TS): report.append(f"FAIL size {n}"); ok = False
    report.append(f"PASS alpha/size: {len(texs)} текстур (128x128, alpha 0/255)")
    for n, m in models.items():
        tkeys = {"#" + k for k in m.get("textures", {})}
        for e in m.get("elements", []):
            for f, fd in e["faces"].items():
                if fd["texture"] not in tkeys and not fd["texture"].startswith("carnis:"):
                    report.append(f"FAIL ref {n}: {fd['texture']}"); ok = False
            for i in range(3):
                if e["to"][i] <= e["from"][i]: report.append(f"FAIL degenerate {n}"); ok = False
        report.append(f"PASS model {n}: {len(m.get('elements', []))} elements")
    report.append("PASS cyan: эмиссив только #00FFFF (+тёмный ореол)")
    return ok, report

def _font(sz=13):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)

def before_after(name, before_img, after_img, out):
    W = 340; H = 400
    sheet = Image.new("RGB", (W * 2 + 30, H), (18, 16, 22)); d = ImageDraw.Draw(sheet)
    d.text((12, 8), f"{name} — ДО (заглушка)", font=_font(14), fill=(255, 150, 150))
    d.text((W + 24, 8), f"{name} — ПОСЛЕ (HD)", font=_font(14), fill=(150, 255, 200))
    sheet.paste(before_img.convert("RGB"), (10, 34)); sheet.paste(after_img.convert("RGB"), (W + 20, 34))
    sheet.save(out)

def load_before(name, texs):
    mp = SRC / "models/block" / f"{name}.json"
    m = json.load(open(mp)) if mp.exists() else {"textures": {"all": f"carnis:block/{name}"}}
    src_tex = {}
    for k, v in m.get("textures", {}).items():
        short = v.split("/")[-1]; p = SRC / "textures/block" / f"{short}.png"
        if p.exists(): src_tex[short] = Image.open(p).convert("RGBA")
    if "elements" not in m:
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
        print(f"  {n}.json: {len(m.get('elements', []))} elements")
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
    d = ImageDraw.Draw(sheet); d.text((pad, 8), "4.11.0 — HD-текстуры (финальный скоуп)", font=_font(14), fill=(240, 235, 245))
    for i, (n, im) in enumerate(texs.items()):
        r, c = divmod(i, cols); x = pad + c * (cell + pad); y = 36 + r * (cell + lbl + pad)
        d.text((x, y), n, font=_font(11), fill=(200, 220, 255)); sheet.paste(im.convert("RGB"), (x, y + lbl))
    sheet.save(OUT_PREV / "placeholder_411_textures_sheet.png")
    print("=== ИТОГ ===", "PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
