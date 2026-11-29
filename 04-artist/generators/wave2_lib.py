#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВТОРАЯ ВОЛНА ЗАРАЖЕНИЯ — общая библиотека ростера (5 сущностей × 2 = 10 моделей).

ГЕНЕРАЛЬНЫЙ БОЕВОЙ ПРИКАЗ Директора. Единый техстандарт:
  format_version 1.12.0, Per-Face UV; Host Skeleton Rule (ванильные кубы 1:1,
  мутации Carnis — аддитивные дочерние кости); inflate аддитивных слоёв 0.02..0.04;
  замкнутые циклы GeckoLib 20 fps.

ЭМИССИВ — ДВА ЦВЕТА (решение Директора, ask_user 2026-11-28):
  нервы / синапсы / сенсорные ямки  → ЦИАН  (0,255,255)  #00FFFF  (PALETTE.md §0)
  глаза, пустулы, кромки, активные зоны → Р-3 (255,92,57) #FF5C39
Приказ требовал Р-3 для всех масок; §0 запрещает Р-3 для нервов. Директор разрешил
конфликт в пользу §0 для нервной ткани. Тег цвета задаётся в каждой ops-записи.

КООРДИНАТЫ. Java: Y вниз, земля при y=24. Bedrock: Y вверх от земли.
  Y_b = 24 - (part_offset_y + box_y + box_h);  X_b = part_offset_x + box_x;  Z_b = part_offset_z + box_z.
Все хост-боксы ниже пересчитаны из исходников 1.20.1 покадрово.

ВАЖНО — ОСЕВЫЕ КУБЫ. Гейт geo_pairs_d5 строит AABB из origin/size и НЕ учитывает
rotation костей. Повёрнутый ванильный куб анализировался бы в неповёрнутом положении
и давал ложные «мёртвые»/копланарные пары. Поэтому статическая геометрия ростера
осевая: ванильные повёрнутые части (рога Разорителя, скрещенные руки) разложены
в ступенчатые цепи по той же дуге. Поворот body Разорителя на 90° уже свёрнут
в мировые координаты точно. Анимации вращают кости в рантайме — это гейт не ломает,
он проверяет rest-pose.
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
from master_overhaul_step1_rev2 import assemble, kf, floating_check

R3 = (255, 92, 57)
CYAN = (0, 255, 255)
GLOW_COLORS = {"r3": R3, "cyan": CYAN}
HOST_INF = (0.001, 0.009)
ADD_INF = (0.02, 0.04)

# ── рампы материалов ростера (поверх-projectных F.RAMPS)
F.RAMPS["host"] = [(0.00, (18, 20, 19)), (0.24, (44, 48, 44)), (0.48, (78, 84, 76)),
                   (0.70, (112, 118, 106)), (0.86, (146, 150, 134)), (1.00, (178, 180, 162))]
F.RAMPS["robe"] = [(0.00, (10, 9, 12)), (0.26, (26, 24, 30)), (0.52, (46, 42, 50)),
                   (0.76, (68, 62, 70)), (1.00, (96, 88, 94))]
F.RAMPS["chitin"] = [(0.00, (16, 14, 10)), (0.28, (42, 38, 26)), (0.54, (76, 70, 46)),
                     (0.78, (112, 104, 70)), (1.00, (152, 142, 100))]
F.RAMPS["spore"] = [(0.00, (22, 30, 12)), (0.28, (52, 70, 26)), (0.55, (94, 122, 44)),
                    (0.80, (140, 170, 70)), (1.00, (188, 212, 118))]
F.RAMPS["acid"] = [(0.00, (28, 34, 8)), (0.30, (66, 82, 20)), (0.58, (118, 142, 36)),
                   (0.82, (170, 196, 62)), (1.00, (214, 234, 122))]
F.RAMPS["nerve"] = [(0.00, (10, 34, 38)), (0.28, (24, 78, 86)), (0.55, (48, 132, 142)),
                    (0.80, (96, 190, 198)), (1.00, (168, 232, 238))]
F.RAMPS["bile"] = F.RAMPS["bile"]
NAMES = ["host", "robe", "flesh", "bone", "blood", "sclera", "chitin", "spore",
         "acid", "nerve", "bile", "brown"]
