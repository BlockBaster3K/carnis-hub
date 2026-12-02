#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vein_vascular_hd.py — ВАСКУЛЯРНАЯ СЕТЬ УЛЬЯ (ред.10, 64×64, бесшовная, ОТКРЫТЫЙ ФОН).

Директор отверг ред.8 (заливка) и ред.9 (апскейл маски референса — всё равно пятна).
Ред.10 рисует СОСУДЫ как авторское иерархическое дерево кривых:
  магистральный ствол (сплайн) → вторичные ветви → тонкие капилляры.
Фон МЕЖДУ сосудами остаётся открытым (грунт/плоть видны) — это и делает рисунок «венами».
Тёмная кровавая палитра, объёмный тяж, AO по кромкам, мягкий влажный блик, падающая тень.
Бинарная альфа; без шума; без мультяшной обводки; без циана; без красной подложки.

Бесшовность: магистрали соединяют краевые порты (left/right y=18,46; top/bottom x=18,46),
растеризация периодическая → тайлинг одной текстуры бесшовный. Без канонических заглушек
(они давали «палочки» на швах).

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
SEED = 14000
EDGE = 2                          # внешнее кольцо = канонические порты (идентично у всех 12)

PALETTE = np.array([
    [28, 3, 6], [48, 5, 11], [72, 8, 17], [96, 12, 24],
    [122, 17, 31], [148, 24, 40], [172, 38, 54],
], float)
AO_COL = np.array([30, 3, 7], float)
DROP_COL = np.array([40, 4, 9], float)
HL_COL = np.array([196, 60, 74], float)

# Цели покрытия: открытый фон, сосуды — тяжи, не заливка.
COV_TARGET = {1: 0.09, 2: 0.24, 3: 0.30, 4: 0.46}
TRUNK_R = {1: 0.9, 2: 1.3, 3: 1.8, 4: 2.3}
N_TRUNKS = {1: 1, 2: 2, 3: 2, 4: 3}
N_SEC = {1: 4, 2: 5, 3: 6, 4: 7}
N_CAP = {1: 2, 2: 2, 3: 3, 4: 3}

H_PORTS = (18, 46)
V_PORTS = (18, 46)


def catmull(ctrl, step=0.3):
    P = [np.array(ctrl[0], float)] + [np.array(p, float) for p in ctrl] + [np.array(ctrl[-1], float)]
    pts = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]
        L = np.linalg.norm(p3 - p0) * 1.2
        n = max(6, int(L / step))
        for s in range(n):
            t = s / n; t2 = t * t; t3 = t2 * t
            p = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                       + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            pts.append(p)
    pts.append(np.array(ctrl[-1], float))
    return np.array(pts)


def taper(pts, r0, r1):
    return np.linspace(r0, r1, len(pts))


def curve_from(start, ang, length, r0, r1, bend):
    ex = start[0] + math.cos(ang) * length
    ey = start[1] + math.sin(ang) * length
    px = -math.sin(ang); py = math.cos(ang)
    c1 = (start[0] + math.cos(ang) * length * 0.33 + px * bend * 0.4,
          start[1] + math.sin(ang) * length * 0.33 + py * bend * 0.4)
    c2 = (start[0] + math.cos(ang) * length * 0.66 + px * bend,
          start[1] + math.sin(ang) * length * 0.66 + py * bend)
    pts = catmull([start, c1, c2, (ex, ey)])
    return pts, taper(pts, r0, r1)


