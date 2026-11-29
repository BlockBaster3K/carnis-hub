#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2. infected_pillager — A «Needle Arbalest» / B «Spore Scatterer».

A: высокоточный снайпер. Правая рука срослась с баллистическим ложем: предплечье
   образует двухстворчатый хитиновый лук-направляющую, внутри формируются костяные
   иглы; на плече капсюльный накопитель; левая рука — подвижный упор-цевьё;
   краниальный фасеточный зрительный узел наведения.
B: мобильный распылитель аэрозоля (AOE). Правая конечность → широкий конический
   раструб-жерло с лепестками-сфинктерами; на спине резервуар-горб со споровыми
   мешками, соединённый трахеей с раструбом; нижняя челюсть расщеплена.

ВАЖНО: ложе A сделано КАНАЛОМ из реек, а не сплошным боксом — иначе иглы внутри
оказались бы «мёртвыми кубами» Д5. Канал и есть анатомия по ТЗ.
"""
from __future__ import annotations
import math
from wave2_lib import C, chain, register, kf, R, L, all_faces

P_A = "animation.infected_pillager."
P_B = "animation.infected_pillager_b."

GROUPS_A = [
    ("bow_r", "right_arm", [-7, 15, -2]),
    ("lobe_up", "bow_r", [-7, 18, -8]),
    ("lobe_dn", "bow_r", [-7, 12, -8]),
    ("needle_rail", "bow_r", [-7, 15, -12]),
    ("magazine", "right_arm", [-8, 25, 1]),
    ("foregrip_l", "left_arm", [6, 15, -2]),
    ("optic", "head", [0, 29, -4]),
    ("spine_1", "body", [0, 22, 3]),
]


def build_a(c):
    # ── плечо и капсюльный накопитель боезапаса
    C(c, "shoulder_mass", "right_arm", [-10.0, 18.6, -3.8], [7.0, 6.6, 7.6], "flesh", 0.021)
    C(c, "shoulder_plate", "right_arm", [-10.4, 23.4, -3.2], [6.4, 2.8, 6.4], "chitin", 0.0215)
    C(c, "mag_drum", "magazine", [-11.2, 22.4, -1.6], [6.4, 6.4, 6.4], "chitin", 0.022)
    C(c, "mag_cap", "magazine", [-10.6, 28.4, -1.0], [5.2, 1.8, 5.2], "bone", 0.0225)
    for i in range(4):
        a = i * math.pi / 2
        C(c, f"mag_cell_{i}", "magazine",
          [-8.0 + 2.1 * math.cos(a) - 0.7, 26.0, 1.6 + 2.1 * math.sin(a) - 0.7],
          [1.4, 4.4, 1.4], "spore", round(0.023 + i * 0.0006, 5))
    C(c, "mag_feed", "magazine", [-8.6, 20.0, 3.0], [2.0, 3.4, 2.0], "blood", 0.0255)
    C(c, "mag_strap", "right_arm", [-10.6, 21.0, -4.0], [1.2, 5.0, 8.0], "blood", 0.026)
    # ── баллистическое ложе: КАНАЛ из реек (не сплошной бокс)
    C(c, "breech", "bow_r", [-9.6, 12.6, -4.2], [5.2, 6.0, 4.0], "chitin", 0.0265)
    C(c, "rail_up", "lobe_up", [-9.4, 16.6, -16.0], [4.8, 2.6, 14.0], "chitin", 0.027)
    C(c, "rail_dn", "lobe_dn", [-9.4, 10.4, -16.0], [4.8, 2.6, 14.0], "chitin", 0.0275)
    C(c, "rail_side_l", "bow_r", [-10.2, 12.8, -15.0], [1.6, 4.2, 12.0], "chitin", 0.028)
    C(c, "rail_side_r", "bow_r", [-5.4, 12.9, -15.0], [1.6, 4.0, 12.0], "chitin", 0.0285)
    C(c, "lobe_up_tip", "lobe_up", [-9.0, 17.2, -18.4], [4.0, 2.0, 3.0], "bone", 0.029)
    C(c, "lobe_dn_tip", "lobe_dn", [-9.0, 10.2, -18.4], [4.0, 2.0, 3.0], "bone", 0.0295)
    # мышечные струны натяжения по бортам ложа
    C(c, "string_l", "bow_r", [-10.6, 13.4, -17.0], [0.9, 3.0, 14.0], "blood", 0.030)
    C(c, "string_r", "bow_r", [-4.7, 13.5, -17.0], [0.9, 2.8, 14.0], "blood", 0.0305)
    # ── костяные иглы в канале (пересекают верхнюю рейку → не floating и не мёртвые)
    for i in range(3):
        C(c, f"needle_{i}", "needle_rail",
          [-8.4 + i * 1.5, 13.6, -19.6 - i * 0.8], [1.0, 3.6, 12.0], "bone",
          round(0.031 + i * 0.0006, 5))
    C(c, "needle_chamber", "needle_rail", [-8.8, 13.2, -8.0], [3.6, 4.2, 4.0], "spore", 0.033)
    C(c, "chamber_core", "needle_rail", [-8.0, 14.0, -9.4], [2.0, 2.6, 2.4], "acid", 0.0335)
    # ── левая рука: подвижный упор-цевьё
    C(c, "grip_upper", "left_arm", [4.2, 15.0, -2.8], [4.8, 7.4, 5.6], "flesh", 0.034)
    C(c, "grip_fore", "foregrip_l", [3.8, 12.0, -6.4], [4.4, 4.0, 6.0], "flesh", 0.0345)
    C(c, "grip_clamp", "foregrip_l", [1.4, 12.4, -8.6], [3.0, 3.2, 3.0], "bone", 0.035)
    C(c, "grip_claw_1", "foregrip_l", [0.6, 13.0, -10.4], [1.4, 2.0, 2.0], "bone", 0.0355)
    C(c, "grip_claw_2", "foregrip_l", [2.4, 12.6, -9.8], [1.4, 2.0, 2.0], "bone", 0.036)
    C(c, "grip_tendon", "foregrip_l", [5.6, 12.4, -5.0], [1.0, 6.0, 1.0], "blood", 0.0365)
    # ── фасеточный зрительный узел наведения
    C(c, "optic_mount", "optic", [-4.6, 27.0, -5.2], [9.2, 5.0, 2.0], "chitin", 0.037)
    for i in range(5):
        C(c, f"facet_{i}", "optic",
          [-4.0 + i * 1.85, 28.0 + (0.5 if i % 2 else 0.0), -6.2],
          [1.6, 2.6, 1.4], "sclera", round(0.0375 + i * 0.0005, 5))
    C(c, "optic_brow", "optic", [-4.8, 31.6, -5.0], [9.6, 2.0, 2.4], "bone", 0.0395)
    C(c, "optic_side_r", "optic", [-5.6, 27.6, -4.0], [1.6, 4.0, 4.0], "chitin", 0.021)
    C(c, "optic_side_l", "optic", [4.0, 27.7, -4.0], [1.6, 4.0, 4.0], "chitin", 0.0215)
    C(c, "optic_nerve", "optic", [-0.7, 26.4, -5.4], [1.4, 3.0, 3.0], "nerve", 0.022)
    C(c, "jaw_vent", "head", [-3.0, 23.4, -5.2], [6.0, 2.2, 2.4], "bone", 0.0225)
    # ── корпус: дорсальный тяж, разгрузка, стабилизаторы
    C(c, "dorsal_strut", "spine_1", [-2.6, 20.0, 2.8], [5.2, 5.0, 4.4], "chitin", 0.023)
    C(c, "dorsal_fin", "spine_1", [-1.0, 24.6, 4.4], [2.0, 4.0, 2.6], "bone", 0.0235)
    C(c, "chest_harness", "body", [-4.5, 16.0, -4.0], [9.0, 5.0, 1.5], "chitin", 0.024)
    C(c, "harness_strap", "body", [-4.7, 14.0, -3.8], [9.4, 1.6, 7.6], "blood", 0.0245)
    C(c, "flank_ammo", "body", [3.6, 15.0, -2.0], [2.2, 5.0, 4.0], "spore", 0.025)
    C(c, "mantle_tear_1", "body", [-4.7, 3.8, -3.9], [1.8, 5.4, 1.6], "robe", 0.0255)
    C(c, "mantle_tear_2", "body", [2.9, 3.6, -3.8], [1.8, 5.6, 1.6], "robe", 0.026)
    for side, bx, par in (("r", -4.0, "right_leg"), ("l", 0.0, "left_leg")):
        b = 0.0265 if side == "r" else 0.027
        C(c, f"knee_brace_{side}", par, [bx - 0.2, 5.6, -4.6], [4.4, 3.0, 3.2], "chitin", b)
        C(c, f"foot_pad_{side}", par, [bx - 0.3, 0.1, -4.2], [4.6, 1.8, 6.4], "bone", b + 0.0006)
        C(c, f"shin_strap_{side}", par, [bx - 0.3, 2.8, -3.9], [4.6, 1.2, 7.8], "blood", b + 0.0012)


def ops_a():
    o = [R("optic_nerve", "north", 0.0, 0.0, 1.0, 1.0, "cyan"),
         R("optic_nerve", "up", 0.0, 0.0, 1.0, 1.0, "cyan"),
         R("chamber_core", "north", 0.0, 0.0, 1.0, 1.0),
         R("needle_chamber", "north", 0.1, 0.1, 0.8, 0.8),
         R("mag_cap", "up", 0.1, 0.1, 0.8, 0.8),
         R("mag_feed", "north", 0.1, 0.1, 0.8, 0.8),
         R("flank_ammo", "east", 0.1, 0.1, 0.8, 0.8),
         R("harness_strap", "north", 0.05, 0.2, 0.9, 0.6),
         L("string_l"), L("string_r"), L("grip_tendon"),
         R("dorsal_fin", "north", 0.2, 0.0, 0.6, 0.6),
         R("jaw_vent", "north", 0.1, 0.2, 0.8, 0.6)]
    o += all_faces("chamber_core", inset=0.05)
    o += [R(f"facet_{i}", f) for i in range(5) for f in ("north", "up", "west", "east")]
    o += [R(f"mag_cell_{i}", f, 0.1, 0.1, 0.8, 0.8) for i in range(4) for f in ("north", "up", "east", "west")]
    o += [R(f"needle_{i}", f, 0.0, 0.0, 1.0, 0.4)
          for i in range(3) for f in ("north", "up", "down", "east", "west")]
    o += [R(f"mag_cell_{i}", f, 0.0, 0.0, 1.0, 1.0) for i in range(4) for f in ("south", "down")]
    o += [R(nm, f, 0.1, 0.1, 0.8, 0.8) for nm in ("rail_up", "rail_dn")
          for f in ("north", "up", "down", "east", "west")]
    o += [R(nm, f, 0.2, 0.05, 0.6, 0.9) for nm in ("rail_side_l", "rail_side_r")
          for f in ("north", "east", "west")]
    o += [R("breech", f, 0.1, 0.1, 0.8, 0.8) for f in ("north", "up", "down", "west")]
    o += [R("optic_mount", f, 0.05, 0.1, 0.9, 0.8, "cyan") for f in ("north", "up", "west", "east")]
    o += [R(f"lobe_{s}_tip", f, 0.0, 0.0, 1.0, 1.0) for s in ("up", "dn")
          for f in ("north", "up", "down")]
    o += [R(f"foot_pad_{s}", "north", 0.1, 0.2, 0.8, 0.8) for s in ("r", "l")]
    return o


def anims_a():
    A = {}
    t = [round(i * 0.2, 2) for i in range(21)]
    A[P_A + "idle"] = {"animation_length": 4.0, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [2, 0, 0]), (2.0, [3, 0, 0]), (4.0, [2, 0, 0])])},
        "head": {"rotation": kf([(0, [-4, -22, 0]), (1.0, [-3, -8, 0]), (2.0, [-4, 12, 0]),
                                 (3.0, [-3, 24, 0]), (4.0, [-4, -22, 0])])},
        "right_arm": {"rotation": kf([(0, [-78, 12, -6]), (2.0, [-80, 14, -8]), (4.0, [-78, 12, -6])])},
        "bow_r": {"rotation": kf([(0, [-6, 0, 0]), (2.0, [-8, 0, 0]), (4.0, [-6, 0, 0])])},
        "left_arm": {"rotation": kf([(0, [-70, -26, 10]), (2.0, [-72, -28, 12]), (4.0, [-70, -26, 10])])},
        "foregrip_l": {"rotation": kf([(0, [-18, 0, 0]), (2.0, [-22, 0, 0]), (4.0, [-18, 0, 0])])},
        "optic": {"rotation": kf([(s, [0, round(3 * math.sin(s * 1.6), 2), 0]) for s in t])},
        "magazine": {"scale": kf([(0, [1, 1, 1]), (2.0, [1.02, 1.03, 1.02]), (4.0, [1, 1, 1])])},
        "needle_rail": {"position": kf([(0, [0, 0, 0]), (2.0, [0, 0, 0.4]), (4.0, [0, 0, 0])])},
        "spine_1": {"rotation": kf([(0, [-2, 0, 0]), (2.0, [-4, 0, 0]), (4.0, [-2, 0, 0])])}}}
    # aim_charge 1.2 — натяжение струн, ядро биолюминесценции вспыхивает
    hi = [round(0.3 + i * 0.05, 2) for i in range(15)]
    A[P_A + "aim_charge"] = {"animation_length": 1.2, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [2, 0, 0]), (0.5, [-4, 0, 0]), (1.0, [-5, 0, 0]), (1.2, [2, 0, 0])])},
        "head": {"rotation": kf([(0, [-4, 0, 0]), (0.5, [-8, 0, 0]), (1.0, [-9, 0, 0]), (1.2, [-4, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-78, 12, -6]), (0.5, [-92, 4, -2]), (1.0, [-93, 3, -2]), (1.2, [-78, 12, -6])])},
        "left_arm": {"rotation": kf([(0, [-70, -26, 10]), (0.5, [-88, -14, 6]), (1.0, [-90, -12, 6]), (1.2, [-70, -26, 10])])},
        "lobe_up": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-14, 0, 0]), (1.0, [-17, 0, 0]), (1.2, [0, 0, 0])])},
        "lobe_dn": {"rotation": kf([(0, [0, 0, 0]), (0.5, [14, 0, 0]), (1.0, [17, 0, 0]), (1.2, [0, 0, 0])])},
        "needle_rail": {"position": kf([(0, [0, 0, 0]), (0.5, [0, 0, 2.6]), (1.0, [0, 0, 3.2]), (1.2, [0, 0, 0])])},
        "needle_chamber": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.2, 1.2, 1.15]), (1.0, [1.28, 1.28, 1.2]), (1.2, [1, 1, 1])])},
        "chamber_core": {"scale": kf([(s, [round(1 + 0.30 * abs(math.sin(s * 22)), 3)] * 3) for s in hi])},
        "magazine": {"scale": kf([(0, [1, 1, 1]), (0.5, [0.94, 0.94, 0.94]), (1.2, [1, 1, 1])])},
        "optic": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.08, 1.08, 1.14]), (1.0, [1.1, 1.1, 1.18]), (1.2, [1, 1, 1])])}}}
    # shoot_recoil 0.5 — резкая отдача, выброс иглы
    A[P_A + "shoot_recoil"] = {"animation_length": 0.5, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [-5, 0, 0]), (0.06, [14, 0, 0]), (0.2, [4, 0, 0]), (0.5, [2, 0, 0])]),
                 "position": kf([(0, [0, 0, 0]), (0.06, [0, 0.4, 1.8]), (0.2, [0, 0, 0.5]), (0.5, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-9, 0, 0]), (0.06, [8, 0, 0]), (0.5, [-4, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-93, 3, -2]), (0.06, [-64, 8, -8]), (0.25, [-84, 5, -4]), (0.5, [-78, 12, -6])])},
        "bow_r": {"rotation": kf([(0, [0, 0, 0]), (0.06, [16, 0, 0]), (0.3, [4, 0, 0]), (0.5, [-6, 0, 0])])},
        "lobe_up": {"rotation": kf([(0, [-17, 0, 0]), (0.06, [6, 0, 0]), (0.5, [0, 0, 0])])},
        "lobe_dn": {"rotation": kf([(0, [17, 0, 0]), (0.06, [-6, 0, 0]), (0.5, [0, 0, 0])])},
        "needle_rail": {"position": kf([(0, [0, 0, 3.2]), (0.06, [0, 0, -14.0]), (0.2, [0, 0, -6.0]), (0.5, [0, 0, 0])])},
        "chamber_core": {"scale": kf([(0, [1.3, 1.3, 1.3]), (0.06, [0.6, 0.6, 0.6]), (0.5, [1, 1, 1])])},
        "left_arm": {"rotation": kf([(0, [-90, -12, 6]), (0.06, [-62, -20, 12]), (0.5, [-70, -26, 10])])},
        "magazine": {"scale": kf([(0, [0.94, 0.94, 0.94]), (0.1, [1.06, 1.06, 1.06]), (0.5, [1, 1, 1])])}}}
    A[P_A + "death"] = {"animation_length": 1.4, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [2, 0, 0]), (0.6, [28, 0, 8]), (1.4, [82, 0, 14])]),
                 "position": kf([(0, [0, 0, 0]), (0.6, [0, -4, 0]), (1.4, [0, -13, 0])])},
        "head": {"rotation": kf([(0, [-4, 0, 0]), (0.6, [20, 0, 0]), (1.4, [48, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-78, 12, -6]), (1.4, [26, 30, -34])])},
        "bow_r": {"rotation": kf([(0, [-6, 0, 0]), (1.4, [30, 0, 0])])},
        "lobe_up": {"rotation": kf([(0, [0, 0, 0]), (1.4, [-30, 0, 0])])},
        "lobe_dn": {"rotation": kf([(0, [0, 0, 0]), (1.4, [30, 0, 0])])},
        "needle_rail": {"position": kf([(0, [0, 0, 0]), (0.5, [0, -2, -4]), (1.4, [0, -8, -8])])},
        "left_arm": {"rotation": kf([(0, [-70, -26, 10]), (1.4, [30, -40, 30])])},
        "magazine": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.12, 1.12, 1.12]), (1.4, [0.6, 0.5, 0.6])])},
        "chamber_core": {"scale": kf([(0, [1, 1, 1]), (1.4, [0.2, 0.2, 0.2])])},
        "optic": {"scale": kf([(0, [1, 1, 1]), (1.4, [0.7, 0.5, 0.7])])},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-28, 0, 0]), (1.4, [-56, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-24, 0, 0]), (1.4, [-50, 0, 0])])}}}
    return A


# ═══════════════════════════ ВАРИАНТ B ═══════════════════════════
GROUPS_B = [
    ("bell_r", "right_arm", [-7, 15, -3]),
    ("petal_0", "bell_r", [-7, 18, -13]),
    ("petal_1", "bell_r", [-7, 12, -13]),
    ("petal_2", "bell_r", [-10, 15, -13]),
    ("petal_3", "bell_r", [-4, 15, -13]),
    ("hump", "body", [0, 26, 5]),
    ("sac_0", "hump", [-3, 29, 6]),
    ("sac_1", "hump", [3, 29, 6]),
    ("sac_2", "hump", [0, 31, 8]),
    ("trachea", "hump", [0, 25, 4]),
    ("jaw_split", "head", [0, 24, -4]),
    ("shin_r", "right_leg", [-2, 6, 0]),
    ("shin_l", "left_leg", [2, 6, 0]),
]


def build_b(c):
    # ── спинной резервуар-горб со споровыми мешками
    C(c, "hump_mass", "hump", [-5.4, 21.0, 2.6], [10.8, 8.0, 7.4], "flesh", 0.021)
    C(c, "hump_shell", "hump", [-5.8, 26.4, 3.0], [11.6, 3.2, 7.0], "chitin", 0.0215)
    C(c, "hump_strap_l", "hump", [4.2, 21.6, 2.2], [1.4, 7.0, 8.0], "blood", 0.022)
    C(c, "hump_strap_r", "hump", [-5.6, 21.7, 2.3], [1.4, 6.8, 7.8], "blood", 0.0225)
    for i, (sx, sy, sz, par) in enumerate(((-3.0, 28.6, 6.0, "sac_0"), (3.0, 28.7, 6.1, "sac_1"),
                                           (0.0, 30.6, 8.0, "sac_2"))):
        C(c, f"spore_sac_{i}", par, [sx - 2.2, sy, sz - 2.2], [4.4, 4.4, 4.4], "spore",
          round(0.023 + i * 0.0007, 5))
        C(c, f"sac_cap_{i}", par, [sx - 1.2, sy + 4.0, sz - 1.2], [2.4, 1.4, 2.4], "chitin",
          round(0.0252 + i * 0.0007, 5))
    for i in range(4):
        C(c, f"hump_pore_{i}", "hump", [-4.2 + i * 2.6, 24.0, 9.4], [1.6, 2.4, 1.4], "acid",
          round(0.0275 + i * 0.0005, 5))
    # ── эластичная трахея: горб → раструб
    chain(c, "trachea_hose", "trachea",
          [[-1.0, 24.4, 4.0], [-4.0, 22.6, 1.0], [-6.4, 20.0, -1.6], [-7.0, 17.4, -3.4]],
          "nerve", 0.030, 2.4, taper=0.15)
    # ── правая конечность → конический раструб-жерло
    C(c, "shoulder_mass", "right_arm", [-10.0, 18.4, -3.8], [7.0, 6.8, 7.6], "flesh", 0.033)
    C(c, "shoulder_plate", "right_arm", [-10.4, 23.2, -3.2], [6.4, 2.8, 6.4], "chitin", 0.0335)
    C(c, "bell_throat", "bell_r", [-9.4, 12.6, -5.0], [4.8, 5.4, 4.0], "flesh", 0.034)
    C(c, "bell_cone_1", "bell_r", [-10.0, 11.8, -8.4], [6.0, 7.0, 3.6], "chitin", 0.0345)
    C(c, "bell_cone_2", "bell_r", [-10.8, 10.8, -11.6], [7.6, 9.0, 3.4], "chitin", 0.035)
    C(c, "bell_mouth", "bell_r", [-11.4, 9.8, -14.4], [8.8, 11.0, 2.8], "flesh", 0.0355)
    C(c, "bell_lumen", "bell_r", [-9.6, 12.0, -15.6], [5.2, 6.6, 2.6], "acid", 0.036)
    # лепестки-сфинктеры вокруг устья
    for i, (px, py, par) in enumerate(((-7.0, 19.4, "petal_0"), (-7.0, 8.4, "petal_1"),
                                       (-12.0, 13.4, "petal_2"), (-3.6, 13.5, "petal_3"))):
        C(c, f"petal_mass_{i}", par, [px, py, -15.8], [3.6 if i < 2 else 2.6,
                                                     2.6 if i < 2 else 4.6, 3.4], "flesh",
          round(0.0365 + i * 0.0006, 5))
        C(c, f"petal_hook_{i}", par, [px + (0.6 if i < 2 else 0.4), py + (0.4 if i < 2 else 1.0), -17.6],
          [2.2 if i < 2 else 1.8, 1.8 if i < 2 else 2.6, 2.2], "bone", round(0.039 + i * 0.0004, 5))
    # ── левая рука: опорная, с раздутыми венами
    C(c, "arm_l_mass", "left_arm", [4.2, 14.0, -2.8], [4.8, 8.6, 5.6], "flesh", 0.021)
    C(c, "arm_l_vein_1", "left_arm", [8.4, 14.6, -1.6], [1.0, 7.4, 1.0], "blood", 0.0215)
    C(c, "arm_l_vein_2", "left_arm", [4.6, 14.4, 2.4], [1.0, 7.0, 1.0], "blood", 0.022)
    C(c, "hand_l_claw", "left_arm", [4.4, 11.4, -4.0], [4.4, 2.6, 3.0], "bone", 0.0225)
    # ── расщеплённая нижняя челюсть для забора воздуха
    C(c, "jaw_hinge", "jaw_split", [-3.6, 24.4, -5.0], [7.2, 2.0, 2.6], "chitin", 0.023)
    C(c, "jaw_fork_r", "jaw_split", [-3.8, 22.0, -5.6], [2.6, 3.0, 3.0], "bone", 0.0235)
    C(c, "jaw_fork_l", "jaw_split", [1.2, 22.1, -5.5], [2.6, 3.0, 3.0], "bone", 0.024)
    C(c, "jaw_intake", "jaw_split", [-1.4, 22.4, -5.2], [2.8, 2.4, 2.4], "acid", 0.0245)
    C(c, "eye_r", "head", [-3.4, 28.4, -4.6], [2.4, 1.8, 1.0], "sclera", 0.025)
    C(c, "eye_l", "head", [1.0, 28.5, -4.5], [2.4, 1.8, 1.0], "sclera", 0.0255)
    C(c, "brow_shelf", "head", [-4.4, 30.6, -4.8], [8.8, 2.2, 2.2], "chitin", 0.026)
    # ── корпус и ноги
    C(c, "chest_bellows", "body", [-4.4, 15.4, -4.0], [8.8, 6.0, 1.6], "flesh", 0.0265)
    C(c, "belly_sac", "body", [-3.6, 12.6, -4.2], [7.2, 3.4, 1.8], "spore", 0.027)
    C(c, "mantle_shred_1", "body", [-4.7, 3.8, -3.9], [1.8, 5.6, 1.6], "robe", 0.0275)
    C(c, "mantle_shred_2", "body", [2.9, 3.6, -3.8], [1.8, 5.8, 1.6], "robe", 0.028)
    for side, bx, par, sh in (("r", -4.0, "right_leg", "shin_r"), ("l", 0.0, "left_leg", "shin_l")):
        b = 0.0285 if side == "r" else 0.029
        C(c, f"knee_pad_{side}", par, [bx - 0.2, 5.8, -4.6], [4.4, 3.0, 3.2], "chitin", b)
        C(c, f"shin_mass_{side}", sh, [bx - 0.2, 1.8, -2.4], [4.4, 4.6, 4.8], "flesh", b + 0.0006)
        C(c, f"foot_spread_{side}", sh, [bx - 0.6, 0.1, -4.6], [5.2, 1.8, 6.8], "bone", b + 0.0012)
        C(c, f"shin_vein_{side}", sh, [bx + 1.4, 2.0, 2.2], [1.0, 6.0, 1.2], "blood", b + 0.0018)


def ops_b():
    o = [R("bell_lumen", "north", 0.0, 0.0, 1.0, 1.0),
         R("jaw_intake", "north", 0.0, 0.0, 1.0, 1.0),
         R("belly_sac", "north", 0.05, 0.1, 0.9, 0.8),
         R("chest_bellows", "north", 0.08, 0.1, 0.84, 0.8),
         R("hump_shell", "up", 0.05, 0.05, 0.9, 0.9),
         R("eye_r"), R("eye_l"),
         L("arm_l_vein_1"), L("arm_l_vein_2"),
         L("hump_strap_l"), L("hump_strap_r")]
    o += all_faces("bell_lumen", inset=0.05)
    o += all_faces("jaw_intake", inset=0.05)
    o += [R(f"spore_sac_{i}", f, 0.08, 0.08, 0.84, 0.84)
          for i in range(3) for f in ("north", "south", "east", "west", "up")]
    o += [R(f"hump_pore_{i}", f) for i in range(4) for f in ("south", "up", "east", "west")]
    o += [R(f"petal_mass_{i}", f, 0.1, 0.1, 0.8, 0.8) for i in range(4) for f in ("north", "up", "down")]
    o += [R(f"trachea_hose_{i}", f, 0.2, 0.1, 0.6, 0.8, "cyan")
          for i in range(4) for f in ("north", "south", "east", "west")]
    o += [R(f"shin_vein_{s}", "north") for s in ("r", "l")]
    o += [R(f"foot_spread_{s}", "north", 0.1, 0.2, 0.8, 0.8) for s in ("r", "l")]
    return o


def anims_b():
    A = {}
    # idle 2.4 — перистальтическая подкачка смеси из горба в раструб
    t = [round(i * 0.1, 2) for i in range(25)]
    idle = {"animation_length": 2.4, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [4, 0, 0]), (1.2, [6, 0, 0]), (2.4, [4, 0, 0])]),
                 "position": kf([(0, [0, 0, 0]), (1.2, [0, -0.5, 0]), (2.4, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-4, -6, 0]), (1.2, [-3, 6, 0]), (2.4, [-4, -6, 0])])},
        "right_arm": {"rotation": kf([(0, [-46, 10, -8]), (1.2, [-50, 12, -10]), (2.4, [-46, 10, -8])])},
        "bell_r": {"rotation": kf([(0, [-8, 0, 0]), (1.2, [-12, 0, 0]), (2.4, [-8, 0, 0])])},
        "left_arm": {"rotation": kf([(0, [-10, 0, 8]), (1.2, [-13, 0, 11]), (2.4, [-10, 0, 8])])},
        "hump": {"scale": kf([(0, [1, 1, 1]), (1.2, [1.03, 1.05, 1.04]), (2.4, [1, 1, 1])])},
        "jaw_split": {"rotation": kf([(0, [0, 0, 0]), (1.2, [8, 0, 0]), (2.4, [0, 0, 0])])}}}
    for i in range(3):
        ph = i * 0.33
        idle["bones"][f"sac_{i}"] = {"scale": kf([
            (s, [round(1 + 0.11 * math.sin(2 * math.pi * (s / 1.2 + ph)), 3),
                 round(1 + 0.14 * math.sin(2 * math.pi * (s / 1.2 + ph)), 3),
                 round(1 + 0.11 * math.sin(2 * math.pi * (s / 1.2 + ph)), 3)]) for s in t])}
    idle["bones"]["trachea"] = {"scale": kf([
        (s, [round(1 + 0.08 * math.sin(s * 7.0), 3), 1,
             round(1 + 0.12 * math.sin(s * 7.0 - 0.8), 3)]) for s in t])}
    idle["bones"]["bell_lumen"] = {"scale": kf([
        (s, [round(1 + 0.10 * math.sin(s * 7.0 - 1.6), 3)] * 3) for s in t])}
    A[P_B + "idle"] = idle
    # scatter_blast 0.9 — раскрытие лепестков, веерный залп
    A[P_B + "scatter_blast"] = {"animation_length": 0.9, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [4, 0, 0]), (0.3, [-8, 0, 0]), (0.42, [16, 0, 0]),
                                 (0.6, [8, 0, 0]), (0.9, [4, 0, 0])]),
                 "position": kf([(0, [0, 0, 0]), (0.3, [0, 0.4, 0]), (0.42, [0, -0.6, 1.6]), (0.9, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-4, 0, 0]), (0.3, [-14, 0, 0]), (0.42, [10, 0, 0]), (0.9, [-4, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-46, 10, -8]), (0.3, [-84, 4, -4]), (0.42, [-58, 8, -8]), (0.9, [-46, 10, -8])])},
        "bell_r": {"rotation": kf([(0, [-8, 0, 0]), (0.3, [-4, 0, 0]), (0.42, [14, 0, 0]), (0.9, [-8, 0, 0])])},
        "petal_0": {"rotation": kf([(0, [0, 0, 0]), (0.3, [-30, 0, 0]), (0.42, [-74, 0, 0]), (0.9, [0, 0, 0])])},
        "petal_1": {"rotation": kf([(0, [0, 0, 0]), (0.3, [30, 0, 0]), (0.42, [74, 0, 0]), (0.9, [0, 0, 0])])},
        "petal_2": {"rotation": kf([(0, [0, 0, 0]), (0.3, [0, -30, 0]), (0.42, [0, -74, 0]), (0.9, [0, 0, 0])])},
        "petal_3": {"rotation": kf([(0, [0, 0, 0]), (0.3, [0, 30, 0]), (0.42, [0, 74, 0]), (0.9, [0, 0, 0])])},
        "bell_lumen": {"scale": kf([(0, [1, 1, 1]), (0.3, [1.3, 1.3, 1.1]), (0.42, [1.7, 1.7, 2.2]), (0.9, [1, 1, 1])])},
        "hump": {"scale": kf([(0, [1, 1, 1]), (0.3, [1.1, 1.12, 1.1]), (0.42, [0.82, 0.8, 0.84]), (0.9, [1, 1, 1])])},
        "sac_0": {"scale": kf([(0, [1, 1, 1]), (0.3, [1.2, 1.24, 1.2]), (0.42, [0.6, 0.55, 0.6]), (0.9, [1, 1, 1])])},
        "sac_1": {"scale": kf([(0, [1, 1, 1]), (0.3, [1.2, 1.24, 1.2]), (0.42, [0.6, 0.55, 0.6]), (0.9, [1, 1, 1])])},
        "sac_2": {"scale": kf([(0, [1, 1, 1]), (0.3, [1.24, 1.28, 1.24]), (0.42, [0.55, 0.5, 0.55]), (0.9, [1, 1, 1])])},
        "trachea": {"scale": kf([(0, [1, 1, 1]), (0.36, [1.3, 1, 1.4]), (0.5, [0.9, 1, 0.9]), (0.9, [1, 1, 1])])},
        "jaw_split": {"rotation": kf([(0, [0, 0, 0]), (0.3, [34, 0, 0]), (0.9, [0, 0, 0])])},
        "left_arm": {"rotation": kf([(0, [-10, 0, 8]), (0.42, [16, 0, 18]), (0.9, [-10, 0, 8])])}}}
    A[P_B + "death"] = {"animation_length": 1.5, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [4, 0, 0]), (0.6, [30, 0, 8]), (1.5, [84, 0, 16])]),
                 "position": kf([(0, [0, 0, 0]), (0.6, [0, -4, 0]), (1.5, [0, -13, 0])])},
        "head": {"rotation": kf([(0, [-4, 0, 0]), (0.6, [22, 0, 0]), (1.5, [50, 0, 0])])},
        "hump": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.24, 1.3, 1.24]), (1.5, [0.5, 0.35, 0.5])])},
        "sac_0": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.4, 1.45, 1.4]), (1.5, [0.2, 0.15, 0.2])])},
        "sac_1": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.4, 1.45, 1.4]), (1.5, [0.2, 0.15, 0.2])])},
        "sac_2": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.45, 1.5, 1.45]), (1.5, [0.2, 0.15, 0.2])])},
        "right_arm": {"rotation": kf([(0, [-46, 10, -8]), (1.5, [30, 26, -30])])},
        "bell_r": {"rotation": kf([(0, [-8, 0, 0]), (1.5, [28, 0, 0])])},
        "petal_0": {"rotation": kf([(0, [0, 0, 0]), (1.5, [-40, 0, 0])])},
        "petal_1": {"rotation": kf([(0, [0, 0, 0]), (1.5, [40, 0, 0])])},
        "petal_2": {"rotation": kf([(0, [0, 0, 0]), (1.5, [0, -40, 0])])},
        "petal_3": {"rotation": kf([(0, [0, 0, 0]), (1.5, [0, 40, 0])])},
        "bell_lumen": {"scale": kf([(0, [1, 1, 1]), (1.5, [0.3, 0.3, 0.3])])},
        "trachea": {"scale": kf([(0, [1, 1, 1]), (1.5, [0.5, 0.8, 0.5])])},
        "left_arm": {"rotation": kf([(0, [-10, 0, 8]), (1.5, [30, 0, 26])])},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-28, 0, 0]), (1.5, [-56, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-24, 0, 0]), (1.5, [-50, 0, 0])])}}}
    return A


register("infected_pillager", host="illager", role="A", title="Needle Arbalest",
         ident="geometry.infected_pillager", seed=5201, groups=GROUPS_A,
         build=build_a, ops=ops_a, anims=anims_a, yaw=245,
         peaks={"aim_charge": 0.95, "shoot_recoil": 0.05},
         uv_scales={"needle_chamber": 2, "chamber_core": 3, "mag_drum": 2,
                    "bell_lumen": 2, "optic_mount": 2, "jaw_vent": 2})
register("infected_pillager_b", host="illager", role="B", title="Spore Scatterer",
         ident="geometry.infected_pillager_b", seed=5202, groups=GROUPS_B,
         build=build_b, ops=ops_b, anims=anims_b, yaw=235,
         peaks={"scatter_blast": 0.40},
         uv_scales={"bell_lumen": 3, "bell_mouth": 2, "jaw_intake": 3,
                    "spore_sac_0": 2, "spore_sac_1": 2, "spore_sac_2": 2, "belly_sac": 2})
