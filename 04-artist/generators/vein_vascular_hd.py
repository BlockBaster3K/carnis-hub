#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ред.9, 64×64, бесшовная, СТРУКТУРА РЕФЕРЕНСА).

Директор отверг ред.8 («красная заливка, не вены»): процедурные капилляры залили просветы
и сосуды слились в пятно. Референс `99-incoming/flesh_veins_cutout_seamless.zip` хорош тем,
что сосуды — ОТДЕЛЬНЫЕ ветвящиеся тяжи с чистыми просветами ткани.

Ред.9 берёт ТОПОЛОГИЮ референса (16×16, 12 вариантов) как эталон структуры, апскейлит ×4
до 64×64 и пересобирает светотень: объёмный тяж (distance-field), тёмная кровь, AO по
кромкам, мягкий влажный блик на гребне, падающая тень. Просветы СОХРАНЯЮТСЯ → читается
как вены, а не заливка. Бинарная альфа; без шума; без мультяшной обводки; без циана.

Запуск: .venv/bin/python 04-artist/generators/vein_vascular_hd.py
"""
from __future__ import annotations

import hashlib
import io
import math
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
ROOT = ART.parent
TB = ART / "textures" / "block"
PREV = ART / "previews"
DEL = ART / "deliverables"
REF_ZIP = ROOT / "99-incoming" / "flesh_veins_cutout_seamless.zip"
RES = 64
UP = 4                              # 16×16 референс → 64×64

# Тёмная кровавая палитра (аналог плоти / референса).
PALETTE = np.array([
    [24, 2, 4], [40, 5, 10], [69, 9, 17], [92, 13, 23],
    [112, 17, 29], [139, 20, 37], [158, 29, 44],
], float)
AO_COL = np.array([18, 2, 4], float)
DROP_COL = np.array([32, 4, 8], float)
HL_COL = np.array([178, 42, 56], float)

# Цели покрытия = покрытие референса (структура сохранена).
COV_TARGET = {1: 0.622, 2: 0.740, 3: 0.754, 4: 0.857}


def _ref_mask(tier, var):
    suf = {1: "", 2: "_1", 3: "_2"}[var]
    name = f"assets/carnis/textures/block/flesh_veins_t{tier}{suf}.png"
    with zipfile.ZipFile(REF_ZIP) as z:
        a = np.array(Image.open(io.BytesIO(z.read(name))).convert("RGBA"))
    return a[:, :, 3] > 0


def dist_to_bg(mask):
    """Chamfer-расстояние до фона (полуширина тяжа) — для объёмного шейдинга."""
    H, W = mask.shape
    d = np.where(mask, 1e9, 0.0)
    for y in range(H):
        for x in range(W):
            if d[y, x] == 0: continue
            v = d[y, x]
            if y > 0: v = min(v, d[y - 1, x] + 5)
            if x > 0: v = min(v, d[y, x - 1] + 5)
            if y > 0 and x > 0: v = min(v, d[y - 1, x - 1] + 7)
            if y > 0 and x < W - 1: v = min(v, d[y - 1, x + 1] + 7)
            d[y, x] = v
    for y in range(H - 1, -1, -1):
        for x in range(W - 1, -1, -1):
            if d[y, x] == 0: continue
            v = d[y, x]
            if y < H - 1: v = min(v, d[y + 1, x] + 5)
            if x < W - 1: v = min(v, d[y, x + 1] + 5)
            if y < H - 1 and x < W - 1: v = min(v, d[y + 1, x + 1] + 7)
            if y < H - 1 and x > 0: v = min(v, d[y + 1, x - 1] + 7)
            d[y, x] = v
    return d / 5.0


def shade(mask):
    D = dist_to_bg(mask)
    gy, gx = np.gradient(D)
    L = np.hypot(gx, gy) + 1e-6
    nx = gx / L; ny = gy / L
    height = np.clip(D / 2.5, 0, 1)
    nz = np.sqrt(np.clip(1 - height * height * 0.6, 0, 1))
    ndotl = nx * (-0.45) + ny * (-0.55) + nz * 0.75
    diff = np.clip(0.25 + 0.75 * np.clip(ndotl, 0, 1), 0, 1)
    tone = np.clip(0.35 * height + 0.65 * diff, 0, 1)
    f = tone * (len(PALETTE) - 1)
    i = np.minimum(f.astype(int), len(PALETTE) - 2)
    frac = (f - i)[..., None]
    rgb = PALETTE[i] * (1 - frac) + PALETTE[i + 1] * frac
    ao = np.clip((1.2 - D) / 1.2, 0, 1)
    rgb = rgb * (1 - ao[..., None] * 0.6) + AO_COL * ao[..., None] * 0.6
    hl = mask & (D > 1.6) & (diff > 0.7)
    rgb[hl] = rgb[hl] * 0.6 + HL_COL * 0.4
    sh = np.roll(np.roll(mask, 1, 0), 1, 1) & ~mask
    alpha = mask | sh
    rgb[sh] = DROP_COL
    img = np.zeros((RES, RES, 4), np.uint8)
    rgb = np.clip(rgb, 0, 255); rgb[~alpha] = 0
    img[:, :, :3] = rgb.astype(np.uint8)
    img[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    e = np.zeros((RES, RES, 4), np.uint8)
    e[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    e[:, :, 3] = np.where(hl, 255, 0).astype(np.uint8)
    return Image.fromarray(img, "RGBA"), Image.fromarray(e, "RGBA"), float(alpha.mean())


def build_texture(tier, var):
    mask16 = _ref_mask(tier, var)
    mask = np.kron(mask16, np.ones((UP, UP), bool))
    img, e, cov = shade(mask)
    return img, e, e.copy(), cov


def names(tier):
    return [f"vein_t{tier}_var{v}" for v in (1, 2, 3)]


def gates(textures, emissive):
    problems = []; covs = {}
    for tier in (1, 2, 3, 4):
        tc = []
        for nm in names(tier):
            a = np.asarray(textures[nm])
            if a.shape[0] != RES or a.shape[1] != RES: problems.append(f"{nm}: не 64x64")
            if set(a[:, :, 3].ravel()) - {0, 255}: problems.append(f"{nm}: альфа не бинарна")
            empty = a[:, :, 3] == 0
            if np.any(a[:, :, :3][empty] != 0): problems.append(f"{nm}: мусор RGB")
            op = a[:, :, 3] > 0
            cols = a[:, :, :3][op].astype(int)
            bad = ((cols[:, 1] > cols[:, 0] * 0.6) | (cols[:, 2] > cols[:, 0] * 0.65)).sum()
            if bad > 0: problems.append(f"{nm}: {bad}px вне кровавой семьи")
            tc.append(float(op.mean()))
        covs[tier] = tc
    means = [np.mean(covs[t]) for t in (1, 2, 3, 4)]
    for i in range(3):
        if means[i] >= means[i + 1]: problems.append(f"градация не растёт T{i+1}>=T{i+2}")
    for t in (1, 2, 3, 4):
        if abs(means[t - 1] - COV_TARGET[t]) > 0.06:
            problems.append(f"T{t} покрытие {means[t-1]:.2f} != референс {COV_TARGET[t]}")
    return problems, covs, means


def _font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists(): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _host(kind, size=64):
    if kind == "flesh":
        return Image.open(TB / "living_flesh_block.png").convert("RGB").resize((size, size), Image.NEAREST)
    rng = np.random.default_rng(7 if kind == "dirt" else 19)
    base = np.array([134, 96, 67] if kind == "dirt" else [112, 110, 116])
    a = np.clip(base + rng.normal(0, 16, (size, size, 1)), 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGB")


def _tile_on(bg, nm, textures, size):
    im = textures[nm].resize((size, size), Image.NEAREST); bg.paste(im, (0, 0), im)
    return bg


def _tile3(im, size):
    bg = Image.new("RGB", (size, size), (150, 150, 150))
    s = size // 3
    small = im.resize((s, s), Image.NEAREST)
    for y in range(3):
        for x in range(3): bg.paste(small, (x * s, y * s), small)
    return bg


def build_dashboard(textures, emissive, glows, covs, means):
    S = 128; PAD = 12; HEAD = 46
    fT, fL, fS = _font(21), _font(14), _font(12)
    gridW = 3 * (S + PAD) + PAD
    title = "ВАСКУЛЯРНАЯ СЕТЬ · ред.9 · 64×64 · структура референса · отдельные тяжи + просветы"
    W = int(max(gridW + 760, 1300, fT.getlength(title) + 32)); H = HEAD + 1100
    cv = Image.new("RGB", (W, H), (20, 14, 16)); d = ImageDraw.Draw(cv)
    d.text((PAD, 10), title, fill=(255, 120, 105), font=fT)
    for ti, tier in enumerate((1, 2, 3, 4)):
        y0 = HEAD + ti * (S + PAD + 16)
        d.text((PAD, y0 - 2), f"T{tier}  {means[ti]*100:.0f}%", fill=(255, 150, 130), font=fL)
        for v in range(3):
            nm = names(tier)[v]
            bg = _tile_on(_host("dirt", S), nm, textures, S)
            cv.paste(bg, (PAD + v * (S + PAD), y0 + 16))
            d.text((PAD + v * (S + PAD), y0 + 16 + S + 1), f"var{v+1} {covs[tier][v]*100:.0f}%", fill=(200, 180, 175), font=fS)
    rx = gridW + 24
    d.text((rx, HEAD - 2), "КРУПНО · T3 var1 на грунте", fill=(235, 220, 215), font=fL)
    d.text((rx + 400, HEAD - 2), "ТАЙЛИНГ 3×3 · T1 var1 (бесшовно)", fill=(235, 220, 215), font=fL)
    a = _tile_on(_host("dirt", 384), "vein_t3_var1", textures, 384)
    b = _tile3(textures["vein_t1_var1"], 384)
    cv.paste(a, (rx, HEAD + 18)); cv.paste(b, (rx + 400, HEAD + 18))
    fy = HEAD + 18 + 384 + 26
    d.text((rx, fy - 18), "НА 3 ФОНАХ (T3 var1): камень · земля · плоть", fill=(235, 220, 215), font=fL)
    for i, hk in enumerate(("stone", "dirt", "flesh")):
        bg = _tile_on(_host(hk, 150), "vein_t3_var1", textures, 150)
        cv.paste(bg, (rx + i * 158, fy)); d.text((rx + i * 158, fy + 152), hk, fill=(200, 180, 175), font=fS)
    zy = fy + 196
    d.text((rx, zy - 18), "ЗУМ 800% · тяж+AO+блик+падающая тень", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t3_var1"].crop((24, 20, 40, 36)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (52, 48, 46)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    ce = emissive["vein_t3_var1"].crop((24, 20, 40, 36)).resize((128, 128), Image.NEAREST)
    be = Image.new("RGB", (128, 128), (0, 0, 0)); be.paste(ce, (0, 0), ce)
    cv.paste(be, (rx + 140, zy))
    d.text((rx + 140, zy + 130), "эмиссив = мягкие влажные блики", fill=(200, 180, 175), font=fS)
    d.text((PAD, H - 24), "64×64; топология референса (отдельные ветвящиеся тяжи + просветы ткани); тёмная кровь, объём, блик; без заливки/шума/обводки.",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"; cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins (ред.9, 12 вен + 12 эмиссивов, 64×64 cutout)",
           "# Структура референса: отдельные ветвящиеся тяжи + просветы; тёмная кровь; объём; блик.",
           "# render_type: minecraft:cutout. Эмиссив = натуральные влажные блики (не циан).", ""]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for tier in (1, 2, 3, 4):
            for nm in names(tier):
                for im, suf in ((textures[nm], ""), (emissive[nm], "_e")):
                    data = io.BytesIO(); im.save(data, "PNG"); bb = data.getvalue()
                    zi = zipfile.ZipInfo(prefix + nm + suf + ".png", date_time=(1980, 1, 1, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(zi, bb)
                    man.append(f"{prefix}{nm}{suf}.png  sha256={hashlib.sha256(bb).hexdigest()}")
        zi = zipfile.ZipInfo("MANIFEST.txt", date_time=(1980, 1, 1, 0, 0, 0)); zi.external_attr = 0o644 << 16
        z.writestr(zi, "\n".join(man) + "\n")
    return dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest()


def build(verbose=True):
    TB.mkdir(parents=True, exist_ok=True)
    textures = {}; emissive = {}; glows = {}
    for tier in (1, 2, 3, 4):
        for v, nm in enumerate(names(tier), start=1):
            img, e, gm, cov = build_texture(tier, v)
            img.save(TB / f"{nm}.png"); e.save(TB / f"{nm}_e.png"); gm.save(TB / f"{nm}_glowmask.png")
            textures[nm] = img; emissive[nm] = e; glows[nm] = gm
    problems, covs, means = gates(textures, emissive)
    if verbose:
        for tier in (1, 2, 3, 4):
            cs = ", ".join(f"{c*100:.1f}%" for c in covs[tier])
            print(f"T{tier}: [{cs}] среднее {means[tier-1]*100:.1f}% (референс {COV_TARGET[tier]*100:.1f}%)")
        print("гейты:", "ЧИСТО" if not problems else problems)
    dash = build_dashboard(textures, emissive, glows, covs, means)
    dest, size, sha = pack(textures, emissive)
    if verbose:
        print(f"дашборд: {dash.name}")
        print(f"пакет: {dest.name} ({size} байт, SHA-256 {sha})")
        print("ИТОГ:", "ЧИСТО" if not problems else "ЕСТЬ ПРОБЛЕМЫ")
    return problems, covs, means, sha


if __name__ == "__main__":
    probs, _, _, _ = build()
    raise SystemExit(1 if probs else 0)
