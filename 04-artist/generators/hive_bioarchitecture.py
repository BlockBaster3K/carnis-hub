#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""БИО-АРХИТЕКТУРА И ФЛОРА УЛЬЯ, ЧАСТЬ 1 — структуры мутации.

ТЗ 2026-11-30. Решения Директора (ask_user):
  * ФОРМАТ — ванильные Java Block Model JSON (`elements`), НЕ Bedrock geo.
    Multipart для бастиона и 4 стейта шпиля нативны, BlockEntity не нужен.
    Строка ТЗ про format_version 1.12.0 / тексель 1:1 к Java-моделям неприменима.
  * ЭМИССИВ — ЦИАН #00FFFF везде; пункт ТЗ про Р-3 отменён целиком.

ТЕКСЕЛЬ. В Java-моделях `uv` живёт в пространстве 0..16 и растягивается на всю
текстуру. При 64x64 диапазон uv, равный габариту грани в вокселях, даёт ровно
4 px на воксель — повышенная детализация с равномерной плотностью.

ВАЖНО: множитель texsize/16 (как в master_overhaul_step3.face_uv) выводит UV за
пределы 0..16 — в готовом tendon_spikes.json максимум 64.0, текстура сэмплится
за спрайтом. Здесь множителя нет, все UV обрезаны в [0,16]. Дефект прошлой
сдачи флагается в отчёте, чужие ассеты не правятся.

