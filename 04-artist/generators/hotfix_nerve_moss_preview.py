#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Превью хотфикса nerve_moss: дыры сквозь ковёр (до) против сплошного мха (после)."""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
C = 210


def dirt(N=16, seed=5):
    """условная земля под мхом — чтобы дыры были видны как в игре"""
    im = Image.new("RGBA", (N, N)); p = im.load()
    rng = np.random.default_rng(seed)
    pal = [(134, 96, 67), (121, 85, 58), (150, 108, 74), (108, 76, 51), (160, 118, 82)]
    for y in range(N):
        for x in range(N): p[x, y] = (*pal[int(rng.integers(len(pal)))], 255)
    return im


def over_dirt(tile):
    bg = dirt().resize((C, C), Image.NEAREST)
    fg = tile.resize((C, C), Image.NEAREST)
    return Image.alpha_composite(bg, fg).convert("RGB")


def alpha_map(tile):
    a = np.array(tile)[:, :, 3]
    out = np.zeros((16, 16, 3), dtype=np.uint8)
    out[a == 0] = (255, 60, 60)      # дыра — красным
    out[a > 0] = (60, 200, 90)       # непрозрачно — зелёным
    return Image.fromarray(out).resize((C, C), Image.NEAREST)


def render(geo_path, tex_path):
    b, c, _ = gr.load_geo(str(geo_path))
    tex = Image.open(tex_path).convert("RGBA")
    glow = Image.open(ART / "textures/nerve_moss_glowmask.png").convert("RGBA")
    return gr.render_model(b, c, tex, glow, yaw_deg=210, canvas=C, px_per_unit=C / 22, gecko=True).convert("RGB")


def main():
    before = Image.open("/tmp/moss_tex_before.png").convert("RGBA").crop((0, 0, 16, 16))
    after = Image.open(ART / "textures/nerve_moss.png").convert("RGBA").crop((0, 0, 16, 16))
    W, H = 4 * C + 60, 2 * (C + 52) + 44
    im = Image.new("RGB", (W, H), (14, 12, 18)); d = ImageDraw.Draw(im)
    d.text((10, 12), "ХОТФИКС nerve_moss — прозрачность ковра устранена", fill=(235, 225, 225), font=FB)
    rows = [("БЫЛО", before, "/tmp/moss_geo_before.json", "/tmp/moss_tex_before.png", (235, 150, 150)),
            ("СТАЛО", after, ART / "models/nerve_moss.geo.json", ART / "textures/nerve_moss.png", (150, 210, 160))]
    for r, (lab, tile, gp, tp, col) in enumerate(rows):
        y0 = 44 + r * (C + 52)
        panels = [(over_dirt(tile), "ковёр поверх земли (как в игре)"),
                  (alpha_map(tile), "карта альфы: красный = дыра"),
                  (render(gp, tp), "модель целиком")]
        if r == 1:
            pool = Image.new("RGBA", (64, 64))
            for yy in range(4):
                for xx in range(4): pool.paste(tile, (xx * 16, yy * 16))
            panels.append((pool.resize((C, C), Image.NEAREST).convert("RGB"), "разлив 4×4: швов нет"))
        else:
            a = np.array(before)[:, :, 3]
            note = Image.new("RGB", (C, C), (24, 22, 28)); nd = ImageDraw.Draw(note)
            nd.text((10, 20), "Диагноз:", fill=(235, 225, 225), font=FB)
            for i, t in enumerate([f"верх ковра: {int((a==0).sum())} из 256", "текселей прозрачны (37%)",
                                    "", "низ ковра: 16 из 64", "", "всего в рабочих UV:", "111 / 578 (19.2%)",
                                    "", "плюс все 4 элемента", "не касались ковра (парили)"]):
                nd.text((10, 48 + i * 16), t, fill=(220, 190, 190), font=F)
            panels.append((note, ""))
        for c, (pic, cap) in enumerate(panels):
            x = 10 + c * (C + 12)
            im.paste(pic, (x, y0)); d.text((x, y0 + C + 6), cap, fill=(180, 220, 225), font=F)
        d.text((10, y0 + C + 26), lab, fill=col, font=FB)
    im.save(ART / "previews/nerve_moss_hotfix.png")
    render(ART / "models/nerve_moss.geo.json", ART / "textures/nerve_moss.png").save(ART / "previews/nerve_moss_preview.png")
    print("preview ok")


if __name__ == "__main__":
    main()
