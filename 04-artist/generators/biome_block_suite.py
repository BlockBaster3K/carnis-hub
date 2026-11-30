#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""biome_block_suite.py — BIOME BLOCK SUITE, редакция 2: биологический хоррор.

ПОЧЕМУ ПЕРЕПИСАНО. Первая редакция квантовала фактуру в 8-16 тонов на 16x16 —
вышло «мультяшно»: плоские пятна вместо ткани. Эталон jar 3.7.3 — это 64² с
3000+ оттенков, где плоть читается за счёт ОБЪЁМА: переплетённые жгуты-сухожилия,
круглое сечение каждого тяжа, мокрый блик на гребне, чёрный провал между ними.
Директор разрешил 32²/64² для блоков — берём 64², как в релизе.

ЧТО ДЕЛАЕТ ГЕНЕРАТОР. Это не «раскраска по квантилям», а бекер материала:
  1. поле ВЫСОТ (жгуты, складки, пластины, поры) — периодический шум с доменным
     искажением, поэтому бесшовность гарантирована конструкцией;
  2. НОРМАЛИ из градиента высоты (по модулю 64 → шов не ломает освещение);
  3. Blinn-Phong: рассеянный свет сверху-слева + зеркальный блик (мокрость);
  4. AO — затенение провалов относительно размытой высоты;
  5. АЛЬБЕДО из непрерывной рампы (не кванты) + мелкая фибра/зерно.
Результат — тысячи оттенков и читаемая ткань, как в эталоне.

ПАЛИТРА (Директор + PALETTE.md §0): нервы/синапсы/капилляры — ЦИАН (0,255,255);
жар (жерла пор, тление углей) — Р-3 (255,92,57). Решение «циан + Р-3 для жара».

ЦВЕТОВЫЕ ЭТАЛОНЫ jar 3.7.3 (снято по 4 вариантам каждой семьи):
  living_flesh    mean (86,34,39)  lum p1/p50/p99 = 13/45/132   3421 цвет
  ossified_flesh  mean (89,54,47)  кость-вкрапления ivory + серые камешки
  fireproof_flesh mean (59,50,53)  гладкие серо-фиолетовые складки, розовый отлив
  charred_flesh   mean (47,34,30)  уголь + ржавчина + багровые карманы тления

СДАЧА «both»: канонические имена ТЗ + перезапись 16 игровых вариантов _0.._3.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[1]
OUT = ART / "textures" / "block"
TS = 64                      # разрешение блока: как в jar 3.7.3
CYAN = (0, 255, 255)
R3 = (255, 92, 57)
SEED = 7100

# ─────────────────────────── периодический шум (векторный) ───────────────────────────

_LAT: dict = {}


def _lat(px, py, seed):
    key = (px, py, seed)
    if key not in _LAT:
        rng = np.random.default_rng(abs(hash(key)) % (2 ** 32))
        _LAT[key] = rng.random((py, px))
    return _LAT[key]


def _sm(t):
    # квинтическая интерполяция: непрерывна и по первой производной →
    # нормали из градиента не рвутся на границах ячеек шума
    return t * t * t * (t * (t * 6 - 15) + 10)


def sample(px, py, seed, X, Y):
    """Value-noise, периодичный ровно по TS. X, Y — любые массивы координат."""
    lat = _lat(px, py, seed)
    fx = X * px / TS
    fy = Y * py / TS
    ix = np.floor(fx).astype(int)
    iy = np.floor(fy).astype(int)
    tx = _sm(fx - ix)[None, :] if fx.ndim == 1 else _sm(fx - ix)
    ty = _sm(fy - iy)[:, None] if fy.ndim == 1 else _sm(fy - iy)
    x0, x1 = ix % px, (ix + 1) % px
    y0, y1 = iy % py, (iy + 1) % py
    a = lat[y0, x0]
    b = lat[y0, x1]
    c = lat[y1, x0]
    d = lat[y1, x1]
    top = a + (b - a) * tx
    bot = c + (d - c) * tx
    return top + (bot - top) * ty


GRID = np.meshgrid(np.arange(TS, dtype=float), np.arange(TS, dtype=float))
GX, GY = GRID


def fbm(seed, X=None, Y=None, octaves=((4, 4, 1.0), (8, 8, .5), (16, 16, .25))):
    X = GX if X is None else X
    Y = GY if Y is None else Y
    s = np.zeros((TS, TS))
    w = 0.0
    for i, (px, py, amp) in enumerate(octaves):
        s += amp * sample(px, py, seed + i * 977, X, Y)
        w += amp
    return s / w


def norm(a):
    lo, hi = float(a.min()), float(a.max())
    return (a - lo) / (hi - lo) if hi > lo else np.zeros_like(a)


def warp(seed, amp, octaves=((3, 3, 1.0), (6, 6, .5))):
    """Доменное искажение: прямые линии становятся органическими извилинами."""
    wx = (fbm(seed, octaves=octaves) - .5) * 2 * amp
    wy = (fbm(seed + 5171, octaves=octaves) - .5) * 2 * amp
    return GX + wx, GY + wy


def rot(X, Y, deg, stretch=1.0):
    """Произвольный поворот. НЕ периодичен — только для вспомогательных полей."""
    a = math.radians(deg)
    u = X * math.cos(a) - Y * math.sin(a)
    v = (X * math.sin(a) + Y * math.cos(a)) * stretch
    return u, v


# ЦЕЛОЧИСЛЕННЫЕ СДВИГИ (shear) вместо поворота.
#
# Почему не поворот: любой поворот на произвольный угол ломает тор — сдвиг X
# на TS даёт приращение фазы px·cos(a), не целое, и шум на границе 0/63 не
# совпадает. Пифагоровы направления с делением на гипотенузу тоже рвут тор
# (проверено численно: расхождение поля до 0.9), а без деления частоты
# огрубляются в c раз — кератин вырождался в 154 цвета.
#
# Сдвиг u = X + kx·Y, v = Y + ky·X при ЦЕЛЫХ kx, ky периодичен ТОЧНО:
# сдвиг X на TS даёт fx += px и fy += ky·px — оба целые, индекс mod px совпадает.
# Частоты при этом не меняются, детализация сохраняется. Наклон волокна задаётся
# коэффициентами; для органической ткани сдвиг визуально неотличим от поворота.
DIRS = [(0, 0), (1, 0), (-1, 0), (2, 0), (0, 1), (0, -1)]


def pdir(X, Y, idx):
    """Периодический наклон координат целочисленным сдвигом."""
    kx, ky = DIRS[idx % len(DIRS)]
    return X + kx * Y, Y + ky * X


def _q(n, c=None):
    """Частота решётки: целая, в пределах Найквиста (<=32 при TS=64)."""
    return max(1, min(32, int(round(n))))


