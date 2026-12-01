#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""biome_block_suite.py — BIOME BLOCK SUITE, редакция 3: НАСЛОЕННОСТЬ + ВАРИАНТЫ.

ЧТО ЗАБРАКОВАЛ ДИРЕКТОР В РЕДАКЦИИ 2. На сетке 8x8 живой плоти виден один и тот
же мотив — «розовая палочка»: один доминирующий тяж повторяется 64 раза. И вся
фактура лежит в ОДНОЙ плоскости: нормали дают объём каждого тяжа, но глубины
как таковой нет.

ЧТО СДЕЛАНО В РЕДАКЦИИ 3.
  1. НАСЛОЕННОСТЬ (strata): каждый блок собирается из ТРЁХ слоёв — глубина,
     середина, внешняя ткань. Верхний перекрывает нижний по маске покрытия,
     падает на него тенью (сдвиг по свету + размытие), даёт подповерхностную
     кромку; нижние слои смещены параллаксом, самый глубокий затемнён,
     обесцвечен и размыт. В провалах между тяжами виден нижележащий слой.
  2. ТРИ ВАРИАНТА на блок, КРОСС-БЕСШОВНЫЕ между собой (cross_seamless):
     кромка всех вариантов приводится к кромке варианта 0, поэтому любой стык
     A|B даёт ту же пару столбцов, что и внутренний шов варианта 0. Игра
     раскладывает варианты случайно, и шов не читается.
  3. АНИМАЦИИ УБРАНЫ полностью (решение Директора): ни phase, ни .mcmeta.
     Старые .mcmeta снимаются при сборке.
  4. ТОНАЛЬНАЯ МОДУЛЯЦИЯ вдоль тяжа (tonal): без неё тяж равномерно яркий и
     узнаётся как повторяющийся мотив.

Разрешение 64² (разрешено Директором для блоков). Текстуры существ не тронуты.
Бесшовность конструкцией: периодический value-noise + целочисленный сдвиг
координат (произвольный поворот ломает тор — проверено численно).

ПАЛИТРА (PALETTE.md §0): нервы/синапсы/капилляры — ЦИАН (0,255,255);
жар (жерла пор, тление) — Р-3 (255,92,57).
ЦВЕТОВЫЕ ЭТАЛОНЫ jar 3.7.3 вшиты как FAMILY_STATS, финальный grade() сажает
тон и контраст в конверт релизной семьи.

СДАЧА «both»: канонические имена ТЗ (+_v1/_v2) и перезапись игровых _0.._3.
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
# розовый отлив кератина: эталон jar не монохромен, у него серо-фиолетовые
# складки с розовым. Почти серая рампа даёт всего ~500 цветов (каналы движутся
# синхронно), поэтому нужна НЕЗАВИСИМАЯ от яркости хроматическая вариация.
R_KERATIN_PINK = [(30, 18, 22), (52, 32, 38), (74, 46, 53), (98, 62, 70),
                  (122, 80, 88), (148, 100, 108), (176, 126, 132)]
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
        # ДОНОРОМ не может быть сам выброс: кластер из 2-3 соседних «искр»
        # заменял друг друга ОДНОВРЕМЕННО и проход осциллировал, не сходясь
        # (у почвы variant 2 держались 3 одиночки при 12 проходах). Берём
        # только заведомо хорошие соседи — тогда расстояние 0 и сходимость.
        nbad = np.stack([np.roll(np.roll(bad, dy, 0), dx, 1)
                         for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                         if (dx, dy) != (0, 0)])
        good = nops & ~nbad
        # если все соседи-выбросы (плотный кластер) — откатываемся к непрозрачным
        good = np.where(good.any(axis=0), good, nops)
        dist = np.where(good, np.abs(nl - lum[None]), 1e9)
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
                dy = abs(y + .5 - cy)
                dx = min(dx, TS - dx)
                dy = min(dy, TS - dy)
                # АНИЗОТРОПИЯ ПОСЛЕ сворачивания, не до: min(dy*ys, TS-dy*ys)
                # не равно min(dy,TS-dy)*ys, и на границе 0/63 расстояние
                # получалось разным — шов рвался (у кости доходил до 2.4).
                dy *= ys
                ds.append((math.hypot(dx, dy), k))
            ds.sort()
            cid[y, x], d1[y, x], d2[y, x] = ds[0][1], ds[0][0], ds[1][0]
    return cid, d1, d2, tone


# ─────────────────────────── общая ткань: жгуты ───────────────────────────


def cord_field(seed, angle=34.0, layers=None, warp_amp=13.0):
    """Многомасштабная ВОЛОКНИСТАЯ ткань — основа всей Плоти.

    Волокно задаётся АНИЗОТРОПНОЙ РЕШЁТКОЙ (pu вдоль тяжа, pv поперёк), а не
    растяжением координат: растяжение выводило частоту за Найквист и вместо
    длинных тяжей давало рябь. Частота поперёк ограничена 32 ячейками на 64 px.

    Основной слой ИЗОТРОПНЫЙ — его изолинии образуют ветвящуюся сеть с узлами
    (фасции и сосуды). Анизотропный основной слой даёт параллельные извилины
    («мозговой коралл»), поэтому наклон оставлен только тонкой фибре.

    Четвёртый параметр слоя — полутолщина в ПИКСЕЛЯХ: ширина полосы считается
    от частоты, иначе на высокочастотном слое полоса тоньше пикселя и фибра
    рвётся на точки.
    """
    if layers is None:
        layers = [(4, 4, 1.00, 4.2, 0), (8, 8, .64, 2.2, 0),
                  (13, 13, .38, 1.3, 0), (6, 26, .28, 1.1, 30)]
    Xw, Yw = warp(seed + 31, warp_amp, ((2, 2, 1.0), (4, 4, .45)))
    cord = np.zeros((TS, TS))
    for i, spec in enumerate(layers):
        pu, pv, weight, thick_px = spec[:4]
        pu, pv = _q(pu), _q(pv)
        if pv > pu * 2:
            didx = (int(spec[4]) if len(spec) > 4 else i) + int(round(angle / 30))
            u, v = pdir(Xw, Yw, didx)
        else:
            u, v = Xw, Yw
        octs = [(pu, pv, 1.0)]
        if pv * 2 <= 32 and pu * 2 <= 32:
            octs.append((pu * 2, pv * 2, .40))
        n = fbm(seed + i * 613, u, v, tuple(octs))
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


def tonal(seed, lo=0.48, hi=1.0, octaves=((3, 3, 1.0), (7, 7, .55))):
    """Модуляция яркости ВДОЛЬ тяжа.

    Без неё один тяж получается равномерно ярким и узнаётся как «розовая
    палочка», повторённая по всей сетке 8x8 — именно это забраковал Директор.
    Пятнистая модуляция делает каждый участок тяжа непохожим на соседний.
    """
    return lo + (hi - lo) * norm(fbm(seed, octaves=octaves))


# ─────────────────────────── ВИЗУАЛЬНАЯ НАСЛОЕННОСТЬ ───────────────────────────


def shift(a, dx, dy):
    """Сдвиг по тору (для тени и параллакса)."""
    return np.roll(np.roll(a, int(round(dy)), 0), int(round(dx)), 1)


def shift3(a, dx, dy):
    return np.dstack([shift(a[:, :, c], dx, dy) for c in range(a.shape[2])])