MAT = {m: i for i, m in enumerate(NAMES)}


# ─────────────────────────── кубы ───────────────────────────
def C(cubes, bone, parent, o, s, mat, inf, pivot=None):
    cubes.append(dict(bone=bone, parent=parent,
                      pivot=pivot or [round(o[k] + s[k] / 2, 4) for k in range(3)],
                      origin=[round(v, 4) for v in o], size=[round(v, 4) for v in s],
                      mat=mat, inf=inf))


def chain(cubes, prefix, parent, pts, mat, inf0, thick, taper=0.0):
    """Ступенчатая цепь по опорным точкам (осевая замена повёрнутого куба).

    pts — центры сегментов; соседние сегменты перекрываются, чтобы цепь не рвалась
    (floating_check требует строгого 3D-пересечения)."""
    n = len(pts)
    for i, p in enumerate(pts):
        t = thick * (1.0 - taper * i / max(n - 1, 1))
        h = t / 2
        # полуразмер растягивается к следующему центру → гарантированное перекрытие
        lo = [p[k] - h for k in range(3)]
        hi = [p[k] + h for k in range(3)]
        if i + 1 < n:
            # звено дотягивается ДО следующего центра (с небольшим заходом), иначе
            # при крупном шаге цепь рвётся: прежняя формула |Δ|/2 + 0.55h не
            # доставала до ближней грани следующего звена → floating.
            # Заход ограничен 0.25h, чтобы последнее звено не оказалось целиком
            # внутри предыдущего (мёртвый куб Д5).
            q = pts[i + 1]
            for k in range(3):
                lo[k] = min(lo[k], q[k] - 0.25 * h)
                hi[k] = max(hi[k], q[k] + 0.25 * h)
        o = lo
        s = [hi[k] - lo[k] for k in range(3)]
        C(cubes, f"{prefix}_{i}", parent, o, s, mat, round(inf0 + i * 0.0007, 5))


# ─────────────────────────── ХОСТ-СКЕЛЕТЫ (ваниль 1.20.1, 1:1) ───────────────────────────
def illager_host(c, robe=True):
    """IllagerModel.createBodyLayer — общая база Поборника / Разбойника / Заклинателя.

    head  addBox(-4,-10,-4, 8,10,8)  PartPose(0,0,0)      → Y_b 24..34
    nose  addBox(-1,-1,-6, 2,4,2)    PartPose(0,-2,0)     → Y_b 23..27
    body  addBox(-4,0,-3, 8,12,6)    PartPose(0,0,0)      → Y_b 12..24
    robe  addBox(-4,0,-3, 8,20,6, def 0.5)                → Y_b 3.5..24.5
    r_arm addBox(-3,-2,-2, 4,12,4)   PartPose(-5,2,0)     → X -8..-4, Y_b 12..24
    l_arm addBox(-1,-2,-2, 4,12,4)   PartPose(5,2,0)      → X 4..8
    legs  addBox(-2,0,-2, 4,12,4)    PartPose(±2,12,0)    → Y_b 0..12

    РОБА (vanilla jacket) ПОЛНОСТЬЮ СОДЕРЖИТ торс → мёртвый куб Д5. Как и в
    принятом эндермене (host_hat сделан частичной плитой), роба разложена на
    ПОДОЛ (Y 3.5..12, ниже торса) и МАНТИЮ (Y 22..24.5, плечевой пояс).
    Силуэт длинного плаща сохранён, торс остаётся цельным 1:1 и ни во что не вложен.
    Скрещённый ванильный rig `arms` не поставляется: он и раздельные right_arm/
    left_arm в ванили взаимоисключающие (флаг visible), а ТЗ требует раздельные
    конечности («скрещенные руки разделены» — вариант B Поборника).
    """
    C(c, "host_body", "body", [-4, 12, -3], [8, 12, 6], "host", 0.004)
    C(c, "host_head", "head", [-4, 24, -4], [8, 10, 8], "host", 0.005)
    C(c, "host_nose", "nose", [-1, 23, -6], [2, 4, 2], "host", 0.003)
    if robe:
        C(c, "host_robe_skirt", "body", [-4.5, 3.5, -3.5], [9, 8.5, 7], "robe", 0.006)
        C(c, "host_mantle", "body", [-4.6, 22.0, -3.6], [9.2, 2.5, 7.2], "robe", 0.007)
    C(c, "host_arm_r", "right_arm", [-8, 12, -2], [4, 12, 4], "host", 0.002)
    C(c, "host_arm_l", "left_arm", [4, 12, -2], [4, 12, 4], "host", 0.0025)
    C(c, "host_leg_r", "right_leg", [-4, 0, -2], [4, 12, 4], "robe", 0.001)
    C(c, "host_leg_l", "left_leg", [0, 0, -2], [4, 12, 4], "robe", 0.0015)


