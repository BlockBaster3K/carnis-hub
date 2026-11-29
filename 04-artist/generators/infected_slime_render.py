#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Чистый рендер infected_slime A/B — без дашборда, крупные кадры.

Отличия от infected_slime_preview.py:
  1. Ракурс подобран по факту: глаз (A) и доминантная пустула (B) выходят на
     переднюю грань −Z, которая смотрит в камеру при yaw ≈ 225. В дашборде B
     стоял на yaw 150 — показывал спину, пустулу было не видно.
  2. Фон штатного рендера ВЫРЕЗАЕТСЯ перед композитом. geo_render.paint_model
     заливает весь холст цветом (24,22,26) и пишет alpha=255; если класть такой
     слой поверх ядра, тёмная вуаль ложится на ВСЁ изображение и глушит ядро.
     Здесь фон обнуляется по точному совпадению цвета, вуали нет.
  3. Крупный масштаб (px_per_unit 26 против 12 в дашборде) — виден радиальный
     рисунок радужки и микротрещины субстрата.

Просвет — композит слоёв: ядро непрозрачно, мембрана сверху с её альфой.
Это аппроксимация RenderType.entityTranslucent; сами ассеты точные.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
from infected_slime import SHELL_BONES, VARIANTS

OUT = ART / "previews"
BG = (16, 17, 21)
PANEL = (26, 28, 34)
RENDER_BG = (24, 22, 26)          # чем geo_render заливает холст
HERO_YAW = {"A": 202, "B": 250}   # 3/4: видно переднюю грань + бок
FRONT_YAW = 225
SHELL_A = {"A": 0.42, "B": 0.56}


