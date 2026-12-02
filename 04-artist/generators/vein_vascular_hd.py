#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ред.5, ТОПОЛОГИЧЕСКАЯ МАТРИЦА).

ЖЁСТКАЯ МАТЕМАТИЧЕСКАЯ/ТОПОЛОГИЧЕСКАЯ СХЕМА (Директор, КРИТИЧЕСКИЙ БРАК ред.4):
 1. ЕДИНЫЕ КРАЕВЫЕ ЯКОРЯ: сосуды подходят к 4 фиксированным точкам (центр 60..68):
    N=(64,0), S=(64,127), W=(0,64), E=(127,64). Все 12 соединяются с ними; interior
    кардинально различается между вариантами.
 2. ТОПОЛОГИЯ 3 ВАРИАЦИЙ (фиксирована, одинакова во всех тирах):
    var1 «Центральный ганглия/крестовина»: N,S,W,E → центр (64,64), крупный мешок,
         ЦЕНТР ЗАПОЛНЕН.
    var2 «S-магистраль»: доминантный ствол W→N через центр; рукава центр→S и →E.
    var3 «Смещённая тройная развилка»: ствол S→узел(45,45); ветви →W и →E; к N —
         сеть тонких капилляров.
 3. ГРАДАЦИЯ ТОЛЩИНЫ/ПЛОТНОСТИ: T1 15% (стволы 3-4, капилл. 1-2, узлы до 6);
    T2 35% (стволы 6-8, ветви 3-4, узлы 12-14); T3 60% (стволы 12-16, узлы 20-24,
    вторичная паутина 2-3); T4 85% БЕЗ ШУМА (жгуты 22-32 + кожистые перепонки +
    2-3 каверны 15-20; у края жгут сужается до 14px под шлюз T3).
 4. ШЕЙДИНГ: тень #140204, тело #7A1625, гребень #C45262, влажные блики #FFF0F2.
    Эмиссив _e: циан #00FFFF 1-2px по осям жил + ядра узлов.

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

# шейдинг ред.5: тень #140204, тело #7A1625, гребень #C45262, блик #FFF0F2
BODY_RAMP = [(36, 4, 9), (64, 9, 16), (122, 22, 37), (168, 40, 56), (196, 82, 98)]
AO_COL = np.array([20, 2, 4], float)
AO_COL2 = np.array([32, 3, 7], float)
SPEC_WHITE = np.array([255, 240, 242], float)
MEMBRANE = np.array([84, 18, 26], float)     # кожистая перепонка плоти (T4)
CYAN = (0, 255, 255)

FRAME = 2
STUB = 6                       # длина канонического шлюза
TRUNK, BRANCH, CAP, NODE, DIVE, PLATE = 0, 1, 2, 3, 4, 5

# градация по тирам (полуширины)
EDGE_W = {1: 1.75, 2: 3.5, 3: 7.0, 4: 7.0}          # у края (T4 сужен до 14px)
TRUNK_W = {1: 1.9, 2: 3.6, 3: 7.2, 4: 13.0}         # interior ствол
SLEEVE_W = {1: 0.8, 2: 1.8, 3: 2.6, 4: 8.0}
CAP_W = {1: 0.6, 2: 0.9, 3: 1.25, 4: 1.0}
NODE_W = {1: 3.0, 2: 6.5, 3: 11.0, 4: 12.0}
COV = {1: 0.15, 2: 0.35, 3: 0.60, 4: 0.85}


