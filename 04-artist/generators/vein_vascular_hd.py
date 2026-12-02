#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ред.6, РЕФЕРЕНС «КРАСНЫЕ КОРНИ»).

АБСОЛЮТНЫЙ БРАК ред.5 (плесень/мох/шум; T4 сетка труб/шоколадная плитка).
ред.6 — эстетика Red Weed / The Thing: КРУПНЫЕ ГЛАДКИЕ ВЛАЖНЫЕ ЗМЕЕВИДНЫЕ
артериальные канаты и корни плоти, ползущие по грунту. БЕЗ шума/дизера, БЕЗ
крестовин и сетки.

1. ГЛАДКИЕ ШЛАНГИ: поверхность чистая, цельная, монолитная (никакого grain/dither).
   Изгибы плавные синусоидальные S-дуги (как корни), без прямых углов/крестов.
2. ФОРМУЛА ВЛАЖНОГО ГЛЯНЦА (3D tubular wet):
   падающая тень #0D0103 (2-4px) под шлангом; основание #5A0612; тело #B80F28/#D41434;
   ВЛАЖНЫЙ ГРЕБЕНЬ: непрерывная яркая полоса блика розовая #FF8A9B + белая #FFFFFF.
3. ВЕТВЛЕНИЕ «КОРень→ПОБЕГИ»: толстый канат ползёт, от него тонкие усики-побеги.

ПРОГРЕССИЯ ПО ТОЛЩИНЕ: T1 1-2 усика 3-4px (85% земля); T2 канат 7-9px + 2 побега 3-4;
  T3 магистраль 12-16px + ответвления + тень; T4 КЛУБОК 3-4 канатов 16-22px,
  переползающих друг через друга, просветы тёмного грунта (НЕ сетка квадратов).

БЕСШОВНОСТЬ: без крестовин; канат входит с одной стороны, выходит с противоположной/
  соседней; на границах фиксированы толщина и плавный наклон → мягкое перетекание.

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

# влажный глянец ред.6 (чистый, без шума)
BODY_RAMP = [(90, 6, 18), (150, 11, 28), (184, 15, 40), (212, 20, 52)]   # #5A0612→#D41434
SHADOW_COL = np.array([13, 1, 3], float)        # #0D0103 падающая тень
RIDGE_PINK = np.array([255, 138, 155], float)   # #FF8A9B
RIDGE_WHITE = np.array([255, 255, 255], float)  # #FFFFFF
CYAN = (0, 255, 255)

FRAME = 2
STUB = 6
TRUNK, SHOOT = 0, 1

# полуширины канатов по тирам
MAIN_W = {1: 1.75, 2: 4.0, 3: 7.0, 4: 9.5}     # 3-4 / 7-9 / 12-16 / 16-22 px
SEC_W = {1: 0.8, 2: 1.75, 3: 2.5, 4: 9.0}
SHOOT_W = {1: 0.7, 2: 1.5, 3: 1.4, 4: 2.0}
COV = {1: 0.10, 2: 0.18, 3: 0.32, 4: 0.60}

# асимметричные порты (без центральной крестовины)
Wp = (0, 52); Ep = (RES - 1, 52); Np = (76, 0); Sp = (76, RES - 1)


def ramp_arr(stops, T):
    T = np.clip(T, 0, 1)
    n = len(stops) - 1
    f = T * n
    i = np.minimum(f.astype(int), n - 1)
    frac = (f - i)[..., None]
    A = np.array(stops, float)[i]; Bn = np.array(stops, float)[i + 1]
    return A + (Bn - A) * frac


def _dilate(m, r):
    for _ in range(r):
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m


def rasterize(samples):
    dist = np.full((RES, RES), 1e9)
    s = np.zeros((RES, RES)); w = np.zeros((RES, RES))
    nx = np.zeros((RES, RES)); ny = np.zeros((RES, RES))
    kind = np.full((RES, RES), -1, int)
    for (x, y, hw, tx, ty, kd) in samples:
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
    return dict(dist=dist, s=s, w=w, nx=nx, ny=ny, kind=kind)