def strata(layers, rim_tint=(150, 40, 44), deep_fog=0.55, deep_blur=1):
    """Композит слоёв плоти: ГЛУБИНА → СЕРЕДИНА → ВНЕШНЯЯ ткань.

    Требование Директора: «чтобы были видны воображаемые слои — где-то глубоко
    в плоти слой, потом тот, что повыше, затем внешний поверх остальных».
    Одного рельефа недостаточно: нормали дают объём каждого тяжа, но вся ткань
    остаётся в ОДНОЙ плоскости. Наслоенность строится явно:

      * каждый следующий слой ПЕРЕКРЫВАЕТ нижний по маске покрытия `cov` —
        в провалах между тяжами виден нижележащий слой, а не пустота;
      * слой ПАДАЕТ ТЕНЬЮ на нижний: маска покрытия сдвинута по направлению
        света (свет сверху-слева → тень вправо-вниз) и размыта;
      * КРОМКА слоя просвечивает подповерхностным тёплым — так ткань читается
        мясистой, а не вырезанной из картона;
      * ПАРАЛЛАКС: нижние слои смещены относительно верхних, как при взгляде
        под углом в толщу;
      * самый глубокий слой затемнён, обесцвечен и размыт (depth of field).

    Возвращает (height, albedo, rough, spec) для бекера.
    """
    L0 = layers[0]
    col = L0["alb"].copy()
    g = col.mean(axis=2, keepdims=True)
    col = (col * 0.65 + g * 0.35) * deep_fog
    col = np.dstack([blur(col[:, :, c], deep_blur) for c in range(3)])
    h = L0["h"] * 0.35
    pa = L0.get("parallax", 3)
    col, h = shift3(col, pa, pa * 1.3), shift(h, pa, pa * 1.3)
    rough = np.full((TS, TS), float(L0.get("rough", .95)))
    spec = np.full((TS, TS), float(L0.get("spec", .04)))
    for L in layers[1:]:
        cov = np.clip(L["cov"], 0, 1)
        alb, lh = L["alb"], L["h"]
        pa = L.get("parallax", 0)
        if pa:
            cov, alb, lh = shift(cov, pa, pa * 1.3), shift3(alb, pa, pa * 1.3), shift(lh, pa, pa * 1.3)
        d = L.get("depth", 1.5)
        # тень ПАДАЕТ от слоя на нижележащий: сдвиг по свету + мягкий край.
        # Край тени резче самого покрытия — так перекрытие читается как объём.
        sh = blur(shift(cov, 1 + d, 1 + d * 1.4), 1)
        col = col * (1 - L.get("shadow", .55) * sh)[..., None]
        rim = np.clip(blur(cov, 2) - cov, 0, 1)
        col = col + rim[..., None] * (np.asarray(rim_tint, float) * L.get("rim", .35))
        col = col * (1 - cov[..., None]) + alb * cov[..., None]
        h = h * (1 - cov) + lh * cov
        rough = rough * (1 - cov) + L.get("rough", .85) * cov
        spec = spec * (1 - cov) + L.get("spec", .08) * cov
    return np.clip(h, 0, 1), np.clip(col, 0, 255), rough, spec


def layer(alb, cov, h, rough=.85, spec=.08, **kw):
    d = dict(alb=alb, cov=cov, h=h, rough=rough, spec=spec)
    d.update(kw)
    return d


# ─────────────────────────── ТЯЖИ: явный рендер волокон ───────────────────────────


def strand_path(seed, winding, n=256, amp=7.0):
    """Замкнутая на торе кривая тяжа.

    Целые числа обмотки (a,b) гарантируют замыкание: p(t+1) = p(t) + (a,b)*TS,
    то есть на торе это тот же путь. Возмущение — сумма гармоник с ЦЕЛЫМИ
    частотами, поэтому оно тоже периодично по t. Бесшовность конструкцией.
    """
    rng = np.random.default_rng(seed % (2 ** 32))
    a, b = winding
    x0, y0 = rng.random() * TS, rng.random() * TS
    t = np.linspace(0, 1, n, endpoint=False)
    px = np.zeros(n)
    py = np.zeros(n)
    for k in (1, 2, 3, 5):
        px += (rng.random() - .5) * amp / k * np.sin(2 * np.pi * k * t + rng.random() * 6.283)
        py += (rng.random() - .5) * amp / k * np.cos(2 * np.pi * k * t + rng.random() * 6.283)
    return (x0 + a * t * TS + px) % TS, (y0 + b * t * TS + py) % TS


def dist_to_path(px, py, chunk=64):
    """Расстояние до кривой по ТОРУ (векторно, чанками по памяти)."""
    best = np.full((TS, TS), 1e18)
    for s in range(0, len(px), chunk):
        cx, cy = px[s:s + chunk], py[s:s + chunk]
        dx = np.abs(GX[None] - cx[:, None, None])
        dy = np.abs(GY[None] - cy[:, None, None])
        dx = np.minimum(dx, TS - dx)
        dy = np.minimum(dy, TS - dy)
        best = np.minimum(best, (dx * dx + dy * dy).min(axis=0))
    return np.sqrt(best)


WINDINGS = [(1, 0), (0, 1), (1, 1), (1, -1), (2, 1), (1, 2), (2, -1), (1, -2),
            (3, 1), (1, -3), (3, -2), (2, 3)]


def strand_layer(seed, count, width, height, stops, t_lo, t_hi,
                 rough=.7, spec=.2, amp=7.0, striation=True, base_h=0.0):
    """Слой из ПЕРЕКРЫВАЮЩИХСЯ тяжей круглого сечения.

    Почему не изолинии шума: поле cord_field сливает все волокна операцией max
    в одну плоскую сеть — тяжи не пересекаются и не заслоняют друг друга, поэтому
    объём не читается («розовые макароны»). Здесь каждый тяж рисуется отдельной
    кривой ПО ПОРЯДКУ, от дальнего к ближнему: ближний заслоняет дальний и
    отбрасывает на него тень. Именно так устроен эталон jar.

    Сечение круглое: profile = sqrt(1-(d/r)²) — даёт и высоту, и яркость гребня.
    Радиус гуляет по пространству, поэтому тяж не выглядит макарониной.
    Вдоль тяжа идёт продольная штриховка (фибра), поперёк — тонкая рябь.
    """
    rng = np.random.default_rng((seed + 999) % (2 ** 32))
    col = np.zeros((TS, TS, 3))
    cov = np.zeros((TS, TS))
    hh = np.full((TS, TS), base_h)
    rr = np.full((TS, TS), float(rough))
    ss = np.full((TS, TS), float(spec))
    wmod = 0.72 + 0.56 * norm(fbm(seed + 13, octaves=((3, 3, 1.0), (6, 6, .5))))
    # направления РАЗВОДЯТСЯ перестановкой, а не случайным выбором: rng может
    # выдать (2,3) три раза из восьми, и все тяжи лягут параллельно — фактура
    # читается как диагональная штриховка, а не как клубок волокон
    order = rng.permutation(len(WINDINGS))
    for i in range(count):
        wd = WINDINGS[int(order[i % len(WINDINGS)])]
        px, py = strand_path(seed + i * 7717, wd, amp=amp)
        d = dist_to_path(px, py)
        r = np.maximum(1.2, width * wmod)
        prof = np.sqrt(np.clip(1.0 - (d / r) ** 2, 0, 1))
        c = smoothstep(.02, .30, prof)          # резкая кромка → читается перекрытие
        if c.max() < 1e-6:
            continue
        # продольная фибра: анизотропная решётка вдоль направления тяжа
        didx = int(rng.integers(len(DIRS)))
        su, sv = pdir(GX, GY, didx)
        stri = norm(fbm(seed + i * 313, su, sv, ((3, 30, 1.0), (6, 32, .5)))) if striation \
            else np.full((TS, TS), .5)
        # тон гуляет и ВДОЛЬ тяжа, и поперёк: равномерно окрашенный тяж
        # читается как резиновый шланг, а не как мышечный пучок
        along = norm(fbm(seed + i * 57, su, sv, ((2, 12, 1.0), (4, 24, .5))))
        tone = t_lo + (t_hi - t_lo) * np.clip(
            .26 + .46 * prof + .40 * (stri - .5) + .34 * (along - .5), 0, 1)
        salb = ramp(stops, tone)
        sh = blur(shift(c, 2, 3), 1)
        col = col * (1 - .55 * sh)[..., None]
        col = col * (1 - c[..., None]) + salb * c[..., None]
        cov = np.maximum(cov, c)
        hh = hh * (1 - c) + (base_h + height * prof) * c
        rr = rr * (1 - c) + np.clip(rough - .22 * prof + .18 * (stri - .5), .18, 1) * c
        ss = ss * (1 - c) + (spec + .18 * prof ** 3) * c
    return col, cov, hh, rr, ss


