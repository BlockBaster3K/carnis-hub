#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MATRIX HD — 5 блоков Директора в стиле референсов, 128×128.

  calcified_stone      — окаменевшая порода: серый камень + минеральные жилы.
  porous_bone_block    — пористый костный остов: ivory + каверны/остеоны.
  veined_soil          — оскверненная земля: грунт + фибриновая сеть.
  spore_membrane_leaves— споровая крона: мембрана + споры (циан) + cutout-дыры.
  necrotic_log         — некротическая древесина: side (вертикальная кора,
                         НАПРАВЛЕННАЯ, не rotation-safe) + top (годичные кольца).

Камень/кость/почва/листва — rotation-safe (изотропный интерьер + общая палиндромная
кромка, как квадрант). Бревно — НАПРАВЛЕННОЕ (смотрит снизу вверх при любом
повороте), поэтому НЕ гармонизируется под поворот; side периодичен по тору для
стыка вдоль ствола, top — одиночный спил (не тайлится).
Запуск: .venv/bin/python 04-artist/generators/matrix_hd.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "generators"))
import biome_block_suite as B                                  # noqa: E402
import flesh_quadrant_seamless as FQS                          # noqa: E402

TB = ART / "textures" / "block"
RES = 128
SEED = 7100
CYAN = (0, 255, 255)


def _hd():
    B.use_ts(RES)
    FQS._hd()


def ridge(n, w):
    return np.exp(-((n - 0.5) / w) ** 2)


def net(seed, cells, warp_amp=6.0, thr=(3.4, 0.8)):
    cid, d1, d2, vt = B.voronoi(cells, cells, seed, jitter=.95, ys=1.0)
    warp = (B.fbm(seed + 77, octaves=((7, 7, 1), (14, 14, .5))) - .5) * warp_amp
    return B.smoothstep(thr[0], thr[1], (d2 - d1) + warp), cid, d1, vt


def glow_img(feat):
    img = np.zeros((RES, RES, 4), dtype=np.uint8)
    img[feat] = (*CYAN, 255)
    return Image.fromarray(img, "RGBA")


def empty():
    return Image.new("RGBA", (RES, RES), (0, 0, 0, 0))


def interior_mask(m):
    yy, xx = np.mgrid[0:RES, 0:RES]
    return (yy >= m) & (yy < RES - m) & (xx >= m) & (xx < RES - m)


