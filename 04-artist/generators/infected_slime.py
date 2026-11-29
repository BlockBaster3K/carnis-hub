#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""INFECTED SLIME — вторая волна, аморфные организмы. Варианты A и B.

Директор: выразительность на контрасте ПОЛУПРОЗРАЧНОЙ внешней оболочки
(цитоплазматический матрикс) и сложного висцерального ядра внутри, прорывающегося
сквозь мембрану наружу. Лимит кубов не ограничен.

  A `infected_slime`   «Ocular Gazer»  — сенсорно-псионический ретранслятор
  B `infected_slime_b` «Caustic Polyp» — зональный химический деструктор

ВАНИЛЬНЫЙ КАРКАС (1.20.1 SlimeModel.java, снят через git-blob API):
  createOuterBodyLayer: addBox(-4, 16, -4, 8, 8, 8)      → Bedrock [-4,0,-4] 8³
  createInnerBodyLayer: addBox(-3, 17, -3, 6, 6, 6)      → Bedrock [-3,1,-3] 6³
  right_eye [-3.25,4,-3.5] 2³ | left_eye [1.25,4,-3.5] 2³ | mouth [0,2,-3.5] 1³
  Пересчёт Y_b = 24 − Y_java. SlimeRenderer масштабирует по размеру слизня.
  Здесь кокон 16³ (= 2× ваниль, габарит слизня размера 2, 1 блок) — удвоение даёт
  разрешение под анатомию ядра; кубическая форма сохранена. Для размера 1 — scale 0.5.

КЛЮЧЕВОЕ АРХИТЕКТУРНОЕ РЕШЕНИЕ — КОКОН ПОЛЫЙ, ИЗ 6 ПАНЕЛЕЙ.
  Гейт Д5 (`geo_pairs_d5.py`) считает «мёртвым» любой куб, целиком лежащий внутри
  ДРУГОГО куба. Сплошной куб-оболочка сделал бы мёртвым ВСЁ висцеральное ядро —
  то есть буквально всю выразительность, которую просит Директор. Поэтому мембрана
  собрана из шести тонких панелей: ядро лежит в полости и не вложено ни в одну
  панель. Это и физически честно (мембрана — оболочка, а не брусок).
  Внешние плоскости панелей РАЗНЕСЕНЫ (−8.12 / −8.06 / −8.00 / −7.94 / −7.88 / −7.82),
  стыки ВНАХЛЁСТКУ. Это разом решает три вещи:
    · нет двух копланарных внешних граней → нет «ВИДИМЫХ» пар Д5;
    · панели перекрываются → нет floating-кубов;
    · кокон слегка неровный → живое желе, а не идеальный куб.
  Внутренние плоскости Y (0.6 / 15.4) общие у боковых панелей, но эти пары Д5
  классифицирует как «скрыта» — их целиком закрывают верхняя/нижняя панели.

ПРОЗРАЧНОСТЬ И СТАНДАРТ АЛЬФЫ.
  Директор требует Translucent/Alpha Blend для кокона и Opaque для ядра.
  Ванильный SlimeOuterLayer и сам рисуется через RenderType.entityTranslucent,
  так что полупрозрачная мембрана — родное поведение слизня, а не отсебятина.
  Это ЛОКАЛЬНОЕ исключение из проектного стандарта «альфа строго 0/255»:
  у панелей альфа полутоновая, у всего ядра — строго 255. Исключение зафиксировано
  в отчёте; дополнительно генерируется *_binary.png (дизеринг 0/255) как совместимый
  запасной вариант, если Ревизор настоит на стандарте.