def shade(buf, canon=False):
    dist, s, w, nx, ny, kind = (buf[k] for k in ("dist", "s", "w", "nx", "ny", "kind"))
    inside = (dist < w * 1.02) & (w > 0)
    # падающая тень 2-4px под шлангом (сдвиг вниз), чистая
    sh = np.roll(_dilate(inside.copy(), 3), 2, axis=0) & ~inside
    alpha = inside | sh
    rnd = np.sqrt(np.clip(1 - s * s, 0, 1))
    ndotl = nx * LX + ny * LY
    diffuse = np.clip(0.35 + 0.65 * (s * ndotl * 0.5 + rnd * 0.75), 0, 1)   # БЕЗ grain
    rgb = ramp_arr(BODY_RAMP, diffuse)
    # влажный гребень: непрерывная розовая полоса + белый центр
    pink = inside & (np.abs(s) < 0.34)
    white = inside & (np.abs(s) < 0.16)
    rgb[pink] = RIDGE_PINK
    rgb[white] = RIDGE_WHITE
    rgb[sh] = SHADOW_COL
    img = np.zeros((RES, RES, 4), np.uint8)
    rgb = np.clip(rgb, 0, 255); rgb[~alpha] = 0
    img[:, :, :3] = rgb.astype(np.uint8)
    img[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    yy, xx = np.mgrid[0:RES, 0:RES]
    syn = (dist < 0.9) & (kind == TRUNK) & inside & (((xx + yy) % 7) < 2)
    e = np.zeros((RES, RES, 4), np.uint8)
    e[:, :, 1] = np.where(syn, 255, 0); e[:, :, 2] = np.where(syn, 255, 0)
    e[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    gm = np.zeros((RES, RES, 4), np.uint8); gm[syn] = (*CYAN, 255)
    return Image.fromarray(img, "RGBA"), Image.fromarray(e, "RGBA"), Image.fromarray(gm, "RGBA"), float(alpha.mean())


def collar_samples(tier):
    ew = MAIN_W[tier]
    cs = []
    for d in range(STUB):
        cs.append((d, 52, ew, 1, 0, TRUNK))
        cs.append((RES - 1 - d, 52, ew, -1, 0, TRUNK))
        cs.append((76, d, ew, 0, 1, TRUNK))
        cs.append((76, RES - 1 - d, ew, 0, -1, TRUNK))
    return cs


def canon_mask(tier):
    b = rasterize(collar_samples(tier))
    m = (b["dist"] < b["w"] * 1.02) & (b["w"] > 0)
    dd = np.minimum(np.minimum(np.arange(RES), RES-1-np.arange(RES))[:, None],
                    np.minimum(np.arange(RES), RES-1-np.arange(RES))[None, :])
    return m | (dd < FRAME), b


def cord(rng, p0, p1, t0, t1, width, amp, cycles, phase):
    """Гладкий змеевидный канат: кривая Эрмита (касательные на границах) + синус-меандр."""
    dist = math.hypot(p1[0]-p0[0], p1[1]-p0[1])
    k = dist * 0.45
    m0 = (t0[0]*k, t0[1]*k); m1 = (t1[0]*k, t1[1]*k)
    n = max(24, int(dist * 1.4 / 0.5))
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
        off = amp * math.sin(2*math.pi*cycles*t + phase) * math.sin(math.pi*t)  # ноль на концах
        x += -ty*off; y += tx*off
        pts.append((x, y, width, tx, ty, TRUNK))
    return pts


def shoot(rng, start, ang, length, w0):
    """Гладкий побег-усик, плавно истончается (без дизера)."""
    n = max(6, int(length/0.5))
    f = rng.uniform(0.7, 1.5); p = rng.uniform(0, 2*math.pi); a = rng.uniform(0.3, 0.7)
    x, y = start; pts = []
    for i in range(n):
        t = i/(n-1)
        h = ang + a*math.sin(2*math.pi*f*t+p)
        w = max(0.4, w0*(1-t*0.8))
        pts.append((x, y, w, math.cos(h), math.sin(h), SHOOT))
        x += math.cos(h)*0.5; y += math.sin(h)*0.5
        x = min(RES-3, max(3, x)); y = min(RES-3, max(3, y))
    return pts


def build_texture(tier, var):
    rng = np.random.default_rng(SEED + tier*1009 + var*7919)
    cmask, cbuf = canon_mask(tier)
    mw = MAIN_W[tier]; sw = SEC_W[tier]
    amp = rng.uniform(10, 18); cyc = rng.uniform(0.8, 1.4)
    ph = {1: 0.0, 2: math.pi*0.7, 3: math.pi*1.3}[var]
    samples = []; paths = []
    # маршруты вариантов (без крестовины): разные доминантные направления
    if var == 1:
        routes = [(Wp, Ep, (1, 0), (-1, 0), mw), (Np, Sp, (0, 1), (0, -1), sw)]
    elif var == 2:
        routes = [(Wp, Np, (1, 0), (0, -1), mw), (Ep, Sp, (-1, 0), (0, -1), sw)]
    else:
        routes = [(Sp, Wp, (0, -1), (1, 0), mw), (Np, Ep, (0, 1), (-1, 0), sw)]
    if tier == 4:
        routes += [(Wp, Sp, (1, 0), (0, -1), mw*0.95), (Ep, Np, (-1, 0), (0, 1), mw*0.9)]
    for (p0, p1, t0, t1, wdt) in routes:
        c = cord(rng, p0, p1, t0, t1, wdt, amp*rng.uniform(0.7, 1.2), cyc, ph+rng.uniform(-0.5, 0.5))
        samples += c; paths.append(c)
    # побеги-усики от канатов
    nsh = {1: 3, 2: 4, 3: 6, 4: 6}[tier]
    for _ in range(nsh):
        p = paths[int(rng.integers(0, len(paths)))]
        x, y, w, tx, ty, _ = p[int(rng.integers(0, len(p)))]
        ang = math.atan2(ty, tx) + rng.choice([-1, 1])*math.radians(rng.uniform(30, 70))
        smp = shoot(rng, (x, y), ang, rng.uniform(18, 40), SHOOT_W[tier])
        samples += smp; paths.append(smp)
    # доводка покрытия гладкими побегами (без шума) до цели
    target = COV[tier]
    canon_a = (cbuf["dist"] < cbuf["w"]*1.02) & (cbuf["w"] > 0)
    for _ in range(40):
        ia = rasterize(samples)
        inside = (ia["dist"] < ia["w"]*1.02) & (ia["w"] > 0)
        sh = np.roll(_dilate(inside.copy(), 3), 2, axis=0) & ~inside
        full = np.where(cmask, canon_a, inside | sh)
        if float(full.mean()) >= target: break
        for _ in range(3):
            p = paths[int(rng.integers(0, len(paths)))]
            x, y, w, tx, ty, _ = p[int(rng.integers(0, len(p)))]
            ang = math.atan2(ty, tx) + rng.choice([-1, 1])*math.radians(rng.uniform(30, 80))
            smp = shoot(rng, (x, y), ang, rng.uniform(16, 36), SHOOT_W[tier])
            samples += smp; paths.append(smp)
    buf = rasterize(samples)
    img_i, e_i, gm_i, _ = shade(buf, canon=False)
    img_c, e_c, gm_c, _ = shade(cbuf, canon=True)
    ai, ei, gi = np.asarray(img_i), np.asarray(e_i), np.asarray(gm_i)
    ac, ec, gc = np.asarray(img_c), np.asarray(e_c), np.asarray(gm_c)
    m4 = cmask[..., None]
    img = Image.fromarray(np.where(m4, ac, ai), "RGBA")
    e = Image.fromarray(np.where(m4, ec, ei), "RGBA")
    gm = Image.fromarray(np.where(m4, gc, gi), "RGBA")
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
        if abs(means[t-1] - COV[t]) > 0.06: problems.append(f"T{t} покрытие {means[t-1]:.2f} != цель {COV[t]}")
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
    return bg


def build_dashboard(textures, emissive, glows, covs, means):
    S = 132; PAD = 12; HEAD = 46
    fT, fL, fS = _font(21), _font(14), _font(12)
    gridW = 3*(S+PAD)+PAD
    title = "ВАСКУЛЯРНАЯ СЕТЬ · ред.6 · красные корни · гладкие влажные канаты · белый глянец · без шума"
    W = int(max(gridW+760, 1300, fT.getlength(title)+32)); H = HEAD + 1240
    cv = Image.new("RGB", (W, H), (20, 14, 16)); d = ImageDraw.Draw(cv)
    d.text((PAD, 10), title, fill=(255, 120, 105), font=fT)
    for ti, tier in enumerate((1, 2, 3, 4)):
        y0 = HEAD + ti*(S+PAD+16)
        d.text((PAD, y0-2), f"T{tier}  {means[ti]*100:.0f}%", fill=(255, 150, 130), font=fL)
        for v in range(3):
            nm = names(tier)[v]
            bg = _tile_on(Image.new("RGB", (S, S), (52, 48, 46)), nm, textures, glows, S)
            cv.paste(bg, (PAD+v*(S+PAD), y0+16))
            d.text((PAD+v*(S+PAD), y0+16+S+1), f"var{v+1} {covs[tier][v]*100:.0f}%", fill=(200, 180, 175), font=fS)
    rx = gridW + 24
    d.text((rx, HEAD-2), "ТАЙЛИНГ 3×3 · T3 var1 (корень)", fill=(235, 220, 215), font=fL)
    d.text((rx+400, HEAD-2), "ТАЙЛИНГ 3×3 · T4 var1 (клубок)", fill=(235, 220, 215), font=fL)
    ts = 128
    a = Image.new("RGB", (ts*3, ts*3), (52, 48, 46)); b = Image.new("RGB", (ts*3, ts*3), (52, 48, 46))
    for gy in range(3):
        for gx in range(3):
            a.paste(_tile_on(Image.new("RGB", (ts, ts), (52, 48, 46)), f"vein_t3_var{(gx+gy)%3+1}", textures, glows, ts), (gx*ts, gy*ts))
            b.paste(_tile_on(Image.new("RGB", (ts, ts), (52, 48, 46)), f"vein_t4_var{(gx+gy)%3+1}", textures, glows, ts), (gx*ts, gy*ts))
    cv.paste(a, (rx, HEAD+18)); cv.paste(b, (rx+400, HEAD+18))
    fy = HEAD + 18 + ts*3 + 26
    d.text((rx, fy-18), "НА 3 ФОНАХ (T3 var1): камень · земля · плоть", fill=(235, 220, 215), font=fL)
    for i, hk in enumerate(("stone", "dirt", "flesh")):
        bg = _tile_on(_host(hk, 150), "vein_t3_var1", textures, glows, 150)
        cv.paste(bg, (rx+i*158, fy)); d.text((rx+i*158, fy+152), hk, fill=(200, 180, 175), font=fS)
    zy = fy + 196
    d.text((rx, zy-18), "ЗУМ 400% · тень #0D0103 → тело #D41434 → гребень #FF8A9B/#FFFFFF", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t3_var1"].crop((48, 40, 80, 72)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (52, 48, 46)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    ce = emissive["vein_t3_var1"].crop((48, 40, 80, 72)).resize((128, 128), Image.NEAREST)
    be = Image.new("RGB", (128, 128), (0, 0, 0)); be.paste(ce, (0, 0), ce)
    cv.paste(be, (rx+140, zy))
    d.text((rx+140, zy+130), "эмиссив (циан-синапс, пунктир)", fill=(200, 180, 175), font=fS)
    d.text((PAD, H-24), "Гладкие змеевидные канаты, белый глянцевый гребень, падающая тень, побеги; без крестовин/сетки/шума.",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"; cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins HD (ред.6, 12 вен + 12 эмиссивов, 128² cutout)",
           "# Красные корни: гладкие влажные канаты, белый глянец, падающая тень, без шума.",
           "# render_type: minecraft:cutout. Кромки байт-идентичны внутри тира, шов=0.", ""]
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
