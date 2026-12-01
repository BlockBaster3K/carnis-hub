#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quadrant_seamless_render.py — 3D-рендер квадранта для оценки Директором.

Ревизия «100% бесшовность при любом повороте»: Интегратор случайно разворачивает
текстуру блока при постановке. Этот рендер показывает новые изотропные текстуры
НА ОБЪЁМЕ и проверяет, что случайный поворот/отражение/вариант не даёт шва.

Два листа:
  1. quadrant_render_cubes.png  — 4 семейства, крупный куб, диффуз + свечение.
  2. quadrant_render_floor.png  — 4 панели, изометрический пол 5×5, у КАЖДОГО
     блока случайный вариант _0.._2 + поворот 0/90/180/270 + отражение.
     Соседние грани повёрнуты по-разному — шов не должен читаться.

Аффинная математика грани переиспользуется из blocks_iso_preview (один источник).
Запуск: .venv/bin/python 04-artist/tools/quadrant_seamless_render.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import blocks_iso_preview as BP  # noqa: E402

OUT = ART / "previews"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG = (16, 12, 15)
FAMS = [("living_flesh_block", "Живая плоть"),
        ("ossified_flesh_block", "Окостенелая"),
        ("fireproof_flesh_block", "Огнеупорная"),
        ("charred_flesh_block", "Обугленная")]


def rot(tex, k, flip):
    """Поворот текстуры на k*90 + отражение — как случайная постановка блока."""
    if flip:
        tex = tex.transpose(Image.FLIP_LEFT_RIGHT)
    for _ in range(k % 4):
        tex = tex.transpose(Image.ROTATE_90)
    return tex


def cube_rot(dst, cx, cy, w, h, D, name, variant, mode, k, flip):
    """Куб с повёрнутой текстурой на всех гранях (единый поворот блока)."""
    st = rot(BP.compose(name, variant, mode), k, flip)
    tt = rot(BP.compose(name, variant, mode), k, flip)
    BP.face(dst, st, (cx - w, cy), (w, h), (0, D), .34)
    BP.face(dst, st, (cx, cy + h), (w, -h), (0, D), .16)
    BP.face(dst, tt, (cx - w, cy), (w, -h), (w, h), 0.0)


def fonts():
    try:
        return (ImageFont.truetype(FONTB, 22), ImageFont.truetype(FONTB, 18),
                ImageFont.truetype(FONT, 14))
    except OSError:
        d = ImageFont.load_default()
        return d, d, d


def render_cubes():
    """Лист 1: 4 семейства × (диффуз, свечение), крупные кубы."""
    ft, fl, fs = fonts()
    cw, ch = 240, 250
    W = 4 * cw + 40
    H = 96 + 2 * ch + 14
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((18, 12), "Квадрант плоти — объёмный рендер (диффуз / свечение)",
            font=ft, fill=(235, 225, 220))
    dr.text((18, 40), "HD мраморные текстуры по референсам, 128×128; свечение — циан #00FFFF",
            font=fs, fill=(175, 158, 156))
    for i, (name, ru) in enumerate(FAMS):
        x0 = 20 + i * cw
        dr.text((x0, 70), ru, font=fl, fill=(225, 205, 200))
        for j, mode in enumerate(("diffuse", "glow")):
            cell = Image.new("RGBA", (cw, ch), (*BG, 255))
            cube_rot(cell, cw // 2, 52, 92, 46, 92, name, 0, mode, 0, False)
            im.paste(cell.convert("RGB"), (x0, 96 + j * ch))
            dr.text((x0 + 8, 96 + j * ch + ch - 22),
                    "диффуз" if mode == "diffuse" else "свечение",
                    font=fs, fill=(160, 148, 150))
    p = OUT / "quadrant_render_cubes.png"
    im.save(p)
    print(f"{p}  {im.size}")


def floor_panel(name, seed, n=5, w=46):
    """Изометрический пол n×n: у каждого блока случайный вариант+поворот+отражение."""
    h, D = w // 2, w
    cells = [(x, y) for y in range(n) for x in range(n)]
    xs, ys = [], []
    for x, y in cells:
        cx = (x - y) * w
        cy = (x + y) * h
        xs += [cx - w, cx + w]
        ys += [cy, cy + h + D]
    x0, y0 = min(xs), min(ys)
    pad = 12
    cw = int(max(xs) - x0) + pad * 2
    ch = int(max(ys) - y0) + pad * 2
    im = Image.new("RGBA", (cw, ch), (*BG, 255))
    ox, oy = pad - x0, pad - y0
    rng = random.Random(seed)
    for x, y in sorted(cells, key=lambda c: c[0] + c[1]):
        cx = ox + (x - y) * w
        cy = oy + (x + y) * h
        variant = rng.randrange(3)
        k = rng.randrange(4)
        flip = bool(rng.randrange(2))
        cube_rot(im, cx, cy, w, h, D, name, variant, "diffuse", k, flip)
    return im


def render_floor():
    """Лист 2: 4 панели пола 5×5 со случайными поворотами — приёмка шва на объёме."""
    ft, fl, fs = fonts()
    panels = [floor_panel(name, 500 + i) for i, (name, _) in enumerate(FAMS)]
    pw = max(p.width for p in panels)
    ph = max(p.height for p in panels)
    lab = 30
    W = 2 * pw + 60
    H = 70 + 2 * (ph + lab) + 20
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    dr.text((18, 12), "Бесшовность на объёме — пол 5×5, случайный поворот каждого блока",
            font=ft, fill=(235, 225, 220))
    dr.text((18, 40), "каждый блок: случайный вариант + поворот 0/90/180/270 + отражение; "
                      "соседние грани повёрнуты по-разному", font=fs, fill=(175, 158, 156))
    for i, ((name, ru), panel) in enumerate(zip(FAMS, panels)):
        gx = 20 + (i % 2) * (pw + 20)
        gy = 70 + (i // 2) * (ph + lab + 10)
        dr.text((gx, gy), f"{ru}  ({name.replace('_block', '')})",
                font=fl, fill=(225, 205, 200))
        im.paste(panel.convert("RGB"), (gx, gy + lab))
    p = OUT / "quadrant_render_floor.png"
    im.save(p)
    print(f"{p}  {im.size}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    render_cubes()
    render_floor()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
