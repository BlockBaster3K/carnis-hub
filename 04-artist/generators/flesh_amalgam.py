#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АМАЛЬГАМА ПЛОТИ (flesh_amalgam) — новая модель по лору (запрос Директора).

Лор (patchouli ru_ru «Амальгама плоти» + Java 3.7.2):
  «Титанический симбиот возникает из СЛИЯНИЯ заражённых форм у сердца. Костяные пластины и кислота
   меняются вместе с адаптацией Улья. Ослабленный, он поглощает останки и малые формы; берегитесь
   ударной волны и едкой желчи.» Advancement «Сокрушить ядро» / «Cut the Core».
  Механика: HP 240, босс-бар; SLAM (ударная волна, триггер на 12-м тике = 0.6 с анимации),
   PULL (притяжение щупальцами), BILE (3 плевка кислотой), CHARGE, FEAST (при HP<40% жрёт останки, +25 HP),
   retaliation: acid/thorns/reflection → костяные пластины и шипы лорно оправданы.
  AmalgamationHandler: заражённые (зомби) у PulsingHeart сливаются в амальгаму.

Дизайн: НЕ «голем из плоти», а СПЛАВ НЕСКОЛЬКИХ ПОГЛОЩЁННЫХ ФОРМ:
  - главная голова + 2 полупоглощённые головы (плечо и бок), разномастная плоть (flesh2), швы слияния (blood);
  - асимметрия: левая рука — гигантский кулак-молот с костяными костяшками (SLAM), правая — длинная когтистая;
  - костяные пластины на спине/плече/брови/коленях (адаптация Улья), шипы;
  - открытое ЯДРО в груди (chest_eye, циан) — «Сокрушить ядро»;
  - кислотный мешок за спиной (acid, зелёный) + проток (BILE);
  - длинные многосегментные щупальца (PULL) с циан-кончиками;
  - ВЕСЬ эмиссив ЦИАН #00FFFF (директива cyan_all; заменяет оранжевый jar).

Совместимость (drop-in): IDENT geometry.carnis.flesh_amalgam, все 13 jar-костей сохранены (root, pelvis,
  body, torso, heads, head, chest_eye, left_arm, right_arm, left_leg, right_leg, left_tendril, right_tendril),
  7 ключей анимаций animation.flesh_amalgam.{idle,walk,attack,slam,roar,hurt,death} с jar-длинами
  (slam-импакт ровно 0.6 с). Атлас 256×256 (jar 128²; GeckoLib читает размер из geo — renderer без хардкода).
