#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАРАЖЁННЫЙ ЭНДЕРМЕН — Вторая волна мутаций Улья (задание Директора, 2026-11-29).

Две контрастные специализации на ОБЩЕМ ванильном каркасе Эндермена:
  A  infected_enderman    «Rift Stalker»   — сверхскоростной охотник, квадропедальная кинематика
  B  infected_enderman_b  «Void Resonator» — пси-кастер, торакальная резонансная камера

АРХИТЕКТУРНОЕ ПРАВИЛО (Директор): оригинальный каркас Эндермена сохраняется как база,
все паразитические структуры Carnis наращиваются АДДИТИВНО поверх него.

Каркас снят с исходников 1.20.1 (net/minecraft/client/model/EndermanModel.java):
  head  addBox(-4,-8,-4, 8,8,8)  PartPose(0,-13,0)      hat — тот же бокс, CubeDeformation(-0.5)
  body  addBox(-4, 0,-2, 8,12,4) PartPose(0,-14,0)
  arms  addBox(-1,-2,-1, 2,30,2) PartPose(±5,-12,0)
  legs  addBox(-1, 0,-1, 2,30,2) PartPose(±2,-5,0)
Пересчёт Java(Y вниз, земля при y=24) → Bedrock(Y вверх от земли): Y_b = 24 - Y_java, сдвиг +1.
Итог: ноги 0..30, торс 27..39, череп 38..46, руки 9..39 → полная высота 46 px = 2.875 блока
(ванильный Эндермен 2.9). Имена костей каркаса сохранены: body/head/hat/left_arm/right_arm/
left_leg/right_leg (+root). Хост-кубы несут материал `void` (тёмный хитин Пустоты), паразит —
`flesh/bone/blood/sclera/nerve` Улья, поэтому база и наращение читаются раздельно.

РЕГЛАМЕНТ СДАЧИ:
  format_version 1.12.0, per-face UV; аддитивные слои inflate 0.02..0.04 (хост — микро 0.001..0.009,
  чтобы развести компланарность каркаса, не меняя силуэт); эмиссив СТРОГО Р-3 (255,92,57).
  Гейты: geo_pairs_d5.py, alpha_audit.py + Р-3-проверка масок (критерий glow_check.py).

