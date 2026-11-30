#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fx_preview.py — статичные превью PARTICLES & FX SUITE.

Два листа:
  * fx_suite_sheets.png   — все спрайт-шиты с покадровой раскладкой;
  * fx_suite_inaction.png — эффекты «в действии» на тёмном фоне биома Улья
                            (имитация внутриигрового рендеринга).

Фон «в действии» собран из РЕАЛЬНЫХ текстур сдачи BIOME BLOCK SUITE, а не из
выдуманного градиента: частицы обязаны читаться на той плоти, где они и
появятся. Композитинг — обычный alpha-over, как в PARTICLE_SHEET_TRANSLUCENT.

Использование:
    .venv/bin/python 04-artist/tools/fx_preview.py
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
SRC = ART / "textures" / "particle"
BLOCKS = ART / "textures" / "block"
OUT = ART / "previews"

CYAN = (0, 255, 255)


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except OSError:
        return ImageFont.load_default()


F15, F12, F20 = font(15), font(12), font(20)

# (файл, размер кадра, кадров, масштаб)
SETS = [
    ("spore_drift", 8, 1, 13),
    ("spore_drift_fade", 8, 4, 13),
    ("acid_bubble", 16, 6, 9),
    ("caustic_pop", 16, 6, 9),
    ("synapse_spark_0", 8, 1, 13),
    ("synapse_spark_1", 8, 1, 13),
    ("synapse_spark_2", 8, 1, 13),
    ("synapse_spark_3", 8, 1, 13),
    ("bio_splatter", 8, 4, 13),
    ("psychic_shockwave", 16, 4, 9),
    ("miasma_cloud", 16, 8, 9),
]


