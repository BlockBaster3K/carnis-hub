#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СТУПЕНЧАТЫЙ ОВЕРЛЕЙ ЗАРАЖЕНИЯ — 10 стадий по 10% + анимация пульсации.

ЗАДАНИЕ ДИРЕКТОРА:
  «На каждые 10% заражения своя картинка, каждая последующая развивает степень
   заражения. На 1-10% первая картинка + с лёгкой прозрачностью картинка будущего
   заражения (11-20%). И так далее до 100%, где полная картина. У каждой картинки
   хоть какая-то анимация (пульсация капилляров), чтоб заражение было динамичнее».

ГЛАВНЫЙ ПРИНЦИП — ОДНА СЕТЬ, А НЕ 10 РАЗНЫХ КАРТИНОК.
  Строится единая мастер-сеть, и каждому пикселю присваивается BIRTH — момент
  прорастания. Стадия N = всё, что проросло к N/10. Отсюда бесплатно получается:
    · стадия N+1 СТРОГО содержит стадию N (проверяется гейтом, containment 100%);
    · рост выглядит как распространение инфекции, а не как смена слайдов;
    · «призрак» следующей стадии — это ровно те пиксели, что прорастут в N+1.
  Толщина/яркость сосуда зависит от его ВОЗРАСТА (age = thr - BIRTH): молодой
  сосуд тонкий и тусклый, зрелый — толстый и яркий. Это и есть «развитие».

АНИМАЦИЯ.
  Кадры 256x256 склеены в вертикальную киноплёнку 256 x (256*FRAMES).
  Пульсация — БЕГУЩАЯ ВОЛНА по сети: фаза = BIRTH*k - t, то есть импульс идёт
  от корней к капиллярам, как кровоток. Плюс лёгкое набухание толщины.
  Альфа в КАЖДОМ кадре строго 0/255 (стандарт проекта), яркость пульса — в RGB,
  потому что Java домножает текстуру на тинт.

ЧТО ТРЕБУЕТСЯ ОТ ИНТЕГРАТОРА (Артист Java не правит).
  Текущий InfectionVeinsOverlay.java рисует ОДНУ статичную текстуру и выходит
  по `if (ClientInfectionData.stage() < 2) return;` — а stage(points) даёт
  1 при points<25, 2 при <50, 3 при <90, 4 иначе. То есть ниже 25% оверлей
  НЕ РИСУЕТСЯ ВООБЩЕ, и стадии 1-2 из этого задания показать нечем.
  Нужны три правки (все в зоне Интегратора):
    1. убрать/заменить гейт stage()<2 на infectionLevel > 0;
    2. выбирать текстуру по децилю: band = clamp(ceil(inf/10), 1, 10);
    3. листать кадры: frame = (gameTime / TICKS_PER_FRAME) % FRAMES,
       blit с v = frame*256 и textureHeight = 256*FRAMES.
  ВАЖНО: ванильный .png.mcmeta здесь НЕ работает — он анимирует только спрайты
  атласа (TextureAtlasSprite), а guiGraphics.blit(ResourceLocation,...) биндит
  SimpleTexture через TextureManager. Поэтому кадры листает Java, .mcmeta не кладём.
  Точный патч — в отчёте 00-board/reports/artist_infection_stages.md.