def illager_groups():
    return [("root", None, [0, 0, 0]),
            ("body", "root", [0, 24, 0]),
            ("head", "body", [0, 24, 0]),
            ("nose", "head", [0, 26, 0]),
            ("right_arm", "body", [-5, 22, 0]),
            ("left_arm", "body", [5, 22, 0]),
            ("right_leg", "root", [-2, 12, 0]),
            ("left_leg", "root", [2, 12, 0])]


def witch_host(c):
    """WitchModel extends VillagerModel. Торс/голова/ноги как у илладжера.
    Шляпа — 4 ванильных яруса (точные боксы, пересчёт покадрово):
      hat  addBox(0,0,0,10,2,10) offset(-5,-10.03125,-5)  → Y_b 32.03..34.03
      hat2 addBox(0,0,0,7,4,7)   offset(1.75,-4,2)        → Y_b 34.03..38.03
      hat3 addBox(0,0,0,4,4,4)   offset(1.75,-4,2)        → Y_b 38.03..42.03
      hat4 addBox(0,0,0,1,2,1, def .25) offset(1.75,-2,2) → Y_b 42.03..44.03
    Родинка `mole` (0.5³ после def -0.25) не поставляется: субтексельный куб,
    per-face UV дал бы нулевые грани. Заменена аддитивным кератиновым узлом.
    Раздельные конечности — из IllagerModel: ванильная ведьма имеет только
    скрещённый rig, ТЗ требует артикулированную руку с посохом / ходули-опоры.
    """
    illager_host(c)
    C(c, "host_hat_brim", "hat", [-5, 32.03, -5], [10, 2, 10], "robe", 0.008)
    C(c, "host_hat_2", "hat2", [-3.25, 34.03, -3], [7, 4, 7], "robe", 0.0082)
    C(c, "host_hat_3", "hat3", [-1.5, 38.03, -1], [4, 4, 4], "robe", 0.0084)
    C(c, "host_hat_4", "hat4", [0, 42.03, 0.75], [1.5, 2, 1.5], "robe", 0.0086)


def witch_groups():
    return illager_groups() + [
        ("hat", "head", [0, 34.03, 0]), ("hat2", "hat", [0, 34.03, 0]),
        ("hat3", "hat2", [0, 38.03, 0]), ("hat4", "hat3", [0, 42.03, 0])]


