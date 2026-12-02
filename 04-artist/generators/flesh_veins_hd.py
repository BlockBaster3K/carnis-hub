#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""flesh_veins_hd.py — ВЕНЫ ЗАРАЖЕНИЯ, HD-ревизия (Директор, ТЗ «кровавые вены»).

12 текстур 128×128, cutout (альфа {0,255}): 4 тира × 3 варианта.
Тир — градация заражения блока Ульем перед поглощением:
  T1 — вен практически нет (тонкие нити, ползущие от кромок);
  T2 — нити врастают глубже, первые ветвления;
  T3 — сеть формируется, магистралей много;
  T4 — вены почти поглотили блок (густая сеть + капилляры + узлы-ганглии).

ПАЛИТРА — та же кровавая, что и у living_flesh после ревизии «мясо» и что у
референса 99-incoming/flesh_veins_cutout_seamless.zip:
(24,2,4)/(69,9,17)/(110,16,29)/(139,20,37). Вены = продолжение плоти по заражению.
Свечения НЕТ (вены — кровеносные, не нервы; блок копирует GLOW_LICHEN, cutout).

БЕСШОВНОСТЬ И КОННЕКТ (ключевое требование ТЗ):
  * Поворот НЕ учитывается (директива) — нужна бесшовность СДВИГОМ (translate).
  * Все 12 текстур делят ОБЩУЮ систему краевых якорей: 3 горизонтальных магистрали
    пересекают левую/правую кромку в y={18,57,96}, 3 вертикальных — верхнюю/нижнюю
    в x={27,68,109}. У каждой — канонический «воротник» (collar) глубиной 7 px и
    полушириной 2.5 px, ОДИНАКОВЫЙ у всех 12. Кольцо кромки (<7 px) рендерится
    ТОЛЬКО воротником → кромки всех 12 байт-в-байт идентичны.
  * Следствие: col0==col127, row0==row127 у каждой (self-wrap шов = 0), и любая
    пара A|B (в т.ч. разные тиры) стыкуется пиксель-в-пиксель — вены переходят
    через границу блока непрерывно. Интерьер разный (тираж/вариант), кромки общие.
  * Интерьерные пути не пересекают кромку вне якорей (отражение от границ),
    поэтому лишних «оборванных» вен на стыке нет.

Запуск: .venv/bin/python 04-artist/generators/flesh_veins_hd.py
Выход: textures/block/flesh_veins_t{1..4}{,_1,_2}.png, превью-дашборд, ZIP.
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
TB = ART / "textures" / "block"
PREV = ART / "previews"
DEL = ART / "deliverables"
RES = 128
COLLAR = 7                 # глубина канонического воротника (px)
CW = 2.5                   # полуширина воротника (px) → вена 5 px
MARGIN = 8                 # интерьерные пути не ближе этого к кромке
SEED = 28117

# Кровавая палитра вен (якоря референса) — непрерывный рамп для HD-светотени.
VEIN_RAMP = [(24, 2, 4), (44, 5, 10), (69, 9, 17), (92, 13, 23),
             (110, 16, 29), (139, 20, 37), (156, 26, 43), (174, 36, 50)]

# Краевые якоря (общие для всех 12).
H_ANCH = (18, 57, 96)      # горизонтальные магистрали: left/right кромка, y
V_ANCH = (27, 68, 109)     # вертикальные: top/bottom кромка, x

TIERS = {
    1: dict(trunk_len=(13, 21), trunk_w=(0.6, 0.9), branches=(0, 1),
            br_len=(8, 15), br_w=(0.5, 0.7), threads=(2, 4), thread_len=(10, 22),
            through=0, cap=0, nodes=0, swell=0.0),
    2: dict(trunk_len=(34, 48), trunk_w=(1.2, 1.6), branches=(1, 2),
            br_len=(15, 26), br_w=(0.7, 1.1), threads=(3, 5), thread_len=(14, 26),
            through=1, cap=10, nodes=1, swell=0.5),
    3: dict(trunk_len=(58, 80), trunk_w=(1.7, 2.3), branches=(2, 3),
            br_len=(24, 40), br_w=(0.9, 1.4), threads=(4, 6), thread_len=(16, 30),
            through=2, cap=34, nodes=2, swell=1.1),
    4: dict(trunk_len=(82, 116), trunk_w=(2.6, 3.6), branches=(3, 5),
            br_len=(30, 52), br_w=(1.1, 1.8), threads=(5, 8), thread_len=(18, 34),
            through=3, cap=78, nodes=3, swell=1.9),
}


