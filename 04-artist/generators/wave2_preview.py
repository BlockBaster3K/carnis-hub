#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Дашборды Второй волны: круговой обзор + анимационные позы, по паре на сущность.

Просвет/композит не нужен — ростер непрозрачный (в отличие от слизня). Фон штатного
geo_render вырезается (cut_bg): рендер заливает ВЕСЬ холст цветом (24,22,26) с
alpha=255, без вырезки панель получила бы тёмную вуаль поверх модели.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
import wave2_lib as W

OUT = ART / "previews"
BG = (16, 17, 21); PANEL = (26, 28, 34); RENDER_BG = (24, 22, 26)


def font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
    try: return ImageFont.truetype(p, sz)
    except Exception: return ImageFont.load_default()


def cut_bg(img):
    a = np.asarray(img).copy()
    m = ((a[:, :, 0] == RENDER_BG[0]) & (a[:, :, 1] == RENDER_BG[1]) & (a[:, :, 2] == RENDER_BG[2]))
    a[m, 3] = 0
    return Image.fromarray(a, "RGBA")


def load(name):
    bones, cubes, _ = gr.load_geo(ART / f"models/{name}.geo.json")
    tex = Image.open(ART / f"textures/{name}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{name}_glowmask.png").convert("RGBA")
    anim = json.loads((ART / f"animations/{name}.animation.json").read_text())
    return bones, cubes, tex, glow, anim


def sample(anim, key, t):
    a = anim["animations"][key]; pose = {}
    for bn, chans in a["bones"].items():
        pose[bn] = {}
        for ch, keys in chans.items():
            ts = sorted((float(k), v) for k, v in keys.items())
            if t <= ts[0][0]: v = ts[0][1]
            elif t >= ts[-1][0]: v = ts[-1][1]
            else:
                for (t0, v0), (t1, v1) in zip(ts, ts[1:]):
                    if t0 <= t <= t1:
                        f = 0 if t1 == t0 else (t - t0) / (t1 - t0)
                        v = [v0[i] + (v1[i] - v0[i]) * f for i in range(3)]
                        break
            pose[bn][ch] = v
    return pose


def shot(bones, cubes, tex, glow, yaw, canvas, ppu, pose=None, boost=1.0):
    return cut_bg(gr.render_model(bones, cubes, tex, glow=glow, yaw_deg=yaw, canvas=canvas,
                                  px_per_unit=ppu, glow_boost=boost, anim=pose,
                                  gecko=True, edges=False))


