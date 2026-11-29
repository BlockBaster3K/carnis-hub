#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сравнение вёдер: иконки из jar v3.18.0 против новых простых 16x16 (ШАГ 6 rev2)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ART = Path(__file__).resolve().parents[1]; REF = ART / "reference" / "integrator_3_18_0"
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 14)
Z = 176  # размер показа
W, H = 4 * Z + 60, 2 * (Z + 58) + 34
im = Image.new("RGB", (W, H), (14, 12, 18)); d = ImageDraw.Draw(im)
d.text((10, 8), "ВЁДРА: было (jar v3.18.0)  →  стало (простые 16×16, ванильный стиль)", fill=(235, 225, 225), font=FB)

rows = [("textures_item_tainted_sludge_bucket.png", "infected_slime_bucket", "зараза (бордо)", "block/infected_slime_still.png"),
        ("textures_item_gastric_acid_bucket.png", "gastric_juice_bucket", "кислота (зелёная)", "block/gastric_juice_still.png")]
for r, (old, new, lab, fluid) in enumerate(rows):
    y0 = 34 + r * (Z + 58)
    o = Image.open(REF / old).convert("RGBA").resize((Z, Z), Image.NEAREST)
    n = Image.open(ART / f"textures/item/{new}.png").convert("RGBA").resize((Z, Z), Image.NEAREST)
    fl = Image.open(ART / "textures" / fluid).convert("RGBA").crop((0, 0, 16, 16)).resize((Z, Z), Image.NEAREST)
    # сетка пикселей на новой иконке
    grid = Image.new("RGBA", (Z, Z), (0, 0, 0, 0)); gd = ImageDraw.Draw(grid)
    for k in range(0, Z, Z // 16):
        gd.line([(k, 0), (k, Z)], fill=(255, 255, 255, 26)); gd.line([(0, k), (Z, k)], fill=(255, 255, 255, 26))
    n = Image.alpha_composite(n, grid)
    for c, (pic, cap) in enumerate([(o, "БЫЛО: jar 64×64"), (n, "СТАЛО: 16×16, 8 цветов"), (fl, f"жидкость: {lab}")]):
        x = 10 + c * (Z + 14)
        im.paste(pic, (x, y0), pic)
        d.text((x, y0 + Z + 6), cap, fill=(180, 220, 225), font=F)
    x = 10 + 3 * (Z + 14)
    d.text((x, y0 + 8), "Что изменилось:", fill=(235, 225, 225), font=FB)
    lines = ["• размер 64×64 → 16×16", "• простая форма: дужка,", "  ободок, трапеция, дно", "• жидкость = цвет самой", "  жидкости (бордо / кислота)",
             "• альфа только 0 или 255", "• 8 цветов вместо 763/43", "• без градиентной мути"]
    for i, t in enumerate(lines):
        d.text((x, y0 + 34 + i * 18), t, fill=(205, 200, 205), font=F)
im.save(ART / "previews/step6_buckets_compare.png")
print("saved", ART / "previews/step6_buckets_compare.png")
