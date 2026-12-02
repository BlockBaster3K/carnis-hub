#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — УНИВЕРСАЛЬНАЯ ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ТЗ Директора, ред.2).

12 текстур 128×128, Alpha Cutout: 4 тира заражения × 3 универсальные вариации.
Имена: vein_t{1..4}_var{1..3}.png + эмиссив vein_t{1..4}_var{1..3}_e.png.

ТИРЫ (плотность покрытия):
  T1 капиллярное проникновение ~10–15% (нити 1–3 px);
  T2 развивающаяся сеть       ~25–35% (протоки 3–5 px, первые узлы);
  T3 магистральные жгуты      ~50–60% (стволы 6–10 px, аневризмы до 14 px);
  T4 гипертрофированный миокард ~75–85% (ковёр жгутов + венозные мешки).

ОБЪЁМНЫЙ ХОРРОР-ШЕЙДИНГ (цилиндр, 5 ступеней поперёк сосуда):
  1 контактная тень AO по кромкам; 2 тёмный скат; 3 освещённое тело;
  4 хребтовый валик (смещён к свету); 5 точечные влажные блики.
Цвета — АНАЛОГ палитры живой плоти (R_MUSCLE_BLOOD), НЕ точные hex из промпта:
кровавый crimson, G≈0.14·R, B≈0.27·R (розово-лососевый промпта приглушён к мясу).

БЕСШОВНАЯ УНИВЕРСАЛЬНАЯ СТЫКОВКА (edge anchoring):
  на всех 4 гранях общие краевые шлюзы в зонах {36, 64, 92} px (трети + центр).
  Канонический воротник (одинаков у всех 12) → кромки байт-идентичны → любая
  вариация любого тира стыкуется с любой (свой/соседний тир) без швов и пеньков.
  Капилляры у кромок истончаются до 1 px и растворяются бинарным stipple-fade
  (alpha cutout {0,255} — стандарт alpha_audit; мягкий переход пространственный).

