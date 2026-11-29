#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Превью ШАГ 7: комплект neuro_resonator_armor целиком + каждая часть отдельно."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr
NAME = "neuro_resonator_armor"
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
PARTS = {"шлем": ["head", "membrane", "crest", "disc_l", "disc_r"],
         "нагрудник": ["body", "resonator", "right_arm", "left_arm"],
         "поножи": ["right_leg", "left_leg"],
         "ботинки": ["right_boot", "left_boot"]}


def load():
    b, c, desc = gr.load_geo(str(ART / f"models/{NAME}.geo.json"))
    tex = Image.open(ART / f"textures/{NAME}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{NAME}_glowmask.png").convert("RGBA")
    return b, c, tex, glow


def subset(b, c, roots):
    par = {x["name"]: x.get("parent") for x in b}
    def root(n):
        while par.get(n): n = par[n]
        return n
    keep = {x["name"] for x in b if root(x["name"]) in roots}
    return [x for x in b if x["name"] in keep], [x for x in c if x["bone"] in keep]


def main():
    b, c, tex, glow = load()
    S = 300
    panels = []
    full = gr.render_model(b, c, tex, glow, yaw_deg=205, canvas=S, px_per_unit=S / 40, gecko=True).convert("RGB")
    front = gr.render_model(b, c, tex, glow, yaw_deg=180, canvas=S, px_per_unit=S / 40, gecko=True).convert("RGB")
    panels.append((full, "комплект — 3/4"))
    panels.append((front, "комплект — спереди"))
    for lab, roots in PARTS.items():
        bb, cc = subset(b, c, roots)
        span = {"шлем": 17, "нагрудник": 24, "поножи": 19, "ботинки": 13}[lab]
        im = gr.render_model(bb, cc, tex, glow, yaw_deg=205, canvas=S, px_per_unit=S / span, gecko=True).convert("RGB")
        panels.append((im, lab))
    W, H = 3 * S + 40, 2 * (S + 46) + 40
    OV = Image.new("RGB", (W, H), (14, 12, 18)); d = ImageDraw.Draw(OV)
    d.text((10, 12), "ШАГ 7 — neuro_resonator_armor: 84 куба, inflate 0.28–0.37, Z-fighting 0, циан-эмиссив, D5 0/0",
           fill=(235, 225, 225), font=FB)
    for i, (im, lab) in enumerate(panels):
        x, y = 10 + (i % 3) * (S + 10), 40 + (i // 3) * (S + 46)
        OV.paste(im, (x, y)); d.text((x, y + S + 6), lab, fill=(180, 220, 225), font=F)
    OV.save(ART / "previews/master_overhaul_step7_overview.png")
    full.save(ART / f"previews/{NAME}_preview.png")
    print("previews ok")


if __name__ == "__main__":
    main()
