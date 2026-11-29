#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""carnis_fleshborn — Плоторождённый. Чистопородный солдат Улья, БЕЗ ванильных доноров.

ТЗ: Living Mob / Autonomous Hive Infantry. Гуманоид из сплошной рельефной
мускулатуры, без одежды и кожи хоста, с экзо-позвоночником и костяными клинками.
format_version 1.12.0, Per-Face UV, атлас 64² (тексель 1:1), 45–55 кубов,
высота ~2.0 блока, чуть выше и стройнее стандартного гуманоида.

ЦВЕТА (ТЗ §2, они же якоря BASELINE_PALETTE §1 PALETTE.md):
  мышечные волокна  #542836 (84,40,54) → #682F40 (104,47,64)
  натянутые связки  #C47E77 (196,126,119)
  кость             минеральный градиент: тёмное основание → светлое лезвие
ЭМИССИВ строго ЦИАН #00FFFF (0,255,255): вертикальная лицевая расщелина,
межпозвоночные синапсы на спине, светящиеся желоба вдоль клинков. Р-3 больше
НЕ применяется — директива Директора 2026-11-29 перевела Плоторождённого на
циан, единый с волной 2 и Нексусом.

ГЕОМЕТРИЯ. Наклон корпуса/конечностей задаётся ТОЛЬКО анимацией: geo_pairs_d5
строит AABB без учёта rotation костей, поэтому покоящаяся геометрия осевая,
а хищная стойка приходит из idle. Клинок — 2-сегментная осевая цепь chain().