# ─────────────────────────── ЧАСТЬ 1: КВАДРАНТ ПЛОТИ ───────────────────────────


def living_flesh(seed, variant=0):
    """Живая плоть: три слоя перекрывающихся тяжей — глубина, середина, поверхность."""
    dseed = seed - variant * 7919
    # ГЛУБИНА: густой клубок тонких тёмных волокон. Общая для вариантов семьи —
    # одинаковый субстрат делает кросс-бесшовное смешивание мягким.
    dalb, dcov, dh, _, _ = strand_layer(
        dseed + 900, count=26, width=1.9, height=.20, stops=R_LIVING,
        t_lo=.04, t_hi=.34, rough=.95, spec=.04, amp=9.0, base_h=.04)
    dfib = norm(fbm(dseed + 950, octaves=((14, 14, 1.0), (28, 28, .5))))
    # фон глубины — тёмная мышечная масса, тяжи поверх неё
    dalb = dalb * dcov[..., None] + ramp(R_LIVING, .05 + .14 * dfib) * (1 - dcov[..., None])
    deep = layer(dalb, np.ones((TS, TS)), dh + .06 * dfib * (1 - dcov),
                 rough=.95, spec=.03, parallax=3)

    # СЕРЕДИНА: тяжи среднего калибра
    malb, mcov, mh, mr, ms = strand_layer(
        seed + 300, count=16, width=2.7, height=.30, stops=R_LIVING,
        t_lo=.16, t_hi=.66, rough=.80, spec=.12, amp=8.0, base_h=.26)
    mid = layer(malb, mcov, mh, rough=mr, spec=ms,
                depth=1.8, shadow=.62, rim=.34, parallax=1)

    # ПОВЕРХНОСТЬ: несколько ТОЛСТЫХ венозных жгутов, мокрые
    oalb, ocov, oh, orr, os = strand_layer(
        seed, count=8, width=4.3, height=.40, stops=R_LIVING,
        t_lo=.28, t_hi=.96, rough=.66, spec=.20, amp=6.5, base_h=.50)
    if variant % 2 == 1:
        cid, d1, _d2, tone = voronoi(4, 4, seed + 4001, jitter=.8)
        nod = np.zeros((TS, TS))
        for k, tv in tone.items():
            if tv < .76:
                continue
            nod = np.maximum(nod, np.clip(1.0 - d1 / 5.0, 0, 1) * (cid == k))
        nod = smoothstep(.20, .90, nod)
        oh = oh + .20 * nod
        oalb = oalb * (1 - nod[..., None] * .30) + nod[..., None] * np.array([188, 116, 112])
        ocov = np.maximum(ocov, nod)
    outer = layer(oalb, ocov, oh, rough=orr, spec=os,
                  depth=2.8, shadow=.70, rim=.44)

    h, alb, rough, spec = strata([deep, mid, outer])
    # МИКРОРЕЛЬЕФ + ФИБРА. Без них тяжи выглядят резиновыми шлангами: гладкая
    # поверхность и ровный тон. Мелкая продольная нить живёт и в альбедо, и в
    # высоте (малая амплитуда) — normales ловят её, но крупный объём не ломается.
    fu, fv = pdir(GX, GY, 1 + variant % 4)
    microf = norm(fbm(seed + 1900, fu, fv, ((4, 18, 1.0), (8, 22, .5))))
    grain = norm(fbm(seed + 1950, octaves=((14, 14, 1.0), (22, 22, .5))))
    alb = alb * (0.92 + 0.17 * microf)[..., None]
    h = h + .028 * microf + .016 * grain
    img = bake(h, alb, rough=rough, spec=spec, bump=.95, ao=.90, ambient=.32,
               spec_tint=(255, 214, 208), sheen=.04)
    img = grade(img, "living")
    ridge = (ocov > .6) & (oh >= np.roll(oh, 1, 1)) & (oh >= np.roll(oh, -1, 1))
    ridge &= norm(fbm(seed + 91, octaves=((5, 5, 1.0),))) > .66
    return img, mask_from(ridge, CYAN)


def ossified_flesh(seed, variant=0):
    """Окостеневшая плоть: ivory-сколы поверх тяжей поверх глубокой ткани."""
    dseed = seed - variant * 7919
    dalb, dcov, dh, _, _ = strand_layer(
        dseed + 1600, count=24, width=1.8, height=.18, stops=R_FLESH,
        t_lo=.04, t_hi=.32, rough=.95, spec=.04, amp=9.0, base_h=.04)
    deep = layer(dalb, np.ones((TS, TS)), dh, rough=.95, spec=.03, parallax=3)

    malb, mcov, mh, mr, ms = strand_layer(
        seed + 100, count=16, width=2.5, height=.28, stops=R_FLESH,
        t_lo=.14, t_hi=.70, rough=.82, spec=.12, amp=8.0, base_h=.24)
    mid = layer(malb, mcov, mh, rough=mr, spec=ms,
                depth=1.8, shadow=.60, rim=.34, parallax=1)

    # ВНЕШНИЙ — угловатые сколы остеодерм разного калибра
    cid, d1, _d2, tone = voronoi(6, 6, seed + 4200, jitter=.98, ys=.80)
    erode = norm(fbm(seed + 4300, octaves=((9, 9, 1.0), (19, 19, .5))))
    shard = np.zeros((TS, TS))
    grey = np.zeros((TS, TS), bool)
    mineral = norm(fbm(seed + 4350, octaves=((5, 5, 1.0), (11, 11, .5))))
    for k, tv in tone.items():
        if tv < .62:
            continue
        m = (cid == k)
        size = 0.34 + 0.62 * tv
        rr = np.clip(1.0 - (d1 * (0.55 + 1.15 * erode)) / (TS / 6 * size), 0, 1) * m
        shard = np.maximum(shard, smoothstep(.14, .58, rr))
        grey |= m & (tv > .94)
    balb = ramp(R_IVORY, np.clip(.30 + .42 * mineral + .22 * shard, 0, 1))
    balb = np.where(grey[..., None], ramp(R_BONE, .22 + .30 * mineral), balb)
    outer = layer(balb, shard, .54 + .20 * mineral + .16 * shard,
                  rough=.90, spec=.07, depth=2.8, shadow=.70, rim=.22)

    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(120, 44, 34))
    # минеральная крошка на сколах: гладкие ivory-плато давали малый внутренний
    # градиент, и любой тяж на кромке раздувал отношение шва до 2.4
    ou, ov = pdir(GX, GY, 2 + variant % 3)
    microo = norm(fbm(seed + 4900, ou, ov, ((5, 17, 1.0), (9, 21, .5))))
    grito = norm(fbm(seed + 4950, octaves=((13, 13, 1.0), (21, 21, .5))))
    alb = alb * (0.90 + 0.20 * microo)[..., None] * (0.93 + 0.14 * grito)[..., None]
    h = h + .030 * microo + .022 * grito
    img = grade(bake(h, alb, rough=rough, spec=spec, bump=1.05, ao=.88, ambient=.32),
                "ossified")
    seam = (shard > .08) & (shard < .28)
    seam &= norm(fbm(seed + 77, octaves=((7, 7, 1.0),))) > .62
    return img, mask_from(seam, CYAN)


