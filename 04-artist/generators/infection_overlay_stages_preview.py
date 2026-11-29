#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Превью ступенчатого оверлея заражения.

Читает УЖЕ СОБРАННЫЕ киноплёнки из 04-artist/textures/infection/ (то есть проверяет
тот самый артефакт, который уйдёт Интегратору, а не пересчитывает сеть заново).

Артефакты:
  infection_stages_grid.png   — все 10 стадий под тинтом Java, с диапазонами и метриками
  infection_stages_ghost.png  — доказательство «призрака»: стадия без него / с ним / следующая
  infection_stages_pulse.gif  — ПУЛЬСАЦИЯ: 4 стадии рядом, 12 кадров, видно движение волны
  infection_stages_growth.gif — РОСТ: 1% → 100%, все 10 стадий по очереди
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from infection_overlay import simulate, W, H          # noqa: E402
from infection_overlay_stages import (                # noqa: E402
    BANDS, FRAMES, build_master, calibrate, band_frame,
)

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
SRC = ART / "textures/infection"; OUT = ART / "previews"
BG = (18, 20, 24)


def font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
    try: return ImageFont.truetype(p, sz)
    except Exception: return ImageFont.load_default()


def load(band):
    return Image.open(SRC / f"vein_overlay_s{band:02d}.png").convert("RGBA")


def frame_of(strip, f):
    return strip.crop((0, f * H, W, (f + 1) * H))


def alpha_now(inf):
    """Как считает альфу ТЕКУЩАЯ Java: baseAlpha = inf/100, pulse середина 0.86."""
    return (inf / 100.0) * 0.86


def alpha_proposed(inf):
    """Предложение Интегратору: пол альфы, иначе стадия 1 при 5% не видна (a=0.043).
    Артист Java не правит — это строка из отчёта, превью показывает намерение."""
    return (0.24 + 0.76 * (inf / 100.0)) * 0.86


def panel(strip, f, size, inf, floor=True):
    """Кадр так, как его увидит игрок: тинт Java + альфа стадии + тяжёлый проход."""
    fr = frame_of(strip, f).resize(size, Image.LANCZOS)
    a = alpha_proposed(inf) if floor else alpha_now(inf)
    dark = 0.0 if inf < 70 else 0.08 + 0.42 * ((inf - 70) / 30.0)
    tile = Image.new("RGBA", size, BG + (255,))
    tile.alpha_composite(simulate(fr, a, dark))
    return tile.convert("RGB")