def raster(curves):
    dist = np.full((RES, RES), 1e9)
    rad = np.zeros((RES, RES)); sgn = np.zeros((RES, RES))
    tx = np.zeros((RES, RES)); ty = np.zeros((RES, RES))
    for pts, widths in curves:
        for k in range(len(pts) - 1):
            x0, y0 = pts[k]; x1, y1 = pts[k + 1]
            dx = x1 - x0; dy = y1 - y0
            L = math.hypot(dx, dy)
            if L < 1e-6: continue
            ux, uy = dx / L, dy / L
            w = float(widths[k])
            rr = int(math.ceil(w)) + 1
            cx = int(round(x0)); cy = int(round(y0))
            for oy in range(-rr, rr + 1):
                for ox in range(-rr, rr + 1):
                    px = (cx + ox) % RES; py = (cy + oy) % RES
                    d = math.hypot(ox, oy)
                    if d < w and d < dist[py, px]:
                        dist[py, px] = d; rad[py, px] = w
                        perp = ox * (-uy) + oy * ux
                        sgn[py, px] = max(-1.0, min(1.0, perp / max(w, 0.35)))
                        tx[py, px] = ux; ty[py, px] = uy
    inside = (dist < rad) & (rad > 0)
    return inside, dist, rad, sgn, tx, ty


def shade(inside, dist, rad, sgn, tx, ty):
    nz = np.sqrt(np.clip(1 - sgn * sgn, 0, 1))
    nx = -ty * sgn; ny = tx * sgn
    ndotl = nx * (-0.48) + ny * (-0.58) + nz * 0.66
    diff = np.clip(0.28 + 0.72 * np.clip(ndotl, 0, 1), 0, 1)
    f = diff * (len(PALETTE) - 1)
    i = np.minimum(f.astype(int), len(PALETTE) - 2)
    frac = (f - i)[..., None]
    rgb = PALETTE[i] * (1 - frac) + PALETTE[i + 1] * frac
    ao = np.clip((np.abs(sgn) - 0.70) / 0.30, 0, 1)
    rgb = rgb * (1 - ao[..., None] * 0.4) + AO_COL * ao[..., None] * 0.4
    hl = inside & (rad > 0.8) & (sgn < -0.12) & (sgn > -0.48) & (nz > 0.8) & (diff > 0.72)
    rgb[hl] = rgb[hl] * 0.65 + HL_COL * 0.35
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
    return Image.fromarray(img, "RGBA"), Image.fromarray(e, "RGBA"), float(alpha.mean())


def canonical_stubs():
    curves = []
    for y in H_PORTS:
        pts = np.array([(x, y + 0.5 * math.sin(x / 4 * math.pi)) for x in range(5)])
        curves.append((pts, np.linspace(1.0, 0.8, len(pts))))
        pts = np.array([(RES - 1 - x, y + 0.5 * math.sin(x / 4 * math.pi)) for x in range(5)])
        curves.append((pts, np.linspace(1.0, 0.8, len(pts))))
    for x in V_PORTS:
        pts = np.array([(x + 0.5 * math.sin(y / 4 * math.pi), y) for y in range(5)])
        curves.append((pts, np.linspace(1.0, 0.8, len(pts))))
        pts = np.array([(x + 0.5 * math.sin(y / 4 * math.pi), RES - 1 - y) for y in range(5)])
        curves.append((pts, np.linspace(1.0, 0.8, len(pts))))
    return curves


_CANON_EDGE = None


def canon_edge():
    global _CANON_EDGE
    if _CANON_EDGE is None:
        inside, dist, rad, sgn, tx, ty = raster(canonical_stubs())
        _CANON_EDGE = shade(inside, dist, rad, sgn, tx, ty)[:2]
    return _CANON_EDGE


def _apply_edge_ring(img, e):
    ci, ce = canon_edge()
    ca = np.asarray(ci); ea = np.asarray(ce)
    ia = np.asarray(img).copy(); eaa = np.asarray(e).copy()
    ring = np.zeros((RES, RES), bool)
    ring[:EDGE, :] = True; ring[-EDGE:, :] = True
    ring[:, :EDGE] = True; ring[:, -EDGE:] = True
    ia[ring] = ca[ring]; eaa[ring] = ea[ring]
    return Image.fromarray(ia, "RGBA"), Image.fromarray(eaa, "RGBA")