def blur(a, r=2):
    """Гауссово размытие по тору — для AO и мягких масок."""
    out = a.copy()
    for _ in range(r):
        out = (out * 4
               + np.roll(out, 1, 0) * 2 + np.roll(out, -1, 0) * 2
               + np.roll(out, 1, 1) * 2 + np.roll(out, -1, 1) * 2
               + np.roll(np.roll(out, 1, 0), 1, 1)
               + np.roll(np.roll(out, 1, 0), -1, 1)
               + np.roll(np.roll(out, -1, 0), 1, 1)
               + np.roll(np.roll(out, -1, 0), -1, 1)) / 16.0
    return out


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ─────────────────────────── непрерывные рампы ───────────────────────────


def ramp(stops, t):
    """Кусочно-линейная рампа: t в [0,1] → RGB float (TS,TS,3). НЕ кванты."""
    t = np.clip(t, 0.0, 1.0)
    n = len(stops) - 1
    pos = t * n
    i = np.clip(np.floor(pos).astype(int), 0, n - 1)
    f = (pos - i)[..., None]
    arr = np.asarray(stops, float)
    return arr[i] * (1 - f) + arr[i + 1] * f


# эталонные рампы сняты с jar: провал → плоть → тяж → мокрый блик
R_LIVING = [(26, 6, 10), (46, 12, 18), (68, 20, 26), (94, 31, 37),
            (122, 46, 51), (152, 70, 72), (184, 108, 106), (212, 156, 150)]
R_FLESH = [(26, 6, 9), (52, 12, 15), (84, 24, 26), (116, 40, 38),
           (148, 62, 54), (180, 92, 78)]
R_BONE = [(74, 66, 54), (104, 95, 78), (136, 126, 105), (168, 158, 136),
          (198, 190, 168), (224, 218, 200)]
R_IVORY = [(96, 88, 72), (130, 120, 98), (166, 155, 128), (198, 188, 160),
           (226, 218, 194), (244, 240, 222)]
R_KERATIN = [(22, 19, 21), (38, 33, 36), (54, 47, 51), (72, 63, 68),
             (92, 82, 88), (114, 103, 110), (140, 128, 136)]
R_CHAR = [(6, 5, 6), (16, 13, 13), (28, 22, 21), (44, 32, 28),
          (66, 46, 38), (92, 62, 46), (124, 84, 56), (156, 112, 72)]
R_RUST = [(48, 22, 12), (86, 40, 18), (124, 62, 26), (162, 92, 40), (196, 128, 66)]
R_SOIL = [(28, 22, 18), (44, 35, 28), (62, 50, 40), (82, 67, 54),
          (104, 87, 71), (128, 110, 92)]
R_FIBRIN = [(120, 112, 98), (152, 145, 130), (184, 178, 164), (214, 210, 198)]
R_BARK = [(26, 24, 22), (42, 39, 35), (58, 54, 49), (76, 71, 64),
          (96, 90, 82), (118, 112, 102)]
R_BAST = [(46, 10, 15), (76, 18, 24), (108, 28, 34), (142, 44, 48), (176, 70, 70)]
R_RING = [(84, 74, 58), (108, 96, 76), (132, 119, 96), (156, 143, 118), (180, 168, 142)]
R_STONE = [(18, 17, 20), (30, 29, 33), (44, 43, 47), (60, 59, 63),
           (78, 77, 81), (98, 97, 101)]
R_MEMB = [(38, 14, 15), (62, 24, 24), (88, 36, 35), (114, 50, 48),
          (142, 68, 64), (172, 94, 88), (200, 128, 120)]
R_JELLY = [(58, 16, 24), (86, 26, 34), (116, 38, 46), (148, 54, 62),
           (178, 76, 84), (206, 106, 112), (230, 146, 150)]


# ─────────────────────────── бекер материала ───────────────────────────


def bake(height, albedo, rough=0.5, spec=0.5, bump=2.6, ao=0.85,
         ambient=0.30, spec_tint=(255, 236, 230), alpha=None, sheen=0.0):
    """Высота + альбедо → RGBA с объёмным светом.

    height (TS,TS) в [0,1]; albedo (TS,TS,3) float; rough — шероховатость
    (0 = мокрое зеркало, 1 = сухой мат); spec — сила блика; bump — крутизна
    нормалей; ao — глубина затенения провалов; sheen — широкий мягкий отлив.
    """
    # НОРМАЛИ ИЗ СГЛАЖЕННОЙ ВЫСОТЫ. Мелкое зерно живёт в альбедо, а не в
    # рельефе: иначе градиент скачет от пикселя к пикселю, освещение искрится
    # «шахматкой» и ткань читается как шум, а не как объём. Так же поступают
    # реальные бекеры нормалей.
    h = blur(height, 1)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    nx, ny, nz = -gx * bump * TS / 8.0, -gy * bump * TS / 8.0, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln

    L = np.array([-0.46, -0.58, 0.67])
    L = L / np.linalg.norm(L)
    diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0.0, 1.0)

    H = L + np.array([0.0, 0.0, 1.0])
    H = H / np.linalg.norm(H)
    ndh = np.clip(nx * H[0] + ny * H[1] + nz * H[2], 0.0, 1.0)
    # блик ШИРОКИЙ: узкое зеркало (shin 120) даёт одиночные белые пиксели —
    # «искры» вместо мокрой кожи. Мокрость читается мягким растянутым бликом.
    shin = 3.0 + (1.0 - np.clip(rough, 0, 1)) ** 2 * 26.0
    sp = np.power(ndh, shin) * spec
    sp = blur(sp, 1)

    # AO: провал относительно размытого окружения темнее
    cav = np.clip(blur(h, 3) - h, 0.0, 1.0)
    occ = np.clip(1.0 - cav * ao * 5.0, 0.30, 1.0)
    # мягкий широкий отлив (кожа/кератин ловят свет всей плоскостью)
    sh = np.power(ndh, 3.0) * sheen

    lit = (ambient + (1.0 - ambient) * diff) * occ
    col = albedo * lit[..., None]
    st = np.asarray(spec_tint, float)
    col = col + (sp + sh)[..., None] * st
    col = np.clip(col, 0, 255)

    a = np.full((TS, TS), 255.0) if alpha is None else np.asarray(alpha, float)
    out = np.dstack([col, a]).round().astype(np.uint8)
    return despeckle(Image.fromarray(out, "RGBA"))


