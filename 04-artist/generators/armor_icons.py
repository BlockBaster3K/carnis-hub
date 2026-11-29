#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Иконки двух сетов брони (ШАГ 7 rev3, задача Директора №3).
Требования: (а) внутри сета иконки — ОДИН сет по частям (единый силуэт, единая палитра, общий язык деталей);
(б) иконки отражают реальные модели: нейро-резонаторная — сталь + кость + циан (гребень, резонатор, диски),
плотевая (Flayed Ones) — бордовая плоть + тёмный гребень + костяные рёбра/диски + циан-нервы + когти.
16x16, альфа строго {0,255}, ванильная читаемость силуэта.
"""
from __future__ import annotations
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
TI = ART / "textures" / "item"; TI.mkdir(parents=True, exist_ok=True)
CYAN = (0, 255, 255)

# ---------------- палитры сетов (якоря наших же моделей) ----------------
NEURO = {"out": (22, 28, 32), "base": (55, 64, 63), "lite": (86, 99, 105), "dark": (38, 47, 54),
         "accent": (115, 38, 48), "bone": (209, 196, 165), "bone_d": (150, 138, 112), "glow": CYAN}
FLESH = {"out": (26, 10, 16), "base": (102, 46, 63), "lite": (138, 66, 84), "dark": (62, 26, 38),
         "accent": (24, 14, 12), "bone": (226, 222, 214), "bone_d": (168, 162, 152), "glow": CYAN}


def canvas():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    return im, im.load()


def spans(px, rows, col):
    for y, x0, x1 in rows:
        for x in range(x0, x1 + 1): px[x, y] = (*col, 255)


def outline(im, px, out):
    """тёмный контур вокруг силуэта (ванильная читаемость на любом фоне)"""
    src = im.copy(); sp = src.load()
    for y in range(16):
        for x in range(16):
            if sp[x, y][3] > 0: continue
            near = any(0 <= x + dx < 16 and 0 <= y + dy < 16 and sp[x + dx, y + dy][3] > 0
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if near: px[x, y] = (*out, 255)


def shade(px, pal, y_top, y_bot):
    """мягкая вертикальная светотень внутри силуэта"""
    for y in range(16):
        for x in range(16):
            p = px[x, y]
            if p[3] == 0 or p[:3] == pal["out"]: continue
            if p[:3] not in (pal["base"], pal["lite"], pal["dark"], pal["accent"], pal["bone"], pal["bone_d"], pal["glow"]): continue
            if p[:3] != pal["base"]: continue
            t = (y - y_top) / max(1, y_bot - y_top)
            c = pal["lite"] if t < 0.28 else (pal["dark"] if t > 0.78 else pal["base"])
            px[x, y] = (*c, 255)


def helmet(pal, kind):
    im, px = canvas()
    rows = [(2, 5, 10), (3, 4, 11)] + [(y, 3, 12) for y in range(4, 10)]
    spans(px, rows, pal["base"])
    spans(px, [(10, 3, 5), (11, 3, 5), (12, 3, 5), (10, 10, 12), (11, 10, 12), (12, 10, 12)], pal["base"])
    shade(px, pal, 2, 12)
    if kind == "neuro":
        spans(px, [(1, 6, 9)], pal["bone"])                       # костяной гребень
        spans(px, [(0, 7, 8)], pal["bone_d"])
        spans(px, [(6, 4, 11), (7, 4, 11)], pal["glow"])           # циан-мембрана глаз
        spans(px, [(8, 4, 11)], pal["dark"])
        spans(px, [(5, 3, 3), (5, 12, 12), (9, 3, 3), (9, 12, 12)], pal["lite"])   # диски по бокам
        spans(px, [(10, 6, 9)], pal["dark"])                       # решётка челюсти
        spans(px, [(11, 7, 8)], pal["accent"])
    else:
        spans(px, [(1, 4, 5), (0, 7, 7), (1, 10, 11)], pal["accent"])   # тёмные тендрилы гребня
        spans(px, [(2, 6, 9)], pal["accent"])
        spans(px, [(4, 4, 4), (4, 7, 7), (4, 11, 11)], pal["bone_d"])   # черепные швы
        spans(px, [(7, 5, 5), (7, 10, 10)], pal["glow"])                # циан-глаза
        spans(px, [(8, 6, 9)], pal["dark"])
        spans(px, [(10, 6, 9), (11, 6, 9)], pal["dark"])                # лоскуты шеи
        spans(px, [(12, 4, 5), (12, 10, 11)], pal["accent"])
    outline(im, px, pal["out"])
    return im


def chestplate(pal, kind):
    im, px = canvas()
    spans(px, [(2, 4, 6), (2, 9, 11), (3, 3, 7), (3, 8, 12), (4, 2, 13)], pal["base"])
    spans(px, [(y, 1, 14) for y in range(5, 7)], pal["base"])
    spans(px, [(7, 1, 3), (8, 1, 3), (7, 12, 14), (8, 12, 14)], pal["base"])   # рукава (полное покрытие рук)
    spans(px, [(y, 4, 11) for y in range(7, 12)], pal["base"])
    spans(px, [(12, 5, 10), (13, 5, 10)], pal["base"])
    shade(px, pal, 2, 13)
    spans(px, [(y, 4, 4) for y in range(5, 12)], pal["dark"])      # боковые швы корпуса
    spans(px, [(y, 11, 11) for y in range(5, 12)], pal["dark"])
    if kind == "neuro":
        spans(px, [(6, 6, 9), (7, 6, 9), (8, 6, 9)], pal["glow"])   # ядро резонатора
        spans(px, [(5, 6, 9), (9, 6, 9)], pal["lite"])              # кольцо резонатора
        spans(px, [(1, 4, 6), (1, 9, 11)], pal["bone"])             # костяные шипы наплечников
        spans(px, [(7, 1, 3), (8, 1, 3), (7, 12, 14), (8, 12, 14)], pal["accent"])  # плотевые наручи
        spans(px, [(11, 5, 10)], pal["accent"])
        spans(px, [(5, 1, 3), (5, 12, 14)], pal["lite"])
    else:
        for y in (6, 8, 10):                                        # костяные рёбра
            spans(px, [(y, 5, 5), (y, 10, 10)], pal["bone"])
            spans(px, [(y, 6, 9)], pal["bone_d"])
        spans(px, [(7, 7, 8), (9, 7, 8), (11, 7, 8)], pal["glow"])   # циан-диски хребта
        spans(px, [(2, 4, 6), (3, 3, 5)], pal["accent"])             # карапакс плеча
        spans(px, [(7, 1, 3), (8, 1, 3), (7, 12, 14), (8, 12, 14)], pal["dark"])
        spans(px, [(12, 5, 10), (13, 5, 10)], pal["accent"])         # поясничные лоскуты
    outline(im, px, pal["out"])
    return im


def leggings(pal, kind):
    im, px = canvas()
    spans(px, [(y, 3, 12) for y in range(2, 5)], pal["base"])
    spans(px, [(y, 3, 7) for y in range(5, 9)] + [(y, 8, 12) for y in range(5, 9)], pal["base"])
    spans(px, [(y, 3, 6) for y in range(9, 14)] + [(y, 9, 12) for y in range(9, 14)], pal["base"])
    shade(px, pal, 2, 13)
    spans(px, [(y, 7, 8) for y in range(5, 9)], pal["out"])          # разделение ног
    spans(px, [(4, 3, 12)], pal["dark"])                             # пояс
    if kind == "neuro":
        spans(px, [(5, 3, 4), (6, 3, 4), (5, 11, 12), (6, 11, 12)], pal["accent"])   # пучки бёдер
        spans(px, [(8, 4, 5), (8, 10, 11)], pal["glow"])                             # циан-ядра колен
        spans(px, [(9, 3, 6), (9, 9, 12)], pal["lite"])                              # щитки колен
        spans(px, [(11, 4, 4), (11, 11, 11)], pal["bone"])                           # костяной гребень голени
    else:
        spans(px, [(5, 3, 6), (6, 3, 6), (5, 9, 12), (6, 9, 12)], pal["dark"])       # обмотки бёдер
        spans(px, [(7, 4, 5), (7, 10, 11)], pal["bone_d"])                           # костяные шпоры колен
        spans(px, [(9, 4, 5), (9, 10, 11)], pal["glow"])                             # циан-нервы
        spans(px, [(12, 3, 4), (12, 11, 12)], pal["accent"])
    outline(im, px, pal["out"])
    return im


def boots(pal, kind):
    im, px = canvas()
    spans(px, [(y, 3, 6) for y in range(4, 8)] + [(y, 9, 12) for y in range(4, 8)], pal["base"])
    spans(px, [(8, 2, 6), (9, 2, 6), (8, 9, 13), (9, 9, 13)], pal["base"])
    spans(px, [(y, 1, 6) for y in range(10, 13)] + [(y, 9, 14) for y in range(10, 13)], pal["base"])
    shade(px, pal, 4, 12)
    spans(px, [(12, 1, 6), (12, 9, 14)], pal["dark"])                 # подошва
    if kind == "neuro":
        spans(px, [(8, 2, 6), (8, 9, 13)], pal["accent"])             # плотевый ободок щиколотки
        spans(px, [(10, 1, 2), (10, 13, 14)], pal["glow"])            # циан-когти носков
        spans(px, [(11, 1, 1), (11, 14, 14)], pal["bone"])            # костяные шпоры
        spans(px, [(6, 3, 6), (6, 9, 12)], pal["lite"])
    else:
        spans(px, [(8, 2, 6), (8, 9, 13)], pal["dark"])               # манжеты
        spans(px, [(9, 3, 4), (9, 11, 12)], pal["glow"])              # циан-нервы
        spans(px, [(11, 1, 2), (11, 13, 14)], pal["bone"])            # костяные когти
        spans(px, [(10, 1, 1), (10, 14, 14)], pal["bone_d"])
        spans(px, [(6, 4, 5), (6, 10, 11)], pal["accent"])
    outline(im, px, pal["out"])
    return im


SETS = {"neuro_resonator": (NEURO, "neuro"), "fleshbound": (FLESH, "flesh")}
BUILD = {"helmet": helmet, "chestplate": chestplate, "leggings": leggings, "boots": boots}


def main():
    for setname, (pal, kind) in SETS.items():
        for part, fn in BUILD.items():
            im = fn(pal, kind)
            alphas = sorted({p[3] for p in im.get_flattened_data()})
            assert alphas in ([0, 255], [255]), f"{setname}_{part}: альфа {alphas}"
            im.save(TI / f"{setname}_{part}.png")
            used = len({p[:3] for p in im.get_flattened_data() if p[3] > 0})
            print(f"{setname}_{part}.png  16x16  alpha={alphas}  цветов={used}")


if __name__ == "__main__":
    main()
