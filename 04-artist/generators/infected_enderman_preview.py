#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сводный превью-дашборд заражённого Эндермена (варианты A и B).

Изометрия обоих силуэтов со всех сторон + позы всех анимаций + текстурный стек.
Отдельно: hero-лист «два силуэта рядом» и разрез «каркас хоста vs аддитивный паразит».
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr

F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 16)
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 21)
BG = (16, 14, 20); PANEL = (26, 23, 31)
A = "infected_enderman"; B = "infected_enderman_b"
HOST = {"host_body", "host_head", "host_arm_r", "host_arm_l", "host_leg_r", "host_leg_l"}


def load(name):
    b, c, _ = gr.load_geo(str(ART / f"models/{name}.geo.json"))
    tex = Image.open(ART / f"textures/{name}.png").convert("RGBA")
    glow = Image.open(ART / f"textures/{name}_glowmask.png").convert("RGBA")
    anims = json.loads((ART / f"animations/{name}.animation.json").read_text())["animations"]
    return b, c, tex, glow, anims


def sample_pose(anim, t):
    pose = {}
    for bn, tracks in anim["bones"].items():
        d = {}
        for key in ("rotation", "scale", "position"):
            if key not in tracks: continue
            ks = sorted((float(k), v) for k, v in tracks[key].items())
            if t <= ks[0][0]: val = ks[0][1]
            elif t >= ks[-1][0]: val = ks[-1][1]
            else:
                val = ks[-1][1]
                for i in range(len(ks) - 1):
                    if ks[i][0] <= t <= ks[i + 1][0]:
                        f = (t - ks[i][0]) / max(1e-6, ks[i + 1][0] - ks[i][0])
                        val = [ks[i][1][j] + (ks[i + 1][1][j] - ks[i][1][j]) * f for j in range(3)]
                        break
            d[key] = val
        pose[bn] = d
    return pose


def shot(name, yaw, pose=None, S=330, ppu=None, edges=False):
    b, c, tex, glow, _ = load(name)
    return gr.render_model(b, c, tex, glow, yaw_deg=yaw, canvas=S,
                           px_per_unit=ppu or S / 60.0, glow_boost=1.35,
                           anim=pose, gecko=True, edges=edges).convert("RGB")


def cell(sheet, x, y, img, caption, sub=None):
    d = ImageDraw.Draw(sheet)
    d.rectangle([x, y, x + img.width, y + img.height], fill=PANEL)
    sheet.paste(img, (x, y))
    d.rectangle([x, y, x + img.width, y + img.height], outline=(52, 46, 62))
    d.text((x + 6, y + img.height + 4), caption, fill=(226, 216, 226), font=F)
    if sub: d.text((x + 6, y + img.height + 20), sub, fill=(150, 142, 160), font=FS)


def band(sheet, y, text, color):
    d = ImageDraw.Draw(sheet)
    d.rectangle([10, y, sheet.width - 10, y + 24], fill=(34, 29, 42))
    d.text((18, y + 4), text, fill=color, font=FB)


def dashboard():
    S = 330; GAP = 10; PAD = 10
    W = PAD * 2 + S * 4 + GAP * 3
    rows = 4
    H = 56 + rows * (26 + S + 40) + 250
    sheet = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(sheet)
    d.text((PAD, 10), "ЗАРАЖЁННЫЙ ЭНДЕРМЕН — Вторая волна мутаций Улья · варианты A и B", fill=(240, 232, 240), font=FT)
    d.text((PAD, 36), "каркас Эндермена сохранён как база · паразит Carnis наращён аддитивно · эмиссив Р-3 #FF5C39", fill=(158, 150, 170), font=F)
    _, _, _, _, anA = load(A); _, _, _, _, anB = load(B)
    y = 56
    # ── A: изометрия
    band(sheet, y, "ВАРИАНТ A · «Rift Stalker» (infected_enderman) — 63 куба · охотник, квадропедальная кинематика", (255, 150, 110)); y += 26
    for i, yaw in enumerate((195, 150, 240, 20)):
        cell(sheet, PAD + i * (S + GAP), y, shot(A, yaw, sample_pose(anA[f"animation.{A}.idle"], 0.0), S),
             f"idle · yaw {yaw}°", "сгорбленная стойка, серпы у земли")
    y += S + 40
    # ── A: позы
    band(sheet, y, "ВАРИАНТ A · стек анимаций GeckoLib", (255, 150, 110)); y += 26
    posesA = [("stalk_walk", 0.25, 160, "асимметричная походка"),
              ("chase_run", 0.25, 160, "галоп с опорой на серпы"),
              ("pounce_strike", 0.32, 160, "выпад + секущий захлёст"),
              ("death", 1.4, 160, "декомпрессия хребта")]
    for i, (k, t, yaw, sub) in enumerate(posesA):
        cell(sheet, PAD + i * (S + GAP), y, shot(A, yaw, sample_pose(anA[f"animation.{A}.{k}"], t), S),
             f"{k} · t={t}s", sub)
    y += S + 40
    # ── B: изометрия
    band(sheet, y, "ВАРИАНТ B · «Void Resonator» (infected_enderman_b) — 66 кубов · пси-кастер, резонансная камера", (150, 190, 255)); y += 26
    for i, yaw in enumerate((195, 150, 240, 20)):
        cell(sheet, PAD + i * (S + GAP), y, shot(B, yaw, sample_pose(anB[f"animation.{B}.idle"], 2.0), S),
             f"idle · yaw {yaw}°", "прямая стойка, камера приоткрыта")
    y += S + 40
    # ── B: позы
    band(sheet, y, "ВАРИАНТ B · стек анимаций GeckoLib", (150, 190, 255)); y += 26
    posesB = [("idle", 0.0, 195, "камера сомкнута"),
              ("teleport_twitch", 0.3, 195, "фазовые микро-смещения"),
              ("acoustic_pulse", 1.0, 195, "створки распахнуты, шпили в резонансе"),
              ("death", 1.6, 195, "схлопывание камеры")]
    for i, (k, t, yaw, sub) in enumerate(posesB):
        cell(sheet, PAD + i * (S + GAP), y, shot(B, yaw, sample_pose(anB[f"animation.{B}.{k}"], t), S),
             f"{k} · t={t}s", sub)
    y += S + 40
    # ── текстурный стек
    band(sheet, y, "ТЕКСТУРНЫЙ СТЕК · диффуз (канон биомассы Улья + хитин Пустоты) и эмиссив Р-3 (255,92,57)", (210, 200, 220)); y += 26
    import numpy as np
    for i, (nm, suf, cap) in enumerate([(A, "", "A · диффуз 256² (кроп по UV)"), (A, "_glowmask", "A · эмиссив Р-3"),
                                        (B, "", "B · диффуз 256² (кроп по UV)"), (B, "_glowmask", "B · эмиссив Р-3")]):
        ref = Image.open(ART / f"textures/{nm}.png").convert("RGBA")
        aa = np.asarray(ref)[:, :, 3]; yy, xx = np.nonzero(aa)
        box = (int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1)
        im = Image.open(ART / f"textures/{nm}{suf}.png").convert("RGBA").crop(box)
        bg = Image.new("RGBA", im.size, (12, 10, 16)); bg.alpha_composite(im)
        sc = min(300 / im.width, 190 / im.height)
        cell(sheet, PAD + i * (S + GAP), y,
             bg.convert("RGB").resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.NEAREST), cap)
    sheet.save(ART / "previews/infected_enderman_AB_dashboard.png")
    print("dashboard:", sheet.size)


