#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Дашборд-превью пакета «Био-архитектура Улья, часть 1».

Сцены по ТЗ:
  A. Синаптический шпиль во всю высоту — стыковка 4 стейтов (4-блочный и
     5-блочный варианты, lower повторяем).
  B. Реберный бастион — одиночная стойка + связка из 3 блоков (multipart).
  C. Инкубационный котлован — собранные чаши 3x3 и 5x5.
  D. Споровые жгуты — свисают с потолка, body + tip.

Использование: .venv/bin/python 04-artist/tools/hive_bio_preview.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "generators"))
import hive_bioarchitecture as H  # noqa: E402

PRE = ART / "previews"; PRE.mkdir(exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(sz, bold=True):
    try:
        return ImageFont.truetype(FONT if bold else FONT_R, sz)
    except OSError:
        return ImageFont.load_default()


def parts(models):
    """models: список (имя, ox, oy, oz, y)."""
    return [(nm, H.MODELS[nm][0](), ox, oy, oz, y) for nm, ox, oy, oz, y in models]


def scene_pylon():
    # 4-блочный шпиль: base->lower->upper->crown; 5-блочный: lower x2
    a = [("pylon_base", 0, 0, 0, 0), ("pylon_lower", 0, 16, 0, 0),
         ("pylon_upper", 0, 32, 0, 0), ("pylon_crown", 0, 48, 0, 0)]
    b = [("pylon_base", 26, 0, 0, 0), ("pylon_lower", 26, 16, 0, 0),
         ("pylon_lower", 26, 32, 0, 0), ("pylon_upper", 26, 48, 0, 0),
         ("pylon_crown", 26, 64, 0, 0)]
    return H.render_scene(parts(a + b), PRE / "bio_pylon.png",
                          yaw=32, canvas=640, ppu=7.0, glow_boost=2.0)


def scene_barricade():
    single = [("rib_barricade_post", 0, 0, 0, 0)]
    chain = [("rib_barricade_post", 26, 0, 0, 0), ("rib_barricade_side", 26, 0, 0, 90),
             ("rib_barricade_post", 42, 0, 0, 0), ("rib_barricade_side", 42, 0, 0, 270),
             ("rib_barricade_side", 42, 0, 0, 90),
             ("rib_barricade_post", 58, 0, 0, 0), ("rib_barricade_side", 58, 0, 0, 270)]
    return H.render_scene(parts(single + chain), PRE / "bio_barricade.png",
                          yaw=28, canvas=680, ppu=7.0, glow_boost=2.0)


def crucible_bowl(n, ox, oz):
    """Чаша n×n: углы + борта + дно. Возвращает список частей."""
    out = []
    cor = {(0, 0): 180, (n - 1, 0): 270, (0, n - 1): 90, (n - 1, n - 1): 0}
    for gx in range(n):
        for gz in range(n):
            x, z = ox + gx * 16, oz + gz * 16
            if (gx, gz) in cor:
                out.append(("crucible_rim_corner", x, 0, z, cor[(gx, gz)]))
            elif gx in (0, n - 1) or gz in (0, n - 1):
                if gz == 0:
                    y = 180          # северный борт
                elif gz == n - 1:
                    y = 0            # южный
                elif gx == 0:
                    y = 90           # западный
                else:
                    y = 270          # восточный
                out.append(("crucible_rim", x, 0, z, y))
            else:
                out.append(("crucible_floor", x, 0, z, 0))
    return out


def scene_crucible():
    bowl3 = crucible_bowl(3, 0, 0)
    bowl5 = crucible_bowl(5, 64, 0)
    return H.render_scene(parts(bowl3 + bowl5), PRE / "bio_crucible.png",
                          yaw=35, canvas=760, ppu=5.5, glow_boost=2.0)


def scene_tendrils():
    # контекст-потолок (не сдаваемая модель): плита из текстуры pylon_base
    slab = [H.el([0, 48, 0], [48, 52, 16], "flesh", (0.0, 0.0))]
    strands = [
        ("spore_tendrils_body", 0, 32, 0, 0), ("spore_tendrils_tip", 0, 16, 0, 0),
        ("spore_tendrils_body", 16, 32, 0, 0), ("spore_tendrils_body", 16, 16, 0, 0),
        ("spore_tendrils_tip", 16, 0, 0, 0),
        ("spore_tendrils_body", 32, 32, 0, 0),
    ]
    ps = [("spore_tendrils_body", slab, 0, 0, 0, 0)] + parts(strands)
    return H.render_scene(ps, PRE / "bio_tendrils.png",
                          yaw=30, canvas=640, ppu=7.0, glow_boost=2.2)


def label(im, title, sub):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width, 52], fill=(16, 14, 20, 255))
    d.text((16, 8), title, font=font(22), fill=(0, 255, 255))
    d.text((16, 34), sub, font=font(13, False), fill=(170, 165, 180))
    return im


def main():
    a = label(scene_pylon(), "СИНАПТИЧЕСКИЙ ШПИЛЬ",
              "стыковка 4 стейтов: base→lower→upper→crown; справа 5-блочный (lower×2)")
    b = label(scene_barricade(), "РЕБЕРНЫЙ БАСТИОН",
              "одиночная стойка 24 вокселя + связка из 3 блоков (multipart side)")
    c = label(scene_crucible(), "ИНКУБАЦИОННЫЙ КОТЛОВАН",
              "собранные чаши 3×3 и 5×5: corner + rim + floor, поры и вены светятся")
    d = label(scene_tendrils(), "СПОРОВЫЕ ЖГУТЫ",
              "свисают с потолка: body + tip, точки спор на кончике циан")
    # сетка 2x2
    cw = max(a.width, b.width, c.width, d.width)
    ch = max(a.height, b.height, c.height, d.height)
    dash = Image.new("RGBA", (cw * 2 + 24, ch * 2 + 24), (10, 9, 13, 255))
    for im, (gx, gy) in ((a, (0, 0)), (b, (1, 0)), (c, (0, 1)), (d, (1, 1))):
        dash.paste(im, (12 + gx * (cw + 0), 12 + gy * (ch + 0)))
    dash.convert("RGB").save(PRE / "bio_architecture_dashboard.png")
    print("дашборд:", PRE / "bio_architecture_dashboard.png", dash.size)


if __name__ == "__main__":
    main()
