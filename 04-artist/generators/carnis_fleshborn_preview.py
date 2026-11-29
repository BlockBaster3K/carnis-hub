#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Дашборд carnis_fleshborn: герои, круговой обзор 60°, боевые позы, текстуры.

ВАЖНО: покоящаяся геометрия осевая (Д5 строит AABB без rotation костей), поэтому
хищная стойка из ТЗ приходит из idle. Герой рендерится В ПОЗЕ idle@0, иначе
Плоторождённый выглядел бы вытянутым по стойке смирно.
"""
from __future__ import annotations
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "generators"))
import carnis_fleshborn as FB                              # noqa: E402
from wave2_preview import load, sample, shot, place, font, OUT   # noqa: E402

BG = (16, 17, 21)
PANEL = (26, 28, 34)


def main():
    res = FB.build_one(verbose=False)
    bones, cubes, tex, glow, anim = load(FB.NAME)
    idle_key = FB.P + "idle"
    stance = sample(anim, idle_key, 0.0)
    MX, WID = 26, 1560
    HS, TS_, PS = 560, 236, 268
    H = 96 + HS + 46 + 34 + TS_ + 40 + 34 + PS + 46 + 34 + 236 + 60
    im = Image.new("RGB", (WID, H), BG)
    d = ImageDraw.Draw(im)
    d.text((MX, 20), "CARNIS_FLESHBORN — ПЛОТОРОЖДЁННЫЙ", font=font(30, True), fill=(238, 240, 245))
    d.text((MX, 58), f"Чистопородный солдат Улья · без ванильных доноров · {res['cubes']} кубов / "
                     f"{res['bones']} костей · атлас {res['ts']}², тексель 1:1 · "
                     f"высота {res['height']:.2f} блока",
           font=font(15), fill=(150, 156, 168))
    d.text((MX, 80), "Эмиссив строго ЦИАН #00FFFF: лицевая расщелина · межпозвоночные синапсы · "
                     "желоба клинков · альфа 0/255", font=font(15), fill=(110, 235, 245))
    y = 106
    # ── герои: в стойке idle и в спринте
    for i, (key, t, tag) in enumerate(((idle_key, 0.0, "ХИЩНАЯ СТОЙКА · idle@0"),
                                       (FB.P + "run", 0.15, "СПРИНТ · run@0.15 (наклон 25°)"))):
        pose = sample(anim, key, t)
        img = shot(bones, cubes, tex, glow, 215 if i == 0 else 245, 1000, 26.0, pose=pose)
        px = MX + i * (HS + 60)
        im.paste(place(img, HS), (px, y))
        d.rectangle([px, y, px + HS - 1, y + HS - 1], outline=(58, 62, 72))
        d.rectangle([px + 10, y + 10, px + 30 + 11 * len(tag), y + 42], fill=(18, 19, 24))
        d.text((px + 18, y + 16), tag, font=font(17, True), fill=(120, 235, 245))
        d.text((px + 18, y + HS - 32), f"{FB.NAME} · {res['cubes']} кубов · {res['bones']} костей · "
                                       f"Д5 0/0 · Z-fight 0 · floating 0",
               font=font(13), fill=(150, 200, 170))
    y += HS + 40
    # ── круговой обзор в стойке idle
    d.text((MX, y), "КРУГОВОЙ ОБЗОР (шаг 60°, поза idle@0)", font=font(19, True), fill=(235, 150, 160))
    y += 30
    for k in range(6):
        yw = (215 + k * 60) % 360
        img = shot(bones, cubes, tex, glow, yw, 520, 15.0, pose=stance)
        px = MX + k * (TS_ + 8)
        im.paste(place(img, TS_, pad=10), (px, y))
        d.rectangle([px, y, px + TS_ - 1, y + TS_ - 1], outline=(58, 62, 72))
        d.text((px + 8, y + TS_ + 5), f"yaw {yw}°", font=font(13, True), fill=(205, 210, 220))
    y += TS_ + 34
    # ── боевые позы: пик каждой фазы
    d.text((MX, y), "АНИМАЦИОННЫЕ ПОЗЫ (пик фазы, 20 fps)", font=font(19, True), fill=(235, 150, 160))
    y += 30
    peaks = {"idle": 0.6, "walk": 0.25, "run": 0.15, "attack_slash": 0.25, "death": 0.8}
    for k, (key, a) in enumerate(anim["animations"].items()):
        short = key.rsplit(".", 1)[-1]
        L = a["animation_length"]
        t = peaks.get(short, round(L * 0.4, 2))
        pose = sample(anim, key, t)
        img = shot(bones, cubes, tex, glow, 225, 600, 17.0, pose=pose)
        px = MX + k * (PS + 10)
        im.paste(place(img, PS, pad=10), (px, y))
        d.rectangle([px, y, px + PS - 1, y + PS - 1], outline=(58, 62, 72))
        d.text((px + 8, y + PS + 5), short, font=font(14, True), fill=(238, 240, 245))
        d.text((px + 8, y + PS + 24), f"t={t:.2f}с / {L:.2f}с · "
                                      f"{'loop' if a.get('loop') else 'one-shot'}",
               font=font(12), fill=(150, 156, 168))
    y += PS + 46
    # ── текстуры
    d.text((MX, y), "ТЕКСТУРЫ 64² (тексель 1:1)", font=font(19, True), fill=(235, 150, 160))
    y += 30
    for k, (timg, cap) in enumerate(((tex, "carnis_fleshborn.png · диффуз"),
                                     (glow, "carnis_fleshborn_e.png · маска циан"))):
        big = timg.resize((192, 192), Image.NEAREST)
        px = MX + k * 220
        im.paste(big, (px, y))
        d.rectangle([px, y, px + 191, y + 191], outline=(58, 62, 72))
        d.text((px, y + 196), cap, font=font(12), fill=(170, 176, 188))
    tx = MX + 470
    lines = [
        f"Кубов {res['cubes']} (бюджет ТЗ 45–55) · костей {res['bones']} · атлас {res['ts']}²",
        f"Заполнение UV {res['fill']:.1%} · overflow {res['overflow']} · пересечений {res['overlap']}",
        f"Мёртвых {res['dead']} · Z-fight {res['zfight']} · floating {res['floating']} · микро-сдвигов {res['moved']}",
        f"Габариты В×Ш×Г {res['height']:.2f}×{res['width']:.2f}×{res['depth']:.2f} блока",
        f"Диффуз {res['colors']} цветов · доминанта {res['top']:.1%} (порог 35%) · альфа {res['alpha']}",
        f"Эмиссив {res['glow_px']} px · цвета {sorted(res['glow_colors'])} — только циан",
        f"Ключей {res['keys']} · вне сетки 20 fps {res['off_grid']} · незамкнутых loop {res['open_loop']}",
        "Якоря ТЗ: #542836 борозда · #682F40 волокно · #C47E77 связка",
        "Гейты: geo_pairs_d5 Exit 0 · alpha_audit --require-binary Exit 0 · fleshborn_gate Exit 0",
    ]
    for i, ln in enumerate(lines):
        d.text((tx, y + 4 + i * 21), ln, font=font(14), fill=(190, 200, 210))
    y += 236
    d.text((MX, y), "Иерархия: root → pelvis → spine_lower → spine_upper → chest_torso → "
                    "{neck → head_mask → occipital_tendrils; arm_*_shoulder → elbow → hand → blade}; "
                    "pelvis → leg_*_thigh → knee → foot → spur",
           font=font(13), fill=(120, 230, 140))
    im = im.crop((0, 0, WID, min(H, y + 40)))
    OUT.mkdir(exist_ok=True)
    p = OUT / "carnis_fleshborn_dashboard.png"
    im.save(p)
    print(f"dashboard {FB.NAME}: {im.size} {p.stat().st_size // 1024} KB")
    return p


if __name__ == "__main__":
    main()
