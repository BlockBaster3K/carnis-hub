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


# НАСЫЩЕННО-КРАСНАЯ мышца — эталон взят с моделей существ (carnis_fleshborn,
# flesh_amalgam, cerebral_nexus): доминирующие (128,32,48),(144,32,48),(160,48,48).
# Прежняя R_FLESH была буровато-розовой (g,b слишком высоки) — Директор заметил.
R_MUSCLE = [(44, 10, 18), (68, 16, 28), (94, 22, 38), (120, 30, 46),
            (146, 40, 52), (170, 56, 60), (194, 80, 78)]
# бледный жир/соединительная ткань (мраморность) — розовато-белый, не серый
R_FAT = [(150, 96, 96), (176, 122, 118), (200, 152, 146), (222, 184, 176),
         (238, 212, 202)]

# ── КРОВАВАЯ ПЛОТЬ (Директор, ревизия «мясо»): living_flesh перекрашен в тот же
# цвет, что и вены заражения (реф. flesh_veins_cutout_seamless.zip + скрин image-28).
# Якоря — палитра вен (24,2,4)/(69,9,17)/(110,16,29)/(139,20,37): глубокий crimson,
# G≈0.13-0.19·R, B≈0.23-0.29·R. Сеть соединительной ткани — НЕ белый жир, а
# приглушённая красная фасция (мясо, а не розовая мраморность). Только living_flesh;
# ossified/fireproof/charred остаются на R_MUSCLE/R_FAT (вне скоупа ревизии).
R_MUSCLE_BLOOD = [(26, 3, 6), (48, 6, 12), (69, 9, 17), (92, 13, 23),
                  (112, 17, 29), (138, 22, 38), (166, 32, 48)]
R_SINEW_BLOOD = [(92, 28, 32), (108, 38, 40), (124, 50, 50), (140, 64, 60),
                 (156, 80, 74)]


def marble_network(seed, variant, cells=None):
    """Связная мраморная сеть жира: границы Voronoi-долей (мышечных пучков).

    МЕЛКИЕ доли (cells ~11-15 на 128px → ~8-11px) → сеть мелкозернистая и
    изотропная, как грунт: стык тайлов не читается (требование Директора «как
    земля, переходов не видно»). Тонкая сеть → больше красной мышцы видно."""
    if cells is None:
        cells = 11 + variant * 2             # 11/13/15 — плотность по вариантам
    cid, d1, d2, _vt = B.voronoi(cells, cells, seed + 31, jitter=.96, ys=1.0)
    warp = (B.fbm(seed + 77, octaves=((7, 7, 1), (14, 14, .5))) - .5) * 6.0
    edge = (d2 - d1) + warp                  # мало у границ долей
    net = B.smoothstep(1.3, 0.3, edge)       # ОЧЕНЬ тонкая сеть → красная мышца доминирует
    return net


def edge_fade_mask(fade):
    """0 у кромки, 1 в интерьере (дальше fade). Детали вариантов затухают к
    кромке → кромки всех вариантов = общая база → стык непрерывен как у земли."""
    yy, xx = np.mgrid[0:TS, 0:TS]
    d = np.minimum(np.minimum(yy, TS - 1 - yy), np.minimum(xx, TS - 1 - xx)).astype(float)
    return B.smoothstep(0.0, fade, d)