def ravager_host(c):
    """RavagerModel.createBodyLayer, повороты свёрнуты в мировые координаты.

    neck addBox(-5,-1,-18,10,10,18) offset(0,-7,5.5)        → Y_b 22..32, Z -12.5..5.5
    head addBox(-8,-20,-14,16,20,16) offset(0,16,-17)@neck  → Y_b 15..35, Z -25.5..-9.5
    snout addBox(-2,-6,-18,4,8,4)                          → Y_b 13..21, Z -29.5..-25.5
    mouth addBox(-8,0,-16,16,3,16) offset(0,-2,2)@head     → Y_b 14..17
    body addBox(-7,-10,-7,14,16,20) offset(0,1,2) rotX 90° → Y_b 16..36, Z -8..8
    body2 addBox(-6,6,-7,12,13,18)      тот же поворот      → Y_b 16..34, Z 8..21
    legs addBox(-4,0,-4,8,37,8) offset(±8,-13,-5|18)        → Y_b 0..37
    horns addBox(0,-14,-2,2,14,4) rotX 63° → дуга Y_b 27..37, Z -19..-33;
      разложены в осевую 3-ступенчатую цепь (гейт Д5 не учитывает rotation).
    """
    C(c, "host_neck", "neck", [-5, 22, -12.5], [10, 10, 18], "host", 0.004)
    C(c, "host_head", "head", [-8, 15, -25.5], [16, 20, 16], "host", 0.005)
    C(c, "host_snout", "head", [-2, 13, -29.5], [4, 8, 4], "host", 0.003)
    C(c, "host_mouth", "mouth", [-8, 14, -25.5], [16, 3, 16], "blood", 0.006)
    C(c, "host_body", "body", [-7, 16, -8], [14, 20, 16], "host", 0.0045)
    C(c, "host_body_rear", "body", [-6, 16, 8], [12, 18, 13], "host", 0.0055)
    for nm, px, pz in (("right_front_leg", -8, -5), ("left_front_leg", 8, -5),
                       ("right_hind_leg", -8, 18), ("left_hind_leg", 8, 18)):
        C(c, "host_" + nm, nm, [px - 4, 0, pz - 4], [8, 37, 8], "host", 0.002)
    for side, sx in (("r", -10), ("l", 8)):
        pts = [[sx + 1, 29.5, -20.5], [sx + 1, 33.5, -24.5], [sx + 1, 36.5, -28.5]]
        chain(c, f"host_horn_{side}", f"horn_{side}", pts, "bone", 0.007, 3.0, taper=0.25)


def ravager_groups():
    return [("root", None, [0, 0, 0]),
            ("body", "root", [0, 23, 2]),
            ("neck", "body", [0, 31, 5.5]),
            ("head", "neck", [0, 15, -11.5]),
            ("mouth", "head", [0, 17, -9.5]),
            ("horn_r", "head", [-9, 29, -19.5]),
            ("horn_l", "head", [9, 29, -19.5]),
            ("right_front_leg", "root", [-8, 37, -5]),
            ("left_front_leg", "root", [8, 37, -5]),
            ("right_hind_leg", "root", [-8, 37, 18]),
            ("left_hind_leg", "root", [8, 37, 18])]


HOSTS = {"illager": (illager_groups, illager_host),
         "witch": (witch_groups, witch_host),
         "ravager": (ravager_groups, ravager_host)}


