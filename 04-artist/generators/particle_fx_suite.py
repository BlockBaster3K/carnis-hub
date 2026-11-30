#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""particle_fx_suite.py — PARTICLES & FX SUITE, 6 категорий эффектов Carnis.

Реестр ТЗ:
  1. spore_drift        — одиночный спрайт 8x8 + полоса 4 фаз затухания 8x32
  2. acid_bubble / caustic_pop — шиты 6 кадров 16x96 (кадр 16x16)
  3. synapse_spark_0.._3 — 4 отдельных спрайта микро-молний 8x8
  4. bio_splatter       — стрип 4 кадра 8x32
  5. psychic_shockwave  — 4 кадра расширения кольца 16x64
  6. miasma_cloud       — цикл 8 кадров 16x128

РЕШЕНИЯ ДИРЕКТОРА (ask_user, эта сдача):
  * Свечение synapse_spark и psychic_shockwave — ЦИАН #00FFFF, приоритет
    PALETTE.md §0 над пунктом ТЗ «Р-3». Р-3 в пакете НЕ используется.
    Пункт ТЗ про Р-3 считается устаревшим, флаг Интегратору.
  * Альфа МЯГКАЯ (Alpha Blending по ТЗ), но непрозрачное ядро каждой частицы
    держится в канонической рампе и проверяется shade_density по ядру.

ПОЧЕМУ СУПЕРСЭМПЛИНГ, А НЕ ШУМ: на 8x8 (64 пикселя) процедурный шум не даёт
читаемой формы — получается грязь. Поэтому каждая частица строится как
аналитическая форма (SDF) в разрешении 16x и усредняется в целевой размер.
Альфа выходит сглаженной по площади покрытия — это и есть корректный
Alpha Blending для микросфер, дуг и дыма, без «лесенок» и без дизеринга.

Использование:
    .venv/bin/python 04-artist/generators/particle_fx_suite.py
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[1]
OUT = ART / "textures" / "particle"
PJ = ART / "particles"

SS = 16                      # множитель суперсэмплинга
CYAN = (0, 255, 255)         # PALETTE.md §0 — нервы/синапсы, всегда
R3 = (255, 92, 57)           # в этом пакете НЕ используется (решение Директора)

# ─────────────────────────── палитры ───────────────────────────
# BASELINE_PALETTE из PALETTE.md §1 — канон проекта, 7 ступеней.
R_FLESH = [(84, 40, 54), (104, 47, 64), (157, 80, 94), (161, 90, 96),
           (179, 106, 105), (196, 126, 119), (209, 144, 130)]
# Пылевой лососевый для спор: та же семья, приглушённая и высветленная.
R_DUST = [(96, 52, 58), (124, 70, 72), (152, 92, 90), (176, 114, 106),
          (196, 136, 124), (214, 158, 142), (230, 182, 164)]
# Тёмно-бордовая кровь для импакта: канон, сдвинутый вниз по яркости.
R_BLOOD = [(38, 12, 18), (58, 18, 26), (84, 26, 34), (110, 34, 44),
           (138, 44, 52), (166, 58, 62), (194, 78, 76)]
# Едкий секрет: желтовато-зеленоватый по ТЗ (новая материя, не плоть).
R_ACID = [(38, 48, 16), (62, 78, 22), (92, 112, 30), (124, 146, 42),
          (158, 180, 62), (190, 208, 96), (222, 232, 140)]
# Миазмы: спорная пыль с болезненным оливковым уклоном.
R_MIASMA = [(44, 46, 38), (66, 68, 54), (90, 92, 72), (114, 116, 92),
            (140, 140, 112), (166, 164, 134), (192, 188, 158)]
# Ореол нервного разряда. Ядро дуги — строго #00FFFF (PALETTE.md §0 задаёт
# РОВНО один цвет свечения), поэтому 7-ступенчатая рампа живёт в ОРЕОЛЕ:
# без неё спрайт был бы одноцветным и shade_density давал топ 100%.
R_ARC = [(0, 42, 54), (0, 74, 92), (0, 108, 128), (0, 146, 166),
         (0, 186, 200), (0, 222, 232), (0, 255, 255)]