def fireproof_flesh(seed, variant=0):
    """Огнеупорная плоть: перекрывающиеся кератиновые складки, поры-термоотводы.

    Эталон jar — текучие складки с ЧЁТКИМИ кромками, а не размытые пятна.
    Поэтому складки рисуются как широкие плоские тяжи (strand_layer): ближний
    лист заслоняет дальний и отбрасывает тень, кромка резкая.
    """
    dseed = seed - variant * 7919
    dalb, dcov, dh, _, _ = strand_layer(
        dseed + 2100, count=18, width=2.2, height=.16, stops=R_KERATIN,
        t_lo=.06, t_hi=.34, rough=.95, spec=.05, amp=9.0, base_h=.04)
    deep = layer(dalb, np.ones((TS, TS)), dh, rough=.95, spec=.04, parallax=3)

    malb, mcov, mh, mr, ms = strand_layer(
        seed + 300, count=11, width=4.6, height=.24, stops=R_KERATIN,
        t_lo=.18, t_hi=.68, rough=.74, spec=.14, amp=8.5, base_h=.24)
    mid = layer(malb, mcov, mh, rough=mr, spec=ms,
                depth=1.8, shadow=.60, rim=.28, parallax=1)

    # ВНЕШНИЙ — широкие плоские листы кератина
    oalb, ocov, oh, orr, os = strand_layer(
        seed, count=7, width=7.4, height=.26, stops=R_KERATIN,
        t_lo=.26, t_hi=.94, rough=.62, spec=.18, amp=7.0, base_h=.50)
    ku, kv = pdir(GX, GY, 2 + variant % 3)
    microk = norm(fbm(seed + 2900, ku, kv, ((4, 18, 1.0), (8, 22, .5))))
    gritk = norm(fbm(seed + 2950, octaves=((14, 14, 1.0), (22, 22, .5))))
    # розовый отлив гуляет независимо от яркости: почти серая рампа даёт мало
    # цветов, эталон же серо-фиолетовый с розовым
    tint = smoothstep(.25, .80, norm(fbm(seed + 2970, octaves=((3, 3, 1.0), (7, 7, .5)))))
    pink = ramp(R_KERATIN_PINK, np.clip(.24 + .50 * microk + .26 * ocov, 0, .95))
    oalb = oalb * (1 - tint[..., None] * .55) + pink * (tint[..., None] * .55)
    cid, d1, _d2, tone = voronoi(6, 6, seed + 555, jitter=.95)
    pore = np.zeros((TS, TS))
    for k, tv in tone.items():
        if tv < .72:
            continue
        pore = np.maximum(pore, np.clip(1.0 - d1 / 2.2, 0, 1) * (cid == k))
    pore = smoothstep(.25, .80, pore)
    oh = oh - .24 * pore
    oalb = oalb * (1 - pore[..., None] * .50)
    outer = layer(oalb, ocov, oh, rough=orr, spec=os,
                  depth=2.6, shadow=.66, rim=.32)

    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(126, 74, 86))
    alb = alb * (0.90 + 0.20 * microk)[..., None] * (0.93 + 0.14 * gritk)[..., None]
    h = h + .030 * microk + .022 * gritk
    img = bake(h, alb, rough=rough, spec=spec, bump=.90, ao=.88, ambient=.32,
               spec_tint=(226, 208, 220))
    img = grade(img, "fireproof", strength=.9)
    return img, mask_from(smoothstep(.55, .95, pore) > .55, R3)


def charred_flesh(seed, variant=0):
    """Обугленная плоть: корка поверх мёртвых тяжей поверх багровых карманов."""
    dseed = seed - variant * 7919
    dalb, dcov, dh, _, _ = strand_layer(
        dseed + 800, count=22, width=1.9, height=.20, stops=R_CHAR,
        t_lo=.06, t_hi=.36, rough=.95, spec=.04, amp=9.0, base_h=.04)
    pocket = smoothstep(.62, .92, norm(fbm(dseed + 811, octaves=((3, 3, 1.0), (6, 6, .5)))))
    dalb = dalb * (1 - pocket[..., None] * .85) + pocket[..., None] * np.array([92, 16, 22])
    deep = layer(dalb, np.ones((TS, TS)), dh - .16 * pocket,
                 rough=.95, spec=.04, parallax=3)

    malb, mcov, mh, mr, ms = strand_layer(
        seed + 200, count=15, width=2.6, height=.26, stops=R_CHAR,
        t_lo=.12, t_hi=.58, rough=.92, spec=.06, amp=8.0, base_h=.24)
    mid = layer(malb, mcov, mh, rough=mr, spec=ms,
                depth=1.8, shadow=.60, rim=.26, parallax=1)

    Xw, Yw = warp(seed + 511, 11.0)
    grit = norm(fbm(seed + 511, Xw, Yw, ((16, 16, 1.0), (30, 30, .55))))
    cn = fbm(seed + 4700, Xw, Yw, ((6, 6, 1.0), (11, 11, .5)))
    tear = norm(fbm(seed + 4750, Xw, Yw, ((12, 12, 1.0), (24, 24, .5))))
    crack = smoothstep(.35, .95, np.exp(-((cn - .5) / (.030 + .022 * tear)) ** 2))
    slab = smoothstep(.35, .75, norm(fbm(seed + 4800, Xw, Yw, ((3, 3, 1.0), (6, 6, .5)))))
    oalb = ramp(R_CHAR, np.clip(.10 + .26 * slab + .26 * grit, 0, .88))
    ash = smoothstep(.50, .95, slab) * smoothstep(.40, .90, grit)
    oalb = oalb * (1 - ash[..., None] * .70) + ash[..., None] * np.array([56, 62, 59])
    rust = smoothstep(.48, .92, norm(fbm(seed + 711, Xw, Yw, ((4, 4, 1.0), (9, 9, .5)))))
    rust = np.clip(rust * (0.35 + 0.85 * crack), 0, 1)
    oalb = oalb * (1 - rust[..., None] * .88) + rust[..., None] * ramp(R_RUST, .25 + .5 * grit)
    oh = .54 + .24 * slab + .10 * grit - .34 * crack
    outer = layer(oalb, smoothstep(.24, .58, slab), oh,
                  rough=.88, spec=.12, depth=2.7, shadow=.66, rim=.20)

    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(122, 44, 26), deep_fog=.62)
    img = grade(bake(h, alb, rough=rough, spec=spec, bump=1.15, ao=.90, ambient=.30,
                     spec_tint=(210, 182, 164)), "charred")
    ember = norm(fbm(seed + 911, octaves=((3, 3, 1.0), (6, 6, .4))))
    sel = ((crack > .55) | (pocket > .6)) & (ember > .84)
    return img, mask_from(sel, R3)
