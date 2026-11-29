#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 7 rev2 — правки Директора:
 1) бюджет кубов ×2 (ТЗ 36–44 -> 72–88): сделано 84 куба;
 2) броня не должна быть монотонной — богатая покраска: панельные швы, заклёпки, фаски,
    потёртости, прожилки плоти, поры, зерно кости, блики стекла;
 3) УБРАНЫ 4 «палки» (зубцы камертонов) со шлема — вместо них гребень-дуга и резонаторные диски;
 4) Z-fighting: уникальный inflate у каждого куба + численная проверка совпадающих плоскостей.
Кости biped и идентификатор как в jar -> drop-in. Эмиссив ЦИАН #00FFFF (cyan_all).
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
from collections import Counter
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check

NAME = "neuro_resonator_armor"
IDENT = "geometry.carnis.neuro_armor"
TS = 128

# якоря jar: neuro_armor.png (55,64,63); layer_1 (41,52,59)..(61,72,79), (115,38,48), (41,124,130)
RAMPS = {
    "steel":  [(38, 47, 54), (46, 57, 64), (55, 64, 63), (61, 72, 79), (74, 86, 92), (92, 105, 110)],
    "dark":   [(24, 30, 34), (32, 40, 45), (41, 52, 59), (50, 61, 68), (60, 71, 78)],
    "flesh":  [(62, 20, 28), (84, 27, 36), (115, 38, 48), (138, 50, 60), (160, 68, 76), (186, 92, 96)],
    "teal":   [(20, 62, 66), (28, 84, 88), (41, 124, 130), (58, 158, 164), (86, 196, 202)],
    "bone":   [(69, 9, 17), (138, 126, 104), (176, 163, 137), (209, 196, 165), (255, 248, 234)],
}
SHADE = {"up": 1.0, "north": 0.66, "south": 0.48, "east": 0.80, "west": 0.40, "down": 0.18}


def h2(x, y, s):
    n = (x * 374761393 + y * 668265263 + s * 1274126177) & 0x7FFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def fbm(x, y, s):
    return (math.sin((x + s) * 0.55) + math.sin((y - s) * 0.41) + math.sin((x + y) * 0.29 + s)) / 3.0


def clamp(v): return max(0, min(255, int(v)))