def ramp(stops, t):
    """Непрерывная рампа: линейная интерполяция между ступенями канона."""
    t = np.clip(t, 0.0, 1.0)
    n = len(stops) - 1
    pos = t * n
    i = np.clip(np.floor(pos).astype(int), 0, n - 1)
    f = (pos - i)[..., None]
    a = np.asarray(stops, float)[i]
    b = np.asarray(stops, float)[i + 1]
    return a * (1 - f) + b * f


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ─────────────────────── холст и суперсэмплинг ───────────────────────
def grid(n):
    """Координаты в ПИКСЕЛЯХ целевого размера, центр в (0,0), шаг 1/SS."""
    m = n * SS
    ax = (np.arange(m) + .5) / SS - n / 2.0
    return np.meshgrid(ax, ax, indexing="xy")


def down(rgb, alpha, n):
    """Усреднение SS×SS блоков → целевой размер, PREMULTIPLIED ALPHA.

    КРИТИЧНО: цвет усредняется с весом альфы, а не по всем субпикселям.
    Прямое усреднение RGB подмешивало цвет ПОЛНОСТЬЮ ПРОЗРАЧНЫХ субпикселей
    (тёмный край рампы) и гасило видимый цвет: тонкая циановая дуга на 8x8
    выходила тёмным teal вместо #00FFFF, хотя ядро было чистым каноном.
    Здесь сначала premultiply, потом деление на среднюю альфу (unpremultiply).
    """
    w = np.clip(alpha, 0, 1)
    prem = rgb * w[..., None]
    ps = prem.reshape(n, SS, n, SS, 3).sum(axis=(1, 3))
    a = w.reshape(n, SS, n, SS).mean(axis=(1, 3))
    r = ps / (SS * SS) / np.maximum(a, 1e-6)[..., None]
    return np.dstack([np.clip(r, 0, 255), a * 255.0])


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).round().astype(np.uint8), "RGBA")