# ─────────────────────────── ЧАСТЬ 2: МАТРИЦА КОНВЕРСИИ ───────────────────────────


def veined_soil(seed, variant=0):
    """Перегной: глубина грунта → фибриновая сеть → комки поверхности."""
    dseed = seed - variant * 7919 + 100
    dgr = norm(fbm(dseed, octaves=((12, 12, 1.0), (26, 26, .5))))
    deep = layer(ramp(R_SOIL, np.clip(.06 + .28 * dgr, 0, .5)),
                 np.ones((TS, TS)), .12 + .16 * dgr, rough=.95, spec=.04, parallax=3)

    th, Xw, Yw = cord_field(seed + 200, angle=20 + variant * 17, warp_amp=11.0,
                            layers=[(6, 6, 1.0, 1.9, 0), (11, 11, .6, 1.2, 0),
                                    (7, 26, .45, 1.0, 22)])
    th = th * tonal(seed + 255, .55, 1.0)
    thread = smoothstep(.22, .78, th)
    mid = layer(ramp(R_FIBRIN, np.clip(.18 + .58 * th, 0, .9)), thread,
                .34 + .26 * th, rough=.86, spec=.10,
                depth=1.6, shadow=.48, rim=.18, parallax=1)

    gr = norm(fbm(seed + 300, Xw, Yw, ((14, 14, 1.0), (28, 28, .5))))
    clump = smoothstep(.40, .82, norm(fbm(seed + 350, Xw, Yw, ((4, 4, 1.0), (8, 8, .5)))))
    oalb = ramp(R_SOIL, np.clip(.14 + .46 * gr + .22 * clump, 0, .9))
    outer = layer(oalb, clump, .54 + .26 * gr + .14 * clump,
                  rough=.90, spec=.09, depth=2.4, shadow=.58, rim=.16)

    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(96, 84, 66), deep_fog=.60)
    img = bake(h, alb, rough=rough, spec=spec, bump=1.30, ao=.95, ambient=.28,
               spec_tint=(226, 220, 206))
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


def porous_bone(seed, variant=0):
    """Пористая кость: костный мозг в глубине → слои → остеоны и каверны."""
    u, v = pdir(*warp(seed + 21, 9.0), 4)
    dseed = seed - variant * 7919 + 400
    dm = norm(fbm(dseed, octaves=((9, 9, 1.0), (20, 20, .5))))
    deep = layer(ramp(R_BONE, np.clip(.04 + .22 * dm, 0, .4)),
                 np.ones((TS, TS)), .10 + .14 * dm, rough=.98, spec=.02, parallax=3)

    lay = norm(fbm(seed + 111, u, v, ((3, 8, 1.0), (6, 16, .45))))
    lay = lay * (0.55 + 0.45 * norm(fbm(seed + 133, octaves=((4, 4, 1.0), (9, 9, .5)))))
    mid = layer(ramp(R_BONE, np.clip(.20 + .46 * lay, 0, .75)),
                smoothstep(.18, .66, lay), .34 + .26 * lay,
                rough=.97, spec=.04, depth=1.6, shadow=.46, rim=.14, parallax=1)

    grain = norm(fbm(seed + 222, u, v, ((26, 26, 1.0), (32, 32, .5))))
    cid, d1, _d2, tone = voronoi(5, 5, seed + 333, jitter=.98)
    er = norm(fbm(seed + 355, octaves=((9, 9, 1.0), (20, 20, .5))))
    pore = np.zeros((TS, TS))
    for k, tv in tone.items():
        if tv < .40:
            continue
        rad = 2.0 + 5.0 * tv
        pore = np.maximum(pore, np.clip(1.0 - d1 * (0.7 + 0.7 * er) / rad, 0, 1) * (cid == k))
    pore = smoothstep(.20, .75, pore)
    oalb = ramp(R_BONE, np.clip(.28 + .40 * lay + .22 * grain, 0, .9))
    oalb = oalb * (1 - pore[..., None] * .72)
    outer = layer(oalb, smoothstep(.16, .60, lay + .2 * grain),
                  .56 + .22 * lay + .10 * grain - .34 * pore,
                  rough=.97, spec=.05, depth=2.4, shadow=.56, rim=.12)

    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(104, 96, 78), deep_fog=.58)
    alb = alb * 0.80
    img = bake(h, alb, rough=rough, spec=spec, bump=1.35, ao=.95, ambient=.30,
               spec_tint=(230, 226, 212))
    return img, empty_mask()


