#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Превью оверлея заражения: до/после под реальным тинтом Java + макет экрана 16:9.

Показывает именно то, что увидит игрок: InfectionVeinsOverlay.java умножает текстуру
на (1.0,0.52,0.60) первым проходом и на (0.28,0.018,0.032) вторым при infection>=70.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "generators"))
from infection_overlay import simulate, build, metrics, NAME

F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
BG = (16, 14, 20)
OLD = Path(__file__).resolve().parents[2] / "01-coder/3.7.3/src/main/resources/assets/carnis/textures/misc/vein_overlay.png"


def scene(size, warm=False):
    """Условный кадр игры — тёмный градиент, чтобы читать оверлей как на экране."""
    w, h = size
    g = np.linspace(42, 14, h)[:, None] * np.ones((1, w))
    n = (np.random.default_rng(7).random((h, w)) - 0.5) * 6
    a = np.stack([g * 0.95 + n, g * 0.92 + n, g * 1.06 + n], -1)
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'), 'RGB').convert('RGBA')


def framed(sheet, x, y, im, title, sub, color):
    d = ImageDraw.Draw(sheet)
    sheet.paste(im, (x, y))
    d.rectangle([x, y, x + im.width - 1, y + im.height - 1], outline=(56, 50, 66))
    d.text((x + 4, y + im.height + 5), title, fill=color, font=FB)
    d.text((x + 4, y + im.height + 24), sub, fill=(152, 144, 164), font=F)


def compare():
    old = Image.open(OLD).convert('RGBA')
    new = Image.open(ART / f"textures/{NAME}.png").convert('RGBA')
    S = 400
    cases = [(0.35, 0.0, 'заражение 35% (стадия 2)'),
             (0.70, 0.0, 'заражение 70%'),
             (1.00, 0.45, 'заражение 100% + тяжёлая стадия')]
    W = 20 + S * 2 + 10; H = 52 + len(cases) * (S + 50)
    sheet = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(sheet)
    d.text((10, 10), "ОВЕРЛЕЙ ЗАРАЖЕНИЯ — было / стало", fill=(240, 232, 240), font=FT)
    d.text((10, 34), "показано ПОД тинтом шейдера Java, как на экране игрока", fill=(152, 144, 164), font=F)
    for r, (al, dk, lab) in enumerate(cases):
        y = 52 + r * (S + 50)
        for c, (tex, tag, col) in enumerate([(old, 'БЫЛО', (235, 140, 140)), (new, 'СТАЛО', (140, 235, 165))]):
            b = scene(tex.size); b.alpha_composite(simulate(tex, al, dk))
            framed(sheet, 10 + c * (S + 10), y, b.convert('RGB').resize((S, S), Image.NEAREST),
                   f"{tag} · {lab}", "растяжка 256² на весь экран, без тайлинга", col)
    sheet.save(ART / "previews/infection_overlay_compare.png")
    print("compare:", sheet.size)


def widescreen():
    """Макет реального экрана 16:9 — так оверлей выглядит в игре."""
    new = Image.open(ART / f"textures/{NAME}.png").convert('RGBA')
    old = Image.open(OLD).convert('RGBA')
    Wd, Hd = 960, 540
    sheet = Image.new('RGB', (Wd + 20, (Hd + 56) * 2 + 16), BG); d = ImageDraw.Draw(sheet)
    for i, (tex, tag, col) in enumerate([(old, 'БЫЛО', (235, 140, 140)), (new, 'СТАЛО', (140, 235, 165))]):
        b = scene((Wd, Hd))
        ov = simulate(tex, 0.88, 0.30).resize((Wd, Hd), Image.BILINEAR)
        b.alpha_composite(ov)
        y = 8 + i * (Hd + 56)
        framed(sheet, 10, y, b.convert('RGB'), f"{tag} · экран 16:9, заражение ~88%",
               "центр играбелен, капилляры идут по всему экрану", col)
    sheet.save(ART / "previews/infection_overlay_ingame.png")
    print("ingame:", sheet.size)


def anatomy():
    """Разбор: маска, поле плотности, и метрики неповторяемости."""
    tex, I, D, mask = build()
    S = 300
    sheet = Image.new('RGB', (S * 3 + 40, S + 150), BG); d = ImageDraw.Draw(sheet)
    d.text((10, 8), "АНАТОМИЯ ОВЕРЛЕЯ", fill=(240, 232, 240), font=FB)
    panels = []
    # 1. альфа-маска
    m = Image.fromarray(np.where(mask, 255, 0).astype('uint8'), 'L').convert('RGB')
    panels.append((m, "бинарная маска (альфа 0/255)", "затухания — стохастический дизеринг"))
    # 2. поле плотности
    dd = Image.fromarray(np.clip(D * 255, 0, 255).astype('uint8'), 'L').convert('RGB')
    panels.append((dd, "поле плотности", "асимметричное, с языками прорастания"))
    # 3. выраженность сосудов
    ii = Image.fromarray(np.clip(I * 255, 0, 255).astype('uint8'), 'L').convert('RGB')
    panels.append((ii, "выраженность сосуда → RGB", "ствол яркий, капилляр тусклый"))
    for i, (im, t, s) in enumerate(panels):
        framed(sheet, 10 + i * (S + 10), 32, im.resize((S, S), Image.NEAREST), t, s, (215, 205, 225))
    mt = metrics(mask, I)
    txt = (f"ПОВТОР (IoU, чем меньше тем уникальнее):  зеркало X {mt['mirror_x']:.3f} · Y {mt['mirror_y']:.3f} · "
           f"180° {mt['rot180']:.3f} · 90° {mt['rot90']:.3f} · квадранты max {mt['quad_max_iou']:.3f}")
    txt2 = (f"старый ассет для сравнения:  зеркало 0.873 · 180° 0.999 · квадранты 0.151 · центр 0.00%")
    d.text((10, S + 76), txt, fill=(150, 235, 170), font=F)
    d.text((10, S + 96), txt2, fill=(235, 140, 140), font=F)
    d.text((10, S + 118), f"покрытие {mt['coverage']:.1%} · центр {mt['center_coverage']:.2%} · края {mt['edge_coverage']:.1%}",
           fill=(180, 172, 192), font=F)
    sheet.save(ART / "previews/infection_overlay_anatomy.png")
    print("anatomy:", sheet.size)


if __name__ == "__main__":
    compare(); widescreen(); anatomy()
