#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""biome_block_suite.py — BIOME BLOCK SUITE: Квадрант Плоти + Матрица конверсии.

10 блоков, 16x16, тексель 1:1, стандартная геометрия Minecraft (куб 16³).

БЕСШОВНОСТЬ ГАРАНТИРУЕТСЯ КОНСТРУКЦИЕЙ, а не подгонкой: весь шум — периодический
value-noise на решётке, которая ЗАМЫКАЕТСЯ на 16 пикселях (индексы берутся по
модулю периода, координата нормируется как x*period/16). Любая функция от такого
шума автоматически совпадает на границах 0 и 15. Никаких пост-склеек краёв.

ПАЛИТРА (Директор + PALETTE.md §0):
  нервы / синапсы / капилляры  → ЦИАН (0,255,255)
  жар (жерла пор, тление углей) → Р-3 (255,92,57)  ← не-нервное свечение, §0 разрешает
Решение Директора 2026-11-29 (ask_user): «циан + Р-3 для жара».

ЦВЕТОВЫЕ ЭТАЛОНЫ сняты по факту с jar 3.7.3 (living_flesh_0..3 и др., 64²):
  living_flesh    mean (85,34,40)   p5 (41,5,11)    p95 (143,82,88)
  ossified_flesh  mean (89,54,47)   кость (144,124,108)
  fireproof_flesh mean (58,47,49)   серо-фиолетовый кератин
  charred_flesh   mean (48,32,29)   p5 (8,8,8) — почти чёрный
Новые 16² держат те же семьи, но набраны как пиксель-арт по квантилям (§5 PALETTE).

