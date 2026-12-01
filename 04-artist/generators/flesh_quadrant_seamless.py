#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КВАДРАНТ ПЛОТИ — HD-текстуры по референсам Директора (мраморное мясо + мокрый
блеск), 128×128, 100% бесшовные при любом повороте/отражении.

РЕФЕРЕНСЫ (image-24/25/26): красная мышца, пронизанная БЛЕДНОЙ сетью соединительной
ткани (мраморность), мелкие волокна внутри долей, тёмные крапинки, мокрый блик.

СВОЙСТВА (сохранены из прежних ревизий):
  * ИЗОТРОПНЫЙ интерьер — сеть жил из гребней torus-fbm (без направления) →
    поворот блока не меняет вид; мраморная сеть читается в любую сторону.
  * Бесшовность в любом направлении — частотное разделение кромки: низкая частота
    (тон) → общий ПАЛИНДРОМНЫЙ профиль E (единый для 3 вариантов), высокая своя.
  * Единая «опера» вариантов — ОДИНАКОВАЯ пиксельная ширина жил и тон; различие
    только плотность/рисунок (seed). Ширина гребня ∝ частоте → резкость константа.
  * Разрешение 128² (разрешено Директором) — мелкие волокна/крапинки не алиасят.

Glow: циан-точки только в интерьере. Анимаций нет. Drop-in _0.._3=(0,1,2,0).
Запуск: .venv/bin/python 04-artist/generators/flesh_quadrant_seamless.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "generators"))
import biome_block_suite as B                                  # noqa: E402

TB = ART / "textures" / "block"
RES = 128
SEED = 7100
CYAN = (0, 255, 255)
FAMILIES = ("living_flesh", "ossified_flesh", "fireproof_flesh", "charred_flesh")


def _hd():
    B.use_ts(RES)
    global TS
    TS = RES


def ridge(n, w):
    return np.exp(-((n - 0.5) / w) ** 2)


# Плотность жил по вариантам (целые частоты → torus цел). Ширина гребня в px
# константа (~2px) → одинаковая резкость; различие только плотность/рисунок.
SURF_F = [5, 6, 7]
VEIN_PX = 2.0


def marble_network(seed, variant):
    """Связная мраморная сеть жира: границы Voronoi-долей (мышечных пучков),
    органически искаженные. В отличие от замкнутых петель ridge, границы клеток
    дают ВЕТВЯЩУЮСЯ соединённую сеть — как жировые прожилки на референсе."""
    cells = 7 + variant                      # плотность долей по вариантам
    cid, d1, d2, _vt = B.voronoi(cells, cells, seed + 31, jitter=.96, ys=1.0)
    warp = (B.fbm(seed + 77, octaves=((7, 7, 1), (14, 14, .5))) - .5) * 7.0
    edge = (d2 - d1) + warp                  # мало у границ долей
    net = B.smoothstep(3.6, 0.8, edge)       # мягкая связная сеть
    # вторичные тонкие жилки внутри долей
    fine = ridge(B.norm(B.fbm(seed + 200, octaves=((cells * 2, cells * 2, 1),))), 0.10) * 0.5
    return np.clip(net + fine, 0, 1)