def despeckle(img, thr=30, passes=6):
    """Убрать одиночные пиксели-выбросы, не размывая фактуру.

    Пиксель считается выбросом, если отличается по люму БОЛЬШЕ чем на thr от
    ВСЕХ восьми соседей по тору — то есть это не край и не тяж, а одинокая
    «искра». Такой заменяется медианой соседей. Обычный blur тронул бы всю
    фактуру; здесь правятся только десятки пикселей из 4096.
    """
    arr = np.asarray(img.convert("RGBA")).astype(float)
    rgb, al = arr[:, :, :3], arr[:, :, 3]
    op = al > 0
    for _ in range(passes):
        lum = rgb[:, :, 0] * .299 + rgb[:, :, 1] * .587 + rgb[:, :, 2] * .114
        mind = np.full((TS, TS), 1e9)
        nb = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                q = np.roll(np.roll(lum, dy, 0), dx, 1)
                qo = np.roll(np.roll(op, dy, 0), dx, 1)
                mind = np.minimum(mind, np.where(qo, np.abs(lum - q), 1e9))
                nb.append(np.roll(np.roll(rgb, dy, 0), dx, 1))
        bad = (mind > thr) & op
        if not bad.any():
            break
        # Берём ЦВЕТ БЛИЖАЙШЕГО ПО ЯРКОСТИ СОСЕДА, а не медиану: медиана даёт
        # новое усреднённое значение, которое само может стать выбросом, и
        # проход не сходится. Копия соседа гарантированно снимает выброс
        # (расстояние до него = 0) и продолжает существующую деталь фактуры.
        stack = np.stack(nb)                       # (8, TS, TS, 3)
        nl = stack[:, :, :, 0] * .299 + stack[:, :, :, 1] * .587 + stack[:, :, :, 2] * .114
        # выбирать можно только НЕПРОЗРАЧНЫХ соседей: цвет дырки (альфа 0)
        # не видим, и копия такого «соседа» оставляла выброс на кромке Cutout
        nops = np.stack([np.roll(np.roll(op, dy, 0), dx, 1)
                         for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                         if (dx, dy) != (0, 0)])
        dist = np.where(nops, np.abs(nl - lum[None]), 1e9)
        pick = np.argmin(dist, axis=0)
        chosen = np.take_along_axis(stack, pick[None, ..., None], axis=0)[0]
        rgb = np.where(bad[..., None], chosen, rgb)
    return Image.fromarray(np.dstack([rgb, al]).round().astype(np.uint8), "RGBA")


# Статистика семей jar 3.7.3, снята по всем 4 вариантам (mean/std по каналам).
# Финальный грейдинг приводит новую фактуру в тот же цветовой конверт: структура
# наша, а тон и контраст — семейства. Так блоки не «спорят» с релизными.
FAMILY_STATS = {
    "living": ((85.1, 34.3, 39.8), (36.2, 22.3, 22.4)),
    "ossified": ((89.5, 53.8, 47.4), (34.0, 33.2, 29.8)),
    "fireproof": ((58.2, 47.0, 49.3), (17.0, 16.1, 17.3)),
    "charred": ((47.6, 31.9, 28.6), (25.1, 16.6, 14.5)),
}


def grade(img, family, strength=1.0):
    """Цветовой трансфер к статистике семьи (Reinhard per-channel).

    Линейное сопоставление среднего и СКО по каждому каналу. Структура не
    меняется, тон и контраст садятся ровно в конверт релизной семьи.
    """
    if family not in FAMILY_STATS:
        return img
    mean_t, std_t = FAMILY_STATS[family]
    a = np.asarray(img.convert("RGBA")).astype(float)
    rgb, alpha = a[:, :, :3], a[:, :, 3]
    for c in range(3):
        ch = rgb[:, :, c]
        m, s = ch.mean(), ch.std()
        if s < 1e-6:
            continue
        g = (ch - m) / s * std_t[c] + mean_t[c]
        rgb[:, :, c] = ch * (1 - strength) + g * strength
    out = np.dstack([np.clip(rgb, 0, 255), alpha]).round().astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def mask_from(sel, color=CYAN):
    """Маска эмиссива: строго цвет канона, альфа 0/255."""
    m = np.zeros((TS, TS, 4), np.uint8)
    m[sel] = (*color, 255)
    return Image.fromarray(m, "RGBA")


def empty_mask():
    return Image.new("RGBA", (TS, TS), (0, 0, 0, 0))


# ─────────────────────────── органические клетки ───────────────────────────


def voronoi(nx, ny, seed, jitter=0.8, ys=1.0):
    """Неправильные клетки, периодические по TS. Возвращает id, d1, d2, tone."""
    rng = np.random.default_rng(seed % (2 ** 32))
    pts, tone = [], {}
    for j in range(ny):
        for i in range(nx):
            cx = (i + .5 + jitter * (rng.random() - .5)) * TS / nx
            cy = (j + .5 + jitter * (rng.random() - .5)) * TS / ny
            k = j * nx + i
            pts.append((cx, cy, k))
            tone[k] = float(rng.random())
    cid = np.zeros((TS, TS), int)
    d1 = np.zeros((TS, TS))
    d2 = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            ds = []
            for cx, cy, k in pts:
                dx = abs(x + .5 - cx)
                dy = abs(y + .5 - cy) * ys
                dx = min(dx, TS - dx)
                dy = min(dy, TS - dy)
                ds.append((math.hypot(dx, dy), k))
            ds.sort()
            cid[y, x], d1[y, x], d2[y, x] = ds[0][1], ds[0][0], ds[1][0]
    return cid, d1, d2, tone


# ─────────────────────────── общая ткань: жгуты ───────────────────────────


def cord_field(seed, angle=34.0, layers=None, warp_amp=13.0):
    """Многомасштабная ВОЛОКНИСТАЯ ткань — основа всей Плоти.

    Волокно задаётся АНИЗОТРОПНОЙ РЕШЁТКОЙ (pu вдоль тяжа, pv поперёк), а не
    растяжением координат. Растяжение v умножало частоту ВДОЛЬ волокна и
    выводило её за Найквист (40x6=240 циклов на 64 px) — вместо длинных тяжей
    получалась рябь и зерно. Здесь pu мало (тяж длинный), pv велико (тяж тонкий).

    Частота поперёк ограничена 32 ячейками на 64 px: 2 px на волокно — предел
    детальности, дальше начинается алиасинг.
    """
    if layers is None:
        # Основной слой ИЗОТРОПНЫЙ: изолинии такого поля образуют ветвящуюся
        # сеть с узлами — как фасции и сосуды в эталоне. Анизотропный основной
        # слой даёт параллельные извилины («мозговой коралл»), это не плоть.
        # Анизотропия оставлена только тонкому слою — продольной фибре.
        # ИЕРАРХИЯ: 3-4 доминирующих толстых тяжа + средние + мелкая фибра.
        # Равновесные слои дают «спагетти» одинаковой толщины — не плоть.
        # Четвёртый параметр — полутолщина в ПИКСЕЛЯХ, не в единицах шума.
        layers = [(4, 4, 1.00, 4.2, 0), (8, 8, .64, 2.2, 0),
                  (13, 13, .38, 1.3, 0), (6, 26, .28, 1.1, 30)]
    # искажение КРУПНЫМИ волнами: мелкие октавы warp делают тяжи «червяками»,
    # эталон же — широкие плавные дуги через всю грань
    Xw, Yw = warp(seed + 31, warp_amp, ((2, 2, 1.0), (4, 4, .45)))
    cord = np.zeros((TS, TS))
    for i, spec in enumerate(layers):
        pu, pv, weight, thick_px = spec[:4]
        pu, pv = _q(pu), _q(pv)
        # СДВИГ ТОЛЬКО ДЛЯ АНИЗОТРОПНОЙ ФИБРЫ. Изотропный слой (pu==pv) после
        # сдвига вытягивается по диагонали и даёт параллельные полосы вместо
        # ветвящейся сети тяжей — проверено глазами. Наклон нужен только фибре.
        if pv > pu * 2:
            didx = (int(spec[4]) if len(spec) > 4 else i) + int(round(angle / 30))
            u, v = pdir(Xw, Yw, didx)
        else:
            u, v = Xw, Yw
        octs = [(pu, pv, 1.0)]
        if pv * 2 <= 32 and pu * 2 <= 32:
            octs.append((pu * 2, pv * 2, .40))
        n = fbm(seed + i * 613, u, v, tuple(octs))
        # ШИРИНА ПОЛОСЫ СЧИТАЕТСЯ ОТ ЧАСТОТЫ. Градиент шума ~0.3*f/TS на пиксель,
        # поэтому фиксированная ширина .03 на высокочастотном слое давала полосу
        # тоньше пикселя: фибра рвалась на точки, фон читался как «статика».
        # Полутолщина задана в пикселях и пересчитывается под частоту слоя.
        f = max(pu, pv)
        width = max(0.012, thick_px * 0.30 * f / TS)
        band = np.exp(-((n - .5) / width) ** 2)
        cord = np.maximum(cord, band * weight)
    return cord, Xw, Yw


