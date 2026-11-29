#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОВЕРЛЕЙ ЗАРАЖЕНИЯ НА ЭКРАНЕ (vein_overlay) — переработка по запросу Директора.

Директор: «Старые вены выглядят ужасно… пусть вены не будут повторяться собой,
чтоб по-разному выглядело, словно всякие капилляры по экрану идут».

ДИАГНОЗ СТАРОГО АССЕТА (01-coder/3.7.3/.../textures/misc/vein_overlay.png):
  · поворот 180° IoU = 0.999, зеркало X/Y IoU = 0.873 → ОДИН мотив, растиражированный 4×;
  · все вены одной толщины, нет иерархии сосуд → капилляр;
  · центр 64×64 пуст на 100% (чёрная дыра), края 40.7%;
  · всего 7 цветов, альфа полутоновая (95..175) — нарушает стандарт проекта 0/255.

КОНТРАКТ РЕНДЕРА (client/gui/InfectionVeinsOverlay.java, читать до правки):
  · путь `carnis:textures/misc/vein_overlay.png`, TEXTURE_SIZE = 256 (хардкод);
  · blit(0,0,screenW,screenH, u0=0,v0=0, 256,256, 256,256) — ОДНА растяжка на весь экран,
    без тайлинга. Значит «повтор» лечится только внутри самой картинки;
  · 1-й проход: setShaderColor(1.0, 0.52, 0.60, a) — текстура УМНОЖАЕТСЯ на розовый тинт,
    a = infection/100 * pulse(0.72..1.0) * configIntensity;
  · 2-й проход при infection >= 70: setShaderColor(0.28, 0.018, 0.032, a2) — та же маска
    домножается тёмно-красным (виньетка тяжёлой стадии);
  · стадия < 2 — оверлей не рисуется.
  Отсюда: яркость сосуда задаём в RGB (после умножения на тинт даёт нужный градиент),
  а НЕ в альфе. Альфа строго 0/255 по стандарту проекта; мягкие затухания — дизеринг.

НОВЫЙ ДИЗАЙН — три независимых процедурных слоя, ничего не штампуется и не зеркалится:
  1. Сосудистые деревья: 26 корней, стратифицированных по периметру (сектор фиксирован,
     точка внутри сектора случайна) — обход всего экрана без равной сетки и симметрии;
     рекурсивное ветвление со случайным блужданием, истончение дочерних ветвей
     (каждый сосуд уникален: свой угол, толщина, длина, оттенок);
  2. Капиллярная сеть: два слоя Worley-диаграммы (F2−F1 → границы клеток), лёгкая
     деформация координат шумом — органическая паутина капилляров разного масштаба;
  3. Микрофиламенты: короткие случайные кривые + дизеринг-затухание.
  Плотность — асимметричное поле: гуще к краям, центр играбелен, плюс 4 случайных
  «языка» прорастания внутрь, чтобы не было симметричного кольца.

ГРАБЛИ НАСТРОЙКИ (проверено прогонами, не повторять):
  · fbm НЕ домножать на 0.5 — иначе smoothstep-пороги глушат всю капиллярную сеть;
  · равномерно-случайные корни дают перекос покрытия (лево/верх густо) → стратификация;
  · warp > ~5 складывает отображение координат → залитые «мазки» вместо линий. Держать 2…3;
  · без минимального разноса семян (Poisson-disk minsep) вырожденные мелкие клетки
    заливаются сетью целиком → плоские треугольные пятна. minsep 9.0 / 5.5;
  · относительная толщина границы (e1/f1) НЕ работает лучше абсолютной — те же пятна;
  · метрики повтора РАСТУТ вместе с покрытием (10%→IoU 0.05, 34%→IoU 0.26).
    Порог скрипта 0.35: не уплотнять сеть ради «богаче», держать покрытие ~17%.
