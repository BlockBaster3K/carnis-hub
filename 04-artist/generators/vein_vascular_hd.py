#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ред.4, КРИТИЧЕСКИЙ РЕДИЗАЙН).

ЛИКВИДАЦИЯ «ОБОЙНОГО СИНДРОМА» (Директор): ред.3 давала повторяющиеся замкнутые
овалы/ромбы/решётку при тайлинге. ред.4 строит ОРГАНИЧЕСКУЮ ДРЕВОВИДНУЮ сеть
(фрактальное ветвление, как корни/молнии), НЕ геометрический орнамент.

3 ПРАВИЛА:
 1. ЗАПРЕТ замкнутых колец/петель: interior — ациклическое ДЕРЕВО (ствол входит →
    делится на 2-3 ветви → ветви истончаются к краям / уходят в аневризмы).
 2. МАССИВНЫЕ АРТЕРИИ: 1 (макс 2) мощных вздутых ствола 8-14 px, бугристая комковатая
    форма, крупные узлы-аневризмы до 16-20 px; капилляры 1-2 px — редкое обрамление.
 3. СОЧНЫЙ КОНТРАСТ + МОКРЫЕ БЛИКИ: глубокая контактная тень #120103 (2-3 px),
    тело #8A1424, прерывистый лососевый блик #E88D9B + точечный почти-белый #FFF0F2
    вдоль хребта → вена мокрая, натянутая, блестящая.

СТЫКОВКА БЕЗ ОБОЕВ: асимметричные точки входа/выхода — ОДИН коннектор на грань:
  лево/право @ Y=40, верх/низ @ X=85 (не центр, не трети). Магистраль входит слева
  и уходит вверх по диагонали/дуге; НЕТ центральной крестовины под 90°. Канонический
  воротник байт-идентичен у всех 12 → кромки совпадают → универсальная стыковка,
  но interior-дерево не образует решётку/петель при тайлинге.

ТИРЫ: T1 одиночный ствол 4-6 px + 2-3 капилляра (80% камень); T2 магистраль 8-10 px
  + варикозный узел + рукава 4-5 px; T3 ствол 12-14 px + кавернозный мешок 18 px;
  T4 сросшиеся мышечные пласты + толстые вены с рваными кавернами-окнами.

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

# сочный контраст (ред.4): тело #8A1424, тень #120103, блики #E88D9B / #FFF0F2
BODY_RAMP = [(58, 8, 16), (98, 15, 26), (138, 20, 36), (172, 31, 47), (204, 47, 62)]
AO_COL = np.array([18, 1, 3], float)          # #120103 глубокая контактная тень
AO_COL2 = np.array([30, 2, 6], float)
SPEC_SALMON = np.array([232, 141, 155], float)  # #E88D9B влажный блик
SPEC_WHITE = np.array([255, 240, 242], float)   # #FFF0F2 точечный почти-белый
CYAN = (0, 255, 255)

# асимметричные коннекторы: ОДИН на грань (не центр/трети)
H_Y = 40                 # лево/право
V_X = 85                 # верх/низ
FRAME = 2
STUB_LEN = 14.0
STUB_W0 = 3.0
STUB_W1 = 2.2
STUB_BEND = 3.0

TRUNK, BRANCH, CAP, NODE, DIVE, PLATE = 0, 1, 2, 3, 4, 5