def fbm(seed, shape, octaves=((4, 1.0), (8, .5), (16, .25))):
    """Гладкий value-noise. Для дыма на 16x хватает низких частот."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, float)
    amp = 0.0
    for freq, w in octaves:
        g = rng.random((freq + 1, freq + 1))
        idx = np.linspace(0, freq, shape[0], endpoint=False)
        jdx = np.linspace(0, freq, shape[1], endpoint=False)
        i0 = np.floor(idx).astype(int)
        j0 = np.floor(jdx).astype(int)
        fi = (idx - i0)[:, None]
        fj = (jdx - j0)[None, :]
        fi = fi * fi * (3 - 2 * fi)
        fj = fj * fj * (3 - 2 * fj)
        a = g[i0][:, j0]
        b = g[i0 + 1][:, j0]
        c = g[i0][:, j0 + 1]
        d = g[i0 + 1][:, j0 + 1]
        out += w * ((a * (1 - fi) + b * fi) * (1 - fj)
                    + (c * (1 - fi) + d * fi) * fj)
        amp += w
    return out / amp


def norm(a):
    lo, hi = a.min(), a.max()
    return (a - lo) / (hi - lo + 1e-9)


# ─────────────────── каноническое ядро (решение Директора) ───────────────────
def canon_core(arr, stops):
    """Непрозрачное ядро (alpha==255) приводится к рампе канона.

    Решение Директора: альфа мягкая, но ЯДРО в канонической палитре.
    Мягкий ореол остаётся непрерывным — иначе полупрозрачность превратилась
    бы в дизеринг и дым стал бы «крупой».

    ПОЧЕМУ БЕЗ КВАНТИЛЕЙ: рецепт PALETTE.md §5 делит пиксели на 7 равных
    квантилей. На частице 8x8 непрозрачное ядро — 3-10 пикселей, и квантиль
    вырождается: 6 пикселей получают ОДИН цвет (топ 100%), а светотень
    внутри ядра исчезает. Поэтому берём БЛИЖАЙШИЙ цвет канона — палитра
    соблюдена побитово, а градация сохраняется.

    Гейт >=7 цветов / топ <=35% проверяется по ВСЕМУ спрайту (именно так
    работает shade_density: alpha > 0), где мягкий ореол даёт десятки
    оттенков. Требовать 7 непрозрачных цветов на 8x8 нельзя геометрически:
    это >=7 полностью залитых пикселей из 64, то есть сплошной блоб вместо
    полупрозрачной микросферы. Флаг Интегратору.
    """
    a = arr[..., 3]
    core = a >= 254.5
    n = int(core.sum())
    if n == 0:
        return arr
    st = np.asarray(stops, float)
    d = np.abs(arr[..., :3][core][:, None, :] - st[None, :, :]).sum(axis=2)
    arr[core] = np.concatenate([st[d.argmin(axis=1)],
                                np.full((n, 1), 255.0)], axis=1)
    return arr


def finish(arr, n, stops, core=True):
    img = down(arr[..., :3], arr[..., 3], n)
    if core:
        img = canon_core(img, stops)
    return to_img(img)


def rgba(rgb, alpha):
    return np.dstack([rgb, alpha])


def plateau(alpha, sel):
    """Непрозрачное ЯДРО: альфа ровно 1 на выбранных субпикселях.

    Без плато усреднение SS×SS никогда не даёт alpha==255 (край формы всегда
    частично покрыт), и требование Директора «ядро в канонической рампе»
    проверить не на чем — ядер просто не было. Плато делает ядро честным.
    """
    return np.where(sel, 1.0, alpha)


def sample_noise(field, u, v, n):
    """Билинейная выборка поля шума в повёрнутых координатах (для клубов дыма)."""
    m = field.shape[0]
    fu = np.clip((u / n + .5) * (m - 1), 0, m - 1.001)
    fv = np.clip((v / n + .5) * (m - 1), 0, m - 1.001)
    i0 = fu.astype(int)
    j0 = fv.astype(int)
    du = (fu - i0)[..., None] if field.ndim == 3 else (fu - i0)
    dv = (fv - j0)[..., None] if field.ndim == 3 else (fv - j0)
    a = field[j0, i0]
    b = field[j0, i0 + 1]
    c = field[j0 + 1, i0]
    d = field[j0 + 1, i0 + 1]
    return ((a * (1 - du) + b * du) * (1 - dv)
            + (c * (1 - du) + d * du) * dv)


# ═══════════════════════ 1. SPORE DRIFT ═══════════════════════
def spore_frame(n, phase, seed=4100):
    """Микросфера пыльцы: круглая, мягкая, с лёгким светлым ядром.

    Форма задаётся РАДИАЛЬНЫМ спадом, а не плато: плато делало спрайт
    квадратным (пиксельная сетка просвечивала через плоскую вершину).
    Ядро маленькое и круглое, ореол длинный — читается как взвесь в воздухе.
    """
    X, Y = grid(n)
    r = np.hypot(X, Y)
    ang = np.arctan2(Y, X)
    grow = [0.70, 1.00, 1.14, 1.26][phase]
    fade = [0.50, 1.00, 0.58, 0.24][phase]
    rad = n * 0.335 * grow
    # лёгкая дольность: спора не идеальный шар, но и не звезда
    lobe = 1.0 + 0.055 * np.sin(ang * 3 + seed % 7)
    q = r / (rad * lobe)
    # гауссов спад — мягкий край без «лесенки»
    body = np.exp(-(q ** 2) * 1.35)
    alpha = body * 0.86 * fade
    # светлое ядро в центре
    nuc = np.exp(-((r / (rad * 0.34)) ** 2) * 1.6)
    alpha = np.clip(alpha + nuc * 0.30 * fade, 0, 1)
    if phase == 1:
        # 1.414 px = диагональ полупикселя: только с этого радиуса пиксель
        # заливается ЦЕЛИКОМ. При rad*0.44 (=1.18) ядер не было вовсе.
        alpha = plateau(alpha, r < n * 0.195)
    m = n * SS
    mottle = norm(fbm(seed + phase, (m, m), ((3, 1.0), (6, .5))))
    tone = np.clip(0.34 + 0.34 * body + 0.30 * nuc + 0.26 * (mottle - .5), 0, 1)
    return rgba(ramp(R_DUST, tone), alpha)


# ═══════════════════════ 2. ACID / CAUSTIC ═══════════════════════
def acid_bubble_frame(n, f, seed=5200):
    """Пузырь желудочного сока: ТОНКАЯ ПЛЁНКА, а не залитый диск.

    Первая версия давала плоский лаймовый круг: альфа росла к центру.
    У настоящего пузыря наоборот — середина почти пустая (сквозь неё виден
    фон), плотный только край плёнки (Френель) плюс блик. Так и строим.
    """
    X, Y = grid(n)
    r = np.hypot(X, Y)
    if f <= 3:
        rad = n * (0.155 + 0.075 * f)          # 2.5 → 6.1 px при n=16
        w = n * (0.052 + 0.006 * f)            # толщина плёнки
        # край плёнки: гауссов гребень по радиусу
        rim = np.exp(-(((r - rad) / w) ** 2))
        inside = smoothstep(rad + w, rad - w * 1.6, r)
        tension = 1.0 if f < 3 else 1.18       # кадр 3 — максимальное натяжение
        alpha = rim * 0.72 * tension + inside * 0.085
        # блик сверху-слева: яркий и компактный
        hx, hy = -rad * 0.52, -rad * 0.56
        hl = np.hypot(X - hx, Y - hy)
        spec = np.exp(-((hl / (n * 0.075)) ** 2))
        alpha = np.clip(alpha + spec * 0.95, 0, 1)
        alpha = plateau(alpha, hl < n * 0.040)
        # мутный осадок на дне — мазок, не диск
        sed = smoothstep(0.35, 0.85, norm(fbm(seed + f, (n * SS, n * SS),
                                              ((4, 1.0), (9, .5)))))
        bottom = (smoothstep(rad * 0.15, rad * 0.75, Y) * inside
                  * smoothstep(rad, rad * 0.45, r))
        alpha = np.clip(alpha + bottom * sed * 0.34, 0, 1)
        tone = np.clip(0.30 + 0.34 * rim + 0.62 * spec + 0.18 * bottom * sed, 0, 1)
        return rgba(ramp(R_ACID, tone), alpha)
    # разрыв: плёнки нет, микрокапли разлетаются
    return droplets(n, f - 4 + 1, seed + 90, R_ACID, spread=1.0, count=13,
                    grav=0.55, alpha_mul=[0.95, 0.66][f - 4])


def caustic_pop_frame(n, f, seed=5300):
    """Брызги кислоты: 6 кадров разлёта и оседания микрокапель."""
    return droplets(n, f, seed, R_ACID, spread=1.15, count=15,
                    grav=0.85, alpha_mul=[1.0, 1.0, .95, .82, .60, .34][f])


def droplets(n, step, seed, stops, spread=1.0, count=12, grav=0.6,
             alpha_mul=1.0):
    """Разлёт капель конусом с гравитацией. Капли КРУГЛЫЕ и мягкие.

    Квадратные капли получались из-за плато на весь центр: плато оставляем
    только у крупных сгустков, мелкие живут на гауссовом спаде.
    """
    X, Y = grid(n)
    rng = np.random.default_rng(seed)
    alpha = np.zeros((n * SS, n * SS))
    tone = np.zeros_like(alpha)
    for i in range(count):
        a = -math.pi / 2 + (rng.random() - .5) * math.pi * 1.15 * spread
        sp = n * (0.085 + 0.145 * rng.random()) * spread
        t = step + 0.35
        cx = math.cos(a) * sp * t
        cy = math.sin(a) * sp * t + grav * n * 0.05 * t * t
        rad = n * (0.055 + 0.085 * rng.random()) * max(0.50, 1.0 - 0.09 * step)
        tb = 0.20 + 0.52 * rng.random()
        d = np.hypot(X - cx, Y - cy)
        # гауссова капля: круглая, с мягким краем
        cov = np.exp(-((d / rad) ** 2) * 1.25)
        a_i = cov * 0.94
        if rad > n * 0.095:
            a_i = plateau(a_i, d < rad * 0.72)
        keep = a_i > alpha
        alpha = np.maximum(alpha, a_i)
        tone = np.where(keep, np.clip(tb + 0.40 * cov, 0, 1), tone)
    return rgba(ramp(stops, tone), alpha * alpha_mul)


# ═══════════════════════ 3. SYNAPSE SPARK ═══════════════════════
def spark_sprite(n, idx, seed=6100):
    """Микро-молния: ТОНКАЯ зигзаг-дуга с ветвлением, циан #00FFFF.

    Первая версия была вдвое толще и читалась как блочная буква «Г».
    Толщина снижена до ~0.7 px, сегментов 5, изломы резче — теперь это
    разряд, а не плашка. Ореол даёт свечение, ядро — чистый канон.
    """
    X, Y = grid(n)
    rng = np.random.default_rng(seed + idx * 131)
    ang = [0.30, 1.20, 2.20, 0.80][idx]
    L = n * 0.92
    segs = 4          # 5 сегментов на 7 px = 1.4 px на излом: слишком мелко
    pts = []
    for k in range(segs + 1):
        u = -L / 2 + L * k / segs
        # резкий зигзаг: знак чередуется, амплитуда гуляет
        sgn = 1 if k % 2 else -1
        off = sgn * n * (0.10 + 0.10 * rng.random()) * (0 if k in (0, segs) else 1)
        pts.append((u * math.cos(ang) - off * math.sin(ang),
                    u * math.sin(ang) + off * math.cos(ang)))
    core = np.zeros((n * SS, n * SS))
    w_main = n * 0.058                     # полутолщина ~0.46 px при n=8
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        core = np.maximum(core, seg_dist(X, Y, x0, y0, x1, y1, w_main))
    # ветвление от второго излома
    mx, my = pts[2]
    ba = ang + (1.0 if idx % 2 else -1.0) * 1.15
    bl = n * 0.26
    core = np.maximum(core, seg_dist(X, Y, mx, my,
                                     mx + math.cos(ba) * bl,
                                     my + math.sin(ba) * bl,
                                     w_main * 0.66) * 0.88)
    halo = blur_hi(core, n, rad=1)
    # альфа ядра ПОДНЯТА: тонкая линия покрывает пиксель лишь наполовину,
    # и при core*1.0 дуга composited поверх тёмного фона гасла. Множитель 1.7
    # доводит осевые пиксели до полной непрозрачности — разряд читается ярко.
    a = np.clip(core * 1.7 + halo * 0.85, 0, 1)
    # ТЗ требует МАКСИМАЛЬНУЮ яркость и высокую контрастность: пол рампы
    # поднят, иначе тонкая дуга усреднялась в тёмный teal и не читалась
    tone = np.clip(0.55 + 0.45 * np.clip(core * 1.2 + halo * 0.9, 0, 1), 0, 1)
    rgb = ramp(R_ARC, tone)
    rgb = np.where((core > 0.25)[..., None], np.asarray(CYAN, float), rgb)
    return rgba(rgb, a)


def seg_dist(X, Y, x0, y0, x1, y1, w):
    dx, dy = x1 - x0, y1 - y0
    ln = dx * dx + dy * dy + 1e-9
    t = np.clip(((X - x0) * dx + (Y - y0) * dy) / ln, 0, 1)
    d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy))
    return np.clip(1.0 - d / w, 0, 1)


def blur_hi(a, n, rad=1):
    k = max(1, int(rad * SS))
    out = a.copy()
    for ax in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[ax] = (k, k)
        p = np.pad(out, pad, mode="edge")
        c = np.cumsum(p, axis=ax)
        sl0 = [slice(None)] * 2
        sl1 = [slice(None)] * 2
        sl0[ax] = slice(2 * k, None)
        sl1[ax] = slice(None, -2 * k)
        out = (c[tuple(sl0)] - c[tuple(sl1)]) / (2 * k)
    return out


# ═══════════════════════ 4. BIO SPLATTER ═══════════════════════
def splatter_frame(n, f, seed=7100):
    """Органический всплеск: конус сгустков от точки удара, оседание вниз.

    Точка удара внизу кадра, выброс вверх-в стороны, дальше гравитация.
    Кадр 0 — плотное ядро выброса, 3 — редкие падающие капли.
    """
    mul = [1.0, 1.0, .90, .62][f]
    arr = droplets_up(n, f, seed, R_BLOOD,
                      count=[13, 16, 13, 9][f], grav=1.45, alpha_mul=mul)
    if f <= 1:
        X, Y = grid(n)
        r = np.hypot(X, Y - n * 0.16)
        rad = n * (0.24 - 0.06 * f)
        cov = np.exp(-((r / rad) ** 2) * 1.2)
        a = cov * 0.96
        a = plateau(a, r < n * 0.20)
        keep = a > arr[..., 3]
        arr[..., 3] = np.maximum(arr[..., 3], a)
        tone = np.clip(0.22 + 0.50 * cov, 0, 1)
        arr[..., :3] = np.where(keep[..., None], ramp(R_BLOOD, tone), arr[..., :3])
    return arr


def droplets_up(n, step, seed, stops, count=13, grav=1.2, alpha_mul=1.0):
    """Конус вверх из нижней точки кадра + гравитация (импакт плоти).

    Первая версия: гравитация 0.052*n*t^2 при t до 3.3 съедала весь выброс
    за кадр — спрайт выглядел как красная клякса у нижнего края. Коэффициент
    снижен втрое, скорость подъёма выше: конус успевает раскрыться.
    """
    X, Y = grid(n)
    rng = np.random.default_rng(seed)
    alpha = np.zeros((n * SS, n * SS))
    tone = np.zeros_like(alpha)
    oy = n * 0.28
    for i in range(count):
        # конус УЖЕ: при ±0.52π половина капель летела горизонтально
        # и всплеск читался как красная полоса, а не выброс
        a = -math.pi / 2 + (rng.random() - .5) * math.pi * 0.76
        sp = n * (0.13 + 0.16 * rng.random())
        t = step * 0.85 + 0.45
        cx = math.cos(a) * sp * t
        cy = oy + math.sin(a) * sp * t + grav * n * 0.018 * t * t
        rad = n * (0.042 + 0.070 * rng.random()) * max(0.60, 1.0 - 0.06 * step)
        tb = 0.16 + 0.56 * rng.random()
        d = np.hypot(X - cx, Y - cy)
        cov = np.exp(-((d / rad) ** 2) * 1.25)
        a_i = np.clip(cov * 1.35, 0, 1)
        if rad > n * 0.095:
            a_i = plateau(a_i, d < rad * 0.72)
        keep = a_i > alpha
        alpha = np.maximum(alpha, a_i)
        tone = np.where(keep, np.clip(tb + 0.40 * cov, 0, 1), tone)
    return rgba(ramp(stops, tone), alpha * alpha_mul)


# ═══════════════════════ 5. PSYCHIC SHOCKWAVE ═══════════════════════
def shockwave_frame(n, f, seed=8100):
    """Кольцо ментального импульса: расширение + интерференционная рябь.

    Правки против первой версии: амплитуда зазубренности снижена втрое
    (иначе кольцо читалось как шестерня), максимальный радиус уменьшен до
    6.4 px — на 7.6 кольцо обрезалось краем кадра, и последний кадр
    выглядел как рамка, а не волна.
    """
    X, Y = grid(n)
    r = np.hypot(X, Y)
    ang = np.arctan2(Y, X)
    rad = n * (0.135 + 0.088 * f)            # 2.2 → 6.4 px при n=16
    # НИЗКАЯ гармоника (6) при апскейле читалась как шестигранная шестерня.
    # Переносим зазубренность в высокие гармоники — это интерференционная
    # рябь по гребню, а не полигон.
    jag = (0.014 * np.sin(ang * 9 + f * 0.8)
           + 0.009 * np.sin(ang * 15 - f * 1.3)
           + 0.006 * np.sin(ang * 23 + f * 2.1)) * n
    rr = r - jag
    width = n * (0.075 - 0.011 * f)          # гребень истончается
    crest = np.exp(-(((rr - rad) / width) ** 2))
    fade = [1.0, .90, .64, .34][f]
    # интерференционная рябь ВНУТРИ кольца
    inner = smoothstep(rad, rad - n * 0.26, r)
    ripple = (np.cos((r - rad) * 2.3) * .5 + .5) * inner
    alpha = np.clip(crest * 0.94 + ripple * 0.16, 0, 1) * fade
    alpha = plateau(alpha, np.abs(rr - rad) < width * 0.95)
    tone = np.clip(0.20 + 0.80 * crest + 0.10 * ripple, 0, 1)
    rgb = ramp(R_ARC, tone)
    rgb = np.where((crest > 0.55)[..., None], np.asarray(CYAN, float), rgb)
    return rgba(rgb, alpha)


# ═══════════════════════ 6. MIASMA CLOUD ═══════════════════════
def miasma_frame(n, f, total=8, seed=9100):
    """Клубящийся газ: ВРАЩАЮЩИЕСЯ клубни, а не статичный пушистый шар.

    Первая версия семплила шум в полярных координатах, и радиальный
    envelope забивал структуру — все 8 кадров выглядели одинаково.
    Теперь поле шума декартово и ПОВОРАЧИВАЕТСЯ на 2π за цикл (петля
    бесшовная), а силуэт модулирован по азимуту — ком рваный и живой.
    """
    X, Y = grid(n)
    r = np.hypot(X, Y)
    ang = np.arctan2(Y, X)
    m = n * SS
    th = 2 * math.pi * f / total
    ca, sa = math.cos(th), math.sin(th)
    u = X * ca - Y * sa
    v = X * sa + Y * ca
    fld = norm(fbm(seed, (m, m), ((3, 1.0), (5, .62), (9, .34), (15, .18))))
    billow = sample_noise(fld, u, v, n)
    # рваный силуэт: радиус кома гуляет по азимуту, фаза вращается вместе с газом
    lob = (0.16 * np.sin(ang * 3 - th) + 0.10 * np.sin(ang * 5 + th * 1.6)
           + 0.06 * np.sin(ang * 8 - th * .7))
    edge = n * 0.40 * (1.0 + lob)
    env = np.clip(1.0 - r / edge, 0, 1) ** 0.85
    # складки: контраст шума выше, чтобы клубни читались
    folds = smoothstep(0.30, 0.86, billow)
    dens = env * (0.30 + 0.95 * folds)
    breath = 0.82 + 0.18 * math.sin(2 * math.pi * f / total)
    alpha = smoothstep(0.05, 0.70, dens) * 0.72 * breath
    alpha = np.maximum(alpha, smoothstep(0.66, 0.97, dens) * 0.92)
    alpha = plateau(alpha, dens > 0.84)
    tone = np.clip(0.22 + 0.66 * dens, 0, 1)
    return rgba(ramp(R_MIASMA, tone), alpha)
# ═══════════════════════ сборка и метрики ═══════════════════════
def strip(frames):
    """Вертикальная полоса кадров: ширина кадра, высота = сумма."""
    w = frames[0].width
    h = sum(f.height for f in frames)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y = 0
    for f in frames:
        out.alpha_composite(f, (0, y))
        y += f.height
    return out


def emissive_mask(img, kind):
    """Маска эмиссива: циан там, где частица светится.

    ВНИМАНИЕ (флаг Интегратору): в 1.20.1 частицы рисуются через
    ParticleRenderType.PARTICLE_SHEET_*, а OptionalGlowLayer — слой СУЩНОСТЕЙ
    и для частиц не вызывается. Свечение частиц даёт getLightColor()=0xF000F0
    в классе частицы. Маски приложены как задел и как источник для режима
    «СВЕЧЕНИЕ» в дашборде; в vanilla-рендере частиц они инертны.
    """
    a = np.asarray(img.convert("RGBA"))
    sel = np.zeros(a.shape[:2], bool)
    if kind == "cyan":
        # светится циановое ядро дуги/гребня
        sel = (a[..., 3] > 0) & (a[..., 2] > 150) & (a[..., 1] > 150)
    m = np.zeros_like(a)
    m[sel] = (*CYAN, 255)
    return Image.fromarray(m, "RGBA")


def metrics(img):
    d = list(img.get_flattened_data())
    vis = [p for p in d if p[3] > 0]
    core = [p[:3] for p in d if p[3] == 255]
    c = Counter(p[:3] for p in vis)
    cc = Counter(core)
    return {
        "colors": len(c),
        "top": round(100 * c.most_common(1)[0][1] / len(vis), 1) if vis else 0.0,
        "core_px": len(core),
        "core_colors": len(cc),
        "core_top": round(100 * cc.most_common(1)[0][1] / len(core), 1) if core else 0.0,
        "core": sorted(cc),
        "alpha_n": len({p[3] for p in d}),
        "visible": len(vis),
    }


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{name}.png"
    img.save(p)
    return p


def save_set(name, frames, kind, stops, note):
    """Пишет полосу/спрайт, покадровые файлы и маски. Возвращает строку отчёта."""
    n = frames[0].width
    sheet = strip(frames) if len(frames) > 1 else frames[0]
    save(sheet, name)
    save(emissive_mask(sheet, kind), name + "_glowmask")
    # покадровые файлы: именно они идут в JSON. Vanilla SpriteSet выбирает
    # кадр по ВОЗРАСТУ частицы, а .mcmeta-анимация крутится по общему времени
    # атласа — все пузыри лопались бы синхронно. Кадры файлами = честный
    # жизненный цикл каждой частицы.
    fnames = []
    if len(frames) > 1:
        for i, f in enumerate(frames):
            fn = f"{name}_{i}"
            save(f, fn)
            save(emissive_mask(f, kind), fn + "_glowmask")
            fnames.append(fn)
    else:
        fnames = [name]
    m = metrics(sheet)
    return {"name": name, "size": sheet.size, "frames": len(frames),
            "files": fnames, "kind": kind, "note": note, **m}


def build(verbose=True):
    OUT.mkdir(parents=True, exist_ok=True)
    PJ.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. споры: одиночный спрайт + 4 фазы затухания
    rows.append(save_set("spore_drift",
                         [finish(spore_frame(8, 1), 8, R_DUST)],
                         "none", R_DUST, "одиночный спрайт 8x8"))
    fade = [finish(spore_frame(8, p), 8, R_DUST) for p in range(4)]
    rows.append(save_set("spore_drift_fade", fade, "none", R_DUST,
                         "4 фазы затухания 8x32"))

    # 2. кислота: пузырь и брызги
    rows.append(save_set("acid_bubble",
                         [finish(acid_bubble_frame(16, f), 16, R_ACID)
                          for f in range(6)], "none", R_ACID,
                         "6 кадров 16x96: надувание → натяжение → разрыв"))
    rows.append(save_set("caustic_pop",
                         [finish(caustic_pop_frame(16, f), 16, R_ACID)
                          for f in range(6)], "none", R_ACID,
                         "6 кадров 16x96: разлёт микрокапель"))

    # 3. синаптические дуги — ЦИАН (решение Директора)
    for i in range(4):
        sp = finish(spark_sprite(8, i), 8, [CYAN])
        rows.append(save_set(f"synapse_spark_{i}", [sp], "cyan", [CYAN],
                             "микро-молния 8x8, циан #00FFFF"))

    # 4. органический импакт
    rows.append(save_set("bio_splatter",
                         [finish(splatter_frame(8, f), 8, R_BLOOD)
                          for f in range(4)], "none", R_BLOOD,
                         "4 кадра 8x32: конус капель + гравитация"))

    # 5. ментальное кольцо — ЦИАН по гребню
    rows.append(save_set("psychic_shockwave",
                         [finish(shockwave_frame(16, f), 16, [CYAN])
                          for f in range(4)], "cyan", [CYAN],
                         "4 кадра 16x64: расширение кольца"))

    # 6. миазмы
    rows.append(save_set("miasma_cloud",
                         [finish(miasma_frame(16, f), 16, R_MIASMA)
                          for f in range(8)], "none", R_MIASMA,
                         "8 кадров 16x128: вращение на 2π, бесшовная петля"))

    write_particles(rows)
    if verbose:
        print(f"{'спрайт/шит':26s} {'размер':>9s} {'кадр':>4s} "
              f"{'цв':>5s} {'топ%':>6s} {'ядро':>5s} {'цв.я':>5s} {'топ.я%':>7s} {'α':>4s}")
        for r in rows:
            w, h = r["size"]
            print(f"{r['name']:26s} {f'{w}x{h}':>9s} {r['frames']:4d} "
                  f"{r['colors']:5d} {r['top']:6.1f} {r['core_px']:5d} "
                  f"{r['core_colors']:5d} {r['core_top']:7.1f} {r['alpha_n']:4d}")
    return rows


def split(arr):
    return arr[..., :3], arr[..., 3]


def write_particles(rows):
    """JSON-дескрипторы Minecraft 1.20.1.

    Формат vanilla: {"textures": ["namespace:имя", ...]}. Порядок списка —
    порядок кадров по возрасту частицы (SpriteSet.get(age, lifetime)).
    Для synapse_spark список из 4 спрайтов даёт мерцание дуги за её жизнь.
    """
    by = {r["name"]: r for r in rows}
    defs = {
        "spore_drift": by["spore_drift_fade"]["files"],
        "acid_bubble": by["acid_bubble"]["files"],
        "caustic_pop": by["caustic_pop"]["files"],
        "synapse_spark": [f"synapse_spark_{i}" for i in range(4)],
        "bio_splatter": by["bio_splatter"]["files"],
        "psychic_shockwave": by["psychic_shockwave"]["files"],
        "miasma_cloud": by["miasma_cloud"]["files"],
    }
    for pname, texs in defs.items():
        (PJ / f"{pname}.json").write_text(
            json.dumps({"textures": [f"carnis:{t}" for t in texs]},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return defs


if __name__ == "__main__":
    build()