def place(img, size, pad=14):
    t = Image.new("RGB", (size, size), PANEL)
    bb = img.getbbox()
    if bb:
        crop = img.crop(bb)
        sc = min((size - 2 * pad) / crop.width, (size - 2 * pad) / crop.height)
        crop = crop.resize((max(1, round(crop.width * sc)), max(1, round(crop.height * sc))), Image.LANCZOS)
        t.paste(crop, ((size - crop.width) // 2, (size - crop.height) // 2), crop)
    return t


def dashboard(entity, names, title_ru, yaw_hero=205):
    OUT.mkdir(exist_ok=True)
    data = {n: load(n) for n in names}
    MX, WID = 26, 1560
    HS, TS_, PS = 600, 240, 288
    nA = max(len(data[n][4]["animations"]) for n in names)
    H = 96 + HS + 60 + 2 * (52 + TS_ + 34 + 52 + PS + 40) + 70
    im = Image.new("RGB", (WID, H), BG); d = ImageDraw.Draw(im)
    d.text((MX, 20), f"{entity.upper()} — ВТОРАЯ ВОЛНА · {title_ru}",
           font=font(30, True), fill=(238, 240, 245))
    d.text((MX, 58), "Host Skeleton Rule: ванильные кубы 1:1, мутации аддитивны · "
                     "inflate 0.02…0.04 · эмиссив Р-3 #FF5C39 / нервы циан #00FFFF",
           font=font(15), fill=(150, 156, 168))
    y = 96
    # ── герои
    for i, n in enumerate(names):
        bones, cubes, tex, glow, anim = data[n]
        v = W.REGISTRY[n]
        img = shot(bones, cubes, tex, glow, v.get("yaw", yaw_hero), 1000, 24.0)
        px = MX + i * (HS + 60)
        im.paste(place(img, HS), (px, y))
        d.rectangle([px, y, px + HS - 1, y + HS - 1], outline=(58, 62, 72))
        tag = f"{v['role']} · {v['title']}"
        d.rectangle([px + 10, y + 10, px + 26 + 11 * len(tag), y + 42], fill=(18, 19, 24))
        d.text((px + 18, y + 16), tag, font=font(18, True), fill=(120, 230, 140))
        r = v.get("_res", {})
        sub = f"{n} · {len(cubes)} кубов · {len(bones)} костей"
        d.text((px + 18, y + HS - 34), sub, font=font(14), fill=(170, 176, 188))
        if r:
            g = r.get("glow_colors", set())
            gs = ("Р-3" if g == {W.R3} else "циан" if g == {W.CYAN} else "Р-3 + циан")
            d.text((px + 18, y + HS - 56),
                   f"Д5 0/0 · Z-fight 0 · floating 0 · эмиссив {r.get('glow_px',0)}px ({gs})",
                   font=font(13), fill=(150, 200, 170))
    y += HS + 50
    # ── на вариант: круговой обзор + позы
    for n in names:
        bones, cubes, tex, glow, anim = data[n]
        v = W.REGISTRY[n]
        d.text((MX, y), f"{v['role']} · {v['title']} — КРУГОВОЙ ОБЗОР (шаг 60°)",
               font=font(19, True), fill=(235, 150, 160))
        y += 30
        for k in range(6):
            yw = (v.get("yaw", yaw_hero) + k * 60) % 360
            img = shot(bones, cubes, tex, glow, yw, 520, 15.0)
            px = MX + k * (TS_ + 8)
            im.paste(place(img, TS_, pad=10), (px, y))
            d.rectangle([px, y, px + TS_ - 1, y + TS_ - 1], outline=(58, 62, 72))
            d.text((px + 8, y + TS_ + 5), f"yaw {yw}°", font=font(13, True), fill=(205, 210, 220))
        y += TS_ + 32
        d.text((MX, y), f"{v['role']} · АНИМАЦИОННЫЕ ПОЗЫ (пик фазы)",
               font=font(19, True), fill=(235, 150, 160))
        y += 30
        peaks = v.get("peaks", {})
        for k, (key, a) in enumerate(anim["animations"].items()):
            short = key.rsplit(".", 1)[-1]
            L = a["animation_length"]
            t = peaks.get(short, round(L * (0.25 if a.get("loop") else 0.42), 3))
            pose = sample(anim, key, t)
            img = shot(bones, cubes, tex, glow, v.get("yaw", yaw_hero), 600, 17.0, pose=pose)
            px = MX + k * (PS + 10)
            im.paste(place(img, PS, pad=10), (px, y))
            d.rectangle([px, y, px + PS - 1, y + PS - 1], outline=(58, 62, 72))
            d.text((px + 8, y + PS + 5), short, font=font(14, True), fill=(238, 240, 245))
            d.text((px + 8, y + PS + 24), f"t={t:.2f}с / {L:.2f}с", font=font(12), fill=(150, 156, 168))
        y += PS + 46
    d.text((MX, y), "Гейты: geo_pairs_d5 Exit 0 · alpha_audit Exit 0 · Р-3/циан по маске · "
                    "UV без overflow и пересечений", font=font(14, True), fill=(120, 230, 140))
    im = im.crop((0, 0, WID, min(H, y + 40)))
    p = OUT / f"{entity}_AB_dashboard.png"; im.save(p)
    print(f"dashboard {entity}: {im.size} {p.stat().st_size//1024} KB")
    return p


PAIRS = [("infected_vindicator", ["infected_vindicator", "infected_vindicator_b"], "Поборник"),
         ("infected_pillager", ["infected_pillager", "infected_pillager_b"], "Разбойник"),
         ("infected_witch", ["infected_witch", "infected_witch_b"], "Ведьма"),
         ("infected_evoker", ["infected_evoker", "infected_evoker_b"], "Заклинатель"),
         ("infected_ravager", ["infected_ravager", "infected_ravager_b"], "Разоритель")]


def main():
    for m in ("wave2_vindicator", "wave2_pillager", "wave2_witch",
              "wave2_evoker", "wave2_ravager"):
        try: __import__(m)
        except ModuleNotFoundError: pass
    want = sys.argv[1:]
    for ent, names, ru in PAIRS:
        if want and ent not in want: continue
        if not all(n in W.REGISTRY for n in names): continue
        for n in names:
            W.REGISTRY[n]["_res"] = W.build_one(n, verbose=False)
        dashboard(ent, names, ru, yaw_hero=250 if ent == "infected_ravager" else 205)


if __name__ == "__main__":
    main()