TIERS = {
    1: dict(cov=(0.06, 0.16), main_w=(2.0, 3.0), sec_w=(0.6, 1.0), ter_w=(0.6, 1.0),
            node_w=(0, 0), nodes=0, caps=3, cap_w=(0.5, 0.9), fractal=1, plates=0),
    2: dict(cov=(0.10, 0.22), main_w=(4.5, 5.5), sec_w=(2.5, 3.2), ter_w=(2.5, 3.2),
            node_w=(5.5, 6.5), nodes=1, caps=3, cap_w=(0.6, 1.0), fractal=2, plates=0),
    3: dict(cov=(0.16, 0.32), main_w=(6.5, 7.5), sec_w=(3.0, 4.0), ter_w=(3.0, 4.0),
            node_w=(9.0, 9.5), nodes=2, caps=4, cap_w=(0.7, 1.1), fractal=3, plates=0),
    4: dict(cov=(0.68, 0.86), main_w=(9.0, 11.0), sec_w=(7.0, 9.0), ter_w=(7.0, 9.0),
            node_w=(8.0, 10.0), nodes=3, caps=0, cap_w=(0, 0), fractal=2, plates=16),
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
    alpha = inside if canon else (inside & (STIP < fade))
    rnd = np.sqrt(np.clip(1 - s * s, 0, 1))
    ndotl = nx * LX + ny * LY
    diffuse = np.clip(s * ndotl + rnd * LZ, 0, 1)
    if not canon:
        diffuse = np.clip(diffuse * (0.92 + 0.16 * GRAIN), 0, 1)
    rgb = ramp_arr(BODY_RAMP, diffuse)
    # глубокая контактная тень 2-3 px по silhouette (|s| высок)
    ao = np.clip((np.abs(s) - 0.66) / 0.34, 0, 1)
    ao_col = AO_COL[None, None, :] * (1 - ao[..., None]*0.5) + AO_COL2[None, None, :] * (ao[..., None]*0.5)
    rgb = rgb * (1 - ao[..., None]) + ao_col * ao[..., None]
    dive = (kind == DIVE)
    rgb[dive] = rgb[dive] * 0.42
    # МОКРЫЙ блик: прерывистая лососевая линия по хребту + точечный почти-белый
    if canon:
        spec = (np.abs(s) < 0.22) & (~dive)
        rgb[spec] = SPEC_SALMON
    else:
        spec = (np.abs(s) < 0.26) & (GLOSS_N > 0.45) & (~dive)
        rgb[spec] = SPEC_SALMON
        white = (np.abs(s) < 0.2) & (GLOSS_N > 0.80) & (STIP > 0.5) & (~dive)
        rgb[white] = SPEC_WHITE
    img = np.zeros((RES, RES, 4), np.uint8)
    rgb = np.clip(rgb, 0, 255)
    rgb[~alpha] = 0
    img[:, :, :3] = rgb.astype(np.uint8)
    img[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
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


# ─────────────────────────── канонический воротник (1 асимметричный коннектор/грань) ───────────────────────────

def _stub_local():
    pts = []
    n = int(STUB_LEN / 0.5) + 1
    for i in range(n):
        t = i / (n - 1)
        x = t * STUB_LEN
        y = STUB_BEND * t * t
        w = STUB_W0 + (STUB_W1 - STUB_W0) * t
        L = math.hypot(STUB_LEN, 2 * STUB_BEND * t)
        pts.append((x, y, w, STUB_LEN / L, 2 * STUB_BEND * t / L))
    return pts


def collar_samples():
    cs = []
    for (x, y, w, tx, ty) in _stub_local():
        cs.append((x, H_Y + y, w, tx, ty, TRUNK, 1.0))
        cs.append((RES - 1 - x, H_Y + y, w, -tx, ty, TRUNK, 1.0))
        cs.append((V_X + y, x, w, ty, tx, TRUNK, 1.0))
        cs.append((V_X + y, RES - 1 - x, w, ty, -tx, TRUNK, 1.0))
    return cs


def collar_tips():
    x, y, w, tx, ty = _stub_local()[-1]
    ang = math.atan2(ty, tx)
    return [((x, H_Y + y), ang, w),
            ((RES - 1 - x, H_Y + y), math.pi - ang, w),
            ((V_X + y, x), math.atan2(tx, ty), w),
            ((V_X + y, RES - 1 - x), math.atan2(-tx, ty), w)]


_COL_BUF = rasterize(collar_samples())
CANON_MASK = ((_COL_BUF["dist"] < _COL_BUF["w"] * 1.02) & (_COL_BUF["w"] > 0))
_dd = np.minimum(np.minimum(np.arange(RES), RES - 1 - np.arange(RES))[:, None],
                 np.minimum(np.arange(RES), RES - 1 - np.arange(RES))[None, :])
CANON_MASK = CANON_MASK | (_dd < FRAME)


# ─────────────────────────── рост сосудов ───────────────────────────

def _reflect(x, y, ang, hw):
    lo = FRAME + hw; hi = RES - 1 - FRAME - hw
    if lo > hi:
        return min(max(x, FRAME), RES - 1 - FRAME), min(max(y, FRAME), RES - 1 - FRAME), ang
    if x < lo: x = lo + (lo - x); ang = math.pi - ang
    elif x > hi: x = hi - (x - hi); ang = math.pi - ang
    if y < lo: y = lo + (lo - y); ang = -ang
    elif y > hi: y = hi - (y - hi); ang = -ang
    return x, y, ang


def vessel(rng, start, ang, length, w0, w1, kind, bulge=0.0, tip_fade=True, step=0.5):
    n = max(4, int(length / step))
    f1 = rng.uniform(0.6, 1.4); f2 = rng.uniform(1.8, 3.2)
    p1 = rng.uniform(0, 2*math.pi); p2 = rng.uniform(0, 2*math.pi)
    a1 = rng.uniform(0.5, 0.9); a2 = rng.uniform(0.15, 0.3)
    x, y = start; pts = []
    for i in range(n):
        t = i / (n - 1)
        h = ang + a1*math.sin(2*math.pi*f1*t+p1) + a2*math.sin(2*math.pi*f2*t+p2)
        w = max(0.4, w0 + (w1-w0)*t + bulge*math.sin(math.pi*t))
        fd = 1.0
        if tip_fade and t > 0.78:
            fd = max(0.0, 1 - (t-0.78)/0.22)
        pts.append((x, y, w, math.cos(h), math.sin(h), kind, fd))
        x += math.cos(h)*step; y += math.sin(h)*step
        x, y, ang = _reflect(x, y, ang, w)
    return pts


def artery(rng, p0, a0, p1, a1, w_end, w_max, lump=0.22, kind=TRUNK):
    """Массивный бугристый ствол: кривая Эрмита + комковатая ширина + меандр."""
    dist = math.hypot(p1[0]-p0[0], p1[1]-p0[1])
    k = dist * rng.uniform(0.36, 0.5)
    m0 = (math.cos(a0)*k, math.sin(a0)*k)
    m1 = (-math.cos(a1)*k, -math.sin(a1)*k)
    n = max(16, int(dist*1.3/0.5))
    wf = rng.uniform(1.5, 3.0); wp = rng.uniform(0, 2*math.pi)
    wob_f = rng.uniform(0.8, 1.6); wob_p = rng.uniform(0, 2*math.pi); wob_a = rng.uniform(9, 16)
    raw = []
    for i in range(n):
        t = i/(n-1)
        h00 = 2*t**3-3*t**2+1; h10 = t**3-2*t**2+t; h01 = -2*t**3+3*t**2; h11 = t**3-t**2
        raw.append((h00*p0[0]+h10*m0[0]+h01*p1[0]+h11*m1[0],
                    h00*p0[1]+h10*m0[1]+h01*p1[1]+h11*m1[1], t))
    pts = []
    for i, (x, y, t) in enumerate(raw):
        xa, ya = raw[max(0, i-1)][0], raw[max(0, i-1)][1]
        xb, yb = raw[min(n-1, i+1)][0], raw[min(n-1, i+1)][1]
        tx, ty = xb-xa, yb-ya
        L = math.hypot(tx, ty) or 1.0
        tx, ty = tx/L, ty/L
        off = wob_a*math.sin(math.pi*t)*math.sin(2*math.pi*wob_f*t+wob_p)
        x += -ty*off; y += tx*off
        envelope = math.sin(math.pi*t)**0.7
        w = w_end + (w_max-w_end)*envelope*(1 + lump*math.sin(2*math.pi*wf*t+wp))
        w = max(w_end*0.9, w)
        pts.append((x, y, w, tx, ty, kind, 1.0))
    return pts


def build_texture(tier, var):
    cfg = TIERS[tier]
    rng = np.random.default_rng(SEED + tier*1009 + var*7919)
    tips = collar_tips()   # [L, R, T, B]
    samples = []
    # МАГИСТРАЛЬ: лево → верх (асимметричная диагональ, НЕ центральная крестовина)
    wm = rng.uniform(*cfg["main_w"])
    main = artery(rng, tips[0][0], tips[0][1], tips[2][0], tips[2][1], STUB_W1, wm)
    samples += main
    # рукава-ветви дерева: из магистрали → право и → низ (ациклическое дерево)
    i_sec = int(len(main)*rng.uniform(0.75, 0.9))
    i_ter = int(len(main)*rng.uniform(0.08, 0.2))
    sx, sy, sw, stx, sty, _, _ = main[i_sec]
    sec = artery(rng, (sx, sy), math.atan2(sty, stx)+rng.choice([-1, 1])*0.6,
                 tips[1][0], tips[1][1], STUB_W1, rng.uniform(*cfg["sec_w"]), kind=BRANCH)
    samples += sec
    tx, ty, tw, ttx, tty, _, _ = main[i_ter]
    ter = artery(rng, (tx, ty), math.atan2(tty, ttx)+rng.choice([-1, 1])*0.6,
                 tips[3][0], tips[3][1], STUB_W1, rng.uniform(*cfg["ter_w"]), kind=BRANCH)
    samples += ter
    # варикозные узлы-аневризмы на магистрали
    for _ in range(cfg["nodes"]):
        idx = int(rng.integers(len(main)//4, len(main)*3//4))
        x, y, w, txx, tyy, _, _ = main[idx]
        nw = rng.uniform(*cfg["node_w"])
        for o, m in ((-2, 0.8), (0, 1.0), (2, 0.8)):
            samples.append((x+txx*o, y+tyy*o, nw*m, txx, tyy, NODE, 1.0))
    # редкие капилляры-обрамление у ствола (мертвые концы, не петли)
    for _ in range(cfg["caps"]):
        idx = int(rng.integers(0, len(main)))
        x, y, w, txx, tyy, _, _ = main[idx]
        ang = math.atan2(tyy, txx) + rng.choice([-1, 1])*math.radians(rng.uniform(40, 80))
        samples += vessel(rng, (x, y), ang, rng.uniform(10, 22),
                          rng.uniform(*cfg["cap_w"]), 0.4, CAP)
    # фрактальные ветви (корни/молнии): мертвые концы, ациклические, обрамляют ствол
    spine_paths = [main, sec, ter]
    for _ in range(cfg.get("fractal", 0) * 7):
        p = spine_paths[int(rng.integers(0, len(spine_paths)))]
        idx = int(rng.integers(0, len(p)))
        x, y, w, txx, tyy, _, _ = p[idx]
        ang = math.atan2(tyy, txx) + rng.choice([-1, 1])*math.radians(rng.uniform(30, 65))
        bw = max(w*rng.uniform(0.4, 0.6), 0.7)
        br = vessel(rng, (x, y), ang, rng.uniform(18, 40), bw, 0.5, BRANCH)
        samples += br
        # внучатая ветвь
        if len(br) > 6:
            k = int(rng.integers(len(br)//3, len(br)*2//3))
            cx, cy, cw, ctx, cty, _, _ = br[k]
            ca = math.atan2(cty, ctx) + rng.choice([-1, 1])*math.radians(rng.uniform(30, 60))
            samples += vessel(rng, (cx, cy), ca, rng.uniform(10, 24), max(cw*0.6, 0.5), 0.4, CAP)
    # T4: сросшиеся мышечные пласты (широкие полосы) + рваные каверны-окна
    if cfg["plates"]:
        for _ in range(cfg["plates"]):
            a = rng.uniform(0, 2*math.pi)
            cx, cy = rng.uniform(30, 98), rng.uniform(30, 98)
            p0 = (cx - math.cos(a)*60, cy - math.sin(a)*60)
            p1 = (cx + math.cos(a)*60, cy + math.sin(a)*60)
            samples += artery(rng, p0, a, p1, a, rng.uniform(8, 10), rng.uniform(11, 15),
                              lump=0.3, kind=PLATE)
        # каверны-окна: вычитаем irregлярные blobs (рваные дыры к блоку)
        yy, xx = np.mgrid[0:RES, 0:RES]
        cav = np.zeros((RES, RES), bool)
        for _ in range(3):
            cx, cy = rng.uniform(32, 96), rng.uniform(32, 96)
            r = rng.uniform(4, 7)
            irr = 1 + 0.35*np.sin(3*np.arctan2(yy-cy, xx-cx) + rng.uniform(0, 6))
            cav |= ((xx-cx)**2 + (yy-cy)**2) < (r*irr)**2
    buf_int = rasterize(samples)
    if cfg["plates"]:
        buf_int["fade"][cav] = 0.0   # рваные каверны-окна на уровне пикселей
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
                problems.append(f"{nm}: мусор RGB на прозрачных")
            tc.append(float((a[:, :, 3] > 0).mean()))
            e = np.asarray(emissive[nm])
            ec = e[:, :, :3][e[:, :, 3] > 0]
            other = ec[~(((ec[:, 0] == 0) & (ec[:, 1] == 255) & (ec[:, 2] == 255)) | ((ec[:, 0] == 0) & (ec[:, 1] == 0) & (ec[:, 2] == 0)))]
            if len(other):
                problems.append(f"{nm}: эмиссив не циан/чёрный")
            ed = (a[:, 0], a[:, -1], a[0], a[-1])
            if ref is None: ref = ed
            else:
                for k in range(4):
                    if not np.array_equal(ed[k], ref[k]):
                        problems.append(f"{nm}: кромка {k} != эталон")
            if not np.array_equal(ed[0], ed[1]): problems.append(f"{nm}: col0!=col127")
            if not np.array_equal(ed[2], ed[3]): problems.append(f"{nm}: row0!=row127")
        covs[tier] = tc
    means = [np.mean(covs[t]) for t in (1, 2, 3, 4)]
    for i in range(3):
        if means[i] >= means[i+1]:
            problems.append(f"градация не растёт T{i+1}>=T{i+2}")
    for t in (1, 2, 3, 4):
        lo, hi = TIERS[t]["cov"]
        if not (lo - 0.03 <= means[t-1] <= hi + 0.03):
            problems.append(f"T{t} покрытие {means[t-1]:.2f} вне цели {lo}-{hi}")
    return problems, covs, means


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
    gridW = 3*(S+PAD)+PAD
    title = "ВАСКУЛЯРНАЯ СЕТЬ · ред.4 · древовидная · массивные артерии · мокрые блики · без обоев"
    W = int(max(gridW+760, 1300, fT.getlength(title)+32))
    H = HEAD + 1240
    cv = Image.new("RGB", (W, H), (20, 14, 16)); d = ImageDraw.Draw(cv)
    d.text((PAD, 10), title, fill=(255, 120, 105), font=fT)
    for ti, tier in enumerate((1, 2, 3, 4)):
        y0 = HEAD + ti*(S+PAD+16)
        d.text((PAD, y0-2), f"T{tier}  {means[ti]*100:.0f}%", fill=(255, 150, 130), font=fL)
        for v in range(3):
            nm = names(tier)[v]
            bg = _tile_on(Image.new("RGB", (S, S), (40, 34, 36)), nm, textures, glows, S)
            cv.paste(bg, (PAD+v*(S+PAD), y0+16))
            d.text((PAD+v*(S+PAD), y0+16+S+1), f"var{v+1} {covs[tier][v]*100:.0f}%", fill=(200, 180, 175), font=fS)
    rx = gridW + 24
    # тайлинг 4×4 микс — проверка отсутствия обоев/петель
    d.text((rx, HEAD-2), "ТАЙЛИНГ 4×4 · T3 микс (нет решётки/петель)", fill=(235, 220, 215), font=fL)
    d.text((rx+400, HEAD-2), "ТАЙЛИНГ 4×4 · T4 пласты", fill=(235, 220, 215), font=fL)
    ts = 96
    t3 = Image.new("RGB", (ts*4, ts*4), (40, 34, 36))
    t4 = Image.new("RGB", (ts*4, ts*4), (40, 34, 36))
    for gy in range(4):
        for gx in range(4):
            nm = names(3)[(gx+gy*2) % 3]
            t3.paste(_tile_on(Image.new("RGB", (ts, ts), (40, 34, 36)), nm, textures, glows, ts), (gx*ts, gy*ts))
            nm4 = names(4)[(gx*2+gy) % 3]
            t4.paste(_tile_on(Image.new("RGB", (ts, ts), (40, 34, 36)), nm4, textures, glows, ts), (gx*ts, gy*ts))
    cv.paste(t3, (rx, HEAD+18)); cv.paste(t4, (rx+400, HEAD+18))
    # 3 фона
    fy = HEAD + 18 + ts*4 + 26
    d.text((rx, fy-18), "НА 3 ФОНАХ (T3): камень · земля · плоть", fill=(235, 220, 215), font=fL)
    for i, hk in enumerate(("stone", "dirt", "flesh")):
        bg = _tile_on(_host(hk, 150), "vein_t3_var1", textures, glows, 150)
        cv.paste(bg, (rx+i*158, fy))
        d.text((rx+i*158, fy+152), hk, fill=(200, 180, 175), font=fS)
    # зум мокрого блика
    zy = fy + 196
    d.text((rx, zy-18), "ЗУМ 400% · тень #120103 → тело #8A1424 → блик #E88D9B/#FFF0F2", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t3_var1"].crop((40, 40, 72, 72)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (40, 34, 36)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    d.text((PAD, H-24), "Стыковка: 1 асимметричный коннектор/грань (Y40/X85), кромки байт-идентичны; interior-дерево без петель → нет обоев.",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"
    cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins HD (ред.4, 12 вен + 12 эмиссивов, 128² cutout)",
           "# Древовидная сеть, массивные артерии, мокрые блики, без обоев. Циан-осевые #00FFFF.",
           "# render_type: minecraft:cutout. Кромки байт-идентичны, шов=0.", ""]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for tier in (1, 2, 3, 4):
            for nm in names(tier):
                for im, suf in ((textures[nm], ""), (emissive[nm], "_e")):
                    data = io.BytesIO(); im.save(data, "PNG"); b = data.getvalue()
                    zi = zipfile.ZipInfo(prefix+nm+suf+".png", date_time=(1980, 1, 1, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(zi, b)
                    man.append(f"{prefix}{nm}{suf}.png  sha256={hashlib.sha256(b).hexdigest()}")
        zi = zipfile.ZipInfo("MANIFEST.txt", date_time=(1980, 1, 1, 0, 0, 0)); zi.external_attr = 0o644 << 16
        z.writestr(zi, "\n".join(man)+"\n")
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
