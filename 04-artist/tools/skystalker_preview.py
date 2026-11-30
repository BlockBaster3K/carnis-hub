#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skystalker_preview.py — превью сдачи carnis_skystalker (ТЗ §4).

Пишет:
  previews/skystalker_flight_poses.png — полётные позы: парение, пикирование,
                                         хлыст хвоста, гибель (по строке на анимацию)
  previews/skystalker_atlas.png        — диффуз, glowmask, карта per-face UV

Позы считаются линейной выборкой ключей; в игре GeckoLib играет catmullrom.
Численное совпадение витрины и офлайн-рендерера проверяет viewer_pose_check.py.

Запуск: .venv/bin/python 04-artist/tools/skystalker_preview.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr  # noqa: E402

NAME = "carnis_skystalker"
BG = (16, 14, 18, 255)
PANEL = (24, 21, 27, 255)
INK = (238, 228, 222, 255)
DIM = (168, 152, 150, 255)
CYAN = (0, 255, 255, 255)

bones, cubes, desc = gr.load_geo(ART / f"models/{NAME}.geo.json")
tex = Image.open(ART / f"textures/{NAME}.png").convert("RGBA")
glow = Image.open(ART / f"textures/{NAME}_glowmask.png").convert("RGBA")
AN = json.loads((ART / f"animations/{NAME}.animation.json").read_text())["animations"]


def font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
    return ImageFont.truetype(p, sz) if Path(p).exists() else ImageFont.load_default()


def pose(anim, t):
    a = AN[f"animation.{NAME}.{anim}"]["bones"]
    out = {}
    for bn, chans in a.items():
        out[bn] = {}
        for ch, keys in chans.items():
            ts = sorted(float(k) for k in keys)
            if t <= ts[0]:
                v = keys[f"{ts[0]:.2f}"]
            elif t >= ts[-1]:
                v = keys[f"{ts[-1]:.2f}"]
            else:
                v = keys[f"{ts[-1]:.2f}"]
                for i in range(len(ts) - 1):
                    if ts[i] <= t <= ts[i + 1]:
                        f = (t - ts[i]) / max(ts[i + 1] - ts[i], 1e-6)
                        a0, b0 = keys[f"{ts[i]:.2f}"], keys[f"{ts[i+1]:.2f}"]
                        v = [a0[j] + (b0[j] - a0[j]) * f for j in range(len(a0))]
                        break
            out[bn][ch] = v
    return out


def shot(anim, t, yaw, size=400, ppu=5.6, boost=1.5, edges=False):
    a = pose(anim, t) if anim else None
    return gr.render_model(bones, cubes, tex, glow=glow, yaw_deg=yaw, canvas=size,
                           px_per_unit=ppu, glow_boost=boost, anim=a, gecko=True, edges=edges)


def flight_poses():
    CW, CH, HEAD, BAND = 400, 400, 30, 34
    rows = [
        ("ПАРЕНИЕ · fly_glide · 2.0 s · loop", CYAN,
         [("t=0.00 крылья вверх", "fly_glide", 0.0, 35),
          ("t=0.60 мощный вниз", "fly_glide", 0.6, 35),
          ("t=1.00 инерция фаланги", "fly_glide", 1.0, 35),
          ("t=1.60 подъём", "fly_glide", 1.6, 35)]),
        ("ПИКИРОВАНИЕ · fly_dive · 0.8 s · loop · корпус −52°", CYAN,
         [("3/4", "fly_dive", 0.0, 35), ("бок: нос вниз", "fly_dive", 0.0, 90),
          ("сверху: дельта", "fly_dive", 0.0, 0), ("спереди", "fly_dive", 0.0, 180)]),
        ("ХЛЫСТ ХВОСТА · tail_harpoon_strike · 1.0 s · one-shot", CYAN,
         [("t=0.15 тормоз «на дыбы»", "tail_harpoon_strike", 0.15, 90),
          ("t=0.35 заброс хвоста", "tail_harpoon_strike", 0.35, 90),
          ("t=0.55 гарпун над спиной", "tail_harpoon_strike", 0.55, 90),
          ("t=0.55 сзади-3/4", "tail_harpoon_strike", 0.55, 145)]),
        ("ГИБЕЛЬ · death · 1.5 s · one-shot · штопор", CYAN,
         [("t=0.00", "death", 0.0, 35), ("t=0.50", "death", 0.5, 35),
          ("t=1.00", "death", 1.0, 35), ("t=1.50 схлопывание", "death", 1.5, 35)]),
    ]
    W = CW * 4
    H = len(rows) * (CH + HEAD + BAND) + 52
    sheet = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), "CARNIS · carnis_skystalker (Небокрыл Улья) — полётные позы",
           font=font(22, True), fill=INK)
    d.text((16, 38), "56 кубов · 128×128 per-face UV · размах 3.00 бл · длина 2.25 бл · эмиссив циан #00FFFF",
           font=font(14), fill=DIM)
    y = 52
    for title, col, cells in rows:
        d.rectangle([0, y, W, y + BAND], fill=(30, 26, 34, 255))
        d.rectangle([0, y, 5, y + BAND], fill=col)
        d.text((16, y + 8), title, font=font(17, True), fill=col)
        y += BAND
        for i, (lab, anim, t, yaw) in enumerate(cells):
            x = i * CW
            d.rectangle([x, y, x + CW - 1, y + CH + HEAD - 1], fill=PANEL)
            im = shot(anim, t, yaw, size=CW)
            sheet.paste(im, (x, y + HEAD), im)
            d.text((x + 10, y + 8), lab, font=font(14), fill=INK)
            if i:
                d.line([x, y, x, y + CH + HEAD], fill=(44, 38, 48, 255))
        y += CH + HEAD
    out = ART / "previews/skystalker_flight_poses.png"
    sheet.convert("RGB").save(out)
    print(out, sheet.size)


def atlas():
    TS = desc["texture_width"]
    Z = 4
    W, H = TS * Z * 3 + 80, TS * Z + 110
    sheet = Image.new("RGBA", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), "carnis_skystalker — атлас 128×128", font=font(21, True), fill=INK)
    d.text((16, 38), "диффуз · glowmask (циан) · карта per-face UV (312 граней, перекрытий 0)",
           font=font(14), fill=DIM)
    panels = [("ДИФФУЗ", tex), ("GLOWMASK #00FFFF", glow), ("КАРТА UV", None)]
    for k, (lab, im) in enumerate(panels):
        x = 20 + k * (TS * Z + 20)
        base = Image.new("RGBA", (TS, TS), (38, 34, 42, 255))
        if im is not None:
            base.alpha_composite(im)
        big = base.resize((TS * Z, TS * Z), Image.NEAREST)
        sheet.paste(big, (x, 70), big)
        d.text((x, 48), lab, font=font(15, True), fill=CYAN if k else INK)
        if im is None:
            dd = ImageDraw.Draw(sheet)
            for b in bones:
                for c in b.get("cubes", []):
                    for f, uv in c["uv"].items():
                        u, v = uv["uv"]; w, h = uv["uv_size"]
                        if w <= 0 or h <= 0:
                            continue
                        dd.rectangle([x + u * Z, 70 + v * Z, x + (u + w) * Z - 1, 70 + (v + h) * Z - 1],
                                     outline=(0, 220, 220, 255))
    out = ART / "previews/skystalker_atlas.png"
    sheet.convert("RGB").save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    flight_poses()
    atlas()