def font(sz, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
    try: return ImageFont.truetype(p, sz)
    except Exception: return ImageFont.load_default()


def load(name):
    bones, cubes, _ = gr.load_geo(ART / f"models/{name}.geo.json")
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


def cut_bg(img):
    """Обнулить альфу там, где штатный рендер залил холст своим фоном."""
    a = np.asarray(img).copy()
    bg = ((a[:, :, 0] == RENDER_BG[0]) & (a[:, :, 1] == RENDER_BG[1])
          & (a[:, :, 2] == RENDER_BG[2]))
    a[bg, 3] = 0
    return Image.fromarray(a, "RGBA")


def opaque(tex):
    a = np.asarray(tex).copy(); a[:, :, 3] = np.where(a[:, :, 3] > 0, 255, 0)
    return Image.fromarray(a, "RGBA")


def draw(bones, cubes, tex, glow, keep, yaw, canvas, ppu, pose=None, boost=1.0):
    cs = [c for c in cubes if c["bone"] in keep]
    if not cs: return Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    return cut_bg(gr.render_model(bones, cs, tex, glow=glow, yaw_deg=yaw, canvas=canvas,
                                  px_per_unit=ppu, glow_boost=boost, anim=pose,
                                  gecko=True, edges=False))


def shot(bones, cubes, tex, glow, sets, yaw, canvas, ppu, pose=None, shell_alpha=0.42,
         membrane=True):
    core, exo, sh = sets
    base = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    base.alpha_composite(draw(bones, cubes, tex, glow, core | exo, yaw, canvas, ppu, pose))
    if membrane:
        layer = draw(bones, cubes, opaque(tex), None, sh, yaw, canvas, ppu, pose)
        la = np.asarray(layer).astype(float)
        la[:, :, 3] *= shell_alpha
        base.alpha_composite(Image.fromarray(np.clip(la, 0, 255).astype("uint8"), "RGBA"))
    return base


def place(img, size, pad=18):
    """Вписать рендер в панель size×size без обрезки, по центру."""
    t = Image.new("RGB", (size, size), PANEL)
    bb = img.getbbox()
    if bb:
        crop = img.crop(bb)
        sc = min((size - 2 * pad) / crop.width, (size - 2 * pad) / crop.height)
        crop = crop.resize((max(1, round(crop.width * sc)), max(1, round(crop.height * sc))),
                           Image.LANCZOS)
        t.paste(crop, ((size - crop.width) // 2, (size - crop.height) // 2), crop)
    return t


def audit_bg_safety(tex):
    """Может ли тексель после шейдинга попасть ровно в цвет фона? Тогда cut_bg
    проел бы дырку в модели. Проверяем пересечение интервалов допустимого shade."""
    a = np.asarray(tex.convert("RGBA")).astype(float)
    m = a[:, :, 3] > 0
    rgb = a[:, :, :3][m]
    lo = np.array(RENDER_BG, float) / 1.12 - 0.5
    hi = np.array(RENDER_BG, float) / 0.66 + 0.5
    box = np.all((rgb >= lo) & (rgb <= hi), axis=1)
    cand = rgb[box]
    hits = 0
    for r, g, b in cand:
        iv = []
        for v, tgt in zip((r, g, b), RENDER_BG):
            if v <= 0: iv.append((0.66, 1.12)); continue
            iv.append(((tgt - 0.5) / v, (tgt + 0.5) / v))
        s0 = max(0.66, max(x[0] for x in iv)); s1 = min(1.12, min(x[1] for x in iv))
        if s0 <= s1: hits += 1
    return hits


def main():
    OUT.mkdir(exist_ok=True)
    data = {}
    for name, v in VARIANTS.items():
        bones, cubes, tex, glow, anim = load(name)
        core = subtree(bones, "core"); sh = set(SHELL_BONES)
        exo = {c["bone"] for c in cubes} - core - sh
        data[name] = dict(bones=bones, cubes=cubes, tex=tex, glow=glow, anim=anim,
                          sets=(core, exo, sh), v=v)
        amb = audit_bg_safety(tex)
        print(f"  {name}: текселей, способных совпасть с фоном после шейдинга = {amb}")
        assert amb == 0, "cut_bg может проесть модель — нужен другой способ вырезки фона"

    # ── главный лист: idle + атака, крупно
    W, S, GAP, MX = 1560, 730, 40, 30
    H = 96 + S + 74 + S + 78
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.text((MX, 22), "INFECTED SLIME · РЕНДЕР ОБОИХ ВАРИАНТОВ",
           font=font(31, True), fill=(238, 240, 245))
    d.text((MX, 62), "полупрозрачный кокон + висцеральное ядро · эмиссив Р-3 #FF5C39 · "
                     "просвет = композит слоёв (в игре entityTranslucent)",
           font=font(15), fill=(150, 156, 168))

    rows = [("idle", "В ПОКОЕ · idle"), ("attack", "АТАКА")]
    y = 96
    for ri, (mode, label) in enumerate(rows):
        d.text((MX, y), label if mode == "idle" else
               "АТАКА · A: gaze_attack (глаз выдвинут, зрачок расширен) · "
               "B: caustic_spew (контракция, выброс из жерл)",
               font=font(19, True), fill=(235, 150, 160))
        y += 30
        for i, (name, D) in enumerate(data.items()):
            v = D["v"]; role = v["role"]
            pose = None
            if mode == "attack":
                key = f"animation.{name}." + ("gaze_attack" if role == "A" else "caustic_spew")
                # точный пик: у A плато выдвижения 0.16…0.55; у B спазм cocoon
                # 0.74/1.26/0.74 и жерла ×1.7 достигаются на t=0.12, к 0.40 уже отпущено
                pose = sample(D["anim"], key, 0.30 if role == "A" else 0.12)
            img = shot(D["bones"], D["cubes"], D["tex"], D["glow"], D["sets"],
                       HERO_YAW[role], 1100, 26.0, pose=pose, shell_alpha=SHELL_A[role])
            px = MX + i * (S + GAP + 10)
            im.paste(place(img, S), (px, y))
            d.rectangle([px, y, px + S - 1, y + S - 1], outline=(58, 62, 72))
            tag = f"{role} · {v['title']}"
            d.rectangle([px + 12, y + 12, px + 12 + 15 + 11 * len(tag), y + 44], fill=(18, 19, 24))
            d.text((px + 20, y + 18), tag, font=font(18, True), fill=(120, 230, 140))
            sub = f"{name} · {len(D['cubes'])} кубов · {len(D['bones'])} костей"
            d.text((px + 20, y + S - 32), sub, font=font(14), fill=(170, 176, 188))
        y += S + 44
    d.text((MX, y + 6), "Кокон полый из 6 разнесённых панелей — сплошной куб сделал бы всё ядро "
                        "«мёртвыми кубами» Д5. Панели идут в geo последними: иначе depth-тест отсёк бы ядро.",
           font=font(14), fill=(150, 156, 168))
    p = OUT / "infected_slime_AB_render.png"; im.save(p)
    print("render:", im.size, p.stat().st_size // 1024, "KB")

    # ── обход 360° по каждому варианту + вид без мембраны
    for name, D in data.items():
        v = D["v"]; role = v["role"]
        yaws = [FRONT_YAW + k * 60 for k in range(6)]
        T, MX2 = 250, 20
        W2 = MX2 * 2 + T * 6
        H2 = 74 + T + 40 + T + 46
        s = Image.new("RGB", (W2, H2), BG); dd = ImageDraw.Draw(s)
        dd.text((MX2, 18), f"{role} · {v['title']} — обход 360° и анатомия",
                font=font(24, True), fill=(238, 240, 245))
        dd.text((MX2, 50), f"{name} · передняя грань (глаз / пустула) смотрит в камеру при yaw 225",
                font=font(14), fill=(150, 156, 168))
        for k, yw in enumerate(yaws):
            img = shot(D["bones"], D["cubes"], D["tex"], D["glow"], D["sets"],
                       yw % 360, 520, 15.0, shell_alpha=SHELL_A[role])
            px = MX2 + k * T
            s.paste(place(img, T, pad=10), (px, 74))
            dd.rectangle([px, 74, px + T - 1, 74 + T - 1], outline=(58, 62, 72))
            dd.text((px + 8, 74 + T + 6), f"yaw {yw % 360}°", font=font(14, True), fill=(210, 214, 224))
        core, exo, sh = D["sets"]
        panels = [
            (shot(D["bones"], D["cubes"], D["tex"], D["glow"], D["sets"], HERO_YAW[role],
                  520, 15.0, shell_alpha=SHELL_A[role]), "как в игре"),
            (shot(D["bones"], D["cubes"], D["tex"], D["glow"], D["sets"], HERO_YAW[role],
                  520, 15.0, membrane=False), "мембрана снята — ядро"),
            (draw(D["bones"], D["cubes"], opaque(D["tex"]), None, sh, HERO_YAW[role], 520, 15.0),
             "только мембрана"),
            (draw(D["bones"], D["cubes"], D["tex"], D["glow"], exo, HERO_YAW[role], 520, 15.0),
             "только экзо-выросты"),
        ]
        for k, (img, lab) in enumerate(panels):
            px = MX2 + k * (T + 12)
            s.paste(place(img, T, pad=10), (px, 74 + T + 40))
            dd.rectangle([px, 74 + T + 40, px + T - 1, 74 + T + 40 + T - 1], outline=(58, 62, 72))
            dd.text((px + 8, 74 + T + 40 + T + 6), lab, font=font(14, True), fill=(210, 214, 224))
        suf = "A" if role == "A" else "B"
        p2 = OUT / f"infected_slime_{suf}_turntable.png"; s.save(p2)
        print(f"turntable {suf}:", s.size, p2.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