def iso_cords(seed, variant):
    vein = marble_network(seed, variant)
    grain = B.norm(B.fbm(seed + 400, octaves=((RES // 3, RES // 3, 1), (RES * 2 // 3, RES * 2 // 3, .5))))
    mottle = B.norm(B.fbm(seed + 600, octaves=((6, 6, 1), (12, 12, .5))))
    ns = B.norm(B.fbm(seed, octaves=((5, 5, 1), (9, 9, .5))))
    nm = grain
    h = np.clip(0.30 + 0.40 * vein + 0.16 * grain + 0.10 * mottle, 0, 1)
    return ns, nm, grain, mottle, vein, h


def family_base(seed, family, variant):
    ns, nm, grain, mottle, vein, h = iso_cords(seed, variant)
    specks = B.norm(B.fbm(seed + 800, octaves=((RES // 3, RES // 3, 1),))) > 0.94
    if family == "living_flesh":
        muscle = B.ramp(B.R_FLESH, np.clip(0.28 + 0.30 * mottle + 0.18 * grain, 0, 1) * 0.8)
        pale = B.ramp(B.R_LIVING, 0.80 + 0.20 * grain)
        alb = muscle * (1 - vein[..., None]) + pale * (vein[..., None])
        alb = alb * (1 - specks[..., None] * 0.65)
        img = B.bake(h, alb, rough=0.42, spec=0.30, bump=1.15, ao=0.9, ambient=0.32,
                     sheen=0.20, spec_tint=(255, 236, 230))
        glow_feat = (vein > 0.75) & (B.norm(B.fbm(seed + 91, octaves=((6, 6, 1),))) > 0.7)
    elif family == "ossified_flesh":
        muscle = B.ramp(B.R_FLESH, np.clip(0.20 + 0.30 * mottle + 0.16 * grain, 0, 1) * 0.75)
        pale = B.ramp(B.R_FLESH, 0.80 + 0.20 * grain)
        alb = muscle * (1 - vein[..., None]) + pale * (vein[..., None])
        cid, d1, _d2, vtone = B.voronoi(7, 7, seed + 4200, jitter=.98, ys=1.0)
        erode = B.norm(B.fbm(seed + 4300, octaves=((12, 12, 1), (26, 26, .5))))
        shard = np.zeros((TS, TS)); grey = np.zeros((TS, TS), bool)
        mineral = B.norm(B.fbm(seed + 4350, octaves=((7, 7, 1), (15, 15, .5))))
        for k, tv in vtone.items():
            if tv < .62:
                continue
            m = (cid == k); size = 0.34 + 0.62 * tv
            rr = np.clip(1.0 - (d1 * (0.55 + 1.15 * erode)) / (TS / 7 * size), 0, 1) * m
            shard = np.maximum(shard, B.smoothstep(.14, .58, rr))
            grey |= m & (tv > .94)
        balb = B.ramp(B.R_IVORY, np.clip(.30 + .42 * mineral + .22 * shard, 0, 1))
        balb = np.where(grey[..., None], B.ramp(B.R_BONE, .22 + .30 * mineral), balb)
        alb = alb * (1 - shard[..., None] * .9) + balb * (shard[..., None] * .9)
        h = np.clip(h + 0.22 * shard, 0, 1)
        img = B.bake(h, alb, rough=0.6, spec=0.2, bump=1.1, ao=0.88, ambient=0.33)
        glow_feat = (shard > .08) & (shard < .30) & (B.norm(B.fbm(seed + 77, octaves=((9, 9, 1),))) > .62)
    elif family == "fireproof_flesh":
        # мокрый кератин: розово-красные складки с блеском (реф. image-25)
        muscle = B.ramp(B.R_KERATIN_PINK, np.clip(0.24 + 0.34 * mottle + 0.16 * grain, 0, 1))
        pale = B.ramp(B.R_KERATIN_PINK, 0.85 + 0.15 * grain)
        alb = muscle * (1 - vein[..., None] * .8) + pale * (vein[..., None] * .8)
        alb = alb * (1 - specks[..., None] * 0.5)
        img = B.bake(h, alb, rough=0.38, spec=0.36, bump=1.1, ao=0.9, ambient=0.30,
                     sheen=0.25, spec_tint=(255, 220, 224))
        glow_feat = (vein > 0.8) & (B.norm(B.fbm(seed + 55, octaves=((7, 7, 1),))) > 0.72)
    else:  # charred_flesh — тёмно-багровый с чёрными провалами (реф. image-26)
        crevice = 1 - vein                                   # провалы между жилами
        muscle = B.ramp(B.R_CHAR, np.clip(0.20 + 0.34 * mottle + 0.16 * grain, 0, 1))
        rust = B.smoothstep(.5, .9, vein) * (B.norm(B.fbm(seed + 600, octaves=((5, 5, 1),))) > .45)
        alb = muscle * (1 - rust[..., None] * .6) + B.ramp(B.R_RUST, .4 + .3 * nm) * (rust[..., None] * .6)
        alb = alb * (1 - crevice[..., None] * 0.35)
        h = np.clip(h - 0.2 * crevice, 0, 1)
        img = B.bake(h, alb, rough=0.5, spec=0.28, bump=1.1, ao=0.92, ambient=0.30,
                     sheen=0.18, spec_tint=(255, 200, 180))
        glow_feat = (rust > 0.4) & (B.norm(B.fbm(seed + 66, octaves=((7, 7, 1),))) > 0.68)
    return np.asarray(img.convert("RGBA")).astype(float), glow_feat


def lohi(rgb, sigma):
    lo = np.dstack([B.blur(rgb[:, :, c], sigma) for c in range(3)])
    return lo, rgb - lo


def edge_profile(a, sigma):
    # Полный RGB кромок (жилы тоже), слегка сглаженный → общий профиль.
    sm = np.dstack([B.blur(a[:, :, c], 1) for c in range(3)])
    top, bot, left, right = sm[0], sm[-1], sm[:, 0], sm[:, -1]
    E = (top + bot[::-1] + left + right[::-1]) / 4.0
    return (E + E[::-1]) / 2.0


def seamless_any_rotation(a, E, fade, sigma):
    # Гармонизация ПОЛНОГО RGB к общему палиндрому E: и тон, и жилы на кромке
    # совпадают у всех вариантов/поворотов → шов не читается. Интерьер изотропный,
    # поэтому патчворка нет; fade узкий, чтобы не было рамки.
    a = a.copy(); H, W, _ = a.shape
    yy, xx = np.mgrid[0:H, 0:W]
    wts = np.stack([np.clip(1 - yy / fade, 0, 1), np.clip(1 - (H - 1 - yy) / fade, 0, 1),
                    np.clip(1 - xx / fade, 0, 1), np.clip(1 - (W - 1 - xx) / fade, 0, 1)])
    dom = wts.argmax(0); w = wts.max(0) ** 1.5; tgt = np.zeros((H, W, 3))
    for k, coord in ((0, xx), (1, xx), (2, yy), (3, yy)):
        m = dom == k; tgt[m] = E[coord[m]]
    a[:, :, :3] = np.clip(a[:, :, :3] * (1 - w[..., None]) + tgt * w[..., None], 0, 255)
    return a


def make_glow(feat, fade):
    yy, xx = np.mgrid[0:TS, 0:TS]
    interior = (yy >= fade) & (yy < TS - fade) & (xx >= fade) & (xx < TS - fade)
    feat = feat & interior
    img = np.zeros((TS, TS, 4), dtype=np.uint8)
    img[feat] = (*CYAN, 255)
    return Image.fromarray(img, "RGBA")


def variant_names(base):
    return [base, base + "_v1", base + "_v2"]


def seamless_variants(bases, fade=None):
    """Общая гармонизация кромок для набора вариантов (rotation-safe).

    bases — список float RGBA (TS×TS×4). Общий E — чёткая палиндромная кромка.
    Возвращает список float RGBA с бесшовными кромками (любой поворот/отражение).
    """
    _hd()
    if fade is None:
        fade = max(8, int(TS * 0.10))
    ref = np.dstack([B.blur(bases[0][:, :, c], 1) for c in range(3)])[0]
    half = ref[:TS // 2]
    E = np.concatenate([half, half[::-1]], axis=0)
    return [np.clip(seamless_any_rotation(a, E, fade, 2), 0, 255) for a in bases]


def family_images(fam, fi):
    _hd()
    fade = max(8, int(TS * 0.10)); sigma = max(2, TS // 16)
    bases, feats = [], []
    for v in range(3):
        seed = SEED + fi * 101 + v * 7919
        a, feat = family_base(seed, fam, v)
        bases.append(a); feats.append(feat)
    # Общий E — ЧЁТКАЯ палиндромная кромка (зеркало первой половины одной реальной
    # кромки), той же детализации, что интерьер → без «мыльной» рамки на сетке.
    ref = np.dstack([B.blur(bases[0][:, :, c], 1) for c in range(3)])[0]
    half = ref[:TS // 2]
    E = np.concatenate([half, half[::-1]], axis=0)
    imgs = [Image.fromarray(np.clip(seamless_any_rotation(a, E, fade, sigma), 0, 255)
                            .astype(np.uint8), "RGBA") for a in bases]
    glows = [make_glow(f, fade) for f in feats]
    return imgs, glows


def build():
    _hd()
    TB.mkdir(parents=True, exist_ok=True)
    fade = max(8, int(TS * 0.10)); sigma = max(2, TS // 16)
    for fi, fam in enumerate(FAMILIES):
        imgs, glows = family_images(fam, fi)
        names = variant_names(fam + "_block")
        for nm, im, gm in zip(names, imgs, glows):
            im.save(TB / f"{nm}.png"); gm.save(TB / f"{nm}_e.png"); gm.save(TB / f"{nm}_glowmask.png")
        for slot, src in enumerate((0, 1, 2, 0)):
            imgs[src].save(TB / f"{fam}_{slot}.png")
            glows[src].save(TB / f"{fam}_{slot}_e.png"); glows[src].save(TB / f"{fam}_{slot}_glowmask.png")
        arrs = [np.asarray(im.convert("RGBA")).astype(float)[:, :, :3] for im in imgs]

        def transforms(x):
            for k in range(4):
                r = np.rot90(x, k, axes=(0, 1)); yield r; yield r[:, ::-1]

        def edge(x, s):
            return {"l": x[:, 0], "r": x[:, -1], "t": x[0], "b": x[-1]}[s]
        wr = wt = 0.0
        for ai in arrs:
            for aj in arrs:
                for t in transforms(aj):
                    for s1, s2 in (("r", "l"), ("b", "t")):
                        e1, e2 = edge(ai, s1), edge(t, s2)
                        wr = max(wr, float(np.abs(e1 - e2).mean()))
                        l1 = np.dstack([B.blur(e1[:, c][None, :], sigma)[0] for c in range(3)])
                        l2 = np.dstack([B.blur(e2[:, c][None, :], sigma)[0] for c in range(3)])
                        wt = max(wt, float(np.abs(l1 - l2).mean()))
        print(f"{fam:18s} worst_tone_seam={wt:5.2f} worst_raw_seam={wr:5.2f} (128², 8 преобр.×3×3)")
    print("квадрант плоти: HD мраморные бесшовные текстуры пересобраны (128²)")


if __name__ == "__main__":
    build()