def ramp_color(stops, t):
    t = float(np.clip(t, 0, 1))
    n = len(stops) - 1
    f = t * n
    i = min(int(f), n - 1)
    a = np.array(stops[i], float)
    b = np.array(stops[i + 1], float)
    return a + (b - a) * (f - i)


def ramp_arr(stops, T):
    T = np.clip(T, 0, 1)
    n = len(stops) - 1
    f = T * n
    i = np.minimum(f.astype(int), n - 1)
    frac = (f - i)[..., None]
    A = np.array(stops, float)[i]
    Bn = np.array(stops, float)[i + 1]
    return A + (Bn - A) * frac


# ─────────────────────────── глобальное зерно (общее для всех 12) ───────────────────────────

def _hash2(x, y, s):
    h = (x * 374761393 + y * 668265263 + s * 2147483647) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def value_noise(seed, freq):
    """Тор-периодический value-noise (freq×freq ячеек на 128)."""
    g = np.array([[_hash2(ix % freq, iy % freq, seed) for ix in range(freq)]
                  for iy in range(freq)])
    yy, xx = np.mgrid[0:RES, 0:RES]
    fx = xx / RES * freq
    fy = yy / RES * freq
    x0 = fx.astype(int) % freq
    y0 = fy.astype(int) % freq
    x1 = (x0 + 1) % freq
    y1 = (y0 + 1) % freq
    tx = fx - fx.astype(int)
    ty = fy - fy.astype(int)
    sx = tx * tx * (3 - 2 * tx)
    sy = ty * ty * (3 - 2 * ty)
    a = g[y0, x0]; b = g[y0, x1]; c = g[y1, x0]; d = g[y1, x1]
    return (a * (1 - sx) + b * sx) * (1 - sy) + (c * (1 - sx) + d * sx) * sy


GRAIN = value_noise(SEED + 5, 24) * 0.6 + value_noise(SEED + 9, 48) * 0.4
GRAIN2 = value_noise(SEED + 13, 64)


# ─────────────────────────── воротник (канонический, общий) ───────────────────────────

def stamp(F, x, y, w):
    """Вписать диск полуширины w в поле F (max-blend), без wrap (локально)."""
    r = int(math.ceil(w)) + 1
    x0 = max(0, int(x) - r); x1 = min(RES, int(x) + r + 1)
    y0 = max(0, int(y) - r); y1 = min(RES, int(y) + r + 1)
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    val = np.clip(1.0 - d / max(w, 0.35), 0, 1)
    F[y0:y1, x0:x1] = np.maximum(F[y0:y1, x0:x1], val)


def collar_field():
    """Каноническое поле воротников — ОДИНАКОВОЕ у всех 12 текстур."""
    C = np.zeros((RES, RES))
    for a in H_ANCH:
        for dx in range(COLLAR):                 # left → right
            stamp(C, dx, a, CW)
            stamp(C, RES - 1 - dx, a, CW)        # right → left
    for a in V_ANCH:
        for dy in range(COLLAR):                 # top → down
            stamp(C, a, dy, CW)
            stamp(C, a, RES - 1 - dy, CW)        # bottom → up
    return C


COLLAR_F = collar_field()
RING = (np.minimum(np.minimum(np.arange(RES), RES - 1 - np.arange(RES))[:, None],
                   np.minimum(np.arange(RES), RES - 1 - np.arange(RES))[None, :]) < COLLAR)


# ─────────────────────────── рост путей (меандр + отражение от границ) ───────────────────────────

def _reflect(x, y, ang):
    lo, hi = MARGIN, RES - 1 - MARGIN
    if x < lo:
        x = lo + (lo - x); ang = math.pi - ang
    elif x > hi:
        x = hi - (x - hi); ang = math.pi - ang
    if y < lo:
        y = lo + (lo - y); ang = -ang
    elif y > hi:
        y = hi - (y - hi); ang = -ang
    return x, y, ang


