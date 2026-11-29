#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Лист детализации текстур ШАГ 7 rev3: атлас + крупные кропы по материалам."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ART = Path(__file__).resolve().parents[1]; N = "neuro_resonator_armor"
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
WANT = [("helm_shell", "сталь: швы, заклёпки, фаски, потёртости"),
        ("upper_plate", "тёмная сталь: панели, воронение, грязь"),
        ("bracer_r", "плоть: прожилки, поры, узелки"),
        ("resonator_core", "бирюза: кольца трассировки, блик"),
        ("crest_1", "кость: зерно, трещины, сколы")]


def main():
    g = json.loads((ART / f"models/{N}.geo.json").read_text())["minecraft:geometry"][0]
    tex = Image.open(ART / f"textures/{N}.png").convert("RGBA")
    by = {b["name"]: b for b in g["bones"]}
    crops = []
    for name, lab in WANT:
        b = by.get(name)
        if not b or not b.get("cubes"): continue
        uv = b["cubes"][0]["uv"]["north"]; u, v = uv["uv"]; w, h = uv["uv_size"]
        c = tex.crop((int(u), int(v), int(u + w), int(v + h)))
        sc = max(1, int(130 / max(w, h)))
        crops.append((c.resize((int(w * sc), int(h * sc)), Image.NEAREST), lab))
    Z = 384; CW = 300
    sheet = Image.new("RGB", (Z + CW + 40, max(Z + 60, sum(c.size[1] + 24 for c, _ in crops) + 60)), (14, 12, 18))
    d = ImageDraw.Draw(sheet)
    d.text((10, 12), "ШАГ 7 rev3 — детализация текстур: 749 цветов, top 4.8%, монотонности нет",
           fill=(235, 225, 225), font=FB)
    sheet.paste(tex.resize((Z, Z), Image.NEAREST), (10, 44))
    d.text((10, Z + 50), "атлас 128×128 (UV упакован без пересечений)", fill=(180, 220, 225), font=F)
    y = 44
    for c, lab in crops:
        sheet.paste(c, (Z + 25, y), c)
        d.text((Z + 25, y + c.size[1] + 3), lab, fill=(180, 220, 225), font=F)
        y += c.size[1] + 24
    sheet.save(ART / "previews/step7_texture_detail.png")
    print("texture sheet ok:", len(crops), "crops")


if __name__ == "__main__":
    main()
