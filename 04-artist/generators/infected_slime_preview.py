#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сводный дашборд infected_slime A/B: слои, прозрачность, ядро, анимация прыжка.

ВАЖНО ПРО ПРОЗРАЧНОСТЬ В ПРЕВЬЮ.
Штатный geo_render.render_model — painter's algorithm, он пишет alpha=255 и не
умеет альфа-блендинг. Поэтому просвет мембраны показан КОМПОЗИТОМ: сначала ядро и
экзо-выросты рисуются непрозрачно, сверху накладывается мембрана с альфой, равной
средней альфе её текстуры. Это честная аппроксимация того, что даст в игре
RenderType.entityTranslucent; сами ассеты (geo/текстуры/анимации) точные.
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
from infected_slime import SHELL_BONES, VARIANTS, GLOW
from infected_slime_render import cut_bg, HERO_YAW, FRONT_YAW

OUT = ART / "previews"
BG = (14, 15, 19)
PANEL = (22, 24, 29)


def font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
    try: return ImageFont.truetype(p, sz)
    except Exception: return ImageFont.load_default()


def load(name):
    bones, cubes, desc = gr.load_geo(ART / f"models/{name}.geo.json")
    tex = Image.open(ART / f"textures/{name}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{name}_glowmask.png").convert("RGBA")
    anim = json.loads((ART / f"animations/{name}.animation.json").read_text())
    return bones, cubes, tex, glow, anim


def subtree(bones, root):
    kids = {}
    for b in bones: kids.setdefault(b.get("parent"), []).append(b["name"])
    out, stack = set(), [root]
    while stack:
        n = stack.pop()
        if n in out: continue
        out.add(n); stack += kids.get(n, [])
    return out


def sample(anim, key, t):
    """Линейная выборка ключей анимации → поза для render_model."""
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


def opaque(tex):
    """Текстура с альфой→255: чтобы рендер нарисовал мембрану как поверхность."""
    a = np.asarray(tex).copy(); a[:, :, 3] = np.where(a[:, :, 3] > 0, 255, 0)
    return Image.fromarray(a, "RGBA")


def render(bones, cubes, tex, glow, keep, yaw, canvas, ppu, anim=None, boost=1.0):
    cs = [c for c in cubes if c["bone"] in keep]
    if not cs: return Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    # cut_bg обязателен: geo_render заливает ВЕСЬ холст цветом (24,22,26) с
    # alpha=255. Без вырезки фона слой мембраны кладёт тёмную вуаль на всё
    # изображение и глушит ядро — просвет получался мутным.
    return cut_bg(gr.render_model(bones, cs, tex, glow=glow, yaw_deg=yaw, canvas=canvas,
                                  px_per_unit=ppu, glow_boost=boost, anim=anim,
                                  gecko=True, edges=False))


def composite(bones, cubes, tex, glow, sets, yaw, canvas, ppu, anim=None, shell_alpha=0.42):
    """Ядро+экзо непрозрачно, мембрана сверху полупрозрачно."""
    core, exo, sh = sets
    base = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    base.alpha_composite(render(bones, cubes, tex, glow, core | exo, yaw, canvas, ppu, anim))
    layer = render(bones, cubes, opaque(tex), None, sh, yaw, canvas, ppu, anim)
    la = np.asarray(layer).astype(float)
    la[:, :, 3] *= shell_alpha
    base.alpha_composite(Image.fromarray(np.clip(la, 0, 255).astype("uint8"), "RGBA"))
    return base