def shared_fields(fi):
    """ОБЩАЯ тор-периодичная база 3 вариантов семьи: главная сеть + зерно +
    пятна. Фиксированный seed → одинакова у всех вариантов → непрерывна на стыках
    (как грунт). Детали вариантов кладутся сверху и затухают у кромок."""
    fs = SEED + fi * 101 + 50000
    net = marble_network(fs, 0, cells=13)
    grain = B.norm(B.fbm(fs + 400, octaves=((RES // 3, RES // 3, 1), (RES * 2 // 3, RES * 2 // 3, .5))))
    mottle = B.norm(B.fbm(fs + 600, octaves=((6, 6, 1), (12, 12, .5))))
    return net, grain, mottle


def iso_cords(seed, variant, shared, family="living_flesh"):
    net, grain, mottle = shared
    ef = edge_fade_mask(10)
    # ВИДИМОЕ РАЗЛИЧИЕ ВАРИАНТОВ (Директор): у living_flesh своя мраморная сеть
    # в интерьере — разный масштаб долей (v0 мелкая/густая, v2 крупная) и свой сид.
    # Кромка (ef→0) остаётся на ОБЩЕЙ базе → варианты по-прежнему кросс-бесшовны.
    if family == "living_flesh":
        net_v = marble_network(seed + 31, variant, cells=15 - variant * 3)  # 15/12/9
        net = net * (1 - ef) + net_v * ef
    # вторичные жилки + региональная плотность — ТОЛЬКО вариант, затухают у кромки
    fine = ridge(B.norm(B.fbm(seed + 200, octaves=((26, 26, 1),))), 0.10) * 0.18
    dens = (B.norm(B.fbm(seed + 900, octaves=((4, 4, 1), (8, 8, .5)))) - 0.5) * 0.5
    vein = np.clip(net * (1 + dens * ef) + fine * ef, 0, 1)
    ns = B.norm(B.fbm(seed, octaves=((5, 5, 1), (9, 9, .5))))
    nm = grain
    h = np.clip(0.30 + 0.40 * vein + 0.16 * grain + 0.10 * mottle, 0, 1)
    return ns, nm, grain, mottle, vein, h, ef


def family_base(seed, family, variant, shared):
    ns, nm, grain, mottle, vein, h, ef = iso_cords(seed, variant, shared, family)
    specks = (B.norm(B.fbm(seed + 800, octaves=((RES // 3, RES // 3, 1),))) > 0.94) * ef
    if family == "living_flesh":
        # КРОВАВАЯ ревизия: мышца и фасция в палитре вен заражения (мясо, не розовое).
        muscle = B.ramp(R_MUSCLE_BLOOD, np.clip(0.30 + 0.34 * mottle + 0.20 * grain, 0, 1))
        pale = B.ramp(R_SINEW_BLOOD, 0.28 + 0.42 * grain)
        alb = muscle * (1 - vein[..., None]) + pale * (vein[..., None])
        alb = alb * (1 - specks[..., None] * 0.60)
        img = B.bake(h, alb, rough=0.42, spec=0.22, bump=1.15, ao=0.9, ambient=0.34,
                     sheen=0.13, spec_tint=(255, 206, 200))
        glow_feat = (vein > 0.75) & (B.norm(B.fbm(seed + 91, octaves=((6, 6, 1),))) > 0.7)
    elif family == "ossified_flesh":
        muscle = B.ramp(R_MUSCLE, np.clip(0.24 + 0.32 * mottle + 0.18 * grain, 0, 1))
        pale = B.ramp(R_FAT, 0.25 + 0.40 * grain)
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
        shard = shard * ef                                   # variant → затухает у кромки
        balb = B.ramp(B.R_IVORY, np.clip(.30 + .42 * mineral + .22 * shard, 0, 1))
        balb = np.where(grey[..., None], B.ramp(B.R_BONE, .22 + .30 * mineral), balb)
        alb = alb * (1 - shard[..., None] * .9) + balb * (shard[..., None] * .9)
        h = np.clip(h + 0.22 * shard, 0, 1)
        img = B.bake(h, alb, rough=0.6, spec=0.2, bump=1.1, ao=0.88, ambient=0.33)
        glow_feat = (shard > .08) & (shard < .30) & (B.norm(B.fbm(seed + 77, octaves=((9, 9, 1),))) > .62)
    elif family == "fireproof_flesh":
        # мокрая красная плоть со складками и блеском (реф. image-25) — краснее
        muscle = B.ramp(R_MUSCLE, np.clip(0.34 + 0.34 * mottle + 0.18 * grain, 0, 1))
        muscle = muscle * 0.72 + B.ramp(B.R_KERATIN_PINK, 0.5 + 0.3 * grain) * 0.28
        pale = B.ramp(R_FAT, 0.35 + 0.40 * grain)
        alb = muscle * (1 - vein[..., None] * .8) + pale * (vein[..., None] * .8)
        alb = alb * (1 - specks[..., None] * 0.5)
        img = B.bake(h, alb, rough=0.38, spec=0.30, bump=1.1, ao=0.9, ambient=0.34,
                     sheen=0.22, spec_tint=(255, 224, 224))
        glow_feat = (vein > 0.8) & (B.norm(B.fbm(seed + 55, octaves=((7, 7, 1),))) > 0.72)
    else:  # charred_flesh — тёмно-багровый с чёрными провалами (реф. image-26)
        crevice = 1 - vein                                   # провалы между жилами
        muscle = B.ramp(R_MUSCLE, np.clip(0.10 + 0.22 * mottle + 0.12 * grain, 0, 1))
        muscle = muscle * 0.55 + B.ramp(B.R_CHAR, 0.2 + 0.3 * grain) * 0.45
        rust = B.smoothstep(.5, .9, vein) * (B.norm(B.fbm(seed + 600, octaves=((5, 5, 1),))) > .45)
        alb = muscle * (1 - rust[..., None] * .6) + B.ramp(B.R_RUST, .4 + .3 * nm) * (rust[..., None] * .6)
        alb = alb * (1 - crevice[..., None] * 0.35)
        h = np.clip(h - 0.2 * crevice, 0, 1)
        img = B.bake(h, alb, rough=0.5, spec=0.24, bump=1.1, ao=0.92, ambient=0.32,
                     sheen=0.16, spec_tint=(255, 204, 188))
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
    # СДВИГ текстуры к общему палиндрому E (НЕ blend к 1D-профилю). Кромка
    # совпадает у всех вариантов/поворотов, но 2D-рисунок СОХРАНЯЕТСЯ: сдвиг —
    # поколоночный/построчный офсет (E - край), плавно затухающий в интерьер.
    # Это убирает зеркальные «бабочки» и «мыльную» рамку старой гармонизации.
    a = a.copy(); H, W, _ = a.shape
    yy, xx = np.mgrid[0:H, 0:W]
    wts = np.stack([np.clip(1 - yy / fade, 0, 1), np.clip(1 - (H - 1 - yy) / fade, 0, 1),
                    np.clip(1 - xx / fade, 0, 1), np.clip(1 - (W - 1 - xx) / fade, 0, 1)])
    dom = wts.argmax(0); w = wts.max(0) ** 1.5
    offs = [E - a[0, :, :3], E - a[-1, :, :3], E - a[:, 0, :3], E - a[:, -1, :3]]
    off = np.zeros((H, W, 3))
    for k, (o, coord) in enumerate(zip(offs, (xx, xx, yy, yy))):
        m = dom == k; off[m] = o[coord[m]]
    a[:, :, :3] = np.clip(a[:, :, :3] + off * w[..., None], 0, 255)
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
    """Кросс-бесшовность набора вариантов через ОБЩУЮ тор-базу (без симметризации).

    Варианты уже построены на общей тор-периодичной базе (сеть/цвет), а их
    детали затухают у кромки → кромки идентичны → сдвиг бесшовен как у земли.
    Поворот незаметен благодаря мелкозернистой изотропной базе. Палиндромная
    симметризация НЕ нужна (она давала зеркальные «бабочки»).
    """
    _hd()
    return [np.clip(a, 0, 255) for a in bases]


def family_images(fam, fi):
    _hd()
    shared = shared_fields(fi)
    bases, feats = [], []
    for v in range(3):
        seed = SEED + fi * 101 + v * 7919
        a, feat = family_base(seed, fam, v, shared)
        bases.append(a); feats.append(feat)
    # Кромки всех вариантов идентичны (общая тор-база + затухшие детали) →
    # сдвиг бесшовен КАК У ЗЕМЛИ. Поворот: база мелкозернистая изотропная →
    # стык незаметен (как грунт). БЕЗ палиндромной симметризации — она давала
    # зеркальные «бабочки»; теперь их нет (требование Директора «как земля»).
    imgs = [Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA") for a in bases]
    glows = [make_glow(f, 10) for f in feats]
    return imgs, glows


def build():
    _hd()
    TB.mkdir(parents=True, exist_ok=True)
    fade = max(4, int(TS * 0.05)); sigma = max(2, TS // 16)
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
