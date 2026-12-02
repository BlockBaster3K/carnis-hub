#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ред.8, 64×64, БЕСШОВНАЯ, плотная).

Принцип (по референсу 99-incoming/flesh_veins_cutout_seamless.zip + биологии):
 * Непрерывная иерархическая сеть сосудов, а не изолированные канаты.
 * Магистрали (сплайны) → вторичные ветви → капилляры-меандры + петли-анастомозы.
 * Закон Мюррея: дочерняя ветвь тоньше родителя; капилляры сходят на нет.
 * Плотная перфузия: ткань — мелкие островки между сосудов; прогрессия T1→T4 = плотность.
 * Тёмная кровь (палитра плоти), глубина ТЁМНОЙ штриховкой, мягкий влажный блик (не белый/циан).
 * Бинарная альфа {0,255}; без шума/dither; без мультяшной чёрной обводки.
 * Бесшовность: периодический тор + общие краевые порты (стыковка вариантов).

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
RES = 64
SEED = 81173
MARGIN = 3                      # интерьерные пути не ближе этого к кромке (кроме портов)

# Тёмная кровавая палитра (аналог R_MUSCLE_BLOOD / референса). Макс яркость ~158.
PALETTE = np.array([
    [24, 2, 4], [40, 5, 10], [69, 9, 17], [92, 13, 23],
    [112, 17, 29], [139, 20, 37], [158, 29, 44],
], float)
AO_COL = np.array([18, 2, 4], float)
DROP_COL = np.array([32, 4, 8], float)
HL_COL = np.array([172, 40, 54], float)

# Общие краевые порты (одинаковы у всех 12 → стыковка).
H_PORTS = (16, 48)              # left/right кромка, y
V_PORTS = (16, 48)              # top/bottom кромка, x
STUB = 4                        # длина канонического воротника
STUB_W = 2.2

COV_TARGET = {1: 0.60, 2: 0.72, 3: 0.78, 4: 0.86}
TRUNK_W = {1: 2.4, 2: 3.2, 3: 4.0, 4: 4.8}
N_CAP = {1: 72, 2: 135, 3: 210, 4: 330}
N_SEC = {1: 9, 2: 15, 3: 20, 4: 28}


def catmull(points, samples_per=8):
    P = [points[0]] + list(points) + [points[-1]]
    pts = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = [np.array(p, float) for p in P[i - 1:i + 3]]
        for s in range(samples_per):
            t = s / samples_per
            t2 = t * t; t3 = t2 * t
            p = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                       + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            pts.append(p % RES)
    return np.array(pts)


def walk(rng, x, y, ang, length, width, step=0.8):
    """Меандр с отражением от границ (не пересекает кромку вне портов)."""
    pts = [(x, y)]; widths = [width]
    n = max(3, int(length / step))
    drift = rng.uniform(-0.05, 0.05)
    lo, hi = MARGIN, RES - 1 - MARGIN
    for i in range(n):
        ang += drift + rng.normal(0, 0.12)
        nx = x + math.cos(ang) * step
        ny = y + math.sin(ang) * step
        if nx < lo: nx = lo + (lo - nx); ang = math.pi - ang
        elif nx > hi: nx = hi - (nx - hi); ang = math.pi - ang
        if ny < lo: ny = lo + (lo - ny); ang = -ang
        elif ny > hi: ny = hi - (ny - hi); ang = -ang
        x, y = nx, ny
        w = max(0.45, width * (1 - 0.5 * i / n))
        pts.append((x, y)); widths.append(w)
    return np.array(pts), np.array(widths)


def raster(curves):
    dist = np.full((RES, RES), 1e9)
    rad = np.zeros((RES, RES)); sgn = np.zeros((RES, RES))
    tx = np.zeros((RES, RES)); ty = np.zeros((RES, RES))
    for pts, widths in curves:
        for k in range(len(pts) - 1):
            x0, y0 = pts[k]; x1, y1 = pts[k + 1]
            dx = (x1 - x0 + RES / 2) % RES - RES / 2
            dy = (y1 - y0 + RES / 2) % RES - RES / 2
            L = math.hypot(dx, dy)
            if L < 1e-6: continue
            ux, uy = dx / L, dy / L
            w = float(widths[k])
            steps = max(2, int(L / 0.35))
            rr = int(math.ceil(w)) + 1
            for i in range(steps + 1):
                t = i / steps
                x = x0 + dx * t; y = y0 + dy * t
                cx = int(round(x)); cy = int(round(y))
                for oy in range(-rr, rr + 1):
                    for ox in range(-rr, rr + 1):
                        px = (cx + ox) % RES; py = (cy + oy) % RES
                        d = math.hypot(ox, oy)
                        if d < w and d < dist[py, px]:
                            dist[py, px] = d; rad[py, px] = w
                            perp = ox * (-uy) + oy * ux
                            sgn[py, px] = max(-1.0, min(1.0, perp / max(w, 0.4)))
                            tx[py, px] = ux; ty[py, px] = uy
    inside = (dist < rad) & (rad > 0)
    return inside, dist, rad, sgn, tx, ty


