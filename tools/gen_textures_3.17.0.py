#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Текстуры 3.17.0 «Переход плоти» — три «чистой растительности» текстуры
для переходных блоков (живой / огнеупорный / окостеневший).

Все текстуры процедурные 16×16, детерминированы явными сидами.
"""
import random
from PIL import Image

OUT = "06-build/3.17.0-src/src/main/resources/assets/carnis/textures/block"

def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

def noise_img(seed, base, dark, light, strands=None, seam=None):
    rnd = random.Random(seed)
    im = Image.new("RGB", (16, 16))
    px = im.load()
    for y in range(16):
        for x in range(16):
            t = rnd.uniform(-1.0, 1.0)
            if t >= 0:
                c = lerp(base, light, min(1.0, t))
            else:
                c = lerp(base, dark, min(1.0, -t))
            px[x, y] = c
    # вертикальные «травинки» — суть растительной части дёрна
    if strands:
        for _ in range(strands):
            x = rnd.randrange(16)
            y0 = rnd.randrange(6, 16)
            length = rnd.randrange(3, 7)
            col = rnd.choice([light, lerp(light, (255, 255, 255), 0.35)])
            for y in range(max(0, y0 - length), y0 + 1):
                px[x, y] = lerp(px[x, y], col, 0.75)
    # тёмные швы между «пластами»
    if seam:
        for _ in range(seam):
            x = rnd.randrange(16)
            for y in range(16):
                if rnd.random() < 0.72:
                    px[x, y] = lerp(px[x, y], dark, 0.8)
    return im

# живая плоть: киноварь с розовыми узлами и светлыми прожилками
living = noise_img(17031, (150, 42, 46), (96, 22, 30), (214, 116, 108), strands=7)
# огнеупорная: уголь с ярко-оранжевыми швами (тление)
fireproof = noise_img(90210, (52, 50, 56), (26, 24, 30), (150, 132, 128), strands=2)
rnd = random.Random(777)
for _ in range(5):  # раскалённые прожилки
    x = rnd.randrange(16)
    y = rnd.randrange(16)
    for dy in range(-2, 3):
        yy = (y + dy) % 16
        if 0 <= yy < 16:
            fireproof.putpixel((x, yy), (226, 120 + rnd.randrange(40), 34))
# окостеневшая: фарфоровые пласты по тёмным костномозговым швам
ossified = noise_img(44419, (214, 203, 178), (128, 114, 88), (246, 240, 222), seam=4)
for _ in range(10):  # точки-«пряха» кости
    rnd2 = random.Random(1000 + _)
    ossified.putpixel((rnd2.randrange(16), rnd2.randrange(16)), (255, 252, 240))

living.save(f"{OUT}/living_flesh_transition.png")
fireproof.save(f"{OUT}/fireproof_flesh_transition.png")
ossified.save(f"{OUT}/ossified_flesh_transition.png")

# превью-лист для самопроверки
sheet = Image.new("RGB", (16 * 3 + 8, 16), (25, 25, 25))
for i, im in enumerate([living, fireproof, ossified]):
    sheet.paste(im, (i * 20, 0))
sheet.resize((sheet.width * 10, 160), Image.NEAREST).save("/tmp/flesh_transition_sheet.png")
print("written: living_flesh_transition.png, fireproof_flesh_transition.png, ossified_flesh_transition.png")