def checker(size, q):
    im = Image.new("RGBA", (size, size), (26, 24, 30, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, size, q):
        for x in range(0, size, q):
            if (x // q + y // q) & 1:
                d.rectangle([x, y, x + q - 1, y + q - 1], fill=(35, 32, 39, 255))
    return im


def sheets():
    PAD, LW = 16, 230
    rows = []
    for name, n, frames, sc in SETS:
        im = Image.open(SRC / f"{name}.png").convert("RGBA")
        rows.append((name, im, n, frames, sc, n * sc + 42))
    W = LW + max(r[3] * (r[2] * r[4] + PAD) for r in rows) + PAD
    H = sum(r[5] for r in rows) + PAD * 2 + 46
    sh = Image.new("RGB", (W, H), (14, 12, 16))
    d = ImageDraw.Draw(sh)
    d.text((PAD, 12), "PARTICLES & FX SUITE · спрайт-шиты покадрово",
           fill=(232, 226, 230), font=F20)
    d.text((PAD, 38), "шахматка под спрайтом показывает реальную полупрозрачность",
           fill=(140, 136, 148), font=F12)
    y = PAD + 46
    for name, im, n, frames, sc, rh in rows:
        d.text((PAD, y + 4), name, fill=(232, 226, 230), font=F15)
        d.text((PAD, y + 24), f"{n}×{n} · {frames} кадр", fill=(140, 136, 148), font=F12)
        for f in range(frames):
            tw = n * sc
            fr = im.crop((0, f * n, n, (f + 1) * n)).resize((tw, tw), Image.NEAREST)
            cx = LW + f * (tw + PAD)
            cell = checker(tw, max(4, sc))
            cell.alpha_composite(fr)
            sh.paste(cell.convert("RGB"), (cx, y))
            d.text((cx + 2, y + tw + 3), str(f), fill=(120, 116, 128), font=F12)
        y += rh
    p = OUT / "fx_suite_sheets.png"
    sh.save(p)
    print(f"{p}  {sh.size}")
    return p


def hive_bg(w, h, seed=7):
    """Тёмный фон биома Улья из реальных текстур плоти сдачи."""
    rng = random.Random(seed)
    names = ["living_flesh_block", "ossified_flesh_block", "charred_flesh_block",
             "fireproof_flesh_block", "veined_soil", "porous_bone_block"]
    avail = [n for n in names if (BLOCKS / f"{n}.png").exists()]
    bg = Image.new("RGBA", (w, h), (12, 9, 12, 255))
    if avail:
        T = 64
        for y in range(0, h, T):
            for x in range(0, w, T):
                n = rng.choice(avail)
                v = rng.choice(["", "_v1", "_v2"])
                p = BLOCKS / f"{n}{v}.png"
                if not p.exists():
                    p = BLOCKS / f"{n}.png"
                bg.alpha_composite(Image.open(p).convert("RGBA"), (x, y))
    # затемнение: ночь в Улья, частицы должны быть самым ярким в кадре
    dark = Image.new("RGBA", (w, h), (6, 4, 8, 196))
    bg.alpha_composite(dark)
    return bg


def put(bg, name, frame, n, cx, cy, size, glow=False, rot=0):
    """Композитинг частицы: alpha-over, как PARTICLE_SHEET_TRANSLUCENT."""
    im = Image.open(SRC / f"{name}.png").convert("RGBA")
    fr = im.crop((0, frame * n, n, (frame + 1) * n))
    if rot:
        fr = fr.rotate(rot, resample=Image.BILINEAR, expand=False)
    fr = fr.resize((size, size), Image.BILINEAR)
    if glow:
        # имитация fullbright: частица светится сама (getLightColor 0xF000F0)
        halo = fr.resize((int(size * 1.9), int(size * 1.9)), Image.BILINEAR)
        a = halo.split()[3].point(lambda v: int(v * 0.42))
        halo.putalpha(a)
        bg.alpha_composite(halo, (int(cx - halo.width / 2), int(cy - halo.height / 2)))
    bg.alpha_composite(fr, (int(cx - size / 2), int(cy - size / 2)))


def panel(name, w, h, draw_fn, seed):
    """Одна зона биома со своим эффектом."""
    bg = hive_bg(w, h, seed=seed)
    draw_fn(bg, w, h)
    return bg


def z_spores(bg, w, h):
    rng = random.Random(3)
    for i in range(34):
        put(bg, "spore_drift_fade", i % 4, 8,
            rng.uniform(14, w - 14), rng.uniform(14, h - 14),
            rng.choice([12, 16, 20, 24]))


def z_acid(bg, w, h):
    rng = random.Random(5)
    for i in range(7):
        f = i % 4
        put(bg, "acid_bubble", f, 16, 40 + i * 48, h - 60 - f * 22, 30 + f * 6)
    for i in range(5):
        put(bg, "caustic_pop", i % 6, 16, 60 + i * 66, h - 150 - (i % 6) * 8, 30)
    for i in range(6):
        put(bg, "acid_bubble", 4 + i % 2, 16, 50 + i * 56, h - 34, 24)


def z_sparks(bg, w, h):
    rng = random.Random(9)
    for i in range(16):
        put(bg, f"synapse_spark_{i % 4}", 0, 8,
            rng.uniform(24, w - 24), rng.uniform(24, h - 24),
            rng.choice([26, 32, 40]), glow=True,
            rot=rng.choice([0, 45, 90, 135, 180, 225, 270]))


def z_splatter(bg, w, h):
    for i in range(4):
        put(bg, "bio_splatter", i, 8, 90 + i * 74, h - 110 + i * 12, 40 + i * 6)
    rng = random.Random(11)
    for i in range(8):
        put(bg, "bio_splatter", 2 + i % 2, 8,
            rng.uniform(30, w - 30), rng.uniform(h - 70, h - 20), rng.choice([24, 30]))


def z_shock(bg, w, h):
    cx, cy = w * 0.5, h * 0.52
    for f in (0, 1, 2, 3):
        put(bg, "psychic_shockwave", f, 16, cx, cy, 52 + f * 46, glow=(f < 2))


def z_miasma(bg, w, h):
    rng = random.Random(13)
    for i in range(7):
        put(bg, "miasma_cloud", i % 8, 16,
            rng.uniform(60, w - 60), rng.uniform(50, h - 50),
            rng.choice([100, 130, 160]))


ZONES = [
    ("spore_drift · споровая взвесь", z_spores, 3),
    ("acid_bubble + caustic_pop · кислота", z_acid, 5),
    ("synapse_spark · синаптические дуги (циан)", z_sparks, 9),
    ("bio_splatter · импакт плоти", z_splatter, 11),
    ("psychic_shockwave · ментальное кольцо (циан)", z_shock, 17),
    ("miasma_cloud · миазмы", z_miasma, 13),
]


def inaction():
    """Шесть подписанных зон: каждый эффект видно отдельно и в масштабе.

    Общая «батальная» каша из всех эффектов сразу не годится для приёмки:
    кольца ударной волны перекрывали дуги и всплеск, и оценить их было
    нельзя. Поэтому зоны раздельные, фон у всех — реальный тёмный Улья.
    """
    PW, PH, PAD, COLS = 380, 250, 16, 3
    rows = (len(ZONES) + COLS - 1) // COLS
    W = PAD + COLS * (PW + PAD)
    H = 92 + rows * (PH + 34 + PAD)
    sh = Image.new("RGB", (W, H), (10, 8, 11))
    d = ImageDraw.Draw(sh)
    d.text((16, 12), "FX SUITE · в действии на фоне биома Улья",
           fill=(232, 226, 230), font=F20)
    d.text((16, 40), "фон — реальные текстуры BIOME BLOCK SUITE, затемнённые до ночи; "
                     "композитинг alpha-over как в PARTICLE_SHEET_TRANSLUCENT",
           fill=(140, 136, 148), font=F12)
    d.text((16, 60), "свечение дуг и кольца — циан #00FFFF (PALETTE.md §0, "
                     "решение Директора); Р-3 в пакете не используется",
           fill=(0, 255, 255), font=F12)
    for i, (title, fn, seed) in enumerate(ZONES):
        cx = PAD + (i % COLS) * (PW + PAD)
        cy = 92 + (i // COLS) * (PH + 34 + PAD)
        d.text((cx, cy), title, fill=(226, 220, 228), font=F15)
        p = panel(title, PW, PH, fn, seed)
        sh.paste(p.convert("RGB"), (cx, cy + 22))
    p = OUT / "fx_suite_inaction.png"
    sh.save(p)
    print(f"{p}  {sh.size}")
    return p


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sheets()
    inaction()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