# ─────────────────────────── текстуры ───────────────────────────
def paint(lookup, cubes, W, H, seed):
    tone = np.full((H, W), np.nan); rid = np.zeros((H, W), int)
    matby = {c["bone"]: c["mat"] for c in cubes}
    rng = random.Random(seed)
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = matby.get(bn, "flesh"); salt = rng.randint(0, 99999)
        for yy in range(h):
            for xx in range(w):
                px, py = u + xx, v + yy
                if not (0 <= px < W and 0 <= py < H): continue
                vf = yy / max(h - 1, 1)
                sw = F.sinew(px, py, salt); mot = F.fbm(px * 0.3, py * 0.3, salt + 9)
                vn = F.vein(px, py, salt + 50)
                if mat == "host":
                    t = 0.30 + 0.26 * sw + 0.14 * (1 - vf) + (mot - 0.5) * 0.18
                    if vn > 0.58: t -= 0.20 * vn
                    if F.fbm(px * 1.7, py * 1.7, salt + 23) > 0.85: t -= 0.16
                elif mat == "robe":
                    t = 0.22 + 0.22 * sw + 0.10 * (1 - vf) + (mot - 0.5) * 0.16
                    if F.fbm(px * 0.9, py * 2.6, salt + 4) > 0.72: t += 0.20
                    if vn > 0.66: t -= 0.14
                elif mat == "bone":
                    t = 0.34 + 0.50 * (1 - vf) + (F.fbm(px * 0.6, py * 0.6, salt) - 0.5) * 0.22
                    if F.fbm(px * 1.5, py * 1.5, salt + 5) > 0.76: t -= 0.28
                    if F.fbm(px * 2.3, py * 2.3, salt + 11) > 0.86: t += 0.18
                elif mat == "chitin":
                    t = 0.26 + 0.34 * abs(math.sin((py + salt % 11) * 0.7)) + (mot - 0.5) * 0.20
                    if F.fbm(px * 2.0, py * 2.0, salt + 13) > 0.80: t += 0.22
                    if vn > 0.60: t -= 0.18
                elif mat == "blood":
                    t = 0.28 + 0.34 * sw + (mot - 0.5) * 0.20
                    if vn > 0.5: t -= 0.22 * vn
                elif mat == "sclera":
                    t = 0.55 + 0.28 * F.fbm(px * 0.4, py * 0.4, salt) + (sw - 0.5) * 0.10
                    if vn > 0.6: t -= 0.12
                elif mat in ("spore", "acid"):
                    r = math.hypot((px - u - w / 2) / max(w / 2, 1), (py - v - h / 2) / max(h / 2, 1))
                    t = 0.40 + 0.34 * max(0.0, 1 - r) + 0.18 * F.fbm(px * 0.7, py * 0.7, salt)
                    if F.fbm(px * 2.4, py * 2.4, salt + 17) > 0.82: t += 0.20
                elif mat == "nerve":
                    t = 0.40 + 0.40 * abs(math.sin((px + salt % 7) * 1.05)) + (mot - 0.5) * 0.14
                    if vn > 0.55: t += 0.16
                elif mat == "bile":
                    t = 0.32 + 0.30 * sw + (mot - 0.5) * 0.22
                    if vn > 0.52: t -= 0.20
                elif mat == "brown":
                    t = 0.30 + 0.32 * sw + 0.14 * (1 - vf) + (mot - 0.5) * 0.18
                else:
                    t = 0.28 + 0.34 * sw + 0.16 * (1 - vf) + (mot - 0.5) * 0.16
                    if vn > 0.55: t -= 0.22 * vn
                    if F.fbm(px * 1.6, py * 1.6, salt + 21) > 0.84: t -= 0.14
                tone[py, px] = max(0, min(1, t)); rid[py, px] = MAT[mat]
    return F.flesh_tex(tone, rid, W, H, names=NAMES)


def emissive(lookup, ops, W, H):
    """ops: ('rect'|'line', bone, face, ..., color_tag). color_tag ∈ {r3, cyan}."""
    e = F.new_glow(W, H); ep = e.load()
    for op in ops:
        col = GLOW_COLORS[op[-1]]
        if op[0] == "rect":
            _, bn, f, fx, fy, fw, fh, _c = op
            if (bn, f) not in lookup: continue
            u, v, w, h = lookup[(bn, f)]
            x0 = u + int(fx * w); y0 = v + int(fy * h)
            for yy in range(y0, y0 + max(1, int(fh * h))):
                for xx in range(x0, x0 + max(1, int(fw * w))):
                    if 0 <= xx < W and 0 <= yy < H: ep[xx, yy] = col + (255,)
        elif op[0] == "line":
            _, bn, f, fx, fy0, fy1, _c = op
            if (bn, f) not in lookup: continue
            u, v, w, h = lookup[(bn, f)]; xx = u + int(fx * w)
            for yy in range(v + int(fy0 * h), v + int(fy1 * h)):
                if 0 <= xx < W and 0 <= yy < H: ep[xx, yy] = col + (255,)
    return e


def apply_dither(tex, glow, lookup, spec, seed):
    """Стохастический дизеринг альфы для «полупрозрачных» костей.

    Проектный стандарт альфы — строго 0/255. Полупрозрачность церебрального ядра
    (evoker B) достигается дизерингом покрытия, а не полутоном: альфа остаётся
    бинарной, пакет проходит alpha_audit --require-binary. Эмиссивная маска
    обнуляется там, где тексель выколот, иначе появятся px вне геометрии.
    """
    a = np.asarray(tex).copy(); g = np.asarray(glow).copy()
    rng = random.Random(seed)
    for (bn, f), (u, v, w, h) in lookup.items():
        if bn not in spec: continue
        cov = spec[bn]
        for yy in range(v, v + h):
            for xx in range(u, u + w):
                if not (0 <= yy < a.shape[0] and 0 <= xx < a.shape[1]): continue
                if a[yy, xx, 3] == 0: continue
                if rng.random() > cov:
                    a[yy, xx, 3] = 0; g[yy, xx, 3] = 0
    return Image.fromarray(a, "RGBA"), Image.fromarray(g, "RGBA")