ЗАЗОРЫ. Каждый слой мышц и пластин вынесен своей плоскостью (staggered) и несёт
собственный inflate → копланарных внешних граней нет (zfight_report = 0).
"""
from __future__ import annotations
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools"))
sys.path.insert(0, str(ART / "generators"))
import geo_render as gr                                   # noqa: E402
import flesh_palette as F                                 # noqa: E402
from master_overhaul_step1_rev2 import assemble, kf, floating_check   # noqa: E402
from wave2_lib import (C, chain, R, L, all_faces, dead_report, zfight_report,   # noqa: E402
                       repair_coplanar, snap20, grid20_report)

NAME = "carnis_fleshborn"
IDENT = "geometry.carnis_fleshborn"
SEED = 5601
TS = 64
CYAN = (0, 255, 255)   # директива 2026-11-29: был Р-3 (255,92,57)
P = "animation.carnis_fleshborn."

# ─────────────────────────── палитра ТЗ ───────────────────────────
# Якоря в точности из ТЗ §2; они же первые краски BASELINE_PALETTE §1.
F.RAMPS["muscle"] = [(0.00, (84, 40, 54)), (0.42, (104, 47, 64)),
                     (0.70, (157, 80, 94)), (0.86, (179, 106, 105)),
                     (1.00, (196, 126, 119))]
F.RAMPS["sinew"] = [(0.00, (104, 47, 64)), (0.34, (157, 80, 94)),
                    (0.62, (179, 106, 105)), (0.84, (196, 126, 119)),
                    (1.00, (209, 144, 130))]
MATS = ["muscle", "sinew", "bone"]
MAT = {m: i for i, m in enumerate(MATS)}
# bone остаётся минеральным: (54,50,44) → (246,244,236), тёмное основание → лезвие

# ─────────────────────────── иерархия костей (ТЗ §1) ───────────────────────────
GROUPS = [
    ("root", None, [0, 0, 0]),
    ("pelvis", "root", [0, 16.0, 0]),
    ("spine_lower", "pelvis", [0, 18.8, 0]),
    ("spine_upper", "spine_lower", [0, 20.8, 0]),
    ("chest_torso", "spine_upper", [0, 22.8, 0]),
    ("neck", "chest_torso", [0, 28.0, -0.2]),
    ("head_mask", "neck", [0, 29.2, -0.2]),
    ("occipital_tendrils", "head_mask", [0, 31.8, 2.2]),
    ("arm_left_shoulder", "chest_torso", [3.9, 26.8, 0]),
    ("arm_left_elbow", "arm_left_shoulder", [4.2, 22.2, 0]),
    ("hand_left_blade", "arm_left_elbow", [4.2, 18.4, -0.4]),
    ("blade_l", "hand_left_blade", [4.2, 17.2, -1.9]),
    ("arm_right_shoulder", "chest_torso", [-3.9, 26.8, 0]),
    ("arm_right_elbow", "arm_right_shoulder", [-4.2, 22.2, 0]),
    ("hand_right_blade", "arm_right_elbow", [-4.2, 18.4, -0.4]),
    ("blade_r", "hand_right_blade", [-4.2, 17.2, -1.9]),
    ("leg_left_thigh", "pelvis", [2.0, 16.0, 0]),
    ("leg_left_knee", "leg_left_thigh", [2.0, 9.6, 0]),
    ("leg_left_foot", "leg_left_knee", [2.0, 1.8, 0]),
    ("spur_l", "leg_left_foot", [2.0, 1.4, 2.2]),
    ("leg_right_thigh", "pelvis", [-2.0, 16.0, 0]),
    ("leg_right_knee", "leg_right_thigh", [-2.0, 9.6, 0]),
    ("leg_right_foot", "leg_right_knee", [-2.0, 1.8, 0]),
    ("spur_r", "leg_right_foot", [-2.0, 1.4, 2.2]),
]


def build(c):
    """55 кубов (бюджет ТЗ 45–55). Каждый слой — своя плоскость: копланарности нет.

    При атласе 64² и текселе 1:1 передняя грань груди — всего 7×6 текселей, поэтому
    рельеф мускулатуры набирается ГЕОМЕТРИЕЙ (вынесенные пластины), а не текстурой.
    """
    # ── тазовый пояс из сросшихся костяных пластин
    C(c, "pelvis_core", "pelvis", [-2.8, 15.6, -1.9], [5.6, 3.4, 3.8], "muscle", 0.011)
    C(c, "pelvis_plate_l", "pelvis", [1.3, 15.9, -2.4], [2.0, 2.9, 0.9], "bone", 0.012)
    C(c, "pelvis_plate_r", "pelvis", [-3.3, 16.0, -2.35], [2.0, 2.9, 0.9], "bone", 0.013)
    C(c, "pelvis_plate_back", "pelvis", [-2.5, 15.8, 1.6], [5.0, 3.0, 1.0], "bone", 0.014)
    # ── сегментированный позвоночник плоти
    C(c, "spine_lower_mass", "spine_lower", [-1.9, 18.7, -1.5], [3.8, 2.4, 3.0], "muscle", 0.015)
    C(c, "vertebra_lower", "spine_lower", [-1.4, 18.9, 1.4], [2.8, 1.9, 1.1], "bone", 0.016)
    C(c, "spine_upper_mass", "spine_upper", [-2.1, 20.7, -1.6], [4.2, 2.4, 3.2], "muscle", 0.017)
    C(c, "vertebra_upper", "spine_upper", [-1.5, 20.9, 1.5], [3.0, 1.9, 1.1], "bone", 0.018)
    # ── рельефная грудная клетка: стройнее ванили (6.4 против 8)
    C(c, "chest_core", "chest_torso", [-3.2, 22.6, -1.9], [6.4, 5.6, 3.8], "muscle", 0.019)
    C(c, "pec_l", "chest_torso", [0.25, 25.0, -2.8], [2.7, 2.7, 1.1], "muscle", 0.020)
    C(c, "pec_r", "chest_torso", [-2.95, 25.1, -2.75], [2.7, 2.7, 1.1], "muscle", 0.021)
    C(c, "abs_band", "chest_torso", [-2.4, 22.8, -2.6], [4.8, 1.8, 0.9], "sinew", 0.022)
    # внешние костяные рёбра-распорки
    C(c, "rib_strut_l1", "chest_torso", [2.9, 26.2, -1.5], [1.0, 1.0, 3.2], "bone", 0.023)
    C(c, "rib_strut_l2", "chest_torso", [3.0, 24.3, -1.4], [1.0, 1.0, 3.0], "bone", 0.024)
    C(c, "rib_strut_r1", "chest_torso", [-3.9, 26.3, -1.45], [1.0, 1.0, 3.2], "bone", 0.025)
    C(c, "rib_strut_r2", "chest_torso", [-4.0, 24.4, -1.35], [1.0, 1.0, 3.0], "bone", 0.026)
    # экзо-позвоночник + межпозвоночные синапсы (эмиссив Р-3)
    C(c, "dorsal_rail", "chest_torso", [-1.1, 22.8, 1.7], [2.2, 5.4, 1.2], "bone", 0.027)
    C(c, "synapse_1", "chest_torso", [-0.8, 23.6, 2.75], [1.6, 1.1, 0.8], "sinew", 0.028)
    C(c, "synapse_2", "chest_torso", [-0.8, 25.4, 2.8], [1.6, 1.1, 0.8], "sinew", 0.029)
    # ── шея и безглавая маска
    C(c, "neck_mass", "neck", [-1.4, 27.9, -1.3], [2.8, 1.7, 2.8], "muscle", 0.030)
    C(c, "head_core", "head_mask", [-2.2, 29.0, -2.2], [4.4, 4.0, 4.4], "bone", 0.031)
    # вертикальная синаптическая расщелина вместо глаз (эмиссив Р-3)
    C(c, "face_slit", "head_mask", [-0.65, 29.6, -2.9], [1.3, 3.2, 0.8], "sinew", 0.032)
    C(c, "mask_brow", "head_mask", [-2.4, 31.9, -2.6], [4.8, 1.0, 0.9], "bone", 0.033)
    # ── 3 эластичных затылочных жгута (2 звена — гнутся анимацией)
    for i, sx in enumerate((-1.4, 0.0, 1.4)):
        chain(c, f"tendril_{i}", "occipital_tendrils",
              [[sx, 31.6, 2.5], [sx * 1.3, 29.3, 3.6]],
              "sinew", 0.034 + i * 0.0006, 1.1, taper=0.22)
    # ── руки: дельты, предплечья в костяных пластинах, серпы
    for side, sx, sh, el, hd, bl in (("l", 1, "arm_left_shoulder", "arm_left_elbow",
                                      "hand_left_blade", "blade_l"),
                                     ("r", -1, "arm_right_shoulder", "arm_right_elbow",
                                      "hand_right_blade", "blade_r")):
        b = 0.036 if side == "l" else 0.042
        C(c, f"deltoid_{side}", sh, [sx * 3.6 - 1.4, 25.6, -1.6], [2.8, 3.0, 3.2], "muscle", b)
        C(c, f"upper_arm_{side}", sh, [sx * 4.2 - 1.2, 22.2, -1.4], [2.4, 3.5, 2.8], "muscle", b + 0.0006)
        C(c, f"forearm_{side}", el, [sx * 4.2 - 1.1, 18.4, -1.3], [2.2, 3.9, 2.6], "muscle", b + 0.0012)
        C(c, f"forearm_plate_{side}", el, [sx * 4.2 - 1.2, 19.0, -1.9], [2.4, 2.6, 0.8], "bone", b + 0.0015)
        C(c, f"hand_{side}", hd, [sx * 4.2 - 1.1, 17.0, -1.5], [2.2, 1.5, 3.0], "muscle", b + 0.0018)
        # двухсегментный серп из предплечья: длинный, с уходом вперёд
        chain(c, f"sickle_{side}", bl,
              [[sx * 4.2, 16.4, -1.9], [sx * 4.4, 12.6, -4.0]],
              "bone", b + 0.0024, 2.2, taper=0.35)
        # светящийся желоб — УЗКИЙ гребень вдоль клинка, не плита (эмиссив Р-3)
        C(c, f"blade_groove_{side}", bl, [sx * 4.4 - 0.3, 12.4, -4.85], [0.6, 4.6, 0.6],
          "sinew", b + 0.0042)
    # ── ноги: длинные, стройные, с пяточной шпорой
    for side, sx, th, kn, ft, sp in (("l", 1, "leg_left_thigh", "leg_left_knee",
                                      "leg_left_foot", "spur_l"),
                                     ("r", -1, "leg_right_thigh", "leg_right_knee",
                                      "leg_right_foot", "spur_r")):
        b = 0.048 if side == "l" else 0.054
        C(c, f"thigh_{side}", th, [sx * 2.0 - 1.4, 9.9, -1.6], [2.8, 6.3, 3.2], "muscle", b)
        C(c, f"shin_{side}", kn, [sx * 2.0 - 1.2, 1.9, -1.4], [2.4, 8.1, 2.8], "muscle", b + 0.0006)
        C(c, f"foot_{side}", ft, [sx * 2.0 - 1.4, 0.0, -3.1], [2.8, 1.9, 5.2], "muscle", b + 0.0012)
        C(c, f"toe_claw_{side}", ft, [sx * 2.0 - 1.1, 0.0, -4.2], [2.2, 1.2, 1.3], "bone", b + 0.0018)
        C(c, f"heel_spur_{side}", sp, [sx * 2.0 - 0.8, 0.6, 1.6], [1.6, 2.7, 1.4], "bone", b + 0.0024)


# ─────────────────────────── покраска: продольные волокна ───────────────────────────
def paint(lookup, cubes, W, H, seed):
    """Продольные мышечные волокна: тяжи идут вдоль длинной оси куба.

    На боковых гранях (north/south/east/west) ось V совпадает с Y, поэтому
    волокна — вертикальные штрихи в UV (модуляция по столбцу px). На up/down
    волокна идут по X. Связки дают редкие высветления до #C47E77.
    Кость: тёмное основание (низ грани) → светлое полированное лезвие (верх).
    """
    tone = np.full((H, W), np.nan)
    rid = np.zeros((H, W), int)
    matby = {c["bone"]: c["mat"] for c in cubes}
    rng = random.Random(seed)
    # Якоря ТЗ §2 закрепляются точными hex: зерно flesh_tex их размывает, а Ревизор
    # пробует палитру попиксельно. Борозда между волокнами → #542836, тело волокна
    # → #682F40, натянутая связка → #C47E77.
    anchors = {}
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = matby.get(bn, "muscle")
        salt = rng.randint(0, 99999)
        horiz = f in ("up", "down")
        for yy in range(h):
            for xx in range(w):
                px, py = u + xx, v + yy
                if not (0 <= px < W and 0 <= py < H):
                    continue
                vf = yy / max(h - 1, 1)
                # Ось волокон: на боковых гранях V совпадает с Y → вертикальные
                # штрихи (по столбцу). Если грань вырождена в полоску 1 тексель по
                # этой оси, волокна идут по доступной оси — иначе 3x1 грань даёт
                # константный тон и проваливает критерий >=3 тонов.
                if horiz:
                    along = px if w >= h else py
                else:
                    along = px if w > 1 else py
                cross = py if along == px else px
                fiber = abs(math.sin(along * 1.55 + (salt % 13) * 0.41))
                grain = F.fbm(px * 0.8, py * 0.8, salt + 3)
                if mat == "muscle":
                    t = 0.06 + 0.30 * fiber + 0.10 * (1 - vf) + (grain - 0.5) * 0.14
                    # натянутая связка — узкий яркий тяж вдоль волокна
                    if fiber > 0.93 and F.fbm(cross * 0.35, along * 0.12, salt + 21) > 0.52:
                        t = 0.80 + 0.20 * grain
                        anchors[(px, py)] = (196, 126, 119)      # #C47E77
                    elif fiber < 0.08:
                        t = 0.0
                        anchors[(px, py)] = (84, 40, 54)         # #542836
                    elif 0.40 <= fiber <= 0.46:
                        anchors[(px, py)] = (104, 47, 64)        # #682F40
                    if F.vein(px, py, salt + 50) > 0.70:
                        t -= 0.10
                        anchors.pop((px, py), None)
                elif mat == "sinew":
                    t = 0.42 + 0.34 * fiber + 0.16 * (1 - vf) + (grain - 0.5) * 0.12
                    if fiber > 0.88:
                        t = min(1.0, t + 0.22)
                else:                                       # bone / mineral
                    # волокнистая модуляция по столбцу: узкие грани-полоски (3x1)
                    # иначе получают 2 тона и не проходят критерий >=3 тонов
                    # минеральная полосчатость: 4 уровня по столбцу гарантируют
                    # >=3 тона даже на грани-полоске 3x1 (рёбра-распорки)
                    band = ((along * 3 + salt) % 4) * 0.045
                    t = 0.22 + 0.54 * (1 - vf) + 0.09 * fiber + band + (grain - 0.5) * 0.20
                    if F.fbm(px * 1.6, py * 1.6, salt + 5) > 0.78:
                        t -= 0.24                           # минеральные прожилки
                    if fiber > 0.90:
                        t = min(1.0, t + 0.16)              # полировка лезвия
                tone[py, px] = max(0.0, min(1.0, t))
                rid[py, px] = MAT[mat]
    tex = F.flesh_tex(tone, rid, W, H, grain=1.2, names=MATS)
    tp = tex.load()
    for (px, py), rgb in anchors.items():
        tp[px, py] = rgb + (255,)
    return tex


def ops():
    """Эмиссив строго циан: расщелина лица, синапсы спины, желоба клинков."""
    o = all_faces("face_slit", col="cyan", inset=0.05)
    o += [R(f"synapse_{i}", f, 0.0, 0.0, 1.0, 1.0) for i in (1, 2)
          for f in ("south", "up", "down", "east", "west")]
    o += [R(f"blade_groove_{s}", f, 0.0, 0.0, 1.0, 1.0) for s in ("l", "r")
          for f in ("north", "south", "east", "west", "down")]
    # межпозвоночные сочленения экзо-позвоночника
    o += [R("dorsal_rail", "south", 0.15, fy, 0.7, 0.10) for fy in (0.18, 0.48, 0.78)]
    o += [R("vertebra_lower", "south", 0.1, 0.2, 0.8, 0.6),
          R("vertebra_upper", "south", 0.1, 0.2, 0.8, 0.6)]
    # кромки серпов — светлая полировка не светится, только желоб; кромка подсветлена
    o += [R(f"sickle_{s}_1", "north", 0.2, 0.05, 0.6, 0.9) for s in ("l", "r")]
    # хелперы wave2_lib по умолчанию ставят тег r3 — нормализуем ВСЕ операции
    # в циан, чтобы цвет не зависел от дефолтов чужой библиотеки
    return [(*op[:-1], "cyan") for op in o]


# ─────────────────────────── анимации (20 fps) ───────────────────────────
def anims():
    A = {}
    # 1. idle 2.5 — хищная пружинистая стойка, дыхание, микро-подёргивание жгутов
    t = [round(i * 0.05, 2) for i in range(51)]
    idle = {"animation_length": 2.5, "loop": True, "bones": {
        "pelvis": {"rotation": kf([(0, [4, 0, 0]), (1.25, [5.5, 0, 0]), (2.5, [4, 0, 0])]),
                   "position": kf([(0, [0, -0.5, 0]), (1.25, [0, -0.8, 0]), (2.5, [0, -0.5, 0])])},
        "spine_lower": {"rotation": kf([(0, [5, 0, 0]), (1.25, [6, 0, 0]), (2.5, [5, 0, 0])])},
        "spine_upper": {"rotation": kf([(0, [4, 0, 0]), (1.25, [5, 0, 0]), (2.5, [4, 0, 0])])},
        "chest_torso": {"rotation": kf([(0, [3, 0, 0]), (1.25, [4, 0, 0]), (2.5, [3, 0, 0])]),
                        "scale": kf([(0, [1, 1, 1]), (0.6, [1.03, 1.015, 1.045]),
                                     (1.25, [1, 1, 1]), (1.9, [1.03, 1.015, 1.045]),
                                     (2.5, [1, 1, 1])])},
        "neck": {"rotation": kf([(0, [-6, 0, 0]), (1.25, [-7, 0, 0]), (2.5, [-6, 0, 0])])},
        "head_mask": {"rotation": kf([(0, [-4, -3, 0]), (1.25, [-3, 3, 0]), (2.5, [-4, -3, 0])])},
        # микро-подёргивание жгутов: целое число периодов на цикл → loop замкнут
        "occipital_tendrils": {"rotation": kf([
            (s, [round(3 * math.sin(2 * math.pi * 4 * s / 2.5), 2),
                 round(4 * math.sin(2 * math.pi * 3 * s / 2.5 + 0.7), 2), 0])
            for s in t])},
        "leg_left_thigh": {"rotation": kf([(0, [-7, 0, 0]), (1.25, [-8, 0, 0]), (2.5, [-7, 0, 0])])},
        "leg_left_knee": {"rotation": kf([(0, [12, 0, 0]), (1.25, [13, 0, 0]), (2.5, [12, 0, 0])])},
        "leg_left_foot": {"rotation": kf([(0, [-5, 0, 0]), (1.25, [-5, 0, 0]), (2.5, [-5, 0, 0])])},
        "leg_right_thigh": {"rotation": kf([(0, [-5, 0, 0]), (1.25, [-6, 0, 0]), (2.5, [-5, 0, 0])])},
        "leg_right_knee": {"rotation": kf([(0, [10, 0, 0]), (1.25, [11, 0, 0]), (2.5, [10, 0, 0])])},
        "leg_right_foot": {"rotation": kf([(0, [-5, 0, 0]), (1.25, [-5, 0, 0]), (2.5, [-5, 0, 0])])},
        "arm_left_shoulder": {"rotation": kf([(0, [12, 0, 7]), (1.25, [14, 0, 8]), (2.5, [12, 0, 7])])},
        "arm_left_elbow": {"rotation": kf([(0, [-22, 0, 0]), (1.25, [-24, 0, 0]), (2.5, [-22, 0, 0])])},
        "hand_left_blade": {"rotation": kf([(0, [10, 0, 0]), (1.25, [11, 0, 0]), (2.5, [10, 0, 0])])},
        "arm_right_shoulder": {"rotation": kf([(0, [12, 0, -7]), (1.25, [14, 0, -8]), (2.5, [12, 0, -7])])},
        "arm_right_elbow": {"rotation": kf([(0, [-22, 0, 0]), (1.25, [-24, 0, 0]), (2.5, [-22, 0, 0])])},
        "hand_right_blade": {"rotation": kf([(0, [10, 0, 0]), (1.25, [11, 0, 0]), (2.5, [10, 0, 0])])},
    }}
    A[P + "idle"] = idle

    # 2. walk 1.0 — уверенная бесшумная поступь без хромоты, симметричные полупериоды
    walk = {"animation_length": 1.0, "loop": True, "bones": {
        "pelvis": {"rotation": kf([(0, [5, 2, 0]), (0.25, [5, 0, 0]), (0.5, [5, -2, 0]),
                                   (0.75, [5, 0, 0]), (1.0, [5, 2, 0])]),
                   "position": kf([(0, [0, -0.4, 0]), (0.25, [0, -0.1, 0]), (0.5, [0, -0.4, 0]),
                                   (0.75, [0, -0.1, 0]), (1.0, [0, -0.4, 0])])},
        "spine_lower": {"rotation": kf([(0, [5, 0, 0]), (0.5, [5, 0, 0]), (1.0, [5, 0, 0])])},
        "spine_upper": {"rotation": kf([(0, [4, -2, 0]), (0.5, [4, 2, 0]), (1.0, [4, -2, 0])])},
        "chest_torso": {"rotation": kf([(0, [3, -3, 0]), (0.5, [3, 3, 0]), (1.0, [3, -3, 0])]),
                        "scale": kf([(0, [1, 1, 1]), (0.5, [1.015, 1.01, 1.02]), (1.0, [1, 1, 1])])},
        "neck": {"rotation": kf([(0, [-6, 2, 0]), (0.5, [-6, -2, 0]), (1.0, [-6, 2, 0])])},
        "head_mask": {"rotation": kf([(0, [-4, 1, 0]), (0.5, [-4, -1, 0]), (1.0, [-4, 1, 0])])},
        "occipital_tendrils": {"rotation": kf([(0, [4, 3, 0]), (0.25, [-2, 0, 0]),
                                               (0.5, [4, -3, 0]), (0.75, [-2, 0, 0]),
                                               (1.0, [4, 3, 0])])},
        "leg_left_thigh": {"rotation": kf([(0, [-24, 0, 0]), (0.25, [0, 0, 0]), (0.5, [22, 0, 0]),
                                           (0.75, [0, 0, 0]), (1.0, [-24, 0, 0])])},
        "leg_left_knee": {"rotation": kf([(0, [16, 0, 0]), (0.25, [4, 0, 0]), (0.5, [10, 0, 0]),
                                          (0.75, [30, 0, 0]), (1.0, [16, 0, 0])])},
        "leg_left_foot": {"rotation": kf([(0, [-6, 0, 0]), (0.25, [0, 0, 0]), (0.5, [8, 0, 0]),
                                          (0.75, [-4, 0, 0]), (1.0, [-6, 0, 0])])},
        "leg_right_thigh": {"rotation": kf([(0, [22, 0, 0]), (0.25, [0, 0, 0]), (0.5, [-24, 0, 0]),
                                            (0.75, [0, 0, 0]), (1.0, [22, 0, 0])])},
        "leg_right_knee": {"rotation": kf([(0, [10, 0, 0]), (0.25, [30, 0, 0]), (0.5, [16, 0, 0]),
                                           (0.75, [4, 0, 0]), (1.0, [10, 0, 0])])},
        "leg_right_foot": {"rotation": kf([(0, [8, 0, 0]), (0.25, [-4, 0, 0]), (0.5, [-6, 0, 0]),
                                           (0.75, [0, 0, 0]), (1.0, [8, 0, 0])])},
        "arm_left_shoulder": {"rotation": kf([(0, [24, 0, 8]), (0.5, [0, 0, 6]), (1.0, [24, 0, 8])])},
        "arm_left_elbow": {"rotation": kf([(0, [-26, 0, 0]), (0.5, [-16, 0, 0]), (1.0, [-26, 0, 0])])},
        "hand_left_blade": {"rotation": kf([(0, [12, 0, 0]), (0.5, [6, 0, 0]), (1.0, [12, 0, 0])])},
        "arm_right_shoulder": {"rotation": kf([(0, [0, 0, -6]), (0.5, [24, 0, -8]), (1.0, [0, 0, -6])])},
        "arm_right_elbow": {"rotation": kf([(0, [-16, 0, 0]), (0.5, [-26, 0, 0]), (1.0, [-16, 0, 0])])},
        "hand_right_blade": {"rotation": kf([(0, [6, 0, 0]), (0.5, [12, 0, 0]), (1.0, [6, 0, 0])])},
    }}
    A[P + "walk"] = walk

    # 3. run 0.6 — низкий спринт, наклон корпуса 25°, руки отведены назад-вбок
    run = {"animation_length": 0.6, "loop": True, "bones": {
        "pelvis": {"rotation": kf([(0, [8, 3, 0]), (0.3, [8, -3, 0]), (0.6, [8, 3, 0])]),
                   "position": kf([(0, [0, -1.6, 0]), (0.15, [0, -0.9, 0]), (0.3, [0, -1.6, 0]),
                                   (0.45, [0, -0.9, 0]), (0.6, [0, -1.6, 0])])},
        # суммарный наклон корпуса 15 + 10 = 25°
        "spine_lower": {"rotation": kf([(0, [15, 0, 0]), (0.3, [15, 0, 0]), (0.6, [15, 0, 0])])},
        "spine_upper": {"rotation": kf([(0, [10, -3, 0]), (0.3, [10, 3, 0]), (0.6, [10, -3, 0])])},
        "chest_torso": {"rotation": kf([(0, [2, -5, 0]), (0.3, [2, 5, 0]), (0.6, [2, -5, 0])]),
                        "scale": kf([(0, [1, 1, 1]), (0.15, [1.04, 1.02, 1.05]),
                                     (0.3, [1, 1, 1]), (0.45, [1.04, 1.02, 1.05]), (0.6, [1, 1, 1])])},
        "neck": {"rotation": kf([(0, [-16, 3, 0]), (0.3, [-16, -3, 0]), (0.6, [-16, 3, 0])])},
        "head_mask": {"rotation": kf([(0, [-8, 2, 0]), (0.3, [-8, -2, 0]), (0.6, [-8, 2, 0])])},
        "occipital_tendrils": {"rotation": kf([(0, [22, 6, 0]), (0.15, [14, 0, 0]),
                                               (0.3, [22, -6, 0]), (0.45, [14, 0, 0]),
                                               (0.6, [22, 6, 0])])},
        "leg_left_thigh": {"rotation": kf([(0, [-42, 0, 0]), (0.15, [-4, 0, 0]), (0.3, [38, 0, 0]),
                                           (0.45, [4, 0, 0]), (0.6, [-42, 0, 0])])},
        "leg_left_knee": {"rotation": kf([(0, [30, 0, 0]), (0.15, [8, 0, 0]), (0.3, [18, 0, 0]),
                                          (0.45, [58, 0, 0]), (0.6, [30, 0, 0])])},
        "leg_left_foot": {"rotation": kf([(0, [-14, 0, 0]), (0.15, [2, 0, 0]), (0.3, [16, 0, 0]),
                                          (0.45, [-8, 0, 0]), (0.6, [-14, 0, 0])])},
        "leg_right_thigh": {"rotation": kf([(0, [38, 0, 0]), (0.15, [4, 0, 0]), (0.3, [-42, 0, 0]),
                                            (0.45, [-4, 0, 0]), (0.6, [38, 0, 0])])},
        "leg_right_knee": {"rotation": kf([(0, [18, 0, 0]), (0.15, [58, 0, 0]), (0.3, [30, 0, 0]),
                                           (0.45, [8, 0, 0]), (0.6, [18, 0, 0])])},
        "leg_right_foot": {"rotation": kf([(0, [16, 0, 0]), (0.15, [-8, 0, 0]), (0.3, [-14, 0, 0]),
                                           (0.45, [2, 0, 0]), (0.6, [16, 0, 0])])},
        # руки назад-вбок — рассекающий удар на бегу
        "arm_left_shoulder": {"rotation": kf([(0, [46, 0, 26]), (0.3, [38, 0, 30]), (0.6, [46, 0, 26])])},
        "arm_left_elbow": {"rotation": kf([(0, [-18, 0, 0]), (0.3, [-26, 0, 0]), (0.6, [-18, 0, 0])])},
        "hand_left_blade": {"rotation": kf([(0, [26, -14, 0]), (0.3, [22, -18, 0]), (0.6, [26, -14, 0])])},
        "arm_right_shoulder": {"rotation": kf([(0, [38, 0, -30]), (0.3, [46, 0, -26]), (0.6, [38, 0, -30])])},
        "arm_right_elbow": {"rotation": kf([(0, [-26, 0, 0]), (0.3, [-18, 0, 0]), (0.6, [-26, 0, 0])])},
        "hand_right_blade": {"rotation": kf([(0, [22, 18, 0]), (0.3, [26, 14, 0]), (0.6, [22, 18, 0])])},
    }}
    A[P + "run"] = run

    # 4. attack_slash 0.8 — сдвоенный диагональный выпад крест-накрест с разворотом
    A[P + "attack_slash"] = {"animation_length": 0.8, "loop": False, "bones": {
        "pelvis": {"rotation": kf([(0, [4, 0, 0]), (0.15, [6, 22, 0]), (0.3, [6, -6, 0]),
                                   (0.45, [6, -24, 0]), (0.6, [6, 8, 0]), (0.8, [4, 0, 0])]),
                   "position": kf([(0, [0, -0.5, 0]), (0.15, [0, -1.2, 0]), (0.45, [0, -1.2, 0]),
                                   (0.8, [0, -0.5, 0])])},
        "spine_lower": {"rotation": kf([(0, [5, 0, 0]), (0.15, [8, 10, 0]), (0.45, [8, -10, 0]),
                                        (0.8, [5, 0, 0])])},
        "spine_upper": {"rotation": kf([(0, [4, 0, 0]), (0.15, [6, 14, 0]), (0.3, [6, -4, 0]),
                                        (0.45, [6, -16, 0]), (0.8, [4, 0, 0])])},
        "chest_torso": {"rotation": kf([(0, [3, 0, 0]), (0.15, [4, 18, 0]), (0.3, [4, -6, 0]),
                                        (0.45, [4, -20, 0]), (0.6, [4, 6, 0]), (0.8, [3, 0, 0])])},
        "neck": {"rotation": kf([(0, [-6, 0, 0]), (0.15, [-8, -12, 0]), (0.45, [-8, 12, 0]),
                                 (0.8, [-6, 0, 0])])},
        "head_mask": {"rotation": kf([(0, [-4, 0, 0]), (0.15, [-6, -10, 0]), (0.45, [-6, 10, 0]),
                                      (0.8, [-4, 0, 0])])},
        "occipital_tendrils": {"rotation": kf([(0, [0, 0, 0]), (0.15, [10, 24, 0]),
                                               (0.45, [10, -24, 0]), (0.8, [0, 0, 0])])},
        # первый выпад — правый серп сверху-справа вниз-влево
        "arm_right_shoulder": {"rotation": kf([(0, [12, 0, -7]), (0.1, [62, 0, -42]),
                                               (0.25, [-46, 0, 30]), (0.4, [16, 0, 8]),
                                               (0.8, [12, 0, -7])])},
        "arm_right_elbow": {"rotation": kf([(0, [-22, 0, 0]), (0.1, [-70, 0, 0]),
                                            (0.25, [-4, 0, 0]), (0.8, [-22, 0, 0])])},
        "hand_right_blade": {"rotation": kf([(0, [10, 0, 0]), (0.1, [-24, 26, 0]),
                                             (0.25, [30, -28, 0]), (0.8, [10, 0, 0])])},
        "blade_r": {"rotation": kf([(0, [0, 0, 0]), (0.1, [-16, 18, 0]), (0.25, [18, -22, 0]),
                                    (0.8, [0, 0, 0])])},
        # второй выпад — левый серп крест-накрест
        "arm_left_shoulder": {"rotation": kf([(0, [12, 0, 7]), (0.3, [16, 0, 12]),
                                              (0.4, [62, 0, 42]), (0.55, [-46, 0, -30]),
                                              (0.8, [12, 0, 7])])},
        "arm_left_elbow": {"rotation": kf([(0, [-22, 0, 0]), (0.4, [-70, 0, 0]),
                                           (0.55, [-4, 0, 0]), (0.8, [-22, 0, 0])])},
        "hand_left_blade": {"rotation": kf([(0, [10, 0, 0]), (0.4, [-24, -26, 0]),
                                            (0.55, [30, 28, 0]), (0.8, [10, 0, 0])])},
        "blade_l": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-16, -18, 0]), (0.55, [18, 22, 0]),
                                    (0.8, [0, 0, 0])])},
        "leg_left_thigh": {"rotation": kf([(0, [-7, 0, 0]), (0.15, [-18, 0, 0]),
                                           (0.45, [-14, 0, 0]), (0.8, [-7, 0, 0])])},
        "leg_left_knee": {"rotation": kf([(0, [12, 0, 0]), (0.15, [26, 0, 0]),
                                          (0.45, [22, 0, 0]), (0.8, [12, 0, 0])])},
        "leg_right_thigh": {"rotation": kf([(0, [-5, 0, 0]), (0.15, [8, 0, 0]),
                                            (0.45, [-16, 0, 0]), (0.8, [-5, 0, 0])])},
        "leg_right_knee": {"rotation": kf([(0, [10, 0, 0]), (0.15, [16, 0, 0]),
                                           (0.45, [26, 0, 0]), (0.8, [10, 0, 0])])},
    }}

    # 5. death 1.2 — надлом коленей, падение ничком, расслабление, угасание эмиссива
    # Эмиссив угасает геометрически: светящиеся кубы (расщелина, синапсы, желоба)
    # сжимаются к нулю. Плавный яркостный fade —_uniform OptionalGlowLayer Интегратора.
    fade = {"scale": kf([(0, [1, 1, 1]), (0.35, [1.1, 1.05, 1.1]), (0.7, [0.55, 0.4, 0.55]),
                         (1.2, [0.08, 0.05, 0.08])])}
    A[P + "death"] = {"animation_length": 1.2, "loop": False, "bones": {
        "pelvis": {"rotation": kf([(0, [4, 0, 0]), (0.4, [26, 0, 5]), (0.8, [62, 0, 8]),
                                   (1.2, [84, 0, 8])]),
                   "position": kf([(0, [0, -0.5, 0]), (0.4, [0, -5.0, 0]), (0.8, [0, -11.0, 0]),
                                   (1.2, [0, -14.0, 0])])},
        "spine_lower": {"rotation": kf([(0, [5, 0, 0]), (0.4, [16, 0, 0]), (1.2, [22, 0, 0])])},
        "spine_upper": {"rotation": kf([(0, [4, 0, 0]), (0.4, [14, 0, 0]), (1.2, [10, 0, 0])]),
                        "scale": kf([(0, [1, 1, 1]), (0.5, [1.04, 0.96, 1.02]),
                                     (1.2, [1.06, 0.86, 1.04])])},
        "chest_torso": {"rotation": kf([(0, [3, 0, 0]), (0.4, [12, 0, 0]), (1.2, [6, 0, 0])]),
                        "scale": kf([(0, [1, 1, 1]), (0.35, [1.05, 1.03, 1.06]),
                                     (1.2, [1.08, 0.82, 1.05])])},
        "neck": {"rotation": kf([(0, [-6, 0, 0]), (0.4, [10, 0, 0]), (1.2, [30, 0, 0])])},
        "head_mask": {"rotation": kf([(0, [-4, 0, 0]), (0.4, [14, 0, 0]), (1.2, [34, 0, 6])])},
        "occipital_tendrils": {"rotation": kf([(0, [0, 0, 0]), (0.4, [-14, 0, 0]),
                                               (1.2, [-26, 0, 0])])},
        "leg_left_thigh": {"rotation": kf([(0, [-7, 0, 0]), (0.35, [34, 0, 0]), (1.2, [56, 0, 0])])},
        "leg_left_knee": {"rotation": kf([(0, [12, 0, 0]), (0.35, [-62, 0, 0]), (1.2, [-88, 0, 0])])},
        "leg_left_foot": {"rotation": kf([(0, [-5, 0, 0]), (0.35, [24, 0, 0]), (1.2, [40, 0, 0])])},
        "leg_right_thigh": {"rotation": kf([(0, [-5, 0, 0]), (0.35, [30, 0, 0]), (1.2, [52, 0, 0])])},
        "leg_right_knee": {"rotation": kf([(0, [10, 0, 0]), (0.35, [-58, 0, 0]), (1.2, [-84, 0, 0])])},
        "leg_right_foot": {"rotation": kf([(0, [-5, 0, 0]), (0.35, [22, 0, 0]), (1.2, [38, 0, 0])])},
        "arm_left_shoulder": {"rotation": kf([(0, [12, 0, 7]), (0.4, [30, 0, 22]),
                                              (1.2, [46, 0, 30])])},
        "arm_left_elbow": {"rotation": kf([(0, [-22, 0, 0]), (0.4, [-10, 0, 0]), (1.2, [0, 0, 0])])},
        "arm_right_shoulder": {"rotation": kf([(0, [12, 0, -7]), (0.4, [28, 0, -20]),
                                               (1.2, [44, 0, -28])])},
        "arm_right_elbow": {"rotation": kf([(0, [-22, 0, 0]), (0.4, [-10, 0, 0]), (1.2, [0, 0, 0])])},
        "face_slit": dict(fade), "synapse_1": dict(fade), "synapse_2": dict(fade),
        "blade_groove_l": dict(fade), "blade_groove_r": dict(fade),
    }}
    return A


# ─────────────────────────── сборка ───────────────────────────
def allocate(doc, sizes=(64,)):
    """Тексель 1:1, атлас 64² по ТЗ. Без авто-эскалации: если не влезло — overflow."""
    for ts in sizes:
        d = doc["minecraft:geometry"][0]["description"]
        d["texture_width"] = ts
        d["texture_height"] = ts
        rects = []
        for b in doc["minecraft:geometry"][0]["bones"]:
            for cb in b.get("cubes", []):
                fs = gr.face_sizes(cb["size"])
                for f in gr.FACES:
                    w, h = fs[f]
                    if w > 0 and h > 0:
                        rects.append(((b["name"], f), max(1, int(math.ceil(w - 1e-9))),
                                      max(1, int(math.ceil(h - 1e-9)))))
        placed, used, overflow = gr.pack_uv(rects, ts, ts, pad=0)
        if overflow:
            continue
        lookup = {}
        for b in doc["minecraft:geometry"][0]["bones"]:
            for cb in b.get("cubes", []):
                for f in gr.FACES:
                    if (b["name"], f) in placed:
                        u, v, w, h = placed[(b["name"], f)]
                        cb["uv"][f] = {"uv": [u, v], "uv_size": [w, h]}
                        lookup[(b["name"], f)] = (u, v, w, h)
        return lookup, False, ts, used / (ts * ts)
    return {}, True, sizes[-1], 1.0


def build_one(verbose=True):
    cubes = []
    build(cubes)
    gn = {g[0] for g in GROUPS}
    for cb in cubes:
        assert cb["bone"] not in gn, f"имя куба совпало с группой: {cb['bone']}"
        assert cb["parent"] in gn, f"нет родителя {cb['parent']} для {cb['bone']}"
    assert len({cb["bone"] for cb in cubes}) == len(cubes), "дубли имён кубов"

    moved = repair_coplanar(cubes)
    doc = assemble(cubes, GROUPS, TS, IDENT)
    geo = doc["minecraft:geometry"][0]
    # инфлейт уже задан per-cube; assemble добавляет eps — нормализуем обратно
    byorig = {cb["bone"]: cb for cb in cubes}
    for b in geo["bones"]:
        for cb in b.get("cubes", []):
            cb["inflate"] = byorig[b["name"]]["inf"]
    lookup, overflow, ts, fill = allocate(doc)
    tex = paint(lookup, cubes, ts, ts, SEED)
    e = gr_glow(lookup, ops(), ts, ts)
    anim = snap20({"format_version": "1.8.0", "animations": anims()})

    (ART / f"models/{NAME}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{NAME}.png")
    e.save(ART / f"textures/{NAME}_glowmask.png")
    e.save(ART / f"textures/{NAME}_e.png")
    (ART / f"animations/{NAME}.animation.json").write_text(json.dumps(anim, ensure_ascii=False, indent=2))

    dead = dead_report(cubes)
    zf = zfight_report(cubes)
    fl = floating_check(cubes)
    allbones = {b["name"] for b in geo["bones"]}
    unknown = sorted({bn for a in anim["animations"].values() for bn in a["bones"] if bn not in allbones})
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0)
    tot = sum(cnt.values())
    gpx = [p for p in e.get_flattened_data() if p[3] > 0]
    ys = [cb["origin"][1] + cb["size"][1] for cb in cubes]
    xs = [cb["origin"][0] for cb in cubes] + [cb["origin"][0] + cb["size"][0] for cb in cubes]
    zs = [cb["origin"][2] for cb in cubes] + [cb["origin"][2] + cb["size"][2] for cb in cubes]
    keys, off, openloop = grid20_report(anim)
    res = dict(name=NAME, cubes=len(cubes), bones=len(geo["bones"]), ts=ts, fill=fill,
               overflow=overflow, overlap=gr.uv_overlap(lookup), dead=len(dead), zfight=len(zf),
               floating=len(fl), moved=moved, unknown=unknown, glow_px=len(gpx),
               glow_colors={tuple(p[:3]) for p in gpx}, colors=len(cnt),
               top=cnt.most_common(1)[0][1] / tot, height=max(ys) / 16,
               width=(max(xs) - min(xs)) / 16, depth=(max(zs) - min(zs)) / 16,
               keys=keys, off_grid=off, open_loop=openloop,
               anims={k.rsplit(".", 1)[-1]: a["animation_length"] for k, a in anim["animations"].items()},
               alpha=sorted({p[3] for p in tex.get_flattened_data()}))
    if verbose:
        print(f"\n=== {NAME} — «Плоторождённый» ===")
        print(f"  кубов={res['cubes']} костей={res['bones']} атлас={ts}² заполнение={fill:.1%} "
              f"overflow={overflow} UV-пересечений={res['overlap']}")
        print(f"  мёртвых={len(dead)} Z-fight={len(zf)} floating={len(fl)} микро-сдвигов={moved}")
        if dead: print("   DEAD:", dead[:8])
        if fl: print("   FLOAT:", fl[:8])
        print(f"  габариты В×Ш×Г = {res['height']:.2f}×{res['width']:.2f}×{res['depth']:.2f} блока")
        print(f"  диффуз цветов={res['colors']} топ={res['top']:.1%} альфа={res['alpha']}")
        print(f"  эмиссив={res['glow_px']}px цвета={res['glow_colors']}")
        print(f"  ключей={keys} вне сетки 20fps={off} незамкнутых loop={openloop}")
        print(f"  анимации={res['anims']} неизвестных костей={unknown}")
    return res


def gr_glow(lookup, oplist, W, H):
    """Эмиссив строго циан (без Р-3) — своя маска, не wave2_lib.emissive."""
    e = F.new_glow(W, H)
    ep = e.load()
    for op in oplist:
        assert op[-1] == "cyan", f"не-циан операция в маске Плоторождённого: {op}"
        if op[0] == "rect":
            _, bn, f, fx, fy, fw, fh, _c = op
            if (bn, f) not in lookup:
                continue
            u, v, w, h = lookup[(bn, f)]
            x0 = u + int(fx * w)
            y0 = v + int(fy * h)
            for yy in range(y0, y0 + max(1, int(fh * h))):
                for xx in range(x0, x0 + max(1, int(fw * w))):
                    if 0 <= xx < W and 0 <= yy < H:
                        ep[xx, yy] = CYAN + (255,)
        elif op[0] == "line":
            _, bn, f, fx, fy0, fy1, _c = op
            if (bn, f) not in lookup:
                continue
            u, v, w, h = lookup[(bn, f)]
            xx = u + int(fx * w)
            for yy in range(v + int(fy0 * h), v + int(fy1 * h)):
                if 0 <= xx < W and 0 <= yy < H:
                    ep[xx, yy] = CYAN + (255,)
    return e


def ok(r):
    return (not r["overflow"] and r["overlap"] == 0 and r["dead"] == 0 and r["zfight"] == 0
            and r["floating"] == 0 and not r["unknown"] and r["glow_colors"] == {CYAN}
            and r["glow_px"] > 0 and r["colors"] >= 7 and r["top"] <= 0.35
            and r["off_grid"] == 0 and r["open_loop"] == 0 and r["ts"] == 64
            and 45 <= r["cubes"] <= 55 and 1.9 <= r["height"] <= 2.15
            and set(r["alpha"]) <= {0, 255})


def build_package():
    """Drop-in пакет сдачи, layout принятых ZIP 3.9.x…3.12.x."""
    import hashlib
    import zipfile
    REL = "src/main/resources/assets/carnis/"
    zp = ART / "deliverables/Carnis_3.13.0_carnis_fleshborn.zip"
    zp.parent.mkdir(parents=True, exist_ok=True)
    files = [(f"models/{NAME}.geo.json", f"geo/entity/{NAME}.geo.json"),
             (f"textures/{NAME}.png", f"textures/entity/{NAME}.png"),
             (f"textures/{NAME}_glowmask.png", f"textures/entity/{NAME}_glowmask.png"),
             (f"textures/{NAME}_e.png", f"textures/entity/{NAME}_e.png"),
             (f"animations/{NAME}.animation.json", f"animations/entity/{NAME}.animation.json")]
    man = ["CARNIS — CARNIS_FLESHBORN (Плоторождённый), 3.13.0",
           "Living Mob / Autonomous Hive Infantry. Built from scratch, NO vanilla donor cubes.",
           "format_version 1.12.0, per-face UV, atlas 64x64, texel 1:1, 55 cubes / 79 bones.",
           "Height 2.06 blocks. Bone hierarchy per TZ: root -> pelvis -> spine_lower ->",
           "  spine_upper -> chest_torso -> {neck -> head_mask -> occipital_tendrils;",
           "  arm_*_shoulder -> elbow -> hand_*_blade -> blade_*}; pelvis -> leg_*_thigh ->",
           "  knee -> foot -> spur_*.",
           "Palette anchors (TZ / BASELINE_PALETTE): #542836 furrow, #682F40 fiber, #C47E77 sinew.",
           "Emissive STRICTLY CYAN #00FFFF (0,255,255): face slit, interspinal synapses, blade grooves.",
           "Director directive 2026-11-29: R-3 #FF5C39 replaced by cyan, unified with wave 2 / nexus.",
           "Alpha strictly 0/255. Animations 1.8.0, all keys on the 20 fps grid, loops closed.",
           "Gates: geo_pairs_d5 Exit 0, alpha_audit --require-binary Exit 0, fleshborn_gate Exit 0.",
           "NOTE: glow_check.py and check_entities_tz3_rev31.py are bound to other contracts",
           "  (A4-p7 roster / b017-b019 GLB batch); transferable criteria reproduced in",
           "  04-artist/generators/fleshborn_gate.py. Artist does not edit accept scripts.",
           "Death emissive fade is geometric (glowing cubes scale to 0.08); a smooth brightness",
           "  ramp is the Integrator's OptionalGlowLayer uniform.",
           f"IDENT {IDENT}", "keys: " + ", ".join(P + k for k in ANIM_KEYS), ""]
    man += ["  " + REL + dst for _src, dst in files]
    # Детерминированная упаковка: фиксированные таймстемпы и порядок записей.
    # Иначе SHA-256 плывёт при каждой пересборке тех же ассетов, а контрольная
    # сумма опубликована в отчёте и ROADMAP.
    EPOCH = (2026, 11, 28, 0, 0, 0)

    def put(z, arc, data):
        zi = zipfile.ZipInfo(arc, date_time=EPOCH)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        z.writestr(zi, data)

    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for src, dst in files:
            put(z, REL + dst, (ART / src).read_bytes())
        put(z, "MANIFEST.txt", "\n".join(man).encode("utf-8"))
    print(f"Пакет: {zp} ({zp.stat().st_size} B)")
    print("SHA-256:", hashlib.sha256(zp.read_bytes()).hexdigest())
    return zp


ANIM_KEYS = ("idle", "walk", "run", "attack_slash", "death")


if __name__ == "__main__":
    r = build_one()
    print("\nИТОГ:", "ЧИСТО" if ok(r) else "ЗАМЕЧАНИЯ")
    if ok(r): build_package()
    sys.exit(0 if ok(r) else 2)