ОБРАТНАЯ СОВМЕСТИМОСТЬ: одиночный vein_overlay.png (принятый редизайн) НЕ трогаем —
если Интегратор ещё не внёс правки, старый рендер продолжает работать как раньше.
"""
from __future__ import annotations
import math, sys, zipfile, itertools
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from infection_overlay import (  # noqa: E402
    vnoise, fbm, smoothstep, _hash, simulate, density_field,
    worley_edges, sample_seeds, TINT, TINT_DARK, W, H,
)

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
SEED = 20261130
BANDS = 10
FRAMES = 12
TICKS_PER_FRAME = 3          # 12 * 3 = 36 тиков = 1.8 с на цикл пульса
NEVER = 2.0


# ─────────────────────────── штамп с временем прорастания ───────────────────────────
def stamp3(I, HUE, BIRTH, x, y, rad, val, hue, birth):
    r = max(0.45, rad)
    x0 = max(0, int(math.floor(x - r - 1))); x1 = min(W - 1, int(math.ceil(x + r + 1)))
    y0 = max(0, int(math.floor(y - r - 1))); y1 = min(H - 1, int(math.ceil(y + r + 1)))
    if x1 < x0 or y1 < y0: return
    gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    d = np.sqrt((gx - x) ** 2 + (gy - y) ** 2)
    prof = np.clip(1.0 - (d / r) ** 1.7, 0, 1) * val
    sub = I[y0:y1 + 1, x0:x1 + 1]
    hu = HUE[y0:y1 + 1, x0:x1 + 1]
    bi = BIRTH[y0:y1 + 1, x0:x1 + 1]
    better = prof > sub
    hu[better] = hue
    bi[better] = birth
    sub[better] = prof[better]


def grow3(I, HUE, BIRTH, D, rng, x, y, ang, thick, depth, steps, hue, val, t0, tspan):
    """Сосуд растёт во времени: время прорастанияadvance вдоль ствола и вглубь ветвей."""
    wander = rng.uniform(0.10, 0.26)
    taper = rng.uniform(0.988, 0.997)
    branch_p = 0.085 + 0.038 * depth
    for i in range(steps):
        if not (1 <= x < W - 2 and 1 <= y < H - 2): break
        di = D[int(round(y)), int(round(x))]
        if di < 0.10 and depth > 0: break
        birth = t0 + tspan * (i / max(1, steps)) + 0.05 * depth
        stamp3(I, HUE, BIRTH, x, y, thick, val * (0.55 + 0.45 * di), hue, birth)
        if rng.random() < branch_p and depth < 6 and thick > 0.55:
            side = rng.choice([-1.0, 1.0])
            grow3(I, HUE, BIRTH, D, rng, x, y, ang + side * rng.uniform(0.38, 1.05),
                  thick * rng.uniform(0.55, 0.76), depth + 1,
                  int(steps * rng.uniform(0.35, 0.68)),
                  float(np.clip(hue + rng.uniform(-0.16, 0.16), 0, 1)),
                  val * rng.uniform(0.72, 0.94), birth, tspan * 0.55)
            if rng.random() < 0.18:
                stamp3(I, HUE, BIRTH, x, y, thick * rng.uniform(1.05, 1.30),
                       val * rng.uniform(0.45, 0.65), hue, birth)
        ang += rng.normal(0, wander)
        step = rng.uniform(0.75, 1.25)
        x += math.cos(ang) * step; y += math.sin(ang) * step
        thick *= taper
        if thick < 0.26: break


def build_master(seed=SEED):
    """Единая мастер-сеть + карта времени прорастания BIRTH."""
    rng = np.random.default_rng(seed)
    D = density_field(rng)
    I = np.zeros((H, W)); HUE = np.zeros((H, W))
    BIRTH = np.full((H, W), NEVER)

    # слой 1 — сосудистые деревья (самые ранние)
    n_roots = 26
    ts = np.array([(i + rng.uniform(0.12, 0.88)) / n_roots for i in range(n_roots)])
    ts = (ts + rng.uniform(0, 1)) % 1.0
    starts = rng.uniform(0.0, 0.30, n_roots)
    for t, t0 in zip(ts, starts):
        p = t * 2 * (W + H)
        if p < W: x, y, inward = p, 1.0, math.pi / 2
        elif p < W + H: x, y, inward = W - 2.0, p - W, math.pi
        elif p < 2 * W + H: x, y, inward = W - (p - W - H), H - 2.0, -math.pi / 2
        else: x, y, inward = 1.0, H - (p - 2 * W - H), 0.0
        grow3(I, HUE, BIRTH, D, rng, x, y, inward + rng.uniform(-0.75, 0.75),
              thick=rng.uniform(1.6, 2.9), depth=0, steps=int(rng.uniform(40, 92)),
              hue=float(rng.uniform(0.15, 0.95)), val=rng.uniform(0.80, 1.0),
              t0=float(t0), tspan=0.50)

    # слой 2 — капилляры: раньше там, где густо (края), позже в центре
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    s1 = sample_seeds(D, rng, 190, minsep=9.0)
    e1, _ = worley_edges(s1, warp=3.0, wsalt=201)
    web1 = np.clip(1.0 - e1 / np.maximum(0.70 + 0.55 * D, 0.2), 0, 1)
    web1 *= smoothstep(0.31, 0.58, fbm(xx * 0.07, yy * 0.07, 53))
    s2 = sample_seeds(D, rng, 430, bias=2.6, minsep=5.5)
    e2, _ = worley_edges(s2, warp=2.0, wsalt=307)
    web2 = np.clip(1.0 - e2 / np.maximum(0.50 + 0.45 * D, 0.2), 0, 1)
    web2 *= smoothstep(0.43, 0.72, fbm(xx * 0.13, yy * 0.13, 71))
    Ic = np.maximum(web1 * (0.34 + 0.30 * D), web2 * (0.25 + 0.26 * D))
    Hc = np.clip(fbm(xx * 0.045, yy * 0.045, 91) * 1.3, 0, 1)
    Bc = 0.34 + 0.52 * (1.0 - D) + 0.10 * (fbm(xx * 0.06, yy * 0.06, 137) - 0.5)

    # слой 2b — ПОЗДНЕЕ прорастание в ЦЕНТР. Поле плотности держит середину чистой
    # ради играбельности, но на 100% Директор хочет ПОЛНУЮ картину. Поэтому центр
    # получает свою сеть, рождающуюся поздно (BIRTH 0.70..1.0), причём чем ближе
    # к середине экрана, тем позже она проступает.
    rr = np.sqrt(((xx - (W - 1) / 2) / (W / 2)) ** 2
                 + ((yy - (H - 1) / 2) / (H / 2)) ** 2) / math.sqrt(2)
    cs = []; tries = 0
    while len(cs) < 300 and tries < 300 * 90:
        tries += 1
        cx = rng.uniform(0, W); cy = rng.uniform(0, H)
        if rr[int(cy), int(cx)] > 0.62: continue
        if cs:
            prev = np.asarray(cs)
            if (((prev[:, 0] - cx) ** 2 + (prev[:, 1] - cy) ** 2).min() < 36.0): continue
        cs.append((cx, cy))
    ec, _ = worley_edges(np.asarray(cs, np.float32), warp=2.5, wsalt=409)
    webc = np.clip(1.0 - ec / 0.62, 0, 1)
    webc *= smoothstep(0.30, 0.60, fbm(xx * 0.08, yy * 0.08, 173))
    Icc = webc * 0.66
    Hcc = np.clip(fbm(xx * 0.05, yy * 0.05, 199) * 1.3, 0, 1)
    Bcc = 0.58 + 0.34 * np.clip(1.0 - rr / 0.62, 0, 1)
    take = Icc > Ic
    Ic = np.where(take, Icc, Ic); Hc = np.where(take, Hcc, Hc); Bc = np.where(take, Bcc, Bc)

    # слой 3 — микрофиламенты (поздние)
    If = np.zeros((H, W)); Hf = np.zeros((H, W)); Bf = np.full((H, W), NEVER)
    for _ in range(240):
        x = rng.uniform(0, W); y = rng.uniform(0, H)
        if rng.random() > D[int(y), int(x)] ** 1.3 + 0.04: continue
        ang = rng.uniform(-math.pi, math.pi)
        thick = rng.uniform(0.30, 0.72)
        hue = float(rng.uniform(0, 1)); val = rng.uniform(0.22, 0.52)
        b0 = float(rng.uniform(0.55, 0.95))
        for _ in range(int(rng.uniform(5, 22))):
            if not (1 <= x < W - 2 and 1 <= y < H - 2): break
            di = D[int(round(y)), int(round(x))]
            if di < 0.08: break
            stamp3(If, Hf, Bf, x, y, thick, val * (0.4 + 0.6 * di), hue, b0)
            ang += rng.normal(0, 0.42)
            x += math.cos(ang); y += math.sin(ang)
            thick *= 0.97

    # объединение по máximo intensity; BIRTH/HUE берём у победившего слоя
    win_v = (I >= np.maximum(Ic, If))
    win_c = (~win_v) & (Ic >= If)
    HUE = np.where(win_v, HUE, np.where(win_c, Hc, Hf))
    BIRTH = np.where(win_v, BIRTH, np.where(win_c, Bc, Bf))
    I = np.maximum(I, np.maximum(Ic, If))
    I *= 0.86 + 0.28 * fbm(xx * 0.09, yy * 0.09, 131)
    return np.clip(I, 0, 1), HUE, np.clip(BIRTH, 0, 1), D


# ─────────────────────────── кадр одной стадии ───────────────────────────
def grown_mask(I, BIRTH, D, thr, wave=0.0):
    """Маска проросшего к моменту thr. Вынесено отдельно, чтобы калибровка порогов
    считала ровно то же, что и рендер кадра (иначе пороги уплывают)."""
    age = np.clip((thr - BIRTH) / 0.15, 0, 1)
    Ieff = I * (0.45 + 0.55 * age) * (BIRTH <= thr)
    cut = 0.26 - 0.022 * wave
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dith = _hash(xx, yy, 777)
    solid = Ieff >= cut
    stipple = ((~solid) & (Ieff > 0.06)
               & (dith < np.clip(Ieff / max(cut, .05), 0, 1) ** 1.7) & (D > 0.14))
    return solid | stipple


def calibrate(I, BIRTH, D):
    """Пороги BIRTH подбираются ПО ЦЕЛЕВОМУ ПОКРЫТИЮ, а не линейно по времени.

    Линейный thr = band/10 давал первые стадии почти пустыми (0.14%, 0.57%, 1.24%):
    распределение BIRTH неравномерно, плюс молодой сосуд тусклый и не дотягивает
    до порога толщины. Директор же хочет, чтобы каждая стадия была различима.
    Поэтому бинарным поиском находим thr, дающий заданное покрытие кадра 0.
    """
    capacity = grown_mask(I, BIRTH, D, 1.0).mean() * 100
    targets = [capacity * (0.12 + 0.88 * (i / (BANDS - 1)) ** 0.92) for i in range(BANDS)]
    thrs = []
    for tgt in targets:
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if grown_mask(I, BIRTH, D, mid).mean() * 100 < tgt: lo = mid
            else: hi = mid
        thrs.append((lo + hi) / 2)
    # строго возрастающие пороги → строгое наследование стадий
    for i in range(1, BANDS):
        thrs[i] = max(thrs[i], thrs[i - 1] + 1e-4)
    thrs[-1] = 1.0                      # на 100% — вся сеть без остатка
    return thrs


def band_frame(I, HUE, BIRTH, D, band, frame=0, with_ghost=True, thrs=None):
    thrs = thrs if thrs is not None else [b / BANDS for b in range(1, BANDS + 1)]
    thr = thrs[band - 1]
    thr_next = thrs[band] if band < BANDS else None
    age = np.clip((thr - BIRTH) / 0.15, 0, 1)
    grown = BIRTH <= thr
    Ieff = I * (0.45 + 0.55 * age) * grown

    ph = frame / FRAMES
    # бегущая волна кровотока: фаза зависит от времени прорастания → импульс
    # движется от корней к капиллярам, а не мигает всем экраном разом
    wave = np.sin(2 * math.pi * (BIRTH * 2.2 - ph))
    breath = math.sin(2 * math.pi * ph)
    cut = 0.26 - 0.022 * wave                      # лёгкое набухание толщины
    dith = _hash(np.mgrid[0:H, 0:W][1].astype(float),
                 np.mgrid[0:H, 0:W][0].astype(float), 777)
    solid = Ieff >= cut
    stipple = (~solid) & (Ieff > 0.06) & (dith < np.clip(Ieff / np.maximum(cut, .05), 0, 1) ** 1.7) & (D > 0.14)
    mask = solid | stipple

    # «призрак» будущего заражения: ровно то, что прорастёт в следующей стадии
    ghost = np.zeros((H, W), bool)
    if with_ghost and thr_next is not None:
        cand = (BIRTH > thr) & (BIRTH <= thr_next) & (I > 0.22)
        gd = _hash(np.mgrid[0:H, 0:W][1].astype(float),
                   np.mgrid[0:H, 0:W][0].astype(float), 991)
        shimmer = 0.20 + 0.07 * math.sin(2 * math.pi * (ph + 0.3))
        ghost = cand & (gd < shimmer)

    # яркость: пульс в RGB (переживает умножение на тинт Java)
    t = np.clip(Ieff ** 0.72, 0, 1)
    pulse = 1.0 + 0.20 * wave + 0.09 * breath
    t = np.clip(t * pulse, 0, 1)
    R = 44 + 211 * t
    G = 30 + 188 * t * (0.86 + 0.20 * HUE)
    B = 38 + 186 * t * (0.74 + 0.42 * HUE)
    ven = smoothstep(0.55, 1.0, HUE)
    G *= (1 - 0.16 * ven); B *= (1 + 0.10 * ven); R *= (1 - 0.07 * ven)
    rgb = np.stack([R, G, B], axis=-1)
    # призрак заметно тусклее — читается как «проступает будущее»
    rgb[ghost] *= 0.42
    out = np.zeros((H, W, 4), np.uint8)
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.where(mask | ghost, 255, 0).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), mask, ghost


# ─────────────────────────── метрики / гейты ───────────────────────────
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))


def repetition(m):
    q = [m[:128, :128], m[:128, 128:], m[128:, :128], m[128:, 128:]]
    quad = max(iou(q[i], q[j]) for i, j in itertools.combinations(range(4), 2))
    return dict(mirror_x=iou(m, m[:, ::-1]), mirror_y=iou(m, m[::-1, :]),
                rot180=iou(m, m[::-1, ::-1]), rot90=iou(m, np.rot90(m)), quad=quad)


def main():
    I, HUE, BIRTH, D = build_master()
    thrs = calibrate(I, BIRTH, D)
    outdir = ART / "textures/infection"; outdir.mkdir(parents=True, exist_ok=True)
    rows, masks, bad = [], [], []
    for band in range(1, BANDS + 1):
        strip = Image.new("RGBA", (W, H * FRAMES))
        m0 = g0 = None
        f0arr = fmid = None
        alphas = set()
        for f in range(FRAMES):
            img, m, g = band_frame(I, HUE, BIRTH, D, band, f, thrs=thrs)
            strip.paste(img, (0, f * H))
            alphas |= {int(v) for v in np.unique(np.asarray(img)[:, :, 3])}
            if f == 0:
                m0, g0 = m, g; f0arr = np.asarray(img).astype(int)
            if f == FRAMES // 2:
                fmid = np.asarray(img).astype(int)
        p = outdir / f"vein_overlay_s{band:02d}.png"
        strip.save(p)
        rep = repetition(m0)
        # гейт анимации: кадры обязаны реально различаться, иначе «пульсации» нет
        sel = (f0arr[:, :, 3] > 0) | (fmid[:, :, 3] > 0)
        anim = float(np.abs(f0arr[:, :, :3] - fmid[:, :, :3]).mean())
        anim_px = float((np.abs(f0arr[:, :, :3] - fmid[:, :, :3]).max(axis=2) > 8)[sel].mean()) if sel.any() else 0.0
        if anim < 1.0 or anim_px < 0.30:
            bad.append(f's{band:02d}: анимация слабая (dRGB {anim:.2f}, пикселей {anim_px:.0%})')
        rows.append(dict(band=band, anim=anim, anim_px=anim_px, cov=float(m0.mean()), ghost=float(g0.mean()),
                         center=float(m0[96:160, 96:160].mean()), rep=rep,
                         alphas=sorted(alphas), size=p.stat().st_size, path=p))
        masks.append(m0)
        if max(rep.values()) > 0.35: bad.append(f"s{band:02d}: повтор {max(rep.values()):.3f}")
        if sorted(alphas) != [0, 255]: bad.append(f"s{band:02d}: альфа {sorted(alphas)}")

    # гейт развития: каждая следующая стадия СОДЕРЖИТ предыдущую
    cont = []
    for a, b in zip(masks, masks[1:]):
        cont.append(float((a & b).sum() / max(1, a.sum())))
    if min(cont) < 0.999: bad.append(f"стадии не наследуются: min containment {min(cont):.4f}")
    # гейт монотонности покрытия
    covs = [r["cov"] for r in rows]
    if any(y <= x for x, y in zip(covs, covs[1:])): bad.append("покрытие не растёт монотонно")

    print(f"=== СТУПЕНЧАТЫЙ ОВЕРЛЕЙ: {BANDS} стадий x {FRAMES} кадров, {W}x{H*FRAMES} ===")
    print("стадия  диапазон   покрытие  призрак   центр   BIRTH-порог  повтор(max)  альфа      размер")
    for r in rows:
        lo, hi = (r["band"] - 1) * 10 + 1, r["band"] * 10
        print(f"  s{r['band']:02d}   {lo:3d}-{hi:3d}%   {r['cov']:7.2%}  {r['ghost']:7.2%}"
              f"  {r['center']:6.2%}      {thrs[r['band']-1]:.3f}       {max(r['rep'].values()):.3f}      {r['alphas']}  {r['size']//1024} KB")
    print(f"  наследование стадий (containment): min {min(cont):.4f} — каждая следующая содержит предыдущую")
    print(f"  анимация: dRGB {min(r['anim'] for r in rows):.2f}..{max(r['anim'] for r in rows):.2f}, "
          f"меняющихся пикселей {min(r['anim_px'] for r in rows):.0%}..{max(r['anim_px'] for r in rows):.0%}")
    print(f"  кадров всего: {BANDS*FRAMES}, цикл пульса {FRAMES*TICKS_PER_FRAME} тиков"
          f" = {FRAMES*TICKS_PER_FRAME/20:.1f} с")

    total = sum(r["size"] for r in rows)
    zp = ART / "deliverables/Carnis_InfectionStages_10x.zip"
    REL = "src/main/resources/assets/carnis/textures/misc/"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for r in rows:
            z.write(r["path"], REL + r["path"].name)
        z.writestr("MANIFEST.txt", "\n".join([
            "CARNIS - STAGED INFECTION OVERLAY (Director 2026-11-29)",
            f"{BANDS} bands x {FRAMES} frames. Each PNG is a vertical filmstrip {W}x{H*FRAMES}.",
            "Band N covers infection (N-1)*10+1 .. N*10 percent. Band N+1 strictly contains band N.",
            "Each band already contains a faint 'ghost' of the NEXT band (baked into RGB).",
            f"Animation: frame = (gameTime / {TICKS_PER_FRAME}) % {FRAMES}; blit v = frame*{H}, textureHeight = {H*FRAMES}.",
            "Alpha strictly 0/255 in every frame. Pulse brightness lives in RGB (survives Java tint).",
            "REQUIRES Java wiring by Integrator (see 00-board/reports/artist_infection_stages.md):",
            "  1) drop the stage()<2 gate (it hides the overlay below 25% infection),",
            "  2) pick texture by decile, 3) cycle filmstrip frames.",
            "Vanilla .png.mcmeta does NOT animate here: blit(ResourceLocation) binds SimpleTexture,",
            "not an atlas sprite. Hence no .mcmeta is shipped; Java must advance frames.",
            "Legacy single vein_overlay.png is left untouched for backward compatibility.",
            "", *[REL + r["path"].name for r in rows], ""]))
    print(f"  пакет {zp} ({zp.stat().st_size} B, ассеты {total//1024} KB)")
    print("ИТОГ:", "ЧИСТО" if not bad else "ЗАМЕЧАНИЯ: " + "; ".join(bad))
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