ЭМИССИВ _e.png (циан #00FFFF): светятся НЕ вся вена, а синапсы 1–2 px по центру
магистралей + ядра узлов; боковые тени/кромка — чёрный (0,0,0); вне вены — прозрачно.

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

# свет сверху-слева-спереди (для цилиндрического diffuse)
LX, LY, LZ = -0.45, -0.55, 0.70

# 5-ступенчатый рамп тела вены — АНАЛОГ живой плоти (кровавый crimson).
# diffuse 0→1: тёмный скат → тело → хребтовый валик.
BODY_RAMP = [(46, 6, 12), (68, 9, 17), (96, 14, 25), (124, 20, 34),
             (156, 32, 47), (190, 58, 70)]
AO_COL = np.array([16, 2, 5], float)        # контактная тень (аналог #140204)
AO_COL2 = np.array([26, 3, 8], float)       # (аналог #220408)
GLOSS_COL = np.array([240, 196, 194], float)  # влажный блик (аналог #F2B4BC)
CYAN = (0, 255, 255)

# краевые шлюзы (общие для всех 12): трети + центр грани
GATES = (36, 64, 92)
COLLAR = 5                 # глубина канонического воротника (узкое кольцо → выше потолок покрытия)
CW = 2.6                   # полуширина шлюза (~5 px универсальный коннектор)
MARGIN = 6                 # интерьер не ближе этого к кромке

# коды типов сэмплов
TRUNK, BRANCH, CAP, NODE, DIVE = 0, 1, 2, 3, 4

TIERS = {
    1: dict(cov=(0.10, 0.15), trunk_w=(0.7, 1.3), trunk_len=(18, 30),
            branches=(1, 2), br_w=(0.5, 0.9), br_len=(9, 18),
            cap=26, cap_len=(10, 22), nodes=0, node_w=(0, 0), dive=0, through=0),
    2: dict(cov=(0.25, 0.35), trunk_w=(1.6, 2.4), trunk_len=(42, 62),
            branches=(2, 3), br_w=(1.0, 1.7), br_len=(18, 32),
            cap=70, cap_len=(12, 28), nodes=2, node_w=(2.6, 3.6), dive=0, through=1),
    3: dict(cov=(0.50, 0.60), trunk_w=(3.2, 4.8), trunk_len=(70, 100),
            branches=(3, 5), br_w=(1.6, 2.6), br_len=(28, 48),
            cap=158, cap_len=(16, 36), nodes=3, node_w=(5.2, 6.8), dive=1, through=3),
    4: dict(cov=(0.75, 0.85), trunk_w=(4.5, 5.0), trunk_len=(100, 140),
            branches=(5, 7), br_w=(2.2, 3.2), br_len=(36, 60),
            cap=770, cap_len=(20, 46), nodes=6, node_w=(6.8, 8.2), dive=2, through=5),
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


# ─────────────────────────── глобальные шумовые поля (общие для всех 12) ───────────────────────────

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
RING = (np.minimum(np.minimum(np.arange(RES), RES - 1 - np.arange(RES))[:, None],
                   np.minimum(np.arange(RES), RES - 1 - np.arange(RES))[None, :]) < COLLAR)


# ─────────────────────────── растеризация: ближайший сэмпл → буферы ───────────────────────────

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
    """Цилиндрический 5-ступенчатый шейдинг → RGBA cutout + эмиссив (циан-синапсы).
    canon=True — канонический воротник: без позиционного шума/бликов/stipple,
    чтобы кромки были байт-идентичны у всех 12 и при self-wrap (col0==col127)."""
    dist, s, w, nx, ny, kind, fade = (buf[k] for k in ("dist", "s", "w", "nx", "ny", "kind", "fade"))
    inside = (dist < w * 1.02) & (w > 0)
    if canon:
        alpha = inside
    else:
        yy, xx = np.mgrid[0:RES, 0:RES]
        edge_d = np.minimum(np.minimum(xx, RES - 1 - xx), np.minimum(yy, RES - 1 - yy))
        edge_fade = np.clip((edge_d - COLLAR) / 7.0, 0, 1)
        fade_eff = fade * (0.25 + 0.75 * edge_fade)   # капилляры растворяются у кромки
        alpha = inside & (STIP < fade_eff)   # бинарный stipple-fade
    rnd = np.sqrt(np.clip(1 - s * s, 0, 1))
    ndotl = nx * LX + ny * LY
    diffuse = np.clip(s * ndotl + rnd * LZ, 0, 1)
    if not canon:
        diffuse = np.clip(diffuse * (0.9 + 0.18 * GRAIN), 0, 1)
    rgb = ramp_arr(BODY_RAMP, diffuse)
    # контактная тень AO по кромкам сосуда
    ao = np.clip((np.abs(s) - 0.72) / 0.28, 0, 1)
    ao_col = AO_COL[None, None, :] * (1 - ao[..., None] * 0.5) + AO_COL2[None, None, :] * (ao[..., None] * 0.5)
    rgb = rgb * (1 - ao[..., None]) + ao_col * ao[..., None]
    # ныряние в породу: темнее + растворяется
    dive = (kind == DIVE)
    rgb[dive] = rgb[dive] * 0.42
    # влажные блики вдоль гребня (не в каноническом воротнике)
    gloss = (diffuse > 0.88) & (GLOSS_N > 0.78) & (np.abs(s) < 0.55) & (~dive) & (not canon)
    rgb[gloss] = GLOSS_COL
    img = np.zeros((RES, RES, 4), np.uint8)
    rgb = np.clip(rgb, 0, 255)
    rgb[~alpha] = 0                       # чистая альфа: мусор RGB на прозрачных = 0
    img[:, :, :3] = rgb.astype(np.uint8)
    img[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    # эмиссив: синапсы по центру магистралей + ядра узлов
    syn = (np.abs(s) < 0.17) & (w >= 2.2) & ((kind == TRUNK) | (kind == BRANCH)) & (~dive)
    core = (kind == NODE) & (dist < w * 0.34)
    emit = (syn | core) & alpha
    e = np.zeros((RES, RES, 4), np.uint8)
    e[:, :, 0] = np.where(emit, CYAN[0], 0)
    e[:, :, 1] = np.where(emit, CYAN[1], 0)
    e[:, :, 2] = np.where(emit, CYAN[2], 0)
    e[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)   # чёрный внутри вены, прозрачно вне
    gm = np.zeros((RES, RES, 4), np.uint8)
    gm[emit] = (*CYAN, 255)
    return Image.fromarray(img, "RGBA"), Image.fromarray(e, "RGBA"), Image.fromarray(gm, "RGBA"), float(alpha.mean())


# ─────────────────────────── рост путей (иерархия + меандр + отражение) ───────────────────────────

def _reflect(x, y, ang):
    lo, hi = MARGIN, RES - 1 - MARGIN
    if x < lo: x = lo + (lo - x); ang = math.pi - ang
    elif x > hi: x = hi - (x - hi); ang = math.pi - ang
    if y < lo: y = lo + (lo - y); ang = -ang
    elif y > hi: y = hi - (y - hi); ang = -ang
    return x, y, ang


def grow(rng, start, ang, length, w0, w1, kind, step=0.6, dive_span=None, tip_fade=True):
    pts = []; x, y = start
    n = max(2, int(length / step))
    for i in range(n):
        t = i / (n - 1)
        w = max(0.4, w0 + (w1 - w0) * t)
        kd = kind
        fd = 1.0
        if dive_span and dive_span[0] <= t <= dive_span[1]:
            kd = DIVE
            mid = (dive_span[0] + dive_span[1]) / 2
            fd = 0.35 + 0.65 * abs(t - mid) / max((dive_span[1] - dive_span[0]) / 2, 1e-3)
            fd = min(1.0, fd)
        if tip_fade and t > 0.78:
            fd = min(fd, max(0.0, 1 - (t - 0.78) / 0.22))   # бинарный stipple-кончик
        pts.append((x, y, w, math.cos(ang), math.sin(ang), kd, fd))
        ang += rng.normal(0, 0.20)
        nxp = x + math.cos(ang) * step; nyp = y + math.sin(ang) * step
        nxp, nyp, ang = _reflect(nxp, nyp, ang)
        x, y = nxp, nyp
    return pts


def grow_toward(rng, start, target, length, w0, w1, kind, step=0.6):
    pts = []; x, y = start; ang = math.atan2(target[1] - y, target[0] - x)
    n = max(2, int(length / step))
    for i in range(n):
        t = i / (n - 1)
        w = max(0.6, w0 + (w1 - w0) * t + 0.6 * math.sin(t * math.pi))
        pts.append((x, y, w, math.cos(ang), math.sin(ang), kind, 1.0))
        want = math.atan2(target[1] - y, target[0] - x)
        da = (want - ang + math.pi) % (2 * math.pi) - math.pi
        ang += 0.22 * da + rng.normal(0, 0.15)
        nxp = x + math.cos(ang) * step; nyp = y + math.sin(ang) * step
        nxp, nyp, ang = _reflect(nxp, nyp, ang)
        x, y = nxp, nyp
        if math.hypot(target[0] - x, target[1] - y) < 4:
            break
    return pts


def gate_endpoints():
    eps = []
    for a in GATES:
        eps.append(((COLLAR, a), 0.0))
        eps.append(((RES - 1 - COLLAR, a), math.pi))
        eps.append(((a, COLLAR), math.pi / 2))
        eps.append(((a, RES - 1 - COLLAR), -math.pi / 2))
    return eps


def collar_samples():
    cs = []
    for a in GATES:
        for d in range(COLLAR):
            cs.append((d, a, CW, 1, 0, TRUNK, 1.0))
            cs.append((RES - 1 - d, a, CW, -1, 0, TRUNK, 1.0))
            cs.append((a, d, CW, 0, 1, TRUNK, 1.0))
            cs.append((a, RES - 1 - d, CW, 0, -1, TRUNK, 1.0))
    return cs


def build_texture(tier, var):
    cfg = TIERS[tier]
    rng = np.random.default_rng(SEED + tier * 1009 + var * 7919)
    eps = gate_endpoints()
    samples = []
    trunks = []
    for (sx, sy), ang in eps:
        L = rng.uniform(*cfg["trunk_len"]); w1 = rng.uniform(*cfg["trunk_w"])
        dive_span = None
        if cfg["dive"] and rng.random() < 0.5:
            c = rng.uniform(0.35, 0.6); dive_span = (c - 0.12, c + 0.12)
        p = grow(rng, (sx, sy), ang + rng.normal(0, 0.25), L, CW, w1, TRUNK, dive_span=dive_span, tip_fade=(tier <= 2))
        samples += p; trunks.append(p)
        nb = int(rng.integers(cfg["branches"][0], cfg["branches"][1] + 1))
        for _ in range(nb):
            if len(p) < 6: continue
            idx = int(rng.integers(len(p) // 4, len(p) - 1))
            bx, by, bw, btx, bty, _, _ = p[idx]
            ba = math.atan2(bty, btx) + rng.choice([-1, 1]) * math.radians(rng.uniform(30, 60))
            bl = rng.uniform(*cfg["br_len"]); bw1 = rng.uniform(*cfg["br_w"])
            samples += grow(rng, (bx, by), ba, bl, max(bw * 0.7, 0.6), bw1, BRANCH, tip_fade=(tier <= 2))
    # сквозные магистрали (шлюз→шлюз)
    if cfg["through"]:
        pairs = rng.choice(len(eps), size=(cfg["through"], 2), replace=False)
        for i, j in pairs:
            if i == j: continue
            (sx, sy), _ = eps[i]; (tx, ty), _ = eps[j]
            dist = math.hypot(tx - sx, ty - sy)
            samples += grow_toward(rng, (sx, sy), (tx, ty), dist * 1.25, CW, rng.uniform(*cfg["trunk_w"]), TRUNK)
    # варикозные узлы-аневризмы на развилках/стволах
    for _ in range(cfg["nodes"] * len(eps) // 3):
        p = trunks[int(rng.integers(0, len(trunks)))]
        if len(p) < 4: continue
        x, y, w, tx, ty, _, _ = p[int(rng.integers(1, len(p) - 1))]
        nw = rng.uniform(*cfg["node_w"])
        samples.append((x, y, nw, tx, ty, NODE, 1.0))
    # капиллярная паутина
    for _ in range(cfg["cap"]):
        sx = rng.uniform(MARGIN + 2, RES - MARGIN - 2); sy = rng.uniform(MARGIN + 2, RES - MARGIN - 2)
        ang = rng.uniform(0, 2 * math.pi); L = rng.uniform(*cfg["cap_len"])
        cw_mul = 1 + 0.24 * (tier - 1)
        samples += grow(rng, (sx, sy), ang, L, rng.uniform(0.5, 1.1) * cw_mul, rng.uniform(0.4, 0.8) * cw_mul, CAP, tip_fade=(tier <= 2))
    # T4: равномерная fill-сетка коротких жгутов — ковёр ~80%, блок едва виден
    if tier == 4:
        for gy in range(MARGIN + 3, RES - MARGIN - 3, 6):
            for gx in range(MARGIN + 3, RES - MARGIN - 3, 6):
                jx = gx + rng.uniform(-2, 2); jy = gy + rng.uniform(-2, 2)
                ang = rng.uniform(0, 2 * math.pi)
                samples += grow(rng, (jx, jy), ang, rng.uniform(7, 13), rng.uniform(1.2, 2.0), rng.uniform(0.9, 1.5), CAP, tip_fade=False)
    # интерьер (с зерном/бликами/stipple) + канонический воротник (без шума).
    # Кольцо кромки = только канонический воротник → байт-идентичные кромки.
    buf_int = rasterize(samples)
    buf_col = rasterize(collar_samples())
    img_i, e_i, gm_i, _ = shade(buf_int, canon=False)
    img_c, e_c, gm_c, _ = shade(buf_col, canon=True)
    ai, ei, gi = np.asarray(img_i), np.asarray(e_i), np.asarray(gm_i)
    ac, ec, gc = np.asarray(img_c), np.asarray(e_c), np.asarray(gm_c)
    ring4 = RING[..., None]
    img = Image.fromarray(np.where(ring4, ac, ai), "RGBA")
    e = Image.fromarray(np.where(ring4, ec, ei), "RGBA")
    gm = Image.fromarray(np.where(ring4, gc, gi), "RGBA")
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
            # мусор на пустых пикселях: RGB должен быть 0 при alpha=0
            empty = a[:, :, 3] == 0
            if np.any(a[:, :, :3][empty] != 0):
                problems.append(f"{nm}: мусор RGB на прозрачных пикселях")
            op = a[:, :, 3] > 0
            tc.append(float(op.mean()))
            e = np.asarray(emissive[nm])
            ec = e[:, :, :3][e[:, :, 3] > 0]
            bad = ec[(ec[:, 0] != 0) | (ec[:, 1] != 255) | (ec[:, 2] != 255)]
            badblack = ec[(ec[:, 0] == 0) & (ec[:, 1] == 0) & (ec[:, 2] == 0)]
            # эмиссив: только циан или чёрный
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


# ─────────────────────────── превью-дашборд ───────────────────────────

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


def build_dashboard(textures, emissive, glows, covs, means):
    S = 132; PAD = 12; HEAD = 46
    fT, fL, fS = _font(21), _font(14), _font(12)
    # секция 1: матрица 4×3 на тёмном фоне
    gridW = 3 * (S + PAD) + PAD
    gridH = 4 * (S + PAD + 16) + PAD
    # секция 2: 2×2 кросс-тир стык + 3 фона + зум
    title = "ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ · 4 тира × 3 вариации · 128² cutout · объёмный шейдинг · циан-синапсы"
    W = int(max(gridW + 560, 1180, fT.getlength(title) + 32))
    H = HEAD + gridH + 400
    cv = Image.new("RGB", (W, H), (20, 14, 16)); d = ImageDraw.Draw(cv)
    d.text((PAD, 10), title, fill=(255, 120, 105), font=fT)
    x0 = PAD
    for ti, tier in enumerate((1, 2, 3, 4)):
        y0 = HEAD + ti * (S + PAD + 16)
        d.text((x0, y0 - 2), f"T{tier}  {means[ti]*100:.0f}%", fill=(255, 150, 130), font=fL)
        for v in range(3):
            nm = names(tier)[v]
            bg = Image.new("RGB", (S, S), (40, 34, 36))
            im = textures[nm].resize((S, S), Image.NEAREST)
            bg.paste(im, (0, 0), im)
            # эмиссив поверх (циан)
            em = glows[nm].resize((S, S), Image.NEAREST)
            bg.paste(em, (0, 0), em)
            cv.paste(bg, (x0 + v * (S + PAD), y0 + 16))
            d.text((x0 + v * (S + PAD), y0 + 16 + S + 1), f"var{v+1} {covs[tier][v]*100:.0f}%", fill=(200, 180, 175), font=fS)
    # правая колонка: 2×2 кросс-тир стык (T1|T2 / T3|T4)
    rx = gridW + 24
    d.text((rx, HEAD - 2), "КРОСС-ТИР СТЫК 2×2 (T1|T2 / T3|T4) — шов=0", fill=(235, 220, 215), font=fL)
    tile = 150
    dock = Image.new("RGB", (tile * 2, tile * 2), (40, 34, 36))
    for (gx, gy), tier in [((0, 0), 1), ((1, 0), 2), ((0, 1), 3), ((1, 1), 4)]:
        im = textures[names(tier)[0]].resize((tile, tile), Image.NEAREST)
        dock.paste(im, (gx * tile, gy * tile), im)
        em = glows[names(tier)[0]].resize((tile, tile), Image.NEAREST)
        dock.paste(em, (gx * tile, gy * tile), em)
    cv.paste(dock, (rx, HEAD + 18))
    dd = ImageDraw.Draw(cv)
    dd.line([rx + tile, HEAD + 18, rx + tile, HEAD + 18 + tile * 2], fill=(255, 220, 120), width=1)
    dd.line([rx, HEAD + 18 + tile, rx + tile * 2, HEAD + 18 + tile], fill=(255, 220, 120), width=1)
    # 3 фона: камень / земля / плоть (T3 var1)
    fy = HEAD + 18 + tile * 2 + 24
    d.text((rx, fy - 18), "НА 3 ФОНАХ (T3): камень · земля · плоть", fill=(235, 220, 215), font=fL)
    for i, hk in enumerate(("stone", "dirt", "flesh")):
        bg = _host(hk, 150)
        im = textures["vein_t3_var1"].resize((150, 150), Image.NEAREST)
        bg.paste(im, (0, 0), im)
        em = glows["vein_t3_var1"].resize((150, 150), Image.NEAREST)
        bg.paste(em, (0, 0), em)
        cv.paste(bg, (rx + i * 158, fy))
        d.text((rx + i * 158, fy + 152), hk, fill=(200, 180, 175), font=fS)
    # зум 400% цилиндрического шейдинга (фрагмент T4 var1)
    zy = fy + 196
    d.text((rx, zy - 18), "ЗУМ 400% · цилиндр: AO-тень → тело → хребтовый блик → влажный глянец", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t4_var1"].crop((40, 40, 72, 72)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (40, 34, 36)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    crop_e = emissive["vein_t4_var1"].crop((40, 40, 72, 72)).resize((128, 128), Image.NEAREST)
    bg2 = Image.new("RGB", (128, 128), (0, 0, 0)); bg2.paste(crop_e, (0, 0), crop_e)
    cv.paste(bg2, (rx + 140, zy))
    d.text((rx + 140, zy + 130), "эмиссив (циан-синапс)", fill=(200, 180, 175), font=fS)
    d.text((PAD, H - 24), "Стыковка: общие краевые шлюзы {36,64,92} на 4 гранях → любая вариация любого тира коннектится без швов. Альфа бинарна (alpha_audit).",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"
    cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins HD (12 вен + 12 эмиссивов, 128² cutout)",
           "# 4 тира × 3 вариации; объёмный цилиндрический шейдинг; циан-синапсы #00FFFF.",
           "# render_type: minecraft:cutout. Стыковка: общие краевые шлюзы, шов=0.", ""]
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