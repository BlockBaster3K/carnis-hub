#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КВАДРАНТ ПЛОТИ — изотропные 100% бесшовные текстуры (ревизия Директора).

ПРОБЛЕМА. Интегратор случайно поворачивает текстуру блока при постановке.
Прежние текстуры имели направленные тяжи (34°) и несовпадающие кромки → при
случайном повороте соседние блоки не стыковались («каша»).

РЕШЕНИЕ (два свойства):
  1. ИЗОТРОПНОСТЬ — сеть тяжей строится из гребней torus-периодичного value-noise
     (fbm периодичен ровно по 64). Гребни шумовых контуров не имеют выделенного
     направления → поворот блока не меняет вид фактуры, патчворк исчезает.
  2. БЕСШОВНОСТЬ В ЛЮБОМ НАПРАВЛЕНИИ — частотное разделение кромки (lo/hi):
     НИЗКАЯ частота (тон) всех 4 кромок приводится к общему ПАЛИНДРОМНОМУ
     профилю E (усреднение 4 сторон + симметризация). Тогда любой поворот/
     отражение предъявляет соседу тот же тон → шов без перепада яркости.
     ВЫСОКАЯ частота (детали тяжей) сохраняется своя → нет рамки/сетки, кромка
     читается как обычная фактура. Палиндромность E даёт стык и при отражении.

Glow: циан-точки только в интерьере (кромка без glow → тривиально совместима).
Анимаций нет. Файлы совместимы с jar drop-in: _0.._3 + _block/_v1/_v2.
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
TS = B.TS
SEED = 7100
CYAN = (0, 255, 255)
FAMILIES = ("living_flesh", "ossified_flesh", "fireproof_flesh", "charred_flesh")


def ridge(n, w):
    """Гребень шума на уровне 0.5 — изотропная извилистая жила."""
    return np.exp(-((n - 0.5) / w) ** 2)


# СТИЛИ ВАРИАНТОВ. Ревизия «не вижу разнообразия» → варианты различались, но
# ревизия «разная опера/чёткость» → выровняли РЕЗКОСТЬ. Теперь все варианты одной
# «оперы»: ОДИНАКОВАЯ чёткость (ширина жилы в ПИКСЕЛЯХ постоянна, как у самого
# резкого v1) и ОДИНАКОВЫЙ тон; различие только ПЛОТНОСТЬ/рисунок (seed).
# Ширина гребня в noise-единицах wm масштабируется пропорц. частоте, чтобы
# пиксельная ширина перехода (0.12*wm*64/sf) была константой ≈1.2px у всех.
# Частоты ЦЕЛЫЕ → torus-периодичность fbm не ломается. (surf,mid,deep)=(base,detail).
CORD_STYLES = [
    ((4, 7), (7, 11), (12, 20), 0.624),   # v0: чуть реже, та же резкость
    ((5, 8), (8, 13), (13, 21), 0.780),   # v1: эталон резкости (любимый)
    ((6, 9), (9, 14), (14, 22), 0.936),   # v2: чуть гуще, та же резкость
]
TONE_STYLES = [(0.00, 1.00), (0.00, 1.00), (0.00, 1.00)]   # тон един для всех


def v_tone(tone, variant):
    shift, contrast = TONE_STYLES[variant]
    return np.clip((tone - 0.5) * contrast + 0.5 + shift, 0, 1)


def iso_cords(seed, variant):
    """Три масштаба изотропных тяжей; плотность/толщина зависят от варианта."""
    (sf, sd), (mf, md), (df, dd), wm = CORD_STYLES[variant]
    ns = B.norm(B.fbm(seed, octaves=((sf, sf, 1), (sd, sd, .5))))
    nm = B.norm(B.fbm(seed + 200, octaves=((mf, mf, 1), (md, md, .5))))
    nd = B.norm(B.fbm(seed + 400, octaves=((df, df, 1), (dd, dd, .5))))
    surf = ridge(ns, 0.12 * wm)
    mid = ridge(nm, 0.10 * wm)
    deep = ridge(nd, 0.09 * wm)
    h = np.clip(0.14 + 0.22 * deep + 0.32 * mid + 0.46 * surf, 0, 1)
    return ns, nm, nd, surf, mid, deep, h


