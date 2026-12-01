#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quadrant_contact_sheets.py — приёмочные листы HD-ревизии (128²).

  quadrant_variants.png          — 4 семьи × 3 варианта крупно (одна «опера»).
  quadrant_seamless_rotation.png — тайлинг 4×4 со СЛУЧАЙНЫМ поворотом/отражением/
                                   вариантом в каждой клетке (швов быть не должно).
  matrix_hd_tiling.png           — 5 MATRIX-блоков: камень/кость/почва/листва —
                                   случайные повороты; БРЕВНО — только сдвиг
                                   (направленное низ→верх, исключение Директора).
Запуск: .venv/bin/python 04-artist/tools/quadrant_contact_sheets.py
"""
from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
SRC = ART / "textures" / "block"
OUT = ART / "previews"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG = (18, 12, 14)
FAMS = [("living_flesh_block", "Живая плоть"), ("ossified_flesh_block", "Окостенелая"),
        ("fireproof_flesh_block", "Огнеупорная"), ("charred_flesh_block", "Обугленная")]
MATRIX = [("calcified_stone", "Окаменевшая порода", True),
          ("porous_bone_block", "Пористый костный блок", True),
          ("veined_soil", "Оскверненная земля", True),
          ("spore_membrane_leaves", "Споровая крона", True),
          ("necrotic_log_side", "Некротическая древесина (бок)", False),
          ("necrotic_log_top", "Спил (торец)", True)]


def font(sz):
    try:
        return ImageFont.truetype(FONTB, sz)
    except OSError:
        return ImageFont.load_default()


def tile(base, v):
    suf = ("", "_v1", "_v2")[v % 3]
    im = Image.open(SRC / f"{base}{suf}.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, (10, 8, 9, 255))
    bg.alpha_composite(im)
    return bg.convert("RGB")


def variants_sheet():
    sc = 2
    ts = Image.open(SRC / "living_flesh_block.png").size[0]
    cell = ts * sc
    pad, lab = 16, 30
    W = 3 * cell + 4 * pad
    H = 4 * (cell + lab) + 5 * pad + 40
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((pad, 10), "Квадрант плоти HD 128² — варианты одной «оперы» "
            "(чёткость/тон едины, различие — рисунок/плотность)", font=font(17),
            fill=(235, 225, 220))
    for i, (base, ru) in enumerate(FAMS):
        y = 40 + pad + i * (cell + lab + pad)
        dr.text((pad, y), f"{ru} — канон / v1 / v2", font=font(15), fill=(225, 205, 200))
        for v in range(3):
            im.paste(tile(base, v).resize((cell, cell), Image.NEAREST),
                     (pad + v * (cell + pad), y + lab))
    p = OUT / "quadrant_variants.png"
    im.save(p)
    print(f"{p}  {im.size}")


def tiling_panel(base, n, cell, rng, rotate=True):
    panel = Image.new("RGB", (n * cell, n * cell))
    for by in range(n):
        for bx in range(n):
            t = tile(base, rng.randrange(3)).resize((cell, cell), Image.NEAREST)
            if rotate:
                t = t.rotate(90 * rng.randrange(4))
                if rng.randrange(2):
                    t = t.transpose(Image.FLIP_LEFT_RIGHT)
            panel.paste(t, (bx * cell, by * cell))
    return panel


def rotation_sheet():
    cell, n, pad, lab = 128, 4, 16, 28
    pw = n * cell
    W = 2 * pw + 3 * pad
    H = 2 * (pw + lab) + 3 * pad + 40
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((pad, 10), "Бесшовность при ЛЮБОМ повороте/отражении/варианте "
            "(случайная раскладка 4×4, 128²)", font=font(17), fill=(235, 225, 220))
    for i, (base, ru) in enumerate(FAMS):
        gx = pad + (i % 2) * (pw + pad)
        gy = 40 + pad + (i // 2) * (pw + lab + pad)
        dr.text((gx, gy), ru, font=font(15), fill=(225, 205, 200))
        im.paste(tiling_panel(base, n, cell, random.Random(400 + i)), (gx, gy + lab))
    p = OUT / "quadrant_seamless_rotation.png"
    im.save(p)
    print(f"{p}  {im.size}")


def matrix_sheet():
    cell, n, pad, lab = 128, 4, 16, 28
    pw = n * cell
    W = 3 * pw + 4 * pad
    H = 2 * (pw + lab) + 3 * pad + 40
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((pad, 10), "MATRIX HD 128² — случайные повороты; бревно (бок) "
            "НАПРАВЛЕННОЕ: только сдвиг, низ→верх", font=font(17), fill=(235, 225, 220))
    for i, (base, ru, rotate) in enumerate(MATRIX):
        gx = pad + (i % 3) * (pw + pad)
        gy = 40 + pad + (i // 3) * (pw + lab + pad)
        dr.text((gx, gy), ru + ("" if rotate else "  ↕ без поворота"),
                font=font(15), fill=(225, 205, 200))
        im.paste(tiling_panel(base, n, cell, random.Random(500 + i), rotate), (gx, gy + lab))
    p = OUT / "matrix_hd_tiling.png"
    im.save(p)
    print(f"{p}  {im.size}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    variants_sheet()
    rotation_sheet()
    matrix_sheet()