def ramp_arr(stops, T):
    T = np.clip(T, 0, 1)
    n = len(stops) - 1
    f = T * n
    i = np.minimum(f.astype(int), n - 1)
    frac = (f - i)[..., None]
    A = np.array(stops, float)[i]; Bn = np.array(stops, float)[i + 1]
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
        if x0 >= x1 or y0 >= y1: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dx = xx - x; dy = yy - y
        d = np.sqrt(dx * dx + dy * dy)
        sub = dist[y0:y1, x0:x1]
        upd = d < sub
        if not upd.any(): continue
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
    ridge = np.abs(s) < 0.22
    diffuse = np.where(ridge, np.maximum(diffuse, 0.95), diffuse)   # гребневой свет #C45262
    if not canon:
        diffuse = np.clip(diffuse * (0.92 + 0.16 * GRAIN), 0, 1)
    rgb = ramp_arr(BODY_RAMP, diffuse)
    ao = np.clip((np.abs(s) - 0.66) / 0.34, 0, 1)
    ao_col = AO_COL[None, None, :] * (1 - ao[..., None]*0.5) + AO_COL2[None, None, :] * (ao[..., None]*0.5)
    rgb = rgb * (1 - ao[..., None]) + ao_col * ao[..., None]
    if not canon:
        white = (np.abs(s) < 0.2) & (GLOSS_N > 0.80) & (STIP > 0.5)
        rgb[white] = SPEC_WHITE
    img = np.zeros((RES, RES, 4), np.uint8)
    rgb = np.clip(rgb, 0, 255); rgb[~alpha] = 0
    img[:, :, :3] = rgb.astype(np.uint8)
    img[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    syn = (dist < 1.1) & (kind == TRUNK)      # строго 1-2px по оси, независимо от толщины
    core = (kind == NODE) & (dist < w * 0.34)
    emit = (syn | core) & alpha
    e = np.zeros((RES, RES, 4), np.uint8)
    e[:, :, 1] = np.where(emit, 255, 0); e[:, :, 2] = np.where(emit, 255, 0)
    e[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    gm = np.zeros((RES, RES, 4), np.uint8); gm[emit] = (*CYAN, 255)
    return Image.fromarray(img, "RGBA"), Image.fromarray(e, "RGBA"), Image.fromarray(gm, "RGBA"), float(alpha.mean())


# ─────────────────────────── канонический шлюз (per-tier, центр 64) ───────────────────────────

def collar_samples(tier):
    ew = EDGE_W[tier]
    cs = []
    for d in range(STUB):
        cs.append((d, 64, ew, 1, 0, TRUNK, 1.0))
        cs.append((RES - 1 - d, 64, ew, -1, 0, TRUNK, 1.0))
        cs.append((64, d, ew, 0, 1, TRUNK, 1.0))
        cs.append((64, RES - 1 - d, ew, 0, -1, TRUNK, 1.0))
    return cs


def canon_mask(tier):
    b = rasterize(collar_samples(tier))
    m = (b["dist"] < b["w"] * 1.02) & (b["w"] > 0)
    dd = np.minimum(np.minimum(np.arange(RES), RES-1-np.arange(RES))[:, None],
                    np.minimum(np.arange(RES), RES-1-np.arange(RES))[None, :])
    return m | (dd < FRAME), b


# ─────────────────────────── пути ───────────────────────────

def path(rng, p0, p1, w0, w1, bend, kind, bulge=0.0):
    mx, my = (p0[0]+p1[0])/2, (p0[1]+p1[1])/2
    dx, dy = p1[0]-p0[0], p1[1]-p0[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy/L, dx/L
    cx, cy = mx + nx*bend, my + ny*bend
    n = max(8, int(L * 1.2 / 0.5))
    pts = []
    for i in range(n):
        t = i/(n-1)
        x = (1-t)**2*p0[0] + 2*(1-t)*t*cx + t*t*p1[0]
        y = (1-t)**2*p0[1] + 2*(1-t)*t*cy + t*t*p1[1]
        tx = 2*(1-t)*(cx-p0[0]) + 2*t*(p1[0]-cx)
        ty = 2*(1-t)*(cy-p0[1]) + 2*t*(p1[1]-cy)
        Ll = math.hypot(tx, ty) or 1.0
        w = max(0.4, w0 + (w1-w0)*t + bulge*math.sin(math.pi*t))
        pts.append((x, y, w, tx/Ll, ty/Ll, kind, 1.0))
    return pts


def vessel(rng, start, ang, length, w0, w1, kind, step=0.5):
    n = max(4, int(length/step))
    f1 = rng.uniform(0.6, 1.4); p1 = rng.uniform(0, 2*math.pi); a1 = rng.uniform(0.3, 0.6)
    x, y = start; pts = []
    for i in range(n):
        t = i/(n-1)
        h = ang + a1*math.sin(2*math.pi*f1*t+p1)
        w = max(0.4, w0 + (w1-w0)*t)
        fd = 1.0
        if t > 0.78: fd = max(0.0, 1-(t-0.78)/0.22)
        pts.append((x, y, w, math.cos(h), math.sin(h), kind, fd))
        x += math.cos(h)*step; y += math.sin(h)*step
        x = min(RES-3, max(3, x)); y = min(RES-3, max(3, y))
    return pts


def node(samples, x, y, r, tx=1.0, ty=0.0):
    for o, m in ((-r*0.3, 0.8), (0, 1.0), (r*0.3, 0.8)):
        samples.append((x+tx*o, y+ty*o, r*m, tx, ty, NODE, 1.0))


N = (64, STUB); S = (64, RES-1-STUB); W = (STUB, 64); E = (RES-1-STUB, 64)
C = (64, 64); P = (45, 45)


def primary(rng, tier, var):
    tw = TRUNK_W[tier]; ew = EDGE_W[tier]; sw = SLEEVE_W[tier]; nw = NODE_W[tier]
    samples = []; paths = []
    b = lambda: rng.uniform(-7, 7)
    if var == 1:
        for tip in (N, S, W, E):
            p = path(rng, tip, C, ew, tw, b(), TRUNK, bulge=tw*0.25)
            samples += p; paths.append(p)
        node(samples, *C, nw)
    elif var == 2:
        p = path(rng, W, C, ew, tw, b(), TRUNK, bulge=tw*0.25) + \
            path(rng, C, N, tw, ew, b(), TRUNK, bulge=tw*0.25)
        samples += p; paths.append(p)
        for tip in (S, E):
            q = path(rng, C, tip, tw*0.6, sw, b(), BRANCH)
            samples += q; paths.append(q)
        node(samples, *C, nw*0.8)
    else:
        p = path(rng, S, P, ew, tw, b(), TRUNK, bulge=tw*0.25)
        samples += p; paths.append(p)
        for tip in (W, E):
            q = path(rng, P, tip, tw*0.6, sw, b(), BRANCH)
            samples += q; paths.append(q)
        for k in range(3):
            q = path(rng, P, (64 + (k-1)*10, STUB), CAP_W[tier], CAP_W[tier]*0.7,
                     rng.uniform(-10, 10), CAP)
            samples += q; paths.append(q)
        node(samples, *P, nw)
    return samples, paths


def build_texture(tier, var):
    rng = np.random.default_rng(SEED + tier*1009 + var*7919)
    cmask, cbuf = canon_mask(tier)
    samples, paths = primary(rng, tier, var)
    target = COV[tier]
    if tier <= 3:
        # вторичная паутина капилляров (мертвые концы) — доводка до цели покрытия
        cw = CAP_W[tier]
        for _ in range(60):
            ia = rasterize(samples)
            inside = (ia["dist"] < ia["w"]*1.02) & (ia["w"] > 0)
            full = np.where(cmask, (cbuf["dist"] < cbuf["w"]*1.02) & (cbuf["w"] > 0),
                            inside & (STIP < ia["fade"]))
            if float(full.mean()) >= target: break
            for _ in range(12):
                p = paths[int(rng.integers(0, len(paths)))]
                x, y, w, tx, ty, _, _ = p[int(rng.integers(0, len(p)))]
                ang = math.atan2(ty, tx) + rng.choice([-1, 1])*math.radians(rng.uniform(35, 90))
                nv = vessel(rng, (x, y), ang, rng.uniform(16, 40), cw, cw*0.6, CAP)
                samples += nv; paths.append(nv)
        buf = rasterize(samples)
        img_i, e_i, gm_i, _ = shade(buf, canon=False)
        img_c, e_c, gm_c, _ = shade(cbuf, canon=True)
        ai, ei, gi = np.asarray(img_i), np.asarray(e_i), np.asarray(gm_i)
        ac, ec, gc = np.asarray(img_c), np.asarray(e_c), np.asarray(gm_c)
        m4 = cmask[..., None]
        img = np.where(m4, ac, ai); e = np.where(m4, ec, ei); gm = np.where(m4, gc, gi)
    else:
        # T4: жгуты + кожистые перепонки (dilation) + 2-3 каверны. БЕЗ ШУМА.
        buf = rasterize(samples)
        inside = (buf["dist"] < buf["w"]*1.02) & (buf["w"] > 0)
        yy, xx = np.mgrid[0:RES, 0:RES]
        cav = np.zeros((RES, RES), bool)
        for _ in range(3):
            cx, cy = rng.uniform(34, 94), rng.uniform(34, 94)
            r = rng.uniform(7.5, 10)
            irr = 1 + 0.3*np.sin(3*np.arctan2(yy-cy, xx-cx) + rng.uniform(0, 6))
            cav |= ((xx-cx)**2 + (yy-cy)**2) < (r*irr)**2
        # подбор радиуса перепонки (дилатация маски жгутов) до цели
        canon_a = (cbuf["dist"] < cbuf["w"]*1.02) & (cbuf["w"] > 0)
        memb = inside.copy()
        for _ in range(48):
            full = memb & ~cav
            full[:FRAME] = False; full[-FRAME:] = False; full[:, :FRAME] = False; full[:, -FRAME:] = False
            full = full | canon_a
            if float(full.mean()) >= target: break
            memb = memb | np.roll(memb,1,0) | np.roll(memb,-1,0) | np.roll(memb,1,1) | np.roll(memb,-1,1)
        memb = memb & ~inside
        img_c, e_c, gm_c, _ = shade(cbuf, canon=True)
        img_i, e_i, gm_i, _ = shade(buf, canon=False)
        ai, ei, gi = np.asarray(img_i).copy(), np.asarray(e_i).copy(), np.asarray(gm_i).copy()
        # перепонка: кожистый цвет + grain, тень у каверн
        mcol = MEMBRANE[None, None, :] * (0.85 + 0.3*GRAIN)[..., None]
        ai[:, :, :3][memb] = np.clip(mcol, 0, 255).astype(np.uint8)[memb]
        ai[memb, 3] = 255
        # каверны: прозрачно + тёмная кромка
        ai[cav] = 0
        ei[cav] = 0; gi[cav] = 0
        ac, ec, gc = np.asarray(img_c), np.asarray(e_c), np.asarray(gm_c)
        m4 = cmask[..., None]
        img = np.where(m4, ac, ai); e = np.where(m4, ec, ei); gm = np.where(m4, gc, gi)
    img = Image.fromarray(img.astype(np.uint8), "RGBA")
    e = Image.fromarray(e.astype(np.uint8), "RGBA")
    gm = Image.fromarray(gm.astype(np.uint8), "RGBA")
    cov = float((np.asarray(img)[:, :, 3] > 0).mean())
    return img, e, gm, cov


def names(tier):
    return [f"vein_t{tier}_var{v}" for v in (1, 2, 3)]


def gates(textures, emissive):
    problems = []; covs = {}
    for tier in (1, 2, 3, 4):
        tc = []; ref = None
        for nm in names(tier):
            a = np.asarray(textures[nm])
            if set(a[:, :, 3].ravel()) - {0, 255}: problems.append(f"{nm}: альфа не бинарна")
            empty = a[:, :, 3] == 0
            if np.any(a[:, :, :3][empty] != 0): problems.append(f"{nm}: мусор RGB")
            tc.append(float((a[:, :, 3] > 0).mean()))
            e = np.asarray(emissive[nm]); ec = e[:, :, :3][e[:, :, 3] > 0]
            other = ec[~(((ec[:, 0] == 0) & (ec[:, 1] == 255) & (ec[:, 2] == 255)) | ((ec[:, 0] == 0) & (ec[:, 1] == 0) & (ec[:, 2] == 0)))]
            if len(other): problems.append(f"{nm}: эмиссив не циан/чёрный")
            ed = (a[:, 0], a[:, -1], a[0], a[-1])
            if ref is None: ref = ed
            else:
                for k in range(4):
                    if not np.array_equal(ed[k], ref[k]): problems.append(f"{nm}: кромка != эталон тира")
            if not np.array_equal(ed[0], ed[1]): problems.append(f"{nm}: col0!=col127")
            if not np.array_equal(ed[2], ed[3]): problems.append(f"{nm}: row0!=row127")
        covs[tier] = tc
    means = [np.mean(covs[t]) for t in (1, 2, 3, 4)]
    for i in range(3):
        if means[i] >= means[i+1]: problems.append(f"градация не растёт T{i+1}>=T{i+2}")
    for t in (1, 2, 3, 4):
        if abs(means[t-1] - COV[t]) > 0.05: problems.append(f"T{t} покрытие {means[t-1]:.2f} != цель {COV[t]}")
    return problems, covs, means


def _font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists(): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _host(kind, size=128):
    if kind == "flesh":
        return Image.open(TB / "living_flesh_block.png").convert("RGB").resize((size, size), Image.NEAREST)
    rng = np.random.default_rng(7 if kind == "dirt" else 19)
    base = np.array([134, 96, 67] if kind == "dirt" else [112, 110, 116])
    a = np.clip(base + rng.normal(0, 16, (size, size, 1)), 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGB")


def _tile_on(bg, nm, textures, glows, size):
    im = textures[nm].resize((size, size), Image.NEAREST); bg.paste(im, (0, 0), im)
    em = glows[nm].resize((size, size), Image.NEAREST); bg.paste(em, (0, 0), em)
    return bg


def build_dashboard(textures, emissive, glows, covs, means):
    S = 132; PAD = 12; HEAD = 46
    fT, fL, fS = _font(21), _font(14), _font(12)
    gridW = 3*(S+PAD)+PAD
    title = "ВАСКУЛЯРНАЯ СЕТЬ · ред.5 · топологическая матрица · градация 15/35/60/85 · без шума"
    W = int(max(gridW+760, 1300, fT.getlength(title)+32)); H = HEAD + 1240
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
    d.text((rx, HEAD-2), "ТАЙЛИНГ 3×3 · T2 var1 (ганглия)", fill=(235, 220, 215), font=fL)
    d.text((rx+400, HEAD-2), "ТАЙЛИНГ 3×3 · T4 var2 (пласт)", fill=(235, 220, 215), font=fL)
    ts = 128
    a = Image.new("RGB", (ts*3, ts*3), (40, 34, 36)); b = Image.new("RGB", (ts*3, ts*3), (40, 34, 36))
    for gy in range(3):
        for gx in range(3):
            a.paste(_tile_on(Image.new("RGB", (ts, ts), (40, 34, 36)), "vein_t2_var1", textures, glows, ts), (gx*ts, gy*ts))
            b.paste(_tile_on(Image.new("RGB", (ts, ts), (40, 34, 36)), "vein_t4_var2", textures, glows, ts), (gx*ts, gy*ts))
    cv.paste(a, (rx, HEAD+18)); cv.paste(b, (rx+400, HEAD+18))
    fy = HEAD + 18 + ts*3 + 26
    d.text((rx, fy-18), "НА 3 ФОНАХ (T3 var1): камень · земля · плоть", fill=(235, 220, 215), font=fL)
    for i, hk in enumerate(("stone", "dirt", "flesh")):
        bg = _tile_on(_host(hk, 150), "vein_t3_var1", textures, glows, 150)
        cv.paste(bg, (rx+i*158, fy)); d.text((rx+i*158, fy+152), hk, fill=(200, 180, 175), font=fS)
    zy = fy + 196
    d.text((rx, zy-18), "ЗУМ 400% · тень #140204 → тело #7A1625 → гребень #C45262 → блик #FFF0F2", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t3_var1"].crop((48, 48, 80, 80)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (40, 34, 36)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    d.text((PAD, H-24), "Якоря: центр 60..68 на 4 гранях; var1 ганглия / var2 S-магистраль / var3 тройная развилка; T4 жгуты+перепонки, без шума.",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"; cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins HD (ред.5, 12 вен + 12 эмиссивов, 128² cutout)",
           "# Топологическая матрица: ганглия/S-магистраль/тройная развилка; градация 15/35/60/85.",
           "# render_type: minecraft:cutout. Якоря центр 60..68; кромки байт-идентичны внутри тира.", ""]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for tier in (1, 2, 3, 4):
            for nm in names(tier):
                for im, suf in ((textures[nm], ""), (emissive[nm], "_e")):
                    data = io.BytesIO(); im.save(data, "PNG"); bb = data.getvalue()
                    zi = zipfile.ZipInfo(prefix+nm+suf+".png", date_time=(1980, 1, 1, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(zi, bb)
                    man.append(f"{prefix}{nm}{suf}.png  sha256={hashlib.sha256(bb).hexdigest()}")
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
            print(f"T{tier}: [{cs}] среднее {means[tier-1]*100:.1f}% (цель {COV[tier]*100:.0f}%)")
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