def necrotic_log(seed, variant=0):
    """Некротическое бревно: багровый луб в глубине → слои коры → плиты коры.

    Спил: мышечная сердцевина в глубине → годичные кольца → радиальные трещины.
    """
    ang = 12 + variant * 19
    dseed = seed - variant * 7919 + 60
    dbast = norm(fbm(dseed, octaves=((5, 5, 1.0), (11, 11, .5))))
    deep = layer(ramp(R_BAST, np.clip(.10 + .40 * dbast, 0, .7)),
                 np.ones((TS, TS)), .10 + .16 * dbast, rough=.94, spec=.05, parallax=3)

    Xw, Yw = warp(seed + 31, 10.0)
    lu, lv = pdir(Xw, Yw, 4)
    plate = norm(fbm(seed + 111, lu, lv, ((3, 9, 1.0), (6, 18, .45))))
    mid = layer(ramp(R_BARK, np.clip(.14 + .44 * plate, 0, .7)),
                smoothstep(.18, .64, plate), .32 + .26 * plate,
                rough=.92, spec=.08, depth=1.7, shadow=.50, rim=.22, parallax=1)

    cn = fbm(seed + 222, lu, lv, ((4, 10, 1.0), (8, 20, .5)))
    tear = norm(fbm(seed + 233, lu, lv, ((10, 10, 1.0), (22, 22, .5))))
    fiss = smoothstep(.30, .95, np.exp(-((cn - .5) / (.035 + .025 * tear)) ** 2))
    grit = norm(fbm(seed + 344, Xw, Yw, ((18, 18, 1.0), (32, 32, .5))))
    oalb = ramp(R_BARK, np.clip(.18 + .44 * plate + .18 * grit, 0, .9))
    bast = smoothstep(.15, .70, fiss) * smoothstep(.22, .62, norm(
        fbm(seed + 61, octaves=((5, 3, 1.0), (10, 6, .5)))))
    oalb = oalb * (1 - bast[..., None] * .85) + bast[..., None] * ramp(R_BAST, .25 + .5 * grit)
    oh = .56 + .24 * plate + .10 * grit - .32 * fiss
    outer = layer(oalb, smoothstep(.20, .62, plate), oh,
                  rough=.92, spec=.10, depth=2.6, shadow=.60, rim=.24)
    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(110, 34, 34), deep_fog=.60)
    side = bake(h, alb, rough=rough, spec=spec, bump=1.40, ao=.95, ambient=.28,
                spec_tint=(214, 200, 190))

    # ── спил
    # центр сердцевины СВОЙ у каждого варианта и смещён от центра грани:
    # концентрические кольца из одной точки дают «мишень», узнаваемую 64 раза
    rngc = np.random.default_rng((seed + 7777) % (2 ** 32))
    ccx = TS / 2 + (rngc.random() - .5) * 22.0
    ccy = TS / 2 + (rngc.random() - .5) * 22.0
    # ТОР: радиус и азимут считаются по свёрнутым дельтам. Без сворачивания
    # sqrt((GX-ccx)^2+...) не периодичен, и при смещённом центре шов спила
    # доходил до 1.41 (порог 1.35). Со сворачиванием кольца продолжаются в
    # соседний тайл, а не обрываются на кромке.
    dxr = GX - ccx
    dyr = GY - ccy
    dxr -= TS * np.round(dxr / TS)
    dyr -= TS * np.round(dyr / TS)
    r = np.sqrt(dxr ** 2 + dyr ** 2)
    a2 = np.arctan2(dyr, dxr)
    # кольца рваные: две масштаба искажения + азимутальная модуляция
    wob = (fbm(seed + 700, octaves=((3, 3, 1.0), (6, 6, .5))) * 7.0
           + fbm(seed + 730, octaves=((9, 9, 1.0),)) * 2.5
           + np.sin(a2 * 3 + seed % 7) * 1.8)
    rr = r + wob
    core = smoothstep(15.0, 5.0, rr)
    dcore = smoothstep(17.0, 4.0, rr)
    tdeep = layer(ramp(R_BAST, np.clip(.18 + .44 * dcore, 0, .8)),
                  np.ones((TS, TS)), .12 + .18 * dcore, rough=.92, spec=.06, parallax=2)
    band = np.sin(rr * .82 + np.sin(a2 * 2) * .6) * .5 + .5
    ring = smoothstep(.30, .88, band) * (0.62 + 0.38 * norm(
        fbm(seed + 740, octaves=((4, 4, 1.0), (9, 9, .5)))))
    tmid = layer(ramp(R_RING, np.clip(.20 + .50 * ring, 0, .85)),
                 smoothstep(.15, .65, ring), .34 + .24 * ring,
                 rough=.90, spec=.10, depth=1.5, shadow=.44, rim=.18, parallax=1)
    radial = smoothstep(.55, .95, np.abs(np.sin(a2 * 5 + wob * .3)))
    crack_t = radial * smoothstep(6.0, 26.0, rr)
    talb = ramp(R_RING, np.clip(.24 + .46 * ring + .16 * core, 0, .9))
    talb = talb * (1 - core[..., None] * .80) + core[..., None] * ramp(R_BAST, .30 + .45 * ring)
    talb = talb * (1 - crack_t[..., None] * .55)
    touter = layer(talb, smoothstep(.18, .62, ring + .3 * core),
                   .56 + .22 * ring + .16 * core - .30 * crack_t,
                   rough=.90, spec=.12, depth=2.3, shadow=.54, rim=.22)
    ht, at, rt, st = strata([tdeep, tmid, touter], rim_tint=(118, 40, 40), deep_fog=.62)
    top = bake(ht, at, rough=rt, spec=st, bump=1.30, ao=.90, ambient=.30)
    core_crack = (core > .35) & (np.abs(np.sin(a2 * 5 + rr * .35)) > .93)
    return side, empty_mask(), top, mask_from(core_crack, CYAN)


def spore_membrane_leaves(seed, variant=0):
    """Споровая мембрана (Cutout): глубина → волокна → кромки сквозных пор.

    Раскладка дыр ОБЩАЯ для вариантов: альфа обязана быть 0/255, смешивать её
    нельзя, а разная раскладка дала бы видимый прямоугольный стык на кромке.
    Разнообразие вариантов даёт ткань мембраны, а не расположение дыр.
    """
    base = seed - variant * 7919
    dseed = base + 500
    dmem = norm(fbm(dseed, octaves=((8, 8, 1.0), (18, 18, .5))))
    deep = layer(ramp(R_MEMB, np.clip(.06 + .28 * dmem, 0, .5)),
                 np.ones((TS, TS)), .12 + .16 * dmem, rough=.80, spec=.10, parallax=3)

    fib, Xw, Yw = cord_field(seed + 101, angle=52 + variant * 21, warp_amp=9.0,
                             layers=[(6, 6, 1.0, 2.2, 0), (12, 12, .6, 1.4, 0),
                                     (7, 26, .45, 1.1, 20)])
    fib = fib * tonal(seed + 188, .55, 1.0)
    mid = layer(ramp(R_MEMB, np.clip(.14 + .50 * fib, 0, .8)),
                smoothstep(.18, .62, fib), .34 + .26 * fib,
                rough=.62, spec=.22, depth=1.6, shadow=.46, rim=.30, parallax=1)

    cid, d1, _d2, tone = voronoi(5, 5, base + 303, jitter=.9)
    hole = np.zeros((TS, TS), bool)
    for k, tv in tone.items():
        if tv < .52:
            continue
        hole |= (cid == k) & (d1 < 2.6 + 2.4 * tv)
    rim = np.clip(1.0 - d1 / 7.0, 0, 1) * (~hole)
    rim = smoothstep(.30, .95, rim)
    oalb = ramp(R_MEMB, np.clip(.22 + .44 * fib + .26 * rim, 0, .95))
    outer = layer(oalb, smoothstep(.16, .58, fib + .3 * rim),
                  .56 + .24 * fib + .18 * rim,
                  rough=.42, spec=.42, depth=2.3, shadow=.52, rim=.36)
    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(150, 60, 56), deep_fog=.62)
    alpha = np.where(hole, 0.0, 255.0)
    img = bake(h, alb, rough=rough, spec=spec, bump=1.20, ao=.80, ambient=.30,
               spec_tint=(255, 226, 220), alpha=alpha, sheen=.08)
    gm = ((rim > .80) & (~hole)
          & (norm(fbm(base + 577, octaves=((5, 5, 1.0),))) > .60))
    return img, mask_from(gm, CYAN), int(hole.sum())


