#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1. infected_vindicator — A «Grave Cleaver» / B «Twin Reaver».

A: тяжёлый штурмовик прорыва, одиночные сокрушительные удары.
   Правая конечность → массивное широкое лезвие-тесак из спрессованного костяного
   нароста с фиброзными стяжками; левая редуцирована до скрюченной культи;
   височный костяной щиток деформирует лицевой профиль; дорсальный экзо-хребет
   прорывает мантию.
B: сверхподвижный дуэлянт, высокая частота атак.
   Скрещённые руки разделены и удлинены в парные серповидные зазубренные
   клинки-ножницы; мантия снизу разорвана, ноги усилены связками для затяжных
   прыжков; грудь защищена решёткой вторичных рёбер.

Хост — IllagerModel 1.20.1 (см. wave2_lib.illager_host), кубы 1:1.
"""
from __future__ import annotations
import math
from wave2_lib import (C, chain, register, kf, R, L, all_faces)

P_A = "animation.infected_vindicator."
P_B = "animation.infected_vindicator_b."


# ═══════════════════════════ ВАРИАНТ A ═══════════════════════════
GROUPS_A = [
    ("shoulder_r", "right_arm", [-6, 22, 0]),
    ("cleaver_arm", "right_arm", [-7, 15, 0]),
    ("cleaver_blade", "cleaver_arm", [-10, 12, -6]),
    ("stump_l", "left_arm", [6, 16, 0]),
    ("spine_1", "body", [0, 23, 3]),
    ("spine_2", "spine_1", [0, 26, 4.5]),
    ("spine_3", "spine_2", [0, 29, 5.5]),
    ("temple", "head", [0, 29, -2]),
]


def build_a(c):
    # ── правый плечевой пояс: спрессованный костяной нарост + фиброзные стяжки
    C(c, "shoulder_mass", "shoulder_r", [-10.2, 18.4, -4.2], [7.4, 7.2, 8.4], "bone", 0.021)
    C(c, "shoulder_cap", "shoulder_r", [-10.8, 23.6, -3.4], [6.2, 3.0, 6.8], "chitin", 0.0215)
    C(c, "strap_r_1", "shoulder_r", [-10.6, 19.2, -4.8], [1.2, 6.0, 9.2], "blood", 0.022)
    C(c, "strap_r_2", "shoulder_r", [-4.4, 19.0, -4.6], [1.2, 6.4, 8.8], "blood", 0.0225)
    C(c, "strap_r_cross", "shoulder_r", [-9.8, 21.4, -5.0], [6.4, 1.3, 1.2], "blood", 0.023)
    C(c, "deltoid_flesh", "shoulder_r", [-9.6, 16.2, -3.6], [5.6, 3.4, 7.2], "flesh", 0.0235)
    C(c, "upper_r_mass", "right_arm", [-9.6, 12.2, -3.4], [5.4, 6.6, 6.8], "flesh", 0.024)
    C(c, "upper_r_plate", "right_arm", [-10.0, 13.0, -3.8], [1.4, 5.4, 7.6], "bone", 0.0245)
    # ── предплечье-тесак: рукоять, костяное полотно, зазубренная кромка
    C(c, "cleaver_fore", "cleaver_arm", [-9.8, 12.0, -3.6], [5.6, 6.6, 7.2], "flesh", 0.025)
    C(c, "cleaver_fore_plate", "cleaver_arm", [-10.3, 12.6, -3.2], [1.3, 5.6, 6.4], "bone", 0.0255)
    C(c, "cleaver_grip", "cleaver_arm", [-9.4, 10.4, -3.2], [4.6, 3.4, 6.4], "bone", 0.026)
    C(c, "cleaver_tendon", "cleaver_arm", [-8.6, 11.0, -5.2], [1.2, 7.4, 1.2], "blood", 0.0265)
    C(c, "blade_body", "cleaver_blade", [-11.4, 3.0, -15.0], [2.8, 14.0, 12.6], "chitin", 0.027)
    C(c, "blade_spine", "cleaver_blade", [-11.9, 14.4, -12.0], [3.8, 3.4, 10.0], "bone", 0.0275)
    C(c, "blade_fuller", "cleaver_blade", [-11.8, 6.4, -12.4], [3.6, 7.6, 8.0], "blood", 0.028)
    C(c, "blade_tip", "cleaver_blade", [-11.2, 5.0, -17.4], [2.4, 9.0, 2.8], "bone", 0.0285)
    for i in range(4):
        z = -15.6 + i * 3.0
        C(c, f"blade_serr_{i}", "cleaver_blade", [-11.2, 1.4 - 0.1 * i, z], [2.4, 2.4, 2.2],
          "bone", round(0.029 + i * 0.0006, 5))
    C(c, "blade_heel", "cleaver_blade", [-11.6, 12.0, -5.4], [3.6, 5.0, 4.0], "bone", 0.0315)
    # ── левая конечность: скрюченная культя с крючком
    C(c, "stump_upper", "stump_l", [4.2, 15.4, -2.8], [4.6, 8.6, 5.6], "flesh", 0.032)
    C(c, "stump_cap", "stump_l", [4.0, 14.0, -3.0], [5.0, 2.4, 6.0], "bone", 0.0325)
    chain(c, "stump_hook", "stump_l",
          [[6.4, 14.2, -3.4], [6.0, 12.8, -5.4], [5.0, 12.2, -7.0]], "bone", 0.033, 2.2, taper=0.35)
    C(c, "stump_tendon_1", "stump_l", [7.4, 15.0, -2.2], [1.0, 7.0, 1.0], "blood", 0.0355)
    C(c, "stump_tendon_2", "stump_l", [4.6, 15.2, 2.6], [1.0, 6.6, 1.0], "blood", 0.036)
    C(c, "stump_scar", "stump_l", [4.4, 17.6, -3.2], [4.2, 3.0, 1.2], "blood", 0.0365)
    # ── височный костяной щиток: деформация лицевого профиля
    C(c, "temple_shield_r", "temple", [-5.4, 25.6, -4.6], [2.2, 7.4, 7.2], "bone", 0.037)
    C(c, "temple_shield_l", "temple", [3.3, 26.2, -4.4], [2.0, 6.6, 6.8], "bone", 0.0375)
    C(c, "temple_ridge", "temple", [-5.0, 31.2, -5.0], [10.0, 2.6, 2.4], "bone", 0.038)
    C(c, "temple_spike_r", "temple", [-6.0, 28.4, -1.0], [1.6, 4.4, 2.0], "bone", 0.0385)
    C(c, "jaw_guard", "head", [-3.6, 23.4, -5.4], [7.2, 2.6, 2.6], "bone", 0.039)
    C(c, "eye_r", "head", [-3.4, 28.4, -4.6], [2.4, 1.8, 1.0], "sclera", 0.0395)
    C(c, "eye_l", "head", [1.0, 28.6, -4.5], [2.4, 1.8, 1.0], "sclera", 0.0305)
    C(c, "brow_scar", "head", [-3.8, 30.4, -4.4], [7.6, 1.2, 0.9], "blood", 0.031)
    # ── дорсальный экзо-хребет, прорывающий мантию
    C(c, "dorsal_base", "spine_1", [-3.0, 21.4, 2.6], [6.0, 4.4, 4.6], "flesh", 0.0315)
    C(c, "dorsal_v1", "spine_1", [-2.4, 24.0, 3.6], [4.8, 3.6, 4.0], "bone", 0.032)
    C(c, "dorsal_v2", "spine_2", [-2.0, 26.6, 4.4], [4.0, 3.4, 3.6], "bone", 0.0325)
    C(c, "dorsal_v3", "spine_3", [-1.6, 29.2, 5.0], [3.2, 3.2, 3.2], "bone", 0.033)
    C(c, "dorsal_crest_1", "spine_1", [-1.0, 27.0, 6.4], [2.0, 4.6, 2.2], "bone", 0.0335)
    C(c, "dorsal_crest_2", "spine_2", [-0.9, 29.6, 7.0], [1.8, 4.2, 2.0], "bone", 0.034)
    C(c, "dorsal_crest_3", "spine_3", [-0.8, 32.0, 7.4], [1.6, 3.8, 1.8], "bone", 0.0345)
    C(c, "dorsal_cord_l", "spine_1", [-3.4, 22.0, 3.0], [1.0, 8.0, 1.0], "blood", 0.035)
    C(c, "dorsal_cord_r", "spine_1", [2.4, 22.2, 3.1], [1.0, 7.6, 1.0], "blood", 0.0355)
    # ── торс: рваная мантия, обнажённая грудина, боковые тяжи
    C(c, "chest_plate", "body", [-4.4, 17.4, -4.0], [8.8, 6.4, 1.6], "flesh", 0.036)
    C(c, "sternum_cord", "body", [-0.8, 15.0, -4.4], [1.6, 8.0, 1.4], "blood", 0.0365)
    C(c, "flank_l", "body", [3.4, 14.0, -3.2], [2.4, 8.0, 6.4], "flesh", 0.037)
    C(c, "flank_r", "body", [-5.8, 14.2, -3.1], [2.4, 7.6, 6.2], "flesh", 0.0375)
    C(c, "mantle_tear_1", "body", [-4.8, 4.0, -3.8], [2.0, 5.0, 1.4], "robe", 0.038)
    C(c, "mantle_tear_2", "body", [2.9, 3.6, -3.9], [1.8, 5.4, 1.4], "robe", 0.0385)
    C(c, "mantle_tear_3", "body", [-1.0, 3.2, 3.4], [2.2, 4.6, 1.4], "robe", 0.039)
    C(c, "belt_strap", "body", [-4.7, 12.6, -3.7], [9.4, 1.8, 7.4], "chitin", 0.0395)
    # ── ноги: костяные наколенники и шпоры для упора при рубящем ударе
    for side, bx in (("r", -4.2), ("l", 0.2)):
        C(c, f"knee_{side}", f"{ 'right' if side=='r' else 'left'}_leg",
          [bx, 6.0, -4.8], [4.0, 3.4, 3.4], "bone", 0.021 + (0 if side == "r" else 0.0005))
        C(c, f"spur_{side}", f"{ 'right' if side=='r' else 'left'}_leg",
          [bx + 0.4, 0.2, -4.4], [3.2, 2.0, 2.6], "bone", 0.022 + (0 if side == "r" else 0.0005))
        C(c, f"shin_strap_{side}", f"{ 'right' if side=='r' else 'left'}_leg",
          [bx - 0.2, 2.6, -2.4], [4.4, 1.2, 4.8], "blood", 0.023 + (0 if side == "r" else 0.0005))


def ops_a():
    o = [R("eye_r"), R("eye_l"), *[R(bn, f, 0.0, 0.0, 1.0, 1.0, "cyan")
            for bn in ("sternum_cord", "dorsal_cord_l", "dorsal_cord_r")
            for f in ("north", "south", "east", "west")],
         R("blade_heel", "north", 0.15, 0.1, 0.7, 0.6),
         R("chest_plate", "north", 0.08, 0.1, 0.84, 0.8),
         R("shoulder_cap", "up", 0.1, 0.1, 0.8, 0.8),
         R("shoulder_cap", "west", 0.1, 0.1, 0.8, 0.8),
         R("stump_cap", "down", 0.1, 0.1, 0.8, 0.8)]
    o += all_faces("blade_fuller", inset=0.12)
    o += [R("eye_r", f, 0.0, 0.0, 1.0, 1.0) for f in ("north", "west", "east")]
    o += [R("eye_l", f, 0.0, 0.0, 1.0, 1.0) for f in ("north", "west", "east")]
    o += [
         R("cleaver_tendon", "north", 0.0, 0.1, 1.0, 0.8),
         R("stump_scar", "north", 0.05, 0.2, 0.9, 0.6),
         R("brow_scar", "north", 0.05, 0.0, 0.9, 1.0)]
    for i in range(4):
        o.append(R(f"blade_serr_{i}", "down", 0.0, 0.0, 1.0, 1.0))
    for i in range(1, 4):
        o.append(R(f"dorsal_crest_{i}", "north", 0.2, 0.0, 0.6, 0.5))
    for s in ("r", "l"):
        o.append(R(f"spur_{s}", "north", 0.1, 0.3, 0.8, 0.7))
    return o


def anims_a():
    A = {}
    # idle 3.0 — переминание под весом тесака, левая культя подрагивает
    t = [round(i * 0.15, 2) for i in range(21)]
    A[P_A + "idle"] = {"animation_length": 3.0, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [4, 0, -3]), (1.5, [5, 0, -5]), (3.0, [4, 0, -3])]),
                 "position": kf([(0, [0, 0, 0]), (1.5, [0, -0.5, 0]), (3.0, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-3, 4, 0]), (1.5, [-2, -4, 0]), (3.0, [-3, 4, 0])])},
        "right_arm": {"rotation": kf([(0, [8, 0, -6]), (1.5, [11, 0, -9]), (3.0, [8, 0, -6])])},
        "cleaver_arm": {"rotation": kf([(0, [-6, 0, 0]), (1.5, [-9, 0, 0]), (3.0, [-6, 0, 0])])},
        "cleaver_blade": {"rotation": kf([(0, [3, 0, 2]), (1.5, [5, 0, 4]), (3.0, [3, 0, 2])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 10]), (1.5, [-11, 0, 13]), (3.0, [-14, 0, 10])])},
        "stump_l": {"rotation": kf([(s, [round(4 * math.sin(s * 5.5), 2), 0,
                                          round(3 * math.cos(s * 6.5), 2)]) for s in t])},
        "spine_1": {"rotation": kf([(0, [-3, 0, 0]), (1.5, [-5, 0, 0]), (3.0, [-3, 0, 0])])},
        "spine_2": {"rotation": kf([(0, [-2, 0, 0]), (1.5, [-4, 0, 0]), (3.0, [-2, 0, 0])])},
        "spine_3": {"rotation": kf([(0, [-2, 0, 0]), (1.5, [-3, 0, 0]), (3.0, [-2, 0, 0])])}}}
    # charge_run 0.6 — неумолимый спринт, тесак отведён назад для замаха
    A[P_A + "charge_run"] = {"animation_length": 0.6, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [22, 0, -4]), (0.3, [24, 0, -2]), (0.6, [22, 0, -4])]),
                 "position": kf([(0, [0, -1.0, 0]), (0.3, [0, 0.6, 0]), (0.6, [0, -1.0, 0])])},
        "head": {"rotation": kf([(0, [-18, 0, 0]), (0.3, [-14, 0, 0]), (0.6, [-18, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [46, 0, -14]), (0.3, [54, 0, -10]), (0.6, [46, 0, -14])])},
        "cleaver_arm": {"rotation": kf([(0, [24, 0, 0]), (0.3, [30, 0, 0]), (0.6, [24, 0, 0])])},
        "cleaver_blade": {"rotation": kf([(0, [10, 0, 0]), (0.3, [14, 0, 0]), (0.6, [10, 0, 0])])},
        "left_arm": {"rotation": kf([(0, [-40, 0, 18]), (0.3, [-24, 0, 14]), (0.6, [-40, 0, 18])])},
        "right_leg": {"rotation": kf([(0, [-34, 0, 0]), (0.3, [30, 0, 0]), (0.6, [-34, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [30, 0, 0]), (0.3, [-34, 0, 0]), (0.6, [30, 0, 0])])},
        "spine_1": {"rotation": kf([(0, [-10, 0, 0]), (0.3, [-6, 0, 0]), (0.6, [-10, 0, 0])])},
        "spine_2": {"rotation": kf([(0, [-8, 0, 0]), (0.3, [-5, 0, 0]), (0.6, [-8, 0, 0])])}}}
    # overhead_cleave 0.9 — замах над головой, вертикальный рубящий удар, сотрясение
    A[P_A + "overhead_cleave"] = {"animation_length": 0.9, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [4, 0, -3]), (0.25, [-16, 0, -6]), (0.4, [34, 0, -2]),
                                 (0.55, [26, 0, -3]), (0.9, [4, 0, -3])]),
                 "position": kf([(0, [0, 0, 0]), (0.25, [0, 1.4, 0]), (0.4, [0, -2.6, 0]),
                                 (0.5, [0, -1.2, 0]), (0.6, [0, -1.8, 0]), (0.9, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-3, 0, 0]), (0.25, [-24, 0, 0]), (0.4, [22, 0, 0]), (0.9, [-3, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [8, 0, -6]), (0.25, [-165, 0, -22]), (0.4, [26, 0, -4]),
                                      (0.55, [14, 0, -6]), (0.9, [8, 0, -6])])},
        "cleaver_arm": {"rotation": kf([(0, [-6, 0, 0]), (0.25, [-34, 0, 0]), (0.4, [18, 0, 0]), (0.9, [-6, 0, 0])])},
        "cleaver_blade": {"rotation": kf([(0, [3, 0, 2]), (0.25, [-22, 0, 0]), (0.4, [16, 0, 0]),
                                          (0.5, [8, 0, 0]), (0.9, [3, 0, 2])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 10]), (0.25, [-70, 0, 30]), (0.4, [10, 0, 16]), (0.9, [-14, 0, 10])])},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.25, [-14, 0, 0]), (0.4, [22, 0, 0]), (0.9, [0, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.25, [12, 0, 0]), (0.4, [-18, 0, 0]), (0.9, [0, 0, 0])])},
        "spine_1": {"rotation": kf([(0, [-3, 0, 0]), (0.25, [-20, 0, 0]), (0.4, [16, 0, 0]), (0.9, [-3, 0, 0])])},
        "spine_2": {"rotation": kf([(0, [-2, 0, 0]), (0.25, [-16, 0, 0]), (0.4, [14, 0, 0]), (0.9, [-2, 0, 0])])},
        "spine_3": {"rotation": kf([(0, [-2, 0, 0]), (0.25, [-12, 0, 0]), (0.4, [12, 0, 0]), (0.9, [-2, 0, 0])])}}}
    # death 1.5 — тесак валится, каркас оседает, хребет складывается
    A[P_A + "death"] = {"animation_length": 1.5, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [4, 0, -3]), (0.6, [30, 0, -10]), (1.5, [84, 0, -16])]),
                 "position": kf([(0, [0, 0, 0]), (0.6, [0, -4, 0]), (1.5, [0, -13, 0])])},
        "head": {"rotation": kf([(0, [-3, 0, 0]), (0.6, [18, 0, 0]), (1.5, [46, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [8, 0, -6]), (0.5, [-20, 0, -30]), (1.5, [40, 0, -46])])},
        "cleaver_arm": {"rotation": kf([(0, [-6, 0, 0]), (1.5, [30, 0, 0])])},
        "cleaver_blade": {"rotation": kf([(0, [3, 0, 2]), (1.5, [24, 0, 18])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 10]), (1.5, [34, 0, 30])])},
        "stump_l": {"rotation": kf([(0, [0, 0, 0]), (1.5, [26, 0, 0])])},
        "spine_1": {"rotation": kf([(0, [-3, 0, 0]), (0.5, [-24, 0, 0]), (1.5, [18, 0, 0])])},
        "spine_2": {"rotation": kf([(0, [-2, 0, 0]), (0.55, [-20, 0, 0]), (1.5, [22, 0, 0])])},
        "spine_3": {"rotation": kf([(0, [-2, 0, 0]), (0.6, [-16, 0, 0]), (1.5, [26, 0, 0])])},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-30, 0, 0]), (1.5, [-58, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-26, 0, 0]), (1.5, [-52, 0, 0])])}}}
    return A


# ═══════════════════════════ ВАРИАНТ B ═══════════════════════════
GROUPS_B = [
    ("shoulder_r", "right_arm", [-6, 22, 0]),
    ("shoulder_l", "left_arm", [6, 22, 0]),
    ("fore_r", "right_arm", [-6, 16, 0]),
    ("fore_l", "left_arm", [6, 16, 0]),
    ("sickle_r", "fore_r", [-6, 12, -4]),
    ("sickle_l", "fore_l", [6, 12, -4]),
    ("ribcage", "body", [0, 20, -3]),
    ("shin_r", "right_leg", [-2, 6, 0]),
    ("shin_l", "left_leg", [2, 6, 0]),
]


def build_b(c):
    # ── плечи разделены и разведены (скрещённый rig ванили раскрыт)
    for side, sx, par in (("r", -1, "right_arm"), ("l", 1, "left_arm")):
        b = 0.021 if side == "r" else 0.0215
        C(c, f"shoulder_mass_{side}", f"shoulder_{side}", [sx * 6 - 3.4, 18.6, -3.6], [6.8, 6.4, 7.2],
          "flesh", b)
        C(c, f"shoulder_plate_{side}", f"shoulder_{side}", [sx * 6 - 3.8, 23.2, -3.0], [7.6, 2.8, 6.0],
          "bone", b + 0.0006)
        C(c, f"shoulder_strap_{side}", f"shoulder_{side}", [sx * 6 - 4.0, 19.4, -4.2], [1.2, 5.6, 8.4],
          "blood", b + 0.0012)
        C(c, f"upper_{side}", par, [sx * 6 - 2.6, 12.4, -2.8], [5.2, 6.8, 5.6], "flesh", b + 0.0018)
        C(c, f"fore_mass_{side}", f"fore_{side}", [sx * 6 - 2.4, 12.2, -2.6], [4.8, 6.4, 5.2], "flesh", b + 0.0024)
        C(c, f"fore_plate_{side}", f"fore_{side}", [sx * 6 - 2.8, 12.8, -3.0], [1.3, 5.4, 6.0], "bone", b + 0.003)
        C(c, f"wrist_{side}", f"fore_{side}", [sx * 6 - 2.0, 10.8, -2.8], [4.0, 3.0, 5.2], "bone", b + 0.0036)
        # серповидный зазубренный клинок: дуга вперёд-вниз, кромка вовнутрь
        pts = [[sx * 6, 12.4, -4.6], [sx * 5.2, 11.6, -8.4], [sx * 3.8, 11.0, -12.0],
               [sx * 2.2, 10.6, -15.0]]
        chain(c, f"sickle_{side}", f"sickle_{side}", pts, "bone", b + 0.0042, 2.6, taper=0.42)
        for i in range(4):
            z = -6.0 - i * 2.9
            C(c, f"sickle_tooth_{side}_{i}", f"sickle_{side}",
              [sx * (5.4 - i * 0.9) - 0.7, 9.8 - 0.1 * i, z], [1.4, 2.0, 1.7], "bone",
              round(b + 0.0072 + i * 0.0005, 5))
        C(c, f"sickle_edge_{side}", f"sickle_{side}", [sx * 3.4 - 0.5, 9.6, -16.0], [1.0, 2.6, 5.4],
          "chitin", b + 0.0096)
        C(c, f"sickle_tendon_{side}", f"fore_{side}", [sx * 6 - 0.5, 11.4, -3.6], [1.0, 7.0, 1.0],
          "blood", b + 0.0102)
    # ── грудная решётка вторичных рёбер
    C(c, "rib_sternum", "ribcage", [-0.9, 15.2, -4.6], [1.8, 8.6, 1.6], "bone", 0.031)
    for i in range(4):
        y = 16.0 + i * 2.0
        C(c, f"rib_l_{i}", "ribcage", [0.6, y, -4.4], [3.8, 1.3, 1.5], "bone", round(0.0315 + i * 0.0006, 5))
        C(c, f"rib_r_{i}", "ribcage", [-4.4, y + 0.1, -4.3], [3.8, 1.3, 1.5], "bone", round(0.034 + i * 0.0006, 5))
    C(c, "rib_clav_l", "ribcage", [1.0, 22.4, -4.2], [3.6, 1.4, 1.6], "bone", 0.0365)
    C(c, "rib_clav_r", "ribcage", [-4.6, 22.5, -4.1], [3.6, 1.4, 1.6], "bone", 0.037)
    C(c, "rib_membrane", "ribcage", [-3.4, 16.4, -3.9], [6.8, 6.4, 1.0], "flesh", 0.0375)
    # ── голова: узкий хищный профиль, фасеточные глаза, мандибулы
    C(c, "brow_blade", "head", [-4.4, 30.6, -4.8], [8.8, 2.4, 2.2], "bone", 0.038)
    C(c, "eye_r", "head", [-3.5, 28.2, -4.6], [2.6, 2.0, 1.0], "sclera", 0.0385)
    C(c, "eye_l", "head", [0.9, 28.3, -4.5], [2.6, 2.0, 1.0], "sclera", 0.039)
    C(c, "mandible_r", "head", [-3.2, 23.6, -5.6], [1.6, 2.8, 2.8], "bone", 0.0395)
    C(c, "mandible_l", "head", [1.6, 23.7, -5.5], [1.6, 2.8, 2.8], "bone", 0.021)
    C(c, "crest_fin", "head", [-1.0, 33.4, -1.6], [2.0, 3.6, 5.0], "bone", 0.0215)
    C(c, "neck_cord", "head", [-0.7, 22.6, 2.4], [1.4, 3.0, 1.4], "blood", 0.022)
    # ── разорванная мантия + усиленные связками ноги для затяжных прыжков
    C(c, "mantle_shred_1", "body", [-4.7, 4.2, -3.7], [1.8, 6.0, 1.3], "robe", 0.0225)
    C(c, "mantle_shred_2", "body", [3.0, 3.8, -3.8], [1.6, 6.4, 1.3], "robe", 0.023)
    C(c, "mantle_shred_3", "body", [-1.2, 3.4, 3.1], [2.4, 5.6, 1.6], "robe", 0.0235)
    C(c, "hip_band", "body", [-4.6, 12.4, -3.6], [9.2, 1.6, 7.2], "chitin", 0.024)
    for side, bx, par, sh in (("r", -4.0, "right_leg", "shin_r"), ("l", 0.0, "left_leg", "shin_l")):
        b = 0.0245 if side == "r" else 0.025
        C(c, f"thigh_strap_{side}", par, [bx - 0.3, 7.4, -4.0], [4.6, 1.4, 7.6], "blood", b)
        C(c, f"thigh_plate_{side}", par, [bx - 0.2, 8.6, -2.7], [4.4, 3.4, 1.4], "bone", b + 0.0006)
        C(c, f"shin_mass_{side}", sh, [bx - 0.2, 1.6, -2.4], [4.4, 6.0, 4.8], "flesh", b + 0.0012)
        C(c, f"shin_guard_{side}", sh, [bx - 0.4, 2.2, -2.9], [4.8, 5.0, 1.4], "bone", b + 0.0018)
        C(c, f"tendon_{side}", sh, [bx + 1.4, 1.8, 2.0], [1.2, 8.0, 1.2], "blood", b + 0.0024)
        C(c, f"foot_claw_{side}", sh, [bx - 0.1, 0.1, -4.6], [4.2, 1.8, 2.8], "bone", b + 0.003)
        C(c, f"heel_spur_{side}", sh, [bx + 0.6, 0.2, 2.2], [2.8, 1.6, 2.4], "bone", b + 0.0036)


def ops_b():
    o = [R("eye_r"), R("eye_l"), L("rib_sternum"),
         *[R("neck_cord", f, 0.0, 0.0, 1.0, 1.0, "cyan") for f in ("north", "south", "east", "west")],
         R("rib_membrane", "north", 0.05, 0.1, 0.9, 0.8),
         R("crest_fin", "north", 0.2, 0.0, 0.6, 0.6),
         R("crest_fin", "up", 0.1, 0.1, 0.8, 0.8),
         R("hip_band", "north", 0.05, 0.2, 0.9, 0.6),
         R("shoulder_plate_r", "up", 0.1, 0.1, 0.8, 0.8),
         R("shoulder_plate_l", "up", 0.1, 0.1, 0.8, 0.8)]
    o += [R("eye_r", f) for f in ("north", "west", "east")]
    o += [R("eye_l", f) for f in ("north", "west", "east")]
    o += [R(f"sickle_edge_{s}", f, 0.0, 0.0, 1.0, 1.0)
          for s in ("r", "l") for f in ("north", "south", "up", "down")]
    for side in ("r", "l"):
        o.append(L(f"sickle_tendon_{side}"))
        o.append(R(f"sickle_edge_{side}", "north", 0.0, 0.0, 1.0, 1.0))
        for i in range(4):
            o.append(R(f"sickle_tooth_{side}_{i}", "down", 0.0, 0.0, 1.0, 1.0))
        o.append(R(f"foot_claw_{side}", "north", 0.1, 0.2, 0.8, 0.8))
        o.append(L(f"tendon_{side}"))
    for i in range(4):
        o.append(R(f"rib_l_{i}", "north", 0.1, 0.2, 0.8, 0.6))
        o.append(R(f"rib_r_{i}", "north", 0.1, 0.2, 0.8, 0.6))
    return o


def anims_b():
    A = {}
    # idle 1.6 — пружинистая стойка, клинки скрещиваются перед грудью
    t = [round(i * 0.1, 2) for i in range(17)]
    A[P_B + "idle"] = {"animation_length": 1.6, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [10, 0, 0]), (0.8, [12, 0, 0]), (1.6, [10, 0, 0])]),
                 "position": kf([(0, [0, -0.8, 0]), (0.8, [0, -0.2, 0]), (1.6, [0, -0.8, 0])])},
        "head": {"rotation": kf([(0, [-8, 6, 0]), (0.8, [-6, -6, 0]), (1.6, [-8, 6, 0])])},
        "right_arm": {"rotation": kf([(0, [-52, 26, -18]), (0.8, [-56, 30, -22]), (1.6, [-52, 26, -18])])},
        "left_arm": {"rotation": kf([(0, [-52, -26, 18]), (0.8, [-56, -30, 22]), (1.6, [-52, -26, 18])])},
        "fore_r": {"rotation": kf([(0, [-30, 0, 0]), (0.8, [-34, 0, 0]), (1.6, [-30, 0, 0])])},
        "fore_l": {"rotation": kf([(0, [-30, 0, 0]), (0.8, [-34, 0, 0]), (1.6, [-30, 0, 0])])},
        "sickle_r": {"rotation": kf([(s, [0, round(6 * math.sin(s * 4.2), 2), 0]) for s in t])},
        "sickle_l": {"rotation": kf([(s, [0, round(-6 * math.sin(s * 4.2), 2), 0]) for s in t])},
        "right_leg": {"rotation": kf([(0, [-12, 0, 0]), (0.8, [-16, 0, 0]), (1.6, [-12, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [10, 0, 0]), (0.8, [14, 0, 0]), (1.6, [10, 0, 0])])},
        "shin_r": {"rotation": kf([(0, [16, 0, 0]), (0.8, [20, 0, 0]), (1.6, [16, 0, 0])])},
        "shin_l": {"rotation": kf([(0, [-12, 0, 0]), (0.8, [-16, 0, 0]), (1.6, [-12, 0, 0])])},
        "ribcage": {"scale": kf([(0, [1, 1, 1]), (0.8, [1.02, 1.01, 1.03]), (1.6, [1, 1, 1])])}}}
    # sprint 0.45 — стелющийся зигзагообразный бег
    A[P_B + "sprint"] = {"animation_length": 0.45, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [40, -8, 0]), (0.225, [42, 8, 0]), (0.45, [40, -8, 0])]),
                 "position": kf([(0, [0, -2.4, 0]), (0.225, [0, -1.4, 0]), (0.45, [0, -2.4, 0])])},
        "head": {"rotation": kf([(0, [-34, 6, 0]), (0.225, [-32, -6, 0]), (0.45, [-34, 6, 0])])},
        "right_arm": {"rotation": kf([(0, [-70, 10, -26]), (0.225, [-30, 16, -14]), (0.45, [-70, 10, -26])])},
        "left_arm": {"rotation": kf([(0, [-30, -16, 14]), (0.225, [-70, -10, 26]), (0.45, [-30, -16, 14])])},
        "fore_r": {"rotation": kf([(0, [-24, 0, 0]), (0.225, [-40, 0, 0]), (0.45, [-24, 0, 0])])},
        "fore_l": {"rotation": kf([(0, [-40, 0, 0]), (0.225, [-24, 0, 0]), (0.45, [-40, 0, 0])])},
        "right_leg": {"rotation": kf([(0, [-48, 0, 0]), (0.225, [42, 0, 0]), (0.45, [-48, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [42, 0, 0]), (0.225, [-48, 0, 0]), (0.45, [42, 0, 0])])},
        "shin_r": {"rotation": kf([(0, [34, 0, 0]), (0.225, [-18, 0, 0]), (0.45, [34, 0, 0])])},
        "shin_l": {"rotation": kf([(0, [-18, 0, 0]), (0.225, [34, 0, 0]), (0.45, [-18, 0, 0])])}}}
    # scissor_flurry 0.8 — серия встречных секущих ударов крест-накрест
    A[P_B + "scissor_flurry"] = {"animation_length": 0.8, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [10, 0, 0]), (0.15, [18, -14, 0]), (0.3, [16, 14, 0]),
                                 (0.45, [20, -12, 0]), (0.6, [18, 12, 0]), (0.8, [10, 0, 0])]),
                 "position": kf([(0, [0, -0.8, 0]), (0.3, [0, -1.6, -1.2]), (0.6, [0, -1.4, -0.8]), (0.8, [0, -0.8, 0])])},
        "right_arm": {"rotation": kf([(0, [-52, 26, -18]), (0.1, [-96, 44, -40]), (0.2, [-20, -30, 20]),
                                      (0.35, [-92, 40, -36]), (0.5, [-24, -26, 18]),
                                      (0.65, [-88, 36, -32]), (0.8, [-52, 26, -18])])},
        "left_arm": {"rotation": kf([(0, [-52, -26, 18]), (0.1, [-20, 30, -20]), (0.2, [-96, -44, 40]),
                                     (0.35, [-24, 26, -18]), (0.5, [-92, -40, 36]),
                                     (0.65, [-26, 24, -16]), (0.8, [-52, -26, 18])])},
        "fore_r": {"rotation": kf([(0, [-30, 0, 0]), (0.2, [24, 0, 0]), (0.5, [22, 0, 0]), (0.8, [-30, 0, 0])])},
        "fore_l": {"rotation": kf([(0, [-30, 0, 0]), (0.1, [24, 0, 0]), (0.35, [22, 0, 0]), (0.8, [-30, 0, 0])])},
        "sickle_r": {"rotation": kf([(0, [0, 0, 0]), (0.15, [0, -34, 0]), (0.3, [0, 30, 0]),
                                     (0.5, [0, -28, 0]), (0.8, [0, 0, 0])])},
        "sickle_l": {"rotation": kf([(0, [0, 0, 0]), (0.15, [0, 34, 0]), (0.3, [0, -30, 0]),
                                     (0.5, [0, 28, 0]), (0.8, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-8, 0, 0]), (0.3, [-14, 0, 0]), (0.8, [-8, 0, 0])])},
        "right_leg": {"rotation": kf([(0, [-12, 0, 0]), (0.3, [-26, 0, 0]), (0.8, [-12, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [10, 0, 0]), (0.3, [24, 0, 0]), (0.8, [10, 0, 0])])}}}
    # death 1.3 — клинки распадаются крестом, ноги подкашиваются
    A[P_B + "death"] = {"animation_length": 1.3, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [10, 0, 0]), (0.5, [36, 0, 12]), (1.3, [86, 0, 20])]),
                 "position": kf([(0, [0, -0.8, 0]), (0.5, [0, -5, 0]), (1.3, [0, -14, 0])])},
        "head": {"rotation": kf([(0, [-8, 0, 0]), (0.5, [20, 0, 0]), (1.3, [50, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-52, 26, -18]), (1.3, [30, 60, -50])])},
        "left_arm": {"rotation": kf([(0, [-52, -26, 18]), (1.3, [28, -58, 48])])},
        "fore_r": {"rotation": kf([(0, [-30, 0, 0]), (1.3, [26, 0, 0])])},
        "fore_l": {"rotation": kf([(0, [-30, 0, 0]), (1.3, [24, 0, 0])])},
        "sickle_r": {"rotation": kf([(0, [0, 0, 0]), (1.3, [20, -40, 0])])},
        "sickle_l": {"rotation": kf([(0, [0, 0, 0]), (1.3, [18, 38, 0])])},
        "ribcage": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.08, 1.04, 1.12]), (1.3, [0.7, 0.6, 0.7])])},
        "right_leg": {"rotation": kf([(0, [-12, 0, 0]), (0.6, [-34, 0, 0]), (1.3, [-62, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [10, 0, 0]), (0.6, [-30, 0, 0]), (1.3, [-58, 0, 0])])},
        "shin_r": {"rotation": kf([(0, [16, 0, 0]), (1.3, [40, 0, 0])])},
        "shin_l": {"rotation": kf([(0, [-12, 0, 0]), (1.3, [36, 0, 0])])}}}
    return A


register("infected_vindicator", host="illager", role="A", title="Grave Cleaver",
         ident="geometry.infected_vindicator", seed=5101, groups=GROUPS_A,
         build=build_a, ops=ops_a, anims=anims_a,
         yaw=245,
         uv_scales={"eye_r": 3, "eye_l": 3, "blade_fuller": 2, "blade_heel": 2,
                    "chest_plate": 2, "stump_scar": 2})
register("infected_vindicator_b", host="illager", role="B", title="Twin Reaver",
         ident="geometry.infected_vindicator_b", seed=5102, groups=GROUPS_B,
         build=build_b, ops=ops_b, anims=anims_b,
         yaw=215,
         uv_scales={"eye_r": 3, "eye_l": 3, "neck_cord": 3, "rib_membrane": 2, "crest_fin": 2,
                    "sickle_edge_r": 2, "sickle_edge_l": 2})
