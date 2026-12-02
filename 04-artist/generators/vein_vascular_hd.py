#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ред.13, 64×64, бесшовная, ЭВОЛЮЦИЯ).

ред.13 (Директор): тиры 3/4 и их вариации были неразличимы. Нынешнюю T4 убрали;
T1→T2, T2→T3, T3→T4; новый T1 = как старый T1, но заполнения ещё меньше (~5%).
Тиры 3/4 разнесены (17% vs 25%); вариации явно различимы масштабом/извилистостью
интерьерной сети (var1 крупная, var2 средняя, var3 мелкая извилистая).

Директор (ред.11):
  * Каждая вариация — линия эволюции: T1 → T2 → T3 → T4 наращивает сеть поверх того
    же скелета (T2 узнаваемо продолжает T1, и т.д.).
  * Бесшовность: ОБЩАЯ периодическая (torus) базовая сеть гребней у всех 12 → кромка
    идентична; варианты отличаются только интерьером (затухает к кромке).
  * Без каши/заливки: гребни-капилляры разделены ОТКРЫТЫМИ провалами (как плоть
    image-33); покрытие задаётся порогом поля (T1 ~9% … T4 ~55%, не сплошняк).
  * Без шума: альфа = бинарный порог гладкого поля; никаких dither/grain.
  * Без центрального креста: сеть = органические петли/анастомозы (3-узлы), не «+».
  * Стиль плоти: выпуклые капиллярные гребни — округлое сечение, гребневой блик,
    тёмная AO-кромка, падающая тень; тёмная кровь; без циана/подложки/обводки.