ALL_ROUTES = [
    [(0, 18), (16, 22), (32, 14), (48, 24), (64, 18)],
    [(0, 46), (16, 42), (32, 50), (48, 40), (64, 46)],
    [(18, 0), (22, 16), (14, 32), (24, 48), (18, 64)],
    [(46, 0), (42, 16), (50, 32), (40, 48), (46, 64)],
    [(0, 18), (16, 10), (32, 26), (48, 12), (64, 18)],
    [(18, 0), (10, 16), (26, 32), (12, 48), (18, 64)],
]


def build_texture(tier, var):
    rng = np.random.default_rng(SEED + tier * 1009 + var * 7919)
    curves = []
    trunk_r = TRUNK_R[tier]
    idxs = [(var - 1) % len(ALL_ROUTES), (var + 1) % len(ALL_ROUTES), (var + 3) % len(ALL_ROUTES)]
    trunk_data = []
    for k in range(N_TRUNKS[tier]):
        ctrl = ALL_ROUTES[idxs[k]]
        ctrl = [ctrl[0]] + [(x + rng.uniform(-3, 3), y + rng.uniform(-3, 3)) for x, y in ctrl[1:-1]] + [ctrl[-1]]
        pts = catmull(ctrl)
        w = taper(pts, trunk_r, trunk_r * 0.8)
        curves.append((pts, w)); trunk_data.append((pts, w))
    sec_data = []
    for pts, w in trunk_data:
        n = len(pts)
        for b in range(N_SEC[tier]):
            frac = (b + 1) / (N_SEC[tier] + 1)
            idx = int(frac * (n - 1))
            x, y = pts[idx]
            j = min(n - 1, idx + 1); i = max(0, idx - 1)
            txv = pts[j][0] - pts[i][0]; tyv = pts[j][1] - pts[i][1]
            L = math.hypot(txv, tyv) or 1
            ang = math.atan2(tyv, txv)
            side = 1 if b % 2 == 0 else -1
            ang += side * rng.uniform(0.6, 1.0)
            length = rng.uniform(12, 18)
            r0 = w[idx] * 0.55; r1 = max(0.4, r0 * 0.4)
            bend = rng.uniform(-0.3, 0.3) * length
            bp, bw = curve_from((x, y), ang, length, r0, r1, bend)
            bp[:, 0] = np.clip(bp[:, 0], 2, 62); bp[:, 1] = np.clip(bp[:, 1], 2, 62)
            curves.append((bp, bw)); sec_data.append((bp, bw))
    for bp, bw in sec_data:
        n = len(bp)
        for c in range(N_CAP[tier]):
            frac = (c + 1) / (N_CAP[tier] + 1)
            idx = int(frac * (n - 1))
            x, y = bp[idx]
            j = min(n - 1, idx + 1); i = max(0, idx - 1)
            txv = bp[j][0] - bp[i][0]; tyv = bp[j][1] - bp[i][1]
            L = math.hypot(txv, tyv) or 1
            ang = math.atan2(tyv, txv)
            side = 1 if c % 2 == 0 else -1
            ang += side * rng.uniform(0.5, 0.9)
            length = rng.uniform(6, 11)
            bend = rng.uniform(-0.25, 0.25) * length
            cp, cw = curve_from((x, y), ang, length, 0.45, 0.3, bend)
            cp[:, 0] = np.clip(cp[:, 0], 2, 62); cp[:, 1] = np.clip(cp[:, 1], 2, 62)
            curves.append((cp, cw))
    inside, dist, rad, sgn, tx, ty = raster(curves)
    img, e, cov = shade(inside, dist, rad, sgn, tx, ty)
    return img, e, e.copy(), cov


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
            op = a[:, :, 3] > 0
            cols = a[:, :, :3][op].astype(int)
            bad = ((cols[:, 1] > cols[:, 0] * 0.6) | (cols[:, 2] > cols[:, 0] * 0.65)).sum()
            if bad > 0: problems.append(f"{nm}: {bad}px вне кровавой семьи")
            tc.append(float(op.mean()))
        covs[tier] = tc
    means = [np.mean(covs[t]) for t in (1, 2, 3, 4)]
    for i in range(3):
        if means[i] >= means[i + 1]: problems.append(f"градация не растёт T{i+1}>=T{i+2}")
    for t in (1, 2, 3, 4):
        if abs(means[t - 1] - COV_TARGET[t]) > 0.05:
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
    bg = Image.new("RGB", (size, size), (134, 96, 67))
    s = size // 3
    small = im.resize((s, s), Image.NEAREST)
    for y in range(3):
        for x in range(3): bg.paste(small, (x * s, y * s), small)
    return bg