def grid():
    pw, ph = 300, 169
    cols, rows = 5, 2
    pad, lab = 12, 46
    Wc = cols * pw + (cols + 1) * pad
    Hc = rows * (ph + lab) + (rows + 1) * pad + 52
    im = Image.new("RGB", (Wc, Hc), (12, 13, 16)); d = ImageDraw.Draw(im)
    d.text((pad, 12), "СТУПЕНЧАТОЕ ЗАРАЖЕНИЕ — 10 стадий по 10%", font=font(21, True), fill=(238, 240, 245))
    d.text((pad, 38), "каждая следующая содержит предыдущую · тинт Java + предложенное ПОЛОЖЕНИЕ альфы (см. отчёт §2)",
           font=font(12), fill=(150, 155, 165))
    strips = [load(b) for b in range(1, BANDS + 1)]
    for i in range(BANDS):
        cx = pad + (i % cols) * (pw + pad)
        cy = 52 + pad + (i // cols) * (ph + lab + pad)
        inf = (i + 1) * 10 - 5
        im.paste(panel(strips[i], 0, (pw, ph), inf), (cx, cy))
        d.rectangle([cx, cy, cx + pw - 1, cy + ph - 1], outline=(58, 62, 72))
        lo, hi = i * 10 + 1, (i + 1) * 10
        d.text((cx, cy + ph + 5), f"{lo}–{hi}%", font=font(15, True),
               fill=(120, 230, 140) if i == BANDS - 1 else (235, 150, 160))
        nxt = "полная картина" if i == BANDS - 1 else f"+ призрак {hi+1}–{hi+10}%"
        d.text((cx, cy + ph + 25), nxt, font=font(11), fill=(145, 150, 160))
    p = OUT / "infection_stages_grid.png"; im.save(p); print("grid:", im.size)


def ghost_demo():
    I, HUE, BIRTH, D = build_master(); thrs = calibrate(I, BIRTH, D)
    b = 5
    pw, ph = 300, 169
    pad, lab = 14, 52
    im = Image.new("RGB", (3 * pw + 4 * pad, ph + lab + 2 * pad + 50), (12, 13, 16))
    d = ImageDraw.Draw(im)
    d.text((pad, 12), "«ПРИЗРАК» БУДУЩЕГО ЗАРАЖЕНИЯ — стадия 5 (41–50%)",
           font=font(20, True), fill=(238, 240, 245))
    d.text((pad, 38), "призрак — это ровно те капилляры, которые прорастут на стадии 6",
           font=font(12), fill=(150, 155, 165))
    no_g, _, _ = band_frame(I, HUE, BIRTH, D, b, 0, with_ghost=False, thrs=thrs)
    wi_g, _, _ = band_frame(I, HUE, BIRTH, D, b, 0, with_ghost=True, thrs=thrs)
    nxt, _, _ = band_frame(I, HUE, BIRTH, D, b + 1, 0, with_ghost=False, thrs=thrs)
    items = [(no_g, "только стадия 5", "призрак выключен (для сравнения)"),
             (wi_g, "стадия 5 как поставлена", "проступает будущее заражение"),
             (nxt, "стадия 6 (51–60%)", "то, что было призраком, стало плотью")]
    for k, (img, title, sub) in enumerate(items):
        cx = pad + k * (pw + pad); cy = 50 + pad
        tile = Image.new("RGBA", (pw, ph), BG + (255,))
        tile.alpha_composite(simulate(img.resize((pw, ph), Image.LANCZOS), 0.45, 0.0))
        im.paste(tile.convert("RGB"), (cx, cy))
        d.rectangle([cx, cy, cx + pw - 1, cy + ph - 1], outline=(58, 62, 72))
        d.text((cx, cy + ph + 6), title, font=font(14, True),
               fill=(120, 230, 140) if k == 1 else (235, 150, 160))
        d.text((cx, cy + ph + 27), sub, font=font(11), fill=(145, 150, 160))
    p = OUT / "infection_stages_ghost.png"; im.save(p); print("ghost:", im.size)


def lowband_compare():
    """Честное доказательство проблемы: стадия 1 при 5% под ТЕКУЩЕЙ альфой почти невидима."""
    pw, ph = 300, 169
    pad = 14
    im = Image.new("RGB", (3 * pw + 4 * pad, ph + 2 * pad + 100), (12, 13, 16))
    d = ImageDraw.Draw(im)
    d.text((pad, 12), "ПОЧЕМУ НУЖНА ПРАВКА JAVA: младшая стадия при 5%",
           font=font(19, True), fill=(238, 240, 245))
    d.text((pad, 36), "текстура одна и та же — меняется только множитель альфы в рендере",
           font=font(12), fill=(150, 155, 165))
    s1 = load(1); s10 = load(10)
    items = [(s1, 5, False, "стадия 1, альфа как сейчас", f"a = {alpha_now(5):.3f} — почти не видно"),
             (s1, 5, True, "стадия 1, с полом альфы", f"a = {alpha_proposed(5):.3f} — картинка читается"),
             (s10, 95, True, "стадия 10 для контраста", f"a = {alpha_proposed(95):.3f} — полная картина")]
    for k, (strip, inf, fl, title, sub) in enumerate(items):
        cx = pad + k * (pw + pad); cy = 58 + pad
        im.paste(panel(strip, 0, (pw, ph), inf, floor=fl), (cx, cy))
        d.rectangle([cx, cy, cx + pw - 1, cy + ph - 1], outline=(58, 62, 72))
        d.text((cx, cy + ph + 6), title, font=font(13, True),
               fill=(235, 150, 160) if k == 0 else (120, 230, 140))
        d.text((cx, cy + ph + 26), sub, font=font(11), fill=(145, 150, 160))
    p = OUT / "infection_stages_alpha.png"; im.save(p); print("alpha:", im.size)


def pulse_gif():
    bands = [2, 5, 8, 10]
    pw, ph = 300, 169
    pad, lab = 10, 34
    Wc = len(bands) * pw + (len(bands) + 1) * pad
    Hc = ph + lab + 2 * pad + 44
    strips = [load(b) for b in bands]
    frames = []
    for f in range(FRAMES):
        im = Image.new("RGB", (Wc, Hc), (12, 13, 16)); d = ImageDraw.Draw(im)
        d.text((pad, 10), "ПУЛЬСАЦИЯ КАПИЛЛЯРОВ — бегущая волна, цикл 1.8 с",
               font=font(18, True), fill=(238, 240, 245))
        d.text((pad, 32), f"кадр {f+1}/{FRAMES} · яркость и толщина пульсируют, альфа всегда 0/255",
               font=font(11), fill=(150, 155, 165))
        for k, b in enumerate(bands):
            cx = pad + k * (pw + pad); cy = 44 + pad
            im.paste(panel(strips[k], f, (pw, ph), b * 10 - 5), (cx, cy))
            d.rectangle([cx, cy, cx + pw - 1, cy + ph - 1], outline=(58, 62, 72))
            d.text((cx, cy + ph + 5), f"{(b-1)*10+1}–{b*10}%", font=font(14, True),
                   fill=(120, 230, 140) if b == 10 else (235, 150, 160))
        frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=128))
    p = OUT / "infection_stages_pulse.gif"
    frames[0].save(p, save_all=True, append_images=frames[1:], duration=150, loop=0, optimize=True)
    print("pulse gif:", (Wc, Hc), len(frames), "кадров,", p.stat().st_size // 1024, "KB")


def growth_gif():
    pw, ph = 520, 293
    pad, lab = 12, 40
    Wc, Hc = pw + 2 * pad, ph + lab + 2 * pad + 46
    strips = [load(b) for b in range(1, BANDS + 1)]
    frames = []
    for b in range(BANDS):
        for f in (0, 4, 8):
            im = Image.new("RGB", (Wc, Hc), (12, 13, 16)); d = ImageDraw.Draw(im)
            d.text((pad, 10), "РОСТ ЗАРАЖЕНИЯ  1% → 100%", font=font(19, True), fill=(238, 240, 245))
            d.text((pad, 34), "сеть прорастает от краёв к центру, ничего не перерисовывается заново",
                   font=font(11), fill=(150, 155, 165))
            cy = 46 + pad
            inf = (b + 1) * 10 - 5
            im.paste(panel(strips[b], f, (pw, ph), inf), (pad, cy))
            d.rectangle([pad, cy, pad + pw - 1, cy + ph - 1], outline=(58, 62, 72))
            d.text((pad, cy + ph + 7), f"СТАДИЯ {b+1}/10 · {b*10+1}–{(b+1)*10}%",
                   font=font(16, True), fill=(120, 230, 140) if b == 9 else (235, 150, 160))
            frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=128))
    p = OUT / "infection_stages_growth.gif"
    frames[0].save(p, save_all=True, append_images=frames[1:], duration=260, loop=0, optimize=True)
    print("growth gif:", (Wc, Hc), len(frames), "кадров,", p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    grid(); ghost_demo(); lowband_compare(); pulse_gif(); growth_gif()