def family_base(seed, family, variant):
    ns, nm, nd, surf, mid, deep, h = iso_cords(seed, variant)
    if family == "living_flesh":
        tone = v_tone(np.clip(0.16 + 0.42 * surf + 0.22 * mid + 0.10 * deep + 0.10 * ns, 0, 1), variant)
        alb = B.ramp(B.R_LIVING, tone)
        img = B.bake(h, alb, rough=0.80, spec=0.08, bump=0.9, ao=0.9,
                     ambient=0.34, spec_tint=(255, 214, 208))
        glow_feat = (surf > 0.72) & (B.norm(B.fbm(seed + 91, octaves=((5, 5, 1),))) > 0.66)
    elif family == "ossified_flesh":
        tone = v_tone(np.clip(0.14 + 0.40 * surf + 0.22 * mid + 0.10 * deep + 0.10 * ns, 0, 1), variant)
        alb = B.ramp(B.R_FLESH, tone)
        # ivory-сколы остеодерм: izotropic voronoi cells поверх тяжей
        cid, d1, _d2, vtone = B.voronoi(6, 6, seed + 4200, jitter=.98, ys=1.0)
        erode = B.norm(B.fbm(seed + 4300, octaves=((9, 9, 1), (19, 19, .5))))
        shard = np.zeros((TS, TS))
        grey = np.zeros((TS, TS), bool)
        mineral = B.norm(B.fbm(seed + 4350, octaves=((5, 5, 1), (11, 11, .5))))
        for k, tv in vtone.items():
            if tv < .60:
                continue
            m = (cid == k)
            size = 0.34 + 0.62 * tv
            rr = np.clip(1.0 - (d1 * (0.55 + 1.15 * erode)) / (TS / 6 * size), 0, 1) * m
            shard = np.maximum(shard, B.smoothstep(.14, .58, rr))
            grey |= m & (tv > .94)
        balb = B.ramp(B.R_IVORY, np.clip(.30 + .42 * mineral + .22 * shard, 0, 1))
        balb = np.where(grey[..., None], B.ramp(B.R_BONE, .22 + .30 * mineral), balb)
        alb = alb * (1 - shard[..., None] * .9) + balb * (shard[..., None] * .9)
        h = np.clip(h + 0.22 * shard, 0, 1)
        img = B.bake(h, alb, rough=0.88, spec=0.06, bump=1.0, ao=0.88, ambient=0.34)
        glow_feat = (shard > .08) & (shard < .30) & (B.norm(B.fbm(seed + 77, octaves=((7, 7, 1),))) > .6)
    elif family == "fireproof_flesh":
        # кератиновые складки: тёмные изотропные тяжи, поры-термоотводы
        tone = v_tone(np.clip(0.18 + 0.46 * surf + 0.24 * mid + 0.10 * deep + 0.08 * ns, 0, 1), variant)
        alb = B.ramp(B.R_KERATIN_PINK, tone)
        img = B.bake(h, alb, rough=0.86, spec=0.05, bump=0.95, ao=0.9,
                     ambient=0.30, spec_tint=(230, 200, 205))
        glow_feat = (surf > 0.78) & (B.norm(B.fbm(seed + 55, octaves=((6, 6, 1),))) > 0.7)
    else:  # charred_flesh
        tone = v_tone(np.clip(0.16 + 0.44 * surf + 0.22 * mid + 0.12 * deep + 0.10 * ns, 0, 1), variant)
        alb = B.ramp(B.R_CHAR, tone)
        # ржавые прожилки обугливания по гребням
        rust = B.smoothstep(.55, .9, surf) * (B.norm(B.fbm(seed + 600, octaves=((4, 4, 1),))) > .5)
        alb = alb * (1 - rust[..., None] * .6) + B.ramp(B.R_RUST, .4 + .3 * nm) * (rust[..., None] * .6)
        img = B.bake(h, alb, rough=0.92, spec=0.04, bump=0.9, ao=0.92, ambient=0.30)
        glow_feat = (rust > 0.4) & (B.norm(B.fbm(seed + 66, octaves=((6, 6, 1),))) > 0.66)
    return np.asarray(img.convert("RGBA")).astype(float), glow_feat


def lohi(rgb, sigma=4):
    lo = np.dstack([B.blur(rgb[:, :, c], sigma) for c in range(3)])
    return lo, rgb - lo


def edge_profile(a, sigma=4):
    """Палиндромный низкочастотный профиль кромок варианта."""
    lo, _hi = lohi(a[:, :, :3], sigma)
    top, bot, left, right = lo[0], lo[-1], lo[:, 0], lo[:, -1]
    E = (top + bot[::-1] + left + right[::-1]) / 4.0
    return (E + E[::-1]) / 2.0                    # палиндром → стык при отражении