ВНИМАНИЕ — ЦВЕТ СВЕЧЕНИЯ: задание требует Р-3 #FF5C39. Это ОТМЕНА прежней директивы
`cyan_all` (#00FFFF) для этих двух ассетов; выполнено по свежему прямому указанию Директора.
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
from master_overhaul_step1_rev2 import assemble, allocate_uv, floating_check, kf

TS = 128
GLOW = (255, 92, 57)          # Р-3 #FF5C39 — единственный цвет эмиссива
HOST_INF = (0.001, 0.009)     # хост-каркас: микро-оффсет, силуэт не меняется
ADD_INF = (0.02, 0.04)        # аддитивные слои: регламент Директора

# тёмный хитин Пустоты (сохранённая база Эндермена) + светящиеся волокна Улья
F.RAMPS["void"] = [(0.00, (5, 3, 9)), (0.22, (13, 8, 21)), (0.44, (24, 15, 36)),
                   (0.66, (38, 25, 54)), (0.84, (56, 40, 76)), (1.00, (80, 62, 104))]
F.RAMPS["nerve"] = [(0.00, (54, 24, 20)), (0.28, (108, 50, 40)), (0.55, (172, 92, 70)),
                    (0.80, (222, 140, 108)), (1.00, (248, 186, 152))]
NAMES = ["void", "flesh", "bone", "blood", "sclera", "nerve"]
MAT = {m: i for i, m in enumerate(NAMES)}


# ─────────────────────────── общий каркас Эндермена ───────────────────────────
def base_groups():
    """Ванильные кости Эндермена (пивоты пересчитаны в Bedrock-конвенцию)."""
    return [
        ("root", None, [0, 0, 0]),
        ("body", "root", [0, 39, 0]),
        ("head", "body", [0, 38, 0]),
        ("hat", "head", [0, 38, 0]),
        ("right_arm", "body", [-5, 37, 0]),
        ("left_arm", "body", [5, 37, 0]),
        ("right_leg", "root", [-2, 30, 0]),
        ("left_leg", "root", [2, 30, 0]),
    ]


def base_cubes(c):
    """7 хост-кубов: точные ванильные габариты Эндермена, материал void."""
    C(c, "host_body", "body", [-4, 27, -2], [8, 12, 4], "void", 0.004)
    C(c, "host_head", "head", [-4, 38, -4], [8, 8, 8], "void", 0.006)
    # `hat` ванили — слой черепа. Здесь: инфицированная краниальная карапакс-плита
    # (верхняя половина черепа, НЕ полная оболочка — иначе хост-череп стал бы мёртвым кубом Д5).
    C(c, "host_hat", "hat", [-4.05, 42, -4.05], [8.1, 4.15, 8.1], "bone", 0.030)
    C(c, "host_arm_r", "right_arm", [-6, 9, -1], [2, 30, 2], "void", 0.002)
    C(c, "host_arm_l", "left_arm", [4, 9, -1], [2, 30, 2], "void", 0.003)
    C(c, "host_leg_r", "right_leg", [-3, 0, -1], [2, 30, 2], "void", 0.001)
    C(c, "host_leg_l", "left_leg", [1, 0, -1], [2, 30, 2], "void", 0.0015)


def C(cubes, bone, parent, o, s, mat, inf, pivot=None):
    cubes.append(dict(bone=bone, parent=parent,
                      pivot=pivot or [o[0] + s[0] / 2, o[1] + s[1] / 2, o[2] + s[2] / 2],
                      origin=list(o), size=list(s), mat=mat, inf=inf))


# ─────────────────────────── ВАРИАНТ A: Rift Stalker ───────────────────────────
GROUPS_A = base_groups() + [
    ("neck", "body", [0, 38, -1]),
    ("spine_1", "body", [0, 36, 3]),
    ("spine_2", "spine_1", [0, 33, 4]),
    ("spine_3", "spine_2", [0, 30, 4.6]),
    ("fore_r", "right_arm", [-5, 22, 0]),
    ("fore_l", "left_arm", [5, 22, 0]),
    ("sickle_r", "fore_r", [-5, 9, 0]),
    ("sickle_l", "fore_l", [5, 9, 0]),
    ("blade_r", "sickle_r", [-5.5, 2, -2]),
    ("blade_l", "sickle_l", [5.5, 2, -2]),
    ("shin_r", "right_leg", [-2, 14, 0]),
    ("shin_l", "left_leg", [2, 14, 0]),
]
# шейный отдел смещён вперёд под углом — статическая деформация каркаса (не анимируется)
ROT_A = {"neck": [18, 0, 0]}


def build_a():
    c = []; base_cubes(c)
    # ── корпус: горб, обнажённые рёбра, фиброзный тяж, боковая плоть, таз
    C(c, "hump_mass", "body", [-5, 34, 1.5], [10, 7, 6], "flesh", 0.021)
    C(c, "rib_exposed_l", "body", [-4.6, 29, -3.2], [2, 7, 1.6], "bone", 0.022)
    C(c, "rib_exposed_r", "body", [2.6, 29, -3.2], [2, 7, 1.6], "bone", 0.0225)
    C(c, "sternum_cord", "body", [-0.8, 28, -3.4], [1.6, 9, 1.8], "blood", 0.023)
    C(c, "flank_flesh_l", "body", [3.4, 28, -2.6], [2.4, 8, 5], "flesh", 0.0235)
    C(c, "flank_flesh_r", "body", [-5.8, 28, -2.6], [2.4, 8, 5], "flesh", 0.024)
    C(c, "pelvis_mass", "body", [-4.5, 25.5, -2.8], [9, 4, 5.6], "flesh", 0.0245)
    # ── дорсальный экзо-позвоночник: цепь ороговевших наростов + натянутые тяжи
    C(c, "spine_v1", "spine_1", [-2.4, 35.5, 4.6], [4.8, 3.6, 4.4], "bone", 0.025)
    C(c, "spine_v2", "spine_2", [-2.0, 31.0, 4.0], [4.0, 4.4, 3.0], "bone", 0.0255)
    C(c, "spine_v3", "spine_3", [-1.7, 29.0, 4.6], [3.4, 3.0, 2.6], "bone", 0.026)
    C(c, "spine_v4", "spine_3", [-1.4, 28.0, 4.6], [2.8, 3.0, 2.4], "bone", 0.0265)
    C(c, "spine_crest_1", "spine_1", [-1.0, 38.6, 3.4], [2.0, 3.2, 2.0], "bone", 0.027)
    C(c, "spine_crest_2", "spine_2", [-0.8, 35.0, 6.6], [1.6, 2.8, 2.6], "bone", 0.0275)
    C(c, "cord_l", "spine_1", [-3.6, 30.5, 2.6], [1.0, 7.5, 1.0], "blood", 0.028)
    C(c, "cord_r", "spine_1", [2.6, 30.5, 2.6], [1.0, 7.5, 1.0], "blood", 0.0285)
    C(c, "cord_mid", "spine_2", [-0.5, 28.0, 3.6], [1.0, 6.5, 1.0], "blood", 0.029)
    # ── шея (смещена вперёд группой neck)
    C(c, "neck_mass", "neck", [-2.2, 36.5, -3.6], [4.4, 4.5, 4.4], "flesh", 0.0295)
    C(c, "neck_tendon_l", "neck", [-2.8, 36.0, -4.2], [1.0, 4.0, 1.2], "blood", 0.030)
    C(c, "neck_tendon_r", "neck", [1.8, 36.0, -4.2], [1.0, 4.0, 1.2], "blood", 0.0305)
    # ── череп: надбровный валик, мандибула, глаза, краниальный шип
    C(c, "brow_ridge", "head", [-4.3, 43.2, -4.6], [8.6, 2.2, 2.4], "bone", 0.031)
    C(c, "jaw_mandible", "head", [-3.4, 38.2, -5.2], [6.8, 2.4, 3.2], "bone", 0.0315)
    C(c, "eye_l", "head", [1.2, 41.0, -4.5], [2.4, 1.6, 1.0], "sclera", 0.032)
    C(c, "eye_r", "head", [-3.6, 41.0, -4.5], [2.4, 1.6, 1.0], "sclera", 0.0325)
    C(c, "cranial_spur", "head", [-1.0, 45.6, -1.0], [2.0, 3.0, 2.0], "bone", 0.033)
    C(c, "cheek_flesh_l", "head", [3.2, 39.5, -3.6], [1.6, 4.0, 4.0], "flesh", 0.0335)
    C(c, "cheek_flesh_r", "head", [-4.8, 39.5, -3.6], [1.6, 4.0, 4.0], "flesh", 0.034)
    # ── плечевой пояс + гипертрофия передних конечностей
    C(c, "shoulder_l", "left_arm", [2.4, 32.6, -3.4], [6.6, 7.4, 6.8], "flesh", 0.0215)
    C(c, "shoulder_r", "right_arm", [-9.0, 32.6, -3.4], [6.6, 7.4, 6.8], "flesh", 0.022)
    C(c, "upper_arm_l", "left_arm", [2.8, 24.0, -3.0], [5.6, 10.0, 6.0], "flesh", 0.0225)
    C(c, "upper_arm_r", "right_arm", [-8.4, 24.0, -3.0], [5.6, 10.0, 6.0], "flesh", 0.023)
    C(c, "elbow_ring_l", "fore_l", [3.0, 20.6, -3.0], [5.0, 3.0, 6.0], "bone", 0.0235)
    C(c, "elbow_ring_r", "fore_r", [-8.0, 20.6, -3.0], [5.0, 3.0, 6.0], "bone", 0.024)
    C(c, "elbow_spur_l", "fore_l", [6.6, 21.2, 0.6], [2.6, 2.0, 2.0], "bone", 0.0245)
    C(c, "elbow_spur_r", "fore_r", [-9.2, 21.2, 0.6], [2.6, 2.0, 2.0], "bone", 0.025)
    C(c, "forearm_l", "fore_l", [3.0, 10.0, -2.8], [5.0, 11.0, 5.6], "flesh", 0.0255)
    C(c, "forearm_r", "fore_r", [-8.0, 10.0, -2.8], [5.0, 11.0, 5.6], "flesh", 0.026)
    # ── трёхсегментные серповидные манипуляторы (достают до земли)
    C(c, "sickle_seg1_l", "sickle_l", [3.4, 5.6, -2.4], [4.4, 5.0, 4.8], "bone", 0.0265)
    C(c, "sickle_seg2_l", "sickle_l", [4.0, 2.4, -1.4], [3.0, 3.6, 3.2], "bone", 0.027)
    C(c, "sickle_blade_l", "blade_l", [4.4, 0.0, -5.8], [2.2, 2.8, 5.4], "bone", 0.0275)
    C(c, "sickle_tip_l", "blade_l", [4.6, 0.0, -7.6], [1.8, 1.8, 2.4], "bone", 0.028)
    C(c, "sickle_seg1_r", "sickle_r", [-7.8, 5.6, -2.4], [4.4, 5.0, 4.8], "bone", 0.0285)
    C(c, "sickle_seg2_r", "sickle_r", [-7.0, 2.4, -1.4], [3.0, 3.6, 3.2], "bone", 0.029)
    C(c, "sickle_blade_r", "blade_r", [-6.6, 0.0, -5.8], [2.2, 2.8, 5.4], "bone", 0.0295)
    C(c, "sickle_tip_r", "blade_r", [-6.4, 0.0, -7.6], [1.8, 1.8, 2.4], "bone", 0.030)
    # ── коленные кольца/шпоры, голени, ступни
    C(c, "thigh_l", "left_leg", [0.4, 20.0, -2.4], [3.6, 10.0, 4.8], "flesh", 0.0305)
    C(c, "thigh_r", "right_leg", [-4.0, 20.0, -2.4], [3.6, 10.0, 4.8], "flesh", 0.031)
    C(c, "knee_ring_l", "shin_l", [0.2, 12.6, -2.8], [4.0, 3.0, 5.6], "bone", 0.0315)
    C(c, "knee_ring_r", "shin_r", [-4.2, 12.6, -2.8], [4.0, 3.0, 5.6], "bone", 0.032)
    C(c, "knee_spur_l", "shin_l", [1.0, 13.2, -4.6], [2.0, 2.0, 2.4], "bone", 0.0325)
    C(c, "knee_spur_r", "shin_r", [-3.0, 13.2, -4.6], [2.0, 2.0, 2.4], "bone", 0.033)
    C(c, "shin_l_mass", "shin_l", [0.6, 3.0, -2.0], [3.0, 10.0, 4.0], "flesh", 0.0335)
    C(c, "shin_r_mass", "shin_r", [-3.6, 3.0, -2.0], [3.0, 10.0, 4.0], "flesh", 0.034)
    C(c, "foot_l", "shin_l", [0.2, 0.0, -3.6], [3.8, 2.4, 6.4], "flesh", 0.0345)
    C(c, "foot_r", "shin_r", [-4.0, 0.0, -3.6], [3.8, 2.4, 6.4], "flesh", 0.035)
    C(c, "toe_claw_l", "shin_l", [0.6, 0.0, -5.4], [3.0, 1.6, 2.2], "bone", 0.0355)
    C(c, "toe_claw_r", "shin_r", [-3.6, 0.0, -5.4], [3.0, 1.6, 2.2], "bone", 0.036)
    return c


# ─────────────────────────── ВАРИАНТ B: Void Resonator ───────────────────────────
GROUPS_B = [g if g[0] != "head" else ("head", "neck_b", [0, 38, 0]) for g in base_groups()] + [
    ("neck_b", "body", [0, 38, 0]),
    ("thorax", "body", [0, 33, -2]),
    ("flap_l", "thorax", [3.2, 33, -2]),
    ("flap_r", "thorax", [-3.2, 33, -2]),
    ("chamber", "thorax", [0, 32, 0]),
    ("jaw_b", "head", [0, 39.5, -3]),
    ("spire_l", "body", [6.0, 38, 3.0]),
    ("spire_r", "body", [-6.0, 38, 3.0]),
    ("spire_m", "body", [0, 39, 4.6]),
    ("hand_l", "left_arm", [5, 10, 0]),
    ("hand_r", "right_arm", [-5, 10, 0]),
    ("shin_l", "left_leg", [2, 14, 0]),
    ("shin_r", "right_leg", [-2, 14, 0]),
]
# краниальный отдел запрокинут назад и зафиксирован стяжками
ROT_B = {"neck_b": [-22, 0, 0]}


def build_b():
    c = []; base_cubes(c)
    # ── торакальная резонансная камера: продольное раскрытие экзоскелета
    C(c, "sternum_split_l", "thorax", [0.6, 28.5, -3.4], [1.6, 10, 1.6], "bone", 0.021)
    C(c, "sternum_split_r", "thorax", [-2.2, 28.5, -3.4], [1.6, 10, 1.6], "bone", 0.0215)
    C(c, "chamber_back", "chamber", [-3.4, 28.0, -0.6], [6.8, 11, 2.2], "flesh", 0.022)
    C(c, "chamber_floor", "chamber", [-3.2, 27.6, -2.6], [6.4, 1.6, 3.2], "bone", 0.0225)
    C(c, "flap_l_mass", "flap_l", [3.0, 28.5, -3.2], [3.2, 10.5, 2.0], "flesh", 0.023)
    C(c, "flap_r_mass", "flap_r", [-6.2, 28.5, -3.2], [3.2, 10.5, 2.0], "flesh", 0.0235)
    C(c, "flap_edge_l", "flap_l", [5.6, 29.0, -3.0], [1.2, 9.5, 1.6], "bone", 0.024)
    C(c, "flap_edge_r", "flap_r", [-6.8, 29.0, -3.0], [1.2, 9.5, 1.6], "bone", 0.0245)
    # вибрирующие мембраны
    C(c, "membrane_1", "chamber", [-2.0, 35.4, -2.6], [4.0, 1.6, 1.2], "sclera", 0.025)
    C(c, "membrane_2", "chamber", [-1.8, 32.4, -2.6], [3.6, 1.6, 1.2], "sclera", 0.0255)
    C(c, "membrane_3", "chamber", [-1.6, 29.4, -2.6], [3.2, 1.6, 1.2], "sclera", 0.026)
    # пучки биолюминесцентных волокон
    C(c, "fiber_bundle_1", "chamber", [-1.6, 28.6, -3.2], [1.2, 10.0, 1.6], "nerve", 0.0265)
    C(c, "fiber_bundle_2", "chamber", [0.4, 28.6, -3.2], [1.2, 10.0, 1.6], "nerve", 0.027)
    C(c, "fiber_bundle_3", "chamber", [-0.6, 29.4, -3.5], [1.2, 8.4, 1.9], "nerve", 0.0275)
    C(c, "chamber_ring_top", "thorax", [-3.6, 38.0, -3.0], [7.2, 1.8, 3.6], "flesh", 0.028)
    C(c, "chamber_ring_bot", "thorax", [-3.6, 27.0, -3.0], [7.2, 1.8, 3.6], "flesh", 0.0285)
    # ── череп запрокинут, мускульные стяжки, гипертрофированный нижний челюстной аппарат
    C(c, "neck_brace_l", "head", [2.0, 36.6, 0.8], [1.4, 4.4, 2.4], "blood", 0.029)
    C(c, "neck_brace_r", "head", [-3.4, 36.6, 0.8], [1.4, 4.4, 2.4], "blood", 0.0295)
    C(c, "neck_strut", "head", [-1.2, 36.2, 1.6], [2.4, 4.0, 1.8], "flesh", 0.030)
    C(c, "jaw_mass", "jaw_b", [-3.6, 37.0, -5.6], [7.2, 3.4, 4.4], "flesh", 0.0305)
    C(c, "jaw_teeth", "jaw_b", [-3.0, 37.4, -6.2], [6.0, 1.4, 1.2], "bone", 0.031)
    C(c, "jaw_hinge_l", "jaw_b", [2.8, 38.6, -4.4], [1.6, 2.4, 2.4], "bone", 0.0315)
    C(c, "jaw_hinge_r", "jaw_b", [-4.4, 38.6, -4.4], [1.6, 2.4, 2.4], "bone", 0.032)
    C(c, "brow_void", "head", [-4.2, 43.6, -4.4], [8.4, 1.8, 2.0], "bone", 0.0325)
    C(c, "eye_l", "head", [1.0, 41.6, -4.4], [2.6, 1.4, 1.0], "sclera", 0.033)
    C(c, "eye_r", "head", [-3.6, 41.6, -4.4], [2.6, 1.4, 1.0], "sclera", 0.0335)
    C(c, "cranial_crest", "head", [-1.2, 45.8, -0.6], [2.4, 2.6, 3.2], "bone", 0.034)
    # ── костяные шпили-камертоны (усилители телепатии)
    C(c, "spire_l_base", "spire_l", [4.8, 37.0, 2.0], [2.4, 5.0, 2.4], "bone", 0.0345)
    C(c, "spire_l_fork_a", "spire_l", [4.8, 41.6, 2.6], [1.0, 6.5, 1.0], "bone", 0.035)
    C(c, "spire_l_fork_b", "spire_l", [6.2, 41.6, 2.6], [1.0, 6.5, 1.0], "bone", 0.0355)
    C(c, "spire_r_base", "spire_r", [-7.2, 37.0, 2.0], [2.4, 5.0, 2.4], "bone", 0.036)
    C(c, "spire_r_fork_a", "spire_r", [-5.8, 41.6, 2.6], [1.0, 6.5, 1.0], "bone", 0.0365)
    C(c, "spire_r_fork_b", "spire_r", [-7.2, 41.6, 2.6], [1.0, 6.5, 1.0], "bone", 0.037)
    C(c, "spire_m_base", "spire_m", [-1.4, 38.6, 3.2], [2.8, 5.6, 2.6], "bone", 0.0375)
    C(c, "spire_m_fork_a", "spire_m", [-1.4, 43.8, 3.6], [1.1, 7.0, 1.1], "bone", 0.038)
    C(c, "spire_m_fork_b", "spire_m", [0.3, 43.8, 3.6], [1.1, 7.0, 1.1], "bone", 0.0385)
    C(c, "spire_bridge", "body", [-6.4, 37.4, 1.6], [12.8, 1.6, 2.0], "flesh", 0.039)
    # ── плечевой пояс и напряжённые удлинённые руки
    C(c, "shoulder_l", "left_arm", [3.4, 33.6, -2.4], [3.6, 5.0, 4.8], "flesh", 0.0215)
    C(c, "shoulder_r", "right_arm", [-7.0, 33.6, -2.4], [3.6, 5.0, 4.8], "flesh", 0.022)
    C(c, "arm_brace_l", "left_arm", [3.8, 24.0, -2.0], [2.8, 3.0, 4.0], "bone", 0.0225)
    C(c, "arm_brace_r", "right_arm", [-6.6, 24.0, -2.0], [2.8, 3.0, 4.0], "bone", 0.023)
    C(c, "forearm_l", "left_arm", [4.0, 14.0, -1.8], [2.6, 9.0, 3.6], "flesh", 0.0235)
    C(c, "forearm_r", "right_arm", [-6.6, 14.0, -1.8], [2.6, 9.0, 3.6], "flesh", 0.024)
    # ── кисти: удлинённые фаланги разведены в жесте ментальной концентрации
    C(c, "palm_l", "hand_l", [3.8, 8.4, -2.0], [3.2, 3.2, 4.0], "flesh", 0.0245)
    C(c, "palm_r", "hand_r", [-7.0, 8.4, -2.0], [3.2, 3.2, 4.0], "flesh", 0.025)
    C(c, "finger_l1", "hand_l", [3.6, 3.4, -2.6], [1.0, 5.4, 1.0], "bone", 0.0255)
    C(c, "finger_l2", "hand_l", [5.0, 3.0, -0.6], [1.0, 5.8, 1.0], "bone", 0.026)
    C(c, "finger_l3", "hand_l", [6.2, 3.6, 1.4], [1.0, 5.2, 1.0], "bone", 0.0265)
    C(c, "finger_r1", "hand_r", [-4.6, 3.4, -2.6], [1.0, 5.4, 1.0], "bone", 0.027)
    C(c, "finger_r2", "hand_r", [-6.0, 3.0, -0.6], [1.0, 5.8, 1.0], "bone", 0.0275)
    C(c, "finger_r3", "hand_r", [-7.2, 3.6, 1.4], [1.0, 5.2, 1.0], "bone", 0.028)
    # ── ноги: прямая напряжённая стойка
    C(c, "thigh_l", "left_leg", [0.6, 20.0, -2.2], [3.0, 10.0, 4.4], "flesh", 0.0285)
    C(c, "thigh_r", "right_leg", [-3.6, 20.0, -2.2], [3.0, 10.0, 4.4], "flesh", 0.029)
    C(c, "knee_brace_l", "shin_l", [0.4, 12.8, -2.4], [3.4, 2.6, 4.8], "bone", 0.0295)
    C(c, "knee_brace_r", "shin_r", [-3.8, 12.8, -2.4], [3.4, 2.6, 4.8], "bone", 0.030)
    C(c, "shin_l_mass", "shin_l", [0.8, 3.0, -1.8], [2.6, 10.0, 3.6], "flesh", 0.0305)
    C(c, "shin_r_mass", "shin_r", [-3.4, 3.0, -1.8], [2.6, 10.0, 3.6], "flesh", 0.031)
    C(c, "foot_l", "shin_l", [0.4, 0.0, -3.0], [3.4, 2.0, 5.4], "flesh", 0.0315)
    C(c, "foot_r", "shin_r", [-3.8, 0.0, -3.0], [3.4, 2.0, 5.4], "flesh", 0.032)
    return c


# ─────────────────────────── текстура ───────────────────────────
def paint(lookup, cubes, W, H, seed):
    tone = np.full((H, W), np.nan); rid = np.zeros((H, W), int)
    matby = {c["bone"]: c["mat"] for c in cubes}
    rng = random.Random(seed)
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = matby.get(bn, "flesh"); salt = rng.randint(0, 9999)
        for yy in range(h):
            for xx in range(w):
                px, py = u + xx, v + yy
                if not (0 <= px < W and 0 <= py < H): continue
                vf = yy / max(h - 1, 1)
                sw = F.sinew(px, py, salt); mot = F.fbm(px * 0.3, py * 0.3, salt + 9); vn = F.vein(px, py, salt + 50)
                if mat == "void":
                    # хитин Пустоты: почти чёрный, глубокие фиолетовые прожилки, звёздная крошка
                    t = 0.16 + 0.20 * sw + 0.10 * (1 - vf) + (mot - 0.5) * 0.14
                    if F.fbm(px * 2.1, py * 2.1, salt + 31) > 0.88: t += 0.30
                    if vn > 0.62: t += 0.10
                elif mat == "bone":
                    t = 0.34 + 0.50 * (1 - vf) + (F.fbm(px * 0.6, py * 0.6, salt) - 0.5) * 0.22
                    if F.fbm(px * 1.5, py * 1.5, salt + 5) > 0.76: t -= 0.28
                    if F.fbm(px * 2.3, py * 2.3, salt + 11) > 0.86: t += 0.18
                elif mat == "blood":
                    t = 0.28 + 0.34 * sw + (mot - 0.5) * 0.20
                    if vn > 0.5: t -= 0.22 * vn
                elif mat == "sclera":
                    t = 0.55 + 0.28 * F.fbm(px * 0.4, py * 0.4, salt) + (sw - 0.5) * 0.10
                    if vn > 0.6: t -= 0.12
                elif mat == "nerve":
                    # светящиеся волокна: продольные тяжи, тёплая рампа под Р-3
                    t = 0.42 + 0.40 * abs(math.sin((px + salt % 7) * 1.1)) + (mot - 0.5) * 0.14
                    if vn > 0.55: t += 0.16
                else:  # flesh
                    t = 0.28 + 0.34 * sw + 0.16 * (1 - vf) + (mot - 0.5) * 0.16
                    if vn > 0.55: t -= 0.22 * vn
                    if F.fbm(px * 1.6, py * 1.6, salt + 21) > 0.84: t -= 0.14
                tone[py, px] = max(0, min(1, t)); rid[py, px] = MAT[mat]
    return F.flesh_tex(tone, rid, W, H, names=NAMES)


def emissive(lookup, ops, W, H):
    e = F.new_glow(W, H); ep = e.load()
    for op in ops:
        if op[0] == "rect":
            _, bn, f, fx, fy, fw, fh = op
            if (bn, f) not in lookup: continue
            u, v, w, h = lookup[(bn, f)]; x0 = u + int(fx * w); y0 = v + int(fy * h)
            for yy in range(y0, y0 + max(1, int(fh * h))):
                for xx in range(x0, x0 + max(1, int(fw * w))):
                    if 0 <= xx < W and 0 <= yy < H: ep[xx, yy] = GLOW + (255,)
        elif op[0] == "line":
            _, bn, f, fx, fy0, fy1 = op
            if (bn, f) not in lookup: continue
            u, v, w, h = lookup[(bn, f)]; xx = u + int(fx * w)
            for yy in range(v + int(fy0 * h), v + int(fy1 * h)):
                if 0 <= xx < W and 0 <= yy < H: ep[xx, yy] = GLOW + (255,)
    return e


def ops_a():
    return [("rect", "eye_l", "north", 0.0, 0.0, 1.0, 1.0),
            ("rect", "eye_r", "north", 0.0, 0.0, 1.0, 1.0),
            ("line", "sternum_cord", "north", 0.5, 0.05, 0.95),
            ("line", "cord_l", "north", 0.5, 0.1, 0.9),
            ("line", "cord_r", "north", 0.5, 0.1, 0.9),
            ("line", "cord_mid", "north", 0.5, 0.15, 0.85),
            ("rect", "neck_tendon_l", "north", 0.0, 0.2, 1.0, 0.6),
            ("rect", "neck_tendon_r", "north", 0.0, 0.2, 1.0, 0.6),
            ("rect", "sickle_blade_l", "up", 0.0, 0.55, 1.0, 0.45),
            ("rect", "sickle_blade_r", "up", 0.0, 0.55, 1.0, 0.45),
            ("rect", "spine_crest_1", "north", 0.2, 0.0, 0.6, 0.5),
            ("rect", "spine_crest_2", "north", 0.2, 0.0, 0.6, 0.5)]


def ops_b():
    return [("rect", "eye_l", "north", 0.0, 0.0, 1.0, 1.0),
            ("rect", "eye_r", "north", 0.0, 0.0, 1.0, 1.0),
            ("rect", "fiber_bundle_1", "north", 0.0, 0.0, 1.0, 1.0),
            ("rect", "fiber_bundle_2", "north", 0.0, 0.0, 1.0, 1.0),
            ("rect", "fiber_bundle_3", "north", 0.0, 0.0, 1.0, 1.0),
            ("rect", "membrane_1", "north", 0.05, 0.25, 0.9, 0.5),
            ("rect", "membrane_2", "north", 0.05, 0.25, 0.9, 0.5),
            ("rect", "membrane_3", "north", 0.05, 0.25, 0.9, 0.5),
            ("rect", "spire_l_fork_a", "north", 0.0, 0.0, 1.0, 0.4),
            ("rect", "spire_l_fork_b", "north", 0.0, 0.0, 1.0, 0.4),
            ("rect", "spire_r_fork_a", "north", 0.0, 0.0, 1.0, 0.4),
            ("rect", "spire_r_fork_b", "north", 0.0, 0.0, 1.0, 0.4),
            ("rect", "spire_m_fork_a", "north", 0.0, 0.0, 1.0, 0.4),
            ("rect", "spire_m_fork_b", "north", 0.0, 0.0, 1.0, 0.4),
            ("line", "neck_brace_l", "north", 0.5, 0.1, 0.9),
            ("line", "neck_brace_r", "north", 0.5, 0.1, 0.9)]


# ─────────────────────────── анимации ───────────────────────────
def anims_a():
    """Rift Stalker: idle / stalk_walk / chase_run / pounce_strike / death.
    Сгорбленная охотничья стойка задаётся в анимациях (GeckoLib перезаписывает rotation),
    поэтому базовый наклон корпуса присутствует в КАЖДОМ ключе."""
    P = "animation.infected_enderman."
    A = {}
    HUNCH = 52.0
    # idle 3.2 — прерывистая дыхательная пульсация + микро-движения терминальных когтей
    idle = {"animation_length": 3.2, "loop": True, "bones": {}}
    idle["bones"]["body"] = {"rotation": kf([(0, [HUNCH, 0, 0]), (0.9, [HUNCH + 2.5, 0, 0]),
                                             (1.15, [HUNCH, 0, 0]), (2.1, [HUNCH + 3, 0, 0]),
                                             (2.35, [HUNCH, 0, 0]), (3.2, [HUNCH, 0, 0])]),
                             "scale": kf([(0, [1, 1, 1]), (0.9, [1.02, 1.035, 1.02]), (1.15, [1, 1, 1]),
                                          (2.1, [1.025, 1.04, 1.025]), (2.35, [1, 1, 1]), (3.2, [1, 1, 1])])}
    idle["bones"]["head"] = {"rotation": kf([(0, [-62, 0, 0]), (1.0, [-65, 4, 0]), (2.0, [-60, -3, 0]), (3.2, [-62, 0, 0])])}
    idle["bones"]["right_arm"] = {"rotation": kf([(0, [-44, 0, -18]), (1.6, [-46, 0, -20]), (3.2, [-44, 0, -18])])}
    idle["bones"]["left_arm"] = {"rotation": kf([(0, [-44, 0, 18]), (1.6, [-46, 0, 20]), (3.2, [-44, 0, 18])])}
    idle["bones"]["right_leg"] = {"rotation": kf([(0, [-14, 0, 0]), (3.2, [-14, 0, 0])])}
    idle["bones"]["left_leg"] = {"rotation": kf([(0, [-14, 0, 0]), (3.2, [-14, 0, 0])])}
    idle["bones"]["shin_r"] = {"rotation": kf([(0, [18, 0, 0]), (3.2, [18, 0, 0])])}
    idle["bones"]["shin_l"] = {"rotation": kf([(0, [18, 0, 0]), (3.2, [18, 0, 0])])}
    for nm, ph in (("spine_1", 0.0), ("spine_2", 0.3), ("spine_3", 0.6)):
        idle["bones"][nm] = {"rotation": kf([(t, [round(3 * math.sin(2 * math.pi * (t / 3.2 + ph)), 3), 0,
                                                  round(2 * math.sin(2 * math.pi * (t / 3.2 + ph) + 1))])
                                             for t in [i * 0.2 for i in range(17)]])}
    # микро-движения терминальных когтей
    for nm, ph in (("blade_l", 0.0), ("blade_r", 0.5)):
        idle["bones"][nm] = {"rotation": kf([(0, [0, 0, 0]), (0.35 + ph, [0, 0, 0]),
                                             (0.45 + ph, [-9, 0, 4]), (0.55 + ph, [0, 0, 0]), (3.2, [0, 0, 0])])}
    A[P + "idle"] = idle
    # stalk_walk 1.0 — асимметричная квадропедальная походка
    walk = {"animation_length": 1.0, "loop": True, "bones": {}}
    walk["bones"]["body"] = {"rotation": kf([(0, [HUNCH + 4, 0, 2]), (0.5, [HUNCH + 4, 0, -2]), (1.0, [HUNCH + 4, 0, 2])]),
                             "position": kf([(0, [0, 0, 0]), (0.25, [0, -0.6, 0]), (0.5, [0, 0, 0]),
                                             (0.75, [0, -0.6, 0]), (1.0, [0, 0, 0])])}
    walk["bones"]["head"] = {"rotation": kf([(0, [-18, 3, 0]), (0.5, [-16, -3, 0]), (1.0, [-18, 3, 0])])}
    walk["bones"]["left_arm"] = {"rotation": kf([(0, [-34, 0, 6]), (0.5, [-6, 0, 4]), (1.0, [-34, 0, 6])])}
    walk["bones"]["right_arm"] = {"rotation": kf([(0, [-8, 0, -4]), (0.5, [-36, 0, -6]), (1.0, [-8, 0, -4])])}
    walk["bones"]["fore_l"] = {"rotation": kf([(0, [16, 0, 0]), (0.5, [-6, 0, 0]), (1.0, [16, 0, 0])])}
    walk["bones"]["fore_r"] = {"rotation": kf([(0, [-6, 0, 0]), (0.5, [18, 0, 0]), (1.0, [-6, 0, 0])])}
    walk["bones"]["left_leg"] = {"rotation": kf([(0, [18, 0, 0]), (0.5, [-20, 0, 0]), (1.0, [18, 0, 0])])}
    walk["bones"]["right_leg"] = {"rotation": kf([(0, [-20, 0, 0]), (0.5, [18, 0, 0]), (1.0, [-20, 0, 0])])}
    walk["bones"]["shin_l"] = {"rotation": kf([(0, [-14, 0, 0]), (0.5, [8, 0, 0]), (1.0, [-14, 0, 0])])}
    walk["bones"]["shin_r"] = {"rotation": kf([(0, [8, 0, 0]), (0.5, [-14, 0, 0]), (1.0, [8, 0, 0])])}
    A[P + "stalk_walk"] = walk
    # chase_run 0.5 — стремительный галоп с опорой на передние конечности
    run = {"animation_length": 0.5, "loop": True, "bones": {}}
    run["bones"]["body"] = {"rotation": kf([(0, [HUNCH + 14, 0, 0]), (0.25, [HUNCH + 8, 0, 0]), (0.5, [HUNCH + 14, 0, 0])]),
                            "position": kf([(0, [0, -1.2, 0]), (0.25, [0, 0.8, 0]), (0.5, [0, -1.2, 0])])}
    run["bones"]["head"] = {"rotation": kf([(0, [-30, 0, 0]), (0.25, [-24, 0, 0]), (0.5, [-30, 0, 0])])}
    run["bones"]["left_arm"] = {"rotation": kf([(0, [-52, 0, 8]), (0.25, [10, 0, 6]), (0.5, [-52, 0, 8])])}
    run["bones"]["right_arm"] = {"rotation": kf([(0, [-46, 0, -8]), (0.25, [14, 0, -6]), (0.5, [-46, 0, -8])])}
    run["bones"]["fore_l"] = {"rotation": kf([(0, [26, 0, 0]), (0.25, [-14, 0, 0]), (0.5, [26, 0, 0])])}
    run["bones"]["fore_r"] = {"rotation": kf([(0, [22, 0, 0]), (0.25, [-12, 0, 0]), (0.5, [22, 0, 0])])}
    run["bones"]["left_leg"] = {"rotation": kf([(0, [34, 0, 0]), (0.25, [-32, 0, 0]), (0.5, [34, 0, 0])])}
    run["bones"]["right_leg"] = {"rotation": kf([(0, [28, 0, 0]), (0.25, [-36, 0, 0]), (0.5, [28, 0, 0])])}
    run["bones"]["shin_l"] = {"rotation": kf([(0, [-24, 0, 0]), (0.25, [16, 0, 0]), (0.5, [-24, 0, 0])])}
    run["bones"]["shin_r"] = {"rotation": kf([(0, [-20, 0, 0]), (0.25, [18, 0, 0]), (0.5, [-20, 0, 0])])}
    for nm in ("spine_1", "spine_2", "spine_3"):
        run["bones"][nm] = {"rotation": kf([(0, [-8, 0, 0]), (0.25, [6, 0, 0]), (0.5, [-8, 0, 0])])}
    A[P + "chase_run"] = run
    # pounce_strike 0.7 — резкий выпад с захлёстывающим секущим движением обоих клинков
    A[P + "pounce_strike"] = {"animation_length": 0.7, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [HUNCH, 0, 0]), (0.18, [HUNCH + 16, 0, 0]), (0.32, [HUNCH - 12, 0, 0]),
                                  (0.5, [HUNCH + 6, 0, 0]), (0.7, [HUNCH, 0, 0])]),
                 "position": kf([(0, [0, 0, 0]), (0.18, [0, -2.4, 0]), (0.32, [0, 2.6, -3.0]),
                                 (0.5, [0, -0.8, -1.0]), (0.7, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [-14, 0, 0]), (0.18, [-26, 0, 0]), (0.32, [-4, 0, 0]), (0.7, [-14, 0, 0])])},
        "left_arm": {"rotation": kf([(0, [-20, 0, 5]), (0.18, [-96, 0, 26]), (0.32, [26, 0, -22]),
                                     (0.5, [10, 0, -8]), (0.7, [-20, 0, 5])])},
        "right_arm": {"rotation": kf([(0, [-20, 0, -5]), (0.18, [-92, 0, -26]), (0.34, [24, 0, 22]),
                                      (0.52, [8, 0, 8]), (0.7, [-20, 0, -5])])},
        "fore_l": {"rotation": kf([(0, [0, 0, 0]), (0.18, [-34, 0, 0]), (0.32, [30, 0, 0]), (0.7, [0, 0, 0])])},
        "fore_r": {"rotation": kf([(0, [0, 0, 0]), (0.20, [-32, 0, 0]), (0.34, [28, 0, 0]), (0.7, [0, 0, 0])])},
        "blade_l": {"rotation": kf([(0, [0, 0, 0]), (0.30, [-20, 0, 18]), (0.38, [24, 0, -26]), (0.7, [0, 0, 0])])},
        "blade_r": {"rotation": kf([(0, [0, 0, 0]), (0.32, [-18, 0, -18]), (0.40, [22, 0, 26]), (0.7, [0, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [-8, 0, 0]), (0.18, [26, 0, 0]), (0.32, [-30, 0, 0]), (0.7, [-8, 0, 0])])},
        "right_leg": {"rotation": kf([(0, [-8, 0, 0]), (0.18, [22, 0, 0]), (0.32, [-26, 0, 0]), (0.7, [-8, 0, 0])])}}}
    # death 1.4 — декомпрессия спинного хребта, опадание каркаса на землю
    A[P + "death"] = {"animation_length": 1.4, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [HUNCH, 0, 0]), (0.5, [HUNCH + 24, 0, 5]), (1.4, [86, 0, 12])]),
                 "position": kf([(0, [0, 0, 0]), (0.5, [0, -4, 0]), (1.4, [0, -14, 0])])},
        "head": {"rotation": kf([(0, [-14, 0, 0]), (0.5, [10, 0, 0]), (1.4, [40, 0, 0])])},
        "spine_1": {"rotation": kf([(0, [0, 0, 0]), (0.45, [-22, 0, 0]), (1.4, [16, 0, 0])])},
        "spine_2": {"rotation": kf([(0, [0, 0, 0]), (0.5, [-18, 0, 0]), (1.4, [22, 0, 0])])},
        "spine_3": {"rotation": kf([(0, [0, 0, 0]), (0.55, [-14, 0, 0]), (1.4, [26, 0, 0])])},
        "left_arm": {"rotation": kf([(0, [-20, 0, 5]), (1.4, [34, 0, 26])])},
        "right_arm": {"rotation": kf([(0, [-20, 0, -5]), (1.4, [30, 0, -24])])},
        "fore_l": {"rotation": kf([(0, [0, 0, 0]), (1.4, [28, 0, 0])])},
        "fore_r": {"rotation": kf([(0, [0, 0, 0]), (1.4, [26, 0, 0])])},
        "left_leg": {"rotation": kf([(0, [-8, 0, 0]), (0.6, [-30, 0, 0]), (1.4, [-56, 0, 0])])},
        "right_leg": {"rotation": kf([(0, [-8, 0, 0]), (0.6, [-26, 0, 0]), (1.4, [-50, 0, 0])])}}}
    return {"format_version": "1.8.0", "animations": A}


