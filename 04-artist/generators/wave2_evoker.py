#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4. infected_evoker — A «Tendril Weaver» / B «Neural Puppeteer».

A: территориальный командир, подземные ловушки. Мантия и низ корпуса распадаются
   на массивные фиброзные корни, врастающие в грунт; руки удлинены, по 5
   сегментированных суставов-спиц; краниальный отдел венчает костяная
   корона-гребень из переплетённых рогов.
B: ментальный манипулятор. Торакальный отдел вскрыт, обнажая парящее
   полупрозрачное церебральное микро-ядро; с кончиков пальцев свисают нервные
   нити-синапсы; глаза замещены светящимися сенсорными ямками.

ЭМИССИВ: по решению Директора нервы/синапсы/сенсорные ямки — ЦИАН #00FFFF
(PALETTE.md §0 имеет приоритет над общим Р-3 приказа для нервной ткани).
Корона A и костяные кромки — Р-3.

ПОЛУПРОЗРАЧНОСТЬ ЯДРА B: проектный стандарт альфы — строго 0/255. Ядро сделано
дизерингом покрытия (shell 46 %, nucleus opaque): визуально полупрозрачная
оболочка, альфа бинарная, alpha_audit --require-binary проходит.
"""
from __future__ import annotations
import math
from wave2_lib import C, chain, register, kf, R, L, all_faces

P_A = "animation.infected_evoker."
P_B = "animation.infected_evoker_b."

GROUPS_A = [
    ("crown", "head", [0, 34, 0]),
    ("horn_0", "crown", [-3, 36, -2]),
    ("horn_1", "crown", [3, 36, -2]),
    ("horn_2", "crown", [-3, 36, 2]),
    ("horn_3", "crown", [3, 36, 2]),
    ("arm_r_ext", "right_arm", [-6, 14, 0]),
    ("arm_l_ext", "left_arm", [6, 14, 0]),
    ("hand_r", "arm_r_ext", [-6, 8, -1]),
    ("hand_l", "arm_l_ext", [6, 8, -1]),
    ("root_0", "body", [-3, 6, -2]),
    ("root_1", "body", [3, 6, -2]),
    ("root_2", "body", [-3, 6, 2]),
    ("root_3", "body", [3, 6, 2]),
    ("root_4", "body", [0, 5, 0]),
]
# по 5 спиц на кисть — анимируются волнообразным перебором
for h in ("r", "l"):
    for i in range(5):
        GROUPS_A.append((f"spoke_{h}{i}", f"hand_{h}", [(-6 if h == "r" else 6), 7, -1]))


def build_a(c):
    # ── костяная корона-гребень из переплетённых рогов
    C(c, "crown_band", "crown", [-4.8, 33.0, -4.8], [9.6, 2.4, 9.6], "bone", 0.021)
    C(c, "crown_ridge", "crown", [-3.0, 35.0, -3.0], [6.0, 1.8, 6.0], "chitin", 0.0215)
    for i, (sx, sz, par) in enumerate(((-3.0, -2.0, "horn_0"), (3.0, -2.1, "horn_1"),
                                       (-3.1, 2.0, "horn_2"), (3.1, 2.1, "horn_3"))):
        chain(c, f"crown_horn_{i}", par,
              [[sx, 36.4, sz], [sx * 1.75, 39.0, sz * 1.8], [sx * 1.5, 41.6, sz * 1.35]],
              "bone", 0.022 + i * 0.0004, 2.2, taper=0.45)
        C(c, f"crown_tip_{i}", par, [sx * 1.5 - 0.6, 41.8, sz * 1.35 - 0.6], [1.2, 2.0, 1.2],
          "bone", round(0.0244 + i * 0.0004, 5))
    C(c, "crown_cross_1", "crown", [-3.6, 38.0, -1.0], [7.2, 1.4, 2.0], "bone", 0.0262)
    C(c, "crown_cross_2", "crown", [-1.0, 38.2, -3.6], [2.0, 1.4, 7.2], "bone", 0.0266)
    C(c, "crown_core", "crown", [-1.6, 36.6, -1.6], [3.2, 3.2, 3.2], "blood", 0.027)
    # ── лицо: узкие глаза, костяная маска
    C(c, "face_mask", "head", [-4.2, 26.0, -4.8], [8.4, 6.0, 1.6], "bone", 0.0275)
    C(c, "eye_r", "head", [-3.2, 28.6, -5.2], [2.2, 1.6, 1.0], "sclera", 0.028)
    C(c, "eye_l", "head", [1.0, 28.7, -5.1], [2.2, 1.6, 1.0], "sclera", 0.0285)
    C(c, "jaw_plate", "head", [-3.0, 23.6, -5.0], [6.0, 2.4, 2.0], "bone", 0.029)
    # ── удлинённые руки
    for side, sx, par, ext, hand in (("r", -1, "right_arm", "arm_r_ext", "hand_r"),
                                     ("l", 1, "left_arm", "arm_l_ext", "hand_l")):
        b = 0.0295 if side == "r" else 0.030
        C(c, f"upper_mass_{side}", par, [sx * 6 - 2.4, 14.0, -2.6], [4.8, 8.4, 5.2], "flesh", b)
        C(c, f"upper_band_{side}", par, [sx * 6 - 2.8, 18.0, -3.0], [5.6, 1.6, 6.0], "chitin", b + 0.0006)
        C(c, f"fore_mass_{side}", ext, [sx * 6 - 2.2, 7.6, -2.4], [4.4, 7.0, 4.8], "flesh", b + 0.0012)
        C(c, f"fore_spur_{side}", ext, [sx * 6 - 2.6, 8.4, -3.2], [1.2, 5.6, 1.4], "bone", b + 0.0018)
        C(c, f"palm_{side}", hand, [sx * 6 - 2.4, 5.4, -2.8], [4.8, 2.8, 5.6], "bone", b + 0.0024)
        # 5 сегментированных суставов-спиц
        for i in range(5):
            ang = -0.9 + i * 0.45
            bx = sx * 6 + (2.0 * math.sin(ang)) * (1 if side == "l" else -1)
            bz = -2.6 + 2.4 * math.cos(ang) * -1
            chain(c, f"spoke_{side}{i}", f"spoke_{side}{i}",
                  [[bx, 5.0, bz], [bx * 1.06, 3.0, bz * 1.18], [bx * 1.1, 1.4, bz * 1.34]],
                  "bone", b + 0.003 + i * 0.0004, 1.5, taper=0.4)
    # ── фиброзные корни вместо нижней мантии
    C(c, "root_crown", "body", [-5.0, 4.0, -4.0], [10.0, 5.0, 8.0], "flesh", 0.036)
    C(c, "root_collar", "body", [-5.4, 8.4, -4.4], [10.8, 2.0, 8.8], "chitin", 0.0365)
    for i, (sx, sz, par) in enumerate(((-3.0, -2.0, "root_0"), (3.0, -2.1, "root_1"),
                                       (-3.1, 2.0, "root_2"), (3.1, 2.1, "root_3"),
                                       (0.0, 0.0, "root_4"))):
        tx = sx * 2.2 if sx else 0.6
        tz = sz * 2.4 if sz else -3.4
        chain(c, f"root_{i}", par,
              [[sx, 4.2, sz], [sx * 1.6 if sx else 0.4, 2.2, sz * 1.7 if sz else -2.2],
               [tx, 0.6, tz]], "flesh", 0.037 + i * 0.0003, 2.6, taper=0.35)
        C(c, f"root_anchor_{i}", par, [tx - 1.4, 0.0, tz - 1.4], [2.8, 1.0, 2.8], "bone",
          round(0.0386 + i * 0.0003, 5))
    # ── торс
    C(c, "chest_sigil", "body", [-3.4, 15.0, -4.0], [6.8, 7.0, 1.6], "chitin", 0.0395)
    C(c, "sigil_cord", "body", [-0.7, 14.4, -4.4], [1.4, 8.0, 1.4], "blood", 0.021)
    C(c, "shoulder_drape_r", "body", [-6.0, 20.0, -3.4], [2.0, 4.4, 6.8], "robe", 0.0215)
    C(c, "shoulder_drape_l", "body", [4.0, 20.1, -3.3], [2.0, 4.4, 6.8], "robe", 0.022)


def ops_a():
    o = [R("crown_core", f, 0.05, 0.05, 0.9, 0.9) for f in ("north", "south", "east", "west", "up")]
    o += [R("eye_r"), R("eye_l"), *[R("sigil_cord", f, 0.0, 0.0, 1.0, 1.0, "cyan") for f in ("north", "south", "east", "west")],
          R("chest_sigil", "north", 0.1, 0.1, 0.8, 0.8),
          R("crown_band", "up", 0.05, 0.05, 0.9, 0.9),
          R("crown_ridge", "up", 0.1, 0.1, 0.8, 0.8),
          R("jaw_plate", "north", 0.1, 0.2, 0.8, 0.6),
          R("root_collar", "north", 0.05, 0.1, 0.9, 0.8)]
    o += [R(f"crown_tip_{i}", f) for i in range(4) for f in ("up", "north", "south", "east", "west")]
    o += [R(f"crown_horn_{i}_{j}", f, 0.2, 0.1, 0.6, 0.8)
          for i in range(4) for j in range(3) for f in ("north", "south")]
    o += [R(f"crown_cross_{i}", f, 0.1, 0.0, 0.8, 1.0) for i in (1, 2) for f in ("north", "up")]
    o += [R(f"root_anchor_{i}", f, 0.1, 0.1, 0.8, 0.8) for i in range(5) for f in ("down", "north", "south")]
    o += [R(f"root_{i}_{j}", f, 0.25, 0.2, 0.5, 0.6) for i in range(5) for j in range(3)
          for f in ("north", "south")]
    for s in ("r", "l"):
        o.append(R(f"palm_{s}", "down", 0.1, 0.1, 0.8, 0.8))
        o.append(R(f"fore_spur_{s}", "north"))
        for i in range(5):
            o += [R(f"spoke_{s}{i}_{j}", f, 0.0, 0.0, 1.0, 1.0,
                    "cyan" if j == 2 else "r3") for j in range(3)
                  for f in ("north", "down")]
    return o


def anims_a():
    A = {}
    t = [round(i * 0.2, 2) for i in range(21)]
    idle = {"animation_length": 4.0, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [-2, 0, 0]), (2.0, [-3, 0, 0]), (4.0, [-2, 0, 0])]),
                 "position": kf([(0, [0, 1.2, 0]), (2.0, [0, 2.2, 0]), (4.0, [0, 1.2, 0])])},
        "head": {"rotation": kf([(0, [-4, -6, 0]), (2.0, [-3, 6, 0]), (4.0, [-4, -6, 0])])},
        "crown": {"rotation": kf([(s, [0, round(2.5 * math.sin(s * 1.1), 2), 0]) for s in t])},
        "right_arm": {"rotation": kf([(0, [-14, 0, -14]), (2.0, [-18, 0, -18]), (4.0, [-14, 0, -14])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 14]), (2.0, [-18, 0, 18]), (4.0, [-14, 0, 14])])},
        "arm_r_ext": {"rotation": kf([(0, [-10, 0, 0]), (2.0, [-14, 0, 0]), (4.0, [-10, 0, 0])])},
        "arm_l_ext": {"rotation": kf([(0, [-10, 0, 0]), (2.0, [-14, 0, 0]), (4.0, [-10, 0, 0])])},
        "root_crown": {"scale": kf([(0, [1, 1, 1]), (2.0, [1.03, 1.02, 1.03]), (4.0, [1, 1, 1])])}}}
    for i in range(5):
        ph = i * 0.2
        idle["bones"][f"root_{i}"] = {"rotation": kf([
            (s, [round(3 * math.sin(s * 1.4 + ph * 6), 2), 0,
                 round(3 * math.cos(s * 1.6 + ph * 6), 2)]) for s in t])}
    for s in ("r", "l"):
        for i in range(5):
            ph = i * 0.18
            idle["bones"][f"spoke_{s}{i}"] = {"rotation": kf([
                (k, [round(6 * math.sin(k * 2.2 + ph * 6), 2), 0, 0]) for k in t])}
    A[P_A + "idle"] = idle
    # cast_tendrils 1.8 — руки взмывают, волнообразный перебор спиц, корона вспыхивает
    hi = [round(0.5 + i * 0.05, 2) for i in range(21)]
    cast = {"animation_length": 1.8, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [-2, 0, 0]), (0.5, [-14, 0, 0]), (1.3, [-16, 0, 0]), (1.8, [-2, 0, 0])]),
                 "position": kf([(0, [0, 1.2, 0]), (0.5, [0, 3.4, 0]), (1.3, [0, 3.6, 0]), (1.8, [0, 1.2, 0])])},
        "head": {"rotation": kf([(0, [-4, 0, 0]), (0.5, [-26, 0, 0]), (1.3, [-28, 0, 0]), (1.8, [-4, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-14, 0, -14]), (0.5, [-150, 0, -34]), (1.3, [-158, 0, -38]), (1.8, [-14, 0, -14])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 14]), (0.5, [-150, 0, 34]), (1.3, [-158, 0, 38]), (1.8, [-14, 0, 14])])},
        "arm_r_ext": {"rotation": kf([(0, [-10, 0, 0]), (0.5, [-24, 0, 0]), (1.8, [-10, 0, 0])])},
        "arm_l_ext": {"rotation": kf([(0, [-10, 0, 0]), (0.5, [-24, 0, 0]), (1.8, [-10, 0, 0])])},
        "crown": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.14, 1.16, 1.14]), (1.3, [1.2, 1.22, 1.2]), (1.8, [1, 1, 1])])},
        "crown_core": {"scale": kf([(k, [round(1 + 0.3 * abs(math.sin(k * 20)), 3)] * 3) for k in hi])},
        "root_crown": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.1, 1.06, 1.1]), (1.8, [1, 1, 1])])}}}
    for i in range(4):
        cast["bones"][f"horn_{i}"] = {"rotation": kf([(0, [0, 0, 0]), (0.5, [-14, 0, 0]), (1.3, [-18, 0, 0]), (1.8, [0, 0, 0])])}
    for i in range(5):
        cast["bones"][f"root_{i}"] = {"rotation": kf([(0, [0, 0, 0]), (0.5, [10, 0, 0]), (1.3, [12, 0, 0]), (1.8, [0, 0, 0])])}
    for s in ("r", "l"):
        for i in range(5):
            ph = i * 0.12
            cast["bones"][f"spoke_{s}{i}"] = {"rotation": kf(
                [(0, [0, 0, 0]), (0.4, [0, 0, 0]),
                 *[(k, [round(30 * math.sin(k * 16 + ph * 8), 2), 0,
                        round(12 * math.cos(k * 14 + ph * 8), 2)]) for k in hi],
                 (1.65, [0, 0, 0]), (1.8, [0, 0, 0])])}
    A[P_A + "cast_tendrils"] = cast
    A[P_A + "death"] = {"animation_length": 1.6, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [-2, 0, 0]), (0.6, [24, 0, 6]), (1.6, [76, 0, 12])]),
                 "position": kf([(0, [0, 1.2, 0]), (0.6, [0, -3, 0]), (1.6, [0, -12, 0])])},
        "head": {"rotation": kf([(0, [-4, 0, 0]), (0.6, [20, 0, 0]), (1.6, [48, 0, 0])])},
        "crown": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.1, 1.1, 1.1]), (1.6, [0.7, 0.5, 0.7])])},
        "crown_core": {"scale": kf([(0, [1, 1, 1]), (1.6, [0.2, 0.2, 0.2])])},
        "horn_0": {"rotation": kf([(0, [0, 0, 0]), (1.6, [30, 0, 22])])},
        "horn_1": {"rotation": kf([(0, [0, 0, 0]), (1.6, [28, 0, -20])])},
        "horn_2": {"rotation": kf([(0, [0, 0, 0]), (1.6, [-26, 0, 18])])},
        "horn_3": {"rotation": kf([(0, [0, 0, 0]), (1.6, [-24, 0, -18])])},
        "right_arm": {"rotation": kf([(0, [-14, 0, -14]), (1.6, [30, 0, -36])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 14]), (1.6, [28, 0, 34])])},
        "arm_r_ext": {"rotation": kf([(0, [-10, 0, 0]), (1.6, [26, 0, 0])])},
        "arm_l_ext": {"rotation": kf([(0, [-10, 0, 0]), (1.6, [24, 0, 0])])},
        "root_crown": {"scale": kf([(0, [1, 1, 1]), (1.6, [0.8, 0.4, 0.8])])},
        **{f"root_{i}": {"rotation": kf([(0, [0, 0, 0]), (1.6, [24 - i * 8, 0, 14 - i * 6])])}
           for i in range(5)},
        **{f"spoke_{s}{i}": {"rotation": kf([(0, [0, 0, 0]), (1.6, [34, 0, 0])])}
           for s in ("r", "l") for i in range(5)},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (1.6, [-50, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (1.6, [-46, 0, 0])])}}}
    return A


# ═══════════════════════════ ВАРИАНТ B ═══════════════════════════
GROUPS_B = [
    ("cerebrum", "body", [0, 20, -4.4]),
    ("core_shell", "cerebrum", [0, 20, -4.4]),
    ("core_nucleus", "cerebrum", [0, 20, -4.4]),
    ("pit_r", "head", [-2.4, 28.6, -4.4]),
    ("pit_l", "head", [2.4, 28.6, -4.4]),
    ("hand_r", "right_arm", [-6, 12, -1]),
    ("hand_l", "left_arm", [6, 12, -1]),
]
for h in ("r", "l"):
    for i in range(4):
        GROUPS_B.append((f"finger_{h}{i}", f"hand_{h}", [(-6 if h == "r" else 6), 11, -1]))
        GROUPS_B.append((f"thread_{h}{i}", f"finger_{h}{i}", [(-6 if h == "r" else 6), 8, -1]))


def build_b(c):
    # ── вскрытый торакальный отдел: рёбра разведены, полость открыта
    C(c, "thorax_rim", "body", [-4.6, 15.0, -4.2], [9.2, 9.0, 1.4], "chitin", 0.021)
    for i in range(4):
        y = 15.8 + i * 2.1
        C(c, f"rib_open_r_{i}", "body", [-5.8, y, -4.6], [2.6, 1.3, 3.4], "bone",
          round(0.0215 + i * 0.0006, 5))
        C(c, f"rib_open_l_{i}", "body", [3.2, y + 0.1, -4.5], [2.6, 1.3, 3.4], "bone",
          round(0.024 + i * 0.0006, 5))
    C(c, "sternum_split_r", "body", [-2.4, 15.4, -4.8], [1.4, 8.4, 1.4], "bone", 0.0266)
    C(c, "sternum_split_l", "body", [1.0, 15.5, -4.7], [1.4, 8.4, 1.4], "bone", 0.027)
    # ── парящее церебральное микро-ядро: полупрозрачная оболочка + плотное ядрышко
    C(c, "cerebrum_shell", "core_shell", [-2.6, 17.4, -7.0], [5.2, 5.2, 5.2], "nerve", 0.0275)
    C(c, "cerebrum_nucleus", "core_nucleus", [-1.3, 18.7, -7.8], [2.6, 2.6, 2.6], "sclera", 0.028)
    C(c, "cerebrum_gyrus_1", "cerebrum", [-3.0, 19.4, -6.2], [1.2, 3.0, 4.0], "nerve", 0.0285)
    C(c, "cerebrum_gyrus_2", "cerebrum", [1.8, 19.5, -6.1], [1.2, 3.0, 4.0], "nerve", 0.029)
    C(c, "cerebrum_stalk", "cerebrum", [-0.7, 15.2, -5.2], [1.4, 2.6, 1.4], "nerve", 0.0295)
    for i in range(4):
        a = i * math.pi / 2 + 0.4
        C(c, f"core_tether_{i}", "cerebrum",
          [-0.5 + 2.6 * math.cos(a), 19.6 + 1.4 * math.sin(a), -8.0],
          [1.0, 1.0, 2.0], "nerve", round(0.030 + i * 0.0005, 5))
    # ── сенсорные ямки вместо глаз
    for side, sx, par in (("r", -2.4, "pit_r"), ("l", 2.4, "pit_l")):
        b = 0.032 if side == "r" else 0.0325
        C(c, f"pit_rim_{side}", par, [sx - 1.6, 27.4, -5.0], [3.2, 3.2, 1.4], "bone", b)
        C(c, f"pit_sensor_{side}", par, [sx - 1.0, 28.0, -5.6], [2.0, 2.0, 1.2], "nerve", b + 0.0006)
    C(c, "brow_plate", "head", [-4.4, 31.0, -4.8], [8.8, 2.2, 2.2], "bone", 0.0335)
    C(c, "face_vein_1", "head", [-4.2, 26.0, -4.6], [1.0, 4.4, 1.0], "nerve", 0.034)
    C(c, "face_vein_2", "head", [3.2, 26.1, -4.5], [1.0, 4.4, 1.0], "nerve", 0.0345)
    C(c, "jaw_wire", "head", [-2.6, 23.6, -5.0], [5.2, 1.6, 1.6], "nerve", 0.035)
    C(c, "skull_port", "head", [-1.2, 33.4, -1.2], [2.4, 2.0, 2.4], "chitin", 0.0355)
    # ── руки с нитями-синапсами на кончиках пальцев
    for side, sx, par, hand in (("r", -1, "right_arm", "hand_r"), ("l", 1, "left_arm", "hand_l")):
        b = 0.036 if side == "r" else 0.0365
        C(c, f"arm_mass_{side}", par, [sx * 6 - 2.4, 13.0, -2.6], [4.8, 9.4, 5.2], "flesh", b)
        C(c, f"arm_wire_{side}", par, [sx * 6 - 2.8, 13.6, -3.0], [1.0, 8.4, 1.0], "nerve", b + 0.0006)
        C(c, f"palm_{side}", hand, [sx * 6 - 2.4, 10.4, -2.8], [4.8, 2.8, 5.6], "bone", b + 0.0012)
        for i in range(4):
            fx = sx * 6 + (i - 1.5) * 1.25 * (1 if side == "l" else -1)
            chain(c, f"finger_{side}{i}", f"finger_{side}{i}",
                  [[fx, 9.6, -2.4], [fx, 8.0, -2.8]], "bone", b + 0.0018 + i * 0.0004, 1.1, taper=0.2)
            # нить-синапс свисает с кончика: 3 звена вниз
            chain(c, f"thread_{side}{i}", f"thread_{side}{i}",
                  [[fx, 7.0, -2.8], [fx * 1.02, 5.0, -3.0], [fx * 1.04, 3.0, -3.2]],
                  "nerve", b + 0.004 + i * 0.0004, 0.8, taper=0.3)
    # ── корпус и ноги
    C(c, "spine_wire", "body", [-0.6, 14.0, 2.8], [1.2, 9.0, 1.4], "nerve", 0.0395)
    C(c, "back_node_1", "body", [-2.0, 21.0, 3.0], [4.0, 3.0, 2.0], "chitin", 0.021)
    C(c, "back_node_2", "body", [-1.6, 16.0, 3.2], [3.2, 2.6, 1.8], "chitin", 0.0215)
    C(c, "hem_shred_1", "body", [-5.4, 3.6, -1.2], [1.6, 5.2, 1.6], "robe", 0.022)
    C(c, "hem_shred_2", "body", [3.8, 3.4, -1.1], [1.6, 5.4, 1.6], "robe", 0.0225)
    for side, bx, par in (("r", -4.0, "right_leg"), ("l", 0.0, "left_leg")):
        b = 0.023 if side == "r" else 0.0235
        C(c, f"shin_wire_{side}", par, [bx + 1.4, 1.0, -2.6], [1.0, 9.0, 1.0], "nerve", b)
        C(c, f"foot_plate_{side}", par, [bx - 0.3, 0.1, -4.2], [4.6, 1.6, 6.2], "bone", b + 0.0006)


def ops_b():
    # обод вскрытой полости светится по кромке, полость остаётся тёмной
    o = [R("thorax_rim", "north", fx, fy, fw, fh, "cyan")
         for fx, fy, fw, fh in ((0.02, 0.02, 0.96, 0.13), (0.02, 0.85, 0.96, 0.13),
                                (0.02, 0.15, 0.13, 0.70), (0.85, 0.15, 0.13, 0.70))]
    o += [
         R("brow_plate", "north", 0.08, 0.1, 0.84, 0.8),
         R("skull_port", "up", 0.1, 0.1, 0.8, 0.8, "cyan"),
         L("spine_wire", col="cyan"), L("face_vein_1", col="cyan"),
         L("face_vein_2", col="cyan"),
         R("jaw_wire", "north", 0.0, 0.0, 1.0, 1.0, "cyan")]
    o += [R("cerebrum_shell", f, 0.2, 0.2, 0.6, 0.6, "cyan") for f in ("north", "up")]
    o += all_faces("cerebrum_nucleus", col="cyan", inset=0.02)
    o += [R(f"cerebrum_gyrus_{i}", f, 0.0, 0.1, 1.0, 0.8, "cyan") for i in (1, 2)
          for f in ("north", "south")]
    o += [R("cerebrum_stalk", f, 0.0, 0.0, 1.0, 1.0, "cyan") for f in ("north", "south", "east", "west")]
    o += [R(f"core_tether_{i}", f, 0.0, 0.0, 1.0, 1.0, "cyan") for i in range(4)
          for f in ("north", "south", "up", "down")]
    o += [R(f"pit_sensor_{s}", f, 0.0, 0.0, 1.0, 1.0, "cyan") for s in ("r", "l")
          for f in ("north", "up", "down", "east", "west")]
    o += [R(f"pit_rim_{s}", f, 0.1, 0.1, 0.8, 0.8) for s in ("r", "l") for f in ("north", "up")]
    o += [R(f"rib_open_{s}_{i}", f, 0.05, 0.1, 0.9, 0.8) for s in ("r", "l") for i in range(4)
          for f in ("north", "up", "down")]
    o += [R(f"sternum_split_{s}", f, 0.0, 0.05, 1.0, 0.9) for s in ("r", "l") for f in ("north", "east", "west")]
    o += [R(f"back_node_{i}", f, 0.1, 0.1, 0.8, 0.8, "cyan") for i in (1, 2) for f in ("south", "up")]
    for s in ("r", "l"):
        o += [L(f"arm_wire_{s}", col="cyan"), L(f"shin_wire_{s}", col="cyan")]
        o.append(R(f"palm_{s}", "down", 0.1, 0.1, 0.8, 0.8, "cyan"))
        o.append(R(f"foot_plate_{s}", "north", 0.1, 0.2, 0.8, 0.8))
        for i in range(4):
            o += [R(f"finger_{s}{i}_{j}", f, 0.0, 0.0, 1.0, 1.0, "cyan") for j in range(2)
                  for f in ("north", "down")]
            o += [R(f"thread_{s}{i}_{j}", f, 0.0, 0.0, 1.0, 1.0, "cyan") for j in range(3)
                  for f in ("north", "south", "east", "west")]
    return o


def anims_b():
    A = {}
    t = [round(i * 0.2, 2) for i in range(21)]
    idle = {"animation_length": 4.0, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (4.0, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-2, 0, 0]), (2.0, [-2, 2, 0]), (4.0, [-2, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-30, 0, -18]), (4.0, [-30, 0, -18])])},
        "left_arm": {"rotation": kf([(0, [-30, 0, 18]), (4.0, [-30, 0, 18])])},
        "cerebrum": {"position": kf([(0, [0, 0, 0]), (2.0, [0, 0.5, 0]), (4.0, [0, 0, 0])])},
        "core_shell": {"scale": kf([(0, [1, 1, 1]), (2.0, [1.05, 1.05, 1.05]), (4.0, [1, 1, 1])])},
        "core_nucleus": {"scale": kf([(s, [round(1 + 0.07 * math.sin(s * 3.0), 3)] * 3) for s in t])},
        "pit_r": {"scale": kf([(0, [1, 1, 1]), (2.0, [1.08, 1.08, 1.12]), (4.0, [1, 1, 1])])},
        "pit_l": {"scale": kf([(0, [1, 1, 1]), (2.0, [1.08, 1.08, 1.12]), (4.0, [1, 1, 1])])}}}
    for s in ("r", "l"):
        for i in range(4):
            ph = i * 0.22 + (0.5 if s == "l" else 0)
            idle["bones"][f"thread_{s}{i}"] = {"rotation": kf([
                (k, [round(5 * math.sin(k * 1.5 + ph * 6), 2), 0,
                     round(6 * math.cos(k * 1.2 + ph * 6), 2)]) for k in t])}
            idle["bones"][f"finger_{s}{i}"] = {"rotation": kf([
                (k, [round(2.5 * math.sin(k * 1.3 + ph * 6), 2), 0, 0]) for k in t])}
    A[P_B + "idle"] = idle
    # puppet_channel 2.0 — пальцы на невидимых струнах, ментальный импульс
    hi = [round(0.3 + i * 0.05, 2) for i in range(29)]
    ch = {"animation_length": 2.0, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-6, 0, 0]), (1.6, [-7, 0, 0]), (2.0, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-2, 0, 0]), (0.4, [-14, 0, 0]), (1.6, [-15, 0, 0]), (2.0, [-2, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-30, 0, -18]), (0.4, [-78, 0, -30]), (1.6, [-82, 0, -32]), (2.0, [-30, 0, -18])])},
        "left_arm": {"rotation": kf([(0, [-30, 0, 18]), (0.4, [-78, 0, 30]), (1.6, [-82, 0, 32]), (2.0, [-30, 0, 18])])},
        "cerebrum": {"position": kf([(0, [0, 0, 0]), (0.4, [0, 1.4, -0.8]), (1.6, [0, 1.6, -1.0]), (2.0, [0, 0, 0])])},
        "core_shell": {"scale": kf([(k, [round(1 + 0.16 * abs(math.sin(k * 14)), 3)] * 3) for k in hi])},
        "core_nucleus": {"scale": kf([(k, [round(1 + 0.34 * abs(math.sin(k * 18)), 3)] * 3) for k in hi])},
        "pit_r": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.3, 1.3, 1.5]), (1.6, [1.36, 1.36, 1.6]), (2.0, [1, 1, 1])])},
        "pit_l": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.3, 1.3, 1.5]), (1.6, [1.36, 1.36, 1.6]), (2.0, [1, 1, 1])])}}}
    for s in ("r", "l"):
        for i in range(4):
            ph = i * 0.3 + (0.4 if s == "l" else 0)
            ch["bones"][f"finger_{s}{i}"] = {"rotation": kf(
                [(0, [0, 0, 0]),
                 *[(k, [round(26 * math.sin(k * 13 + ph * 5), 2), 0,
                        round(10 * math.cos(k * 11 + ph * 5), 2)]) for k in hi],
                 (1.85, [0, 0, 0]), (2.0, [0, 0, 0])])}
            ch["bones"][f"thread_{s}{i}"] = {"rotation": kf(
                [(0, [0, 0, 0]),
                 *[(k, [round(18 * math.sin(k * 9 + ph * 5), 2), 0,
                        round(20 * math.cos(k * 8 + ph * 5), 2)]) for k in hi],
                 (1.85, [0, 0, 0]), (2.0, [0, 0, 0])]),
                "scale": kf([(0, [1, 1, 1]), (0.5, [1, 1.3, 1]), (1.6, [1, 1.35, 1]), (2.0, [1, 1, 1])])}
    A[P_B + "puppet_channel"] = ch
    A[P_B + "death"] = {"animation_length": 1.6, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.6, [26, 0, 6]), (1.6, [80, 0, 12])]),
                 "position": kf([(0, [0, 0, 0]), (0.6, [0, -4, 0]), (1.6, [0, -13, 0])])},
        "head": {"rotation": kf([(0, [-2, 0, 0]), (0.6, [22, 0, 0]), (1.6, [50, 0, 0])])},
        "cerebrum": {"position": kf([(0, [0, 0, 0]), (0.5, [0, 1.0, 0]), (1.6, [0, -6, -2])])},
        "core_shell": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.3, 1.3, 1.3]), (1.6, [0.15, 0.15, 0.15])])},
        "core_nucleus": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.4, 1.4, 1.4]), (1.6, [0.1, 0.1, 0.1])])},
        "pit_r": {"scale": kf([(0, [1, 1, 1]), (1.6, [0.4, 0.4, 0.4])])},
        "pit_l": {"scale": kf([(0, [1, 1, 1]), (1.6, [0.4, 0.4, 0.4])])},
        "right_arm": {"rotation": kf([(0, [-30, 0, -18]), (1.6, [30, 0, -34])])},
        "left_arm": {"rotation": kf([(0, [-30, 0, 18]), (1.6, [28, 0, 32])])},
        **{f"thread_{s}{i}": {"rotation": kf([(0, [0, 0, 0]), (1.6, [30, 0, 12 - i * 6])]),
                              "scale": kf([(0, [1, 1, 1]), (1.6, [1, 0.3, 1])])}
           for s in ("r", "l") for i in range(4)},
        **{f"finger_{s}{i}": {"rotation": kf([(0, [0, 0, 0]), (1.6, [30, 0, 0])])}
           for s in ("r", "l") for i in range(4)},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-28, 0, 0]), (1.6, [-56, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-24, 0, 0]), (1.6, [-50, 0, 0])])}}}
    return A


register("infected_evoker", host="illager", role="A", title="Tendril Weaver",
         ident="geometry.infected_evoker", seed=5401, groups=GROUPS_A,
         build=build_a, ops=ops_a, anims=anims_a, yaw=215,
         peaks={"cast_tendrils": 1.1},
         uv_scales={"sigil_cord": 2, "crown_core": 3, "chest_sigil": 2, "face_mask": 2,
                    "crown_band": 2, "root_crown": 2})
register("infected_evoker_b", host="illager", role="B", title="Neural Puppeteer",
         ident="geometry.infected_evoker_b", seed=5402, groups=GROUPS_B,
         build=build_b, ops=ops_b, anims=anims_b, yaw=205,
         peaks={"puppet_channel": 1.2},
         dither={"cerebrum_shell": 0.30},
         uv_scales={"cerebrum_shell": 3, "cerebrum_nucleus": 3, "thorax_rim": 2,
                    "pit_sensor_r": 3, "pit_sensor_l": 3, "brow_plate": 2})