def calcified_stone(seed, variant=0):
    """Обызвествлённый камень: порода в глубине → трещины → костяные наросты."""
    dseed = seed - variant * 7919 + 200
    dr = norm(fbm(dseed, octaves=((7, 7, 1.0), (16, 16, .5))))
    deep = layer(ramp(R_STONE, np.clip(.06 + .26 * dr, 0, .5)),
                 np.ones((TS, TS)), .12 + .16 * dr, rough=.96, spec=.04, parallax=3)

    Xw, Yw = warp(seed + 31, 9.0)
    rock = norm(fbm(seed + 111, Xw, Yw, ((5, 5, 1.0), (12, 12, .5), (26, 26, .3))))
    mid = layer(ramp(R_STONE, np.clip(.16 + .48 * rock, 0, .8)),
                smoothstep(.16, .62, rock), .32 + .26 * rock,
                rough=.93, spec=.08, depth=1.6, shadow=.48, rim=.14, parallax=1)

    cid, d1, _d2, tone = voronoi(3, 3, seed + 303, jitter=.92)
    er = norm(fbm(seed + 315, octaves=((8, 8, 1.0), (18, 18, .5))))
    grow = np.zeros((TS, TS))
    for k, tv in tone.items():
        if tv < .50:
            continue
        grow = np.maximum(grow, np.clip(1.0 - d1 * (0.7 + 0.6 * er) / 14.0, 0, 1) * (cid == k))
    grow = smoothstep(.12, .58, grow)
    # гребни модулированы шумом, иначе читается регулярная диагональная решётка
    teeth = (np.sin(2 * np.pi * (5 * GX + 3 * GY) / TS
                    + 4.0 * fbm(seed + 377, octaves=((3, 3, 1.0),))) * .5 + .5) * grow
    teeth *= 0.45 + 0.55 * norm(fbm(seed + 388, octaves=((6, 6, 1.0),)))
    oalb = ramp(R_BONE, np.clip(.26 + .40 * grow + .24 * teeth, 0, .9))
    outer = layer(oalb, grow, .54 + .26 * grow + .18 * teeth,
                  rough=.90, spec=.10, depth=2.6, shadow=.60, rim=.16)
    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(92, 88, 76), deep_fog=.58)
    img = bake(h, alb, rough=rough, spec=spec, bump=1.45, ao=.95, ambient=.28)
    return img, empty_mask()


def flesh_membrane_block(seed, variant=0, binary=False):
    """Желе: светящаяся глубина → волокнистый матрикс → поверхностная плёнка."""
    dseed = seed - variant * 7919 + 202
    dvol = norm(fbm(dseed, octaves=((3, 3, 1.0), (7, 7, .5))))
    deep = layer(ramp(R_JELLY, np.clip(.14 + .50 * dvol, 0, .8)),
                 np.ones((TS, TS)), .14 + .18 * dvol, rough=.55, spec=.20, parallax=3)

    Xw, Yw = warp(seed + 45, 10.0)
    fib, _, _ = cord_field(seed + 101, angle=64 + variant * 18, warp_amp=9.0,
                           layers=[(4, 11, 1.0, 2.3, 0), (7, 19, .65, 1.6, 24),
                                   (11, 28, .40, 1.1, -16)])
    fib = fib * tonal(seed + 199, .55, 1.0)
    mid = layer(ramp(R_JELLY, np.clip(.16 + .52 * fib, 0, .85)),
                smoothstep(.18, .62, fib), .34 + .28 * fib,
                rough=.34, spec=.44, depth=1.6, shadow=.42, rim=.40, parallax=1)

    vol = norm(fbm(seed + 222, Xw, Yw, ((3, 3, 1.0), (7, 7, .5))))
    film = smoothstep(.35, .80, vol)
    oalb = ramp(R_JELLY, np.clip(.20 + .46 * vol + .34 * fib, 0, .95))
    outer = layer(oalb, film, .56 + .26 * vol + .18 * fib,
                  rough=.22, spec=.62, depth=2.2, shadow=.46, rim=.44)
    h, alb, rough, spec = strata([deep, mid, outer], rim_tint=(168, 62, 70), deep_fog=.68)

    cid, d1, _d2, tone = voronoi(3, 3, seed - variant * 7919 + 303, jitter=.75)
    core = np.clip(1.0 - d1 / 17.0, 0, 1)
    alpha = np.clip(150 + 62 * core + 26 * vol, 140, 240)
    if binary:
        pick = set(sorted(tone, key=lambda k: -tone[k])[:4])
        alpha = np.full((TS, TS), 255.0)
        for k in pick:
            alpha[(cid == k) & (d1 < 5.2)] = 0.0
        op = alpha > 0
        for _ in range(2):
            nb = sum(np.roll(np.roll(op, dy, 0), dx, 1).astype(int)
                     for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0))
            lone = op & (nb <= 1)
            hole = (~op) & (nb <= 1)
            if not lone.any() and not hole.any():
                break
            op = np.where(lone, False, np.where(hole, True, op))
        alpha = np.where(op, 255.0, 0.0)
    img = bake(h, alb, rough=rough, spec=spec, bump=1.05, ao=.65, ambient=.36,
               spec_tint=(255, 232, 232), alpha=alpha, sheen=.14)
    gm = mask_from((core > .62) & (fib > .72) & (alpha > 0), CYAN)
    return img, gm


# ─────────────────── КРОСС-БЕСШОВНЫЕ ВАРИАНТЫ ───────────────────

NVAR = 3
FADE = 7                      # ширина кромочной полосы смешивания, px
SPLIT = 4                     # радиус разделения на низкую/высокую частоту


def border_mask(fade=FADE):
    """Периодическая маска: 1 на кромке тайла, 0 глубже `fade` px.

    Функция периодична как дискретная: на x=0 и x=TS-1 значение одинаково,
    поэтому при тайлинге переход через шов непрерывен (…2,1,1,1,2…).
    """
    d = np.minimum(np.minimum(GX, TS - 1 - GX), np.minimum(GY, TS - 1 - GY))
    return 1.0 - smoothstep(0, fade, d)


def cross_seamless(imgs, masks, binary_alpha=None, fade=FADE):
    """Привести N вариантов к ОБЩЕЙ кромке — варианты стыкуются между собой.

    Требование Директора: «между собой все 3 варианта тоже должны оставаться
    бесшовными, я не должен понимать где именно шов». Обычная периодичность
    каждого тайла этого НЕ даёт: правый край варианта A и левый край B не
    связаны, и на стыке видна ступенька.

    Решение: кромка всех вариантов приводится к кромке варианта 0. Тогда любой
    стык A|B даёт ту же пару столбцов, что и внутренний шов самого варианта 0,
    то есть заведомо бесшовную. Внутрь маска плавно сходит на нет за `fade` px,
    поэтому переход не читается, а середина тайла остаётся полностью своей.

    Альфа бинарных текстур (Cutout) не смешивается — иначе появятся
    полупрозрачные тексели; для них кромка переключается жёстко по маске > .5.
    """
    if len(imgs) < 2:
        return imgs, masks
    m = border_mask(fade)[..., None]
    b = np.asarray(imgs[0].convert("RGBA")).astype(float)
    bm = [np.asarray(g.convert("RGBA")).astype(float) for g in masks]

    def lo_hi(rgb):
        lo = np.dstack([blur(rgb[:, :, c], SPLIT) for c in range(3)])
        return lo, rgb - lo

    b_lo, _ = lo_hi(b[:, :, :3])
    out_i, out_m = [imgs[0]], [masks[0]]
    hard = (m[:, :, 0] > .5)
    for k in range(1, len(imgs)):
        a = np.asarray(imgs[k].convert("RGBA")).astype(float)
        a_lo, a_hi = lo_hi(a[:, :, :3])
        # ЧАСТОТНОЕ РАЗДЕЛЕНИЕ. Ступенька на стыке — явление НИЗКОЙ частоты
        # (перепад яркости), а мелкая деталь по разные стороны шва читается как
        # обычная фактура. Поэтому к кромке варианта 0 приводим только низкую
        # частоту, а высокую оставляем свою у каждого варианта.
        #
        # Прямое смешивание картинок (как в первой попытке) делало всю кромку
        # идентичной — на сетке 8x8 появлялась видимая сетка полос каждые 64 px.
        # Здесь полоса несёт СВОЮ мелкую деталь каждого тайла и не узнаётся.
        rgb = (a_lo * (1 - m) + b_lo * m) + a_hi
        ba = binary_alpha[k] if binary_alpha else False
        if ba:
            al = np.where(hard, b[:, :, 3], a[:, :, 3])
        else:
            al = a[:, :, 3] * (1 - m[:, :, 0]) + b[:, :, 3] * m[:, :, 0]
        # больше проходов и ниже порог: смешивание низкой частоты рождает
        # новые одиночные выбросы на кромке (у почвы variant 2 их было 3)
        out_i.append(despeckle(Image.fromarray(
            np.dstack([np.clip(rgb, 0, 255), al]).round().astype(np.uint8), "RGBA"),
            thr=24, passes=12))
        g = np.asarray(masks[k].convert("RGBA")).astype(float)
        gm = np.where(hard[..., None], bm[0], g)
        out_m.append(Image.fromarray(gm.round().astype(np.uint8), "RGBA"))
    return out_i, out_m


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