"""
from __future__ import annotations
import json, sys, math, random
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
import flesh_palette as F
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check, kf

NAME = "flesh_amalgam"; IDENT = "geometry.carnis.flesh_amalgam"; TS = 256
CYAN = (0, 255, 255)

# дополнительные рампы: поглощённая старая плоть (серее/пурпурнее) и кислота (желудочный зелёный)
F.RAMPS["flesh2"] = [(0.00,(14,8,14)),(0.18,(40,18,30)),(0.34,(66,26,44)),(0.50,(96,40,60)),
                     (0.66,(128,62,78)),(0.80,(158,92,100)),(0.92,(188,128,128)),(1.00,(210,164,156))]
F.RAMPS["acid"] = [(0.00,(16,38,10)),(0.28,(36,80,20)),(0.52,(66,132,38)),(0.76,(112,188,66)),(1.00,(164,238,118))]
NAMES = ["flesh", "flesh2", "bone", "blood", "sclera", "acid"]; MAT = {m: i for i, m in enumerate(NAMES)}

# группы: 13 jar-костей (пивоты сохранены) + новые для анимации
GROUPS = [
    ("root", None, [0, 0, 0]), ("pelvis", "root", [0, 14, 0]), ("body", "pelvis", [0, 18, 0]),
    ("torso", "body", [0, 18, 0]), ("heads", "torso", [0, 31, 0]), ("head", "heads", [0, 31, 0]),
    ("jaw", "head", [0, 30.5, -1]), ("head2", "heads", [6.5, 27, -1]), ("head3", "body", [-6, 19, -4]),
    ("chest_eye", "torso", [0, 23, -5]), ("left_arm", "torso", [8, 28, 0]), ("forearm_l", "left_arm", [11, 18, 0]),
    ("right_arm", "torso", [-8, 28, 0]), ("claw_r", "right_arm", [-11, 15, 0]),
    ("left_leg", "pelvis", [4, 13, 0]), ("right_leg", "pelvis", [-4, 13, 0]),
    ("left_tendril", "torso", [4, 25, 4]), ("tend_l2", "left_tendril", [4.5, 20, 5.5]), ("tend_l3", "tend_l2", [5, 15, 6]),
    ("right_tendril", "torso", [-4, 24, 4]), ("tend_r2", "right_tendril", [-4.5, 19, 5.5]), ("tend_r3", "tend_r2", [-4, 14, 6]),
    ("plates", "body", [0, 29, 4]), ("sac", "body", [-7, 23, 4]),
]
# наклоны полупоглощённых голов (bone-level rotation, geo_render уважает)
GROUP_ROT = {"head2": [0, 0, -12], "head3": [0, 18, 8], "plates": [-8, 0, 0]}


def C(cubes, bone, parent, o, s, mat, inf, pivot=None, jitter=0.0):
    rng = random.Random(sum(ord(ch) for ch in bone) * 7 + 13)
    oo = [round(x + (rng.uniform(-jitter, jitter) if jitter else 0), 3) for x in o]
    cubes.append(dict(bone=bone, parent=parent, pivot=pivot or [oo[0] + s[0] / 2, oo[1] + s[1] / 2, oo[2] + s[2] / 2],
                      origin=oo, size=[round(x, 3) for x in s], mat=mat, inf=inf))


def build():
    c = []
    # таз
    C(c, "pelvis_mass", "pelvis", [-7, 10.5, -4.5], [14, 7.5, 9], "flesh", 0.18)
    C(c, "pelvis_plate", "pelvis", [-5, 10, -5.4], [10, 3, 1.6], "bone", 0.12, jitter=0.05)
    # корпус: основная масса + поглощённый бок + горб + шов слияния
    C(c, "body_mass", "body", [-8.5, 16, -5.5], [17, 15, 11], "flesh", 0.25)
    C(c, "belly_absorbed", "body", [-9.6, 17, -4], [4, 8, 8], "flesh2", 0.14)
    C(c, "back_hump", "body", [-6, 26, 3], [12, 7, 5], "flesh", 0.16)
    C(c, "fusion_seam", "body", [-1, 16, -6.4], [2, 14, 1.3], "blood", 0.06)
    # главная голова
    C(c, "skull", "head", [-5, 30, -5.5], [10, 10, 10], "flesh", 0.16)
    C(c, "brow", "head", [-5.5, 36, -6.1], [11, 3, 3], "bone", 0.10, jitter=0.05)
    C(c, "eye_l", "head", [-4, 33.5, -6.2], [2.5, 2, 1], "sclera", 0.04)
    C(c, "eye_r", "head", [1.5, 33.5, -6.2], [2.5, 2, 1], "sclera", 0.04)
    C(c, "head_tendril", "head", [2, 39, -1], [2, 4, 2], "flesh", 0.07, jitter=0.06)
    C(c, "teeth_upper", "head", [-3.5, 30.6, -6.0], [7, 1.2, 0.9], "bone", 0.05)
    C(c, "jaw_mass", "jaw", [-4, 28, -6.6], [8, 3, 8], "flesh", 0.10)
    C(c, "teeth_lower", "jaw", [-3.5, 28.6, -7.0], [7, 1, 0.8], "bone", 0.04)
    # поглощённая голова №2 (плечо)
    C(c, "face2", "head2", [4.5, 25, -7.0], [5, 5, 5], "flesh2", 0.10)
    C(c, "eye2", "head2", [5.6, 27.2, -7.6], [1.8, 1.4, 0.8], "sclera", 0.03)
    C(c, "jaw2", "head2", [5, 24.6, -7.3], [4, 1.6, 4], "flesh2", 0.06)
    # поглощённая голова №3 (бок)
    C(c, "face3", "head3", [-8.5, 17, -6.5], [4.5, 4.5, 3.5], "flesh2", 0.09)
    C(c, "eye3", "head3", [-7.4, 19, -7.1], [1.5, 1.2, 0.7], "sclera", 0.03)
    C(c, "seam3", "head3", [-8.8, 16.4, -5], [5, 1.1, 3], "blood", 0.04)
    # ЯДРО в груди («Сокрушить ядро»)
    C(c, "core", "chest_eye", [-2.2, 21, -6.7], [4.4, 4.4, 1.8], "sclera", 0.05)
    C(c, "core_ring", "chest_eye", [-3, 20.2, -6.3], [6, 6, 1.1], "bone", 0.08)
    C(c, "core_veins", "chest_eye", [-1, 19, -6.5], [2, 2, 0.9], "blood", 0.03)
    # левая рука — кулак-молот (SLAM)
    C(c, "upper_l", "left_arm", [7, 18, -4.5], [8, 12, 9], "flesh", 0.20)
    C(c, "shoulder_plate_l", "left_arm", [6.5, 27, -5], [9, 4, 10], "bone", 0.13, jitter=0.05)
    C(c, "forearm_l_mass", "forearm_l", [7.5, 8.5, -5], [9, 10, 10], "flesh", 0.17)
    C(c, "fist_l", "forearm_l", [7, 3, -5.5], [10, 6, 11], "flesh", 0.15)
    C(c, "knuckles_l", "forearm_l", [7.2, 3.5, -6.3], [9.5, 3, 1.6], "bone", 0.07, jitter=0.05)
    C(c, "spike_l", "forearm_l", [9, 1.2, -2], [2.5, 3, 2.5], "bone", 0.05, jitter=0.06)
    # правая рука — когтистая
    C(c, "upper_r", "right_arm", [-14, 17, -3.5], [7, 13, 7], "flesh", 0.18)
    C(c, "elbow_r", "right_arm", [-14.5, 15, -4], [8, 3, 8], "bone", 0.10)
    C(c, "forearm_r_mass", "claw_r", [-13.5, 8, -3.5], [6, 8, 7], "flesh", 0.14)
    C(c, "palm_r", "claw_r", [-14, 5, -4.5], [7, 4, 9], "flesh", 0.12)
    C(c, "finger_r1", "claw_r", [-14.5, 1.2, -4.5], [2, 4.2, 2], "bone", 0.05, jitter=0.05)
    C(c, "finger_r2", "claw_r", [-11.5, 0.8, -1.5], [2, 4.6, 2], "bone", 0.05, jitter=0.05)
    C(c, "finger_r3", "claw_r", [-14.5, 1.2, 2.5], [2, 4.2, 2], "bone", 0.05, jitter=0.05)
    # левая нога — колонна
    C(c, "thigh_l", "left_leg", [0.5, 6, -4.5], [8, 9, 9], "flesh", 0.15)
    C(c, "shin_l", "left_leg", [1, 0, -4], [7, 7, 8], "flesh", 0.12)
    C(c, "foot_l", "left_leg", [0, 0, -6.5], [9, 3, 11], "flesh", 0.10)
    C(c, "hoof_l", "left_leg", [0.5, 0, -7.1], [8, 1.6, 3], "bone", 0.06)
    # правая нога — пальцеходящая
    C(c, "thigh_r", "right_leg", [-8, 7, -4], [7, 8, 8], "flesh", 0.14)
    C(c, "shin_r", "right_leg", [-7.5, 2, -3.5], [6, 6, 7], "flesh", 0.11)
    C(c, "foot_r", "right_leg", [-8.5, 0, -6], [8, 2.5, 10], "flesh", 0.09)
    C(c, "toe_r1", "right_leg", [-8, 0, -6.9], [2, 1.8, 2.5], "bone", 0.05, jitter=0.05)
    C(c, "toe_r2", "right_leg", [-4.5, 0, -6.9], [2, 1.8, 2.5], "bone", 0.05, jitter=0.05)
    # щупальца (PULL), многосегментные
    C(c, "seg_l1", "left_tendril", [3, 20, 4], [3, 7, 3], "flesh", 0.08)
    C(c, "seg_l2", "tend_l2", [3.5, 15, 4.5], [2.5, 6, 2.5], "flesh", 0.07)
    C(c, "seg_l3", "tend_l3", [4, 11, 5], [2, 5, 2], "flesh", 0.06)
    C(c, "tip_l", "tend_l3", [4.2, 9.4, 5.2], [1.6, 2, 1.6], "sclera", 0.04)
    C(c, "seg_r1", "right_tendril", [-6, 19, 4], [3, 7.5, 3], "flesh", 0.08)
    C(c, "seg_r2", "tend_r2", [-5.8, 14, 4.5], [2.5, 6, 2.5], "flesh", 0.07)
    C(c, "seg_r3", "tend_r3", [-5.5, 10, 5], [2, 5, 2], "flesh", 0.06)
    C(c, "tip_r", "tend_r3", [-5.3, 8.4, 5.2], [1.6, 2, 1.6], "sclera", 0.04)
    # костяные пластины спины (адаптация Улья)
    C(c, "plate1", "plates", [-5, 29, 4.6], [4, 5, 2], "bone", 0.09, jitter=0.06)
    C(c, "plate2", "plates", [-1, 30, 5.1], [4, 6, 2], "bone", 0.09, jitter=0.06)
    C(c, "plate3", "plates", [3, 29, 4.6], [4, 5, 2], "bone", 0.09, jitter=0.06)
    C(c, "plate_small", "plates", [-7.5, 28, 7.6], [3, 3.5, 1.8], "bone", 0.06, jitter=0.06)
    # кислотный мешок (BILE)
    C(c, "sac_mass", "sac", [-9, 20, 3.6], [5, 6, 4], "acid", 0.12)
    C(c, "sac_duct", "sac", [-8, 25, 6.2], [1.5, 4, 1.5], "flesh", 0.05)
    C(c, "sac_vein", "sac", [-9.3, 21, 3.3], [1, 4, 1], "blood", 0.04)
    return c


def paint(lookup, cubes, W, H):
    tone = np.full((H, W), np.nan); rid = np.zeros((H, W), int)
    matby = {c["bone"]: c["mat"] for c in cubes}
    rng = random.Random(2026)
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = matby.get(bn, "flesh"); salt = rng.randint(0, 9999)
        for yy in range(h):
            for xx in range(w):
                px, py = u + xx, v + yy
                if not (0 <= px < W and 0 <= py < H): continue
                vf = yy / max(h - 1, 1)
                sw = F.sinew(px, py, salt); mot = F.fbm(px * 0.3, py * 0.3, salt + 9); vn = F.vein(px, py, salt + 50)
                if mat == "bone":
                    t = 0.34 + 0.5 * (1 - vf) + (F.fbm(px * 0.6, py * 0.6, salt) - 0.5) * 0.22
                    if F.fbm(px * 1.5, py * 1.5, salt + 5) > 0.76: t -= 0.28          # трещины
                    if F.fbm(px * 2.3, py * 2.3, salt + 11) > 0.86: t += 0.18          # сколы-блики
                elif mat == "blood":
                    t = 0.28 + 0.34 * sw + (mot - 0.5) * 0.2
                    if vn > 0.5: t -= 0.22 * vn
                elif mat == "sclera":
                    t = 0.55 + 0.28 * F.fbm(px * 0.4, py * 0.4, salt) + (sw - 0.5) * 0.1
                    if vn > 0.6: t -= 0.12                                            # циан-жилки (эмиссив отдельно)
                elif mat == "acid":
                    t = 0.3 + 0.4 * F.fbm(px * 0.5, py * 0.5, salt) + 0.12 * (1 - vf)
                    bub = F.fbm(px * 1.8, py * 1.8, salt + 3)
                    if bub > 0.78: t += 0.22                                          # пузыри
                    if bub < 0.2: t -= 0.16
                elif mat == "flesh2":
                    t = 0.24 + 0.32 * sw + 0.14 * (1 - vf) + (mot - 0.5) * 0.18
                    if vn > 0.5: t -= 0.24 * vn
                    if F.fbm(px * 1.2, py * 1.2, salt + 7) > 0.72: t -= 0.15          # швы/рубцы поглощения
                else:  # flesh
                    t = 0.28 + 0.34 * sw + 0.16 * (1 - vf) + (mot - 0.5) * 0.16
                    if vn > 0.55: t -= 0.22 * vn
                    if F.fbm(px * 1.6, py * 1.6, salt + 21) > 0.84: t -= 0.14          # поры
                tone[py, px] = max(0, min(1, t)); rid[py, px] = MAT[mat]
    return F.flesh_tex(tone, rid, W, H, names=NAMES)


def ops():
    o = [("rect", "eye_l", "north", 0.0, 0.0, 1.0, 1.0),
         ("rect", "eye_r", "north", 0.0, 0.0, 1.0, 1.0),
         ("rect", "eye2", "north", 0.0, 0.0, 1.0, 1.0),
         ("rect", "eye3", "north", 0.0, 0.0, 1.0, 1.0),
         ("rect", "core", "north", 0.0, 0.0, 1.0, 1.0),
         ("rect", "core", "up", 0.2, 0.2, 0.6, 0.6),
         ("rect", "core", "down", 0.2, 0.2, 0.6, 0.6),
         ("rect", "tip_l", "north", 0.0, 0.0, 1.0, 1.0),
         ("rect", "tip_r", "north", 0.0, 0.0, 1.0, 1.0),
         ("line", "fusion_seam", "north", 0.5, 0.05, 0.95)]
    return o


def anims():
    """7 ключей с jar-длинами. slam-импакт ровно 0.6 с (Java триггерит волну на 12-м тике)."""
    A = {}
    # idle 3.0: дыхание, покачивание голов, щупальца, пульс ядра, мешок
    idle = {"animation_length": 3.0, "loop": True, "bones": {}}
    br = kf([(0, [1, 1, 1]), (1.5, [1.015, 1.03, 1.02]), (3.0, [1, 1, 1])])
    idle["bones"]["body"] = {"scale": br}
    idle["bones"]["head"] = {"rotation": kf([(0, [0, 0, 0]), (1.0, [2, 3, 0]), (2.0, [-1, -2, 1]), (3.0, [0, 0, 0])])}
    idle["bones"]["head2"] = {"rotation": kf([(0, [0, 0, -12]), (1.7, [0, 0, -12]), (1.85, [4, -6, -16]), (2.0, [0, 0, -12]), (3.0, [0, 0, -12])])}
    idle["bones"]["head3"] = {"rotation": kf([(0, [0, 18, 8]), (2.4, [0, 18, 8]), (2.55, [-3, 22, 11]), (2.7, [0, 18, 8]), (3.0, [0, 18, 8])])}
    idle["bones"]["chest_eye"] = {"scale": kf([(0, [1, 1, 1]), (0.75, [1.08, 1.08, 1.12]), (1.5, [1, 1, 1]), (2.25, [1.05, 1.05, 1.08]), (3.0, [1, 1, 1])])}
    idle["bones"]["sac"] = {"scale": kf([(0, [1, 1, 1]), (1.5, [1.04, 1.06, 1.04]), (3.0, [1, 1, 1])])}
    for nm, ph in (("left_tendril", 0.0), ("right_tendril", 0.5)):
        idle["bones"][nm] = {"rotation": kf([(t, [round(6 * math.sin(2 * math.pi * (t / 3 + ph)), 3), 0, round(8 * math.sin(2 * math.pi * (t / 3 + ph) + 1))]) for t in [i * 0.15 for i in range(21)]])}
    for nm, ph in (("tend_l2", 0.15), ("tend_r2", 0.65), ("tend_l3", 0.3), ("tend_r3", 0.8)):
        idle["bones"][nm] = {"rotation": kf([(t, [round(9 * math.sin(2 * math.pi * (t / 3 + ph)), 3), 0, round(7 * math.cos(2 * math.pi * (t / 3 + ph)))]) for t in [i * 0.15 for i in range(21)]])}
    A["animation.flesh_amalgam.idle"] = idle
    # walk 1.0: тяжёлые шаги
    walk = {"animation_length": 1.0, "loop": True, "bones": {}}
    walk["bones"]["pelvis"] = {"position": kf([(0, [0, 0, 0]), (0.25, [0, -0.7, 0]), (0.5, [0, 0, 0]), (0.75, [0, -0.7, 0]), (1.0, [0, 0, 0])]),
                               "rotation": kf([(0, [0, 0, 0]), (0.25, [0, 0, 2]), (0.5, [0, 0, 0]), (0.75, [0, 0, -2]), (1.0, [0, 0, 0])])}
    # ANIM-FIX 4.9.0: полный ванильный размах шага (было ±21° ноги / ±11° руки — семенящий).
    walk["bones"]["left_leg"] = {"rotation": kf([(0, [-38, 0, 0]), (0.5, [40, 0, 0]), (1.0, [-38, 0, 0])])}
    walk["bones"]["right_leg"] = {"rotation": kf([(0, [40, 0, 0]), (0.5, [-38, 0, 0]), (1.0, [40, 0, 0])])}
    walk["bones"]["left_arm"] = {"rotation": kf([(0, [26, 0, 4]), (0.5, [-24, 0, -3]), (1.0, [26, 0, 4])])}
    walk["bones"]["right_arm"] = {"rotation": kf([(0, [-26, 0, -4]), (0.5, [24, 0, 3]), (1.0, [-26, 0, -4])])}
    walk["bones"]["body"] = {"rotation": kf([(0, [3, 0, 0]), (0.5, [3, 0, 0]), (1.0, [3, 0, 0])])}
    walk["bones"]["head"] = {"rotation": kf([(0, [-2, 0, 0]), (0.5, [1, 0, 0]), (1.0, [-2, 0, 0])])}
    A["animation.flesh_amalgam.walk"] = walk
    # attack 0.3: взмах правой когтистой
    A["animation.flesh_amalgam.attack"] = {"animation_length": 0.3, "loop": False, "bones": {
        "right_arm": {"rotation": kf([(0, [0, 0, 0]), (0.1, [-70, 0, -20]), (0.2, [45, 0, 15]), (0.3, [0, 0, 0])])},
        "claw_r": {"rotation": kf([(0, [0, 0, 0]), (0.1, [-25, 0, 0]), (0.2, [20, 0, 0]), (0.3, [0, 0, 0])])},
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.15, [0, -10, 0]), (0.3, [0, 0, 0])])}}}
    # slam 1.0: занос левой руки → ИМПАКТ 0.6 с → восстановление
    A["animation.flesh_amalgam.slam"] = {"animation_length": 1.0, "loop": False, "bones": {
        "left_arm": {"rotation": kf([(0, [0, 0, 0]), (0.35, [-115, 0, 10]), (0.5, [-120, 0, 12]), (0.6, [40, 0, -5]), (0.8, [25, 0, 0]), (1.0, [0, 0, 0])])},
        "forearm_l": {"rotation": kf([(0, [0, 0, 0]), (0.35, [-30, 0, 0]), (0.6, [25, 0, 0]), (1.0, [0, 0, 0])])},
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-12, 0, 0]), (0.6, [22, 0, 0]), (0.85, [10, 0, 0]), (1.0, [0, 0, 0])])},
        "pelvis": {"position": kf([(0, [0, 0, 0]), (0.4, [0, 1.2, 0]), (0.6, [0, -2.2, 0]), (0.85, [0, -1, 0]), (1.0, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-15, 0, 0]), (0.6, [18, 0, 0]), (1.0, [0, 0, 0])])},
        "chest_eye": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.2, 1.2, 1.3]), (0.6, [1.35, 1.35, 1.5]), (1.0, [1, 1, 1])])}}}
    # roar 1.1: запрокидывает головы, раскрывает челюсти, раскидывает руки, ядро вспыхивает
    A["animation.flesh_amalgam.roar"] = {"animation_length": 1.1, "loop": False, "bones": {
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.3, [-28, 0, 0]), (0.8, [-24, 0, 0]), (1.1, [0, 0, 0])])},
        "jaw": {"rotation": kf([(0, [0, 0, 0]), (0.3, [32, 0, 0]), (0.8, [28, 0, 0]), (1.1, [0, 0, 0])])},
        "head2": {"rotation": kf([(0, [0, 0, -12]), (0.35, [-18, 0, -20]), (0.8, [-14, 0, -18]), (1.1, [0, 0, -12])])},
        "head3": {"rotation": kf([(0, [0, 18, 8]), (0.35, [-14, 24, 14]), (1.1, [0, 18, 8])])},
        "left_arm": {"rotation": kf([(0, [0, 0, 0]), (0.3, [-20, 0, 45]), (0.8, [-16, 0, 40]), (1.1, [0, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [0, 0, 0]), (0.3, [-20, 0, -45]), (0.8, [-16, 0, -40]), (1.1, [0, 0, 0])])},
        "body": {"scale": kf([(0, [1, 1, 1]), (0.3, [1.05, 1.07, 1.05]), (0.8, [1.04, 1.06, 1.04]), (1.1, [1, 1, 1])])},
        "chest_eye": {"scale": kf([(0, [1, 1, 1]), (0.3, [1.4, 1.4, 1.6]), (0.8, [1.3, 1.3, 1.5]), (1.1, [1, 1, 1])])}}}
    # hurt 0.35: вздрагивает
    A["animation.flesh_amalgam.hurt"] = {"animation_length": 0.35, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.1, [9, 0, 4]), (0.35, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.1, [12, -6, 0]), (0.35, [0, 0, 0])])},
        "left_arm": {"rotation": kf([(0, [0, 0, 0]), (0.1, [15, 0, 10]), (0.35, [0, 0, 0])])},
        "right_arm": {"rotation": kf([(0, [0, 0, 0]), (0.1, [15, 0, -10]), (0.35, [0, 0, 0])])}}}
    # death 1.0: оседает, падает вперёд, ядро гаснет
    A["animation.flesh_amalgam.death"] = {"animation_length": 1.0, "loop": False, "bones": {
        "pelvis": {"position": kf([(0, [0, 0, 0]), (0.5, [0, -5, 0]), (1.0, [0, -8, 0])])},
        "body": {"rotation": kf([(0, [0, 0, 0]), (0.5, [35, 0, 6]), (1.0, [62, 0, 10])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.5, [20, 0, 0]), (1.0, [45, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-25, 0, 0]), (1.0, [-50, 0, 0])])},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-20, 0, 0]), (1.0, [-45, 0, 0])])},
        "left_arm": {"rotation": kf([(0, [0, 0, 0]), (1.0, [30, 0, 20])])},
        "right_arm": {"rotation": kf([(0, [0, 0, 0]), (1.0, [30, 0, -20])])},
        "left_tendril": {"rotation": kf([(0, [0, 0, 0]), (1.0, [40, 0, 15])])},
        "right_tendril": {"rotation": kf([(0, [0, 0, 0]), (1.0, [40, 0, -15])])},
        "chest_eye": {"scale": kf([(0, [1, 1, 1]), (0.4, [1.25, 1.25, 1.4]), (1.0, [0.2, 0.2, 0.2])])}}}
    return {"format_version": "1.8.0", "animations": A}


def zfight_check(doc):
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
                        if abs(p1 - p2) < 0.02: hits.append((n1, n2, ax))
    return hits


def repair_zfight(doc, max_iter=500):
    byname = {}
    for b in doc["minecraft:geometry"][0]["bones"]:
        for cc in b.get("cubes", []): byname[b["name"]] = cc
    for _ in range(max_iter):
        hits = zfight_check(doc)
        if not hits: break
        improved = False
        seen = set()
        for n1, n2, ax in hits:
            if (n1, n2, ax) in seen: continue
            seen.add((n1, n2, ax))
            for pick in (n1, n2):
                cc = byname[pick]
                for field, deltas in (("inflate", (0.02, -0.02, 0.04, -0.04)),):
                    for d in deltas:
                        nv = round(cc[field] + d, 5)
                        if not (0.02 <= nv <= 0.32): continue
                        old = cc[field]; cc[field] = nv
                        if len(zfight_check(doc)) < len(hits): improved = True; break
                        cc[field] = old
                    if improved: break
                if not improved:
                    for k in range(3):
                        for d in (0.05, -0.05, 0.1, -0.1):
                            old = cc["origin"][k]; cc["origin"][k] = round(old + d, 3)
                            if len(zfight_check(doc)) < len(hits): improved = True; break
                            cc["origin"][k] = old
                        if improved: break
                if improved: break
            if improved: break
        if not improved: break
    return len(zfight_check(doc))


def main():
    cubes = build()
    gn = {g[0] for g in GROUPS}
    for c in cubes:
        assert c["bone"] != c["parent"] and c["bone"] not in gn, f"конфликт имени {c['bone']}"
    doc = assemble(cubes, GROUPS, TS, IDENT)
    # наклоны поглощённых голов
    for b in doc["minecraft:geometry"][0]["bones"]:
        if b["name"] in GROUP_ROT: b["rotation"] = GROUP_ROT[b["name"]]
    left = repair_zfight(doc)
    # уникальные inflate ПОСЛЕ разведения плоскостей + микро-eps с перепроверкой Z-fight
    allc = [cc for b in doc["minecraft:geometry"][0]["bones"] for cc in b.get("cubes", [])]
    seen = set()
    for cc in allc:
        v0 = cc["inflate"]
        if round(v0, 5) in seen:
            for eps in (0.00005, -0.00005, 0.0001, -0.0001, 0.00015, -0.00015, 0.0002, -0.0002):
                nv = round(v0 + eps, 5)
                if not (0.02 <= nv <= 0.32) or round(nv, 5) in seen: continue
                cc["inflate"] = nv
                if not zfight_check(doc): break
                cc["inflate"] = v0
        seen.add(round(cc["inflate"], 5))
    left = len(zfight_check(doc))
    byn = {b["name"]: b["cubes"][0] for b in doc["minecraft:geometry"][0]["bones"] if b.get("cubes")}
    for c in cubes:
        c["origin"] = list(byn[c["bone"]]["origin"]); c["size"] = list(byn[c["bone"]]["size"])
    lookup, overflow = allocate_uv(doc)
    tex = paint(lookup, cubes, TS, TS); e = emissive(lookup, ops(), TS, TS)
    (ART / f"models/{NAME}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{NAME}.png"); e.save(ART / f"textures/{NAME}_e.png"); e.save(ART / f"textures/{NAME}_glowmask.png")
    (ART / f"animations/{NAME}.animation.json").write_text(json.dumps(anims(), ensure_ascii=False, indent=2))
    # гейты
    geo = doc["minecraft:geometry"][0]; parent = {b["name"]: b.get("parent") for b in geo["bones"]}
    infs = [cc["inflate"] for b in geo["bones"] for cc in b.get("cubes", [])]
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    fl = floating_check(cubes)
    anim = anims(); allbones = {b["name"] for b in geo["bones"]}
    unknown = [bn for a in anim["animations"].values() for bn in a["bones"] if bn not in allbones]
    glowpx = sum(1 for p in e.get_flattened_data() if p[3] > 0)
    glowcols = {p[:3] for p in e.get_flattened_data() if p[3] > 0}
    print(f"{NAME}: cubes={len(cubes)} bones={len(geo['bones'])} overflow={overflow}")
    print(f"  colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%} inflate {min(infs):.4f}..{max(infs):.4f} unique={len(set(infs))}/{len(infs)}")
    print(f"  Z-fight left={left} floating={fl} unknown_anim_bones={unknown}")
    print(f"  glow {glowpx}px colors={glowcols}")
    print(f"  anims={list(anim['animations'].keys())}")


if __name__ == "__main__":
    main()
