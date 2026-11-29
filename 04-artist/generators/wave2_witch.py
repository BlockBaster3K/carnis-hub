#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""3. infected_witch — A «Miasma Incubator» / B «Caustic Spitter».

A: генератор завесы био-опасности, зональный дебаффер. Спинной отдел → горб-тигель
   с вертикальными соплами-дымоходами; правая рука срослась с изогнутым костяным
   каталитическим посохом; лицо скрыто ороговевшим капюшоном; из-под подола
   выходят вспомогательные опорные щупальца.
B: артиллерийский метатель кислоты. Шейный отдел и челюсть → огромный эластичный
   зоб-резервуар с коралловым свечением; голова откинута на мышечных тяжах;
   конечности → серповидные ходули-опоры для компенсации отдачи.

Хост — WitchModel (extends VillagerModel): 4 яруса шляпы сохранены 1:1.
ГОЛОВА B: «откинута назад» реализована АНИМАЦИЕЙ (idle/acid_lob), а не статическим
rotation кисти — гейт Д5 строит AABB без учёта rotation, статический наклон дал бы
расхождение между проверенной и видимой позой. Зоб вынесен вперёд-вверх под челюсть.
"""
from __future__ import annotations
import math
from wave2_lib import C, chain, register, kf, R, L, all_faces

P_A = "animation.infected_witch."
P_B = "animation.infected_witch_b."

GROUPS_A = [
    ("crucible", "body", [0, 26, 6]),
    ("stack_0", "crucible", [-3.4, 31, 6]),
    ("stack_1", "crucible", [0, 33, 7.5]),
    ("stack_2", "crucible", [3.4, 31, 6]),
    ("staff_arm", "right_arm", [-6, 16, -2]),
    ("staff_grip", "staff_arm", [-7, 12, -4]),
    ("staff_head", "staff_grip", [-7, 26, -6]),
    ("hood", "head", [0, 30, -3]),
    ("tent_0", "body", [-3, 5, -2]),
    ("tent_1", "body", [3, 5, -2]),
    ("tent_2", "body", [-3, 5, 2]),
    ("tent_3", "body", [3, 5, 2]),
]


def build_a(c):
    # ── горб-тигель
    C(c, "crucible_mass", "crucible", [-5.6, 20.4, 2.4], [11.2, 9.0, 8.0], "flesh", 0.021)
    C(c, "crucible_band", "crucible", [-6.0, 24.0, 2.0], [12.0, 2.2, 8.8], "chitin", 0.0215)
    C(c, "crucible_lid", "crucible", [-5.0, 29.0, 2.8], [10.0, 2.0, 7.2], "bone", 0.022)
    C(c, "crucible_gullet", "crucible", [-2.0, 22.0, 9.6], [4.0, 5.0, 1.8], "bile", 0.0225)
    for i in range(3):
        C(c, f"crucible_rib_{i}", "crucible", [-5.8 + i * 4.0, 21.0, 9.8], [1.6, 7.4, 1.6],
          "bone", round(0.023 + i * 0.0006, 5))
    # ── вертикальные сопла-дымоходы
    for i, (sx, sy, sz, par) in enumerate(((-3.4, 30.6, 6.0, "stack_0"),
                                           (0.0, 32.6, 7.5, "stack_1"),
                                           (3.4, 30.7, 6.1, "stack_2"))):
        C(c, f"stack_tube_{i}", par, [sx - 1.5, sy, sz - 1.5], [3.0, 6.4, 3.0], "chitin",
          round(0.025 + i * 0.0007, 5))
        C(c, f"stack_rim_{i}", par, [sx - 2.0, sy + 6.0, sz - 2.0], [4.0, 1.6, 4.0], "bone",
          round(0.0272 + i * 0.0007, 5))
        C(c, f"stack_maw_{i}", par, [sx - 1.1, sy + 7.2, sz - 1.1], [2.2, 1.8, 2.2], "acid",
          round(0.0294 + i * 0.0007, 5))
    # ── ороговевший капюшон, скрывающий лицо
    C(c, "hood_shell", "hood", [-5.0, 26.0, -5.4], [10.0, 9.0, 3.0], "chitin", 0.0315)
    C(c, "hood_brim", "hood", [-5.4, 25.0, -6.0], [10.8, 2.0, 4.0], "chitin", 0.032)
    C(c, "hood_peak", "hood", [-2.6, 34.4, -4.0], [5.2, 3.0, 5.0], "chitin", 0.0325)
    C(c, "hood_slit_r", "hood", [-3.4, 28.6, -6.2], [2.4, 1.4, 1.2], "sclera", 0.033)
    C(c, "hood_slit_l", "hood", [1.0, 28.7, -6.1], [2.4, 1.4, 1.2], "sclera", 0.0335)
    C(c, "hood_keratin_1", "hood", [-5.4, 30.0, -4.6], [1.6, 4.0, 3.0], "bone", 0.034)
    C(c, "hood_keratin_2", "hood", [3.8, 30.1, -4.5], [1.6, 4.0, 3.0], "bone", 0.0345)
    C(c, "hood_nerve", "hood", [-0.8, 26.6, -6.0], [1.6, 2.0, 1.2], "nerve", 0.035)
    # ── правая рука + изогнутый костяный посох
    C(c, "arm_r_mass", "right_arm", [-9.4, 15.0, -3.2], [5.4, 8.0, 6.4], "flesh", 0.0355)
    C(c, "arm_r_fuse", "staff_arm", [-9.8, 12.4, -4.6], [5.8, 4.4, 5.0], "bone", 0.036)
    chain(c, "staff_shaft", "staff_grip",
          [[-7.4, 8.0, -5.0], [-7.6, 14.0, -5.6], [-7.4, 20.0, -6.0], [-7.0, 25.0, -6.2]],
          "bone", 0.0365, 2.2, taper=0.1)
    C(c, "staff_head_cage", "staff_head", [-9.4, 25.4, -8.4], [4.8, 5.0, 4.8], "bone", 0.0395)
    C(c, "staff_core", "staff_head", [-8.4, 26.4, -9.4], [2.8, 3.0, 2.8], "acid", 0.021)
    for i in range(4):
        a = i * math.pi / 2
        C(c, f"staff_prong_{i}", "staff_head",
          [-7.0 + 2.6 * math.cos(a) - 0.6, 29.6, -6.0 + 2.6 * math.sin(a) - 0.6],
          [1.2, 3.4, 1.2], "bone", round(0.0215 + i * 0.0006, 5))
    C(c, "staff_nerve", "staff_head", [-7.6, 24.0, -7.6], [1.2, 2.4, 1.2], "nerve", 0.024)
    # ── левая рука: сухая, с когтями
    C(c, "arm_l_mass", "left_arm", [4.2, 15.2, -2.8], [4.8, 7.6, 5.6], "flesh", 0.0245)
    C(c, "hand_l_bone", "left_arm", [4.4, 12.0, -3.6], [4.4, 3.2, 4.4], "bone", 0.025)
    C(c, "claw_l_1", "left_arm", [4.6, 10.6, -4.4], [1.2, 2.2, 1.4], "bone", 0.0255)
    C(c, "claw_l_2", "left_arm", [6.4, 10.7, -4.3], [1.2, 2.2, 1.4], "bone", 0.026)
    C(c, "claw_l_3", "left_arm", [5.5, 10.5, -2.0], [1.2, 2.4, 1.4], "bone", 0.0265)
    # ── опорные щупальца из-под подола
    for i, (sx, sz, par) in enumerate(((-3.0, -2.0, "tent_0"), (3.0, -2.1, "tent_1"),
                                       (-3.1, 2.0, "tent_2"), (3.1, 2.1, "tent_3"))):
        chain(c, f"tentacle_{i}", par,
              [[sx, 4.4, sz], [sx * 1.5, 2.4, sz * 1.8], [sx * 2.0, 0.7, sz * 2.6]],
              "flesh", 0.027 + i * 0.0004, 2.0, taper=0.4)
        C(c, f"tent_tip_{i}", par, [sx * 2.0 - 1.1, 0.0, sz * 2.6 - 1.1], [2.2, 0.9, 2.2],
          "bone", round(0.029 + i * 0.0005, 5))
    # ── корпус
    C(c, "chest_wrap", "body", [-4.5, 16.0, -4.0], [9.0, 6.0, 1.6], "robe", 0.031)
    C(c, "chest_cord", "body", [-0.8, 15.0, -4.4], [1.6, 7.6, 1.4], "blood", 0.0315)
    C(c, "belt_flask_1", "body", [-5.2, 13.0, -2.0], [1.8, 3.4, 2.4], "bile", 0.032)
    C(c, "belt_flask_2", "body", [3.4, 13.1, -2.1], [1.8, 3.4, 2.4], "spore", 0.0325)
    C(c, "hem_shred_1", "body", [-4.8, 3.6, -3.9], [1.8, 5.0, 1.6], "robe", 0.033)
    C(c, "hem_shred_2", "body", [3.0, 3.4, -3.8], [1.8, 5.2, 1.6], "robe", 0.0335)


def ops_a():
    o = [R("crucible_gullet", "south", 0.05, 0.05, 0.9, 0.9),
         R("chest_cord", "north"),
         *[R(bn, f, 0.0, 0.0, 1.0, 1.0, "cyan") for bn in ("hood_nerve", "staff_nerve")
           for f in ("north", "south", "east", "west", "up", "down")],
         R("hood_slit_r"), R("hood_slit_l"),
         R("belt_flask_1", "west", 0.1, 0.1, 0.8, 0.8),
         R("belt_flask_2", "east", 0.1, 0.1, 0.8, 0.8),
         R("crucible_lid", "up", 0.05, 0.05, 0.9, 0.9)]
    o += all_faces("staff_core", inset=0.02)
    o += [R(f"stack_maw_{i}", f) for i in range(3) for f in ("up", "north", "south", "east", "west")]
    o += [R(f"stack_rim_{i}", f, 0.1, 0.0, 0.8, 1.0) for i in range(3) for f in ("north", "south", "east", "west")]
    o += [R(f"stack_tube_{i}", f, 0.25, 0.05, 0.5, 0.9) for i in range(3) for f in ("north", "south", "east", "west")]
    o += [R(f"crucible_rib_{i}", f) for i in range(3) for f in ("south", "east", "west")]
    o += [R(f"staff_prong_{i}", f, 0.0, 0.0, 1.0, 0.6) for i in range(4) for f in ("up", "north", "south")]
    o += [R(f"tent_tip_{i}", f) for i in range(4) for f in ("down", "north", "south")]
    o += [R(f"tentacle_{i}_{j}", f, 0.2, 0.2, 0.6, 0.6)
          for i in range(4) for j in range(3) for f in ("north", "south")]
    return o


def anims_a():
    A = {}
    t = [round(i * 0.15, 2) for i in range(21)]
    idle = {"animation_length": 3.0, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [6, -3, 0]), (1.5, [7, 3, 0]), (3.0, [6, -3, 0])]),
                 "position": kf([(0, [0, -0.4, 0]), (1.5, [0, 0.2, 0]), (3.0, [0, -0.4, 0])])},
        "head": {"rotation": kf([(0, [4, -8, 0]), (1.5, [5, 8, 0]), (3.0, [4, -8, 0])])},
        "hood": {"rotation": kf([(0, [0, 0, 0]), (1.5, [2, 0, 0]), (3.0, [0, 0, 0])])},
        "crucible": {"scale": kf([(0, [1, 1, 1]), (1.5, [1.03, 1.04, 1.03]), (3.0, [1, 1, 1])])},
        "right_arm": {"rotation": kf([(0, [-18, 0, -8]), (1.5, [-22, 0, -11]), (3.0, [-18, 0, -8])])},
        "staff_arm": {"rotation": kf([(0, [-6, 0, 0]), (1.5, [-9, 0, 0]), (3.0, [-6, 0, 0])])},
        "staff_grip": {"rotation": kf([(0, [4, 0, 2]), (1.5, [6, 0, 4]), (3.0, [4, 0, 2])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 10]), (1.5, [-11, 0, 13]), (3.0, [-14, 0, 10])])},
        "staff_head": {"rotation": kf([(s, [round(2 * math.sin(s * 3.1), 2), 0,
                                            round(2 * math.cos(s * 3.7), 2)]) for s in t])}}}
    for i in range(3):
        ph = i * 0.3
        idle["bones"][f"stack_{i}"] = {"scale": kf([
            (s, [1, round(1 + 0.10 * max(0, math.sin(2 * math.pi * (s / 1.5 + ph))), 3), 1]) for s in t])}
    for i in range(4):
        ph = i * 0.25
        idle["bones"][f"tent_{i}"] = {"rotation": kf([
            (s, [round(4 * math.sin(s * 2.1 + ph * 6), 2), 0,
                 round(4 * math.cos(s * 2.4 + ph * 6), 2)]) for s in t])}
    A[P_A + "idle"] = idle
    # vent_miasma 1.6 — приседание, синхронный выброс токсина из дымоходов
    hi = [round(0.5 + i * 0.05, 2) for i in range(17)]
    vent = {"animation_length": 1.6, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [6, 0, 0]), (0.4, [22, 0, 0]), (1.1, [24, 0, 0]), (1.6, [6, 0, 0])]),
                 "position": kf([(0, [0, -0.4, 0]), (0.4, [0, -3.4, 0]), (1.1, [0, -3.6, 0]), (1.6, [0, -0.4, 0])])},
        "head": {"rotation": kf([(0, [4, 0, 0]), (0.4, [18, 0, 0]), (1.1, [20, 0, 0]), (1.6, [4, 0, 0])])},
        "crucible": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.14, 1.1, 1.14]), (1.1, [1.18, 1.12, 1.18]), (1.6, [1, 1, 1])])},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-24, 0, 0]), (1.1, [-26, 0, 0]), (1.6, [0, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-22, 0, 0]), (1.1, [-24, 0, 0]), (1.6, [0, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-18, 0, -8]), (0.4, [-40, 0, -24]), (1.1, [-44, 0, -26]), (1.6, [-18, 0, -8])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 10]), (0.4, [-36, 0, 24]), (1.1, [-40, 0, 26]), (1.6, [-14, 0, 10])])}}}
    for i in range(3):
        vent["bones"][f"stack_{i}"] = {"scale": kf([
            (0, [1, 1, 1]), (0.4, [1.1, 1.2, 1.1]),
            *[(s, [round(1 + 0.16 * abs(math.sin(s * 26)), 3),
                   round(1 + 0.34 * abs(math.sin(s * 26)), 3),
                   round(1 + 0.16 * abs(math.sin(s * 26)), 3)]) for s in hi],
            (1.4, [1, 1, 1]), (1.6, [1, 1, 1])])}
    for i in range(4):
        vent["bones"][f"tent_{i}"] = {"rotation": kf([(0, [0, 0, 0]), (0.4, [14, 0, 0]), (1.6, [0, 0, 0])])}
    A[P_A + "vent_miasma"] = vent
    # staff_hex 1.1 — посох на цель, вибрация навершия
    hi2 = [round(0.35 + i * 0.05, 2) for i in range(13)]
    A[P_A + "staff_hex"] = {"animation_length": 1.1, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [6, 0, 0]), (0.35, [-6, 0, 0]), (0.85, [-8, 0, 0]), (1.1, [6, 0, 0])])},
        "head": {"rotation": kf([(0, [4, 0, 0]), (0.35, [-10, 0, 0]), (1.1, [4, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [-18, 0, -8]), (0.35, [-96, 6, -4]), (0.85, [-100, 6, -4]), (1.1, [-18, 0, -8])])},
        "staff_arm": {"rotation": kf([(0, [-6, 0, 0]), (0.35, [10, 0, 0]), (1.1, [-6, 0, 0])])},
        "staff_grip": {"rotation": kf([(0, [4, 0, 2]), (0.35, [-14, 0, 0]), (1.1, [4, 0, 2])])},
        "staff_head": {"rotation": kf([(0, [0, 0, 0]), (0.3, [0, 0, 0]),
                                       *[(s, [round(9 * math.sin(s * 95), 2), 0,
                                              round(9 * math.cos(s * 105), 2)]) for s in hi2],
                                       (1.0, [0, 0, 0]), (1.1, [0, 0, 0])]),
                       "scale": kf([(0, [1, 1, 1]), (0.35, [1.2, 1.2, 1.2]), (0.85, [1.26, 1.26, 1.26]), (1.1, [1, 1, 1])])},
        "staff_core": {"scale": kf([(0, [1, 1, 1]), (0.35, [1.4, 1.4, 1.4]), (0.85, [1.5, 1.5, 1.5]), (1.1, [1, 1, 1])])},
        "crucible": {"scale": kf([(0, [1, 1, 1]), (0.35, [1.08, 1.06, 1.08]), (1.1, [1, 1, 1])])}}}
    A[P_A + "death"] = {"animation_length": 1.5, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [6, 0, 0]), (0.6, [32, 0, 8]), (1.5, [86, 0, 14])]),
                 "position": kf([(0, [0, -0.4, 0]), (0.6, [0, -4, 0]), (1.5, [0, -12, 0])])},
        "head": {"rotation": kf([(0, [4, 0, 0]), (0.6, [24, 0, 0]), (1.5, [52, 0, 0])])},
        "hat": {"rotation": kf([(0, [0, 0, 0]), (0.6, [10, 0, 6]), (1.5, [26, 0, 14])])},
        "hat2": {"rotation": kf([(0, [0, 0, 0]), (1.5, [22, 0, 10])])},
        "hat3": {"rotation": kf([(0, [0, 0, 0]), (1.5, [26, 0, 12])])},
        "crucible": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.16, 1.12, 1.16]), (1.5, [0.5, 0.35, 0.5])])},
        "stack_0": {"scale": kf([(0, [1, 1, 1]), (1.5, [0.6, 0.2, 0.6])])},
        "stack_1": {"scale": kf([(0, [1, 1, 1]), (1.5, [0.6, 0.2, 0.6])])},
        "stack_2": {"scale": kf([(0, [1, 1, 1]), (1.5, [0.6, 0.2, 0.6])])},
        "right_arm": {"rotation": kf([(0, [-18, 0, -8]), (1.5, [30, 0, -30])])},
        "staff_grip": {"rotation": kf([(0, [4, 0, 2]), (1.5, [40, 0, 20])])},
        "staff_core": {"scale": kf([(0, [1, 1, 1]), (1.5, [0.2, 0.2, 0.2])])},
        "left_arm": {"rotation": kf([(0, [-14, 0, 10]), (1.5, [30, 0, 28])])},
        "tent_0": {"rotation": kf([(0, [0, 0, 0]), (1.5, [30, 0, 20])])},
        "tent_1": {"rotation": kf([(0, [0, 0, 0]), (1.5, [28, 0, -18])])},
        "tent_2": {"rotation": kf([(0, [0, 0, 0]), (1.5, [-24, 0, 16])])},
        "tent_3": {"rotation": kf([(0, [0, 0, 0]), (1.5, [-22, 0, -16])])},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-28, 0, 0]), (1.5, [-56, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-24, 0, 0]), (1.5, [-50, 0, 0])])}}}
    return A


# ═══════════════════════════ ВАРИАНТ B ═══════════════════════════
GROUPS_B = [
    ("crop", "head", [0, 26, -5]),
    ("crop_lobe_0", "crop", [-2.6, 24, -7]),
    ("crop_lobe_1", "crop", [2.6, 24, -7]),
    ("crop_lobe_2", "crop", [0, 21, -6]),
    ("jaw_b", "head", [0, 24, -10]),
    ("neck_strut", "body", [0, 24, 0]),
    ("stilt_r", "right_leg", [-2, 8, 0]),
    ("stilt_l", "left_leg", [2, 8, 0]),
    ("brace_r", "body", [-4, 14, 3]),
    ("brace_l", "body", [4, 14, 3]),
]


def build_b(c):
    # ── шейный зоб-резервуар: три доли + просвечивающее ядро
    # ЗОБ ПОЛЫЙ: сплошной бокс проглотил бы host_nose и челюсть (мёртвые кубы Д5).
    # Оболочка из 6 стенок, нос/челюсть/ядро лежат в полости — как кокон слизня.
    C(c, "crop_wall_r", "crop", [-5.0, 19.5, -11.0], [1.0, 10.0, 8.5], "flesh", 0.021)
    C(c, "crop_wall_l", "crop", [4.0, 19.6, -11.0], [1.0, 9.9, 8.5], "flesh", 0.0211)
    C(c, "crop_wall_front", "crop", [-5.0, 19.5, -11.0], [10.0, 10.0, 1.0], "flesh", 0.0212)
    C(c, "crop_wall_back", "crop", [-5.0, 19.5, -3.5], [10.0, 10.0, 1.0], "flesh", 0.0213)
    C(c, "crop_wall_top", "crop", [-5.0, 28.5, -11.0], [10.0, 1.0, 8.5], "flesh", 0.0214)
    C(c, "crop_wall_bottom", "crop", [-5.0, 19.5, -11.0], [10.0, 1.0, 8.5], "flesh", 0.0216)
    C(c, "crop_core", "crop", [-4.5, 21.5, -9.5], [9.0, 6.0, 3.0], "acid", 0.0215)
    for i, (sx, sy, sz, par) in enumerate(((-2.6, 23.4, -7.4, "crop_lobe_0"),
                                           (2.6, 23.5, -7.3, "crop_lobe_1"),
                                           (0.0, 20.4, -6.4, "crop_lobe_2"))):
        C(c, f"crop_lobe_mass_{i}", par, [sx - 2.4, sy - 2.0, sz - 2.6], [4.8, 4.4, 4.6], "bile",
          round(0.022 + i * 0.0007, 5))
    C(c, "crop_band_1", "crop", [-5.0, 25.0, -9.0], [10.0, 1.6, 6.4], "chitin", 0.0245)
    C(c, "crop_band_2", "crop", [-5.0, 21.4, -9.2], [10.0, 1.4, 6.6], "chitin", 0.025)
    C(c, "crop_duct", "crop", [-1.2, 27.4, -8.0], [2.4, 3.4, 3.0], "acid", 0.0255)
    # нервные тяжи иннервации зоба — снаружи стенок, циан (§0)
    C(c, "crop_nerve_r", "crop", [-5.9, 20.5, -8.0], [1.0, 8.0, 1.0], "nerve", 0.0256)
    C(c, "crop_nerve_l", "crop", [4.9, 20.6, -7.9], [1.0, 8.0, 1.0], "nerve", 0.0257)
    # ── усиленные мышечные тяжи шеи (голова откинута — анимацией)
    C(c, "neck_mass", "neck_strut", [-3.0, 22.0, -3.6], [6.0, 5.0, 6.0], "flesh", 0.026)
    C(c, "neck_strap_r", "neck_strut", [-3.6, 22.4, 1.6], [1.4, 6.4, 1.6], "blood", 0.0265)
    C(c, "neck_strap_l", "neck_strut", [2.2, 22.5, 1.7], [1.4, 6.2, 1.6], "blood", 0.027)
    C(c, "neck_strap_m", "neck_strut", [-0.7, 23.0, 2.4], [1.4, 6.0, 1.6], "blood", 0.0275)
    C(c, "neck_vertebra_1", "neck_strut", [-1.6, 26.6, 2.4], [3.2, 2.0, 3.0], "bone", 0.028)
    C(c, "neck_vertebra_2", "neck_strut", [-1.4, 28.4, 3.0], [2.8, 1.8, 2.6], "bone", 0.0285)
    # ── расщеплённая челюсть-жерло
    C(c, "jaw_upper", "jaw_b", [-3.4, 25.0, -12.4], [6.8, 2.2, 3.0], "bone", 0.029)
    C(c, "jaw_lower", "jaw_b", [-3.2, 22.4, -12.2], [6.4, 2.4, 3.0], "bone", 0.0295)
    C(c, "jaw_nozzle", "jaw_b", [-1.6, 23.4, -14.0], [3.2, 2.6, 2.4], "acid", 0.030)
    C(c, "jaw_fang_r", "jaw_b", [-3.0, 23.0, -13.4], [1.2, 2.6, 1.4], "bone", 0.0305)
    C(c, "jaw_fang_l", "jaw_b", [1.8, 23.1, -13.3], [1.2, 2.6, 1.4], "bone", 0.031)
    C(c, "eye_r", "head", [-3.4, 29.4, -4.6], [2.4, 1.8, 1.0], "sclera", 0.0315)
    C(c, "eye_l", "head", [1.0, 29.5, -4.5], [2.4, 1.8, 1.0], "sclera", 0.032)
    C(c, "brow_ridge", "head", [-4.4, 31.4, -4.8], [8.8, 2.0, 2.2], "bone", 0.0325)
    # ── ходули-опоры: серповидные, плюс задние распорки против отдачи
    for side, bx, par, st in (("r", -4.0, "right_leg", "stilt_r"), ("l", 0.0, "left_leg", "stilt_l")):
        b = 0.033 if side == "r" else 0.0335
        C(c, f"thigh_mass_{side}", par, [bx - 0.4, 6.6, -2.8], [4.8, 6.0, 5.6], "flesh", b)
        C(c, f"thigh_band_{side}", par, [bx - 0.6, 8.0, -4.2], [5.2, 1.6, 8.4], "chitin", b + 0.0006)
        chain(c, f"stilt_{side}", st,
              [[bx + 2.0, 5.4, -1.0], [bx + 2.0, 3.0, -3.4], [bx + 2.0, 0.8, -5.6]],
              "bone", b + 0.0012, 2.4, taper=0.3)
        C(c, f"stilt_pad_{side}", st, [bx + 0.4, 0.1, -7.4], [3.2, 1.6, 3.4], "bone", b + 0.0036)
        C(c, f"stilt_tendon_{side}", st, [bx + 3.2, 2.0, 1.0], [1.0, 7.0, 1.2], "blood", b + 0.0042)
    for side, sx, par in (("r", -4.0, "brace_r"), ("l", 4.0, "brace_l")):
        b = 0.038 if side == "r" else 0.0385
        chain(c, f"brace_{side}", par,
              [[sx, 12.0, 3.4], [sx * 1.5, 7.0, 5.4], [sx * 1.9, 2.4, 7.0]],
              "bone", b, 2.6, taper=0.25)
        C(c, f"brace_foot_{side}", par, [sx * 1.9 - 1.4, 0.1, 6.0], [2.8, 1.8, 3.4], "bone", b + 0.0024)
    # ── корпус
    C(c, "chest_keel", "body", [-4.4, 15.0, -4.0], [8.8, 6.4, 1.6], "chitin", 0.021)
    C(c, "belly_bulge", "body", [-3.8, 12.4, -4.2], [7.6, 3.2, 1.8], "bile", 0.0215)
    C(c, "hem_shred_1", "body", [-4.8, 3.6, -3.9], [1.8, 5.2, 1.6], "robe", 0.022)
    C(c, "hem_shred_2", "body", [3.0, 3.4, -3.8], [1.8, 5.4, 1.6], "robe", 0.0225)
    C(c, "arm_r_thin", "right_arm", [-8.6, 13.0, -2.4], [4.4, 9.0, 4.8], "flesh", 0.023)
    C(c, "arm_l_thin", "left_arm", [4.2, 13.1, -2.3], [4.4, 8.8, 4.8], "flesh", 0.0235)
    C(c, "hand_r_claw", "right_arm", [-8.4, 11.4, -3.6], [4.0, 2.4, 3.0], "bone", 0.024)
    C(c, "hand_l_claw", "left_arm", [4.4, 11.5, -3.5], [4.0, 2.4, 3.0], "bone", 0.0245)


def ops_b():
    o = [R("crop_duct", "north", 0.0, 0.0, 1.0, 1.0),
         R("jaw_nozzle", "north", 0.0, 0.0, 1.0, 1.0),
         R("belly_bulge", "north", 0.05, 0.1, 0.9, 0.8),
         R("chest_keel", "north", 0.08, 0.1, 0.84, 0.8),
         R("eye_r"), R("eye_l"),
         L("neck_strap_r"), L("neck_strap_l"), L("neck_strap_m"),
         *[R(f"crop_nerve_{s}", f, 0.0, 0.0, 1.0, 1.0, "cyan")
           for s in ("r", "l") for f in ("north", "south", "east", "west")],
         R("crop_band_1", "north", 0.05, 0.0, 0.9, 1.0),
         R("crop_band_2", "north", 0.05, 0.0, 0.9, 1.0)]
    o += all_faces("crop_core", inset=0.03)
    o += all_faces("jaw_nozzle", inset=0.03)
    o += [R(f"crop_lobe_mass_{i}", f, 0.08, 0.08, 0.84, 0.84)
          for i in range(3) for f in ("north", "south", "east", "west", "up", "down")]
    o += [R(f"stilt_tendon_{s}", f) for s in ("r", "l") for f in ("north", "south")]
    o += [R(f"stilt_pad_{s}", f, 0.1, 0.1, 0.8, 0.8) for s in ("r", "l") for f in ("north", "down")]
    o += [R(f"brace_foot_{s}", f, 0.1, 0.1, 0.8, 0.8) for s in ("r", "l") for f in ("south", "down")]
    o += [R(f"stilt_{s}_{j}", f, 0.2, 0.2, 0.6, 0.6) for s in ("r", "l") for j in range(3)
          for f in ("north", "south")]
    return o


def anims_b():
    A = {}
    t = [round(i * 0.1, 2) for i in range(25)]
    idle = {"animation_length": 2.4, "loop": True, "bones": {
        "body": {"rotation": kf([(0, [-4, 0, 0]), (1.2, [-6, 0, 0]), (2.4, [-4, 0, 0])]),
                 "position": kf([(0, [0, 0, 0]), (1.2, [0, -0.4, 0]), (2.4, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-22, 0, 0]), (1.2, [-26, 0, 0]), (2.4, [-22, 0, 0])])},
        "crop": {"scale": kf([(0, [1, 1, 1]), (1.2, [1.05, 1.06, 1.08]), (2.4, [1, 1, 1])])},
        "jaw_b": {"rotation": kf([(0, [6, 0, 0]), (1.2, [10, 0, 0]), (2.4, [6, 0, 0])])},
        "neck_strut": {"rotation": kf([(0, [-6, 0, 0]), (1.2, [-9, 0, 0]), (2.4, [-6, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [10, 0, -12]), (1.2, [12, 0, -15]), (2.4, [10, 0, -12])])},
        "left_arm": {"rotation": kf([(0, [10, 0, 12]), (1.2, [12, 0, 15]), (2.4, [10, 0, 12])])},
        "right_leg": {"rotation": kf([(0, [-8, 0, 0]), (1.2, [-10, 0, 0]), (2.4, [-8, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [8, 0, 0]), (1.2, [10, 0, 0]), (2.4, [8, 0, 0])])}}}
    for i in range(3):
        ph = i * 0.37
        idle["bones"][f"crop_lobe_{i}"] = {"scale": kf([
            (s, [round(1 + 0.13 * math.sin(2 * math.pi * (s / 1.2 + ph)), 3),
                 round(1 + 0.10 * math.sin(2 * math.pi * (s / 1.2 + ph)), 3),
                 round(1 + 0.16 * math.sin(2 * math.pi * (s / 1.2 + ph)), 3)]) for s in t])}
    idle["bones"]["crop_core"] = {"scale": kf([
        (s, [round(1 + 0.09 * math.sin(s * 5.2), 3)] * 3) for s in t])}
    A[P_B + "idle"] = idle
    # acid_lob 1.3 — глубокий вдох, сжатие зоба, баллистический плевок по навесной
    A[P_B + "acid_lob"] = {"animation_length": 1.3, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [-4, 0, 0]), (0.45, [-20, 0, 0]), (0.62, [12, 0, 0]),
                                 (0.85, [-2, 0, 0]), (1.3, [-4, 0, 0])]),
                 "position": kf([(0, [0, 0, 0]), (0.45, [0, 0.8, 0]), (0.62, [0, -1.2, 1.4]), (1.3, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-22, 0, 0]), (0.45, [-52, 0, 0]), (0.62, [16, 0, 0]),
                                 (0.9, [-14, 0, 0]), (1.3, [-22, 0, 0])])},
        "neck_strut": {"rotation": kf([(0, [-6, 0, 0]), (0.45, [-24, 0, 0]), (0.62, [10, 0, 0]), (1.3, [-6, 0, 0])])},
        "crop": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.3, 1.34, 1.36]), (0.62, [0.62, 0.58, 0.66]),
                              (0.9, [1.06, 1.06, 1.08]), (1.3, [1, 1, 1])])},
        "crop_lobe_0": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.36, 1.3, 1.4]), (0.62, [0.5, 0.45, 0.55]), (1.3, [1, 1, 1])])},
        "crop_lobe_1": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.36, 1.3, 1.4]), (0.62, [0.5, 0.45, 0.55]), (1.3, [1, 1, 1])])},
        "crop_lobe_2": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.4, 1.34, 1.44]), (0.62, [0.45, 0.4, 0.5]), (1.3, [1, 1, 1])])},
        "crop_core": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.3, 1.3, 1.3]), (0.62, [0.4, 0.4, 0.4]), (1.3, [1, 1, 1])])},
        "jaw_b": {"rotation": kf([(0, [6, 0, 0]), (0.45, [40, 0, 0]), (0.62, [-14, 0, 0]), (1.3, [6, 0, 0])])},
        "jaw_nozzle": {"scale": kf([(0, [1, 1, 1]), (0.6, [1.5, 1.5, 2.0]), (0.75, [1, 1, 1]), (1.3, [1, 1, 1])])},
        "right_leg": {"rotation": kf([(0, [-8, 0, 0]), (0.45, [-18, 0, 0]), (0.62, [10, 0, 0]), (1.3, [-8, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [8, 0, 0]), (0.45, [18, 0, 0]), (0.62, [-10, 0, 0]), (1.3, [8, 0, 0])])},
        "stilt_r": {"rotation": kf([(0, [0, 0, 0]), (0.45, [12, 0, 0]), (0.62, [-16, 0, 0]), (1.3, [0, 0, 0])])},
        "stilt_l": {"rotation": kf([(0, [0, 0, 0]), (0.45, [12, 0, 0]), (0.62, [-16, 0, 0]), (1.3, [0, 0, 0])])},
        "brace_r": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-14, 0, 0]), (0.62, [12, 0, 0]), (1.3, [0, 0, 0])])},
        "brace_l": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-14, 0, 0]), (0.62, [12, 0, 0]), (1.3, [0, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [10, 0, -12]), (0.62, [-20, 0, -26]), (1.3, [10, 0, -12])])},
        "left_arm": {"rotation": kf([(0, [10, 0, 12]), (0.62, [-20, 0, 26]), (1.3, [10, 0, 12])])}}}
    A[P_B + "death"] = {"animation_length": 1.5, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [-4, 0, 0]), (0.6, [26, 0, 8]), (1.5, [80, 0, 14])]),
                 "position": kf([(0, [0, 0, 0]), (0.6, [0, -4, 0]), (1.5, [0, -12, 0])])},
        "head": {"rotation": kf([(0, [-22, 0, 0]), (0.6, [10, 0, 0]), (1.5, [44, 0, 0])])},
        "hat": {"rotation": kf([(0, [0, 0, 0]), (1.5, [24, 0, 12])])},
        "hat2": {"rotation": kf([(0, [0, 0, 0]), (1.5, [20, 0, 10])])},
        "crop": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.3, 1.34, 1.36]), (1.5, [0.35, 0.25, 0.35])])},
        "crop_lobe_0": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.4, 1.4, 1.4]), (1.5, [0.2, 0.15, 0.2])])},
        "crop_lobe_1": {"scale": kf([(0, [1, 1, 1]), (0.45, [1.4, 1.4, 1.4]), (1.5, [0.2, 0.15, 0.2])])},
        "crop_lobe_2": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.45, 1.45, 1.45]), (1.5, [0.2, 0.15, 0.2])])},
        "crop_core": {"scale": kf([(0, [1, 1, 1]), (1.5, [0.15, 0.15, 0.15])])},
        "jaw_b": {"rotation": kf([(0, [6, 0, 0]), (1.5, [34, 0, 0])])},
        "neck_strut": {"rotation": kf([(0, [-6, 0, 0]), (1.5, [26, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [10, 0, -12]), (1.5, [34, 0, -28])])},
        "left_arm": {"rotation": kf([(0, [10, 0, 12]), (1.5, [32, 0, 28])])},
        "stilt_r": {"rotation": kf([(0, [0, 0, 0]), (1.5, [30, 0, 16])])},
        "stilt_l": {"rotation": kf([(0, [0, 0, 0]), (1.5, [28, 0, -16])])},
        "brace_r": {"rotation": kf([(0, [0, 0, 0]), (1.5, [-26, 0, 14])])},
        "brace_l": {"rotation": kf([(0, [0, 0, 0]), (1.5, [-24, 0, -14])])},
        "right_leg": {"rotation": kf([(0, [-8, 0, 0]), (0.7, [-30, 0, 0]), (1.5, [-58, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [8, 0, 0]), (0.7, [-26, 0, 0]), (1.5, [-52, 0, 0])])}}}
    return A


register("infected_witch", host="witch", role="A", title="Miasma Incubator",
         ident="geometry.infected_witch", seed=5301, groups=GROUPS_A,
         build=build_a, ops=ops_a, anims=anims_a, yaw=225,
         peaks={"vent_miasma": 0.9, "staff_hex": 0.7},
         uv_scales={"hood_nerve": 3, "staff_nerve": 3, "staff_core": 3, "crucible_gullet": 2, "hood_shell": 2,
                    "stack_maw_0": 3, "stack_maw_1": 3, "stack_maw_2": 3})
register("infected_witch_b", host="witch", role="B", title="Caustic Spitter",
         ident="geometry.infected_witch_b", seed=5302, groups=GROUPS_B,
         build=build_b, ops=ops_b, anims=anims_b, yaw=215,
         peaks={"acid_lob": 0.5},
         uv_scales={"crop_nerve_r": 2, "crop_nerve_l": 2, "crop_core": 2, "crop_wall_front": 2, "jaw_nozzle": 3,
                    "crop_lobe_mass_0": 2, "crop_lobe_mass_1": 2, "crop_lobe_mass_2": 2,
                    "belly_bulge": 2})