def cross_seam(imgs):
    """Худший стык между РАЗНЫМИ вариантами (все упорядоченные пары, обе оси).

    Именно это проверяет требование «не должен понимать где именно шов» при
    случайной раскладке вариантов игрой.
    """
    lums = []
    for im in imgs:
        a = np.asarray(im.convert("RGBA")).astype(float)
        lums.append(a[:, :, 0] * .299 + a[:, :, 1] * .587 + a[:, :, 2] * .114)
    worst = 0.0
    for i, A in enumerate(lums):
        inner = max([abs(A[:, k] - A[:, k + 1]).mean() for k in range(TS - 1)]
                    + [abs(A[k, :] - A[k + 1, :]).mean() for k in range(TS - 1)])
        for j, B in enumerate(lums):
            if i == j:
                continue
            sx = abs(A[:, -1] - B[:, 0]).mean()
            sy = abs(A[-1, :] - B[0, :]).mean()
            if inner > 1e-9:
                worst = max(worst, sx / inner, sy / inner)
    return worst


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


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{name}.png"
    img.save(p)
    return p


def save_mask(gm, name):
    save(gm, name + "_e")
    save(gm, name + "_glowmask")


def variant_names(base):
    """Канон + два дополнительных варианта (требование Директора: 3 текстуры)."""
    return [base, base + "_v1", base + "_v2"]


def build(verbose=True):
    OUT.mkdir(parents=True, exist_ok=True)
    # АНИМАЦИЙ БОЛЬШЕ НЕТ (решение Директора). Снимаем .mcmeta прошлой редакции,
    # иначе игра продолжит анимировать статичные текстуры по старому описанию.
    for p in OUT.glob("*.mcmeta"):
        p.unlink()
    rows = []

    # КВАДРАНТ (ревизия Директора «каша при случайных поворотах»): изотропная
    # сеть тяжей из torus-fbm + общий палиндромный профиль кромок. Делегируем
    # flesh_quadrant_seamless, чтобы повторный прогон не возвращал прежние
    # направленные текстуры. Прежние генераторы QUADRANT остаются для справки.
    import flesh_quadrant_seamless as FQS
    for fam in QUADRANT:
        imgs, masks = FQS.family_images(fam, list(QUADRANT).index(fam))
        names = variant_names(fam + "_block")
        for nm, d, g in zip(names, imgs, masks):
            save(d, nm)
            save_mask(g, nm)
        # игровые слоты _0.._3 — drop-in без правок blockstate/Java.
        # Слотов в blockstate четыре, текстур по ТЗ три: _3 повторяет канон.
        for slot, src in enumerate((0, 1, 2, 0)):
            save(imgs[src], f"{fam}_{slot}")
            save_mask(masks[src], f"{fam}_{slot}")
        rows.append((names[0], imgs, masks))

    for base, fn in (("veined_soil", veined_soil), ("porous_bone_block", porous_bone),
                     ("calcified_stone", calcified_stone)):
        s0 = SEED + 5000 + len(rows) * 17
        imgs, masks = [], []
        for v in range(NVAR):
            d, g = fn(s0 + v * 7919, variant=v)
            imgs.append(d)
            masks.append(g)
        imgs, masks = cross_seamless(imgs, masks, [False] * NVAR)
        for nm, d, g in zip(variant_names(base), imgs, masks):
            save(d, nm)
            save_mask(g, nm)
        rows.append((base, imgs, masks))

    # бревно: две грани, каждая со своими тремя вариантами
    s0 = SEED + 5300
    sides, sgms, tops, tgms = [], [], [], []
    for v in range(NVAR):
        s, sg, t, tg = necrotic_log(s0 + v * 7919, variant=v)
        sides.append(s); sgms.append(sg); tops.append(t); tgms.append(tg)
    sides, sgms = cross_seamless(sides, sgms, [False] * NVAR)
    tops, tgms = cross_seamless(tops, tgms, [False] * NVAR)
    for nm, d, g in zip(variant_names("necrotic_log_side"), sides, sgms):
        save(d, nm); save_mask(g, nm)
    for nm, d, g in zip(variant_names("necrotic_log_top"), tops, tgms):
        save(d, nm); save_mask(g, nm)
    rows.append(("necrotic_log_side", sides, sgms))
    rows.append(("necrotic_log_top", tops, tgms))

    s0 = SEED + 5600
    imgs, masks = [], []
    for v in range(NVAR):
        d, g, _holes = spore_membrane_leaves(s0 + v * 7919, variant=v)
        imgs.append(d); masks.append(g)
    imgs, masks = cross_seamless(imgs, masks, [True] * NVAR)
    for nm, d, g in zip(variant_names("spore_membrane_leaves"), imgs, masks):
        save(d, nm); save_mask(g, nm)
    rows.append(("spore_membrane_leaves", imgs, masks))

    for base, binary in (("flesh_membrane_block", False),
                         ("flesh_membrane_block_binary", True)):
        s0 = SEED + 5900
        imgs, masks = [], []
        for v in range(NVAR):
            d, g = flesh_membrane_block(s0 + v * 7919, variant=v, binary=binary)
            imgs.append(d); masks.append(g)
        imgs, masks = cross_seamless(imgs, masks, [binary] * NVAR)
        for nm, d, g in zip(variant_names(base), imgs, masks):
            save(d, nm); save_mask(g, nm)
        rows.append((base, imgs, masks))

    if verbose:
        print(f"{'блок':30} {'цв':>5} {'топ%':>6} {'альфа':>12} {'шов':>6} "
              f"{'кросс':>6} {'одиноч':>6} {'эмиссив':>12}")
        for name, imgs, masks in rows:
            d, g = imgs[0], masks[0]
            st = stats(d)
            sy, sx = seam_ratio(d)
            gc = Counter(p[:3] for p in g.get_flattened_data() if p[3] > 0)
            gs = " ".join(f"{'CYAN' if k == CYAN else 'R-3' if k == R3 else k}:{v}"
                          for k, v in gc.items()) or "нет"
            print(f"{name:30} {st['colors']:5} {st['top']*100:6.2f} "
                  f"{str(st['alpha'])[:12]:>12} {max(sx,sy):5.2f} "
                  f"{cross_seam(imgs):6.2f} {lonely(d):6} {gs:>12}")
    return rows


if __name__ == "__main__":
    build()