def fiber_grain(seed, X, Y, angle=34.0, freq=26):
    """Мелкая продольная фибра: длинная вдоль тяжа, частая поперёк."""
    didx = int(round(angle / 30))
    u, v = pdir(X, Y, didx)
    return fbm(seed, u, v, ((_q(max(2, freq // 4)), _q(freq), 1.0),))


# ─────────────────────────── ЧАСТЬ 1: КВАДРАНТ ПЛОТИ ───────────────────────────


def living_flesh(seed, phase=0.0, variant=0):
    """Влажная плоть: густая волокнистая ткань, мокрые блики, тёмные провалы."""
    breath = math.sin(2 * math.pi * phase)
    ang = 34 + variant * 11
    cord, Xw, Yw = cord_field(seed, angle=ang, warp_amp=13.0)
    # ПЕРИСТАЛЬТИКА — БЕГУЩАЯ ВОЛНА, а не «дыхание» синусом.
    # sin(2π·phase) на 6 кадрах даёт 0,+.87,+.87,0,−.87,−.87 — кадры 2/3 и 5/6
    # совпадают побайтово, анимация дёргается вдвое реже заявленного. Волна с
    # пространственным сдвигом различает все 6 кадров и замыкается на торе.
    # период волны = TS (не 2·TS): иначе на границе 0/63 фаза рвётся
    # и шов перестаёт быть бесшовным
    wave = np.sin(2 * math.pi * (phase + (GX + GY) / float(TS)))
    cord = np.clip(cord * (1.0 + 0.09 * wave), 0, 1)
    # провалы между тяжами — не чёрная дыра, а тёмная ткань со своей фиброй
    cav_fib, _, _ = cord_field(seed + 900, angle=ang + 60, warp_amp=8.0,
                               layers=[(6, 18, 1.0, 1.7, 0),
                                       (10, 28, .65, 1.2, 22)])
    grain = fiber_grain(seed + 811, Xw, Yw, ang, freq=34)
    # плотность ткани гуляет крупными пятнами: есть густые участки и спокойные
    # тёмные заводи, как в эталоне. Без этого тайл выглядит частой сеткой.
    dens = 0.72 + 0.38 * norm(fbm(seed + 1201, octaves=((2, 2, 1.0), (4, 4, .5))))
    cord = np.clip(cord * dens, 0, 1)
    # ШИРОКОЕ тело тяжа даёт объём, УЗКОЕ ядро — яркий гребень. Эталон именно
    # такой: круглый тяж с тонкой светлой жилой поверх и тёмным провалом рядом.
    core = np.clip(cord, 0, 1) ** 3
    # мелкая продольная фибра ПОВЕРХ ткани: эталон густо прошит тонкими
    # нитями, без них фактура читается замыленной. Живёт в альбедо, не в рельефе.
    fine, _, _ = cord_field(seed + 1500, angle=ang + 8, warp_amp=6.0,
                            layers=[(6, 26, 1.0, 1.4, 0), (10, 30, .7, 1.1, 18),
                                    (14, 32, .5, 0.9, 6)])
    # МИКРОФИБРА: эталон прошит густой мелкой нитью, градиент люма у него
    # 14.3 против наших 10.4 — не хватало именно этого масштаба. Держим в
    # альбедо (не в рельефе), иначе освещение заискрится.
    micro, _, _ = cord_field(seed + 1700, angle=ang + 40, warp_amp=4.0,
                             layers=[(18, 32, 1.0, 0.8, 12), (24, 32, .7, 0.7, 30)])
    # заводи МЕЖДУ тяжами тёмные (у эталона p5 люма ~20), но не чёрная дыра:
    # в них живёт своя тонкая фибра. Светлый фон делал всю грань «мясным фаршем».
    base = (0.02 + 0.20 * cav_fib + 0.05 * (grain - .5)
            + 0.17 * fine + 0.13 * micro)
    tt = np.clip(base + 0.56 * cord + 0.34 * core, 0, 0.97)
    alb = ramp(R_LIVING, tt)
    h = 0.14 + 0.13 * cav_fib + 0.50 * cord + 0.02 * grain + 0.05 * wave

    rough = np.clip(0.74 - 0.42 * core, .22, .95)
    spec = 0.08 + 0.34 * core          # мокрый блик по гребню тяжа
    if variant % 2 == 1:
        cid, d1, _d2, tone = voronoi(4, 4, seed + 4001, jitter=.8)
        nod = np.zeros((TS, TS))
        for k, tv in tone.items():
            if tv < .74:
                continue
            nod = np.maximum(nod, np.clip(1.0 - d1 / 5.0, 0, 1) * (cid == k))
        nod = smoothstep(.20, .90, nod)
        h = h + 0.22 * nod
        alb = alb * (1 - nod[..., None] * .30) + nod[..., None] * np.array([188, 116, 112])
        rough = np.clip(rough - .35 * nod, .10, 1)
        spec = spec + .30 * nod

    img = bake(h, alb, rough=rough, spec=spec, bump=1.05, ao=.88,
               ambient=.33, spec_tint=(255, 214, 208), sheen=.04)
    img = grade(img, "living")
    ridge = (cord > .84) & (cord >= np.roll(cord, 1, 1)) & (cord >= np.roll(cord, -1, 1))
    ridge &= norm(fbm(seed + 55, octaves=((5, 5, 1.0),))) > .58
    return img, mask_from(ridge, CYAN)


def ossified_flesh(seed, variant=0):
    """Плоть с вросшими костяными осколками и редкими серыми камешками.

    Эталон jar — не решётка шариков: это угловатые вытянутые сколы ivory,
    утопленные в густую красную ткань, с тёмной каймой по краю и редкими
    округлыми серыми конкрециями. Форму скола рвём шумом, иначе читается горошек.
    """
    cord, Xw, Yw = cord_field(seed, angle=28 + variant * 15, warp_amp=12.0)
    grain = fiber_grain(seed + 811, Xw, Yw, 28 + variant * 15)
    cavity = norm(fbm(seed + 97, Xw, Yw, ((6, 6, 1.0), (14, 14, .6))))
    fine, _, _ = cord_field(seed + 1600, angle=28 + variant * 15, warp_amp=6.0,
                            layers=[(6, 26, 1.0, 1.4, 0), (10, 30, .7, 1.1, 18)])
    h = 0.16 + 0.16 * cavity + 0.52 * cord + 0.03 * grain
    alb = ramp(R_FLESH, np.clip(.05 + .22 * cavity + .14 * fine
                                + .56 * cord + .30 * cord ** 3, 0, 1))
    rough = np.clip(.66 - .40 * cord, .15, 1)
    spec = .24 + .42 * cord

    cid, d1, d2, tone = voronoi(7, 7, seed + 4200, jitter=.98, ys=.78)
    erode = norm(fbm(seed + 4250, Xw, Yw, ((9, 9, 1.0), (20, 20, .5))))
    shard = np.zeros((TS, TS))
    grey = np.zeros((TS, TS), bool)
    for k, tv in tone.items():
        if tv < .56:
            continue
        m = (cid == k)
        # радиус скола гуляет по азимуту и по размеру → угловатые сколы разной величины
        size = 0.34 + 0.62 * tv
        rr = np.clip(1.0 - (d1 * (0.55 + 1.15 * erode)) / (TS / 7 * size), 0, 1) * m
        shard = np.maximum(shard, smoothstep(.14, .58, rr))
        grey |= m & (tv > .94)
    mineral = norm(fbm(seed + 4300, octaves=((14, 14, 1.0), (30, 30, .5))))
    bone_alb = ramp(R_IVORY, .22 + .62 * mineral)
    bone_alb[grey] = ramp(R_STONE, .30 + .45 * mineral)[grey]
    # тёмная кайма по краю скола — он втоплен в плоть
    rim = smoothstep(.05, .35, shard) * (1 - smoothstep(.35, .70, shard))
    alb = alb * (1 - shard[..., None]) + bone_alb * shard[..., None]
    alb = alb * (1 - rim[..., None] * .55)
    h = h * (1 - shard * .62) + shard * (.50 + .16 * mineral) - rim * .16
    rough = rough * (1 - shard) + shard * .90
    spec = spec * (1 - shard) + shard * .08

    img = grade(bake(h, alb, rough=rough, spec=spec, bump=1.15, ao=.85, ambient=.32),
                "ossified")
    seam = (shard > .08) & (shard < .28)
    seam &= norm(fbm(seed + 77, octaves=((7, 7, 1.0),))) > .62
    return img, mask_from(seam, CYAN)


def fireproof_flesh(seed, variant=0):
    """Ороговевший кератин: гладкие текучие складки брони, розовый отлив.

    Эталон fireproof_flesh — плавные толстые складки задубевшей кожи, а не
    чешуйки и не чёрные дыры. Поры-термоотводы мелкие и неглубокие: жар в них
    виден, но ткань не продырявлена в ноль.
    """
    Xw, Yw = warp(seed + 11, 19.0, ((2, 2, 1.0), (4, 4, .55)))
    u, v = pdir(Xw, Yw, 1 + variant % 3)
    # дробный масштаб координат (u*1.3) ломает тор — убран
    fold = fbm(seed + 211, u, v, ((3, 3, 1.0), (6, 6, .40)))
    fold2 = fbm(seed + 311, u, v, ((5, 5, 1.0), (10, 10, .4)))
    grain = norm(fbm(seed + 411, u, v, ((24, 8, 1.0), (30, 16, .5))))
    # гребни складок: узкая изолиния даёт чёткий край, а не размытый бугор
    ridge = np.exp(-((fold - .5) / .045) ** 2)
    stri = norm(fbm(seed + 511, u, v, ((6, 28, 1.0),)))
    h = .24 + .50 * fold + .14 * fold2 + .16 * ridge + .035 * grain
    alb = ramp(R_KERATIN, np.clip(.22 + .56 * fold + .16 * fold2 + .22 * ridge
                                  + .10 * (stri - .5), 0, 1))
    crease = smoothstep(.52, .12, fold)
    alb = alb * (1 - crease[..., None] * .22) + crease[..., None] * np.array([104, 58, 68])

    cid, d1, _d2, tone = voronoi(6, 6, seed + 4500, jitter=.95)
    vent = np.zeros((TS, TS))
    for k, tv in tone.items():
        if tv < .80:
            continue
        vent = np.maximum(vent, np.clip(1.0 - d1 / 1.9, 0, 1) * (cid == k))
    vent = smoothstep(.20, .90, vent)
    h = h - .16 * vent
    alb = alb * (1 - vent[..., None] * .55)

    img = grade(bake(h, alb, rough=.52, spec=.30, bump=1.25, ao=.75, ambient=.34,
                     spec_tint=(232, 218, 230), sheen=.12), "fireproof")
    return img, mask_from(vent > .55, R3)


def charred_flesh(seed, phase=0.0, variant=0):
    """Угольная корка: рваные слои пепла, ржавые потёки, карманы тления.

    Эталон — не кладка из полигонов, а хаотичная слоистая корка: сквозь уголь
    просвечивает та же волокнистая ткань, по трещинам идут ржавые потёки,
    местами провалы багровой плоти. Поэтому основа — ткань, а трещины — тонкие
    изолинии шума, а не границы клеток Voronoi (они дают «булыжник»).
    """
    breath = math.sin(2 * math.pi * phase)
    ang = 40 + variant * 13
    tissue, Xw, Yw = cord_field(seed, angle=ang, warp_amp=12.0)
    grit = norm(fbm(seed + 511, Xw, Yw, ((16, 16, 1.0), (30, 30, .55))))
    fiber = fiber_grain(seed + 611, Xw, Yw, ang, freq=28)

    # трещины: тонкая сеть изолиний, рваная шумом
    cn = fbm(seed + 4700, Xw, Yw, ((6, 6, 1.0), (11, 11, .5)))
    tear = norm(fbm(seed + 4750, Xw, Yw, ((12, 12, 1.0), (24, 24, .5))))
    crack = np.exp(-((cn - .5) / (.030 + .022 * tear)) ** 2)
    crack = smoothstep(.35, .95, crack)

    # слои корки: крупные пятна обугливания, не клетки
    slab = smoothstep(.35, .75, norm(fbm(seed + 4800, Xw, Yw,
                                         ((3, 3, 1.0), (6, 6, .5)))))
    h = .18 + .34 * tissue + .20 * slab + .10 * grit + .04 * fiber - .30 * crack
    alb = ramp(R_CHAR, np.clip(.08 + .34 * tissue + .22 * slab + .20 * grit, 0, 1))

    # серый пепел на выступах
    ash = smoothstep(.50, .95, slab) * smoothstep(.40, .90, grit)
    alb = alb * (1 - ash[..., None] * .70) + ash[..., None] * np.array([56, 62, 59])
    # ржавые потёки по трещинам
    rust = smoothstep(.48, .92, norm(fbm(seed + 711, Xw, Yw, ((4, 4, 1.0), (9, 9, .5)))))
    rust = np.clip(rust * (0.35 + 0.85 * crack), 0, 1)
    alb = alb * (1 - rust[..., None] * .88) + rust[..., None] * ramp(R_RUST, .25 + .5 * grit)
    # карманы тления
    pocket = smoothstep(.66, .94, norm(fbm(seed + 811, octaves=((3, 3, 1.0), (6, 6, .5)))))
    ember = norm(fbm(seed + 911, octaves=((3, 3, 1.0), (6, 6, .4))))
    alb = alb * (1 - pocket[..., None] * .9) + pocket[..., None] * np.array([76, 12, 18])
    h = h - .22 * pocket
    # жар под коркой просвечивает и в диффузе: без этого все 6 кадров угля
    # совпадали побайтово и плёнка была фиктивной
    # бегущая волна тления по грани: симметричный sin даёт одинаковые кадры
    # 2/3 и 5/6, плёнка дёргается вдвое реже заявленного
    glowph = 0.5 + 0.5 * np.sin(2 * math.pi * (phase + (GX - GY) / float(TS)))
    warm = pocket * (0.35 + 0.65 * ember) * glowph
    alb = alb + warm[..., None] * np.array([34, 9, 4])

    img = grade(bake(h, alb, rough=.88, spec=.12, bump=1.25, ao=.90, ambient=.28,
                     spec_tint=(210, 182, 164)), "charred")
    sel = ((crack > .55) | (pocket > .6)) & (ember > .84 - .10 * glowph)
    return img, mask_from(sel, R3)


# ─────────────────────────── ЧАСТЬ 2: МАТРИЦА КОНВЕРСИИ ───────────────────────────


def veined_soil(seed):
    """Перегной с сетью фибриновых нитей и синапсами на узлах."""
    Xw, Yw = warp(seed + 23, 7.0)
    clod = norm(fbm(seed + 101, Xw, Yw, ((5, 5, 1.0), (11, 11, .6), (24, 24, .35))))
    grit = norm(fbm(seed + 202, Xw, Yw, ((30, 30, 1.0), (56, 56, .5))))
    h = .22 + .46 * clod + .18 * grit
    alb = ramp(R_SOIL, np.clip(.16 + .62 * clod + .24 * grit, 0, 1))

    # фибрин: тонкие ветвящиеся нити поверх перегноя
    th, _, _ = cord_field(seed + 303, angle=18, warp_amp=9.0,
                          layers=[(4, 12, 1.0, 1.6, 0), (7, 20, .65, 1.2, 30)])
    thread = smoothstep(.22, .78, th)
    alb = alb * (1 - thread[..., None]) + ramp(R_FIBRIN, .25 + .6 * grit) * thread[..., None]
    h = h + .22 * thread
    img = bake(h, alb, rough=.90, spec=.10, bump=1.35, ao=.95, ambient=.28,
               spec_tint=(226, 220, 206))
    # узел = нить имеет соседей с двух осей (разветвление), затем прореживание
    nb = sum(np.roll(thread, d, a) > .55 for a in (0, 1) for d in (-1, 1))
    nodes = (thread > .55) & (nb >= 3)
    nodes &= norm(fbm(seed + 404, octaves=((3, 3, 1.0),))) > .70
    ys, xs = np.where(nodes)
    keep = []
    for y, x in zip(ys, xs):
        if all(min(abs(x - a) % TS, TS - abs(x - a) % TS)
               + min(abs(y - b) % TS, TS - abs(y - b) % TS) >= 9 for a, b in keep):
            keep.append((x, y))
        if len(keep) >= 10:
            break
    sel = np.zeros((TS, TS), bool)
    for x, y in keep:
        sel[y, x] = True
    return img, mask_from(sel, CYAN)


def porous_bone(seed):
    """Слоистая кость: остеоны, каверны. Полностью матовая, эмиссива нет."""
    Xw, Yw = warp(seed + 27, 6.0, ((3, 3, 1.0),))
    u, v = pdir(Xw, Yw, 4)
    layer = fbm(seed + 111, u, v, ((3, 8, 1.0), (6, 16, .45)))
    grain = norm(fbm(seed + 222, Xw, Yw, ((26, 26, 1.0), (52, 52, .5))))
    h = .34 + .34 * layer + .10 * grain
    alb = ramp(R_BONE, np.clip(.20 + .58 * layer + .22 * grain, 0, 1))

    cid, d1, _d2, tone = voronoi(5, 5, seed + 333, jitter=.98)
    er = norm(fbm(seed + 355, octaves=((9, 9, 1.0), (20, 20, .5))))
    pore = np.zeros((TS, TS))
    for k, tv in tone.items():
        if tv < .40:
            continue
        rad = 2.0 + 5.0 * tv                     # каверны разного калибра
        pore = np.maximum(pore, np.clip(1.0 - d1 * (0.7 + 0.7 * er) / rad, 0, 1) * (cid == k))
    pore = smoothstep(.12, .80, pore)
    h = h - .40 * pore
    alb = alb * (1 - pore[..., None] * .62)
    # остеоны: концентрические кольца
    for cx, cy in ((17.3, 21.1), (46.8, 45.4), (33.0, 9.0)):
        dx = np.minimum((GX - cx) % TS, (cx - GX) % TS)
        dy = np.minimum((GY - cy) % TS, (cy - GY) % TS)
        r = np.hypot(dx, dy)
        ring = (np.sin(r * 1.5) * .5 + .5) * smoothstep(11.0, 4.0, r) * .35
        h = h + ring * .10
        alb = alb * (1 + ring[..., None] * .12)
    alb = np.clip(alb, 0, 255) * 0.78          # кость в био-хорроре не кремовая
    img = bake(np.clip(h, 0, 1), alb, rough=.97, spec=.05,
               bump=1.35, ao=.95, ambient=.30, spec_tint=(230, 226, 212))
    return img, empty_mask()


def necrotic_log(seed):
    """Ствол: серая кора с багровым лубом; спил — кольца и мышечная сердцевина."""
    Xw, Yw = warp(seed + 31, 8.0)
    cid, d1, d2, tone = voronoi(5, 3, seed + 41, jitter=.85, ys=.55)
    edge = d2 - d1
    plate = smoothstep(0.0, 2.2, edge)
    grain = fiber_grain(seed + 51, Xw, Yw, 88, freq=22)
    h = .24 + .44 * plate + .14 * grain
    alb = ramp(R_BARK, np.clip(.18 + .56 * plate + .26 * grain, 0, 1))
    fiss = (1.0 - plate)
    bast = smoothstep(.15, .70, fiss) * smoothstep(
        .22, .62, norm(fbm(seed + 61, octaves=((5, 3, 1.0), (10, 6, .5)))))
    alb = alb * (1 - bast[..., None]) + ramp(R_BAST, .25 + .55 * grain) * bast[..., None]
    h = h - .20 * bast
    side = bake(h, alb, rough=.92, spec=.10, bump=1.40, ao=.95, ambient=.28,
                spec_tint=(214, 200, 190))

    # ── спил
    warp_r = fbm(seed + 71, octaves=((4, 4, 1.0), (8, 8, .5)))
    dx = np.minimum((GX - 32) % TS, (32 - GX) % TS)
    dy = np.minimum((GY - 32) % TS, (32 - GY) % TS)
    ang = np.arctan2(dy, dx)
    r = np.hypot(dx, dy) + 5.0 * (warp_r - .5) + 1.6 * np.sin(3 * ang)
    band = np.sin(r * .95) * .5 + .5
    ring_grain = norm(fbm(seed + 81, octaves=((22, 22, 1.0), (44, 44, .5))))
    ht = .38 + .22 * band + .10 * ring_grain
    at = ramp(R_RING, np.clip(.22 + .56 * band + .22 * ring_grain, 0, 1))
    core = smoothstep(13.0, 7.0, r)
    at = at * (1 - core[..., None]) + ramp(R_BAST, .30 + .55 * ring_grain) * core[..., None]
    ht = ht * (1 - core * .4) + core * .52
    # радиальные трещины
    crack = np.zeros((TS, TS), bool)
    for k in range(5):
        a0 = 2 * math.pi * k / 5 + .35
        for t in np.arange(7, 30, .5):
            x = int(round(32 + t * math.cos(a0))) % TS
            y = int(round(32 + t * math.sin(a0))) % TS
            crack[y, x] = True
    ht[crack] -= .22
    at[crack] *= .45
    top = bake(np.clip(ht, 0, 1), np.clip(at, 0, 255), rough=.90, spec=.12,
               bump=1.30, ao=.90, ambient=.30)
    core_crack = (core > .35) & (np.abs(np.sin(ang * 5 + r * .35)) > .93)
    gm = mask_from(core_crack, CYAN)
    return side, empty_mask(), top, gm


def spore_membrane_leaves(seed):
    """Мембранная крона: концентрические поры, сквозные дыры. Альфа 0/255."""
    Xw, Yw = warp(seed + 37, 9.0)
    memb = norm(fbm(seed + 101, Xw, Yw, ((5, 5, 1.0), (11, 11, .55), (22, 22, .3))))
    vein, _, _ = cord_field(seed + 202, angle=52, warp_amp=8.0,
                            layers=[(4, 12, 1.0, 1.9, 0), (8, 22, .6, 1.3, 26)])
    h = .30 + .40 * memb + .26 * vein
    alb = ramp(R_MEMB, np.clip(.16 + .62 * memb + .30 * vein, 0, 1))

    cid, d1, _d2, tone = voronoi(4, 4, seed + 303, jitter=.88)
    hole = np.zeros((TS, TS))
    rim = np.zeros((TS, TS))
    for k, tv in tone.items():
        if tv < .42:
            continue
        m = (cid == k)
        hole = np.maximum(hole, np.clip(1.0 - d1 / 4.2, 0, 1) * m)
        rim = np.maximum(rim, np.clip(1.0 - np.abs(d1 - 6.0) / 2.4, 0, 1) * m)
    hole = smoothstep(.30, .62, hole)
    rim = smoothstep(.35, .85, rim)
    alb = alb * (1 - rim[..., None] * .5) + rim[..., None] * np.array([190, 110, 104])
    h = h + .18 * rim - .30 * hole
    alpha = np.where(hole > .5, 0.0, 255.0)
    img = bake(h, alb, rough=.42, spec=.42, bump=1.20, ao=.80, ambient=.30,
               spec_tint=(255, 226, 220), alpha=alpha, sheen=.08)
    gm = ((rim > .80) & (alpha > 0)
          & (norm(fbm(seed + 577, octaves=((5, 5, 1.0),))) > .60))
    return img, mask_from(gm, CYAN), int((alpha == 0).sum())


def calcified_stone(seed):
    """Тёмный камень с вросшими костяными наростами и зубовидными гребнями."""
    Xw, Yw = warp(seed + 41, 7.0)
    rock = norm(fbm(seed + 101, Xw, Yw, ((5, 5, 1.0), (12, 12, .6), (26, 26, .35))))
    grit = norm(fbm(seed + 202, Xw, Yw, ((34, 34, 1.0), (58, 58, .5))))
    h = .26 + .44 * rock + .16 * grit
    alb = ramp(R_STONE, np.clip(.16 + .60 * rock + .26 * grit, 0, 1))

    cid, d1, _d2, tone = voronoi(3, 3, seed + 303, jitter=.92)
    er = norm(fbm(seed + 315, octaves=((8, 8, 1.0), (18, 18, .5))))
    grow = np.zeros((TS, TS))
    for k, tv in tone.items():
        if tv < .50:
            continue
        grow = np.maximum(grow, np.clip(1.0 - d1 * (0.7 + 0.6 * er) / 14.0, 0, 1) * (cid == k))
    grow = smoothstep(.12, .58, grow)
    # зубовидные гребни на наростах
    # целое число периодов на 64 px — иначе гребни рвутся на шве
    teeth = (np.sin(2 * np.pi * (5 * GX + 3 * GY) / TS) * .5 + .5) * grow
    mineral = norm(fbm(seed + 404, octaves=((18, 18, 1.0), (36, 36, .5))))
    alb = alb * (1 - grow[..., None]) + ramp(R_BONE, .28 + .58 * mineral) * grow[..., None]
    h = h * (1 - grow * .5) + grow * (.60 + .18 * mineral + .10 * teeth)
    img = bake(h, alb, rough=.93, spec=.09, bump=1.45, ao=.95, ambient=.28)
    return img, empty_mask()


def flesh_membrane_block(seed, binary=False):
    """Желатиновый амортизатор: просвечивающий волокнистый матрикс."""
    Xw, Yw = warp(seed + 45, 10.0)
    fib, _, _ = cord_field(seed + 101, angle=64, warp_amp=9.0,
                           layers=[(4, 11, 1.0, 2.3, 0), (7, 19, .65, 1.6, 24),
                                   (11, 28, .40, 1.1, -16)])
    vol = norm(fbm(seed + 202, Xw, Yw, ((3, 3, 1.0), (7, 7, .5))))
    h = .26 + .40 * vol + .34 * fib
    alb = ramp(R_JELLY, np.clip(.14 + .56 * vol + .40 * fib, 0, 1))
    cid, d1, _d2, tone = voronoi(3, 3, seed + 303, jitter=.75)
    core = np.clip(1.0 - d1 / 17.0, 0, 1)
    alpha = np.clip(150 + 62 * core + 26 * vol, 140, 240)
    if binary:
        pick = set(sorted(tone, key=lambda k: -tone[k])[:4])
        alpha = np.full((TS, TS), 255.0)
        for k in pick:
            alpha[(cid == k) & (d1 < 5.2)] = 0.0
        # дырка не должна оставлять одинокий пиксель: убираем висячие тексели
        # по тору (иначе Cutout даёт «соринку» на кромке)
        op = alpha > 0
        for _ in range(2):
            nb = sum(np.roll(np.roll(op, dy, 0), dx, 1).astype(int)
                     for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                     if (dx, dy) != (0, 0))
            lone = op & (nb <= 1)
            hole = (~op) & (nb <= 1)
            if not lone.any() and not hole.any():
                break
            op = np.where(lone, False, np.where(hole, True, op))
        alpha = np.where(op, 255.0, 0.0)
    img = bake(h, alb, rough=.22, spec=.62, bump=1.05, ao=.65, ambient=.36,
               spec_tint=(255, 232, 232), alpha=alpha, sheen=.14)
    gm = mask_from((core > .62) & (fib > .72) & (alpha > 0), CYAN)
    return img, gm


# ─────────────────────────── метрики приёмки ───────────────────────────


def stats(img):
    d = list(img.get_flattened_data())
    c = Counter(p[:3] for p in d if p[3] > 0)
    n = sum(c.values())
    return {"colors": len(c), "top": (c.most_common(1)[0][1] / n) if n else 0.0,
            "alpha": sorted({p[3] for p in d}), "opaque": n}


def seam_ratio(img):
    """Шов против внутренних границ: seam / max(interior). Порог <= 1.35."""
    a = np.asarray(img.convert("RGBA")).astype(float)
    lum = a[:, :, 0] * .299 + a[:, :, 1] * .587 + a[:, :, 2] * .114
    out = []
    for axis in (0, 1):
        if axis == 1:
            inner = [abs(lum[:, i] - lum[:, i + 1]).mean() for i in range(TS - 1)]
            seam = abs(lum[:, 0] - lum[:, -1]).mean()
        else:
            inner = [abs(lum[i, :] - lum[i + 1, :]).mean() for i in range(TS - 1)]
            seam = abs(lum[0, :] - lum[-1, :]).mean()
        mx = max(inner) if inner else 0.0
        out.append(seam / mx if mx > 1e-9 else 1.0)
    return out


def lonely(img, thr=30):
    """Одиночные пиксели-выбросы («шахматка»). Векторно по тору."""
    a = np.asarray(img.convert("RGBA")).astype(float)
    lum = a[:, :, 0] * .299 + a[:, :, 1] * .587 + a[:, :, 2] * .114
    op = a[:, :, 3] > 0
    mind = np.full((TS, TS), 1e9)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            q = np.roll(np.roll(lum, dy, 0), dx, 1)
            qo = np.roll(np.roll(op, dy, 0), dx, 1)
            d = np.where(qo, np.abs(lum - q), 1e9)
            mind = np.minimum(mind, d)
    return int(((mind > thr) & op).sum())


# ─────────────────────────── сборка ───────────────────────────

QUADRANT = {"living_flesh": living_flesh, "ossified_flesh": ossified_flesh,
            "fireproof_flesh": fireproof_flesh, "charred_flesh": charred_flesh}
ANIMATED = {"living_flesh": 6, "charred_flesh": 6}
FRAMETIME = {"living_flesh": 5, "charred_flesh": 7}


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{name}.png"
    img.save(p)
    return p


def save_mask(gm, name):
    save(gm, name + "_e")
    save(gm, name + "_glowmask")


def strip(frames, name, frametime):
    s = Image.new("RGBA", (TS, TS * len(frames)), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.paste(f, (0, i * TS))
    save(s, name)
    meta = {"animation": {"frametime": frametime, "interpolate": True,
                          "frames": list(range(len(frames)))}}
    (OUT / f"{name}.png.mcmeta").write_text(json.dumps(meta, indent=2) + "\n")
    return s


def build(verbose=True):
    rows = []
    for fam, fn in QUADRANT.items():
        nf = ANIMATED.get(fam, 1)
        for v in range(4):
            seed = SEED + v * 31 + list(QUADRANT).index(fam) * 101
            name = f"{fam}_{v}"
            if nf > 1:
                dfs, gms = [], []
                for k in range(nf):
                    d, g = fn(seed, phase=k / nf, variant=v)
                    dfs.append(d)
                    gms.append(g)
                strip(dfs, name, FRAMETIME[fam])
                strip(gms, name + "_e", FRAMETIME[fam])
                strip(gms, name + "_glowmask", FRAMETIME[fam])
                d, g = dfs[0], gms[0]
            else:
                d, g = fn(seed, variant=v)
                save(d, name)
                save_mask(g, name)
            if v == 0:
                canon = fam + "_block"
                if nf > 1:
                    strip(dfs, canon, FRAMETIME[fam])
                    strip(gms, canon + "_e", FRAMETIME[fam])
                    strip(gms, canon + "_glowmask", FRAMETIME[fam])
                else:
                    save(d, canon)
                    save_mask(g, canon)
                rows.append((canon, d, g))
    for name, fn in (("veined_soil", veined_soil), ("porous_bone_block", porous_bone),
                     ("calcified_stone", calcified_stone)):
        d, g = fn(SEED + 5000 + len(rows) * 17)
        save(d, name)
        save_mask(g, name)
        rows.append((name, d, g))
    s, sg, t, tg = necrotic_log(SEED + 5300)
    save(s, "necrotic_log_side")
    save_mask(sg, "necrotic_log_side")
    save(t, "necrotic_log_top")
    save_mask(tg, "necrotic_log_top")
    rows += [("necrotic_log_side", s, sg), ("necrotic_log_top", t, tg)]
    lv, lg, holes = spore_membrane_leaves(SEED + 5600)
    save(lv, "spore_membrane_leaves")
    save_mask(lg, "spore_membrane_leaves")
    rows.append(("spore_membrane_leaves", lv, lg))
    jm, jg = flesh_membrane_block(SEED + 5900, binary=False)
    save(jm, "flesh_membrane_block")
    save_mask(jg, "flesh_membrane_block")
    rows.append(("flesh_membrane_block", jm, jg))
    jb, jbg = flesh_membrane_block(SEED + 5900, binary=True)
    save(jb, "flesh_membrane_block_binary")
    save_mask(jbg, "flesh_membrane_block_binary")
    rows.append(("flesh_membrane_block_binary", jb, jbg))

    if verbose:
        print(f"{'блок':32} {'цв':>5} {'топ%':>6} {'альфа':>12} {'шов X/Y':>11} "
              f"{'одиноч':>6} {'эмиссив':>14}")
        for name, d, g in rows:
            st = stats(d)
            sy, sx = seam_ratio(d)
            gc = Counter(p[:3] for p in g.get_flattened_data() if p[3] > 0)
            gs = " ".join(f"{'CYAN' if k == CYAN else 'R-3' if k == R3 else k}:{v}"
                          for k, v in gc.items()) or "нет"
            print(f"{name:32} {st['colors']:5} {st['top']*100:6.2f} "
                  f"{str(st['alpha'])[:12]:>12} {sx:4.2f}/{sy:<4.2f} "
                  f"{lonely(d):6} {gs:>14}")
    return rows


if __name__ == "__main__":
    build()
