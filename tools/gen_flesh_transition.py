#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор fade-текстур перехода плоти (модель «переход — состояние блока»).

Зачем. Владелец 2026-11-23: «переход это не блок». Переход — это грань
*самого* блока плоти: лицевая грань полностью копирует текстуру соседа
старшего тира, а четыре прилегающие грани получают плавную кромку той же
высоты, что растительность на боковых гранях дёрна.

Этот скрипт создаёт для каждой из 16 комбинаций (4 тира × 4 варианта)
текстуру `block/<tier>_fade_v<n>.png`: те же пиксели, что в `<tier>_<n>.png`,
но с альфа-градиентом, привязанным к верхнему краю (откуда грань соприкасается
с господствующим соседом): знак альфы максимален у края и плавно уходит в
ноль ровно на высоте «растительности» дёрна (16 строк из 64 = 4 из 16,
~25 % грани, как растительность дёрна на боковой грани).

Текстуры процедурные 16-цветовой генерации не являются: это строго 1:1 копии
исходных пикселей, без перекраса и добавления шума.
"""
import io
import sys
from PIL import Image
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEX = ROOT / "06-build/3.17.0-src/src/main/resources/assets/carnis/textures/block"

TIERS = ["charred_flesh", "living_flesh", "fireproof_flesh", "ossified_flesh"]
FADE_ROWS = 16   # 16 из 64 строк = 4 из 16 игровых пикселей — как растительность дёрна
SIZE = 64


def alpha_for_row(row):
    # Плавное линейное затухание: ряд 0 — полностью непрозрачен,
    # ряд FADE_ROWS-1 — почти прозрачен, дальше — прозрачно.
    if row >= FADE_ROWS:
        return 0
    if FADE_ROWS <= 1:
        return 255
    return round(255 * (1 - row / FADE_ROWS))


def main():
    if not TEX.is_dir():
        print("нет каталога текстур:", TEX)
        return 1
    made = []
    for tier in TIERS:
        for n in range(4):
            src = TEX / f"{tier}_{n}.png"
            if not src.is_file():
                print("ОТСУТСТВУЕТ:", src)
                return 1
            im = Image.open(src).convert("RGBA")
            if im.size != (SIZE, SIZE):
                print("НЕВЕРНЫЙ РАЗМЕР", src, im.size)
                return 1
            px = im.load()
            out = Image.new("RGBA", (SIZE, SIZE))
            po = out.load()
            for y in range(SIZE):
                a = alpha_for_row(y)
                for x in range(SIZE):
                    r, g, b, _a = px[x, y]
                    po[x, y] = (r, g, b, a)
            dst = TEX / f"{tier}_fade_v{n}.png"
            out.save(dst)
            made.append(dst.name)
    print("сгенерировано текстур fade:", len(made))
    for name in sorted(made):
        print(" ", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