"""
from __future__ import annotations
import json, math, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
NAME = "vein_overlay"; W = H = 256
SEED = 20261129
TINT = np.array([1.0, 0.52, 0.60])          # 1-й проход Java
TINT_DARK = np.array([0.28, 0.018, 0.032])  # 2-й проход (infection >= 70)


# ─────────────────────────── шум ───────────────────────────
def _hash(x, y, s):
    n = np.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453
    return n - np.floor(n)


def _smooth(t): return t * t * (3 - 2 * t)


def vnoise(x, y, s=0):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = _smooth(x - xi), _smooth(y - yi)
    a = _hash(xi, yi, s); b = _hash(xi + 1, yi, s)
    c = _hash(xi, yi + 1, s); d = _hash(xi + 1, yi + 1, s)
    return (a * (1 - xf) + b * xf) * (1 - yf) + (c * (1 - xf) + d * xf) * yf


def fbm(x, y, s=0, oct=4):
    v = np.zeros_like(x, dtype=float); amp = 0.5; f = 1.0
    for i in range(oct):
        v += amp * vnoise(x * f, y * f, s + i * 17)
        amp *= 0.5; f *= 2.0
    return v / (1 - 2 ** -oct)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ─────────────────────────── поле плотности ───────────────────────────
def density_field(rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    nx = (xx - (W - 1) / 2) / (W / 2); ny = (yy - (H - 1) / 2) / (H / 2)
    r = np.sqrt(nx * nx + ny * ny) / math.sqrt(2)          # 0 центр → 1 угол
    base = smoothstep(0.32, 0.93, r)
    irr = (fbm(xx * 0.035, yy * 0.035, 11) - 0.5) * 0.62   # нерегулярность края
    ang = np.arctan2(ny, nx)
    lobes = np.zeros_like(r)
    # 4 случайных «языка» прорастания внутрь — ломают симметричное кольцо
    for _ in range(4):
        a0 = rng.uniform(-math.pi, math.pi)
        width = rng.uniform(0.22, 0.55)
        reach = rng.uniform(0.30, 0.62)
        da = np.abs(np.arctan2(np.sin(ang - a0), np.cos(ang - a0)))
        bump = np.exp(-(da / width) ** 2) * np.exp(-((r - reach * 0.5) / reach) ** 2)
        lobes += bump * rng.uniform(0.42, 0.78)
    D = np.clip(base + irr + lobes, 0, 1)
    D *= smoothstep(0.10, 0.32, r + 0.12 * (fbm(xx * 0.05, yy * 0.05, 31) - 0.5))
    return D


# ─────────────────────────── слой 1: сосудистые деревья ───────────────────────────
def stamp(I, HUE, x, y, rad, val, hue):
    """Мягкий диск сосуда; яркость пишем в I, оттенок — в HUE."""
    r = max(0.45, rad)
    x0 = max(0, int(math.floor(x - r - 1))); x1 = min(W - 1, int(math.ceil(x + r + 1)))
    y0 = max(0, int(math.floor(y - r - 1))); y1 = min(H - 1, int(math.ceil(y + r + 1)))
    if x1 < x0 or y1 < y0: return
    gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    d = np.sqrt((gx - x) ** 2 + (gy - y) ** 2)
    prof = np.clip(1.0 - (d / r) ** 1.7, 0, 1) * val
    sub = I[y0:y1 + 1, x0:x1 + 1]
    hu = HUE[y0:y1 + 1, x0:x1 + 1]
    better = prof > sub
    hu[better] = hue
    sub[better] = prof[better]


def grow(I, HUE, D, rng, x, y, ang, thick, depth, steps, hue, val):
    """Рекурсивный сосуд: блуждание, ветвление, истончение. Каждый экземпляр уникален."""
    wander = rng.uniform(0.10, 0.26)
    taper = rng.uniform(0.988, 0.997)
    branch_p = 0.085 + 0.038 * depth
    for _ in range(steps):
        if not (1 <= x < W - 2 and 1 <= y < H - 2): break
        di = D[int(round(y)), int(round(x))]
        if di < 0.10 and depth > 0: break
        stamp(I, HUE, x, y, thick, val * (0.55 + 0.45 * di), hue)
        if rng.random() < branch_p and depth < 6 and thick > 0.55:
            side = rng.choice([-1.0, 1.0])
            grow(I, HUE, D, rng, x, y, ang + side * rng.uniform(0.38, 1.05),
                 thick * rng.uniform(0.55, 0.76), depth + 1,
                 int(steps * rng.uniform(0.35, 0.68)),
                 float(np.clip(hue + rng.uniform(-0.16, 0.16), 0, 1)),
                 val * rng.uniform(0.72, 0.94))
            if rng.random() < 0.18:  # узел-утолщение на развилке
                stamp(I, HUE, x, y, thick * rng.uniform(1.05, 1.30),
                      val * rng.uniform(0.45, 0.65), hue)
        ang += rng.normal(0, wander)
        step = rng.uniform(0.75, 1.25)
        x += math.cos(ang) * step; y += math.sin(ang) * step
        thick *= taper
        if thick < 0.26: break


def vascular_layer(D, rng):
    I = np.zeros((H, W)); HUE = np.zeros((H, W))
    n_roots = 26
    # стратификация по периметру: каждый сектор получает корень, но позиция внутри
    # сектора случайна → обход всего экрана без равной сетки и без симметрии
    ts = np.array([(i + rng.uniform(0.12, 0.88)) / n_roots for i in range(n_roots)])
    ts = (ts + rng.uniform(0, 1)) % 1.0
    for t in ts:
        p = t * 2 * (W + H)
        if p < W: x, y, inward = p, 1.0, math.pi / 2
        elif p < W + H: x, y, inward = W - 2.0, p - W, math.pi
        elif p < 2 * W + H: x, y, inward = W - (p - W - H), H - 2.0, -math.pi / 2
        else: x, y, inward = 1.0, H - (p - 2 * W - H), 0.0
        ang = inward + rng.uniform(-0.75, 0.75)
        grow(I, HUE, D, rng, x, y, ang,
             thick=rng.uniform(1.6, 2.9), depth=0,
             steps=int(rng.uniform(40, 92)),
             hue=float(rng.uniform(0.15, 0.95)), val=rng.uniform(0.80, 1.0))
    return I, HUE


# ─────────────────────────── слой 2: капиллярная сеть (Worley) ───────────────────────────
def worley_edges(seeds, chunk=8192, warp=0.0, wsalt=0):
    """F2 − F1: около 0 на границах клеток → сеть капилляров.
    warp>0 — деформация координат шумом: клетки перестают быть правильными полигонами."""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    qx = xx + warp * (fbm(xx * 0.045, yy * 0.045, wsalt) - 0.5) * 2
    qy = yy + warp * (fbm(xx * 0.045, yy * 0.045, wsalt + 40) - 0.5) * 2
    pts = np.stack([qx.ravel(), qy.ravel()], axis=1).astype(np.float32)
    f1 = np.full(len(pts), 1e9, np.float32); f2 = np.full(len(pts), 1e9, np.float32)
    for s in range(0, len(pts), chunk):
        p = pts[s:s + chunk]
        d = np.sqrt(((p[:, None, :] - seeds[None, :, :]) ** 2).sum(-1))
        part = np.partition(d, 1, axis=1)
        f1[s:s + len(p)] = part[:, 0]; f2[s:s + len(p)] = part[:, 1]
    return (f2 - f1).reshape(H, W), f1.reshape(H, W)


def sample_seeds(D, rng, n, bias=1.6, minsep=7.0):
    """Poisson-disk-подобная выборка: минимальный разнос семян не даёт вырожденных
    мелких клеток, в которых капиллярная сеть иначе заливает клетку целиком."""
    out = []
    tries = 0
    while len(out) < n and tries < n * 90:
        tries += 1
        x = rng.uniform(0, W); y = rng.uniform(0, H)
        d = D[int(y), int(x)]
        if rng.random() >= (0.06 + d ** bias): continue
        if out:
            prev = np.asarray(out)
            if (((prev[:, 0] - x) ** 2 + (prev[:, 1] - y) ** 2).min() < minsep ** 2): continue
        out.append((x, y))
    return np.asarray(out, np.float32)


def capillary_layer(D, rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    # средний масштаб капилляров
    s1 = sample_seeds(D, rng, 190, minsep=9.0)
    e1, r1 = worley_edges(s1, warp=3.0, wsalt=201)
    thr1 = 0.70 + 0.55 * D
    web1 = np.clip(1.0 - e1 / np.maximum(thr1, 0.2), 0, 1)
    web1 *= smoothstep(0.31, 0.58, fbm(xx * 0.07, yy * 0.07, 53))
    # мельчайший масштаб — только там, где густо
    s2 = sample_seeds(D, rng, 430, bias=2.6, minsep=5.5)
    e2, r2 = worley_edges(s2, warp=2.0, wsalt=307)
    thr2 = 0.50 + 0.45 * D
    web2 = np.clip(1.0 - e2 / np.maximum(thr2, 0.2), 0, 1)
    web2 *= smoothstep(0.43, 0.72, fbm(xx * 0.13, yy * 0.13, 71))
    I = np.maximum(web1 * (0.34 + 0.30 * D), web2 * (0.25 + 0.26 * D))
    HUE = np.clip(fbm(xx * 0.045, yy * 0.045, 91) * 1.3, 0, 1)
    return I, HUE


# ─────────────────────────── слой 3: микрофиламенты ───────────────────────────
def filament_layer(D, rng):
    I = np.zeros((H, W)); HUE = np.zeros((H, W))
    for _ in range(240):
        x = rng.uniform(0, W); y = rng.uniform(0, H)
        if rng.random() > D[int(y), int(x)] ** 1.3 + 0.04: continue
        ang = rng.uniform(-math.pi, math.pi)
        thick = rng.uniform(0.30, 0.72)
        hue = float(rng.uniform(0, 1)); val = rng.uniform(0.22, 0.52)
        for _ in range(int(rng.uniform(5, 22))):
            if not (1 <= x < W - 2 and 1 <= y < H - 2): break
            di = D[int(round(y)), int(round(x))]
            if di < 0.08: break
            stamp(I, HUE, x, y, thick, val * (0.4 + 0.6 * di), hue)
            ang += rng.normal(0, 0.42)
            x += math.cos(ang); y += math.sin(ang)
            thick *= 0.97
    return I, HUE


# ─────────────────────────── сборка текстуры ───────────────────────────
def build(seed=SEED, size=W):
    rng = np.random.default_rng(seed)
    D = density_field(rng)
    Iv, Hv = vascular_layer(D, rng)
    Ic, Hc = capillary_layer(D, rng)
    If, Hf = filament_layer(D, rng)
    # объединение: сосуд главный, капилляры и филаменты дополняют
    I = np.maximum(Iv, np.maximum(Ic, If))
    HUE = np.where(Iv >= np.maximum(Ic, If), Hv, np.where(Ic >= If, Hc, Hf))
    I = np.clip(I, 0, 1)
    # лёгкая виньетка-неряшливость по краю, чтобы вход сосудов не был ровной рамкой
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    I *= 0.86 + 0.28 * fbm(xx * 0.09, yy * 0.09, 131)
    I = np.clip(I, 0, 1)

    # ── бинарная альфа + стохастический дизеринг на затуханиях (стандарт 0/255)
    dith = _hash(xx, yy, 777)
    solid = I >= 0.26
    stipple = (~solid) & (I > 0.06) & (dith < (I / 0.26) ** 1.7) & (D > 0.14)
    mask = solid | stipple

    # ── RGB: яркость = выраженность сосуда; оттенок = артериальный↔венозный.
    # Подобрано ПОД умножение на розовый тинт Java (1.0, 0.52, 0.60).
    t = np.clip(I ** 0.72, 0, 1)
    R = 44 + 211 * t
    G = 30 + 188 * t * (0.86 + 0.20 * HUE)
    B = 38 + 186 * t * (0.74 + 0.42 * HUE)
    # венозные участки чуть холоднее/темнее, артериальные — ярче и алее
    ven = smoothstep(0.55, 1.0, HUE)
    G *= (1 - 0.16 * ven); B *= (1 + 0.10 * ven); R *= (1 - 0.07 * ven)
    rgb = np.stack([R, G, B], axis=-1)
    rgb = np.clip(rgb, 0, 255)
    out = np.zeros((H, W, 4), np.uint8)
    out[:, :, :3] = rgb.astype(np.uint8)
    out[:, :, 3] = np.where(mask, 255, 0).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), I, D, mask


# ─────────────────────────── метрики ───────────────────────────
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))


def metrics(mask, I):
    m = mask
    q = [m[:128, :128], m[:128, 128:], m[128:, :128], m[128:, 128:]]
    import itertools
    quad = [iou(q[i], q[j]) for i, j in itertools.combinations(range(4), 2)]
    cen = float(m[96:160, 96:160].mean())
    return dict(coverage=float(m.mean()),
                mirror_x=iou(m, m[:, ::-1]), mirror_y=iou(m, m[::-1, :]),
                rot180=iou(m, m[::-1, ::-1]), rot90=iou(m, np.rot90(m)),
                quad_max_iou=max(quad), center_coverage=cen,
                edge_coverage=float((m[:32, :].mean() + m[-32:, :].mean()) / 2),
                alpha_values=sorted({int(v) for v in np.unique(mask)}),
                intensity_levels=int(len(np.unique(np.round(I[mask], 2)))))


def simulate(tex, alpha, dark=0.0):
    """Как это выглядит в игре: умножение на тинт Java + альфа стадии."""
    a = np.asarray(tex).astype(float)
    base = a.copy(); base[:, :, :3] *= TINT; base[:, :, 3] *= alpha
    out = Image.new("RGBA", tex.size, (0, 0, 0, 0)); out.alpha_composite(Image.fromarray(np.clip(base, 0, 255).astype("uint8"), "RGBA"))
    if dark > 0:
        d = a.copy(); d[:, :, :3] *= TINT_DARK; d[:, :, 3] *= dark
        out.alpha_composite(Image.fromarray(np.clip(d, 0, 255).astype("uint8"), "RGBA"))
    return out


def main():
    tex, I, D, mask = build()
    (ART / "textures").mkdir(exist_ok=True)
    tex.save(ART / f"textures/{NAME}.png")
    mt = metrics(mask, I)
    cols = {tuple(int(v) for v in p) for p in np.asarray(tex)[mask]}
    print(f"=== {NAME} {tex.size} ===")
    print(f"  покрытие {mt['coverage']:.1%} | центр {mt['center_coverage']:.2%} | края {mt['edge_coverage']:.1%}")
    print(f"  ПОВТОР: зеркало X {mt['mirror_x']:.3f}, Y {mt['mirror_y']:.3f}, "
          f"180° {mt['rot180']:.3f}, 90° {mt['rot90']:.3f}, квадранты max {mt['quad_max_iou']:.3f}")
    print(f"  альфа {sorted({int(v) for v in np.unique(np.asarray(tex)[:,:,3])})} | цветов RGB {len(cols)}")
    print(f"  градаций яркости сосудов {mt['intensity_levels']}")
    # пакет сдачи (drop-in, layout принятых ZIP)
    zp = ART / "deliverables/Carnis_InfectionOverlay_Revamp.zip"
    REL = "src/main/resources/assets/carnis/textures/misc/"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(ART / f"textures/{NAME}.png", REL + f"{NAME}.png")
        z.writestr("MANIFEST.txt", "\n".join([
            "CARNIS — INFECTION SCREEN OVERLAY REVAMP (Director 2026-11-29)",
            "Drop-in replacement: assets/carnis/textures/misc/vein_overlay.png (256x256, RGBA).",
            "Contract unchanged: InfectionVeinsOverlay.java TEXTURE_SIZE=256, single full-screen blit,",
            "shader tint (1.0,0.52,0.60) pass 1 + (0.28,0.018,0.032) pass 2 at infection>=70. NO Java change.",
            "Old asset: one motif mirrored 4x (rot180 IoU 0.999, mirror 0.873), uniform line width,",
            "empty center, 7 colours, intermediate alpha 95..175 (violated project 0/255 standard).",
            "New: procedural vascular trees + two Worley capillary beds + microfilaments.",
            "No stamping/mirroring/tiling; binary alpha 0/255 with stochastic dither fade;",
            "vessel prominence encoded in RGB (survives the shader multiply).",
            f"Metrics: coverage {mt['coverage']:.1%}, mirror_x {mt['mirror_x']:.3f}, "
            f"rot180 {mt['rot180']:.3f}, quad_max_iou {mt['quad_max_iou']:.3f}.",
            "", REL + f"{NAME}.png", ""]))
    print(f"  пакет {zp} ({zp.stat().st_size} B)")
    bad = (mt["mirror_x"] > 0.35 or mt["mirror_y"] > 0.35 or mt["rot180"] > 0.35
           or mt["rot90"] > 0.35 or mt["quad_max_iou"] > 0.35
           or sorted({int(v) for v in np.unique(np.asarray(tex)[:, :, 3])}) not in ([0, 255],))
    print("ИТОГ:", "ЧИСТО (повторов нет, альфа 0/255)" if not bad else "ЗАМЕЧАНИЯ")
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