Раскладка: blockmodels/ (Java-модели), blockstates/, textures/block/.
"""
from __future__ import annotations

import json
import math
import zlib
import random
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools"))
sys.path.insert(0, str(ART / "generators"))
import flesh_palette as F                                      # noqa: E402
import geo_render as gr                                        # noqa: E402

BM = ART / "blockmodels"; BM.mkdir(exist_ok=True)
BS = ART / "blockstates"; BS.mkdir(exist_ok=True)
TB = ART / "textures" / "block"; TB.mkdir(parents=True, exist_ok=True)
TS = 64
GLOW = (0, 255, 255, 255)
FACES = ("up", "down", "north", "south", "east", "west")
NAMES = ["flesh", "brown", "bone", "blood"]
MAT = {m: i for i, m in enumerate(NAMES)}


# ============================ КАРКАС МОДЕЛИ ============================
def el(frm, to, mat="flesh", uv=(0.0, 0.0), glow=None, shade=True, rot=None, faces=None):
    """Элемент Java-модели. uv — начало патча в единицах 0..16 (=4 px при 64²).

    Все грани элемента сэмплируют ОДИН патч: боковые берут w×h / d×h, верх/низ
    w×d от того же начала. Плотность равномерная, растяжения нет; патчи
    разных элементов могут перекрываться — это нормально для блочных моделей
    (так же работает vanilla cube_all).

    rot — поворот элемента {origin,axis,angle,rescale} (cross-модели, 45°).
    faces — подмножество граней (cross: только 2 большие грани плоскости).
    """
    return dict(frm=list(frm), to=list(to), mat=mat, uv=list(uv), glow=glow,
                shade=shade, rot=rot, faces=faces)


def face_rect(e, face):
    """Прямоугольник грани в uv-единицах 0..16, обрезан по границам текстуры."""
    f, t = e["frm"], e["to"]
    w, h, d = t[0] - f[0], t[1] - f[1], t[2] - f[2]
    if face in ("up", "down"):
        a, b = w, d
    elif face in ("north", "south"):
        a, b = w, h
    else:
        a, b = d, h
    ox, oy = e["uv"]
    u1 = max(0.0, min(16.0, ox)); v1 = max(0.0, min(16.0, oy))
    u2 = max(0.0, min(16.0, ox + a)); v2 = max(0.0, min(16.0, oy + b))
    return [round(u1, 3), round(v1, 3), round(u2, 3), round(v2, 3)]


def write_model(name, elements, texname=None, render_type="cutout", ao=True):
    tn = texname or name
    is_cross = any(e.get("rot") for e in elements)
    els = []
    for e in elements:
        use_faces = e.get("faces") or FACES
        faces = {}
        for f in use_faces:
            # cross-плоскость: полная текстура 0..16 на большую грань
            uv = [0.0, 0.0, 16.0, 16.0] if e.get("rot") else face_rect(e, f)
            faces[f] = {"texture": "#all", "uv": uv}
        ee = {"from": e["frm"], "to": e["to"], "shade": e["shade"], "faces": faces}
        if e.get("rot"):
            ee["rotation"] = e["rot"]
        els.append(ee)
    model = {"parent": "minecraft:block/block",
             "render_type": f"minecraft:{render_type}",
             "ambientocclusion": False if is_cross else ao,
             "textures": {"particle": f"carnis:block/{tn}", "all": f"carnis:block/{tn}"},
             "elements": els}
    (BM / f"{name}.json").write_text(json.dumps(model, ensure_ascii=False, indent=2))
    return model


# ============================ ГЕОМЕТРИЯ 4 СТРУКТУР ============================
# Cross-модель (Директор): две 2D-плоскости крест-накрест (X сверху), пиксель-арт
# свисающих жгутов с прозрачным фоном — аналог vanilla cross / weeping vines.
_CROSS_ROT = {"origin": [8, 8, 8], "axis": "y", "angle": 45, "rescale": True}


def _cross_planes():
    """Две пересекающиеся плоскости под 45° (X). Толщина 0.2 для гейта G3 (>0)."""
    return [el([0.8, 0.0, 7.9], [15.2, 16.0, 8.1], "flesh", (0.0, 0.0),
               shade=False, rot=_CROSS_ROT, faces=["north", "south"]),
            el([7.9, 0.0, 0.8], [8.1, 16.0, 15.2], "flesh", (0.0, 0.0),
               shade=False, rot=_CROSS_ROT, faces=["east", "west"])]


def spore_body():
    """Свисающий жгут: cross-плоскости с пиксель-артом сухожилий (растёт с потолка)."""
    return _cross_planes()


def spore_tip():
    """Терминальный сегмент: cross-плоскости, пиксель-арт со споровой железой внизу."""
    return _cross_planes()


# Анти-Z-Fighting: стеки плоти перекрываются на 0.2 вокселя на стыках (низ
# сегмента заходит в верх предыдущего), костяные детали выступают наружу с
# зазором >= 0.1 от любой грани плоти. Стыки блоков: низ сегмента y=-0.2.
def pylon_base():
    """Основание 14x16x14: кратер плоти + 4 выступающих костяных упора."""
    E = [el([2.0, 0.0, 2.0], [14.0, 9.0, 14.0], "flesh", (0.0, 0.0)),
         el([3.0, 8.8, 3.0], [13.0, 16.2, 13.0], "flesh", (0.0, 0.0),
            glow=[(6.4, 0.0, 1.2, 6.0)])]
    for x, z in ((0.0, 0.0), (12.5, 0.0), (0.0, 12.5), (12.5, 12.5)):
        E.append(el([x, 0.1, z], [x + 3.5, 7.0, z + 3.5], "bone", (13.0, 0.0)))
    return E


def pylon_lower():
    """Нижняя треть 10x16x10: витой ствол, 4 спиральных ребра выступают наружу."""
    E = [el([3.5, -0.2, 3.5], [12.5, 4.2, 12.5], "flesh", (0.0, 0.0)),
         el([4.0, 4.0, 3.2], [12.0, 8.2, 12.8], "flesh", (0.0, 4.0)),
         el([3.2, 8.0, 4.0], [12.8, 12.2, 12.0], "flesh", (0.0, 8.0)),
         el([4.2, 12.0, 4.2], [11.8, 16.2, 11.8], "flesh", (0.0, 12.0))]
    # спираль: 4 ребра на разных высотах/сторонах, каждое выступает за ствол
    spiral = [(7.0, 1.0, 2.6, 9.0, 3.0, 3.6), (12.4, 5.0, 7.0, 13.4, 7.0, 9.0),
              (7.0, 9.0, 12.4, 9.0, 11.0, 13.4), (2.6, 13.0, 7.0, 3.6, 15.0, 9.0)]
    for x0, y0, z0, x1, y1, z1 in spiral:
        E.append(el([x0, y0, z0], [x1, y1, z1], "blood", (10.0, 0.0),
                    glow=[(0.0, 0.0, 1.0, 2.0)]))
    return E


def pylon_upper():
    """Верхняя треть 6x16x6: тонкий стебель нервного волокна + выступающая жила."""
    return [el([5.5, -0.2, 5.5], [10.5, 6.2, 10.5], "flesh", (0.0, 0.0)),
            el([6.0, 6.0, 5.8], [10.0, 12.2, 10.2], "flesh", (0.0, 6.0)),
            el([6.4, 12.0, 6.4], [9.6, 16.2, 9.6], "flesh", (0.0, 12.0)),
            el([5.2, 1.5, 7.4], [6.1, 14.5, 8.6], "blood", (10.0, 0.0),
               glow=[(0.0, 0.0, 0.9, 13.0)])]


def pylon_crown():
    """Вершина 8x16x8: двурогий костяной камертон + синаптический узел (зазоры)."""
    return [el([6.5, -0.2, 6.5], [9.5, 5.2, 9.5], "flesh", (0.0, 0.0)),
            el([5.5, 5.0, 5.5], [10.5, 8.2, 10.5], "bone", (10.0, 0.0)),
            el([4.2, 8.0, 6.8], [6.2, 16.0, 9.2], "bone", (10.0, 0.0)),
            el([9.8, 8.0, 6.8], [11.8, 16.0, 9.2], "bone", (10.0, 0.0)),
            el([6.4, 9.2, 7.4], [9.6, 10.1, 8.6], "bone", (13.5, 0.0)),
            el([6.8, 10.2, 6.8], [9.2, 13.6, 9.2], "blood", (5.0, 0.0),
               glow=[(0.0, 0.0, 2.4, 3.4)])]


# Герметичная чаша (Директор: убрать щели, сок удерживается). Стенка СПЛОШНАЯ
# (без ступеней), внутренний край z=6 высотой 12 > уровня сока y=5. Соседние
# сегменты смыкаются заподлицо по x; угол — L-образная сплошная стенка.
# Анти-Z-Fighting котлована: полка дна имеет низ y=0.1 (зазор от стенки y=0),
# угловые части разнесены по высоте (низ 0.1, верх 11.9), дно — СПЛОШНАЯ плита
# без накладного рельефа (поры/вены — в текстуре и glow, не геометрией).
def crucible_rim():
    """Борт: стенка ПЛОТИ (z=6..16, h=12) + полка дна (z=0..5.9, зазор 0.1 от
    стенки → части не перекрываются, нет компланарных граней) + костяные полосы."""
    E = [el([0.0, 0.0, 6.0], [16.0, 12.0, 16.0], "flesh", (0.0, 0.0),
            glow=[(2.0, 1.0, 3.0, 2.0), (9.0, 2.0, 3.0, 2.0), (5.0, 5.0, 2.5, 1.5)]),
         el([0.0, 0.0, 0.0], [16.0, 3.0, 5.9], "flesh", (0.0, 8.0)),
         el([0.1, 11.8, 14.6], [15.9, 13.0, 15.8], "bone", (0.0, 0.0))]
    for x in (2.0, 7.0, 12.0):
        E.append(el([x, 2.0, 15.8], [x + 1.6, 11.0, 16.4], "bone", (0.0, 0.0)))
    return E


def crucible_corner():
    """Угол: L-стенка ЮГ (z=6..16) + ВОСТОК (x=6..16, z=0..5.9) + полка дна
    (x=0..5.9, z=0..5.9). Части разнесены зазором 0.1 → нет Z-Fighting."""
    E = [el([0.0, 0.0, 6.0], [16.0, 12.0, 16.0], "flesh", (0.0, 0.0),
            glow=[(2.0, 1.0, 3.0, 2.0), (9.0, 2.0, 3.0, 2.0)]),
         el([6.0, 0.0, 0.0], [16.0, 12.0, 5.9], "flesh", (0.0, 0.0),
            glow=[(1.0, 1.0, 2.5, 2.0)]),
         el([0.0, 0.0, 0.0], [5.9, 3.0, 5.9], "flesh", (8.0, 8.0)),
         el([0.1, 11.8, 14.6], [15.9, 13.0, 15.8], "bone", (0.0, 0.0)),
         el([14.6, 11.8, 0.1], [15.8, 13.0, 5.8], "bone", (0.0, 0.0)),
         el([12.0, 2.0, 15.8], [13.6, 11.0, 16.4], "bone", (0.0, 0.0)),
         el([15.8, 2.0, 12.0], [16.4, 11.0, 13.6], "bone", (0.0, 0.0))]
    return E


def crucible_floor():
    """Дно — СПЛОШНАЯ плита плоти (без накладного рельефа → нет Z-Fighting).
    Дренажные поры и вены — в текстуре (flesh-шум) и glow (циан-точки пор)."""
    return [el([0.0, 0.0, 0.0], [16.0, 3.0, 16.0], "flesh", (0.0, 0.0),
               glow=[(3.0, 6.0, 1.4, 1.4), (10.0, 5.0, 1.4, 1.4), (7.0, 12.0, 1.4, 1.4),
                     (1.5, 2.5, 12.0, 0.8), (2.5, 9.5, 11.0, 0.8)])]


def barricade_post():
    """Серповидное ребро 24 вокселя (1.5 блока): искривлено к +x, сечение ребра
    плоское (шире по z), сужается к острию. Не прямой столб — органическая кость.
    Сегменты перекрываются на 0.2 (анти-Z-Fighting), каждый ≤6.2 выс (uv<=16)."""
    return [el([3.0, 0.0, 4.0], [13.0, 3.5, 12.0], "flesh", (8.0, 8.0)),
            el([6.5, 3.0, 6.0], [9.5, 9.0, 10.0], "bone", (0.0, 0.0)),
            el([7.0, 8.8, 5.5], [9.8, 15.0, 9.5], "bone", (4.0, 0.0)),
            el([8.0, 14.8, 5.0], [10.5, 21.0, 8.5], "bone", (8.0, 0.0)),
            el([9.5, 20.8, 4.5], [11.5, 24.0, 7.0], "bone", (12.0, 0.0),
               glow=[(0.0, 0.0, 1.5, 1.0)])]


def barricade_side():
    """Сухожильные струны крест-накрест с провисанием и неровными зазубринами.
    Ориентировано на СЕВЕР (z 0..8); blockstate поворачивает на 90/180/270."""
    E = [el([7.1, 8.6, 0.0], [8.9, 10.2, 4.0], "blood", (0.0, 0.0)),
         el([7.1, 7.8, 4.0], [8.9, 9.6, 8.0], "blood", (0.0, 2.0)),
         el([7.1, 14.4, 0.0], [8.9, 16.0, 8.0], "blood", (0.0, 4.0)),
         # диагонали крест-накрест, неровные
         el([7.3, 9.8, 0.6], [8.7, 12.0, 4.2], "blood", (0.0, 6.0)),
         el([7.3, 11.6, 3.8], [8.7, 14.6, 7.4], "blood", (0.0, 8.0)),
         el([7.3, 12.4, 0.6], [8.7, 14.6, 4.0], "blood", (0.0, 10.0)),
         el([7.3, 9.4, 4.0], [8.7, 11.8, 7.4], "blood", (0.0, 12.0))]
    for z, y, h in ((1.4, 9.6, 2.6), (4.4, 15.0, 2.2), (6.4, 9.2, 3.0)):
        E.append(el([7.5, y, z], [8.5, y + h, z + 1.0], "bone", (12.0, 0.0),
                    glow=[(0.0, 1.4, 1.0, 1.0)]))
    return E


MODELS = {
    "spore_tendrils_body":   (spore_body,     "spore_tendrils_body"),
    "spore_tendrils_tip":    (spore_tip,      "spore_tendrils_tip"),
    "pylon_base":            (pylon_base,     "pylon_base"),
    "pylon_lower":           (pylon_lower,    "pylon_lower"),
    "pylon_upper":           (pylon_upper,    "pylon_upper"),
    "pylon_crown":           (pylon_crown,    "pylon_crown"),
    "crucible_rim":          (crucible_rim,   "crucible_rim"),
    "crucible_rim_corner":   (crucible_corner, "crucible_rim_corner"),
    "crucible_floor":        (crucible_floor, "crucible_floor"),
    "rib_barricade_post":    (barricade_post, "rib_barricade_post"),
    "rib_barricade_side":    (barricade_side, "rib_barricade_side"),
}


# ============================ ТЕКСТУРЫ ============================
CROSS_MODELS = {"spore_tendrils_body", "spore_tendrils_tip"}


def paint_tendril(name, tip):
    """Пиксель-арт свисающих жгутов для cross-модели (64², прозрачный фон).

    Текстура: верх (row 0) = верх блока (крепление к потолку), низ (row 63) =
    низ блока. Сухожилия растут сверху вниз, волнистые, сужаются к низу.
    У tip — споровая железа внизу (диффуз плоти/мембраны, циан только в glow)."""
    import numpy as np
    tone = np.full((TS, TS), np.nan)
    rid = np.zeros((TS, TS), int)
    rng = random.Random(zlib.crc32(name.encode()) % 99991)
    salt = rng.randint(0, 9999)
    # БЕСШОВНЫЙ вертикальный тайлинг (Директор: разрывы на стыках блоков).
    # Волна периодическая (период 64) → row 0 и row 64 совпадают; ширина без
    # сужения; жгуты полной высоты. Низ блока продолжает верх следующего.
    # (base_x, полуширина, фаза)
    strands = [(13, 2.2, 0.0), (29, 2.8, 1.2), (45, 2.2, 2.5), (21, 1.6, 0.7),
               (38, 1.6, 3.1)]
    tw = 2 * math.pi / TS                              # частота периода 64
    for bx, hw, ph in strands:
        for row in range(TS):
            cx = bx + 2.5 * math.sin(row * tw + ph)
            w = hw * (1 + 0.12 * math.sin(row * tw * 2 + ph))   # периодич. утолщения
            if tip and row > 44:                       # сходимость к железе (низ)
                cx = cx + (32 - cx) * (row - 44) / 19
                w = w * (1 - 0.5 * (row - 44) / 19)
            for px in range(int(cx - w - 1), int(cx + w + 2)):
                if not (0 <= px < TS):
                    continue
                d = abs(px - cx) / max(w, 0.6)
                if d > 1.0:
                    continue
                t = 0.30 + 0.42 * (1 - d) + (F.fbm(px * 0.4, row * 0.4, salt) - 0.5) * 0.20
                if F.vein(px, row, salt + 50, scale=0.3, width=0.08) > 0.6:
                    t -= 0.18                          # тёмная жила
                tone[row, px] = max(0.0, min(1.0, t))
                rid[row, px] = MAT["flesh"]
            # периодические боковые узелки (период 8 делит 64 → бесшовно)
            if row % 8 == 3 and not (tip and row > 44):
                side = 1 if (row // 8) % 2 == 0 else -1
                for k in range(1, 4):
                    px = int(round(cx + side * (w + k)))
                    rr = row + k // 2
                    if 0 <= px < TS and rr < TS:
                        tone[rr, px] = 0.34 + (F.fbm(px * 0.5, rr * 0.5, salt + 7) - 0.5) * 0.16
                        rid[rr, px] = MAT["flesh"]
    if tip:
        # каплевидная споровая железа внизу (мембрана brown), rows 46..62
        for row in range(46, 63):
            frac = (row - 46) / 16
            rw = 6.5 * math.sin(frac * math.pi) ** 0.7   # капля: шире в середине
            for px in range(int(32 - rw - 1), int(32 + rw + 2)):
                if not (0 <= px < TS):
                    continue
                d = abs(px - 32) / max(rw, 0.6)
                if d > 1.0:
                    continue
                t = 0.5 + 0.2 * (1 - d) + (F.fbm(px * 0.4, row * 0.4, salt + 31) - 0.5) * 0.14
                tone[row, px] = max(0.0, min(1.0, t))
                rid[row, px] = MAT["brown"]
    tex = F.flesh_tex(tone, rid, TS, TS, names=NAMES)
    tp = tex.load()
    for y in range(TS):
        for x in range(TS):
            if math.isnan(tone[y, x]):
                tp[x, y] = (0, 0, 0, 0)
    return tex


def tendril_glow(name, tip):
    """Glow cross-жгута: циан-точки спор на железе (tip); у body — редкие искры."""
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    px = img.load()
    rng = random.Random(zlib.crc32(name.encode()) % 99991)
    if tip:
        # кластер светящихся спор на железе (низ, rows 50..61)
        for cx, cy in ((28, 52), (36, 53), (32, 57), (26, 58), (38, 58), (32, 50),
                       (30, 60), (35, 60)):
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    if dx * dx + dy * dy <= 2 and 0 <= cx + dx < TS and 0 <= cy + dy < TS:
                        px[cx + dx, cy + dy] = GLOW
    else:
        for _ in range(5):
            cx, cy = rng.randint(8, 55), rng.randint(20, 60)
            px[cx, cy] = GLOW
    return img


def paint(name, elements):
    """Диффуз 64x64. Каждый uv-прямоугольник грани красится своим материалом.

    Порядок: крупные элементы сначала, детали поверх — поэтому мелкие костяные
    вставки читаются как включения в плоти, а не наоборот.
    """
    if name in CROSS_MODELS:
        return paint_tendril(name, name.endswith("_tip"))
    import numpy as np
    tone = np.full((TS, TS), np.nan)
    rid = np.zeros((TS, TS), int)
    alpha = np.ones((TS, TS), bool)
    rng = random.Random(zlib.crc32(name.encode()) % 99991)
    order = sorted(range(len(elements)),
                   key=lambda i: -(elements[i]["to"][0] - elements[i]["frm"][0])
                                 * (elements[i]["to"][1] - elements[i]["frm"][1]))
    for idx in order:
        e = elements[idx]
        mat = e["mat"]; salt = rng.randint(0, 9999)
        for face in FACES:
            u1, v1, u2, v2 = face_rect(e, face)
            x0, y0 = int(round(u1 * 4)), int(round(v1 * 4))
            x1, y1 = int(round(u2 * 4)), int(round(v2 * 4))
            for py in range(y0, min(y1, TS)):
                for px in range(x0, min(x1, TS)):
                    uf = (px - x0) / max(x1 - x0 - 1, 1)
                    vf = (py - y0) / max(y1 - y0 - 1, 1)
                    if mat == "bone":
                        # слоновая кость: светлая середина, холодные тени у краёв,
                        # продольная зернистость + пористые питы (не плоский бетон)
                        t = 0.62 + 0.26 * (1 - vf) + (F.fbm(px * 0.5, py * 0.5, salt) - 0.5) * 0.12
                        t += 0.06 * math.sin(px * 1.7 + F.fbm(px * 0.3, py * 0.3, salt + 3) * 3.0)
                        edge = min(uf, 1 - uf)
                        if edge < 0.12:
                            t -= 0.26 * (1 - edge / 0.12)
                        if F.value_noise(px * 1.1, py * 1.1, salt + 5) > 0.82:
                            t -= 0.22
                        rn = "bone"
                    elif mat == "brown":
                        # тонкая эластичная мембрана створок / споровой железы
                        cap = F.vein(px, py, salt + 31, scale=0.26, width=0.05)
                        t = 0.62 + 0.16 * (1 - abs(uf - 0.5) * 2)
                        t += (F.fbm(px * 0.4, py * 0.4, salt) - 0.5) * 0.10
                        for vv in (0.30, 0.66):
                            if abs(vf - vv) < 0.09:
                                t -= 0.24
                        if cap > 0.52:
                            t -= 0.20 * cap
                        rn = "brown"
                    elif mat == "blood":
                        t = 0.30 + 0.34 * F.sinew(px, py, salt, freq=0.55, warp=3.2)
                        t += (F.fbm(px * 0.28, py * 0.28, salt + 9) - 0.5) * 0.20
                        if F.vein(px, py, salt + 50) > 0.55:
                            t -= 0.18
                        rn = "blood"
                    else:
                        sw = F.sinew(px, py, salt, freq=0.62, warp=2.9)
                        mot = F.fbm(px * 0.30, py * 0.30, salt + 9)
                        vn = F.vein(px, py, salt + 50)
                        t = 0.26 + 0.36 * sw + 0.14 * (1 - vf) + (mot - 0.5) * 0.16
                        if vn > 0.58:
                            t -= 0.20 * vn
                        # микропоры жгута / дренажные поры дна
                        if F.value_noise(px * 0.9, py * 0.9, salt + 77) > 0.86:
                            t -= 0.26
                        rn = "flesh"
                    tone[py, px] = max(0.0, min(1.0, t))
                    rid[py, px] = MAT[rn]
    tex = F.flesh_tex(tone, rid, TS, TS, names=NAMES)
    # альфа строго 0/255: непрозрачно там, где хоть одна грань что-то писала
    tp = tex.load()
    for y in range(TS):
        for x in range(TS):
            if math.isnan(tone[y, x]):
                tp[x, y] = (0, 0, 0, 0)
    return tex


def paint_glow(name, elements):
    """Эмиссив: строго циан #00FFFF, прямоугольники заданы в uv-единицах
    относительно начала патча элемента."""
    if name in CROSS_MODELS:
        return tendril_glow(name, name.endswith("_tip"))
    img = Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    px = img.load()
    for e in elements:
        if not e["glow"]:
            continue
        ox, oy = e["uv"]
        for gx, gy, gw, gh in e["glow"]:
            x0 = int(round((ox + gx) * 4)); y0 = int(round((oy + gy) * 4))
            x1 = int(round((ox + gx + gw) * 4)); y1 = int(round((oy + gy + gh) * 4))
            for y in range(max(0, y0), min(TS, y1)):
                for x in range(max(0, x0), min(TS, x1)):
                    px[x, y] = GLOW
    return img


# ============================ BLOCKSTATES ============================
def write_blockstates():
    # 1. Споровые жгуты: булево свойство tip (конвенция spore_sprout/closed)
    (BS / "spore_tendrils.json").write_text(json.dumps({"variants": {
        "tip=false": {"model": "carnis:block/spore_tendrils_body"},
        "tip=true": {"model": "carnis:block/spore_tendrils_tip"}}}, indent=2))

    # 2. Шпиль: EnumProperty part = base|lower|upper|crown
    (BS / "synaptic_pylon.json").write_text(json.dumps({"variants": {
        f"part={p}": {"model": f"carnis:block/pylon_{p}"}
        for p in ("base", "lower", "upper", "crown")}}, indent=2))

    # 3. Котлован: part = rim|corner|floor + facing (для сборки чаш 3x3 / 5x5).
    # rim: модель парапета смотрит на ЮГ (+z); facing = внешняя нормаль парапета.
    # corner: модель занимает угол ВОСТОК+ЮГ; facing = первая стенка, вторая —
    #         на 90° по часовой (east->ЮВ, south->ЮЗ, west->СЗ, north->СВ).
    rim_rot = {"south": 0, "west": 90, "north": 180, "east": 270}
    cor_rot = {"east": 0, "south": 90, "west": 180, "north": 270}
    v = {}
    for fc, y in rim_rot.items():
        v[f"facing={fc},part=rim"] = {"model": "carnis:block/crucible_rim", "y": y, "uvlock": True}
    for fc, y in cor_rot.items():
        v[f"facing={fc},part=corner"] = {"model": "carnis:block/crucible_rim_corner", "y": y, "uvlock": True}
    for fc in rim_rot:
        v[f"facing={fc},part=floor"] = {"model": "carnis:block/crucible_floor"}
    (BS / "incubation_crucible.json").write_text(json.dumps({"variants": v}, indent=2))

    # 4. Бастион: multipart как ванильный fence / flesh_veins в репо
    mp = [{"apply": {"model": "carnis:block/rib_barricade_post"}}]
    for side, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
        mp.append({"when": {side: "true"},
                   "apply": {"model": "carnis:block/rib_barricade_side", "y": y, "uvlock": True}})
    (BS / "rib_barricade.json").write_text(json.dumps({"multipart": mp}, indent=2))

    # item-модели
    # display-трансформы по конвенции jar (models/item/nerve_pillar.json)
    def display(gui_scale=0.625):
        return {"gui": {"rotation": [30, 225, 0], "translation": [0, 0, 0],
                        "scale": [gui_scale] * 3},
                "ground": {"translation": [0, 3, 0], "scale": [0.25, 0.25, 0.25]},
                "fixed": {"scale": [0.5, 0.5, 0.5]},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0],
                                          "scale": [0.375, 0.375, 0.375]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0],
                                          "scale": [0.4, 0.4, 0.4]}}
    for nm, parent, gs in (("spore_tendrils", "spore_tendrils_tip", 0.625),
                           ("synaptic_pylon", "pylon_base", 0.625),
                           ("incubation_crucible", "crucible_rim", 0.625),
                           ("rib_barricade", "rib_barricade_post", 0.5)):
        doc = {"parent": f"carnis:block/{parent}", "display": display(gs)}
        (BM / f"{nm}_item.json").write_text(json.dumps(doc, indent=2))


# ============================ ПРЕВЬЮ-РЕНДЕР ============================
def to_geo(name, elements, ox=0.0, oy=0.0, oz=0.0, yaw=0):
    """Java-элементы -> geo для офлайн-рендера (geo_render). Смещение в вокселях,
    yaw кратен 90 — так собирается многблочная диорама."""
    bones = []
    for i, e in enumerate(elements):
        f, t = e["frm"], e["to"]
        if e.get("rot"):
            # cross-плоскость: тонкий куб на кости, повёрнутой на 45° вокруг центра
            origin = [f[0] + ox, f[1] + oy, f[2] + oz]
            size = [t[k] - f[k] for k in range(3)]
            uv = {face: {"uv": [0.0, 0.0], "uv_size": [64.0, 64.0]} for face in FACES}
            bones.append({"name": f"{name}_{i}", "parent": None,
                          "pivot": [8 + ox, 8 + oy, 8 + oz],
                          "rotation": [0, 45 + yaw, 0],
                          "cubes": [{"origin": origin, "size": size, "uv": uv, "inflate": 0}]})
            continue
        pts = [[f[0], f[1], f[2]], [t[0], t[1], t[2]]]
        if yaw:
            a = math.radians(yaw)
            ca, sa = round(math.cos(a)), round(math.sin(a))
            for p in pts:
                x, z = p[0] - 8, p[2] - 8
                p[0], p[2] = 8 + x * ca - z * sa, 8 + x * sa + z * ca
        lo = [min(pts[0][k], pts[1][k]) for k in range(3)]
        hi = [max(pts[0][k], pts[1][k]) for k in range(3)]
        origin = [lo[0] + ox, lo[1] + oy, lo[2] + oz]
        size = [hi[k] - lo[k] for k in range(3)]
        uv = {}
        for face in FACES:
            a = face_rect(e, face)
            uv[face] = {"uv": [a[0] * 4, a[1] * 4], "uv_size": [(a[2] - a[0]) * 4, (a[3] - a[1]) * 4]}
        bones.append({"name": f"{name}_{i}", "parent": None, "pivot": [0, 0, 0],
                      "cubes": [{"origin": origin, "size": size, "uv": uv, "inflate": 0}]})
    return bones


def render_scene(parts, out, yaw=35, canvas=560, ppu=9.0, glow_boost=1.6, edges=False):
    """parts: список (имя_модели, elements, ox, oy, oz, rot_y)."""
    # geo_render принимает одну текстуру на сцену: склеиваем текстуры частей
    # в атлас 64*N x 64 и сдвигаем U каждой части на k*64.
    n = len(parts)
    atlas = Image.new("RGBA", (TS * n, TS), (0, 0, 0, 0))
    atlas_g = Image.new("RGBA", (TS * n, TS), (0, 0, 0, 0))
    allbones = []
    for k, (name, els, ox, oy, oz, ry) in enumerate(parts):
        tex = Image.open(TB / f"{name}.png").convert("RGBA")
        gm = Image.open(TB / f"{name}_glowmask.png").convert("RGBA")
        atlas.paste(tex, (k * TS, 0)); atlas_g.paste(gm, (k * TS, 0))
        for b in to_geo(name, els, ox, oy, oz, ry):
            b["name"] = f"p{k}_{b['name']}"
            for c in b["cubes"]:
                for face in FACES:
                    c["uv"][face]["uv"][0] += k * TS
            allbones.append(b)
    doc = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.carnis.preview",
                        "texture_width": TS * n, "texture_height": TS},
        "bones": allbones}]}
    p = ART / "previews" / f"_scene_{out.stem}.geo.json"
    p.write_text(json.dumps(doc))
    b, c, _ = gr.load_geo(p)
    im = gr.render_model(b, c, atlas, glow=atlas_g, yaw_deg=yaw, canvas=canvas,
                         px_per_unit=ppu, glow_boost=glow_boost, gecko=True, edges=edges)
    p.unlink(missing_ok=True)
    return im


# ============================ СБОРКА ============================
def build_all():
    stats = {}
    for name, (fn, texname) in MODELS.items():
        els = fn()
        write_model(name, els, texname)
        tex = paint(name, els); tex.save(TB / f"{name}.png")
        gm = paint_glow(name, els); gm.save(TB / f"{name}_glowmask.png")
        gm.save(TB / f"{name}_e.png")
        cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0)
        tot = sum(cnt.values()) or 1
        gpx = sum(1 for p in gm.get_flattened_data() if p[3] > 0)
        gcols = {p[:3] for p in gm.get_flattened_data() if p[3] > 0}
        uvmax = max(max(face_rect(e, f)) for e in els for f in FACES)
        hmax = max(e["to"][1] for e in els)
        bad = [e for e in els if any(e["to"][k] - e["frm"][k] <= 0 for k in range(3))]
        stats[name] = dict(elements=len(els), colors=len(cnt), top=cnt.most_common(1)[0][1] / tot,
                           glow_px=gpx, glow_colors=sorted(gcols), uvmax=uvmax,
                           hmax=hmax, bad=len(bad))
        print(f"{name:24s} эл={len(els):2d} цветов={len(cnt):4d} топ={stats[name]['top']:5.1%} "
              f"glow={gpx:4d} uv_max={uvmax:5.2f} h={hmax:5.1f} дефектов={len(bad)}")
    write_blockstates()
    return stats


if __name__ == "__main__":
    build_all()