Поле: базовая torus-Voronoi сеть гребней (общая) + вариантная интерьерная сеть
(затухает к кромке) + тонкая капиллярная сеть (появляется на T3/T4 = эволюция).
Запуск: .venv/bin/python 04-artist/generators/vein_vascular_hd.py
"""
from __future__ import annotations

import hashlib
import io
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "generators"))
import biome_block_suite as B                                  # noqa: E402

TB = ART / "textures" / "block"
PREV = ART / "previews"
DEL = ART / "deliverables"
RES = 64
SEED = 16000
EDGE = 2

PALETTE = np.array([
    [26, 3, 6], [46, 5, 11], [70, 8, 17], [94, 12, 23],
    [120, 17, 30], [146, 24, 40], [170, 36, 52],
], float)
AO_COL = np.array([28, 3, 7], float)
DROP_COL = np.array([38, 4, 9], float)
HL_COL = np.array([198, 62, 76], float)

# ред.13: нынешнюю T4 убрали; T1→T2, T2→T3, T3→T4; новый T1 = как старый T1, но реже.
# Тиры 3/4 теперь разнесены сильнее (17% vs 25%), вариации различимы масштабом сети.
COV_TARGET = {1: 0.05, 2: 0.09, 3: 0.17, 4: 0.25}
COV_TOL = 0.03


def _hd():
    B.use_ts(RES)


def ridge_net(cells, seed, jitter=0.95, warp_amp=4.0, w=1.0):
    """Органическая периодическая сеть гребней: Voronoi-границы на ИСКАЖЁННЫХ координатах
    (warp домена, не значения) → центрлинии НЕПРЕРЫВНЫ на любом пороге. Гауссов профиль
    гребня (как ridge() у плоти): тонкий выпуклый гребень, открытые провалы между ними."""
    rng = np.random.default_rng(seed % (2 ** 32))
    pts = [((i + .5 + jitter * (rng.random() - .5)) * RES / cells,
            (j + .5 + jitter * (rng.random() - .5)) * RES / cells)
           for j in range(cells) for i in range(cells)]
    wx = (B.fbm(seed + 77, octaves=((4, 4, 1), (8, 8, .5))) - .5) * warp_amp
    wy = (B.fbm(seed + 177, octaves=((4, 4, 1), (8, 8, .5))) - .5) * warp_amp
    X = (B.GX + wx) % RES; Y = (B.GY + wy) % RES
    d1 = np.full((RES, RES), 1e9); d2 = np.full((RES, RES), 1e9)
    for cx, cy in pts:
        dx = np.abs(X - cx); dx = np.minimum(dx, RES - dx)
        dy = np.abs(Y - cy); dy = np.minimum(dy, RES - dy)
        d = np.hypot(dx, dy)
        d2 = np.where(d < d1, d1, np.minimum(d2, d))
        d1 = np.minimum(d1, d)
    edge = d2 - d1
    return np.clip(1 - edge / w, 0, 1)


def edge_fade():
    yy, xx = np.mgrid[0:RES, 0:RES]
    d = np.minimum(np.minimum(yy, RES - 1 - yy), np.minimum(xx, RES - 1 - xx)).astype(float)
    # Затухание вариант-детали к кромке (как ред.11): нормали на кромке
    # вариант-независимы → RGBA-кромка байт-идентична у всех вариантов тира.
    return B.smoothstep(EDGE + 2, EDGE + 8, d)


_FADE = None
_BASE = None


def base_field():
    global _BASE
    if _BASE is None:
        _BASE = ridge_net(3, SEED + 31, jitter=.96, warp_amp=3.5, w=3.0)
    return _BASE


def variant_field(var):
    """Интерьерная сеть варианта (свой масштаб долей/сид) — затухает к кромке."""
    # Вариант-сеть ТОЖЕ грубая (как base) → её ядра связные толстые сосуды на любом
    # тире (не крап), но сид/масштаб/извилистость свои → вариации легко различимы:
    # var1 крупная спокойная, var2 средняя, var3 мельче и извилистее.
    cells = 1 + var                           # 2/3/4 → немного своих магистралей
    warp = 4 + var * 2                        # 6/8/10
    return ridge_net(cells, SEED + var * 101 + 31, jitter=.97, warp_amp=warp, w=3.0)


def combined_field(tier, var):
    global _FADE
    _hd()
    if _FADE is None:
        _FADE = edge_fade()
    f = base_field().copy()
    # Полная амплитуда вариант-сети на всех тирах → вариации различимы даже на редких.
    f = np.maximum(f, variant_field(var) * _FADE)
    return f


def shade_field(F, thr):
    inside = F >= thr
    span = max(1e-6, 1.0 - thr)   # фикс. диапазон поля → кромка вариант-независима
    t = np.clip((F - thr) / span, 0, 1)
    h = np.sqrt(t)                                   # округлое выпуклое сечение
    gy, gx = np.gradient(h)
    k = 2.2
    nz = 1.0 / np.sqrt(1 + (gx * k) ** 2 + (gy * k) ** 2)
    nx = -gx * k * nz; ny = -gy * k * nz
    ndotl = nx * (-0.48) + ny * (-0.58) + nz * 0.66
    diff = np.clip(0.30 + 0.70 * np.clip(ndotl, 0, 1), 0, 1)
    f = diff * (len(PALETTE) - 1)
    i = np.minimum(f.astype(int), len(PALETTE) - 2)
    frac = (f - i)[..., None]
    rgb = PALETTE[i] * (1 - frac) + PALETTE[i + 1] * frac
    ao = np.clip(1 - t, 0, 1) ** 1.5                  # тёмная кромка гребня
    rgb = rgb * (1 - ao[..., None] * 0.5) + AO_COL * ao[..., None] * 0.5
    crest = inside & (t > 0.72) & (diff > 0.68)
    rgb[crest] = rgb[crest] * 0.62 + HL_COL * 0.38
    sh = np.roll(np.roll(inside, 1, 0), 1, 1) & ~inside
    alpha = inside | sh
    rgb[sh] = DROP_COL
    img = np.zeros((RES, RES, 4), np.uint8)
    rgb = np.clip(rgb, 0, 255); rgb[~alpha] = 0
    img[:, :, :3] = rgb.astype(np.uint8)
    img[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    e = np.zeros((RES, RES, 4), np.uint8)
    e[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    e[:, :, 3] = np.where(crest, 255, 0).astype(np.uint8)
    return Image.fromarray(img, "RGBA"), Image.fromarray(e, "RGBA"), float(alpha.mean())


def find_thr(F, target):
    """Порог так, чтобы ИТОГОВАЯ альфа (гребень + падающая тень) = target."""
    lo, hi = 0.0, float(F.max())
    for _ in range(26):
        mid = (lo + hi) / 2
        inside = F >= mid
        alpha = inside | np.roll(np.roll(inside, 1, 0), 1, 1)
        if alpha.mean() > target: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def find_thr_tier(tier, target):
    """Общий порог тира по СРЕДНЕМУ покрытию трёх вариаций → плотность у вариаций
    близка, а рисунок разный; кромка (base>=thr) идентична у всех вариантов."""
    Fs = [combined_field(tier, v) for v in (1, 2, 3)]
    lo, hi = 0.0, 1.0
    for _ in range(26):
        mid = (lo + hi) / 2
        cov = 0.0
        for F in Fs:
            inside = F >= mid
            alpha = inside | np.roll(np.roll(inside, 1, 0), 1, 1)
            cov += alpha.mean()
        cov /= 3
        if cov > target: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def build_texture(tier, var, thr=None):
    F = combined_field(tier, var)
    if thr is None:
        thr = find_thr_tier(tier, COV_TARGET[tier])
    img, e, cov = shade_field(F, thr)
    return img, e, e.copy(), cov


def names(tier):
    return [f"vein_t{tier}_var{v}" for v in (1, 2, 3)]


def _ring(a):
    return np.concatenate([a[:EDGE, :, :].reshape(-1, 4), a[-EDGE:, :, :].reshape(-1, 4),
                           a[:, :EDGE, :].reshape(-1, 4), a[:, -EDGE:, :].reshape(-1, 4)])


def gates(textures, emissive):
    problems = []; covs = {}
    for tier in (1, 2, 3, 4):
        tc = []; ref_ring = None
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
            ring = _ring(a)
            if ref_ring is None: ref_ring = ring
            elif not np.array_equal(ring, ref_ring): problems.append(f"{nm}: кромка != вариант-эталон")
            tc.append(float(op.mean()))
        covs[tier] = tc
    means = [np.mean(covs[t]) for t in (1, 2, 3, 4)]
    for i in range(3):
        if means[i] >= means[i + 1]: problems.append(f"градация не растёт T{i+1}>=T{i+2}")
    for t in (1, 2, 3, 4):
        if abs(means[t - 1] - COV_TARGET[t]) > COV_TOL:
            problems.append(f"T{t} покрытие {means[t-1]:.2f} != цель {COV_TARGET[t]}")
    if means[3] > 0.62: problems.append("T4 заливка >62%")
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
    bg = Image.new("RGB", (size, size), (134, 96, 67))
    s = size // 3
    small = im.resize((s, s), Image.NEAREST)
    for y in range(3):
        for x in range(3): bg.paste(small, (x * s, y * s), small)
    return bg


def build_dashboard(textures, emissive, glows, covs, means):
    S = 128; PAD = 12; HEAD = 46
    fT, fL, fS = _font(21), _font(14), _font(12)
    gridW = 3 * (S + PAD) + PAD
    title = "ВАСКУЛЯРНАЯ СЕТЬ · ред.13 · 64×64 · 4 разнесённых тира · вариации различимы · гребни как у плоти"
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
    d.text((rx, HEAD - 2), "КРУПНО · T4 var1 на грунте", fill=(235, 220, 215), font=fL)
    d.text((rx + 400, HEAD - 2), "ТАЙЛИНГ 3×3 · T4 var1 (бесшовно)", fill=(235, 220, 215), font=fL)
    a = _tile_on(_host("dirt", 384), "vein_t4_var1", textures, 384)
    b = _tile3(textures["vein_t4_var1"], 384)
    cv.paste(a, (rx, HEAD + 18)); cv.paste(b, (rx + 400, HEAD + 18))
    fy = HEAD + 18 + 384 + 26
    d.text((rx, fy - 18), "ЭВОЛЮЦИЯ var1: T1→T4 (одна линия)", fill=(235, 220, 215), font=fL)
    for i, tier in enumerate((1, 2, 3, 4)):
        bg = _tile_on(_host("dirt", 150), f"vein_t{tier}_var1", textures, 150)
        cv.paste(bg, (rx + i * 158, fy)); d.text((rx + i * 158, fy + 152), f"T{tier}", fill=(200, 180, 175), font=fS)
    zy = fy + 196
    d.text((rx, zy - 18), "ЗУМ 800% · выпуклый гребень+AO+блик+тень", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t4_var1"].crop((24, 20, 40, 36)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (52, 48, 46)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    ce = emissive["vein_t4_var1"].crop((24, 20, 40, 36)).resize((128, 128), Image.NEAREST)
    be = Image.new("RGB", (128, 128), (0, 0, 0)); be.paste(ce, (0, 0), ce)
    cv.paste(be, (rx + 140, zy))
    d.text((rx + 140, zy + 130), "эмиссив = гребневые влажные блики", fill=(200, 180, 175), font=fS)
    d.text((PAD, H - 24), "64×64; 3 линии эволюции; общая torus-кромка; выпуклые капилляры как у плоти; открытые провалы; без заливки/шума/креста.",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"; cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins (ред.13, 12 вен + 12 эмиссивов, 64×64 cutout)",
           "# 4 разнесённых тира (эволюция); вариации различимы; общая torus-кромка; гребни как у плоти.",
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
        # Общий порог тира (по среднему 3 вариаций) → кромка идентична, плотность близка.
        thr = find_thr_tier(tier, COV_TARGET[tier])
        for v, nm in enumerate(names(tier), start=1):
            img, e, gm, cov = build_texture(tier, v, thr)
            img.save(TB / f"{nm}.png"); e.save(TB / f"{nm}_e.png"); gm.save(TB / f"{nm}_glowmask.png")
            textures[nm] = img; emissive[nm] = e; glows[nm] = gm
    problems, covs, means = gates(textures, emissive)
    if verbose:
        for tier in (1, 2, 3, 4):
            cs = ", ".join(f"{c*100:.1f}%" for c in covs[tier])
            print(f"T{tier}: [{cs}] среднее {means[tier-1]*100:.1f}% (цель {COV_TARGET[tier]*100:.0f}%)")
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