def paint(lookup, cubes, W, H):
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    matby = {c["bone"]: c["mat"] for c in cubes}
    for (bn, face), (u, v, w, h) in lookup.items():
        mat = matby[bn]; ramp = RAMPS[mat]; seed = sum(bn.encode()) % 97
        base = SHADE[face]
        for j in range(h):
            for i in range(w):
                X, Y = u + i, v + j
                n = fbm(X, Y, seed)
                t = max(0.0, min(0.999, base * 0.80 + 0.20 + n * 0.15))
                r, g, b = ramp[min(len(ramp) - 1, int(t * len(ramp)))]
                d = n * 4.0

                if mat in ("steel", "dark"):
                    d += math.sin(Y * 1.7 + seed) * 3.5                      # шлифовка металла
                    d += fbm(X * 0.5, Y * 0.5, seed + 17) * 7                 # пятна воронения
                    if w >= 6 and i == w // 2: d -= 24                        # панельный шов
                    if h >= 6 and j == h // 2: d -= 20
                    if w >= 8 and i in (1, w - 2): d -= 8                     # кант панели
                    if j == 0: d += 16                                        # фаска сверху
                    if j == h - 1: d -= 18
                    if i == 0: d += 8
                    if i == w - 1: d -= 10
                    if w >= 4 and h >= 4 and (i, j) in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)):
                        r, g, b = ramp[-1]; d = 14                            # заклёпка
                    if w >= 5 and h >= 5 and (i, j) in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)):
                        d -= 20                                               # тень у заклёпки
                    hs = h2(X, Y, seed)
                    if hs > 0.975: d += 26                                    # потёртость до металла
                    if hs < 0.02: d -= 20                                     # выбоина
                    if h2(X // 2, Y, seed + 31) > 0.965: d -= 16              # грязь в порах
                elif mat == "flesh":
                    vein = 1.0 - min(1.0, abs(fbm(X * 1.3, Y * 1.3, seed + 7)) / 0.14)
                    if vein > 0.45:
                        k = (vein - 0.45) / 0.55
                        r = r * (1 - k) + 196 * k; g = g * (1 - k) + 104 * k; b = b * (1 - k) + 108 * k
                    if h2(X, Y, seed + 5) > 0.90: d -= 22                     # пора
                    if h2(X, Y, seed + 11) > 0.975:
                        r, g, b = (150, 62, 70); d = 4                        # узелок
                    if j == h - 1: d -= 10
                elif mat == "teal":
                    cx, cy = (w - 1) / 2, (h - 1) / 2
                    dist = math.hypot(i - cx, j - cy) / max(1.0, math.hypot(cx, cy))
                    r, g, b = ramp[min(len(ramp) - 1, int((1.0 - dist * 0.8) * len(ramp)))]
                    ring = 1.0 - min(1.0, abs((dist * 3.0) % 1.0 - 0.5) / 0.12)
                    d += ring * 20                                            # концентрическая трассировка
                    if i <= 1 and j <= 1: d += 22                             # блик стекла
                elif mat == "bone":
                    # шире используем рампу (иначе кость выходит плоским кремом)
                    tb = max(0.0, min(0.999, base * 0.62 + 0.16 + n * 0.30))
                    r, g, b = ramp[min(len(ramp) - 1, int(tb * len(ramp)))]
                    d = math.sin(X * 2.3 + seed) * 11 + math.sin(Y * 0.9 + seed) * 5   # продольное зерно
                    if j >= h - 2: d -= 26                                    # затемнение к основанию
                    if j == 0: d += 16
                    if i == 0: d += 7
                    if i == w - 1: d -= 9
                    hb = h2(X, Y, seed + 3)
                    if hb > 0.955: d -= 30                                    # трещина
                    if hb < 0.03: d -= 16                                     # скол
                    if h2(X, Y // 3, seed + 19) > 0.94: d += 12               # блик на гребне
                tp[X, Y] = (clamp(r + d), clamp(g + d), clamp(b + d), 255)
    return tex


def C(cubes, bone, parent, o, s, mat, inf, pivot=None):
    cubes.append(dict(bone=bone, parent=parent, pivot=pivot or [o[0] + s[0] / 2, o[1] + s[1] / 2, o[2] + s[2] / 2],
                      origin=[round(x, 3) for x in o], size=[round(x, 3) for x in s], mat=mat, inf=inf))


def build():
    c = []
    G = [("head", None, [0, 24, 0]), ("body", None, [0, 24, 0]),
         ("right_arm", None, [-5, 22, 0]), ("left_arm", None, [5, 22, 0]),
         ("right_leg", None, [-2, 12, 0]), ("left_leg", None, [2, 12, 0]),
         ("right_boot", None, [-2, 12, 0]), ("left_boot", None, [2, 12, 0]),
         ("membrane", "head", [0, 27.8, -4.2]), ("crest", "head", [0, 32.0, -3.0]),
         ("disc_l", "head", [-4.3, 28.6, 0.2]), ("disc_r", "head", [4.3, 28.6, 0.2]),
         ("resonator", "body", [0, 19.1, -2.6])]

    # ---------------- ШЛЕМ (20) — без «палок»: гребень-дуга + резонаторные диски --------------
    C(c, "helm_shell", "head", [-4, 24, -4], [8, 8, 8], "steel", 0.300)
    C(c, "crown_plate", "head", [-3.7, 31.5, -3.7], [7.4, 0.9, 7.4], "dark", 0.306)
    C(c, "crest_0", "crest", [-1.1, 32.0, -3.2], [2.2, 1.6, 2.0], "bone", 0.312, pivot=[0, 32.0, -3.0])
    C(c, "crest_1", "crest", [-1.0, 32.4, -1.4], [2.0, 2.0, 2.0], "bone", 0.318, pivot=[0, 32.0, -3.0])
    C(c, "crest_2", "crest", [-0.9, 32.2, 0.4], [1.8, 1.8, 2.0], "bone", 0.324, pivot=[0, 32.0, -3.0])
    C(c, "crest_3", "crest", [-0.8, 31.8, 2.2], [1.6, 1.4, 1.8], "bone", 0.330, pivot=[0, 32.0, -3.0])
    C(c, "brow_ridge", "head", [-4.2, 29.3, -4.6], [8.4, 1.8, 1.2], "dark", 0.336)
    C(c, "eye_membrane", "membrane", [-3.3, 26.6, -4.5], [6.6, 2.5, 0.8], "teal", 0.342, pivot=[0, 27.8, -4.2])
    C(c, "eye_frame_l", "head", [-3.9, 26.2, -4.4], [0.7, 3.3, 0.7], "steel", 0.348)
    C(c, "eye_frame_r", "head", [3.2, 26.2, -4.4], [0.7, 3.3, 0.7], "steel", 0.354)
    C(c, "cheek_l", "head", [-4.3, 24.6, -3.4], [0.9, 3.4, 4.4], "steel", 0.360)
    C(c, "cheek_r", "head", [3.4, 24.6, -3.4], [0.9, 3.4, 4.4], "steel", 0.366)
    C(c, "jaw_grille", "head", [-2.6, 24.2, -4.4], [5.2, 2.0, 0.9], "dark", 0.372)
    C(c, "disc_plate_l", "disc_l", [-4.6, 27.0, -1.4], [0.9, 3.2, 3.2], "steel", 0.309, pivot=[-4.3, 28.6, 0.2])
    C(c, "disc_core_l", "disc_l", [-4.9, 27.8, -0.6], [0.6, 1.6, 1.6], "teal", 0.315, pivot=[-4.3, 28.6, 0.2])
    C(c, "disc_plate_r", "disc_r", [3.7, 27.0, -1.4], [0.9, 3.2, 3.2], "steel", 0.321, pivot=[4.3, 28.6, 0.2])
    C(c, "disc_core_r", "disc_r", [4.3, 27.8, -0.6], [0.6, 1.6, 1.6], "teal", 0.327, pivot=[4.3, 28.6, 0.2])
    C(c, "nape_guard", "head", [-3.6, 23.6, 3.6], [7.2, 3.0, 1.2], "flesh", 0.333)
    C(c, "nape_rib_0", "head", [-2.4, 23.2, 4.2], [1.2, 2.4, 0.9], "flesh", 0.339)
    C(c, "nape_rib_1", "head", [1.2, 23.2, 4.2], [1.2, 2.4, 0.9], "flesh", 0.345)

    # ---------------- НАГРУДНИК (28 = корпус 18 + руки 10) -----------------------------------
    C(c, "chest_shell", "body", [-4, 12, -2], [8, 12, 4], "steel", 0.300)
    C(c, "upper_plate", "body", [-3.6, 19.0, -2.6], [7.2, 4.6, 0.9], "dark", 0.306)
    C(c, "lower_plate", "body", [-3.4, 12.6, -2.5], [6.8, 5.4, 0.8], "dark", 0.312)
    C(c, "resonator_ring", "resonator", [-2.9, 16.2, -2.8], [5.8, 5.8, 0.9], "steel", 0.318, pivot=[0, 19.1, -2.6])
    C(c, "resonator_core", "resonator", [-2.2, 16.9, -3.1], [4.4, 4.4, 1.1], "teal", 0.324, pivot=[0, 19.1, -2.6])
    C(c, "resonator_iris", "resonator", [-1.2, 17.9, -3.4], [2.4, 2.4, 0.8], "teal", 0.330, pivot=[0, 19.1, -2.6])
    C(c, "vent_l", "body", [-3.9, 14.0, -2.4], [1.0, 3.2, 0.7], "dark", 0.336)
    C(c, "vent_r", "body", [2.9, 14.0, -2.4], [1.0, 3.2, 0.7], "dark", 0.342)
    C(c, "rib_l0", "body", [-4.5, 20.2, -2.3], [1.3, 1.0, 4.6], "flesh", 0.348)
    C(c, "rib_l1", "body", [-4.5, 18.0, -2.3], [1.3, 1.0, 4.6], "flesh", 0.354)
    C(c, "rib_r0", "body", [3.2, 20.2, -2.3], [1.3, 1.0, 4.6], "flesh", 0.360)
    C(c, "rib_r1", "body", [3.2, 18.0, -2.3], [1.3, 1.0, 4.6], "flesh", 0.366)
    C(c, "spine_plate", "body", [-1.5, 13.0, 1.8], [3.0, 10.0, 1.0], "steel", 0.303)
    C(c, "spine_node_0", "body", [-1.0, 20.4, 2.4], [2.0, 1.6, 0.9], "bone", 0.309)
    C(c, "spine_node_1", "body", [-1.0, 17.4, 2.4], [2.0, 1.6, 0.9], "bone", 0.315)
    C(c, "collar_l", "body", [-4.2, 22.6, -2.2], [3.0, 1.6, 4.4], "dark", 0.321)
    C(c, "collar_r", "body", [1.2, 22.6, -2.2], [3.0, 1.6, 4.4], "dark", 0.327)
    C(c, "back_plate", "body", [-3.4, 15.0, 1.7], [6.8, 7.0, 0.8], "dark", 0.333)
    for side, sx in (("r", -8.2), ("l", 3.6)):
        bone = "right_arm" if side == "r" else "left_arm"
        pv = [-5, 22, 0] if side == "r" else [5, 22, 0]
        o = 0.0 if side == "r" else 0.002
        C(c, f"pauldron_{side}", bone, [sx, 19.6, -2.3], [4.6, 4.8, 4.6], "steel", 0.303 + o, pivot=pv)
        C(c, f"pauldron_rim_{side}", bone, [sx - 0.2, 19.2, -2.5], [5.0, 1.2, 5.0], "dark", 0.315 + o, pivot=pv)
        C(c, f"pauldron_spike_{side}", bone, [sx + 0.8, 23.6, -0.7], [1.4, 1.8, 1.4], "bone", 0.327 + o, pivot=pv)
        C(c, f"bracer_{side}", bone, [sx + 0.1, 15.4, -2.1], [4.2, 4.6, 4.2], "flesh", 0.339 + o, pivot=pv)
        C(c, f"bracer_band_{side}", bone, [sx - 0.1, 16.6, -2.3], [4.6, 1.2, 4.6], "dark", 0.351 + o, pivot=pv)

    # ---------------- ПОНОЖИ (20 = по 10 на ногу) --------------------------------------------
    for side, sx in (("r", -4.0), ("l", 0.0)):
        bone = "right_leg" if side == "r" else "left_leg"
        pv = [-2, 12, 0] if side == "r" else [2, 12, 0]
        o = 0.0 if side == "r" else 0.002
        C(c, f"thigh_shell_{side}", bone, [sx, 5.6, -2], [4, 6.4, 4], "steel", 0.300 + o, pivot=pv)
        C(c, f"thigh_bundle_{side}0", bone, [sx - 0.3, 8.0, -2.3], [1.3, 3.6, 4.6], "flesh", 0.306 + o, pivot=pv)
        C(c, f"thigh_bundle_{side}1", bone, [sx + 2.8, 8.0, -2.3], [1.2, 3.6, 4.6], "flesh", 0.312 + o, pivot=pv)
        C(c, f"thigh_plate_{side}", bone, [sx - 0.2, 7.4, -2.6], [4.4, 4.4, 0.9], "dark", 0.318 + o, pivot=pv)
        C(c, f"thigh_strap_{side}", bone, [sx - 0.2, 10.8, -2.2], [4.4, 1.2, 4.4], "dark", 0.324 + o, pivot=pv)
        C(c, f"knee_shield_{side}", bone, [sx - 0.2, 3.8, -2.9], [4.4, 3.2, 1.5], "steel", 0.330 + o, pivot=pv)
        C(c, f"knee_core_{side}", bone, [sx + 1.1, 4.6, -3.2], [1.8, 1.6, 0.8], "teal", 0.336 + o, pivot=pv)
        C(c, f"shin_guard_{side}", bone, [sx, 1.2, -2.3], [4, 3.4, 4.6], "steel", 0.342 + o, pivot=pv)
        C(c, f"shin_ridge_{side}", bone, [sx + 1.4, 1.6, -2.7], [1.6, 3.0, 0.8], "bone", 0.348 + o, pivot=pv)
        C(c, f"calf_plate_{side}", bone, [sx + 0.2, 2.0, 1.7], [3.6, 4.0, 0.9], "dark", 0.354 + o, pivot=pv)

    # ---------------- БОТИНКИ (16 = по 8 на ногу) --------------------------------------------
    for side, sx in (("r", -4.0), ("l", 0.0)):
        bone = "right_boot" if side == "r" else "left_boot"
        pv = [-2, 12, 0] if side == "r" else [2, 12, 0]
        o = 0.0 if side == "r" else 0.002
        C(c, f"boot_shell_{side}", bone, [sx, 0, -2], [4, 3.6, 4], "steel", 0.300 + o, pivot=pv)
        C(c, f"toe_cap_{side}", bone, [sx - 0.1, 0, -3.5], [4.2, 2.4, 1.7], "dark", 0.306 + o, pivot=pv)
        C(c, f"toe_claw_{side}", bone, [sx + 1.4, 0.2, -4.2], [1.2, 1.0, 1.0], "bone", 0.312 + o, pivot=pv)
        C(c, f"heel_plate_{side}", bone, [sx + 0.2, 0.4, 1.7], [3.6, 3.0, 0.9], "dark", 0.318 + o, pivot=pv)
        C(c, f"heel_spur_{side}", bone, [sx + 1.4, 0.6, 2.3], [1.2, 1.2, 2.4], "bone", 0.324 + o, pivot=pv)
        C(c, f"ankle_band_{side}", bone, [sx - 0.2, 2.8, -2.2], [4.4, 1.4, 4.4], "flesh", 0.330 + o, pivot=pv)
        C(c, f"ankle_strap_{side}", bone, [sx - 0.3, 3.4, -1.0], [4.6, 0.9, 2.0], "dark", 0.336 + o, pivot=pv)
        # подошва приподнята: нижняя грань после inflate = +0.008 -> НЕ совпадает с плоскостью земли y=0
        C(c, f"sole_plate_{side}", bone, [sx - 0.1, 0.35, -3.4], [4.2, 0.7, 7.6], "dark", 0.342 + o, pivot=pv)
    return c, G


PARTS = {"helmet": ["head", "membrane", "crest", "disc_l", "disc_r"],
         "chestplate": ["body", "resonator", "right_arm", "left_arm"],
         "leggings": ["right_leg", "left_leg"],
         "boots": ["right_boot", "left_boot"]}


def ops():
    o = [("rect", "eye_membrane", "north", 0.06, 0.15, 0.88, 0.7),
         ("rect", "resonator_core", "north", 0.12, 0.12, 0.76, 0.76),
         ("rect", "resonator_iris", "north", 0.2, 0.2, 0.6, 0.6),
         ("rect", "disc_core_l", "west", 0.15, 0.15, 0.7, 0.7),
         ("rect", "disc_core_r", "east", 0.15, 0.15, 0.7, 0.7)]
    for s in ("r", "l"):
        o.append(("rect", f"knee_core_{s}", "north", 0.15, 0.2, 0.7, 0.6))
        o.append(("rect", f"heel_spur_{s}", "south", 0.25, 0.25, 0.5, 0.5))
        o.append(("rect", f"toe_claw_{s}", "north", 0.25, 0.25, 0.5, 0.5))
    for i in range(4):
        o.append(("rect", f"crest_{i}", "up", 0.3, 0.3, 0.4, 0.4))
    return o


def anims():
    return {"format_version": "1.8.0", "animations": {
        "animation.neuro_armor.idle": {"loop": True, "animation_length": 3.0, "bones": {
            "resonator": {"scale": {"0.0": [1, 1, 1], "1.5": [1.05, 1.05, 1.08], "3.0": [1, 1, 1]}},
            "membrane": {"scale": {"0.0": [1, 1, 1], "1.5": [1.02, 1.04, 1], "3.0": [1, 1, 1]}},
            "disc_l": {"rotation": {"0.0": [0, 0, 0], "3.0": [0, 0, 360]}},
            "disc_r": {"rotation": {"0.0": [0, 0, 0], "3.0": [0, 0, -360]}}}},
        "animation.neuro_armor.pulse": {"loop": False, "animation_length": 0.6, "bones": {
            "resonator": {"scale": {"0.0": [1, 1, 1], "0.12": [1.18, 1.18, 1.3], "0.6": [1, 1, 1]}},
            "membrane": {"scale": {"0.0": [1, 1, 1], "0.12": [1.06, 1.12, 1], "0.6": [1, 1, 1]}},
            "crest": {"rotation": {"0.0": [0, 0, 0], "0.12": [-6, 0, 0], "0.6": [0, 0, 0]}},
            "disc_l": {"scale": {"0.0": [1, 1, 1], "0.12": [1.15, 1.15, 1.15], "0.6": [1, 1, 1]}},
            "disc_r": {"scale": {"0.0": [1, 1, 1], "0.12": [1.15, 1.15, 1.15], "0.6": [1, 1, 1]}}}}}}


def zfight_check(doc):
    """Совпадающие плоскости граней у пересекающихся кубов (с учётом inflate) = Z-fighting."""
    boxes = []
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            i = c.get("inflate", 0.0); o = c["origin"]; s = c["size"]
            boxes.append((b["name"], [o[k] - i for k in range(3)], [o[k] + s[k] + i for k in range(3)]))
    hits = []
    for a in range(len(boxes)):
        for b2 in range(a + 1, len(boxes)):
            n1, l1, h1 = boxes[a]; n2, l2, h2_ = boxes[b2]
            if not all(min(h1[k], h2_[k]) > max(l1[k], l2[k]) + 1e-6 for k in range(3)): continue
            for ax in range(3):
                o1, o2 = [k for k in range(3) if k != ax]
                if not all(min(h1[k], h2_[k]) > max(l1[k], l2[k]) + 1e-6 for k in (o1, o2)): continue
                for p1 in (l1[ax], h1[ax]):
                    for p2 in (l2[ax], h2_[ax]):
                        if abs(p1 - p2) < 0.02: hits.append((n1, n2, ax, round(p1, 3), round(p2, 3)))
    return hits


def repair_zfight(doc, max_iter=400):
    """Разводим совпадающие плоскости граней (Z-fighting) локальным поиском.
    Ходы: inflate ±0.02 (в пределах ТЗ 0.28–0.38), микро-сдвиг origin ±0.04, размер ±0.06.
    Принимаем ход только если общее число конфликтов уменьшилось. Геометрия меняется
    на доли единицы (<=0.12 ед. = 0.0075 блока) — визуально незаметно."""
    geo = doc["minecraft:geometry"][0]
    byname = {}
    for b in geo["bones"]:
        for cc in b.get("cubes", []): byname[b["name"]] = cc
    touched = set()
    cur = len(zfight_check(doc))
    for _ in range(max_iter):
        hits = zfight_check(doc)
        if not hits: break
        cur = len(hits)
        improved = False
        seen_pairs = set()
        for n1, n2, ax, p1, p2 in hits:
            if (n1, n2, ax) in seen_pairs: continue
            seen_pairs.add((n1, n2, ax))
            c1, c2 = byname[n1], byname[n2]
            v1 = c1["size"][0] * c1["size"][1] * c1["size"][2]
            v2 = c2["size"][0] * c2["size"][1] * c2["size"][2]
            order = [n1, n2] if v1 <= v2 else [n2, n1]
            for pick in order:
                cc = byname[pick]
                cands = []
                for di in (0.02, -0.02, 0.04, -0.04):
                    nv = round(cc["inflate"] + di, 5)
                    if 0.28 <= nv <= 0.38: cands.append(("inflate", None, nv))
                for do in (0.04, -0.04, 0.08, -0.08):
                    cands.append(("origin", ax, round(cc["origin"][ax] + do, 4)))
                for ds in (0.06, -0.06):
                    if cc["size"][ax] + ds > 0.3: cands.append(("size", ax, round(cc["size"][ax] + ds, 4)))
                for kind, a, val in cands:
                    old = cc[kind] if a is None else cc[kind][a]
                    if a is None: cc[kind] = val
                    else: cc[kind][a] = val
                    n = len(zfight_check(doc))
                    if n < cur:
                        touched.add(pick); cur = n; improved = True; break
                    if a is None: cc[kind] = old
                    else: cc[kind][a] = old
                if improved: break
            if improved: break
        if not improved: break
    return touched, len(zfight_check(doc))


def main():
    cubes, groups = build()
    gn = {g[0] for g in groups}
    for c in cubes:
        assert c["bone"] != c["parent"], f'кость {c["bone"]} родитель сама себе'
        assert c["bone"] not in gn, f'имя куба {c["bone"]} совпадает с группой'
    doc = assemble(cubes, groups, TS, IDENT)
    seen = set()
    for b in doc["minecraft:geometry"][0]["bones"]:
        for cc in b.get("cubes", []):
            v = cc["inflate"]
            while round(v, 5) in seen: v = round(v + 0.00005, 5)
            assert 0.28 <= v <= 0.38, f"inflate вне ТЗ: {v}"
            cc["inflate"] = round(v, 5); seen.add(round(v, 5))
    moved, left = repair_zfight(doc)
    # финальная уникальность inflate (канон), но только если плоскости не съезжаются обратно
    allc = [cc for b in doc["minecraft:geometry"][0]["bones"] for cc in b.get("cubes", [])]
    seen2 = set()
    for cc in allc:
        v0 = cc["inflate"]
        if round(v0, 5) in seen2:
            for eps in (0.00005, -0.00005, 0.0001, -0.0001, 0.00015, -0.00015):
                nv = round(v0 + eps, 5)
                if not (0.28 <= nv <= 0.38) or round(nv, 5) in seen2: continue
                cc["inflate"] = nv
                if not zfight_check(doc): break
                cc["inflate"] = v0
        seen2.add(round(cc["inflate"], 5))
    # синхронизируем список кубов с итоговой геометрией (для проверок связности)
    byn = {b["name"]: b["cubes"][0] for b in doc["minecraft:geometry"][0]["bones"] if b.get("cubes")}
    for c in cubes:
        c["origin"] = list(byn[c["bone"]]["origin"]); c["size"] = list(byn[c["bone"]]["size"])
    lookup, overflow = allocate_uv(doc)
    tex = paint(lookup, cubes, TS, TS); e = emissive(lookup, ops(), TS, TS)
    (ART / f"models/{NAME}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{NAME}.png"); e.save(ART / f"textures/{NAME}_e.png"); e.save(ART / f"textures/{NAME}_glowmask.png")
    (ART / f"animations/{NAME}.animation.json").write_text(json.dumps(anims(), ensure_ascii=False, indent=2))

    geo = doc["minecraft:geometry"][0]; parent = {b["name"]: b.get("parent") for b in geo["bones"]}
    def root(n):
        while parent.get(n): n = parent[n]
        return n
    infs = [cc["inflate"] for b in geo["bones"] for cc in b.get("cubes", [])]
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    gpx = sum(1 for p in e.get_flattened_data() if p[3] > 0)
    zf = zfight_check(doc)
    print(f"{NAME}: cubes={len(cubes)} (бюджет 72–88) tex={TS} overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%}")
    print(f"  inflate {min(infs):.4f}..{max(infs):.4f}, уникальных {len(set(infs))}/{len(infs)}; Z-fighting пар: {len(zf)} {zf[:4]}")
    print(f"  разведение плоскостей: правок у {len(moved)} кубов, остаток конфликтов {left}")
    print(f"  glow {gpx} px, цвета {set(p[:3] for p in e.get_flattened_data() if p[3]>0)}")
    for part, roots in PARTS.items():
        cs = [dict(bone=c["bone"], origin=c["origin"], size=c["size"]) for c in cubes if root(c["parent"]) in roots]
        print(f"  {part}: {len(cs)} кубов, floating={floating_check(cs)}")
    bn = {b["name"] for b in geo["bones"]}
    for k, v in anims()["animations"].items():
        print(f"  анимация {k}: неизвестных костей {[b for b in v['bones'] if b not in bn]}")


if __name__ == "__main__":
    main()
