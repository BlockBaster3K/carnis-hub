#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Превью ШАГ 6 rev2: 3/4 вид + display-трансформы (рука/GUI) + жидкости и вёдра."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
FONT_B = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 12)
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr

S = 260
NAMES = ["purifying_flamethrower", "pneumatic_inoculator"]


def load(name):
    b, c, _ = gr.load_geo(str(ART / f"models/{name}.geo.json"))
    tex = Image.open(ART / f"textures/{name}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{name}_glowmask.png").convert("RGBA")
    return b, c, tex, glow


def display_render(name, key, canvas=S):
    b, c, tex, glow = load(name)
    disp = json.loads((ART / f"itemmodels/{name}.json").read_text())["display"][key]
    # display поворачивает модель вокруг начала координат предмета -> pivot root = 0
    bb = [dict(x) for x in b]
    for x in bb:
        if x.get("parent") is None: x["pivot"] = [0, 0, 0]
    anim = {"root": {"rotation": disp["rotation"], "position": disp["translation"], "scale": disp["scale"]}}
    return gr.render_model(bb, c, tex, glow, yaw_deg=0, canvas=canvas, px_per_unit=canvas / 26,
                           gecko=True, anim=anim).convert("RGB")


def plain(name, yaw=205, canvas=S):
    b, c, tex, glow = load(name)
    return gr.render_model(b, c, tex, glow, yaw_deg=yaw, canvas=canvas, px_per_unit=canvas / 34, gecko=True).convert("RGB")


def main():
    for n in NAMES:
        plain(n).save(ART / f"previews/{n}_preview.png")

    OV = Image.new("RGB", (4 * S, 2 * (S + 26)), (14, 12, 18)); d = ImageDraw.Draw(OV)
    d.text((8, 5), "CARNIS STEP 6 rev2 — чистый металл | бордовая зараза | зелёная кислота | простые вёдра | посадка в руке/GUI",
           fill=(235, 225, 225), font=FONT_B)
    labels = ["3/4 вид", "1-е лицо (правая)", "GUI-иконка"]
    for row, n in enumerate(NAMES):
        y0 = 22 + row * (S + 26)
        for col, key in enumerate([None, "firstperson_righthand", "gui"]):
            im = plain(n) if key is None else display_render(n, key)
            OV.paste(im, (col * S, y0))
            short = "огнемёт" if row == 0 else "инокулятор"
            d.text((col * S + 6, y0 + S + 4), f"{short} — {labels[col]}", fill=(180, 220, 225), font=FONT)
        # панель жидкостей/вёдер
        fp = Image.new("RGB", (S, S), (14, 12, 18)); fd = ImageDraw.Draw(fp)
        items = [("block/infected_slime_still.png", "зараза (бордо)"),
                 ("block/gastric_juice_still.png", "кислота (зелёная)"),
                 ("item/infected_slime_bucket.png", "ведро заразы"),
                 ("item/gastric_juice_bucket.png", "ведро кислоты")]
        for j, (f, lab) in enumerate(items):
            im = Image.open(ART / "textures" / f).convert("RGBA")
            im = im.crop((0, 0, im.size[0], im.size[0])).resize((110, 110), Image.NEAREST)
            x, y = (j % 2) * 128 + 8, (j // 2) * 128 + 6
            fp.paste(im, (x, y), im); fd.text((x, y + 112), lab, fill=(180, 220, 225), font=FONT)
        OV.paste(fp, (3 * S, y0))
    OV.save(ART / "previews/master_overhaul_step6_overview.png")

    # отдельный лист посадки в руке (обе руки + 3-е лицо + GUI), крупно
    HS = 300
    H = Image.new("RGB", (4 * HS, 2 * (HS + 26)), (14, 12, 18)); hd = ImageDraw.Draw(H)
    hd.text((8, 6), "STEP 6 rev2 — display-трансформы (item space): 1-е лицо / 3-е лицо / GUI", fill=(235, 225, 225), font=FONT_B)
    keys = ["firstperson_righthand", "thirdperson_righthand", "firstperson_lefthand", "gui"]
    short_keys = ["1-е лицо, правая", "3-е лицо, правая", "1-е лицо, левая", "GUI-иконка"]
    for row, n in enumerate(NAMES):
        y0 = 22 + row * (HS + 26)
        for col, k in enumerate(keys):
            H.paste(display_render(n, k, HS), (col * HS, y0))
            short = "огнемёт" if row == 0 else "инокулятор"
            hd.text((col * HS + 6, y0 + HS + 4), f"{short} — {short_keys[col]}", fill=(180, 220, 225), font=FONT)
    H.save(ART / "previews/step6_hand_display.png")
    print("previews ok")


if __name__ == "__main__":
    main()