СДАЧА (ask_user «both»): канонические имена ТЗ + перезапись 16 игровых вариантов
квадранта (_0.._3), чтобы улучшение было видно в игре без правок blockstate/Java.
"""
from __future__ import annotations
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[1]
OUT = ART / "textures" / "block"
TS = 16
CYAN = (0, 255, 255)
R3 = (255, 92, 57)
SEED = 7100

# ─────────────────────────── периодический шум ───────────────────────────


def _lat(px, py, seed):
    rng = random.Random(seed)
    return [[rng.random() for _ in range(px)] for _ in range(py)]


def _sm(t):
    return t * t * (3 - 2 * t)


def pnoise(x, y, px, py, seed):
    """Value-noise, периодичный ровно по 16 px по обеим осям."""
    lat = _lat(px, py, seed)
    fx = x * px / TS
    fy = y * py / TS
    ix, iy = math.floor(fx), math.floor(fy)
    tx, ty = _sm(fx - ix), _sm(fy - iy)
    x0, x1 = ix % px, (ix + 1) % px
    y0, y1 = iy % py, (iy + 1) % py
    a = lat[y0][x0] + (lat[y0][x1] - lat[y0][x0]) * tx
    b = lat[y1][x0] + (lat[y1][x1] - lat[y1][x0]) * tx
    return a + (b - a) * ty


def field(fn):
    """Поле 16x16 из скалярной функции."""
    return np.array([[fn(x, y) for x in range(TS)] for y in range(TS)], float)


def fbm(x, y, seed, octaves=((2, 2, 1.0), (4, 4, 0.5), (8, 8, 0.25))):
    s = w = 0.0
    for i, (px, py, amp) in enumerate(octaves):
        s += amp * pnoise(x, y, px, py, seed + i * 97)
        w += amp
    return s / w


def norm(a):
    lo, hi = a.min(), a.max()
    return (a - lo) / (hi - lo) if hi > lo else np.zeros_like(a)


def wrap_shift(a, dx, dy):
    return np.roll(np.roll(a, dy, axis=0), dx, axis=1)


# ─────────────────────────── квантильная покраска ───────────────────────────


def quantize(score, ramp, alpha=None, mask=None):
    """Квантильное разбиение (§5 PALETTE.md): каждый тон получает ~1/N пикселей.

    Guarantees: цветов >= len(ramp), доля топа ~1/N (порог 35% с запасом).
    Поле score пространственно связное (fbm), поэтому области цельные, а не рябь.
    """
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    px = img.load()
    idx = [(score[y, x], x, y) for y in range(TS) for x in range(TS)
           if mask is None or mask[y, x]]
    idx.sort()
    n = len(idx)
    tone = {}
    for i, (_s, x, y) in enumerate(idx):
        tone[(x, y)] = ramp[min(len(ramp) - 1, i * len(ramp) // max(1, n))]
    for y in range(TS):
        for x in range(TS):
            if (x, y) not in tone:
                continue
            a = 255 if alpha is None else int(alpha[y, x])
            px[x, y] = tone[(x, y)] + (a,)
    return img


def despeckle(img, ramp, thr=26):
    """Убирает одиночные пиксели-выбросы (эффект «шахматной доски» издалека).

    Пиксель, отличающийся от ВСЕХ 8 соседей больше чем на thr по люму,
    подменяется медианой соседей. Соседи берутся по модулю → бесшовность цела.
    """
    px = img.load()
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    changes = []
    for y in range(TS):
        for x in range(TS):
            c = px[x, y]
            if c[3] == 0:
                continue
            nb = [px[(x + dx) % TS, (y + dy) % TS]
                  for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy)]
            nb = [q for q in nb if q[3] > 0]
            if not nb:
                continue
            l = lum(c)
            if all(abs(l - lum(q)) > thr for q in nb):
                med = sorted(nb, key=lum)[len(nb) // 2]
                changes.append((x, y, med[:3] + (c[3],)))
    for x, y, c in changes:
        px[x, y] = c
    return len(changes)


def put(img, x, y, rgb, a=255):
    img.load()[x % TS, y % TS] = rgb + (a,)


def mask_new():
    m = Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    return m


def stats(img):
    d = list(img.get_flattened_data())
    c = Counter(p[:3] for p in d if p[3] > 0)
    n = sum(c.values())
    return {"colors": len(c), "top": (c.most_common(1)[0][1] / n) if n else 0.0,
            "alpha": sorted({p[3] for p in d}), "opaque": n}


def seam_ratio(img):
    """Шов против внутренних границ: seam / max(interior).

    Текстура бесшовна по построению (периодический шум), поэтому wrap-граница —
    просто ещё одна граница между соседями. Честный критерий: перепад на шве НЕ
    ПРЕВЫШАЕТ самый крутой внутренний перепад. Порог гейта <= 1.05.

    Почему не среднее и не перцентиль: у поля с постоянным наклоном (расстояние
    до центра блоба) ВСЕ границы одинаково крутые, и перцентиль даёт 1.0 при
    идеально бесшовной текстуре. Отношение к максимуму этого артефакта не имеет.
    """
    a = np.asarray(img.convert("RGBA")).astype(float)
    lum = a[:, :, 0] * 0.299 + a[:, :, 1] * 0.587 + a[:, :, 2] * 0.114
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


def banding(img):
    """Полосатость: доля разброса, объяснённая градиентом по строкам/столбцам.

    Ловит «видимую сетку при 4x4»: если среднее по столбцу сильно гуляет, тайлинг
    читается как полосы/шахматка даже при идеальном шве. Порог гейта <= 0.42.
    """
    a = np.asarray(img.convert("RGBA")).astype(float)
    lum = a[:, :, 0] * 0.299 + a[:, :, 1] * 0.587 + a[:, :, 2] * 0.114
    s = lum.std()
    if s < 1e-9:
        return [0.0, 0.0]
    return [lum.mean(axis=0).std() / s, lum.mean(axis=1).std() / s]


def lonely(img, thr=30):
    """Одиночные пиксели-выбросы (эффект «шахматной доски» издалека)."""
    px = img.load()
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    n = 0
    for y in range(TS):
        for x in range(TS):
            c = px[x, y]
            if c[3] == 0:
                continue
            nb = [px[(x + dx) % TS, (y + dy) % TS]
                  for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy)]
            nb = [q for q in nb if q[3] > 0]
            if nb and all(abs(lum(c) - lum(q)) > thr for q in nb):
                n += 1
    return n


# ─────────────────────────── рампы семей (эталоны jar) ───────────────────────────

RAMPS = {
    "living": [(36, 7, 14), (50, 13, 21), (64, 20, 29), (77, 28, 38),
               (91, 37, 47), (107, 49, 58), (124, 64, 72), (143, 82, 88)],
    "living_vein": [(58, 16, 26), (74, 22, 34), (92, 30, 44), (112, 42, 56)],
    "oss_flesh": [(38, 8, 10), (55, 13, 13), (72, 22, 19), (90, 32, 26),
                  (108, 43, 34), (124, 56, 45)],
    "bone": [(92, 83, 71), (108, 98, 84), (124, 114, 98), (140, 129, 112),
             (156, 146, 129), (172, 164, 148)],
    "bone_dry": [(104, 96, 79), (122, 113, 94), (140, 131, 110), (157, 148, 126),
                 (174, 166, 144), (191, 184, 164)],
    "keratin": [(24, 20, 21), (33, 27, 28), (42, 34, 35), (51, 41, 42),
                (60, 49, 51), (70, 58, 61), (81, 68, 72), (92, 79, 84)],
    "char": [(7, 6, 7), (14, 11, 11), (23, 15, 14), (34, 19, 17),
             (46, 24, 20), (57, 32, 26), (67, 50, 46), (78, 71, 69)],
    "soil": [(40, 31, 25), (52, 41, 33), (64, 51, 41), (76, 62, 50),
             (88, 73, 59), (100, 84, 69), (112, 96, 80), (124, 108, 92)],
    "fibrin": [(148, 140, 124), (163, 156, 140), (178, 172, 157), (193, 188, 174)],
    "bark": [(34, 31, 28), (46, 42, 38), (58, 53, 48), (70, 64, 58),
             (82, 76, 69), (94, 88, 80)],
    "bast": [(72, 20, 26), (90, 27, 34), (108, 34, 42), (126, 44, 52)],
    "ring": [(112, 100, 82), (128, 116, 96), (144, 132, 110), (160, 149, 126)],
    "stone": [(24, 23, 26), (33, 32, 35), (42, 41, 44), (51, 50, 53),
              (60, 59, 62), (69, 68, 71)],
    "membrane": [(54, 24, 23), (66, 30, 29), (78, 36, 34), (90, 43, 41),
                 (102, 50, 47), (114, 58, 55), (128, 68, 64), (142, 78, 74)],
    "jelly": [(88, 30, 38), (102, 37, 45), (116, 44, 53), (130, 52, 61),
              (144, 61, 70), (158, 71, 80), (172, 84, 92), (186, 98, 105)],
}


# ─────────────── органические клетки: периодический jittered-Voronoi ───────────────


def voronoi(nx, ny, seed, jitter=0.82, ys=1.0):
    """Неправильные клетки, но ТОЧНО периодические по 16 px.

    Центры стоят на решётке nx×ny со случайным смещением (jitter), расстояние
    считается по модулю 16 → клетки на краю замыкаются с противоположным краем.
    Симметричный fbm даёт «обои» с узнаваемым мотивом; jitter ломает узнавание,
    сохраняя бесшовность. Возвращает (id, d1, d2, tone) — d2-d1 мало = шов клетки.
    """
    rng = random.Random(seed)
    pts, tone = [], {}
    for j in range(ny):
        for i in range(nx):
            cx = (i + 0.5 + jitter * (rng.random() - 0.5)) * TS / nx
            cy = (j + 0.5 + jitter * (rng.random() - 0.5)) * TS / ny
            k = j * nx + i
            pts.append((cx, cy, k))
            tone[k] = rng.random()
    cid = np.zeros((TS, TS), int)
    d1 = np.zeros((TS, TS))
    d2 = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            ds = []
            for cx, cy, k in pts:
                dx = abs(x + 0.5 - cx)
                dy = abs(y + 0.5 - cy)
                dx = min(dx, TS - dx)
                dy = min(dy, TS - dy) * ys
                ds.append((math.hypot(dx, dy), k))
            ds.sort()
            cid[y, x], d1[y, x], d2[y, x] = ds[0][1], ds[0][0], ds[1][0]
    return cid, d1, d2, tone


def cell_border(cid, both=False):
    """Граница клеток РОВНО В 1 пиксель (по умолчанию).

    Порог по (d2-d1) даёт не шов, а ПОЛОСУ: у мелких клеток почти каждый пиксель
    близок к границе, и тёмный тон шва съедает 40% площади → провал «топ <= 35%».
    Честный контур: пиксель граничит с чужой клеткой; чтобы шов был в 1 px, а не
    в 2, берём только ту сторону, где id клетки больше. Соседи по модулю.
    """
    b = np.zeros((TS, TS), bool)
    for y in range(TS):
        for x in range(TS):
            k = cid[y, x]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = cid[(y + dy) % TS, (x + dx) % TS]
                if q != k and (both or q < k):
                    b[y, x] = True
                    break
    return b


def wander(seed, amp, px=3, py=3):
    """Периодическое поле смещения: волокна и русла перестают быть прямыми."""
    w = field(lambda x, y: pnoise(x, y, px, py, seed))
    return (w - 0.5) * 2.0 * amp


def dither(seed, amp=1.0):
    """Гладкое периодическое поле ±amp для развода индекса рампы.

    Перекраска поверх квантиля (пластины, чешуи) сбивает гистограмму в один тон.
    Случайный per-pixel шум дал бы «шахматку»; гладкое поле сдвигает соседей
    согласованно → доля топ-краски падает, связность областей цела.
    """
    f = norm(field(lambda x, y: fbm(x, y, seed, ((8, 8, 1.0), (16, 16, 0.5)))))
    return (f - 0.5) * 2.0 * amp


def _tor(a, b):
    """Расстояние по тору 16 px: min(|a-b|, 16-|a-b|)."""
    d = abs(a - b) % TS
    return min(d, TS - d)


def seam_tone(dz01, lo, hi):
    """Тон шва/трещины ПЛАВАЕТ вдоль русла.

    При 16x16 клетка Voronoi имеет сторону ~4 px, поэтому её 1-пиксельный контур
    занимает 40-50% площади. Красить весь контур одним тёмным тоном = провал
    «топ <= 35%». Реальная трещина имеет разную глубину: разводим тон по гладкому
    полю на hi-lo+1 оттенков → каждый тон ~13-16%, картинка остаётся связной.
    """
    return lo + int(min(0.999, max(0.0, dz01)) * (hi - lo + 1))


def h2(x, y, seed):
    """Детерминированный хеш пикселя — для прореживания без ГСЧ-порядка."""
    return ((x * 73856093) ^ (y * 19349663) ^ (seed * 83492791)) % 1000 / 1000.0


# ─────────────────────────── ЧАСТЬ 1: КВАДРАНТ ПЛОТИ ───────────────────────────


def living_flesh(seed, phase=0.0):
    """Влажные продольные пучки волокон + выпуклые венозные жгуты.

    phase — фаза перистальтики (0..1): жгут расширяется/сужается, волокна плывут.
    Возвращает (диффуз, маска циана).
    """
    breath = math.sin(2 * math.pi * phase)
    # волокна ПЕТЛЯЮТ: координата искажена периодическим полем → нет «вельвета»
    wx = wander(seed + 11, 3.2, 3, 2)
    wy = wander(seed + 12, 1.2, 2, 3)
    fib = norm(field(lambda x, y: fbm(x + wx[y, x] + 0.6 * breath, y + wy[y, x],
                                      seed, ((8, 2, 1.0), (16, 4, 0.55)))))
    # венозное русло: извилистый жгут, вытянутый вдоль Y
    vw = wander(seed + 500, 2.8, 2, 3)
    vf = field(lambda x, y: fbm(x + vw[y, x], y, seed + 500, ((3, 2, 1.0), (6, 4, 0.45))))
    thr = 0.585 - 0.055 * breath
    is_vein = vf > thr
    score = fib * 0.70 + norm(vf) * 0.30
    img = quantize(score, RAMPS["living"])
    vp = img.load()
    # тёмные борозды между пучками → объём, а не плоская полоска
    for y in range(TS):
        for x in range(TS):
            if fib[y, x] < 0.15:
                vp[x, y] = RAMPS["living"][0] + (255,)
    # выпуклый жгут: борта тёмные, ось светлая, на гребне влажный блик
    gm = mask_new()
    gp = gm.load()
    for y in range(TS):
        for x in range(TS):
            if not is_vein[y, x]:
                continue
            depth = min((vf[y, x] - thr) / 0.13, 1.0)
            k = min(3, int(depth * 3.99))
            vp[x, y] = RAMPS["living_vein"][k] + (255,)
            if depth > 0.80 and fib[y, x] > 0.55:
                vp[x, y] = RAMPS["living"][7] + (255,)      # мокрый блик
            # ОСЕВАЯ линия жгута: локальный максимум поперёк русла → дорожка
            # в 1 px, а не прямоугольная клякса на всю ширину жгута.
            ridge_x = vf[y, x] >= vf[y, (x - 1) % TS] and vf[y, x] >= vf[y, (x + 1) % TS]
            ridge_y = vf[y, x] >= vf[(y - 1) % TS, x] and vf[y, x] >= vf[(y + 1) % TS, x]
            if depth > 0.30 and (ridge_x or ridge_y):
                gp[x, y] = CYAN + (255,)
    despeckle(img, RAMPS["living"])
    return img, gm


def ossified_flesh(seed):
    """Кальцинированная ткань: минеральные бляшки-остеодермы в живой плоти."""
    base = norm(field(lambda x, y: fbm(x, y, seed, ((4, 4, 1.0), (8, 8, 0.5)))))
    img = quantize(base, RAMPS["oss_flesh"])
    cid, d1, d2, tone = voronoi(3, 2, seed + 900, jitter=0.8)
    edge = d2 - d1
    bnd = cell_border(cid)
    dz = dither(seed + 901, 1.15)
    dz01 = norm(dz)
    sp = img.load()
    gm = mask_new()
    gp = gm.load()
    for y in range(TS):
        for x in range(TS):
            t = tone[cid[y, x]]
            e = edge[y, x]
            if bnd[y, x]:
                # шов между пластинами: тёмная плоть + микротрещина циана.
                # Идёт ДО отбора пластин: кромка принадлежит и плоті тоже.
                sp[x, y] = RAMPS["oss_flesh"][seam_tone(dz01[y, x], 0, 2)] + (255,)
                if h2(x, y, seed) > 0.72:
                    gp[x, y] = CYAN + (255,)
                continue
            if t < 0.50 or d1[y, x] > 2.7:
                continue                       # плоть вокруг пластин — фон
            relief = max(0.0, 1.0 - d1[y, x] / 2.5)
            k = int(min(5, max(0, 0.6 + t * 2.6 + relief * 2.0 + dz[y, x])))
            if e < 1.10:
                k = max(0, k - 1)              # кромка пластины темнее тела
            sp[x, y] = RAMPS["bone"][k] + (255,)
    # медиана соседей сама может оказаться выбросом → повторяем до сходимости
    for _ in range(3):
        if despeckle(img, RAMPS["bone"]) == 0:
            break
    return img, gm


def fireproof_flesh(seed):
    """Ороговевший кератин: мелкая черепица чешуй + микропоры-термоотводы."""
    sc = norm(field(lambda x, y: fbm(x, y, seed, ((4, 4, 0.4), (8, 8, 1.0), (16, 16, 0.55)))))
    img = quantize(sc, RAMPS["keratin"])
    cid, d1, d2, tone = voronoi(4, 4, seed + 1200, jitter=0.92)
    edge = d2 - d1
    bnd = cell_border(cid)
    dz = dither(seed + 1201, 1.25)
    dz01 = norm(dz)
    sp = img.load()
    for y in range(TS):
        for x in range(TS):
            e = edge[y, x]
            t = tone[cid[y, x]]
            if bnd[y, x]:
                sp[x, y] = RAMPS["keratin"][seam_tone(dz01[y, x], 0, 2)] + (255,)
                continue
            relief = max(0.0, 1.0 - d1[y, x] / 1.9)
            k = int(min(7, max(1, 2.0 + t * 3.2 + relief * 2.6 + dz[y, x])))
            sp[x, y] = RAMPS["keratin"][k] + (255,)
    # жерла пор: центры самых «выпуклых» чешуй — сквозной термоотвод
    vents = sorted(tone, key=lambda k: -tone[k])[:4]
    gm = mask_new()
    gp = gm.load()
    for k in vents:
        ys, xs = np.where(cid == k)
        if not len(xs):
            continue
        j = int(np.argmin(d1[ys, xs]))
        cx, cy = int(xs[j]), int(ys[j])
        sp[cx, cy] = (16, 12, 13, 255)                      # тёмное жерло
        gp[cx, cy] = R3 + (255,)                            # жар — не нерв, Р-3
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = ((cx + dx) % TS, (cy + dy) % TS)
            sp[q] = (34, 25, 25, 255)                       # ободок жерла
            if h2(q[0], q[1], seed) > 0.55:
                gp[q] = R3 + (255,)
    for y in range(TS):
        for x in range(TS):
            if not bnd[y, x] and bnd[(y - 1) % TS, x] and cid[(y - 1) % TS, x] != cid[y, x]:
                sp[x, y] = RAMPS["keratin"][7] + (255,)     # блик верхней кромки
    despeckle(img, RAMPS["keratin"], thr=30)
    return img, gm


def charred_flesh(seed, phase=0.0):
    """Угольная растрескавшаяся корка: плиты пепла, под ними мёртвые фибры."""
    wx = wander(seed + 700, 1.8, 4, 2)
    fib = norm(field(lambda x, y: fbm(x + wx[y, x], y, seed + 700,
                                      ((8, 2, 1.0), (16, 4, 0.4)))))
    cid, d1, d2, tone = voronoi(3, 3, seed + 1600, jitter=0.9)
    dz01 = norm(dither(seed + 1601, 1.0))
    edge = d2 - d1
    score = norm(fib * 0.45 + norm(d1) * 0.55)
    img = quantize(score, RAMPS["char"])
    cp = img.load()
    bnd = cell_border(cid)
    halo = np.zeros((TS, TS), bool)
    for y in range(TS):
        for x in range(TS):
            if any(bnd[(y + dy) % TS, (x + dx) % TS]
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                halo[y, x] = True
    crack = np.zeros((TS, TS), bool)
    for y in range(TS):
        for x in range(TS):
            t = tone[cid[y, x]]
            if bnd[y, x]:
                cp[x, y] = RAMPS["char"][seam_tone(dz01[y, x], 0, 1)] + (255,)
                crack[y, x] = True
            elif halo[y, x]:
                cp[x, y] = RAMPS["char"][seam_tone(dz01[y, x], 2, 3)] + (255,)
                crack[y, x] = True
            else:
                relief = max(0.0, 1.0 - d1[y, x] / 2.4)
                k = int(min(7, max(3, 3.6 + t * 2.0 + relief * 2.0)))
                cp[x, y] = RAMPS["char"][k] + (255,)
                if fib[y, x] > 0.72 and k >= 5:
                    cp[x, y] = RAMPS["char"][7] + (255,)    # сухой пепел на грани
    despeckle(img, RAMPS["char"], thr=32)
    # эмиссив: ЕДИНИЧНЫЕ разломы тления, фаза = дыхание углей
    gm = mask_new()
    gp = gm.load()
    ember = field(lambda x, y: fbm(x, y, seed + 1700, ((2, 2, 1.0),)))
    gain = 0.86 - 0.07 * math.sin(2 * math.pi * phase)
    for y in range(TS):
        for x in range(TS):
            if crack[y, x] and ember[y, x] > gain and h2(x, y, seed) > 0.86:
                gp[x, y] = R3 + (255,)
                cp[x, y] = (92, 36, 22, 255)
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    q = ((x + dx) % TS, (y + dy) % TS)
                    if crack[q[1], q[0]]:
                        cp[q] = (40, 20, 15, 255)           # тёплый ореол, не одиночка
                        break
    return img, gm


# ─────────────────────────── ЧАСТЬ 2: МАТРИЦА КОНВЕРСИИ ───────────────────────────


def veined_soil(seed):
    """Омертвевший перегной + сеть белесых фибриновых нитей, синапсы на узлах."""
    hum = norm(field(lambda x, y: fbm(x, y, seed, ((4, 4, 1.0), (8, 8, 0.55)))))
    img = quantize(hum, RAMPS["soil"])
    sp = img.load()
    # фибрин идёт по швам неправильных клеток → живая сеть, а не решётка
    cid, d1, d2, tone = voronoi(4, 4, seed + 2100, jitter=0.92)
    edge = d2 - d1
    web = cell_border(cid) & (field(lambda x, y: h2(x, y, seed + 2200)) > 0.45)
    fscore = norm(hum * 0.4 + norm(d1) * 0.6)
    for y in range(TS):
        for x in range(TS):
            if web[y, x]:
                sp[x, y] = RAMPS["fibrin"][min(3, int(fscore[y, x] * 4))] + (255,)
    despeckle(img, RAMPS["soil"])
    # эмиссив: точечные синапсы 1–2 px строго на узлах ветвления
    gm = mask_new()
    gp = gm.load()
    nodes = []
    for y in range(TS):
        for x in range(TS):
            if not web[y, x]:
                continue
            nb = sum(web[(y + dy) % TS, (x + dx) % TS]
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            nodes.append((x, y, nb))
    # Рваная нить даёт мало настоящих узлов (3+ ветви). Приоритет: сначала
    # ветвления, затем изгибы; далее жадное разнесение по тору, чтобы синапсы
    # не слипались в одну гроздь и покрывали всю грань.
    nodes.sort(key=lambda p: (-p[2], -h2(p[0], p[1], seed)))
    chosen = []
    for gap in (4, 3, 2):
        for x, y, _nb in nodes:
            if (x, y) in chosen:
                continue
            if all(_tor(x, a) + _tor(y, b) >= gap for a, b in chosen):
                chosen.append((x, y))
            if len(chosen) >= 5:
                break
        if len(chosen) >= 5:
            break
    for x, y in chosen:
        gp[x, y] = CYAN + (255,)
    return img, gm


def porous_bone(seed):
    """Слоистая кость: остеоны, сквозные микропоры. 100% матовая, эмиссива НЕТ."""
    wy = wander(seed + 2400, 1.6, 3, 2)
    layer = norm(field(lambda x, y: fbm(x, y + wy[y, x], seed,
                                        ((2, 5, 1.0), (4, 10, 0.45)))))
    img = quantize(layer, RAMPS["bone"])
    sp = img.load()
    # поры: неправильная решётка, часть клеток — глубокие каверны
    cid, d1, d2, tone = voronoi(5, 5, seed + 2500, jitter=0.95)
    for y in range(TS):
        for x in range(TS):
            if tone[cid[y, x]] < 0.52:
                continue
            r = d1[y, x]
            if r < 0.85:
                sp[x, y] = (74, 67, 56, 255)                # глубокая пора
            elif r < 1.55:
                sp[x, y] = (104, 95, 80, 255)               # борт поры
    # остеоны: концентрические кольца вокруг двух смещённых центров
    for cx, cy in ((4.3, 5.1), (11.8, 11.4)):
        for y in range(TS):
            for x in range(TS):
                dx = min((x + 0.5 - cx) % TS, (cx - x - 0.5) % TS)
                dy = min((y + 0.5 - cy) % TS, (cy - y - 0.5) % TS)
                r = math.hypot(dx, dy)
                if 2.1 < r < 3.3 and h2(x, y, seed) > 0.35:
                    c = sp[x, y]
                    sp[x, y] = tuple(min(255, int(v * 1.10)) for v in c[:3]) + (255,)
    despeckle(img, RAMPS["bone"])
    return img, mask_new()                                  # ТЗ: маска чёрная


def necrotic_log(seed):
    """Ствол: серая растрескавшаяся кора + багровый мышечный луб; спил — кольца."""
    # ── кора: ВЫСОКИЕ неправильные плиты (nx=4, ny=2), а не «штрих-код»
    wx = wander(seed + 2800, 1.5, 4, 2)
    grain = norm(field(lambda x, y: fbm(x + wx[y, x], y, seed,
                                        ((8, 2, 1.0), (16, 4, 0.5)))))
    cid, d1, d2, tone = voronoi(4, 2, seed + 2900, jitter=0.8, ys=0.55)
    edge = d2 - d1
    bnd = cell_border(cid)
    score = norm(grain * 0.55 + norm(d1) * 0.45)
    side = quantize(score, RAMPS["bark"])
    sp = side.load()
    for y in range(TS):
        for x in range(TS):
            e = edge[y, x]
            t = tone[cid[y, x]]
            if bnd[y, x] and h2(x, y, seed + 2950) > 0.50:
                # трещина коры → виден багровый мышечный луб
                k = min(3, int(norm(grain)[y, x] * 3.99))
                sp[x, y] = RAMPS["bast"][k] + (255,)
            elif bnd[y, x]:
                sp[x, y] = RAMPS["bark"][0] + (255,)        # тёмная кромка плиты
            else:
                k = int(min(5, max(1, 1.0 + t * 2.8 + grain[y, x] * 2.0)))
                sp[x, y] = RAMPS["bark"][k] + (255,)
    despeckle(side, RAMPS["bark"])
    side_gm = mask_new()                                    # ТЗ: светится только спил
    # ── спил: искажённые годичные кольца → мышечная сердцевина
    warp = field(lambda x, y: fbm(x, y, seed + 3300, ((3, 3, 1.0),)))
    top = Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    tp = top.load()
    rscore = np.zeros((TS, TS))
    for y in range(TS):
        for x in range(TS):
            dx = min((x - 8) % TS, (8 - x) % TS)
            dy = min((y - 8) % TS, (8 - y) % TS)
            ang = math.atan2(dy, dx)
            r = math.hypot(dx, dy) + 1.9 * (warp[y, x] - 0.5) + 0.5 * math.sin(3 * ang)
            rscore[y, x] = r
            if r < 3.2:
                k = min(3, int(norm(grain)[y, x] * 3.99))
                tp[x, y] = RAMPS["bast"][k] + (255,)
            else:
                band = int(r * 0.85 + 0.5 * warp[y, x]) % 4
                tp[x, y] = RAMPS["ring"][band] + (255,)
    # радиальные трещины спила: 3 луча от сердцевины
    for k in range(3):
        ang = 2 * math.pi * k / 3 + 0.4
        for t in range(3, 8):
            x = int(round(8 + t * math.cos(ang))) % TS
            y = int(round(8 + t * math.sin(ang))) % TS
            tp[x, y] = RAMPS["ring"][0] + (255,)
    despeckle(top, RAMPS["ring"])
    top_gm = mask_new()
    gp = top_gm.load()
    for y in range(TS):
        for x in range(TS):
            if rscore[y, x] < 2.5 and h2(x, y, seed) > 0.40:
                gp[x, y] = CYAN + (255,)                    # трещины в центре спила
    return side, side_gm, top, top_gm


def spore_membrane_leaves(seed):
    """Мембранная крона: концентрические поры, СКВОЗНЫЕ дыры. Альфа строго 0/255."""
    memb = norm(field(lambda x, y: fbm(x, y, seed, ((4, 4, 1.0), (8, 8, 0.5)))))
    img = quantize(memb, RAMPS["membrane"])
    sp = img.load()
    cid, d1, d2, tone = voronoi(3, 3, seed + 3700, jitter=0.85)
    chosen = set(sorted(tone, key=lambda k: -tone[k])[:5])
    gm = mask_new()
    gp = gm.load()
    holes = 0
    for y in range(TS):
        for x in range(TS):
            k = cid[y, x]
            r = d1[y, x]
            if k in chosen:
                if r < 1.20:
                    sp[x, y] = (0, 0, 0, 0)                 # дыхательная пора насквозь
                    holes += 1
                    continue
                if r < 2.00:
                    sp[x, y] = RAMPS["membrane"][7] + (255,)   # кромка поры
                    gp[x, y] = CYAN + (255,)
                    continue
                if r < 2.75:
                    sp[x, y] = RAMPS["membrane"][3] + (255,)   # концентрический валик
                    continue
            # мелкие поры-точки вне крупных: одиночная микропора
            if h2(x, y, seed + 7) > 0.965:
                sp[x, y] = (0, 0, 0, 0)
                holes += 1
    despeckle(img, RAMPS["membrane"])
    return img, gm, holes


def calcified_stone(seed):
    """Тёмный камень с вросшими костяными наростами и зубовидными гребнями."""
    st = norm(field(lambda x, y: fbm(x, y, seed, ((4, 4, 0.8), (8, 8, 1.0), (16, 16, 0.35)))))
    img = quantize(st, RAMPS["stone"])
    sp = img.load()
    cid, d1, d2, tone = voronoi(3, 3, seed + 4100, jitter=0.92)
    grow = np.zeros((TS, TS), bool)
    for y in range(TS):
        for x in range(TS):
            if tone[cid[y, x]] > 0.66 and d1[y, x] < 2.8:
                grow[y, x] = True
    for y in range(TS):
        for x in range(TS):
            if not grow[y, x]:
                continue
            relief = max(0.0, 1.0 - d1[y, x] / 2.8)
            k = int(min(5, max(1, 1.2 + tone[cid[y, x]] * 2.4 + relief * 2.4)))
            sp[x, y] = RAMPS["bone"][k] + (255,)
    # зубовидные гребни: шипы торчат ИЗ нароста в камень, нерегулярно
    for y in range(TS):
        for x in range(TS):
            if not grow[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = ((x + dx) % TS, (y + dy) % TS)
                if not grow[q[1], q[0]] and h2(x * 3 + dx, y * 3 + dy, seed) > 0.62:
                    sp[x, y] = RAMPS["bone"][2 + int(h2(x, y, seed + 9) * 2)] + (255,)
                    sp[q] = RAMPS["bone"][2 + int(h2(x, y, seed + 5) * 2)] + (255,)
    despeckle(img, RAMPS["stone"], thr=34)
    return img, mask_new()                                  # ТЗ эмиссив не задаёт


def flesh_membrane_block(seed, binary=False):
    """Желатиновый амортизатор: просвечивающий волокнистый матрикс.

    binary=False → Translucent по ТЗ (полутоновая альфа, локальное исключение).
    binary=True  → связное покрытие с дырами, альфа строго 0/255 (стандарт проекта).
    """
    wx = wander(seed + 4400, 2.0, 3, 3)
    fib = norm(field(lambda x, y: fbm(x + wx[y, x], y, seed, ((8, 3, 1.0), (16, 6, 0.45)))))
    vol = norm(field(lambda x, y: fbm(x, y, seed + 4500, ((3, 3, 1.0), (6, 6, 0.5)))))
    score = fib * 0.55 + vol * 0.45
    # объём: НЕПРАВИЛЬНЫЕ внутренние блобы (jittered Voronoi 2x2), без рамки по краю
    cid, d1, d2, tone = voronoi(2, 2, seed + 4600, jitter=0.7)
    core = np.clip(1.0 - d1 / 4.4, 0.0, 1.0)
    alpha = np.clip(146 + 62 * core + 24 * vol, 140, 238)
    if binary:
        # СВЯЗНАЯ мембрана с круглыми дырами (порог по альфе давал «горошек»):
        # дыры — центры нескольких клеток, всё остальное непрозрачно.
        pcid, pd1, _pd2, ptone = voronoi(3, 3, seed + 4700, jitter=0.85)
        pick = set(sorted(ptone, key=lambda k: -ptone[k])[:4])
        alpha = np.full((TS, TS), 255.0)
        for y in range(TS):
            for x in range(TS):
                if pcid[y, x] in pick and pd1[y, x] < 1.35:
                    alpha[y, x] = 0.0
    img = quantize(score, RAMPS["jelly"], alpha=alpha)
    sp = img.load()
    for y in range(TS):
        for x in range(TS):
            if fib[y, x] < 0.22 and sp[x, y][3] > 0:
                sp[x, y] = RAMPS["jelly"][0] + (sp[x, y][3],)   # тяжёлый тяж матрикса
    despeckle(img, RAMPS["jelly"])
    if binary:
        # после чистки могли остаться одиночные дырки/пиксели — доводим до связности
        px = img.load()
        for y in range(TS):
            for x in range(TS):
                nb = sum(px[(x + dx) % TS, (y + dy) % TS][3] > 0
                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                c = px[x, y]
                if c[3] > 0 and nb == 0:
                    px[x, y] = (0, 0, 0, 0)
                elif c[3] == 0 and nb == 4:
                    px[x, y] = RAMPS["jelly"][3] + (255,)
    gm = mask_new()
    gp = gm.load()
    for y in range(TS):
        for x in range(TS):
            if sp[x, y][3] > 0 and core[y, x] > 0.55 and h2(x, y, seed) > 0.45:
                gp[x, y] = CYAN + (255,)                    # мягкое внутреннее свечение
    return img, gm


# ─────────────────────────── сборка ───────────────────────────

QUADRANT = {
    "living_flesh": living_flesh,
    "ossified_flesh": ossified_flesh,
    "fireproof_flesh": fireproof_flesh,
    "charred_flesh": charred_flesh,
}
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
    """Вертикальная киноплёнка + mcmeta (для блоков атласа mcmeta РАБОТАЕТ)."""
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
    # ── ЧАСТЬ 1: квадрант — канон ТЗ + 4 игровых варианта
    for fam, fn in QUADRANT.items():
        nf = ANIMATED.get(fam, 1)
        for v in range(4):
            seed = SEED + v * 31 + list(QUADRANT).index(fam) * 101
            name = f"{fam}_{v}"
            if nf > 1:
                dfs, gms = [], []
                for k in range(nf):
                    d, g = fn(seed, phase=k / nf)
                    dfs.append(d)
                    gms.append(g)
                strip(dfs, name, FRAMETIME[fam])
                strip(gms, name + "_e", FRAMETIME[fam])
                strip(gms, name + "_glowmask", FRAMETIME[fam])
                d, g = dfs[0], gms[0]
            else:
                d, g = fn(seed)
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
    # ── ЧАСТЬ 2: матрица конверсии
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
    rows.append(("necrotic_log_side", s, sg))
    rows.append(("necrotic_log_top", t, tg))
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
        print(f"{'блок':32} {'цв':>4} {'топ%':>6} {'альфа':>12} {'шов X/Y':>11} "
              f"{'полосы':>11} {'одиноч':>6} {'эмиссив':>14}")
        for name, d, g in rows:
            st = stats(d)
            sy, sx = seam_ratio(d)   # seam_ratio -> [axis0=rows(Y), axis1=cols(X)]
            bx, by = banding(d)
            gc = Counter(p[:3] for p in g.get_flattened_data() if p[3] > 0)
            gs = " ".join(f"{'CYAN' if k == CYAN else 'R-3' if k == R3 else k}:{v}"
                          for k, v in gc.items()) or "нет"
            print(f"{name:32} {st['colors']:4} {st['top']*100:6.1f} "
                  f"{str(st['alpha'])[:12]:>12} {sx:4.2f}/{sy:<4.2f} "
                  f"{bx:4.2f}/{by:<4.2f} {lonely(d):6} {gs:>14}")
    return rows


if __name__ == "__main__":
    build()