def R(bn, f="north", fx=0.0, fy=0.0, fw=1.0, fh=1.0, col="r3"):
    return ("rect", bn, f, fx, fy, fw, fh, col)


def L(bn, f="north", fx=0.5, fy0=0.1, fy1=0.9, col="r3"):
    return ("line", bn, f, fx, fy0, fy1, col)


def all_faces(bn, col="r3", inset=0.0):
    return [R(bn, f, inset, inset, 1 - 2 * inset, 1 - 2 * inset, col)
            for f in ("north", "south", "east", "west", "up")]


# ─────────────────────────── UV с плотностью текселей ───────────────────────────
def allocate_uv_scaled(doc, scales=None, sizes=(128, 256, 512)):
    """Per-face UV даёт 1 тексель/юнит. Мелким ключевым поверхностям (зрачок,
    фасетки, жерла) этого мало — множитель выделяет им увеличенный прямоугольник
    атласа. Размер атласа авто-подбирается до отсутствия overflow."""
    scales = scales or {}
    for ts in sizes:
        d = doc["minecraft:geometry"][0]["description"]
        d["texture_width"] = ts; d["texture_height"] = ts
        rects = []
        for b in doc["minecraft:geometry"][0]["bones"]:
            for c in b.get("cubes", []):
                fs = gr.face_sizes(c["size"]); m = scales.get(b["name"], 1)
                for f in gr.FACES:
                    w, h = fs[f]
                    if w > 0 and h > 0:
                        rects.append(((b["name"], f), max(1, int(round(w * m))),
                                      max(1, int(round(h * m)))))
        placed, used, overflow = gr.pack_uv(rects, ts, ts, pad=0)
        if overflow: continue
        lookup = {}
        for b in doc["minecraft:geometry"][0]["bones"]:
            for c in b.get("cubes", []):
                for f in gr.FACES:
                    if (b["name"], f) in placed:
                        u, v, w, h = placed[(b["name"], f)]
                        c["uv"][f] = {"uv": [u, v], "uv_size": [w, h]}
                        lookup[(b["name"], f)] = (u, v, w, h)
        return lookup, False, ts, used / (ts * ts)
    return {}, True, sizes[-1], 1.0


# ─────────────────────────── проверки / ремонт ───────────────────────────
def aabb(c):
    i = c.get("inf", 0) or 0
    return ([c["origin"][k] - i for k in range(3)],
            [c["origin"][k] + c["size"][k] + i for k in range(3)])


def dead_report(cubes):
    bx = [(c["bone"], *aabb(c)) for c in cubes]
    out = []
    for n1, l1, h1 in bx:
        for n2, l2, h2 in bx:
            if n1 == n2: continue
            if all(l1[k] >= l2[k] - 1e-6 and h1[k] <= h2[k] + 1e-6 for k in range(3)):
                out.append((n1, n2)); break
    return out


def zfight_report(cubes, tol=0.02):
    bx = [(c["bone"], *aabb(c)) for c in cubes]
    hits = []
    for a in range(len(bx)):
        for b in range(a + 1, len(bx)):
            n1, l1, h1 = bx[a]; n2, l2, h2 = bx[b]
            if not all(min(h1[k], h2[k]) > max(l1[k], l2[k]) + 1e-6 for k in range(3)): continue
            for ax in range(3):
                oth = [k for k in range(3) if k != ax]
                if not all(min(h1[k], h2[k]) > max(l1[k], l2[k]) + 1e-6 for k in oth): continue
                for p1 in (l1[ax], h1[ax]):
                    for p2 in (l2[ax], h2[ax]):
                        if abs(p1 - p2) < tol: hits.append((n1, n2, ax))
    return hits