def build_dashboard(textures, emissive, glows, covs, means):
    S = 128; PAD = 12; HEAD = 46
    fT, fL, fS = _font(21), _font(14), _font(12)
    gridW = 3 * (S + PAD) + PAD
    title = "ВАСКУЛЯРНАЯ СЕТЬ · ред.10 · 64×64 · сосудистое дерево · открытый фон"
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
    d.text((rx + 400, HEAD - 2), "ТАЙЛИНГ 3×3 · T3 var1 (бесшовно)", fill=(235, 220, 215), font=fL)
    a = _tile_on(_host("dirt", 384), "vein_t3_var1", textures, 384)
    b = _tile3(textures["vein_t3_var1"], 384)
    cv.paste(a, (rx, HEAD + 18)); cv.paste(b, (rx + 400, HEAD + 18))
    fy = HEAD + 18 + 384 + 26
    d.text((rx, fy - 18), "НА 3 ФОНАХ (T3 var1): камень · земля · плоть", fill=(235, 220, 215), font=fL)
    for i, hk in enumerate(("stone", "dirt", "flesh")):
        bg = _tile_on(_host(hk, 150), "vein_t3_var1", textures, 150)
        cv.paste(bg, (rx + i * 158, fy)); d.text((rx + i * 158, fy + 152), hk, fill=(200, 180, 175), font=fS)
    zy = fy + 196
    d.text((rx, zy - 18), "ЗУМ 800% · тяж+AO+блик+падающая тень", fill=(235, 220, 215), font=fL)
    crop = textures["vein_t3_var1"].crop((24, 20, 40, 36)).resize((128, 128), Image.NEAREST)
    bg = Image.new("RGB", (128, 128), (52, 48, 46)); bg.paste(crop, (0, 0), crop)
    cv.paste(bg, (rx, zy))
    ce = emissive["vein_t3_var1"].crop((24, 20, 40, 36)).resize((128, 128), Image.NEAREST)
    be = Image.new("RGB", (128, 128), (0, 0, 0)); be.paste(ce, (0, 0), ce)
    cv.paste(be, (rx + 140, zy))
    d.text((rx + 140, zy + 130), "эмиссив = мягкие влажные блики", fill=(200, 180, 175), font=fS)
    d.text((PAD, H - 24), "64×64; авторское сосудистое дерево (ствол→ветви→капилляры); открытый фон; тёмная кровь, объём, блик; без заливки/шума/обводки.",
           fill=(190, 170, 165), font=fS)
    PREV.mkdir(parents=True, exist_ok=True)
    out = PREV / "vein_vascular_dashboard.png"; cv.save(out)
    return out


def pack(textures, emissive):
    DEL.mkdir(parents=True, exist_ok=True)
    dest = DEL / "Carnis_VascularVeins_HD.zip"
    prefix = "src/main/resources/assets/carnis/textures/block/"
    man = ["# MANIFEST — Carnis Vascular Veins (ред.10, 12 вен + 12 эмиссивов, 64×64 cutout)",
           "# Авторское сосудистое дерево: ствол→ветви→капилляры; открытый фон; тёмная кровь; блик.",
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