def grow(rng, start, ang, length, w0, w1, swell=0.0, step=0.7):
    """Меандрирующий путь от start внутрь; полуширина w0→w1 (с набуханием swell)."""
    pts = []
    x, y = start
    n = max(2, int(length / step))
    for i in range(n):
        t = i / (n - 1)
        # набухание в первой трети, затем сужение к кончику
        sw = swell * math.sin(min(t / 0.33, 1.0) * math.pi * 0.5) if t < 0.33 else swell * (1 - (t - 0.33) / 0.67)
        w = max(0.4, w0 + (w1 - w0) * t + max(sw, 0))
        pts.append((x, y, w))
        ang += rng.normal(0, 0.20)
        nx = x + math.cos(ang) * step
        ny = y + math.sin(ang) * step
        nx, ny, ang = _reflect(nx, ny, ang)
        x, y = nx, ny
    return pts


def grow_toward(rng, start, target, length, w0, w1, swell=0.0, step=0.7):
    """Путь от start к target (магистраль через весь блок), с меандром."""
    pts = []
    x, y = start
    n = max(2, int(length / step))
    for i in range(n):
        t = i / (n - 1)
        sw = swell * math.sin(min(t / 0.3, 1.0) * math.pi) 
        w = max(0.5, w0 + (w1 - w0) * t + max(sw, 0))
        pts.append((x, y, w))
        want = math.atan2(target[1] - y, target[0] - x)
        da = (want - ang + math.pi) % (2 * math.pi) - math.pi if i else 0
        ang = (ang + 0.22 * da + rng.normal(0, 0.16)) if i else want + rng.normal(0, 0.2)
        nx = x + math.cos(ang) * step
        ny = y + math.sin(ang) * step
        nx, ny, ang = _reflect(nx, ny, ang)
        x, y = nx, ny
        if math.hypot(target[0] - x, target[1] - y) < 4:
            break
    return pts


def raster_paths(paths):
    F = np.zeros((RES, RES))
    for pts in paths:
        for (x, y, w) in pts:
            stamp(F, x, y, w)
    return F


def collar_endpoints():
    """Концы воротников (старт интерьерных магистралей) + направление внутрь."""
    eps = []
    for a in H_ANCH:
        eps.append(((COLLAR, a), 0.0))                 # left → +x
        eps.append(((RES - 1 - COLLAR, a), math.pi))   # right → -x
    for a in V_ANCH:
        eps.append(((a, COLLAR), math.pi / 2))         # top → +y
        eps.append(((a, RES - 1 - COLLAR), -math.pi / 2))  # bottom → -y
    return eps


