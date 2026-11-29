#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Превью Амальгамы Плоти: силуэт со всех сторон + позы анимаций (slam-импакт 0.6 с, roar) + текстура."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr
NAME = "flesh_amalgam"
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)


def load():
    b, c, _ = gr.load_geo(str(ART / f"models/{NAME}.geo.json"))
    tex = Image.open(ART / f"textures/{NAME}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{NAME}_glowmask.png").convert("RGBA")
    return b, c, tex, glow


def sample_pose(anim, t):
    """линейная выборка трансформов костей в момент t"""
    pose = {}
    for bn, tracks in anim["bones"].items():
        d = {}
        for key in ("rotation", "scale", "position"):
            if key not in tracks: continue
            ks = sorted((float(k), v) for k, v in tracks[key].items())
            if t <= ks[0][0]: val = ks[0][1]
            elif t >= ks[-1][0]: val = ks[-1][1]
            else:
                for i in range(len(ks) - 1):
                    if ks[i][0] <= t <= ks[i + 1][0]:
                        f = (t - ks[i][0]) / max(1e-6, ks[i + 1][0] - ks[i][0])
                        val = [ks[i][1][j] + (ks[i + 1][1][j] - ks[i][1][j]) * f for j in range(3)]
                        break
            d[key] = val
        pose[bn] = d
    return pose


def main():
    b, c, tex, glow = load()
    anims = json.loads((ART / f"animations/{NAME}.animation.json").read_text())["animations"]
    S = 320
    panels = []
    for yaw, lab in [(205, "комплект — 3/4"), (180, "спереди"), (20, "сзади (пластины, мешок, щупальца)")]:
        im = gr.render_model(b, c, tex, glow, yaw_deg=yaw, canvas=S, px_per_unit=S / 46, gecko=True).convert("RGB")
        panels.append((im, lab))
    # поза slam-импакт (0.6 с — ровно триггер ударной волны Java)
    pose = sample_pose(anims["animation.flesh_amalgam.slam"], 0.6)
    im = gr.render_model(b, c, tex, glow, yaw_deg=205, canvas=S, px_per_unit=S / 46, gecko=True, anim=pose).convert("RGB")
    panels.append((im, "slam — импакт 0.6 с (ударная волна)"))
    # поза roar
    pose = sample_pose(anims["animation.flesh_amalgam.roar"], 0.4)
    im = gr.render_model(b, c, tex, glow, yaw_deg=180, canvas=S, px_per_unit=S / 46, gecko=True, anim=pose).convert("RGB")
    panels.append((im, "roar — челюсти, ядро, поглощённые головы"))
    # детализация материалов: реальные UV-кропы граней
    geo = json.loads((ART / f"models/{NAME}.geo.json").read_text())["minecraft:geometry"][0]
    uv = {}
    for bb in geo["bones"]:
        for cc in bb.get("cubes", []):
            for f, v in cc["uv"].items(): uv[(bb["name"], f)] = v
    strip = Image.new("RGB", (S, S), (20, 16, 20)); sd = ImageDraw.Draw(strip)
    cells = [("body_mass", "north", "плоть"), ("plate2", "up", "кость"), ("sac_mass", "north", "кислота"),
             ("fusion_seam", "north", "шов"), ("belly_absorbed", "west", "поглощ. плоть"), ("core", "north", "ядро")]
    cw = S // 3
    for i, (bn, f, lab) in enumerate(cells):
        v = uv.get((bn, f))
        if not v: continue
        x, y = v["uv"]; w, h = v["uv_size"]
        cr = tex.crop((int(x), int(y), int(x + abs(w)), int(y + abs(h)))).resize((cw - 8, cw - 26), Image.NEAREST)
        cx, cy = (i % 3) * cw + 4, (i // 3) * (S // 2) + 4
        strip.paste(cr, (cx, cy)); sd.text((cx, cy + cw - 22), lab, fill=(200, 210, 215), font=F)
    panels.append((strip, "материалы крупно: плоть / кость / кислота / швы / ядро"))
    W, H = 3 * S + 40, 2 * (S + 46) + 40
    OV = Image.new("RGB", (W, H), (14, 12, 18)); d = ImageDraw.Draw(OV)
    d.text((10, 12), "АМАЛЬГАМА ПЛОТИ — 60 кубов, сплав поглощённых форм, циан-ядро/глаза, D5 0/0, 1493 цвета",
           fill=(235, 225, 225), font=FB)
    for i, (im, lab) in enumerate(panels):
        x, y = 10 + (i % 3) * (S + 10), 40 + (i // 3) * (S + 46)
        OV.paste(im, (x, y)); d.text((x, y + S + 6), lab, fill=(180, 220, 225), font=F)
    OV.save(ART / "previews/flesh_amalgam_overview.png")
    full = gr.render_model(b, c, tex, glow, yaw_deg=205, canvas=420, px_per_unit=9, gecko=True).convert("RGB")
    full.save(ART / f"previews/{NAME}_preview.png")
    print("previews ok")


if __name__ == "__main__":
    main()