def repair_coplanar(cubes, tol=0.02, tries=600):
    """Микро-сдвиги против почти-компланарных граней. Сдвиг принимается ТОЛЬКО
    если не появились мёртвые кубы / floating и число конфликтов уменьшилось."""
    byn = {c["bone"]: c for c in cubes}
    moved = 0
    base_dead = len(dead_report(cubes)); base_fl = len(floating_check(cubes))
    for _ in range(tries):
        hits = zfight_report(cubes, tol)
        if not hits: break
        n1, n2, ax = hits[0]; done = False
        for pick in (n1, n2):
            c = byn[pick]
            for d in (0.037, -0.037, 0.073, -0.073, 0.111, -0.111):
                old = c["origin"][ax]; c["origin"][ax] = round(old + d, 4)
                ok = (len(zfight_report(cubes, tol)) < len(hits)
                      and len(dead_report(cubes)) <= base_dead
                      and len(floating_check(cubes)) <= base_fl)
                if ok:
                    c["pivot"][ax] = round(c["pivot"][ax] + d, 4); moved += 1; done = True; break
                c["origin"][ax] = old
            if done: break
        if not done: break
    return moved


def normalize_inflate(doc, host_names):
    seen = set()
    for b in doc["minecraft:geometry"][0]["bones"]:
        for cc in b.get("cubes", []):
            lo, hi = HOST_INF if b["name"] in host_names else ADD_INF
            v = round(min(hi, max(lo, cc["inflate"])), 5)
            k = 1
            while v in seen and k < 500:
                for sgn in (1, -1):
                    nv = round(v + sgn * k * 0.00002, 5)
                    if lo <= nv <= hi and nv not in seen: v = nv; break
                k += 1
            cc["inflate"] = v; seen.add(v)


# ─────────────────────────── сборка ───────────────────────────
REGISTRY = {}


def register(name, **kw):
    REGISTRY[name] = kw
    return kw


def snap20(anim):
    """Все ключи приводятся к сетке 20 fps (шаг 0.05 с) — требование ТЗ волны 2.

    Коллизии после округления разрешаются в пользу более позднего исходного
    времени, чтобы пик фазы не терялся. Замкнутость loop сохраняется: ключ на
    animation_length остаётся на нём же (все длины кратны 0.05)."""
    for a in anim["animations"].values():
        L = a["animation_length"]
        for ch in a["bones"].values():
            for prop, fr in list(ch.items()):
                if not isinstance(fr, dict):
                    continue
                out = {}
                for t in sorted(fr, key=float):
                    q = min(round(round(float(t) / 0.05) * 0.05, 2), L)
                    out[f"{q:.2f}"] = fr[t]
                ch[prop] = dict(sorted(out.items(), key=lambda kv: float(kv[0])))
    return anim


def grid20_report(anim):
    """Возвращает (число ключей, число ключей вне сетки, число незамкнутых loop)."""
    total = off = open_loop = 0
    for a in anim["animations"].values():
        L = a["animation_length"]
        for ch in a["bones"].values():
            for fr in ch.values():
                if not isinstance(fr, dict):
                    continue
                ts = sorted(float(x) for x in fr)
                total += len(ts)
                off += sum(1 for x in ts if abs(x / 0.05 - round(x / 0.05)) > 1e-6)
                if a.get("loop") and ts and abs(ts[-1] - L) > 1e-6:
                    open_loop += 1
    return total, off, open_loop