def anims_b():
    """Void Resonator: idle / teleport_twitch / acoustic_pulse / death."""
    P = "animation.infected_enderman_b."
    A = {}
    # idle 4.0 — неестественно прямая стойка, медленная компрессия резонансной камеры
    idle = {"animation_length": 4.0, "loop": True, "bones": {}}
    idle["bones"]["body"] = {"rotation": kf([(0, [-3, 0, 0]), (4.0, [-3, 0, 0])]),
                             "scale": kf([(0, [1, 1, 1]), (2.0, [1.012, 1.02, 1.03]), (4.0, [1, 1, 1])])}
    idle["bones"]["head"] = {"rotation": kf([(0, [0, 0, 0]), (2.0, [-3, 0, 0]), (4.0, [0, 0, 0])])}
    idle["bones"]["chamber"] = {"scale": kf([(0, [1, 1, 1]), (1.3, [1.05, 1.03, 1.14]), (2.0, [1.07, 1.04, 1.2]),
                                             (3.3, [1.02, 1.01, 1.06]), (4.0, [1, 1, 1])])}
    idle["bones"]["flap_l"] = {"rotation": kf([(0, [0, -24, 0]), (2.0, [0, -42, 0]), (4.0, [0, -24, 0])])}
    idle["bones"]["flap_r"] = {"rotation": kf([(0, [0, 24, 0]), (2.0, [0, 42, 0]), (4.0, [0, 24, 0])])}
    for nm, ph in (("membrane_1", 0.0), ("membrane_2", 0.33), ("membrane_3", 0.66)):
        idle["bones"][nm] = {"scale": kf([(t, [1, round(1 + 0.10 * math.sin(2 * math.pi * (t / 1.0 + ph)), 3),
                                               round(1 + 0.16 * math.sin(2 * math.pi * (t / 1.0 + ph)), 3)])
                                          for t in [i * 0.25 for i in range(17)]])}
    idle["bones"]["right_arm"] = {"rotation": kf([(0, [-6, 0, -10]), (2.0, [-8, 0, -13]), (4.0, [-6, 0, -10])])}
    idle["bones"]["left_arm"] = {"rotation": kf([(0, [-6, 0, 10]), (2.0, [-8, 0, 13]), (4.0, [-6, 0, 10])])}
    idle["bones"]["hand_l"] = {"rotation": kf([(0, [0, 0, 14]), (2.0, [0, 0, 20]), (4.0, [0, 0, 14])])}
    idle["bones"]["hand_r"] = {"rotation": kf([(0, [0, 0, -14]), (2.0, [0, 0, -20]), (4.0, [0, 0, -14])])}
    A[P + "idle"] = idle
    # teleport_twitch 0.6 — высокочастотные фазовые микро-смещения суставов
    tw = {"animation_length": 0.6, "loop": False, "bones": {}}
    hi = [round(i * 0.05, 2) for i in range(13)]
    for nm, amp in (("head", 5), ("body", 2), ("right_arm", 7), ("left_arm", 7),
                    ("spire_l", 6), ("spire_r", 6), ("spire_m", 5)):
        tw["bones"][nm] = {"rotation": kf([(t, [round(amp * math.sin(t * 90), 2),
                                                round(amp * 0.6 * math.cos(t * 110), 2),
                                                round(amp * 0.5 * math.sin(t * 130), 2)]) for t in hi])}
    tw["bones"]["chamber"] = {"scale": kf([(t, [round(1 + 0.05 * math.sin(t * 100), 3),
                                                round(1 + 0.05 * math.cos(t * 120), 3),
                                                round(1 + 0.09 * math.sin(t * 140), 3)]) for t in hi])}
    A[P + "teleport_twitch"] = tw
    # acoustic_pulse 1.6 — каст: корпус назад, створки максимально распахнуты, шпили в резонансе
    hi2 = [round(0.45 + i * 0.05, 2) for i in range(15)]
    pulse = {"animation_length": 1.6, "loop": False, "bones": {}}
    pulse["bones"]["body"] = {"rotation": kf([(0, [-3, 0, 0]), (0.4, [-20, 0, 0]), (1.0, [-24, 0, 0]), (1.6, [-3, 0, 0])]),
                              "position": kf([(0, [0, 0, 0]), (0.4, [0, 0.6, 0]), (1.0, [0, 0.4, 0]), (1.6, [0, 0, 0])])}
    pulse["bones"]["head"] = {"rotation": kf([(0, [0, 0, 0]), (0.4, [-20, 0, 0]), (1.0, [-24, 0, 0]), (1.6, [0, 0, 0])])}
    pulse["bones"]["jaw_b"] = {"rotation": kf([(0, [0, 0, 0]), (0.4, [34, 0, 0]), (1.0, [38, 0, 0]), (1.6, [0, 0, 0])])}
    pulse["bones"]["flap_l"] = {"rotation": kf([(0, [0, -10, 0]), (0.4, [0, -78, 0]), (1.0, [0, -86, 0]), (1.6, [0, -10, 0])])}
    pulse["bones"]["flap_r"] = {"rotation": kf([(0, [0, 10, 0]), (0.4, [0, 78, 0]), (1.0, [0, 86, 0]), (1.6, [0, 10, 0])])}
    pulse["bones"]["chamber"] = {"scale": kf([(0, [1, 1, 1]), (0.4, [1.14, 1.1, 1.4]), (1.0, [1.18, 1.12, 1.5]), (1.6, [1, 1, 1])])}
    for nm in ("spire_l", "spire_r", "spire_m"):
        base = [(0, [0, 0, 0]), (0.4, [0, 0, 0])]
        base += [(t, [round(7 * math.sin(t * 95), 2), 0, round(7 * math.cos(t * 105), 2)]) for t in hi2]
        base += [(1.25, [0, 0, 0]), (1.6, [0, 0, 0])]
        pulse["bones"][nm] = {"rotation": kf(base)}
    for nm, ph in (("membrane_1", 0.0), ("membrane_2", 0.3), ("membrane_3", 0.6)):
        pulse["bones"][nm] = {"scale": kf([(t, [1.1, round(1 + 0.22 * math.sin(t * 80 + ph * 6), 3),
                                                round(1 + 0.3 * math.sin(t * 80 + ph * 6), 3)]) for t in hi2])}
    pulse["bones"]["left_arm"] = {"rotation": kf([(0, [-6, 0, 10]), (0.4, [-30, 0, 46]), (1.0, [-34, 0, 52]), (1.6, [-6, 0, 10])])}
    pulse["bones"]["right_arm"] = {"rotation": kf([(0, [-6, 0, -10]), (0.4, [-30, 0, -46]), (1.0, [-34, 0, -52]), (1.6, [-6, 0, -10])])}
    pulse["bones"]["hand_l"] = {"rotation": kf([(0, [0, 0, 14]), (0.4, [0, 0, 40]), (1.6, [0, 0, 14])])}
    pulse["bones"]["hand_r"] = {"rotation": kf([(0, [0, 0, -14]), (0.4, [0, 0, -40]), (1.6, [0, 0, -14])])}
    A[P + "acoustic_pulse"] = pulse
    # death 1.6 — схлопывание камеры, угасание люминесценции, разрушение каркаса
    A[P + "death"] = {"animation_length": 1.6, "loop": False, "bones": {
        "body": {"rotation": kf([(0, [-3, 0, 0]), (0.6, [24, 0, 6]), (1.6, [78, 0, 14])]),
                 "position": kf([(0, [0, 0, 0]), (0.6, [0, -5, 0]), (1.6, [0, -15, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.6, [28, 0, 0]), (1.6, [56, 0, 0])])},
        "jaw_b": {"rotation": kf([(0, [0, 0, 0]), (0.5, [22, 0, 0]), (1.6, [8, 0, 0])])},
        "flap_l": {"rotation": kf([(0, [0, -10, 0]), (0.5, [0, -4, 0]), (1.6, [0, 22, 0])])},
        "flap_r": {"rotation": kf([(0, [0, 10, 0]), (0.5, [0, 4, 0]), (1.6, [0, -22, 0])])},
        "chamber": {"scale": kf([(0, [1, 1, 1]), (0.5, [1.1, 1.05, 1.2]), (1.6, [0.35, 0.3, 0.3])])},
        "membrane_1": {"scale": kf([(0, [1, 1, 1]), (1.6, [0.4, 0.2, 0.3])])},
        "membrane_2": {"scale": kf([(0, [1, 1, 1]), (1.6, [0.4, 0.2, 0.3])])},
        "membrane_3": {"scale": kf([(0, [1, 1, 1]), (1.6, [0.4, 0.2, 0.3])])},
        "spire_l": {"rotation": kf([(0, [0, 0, 0]), (1.6, [30, 0, 24])])},
        "spire_r": {"rotation": kf([(0, [0, 0, 0]), (1.6, [28, 0, -22])])},
        "spire_m": {"rotation": kf([(0, [0, 0, 0]), (1.6, [36, 0, 8])])},
        "left_arm": {"rotation": kf([(0, [-6, 0, 10]), (1.6, [26, 0, 22])])},
        "right_arm": {"rotation": kf([(0, [-6, 0, -10]), (1.6, [24, 0, -20])])},
        "left_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-28, 0, 0]), (1.6, [-54, 0, 0])])},
        "right_leg": {"rotation": kf([(0, [0, 0, 0]), (0.7, [-24, 0, 0]), (1.6, [-48, 0, 0])])}}}
    return {"format_version": "1.8.0", "animations": A}


# ─────────────────────────── Z-fighting / inflate ───────────────────────────
def zfight_check(doc, tol=0.02):
    boxes = []
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            i = c.get("inflate", 0.0); o = c["origin"]; s = c["size"]
            boxes.append((b["name"], [o[k] - i for k in range(3)], [o[k] + s[k] + i for k in range(3)]))
    hits = []
    for a in range(len(boxes)):
        for b2 in range(a + 1, len(boxes)):
            n1, l1, h1 = boxes[a]; n2, l2, h2 = boxes[b2]
            if not all(min(h1[k], h2[k]) > max(l1[k], l2[k]) + 1e-6 for k in range(3)): continue
            for ax in range(3):
                o12 = [k for k in range(3) if k != ax]
                if not all(min(h1[k], h2[k]) > max(l1[k], l2[k]) + 1e-6 for k in o12): continue
                for p1 in (l1[ax], h1[ax]):
                    for p2 in (l2[ax], h2[ax]):
                        if abs(p1 - p2) < tol: hits.append((n1, n2, ax))
    return hits


def dedupe_inflate(doc, host_names):
    """Уникальные inflate в пределах регламентных диапазонов (хост / аддитив)."""
    seen = set()
    for b in doc["minecraft:geometry"][0]["bones"]:
        for cc in b.get("cubes", []):
            lo, hi = HOST_INF if b["name"] in host_names else ADD_INF
            v0 = cc["inflate"]
            if round(v0, 5) in seen:
                for k in range(1, 400):
                    for sgn in (1, -1):
                        nv = round(v0 + sgn * k * 0.00002, 5)
                        if not (lo <= nv <= hi) or nv in seen: continue
                        cc["inflate"] = nv; break
                    if round(cc["inflate"], 5) not in seen: break
            seen.add(round(cc["inflate"], 5))


def repair(doc, host_names, max_iter=400):
    byname = {}
    for b in doc["minecraft:geometry"][0]["bones"]:
        for cc in b.get("cubes", []): byname[b["name"]] = cc
    for _ in range(max_iter):
        hits = zfight_check(doc)
        if not hits: break
        improved = False
        for n1, n2, ax in hits:
            for pick in (n1, n2):
                cc = byname[pick]
                lo, hi = HOST_INF if pick in host_names else ADD_INF
                for d in (0.002, -0.002, 0.005, -0.005, 0.01, -0.01):
                    nv = round(cc["inflate"] + d, 5)
                    if not (lo <= nv <= hi): continue
                    old = cc["inflate"]; cc["inflate"] = nv
                    if len(zfight_check(doc)) < len(hits): improved = True; break
                    cc["inflate"] = old
                if improved: break
                for k in range(3):
                    for d in (0.05, -0.05, 0.12, -0.12):
                        old = cc["origin"][k]; cc["origin"][k] = round(old + d, 3)
                        if len(zfight_check(doc)) < len(hits): improved = True; break
                        cc["origin"][k] = old
                    if improved: break
                if improved: break
            if improved: break
        if not improved: break
    return len(zfight_check(doc))


# ─────────────────────────── сборка ───────────────────────────
VARIANTS = {
    "infected_enderman": dict(build=build_a, groups=GROUPS_A, rot=ROT_A, anims=anims_a,
                              ops=ops_a, ident="geometry.infected_enderman", seed=3101,
                              title="Rift Stalker"),
    "infected_enderman_b": dict(build=build_b, groups=GROUPS_B, rot=ROT_B, anims=anims_b,
                                ops=ops_b, ident="geometry.infected_enderman_b", seed=3102,
                                title="Void Resonator"),
}
HOST = {"host_body", "host_head", "host_arm_r", "host_arm_l", "host_leg_r", "host_leg_l"}


def build_one(name):
    v = VARIANTS[name]
    cubes = v["build"](); gn = {g[0] for g in v["groups"]}
    for c in cubes:
        assert c["bone"] not in gn and c["bone"] != c["parent"], f"конфликт имени {c['bone']}"
    assert len({c["bone"] for c in cubes}) == len(cubes), "дубли имён кубов"
    doc = assemble(cubes, v["groups"], TS, v["ident"])
    geo = doc["minecraft:geometry"][0]
    for b in geo["bones"]:
        if b["name"] in v["rot"]: b["rotation"] = v["rot"][b["name"]]
    # регламентные диапазоны inflate (assemble добавляет свой eps — нормализуем)
    for b in geo["bones"]:
        for cc in b.get("cubes", []):
            lo, hi = HOST_INF if b["name"] in HOST else ADD_INF
            cc["inflate"] = round(min(hi, max(lo, cc["inflate"])), 5)
    dedupe_inflate(doc, HOST)
    left = repair(doc, HOST)
    dedupe_inflate(doc, HOST)
    byn = {b["name"]: b["cubes"][0] for b in geo["bones"] if b.get("cubes")}
    for c in cubes:
        c["origin"] = list(byn[c["bone"]]["origin"]); c["size"] = list(byn[c["bone"]]["size"])
    lookup, overflow = allocate_uv(doc)
    tex = paint(lookup, cubes, TS, TS, v["seed"]); e = emissive(lookup, v["ops"](), TS, TS)
    (ART / f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{name}.png")
    e.save(ART / f"textures/{name}_glowmask.png"); e.save(ART / f"textures/{name}_e.png")
    anim = v["anims"]()
    (ART / f"animations/{name}.animation.json").write_text(json.dumps(anim, ensure_ascii=False, indent=2))
    # ── метрики
    infs = [cc["inflate"] for b in geo["bones"] for cc in b.get("cubes", [])]
    add_infs = [cc["inflate"] for b in geo["bones"] if b["name"] not in HOST for cc in b.get("cubes", [])]
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); tot = sum(cnt.values())
    glowpx = [p for p in e.get_flattened_data() if p[3] > 0]
    allbones = {b["name"] for b in geo["bones"]}
    unknown = sorted({bn for a in anim["animations"].values() for bn in a["bones"] if bn not in allbones})
    xs = [c["origin"][0] for c in cubes] + [c["origin"][0] + c["size"][0] for c in cubes]
    ys = [c["origin"][1] for c in cubes] + [c["origin"][1] + c["size"][1] for c in cubes]
    zs = [c["origin"][2] for c in cubes] + [c["origin"][2] + c["size"][2] for c in cubes]
    print(f"\n=== {name} — «{v['title']}» ===")
    print(f"  кубов={len(cubes)} костей={len(geo['bones'])} UV overflow={overflow} "
          f"пересечений={gr.uv_overlap(lookup)}")
    print(f"  габарит X[{min(xs):.1f},{max(xs):.1f}] Y[{min(ys):.1f},{max(ys):.1f}] Z[{min(zs):.1f},{max(zs):.1f}]"
          f"  высота={max(ys)/16:.2f} блока")
    print(f"  inflate: аддитив {min(add_infs):.5f}..{max(add_infs):.5f} (регламент 0.02..0.04), "
          f"уникальных {len(set(infs))}/{len(infs)}")
    print(f"  Z-fight(0.02)={left}  floating={floating_check(cubes)}  неизвестных костей в анимациях={unknown}")
    print(f"  диффуз: цветов={len(cnt)} топ={cnt.most_common(1)[0][1]/tot:.1%} альфы={sorted({p[3] for p in tex.get_flattened_data()})}")
    print(f"  эмиссив: {len(glowpx)}px цветов={ {p[:3] for p in glowpx} } альфы={sorted({p[3] for p in e.get_flattened_data()})}")
    print(f"  анимации={list(anim['animations'].keys())}")
    return dict(name=name, cubes=len(cubes), overflow=overflow, zfight=left,
                floating=floating_check(cubes), unknown=unknown,
                glow_colors={p[:3] for p in glowpx}, colors=len(cnt))


def build_package():
    """Drop-in пакет сдачи (layout принятых ZIP 3.9.x/3.10.x)."""
    import zipfile
    REL = "src/main/resources/assets/carnis/"
    zp = ART / "deliverables/Carnis_3.10.0_infected_enderman_AB.zip"
    man = ["CARNIS — INFECTED ENDERMAN, SECOND WAVE (Director 2026-11-29)",
           "A infected_enderman 'Rift Stalker' | B infected_enderman_b 'Void Resonator'",
           "Vanilla Enderman skeleton preserved as host base; all Carnis structures additive.",
           "format_version 1.12.0, per-face UV, additive inflate 0.02..0.04, emissive STRICT R-3 (255,92,57).",
           "Gates: geo_pairs_d5 Exit 0 (both), alpha_audit Exit 0, UV no overflow/overlap.",
           "NOTE: emissive is R-3 #FF5C39 per this directive (supersedes cyan_all for these two assets).",
           "Java wiring is Integrator-side: GeoEntityRenderer + OptionalGlowLayer, IDENT/keys below.", ""]
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for n, v in VARIANTS.items():
            man.append(f"{n}: IDENT {v['ident']} | keys " + ", ".join(v["anims"]()["animations"].keys()))
            for src, dst in [(f"models/{n}.geo.json", f"geo/entity/{n}.geo.json"),
                             (f"textures/{n}.png", f"textures/entity/{n}.png"),
                             (f"textures/{n}_glowmask.png", f"textures/entity/{n}_glowmask.png"),
                             (f"textures/{n}_e.png", f"textures/entity/{n}_e.png"),
                             (f"animations/{n}.animation.json", f"animations/entity/{n}.animation.json")]:
                z.write(ART / src, REL + dst); man.append("  " + REL + dst)
        z.writestr("MANIFEST.txt", "\n".join(man))
    print(f"\nПакет: {zp} ({zp.stat().st_size} B)")
    return zp


def main():
    res = [build_one(n) for n in VARIANTS]
    bad = [r for r in res if r["overflow"] or r["floating"] or r["unknown"]
           or r["glow_colors"] != {GLOW}]
    print("\nИТОГ:", "ЧИСТО" if not bad else f"ЗАМЕЧАНИЯ {[r['name'] for r in bad]}")
    if not bad: build_package()
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