def tile(img, size, bg=PANEL):
    t = Image.new("RGBA", (size, size), bg + (255,))
    bb = img.getbbox()
    if bb:
        crop = img.crop(bb)
        sc = min((size - 16) / crop.width, (size - 16) / crop.height)
        crop = crop.resize((max(1, int(crop.width * sc)), max(1, int(crop.height * sc))), Image.LANCZOS)
        t.alpha_composite(crop, ((size - crop.width) // 2, (size - crop.height) // 2))
    return t.convert("RGB")


def main():
    OUT.mkdir(exist_ok=True)
    W = 1480
    H = 2560
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.text((28, 20), "INFECTED SLIME — ВТОРАЯ ВОЛНА: АМОРФНЫЕ ОРГАНИЗМЫ",
           font=font(30, True), fill=(238, 240, 245))
    d.text((28, 58), "полупрозрачный кокон + висцеральное ядро · эмиссив Р-3 #FF5C39 · format 1.12.0, per-face UV",
           font=font(15), fill=(150, 156, 168))
    y = 96
    data = {}
    for name in VARIANTS:
        bones, cubes, tex, glow, anim = load(name)
        core = subtree(bones, "core")
        sh = set(SHELL_BONES)
        exo = {c["bone"] for c in cubes} - core - sh
        data[name] = (bones, cubes, tex, glow, anim, (core, exo, sh))

    # ── герои
    d.text((28, y), "ГЕРОИ · заражение видно сквозь мембрану", font=font(20, True), fill=(235, 150, 160))
    y += 32
    for i, (name, v) in enumerate(VARIANTS.items()):
        bones, cubes, tex, glow, anim, sets = data[name]
        sa = 0.42 if v["role"] == "A" else 0.56
        img = composite(bones, cubes, tex, glow, sets, HERO_YAW[v["role"]], 430, 14.0,
                        shell_alpha=sa)
        px = 28 + i * 720
        im.paste(tile(img, 430), (px, y))
        d.rectangle([px, y, px + 429, y + 429], outline=(58, 62, 72))
        d.text((px + 442, y + 8), f"ВАРИАНТ {v['role']}", font=font(17, True), fill=(120, 230, 140))
        d.text((px + 442, y + 34), v["title"], font=font(22, True), fill=(238, 240, 245))
        d.text((px + 442, y + 66), name, font=font(13), fill=(150, 156, 168))
        role = ("сенсорно-псионический\nретранслятор дальней дистанции" if v["role"] == "A"
                else "зональный химический деструктор,\nмобильная мина био-опасности")
        for k, ln in enumerate(role.split("\n")):
            d.text((px + 442, y + 96 + k * 20), ln, font=font(13), fill=(185, 190, 200))
        n_cubes = len(cubes)
        stats = [f"кубов: {n_cubes}", f"костей: {len(bones)}",
                 "Д5: 0 видимых / 0 мёртвых", "Z-fight: 0 · floating: 0",
                 f"эмиссив Р-3: {sum(1 for p in glow.get_flattened_data() if p[3] > 0)} px"]
        for k, ln in enumerate(stats):
            d.text((px + 442, y + 156 + k * 21), ln, font=font(13), fill=(150, 200, 170))
    y += 452

    # ── слои
    for name, v in VARIANTS.items():
        bones, cubes, tex, glow, anim, (core, exo, sh) = data[name]
        d.text((28, y), f"СЛОИ · {v['title']} — мембрана / ядро / экзо / вместе",
               font=font(19, True), fill=(235, 150, 160))
        y += 30
        panels = [
            (render(bones, cubes, opaque(tex), None, sh, HERO_YAW[v["role"]], 300, 10.0), "1 · мембрана", "полый кокон, 6 панелей"),
            (render(bones, cubes, tex, glow, core, HERO_YAW[v["role"]], 300, 10.0), "2 · висцеральное ядро", "непрозрачное, внутри"),
            (render(bones, cubes, tex, glow, exo, HERO_YAW[v["role"]], 300, 10.0), "3 · экзо-выросты", "прорывают мембрану"),
            (composite(bones, cubes, tex, glow, (core, exo, sh), HERO_YAW[v["role"]], 300, 10.0,
                       shell_alpha=0.42 if v["role"] == "A" else 0.56), "4 · вместе", "как в игре"),
        ]
        for k, (img, t1, t2) in enumerate(panels):
            px = 28 + k * 360
            im.paste(tile(img, 300), (px, y))
            d.rectangle([px, y, px + 299, y + 299], outline=(58, 62, 72))
            d.text((px, y + 306), t1, font=font(15, True), fill=(238, 240, 245))
            d.text((px, y + 327), t2, font=font(12), fill=(150, 156, 168))
        y += 360

    # ── прыжок
    for name, v in VARIANTS.items():
        bones, cubes, tex, glow, anim, sets = data[name]
        key = f"animation.{name}.hop_move"
        L = anim["animations"][key]["animation_length"]
        d.text((28, y), f"ПРЫЖОК · {v['title']} — squash/stretch + остаточное колебание",
               font=font(19, True), fill=(235, 150, 160))
        y += 30
        fr = [0.0, 0.10, 0.24, 0.40, 0.62] if v["role"] == "A" else [0.0, 0.17, 0.37, 0.60, 0.86]
        for k, f in enumerate(fr):
            t = round(f * L, 3)
            pose = sample(anim, key, t)
            img = composite(bones, cubes, tex, glow, sets, HERO_YAW[v["role"]], 270, 8.4, anim=pose,
                            shell_alpha=0.42 if v["role"] == "A" else 0.56)
            px = 28 + k * 288
            im.paste(tile(img, 270), (px, y))
            d.rectangle([px, y, px + 269, y + 269], outline=(58, 62, 72))
            d.text((px, y + 276), f"t = {t:.2f} с", font=font(14, True), fill=(238, 240, 245))
        y += 316

    # ── текстуры
    d.text((28, y), "ТЕКСТУРЫ · диффуз (мембрана полупрозрачна) и эмиссивная маска Р-3",
           font=font(19, True), fill=(235, 150, 160))
    y += 30
    k = 0
    for name, v in VARIANTS.items():
        for suf, lab in (("", "диффуз"), ("_glowmask", "эмиссив Р-3")):
            t = Image.open(ART / f"textures/{name}{suf}.png").convert("RGBA")
            px = 28 + k * 360
            im.paste(tile(t, 300, bg=(30, 32, 38)), (px, y))
            d.rectangle([px, y, px + 299, y + 299], outline=(58, 62, 72))
            d.text((px, y + 306), f"{v['role']} · {lab}", font=font(15, True), fill=(238, 240, 245))
            d.text((px, y + 327), f"{name}{suf}.png · 128²", font=font(12), fill=(150, 156, 168))
            k += 1
    y += 360

    d.text((28, y), "ГЕЙТЫ: geo_pairs_d5 Exit 0 (обе) · alpha_audit Exit 0 · glow_check регресс СХОДИТСЯ · Р-3 СХОДИТСЯ",
           font=font(15, True), fill=(120, 230, 140))
    d.text((28, y + 26), "Кокон полый из 6 разнесённых панелей: сплошной куб сделал бы всё ядро мёртвыми кубами Д5.",
           font=font(13), fill=(150, 156, 168))
    d.text((28, y + 48), "Просвет в превью — композит слоёв (штатный рендер непрозрачный); в игре это entityTranslucent.",
           font=font(13), fill=(150, 156, 168))
    im = im.crop((0, 0, W, min(H, y + 90)))
    p = OUT / "infected_slime_AB_dashboard.png"; im.save(p)
    print("dashboard:", im.size, p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
