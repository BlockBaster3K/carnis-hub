#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""carnis_skystalker (Небокрыл Улья) — апофический воздушный хищник, с нуля.

ТЗ 2026-11-30. Решения Директора (ask_user):
  * текстура 128x128 — 64x64 из текста ТЗ геометрически невозможен: развёртка
    per-face UV при бюджете 48-58 кубов требует >=12k px² против 4096 доступных;
  * эмиссив ЦИАН #00FFFF — линия MASTER OVERHAUL / PALETTE.md §0, пункт ТЗ про
    Р-3 отменён (как в двух предыдущих сдачах).

Канон: format_version 1.12.0, per-face UV, уникальный inflate (анти-D5),
без парящих кубов, органичный джиттер. Переиспользует assemble/allocate_uv/
emissive/floating_check/kf из master_overhaul_step1_rev2.

Оси: -Z = перёд (морда), +Z = хвост, +X = правое крыло, Y = вверх.
Повороты в JSON — конвенция GeckoLib 4.4.4: Rx(-x) Ry(+y) Rz(-z),
поэтому +X наклоняет морду ВНИЗ, +Z поднимает ПРАВОЕ крыло... (см. geo_render._gecko_R).
"""
from __future__ import annotations
import json, math, random, sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
import flesh_palette as F
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check, kf

NAME = "carnis_skystalker"
IDENT = "geometry.carnis.skystalker"
TS = 128
GLOW = (0, 255, 255)
NAMES = ["flesh", "brown", "bone", "blood"]
MAT = {m: i for i, m in enumerate(NAMES)}
FPS = 20
MEMB_CAMBER = {}   # имя листа -> базовая крутка полотна, нужна анимациям
TARGET_LEN = 2.25  # блоков, морда..гарпун (ТЗ ~2.2)


# ============================== ГЕОМЕТРИЯ ==============================
def C(cubes, bone, o, s, mat, parent, pivot=None, rot=None, inf=None):
    cubes.append(dict(bone=bone, parent=parent,
                      pivot=pivot or [o[0] + s[0] / 2, o[1], o[2] + s[2] / 2],
                      origin=[round(x, 3) for x in o], size=[round(x, 3) for x in s],
                      mat=mat, rot=rot, inf=inf))


def mirror(o, s):
    """Отражение бокса по X: правая сторона (+X) -> левая."""
    return [-(o[0] + s[0]), o[1], o[2]]


def skeleton():
    """Пустые кости-шарниры по иерархии ТЗ. Кубы вешаются листьями на них."""
    return [
        ("root", None, [0, 16, 0]),
        ("torso_main", "root", [0, 20, -2]),
        ("neck", "torso_main", [0, 20, -9]),
        ("head_stalker", "neck", [0, 20, -12]),
        ("crest_dorsal", "head_stalker", [0, 23, -14]),
        ("jaw_lower", "head_stalker", [0, 18.5, -12]),
        ("wing_left_base", "torso_main", [-3.7, 21, -5.5]),
        ("wing_left_mid", "wing_left_base", [-11.7, 21, -5.5]),
        ("wing_left_tip", "wing_left_mid", [-19.2, 21, -5.5]),
        ("membrane_left", "wing_left_mid", [-11.7, 21, -5.5]),
        ("wing_right_base", "torso_main", [3.7, 21, -5.5]),
        ("wing_right_mid", "wing_right_base", [11.7, 21, -5.5]),
        ("wing_right_tip", "wing_right_mid", [19.2, 21, -5.5]),
        ("membrane_right", "wing_right_mid", [11.7, 21, -5.5]),
        ("talon_leg_l", "torso_main", [-2, 15, -3]),
        ("talon_leg_r", "torso_main", [2, 15, -3]),
        ("tail_chain_1", "torso_main", [0, 19, 3]),
        ("tail_chain_2", "tail_chain_1", [0, 19, 6.5]),
        ("tail_chain_3", "tail_chain_2", [0, 19, 10.5]),
        ("tail_harpoon", "tail_chain_3", [0, 19, 14]),
    ]


# крыло в правых координатах (+X); левое получается отражением
WING = [
    ("humerus",      [3.7, 20.4, -6.6],  [8.0, 2.6, 2.4], "bone",     "base"),
    ("humerus_head", [2.8, 19.0, -7.4],  [4.0, 4.6, 4.0], "flesh",    "base"),
    ("elbow",        [11.2, 20.2, -6.4], [4.5, 2.3, 2.2], "bone",     "mid"),
    ("spur",         [13.5, 18.2, -5.6], [1.5, 2.4, 1.7], "bone",     "mid"),
    ("radius",       [15.2, 20.4, -6.2], [4.5, 1.9, 2.0], "bone",     "mid"),
    ("phalanx",      [19.2, 20.6, -6.0], [4.8, 1.5, 1.7], "bone",     "tip"),
    # Полотно. Каждый сегмент на СВОЕМ суставе (плечо / локоть / кисть) — иначе
    # всё крыло гнётся одной жёсткой пластиной. Панели разнесены по Y шагом 0.3,
    # чтобы перекрытия по X не давали совпадающих плоскостей (Z-Fighting),
    # и утоплены по Z за переднюю кромку фаланг.
    ("memb_root",    [3.4, 20.55, -5.0], [9.2, 0.50, 9.4], "membrane", "memb_root"),
    ("memb_mid",     [11.4, 20.85, -4.7], [8.5, 0.50, 8.6], "membrane", "memb_mid"),
    ("memb_tip",     [18.4, 21.15, -4.4], [6.0, 0.50, 7.4], "membrane", "memb_tip"),
]
TALON = [
    ("thigh", [0.9, 13.6, -4.0], [2.5, 3.4, 3.2], "flesh"),
    ("shin",  [1.2, 11.7, -3.2], [1.9, 2.3, 2.1], "bone"),
    ("claw",  [1.5, 10.5, -2.6], [1.3, 1.5, 2.6], "bone"),
]


def build():
    cubes = []; groups = skeleton()
    rng = random.Random(20261130)

    # ---- КОРПУС: короткий обтекаемый каркас, мускульные тяжи ----
    C(cubes, "torso_core",   [-3.7, 16.5, -7.0], [7.4, 6.8, 9.0], "flesh", "torso_main")
    C(cubes, "torso_chest",  [-3.3, 17.0, -9.0], [6.6, 6.0, 3.0], "flesh", "torso_main")
    C(cubes, "torso_keel",   [-1.8, 14.2, -6.0], [3.6, 2.8, 7.0], "flesh", "torso_main")
    C(cubes, "torso_dorsal", [-1.4, 22.6, -6.0], [2.8, 2.2, 7.0], "flesh", "torso_main")
    C(cubes, "torso_haunch", [-2.8, 17.0, 0.5],  [5.6, 5.4, 3.5], "flesh", "torso_main")
    C(cubes, "shoulder_r",   [3.0, 19.8, -7.0],  [2.2, 4.0, 4.0], "flesh", "torso_main")
    C(cubes, "shoulder_l",   [-5.2, 19.8, -7.0], [2.2, 4.0, 4.0], "flesh", "torso_main")
    C(cubes, "sinew_r",      [3.3, 18.0, -5.5],  [1.2, 4.8, 6.5], "blood", "torso_main")
    C(cubes, "sinew_l",      [-4.5, 18.0, -5.5], [1.2, 4.8, 6.5], "blood", "torso_main")

    # ---- ШЕЯ И УДЛИНЁННЫЙ ЧЕРЕПНОЙ ОБТЕКАТЕЛЬ (без глаз) ----
    C(cubes, "neck_base",  [-2.1, 18.6, -11.0], [4.2, 4.4, 3.0], "flesh", "neck")
    C(cubes, "neck_cord",  [-1.5, 19.0, -12.8], [3.0, 3.4, 2.6], "blood", "neck")
    C(cubes, "cranium",    [-2.6, 18.6, -15.6], [5.2, 4.8, 3.6], "flesh", "head_stalker")
    C(cubes, "snout",      [-1.7, 19.0, -18.0], [3.4, 3.2, 3.2], "flesh", "head_stalker")
    C(cubes, "brow_ridge", [-2.8, 22.0, -16.0], [5.6, 1.6, 4.2], "bone",  "head_stalker")
    C(cubes, "pit_l",      [-3.1, 19.4, -17.4], [1.0, 2.4, 2.6], "flesh", "head_stalker")
    C(cubes, "pit_r",      [2.1, 19.4, -17.4],  [1.0, 2.4, 2.6], "flesh", "head_stalker")

    # ---- НИЖНЯЯ ЧЕЛЮСТЬ И МАНДИБУЛЫ ----
    C(cubes, "jaw_plate",  [-2.0, 17.2, -17.6], [4.0, 1.6, 6.0], "flesh", "jaw_lower")
    C(cubes, "mandible_l", [-2.4, 16.9, -18.6], [0.9, 1.9, 3.0], "bone",  "jaw_lower")
    C(cubes, "mandible_r", [1.5, 16.9, -18.6],  [0.9, 1.9, 3.0], "bone",  "jaw_lower")

    # ---- АКУСТИЧЕСКИЙ ГРЕБЕНЬ-ЛОКАТОР ----
    C(cubes, "crest_main", [-0.6, 23.0, -15.6], [1.2, 5.0, 4.6], "bone",  "crest_dorsal")
    C(cubes, "crest_vent", [-1.3, 24.0, -15.0], [2.6, 3.2, 3.8], "flesh", "crest_dorsal")

    # ---- КРЫЛЬЯ: фаланги + сегментированные мембраны ----
    for sign, side in ((1, "right"), (-1, "left")):
        for nm, o, s, mat, grp in WING:
            oo = o if sign > 0 else mirror(o, s)
            parent = {"base": f"wing_{side}_base", "mid": f"wing_{side}_mid",
                      "tip": f"wing_{side}_tip",
                      "memb_root": f"wing_{side}_base",
                      "memb_mid": f"membrane_{side}",
                      "memb_tip": f"wing_{side}_tip"}[grp]
            inf = 0.02 if mat == "membrane" else None
            rot = None; piv = None
            if mat == "membrane":
                # крутка по хорде: задняя кромка провисает, к концу крыла сильнее
                camb = {"memb_root": -3.0, "memb_mid": -5.0, "memb_tip": -7.5}[grp]
                rot = [camb, 0, 0]
                piv = [oo[0] + s[0] / 2, oo[1] + s[1], oo[2]]
                MEMB_CAMBER[f"wing_{side[0]}_{nm}"] = camb
            C(cubes, f"wing_{side[0]}_{nm}", oo, s, mat, parent, pivot=piv, rot=rot, inf=inf)
        # наплыв у корня: полотно врастает в корпус, а не «приклеено картонкой»
        fo = [2.6, 19.6, -5.6]; fs = [3.2, 1.6, 6.0]
        C(cubes, f"wing_{side[0]}_fairing", fo if sign > 0 else mirror(fo, fs),
          fs, "flesh", f"wing_{side}_base")

    # ---- РЕДУЦИРОВАННЫЕ ПОДЖАТЫЕ ЛАПЫ-КОГТИ ----
    for sign, side in ((1, "r"), (-1, "l")):
        for nm, o, s, mat in TALON:
            oo = o if sign > 0 else mirror(o, s)
            C(cubes, f"talon_{side}_{nm}", oo, s, mat, f"talon_leg_{side}")

    # ---- ДЛИННЫЙ СЕГМЕНТИРОВАННЫЙ ХВОСТ-РУЛЬ: сужается к гарпуну ----
    C(cubes, "tail1_core", [-2.2, 17.3, 2.5],  [4.4, 4.4, 4.5], "flesh", "tail_chain_1")
    C(cubes, "tail1_ring", [-2.5, 17.7, 3.6],  [5.0, 3.6, 1.5], "bone",  "tail_chain_1")
    C(cubes, "tail2_core", [-1.7, 17.8, 6.2],  [3.4, 3.5, 4.5], "flesh", "tail_chain_2")
    C(cubes, "tail2_ring", [-2.0, 18.2, 7.3],  [4.0, 2.8, 1.3], "bone",  "tail_chain_2")
    C(cubes, "tail3_core", [-1.3, 18.2, 10.0], [2.6, 2.7, 4.2], "flesh", "tail_chain_3")
    C(cubes, "stab_l",     [-3.8, 19.0, 10.8], [2.6, 0.7, 2.8], "membrane", "tail_chain_3")
    C(cubes, "stab_r",     [1.2, 19.0, 10.8],  [2.6, 0.7, 2.8], "membrane", "tail_chain_3")

    # ---- КОСТЯНОЙ ГАРПУН-ЯКОРЬ ----
    C(cubes, "harpoon_base",   [-1.1, 18.4, 13.6],  [2.2, 2.3, 2.6], "bone", "tail_harpoon")
    C(cubes, "harpoon_blade",  [-0.9, 18.6, 15.6], [1.8, 2.0, 3.4], "bone", "tail_harpoon")
    C(cubes, "harpoon_barb_l", [-1.7, 19.0, 16.2],  [1.1, 1.3, 2.0], "bone", "tail_harpoon")
    C(cubes, "harpoon_barb_r", [0.6, 19.0, 16.2],   [1.1, 1.3, 2.0], "bone", "tail_harpoon")

    # органичный джиттер: сдвигаем не-мембранные кубы на десятые доли, чтобы
    # силуэт не читался как «лего». Мембраны не трогаем — полотна должны стыковаться.
    for c in cubes:
        if c["mat"] == "membrane":
            continue
        for k in range(3):
            c["origin"][k] = round(c["origin"][k] + rng.uniform(-0.05, 0.05), 3)
    # Длина по ТЗ ~2.2 блока. Аффинное сжатие Z сохраняет ВСЕ перекрытия
    # (значит floating_check и анти-D5 разнесение не ломаются), в отличие от
    # ручной подгонки отдельных кубов.
    zs = [c["origin"][2] for c in cubes] + [c["origin"][2] + c["size"][2] for c in cubes]
    k = (TARGET_LEN * 16.0) / (max(zs) - min(zs))
    for c in cubes:
        c["origin"][2] = round(c["origin"][2] * k, 3)
        c["size"][2] = round(c["size"][2] * k, 3)
        c["pivot"][2] = round(c["pivot"][2] * k, 3)
    groups = [(n, p, [pv[0], pv[1], round(pv[2] * k, 3)]) for n, p, pv in groups]
    # финальный проход: развести почти компланарные грани (Д5 их не ловит)
    resolve_near_coplanar(cubes)
    return cubes, groups, TS


def resolve_near_coplanar(cubes, target=0.12, passes=120):
    """Разводит ПОЧТИ компланарные грани — реальный источник Z-Fighting.

    geo_pairs_d5 считает пару только при |pa-pb| <= 1e-6, поэтому грани,
    расходящиеся на тысячные доли, проходят Д5 с Exit 0 и мерцают в игре.
    Здесь пары с зазором < target разводятся сдвигом меньшего куба вдоль
    спорной оси. Сдвигается и pivot, чтобы крутка полотна не съезжала.
    """
    def boxes():
        out = []
        for c in cubes:
            inf = c.get("inf") if c.get("inf") is not None else 0.02
            o, s = c["origin"], c["size"]
            out.append(([o[k] - inf for k in range(3)],
                        [o[k] + s[k] + inf for k in range(3)],
                        s[0] * s[1] * s[2]))
        return out

    moved = 0
    seen = {}
    for _ in range(passes):
        bx = boxes(); worst = None
        for i in range(len(cubes)):
            for j in range(i + 1, len(cubes)):
                la, ha, va = bx[i]; lb, hb, vb = bx[j]
                for ax in range(3):
                    oa = [k for k in range(3) if k != ax]
                    du = min(ha[oa[0]], hb[oa[0]]) - max(la[oa[0]], lb[oa[0]])
                    dv = min(ha[oa[1]], hb[oa[1]]) - max(la[oa[1]], lb[oa[1]])
                    if du <= 1e-9 or dv <= 1e-9:
                        continue
                    for sa in (0, 1):
                        for sb in (0, 1):
                            pa = ha[ax] if sa else la[ax]
                            pb = hb[ax] if sb else lb[ax]
                            d = abs(pa - pb)
                            if d >= target:
                                continue
                            if worst is None or d < worst[0]:
                                worst = (d, i, j, ax, pa, pb, va, vb, sa, sb)
        if worst is None:
            break
        d, i, j, ax, pa, pb, va, vb, sa, sb = worst
        sig = (i, j, ax, sa, sb)
        seen[sig] = seen.get(sig, 0) + 1
        k = i if va <= vb else j                    # двигаем меньший куб
        if seen[sig] % 2 == 0:
            k = j if k == i else i                  # пара повторилась — двигаем другой
        pk = pa if k == i else pb
        other = pb if k == i else pa
        delta = (target - d + 0.01) * (1 if pk >= other else -1)

        def overlaps(idx):
            """Куб(idx) ещё связан с моделью? Считаем БЕЗ inflate — как
            floating_check: связь, держащаяся только на раздутии, хрупкая."""
            c0 = cubes[idx]; o0, s0 = c0["origin"], c0["size"]
            l0 = list(o0); h0 = [o0[t] + s0[t] for t in range(3)]
            for q, c1 in enumerate(cubes):
                if q == idx:
                    continue
                o1, s1 = c1["origin"], c1["size"]
                l1 = list(o1); h1 = [o1[t] + s1[t] for t in range(3)]
                if all(min(h0[t], h1[t]) > max(l0[t], l1[t]) + 1e-6 for t in range(3)):
                    return True
            return False

        applied = False
        for cand in (k, j if k == i else i):
            pc = pa if cand == i else pb
            oc = pb if cand == i else pa
            dd = (target - d + 0.01) * (1 if pc >= oc else -1)
            o0, p0 = cubes[cand]["origin"][ax], cubes[cand]["pivot"][ax]
            cubes[cand]["origin"][ax] = round(o0 + dd, 4)
            cubes[cand]["pivot"][ax] = round(p0 + dd, 4)
            if overlaps(cand):
                applied = True
                moved += 1
                break
            cubes[cand]["origin"][ax], cubes[cand]["pivot"][ax] = o0, p0
        if not applied:
            # ни один сдвиг не сохраняет связность — пары меньше порога не трогаем
            target = max(0.02, d - 0.001)
    return moved


# ============================== ТЕКСТУРА ==============================
def paint(lookup, cubes, W, H):
    tone = np.full((H, W), np.nan); rid = np.zeros((H, W), int)
    meta = {c["bone"]: c for c in cubes}
    rng = random.Random(4711)
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = meta[bn]["mat"]; salt = rng.randint(0, 9999)
        for j in range(h):
            for i in range(w):
                px, py = u + i, v + j
                if not (0 <= px < W and 0 <= py < H):
                    continue
                uf = i / max(w - 1, 1); vf = j / max(h - 1, 1)
                if mat == "membrane":
                    # Натянутая кожа. Капилляры — ЯВНЫЕ SDF-жилки, а не шум:
                    # на грани 8x10 px процедурный vein() читается как грязь.
                    t = 0.70 + 0.10 * (1 - abs(uf - 0.5) * 2)
                    t += (F.fbm(px * 0.45, py * 0.45, salt) - 0.5) * 0.07
                    ph = salt % 7
                    # продольные жилки вдоль размаха, с лёгкой волной
                    for vv in (0.28, 0.60, 0.88):
                        yy = vv * h + 0.55 * math.sin(uf * 5.5 + ph)
                        if abs(j - yy) < 0.62:
                            t -= 0.27
                    # поперечные ветвления между продольными
                    for uu in (0.20, 0.52, 0.84):
                        if abs(i - uu * w) < 0.5 and 0.26 * h < j < 0.92 * h:
                            t -= 0.17
                    rn = "brown"
                elif mat == "bone":
                    # полированная минерализованная ткань + тёмные эруптивные
                    # воротники у сочленений (торцы длинной кости)
                    t = 0.30 + 0.26 * (1 - vf) + (F.fbm(px * 0.7, py * 0.7, salt) - 0.5) * 0.15
                    edge = min(uf, 1 - uf)
                    if edge < 0.15: t -= 0.36 * (1 - edge / 0.15)
                    if F.fbm(px * 1.5, py * 1.5, salt + 5) > 0.76: t -= 0.17
                    rn = "bone"
                elif mat == "blood":
                    t = 0.30 + 0.34 * F.sinew(px, py, salt, freq=0.62, warp=3.0)
                    t += (F.fbm(px * 0.3, py * 0.3, salt + 9) - 0.5) * 0.20
                    if F.vein(px, py, salt + 50) > 0.55: t -= 0.18
                    rn = "blood"
                else:
                    # спрессованные мускульные тяжи
                    sw = F.sinew(px, py, salt, freq=0.70, warp=2.8)
                    mot = F.fbm(px * 0.32, py * 0.32, salt + 9)
                    vn = F.vein(px, py, salt + 50)
                    t = 0.26 + 0.36 * sw + 0.14 * (1 - vf) + (mot - 0.5) * 0.16
                    if vn > 0.58: t -= 0.20 * vn
                    rn = "flesh"
                tone[py, px] = max(0.0, min(1.0, t)); rid[py, px] = MAT[rn]
    return F.flesh_tex(tone, rid, W, H, names=NAMES)


def glow_ops():
    """Циан #00FFFF. КООРДИНАТЫ В ПИКСЕЛЯХ грани, не в долях.

    Доли на гранях 3x5 px округляются вниз до 1 px (int(0.18*3)=0 -> max(1,0)),
    из-за чего ямки и поры вырождались в одиночные точки. Здесь размер задан
    явно и обрезается по границе грани — счёт пикселей предсказуем.
    Формат: (bone, face, x, y, w, h).
    """
    ops = []
    # тепловые сенсорные ямки на морде
    for bn in ("pit_l", "pit_r"):
        for f in ("east", "west"):
            ops.append((bn, f, 0, 0, 2, 2))
        for f in ("north", "south", "up", "down"):
            ops.append((bn, f, 0, 0, 1, 2))
    for bn in ("snout", "cranium"):
        for f in ("east", "west"):
            ops.append((bn, f, 0, 2, 2, 2))
    ops.append(("snout", "north", 1, 0, 2, 2))
    # вентиляционные поры вдоль аэродинамического гребня
    for bn in ("crest_main", "crest_vent"):
        for f in ("east", "west"):
            for k in range(4):
                ops.append((bn, f, k, 1, 1, 2))
        ops.append((bn, "up", 0, 1, 2, 3))
    # желоб вдоль костяного гарпуна хвоста
    for bn in ("harpoon_blade", "harpoon_base"):
        for f in ("up", "down"):
            ops.append((bn, f, 0, 0, 1, 3))
        for f in ("east", "west"):
            ops.append((bn, f, 0, 0, 3, 1))
    return ops


def paint_glow(lookup, ops, W, H):
    """Попиксельный эмиссив: один цвет циан, обрезка по границам грани и текстуры."""
    img = F.new_glow(W, H); px = img.load()
    for bn, f, x, y, w, h in ops:
        if (bn, f) not in lookup:
            continue
        u, v, fw, fh = lookup[(bn, f)]
        for j in range(y, min(y + h, fh)):
            for i in range(x, min(x + w, fw)):
                xx, yy = u + i, v + j
                if 0 <= xx < W and 0 <= yy < H:
                    px[xx, yy] = GLOW + (255,)
    return img


# ============================== АНИМАЦИИ ==============================
def sample(fn, dur, step=0.1):
    """Ключи на сетке 20 fps (шаг 0.1 с = 2 кадра). Замыкание для loop гарантировано."""
    n = int(round(dur / step))
    return kf([(round(i * step, 2), fn(i * step)) for i in range(n + 1)])


def flap(t, dur=2.0):
    """Один мощный взмах за период: быстрый вниз, медленный вверх."""
    ph = (t / dur) % 1.0
    if ph < 0.30:
        u = ph / 0.30
        return 28.0 + (-32.0 - 28.0) * (0.5 - 0.5 * math.cos(math.pi * u))
    u = (ph - 0.30) / 0.70
    return -32.0 + (28.0 + 32.0) * (0.5 - 0.5 * math.cos(math.pi * u))


def glide():
    """fly_glide — парящий полёт, wing_tip запаздывает ровно на 0.2 с."""
    a = {}
    for sign, side in ((1, "right"), (-1, "left")):
        s = side[0]
        # +Z поднимает левое крыло (GeckoLib Rz(-z)); правое зеркалим
        zs = -sign
        sweep = -sign * 15.0
        a[f"wing_{side}_base"] = {"rotation": sample(
            lambda t: [0, sweep, zs * flap(t)], 2.0)}
        a[f"wing_{side}_mid"] = {"rotation": sample(
            lambda t: [0, zs * 4.0, zs * flap(t - 0.10) * 0.62], 2.0)}
        a[f"wing_{side}_tip"] = {"rotation": sample(
            lambda t: [0, zs * 6.0, zs * flap(t - 0.20) * 1.22], 2.0)}
        # полотно больше не единая пластина: сегменты качаются со сдвигом фазы
        for nm, amp, ph in (("memb_root", 2.5, 0.6), ("memb_mid", 3.5, 1.0),
                            ("memb_tip", 4.5, 1.4)):
            bn = f"wing_{s}_{nm}"; base = MEMB_CAMBER[bn]
            a[bn] = {"rotation": sample(
                lambda t, base=base, amp=amp, ph=ph:
                [base + amp * math.sin(2 * math.pi * (t / 2.0) - ph), 0, 0], 2.0)}
    # хвост-руль: волна по горизонтали и вертикали с фазовым сдвигом по сегментам
    for k, bn in enumerate(("tail_chain_1", "tail_chain_2", "tail_chain_3"), start=1):
        a[bn] = {"rotation": sample(
            lambda t, k=k: [4.0 * math.sin(2 * math.pi * (t / 2.0) + 0.7 - k * 0.75),
                            6.5 * math.sin(2 * math.pi * (t / 2.0) - k * 0.75), 0], 2.0)}
    a["tail_harpoon"] = {"rotation": sample(
        lambda t: [3.0 * math.sin(2 * math.pi * (t / 2.0) + 0.7 - 3.0),
                   5.0 * math.sin(2 * math.pi * (t / 2.0) - 3.0), 0], 2.0)}
    a["torso_main"] = {
        "rotation": sample(lambda t: [2.0 * math.sin(2 * math.pi * (t / 2.0)), 0, 0], 2.0),
        "position": sample(lambda t: [0, 0.7 * math.sin(2 * math.pi * (t / 2.0) - 0.5), 0], 2.0)}
    a["neck"] = {"rotation": sample(
        lambda t: [-1.6 * math.sin(2 * math.pi * (t / 2.0)), 0, 0], 2.0)}
    a["jaw_lower"] = {"rotation": sample(
        lambda t: [1.2 + 1.0 * math.sin(2 * math.pi * (t / 2.0) + 1.2), 0, 0], 2.0)}
    return a


def dive():
    """fly_dive — дельтовидная стреловидная поза, корпус носом вниз 52°."""
    a = {}
    for sign, side in ((1, "right"), (-1, "left")):
        s = side[0]
        zs = -sign
        a[f"wing_{side}_base"] = {"rotation": sample(
            lambda t: [0, -sign * 42.0, zs * (7.0 + 1.6 * math.sin(2 * math.pi * t / 0.8))], 0.8)}
        a[f"wing_{side}_mid"] = {"rotation": sample(
            lambda t: [0, -sign * 20.0, zs * 4.0], 0.8)}
        a[f"wing_{side}_tip"] = {"rotation": sample(
            lambda t: [0, -sign * 12.0, zs * 2.5], 0.8)}
        for nm in ("memb_root", "memb_mid", "memb_tip"):
            bn = f"wing_{s}_{nm}"
            a[bn] = {"rotation": sample(lambda t: [0.8, 0, 0], 0.8)}
    for bn in ("tail_chain_1", "tail_chain_2", "tail_chain_3", "tail_harpoon"):
        a[bn] = {"rotation": sample(lambda t: [0, 0, 0], 0.8)}
    a["torso_main"] = {"rotation": sample(
        lambda t: [52.0 + 1.2 * math.sin(2 * math.pi * t / 0.8), 0, 0], 0.8)}
    a["neck"] = {"rotation": sample(lambda t: [-8.0, 0, 0], 0.8)}
    a["jaw_lower"] = {"rotation": sample(lambda t: [0.5, 0, 0], 0.8)}
    for side in ("l", "r"):
        a[f"talon_leg_{side}"] = {"rotation": sample(lambda t: [-14.0, 0, 0], 0.8)}
    return a


def strike():
    """tail_harpoon_strike — торможение крыльями «на дыбы», хлыст хвоста через спину."""
    a = {}
    # профиль удара: 0 -> пик 0.5 -> возврат 1.0
    def prof(t):
        if t <= 0.15: return 0.0
        if t <= 0.50:
            u = (t - 0.15) / 0.35
            return 0.5 - 0.5 * math.cos(math.pi * u)
        if t <= 0.62: return 1.0
        u = (t - 0.62) / 0.38
        return 1.0 - (0.5 - 0.5 * math.cos(math.pi * u))
    # торможение: крылья раскрываются широко и вверх, затем складываются обратно
    def brake(t):
        if t <= 0.18:
            u = t / 0.18
            return 0.5 - 0.5 * math.cos(math.pi * u)
        if t <= 0.55: return 1.0
        u = (t - 0.55) / 0.45
        return 1.0 - (0.5 - 0.5 * math.cos(math.pi * u))
    for sign, side in ((1, "right"), (-1, "left")):
        s = side[0]
        zs = -sign
        a[f"wing_{side}_base"] = {"rotation": sample(
            lambda t: [0, -sign * 15.0 * (1 - brake(t)) + sign * 28.0 * brake(t),
                       zs * (28.0 + 24.0 * brake(t))], 1.0)}
        a[f"wing_{side}_mid"] = {"rotation": sample(
            lambda t: [0, sign * 12.0 * brake(t), zs * (10.0 + 14.0 * brake(t))], 1.0)}
        a[f"wing_{side}_tip"] = {"rotation": sample(
            lambda t: [0, 0, zs * (6.0 + 18.0 * brake(t - 0.05))], 1.0)}
        for nm, amp, lag in (("memb_root", 14.0, 0.0), ("memb_mid", 18.0, 0.06),
                             ("memb_tip", 22.0, 0.12)):
            bn = f"wing_{s}_{nm}"; base = MEMB_CAMBER[bn]
            a[bn] = {"rotation": sample(
                lambda t, base=base, amp=amp, lag=lag:
                [base + amp * brake(max(0.0, t - lag)), 0, 0], 1.0)}
    # скорпионий хлыст: накопленный поворот ~205° перебрасывает гарпун через спину
    for bn, amp in (("tail_chain_1", 56.0), ("tail_chain_2", 67.0),
                    ("tail_chain_3", 62.0), ("tail_harpoon", 46.0)):
        a[bn] = {"rotation": sample(lambda t, amp=amp: [amp * prof(t), 0, 0], 1.0)}
    a["torso_main"] = {"rotation": sample(lambda t: [-14.0 * brake(t), 0, 0], 1.0)}
    a["neck"] = {"rotation": sample(lambda t: [10.0 * prof(t), 0, 0], 1.0)}
    a["jaw_lower"] = {"rotation": sample(lambda t: [22.0 * prof(t), 0, 0], 1.0)}
    return a


def death():
    """death — схлопывание крыльев, штопор вниз. Затухание эмиссива — флаг Интегратору."""
    a = {}
    def fall(t):
        u = min(1.0, t / 1.5)
        return u * u
    for sign, side in ((1, "right"), (-1, "left")):
        s = side[0]
        zs = -sign
        a[f"wing_{side}_base"] = {"rotation": sample(
            lambda t: [0, -sign * 45.0 * fall(t), zs * (28.0 - 95.0 * fall(t))], 1.5)}
        a[f"wing_{side}_mid"] = {"rotation": sample(
            lambda t: [0, -sign * 20.0 * fall(t), zs * (10.0 + 62.0 * fall(t))], 1.5)}
        a[f"wing_{side}_tip"] = {"rotation": sample(
            lambda t: [0, -sign * 16.0 * fall(t), zs * (6.0 + 74.0 * fall(t))], 1.5)}
        for nm, amp in (("memb_root", 16.0), ("memb_mid", 26.0), ("memb_tip", 38.0)):
            bn = f"wing_{s}_{nm}"; base = MEMB_CAMBER[bn]
            a[bn] = {"rotation": sample(
                lambda t, base=base, amp=amp: [base - amp * fall(t), 0, 0], 1.5)}
    for k, bn in enumerate(("tail_chain_1", "tail_chain_2", "tail_chain_3", "tail_harpoon"), 1):
        a[bn] = {"rotation": sample(
            lambda t, k=k: [10.0 * fall(t) * k * 0.4,
                            14.0 * math.sin(6.0 * t) * (1 - fall(t) * 0.5), 0], 1.5)}
    # штопор: вращение корпуса вокруг Y + нарастающий крен и тангаж
    a["root"] = {
        "rotation": sample(lambda t: [64.0 * fall(t), 520.0 * fall(t), 30.0 * fall(t)], 1.5),
        "position": sample(lambda t: [0, -15.0 * fall(t), 0], 1.5)}
    a["jaw_lower"] = {"rotation": sample(lambda t: [26.0 * fall(t), 0, 0], 1.5)}
    a["neck"] = {"rotation": sample(lambda t: [18.0 * fall(t), 0, 0], 1.5)}
    return a


def animations():
    return {
        "animation.carnis_skystalker.fly_glide": {"loop": True, "animation_length": 2.0, "bones": glide()},
        "animation.carnis_skystalker.fly_dive": {"loop": True, "animation_length": 0.8, "bones": dive()},
        "animation.carnis_skystalker.tail_harpoon_strike": {"loop": False, "animation_length": 1.0, "bones": strike()},
        "animation.carnis_skystalker.death": {"loop": False, "animation_length": 1.5, "bones": death()},
    }


# ============================== СБОРКА ==============================
def build_one():
    cubes, groups, ts = build()
    doc = assemble(cubes, groups, ts, IDENT)
    # наклоны плечевых суставов 15° Y по ТЗ (bind-поза)
    for b in doc["minecraft:geometry"][0]["bones"]:
        if b["name"] == "wing_left_base": b["rotation"] = [0, 15, 0]
        if b["name"] == "wing_right_base": b["rotation"] = [0, -15, 0]
    d = doc["minecraft:geometry"][0]["description"]
    d["visible_bounds_width"] = 4; d["visible_bounds_height"] = 3
    d["visible_bounds_offset"] = [0, 1.2, 0]

    lookup, overflow = allocate_uv(doc)
    tex = paint(lookup, cubes, ts, ts)
    e = paint_glow(lookup, glow_ops(), ts, ts)
    fl = floating_check(cubes)

    (ART / f"models/{NAME}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{NAME}.png")
    e.save(ART / f"textures/{NAME}_e.png")
    e.save(ART / f"textures/{NAME}_glowmask.png")
    (ART / f"animations/{NAME}.animation.json").write_text(
        json.dumps({"format_version": "1.8.0", "animations": animations()}, ensure_ascii=False, indent=2))

    # ---- метрики ----
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0)
    tot = sum(cnt.values()); top = cnt.most_common(1)[0]
    gc = {p[:3] for p in e.get_flattened_data() if p[3] > 0}
    gpx = sum(1 for p in e.get_flattened_data() if p[3] > 0)
    xs = [c["origin"][0] for c in cubes] + [c["origin"][0] + c["size"][0] for c in cubes]
    zs = [c["origin"][2] for c in cubes] + [c["origin"][2] + c["size"][2] for c in cubes]
    span = (max(xs) - min(xs)) / 16.0; length = (max(zs) - min(zs)) / 16.0
    print(f"{NAME}: кубов={len(cubes)} костей={len(groups)} tex={ts}x{ts} overflow={overflow}")
    print(f"  размах={span:.2f} бл (ТЗ 2.8-3.2) · длина={length:.2f} бл (ТЗ ~2.2)")
    print(f"  цветов={len(cnt)} топ={top[1]/tot:.1%} {top[0]} · glow_px={gpx} glow={gc}")
    print(f"  парящих={len(fl)} {fl if fl else ''}")
    return dict(cubes=len(cubes), overflow=overflow, colors=len(cnt),
                top=top[1] / tot, glow_px=gpx, floating=fl, span=span, length=length)


if __name__ == "__main__":
    build_one()
