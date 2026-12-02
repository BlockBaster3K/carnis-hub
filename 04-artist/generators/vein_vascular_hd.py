#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — УНИВЕРСАЛЬНАЯ ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ред.3, правка Директора).

12 текстур 128×128, Alpha Cutout: 4 тира заражения × 3 универсальные вариации.
Имена: vein_t{1..4}_var{1..3}.png + эмиссив vein_t{1..4}_var{1..3}_e.png.

ПРАВКА ДИРЕКТОРА (ред.3):
  * швы больше не «палки»: канонический воротник — ИЗОГНУТЫЕ S-продолжения вен
    (свой изгиб на каждый шлюз, плавное сужение к interior), а не прямые обрубки;
    interior-магистрали растут ИЗ кончиков воротника с совпадающей касательной/шириной;
  * T3/T4 — связная сосудистая система (магистрали шлюз→шлюз, иерархические ветви,
    венозные мешки), а не случайная штриховка; T4 — ковёр ЖГУТОВ с тёмными
    межжгутовыми каналами, а не красное поле;
  * убран периметральный stipple-«ров» — контент подходит к кромке, сетка не читается.

ТИРЫ (плотность покрытия):
  T1 капиллярное проникновение ~10–15% (нити 1–3 px);
  T2 развивающаяся сеть       ~25–35% (протоки 3–5 px, первые узлы);
  T3 магистральные жгуты      ~50–60% (стволы 6–10 px, аневризмы до 14 px);
  T4 гипертрофированный миокард ~75–85% (ковёр жгутов + венозные мешки).

ОБЪЁМНЫЙ ШЕЙДИНГ (цилиндр, 5 ступеней): контактная AO-тень → тёмный скат → тело →
хребтовый валик → влажные блики. Палитра — АНАЛОГ живой плоти (кровавый crimson).

СТЫКОВКА: общие краевые шлюзы {36,64,92} на 4 гранях; канонический воротник
(байт-идентичен у всех 12) → кромки совпадают → любая вариация любого тира
стыкуется с любой без швов. Альфа бинарна {0,255} (стандарт alpha_audit).

ЭМИССИВ _e.png: циан #00FFFF только по осевым линиям МАГИСТРАЛЕЙ (1–2 px) + ядра
узлов; бока/кромка чёрные; вне вены прозрачно.

Запуск: .venv/bin/python 04-artist/generators/vein_vascular_hd.py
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
SEED = 51723

LX, LY, LZ = -0.45, -0.55, 0.70

BODY_RAMP = [(46, 6, 12), (68, 9, 17), (96, 14, 25), (124, 20, 34),
             (156, 32, 47), (190, 58, 70)]
AO_COL = np.array([16, 2, 5], float)
AO_COL2 = np.array([26, 3, 8], float)
GLOSS_COL = np.array([240, 196, 194], float)
CYAN = (0, 255, 255)

GATES = (36, 64, 92)
FRAME = 2                  # каноническая рамка (байт-идентична)
MARGIN = 3                 # interior-центры не ближе этого к кромке
STUB_LEN = 16.0            # длина канонического изогнутого продолжения
STUB_W0 = 2.4              # полуширина у кромки (~5 px диаметр)
STUB_W1 = 1.7              # полуширина у interior-кончика
STUB_BEND = {36: 5.5, 64: -3.0, 92: 4.0}   # боковой изгиб каждого шлюза (px)

TRUNK, BRANCH, CAP, NODE, DIVE = 0, 1, 2, 3, 4

TIERS = {
    1: dict(cov=(0.10, 0.15), through=1, trunk_w=(0.8, 1.2),
            tip_len=(16, 30), tip_w=(0.6, 1.0), branches=(0, 1), br_len=(8, 16),
            tertiary=0, sacs=0, sac_w=(0, 0), inter=0, dive=0),
    2: dict(cov=(0.25, 0.35), through=2, trunk_w=(2.0, 2.8),
            tip_len=(32, 50), tip_w=(1.5, 2.2), branches=(2, 3), br_len=(20, 36),
            tertiary=2, sacs=3, sac_w=(3.0, 4.2), inter=4, dive=0),
    3: dict(cov=(0.50, 0.60), through=4, trunk_w=(3.6, 5.0),
            tip_len=(44, 64), tip_w=(2.4, 3.4), branches=(3, 4), br_len=(28, 50),
            tertiary=3, sacs=5, sac_w=(5.2, 7.0), inter=11, dive=1),
    4: dict(cov=(0.75, 0.85), through=6, trunk_w=(4.8, 6.0),
            tip_len=(50, 72), tip_w=(3.0, 4.2), branches=(4, 6), br_len=(34, 62),
            tertiary=4, sacs=9, sac_w=(6.2, 8.4), inter=24, dive=2),
}