def build_texture(tier, variant):
    cfg = TIERS[tier]
    rng = np.random.default_rng(SEED + tier * 1009 + variant * 7919)
    eps = collar_endpoints()
    paths = []
    # магистрали от каждого якоря
    for (sx, sy), ang in eps:
        L = rng.uniform(*cfg["trunk_len"])
        w1 = rng.uniform(*cfg["trunk_w"])
        p = grow(rng, (sx, sy), ang + rng.normal(0, 0.25), L, CW, w1, swell=cfg["swell"])
        paths.append(p)
        # ветвления от магистрали
        nb = rng.integers(cfg["branches"][0], cfg["branches"][1] + 1)
        for _ in range(nb):
            if len(p) < 6:
                continue
            idx = int(rng.integers(len(p) // 4, len(p) - 1))
            bx, by, bw = p[idx]
            bang = ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.5)
            bl = rng.uniform(*cfg["br_len"])
            bw1 = rng.uniform(*cfg["br_w"])
            paths.append(grow(rng, (bx, by), bang, bl, max(bw * 0.8, 0.6), bw1, swell=cfg["swell"] * 0.4))
    # сквозные магистрали (якорь→якорь) — непрерывные «шоссе» через блок
    if cfg["through"]:
        pairs = rng.choice(len(eps), size=(cfg["through"], 2), replace=False)
        for i, j in pairs:
            if i == j:
                continue
            (sx, sy), _ = eps[i]
            (tx, ty), _ = eps[j]
            dist = math.hypot(tx - sx, ty - sy)
            w1 = rng.uniform(*cfg["trunk_w"])
            paths.append(grow_toward(rng, (sx, sy), (tx, ty), dist * 1.25, CW, w1, swell=cfg["swell"]))
    # свободные interior-нити (ранние капилляры)
    nt = rng.integers(cfg["threads"][0], cfg["threads"][1] + 1)
    for _ in range(nt):
        sx = rng.uniform(MARGIN + 4, RES - MARGIN - 4)
        sy = rng.uniform(MARGIN + 4, RES - MARGIN - 4)
        ang = rng.uniform(0, 2 * math.pi)
        L = rng.uniform(*cfg["thread_len"])
        paths.append(grow(rng, (sx, sy), ang, L, rng.uniform(0.5, 0.8), rng.uniform(0.4, 0.7)))
    # капиллярная сеть между магистралями (T2+)
    for _ in range(cfg["cap"]):
        sx = rng.uniform(MARGIN + 2, RES - MARGIN - 2)
        sy = rng.uniform(MARGIN + 2, RES - MARGIN - 2)
        ang = rng.uniform(0, 2 * math.pi)
        L = rng.uniform(8, 26)
        paths.append(grow(rng, (sx, sy), ang, L, rng.uniform(0.45, 0.8), rng.uniform(0.4, 0.7)))
    F_int = raster_paths(paths)
    # узлы-ганглии на магистралях (T2+)
    if cfg["nodes"]:
        for p in paths[:len(eps)]:
            for _ in range(cfg["nodes"]):
                if len(p) < 4:
                    continue
                x, y, w = p[int(rng.integers(1, len(p) - 1))]
                stamp(F_int, x, y, w * 1.5 + 0.6)
    # кромка = ТОЛЬКО канонический воротник (идентична у всех 12)
    F = np.where(RING, COLLAR_F, np.maximum(F_int, COLLAR_F))
    alpha = (F >= 0.12).astype(np.uint8) * 255
    # Светотень поперёк вены. Интерьер — общее зерно (органика). Воротник (кольцо
    # кромки) — КАНОНИЧЕСКАЯ светотень только от C, без зерна: зерно асимметрично
    # на wrap (col0 vs col127), а воротник обязан быть байт-идентичным у всех 12
    # и при self-wrap. Поэтому в кольце tone = C (чистое поперечное сечение).
    tone_int = np.clip(F * (0.84 + 0.24 * GRAIN), 0, 1)
    tone_ring = np.clip(COLLAR_F, 0, 1)
    tone = np.where(RING, tone_ring, tone_int)
    rgb = ramp_arr(VEIN_RAMP, tone)
    # мокрый блик на ядрах вен — только интерьер (не трогаем канонический воротник)
    spec = (F > 0.9) & (GRAIN2 > 0.82) & (~RING)
    rgb[spec] = rgb[spec] * 0.5 + np.array([188, 50, 58]) * 0.5
    img = np.zeros((RES, RES, 4), np.uint8)
    img[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    img[:, :, 3] = alpha
    return Image.fromarray(img, "RGBA"), float(alpha.mean()) / 255.0


def variant_names(tier):
    return [f"flesh_veins_t{tier}", f"flesh_veins_t{tier}_1", f"flesh_veins_t{tier}_2"]


# ─────────────────────────── гейты ───────────────────────────

def edge_lines(a):
    return (a[:, 0].copy(), a[:, -1].copy(), a[0].copy(), a[-1].copy())


def gates(textures):
    problems = []
    covs = {}
    ref_edges = None
    for tier in (1, 2, 3, 4):
        tier_cov = []
        for v, nm in enumerate(variant_names(tier)):
            a = np.asarray(textures[nm])
            alphas = set(a[:, :, 3].ravel().tolist())
            if alphas - {0, 255}:
                problems.append(f"{nm}: альфа не cutout {sorted(alphas)[:5]}")
            op = a[:, :, 3] > 0
            cov = op.mean()
            tier_cov.append(cov)
            # палитра: только кровавая семья (R доминирует, G/B низкие)
            cols = a[:, :, :3][op].astype(int)
            bad = ((cols[:, 1] > cols[:, 0] * 0.55) | (cols[:, 2] > cols[:, 0] * 0.62)).sum()
            if bad > 0:
                problems.append(f"{nm}: {bad} px вне кровавой семьи")
            e = edge_lines(a)
            if ref_edges is None:
                ref_edges = e
            else:
                for k in range(4):
                    if not np.array_equal(e[k], ref_edges[k]):
                        problems.append(f"{nm}: кромка {k} отличается от эталона (коннект сломан)")
            # self-wrap: col0==col127, row0==row127
            if not np.array_equal(e[0], e[1]):
                problems.append(f"{nm}: col0 != col127 (self-wrap шов)")
            if not np.array_equal(e[2], e[3]):
                problems.append(f"{nm}: row0 != row127 (self-wrap шов)")
        covs[tier] = tier_cov
    # градация покрытия: T1 < T2 < T3 < T4 (по среднему)
    means = [np.mean(covs[t]) for t in (1, 2, 3, 4)]
    for i in range(3):
        if means[i] >= means[i + 1]:
            problems.append(f"градация покрытия не растёт: T{i+1}={means[i]:.3f} >= T{i+2}={means[i+1]:.3f}")
    return problems, covs, means


# ─────────────────────────── превью-дашборд ───────────────────────────

def _font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _tile(im, n=3):
    out = Image.new("RGBA", (RES * n, RES * n))
    for x in range(n):
        for y in range(n):
            out.paste(im, (x * RES, y * RES))
    return out


def _checker(size, c1=(58, 52, 50), c2=(72, 66, 62), cell=16):
    im = Image.new("RGB", (size, size), c1)
    d = ImageDraw.Draw(im)
    for y in range(0, size, cell):
        for x in range(0, size, cell):
            if (x // cell + y // cell) % 2:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=c2)
    return im


def build_preview(textures, covs, means):
    """Дашборд: тиры × (3 варианта + 3×3 тайлинг), кросс-тир стык, покрытие."""
    S = 150                      # масштаб превью одной текстуры
    PAD = 16
    HEAD = 40
    fT = _font(20); fL = _font(14); fS = _font(12)
    # строка тира: label | v0 | v1 | v2 | tile3x3(v0) | coverage
    tileS = 180
    rowH = max(S, tileS) + 30
    W = PAD + 90 + 3 * (S + PAD) + tileS + PAD + 170
    H = HEAD + 4 * rowH + 210 + PAD
    canvas = Image.new("RGB", (W, H), (24, 20, 22))
    d = ImageDraw.Draw(canvas)
    d.text((PAD, 10), "ВЕНЫ ЗАРАЖЕНИЯ · flesh_veins HD 128² · 4 тира × 3 варианта · cutout",
           fill=(235, 225, 220), font=fT)
    for ti, tier in enumerate((1, 2, 3, 4)):
        y0 = HEAD + ti * rowH
        d.text((PAD, y0 + 4), f"ТИР {tier}", fill=(255, 120, 110), font=fT)
        desc = {1: "почти нет", 2: "врастание", 3: "сеть", 4: "поглощение"}[tier]
        d.text((PAD, y0 + 30), desc, fill=(200, 180, 175), font=fS)
        d.text((PAD, y0 + 48), f"{means[ti]*100:.0f}% сред.", fill=(180, 160, 155), font=fS)
        x = PAD + 90
        for v in range(3):
            nm = variant_names(tier)[v]
            bg = _checker(S)
            im = textures[nm].resize((S, S), Image.NEAREST)
            bg.paste(im, (0, 0), im)
            canvas.paste(bg, (x, y0))
            d.text((x, y0 + S + 4), f"v{v}  {covs[tier][v]*100:.1f}%", fill=(210, 195, 190), font=fL)
            x += S + PAD
        # 3×3 тайлинг v0 — бесшовность сдвигом
        bg = _checker(tileS)
        tl = _tile(textures[variant_names(tier)[0]], 3).resize((tileS, tileS), Image.NEAREST)
        bg.paste(tl, (0, 0), tl)
        canvas.paste(bg, (x, y0))
        d.text((x, y0 + tileS + 4), "тайлинг 3×3 (шов=0)", fill=(210, 195, 190), font=fL)
        x += tileS + PAD
        # полоса покрытия
        bw = 130
        d.rectangle([x, y0 + 10, x + bw, y0 + 26], outline=(120, 100, 95))
        d.rectangle([x + 1, y0 + 11, x + 1 + int(bw * means[ti]), y0 + 25], fill=(170, 30, 40))
        d.text((x, y0 + 32), "покрытие блока", fill=(180, 160, 155), font=fS)
    # кросс-тир стык: T1|T2|T3|T4 в ряд (вариант 0) — вены переходят через границы
    y0 = HEAD + 4 * rowH + 6
    d.text((PAD, y0), "КРОСС-ТИР СТЫК  T1 | T2 | T3 | T4  (вариант 0) — вены непрерывны через границы блоков:",
           fill=(235, 225, 220), font=fL)
    yy = y0 + 24
    stripW = 4 * S
    bg = _checker(stripW)
    # горизонтальный стык: правая кромка T_i встречается с левой T_{i+1}
    x = 0
    for tier in (1, 2, 3, 4):
        im = textures[variant_names(tier)[0]].resize((S, S), Image.NEAREST)
        bg.paste(im, (x, 0), im)
        x += S
    canvas.paste(bg, (PAD, yy))
    for k in range(1, 4):
        d.line([PAD + k * S, yy, PAD + k * S, yy + S], fill=(255, 220, 120), width=1)
    d.text((PAD, yy + S + 4), "жёлтые линии — границы блоков; вены переходят через них без разрыва (общие краевые якоря)",
           fill=(200, 180, 175), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "flesh_veins_hd_preview.png"
    canvas.save(out)
    return out


# ─────────────────────────── пакет ───────────────────────────

def pack(textures):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_FleshVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Flesh Veins HD (12 текстур, 128², cutout)",
           "# Кровавая палитра плоти; 4 тира × 3 варианта; бесшовность сдвигом + кросс-коннект.",
           "# Свечения нет (кровеносные вены, не нервы). render_type: minecraft:cutout.", ""]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for tier in (1, 2, 3, 4):
            for nm in variant_names(tier):
                data = io.BytesIO()
                textures[nm].save(data, "PNG")
                b = data.getvalue()
                zi = zipfile.ZipInfo(prefix + nm + ".png", date_time=(1980, 1, 1, 0, 0, 0))
                zi.external_attr = 0o644 << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, b)
                man.append(f"{prefix}{nm}.png  sha256={hashlib.sha256(b).hexdigest()}")
        zi = zipfile.ZipInfo("MANIFEST.txt", date_time=(1980, 1, 1, 0, 0, 0))
        zi.external_attr = 0o644 << 16
        z.writestr(zi, "\n".join(man) + "\n")
    return dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest()


def build_context_preview(textures):
    """In-context: вены T1..T4 на грунте (как заражённая стена в игре) и на живой
    плоти (продолжение ткани). Демонстрирует градацию и цветовое родство с плотью."""
    rng = np.random.default_rng(7)
    dirt = np.clip(np.array([121, 85, 58]) + rng.normal(0, 14, (RES, RES, 1)), 0, 255).astype(np.uint8)
    dirt_im = Image.fromarray(dirt, "RGB")
    flesh = Image.open(TB / "living_flesh_block.png").convert("RGB")
    f = _font(13)
    demo = Image.new("RGB", (RES * 4 + 30, RES * 2 + 60), (24, 20, 22))
    d = ImageDraw.Draw(demo)
    d.text((4, 4), "Вены на грунте (как в игре) — T1..T4:", fill=(230, 220, 215), font=f)
    for i, t in enumerate((1, 2, 3, 4)):
        vv = textures[variant_names(t)[0]]
        b = dirt_im.copy(); b.paste(vv, (0, 0), vv); demo.paste(b, (i * (RES + 8), 24))
    d.text((4, RES + 34), "Вены на живой плоти (продолжение ткани) — T1..T4:", fill=(230, 220, 215), font=f)
    for i, t in enumerate((1, 2, 3, 4)):
        vv = textures[variant_names(t)[0]]
        b = flesh.copy(); b.paste(vv, (0, 0), vv); demo.paste(b, (i * (RES + 8), RES + 54))
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "flesh_veins_in_context.png"
    demo.save(out)
    return out


def build(verbose=True):
    TB.mkdir(parents=True, exist_ok=True)
    textures = {}
    for tier in (1, 2, 3, 4):
        for v, nm in enumerate(variant_names(tier)):
            im, cov = build_texture(tier, v)
            im.save(TB / f"{nm}.png")
            textures[nm] = im
    problems, covs, means = gates(textures)
    if verbose:
        for tier in (1, 2, 3, 4):
            cs = ", ".join(f"{c*100:.1f}%" for c in covs[tier])
            print(f"T{tier}: покрытие [{cs}]  среднее {means[tier-1]*100:.1f}%")
        print("гейты:", "ЧИСТО" if not problems else problems)
    prev = build_preview(textures, covs, means)
    ctx = build_context_preview(textures)
    dest, size, sha = pack(textures)
    if verbose:
        print(f"превью: {prev.name}, {ctx.name}")
        print(f"пакет: {dest.name} ({size} байт, SHA-256 {sha})")
        print("ИТОГ:", "ЧИСТО" if not problems else "ЕСТЬ ПРОБЛЕМЫ")
    return problems, covs, means, sha


if __name__ == "__main__":
    probs, _, _, _ = build()
    raise SystemExit(1 if probs else 0)