def hero():
    S = 520; W = S * 2 + 30; H = S + 150
    sheet = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(sheet)
    d.text((14, 12), "INFECTED ENDERMAN · Rift Stalker  ⟷  Void Resonator", fill=(240, 232, 240), font=FT)
    _, _, _, _, anA = load(A); _, _, _, _, anB = load(B)
    sheet.paste(shot(A, 145, sample_pose(anA[f"animation.{A}.idle"], 0.0), S, S / 66.0), (10, 48))
    sheet.paste(shot(B, 200, sample_pose(anB[f"animation.{B}.acoustic_pulse"], 1.0), S, S / 66.0), (S + 20, 48))
    d.text((14, S + 56), "A · «Rift Stalker» — 63 куба", fill=(255, 150, 110), font=FB)
    d.text((14, S + 78), "гипертрофированные серпы до земли, экзо-позвоночник,", fill=(170, 162, 180), font=F)
    d.text((14, S + 96), "шпоры суставов, шея вперёд — охотник ближней дистанции", fill=(170, 162, 180), font=F)
    d.text((S + 24, S + 56), "B · «Void Resonator» — 66 кубов", fill=(150, 190, 255), font=FB)
    d.text((S + 24, S + 78), "торакальная резонансная камера, шпили-камертоны,", fill=(170, 162, 180), font=F)
    d.text((S + 24, S + 96), "череп запрокинут, фаланги разведены — пси-кастер (каст)", fill=(170, 162, 180), font=F)
    sheet.save(ART / "previews/infected_enderman_AB_hero.png")
    print("hero:", sheet.size)


def host_vs_parasite():
    """Доказательство аддитивности: чистый каркас хоста → + паразитические структуры."""
    S = 360; W = S * 4 + 50; H = S + 110
    sheet = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(sheet)
    d.text((14, 10), "АРХИТЕКТУРА: ванильный каркас Эндермена (база) + аддитивный паразит Carnis", fill=(240, 232, 240), font=FB)
    x = 10
    for nm, tag in ((A, "A"), (B, "B")):
        b, c, tex, glow, an = load(nm)
        pose = sample_pose(an[f"animation.{nm}.idle"], 0.0)
        host_cubes = [cc for cc in c if cc["bone"] in HOST]
        full = gr.render_model(b, c, tex, glow, yaw_deg=195, canvas=S, px_per_unit=S / 54.0,
                               glow_boost=1.35, anim=pose, gecko=True).convert("RGB")
        hostonly = gr.render_model(b, host_cubes, tex, None, yaw_deg=195, canvas=S, px_per_unit=S / 54.0,
                                   anim=pose, gecko=True).convert("RGB")
        cell(sheet, x, 40, hostonly, f"{tag} · только каркас хоста (6 кубов)", "void-хитин, ванильные габариты")
        cell(sheet, x + S + 10, 40, full, f"{tag} · + паразит ({len(c)-len(host_cubes)} кубов)", "inflate 0.02..0.04 поверх базы")
        x += 2 * S + 30
    sheet.save(ART / "previews/infected_enderman_AB_layers.png")
    print("layers:", sheet.size)


if __name__ == "__main__":
    dashboard(); hero(); host_vs_parasite()