def shade(inside, dist, rad, sgn, tx, ty):
    nz = np.sqrt(np.clip(1 - sgn * sgn, 0, 1))
    nx = -ty * sgn; ny = tx * sgn
    ndotl = nx * (-0.45) + ny * (-0.55) + nz * 0.70
    diff = np.clip(0.30 + 0.70 * np.clip(ndotl, 0, 1), 0, 1)
    f = diff * (len(PALETTE) - 1)
    i = np.minimum(f.astype(int), len(PALETTE) - 2)
    frac = (f - i)[..., None]
    rgb = PALETTE[i] * (1 - frac) + PALETTE[i + 1] * frac
    ao = np.clip((np.abs(sgn) - 0.72) / 0.28, 0, 1)
    rgb = rgb * (1 - ao[..., None] * 0.5) + AO_COL * ao[..., None] * 0.5
    hl = inside & (rad > 1.4) & (sgn < -0.15) & (sgn > -0.55) & (nz > 0.75) & (diff > 0.72)
    rgb[hl] = rgb[hl] * 0.7 + HL_COL * 0.3
    sh = np.roll(np.roll(inside, 1, 0), 1, 1) & ~inside
    alpha = inside | sh
    rgb[sh] = DROP_COL
    img = np.zeros((RES, RES, 4), np.uint8)
    rgb = np.clip(rgb, 0, 255); rgb[~alpha] = 0
    img[:, :, :3] = rgb.astype(np.uint8)
    img[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    e = np.zeros((RES, RES, 4), np.uint8)
    e[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    e[:, :, 3] = np.where(hl, 255, 0).astype(np.uint8)
    gm = e.copy()
    return Image.fromarray(img, "RGBA"), Image.fromarray(e, "RGBA"), Image.fromarray(gm, "RGBA"), float(alpha.mean())


def canonical_stubs():
    """Канонические воротники портов — идентичны у всех 12 (стыковка вариантов)."""
    curves = []
    for y in H_PORTS:
        # left → right stub
        pts = np.array([(x, y + 0.6 * math.sin(x / STUB * math.pi)) for x in range(STUB + 1)])
        curves.append((pts, np.full(len(pts), STUB_W)))
        pts = np.array([(RES - 1 - x, y + 0.6 * math.sin(x / STUB * math.pi)) for x in range(STUB + 1)])
        curves.append((pts, np.full(len(pts), STUB_W)))
    for x in V_PORTS:
        pts = np.array([(x + 0.6 * math.sin(y / STUB * math.pi), y) for y in range(STUB + 1)])
        curves.append((pts, np.full(len(pts), STUB_W)))
        pts = np.array([(x + 0.6 * math.sin(y / STUB * math.pi), RES - 1 - y) for y in range(STUB + 1)])
        curves.append((pts, np.full(len(pts), STUB_W)))
    return curves


def stub_ends():
    eps = []
    for y in H_PORTS:
        eps.append(((STUB, y), 0.0))
        eps.append(((RES - 1 - STUB, y), math.pi))
    for x in V_PORTS:
        eps.append(((x, STUB), math.pi / 2))
        eps.append(((x, RES - 1 - STUB), -math.pi / 2))
    return eps


EDGE = 2                        # внешнее кольцо = канонические порты (идентично у всех 12)
_CANON_EDGE = None


def canon_edge():
    global _CANON_EDGE
    if _CANON_EDGE is None:
        inside, dist, rad, sgn, tx, ty = raster(canonical_stubs())
        _CANON_EDGE = shade(inside, dist, rad, sgn, tx, ty)[:3]
    return _CANON_EDGE


def _apply_edge_ring(img, e, gm):
    ci, ce, cg = canon_edge()
    ca = np.asarray(ci); ea = np.asarray(ce); ga = np.asarray(cg)
    ia = np.asarray(img).copy(); eaa = np.asarray(e).copy(); gaa = np.asarray(gm).copy()
    ring = np.zeros((RES, RES), bool)
    ring[:EDGE, :] = True; ring[-EDGE:, :] = True
    ring[:, :EDGE] = True; ring[:, -EDGE:] = True
    ia[ring] = ca[ring]; eaa[ring] = ea[ring]; gaa[ring] = ga[ring]
    return Image.fromarray(ia, "RGBA"), Image.fromarray(eaa, "RGBA"), Image.fromarray(gaa, "RGBA")


def build_texture(tier, var):
    rng = np.random.default_rng(SEED + tier * 1009 + var * 7919)
    curves = canonical_stubs()
    tw = TRUNK_W[tier]
    eps = stub_ends()
    # 4 магистрали, соединяющие порты парами (меандр, не прямая сетка)
    pairs = [(0, 5), (1, 6), (2, 7), (3, 4)]  # left/top/right/bottom вперемешку
    rng.shuffle(pairs)
    trunk_pts = []
    for a, b in pairs:
        (sx, sy), _ = eps[a]
        (ex, ey), _ = eps[b]
        ctrl = [(sx, sy)]
        for _ in range(3):
            ctrl.append((rng.uniform(MARGIN + 4, RES - MARGIN - 4),
                         rng.uniform(MARGIN + 4, RES - MARGIN - 4)))
        ctrl.append((ex, ey))
        cp = catmull(ctrl, 10)
        w = np.linspace(tw, tw * 0.7, len(cp))
        curves.append((cp, w)); trunk_pts.append(cp)
    # вторичные ветви
    sec_pts = []
    for _ in range(N_SEC[tier]):
        cp = trunk_pts[int(rng.integers(len(trunk_pts)))]
        idx = int(rng.integers(len(cp)))
        x, y = cp[idx]
        ang = rng.uniform(0, 2 * math.pi)
        pts, ws = walk(rng, x, y, ang, rng.uniform(10, 22), tw * 0.55)
        curves.append((pts, ws)); sec_pts.append(pts)
    # капилляры
    for _ in range(N_CAP[tier]):
        src = sec_pts if sec_pts and rng.random() < 0.7 else trunk_pts
        cp = src[int(rng.integers(len(src)))]
        idx = int(rng.integers(len(cp)))
        x, y = cp[idx]
        ang = rng.uniform(0, 2 * math.pi)
        pts, ws = walk(rng, x, y, ang, rng.uniform(7, 18), rng.uniform(0.6, 1.1))
        curves.append((pts, ws))
    inside, dist, rad, sgn, tx, ty = raster(curves)
    img, e, gm, cov = shade(inside, dist, rad, sgn, tx, ty)
    img, e, gm = _apply_edge_ring(img, e, gm)
    cov = float((np.asarray(img)[:, :, 3] > 0).mean())
    return img, e, gm, cov


def names(tier):
    return [f"vein_t{tier}_var{v}" for v in (1, 2, 3)]


def _ring(a):
    return np.concatenate([a[:EDGE, :, :].reshape(-1, 4), a[-EDGE:, :, :].reshape(-1, 4),
                           a[:, :EDGE, :].reshape(-1, 4), a[:, -EDGE:, :].reshape(-1, 4)])


def gates(textures, emissive):
    problems = []; covs = {}; ref_ring = None
    for tier in (1, 2, 3, 4):
        tc = []
        for nm in names(tier):
            a = np.asarray(textures[nm])
            if a.shape[0] != RES or a.shape[1] != RES: problems.append(f"{nm}: не 64x64")
            if set(a[:, :, 3].ravel()) - {0, 255}: problems.append(f"{nm}: альфа не бинарна")
            empty = a[:, :, 3] == 0
            if np.any(a[:, :, :3][empty] != 0): problems.append(f"{nm}: мусор RGB")
            ring = _ring(a)
            if ref_ring is None: ref_ring = ring
            elif not np.array_equal(ring, ref_ring): problems.append(f"{nm}: кромка != эталон (стыковка сломана)")
            tc.append(float((a[:, :, 3] > 0).mean()))
        covs[tier] = tc
    means = [np.mean(covs[t]) for t in (1, 2, 3, 4)]
    for i in range(3):
        if means[i] >= means[i + 1]: problems.append(f"градация не растёт T{i+1}>=T{i+2}")
    for t in (1, 2, 3, 4):
        if abs(means[t - 1] - COV_TARGET[t]) > 0.07:
            problems.append(f"T{t} покрытие {means[t-1]:.2f} != цель {COV_TARGET[t]}")
    return problems, covs, means


def _font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists(): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _host(kind, size=64):
    if kind == "flesh":
        return Image.open(TB / "living_flesh_block.png").convert("RGB").resize((size, size), Image.NEAREST)
    rng = np.random.default_rng(7 if kind == "dirt" else 19)
    base = np.array([134, 96, 67] if kind == "dirt" else [112, 110, 116])
    a = np.clip(base + rng.normal(0, 16, (size, size, 1)), 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGB")


def _tile_on(bg, nm, textures, size):
    im = textures[nm].resize((size, size), Image.NEAREST); bg.paste(im, (0, 0), im)
    return bg


def _tile3(im, size):
    bg = Image.new("RGB", (size, size), (150, 150, 150))
    s = size // 3
    small = im.resize((s, s), Image.NEAREST)
    for y in range(3):
        for x in range(3): bg.paste(small, (x * s, y * s), small)
    return bg


def build_dashboard(textures, emissive, glows, covs, means):
    S = 128; PAD = 12; HEAD = 46
    fT, fL, fS = _font(21), _font(14), _font(12)
    gridW = 3 * (S + PAD) + PAD
    title = "ВАСКУЛЯРНАЯ СЕТЬ · ред.8 · 64×64 · бесшовная · плотная ткань сосудов · тёмная кровь"
    W = int(max(gridW + 760, 1300, fT.getlength(title) + 32)); H = HEAD + 1100
    cv = Image.new("RGB", (W, H), (20, 14, 16)); d = ImageDraw.Draw(cv)
    d.text((PAD, 10), title, fill=(255, 120, 105), font=fT)
    for ti, tier in enumerate((1, 2, 3, 4)):
        y0 = HEAD + ti * (S + PAD + 16)
        d.text((PAD, y0 - 2), f"T{tier}  {means[ti]*100:.0f}%", fill=(255, 150, 130), font=fL)
        for v in range(3):
            nm = names(tier)[v]
            bg = _tile_on(_host("dirt", S), nm, textures, S)
            cv.paste(bg, (PAD + v * (S + PAD), y0 + 16))
            d.text((PAD + v * (S + PAD), y0 + 16 + S + 1), f"var{v+1} {covs[tier][v]*100:.0f}%", fill=(200, 180, 175), font=fS)
    rx = gridW + 24
    d.text((rx, HEAD - 2), "КРУПНО · T3 var1 на грунте", fill=(235, 220, 215), font=fL)
    d.text((rx + 400, HEAD - 2), "ТАЙЛИНГ 3×3 · T4 var1 (бесшовно)", fill=(235, 220, 215), font=fL)
    a = _tile_on(_host("dirt", 384), "vein_t3_var1", textures, 384)
    b = _tile3(textures["vein_t4_var1"], 384)
    cv.paste(a, (rx, HEAD + 18)); cv.paste(b, (rx + 400, HEAD + 18))
    fy = HEAD + 18 + 384 + 26
    d.text((rx, fy - 18), "НА 3 ФОНАХ (T3 var1): камень · земля · плоть", fill=(235, 220, 215), font=fL)
    for i, hk in enumerate(("stone", "dirt", "flesh")):
        bg = _tile_on(_host(hk, 150), "vein_t3_var1", textures, 150)
        cv.paste(bg, (rx + i * 158, fy)); d.text((rx + i * 158, fy + 152), hk, fill=(200, 180, 175), font=fS)
    zy = fy + 196
    d.text((rx, zy - 18), "ЗУМ 800% · тело+тень+мягкий блик", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t3_var1"].crop((24, 20, 40, 36)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (52, 48, 46)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    ce = emissive["vein_t3_var1"].crop((24, 20, 40, 36)).resize((128, 128), Image.NEAREST)
    be = Image.new("RGB", (128, 128), (0, 0, 0)); be.paste(ce, (0, 0), ce)
    cv.paste(be, (rx + 140, zy))
    d.text((rx + 140, zy + 130), "эмиссив = мягкие влажные блики", fill=(200, 180, 175), font=fS)
    d.text((PAD, H - 24), "64×64, бесшовная плотная сеть; иерархия сосудов, островки ткани, тёмная кровь, мягкий блик; без шума/обводки.",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"; cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins (ред.8, 12 вен + 12 эмиссивов, 64×64 cutout)",
           "# Бесшовная плотная сеть; иерархия сосудов; тёмная кровь; мягкие блики; без шума/обводки.",
           "# render_type: minecraft:cutout. Эмиссив = натуральные влажные блики (не циан).", ""]
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for tier in (1, 2, 3, 4):
            for nm in names(tier):
                for im, suf in ((textures[nm], ""), (emissive[nm], "_e")):
                    data = io.BytesIO(); im.save(data, "PNG"); bb = data.getvalue()
                    zi = zipfile.ZipInfo(prefix + nm + suf + ".png", date_time=(1980, 1, 1, 0, 0, 0))
                    zi.external_attr = 0o644 << 16; zi.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(zi, bb)
                    man.append(f"{prefix}{nm}{suf}.png  sha256={hashlib.sha256(bb).hexdigest()}")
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
            print(f"T{tier}: [{cs}] среднее {means[tier-1]*100:.1f}% (цель {COV_TARGET[tier]*100:.0f}%)")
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
