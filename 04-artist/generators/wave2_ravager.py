#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""5. infected_ravager — A «Brood Juggernaut» / B «Spined Siege Borer». СУПЕР-ТЯЖЕЛОВЕС.

A: сверхтяжёлый лобовой разрушитель, живой таран. Колоссальная цельная костяная
   лобная плита с зазубренными клиновидными бивнями; шейный воротник из
   перекрывающихся сегментов хитинового панциря; передние конечности утолщены,
   копыта → широкие опорные костяные шпоры; вдоль хребта частокол костяных лезвий.
B: осадная дальнобойная био-артиллерия. Спинной массив → батарея из 8 костяных
   игл-баллист в подвижных мышечных гнёздах; по бокам гидравлические
   стабилизаторы-распорки; голова защищена решётчатым козырьком.

Хост — RavagerModel 1.20.1. Поворот body на 90° свёрнут в мировые координаты точно;
рога (rotX 63°) разложены в осевую ступенчатую цепь по той же дуге, поскольку
geo_pairs_d5 строит AABB без учёта rotation костей.
Морда смотрит в −Z. Ноги: передние Z -9..-1, задние Z 14..22, все Y 0..37.
"""
from __future__ import annotations
import math
from wave2_lib import C, chain, register, kf, R, L, all_faces

P_A = "animation.infected_ravager."
P_B = "animation.infected_ravager_b."

GROUPS_A = [
    ("frontal", "head", [0, 28, -26]),
    ("tusk_r", "frontal", [-8, 24, -27]),
    ("tusk_l", "frontal", [8, 24, -27]),
    ("collar_0", "neck", [0, 30, -10]),
    ("collar_1", "neck", [0, 30, -5]),
    ("collar_2", "neck", [0, 30, 0]),
    ("collar_3", "neck", [0, 30, 4]),
    ("palisade", "body", [0, 36, 4]),
    ("spur_rf", "right_front_leg", [-8, 4, -5]),
    ("spur_lf", "left_front_leg", [8, 4, -5]),
    ("spur_rh", "right_hind_leg", [-8, 4, 18]),
    ("spur_lh", "left_hind_leg", [8, 4, 18]),
]


def build_a(c):
    # ── колоссальная лобная плита
    C(c, "frontal_plate", "frontal", [-9.4, 19.0, -28.4], [18.8, 17.0, 3.0], "bone", 0.021)
    C(c, "frontal_keel", "frontal", [-2.2, 18.0, -30.0], [4.4, 19.0, 2.0], "bone", 0.0215)
    C(c, "frontal_brow", "frontal", [-10.0, 33.0, -29.0], [20.0, 4.0, 4.4], "chitin", 0.022)
    C(c, "frontal_rivet_r", "frontal", [-8.6, 22.0, -29.2], [2.0, 11.0, 1.4], "chitin", 0.0225)
    C(c, "frontal_rivet_l", "frontal", [6.6, 22.1, -29.1], [2.0, 11.0, 1.4], "chitin", 0.023)
    C(c, "frontal_crack_1", "frontal", [-5.0, 21.0, -29.4], [1.2, 13.0, 1.2], "blood", 0.0235)
    C(c, "frontal_crack_2", "frontal", [3.8, 21.1, -29.3], [1.2, 12.0, 1.2], "blood", 0.024)
    # ── зазубренные клиновидные бивни
    for side, sx, par in (("r", -8.0, "tusk_r"), ("l", 8.0, "tusk_l")):
        b = 0.0245 if side == "r" else 0.025
        chain(c, f"tusk_{side}", par,
              [[sx, 23.0, -28.0], [sx * 1.25, 19.0, -31.0], [sx * 1.35, 15.0, -34.0]],
              "bone", b, 3.4, taper=0.45)
        for i in range(3):
            sxx = (-11.8 - i * 0.5) if side == "r" else (10.0 + i * 0.5)
            C(c, f"tusk_serr_{side}_{i}", par,
              [sxx, 21.0 - i * 3.4, -29.4 - i * 2.4],
              [1.8, 2.0, 1.8], "bone", round(b + 0.0024 + i * 0.0005, 5))
    # ── шейный воротник: перекрывающиеся сегменты панциря
    for i, par in enumerate(("collar_0", "collar_1", "collar_2", "collar_3")):
        z = -11.0 + i * 4.6
        C(c, f"collar_band_{i}", par, [-7.6 - 0.2 * i, 21.0, z], [15.2 + 0.4 * i, 13.0, 3.4],
          "chitin", round(0.027 + i * 0.0007, 5))
        C(c, f"collar_lip_{i}", par, [-8.0 - 0.2 * i, 32.4, z - 0.4], [16.0 + 0.4 * i, 2.6, 4.2],
          "bone", round(0.030 + i * 0.0007, 5))
    # ── частокол костяных лезвий вдоль хребта
    C(c, "spine_rail", "palisade", [-3.0, 34.4, -7.0], [6.0, 3.0, 27.0], "flesh", 0.033)
    for i in range(7):
        z = -5.4 + i * 3.9
        h = 7.0 - abs(i - 3) * 0.8
        C(c, f"palisade_blade_{i}", "palisade", [-1.5, 36.6, z], [3.0, h, 2.2], "bone",
          round(0.0335 + i * 0.0006, 5))
        C(c, f"palisade_root_{i}", "palisade", [-3.6, 34.8, z - 0.4], [7.2, 2.4, 3.0], "chitin",
          round(0.0378 + i * 0.0004, 5))
    # ── грудная клетка и дыхательные щели
    C(c, "chest_keel", "body", [-7.6, 17.0, -9.0], [15.2, 12.0, 2.0], "chitin", 0.021)
    for i in range(4):
        C(c, f"gill_r_{i}", "body", [-8.2, 20.0 + i * 3.0, -1.0 + i * 1.2], [1.6, 2.0, 3.4],
          "blood", round(0.0215 + i * 0.0006, 5))
        C(c, f"gill_l_{i}", "body", [6.6, 20.1 + i * 3.0, -1.0 + i * 1.2], [1.6, 2.0, 3.4],
          "blood", round(0.024 + i * 0.0006, 5))
    C(c, "flank_plate_r", "body", [-8.0, 18.0, 8.0], [1.8, 14.0, 12.0], "chitin", 0.0266)
    C(c, "flank_plate_l", "body", [6.2, 18.1, 8.1], [1.8, 14.0, 12.0], "chitin", 0.027)
    C(c, "rump_cap", "body", [-6.6, 30.0, 19.0], [13.2, 5.0, 3.4], "bone", 0.0275)
    # ── морда: глаза, ноздри, челюстные клыки
    C(c, "eye_r", "head", [-7.0, 29.0, -26.2], [2.6, 2.2, 1.4], "sclera", 0.028)
    C(c, "eye_l", "head", [4.4, 29.1, -26.1], [2.6, 2.2, 1.4], "sclera", 0.0285)
    C(c, "nostril_r", "head", [-3.4, 17.0, -30.2], [2.0, 2.4, 1.4], "blood", 0.029)
    C(c, "nostril_l", "head", [1.4, 17.1, -30.1], [2.0, 2.4, 1.4], "blood", 0.0295)
    C(c, "jaw_fang_r", "mouth", [-6.4, 12.4, -24.0], [2.0, 3.0, 2.4], "bone", 0.030)
    C(c, "jaw_fang_l", "mouth", [4.4, 12.5, -24.0], [2.0, 3.0, 2.4], "bone", 0.0305)
    C(c, "jaw_guard", "mouth", [-8.4, 12.0, -26.4], [16.8, 2.4, 2.4], "chitin", 0.031)
    # ── конечности: утолщение и широкие опорные шпоры вместо копыт
    for nm, par, sp, cx, cz, front in (("rf", "right_front_leg", "spur_rf", -8, -5, True),
                                       ("lf", "left_front_leg", "spur_lf", 8, -5, True),
                                       ("rh", "right_hind_leg", "spur_rh", -8, 18, False),
                                       ("lh", "left_hind_leg", "spur_lh", 8, 18, False)):
        b = 0.0315 + (0.0004 if front else 0.0008)
        C(c, f"limb_mass_{nm}", par, [cx - 5.0, 10.0, cz - 5.0], [10.0, 20.0, 10.0], "flesh", b)
        C(c, f"limb_band_{nm}", par, [cx - 5.4, 22.0, cz - 5.4], [10.8, 3.0, 10.8], "chitin", b + 0.0005)
        C(c, f"limb_plate_{nm}", par, [cx - 5.6, 12.0, cz - 6.0], [11.2, 9.0, 2.0], "bone", b + 0.001)
        C(c, f"hoof_spur_{nm}", sp, [cx - 6.0, 0.0, cz - 7.4], [12.0, 4.0, 14.0], "bone", b + 0.0015)
        C(c, f"hoof_cleat_{nm}", sp, [cx - 6.4, 0.0, cz - 9.0], [12.8, 2.2, 2.4], "chitin", b + 0.002)
        C(c, f"hoof_toe_r_{nm}", sp, [cx - 5.4, 0.0, cz - 8.6], [3.4, 2.6, 3.0], "bone", b + 0.0025)
        C(c, f"hoof_toe_l_{nm}", sp, [cx + 2.0, 0.0, cz - 8.6], [3.4, 2.6, 3.0], "bone", b + 0.003)
        C(c, f"leg_tendon_{nm}", par, [cx - 0.8, 4.0, cz + 4.6], [1.6, 18.0, 1.6], "blood", b + 0.0035)


def ops_a():
    # плита читается как КОСТЬ: светятся киль, швы и кромки, а не вся плоскость
    o = [R("frontal_keel", "north", 0.34, 0.04, 0.32, 0.92),
         R("frontal_brow", "north", 0.04, 0.55, 0.92, 0.35)]
    o += [R("frontal_plate", "north", fx, fy, fw, fh)
          for fx, fy, fw, fh in ((0.02, 0.02, 0.96, 0.09), (0.02, 0.89, 0.96, 0.09),
                                 (0.02, 0.11, 0.08, 0.78), (0.90, 0.11, 0.08, 0.78))]
    o += [
         R("eye_r"), R("eye_l"),
         R("nostril_r", col="cyan"), R("nostril_l", col="cyan"),
         R("chest_keel", "north", 0.4, 0.04, 0.2, 0.92),
         R("rump_cap", "south", 0.05, 0.1, 0.9, 0.8),
         R("jaw_guard", "north", 0.03, 0.1, 0.94, 0.8),
         L("frontal_crack_1"), L("frontal_crack_2")]
    o += [R(f"collar_lip_{i}", f, 0.03, 0.0, 0.94, 1.0) for i in range(4)
          for f in ("north", "up")]
    o += [R(f"collar_band_{i}", f, 0.05, 0.05, 0.9, 0.9) for i in range(4) for f in ("east", "west")]
    o += [R(f"palisade_blade_{i}", f, 0.1, 0.0, 0.8, 0.9) for i in range(7)
          for f in ("north", "up")]
    o += [R(f"gill_{s}_{i}", f, 0.0, 0.0, 1.0, 1.0) for s in ("r", "l") for i in range(4)
          for f in ("north", "south", "up", "down")]
    for side in ("r", "l"):
        o += [R(f"tusk_serr_{side}_{i}", f) for i in range(3) for f in ("north", "down", "up")]
        o += [R(f"tusk_{side}_{j}", f, 0.15, 0.15, 0.7, 0.7) for j in range(3) for f in ("north", "down")]
    for nm in ("rf", "lf", "rh", "lh"):
        o += [R(f"hoof_cleat_{nm}", f, 0.03, 0.0, 0.94, 1.0) for f in ("north", "down", "up")]
        o += [R(f"hoof_toe_{s}_{nm}", f, 0.1, 0.1, 0.8, 0.8) for s in ("r", "l") for f in ("north", "down")]
        o += [R(f"leg_tendon_{nm}", f, 0.0, 0.0, 1.0, 1.0, "cyan") for f in ("north", "south", "east", "west")]
        o += [R(f"limb_plate_{nm}", "north", 0.08, 0.72, 0.84, 0.2)]
    o += [R(f"jaw_fang_{s}", f) for s in ("r", "l") for f in ("north", "down")]
    return o


def anims_a():
    A = {}
    t = [round(i * 0.2, 2) for i in range(21)]
    idle = {"animation_length": 4.0, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (2.0, [1.5, 0, 0]), (4.0, [0, 0, 0])]),
                 "scale": kf([(0, [1, 1, 1]), (1.0, [1.02, 1.03, 1.01]), (2.0, [1, 1, 1]),
                              (3.0, [1.02, 1.03, 1.01]), (4.0, [1, 1, 1])]),
                 "position": kf([(0, [0, 0, 0]), (2.0, [0, -0.6, 0]), (4.0, [0, 0, 0])])},
        "neck": {"rotation": kf([(0, [2, 0, 0]), (2.0, [4, 0, 0]), (4.0, [2, 0, 0])])},
        "head": {"rotation": kf([(0, [-2, -3, 0]), (2.0, [-1, 3, 0]), (4.0, [-2, -3, 0])])},
        "mouth": {"rotation": kf([(0, [0, 0, 0]), (1.0, [5, 0, 0]), (2.0, [0, 0, 0]),
                                  (3.0, [5, 0, 0]), (4.0, [0, 0, 0])])},
        "frontal": {"rotation": kf([(0, [0, 0, 0]), (2.0, [2, 0, 0]), (4.0, [0, 0, 0])])},
        "palisade": {"rotation": kf([(0, [0, 0, 0]), (2.0, [-1.5, 0, 0]), (4.0, [0, 0, 0])])},
        "right_front_leg": {"rotation": kf([(0, [0, 0, 0]), (2.0, [-3, 0, 0]), (4.0, [0, 0, 0])])},
        "left_front_leg": {"rotation": kf([(0, [-2, 0, 0]), (2.0, [1, 0, 0]), (4.0, [-2, 0, 0])])},
        "right_hind_leg": {"rotation": kf([(0, [1, 0, 0]), (2.0, [-2, 0, 0]), (4.0, [1, 0, 0])])},
        "left_hind_leg": {"rotation": kf([(0, [0, 0, 0]), (2.0, [3, 0, 0]), (4.0, [0, 0, 0])])}}}
    for i in range(4):
        idle["bones"][f"collar_{i}"] = {"scale": kf([
            (s, [round(1 + 0.02 * math.sin(s * 3.1 + i * 0.7), 3),
                 round(1 + 0.03 * math.sin(s * 3.1 + i * 0.7), 3), 1]) for s in t])}
    A[P_A + "idle"] = idle
    # ram_charge 0.7 — лобная плита параллельно земле, сокрушительный разбег
    A[P_A + "ram_charge"] = {"animation_length": 0.7, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [8, 0, 0]), (0.35, [10, 0, 0]), (0.7, [8, 0, 0])]),
                 "position": kf([(0, [0, -1.6, 0]), (0.35, [0, 0.8, 0]), (0.7, [0, -1.6, 0])])},
        "neck": {"rotation": kf([(0, [26, 0, 0]), (0.35, [30, 0, 0]), (0.7, [26, 0, 0])])},
        "head": {"rotation": kf([(0, [22, 0, 0]), (0.35, [26, 0, 0]), (0.7, [22, 0, 0])])},
        "frontal": {"rotation": kf([(0, [14, 0, 0]), (0.35, [18, 0, 0]), (0.7, [14, 0, 0])])},
        "mouth": {"rotation": kf([(0, [10, 0, 0]), (0.35, [16, 0, 0]), (0.7, [10, 0, 0])])},
        "palisade": {"rotation": kf([(0, [-8, 0, 0]), (0.35, [-5, 0, 0]), (0.7, [-8, 0, 0])])},
        "right_front_leg": {"rotation": kf([(0, [-38, 0, 0]), (0.35, [32, 0, 0]), (0.7, [-38, 0, 0])])},
        "left_front_leg": {"rotation": kf([(0, [32, 0, 0]), (0.35, [-38, 0, 0]), (0.7, [32, 0, 0])])},
        "right_hind_leg": {"rotation": kf([(0, [30, 0, 0]), (0.35, [-34, 0, 0]), (0.7, [30, 0, 0])])},
        "left_hind_leg": {"rotation": kf([(0, [-34, 0, 0]), (0.35, [30, 0, 0]), (0.7, [-34, 0, 0])])},
        "spur_rf": {"rotation": kf([(0, [16, 0, 0]), (0.35, [-14, 0, 0]), (0.7, [16, 0, 0])])},
        "spur_lf": {"rotation": kf([(0, [-14, 0, 0]), (0.35, [16, 0, 0]), (0.7, [-14, 0, 0])])},
        "spur_rh": {"rotation": kf([(0, [-12, 0, 0]), (0.35, [14, 0, 0]), (0.7, [-12, 0, 0])])},
        "spur_lh": {"rotation": kf([(0, [14, 0, 0]), (0.35, [-12, 0, 0]), (0.7, [14, 0, 0])])}}}
    # gore_buck 0.8 — резкий подброс лобной плиты снизу вверх с размахом бивней
    A[P_A + "gore_buck"] = {"animation_length": 0.8, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.2, [14, 0, 0]), (0.34, [-16, 0, 0]),
                                 (0.55, [-6, 0, 0]), (0.8, [0, 0, 0])]),
                 "position": kf([(0, [0, 0, 0]), (0.2, [0, -2.4, 0]), (0.34, [0, 2.0, 0]), (0.8, [0, 0, 0])])},
        "neck": {"rotation": kf([(0, [2, 0, 0]), (0.2, [30, 0, 0]), (0.34, [-34, 0, 0]), (0.8, [2, 0, 0])])},
        "head": {"rotation": kf([(0, [-2, 0, 0]), (0.2, [24, 0, 0]), (0.34, [-40, 0, 0]),
                                 (0.55, [-14, 0, 0]), (0.8, [-2, 0, 0])])},
        "frontal": {"rotation": kf([(0, [0, 0, 0]), (0.2, [16, 0, 0]), (0.34, [-30, 0, 0]), (0.8, [0, 0, 0])])},
        "tusk_r": {"rotation": kf([(0, [0, 0, 0]), (0.2, [10, -14, 0]), (0.34, [-26, -30, 0]), (0.8, [0, 0, 0])])},
        "tusk_l": {"rotation": kf([(0, [0, 0, 0]), (0.2, [10, 14, 0]), (0.34, [-26, 30, 0]), (0.8, [0, 0, 0])])},
        "mouth": {"rotation": kf([(0, [0, 0, 0]), (0.2, [8, 0, 0]), (0.34, [30, 0, 0]), (0.8, [0, 0, 0])])},
        "right_front_leg": {"rotation": kf([(0, [0, 0, 0]), (0.2, [-20, 0, 0]), (0.34, [-46, 0, 0]), (0.8, [0, 0, 0])])},
        "left_front_leg": {"rotation": kf([(0, [0, 0, 0]), (0.2, [-18, 0, 0]), (0.34, [-42, 0, 0]), (0.8, [0, 0, 0])])},
        "palisade": {"rotation": kf([(0, [0, 0, 0]), (0.2, [-10, 0, 0]), (0.34, [12, 0, 0]), (0.8, [0, 0, 0])])}}}
    # death 1.8 — падение на колени, растрескивание лобной брони, обрушение туловища
    A[P_A + "death"] = {"animation_length": 1.8, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.7, [16, 0, 4]), (1.8, [34, 0, 10])]),
                 "position": kf([(0, [0, 0, 0]), (0.7, [0, -8, 0]), (1.8, [0, -18, 0])]),
                 "scale": kf([(0, [1, 1, 1]), (1.8, [1.06, 0.7, 1.02])])},
        "neck": {"rotation": kf([(0, [2, 0, 0]), (0.7, [24, 0, 0]), (1.8, [46, 0, 0])])},
        "head": {"rotation": kf([(0, [-2, 0, 0]), (0.7, [20, 0, 0]), (1.8, [40, 0, 0])])},
        "frontal": {"rotation": kf([(0, [0, 0, 0]), (0.8, [10, 0, 0]), (1.8, [26, 0, 8])]),
                    "scale": kf([(0, [1, 1, 1]), (0.8, [1.04, 1.02, 1]), (1.8, [1.1, 0.86, 1])])},
        "tusk_r": {"rotation": kf([(0, [0, 0, 0]), (1.8, [20, -24, 0])])},
        "tusk_l": {"rotation": kf([(0, [0, 0, 0]), (1.8, [18, 22, 0])])},
        "mouth": {"rotation": kf([(0, [0, 0, 0]), (1.8, [26, 0, 0])])},
        "palisade": {"rotation": kf([(0, [0, 0, 0]), (1.8, [18, 0, 6])])},
        "right_front_leg": {"rotation": kf([(0, [0, 0, 0]), (0.6, [-40, 0, 0]), (1.8, [-84, 0, 0])])},
        "left_front_leg": {"rotation": kf([(0, [0, 0, 0]), (0.6, [-36, 0, 0]), (1.8, [-80, 0, 0])])},
        "right_hind_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-30, 0, 0]), (1.8, [-70, 0, 0])])},
        "left_hind_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-26, 0, 0]), (1.8, [-66, 0, 0])])},
        "spur_rf": {"rotation": kf([(0, [0, 0, 0]), (1.8, [40, 0, 0])])},
        "spur_lf": {"rotation": kf([(0, [0, 0, 0]), (1.8, [36, 0, 0])])},
        **{f"collar_{i}": {"rotation": kf([(0, [0, 0, 0]), (1.8, [14 - i * 4, 0, 0])])} for i in range(4)}}}
    return A


# ═══════════════════════════ ВАРИАНТ B ═══════════════════════════
GROUPS_B = [
    ("battery", "body", [0, 36, 4]),
    ("visor", "head", [0, 28, -26]),
    ("stab_r", "body", [-7, 24, 2]),
    ("stab_l", "body", [7, 24, 2]),
    ("stab_rh", "body", [-6, 22, 24]),
    ("stab_lh", "body", [6, 22, 24]),
]
for i in range(8):
    GROUPS_B.append((f"socket_{i}", "battery", [(-4.2 if i % 2 == 0 else 4.2), 36, -4 + (i // 2) * 6]))
    GROUPS_B.append((f"needle_{i}", f"socket_{i}", [(-4.2 if i % 2 == 0 else 4.2), 38, -4 + (i // 2) * 6]))


def build_b(c):
    # ── спинной массив: батарея из 8 игл-баллист в мышечных гнёздах
    C(c, "battery_bed", "battery", [-6.4, 33.0, -7.0], [12.8, 5.0, 27.0], "flesh", 0.021)
    C(c, "battery_rail_r", "battery", [-6.8, 35.4, -6.0], [2.0, 3.0, 25.0], "chitin", 0.0215)
    C(c, "battery_rail_l", "battery", [4.8, 35.5, -6.0], [2.0, 3.0, 25.0], "chitin", 0.022)
    for i in range(8):
        sx = -4.2 if i % 2 == 0 else 4.2
        z = -4.0 + (i // 2) * 6.0
        C(c, f"socket_mass_{i}", f"socket_{i}", [sx - 2.2, 34.4, z - 2.2], [4.4, 5.0, 4.4],
          "flesh", round(0.0225 + i * 0.0005, 5))
        C(c, f"socket_ring_{i}", f"socket_{i}", [sx - 2.6, 38.6, z - 2.6], [5.2, 1.6, 5.2],
          "chitin", round(0.0266 + i * 0.0005, 5))
        C(c, f"socket_glow_{i}", f"socket_{i}", [sx - 1.4, 39.8, z - 1.4], [2.8, 1.4, 2.8],
          "acid", round(0.0307 + i * 0.0005, 5))
        # игла уходит вверх-назад; выходит за гнездо → не мёртвый куб
        chain(c, f"ballista_{i}", f"needle_{i}",
              [[sx, 40.4, z], [sx * 1.1, 45.0, z + 2.4], [sx * 1.15, 49.4, z + 4.6]],
              "bone", 0.0348 + i * 0.0004, 2.2, taper=0.5)
        C(c, f"needle_tip_{i}", f"needle_{i}", [sx * 1.15 - 0.7, 49.4, z + 4.0], [1.4, 2.6, 1.4],
          "bone", round(0.0381 + i * 0.0003, 5))
    # ── решётчатый козырёк головы
    C(c, "visor_frame", "visor", [-9.0, 18.0, -28.0], [18.0, 18.0, 2.0], "chitin", 0.021)
    for i in range(5):
        C(c, f"visor_bar_v_{i}", "visor", [-8.0 + i * 4.0, 18.6, -29.4], [1.6, 16.6, 1.6], "bone",
          round(0.0215 + i * 0.0006, 5))
    for i in range(4):
        C(c, f"visor_bar_h_{i}", "visor", [-8.4, 20.0 + i * 4.4, -29.2], [16.8, 1.6, 1.6], "bone",
          round(0.0246 + i * 0.0006, 5))
    C(c, "visor_brow", "visor", [-9.6, 34.0, -29.6], [19.2, 3.4, 4.0], "bone", 0.0272)
    C(c, "eye_r", "head", [-7.0, 29.0, -26.2], [2.6, 2.2, 1.4], "sclera", 0.0275)
    C(c, "eye_l", "head", [4.4, 29.1, -26.1], [2.6, 2.2, 1.4], "sclera", 0.028)
    C(c, "nostril_r", "head", [-3.4, 17.0, -30.2], [2.0, 2.4, 1.4], "blood", 0.0285)
    C(c, "nostril_l", "head", [1.4, 17.1, -30.1], [2.0, 2.4, 1.4], "blood", 0.029)
    C(c, "jaw_vent", "mouth", [-7.0, 12.2, -25.0], [14.0, 2.6, 3.0], "chitin", 0.0295)
    # ── гидравлические стабилизаторы-распорки по бортам
    for nm, sx, sz, par in (("r", -7.0, 2.0, "stab_r"), ("l", 7.0, 2.1, "stab_l"),
                            ("rh", -6.0, 25.0, "stab_rh"), ("lh", 6.0, 25.1, "stab_lh")):
        b = 0.030 + (0.0004 if nm.startswith("r") else 0.0008)
        sgn = -1 if sx < 0 else 1
        rear = len(nm) == 2
        # задний кожух тянется от крупа (Z 19) назад за ноги (Z 27) — и крепится, и не мёртв
        hz, hd = (sz - 6.0, 8.0) if rear else (sz - 2.0, 4.0)
        C(c, f"stab_housing_{nm}", par, [sx - 1.8, 18.0, hz], [3.6, 8.0, hd], "chitin", b)
        chain(c, f"stab_piston_{nm}", par,
              [[sx + sgn * 1.0, 17.0, sz], [sx + sgn * 3.4, 11.0, sz], [sx + sgn * 5.0, 4.0, sz]],
              "bone", b + 0.0006, 2.6, taper=0.2)
        C(c, f"stab_foot_{nm}", par, [sx + sgn * 5.0 - 2.2, 0.0, sz - 2.6], [4.4, 2.0, 5.2],
          "bone", b + 0.003)
        C(c, f"stab_hose_{nm}", par, [sx - 0.6, 15.0, sz - 3.0 if rear else sz + 2.2],
          [1.2, 8.0, 1.2], "blood", b + 0.0036)
    # ── корпус: полости давления, бортовые панели
    C(c, "pressure_sac_r", "body", [-8.0, 20.0, 6.0], [2.4, 9.0, 9.0], "spore", 0.034)
    C(c, "pressure_sac_l", "body", [5.6, 20.1, 6.1], [2.4, 9.0, 9.0], "spore", 0.0345)
    C(c, "pressure_band_1", "body", [-7.4, 22.0, 4.0], [14.8, 2.0, 2.4], "chitin", 0.035)
    C(c, "pressure_band_2", "body", [-7.4, 26.0, 12.0], [14.8, 2.0, 2.4], "chitin", 0.0355)
    C(c, "rump_vent", "body", [-4.0, 28.0, 20.0], [8.0, 5.0, 2.6], "acid", 0.036)
    C(c, "neck_collar", "neck", [-6.0, 21.0, -11.0], [12.0, 13.0, 3.0], "chitin", 0.0365)
    C(c, "neck_ring", "neck", [-7.6, 32.0, -6.0], [15.2, 2.4, 10.0], "bone", 0.037)
    # ── ноги
    for nm, par, cx, cz in (("rf", "right_front_leg", -8, -5), ("lf", "left_front_leg", 8, -5),
                            ("rh", "right_hind_leg", -8, 18), ("lh", "left_hind_leg", 8, 18)):
        b = 0.0375
        C(c, f"limb_mass_{nm}", par, [cx - 4.8, 10.0, cz - 4.8], [9.6, 19.0, 9.6], "flesh", b)
        C(c, f"limb_band_{nm}", par, [cx - 5.2, 22.0, cz - 5.2], [10.4, 2.8, 10.4], "chitin", b + 0.0004)
        C(c, f"hoof_pad_{nm}", par, [cx - 5.4, 0.0, cz - 6.4], [10.8, 3.4, 12.8], "bone", b + 0.0008)
        C(c, f"leg_tendon_{nm}", par, [cx - 0.8, 4.0, cz + 4.4], [1.6, 17.0, 1.6], "blood", b + 0.0012)


def ops_b():
    o = [R("visor_brow", "north", 0.03, 0.5, 0.94, 0.4)]
    o += [R("visor_frame", "north", fx, fy, fw, fh)
          for fx, fy, fw, fh in ((0.02, 0.02, 0.96, 0.1), (0.02, 0.88, 0.96, 0.1),
                                 (0.02, 0.12, 0.09, 0.76), (0.89, 0.12, 0.09, 0.76))]
    o += [
         R("eye_r"), R("eye_l"), R("nostril_r", col="cyan"), R("nostril_l", col="cyan"),
         R("rump_vent", "south", 0.05, 0.05, 0.9, 0.9),
         R("neck_ring", "up", 0.04, 0.04, 0.92, 0.92),
         R("jaw_vent", "north", 0.03, 0.1, 0.94, 0.8),
         R("battery_bed", "up", 0.04, 0.04, 0.92, 0.1),
         R("battery_bed", "up", 0.04, 0.86, 0.92, 0.1),
         R("pressure_sac_r", "west", 0.2, 0.2, 0.6, 0.6),
         R("pressure_sac_l", "east", 0.2, 0.2, 0.6, 0.6)]
    o += all_faces("rump_vent", inset=0.06)
    o += [R(f"socket_glow_{i}", f) for i in range(8) for f in ("up", "north", "south", "east", "west")]
    o += [R(f"socket_ring_{i}", f, 0.06, 0.0, 0.88, 1.0) for i in range(8)
          for f in ("north", "south", "east", "west")]
    o += [R(f"needle_tip_{i}", f) for i in range(8) for f in ("up", "north", "south", "east", "west")]
    o += [R(f"ballista_{i}_{j}", f, 0.3, 0.1, 0.4, 0.8) for i in range(8) for j in (1, 2)
          for f in ("north", "south")]
    o += [R(f"visor_bar_v_{i}", f, 0.0, 0.03, 1.0, 0.94) for i in range(5) for f in ("north", "east", "west")]
    o += [R(f"visor_bar_h_{i}", f, 0.03, 0.0, 0.94, 1.0) for i in range(4) for f in ("north", "up", "down")]
    o += [R(f"pressure_band_{i}", f, 0.03, 0.0, 0.94, 1.0) for i in (1, 2) for f in ("north", "south", "up")]
    for nm in ("r", "l", "rh", "lh"):
        o += [R(f"stab_foot_{nm}", f, 0.08, 0.0, 0.84, 1.0) for f in ("down", "north", "south")]
        o += [R(f"stab_hose_{nm}", f, 0.0, 0.0, 1.0, 1.0, "cyan") for f in ("north", "south", "east", "west")]
        o += [R(f"stab_piston_{nm}_{j}", f, 0.2, 0.15, 0.6, 0.7) for j in range(3) for f in ("north", "south")]
    for nm in ("rf", "lf", "rh", "lh"):
        o += [R(f"hoof_pad_{nm}", f, 0.05, 0.0, 0.9, 1.0) for f in ("north", "down")]
        o += [R(f"leg_tendon_{nm}", f, 0.0, 0.0, 1.0, 1.0, "cyan") for f in ("north", "south", "east", "west")]
    return o


def anims_b():
    A = {}
    t = [round(i * 0.2, 2) for i in range(21)]
    idle = {"animation_length": 4.0, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (2.0, [1, 0, 0]), (4.0, [0, 0, 0])]),
                 "scale": kf([(0, [1, 1, 1]), (2.0, [1.015, 1.02, 1.01]), (4.0, [1, 1, 1])])},
        "neck": {"rotation": kf([(0, [1, 0, 0]), (2.0, [3, 0, 0]), (4.0, [1, 0, 0])])},
        "head": {"rotation": kf([(0, [0, -4, 0]), (2.0, [0, 4, 0]), (4.0, [0, -4, 0])])},
        "battery": {"rotation": kf([(0, [0, 0, 0]), (2.0, [-2, 0, 0]), (4.0, [0, 0, 0])])},
        "mouth": {"rotation": kf([(0, [0, 0, 0]), (2.0, [4, 0, 0]), (4.0, [0, 0, 0])])}}}
    for i in range(8):
        ph = i * 0.24
        idle["bones"][f"socket_{i}"] = {"scale": kf([
            (s, [round(1 + 0.05 * math.sin(s * 2.6 + ph * 4), 3),
                 round(1 + 0.07 * math.sin(s * 2.6 + ph * 4), 3),
                 round(1 + 0.05 * math.sin(s * 2.6 + ph * 4), 3)]) for s in t])}
        # медленная перекалибровка игл
        idle["bones"][f"needle_{i}"] = {"rotation": kf([
            (s, [round(-6 + 5 * math.sin(s * 0.9 + ph * 3), 2),
                 round(4 * math.cos(s * 0.7 + ph * 3), 2), 0]) for s in t])}
    A[P_B + "idle"] = idle
    # siege_brace 1.2 — распорки заглубляются в грунт, стационарный режим
    A[P_B + "siege_brace"] = {"animation_length": 1.2, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-4, 0, 0]), (1.2, [-5, 0, 0])]),
                 "position": kf([(0, [0, 0, 0]), (0.5, [0, -3.0, 0]), (1.2, [0, -3.4, 0])])},
        "neck": {"rotation": kf([(0, [1, 0, 0]), (0.5, [10, 0, 0]), (1.2, [12, 0, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-8, 0, 0]), (1.2, [-10, 0, 0])])},
        "battery": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-16, 0, 0]), (1.2, [-20, 0, 0])])},
        "stab_r": {"rotation": kf([(0, [0, 0, 0]), (0.5, [0, 0, -26]), (1.2, [0, 0, -34])])},
        "stab_l": {"rotation": kf([(0, [0, 0, 0]), (0.5, [0, 0, 26]), (1.2, [0, 0, 34])])},
        "stab_rh": {"rotation": kf([(0, [0, 0, 0]), (0.5, [0, 0, -22]), (1.2, [0, 0, -30])])},
        "stab_lh": {"rotation": kf([(0, [0, 0, 0]), (0.5, [0, 0, 22]), (1.2, [0, 0, 30])])},
        "right_front_leg": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-14, 0, 0]), (1.2, [-18, 0, 0])])},
        "left_front_leg": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-14, 0, 0]), (1.2, [-18, 0, 0])])},
        "right_hind_leg": {"rotation": kf([(0, [0, 0, 0]), (0.5, [12, 0, 0]), (1.2, [16, 0, 0])])},
        "left_hind_leg": {"rotation": kf([(0, [0, 0, 0]), (0.5, [12, 0, 0]), (1.2, [16, 0, 0])])},
        **{f"needle_{i}": {"rotation": kf([(0, [-6, 0, 0]), (0.6, [-34, 0, 0]), (1.2, [-40, 0, 0])])}
           for i in range(8)}}}
    # volley_fire 1.6 — поочерёдный залп 8 игл с сильной отдачей по корпусу
    vf = {"animation_length": 1.6, "loop": False, "bones": {
        "neck": {"rotation": kf([(0, [12, 0, 0]), (1.6, [12, 0, 0])])},
        "head": {"rotation": kf([(0, [-10, 0, 0]), (1.6, [-10, 0, 0])])},
        "battery": {"rotation": kf([(0, [-20, 0, 0]), (1.6, [-20, 0, 0])])},
        "stab_r": {"rotation": kf([(0, [0, 0, -34]), (1.6, [0, 0, -34])])},
        "stab_l": {"rotation": kf([(0, [0, 0, 34]), (1.6, [0, 0, 34])])},
        "stab_rh": {"rotation": kf([(0, [0, 0, -30]), (1.6, [0, 0, -30])])},
        "stab_lh": {"rotation": kf([(0, [0, 0, 30]), (1.6, [0, 0, 30])])}}}
    body_rot = [(0, [-5, 0, 0])]
    body_pos = [(0, [0, -3.4, 0])]
    for i in range(8):
        t0 = round(0.1 + i * 0.17, 2)
        body_rot += [(t0, [-5 - 5, 0, (-1 if i % 2 == 0 else 1) * 3]),
                     (round(t0 + 0.08, 2), [-5, 0, 0])]
        body_pos += [(t0, [0, -3.4 + 1.2, 1.6]), (round(t0 + 0.08, 2), [0, -3.4, 0])]
        vf["bones"][f"needle_{i}"] = {"rotation": kf([
            (0, [-40, 0, 0]), (t0, [-40, 0, 0]),
            (round(t0 + 0.05, 2), [-6, 0, 0]), (round(t0 + 0.14, 2), [-40, 0, 0]), (1.6, [-40, 0, 0])]),
            "position": kf([(0, [0, 0, 0]), (t0, [0, 0, 0]),
                            (round(t0 + 0.05, 2), [0, 5.0, 6.0]),
                            (round(t0 + 0.16, 2), [0, 0, 0]), (1.6, [0, 0, 0])])}
        vf["bones"][f"socket_{i}"] = {"scale": kf([
            (0, [1, 1, 1]), (t0, [1, 1, 1]),
            (round(t0 + 0.04, 2), [1.24, 0.7, 1.24]),
            (round(t0 + 0.16, 2), [1, 1, 1]), (1.6, [1, 1, 1])])}
    body_rot.append((1.6, [-5, 0, 0])); body_pos.append((1.6, [0, -3.4, 0]))
    vf["bones"]["body"] = {"rotation": kf(sorted(body_rot)), "position": kf(sorted(body_pos))}
    A[P_B + "volley_fire"] = vf
    # death 1.9 — детонация полостей давления, сброс игл, разрушение каркаса
    A[P_B + "death"] = {"animation_length": 1.9, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [-5, 0, 0]), (0.5, [-14, 0, 6]), (1.9, [30, 0, 12])]),
                 "position": kf([(0, [0, -3.4, 0]), (0.5, [0, -6, 0]), (1.9, [0, -18, 0])]),
                 "scale": kf([(0, [1, 1, 1]), (0.4, [1.12, 1.1, 1.08]), (1.9, [1.08, 0.6, 1.04])])},
        "neck": {"rotation": kf([(0, [12, 0, 0]), (0.6, [26, 0, 0]), (1.9, [48, 0, 0])])},
        "head": {"rotation": kf([(0, [-10, 0, 0]), (0.6, [16, 0, 0]), (1.9, [38, 0, 0])])},
        "battery": {"rotation": kf([(0, [-20, 0, 0]), (0.4, [-34, 0, 0]), (1.9, [16, 0, 8])])},
        "pressure_sac_r": {"scale": kf([(0, [1, 1, 1]), (0.35, [1.5, 1.4, 1.4]), (1.9, [0.2, 0.15, 0.2])])},
        "pressure_sac_l": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.5, 1.4, 1.4]), (1.9, [0.2, 0.15, 0.2])])},
        "visor": {"rotation": kf([(0, [0, 0, 0]), (1.9, [22, 0, 10])])},
        "stab_r": {"rotation": kf([(0, [0, 0, -34]), (1.9, [0, 0, 20])])},
        "stab_l": {"rotation": kf([(0, [0, 0, 34]), (1.9, [0, 0, -20])])},
        "stab_rh": {"rotation": kf([(0, [0, 0, -30]), (1.9, [0, 0, 18])])},
        "stab_lh": {"rotation": kf([(0, [0, 0, 30]), (1.9, [0, 0, -18])])},
        "right_front_leg": {"rotation": kf([(0, [-18, 0, 0]), (0.6, [-44, 0, 0]), (1.9, [-86, 0, 0])])},
        "left_front_leg": {"rotation": kf([(0, [-18, 0, 0]), (0.6, [-40, 0, 0]), (1.9, [-82, 0, 0])])},
        "right_hind_leg": {"rotation": kf([(0, [16, 0, 0]), (0.7, [-28, 0, 0]), (1.9, [-70, 0, 0])])},
        "left_hind_leg": {"rotation": kf([(0, [16, 0, 0]), (0.7, [-24, 0, 0]), (1.9, [-66, 0, 0])])},
        **{f"needle_{i}": {"rotation": kf([(0, [-40, 0, 0]), (0.4 + i * 0.05, [-70, 0, 0]),
                                           (1.9, [40 + i * 6, 0, (-1 if i % 2 else 1) * 30])]),
                           "position": kf([(0, [0, 0, 0]), (0.4 + i * 0.05, [0, 3, 2]),
                                           (1.9, [0, -14 - i, 6 + i])])} for i in range(8)},
        **{f"socket_{i}": {"scale": kf([(0, [1, 1, 1]), (0.35, [1.3, 1.2, 1.3]), (1.9, [0.4, 0.3, 0.4])])}
           for i in range(8)}}}
    return A


register("infected_ravager", host="ravager", role="A", title="Brood Juggernaut",
         ident="geometry.infected_ravager", seed=5501, groups=GROUPS_A,
         build=build_a, ops=ops_a, anims=anims_a, yaw=250,
         peaks={"ram_charge": 0.35, "gore_buck": 0.35},
         uv_scales={"frontal_plate": 2, "frontal_keel": 2, "chest_keel": 2,
                    "eye_r": 3, "eye_l": 3, "rump_cap": 2})
register("infected_ravager_b", host="ravager", role="B", title="Spined Siege Borer",
         ident="geometry.infected_ravager_b", seed=5502, groups=GROUPS_B,
         build=build_b, ops=ops_b, anims=anims_b, yaw=250,
         peaks={"siege_brace": 1.1, "volley_fire": 0.60},
         uv_scales={"visor_frame": 2, "battery_bed": 2, "rump_vent": 2,
                    "eye_r": 3, "eye_l": 3, "pressure_sac_r": 2, "pressure_sac_l": 2})