# ───────────────────────────Rotation-safe наборы───────────────────────────
# ОБЩАЯ тор-периодичная база (сеть + главный цвет) у 3 вариантов → стык
# непрерывен как у земли; варианты различаются мелким зерном/плотностью,
# которые затухают у кромки (FQS.edge_fade_mask). См. flesh_quadrant_seamless.
def shared_matrix_fields(name, fs):
    if name == "calcified_stone":
        n = net(fs + 11, 7)
    elif name == "porous_bone_block":
        n = net(fs + 21, 7, warp_amp=4.0, thr=(2.6, 0.6))
    elif name == "veined_soil":
        n = net(fs + 31, 7)
    else:
        n = net(fs + 41, 7)
    grain = B.norm(B.fbm(fs + 400, octaves=((RES // 3, RES // 3, 1), (RES * 2 // 3, RES * 2 // 3, .5))))
    mottle = B.norm(B.fbm(fs + 600, octaves=((5, 5, 1), (10, 10, .5))))
    return n, grain, mottle


def _vd(seed, ef):
    """Вариант-деталь: мелкое зерно + региональная плотность (затухают у кромки)."""
    fg = B.norm(B.fbm(seed + 400, octaves=((RES // 2, RES // 2, 1),)))
    dens = (B.norm(B.fbm(seed + 900, octaves=((4, 4, 1), (8, 8, .5)))) - 0.5) * 0.5
    return fg, dens


def calcified_stone(seed, v, sh):
    (veins, cid, d1, vt), grain, mottle = sh
    ef = FQS.edge_fade_mask(10)
    fg, dens = _vd(seed, ef)
    veins_v = np.clip(veins * (1 + dens * ef) + (fg - .5) * .15 * ef, 0, 1)
    g2 = np.clip(grain + (fg - .5) * .3 * ef, 0, 1)
    base = B.ramp(B.R_STONE, np.clip(0.3 + 0.4 * mottle + 0.2 * g2, 0, 1))
    mineral = B.ramp(B.R_IVORY, 0.4 + 0.3 * g2)
    alb = base * (1 - veins_v[..., None] * .5) + mineral * (veins_v[..., None] * .5)
    h = np.clip(0.3 + 0.3 * veins_v + 0.25 * g2 + 0.15 * mottle, 0, 1)
    img = B.bake(h, alb, rough=0.9, spec=0.06, bump=1.3, ao=0.95, ambient=0.3)
    return np.asarray(img.convert("RGBA")).astype(float), None


def porous_bone(seed, v, sh):
    (pores, cid, d1, vt), grain, mottle = sh
    ef = FQS.edge_fade_mask(10)
    fg, dens = _vd(seed, ef)
    lay = B.norm(B.fbm(seed + 111, octaves=((4, 4, 1), (9, 9, .5))))
    lay = mottle * (1 - ef) + lay * ef                     # главный тон общий у кромки
    hole = np.zeros((RES, RES))
    for k, tv in vt.items():
        if tv < .45:
            continue
        rad = 3.0 + 6.0 * tv
        hole = np.maximum(hole, np.clip(1.0 - d1 / rad, 0, 1) * (cid == k))
    hole = B.smoothstep(.2, .7, hole)                      # поры — общая сеть (torus)
    g2 = np.clip(grain + (fg - .5) * .3 * ef, 0, 1)
    alb = B.ramp(B.R_BONE, np.clip(0.3 + 0.4 * lay + 0.2 * g2, 0, 1))
    alb = alb * (1 - hole[..., None] * .7)
    h = np.clip(0.4 + 0.25 * lay + 0.15 * g2 - 0.35 * hole, 0, 1)
    img = B.bake(h, alb, rough=0.95, spec=0.05, bump=1.3, ao=0.95, ambient=0.3)
    return np.asarray(img.convert("RGBA")).astype(float), None


def veined_soil(seed, v, sh):
    (veins, cid, d1, vt), grain, mottle = sh
    ef = FQS.edge_fade_mask(10)
    fg, dens = _vd(seed, ef)
    veins_v = np.clip(veins * (1 + dens * ef) + (fg - .5) * .15 * ef, 0, 1)
    gr = np.clip(grain + (fg - .5) * .35 * ef, 0, 1)
    clump = B.smoothstep(.4, .8, mottle)
    alb = B.ramp(B.R_SOIL, np.clip(0.15 + 0.45 * gr + 0.22 * clump, 0, 1))
    fib = B.ramp(B.R_FIBRIN, 0.4 + 0.4 * gr)
    alb = alb * (1 - veins_v[..., None] * .7) + fib * (veins_v[..., None] * .7)
    h = np.clip(0.3 + 0.3 * veins_v + 0.25 * gr + 0.15 * clump, 0, 1)
    img = B.bake(h, alb, rough=0.92, spec=0.07, bump=1.3, ao=0.95, ambient=0.28)
    a = np.asarray(img.convert("RGBA")).astype(float)
    nodes = (veins_v > .6) & (B.norm(B.fbm(seed + 404, octaves=((4, 4, 1),))) > .72) & interior_mask(14)
    return a, nodes


def spore_leaves(seed, v, sh):
    (veins, cid, d1, vt), grain, mottle = sh
    ef = FQS.edge_fade_mask(10)
    fg, dens = _vd(seed, ef)
    veins_v = np.clip(veins * (1 + dens * ef) + (fg - .5) * .15 * ef, 0, 1)
    g2 = np.clip(grain + (fg - .5) * .3 * ef, 0, 1)
    alb = B.ramp(B.R_MEMB, np.clip(0.3 + 0.4 * mottle + 0.2 * g2, 0, 1))
    pale = B.ramp(B.R_MEMB, 0.85 + 0.15 * g2)
    alb = alb * (1 - veins_v[..., None] * .7) + pale * (veins_v[..., None] * .7)
    h = np.clip(0.3 + 0.4 * veins_v + 0.2 * g2, 0, 1)
    img = B.bake(h, alb, rough=0.6, spec=0.2, bump=1.1, ao=0.9, ambient=0.3)
    a = np.asarray(img.convert("RGBA")).astype(float)
    # cutout-дыры только в интерьере (кромка непрозрачна → бесшовность)
    holes = (B.norm(B.fbm(seed + 900, octaves=((5, 5, 1), (10, 10, .5)))) > 0.78) & interior_mask(16)
    a[holes, 3] = 0
    spores = (veins_v > .7) & (B.norm(B.fbm(seed + 91, octaves=((7, 7, 1),))) > .7) & interior_mask(14)
    return a, spores


ROT_SAFE = {"calcified_stone": calcified_stone, "porous_bone_block": porous_bone,
            "veined_soil": veined_soil, "spore_membrane_leaves": spore_leaves}


# ─────────────────────────── Бревно (направленное) ───────────────────────────
def log_side(seed, v):
    # Вертикальная кора: волнистые полосы-плиты (phase-stripes). u = X + warp(Y)
    # периодичен по тору; phase = u*nx/TS при X+TS даёт +nx (целое) → шов точен.
    # Трещины — на границах полос, луб (красный) в глубине трещин. РЕДКИЕ
    # горизонтальные сколы. НЕ rotation-safe: бревно смотрит низ→верх.
    nx = 8 + v
    rng = np.random.default_rng((seed + 11) % (2 ** 32))
    u = B.GX + (B.fbm(seed + 55, octaves=((3, 3, 1), (6, 6, .5))) - .5) * 12.0
    phase = u * nx / RES
    k = np.floor(phase).astype(int) % nx
    f = phase - np.floor(phase)
    dist = np.minimum(f, 1 - f)
    fiss = B.smoothstep(0.11, 0.025, dist)
    # вторичные тонкие трещины внутри плит
    ph2 = u * (nx * 2) / RES + 0.37
    f2 = ph2 - np.floor(ph2)
    fine = B.smoothstep(0.05, 0.012, np.minimum(f2, 1 - f2)) * 0.5
    X, Y = B.warp(seed + 66, amp=3.0)
    grain = B.norm(B.fbm(seed + 222, X, Y, octaves=((18, 3, 1), (36, 6, .5))))
    chip = (B.norm(B.fbm(seed + 333, octaves=((5, 9, 1), (10, 18, .5)))) > 0.82) * 0.6
    tones = rng.random(nx)
    plate_t = tones[k]
    crack = np.clip(fiss + fine + chip, 0, 1)
    alb = B.ramp(B.R_BARK, np.clip(0.18 + 0.45 * plate_t + 0.22 * grain, 0, 1))
    bast = B.ramp(B.R_BAST, 0.25 + 0.35 * grain)
    alb = alb * (1 - crack[..., None] * .85) + bast * (crack[..., None] * .85)
    h = np.clip(0.35 + 0.3 * plate_t + 0.15 * grain - 0.4 * crack, 0, 1)
    img = B.bake(h, alb, rough=0.9, spec=0.08, bump=1.4, ao=0.95, ambient=0.28)
    a = np.asarray(img.convert("RGBA")).astype(float)
    glow = (fiss > .6) & (B.norm(B.fbm(seed + 77, octaves=((7, 7, 1),))) > .74) & interior_mask(10)
    return a, glow


def log_top(seed, v):
    # Спил: НЕРАВНОМЕРНЫЕ годичные кольца. Структура колец (центр/шаг/трещины)
    # ОБЩАЯ у 3 вариантов (тор-база) → кросс-бесшовность; варианты — зерно и
    # плотность поздней древесины, затухающие у кромки (как остальные блоки).
    fs = SEED + 5300 + 50000
    rng = np.random.default_rng((fs + 3) % (2 ** 32))
    cx = RES / 2 + (rng.random() - .5) * 16
    cy = RES / 2 + (rng.random() - .5) * 16
    r = np.sqrt((B.GX - cx) ** 2 + (B.GY - cy) ** 2)
    ang = np.arctan2(B.GY - cy, B.GX - cx)
    wob = (B.fbm(fs + 5, octaves=((4, 4, 1), (8, 8, .5))) - .5) * 10
    step = (B.fbm(fs + 6, octaves=((2, 2, 1),)) - .5) * 5
    ef = FQS.edge_fade_mask(10)
    dens = (B.norm(B.fbm(seed + 900, octaves=((3, 3, 1),))) - .5) * 0.35 * ef
    phase = (r + wob) * (0.14 + dens) + step
    f = phase - np.floor(phase)
    late = B.smoothstep(0.16, 0.03, f)                 # тонкая тёмная полоса кольца
    grain_s = B.norm(B.fbm(fs + 7, octaves=((24, 24, 1), (48, 48, .5))))
    grain_v = B.norm(B.fbm(seed + 7, octaves=((24, 24, 1), (48, 48, .5))))
    grain = grain_s * (1 - ef) + grain_v * ef
    crack = (np.abs(np.sin(ang * 4 + wob * 0.15)) < 0.05) & (r > 10)
    pith = B.smoothstep(5.0, 2.0, r)                   # сердцевина
    t = np.clip(0.20 + 0.38 * (1 - late) + 0.18 * grain - 0.25 * pith, 0, 1) * 0.8
    alb = B.ramp(B.R_RING, t)
    bast = B.ramp(B.R_BAST, 0.3)
    alb = alb * (1 - crack[..., None] * .75) + bast * (crack[..., None] * .75)
    h = np.clip(0.42 - 0.22 * late + 0.10 * grain - 0.3 * crack - 0.15 * pith, 0, 1)
    img = B.bake(h, alb, rough=0.85, spec=0.1, bump=1.2, ao=0.9, ambient=0.3)
    a = np.asarray(img.convert("RGBA")).astype(float)
    glow = crack & (B.norm(B.fbm(seed + 66, octaves=((6, 6, 1),))) > .6) & interior_mask(12)
    return a, glow


def seamless_directional(bases, fade=10):
    """Кросс-бесшовность БЕЗ поворота (бревно: низ→верх при любом повороте).

    Верх/низ приводятся к общему горизонтальному профилю Eh, лево/право — к
    общему вертикальному Ev (полосы коры сходятся у кромки естественно).
    Поворот НЕ поддерживается сознательно (исключение Директора для бревна).
    Периодичность по тору сохраняется: веса зависят только от y (для Eh) или
    только от x (для Ev), профили — кромки периодической текстуры.
    """
    sm = np.dstack([B.blur(bases[0][:, :, c], 1) for c in range(3)])
    Eh, Ev = sm[0], sm[:, 0]
    yy, xx = np.mgrid[0:RES, 0:RES]
    wts = np.stack([np.clip(1 - yy / fade, 0, 1), np.clip(1 - (RES - 1 - yy) / fade, 0, 1),
                    np.clip(1 - xx / fade, 0, 1), np.clip(1 - (RES - 1 - xx) / fade, 0, 1)])
    dom = wts.argmax(0); w = wts.max(0) ** 1.5
    tgt = np.zeros((RES, RES, 3))
    for k, coord, prof in ((0, xx, Eh), (1, xx, Eh), (2, yy, Ev), (3, yy, Ev)):
        m = dom == k; tgt[m] = prof[coord[m]]
    out = []
    for a in bases:
        b = a.copy()
        b[:, :, :3] = np.clip(a[:, :, :3] * (1 - w[..., None]) + tgt * w[..., None], 0, 255)
        out.append(b)
    return out


def save_set(base, imgs, glows):
    for nm, a, g in zip(FQS.variant_names(base), imgs, glows):
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").save(TB / f"{nm}.png")
        gm = glow_img(g) if g is not None else empty()
        gm.save(TB / f"{nm}_e.png"); gm.save(TB / f"{nm}_glowmask.png")


def build():
    _hd()
    TB.mkdir(parents=True, exist_ok=True)
    for name, fn in ROT_SAFE.items():
        fi = list(ROT_SAFE).index(name)
        sh = shared_matrix_fields(name, SEED + 5000 + fi * 17 + 50000)
        bases, feats = [], []
        for v in range(3):
            a, g = fn(SEED + 5000 + fi * 17 + v * 7919, v, sh)
            bases.append(a); feats.append(g)
        harm = FQS.seamless_variants(bases)
        save_set(name, harm, feats)
        print(f"{name:24s} rotation-safe 128² (общая база)")
    # бревно: side НАПРАВЛЕННЫЙ (низ→верх), кросс-бесшовный только сдвигом;
    # top — годичные кольца радиально симметричны → rotation-safe уместен.
    for part, fn in (("necrotic_log_side", log_side), ("necrotic_log_top", log_top)):
        imgs, glows = [], []
        for v in range(3):
            a, g = fn(SEED + 5300 + v * 7919, v)
            imgs.append(a); glows.append(g)
        if part == "necrotic_log_side":
            imgs = seamless_directional(imgs)
            tag = "directional 128² (низ→верх, не rotation-safe)"
        else:
            imgs = FQS.seamless_variants(imgs)
            tag = "rotation-safe 128² (кольца изотропны)"
        save_set(part, imgs, glows)
        print(f"{part:24s} {tag}")
    print("MATRIX HD пересобран (128²)")


if __name__ == "__main__":
    build()