def seamless_any_rotation(a, E, fade=14, sigma=4):
    """Кромка: низкая частота → общий палиндромный E, высокая своя (без сетки).

    E общий для всех 3 вариантов семейства → стык вариант-вариант тоже без
    перепада тона при любом повороте/отражении.
    """
    a = a.copy()
    H, W, _ = a.shape
    lo, hi = lohi(a[:, :, :3], sigma)
    yy, xx = np.mgrid[0:H, 0:W]
    wts = np.stack([np.clip(1 - yy / fade, 0, 1), np.clip(1 - (H - 1 - yy) / fade, 0, 1),
                    np.clip(1 - xx / fade, 0, 1), np.clip(1 - (W - 1 - xx) / fade, 0, 1)])
    dom = wts.argmax(0)
    w = wts.max(0)
    tgt = np.zeros((H, W, 3))
    for k, coord in ((0, xx), (1, xx), (2, yy), (3, yy)):
        m = dom == k
        tgt[m] = E[coord[m]]
    lo = lo * (1 - w[..., None]) + tgt * w[..., None]
    a[:, :, :3] = np.clip(lo + hi, 0, 255)
    return a


def make_glow(feat, fade=14):
    """Циан-точки спор/пор только в интерьере (кромка без glow → совместима)."""
    yy, xx = np.mgrid[0:TS, 0:TS]
    interior = (yy >= fade) & (yy < TS - fade) & (xx >= fade) & (xx < TS - fade)
    feat = feat & interior
    img = np.zeros((TS, TS, 4), dtype=np.uint8)
    img[feat] = (*CYAN, 255)
    return Image.fromarray(img, "RGBA")


def variant_names(base):
    return [base, base + "_v1", base + "_v2"]


def family_images(fam, fi):
    """3 варианта семейства с ОБЩИМ палиндромным профилем кромок E.

    Возвращает (imgs, glows) — PIL RGBA. Любой вариант стыкуется с любым
    другим при любом повороте/отражении (тон кромок = общий E).
    """
    bases, feats = [], []
    for v in range(3):
        seed = SEED + fi * 101 + v * 7919
        a, feat = family_base(seed, fam, v)
        bases.append(a)
        feats.append(feat)
    E = sum(edge_profile(a) for a in bases) / len(bases)
    E = (E + E[::-1]) / 2.0
    imgs = [Image.fromarray(np.clip(seamless_any_rotation(a, E), 0, 255)
                            .astype(np.uint8), "RGBA") for a in bases]
    glows = [make_glow(f) for f in feats]
    return imgs, glows


def build():
    TB.mkdir(parents=True, exist_ok=True)
    for fi, fam in enumerate(FAMILIES):
        imgs, glows = family_images(fam, fi)
        names = variant_names(fam + "_block")
        for nm, im, gm in zip(names, imgs, glows):
            im.save(TB / f"{nm}.png")
            gm.save(TB / f"{nm}_e.png")
            gm.save(TB / f"{nm}_glowmask.png")
        for slot, src in enumerate((0, 1, 2, 0)):
            imgs[src].save(TB / f"{fam}_{slot}.png")
            glows[src].save(TB / f"{fam}_{slot}_e.png")
            glows[src].save(TB / f"{fam}_{slot}_glowmask.png")
        # метрики: худший шов по 8 диэдральным преобразованиям × пары вариантов
        arrs = [np.asarray(im.convert("RGBA")).astype(float)[:, :, :3] for im in imgs]

        def transforms(x):
            for k in range(4):
                r = np.rot90(x, k, axes=(0, 1))
                yield r
                yield r[:, ::-1]

        def edge(x, side):
            return {"l": x[:, 0], "r": x[:, -1], "t": x[0], "b": x[-1]}[side]

        worst_raw = worst_tone = 0.0
        for ai in arrs:
            for aj in arrs:
                for t in transforms(aj):
                    for s1, s2 in (("r", "l"), ("b", "t")):
                        e1, e2 = edge(ai, s1), edge(t, s2)
                        worst_raw = max(worst_raw, float(np.abs(e1 - e2).mean()))
                        l1 = np.dstack([B.blur(e1[:, c][None, :], 4)[0] for c in range(3)])
                        l2 = np.dstack([B.blur(e2[:, c][None, :], 4)[0] for c in range(3)])
                        worst_tone = max(worst_tone, float(np.abs(l1 - l2).mean()))
        print(f"{fam:18s} worst_tone_seam={worst_tone:5.2f} worst_raw_seam={worst_raw:5.2f} "
              f"(8 преобразований × 3×3 варианта)")
    print("квадрант плоти: изотропные бесшовные текстуры пересобраны")


if __name__ == "__main__":
    build()