def ramp_arr(stops, T):
    T = np.clip(T, 0, 1)
    n = len(stops) - 1
    f = T * n
    i = np.minimum(f.astype(int), n - 1)
    frac = (f - i)[..., None]
    A = np.array(stops, float)[i]
    Bn = np.array(stops, float)[i + 1]
    return A + (Bn - A) * frac


# ─────────────────────────── шумовые поля ───────────────────────────

def _h2(x, y, s):
    h = (x * 374761393 + y * 668265263 + s * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def vnoise(seed, freq):
    g = np.array([[_h2(ix % freq, iy % freq, seed) for ix in range(freq)] for iy in range(freq)])
    yy, xx = np.mgrid[0:RES, 0:RES]
    fx = xx / RES * freq; fy = yy / RES * freq
    x0 = fx.astype(int) % freq; y0 = fy.astype(int) % freq
    x1 = (x0 + 1) % freq; y1 = (y0 + 1) % freq
    tx = fx - fx.astype(int); ty = fy - fy.astype(int)
    sx = tx * tx * (3 - 2 * tx); sy = ty * ty * (3 - 2 * ty)
    a = g[y0, x0]; b = g[y0, x1]; c = g[y1, x0]; d = g[y1, x1]
    return (a * (1 - sx) + b * sx) * (1 - sy) + (c * (1 - sx) + d * sx) * sy


GRAIN = vnoise(SEED + 5, 28) * 0.6 + vnoise(SEED + 9, 56) * 0.4
GLOSS_N = vnoise(SEED + 13, 64)
STIP = np.array([[_h2(x, y, SEED + 21) for x in range(RES)] for y in range(RES)])


# ─────────────────────────── растеризация ───────────────────────────

def rasterize(samples):
    dist = np.full((RES, RES), 1e9)
    s = np.zeros((RES, RES)); w = np.zeros((RES, RES))
    nx = np.zeros((RES, RES)); ny = np.zeros((RES, RES))
    kind = np.full((RES, RES), -1, int); fade = np.ones((RES, RES))
    for (x, y, hw, tx, ty, kd, fd) in samples:
        Nx, Ny = -ty, tx
        r = int(math.ceil(hw)) + 2
        x0 = max(0, int(x) - r); x1 = min(RES, int(x) + r + 1)
        y0 = max(0, int(y) - r); y1 = min(RES, int(y) + r + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dx = xx - x; dy = yy - y
        d = np.sqrt(dx * dx + dy * dy)
        sub = dist[y0:y1, x0:x1]
        upd = d < sub
        if not upd.any():
            continue
        perp = dx * Nx + dy * Ny
        sub[upd] = d[upd]
        s[y0:y1, x0:x1][upd] = np.clip(perp / max(hw, 0.4), -1, 1)[upd]
        w[y0:y1, x0:x1][upd] = hw
        nx[y0:y1, x0:x1][upd] = Nx
        ny[y0:y1, x0:x1][upd] = Ny
        kind[y0:y1, x0:x1][upd] = kd
        fade[y0:y1, x0:x1][upd] = fd
    return dict(dist=dist, s=s, w=w, nx=nx, ny=ny, kind=kind, fade=fade)


def shade(buf, canon=False):
    dist, s, w, nx, ny, kind, fade = (buf[k] for k in ("dist", "s", "w", "nx", "ny", "kind", "fade"))
    inside = (dist < w * 1.02) & (w > 0)
    if canon:
        alpha = inside
    else:
        alpha = inside & (STIP < fade)   # бинарный stipple только на кончиках/нырянии
    rnd = np.sqrt(np.clip(1 - s * s, 0, 1))
    ndotl = nx * LX + ny * LY
    diffuse = np.clip(s * ndotl + rnd * LZ, 0, 1)
    if not canon:
        diffuse = np.clip(diffuse * (0.9 + 0.18 * GRAIN), 0, 1)
    rgb = ramp_arr(BODY_RAMP, diffuse)
    ao = np.clip((np.abs(s) - 0.72) / 0.28, 0, 1)
    ao_col = AO_COL[None, None, :] * (1 - ao[..., None] * 0.5) + AO_COL2[None, None, :] * (ao[..., None] * 0.5)
    rgb = rgb * (1 - ao[..., None]) + ao_col * ao[..., None]
    dive = (kind == DIVE)
    rgb[dive] = rgb[dive] * 0.42
    gloss = (diffuse > 0.88) & (GLOSS_N > 0.78) & (np.abs(s) < 0.55) & (~dive) & (not canon)
    rgb[gloss] = GLOSS_COL
    img = np.zeros((RES, RES, 4), np.uint8)
    rgb = np.clip(rgb, 0, 255)
    rgb[~alpha] = 0
    img[:, :, :3] = rgb.astype(np.uint8)
    img[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    # эмиссив: циан ТОЛЬКО по осевым линиям магистралей (TRUNK) + ядра узлов
    syn = (np.abs(s) < 0.17) & (w >= 2.0) & (kind == TRUNK) & (~dive)
    core = (kind == NODE) & (dist < w * 0.34)
    emit = (syn | core) & alpha
    e = np.zeros((RES, RES, 4), np.uint8)
    e[:, :, 1] = np.where(emit, 255, 0)
    e[:, :, 2] = np.where(emit, 255, 0)
    e[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    gm = np.zeros((RES, RES, 4), np.uint8)
    gm[emit] = (*CYAN, 255)
    return Image.fromarray(img, "RGBA"), Image.fromarray(e, "RGBA"), Image.fromarray(gm, "RGBA"), float(alpha.mean())


# ─────────────────────────── канонический воротник (изогнутые продолжения) ───────────────────────────

def _stub_local(a):
    """Локальные сэмплы продолжения: +x вглубь тайла, +y вдоль грани.
    Перпендикулярен кромке при t=0 (C1-стык), плавно изгибается к кончику."""
    B = STUB_BEND[a]
    pts = []
    n = int(STUB_LEN / 0.5) + 1
    for i in range(n):
        t = i / (n - 1)
        x = t * STUB_LEN
        y = B * t * t
        w = STUB_W0 + (STUB_W1 - STUB_W0) * t
        dxdt = STUB_LEN
        dydt = 2 * B * t
        L = math.hypot(dxdt, dydt)
        pts.append((x, y, w, dxdt / L, dydt / L))
    return pts


def collar_samples():
    cs = []
    for a in GATES:
        for (x, y, w, tx, ty) in _stub_local(a):
            cs.append((x, a + y, w, tx, ty, TRUNK, 1.0))                    # лево
            cs.append((RES - 1 - x, a + y, w, -tx, ty, TRUNK, 1.0))         # право (mirror x)
            cs.append((a + y, x, w, ty, tx, TRUNK, 1.0))                    # верх
            cs.append((a + y, RES - 1 - x, w, ty, -tx, TRUNK, 1.0))         # низ
    return cs


def collar_tips():
    """Кончики воротника: (pos, angle_into_tile, width) — сиды interior-вен."""
    tips = []
    for a in GATES:
        loc = _stub_local(a)
        x, y, w, tx, ty = loc[-1]
        ang = math.atan2(ty, tx)
        tips.append(((x, a + y), ang, w))
        tips.append(((RES - 1 - x, a + y), math.pi - ang, w))
        tips.append(((a + y, x), math.atan2(tx, ty), w))
        tips.append(((a + y, RES - 1 - x), math.atan2(-tx, ty), w))
    return tips


_COL_BUF = rasterize(collar_samples())
CANON_MASK = ((_COL_BUF["dist"] < _COL_BUF["w"] * 1.02) & (_COL_BUF["w"] > 0))
_dd = np.minimum(np.minimum(np.arange(RES), RES - 1 - np.arange(RES))[:, None],
                 np.minimum(np.arange(RES), RES - 1 - np.arange(RES))[None, :])
CANON_MASK = CANON_MASK | (_dd < FRAME)


# ─────────────────────────── рост сосудов (гладкая кривизна) ───────────────────────────

def _reflect(x, y, ang, hw):
    lo = FRAME + hw; hi = RES - 1 - FRAME - hw
    if lo > hi:
        return min(max(x, FRAME), RES - 1 - FRAME), min(max(y, FRAME), RES - 1 - FRAME), ang
    if x < lo: x = lo + (lo - x); ang = math.pi - ang
    elif x > hi: x = hi - (x - hi); ang = math.pi - ang
    if y < lo: y = lo + (lo - y); ang = -ang
    elif y > hi: y = hi - (y - hi); ang = -ang
    return x, y, ang


def vessel(rng, start, ang, length, w0, w1, kind, bulge=0.0,
           dive_span=None, tip_fade=True, step=0.5):
    """Гладкий сосуд: курс = базовый угол + сумма двух синусов (плавный меандр)."""
    n = max(4, int(length / step))
    f1 = rng.uniform(0.6, 1.4); f2 = rng.uniform(1.8, 3.2)
    p1 = rng.uniform(0, 2 * math.pi); p2 = rng.uniform(0, 2 * math.pi)
    a1 = rng.uniform(0.22, 0.5); a2 = rng.uniform(0.08, 0.2)
    x, y = start
    pts = []
    for i in range(n):
        t = i / (n - 1)
        curv = a1 * math.sin(2 * math.pi * f1 * t + p1) + a2 * math.sin(2 * math.pi * f2 * t + p2)
        h = ang + curv
        w = max(0.4, w0 + (w1 - w0) * t + bulge * math.sin(math.pi * t))
        kd = kind; fd = 1.0
        if dive_span and dive_span[0] <= t <= dive_span[1]:
            kd = DIVE
            mid = (dive_span[0] + dive_span[1]) / 2
            fd = min(1.0, 0.35 + 0.65 * abs(t - mid) / max((dive_span[1] - dive_span[0]) / 2, 1e-3))
        if tip_fade and t > 0.78:
            fd = min(fd, max(0.0, 1 - (t - 0.78) / 0.22))
        pts.append((x, y, w, math.cos(h), math.sin(h), kd, fd))
        x += math.cos(h) * step; y += math.sin(h) * step
        x, y, ang = _reflect(x, y, ang, w)
    return pts


def through_vein(rng, p0, a0, p1, a1, w_tip, w_max, dive_span=None):
    """Магистраль шлюз→шлюз: кривая Эрмита с касательными воротника + меандр."""
    dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    k = dist * rng.uniform(0.38, 0.5)
    m0 = (math.cos(a0) * k, math.sin(a0) * k)
    m1 = (-math.cos(a1) * k, -math.sin(a1) * k)   # приход снаружи → касательная наружу
    n = max(16, int(dist * 1.3 / 0.5))
    wob_f = rng.uniform(1.0, 2.2); wob_p = rng.uniform(0, 2 * math.pi)
    wob_a = rng.uniform(2.5, 5.5)
    raw = []
    for i in range(n):
        t = i / (n - 1)
        h00 = 2*t**3 - 3*t**2 + 1; h10 = t**3 - 2*t**2 + t
        h01 = -2*t**3 + 3*t**2; h11 = t**3 - t**2
        x = h00*p0[0] + h10*m0[0] + h01*p1[0] + h11*m1[0]
        y = h00*p0[1] + h10*m0[1] + h01*p1[1] + h11*m1[1]
        raw.append((x, y, t))
    pts = []
    for i, (x, y, t) in enumerate(raw):
        xa, ya = raw[max(0, i-1)][0], raw[max(0, i-1)][1]
        xb, yb = raw[min(n-1, i+1)][0], raw[min(n-1, i+1)][1]
        tx, ty = xb - xa, yb - ya
        L = math.hypot(tx, ty) or 1.0
        tx, ty = tx / L, ty / L
        # латеральный меандр (перпендикулярно касательной), ноль на концах
        off = wob_a * math.sin(math.pi * t) * math.sin(2 * math.pi * wob_f * t + wob_p)
        x += -ty * off; y += tx * off
        w = w_tip + (w_max - w_tip) * (math.sin(math.pi * t) ** 0.75)
        kd = TRUNK; fd = 1.0
        if dive_span and dive_span[0] <= t <= dive_span[1]:
            kd = DIVE
            mid = (dive_span[0] + dive_span[1]) / 2
            fd = min(1.0, 0.35 + 0.65 * abs(t - mid) / max((dive_span[1] - dive_span[0]) / 2, 1e-3))
        pts.append((x, y, w, tx, ty, kd, fd))
    return pts


def _pairs(rng, tips, count):
    """Пары кончиков на РАЗНЫХ гранях для сквозных магистралей."""
    idx = list(range(len(tips)))
    rng.shuffle(idx)
    pairs = []
    used = set()
    for i in idx:
        if len(pairs) >= count: break
        if i in used: continue
        gi = i // 3  # gate index within edge? tips ordered gate-major; edge = (i%4)
        ei = i % 4
        best = None
        for j in idx:
            if j == i or j in used: continue
            ej = j % 4
            if ej == ei: continue
            d = math.hypot(tips[i][0][0]-tips[j][0][0], tips[i][0][1]-tips[j][0][1])
            if best is None or d > best[1]:
                best = (j, d)
        if best is None: continue
        j = best[0]
        used.add(i); used.add(j)
        pairs.append((i, j))
    return pairs, used


def build_texture(tier, var):
    cfg = TIERS[tier]
    rng = np.random.default_rng(SEED + tier * 1009 + var * 7919)
    tips = collar_tips()
    samples = []
    trunks = []
    pairs, used = _pairs(rng, tips, cfg["through"])
    dive_left = cfg["dive"]
    for (i, j) in pairs:
        p0, a0, w0 = tips[i]; p1, a1, w1 = tips[j]
        wm = rng.uniform(*cfg["trunk_w"])
        ds = None
        if dive_left > 0 and rng.random() < 0.6:
            c = rng.uniform(0.35, 0.62); ds = (c - 0.1, c + 0.1); dive_left -= 1
        p = through_vein(rng, p0, a0, p1, a1, STUB_W1, wm, dive_span=ds)
        samples += p; trunks.append(p)
    # ветви от магистралей (иерархия)
    for p in trunks:
        nb = int(rng.integers(cfg["branches"][0], cfg["branches"][1] + 1))
        for _ in range(nb):
            idx = int(rng.integers(len(p)//5, len(p)*4//5))
            bx, by, bw, btx, bty, _, _ = p[idx]
            ba = math.atan2(bty, btx) + rng.choice([-1, 1]) * math.radians(rng.uniform(30, 60))
            bl = rng.uniform(*cfg["br_len"])
            bw0 = max(bw * 0.55, 0.8)
            br = vessel(rng, (bx, by), ba, bl, bw0, 0.7, BRANCH, bulge=bw0*0.2)
            samples += br
            for _ in range(cfg["tertiary"]):
                if len(br) < 6: continue
                k = int(rng.integers(len(br)//3, len(br)*2//3))
                cx, cy, cw, ctx, cty, _, _ = br[k]
                ca = math.atan2(cty, ctx) + rng.choice([-1, 1]) * math.radians(rng.uniform(30, 60))
                samples += vessel(rng, (cx, cy), ca, rng.uniform(12, 26),
                                  max(cw*0.6, 0.5), 0.45, CAP)
    # деревья из неиспользованных кончиков воротника
    for i, (pos, ang, w) in enumerate(tips):
        if i in used: continue
        L = rng.uniform(*cfg["tip_len"]); tw = rng.uniform(*cfg["tip_w"])
        p = vessel(rng, pos, ang, L, w, tw, TRUNK if tier >= 3 else BRANCH,
                   bulge=tw*0.25, tip_fade=(tier <= 2))
        samples += p
        nb = int(rng.integers(cfg["branches"][0], cfg["branches"][1] + 1))
        for _ in range(nb):
            if len(p) < 6: continue
            idx = int(rng.integers(len(p)//4, len(p)-1))
            bx, by, bw, btx, bty, _, _ = p[idx]
            ba = math.atan2(bty, btx) + rng.choice([-1, 1]) * math.radians(rng.uniform(30, 60))
            samples += vessel(rng, (bx, by), ba, rng.uniform(*cfg["br_len"]),
                              max(bw*0.6, 0.6), 0.55, BRANCH)
    # варикозные мешки на магистралях
    if cfg["sacs"] and trunks:
        for _ in range(cfg["sacs"]):
            p = trunks[int(rng.integers(0, len(trunks)))]
            idx = int(rng.integers(len(p)//5, len(p)*4//5))
            x, y, w, tx, ty, _, _ = p[idx]
            nw = rng.uniform(*cfg["sac_w"])
            for o, m in ((-1.5, 0.8), (0.0, 1.0), (1.5, 0.8)):
                samples.append((x + tx*o, y + ty*o, nw*m, tx, ty, NODE, 1.0))
    # T4: связующие жгуты между ветвями (ковёр, не шум)
    if cfg["inter"] and trunks:
        for _ in range(cfg["inter"]):
            p = trunks[int(rng.integers(0, len(trunks)))]
            idx = int(rng.integers(0, len(p)))
            x, y, w, tx, ty, _, _ = p[idx]
            ang = math.atan2(ty, tx) + rng.choice([-1, 1]) * math.radians(rng.uniform(40, 90))
            samples += vessel(rng, (x, y), ang, rng.uniform(30, 58),
                              rng.uniform(2.0, 3.2), rng.uniform(1.3, 2.2), BRANCH,
                              bulge=0.6, tip_fade=False)
    # адаптивная доводка покрытия: связанные жгуты из существующих сосудов заполняют
    # пустоты до цели тира (без плавающего шума — всё растёт из сети)
    lo, hi = cfg["cov"]; target = (lo + hi) / 2
    canon_alpha = (_COL_BUF["dist"] < _COL_BUF["w"] * 1.02) & (_COL_BUF["w"] > 0)
    fw = {1: (0.6, 1.1), 2: (1.2, 2.0), 3: (1.8, 2.8), 4: (2.4, 3.6)}[tier]
    fl = {1: (12, 24), 2: (20, 38), 3: (28, 52), 4: (34, 62)}[tier]
    for _ in range(60):
        ia = rasterize(samples)
        inside = (ia["dist"] < ia["w"] * 1.02) & (ia["w"] > 0)
        full = np.where(CANON_MASK, canon_alpha, inside & (STIP < ia["fade"]))
        if float(full.mean()) >= target:
            break
        pos = np.array([(p[0], p[1]) for p in samples])
        empty = np.argwhere(~full)
        for _ in range(6):
            if len(empty) and rng.random() < 0.7:
                # прицельно в пустоту (углы/периферия): ближайший сосуд → растём туда
                ex, ey = empty[int(rng.integers(0, len(empty)))]
                d2 = (pos[:, 0]-ex)**2 + (pos[:, 1]-ey)**2
                k = int(np.argmin(d2))
                x, y = pos[k]
                ang = math.atan2(ey-y, ex-x) + rng.normal(0, 0.3)
                L = min(math.sqrt(d2[k]) + rng.uniform(8, 18), fl[1])
            else:
                base = samples[int(rng.integers(0, len(samples)))]
                x, y, w, tx, ty, _, _ = base
                ang = math.atan2(ty, tx) + rng.choice([-1, 1]) * math.radians(rng.uniform(35, 100))
                L = rng.uniform(*fl)
            samples += vessel(rng, (x, y), ang, L,
                              rng.uniform(*fw), rng.uniform(fw[0]*0.6, fw[1]*0.7),
                              BRANCH, bulge=0.5, tip_fade=(tier <= 3))
    # композит: interior + канонический воротник/рамка
    buf_int = rasterize(samples)
    img_i, e_i, gm_i, _ = shade(buf_int, canon=False)
    img_c, e_c, gm_c, _ = shade(_COL_BUF, canon=True)
    ai, ei, gi = np.asarray(img_i), np.asarray(e_i), np.asarray(gm_i)
    ac, ec, gc = np.asarray(img_c), np.asarray(e_c), np.asarray(gm_c)
    m4 = CANON_MASK[..., None]
    img = Image.fromarray(np.where(m4, ac, ai), "RGBA")
    e = Image.fromarray(np.where(m4, ec, ei), "RGBA")
    gm = Image.fromarray(np.where(m4, gc, gi), "RGBA")
    cov = float((np.asarray(img)[:, :, 3] > 0).mean())
    return img, e, gm, cov


def names(tier):
    return [f"vein_t{tier}_var{v}" for v in (1, 2, 3)]


# ─────────────────────────── гейты ───────────────────────────

def gates(textures, emissive):
    problems = []; covs = {}; ref = None
    for tier in (1, 2, 3, 4):
        tc = []
        for nm in names(tier):
            a = np.asarray(textures[nm])
            if set(a[:, :, 3].ravel()) - {0, 255}:
                problems.append(f"{nm}: альфа не бинарна")
            empty = a[:, :, 3] == 0
            if np.any(a[:, :, :3][empty] != 0):
                problems.append(f"{nm}: мусор RGB на прозрачных пикселях")
            op = a[:, :, 3] > 0
            tc.append(float(op.mean()))
            e = np.asarray(emissive[nm])
            ec = e[:, :, :3][e[:, :, 3] > 0]
            other = ec[~(((ec[:, 0] == 0) & (ec[:, 1] == 255) & (ec[:, 2] == 255)) | ((ec[:, 0] == 0) & (ec[:, 1] == 0) & (ec[:, 2] == 0)))]
            if len(other):
                problems.append(f"{nm}: эмиссив не циан/чёрный ({len(other)} px)")
            ed = (a[:, 0], a[:, -1], a[0], a[-1])
            if ref is None: ref = ed
            else:
                for k in range(4):
                    if not np.array_equal(ed[k], ref[k]):
                        problems.append(f"{nm}: кромка {k} != эталон (стыковка сломана)")
            if not np.array_equal(ed[0], ed[1]): problems.append(f"{nm}: col0!=col127")
            if not np.array_equal(ed[2], ed[3]): problems.append(f"{nm}: row0!=row127")
        covs[tier] = tc
    means = [np.mean(covs[t]) for t in (1, 2, 3, 4)]
    for i in range(3):
        if means[i] >= means[i + 1]:
            problems.append(f"градация не растёт T{i+1}>=T{i+2}")
    for t in (1, 2, 3, 4):
        lo, hi = TIERS[t]["cov"]
        if not (lo - 0.03 <= means[t - 1] <= hi + 0.03):
            problems.append(f"T{t} покрытие {means[t-1]:.2f} вне цели {lo}-{hi}")
    return problems, covs, means


# ─────────────────────────── дашборд ───────────────────────────

def _font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _host(kind, size=128):
    if kind == "flesh":
        return Image.open(TB / "living_flesh_block.png").convert("RGB").resize((size, size), Image.NEAREST)
    rng = np.random.default_rng(7 if kind == "dirt" else 19)
    base = np.array([134, 96, 67] if kind == "dirt" else [112, 110, 116])
    a = np.clip(base + rng.normal(0, 16, (size, size, 1)), 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGB")


def _tile_on(bg, nm, textures, glows, size):
    im = textures[nm].resize((size, size), Image.NEAREST)
    bg.paste(im, (0, 0), im)
    em = glows[nm].resize((size, size), Image.NEAREST)
    bg.paste(em, (0, 0), em)
    return bg


def build_dashboard(textures, emissive, glows, covs, means):
    S = 132; PAD = 12; HEAD = 46
    fT, fL, fS = _font(21), _font(14), _font(12)
    gridW = 3 * (S + PAD) + PAD
    gridH = 4 * (S + PAD + 16) + PAD
    title = "ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ · ред.3 · связные жгуты · изогнутые шлюзы · циан-осевые"
    W = int(max(gridW + 700, 1240, fT.getlength(title) + 32))
    H = HEAD + 1180
    cv = Image.new("RGB", (W, H), (20, 14, 16)); d = ImageDraw.Draw(cv)
    d.text((PAD, 10), title, fill=(255, 120, 105), font=fT)
    x0 = PAD
    for ti, tier in enumerate((1, 2, 3, 4)):
        y0 = HEAD + ti * (S + PAD + 16)
        d.text((x0, y0 - 2), f"T{tier}  {means[ti]*100:.0f}%", fill=(255, 150, 130), font=fL)
        for v in range(3):
            nm = names(tier)[v]
            bg = _tile_on(Image.new("RGB", (S, S), (40, 34, 36)), nm, textures, glows, S)
            cv.paste(bg, (x0 + v * (S + PAD), y0 + 16))
            d.text((x0 + v * (S + PAD), y0 + 16 + S + 1), f"var{v+1} {covs[tier][v]*100:.0f}%", fill=(200, 180, 175), font=fS)
    rx = gridW + 24
    # кросс-тир 2×2 + same-tier 2×2 (демонстрация шва)
    d.text((rx, HEAD - 2), "КРОСС-ТИР 2×2 (T1|T2 / T3|T4)", fill=(235, 220, 215), font=fL)
    d.text((rx + 320, HEAD - 2), "ОДИН ТИР 2×2 (T3 var1|var2 / var3|var1)", fill=(235, 220, 215), font=fL)
    tile = 150
    dock = Image.new("RGB", (tile*2, tile*2), (40, 34, 36))
    for (gx, gy), tier in [((0, 0), 1), ((1, 0), 2), ((0, 1), 3), ((1, 1), 4)]:
        sub = _tile_on(Image.new("RGB", (tile, tile), (40, 34, 36)), names(tier)[0], textures, glows, tile)
        dock.paste(sub, (gx*tile, gy*tile))
    cv.paste(dock, (rx, HEAD + 18))
    dock2 = Image.new("RGB", (tile*2, tile*2), (40, 34, 36))
    for (gx, gy), nm in [((0, 0), "vein_t3_var1"), ((1, 0), "vein_t3_var2"),
                         ((0, 1), "vein_t3_var3"), ((1, 1), "vein_t3_var1")]:
        sub = _tile_on(Image.new("RGB", (tile, tile), (40, 34, 36)), nm, textures, glows, tile)
        dock2.paste(sub, (gx*tile, gy*tile))
    cv.paste(dock2, (rx + 320, HEAD + 18))
    # тайлинг 3×3: T4 и микс T3 — проверка «палок» на швах
    ty = HEAD + 18 + tile*2 + 26
    d.text((rx, ty - 18), "ТАЙЛИНГ 3×3 · T4 var1 (ковёр)", fill=(235, 220, 215), font=fL)
    d.text((rx + 320, ty - 18), "ТАЙЛИНГ 3×3 · T3 микс вариаций", fill=(235, 220, 215), font=fL)
    ts = 96
    t4 = Image.new("RGB", (ts*3, ts*3), (40, 34, 36))
    t3 = Image.new("RGB", (ts*3, ts*3), (40, 34, 36))
    for gy in range(3):
        for gx in range(3):
            sub = _tile_on(Image.new("RGB", (ts, ts), (40, 34, 36)), "vein_t4_var1", textures, glows, ts)
            t4.paste(sub, (gx*ts, gy*ts))
            nm = names(3)[(gx + gy) % 3]
            sub = _tile_on(Image.new("RGB", (ts, ts), (40, 34, 36)), nm, textures, glows, ts)
            t3.paste(sub, (gx*ts, gy*ts))
    cv.paste(t4, (rx, ty)); cv.paste(t3, (rx + 320, ty))
    # 3 фона
    fy = ty + ts*3 + 26
    d.text((rx, fy - 18), "НА 3 ФОНАХ (T3): камень · земля · плоть", fill=(235, 220, 215), font=fL)
    for i, hk in enumerate(("stone", "dirt", "flesh")):
        bg = _host(hk, 150)
        bg = _tile_on(bg, "vein_t3_var1", textures, glows, 150)
        cv.paste(bg, (rx + i * 158, fy))
        d.text((rx + i * 158, fy + 152), hk, fill=(200, 180, 175), font=fS)
    # зум
    zy = fy + 196
    d.text((rx, zy - 18), "ЗУМ 400% · цилиндр: AO-тень → тело → валик → блик", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t4_var1"].crop((40, 40, 72, 72)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (40, 34, 36)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    crop_e = emissive["vein_t4_var1"].crop((40, 40, 72, 72)).resize((128, 128), Image.NEAREST)
    bg2 = Image.new("RGB", (128, 128), (0, 0, 0)); bg2.paste(crop_e, (0, 0), crop_e)
    cv.paste(bg2, (rx + 140, zy))
    d.text((rx + 140, zy + 130), "эмиссив (циан-осевая)", fill=(200, 180, 175), font=fS)
    d.text((PAD, H - 24), "Стыковка: изогнутые канонические шлюзы {36,64,92} → кромки байт-идентичны, шов=0, без «палок». Альфа бинарна.",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"
    cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins HD (12 вен + 12 эмиссивов, 128² cutout, ред.3)",
           "# 4 тира × 3 вариации; связные жгуты; изогнутые шлюзы; циан-осевые #00FFFF.",
           "# render_type: minecraft:cutout. Стыковка: кромки байт-идентичны, шов=0.", ""]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for tier in (1, 2, 3, 4):
            for nm in names(tier):
                for im, suf in ((textures[nm], ""), (emissive[nm], "_e")):
                    data = io.BytesIO(); im.save(data, "PNG"); b = data.getvalue()
                    zi = zipfile.ZipInfo(prefix + nm + suf + ".png", date_time=(1980, 1, 1, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(zi, b)
                    man.append(f"{prefix}{nm}{suf}.png  sha256={hashlib.sha256(b).hexdigest()}")
        zi = zipfile.ZipInfo("MANIFEST.txt", date_time=(1980, 1, 1, 0, 0, 0)); zi.external_attr = 0o644 << 16
        z.writestr(zi, "\n".join(man) + "\n")
    return dest, dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest()


def build(verbose=True):
    TB.mkdir(parents=True, exist_ok=True)
    textures = {}; emissive = {}; glows = {}
    for tier in (1, 2, 3, 4):
        for v, nm in enumerate(names(tier), start=1):
            img, e, gm, cov = build_texture(tier, v)
            img.save(TB / f"{nm}.png"); e.save(TB / f"{nm}_e.png"); gm.save(TB / f"{nm}_glowmask.png")
            textures[nm] = img; emissive[nm] = e; glows[nm] = gm
    problems, covs, means = gates(textures, emissive)
    if verbose:
        for tier in (1, 2, 3, 4):
            cs = ", ".join(f"{c*100:.1f}%" for c in covs[tier])
            print(f"T{tier}: [{cs}] среднее {means[tier-1]*100:.1f}% (цель {TIERS[tier]['cov'][0]*100:.0f}-{TIERS[tier]['cov'][1]*100:.0f}%)")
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