def build_one(name, verbose=True):
    v = REGISTRY[name]
    groups_fn, host_fn = HOSTS[v["host"]]
    cubes = []
    host_fn(cubes)
    v["build"](cubes)
    host_names = {c["bone"] for c in cubes if c["bone"].startswith("host_")}
    groups = groups_fn() + v["groups"]
    gn = {g[0] for g in groups}
    for c in cubes:
        assert c["bone"] not in gn, f"имя куба совпало с группой: {c['bone']}"
        assert c["parent"] in gn, f"нет родителя {c['parent']} для {c['bone']}"
    assert len({c["bone"] for c in cubes}) == len(cubes), "дубли имён кубов"

    moved = repair_coplanar(cubes)
    doc = assemble(cubes, groups, 128, v["ident"])
    geo = doc["minecraft:geometry"][0]
    for b in geo["bones"]:
        if b["name"] in v.get("rot", {}): b["rotation"] = v["rot"][b["name"]]
    normalize_inflate(doc, host_names)
    byn = {b["name"]: b["cubes"][0] for b in geo["bones"] if b.get("cubes")}
    for c in cubes:
        c["origin"] = list(byn[c["bone"]]["origin"]); c["inf"] = byn[c["bone"]]["inflate"]

    lookup, overflow, ts, fill = allocate_uv_scaled(doc, v.get("uv_scales", {}))
    tex = paint(lookup, cubes, ts, ts, v["seed"])
    e = emissive(lookup, v["ops"](), ts, ts)
    if v.get("dither"):
        tex, e = apply_dither(tex, e, lookup, v["dither"], v["seed"] + 77)
    anim = snap20({"format_version": "1.8.0", "animations": v["anims"]()})

    (ART / f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{name}.png")
    e.save(ART / f"textures/{name}_glowmask.png"); e.save(ART / f"textures/{name}_e.png")
    (ART / f"animations/{name}.animation.json").write_text(json.dumps(anim, ensure_ascii=False, indent=2))

    dead = dead_report(cubes); zf = zfight_report(cubes); fl = floating_check(cubes)
    allbones = {b["name"] for b in geo["bones"]}
    unknown = sorted({bn for a in anim["animations"].values() for bn in a["bones"] if bn not in allbones})
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); tot = sum(cnt.values())
    gpx = [p for p in e.get_flattened_data() if p[3] > 0]
    gcols = {tuple(p[:3]) for p in gpx}
    ys = [c["origin"][1] + c["size"][1] for c in cubes]
    add_inf = [c["inf"] for c in cubes if c["bone"] not in host_names]
    res = dict(name=name, cubes=len(cubes), bones=len(geo["bones"]), ts=ts, fill=fill,
               overflow=overflow, overlap=gr.uv_overlap(lookup), dead=len(dead),
               zfight=len(zf), floating=len(fl), moved=moved, unknown=unknown,
               glow_colors=gcols, glow_px=len(gpx), colors=len(cnt),
               top=cnt.most_common(1)[0][1] / tot, height=max(ys) / 16,
               add_inf=(min(add_inf), max(add_inf)), anims=list(anim["animations"]),
               host_cubes=len(host_names), keys=grid20_report(anim)[0],
               off_grid=grid20_report(anim)[1], open_loop=grid20_report(anim)[2])
    if verbose:
        print(f"\n=== {name} — «{v['title']}» ({v['role']}) ===")
        print(f"  кубов={res['cubes']} (хост {res['host_cubes']}) костей={res['bones']} "
              f"атлас={ts}² заполнение={fill:.1%} overflow={overflow} пересечений={res['overlap']}")
        print(f"  мёртвых={len(dead)} Z-fight={len(zf)} floating={len(fl)} микро-сдвигов={moved}")
        if dead: print("   DEAD:", dead[:6])
        if fl: print("   FLOAT:", fl[:8])
        print(f"  высота={res['height']:.2f} блока  inflate аддитив {res['add_inf'][0]:.5f}..{res['add_inf'][1]:.5f}")
        print(f"  диффуз цветов={res['colors']} топ={res['top']:.1%}  эмиссив={res['glow_px']}px {gcols}")
        print(f"  анимации={res['anims']} неизвестных костей={unknown}")
        print(f"  ключей={res['keys']} вне сетки 20fps={res['off_grid']} незамкнутых loop={res['open_loop']}")
    return res


def ok(r):
    return (not r["overflow"] and r["overlap"] == 0 and r["dead"] == 0
            and r["zfight"] == 0 and r["floating"] == 0 and not r["unknown"]
            and r["glow_colors"] <= {R3, CYAN} and r["glow_px"] > 0
            and r["colors"] >= 7 and r["top"] <= 0.35
            and ADD_INF[0] - 1e-9 <= r["add_inf"][0] and r["add_inf"][1] <= ADD_INF[1] + 1e-9
            and r["off_grid"] == 0 and r["open_loop"] == 0)