ЭМИССИВ — строго Р-3 #FF5C39 (255,92,57): зрачок, сетчатка, синапсы усиков (A);
активные зоны каустических пустул и жерл (B).
"""
from __future__ import annotations
import json, math, sys, random, zipfile
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
import flesh_palette as F
from master_overhaul_step1_rev2 import assemble, allocate_uv, floating_check, kf

TS = 128
GLOW = (255, 92, 57)            # Р-3 #FF5C39 — единственный цвет эмиссива
GEL_ALPHA = 104                 # полупрозрачный био-гель (вариант A)
MURK_ALPHA = 142                # мутный субстрат с микротрещинами (вариант B)
HOST_INF = (0.001, 0.009)       # мембрана = хост-форма
ADD_INF = (0.02, 0.04)          # внутренние структуры Carnis — аддитивный регламент

F.RAMPS["gel"] = [(0.00, (16, 42, 38)), (0.30, (44, 92, 82)), (0.58, (86, 150, 132)),
                  (0.80, (124, 186, 164)), (1.00, (168, 222, 200))]
F.RAMPS["murk"] = [(0.00, (28, 32, 16)), (0.30, (66, 74, 32)), (0.58, (104, 112, 48)),
                   (0.80, (140, 148, 70)), (1.00, (176, 184, 104))]
F.RAMPS["sclera"] = [(0.00, (122, 124, 132)), (0.32, (176, 178, 186)), (0.62, (214, 216, 224)),
                     (0.84, (234, 236, 242)), (1.00, (248, 249, 252))]
F.RAMPS["iris"] = [(0.00, (48, 14, 12)), (0.28, (106, 36, 24)), (0.55, (168, 64, 36)),
                   (0.78, (212, 110, 58)), (1.00, (244, 168, 96))]
F.RAMPS["pupil"] = [(0.00, (6, 3, 5)), (0.40, (22, 8, 9)), (0.72, (46, 14, 13)),
                    (1.00, (78, 24, 18))]
F.RAMPS["retina"] = [(0.00, (86, 24, 16)), (0.32, (140, 48, 30)), (0.60, (190, 74, 44)),
                     (0.82, (224, 112, 70)), (1.00, (250, 156, 110))]
F.RAMPS["nerve"] = [(0.00, (54, 24, 20)), (0.28, (108, 50, 40)), (0.55, (172, 92, 70)),
                    (0.80, (222, 140, 108)), (1.00, (248, 186, 152))]
F.RAMPS["fiber"] = [(0.00, (44, 16, 20)), (0.30, (92, 30, 36)), (0.58, (136, 48, 52)),
                    (0.80, (176, 82, 82)), (1.00, (208, 124, 118))]
F.RAMPS["vitreous"] = [(0.00, (96, 116, 116)), (0.34, (140, 162, 160)), (0.64, (180, 200, 198)),
                       (1.00, (216, 232, 230))]
F.RAMPS["pustule"] = [(0.00, (54, 58, 18)), (0.30, (104, 112, 34)), (0.58, (150, 158, 52)),
                      (0.80, (188, 196, 82)), (1.00, (222, 230, 126))]
F.RAMPS["vesicle"] = [(0.00, (62, 72, 40)), (0.32, (104, 118, 62)), (0.62, (144, 160, 90)),
                      (1.00, (200, 214, 146))]
F.RAMPS["caustic"] = [(0.00, (72, 100, 18)), (0.30, (124, 166, 32)), (0.58, (170, 220, 50)),
                      (0.82, (200, 238, 86)), (1.00, (232, 252, 136))]
F.RAMPS["bone"] = [(0.00, (56, 50, 40)), (0.30, (110, 102, 84)), (0.60, (168, 158, 132)),
                   (0.84, (206, 198, 172)), (1.00, (238, 232, 210))]
F.RAMPS["secretion"] = [(0.00, (36, 52, 22)), (0.32, (74, 100, 34)), (0.62, (114, 146, 52)),
                        (1.00, (176, 206, 96))]
F.RAMPS["stroma"] = [(0.00, (36, 27, 24)), (0.32, (72, 54, 44)), (0.62, (106, 80, 62)),
                     (1.00, (156, 122, 96))]

NAMES = ["gel", "murk", "sclera", "iris", "pupil", "retina", "nerve", "fiber",
         "vitreous", "pustule", "vesicle", "caustic", "bone", "secretion", "stroma"]
MAT = {m: i for i, m in enumerate(NAMES)}
TRANSLUCENT = {"gel", "murk"}          # только мембрана; всё остальное Opaque


def C(cubes, bone, parent, o, s, mat, inf, pivot=None):
    cubes.append(dict(bone=bone, parent=parent,
                      pivot=pivot or [o[0] + s[0] / 2, o[1] + s[1] / 2, o[2] + s[2] / 2],
                      origin=list(o), size=list(s), mat=mat, inf=inf))


# ─────────────────────────── общий полый кокон ───────────────────────────
# Внешние плоскости разнесены, стыки внахлёстку — см. docstring.
SHELL = [
    ("shell_bottom", [-8.00,  0.00, -8.00], [16.00,  1.20, 16.00]),
    ("shell_top",    [-7.94, 14.80, -7.94], [15.88,  1.20, 15.88]),
    ("shell_front",  [-7.88,  0.60, -8.06], [15.76, 14.80,  1.20]),
    ("shell_back",   [-7.82,  0.66,  6.92], [15.64, 14.68,  1.20]),
    ("shell_left",   [-8.12,  0.72, -7.76], [ 1.20, 14.56, 15.52]),
    ("shell_right",  [ 6.98,  0.78, -7.70], [ 1.20, 14.44, 15.40]),
]
SHELL_BONES = {s[0] for s in SHELL}


def shell(c, mat):
    for i, (bn, o, s) in enumerate(SHELL):
        C(c, bn, "cocoon", o, s, mat, round(0.002 + i * 0.0011, 5))


def groups_common():
    return [("root", None, [0, 0, 0]),
            ("cocoon", "root", [0, 8, 0]),
            ("core", "root", [0, 8, 0])]


# ─────────────────────────── ВАРИАНТ A: Ocular Gazer ───────────────────────────
GROUPS_A = groups_common() + [
    ("optic", "core", [0, 8, 4]),
    ("antenna_1", "cocoon", [-4.20, 14.0, -3.10]),
    ("antenna_2", "cocoon", [3.60, 14.0, -4.40]),
    ("antenna_3", "cocoon", [-3.10, 14.0, 4.20]),
    ("antenna_4", "cocoon", [4.40, 14.0, 3.40]),
]
ANT = [(-4.20, -3.10), (3.60, -4.40), (-3.10, 4.20), (4.40, 3.40)]


def build_a():
    c = []
    # ── фиброзные якоря в углах куба (держат ядро во взвешенном состоянии)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for tag, cy in (("lo", 1.15), ("hi", 14.75)):
                cx, cz = sx * 6.60, sz * 6.60
                C(c, f"anchor_{tag}_{'n' if sx<0 else 'p'}{'n' if sz<0 else 'p'}", "cocoon",
                  [cx - 0.85, cy - 0.85, cz - 0.85], [1.70, 1.70, 1.70], "fiber",
                  round(0.021 + 0.0013 * len(c), 5))
    # ── гипертрофированное зрительное яблоко
    C(c, "eyeball", "core", [-3.90, 4.30, -4.05], [7.80, 7.40, 7.70], "sclera", 0.023)
    # РАДУЖКА: единая пластина перед склерой — на ней живёт радиальный рисунок.
    # Восемь мелких сегментов давали по 2x2 текселя, рисунок не читался.
    C(c, "iris_plate", "core", [-3.30, 4.70, -4.75], [6.60, 6.60, 0.80], "iris", 0.024)
    # венец радужки: 8 рельефных сегментов по краю пластины
    for k in range(8):
        a = k * math.pi / 4 + 0.19
        cx, cy = 3.52 * math.cos(a), 8.00 + 3.52 * math.sin(a)
        C(c, f"iris_rim_{k}", "core", [cx - 0.62, cy - 0.62, -4.52], [1.24, 1.24, 0.58],
          "iris", round(0.025 + 0.0011 * k, 5))
    # цилиарные отростки — второй, более мелкий венец
    for k in range(6):
        a = k * math.pi / 3 + 0.52
        cx, cy = 3.34 * math.cos(a), 8.00 + 3.34 * math.sin(a)
        C(c, f"ciliary_{k}", "core", [cx - 0.44, cy - 0.44, -4.34], [0.88, 0.88, 0.52],
          "fiber", round(0.026 + 0.0009 * k, 5))
    # щелевидный зрачок (эмиссив Р-3)
    C(c, "pupil_slit", "core", [-0.62, 5.70, -4.95], [1.24, 4.60, 1.05], "pupil", 0.031)
    # сетчатка: эмиссивные дуги позади радужки
    for k, (dx, dy) in enumerate([(-2.95, 0.0), (2.95, 0.0), (0.0, -2.95), (0.0, 2.95)]):
        C(c, f"retina_{k}", "core", [dx - 0.62, 8.00 + dy - 0.62, -4.28],
          [1.24, 1.24, 0.58], "retina", round(0.028 + 0.0012 * k, 5))
    # ── зрительный ствол к задней грани + ветвление
    C(c, "optic_trunk_1", "optic", [-1.30, 6.90, 3.40], [2.60, 2.60, 1.60], "nerve", 0.022)
    C(c, "optic_trunk_2", "optic", [-1.05, 7.15, 4.85], [2.10, 2.10, 1.35], "nerve", 0.024)
    C(c, "optic_trunk_3", "optic", [-0.80, 7.40, 6.05], [1.60, 1.60, 1.15], "nerve", 0.026)
    for k, (o, s) in enumerate([
            ([-6.95, 7.62, 2.05], [6.05, 0.72, 0.72]),
            ([0.92, 7.44, 2.28], [6.10, 0.68, 0.68]),
            ([-2.10, 7.55, -6.98], [0.70, 0.70, 5.20]),
            ([-1.62, 1.05, 2.44], [0.74, 6.30, 0.74]),
            ([-1.48, 8.62, 2.62], [0.70, 5.90, 0.70]),
            ([-6.90, 4.62, -1.90], [5.30, 0.66, 0.66])]):
        C(c, f"nerve_branch_{k}", "optic", o, s, "nerve", round(0.023 + 0.0014 * k, 5))
    # ── фиброзные тяжи: ядро → угловые якоря (ступенчатые L-цепочки)
    for k, (sx, sz) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        ex, ez = sx * 3.40, sz * 3.30
        ax, az = sx * 6.60, sz * 6.60
        C(c, f"strand_h_{k}", "core",
          [min(ex, ax) - 0.30, 2.42 + 0.11 * k, ez - 0.30],
          [abs(ax - ex) + 0.60, 0.62, 0.62], "fiber", round(0.025 + 0.0012 * k, 5))
        C(c, f"strand_v_{k}", "core",
          [ax - 0.31, 1.02, ez - 0.31], [0.62, 2.10 + 0.09 * k, 0.62], "fiber",
          round(0.027 + 0.0011 * k, 5))
        C(c, f"cable_h_{k}", "core",
          [min(ex, ax) - 0.28, 13.16 - 0.10 * k, az - 0.28],
          [abs(ax - ex) + 0.56, 0.58, 0.58], "fiber", round(0.029 + 0.0010 * k, 5))
        C(c, f"cable_v_{k}", "core",
          [ax - 0.29, 12.90, az - 0.29], [0.58, 2.20 + 0.08 * k, 0.58], "fiber",
          round(0.030 + 0.0009 * k, 5))
    # ── витреальные шнуры (взвесь внутри матрикса)
    for k, (o, s) in enumerate([
            ([-2.40, 11.42, -1.10], [0.52, 2.90, 0.52]),
            ([1.90, 11.55, 0.80], [0.48, 2.70, 0.48]),
            ([-1.20, 2.05, 1.60], [0.50, 2.40, 0.50]),
            ([2.20, 2.18, -1.90], [0.46, 2.30, 0.46])]):
        C(c, f"vitreous_{k}", "core", o, s, "vitreous", round(0.024 + 0.0013 * k, 5))
    # ── экзо-усики сквозь верхнюю грань + микросинапсы
    for i, (ax, az) in enumerate(ANT, start=1):
        j = 0.03 * i
        C(c, f"ant_base_{i}", f"antenna_{i}", [ax - 0.55, 12.40 + j, az - 0.55],
          [1.10, 2.80, 1.10], "fiber", round(0.022 + 0.0012 * i, 5))
        C(c, f"ant_shaft_{i}", f"antenna_{i}", [ax - 0.42, 15.00 + j, az - 0.42],
          [0.84, 3.40, 0.84], "nerve", round(0.024 + 0.0011 * i, 5))
        C(c, f"ant_tip_{i}", f"antenna_{i}", [ax - 0.32, 18.20 + j, az - 0.32],
          [0.64, 1.90, 0.64], "nerve", round(0.026 + 0.0010 * i, 5))
        C(c, f"ant_synapse_{i}", f"antenna_{i}", [ax - 0.46, 19.90 + j, az - 0.46],
          [0.92, 0.92, 0.92], "retina", round(0.028 + 0.0009 * i, 5))
    # ПОРЯДОК ОТРИСОВКИ: мембрана добавляется ПОСЛЕДНЕЙ. При entityTranslucent
    # (запись глубины включена) кости рисуются в порядке geo-файла; если мембрана
    # идёт первой, ядро за ней отсекается depth-тестом и просвета не будет.
    shell(c, "gel")
    return c


# ─────────────────────────── ВАРИАНТ B: Caustic Polyp ───────────────────────────
# Кластер везикул: шаг 2.55 при полуразмере 1.36..1.52 → соседи ПЕРЕКРЫВАЮТСЯ
# (нет floating), но центры разнесены сильнее разницы размеров → нет вложения (Д5).
VES = []
for _li, _ly in enumerate([3.30, 6.30, 9.30, 12.00]):
    _pts = [(-1.60, -1.55), (1.60, -1.70), (-1.75, 1.65), (1.45, 1.50)]
    if _li == 3: _pts = [(-1.55, -1.40), (1.35, 1.30)]
    for _pi, (_px, _pz) in enumerate(_pts):
        VES.append((_px + 0.09 * _li, _ly, _pz - 0.06 * _pi, 1.62 + 0.127 * ((_li + _pi) % 4)))

GROUPS_B = groups_common() + [
    ("vent_1", "cocoon", [-5.10, 9.20, -7.40]),
    ("vent_2", "cocoon", [7.30, 6.40, 2.60]),
    ("vent_3", "cocoon", [1.90, 12.10, 7.20]),
]


def build_b():
    c = []
    # ── кластер каустических везикул (асинхронное вспучивание)
    for k, (cx, cy, cz, h) in enumerate(VES):
        C(c, f"vesicle_{k}", "core", [cx - h, cy - h, cz - h], [2 * h, 2 * h, 2 * h],
          ("pustule", "vesicle", "caustic")[k % 3], round(0.022 + 0.0011 * k, 5))
    # строма — соединительные тяжи, держат кластер (и снимают floating)
    for k, (o, s) in enumerate([
            ([-6.95, 3.20, -0.20], [14.00, 0.66, 0.66]),
            ([-0.30, 5.80, -6.95], [0.68, 0.68, 14.00]),
            ([-1.10, 1.05,  1.05], [0.66, 12.60, 0.66]),
            ([ 1.15, 1.10, -1.30], [0.64, 12.70, 0.64]),
            ([-6.90, 8.30,  2.40], [8.20, 0.62, 0.62]),
            ([-2.40, 10.90, -6.90], [0.64, 0.64, 8.30])]):
        C(c, f"stroma_{k}", "core", o, s, "stroma", round(0.023 + 0.0012 * k, 5))
    # ── доминантная пустула: прорывает переднюю грань наружу
    C(c, "pustule_dominant", "core", [-2.60, 8.40, -9.40], [5.20, 5.00, 6.20], "caustic", 0.033)
    # эруптивный воротник вокруг прорыва
    for k, (o, s) in enumerate([
            ([-3.35, 8.05, -8.30], [6.70, 0.72, 0.86]),
            ([-3.30, 13.05, -8.26], [6.60, 0.70, 0.82]),
            ([-3.42, 8.30, -8.34], [0.78, 5.10, 0.90]),
            ([2.44, 8.35, -8.22], [0.76, 5.00, 0.84])]):
        C(c, f"collar_dom_{k}", "cocoon", o, s, "stroma", round(0.025 + 0.0013 * k, 5))
    # ── серповидные костяные фильтрующие шипы сквозь грани (ступенчатые дуги)
    SPINES = [
        ("spine_l", [-8.55, 10.40, -2.20], [-1, 0], 0),
        ("spine_r", [7.10, 5.10, 3.30], [1, 0], 1),
        ("spine_t", [-1.40, 15.10, 2.10], [0, 1], 2),
        ("spine_b", [3.20, 15.05, -3.80], [0, 1], 3),
        ("spine_k", [-4.60, 2.30, 6.95], [0, 0], 4),
    ]
    for name, o, d, k in SPINES:
        if d[0]:      # горизонтальный вынос по X
            sgn = d[0]
            x0 = o[0] if sgn > 0 else o[0] - 2.30
            x1 = o[0] + 2.05 if sgn > 0 else o[0] - 3.90
            x2 = o[0] + 3.60 if sgn > 0 else o[0] - 5.00
            C(c, f"{name}_0", "cocoon", [x0, o[1], o[2]], [2.30, 1.55, 1.55], "bone", round(0.026 + 0.001 * k, 5))
            C(c, f"{name}_1", "cocoon", [x1, o[1] + 0.62, o[2] + 0.22],
              [1.85, 1.15, 1.15], "bone", round(0.028 + 0.001 * k, 5))
            C(c, f"{name}_2", "cocoon", [x2, o[1] + 1.34, o[2] + 0.40],
              [1.30, 0.78, 0.78], "bone", round(0.030 + 0.001 * k, 5))
        elif d[1]:    # вертикальный вынос по Y
            C(c, f"{name}_0", "cocoon", o, [1.60, 2.20, 1.60], "bone", round(0.026 + 0.001 * k, 5))
            C(c, f"{name}_1", "cocoon", [o[0] + 0.58, o[1] + 1.95, o[2] + 0.26],
              [1.18, 1.80, 1.18], "bone", round(0.028 + 0.001 * k, 5))
            C(c, f"{name}_2", "cocoon", [o[0] + 1.26, o[1] + 3.45, o[2] + 0.48],
              [0.80, 1.25, 0.80], "bone", round(0.030 + 0.001 * k, 5))
        else:         # вынос по Z
            C(c, f"{name}_0", "cocoon", o, [1.55, 1.55, 2.25], "bone", round(0.026 + 0.001 * k, 5))
            C(c, f"{name}_1", "cocoon", [o[0] + 0.24, o[1] + 0.60, o[2] + 2.00],
              [1.15, 1.15, 1.80], "bone", round(0.028 + 0.001 * k, 5))
            C(c, f"{name}_2", "cocoon", [o[0] + 0.44, o[1] + 1.30, o[2] + 3.50],
              [0.78, 0.78, 1.28], "bone", round(0.030 + 0.001 * k, 5))
    # ── жерла выброса секрета (эмиссивные активные зоны)
    for i, (o, s) in enumerate([
            ([-5.85, 8.45, -8.40], [1.50, 1.50, 1.90]),
            ([6.85, 5.65, 1.85], [1.85, 1.50, 1.50]),
            ([1.15, 11.35, 6.80], [1.50, 1.50, 1.85])], start=1):
        C(c, f"vent_nozzle_{i}", f"vent_{i}", o, s, "caustic", round(0.029 + 0.0012 * i, 5))
        # воротник охватывает только ОСНОВАНИЕ жерла, ствол выступает наружу —
        # сплошной увеличенный куб сделал бы жерло мёртвым кубом Д5
        lip = {1: [o[0] - 0.26, o[1] - 0.26, o[2] + 1.10, s[0] + 0.52, s[1] + 0.52, 0.68],
               2: [o[0], o[1] - 0.26, o[2] - 0.26, 0.68, s[1] + 0.52, s[2] + 0.52],
               3: [o[0] - 0.26, o[1] - 0.26, o[2], s[0] + 0.52, s[1] + 0.52, 0.68]}[i]
        C(c, f"vent_lip_{i}", f"vent_{i}", lip[:3], lip[3:], "stroma", round(0.024 + 0.0011 * i, 5))
    # ── секреторные выпоты по нижней кромке
    for k, (dx, dz) in enumerate([(-6.10, -5.40), (-3.20, -6.30), (0.40, -5.90),
                                  (3.70, -6.10), (6.05, -3.20), (5.60, 1.40),
                                  (4.10, 5.80), (0.90, 6.20), (-2.80, 5.60),
                                  (-5.90, 3.10), (-6.30, -0.60)]):
        h = 1.30 + 0.13 * (k % 4)
        C(c, f"seep_{k}", "cocoon", [dx - 0.36, -h + 0.42, dz - 0.36],
          [0.72, h, 0.72], "secretion", round(0.025 + 0.0009 * k, 5))
    # ── полости секреции внутри массы
    for k, (o, s) in enumerate([
            ([-1.70, 1.60, -1.20], [3.40, 1.10, 3.40]),
            ([-4.60, 9.80, 1.40], [2.60, 0.95, 2.60]),
            ([1.30, 9.60, -3.90], [2.40, 0.90, 2.40])]):
        C(c, f"cavity_{k}", "core", o, s, "secretion", round(0.027 + 0.0014 * k, 5))
    # мембрана последней — см. комментарий в build_a про порядок отрисовки
    shell(c, "murk")
    return c


# ─────────────────────────── покраска ───────────────────────────
def paint(lookup, cubes, W, H, seed):
    tone = np.full((H, W), np.nan); rid = np.zeros((H, W), int)
    matby = {c["bone"]: c["mat"] for c in cubes}
    rng = random.Random(seed)
    face_mat = {}
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = matby.get(bn, "pustule"); salt = rng.randint(0, 9999)
        face_mat[(bn, f)] = mat
        for yy in range(h):
            for xx in range(w):
                px, py = u + xx, v + yy
                if not (0 <= px < W and 0 <= py < H): continue
                vf = yy / max(h - 1, 1)
                sw = F.sinew(px, py, salt); mot = F.fbm(px * 0.3, py * 0.3, salt + 9)
                vn = F.vein(px, py, salt + 50)
                if mat in ("gel", "murk"):
                    # мембрана: тонкая плёнка с складками; у murk — микротрещины
                    t = 0.34 + 0.30 * F.fbm(px * 0.5, py * 0.5, salt) + 0.16 * (1 - vf)
                    if mat == "murk":
                        cr = abs(F.fbm(px * 0.9, py * 0.9, salt + 3) - 0.5)
                        if cr < 0.045: t -= 0.30          # микротрещины
                        if F.fbm(px * 2.2, py * 2.2, salt + 7) > 0.82: t += 0.16
                    else:
                        if F.fbm(px * 1.4, py * 1.4, salt + 5) > 0.80: t += 0.22
                elif mat == "sclera":
                    t = 0.58 + 0.26 * F.fbm(px * 0.4, py * 0.4, salt) + (sw - 0.5) * 0.08
                    if vn > 0.58: t -= 0.20 * vn          # сосуды на белке
                elif mat == "iris":
                    # РАДИАЛЬНЫЙ рисунок радужки: полосы от центра грани
                    cx, cy = (w - 1) / 2, (h - 1) / 2
                    ang = math.atan2(yy - cy, xx - cx)
                    rad = 0.5 + 0.5 * math.sin(ang * 9.0 + salt % 7)
                    t = 0.30 + 0.46 * rad + 0.14 * F.fbm(px * 0.8, py * 0.8, salt)
                elif mat == "pupil":
                    t = 0.10 + 0.16 * F.fbm(px * 0.7, py * 0.7, salt)
                elif mat == "retina":
                    t = 0.52 + 0.34 * abs(math.sin((px + salt % 5) * 1.2)) + (mot - 0.5) * 0.12
                elif mat == "nerve":
                    t = 0.42 + 0.40 * abs(math.sin((px + salt % 7) * 1.1)) + (mot - 0.5) * 0.14
                    if vn > 0.55: t += 0.16
                elif mat == "fiber":
                    t = 0.26 + 0.44 * sw + 0.12 * (1 - vf)
                    if vn > 0.60: t -= 0.18
                elif mat == "vitreous":
                    t = 0.50 + 0.30 * F.fbm(px * 0.6, py * 0.6, salt)
                elif mat in ("pustule", "vesicle"):
                    # вздувшаяся пустула: светлый купол, тёмный ободок
                    cx, cy = (w - 1) / 2, (h - 1) / 2
                    d = math.hypot(xx - cx, yy - cy) / max(1.0, math.hypot(cx, cy))
                    t = 0.72 - 0.42 * d + 0.16 * F.fbm(px * 0.7, py * 0.7, salt)
                    if F.fbm(px * 1.9, py * 1.9, salt + 11) > 0.84: t += 0.18
                elif mat == "caustic":
                    t = 0.56 + 0.34 * F.fbm(px * 0.8, py * 0.8, salt) + 0.10 * sw
                    if F.fbm(px * 2.4, py * 2.4, salt + 13) > 0.80: t += 0.22
                elif mat == "bone":
                    t = 0.36 + 0.48 * (1 - vf) + (F.fbm(px * 0.6, py * 0.6, salt) - 0.5) * 0.20
                    if F.fbm(px * 1.6, py * 1.6, salt + 5) > 0.78: t -= 0.26
                elif mat == "secretion":
                    t = 0.40 + 0.34 * F.fbm(px * 0.7, py * 0.7, salt) + 0.14 * (1 - vf)
                else:  # stroma
                    t = 0.28 + 0.36 * sw + (mot - 0.5) * 0.18
                tone[py, px] = max(0, min(1, t)); rid[py, px] = MAT[mat]
    tex = F.flesh_tex(tone, rid, W, H, names=NAMES)
    # ── альфа: мембрана полупрозрачна, всё остальное строго 255
    tp = tex.load()
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = face_mat[(bn, f)]
        if mat not in TRANSLUCENT: continue
        base = GEL_ALPHA if mat == "gel" else MURK_ALPHA
        for yy in range(h):
            for xx in range(w):
                px, py = u + xx, v + yy
                if not (0 <= px < W and 0 <= py < H): continue
                r, g, b, a = tp[px, py]
                if a == 0: continue
                # складки мембраны чуть плотнее, микротрещины — прозрачнее
                mod = (F.fbm(px * 0.55, py * 0.55, 41) - 0.5) * 46
                if mat == "murk" and abs(F.fbm(px * 0.9, py * 0.9, 44) - 0.5) < 0.045:
                    mod -= 52
                tp[px, py] = (r, g, b, max(28, min(214, int(base + mod))))
    return tex


def binary_variant(tex, lookup, cubes, W, H):
    """Запасной вариант под строгий стандарт 0/255: полупрозрачность → дизеринг."""
    out = tex.copy(); op = out.load()
    matby = {c["bone"]: c["mat"] for c in cubes}
    for (bn, f), (u, v, w, h) in lookup.items():
        if matby.get(bn) not in TRANSLUCENT: continue
        for yy in range(h):
            for xx in range(w):
                px, py = u + xx, v + yy
                if not (0 <= px < W and 0 <= py < H): continue
                r, g, b, a = op[px, py]
                if a == 0: continue
                keep = F._hash(px, py, 613) < (a / 255.0)
                op[px, py] = (r, g, b, 255 if keep else 0)
    return out


def emissive(lookup, ops, W, H):
    e = F.new_glow(W, H); ep = e.load()
    for op in ops:
        _, bn, f, fx, fy, fw, fh = op
        if (bn, f) not in lookup: continue
        u, v, w, h = lookup[(bn, f)]
        x0 = u + int(fx * w); y0 = v + int(fy * h)
        for yy in range(y0, y0 + max(1, int(fh * h))):
            for xx in range(x0, x0 + max(1, int(fw * w))):
                if 0 <= xx < W and 0 <= yy < H: ep[xx, yy] = GLOW + (255,)
    return e


def ops_a():
    o = [("rect", "pupil_slit", f, 0.0, 0.0, 1.0, 1.0) for f in gr.FACES]
    o += [("rect", f"retina_{k}", f, 0.0, 0.0, 1.0, 1.0)
          for k in range(4) for f in ("north", "up", "down", "east", "west")]
    o += [("rect", f"ant_synapse_{i}", f, 0.0, 0.0, 1.0, 1.0)
          for i in range(1, 5) for f in gr.FACES]
    o += [("rect", "iris_plate", "north", 0.30, 0.30, 0.40, 0.40)]
    o += [("rect", f"iris_rim_{k}", "north", 0.2, 0.2, 0.6, 0.6) for k in range(8)]
    return o


def ops_b():
    o = [("rect", "pustule_dominant", f, 0.15, 0.15, 0.7, 0.7)
         for f in ("north", "up", "east", "west")]
    o += [("rect", f"vent_nozzle_{i}", f, 0.0, 0.0, 1.0, 1.0)
          for i in range(1, 4) for f in gr.FACES]
    o += [("rect", f"vesicle_{k}", f, 0.3, 0.3, 0.4, 0.4)
          for k in (0, 4, 8, 13) for f in ("north", "up", "east")]
    o += [("rect", f"cavity_{k}", "up", 0.2, 0.2, 0.6, 0.6) for k in range(3)]
    return o


# ─────────────────────────── анимации ───────────────────────────
def anims_a():
    T = 3.2
    idle = {"animation_length": T, "loop": True, "bones": {}}
    # студенистая левитация ядра
    idle["bones"]["core"] = {"position": kf([
        (round(k * T / 16, 3), [round(0.30 * math.sin(2 * math.pi * k / 16), 3),
                               round(0.52 * math.sin(2 * math.pi * k / 16 + 0.7), 3),
                               round(0.26 * math.cos(2 * math.pi * k / 16), 3)])
        for k in range(17)])}
    # саккады зрачка: резкие скачки, не синус
    sac = [(0.0, [1, 1, 1]), (0.42, [1, 1, 1]), (0.46, [1.55, 0.82, 1]), (0.95, [1.55, 0.82, 1]),
           (0.99, [0.72, 1.12, 1]), (1.62, [0.72, 1.12, 1]), (1.66, [1.30, 0.90, 1]),
           (2.30, [1.30, 0.90, 1]), (2.34, [1, 1, 1]), (T, [1, 1, 1])]
    idle["bones"]["pupil_slit"] = {"scale": kf(sac)}
    # синусоидальная вибрация усиков, у каждого свой период
    for i in range(1, 5):
        per = 1.0 + 0.22 * i
        idle["bones"][f"antenna_{i}"] = {"rotation": kf([
            (round(k * T / 24, 3), [round(7.0 * math.sin(2 * math.pi * (k / 24) * (T / per) + i), 2),
                                   0,
                                   round(6.0 * math.cos(2 * math.pi * (k / 24) * (T / per) + i * 1.7), 2)])
            for k in range(25)])}
    # упругий прыжок: squash Y 0.5 / stretch XZ 1.3 + затухающее колебание
    H = 1.0
    hop = {"animation_length": H, "loop": True, "bones": {}}
    prof = [(0.00, 1.00), (0.10, 0.50), (0.22, 1.30), (0.38, 0.90),
            (0.52, 1.10), (0.66, 0.96), (0.80, 1.03), (1.00, 1.00)]
    hop["bones"]["cocoon"] = {"scale": kf([
        (t, [round(1 / math.sqrt(v), 3), round(v, 3), round(1 / math.sqrt(v), 3)]) for t, v in prof])}
    hop["bones"]["core"] = {
        "scale": kf([(min(H, t + 0.05), [round(1 / math.sqrt(v), 3), round(v, 3),
                                         round(1 / math.sqrt(v), 3)]) for t, v in prof]),
        "position": kf([(0.0, [0, 0, 0]), (0.22, [0, 2.6, 0]), (0.45, [0, 0.4, 0]),
                        (0.62, [0, -0.5, 0]), (0.80, [0, 0.15, 0]), (1.0, [0, 0, 0])])}
    hop["bones"]["root"] = {"position": kf([
        (0.0, [0, 0, 0]), (0.10, [0, -0.6, 0]), (0.28, [0, 5.2, 0]),
        (0.50, [0, 1.2, 0]), (0.70, [0, 0, 0]), (1.0, [0, 0, 0])])}
    # gaze: яблоко к передней грани, зрачок расширяется, кольцо вспыхивает
    gaze = {"animation_length": 0.9, "loop": False, "bones": {
        "core": {"position": kf([(0.0, [0, 0, 0]), (0.16, [0, 0, -2.9]),
                                 (0.55, [0, 0, -2.9]), (0.9, [0, 0, 0])])},
        "pupil_slit": {"scale": kf([(0.0, [1, 1, 1]), (0.14, [2.30, 1.20, 1]),
                                    (0.55, [2.30, 1.20, 1]), (0.9, [1, 1, 1])])},
        "optic": {"scale": kf([(0.0, [1, 1, 1]), (0.16, [1, 1, 1.45]), (0.9, [1, 1, 1])])}}}
    gaze["bones"]["iris_plate"] = {"scale": kf([
        (0.0, [1, 1, 1]), (0.14, [1.16, 1.16, 1.9]), (0.55, [1.16, 1.16, 1.9]),
        (0.9, [1, 1, 1])])}
    for k in range(8):
        gaze["bones"][f"iris_rim_{k}"] = {"scale": kf([
            (0.0, [1, 1, 1]), (0.14, [1.34, 1.34, 1.8]), (0.55, [1.34, 1.34, 1.8]),
            (0.9, [1, 1, 1])])}
    # death: разрыв мембраны, вытекание, угасание зрачка, спадение ствола
    death = {"animation_length": 1.5, "loop": False, "bones": {
        "cocoon": {"scale": kf([(0.0, [1, 1, 1]), (0.18, [1.22, 0.80, 1.22]),
                                (0.55, [1.34, 0.34, 1.34]), (1.5, [1.40, 0.10, 1.40])])},
        "core": {"position": kf([(0.0, [0, 0, 0]), (0.4, [0, -2.2, 0]), (1.5, [0, -6.4, 0])]),
                 "scale": kf([(0.0, [1, 1, 1]), (0.5, [1.1, 0.7, 1.1]), (1.5, [1.2, 0.25, 1.2])])},
        "pupil_slit": {"scale": kf([(0.0, [1, 1, 1]), (0.35, [1.8, 1.1, 1]), (1.5, [0.05, 0.05, 0.05])])},
        "optic": {"scale": kf([(0.0, [1, 1, 1]), (1.5, [0.55, 0.30, 0.55])])}}}
    for i in range(1, 5):
        death["bones"][f"antenna_{i}"] = {"rotation": kf([
            (0.0, [0, 0, 0]), (1.5, [58 + 6 * i, 0, 22 * (1 if i % 2 else -1)])])}
    return {"format_version": "1.8.0", "animations": {
        "animation.infected_slime.idle": idle,
        "animation.infected_slime.hop_move": hop,
        "animation.infected_slime.gaze_attack": gaze,
        "animation.infected_slime.death": death}}


def anims_b():
    T = 3.6
    idle = {"animation_length": T, "loop": True, "bones": {}}
    # асинхронное вспучивание везикул — у каждой своя фаза и период
    for k in range(len(VES)):
        ph = k * 0.41; amp = 0.10 + 0.035 * (k % 4)
        idle["bones"][f"vesicle_{k}"] = {"scale": kf([
            (round(j * T / 18, 3), [round(1 + amp * math.sin(2 * math.pi * j / 18 + ph), 3),
                                    round(1 + amp * 0.8 * math.sin(2 * math.pi * j / 18 + ph + 0.9), 3),
                                    round(1 + amp * math.sin(2 * math.pi * j / 18 + ph + 1.8), 3)])
            for j in range(19)])}
    idle["bones"]["pustule_dominant"] = {"scale": kf([
        (round(j * T / 18, 3), [round(1 + 0.07 * math.sin(2 * math.pi * j / 18), 3)] * 3)
        for j in range(19)])}
    idle["bones"]["core"] = {"position": kf([
        (round(j * T / 18, 3), [round(0.22 * math.sin(2 * math.pi * j / 18), 3),
                               round(0.18 * math.sin(2 * math.pi * j / 18 + 1.2), 3),
                               round(0.20 * math.cos(2 * math.pi * j / 18), 3)])
        for j in range(19)])}
    # тяжёлый вязкий прыжок: ядро запаздывает на 2-3 тика (0.10-0.15 с)
    H = 1.25
    prof = [(0.00, 1.00), (0.14, 0.62), (0.30, 1.18), (0.48, 0.92),
            (0.64, 1.06), (0.82, 0.98), (1.00, 1.00)]
    hop = {"animation_length": H, "loop": True, "bones": {}}
    hop["bones"]["cocoon"] = {"scale": kf([
        (round(t * H, 3), [round(1 / math.sqrt(v), 3), round(v, 3), round(1 / math.sqrt(v), 3)])
        for t, v in prof])}
    hop["bones"]["core"] = {
        "scale": kf([(round(min(1.0, t + 0.12) * H, 3),
                      [round(1 / math.sqrt(v), 3), round(v, 3), round(1 / math.sqrt(v), 3)])
                     for t, v in prof]),
        "position": kf([(0.0, [0, 0, 0]), (0.34, [0, 1.5, 0]), (0.60, [0, -0.7, 0]),
                        (0.86, [0, 0.2, 0]), (H, [0, 0, 0])])}
    hop["bones"]["root"] = {"position": kf([
        (0.0, [0, 0, 0]), (0.16, [0, -0.8, 0]), (0.38, [0, 3.4, 0]),
        (0.62, [0, 0.8, 0]), (0.84, [0, 0, 0]), (H, [0, 0, 0])])}
    # caustic_spew: спазматическая контракция + выброс из жерл
    spew = {"animation_length": 0.8, "loop": False, "bones": {
        "cocoon": {"scale": kf([(0.0, [1, 1, 1]), (0.12, [0.74, 1.26, 0.74]),
                                (0.26, [1.14, 0.86, 1.14]), (0.50, [0.96, 1.04, 0.96]),
                                (0.8, [1, 1, 1])])},
        "core": {"scale": kf([(0.0, [1, 1, 1]), (0.14, [0.80, 1.20, 0.80]),
                              (0.30, [1.10, 0.92, 1.10]), (0.8, [1, 1, 1])])},
        "pustule_dominant": {"scale": kf([(0.0, [1, 1, 1]), (0.12, [1.34, 1.34, 1.55]),
                                          (0.40, [0.90, 0.90, 0.90]), (0.8, [1, 1, 1])])}}}
    for i in range(1, 4):
        spew["bones"][f"vent_{i}"] = {"scale": kf([
            (0.0, [1, 1, 1]), (0.12, [1.45, 1.45, 1.70]), (0.42, [0.92, 0.92, 0.92]),
            (0.8, [1, 1, 1])])}
    # rupture_death: перенаполнение → разрыв → рассеивание по плоскости
    rup = {"animation_length": 1.4, "loop": False, "bones": {
        "cocoon": {"scale": kf([(0.0, [1, 1, 1]), (0.22, [1.30, 1.30, 1.30]),
                                (0.34, [1.55, 0.22, 1.55]), (1.4, [1.85, 0.05, 1.85])])},
        "core": {"scale": kf([(0.0, [1, 1, 1]), (0.22, [1.28, 1.28, 1.28]),
                              (0.40, [1.50, 0.20, 1.50]), (1.4, [1.75, 0.04, 1.75])])}}}
    for k in range(len(VES)):
        rup["bones"][f"vesicle_{k}"] = {"scale": kf([
            (0.0, [1, 1, 1]), (0.20, [1.42, 1.42, 1.42]), (0.36, [0.30, 0.12, 0.30]),
            (1.4, [0.05, 0.02, 0.05])])}
    for k in range(11):
        dx, dz = math.cos(k * 0.57) * 5.5, math.sin(k * 0.57) * 5.5
        rup["bones"][f"seep_{k}"] = {"position": kf([
            (0.0, [0, 0, 0]), (0.36, [round(dx * 0.4, 2), -0.4, round(dz * 0.4, 2)]),
            (1.4, [round(dx, 2), -0.9, round(dz, 2)])])}
    return {"format_version": "1.8.0", "animations": {
        "animation.infected_slime_b.idle": idle,
        "animation.infected_slime_b.hop_move": hop,
        "animation.infected_slime_b.caustic_spew": spew,
        "animation.infected_slime_b.rupture_death": rup}}


VARIANTS = {
    "infected_slime": dict(build=build_a, groups=GROUPS_A, ident="geometry.infected_slime",
                           title="Ocular Gazer", seed=4201, ops=ops_a, anims=anims_a, role="A"),
    "infected_slime_b": dict(build=build_b, groups=GROUPS_B, ident="geometry.infected_slime_b",
                             title="Caustic Polyp", seed=4202, ops=ops_b, anims=anims_b, role="B"),
}


# ─────────────────────────── собственные проверки ───────────────────────────
def aabb(c):
    i = c.get("inf", 0) or 0
    return ([c["origin"][k] - i for k in range(3)],
            [c["origin"][k] + c["size"][k] + i for k in range(3)])


def dead_report(cubes):
    """Зеркало критерия Д5 (куб целиком внутри другого) — чтобы ловить до гейта."""
    boxes = [(c["bone"], *aabb(c)) for c in cubes]
    out = []
    for i, (bn, lo, hi) in enumerate(boxes):
        for j, (on, ol, oh) in enumerate(boxes):
            if i == j: continue
            if all(lo[k] >= ol[k] - 1e-6 and hi[k] <= oh[k] + 1e-6 for k in range(3)):
                out.append((bn, on))
    return out


def zfight_report(cubes, tol=0.02):
    boxes = [(c["bone"], *aabb(c)) for c in cubes]
    out = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            bn, al, ah = boxes[i]; on, bl, bh = boxes[j]
            for ax in range(3):
                for pa, pb in ((ah[ax], bh[ax]), (al[ax], bl[ax])):
                    if abs(pa - pb) > tol: continue
                    o = [k for k in range(3) if k != ax]
                    u = (max(al[o[0]], bl[o[0]]), min(ah[o[0]], bh[o[0]]))
                    v = (max(al[o[1]], bl[o[1]]), min(ah[o[1]], bh[o[1]]))
                    if u[1] - u[0] > 1e-6 and v[1] - v[0] > 1e-6:
                        out.append((bn, on, "XYZ"[ax], round(pa, 3)))
    return out


def repair_coplanar(cubes, tol=0.02, max_iter=400):
    """Микро-сдвиги против почти-компланарных граней (риск Z-fighting).

    Соседние элементы одной структуры (сегменты радужки, везикулы в столбце)
    наследуют общие плоскости. Сдвигаем на 0.037/0.073 — визуально невидимо,
    но плоскости расходятся больше допуска. Каждый сдвиг ПРИНИМАЕТСЯ ТОЛЬКО если
    не появились мёртвые кубы и floating и число конфликтов уменьшилось.
    Панели мембраны не двигаем — это ванильная форма.
    """
    idx = {c["bone"]: c for c in cubes}
    moved = 0
    for _ in range(max_iter):
        pairs = zfight_report(cubes, tol)
        if not pairs: break
        bn, on, ax, _pl = pairs[0]
        axis = "XYZ".index(ax)
        order = sorted((bn, on), key=lambda n: n in SHELL_BONES)
        accepted = False
        for target in order:
            if target in SHELL_BONES: continue
            c = idx[target]; save = c["origin"][axis]
            for d in (0.037, -0.037, 0.073, -0.073, 0.111, -0.111):
                c["origin"][axis] = round(save + d, 5)
                if (not dead_report(cubes) and not floating_check(cubes)
                        and len(zfight_report(cubes, tol)) < len(pairs)):
                    moved += 1; accepted = True; break
                c["origin"][axis] = save
            if accepted: break
        if not accepted: break
    return moved, zfight_report(cubes, tol)


def enforce_gap(cubes, min_gap=0.15, max_iter=200):
    """ТЗ требует ДОСТАТОЧНЫЙ зазор между ядром и мембраной (копланарность исключена).
    Микро-сдвиги могли поджать тяж к панели — отводим внутрь, принимая сдвиг только
    если не появились мёртвые кубы / floating / новые Z-fight конфликты."""
    idx = {c["bone"]: c for c in cubes}
    moved = 0
    for _ in range(max_iter):
        gp = gap_report(cubes)
        if gp is None or gp[0] >= min_gap: break
        d, bn, sn = gp
        if bn in SHELL_BONES: break
        c = idx[bn]; lo, hi = aabb(c); sl, shi = aabb(idx[sn])
        # какая ось даёт тесный просвет
        best = None
        for ax in range(3):
            for sgn, dist in ((+1, sl[ax] - hi[ax]), (-1, lo[ax] - shi[ax])):
                if 0 <= dist < min_gap and (best is None or dist < best[1]):
                    best = (ax, dist, sgn)
        if best is None: break
        ax, dist, sgn = best
        save = c["origin"][ax]; ok = False
        for step in (0.18, 0.26, 0.34):
            c["origin"][ax] = round(save - sgn * step, 5)
            if (not dead_report(cubes) and not floating_check(cubes)
                    and not zfight_report(cubes)):
                ng = gap_report(cubes)
                if ng is None or ng[0] > d + 1e-6:
                    moved += 1; ok = True; break
            c["origin"][ax] = save
        if not ok: break
    return moved


def gap_report(cubes):
    """Зазор ядро↔мембрана: копланарность исключена, минимальный просвет."""
    sh = [c for c in cubes if c["bone"] in SHELL_BONES]
    inner = [c for c in cubes if c["bone"] not in SHELL_BONES]
    best = None
    for c in inner:
        lo, hi = aabb(c)
        # только те, что целиком в полости (не прорывающие наружу)
        if not (lo[0] > -6.9 and hi[0] < 6.9 and lo[2] > -6.9 and hi[2] < 6.9
                and lo[1] > 0.0 and hi[1] < 16.0):
            continue
        for s in sh:
            sl, shi = aabb(s)
            for ax in range(3):
                for p, q in ((hi[ax], sl[ax]), (shi[ax], lo[ax])):
                    d = q - p
                    if 0 <= d < 90:
                        if best is None or d < best[0]: best = (d, c["bone"], s["bone"])
    return best


def allocate_uv_scaled(doc, scales):
    """Как allocate_uv, но с ПОВЫШЕННОЙ плотностью текселей для выбранных костей.

    Per-face UV даёт 1 тексель на юнит модели: радужка размером 1.5 юнита получала
    2x2 текселя — радиальный рисунок в таком разрешении физически невозможен.
    uv_size не обязан совпадать с геометрическим размером грани, поэтому ключевым
    поверхностям выделяем увеличенный прямоугольник атласа (детализация ×2..×5).
    """
    rects = []
    geo = doc["minecraft:geometry"][0]
    for b in geo["bones"]:
        for c in b.get("cubes", []):
            fs = gr.face_sizes(c["size"]); k = scales.get(b["name"], 1)
            for f in gr.FACES:
                w, h = fs[f]
                if w > 0 and h > 0:
                    rects.append(((b["name"], f), max(1, int(round(w * k))), max(1, int(round(h * k)))))
    ts = geo["description"]
    placed, used, overflow = gr.pack_uv(rects, ts["texture_width"], ts["texture_height"], pad=0)
    lookup = {}
    for b in geo["bones"]:
        for c in b.get("cubes", []):
            for f in gr.FACES:
                if (b["name"], f) in placed:
                    u, v, w, h = placed[(b["name"], f)]
                    c["uv"][f] = {"uv": [u, v], "uv_size": [w, h]}; lookup[(b["name"], f)] = (u, v, w, h)
    return lookup, overflow


def uv_scales(name):
    if name == "infected_slime":
        d = {"iris_plate": 5, "pupil_slit": 5, "eyeball": 2}
        d.update({f"retina_{k}": 3 for k in range(4)})
        d.update({f"ant_synapse_{i}": 3 for i in range(1, 5)})
        return d
    d = {"pustule_dominant": 3}
    d.update({f"vesicle_{k}": 2 for k in range(len(VES))})
    d.update({f"vent_nozzle_{i}": 3 for i in range(1, 4)})
    d.update({f"cavity_{k}": 2 for k in range(3)})
    return d


def build_one(name):
    v = VARIANTS[name]
    cubes = v["build"](); gn = {g[0] for g in v["groups"]}
    for c in cubes:
        assert c["bone"] not in gn and c["bone"] != c["parent"], f"конфликт имени {c['bone']}"
    assert len({c["bone"] for c in cubes}) == len(cubes), "дубли имён кубов"
    scales = uv_scales(name)
    for size in (TS, 256, 512):
        doc = assemble(cubes, v["groups"], size, v["ident"])
        geo = doc["minecraft:geometry"][0]
        _lk, ovf = allocate_uv_scaled(doc, scales)
        if not ovf: break
    atlas = size
    for b in geo["bones"]:
        for cc in b.get("cubes", []):
            lo, hi = HOST_INF if b["name"] in SHELL_BONES else ADD_INF
            cc["inflate"] = round(min(hi, max(lo, cc["inflate"])), 5)
    byn = {b["name"]: b["cubes"][0] for b in geo["bones"] if b.get("cubes")}
    for c in cubes:
        c["origin"] = list(byn[c["bone"]]["origin"]); c["size"] = list(byn[c["bone"]]["size"])
        c["inf"] = byn[c["bone"]]["inflate"]
    moved, _left = repair_coplanar(cubes)
    moved += enforce_gap(cubes)
    for c in cubes:                       # сдвиги возвращаем в geo (размеры не менялись)
        byn[c["bone"]]["origin"] = list(c["origin"])
        c["pivot"] = [c["origin"][k] + c["size"][k] / 2 for k in range(3)]
    for b in geo["bones"]:
        if b.get("cubes"):
            cc = b["cubes"][0]
            b["pivot"] = [cc["origin"][k] + cc["size"][k] / 2 for k in range(3)]
    lookup, overflow = allocate_uv_scaled(doc, scales)
    tex = paint(lookup, cubes, atlas, atlas, v["seed"])
    e = emissive(lookup, v["ops"](), atlas, atlas)
    binv = binary_variant(tex, lookup, cubes, atlas, atlas)
    (ART / "models").mkdir(exist_ok=True); (ART / "animations").mkdir(exist_ok=True)
    (ART / f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{name}.png")
    binv.save(ART / f"textures/{name}_binary.png")
    e.save(ART / f"textures/{name}_glowmask.png"); e.save(ART / f"textures/{name}_e.png")
    anim = v["anims"]()
    (ART / f"animations/{name}.animation.json").write_text(json.dumps(anim, ensure_ascii=False, indent=2))

    dead = dead_report(cubes); zf = zfight_report(cubes); fl = floating_check(cubes)
    gp = gap_report(cubes)
    px = list(tex.get_flattened_data())
    cnt = Counter(p[:3] for p in px if p[3] > 0); tot = sum(cnt.values())
    alphas = sorted({p[3] for p in px})
    semi = sum(1 for p in px if 0 < p[3] < 255)
    glowpx = [p for p in e.get_flattened_data() if p[3] > 0]
    allbones = {b["name"] for b in geo["bones"]}
    unknown = sorted({bn for a in anim["animations"].values() for bn in a["bones"] if bn not in allbones})
    ys = [c["origin"][1] + c["size"][1] for c in cubes]
    infs = [c["inf"] for c in cubes if c["bone"] not in SHELL_BONES]
    print(f"\n=== {name} — «{v['title']}» (вариант {v['role']}) ===")
    print(f"  кубов={len(cubes)} костей={len(geo['bones'])} атлас={atlas}² UV overflow={overflow} "
          f"пересечений={gr.uv_overlap(lookup)} заполнение={tot/(atlas*atlas):.1%}")
    print(f"  мёртвых кубов (критерий Д5)={len(dead)}  Z-fight(0.02)={len(zf)}  floating={len(fl)}  микро-сдвигов={moved}")
    if dead: print("   ", dead[:6])
    if zf: print("   ", zf[:6])
    if fl: print("   ", fl[:6])
    print(f"  зазор ядро↔мембрана min={gp[0]:.3f} ({gp[1]} → {gp[2]})" if gp else "  зазор: нет wholly-inner")
    print(f"  высота={max(ys)/16:.2f} блока  inflate аддитив {min(infs):.4f}..{max(infs):.4f}")
    print(f"  диффуз: цветов={len(cnt)} топ={cnt.most_common(1)[0][1]/tot:.1%} "
          f"полутоновых px={semi} альф={len(alphas)} значений")
    print(f"  эмиссив: {len(glowpx)}px цветов={ {p[:3] for p in glowpx} }")
    print(f"  анимации={list(anim['animations'].keys())} неизвестных костей={unknown}")
    return dict(name=name, cubes=len(cubes), overflow=overflow, dead=len(dead),
                zfight=len(zf), floating=len(fl), unknown=unknown,
                glow={p[:3] for p in glowpx}, colors=len(cnt), semi=semi)


def build_package():
    REL = "src/main/resources/assets/carnis/"
    zp = ART / "deliverables/Carnis_3.11.0_infected_slime_AB.zip"
    man = ["CARNIS - INFECTED SLIME, SECOND WAVE / AMORPHOUS (Director 2026-11-29)",
           "A infected_slime 'Ocular Gazer' | B infected_slime_b 'Caustic Polyp'",
           "Vanilla slime cube preserved as a TRANSLUCENT cocoon; Carnis viscera inside.",
           "Cocoon is HOLLOW (6 staggered panels) - a solid cube would make every organ a D5 dead cube.",
           "format_version 1.12.0, per-face UV, additive inflate 0.02..0.04, emissive STRICT R-3 (255,92,57).",
           "Cocoon 16^3 px = vanilla slime size 2 (1 block). For size 1 apply scale 0.5.",
           "MATERIALS: cocoon translucent (alpha blend), all internal structures opaque (alpha 255).",
           "Render order matters: internal bones precede shell bones so the membrane blends over the core.",
           "*_binary.png is a dithered 0/255 fallback if the Reviewer enforces the binary-alpha standard.",
           "Java wiring is Integrator-side: GeoEntityRenderer + OptionalGlowLayer, IDENT/keys below.", ""]
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for n, v in VARIANTS.items():
            man.append(f"{n}: IDENT {v['ident']} | keys " + ", ".join(v["anims"]()["animations"].keys()))
            for src, dst in [(f"models/{n}.geo.json", f"geo/entity/{n}.geo.json"),
                             (f"textures/{n}.png", f"textures/entity/{n}.png"),
                             (f"textures/{n}_binary.png", f"textures/entity/{n}_binary.png"),
                             (f"textures/{n}_glowmask.png", f"textures/entity/{n}_glowmask.png"),
                             (f"textures/{n}_e.png", f"textures/entity/{n}_e.png"),
                             (f"animations/{n}.animation.json", f"animations/entity/{n}.animation.json")]:
                z.write(ART / src, REL + dst); man.append("  " + REL + dst)
        z.writestr("MANIFEST.txt", "\n".join(man))
    print(f"\nПакет: {zp} ({zp.stat().st_size} B)")
    # Запасной пакет под СТРОГИЙ стандарт 0/255: мембрана дизерингом вместо альфа-бленда.
    # Нужен, если Ревизор не примет локальное исключение на полупрозрачность.
    zb = ART / "deliverables/Carnis_3.11.0_infected_slime_AB_binary.zip"
    with zipfile.ZipFile(zb, "w", zipfile.ZIP_DEFLATED) as z:
        mb = ["CARNIS - INFECTED SLIME A/B - BINARY-ALPHA FALLBACK",
              "Same geometry/animations/emissive as the main package.",
              "Cocoon translucency replaced by stochastic dithering; ALL alpha strictly 0/255.",
              "Use this if the Reviewer enforces the project binary-alpha standard.",
              "Passes alpha_audit --require-binary. Render with entityCutout instead of entityTranslucent.", ""]
        for n in VARIANTS:
            for src, dst in [(f"models/{n}.geo.json", f"geo/entity/{n}.geo.json"),
                             (f"textures/{n}_binary.png", f"textures/entity/{n}.png"),
                             (f"textures/{n}_glowmask.png", f"textures/entity/{n}_glowmask.png"),
                             (f"textures/{n}_e.png", f"textures/entity/{n}_e.png"),
                             (f"animations/{n}.animation.json", f"animations/entity/{n}.animation.json")]:
                z.write(ART / src, REL + dst); mb.append("  " + REL + dst)
        z.writestr("MANIFEST.txt", "\n".join(mb))
    print(f"Пакет (бинарный запасной): {zb} ({zb.stat().st_size} B)")
    return zp


def main():
    res = [build_one(n) for n in VARIANTS]
    bad = [r for r in res if r["overflow"] or r["dead"] or r["zfight"] or r["floating"]
           or r["unknown"] or r["glow"] != {GLOW}]
    print("\nИТОГ:", "ЧИСТО" if not bad else f"ЗАМЕЧАНИЯ {[r['name'] for r in bad]}")
    if not bad: build_package()
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
