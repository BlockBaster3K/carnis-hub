#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""blocks_iso_preview.py — статичный рендер дашборда тайлинга (PNG для отчёта).

Повторяет АФФИННУЮ математику вкладки «Диорама» один-в-один: грань куба — это
параллелограмм, текстура отображается на него обратным аффинным преобразованием
(PIL Image.transform берёт коэффициенты output->input, поэтому считаем обратную
матрицу). Порядок отрисовки — по глубине (x+y+z), как в canvas-версии.

Нужен потому, что в песочнице нет браузера: снять картинку дашборда напрямую
нельзя, а глазами проверить срез ландшафта обязательно.

Использование:
    .venv/bin/python 04-artist/tools/blocks_iso_preview.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
import biome_block_suite as G  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ART = Path(__file__).resolve().parents[1]
SRC = ART / "textures" / "block"
OUT = ART / "previews"
# Размер текселя читается из самого набора, а не константой: редакция 2 подняла
# блоки до 64x64 (разрешение Директора), и хардкод 16 резал бы кадр на четверть.
TS = G.TS


def tile(name, frame=0):
    im = Image.open(SRC / f"{name}.png").convert("RGBA")
    return im.crop((0, frame * TS, TS, (frame + 1) * TS))


def glow(name, frame=0):
    p = SRC / f"{name}_e.png"
    if not p.exists():
        return Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    im = Image.open(p).convert("RGBA")
    return im.crop((0, frame * TS, TS, (frame + 1) * TS))


def compose(name, frame, mode):
    d = tile(name, frame)
    if mode == "diffuse":
        return d
    g = glow(name, frame)
    if mode == "emissive":
        base = Image.new("RGBA", (TS, TS), (0, 0, 0, 255))
        base.alpha_composite(g)
        return base
    dark = Image.new("RGBA", (TS, TS), (0, 0, 0, 255))
    for y in range(TS):
        for x in range(TS):
            c = d.getpixel((x, y))
            dark.putpixel((x, y), (int(c[0] * .34), int(c[1] * .34), int(c[2] * .34), c[3]))
    dark.alpha_composite(g)
    return dark


def face(dst, tex, O, U, V, shade):
    """Аффинное отображение TSxTS на параллелограмм O + u*U + v*V."""
    det = U[0] * V[1] - V[0] * U[1]
    if abs(det) < 1e-9:
        return
    Ox, Oy = O
    a = TS * V[1] / det
    b = -TS * V[0] / det
    c = -TS * (V[1] * Ox - V[0] * Oy) / det
    d = -TS * U[1] / det
    e = TS * U[0] / det
    f = TS * (U[1] * Ox - U[0] * Oy) / det
    pts = [(Ox, Oy), (Ox + U[0], Oy + U[1]),
           (Ox + U[0] + V[0], Oy + U[1] + V[1]), (Ox + V[0], Oy + V[1])]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0 = int(min(xs)) - 1, int(min(ys)) - 1
    x1, y1 = int(max(xs)) + 2, int(max(ys)) + 2
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    # сдвиг системы координат в bbox
    cc = c + a * x0 + b * y0
    ff = f + d * x0 + e * y0
    # ФИЛЬТРАЦИЯ ПО МАСШТАБУ. Грань куба диорамы ~26 px при текстуре 64² —
    # NEAREST выбрасывает 85% текселей и даёт муар вместо фактуры. При уменьшении
    # берём BILINEAR, при увеличении — NEAREST, чтобы сохранить честные тексели.
    # MIP-УРОВЕНЬ: сначала усредняем текстуру до размера грани (BOX = площадь),
    # и только потом аффиним. Один BILINEAR при 64→26 всё равно алиасит, потому
    # что берёт 4 отсчёта из 64 текселей; предварительное усреднение убирает муар.
    tgt = max(2, int(round(math.sqrt(abs(det)))))
    if tgt < TS * 0.9:
        src = tex.resize((tgt, tgt), Image.BOX)
        k = tgt
        rs = Image.BILINEAR
    else:
        src, k, rs = tex, TS, Image.NEAREST
    a, b, cc = a * k / TS, b * k / TS, cc * k / TS
    d, e, ff = d * k / TS, e * k / TS, ff * k / TS
    warped = src.transform((w, h), Image.AFFINE, (a, b, cc, d, e, ff), resample=rs)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([(p[0] - x0, p[1] - y0) for p in pts], fill=255)
    if shade > 0:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, int(255 * shade)))
        warped = Image.alpha_composite(warped, sh)
    dst.alpha_composite(warped, (max(0, x0), max(0, y0))) if x0 >= 0 and y0 >= 0 else \
        dst.paste(warped, (x0, y0), mask)


def cube(dst, cx, cy, w, h, D, top, side, frame, mode):
    st = compose(side, frame, mode)
    tt = compose(top, frame, mode)
    face(dst, st, (cx - w, cy), (w, h), (0, D), .34)
    face(dst, st, (cx, cy + h), (w, -h), (0, D), .16)
    face(dst, tt, (cx - w, cy), (w, -h), (w, h), 0.0)


def scene():
    """Срез биома: ТРИ слоя породы (видна стратиграфия на сколе), бугор квадранта
    Плоти, некротическое дерево с крестовой кроной и желе-лужа у подножия.

    Единый источник сцены: этот же список вшивается в дашборд, поэтому PNG и
    вкладка «Диорама» показывают одно и то же и не расходятся при правках.
    """
    out = []
    add = lambda x, y, z, side, top=None: out.append(
        {"x": x, "y": y, "z": z, "side": side, "top": top or side})
    quad = ["living_flesh_block", "ossified_flesh_block",
            "fireproof_flesh_block", "charred_flesh_block"]
    # ── стратиграфия: камень → кость → перегной. Скол показывает все три слоя.
    for y in range(8):
        for x in range(8):
            add(x, y, 0, "calcified_stone")
            k = (x * 5 + y * 3) % 6
            add(x, y, 1, "porous_bone_block" if k < 3 else "calcified_stone")
            m = (x * 3 + y * 5) % 9
            add(x, y, 2, "veined_soil" if m < 6 else
                ("porous_bone_block" if m < 8 else "charred_flesh_block"))
    # ── бугор Плоти: ступени 4 → 2 → 1, четыре семьи квадранта
    for i, (x, y) in enumerate([(2, 2), (3, 2), (2, 3), (3, 3)]):
        add(x, y, 3, quad[i])
    add(3, 2, 4, "living_flesh_block")
    add(2, 3, 4, "ossified_flesh_block")
    add(3, 3, 5, "living_flesh_block")
    # ── некротическое дерево: ствол 4 блока, крона крестом (не «столешница»)
    tx, ty = 6, 5
    for z in range(3, 7):
        add(tx, ty, z, "necrotic_log_side", "necrotic_log_top")
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        add(tx + dx, ty + dy, 6, "spore_membrane_leaves")
    add(tx, ty, 7, "spore_membrane_leaves")
    # ── желе-лужа и костяной выступ у подножия
    add(1, 6, 3, "flesh_membrane_block")
    add(2, 6, 3, "flesh_membrane_block")
    add(1, 5, 3, "porous_bone_block")
    add(5, 1, 3, "fireproof_flesh_block")
    return out


def bounds(cells, w):
    """Габарит сцены в экранных координатах — чтобы не оставлять пустое поле."""
    h, D = w // 2, w
    xs, ys = [], []
    for c in cells:
        cx = (c["x"] - c["y"]) * w
        cy = (c["x"] + c["y"]) * h - c["z"] * D
        xs += [cx - w, cx + w]
        ys += [cy, cy + h + D]
    return min(xs), min(ys), max(xs), max(ys)


def render(mode, w=30, frame=0, cells=None):
    h, D = w // 2, w
    cells = cells if cells is not None else scene()
    x0, y0, x1, y1 = bounds(cells, w)
    pad = 16
    cw, ch = int(x1 - x0) + pad * 2, int(y1 - y0) + pad * 2
    im = Image.new("RGBA", (cw, ch), (13, 11, 15, 255))
    ox, oy = pad - x0, pad - y0
    for c in sorted(cells, key=lambda c: c["x"] + c["y"] + c["z"]):
        cx = ox + (c["x"] - c["y"]) * w
        cy = oy + (c["x"] + c["y"]) * h - c["z"] * D
        cube(im, cx, cy, w, h, D, c["top"], c["side"], frame, mode)
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except OSError:
        font = small = ImageFont.load_default()
    a = render("diffuse")
    b = render("glow")
    sheet = Image.new("RGB", (a.width + b.width + 30, a.height + 70), (13, 11, 15))
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), "BIOME BLOCK SUITE · диорама — ДИФФУЗ", fill=(232, 226, 230), font=font)
    d.text((a.width + 30, 12), "СВЕЧЕНИЕ (циан = нервы, Р-3 = жар)", fill=(0, 255, 255), font=font)
    d.text((16, 40), "срез биома: почва / камень / кость / квадрант Плоти / "
                     "некротическое дерево / споровая крона / желе",
           fill=(154, 144, 156), font=small)
    sheet.paste(a.convert("RGB"), (10, 62))
    sheet.paste(b.convert("RGB"), (a.width + 24, 62))
    p = OUT / "biome_suite_diorama.png"
    sheet.save(p)
    print(f"{p}  {sheet.size}")
    # одиночный куб каждой семьи — проверка граней и затенения
    names = ["living_flesh_block", "ossified_flesh_block", "fireproof_flesh_block",
             "charred_flesh_block", "veined_soil", "porous_bone_block",
             "necrotic_log_side", "spore_membrane_leaves", "calcified_stone",
             "flesh_membrane_block"]
    w, h, D = 46, 23, 46
    cw, ch = 150, 150
    grid = Image.new("RGB", (cw * 5, (ch + 26) * 2), (13, 11, 15))
    dg = ImageDraw.Draw(grid)
    for i, n in enumerate(names):
        cell = Image.new("RGBA", (cw, ch), (21, 18, 23, 255))
        top = "necrotic_log_top" if n == "necrotic_log_side" else n
        cube(cell, cw // 2, 30, w, h, D, top, n, 0, "diffuse")
        cx, cy = (i % 5) * cw, (i // 5) * (ch + 26)
        grid.paste(cell.convert("RGB"), (cx, cy))
        label = n.replace("_block", "").replace("spore_membrane_leaves", "spore_membrane")
        dg.text((cx + 8, cy + ch + 4), label, fill=(200, 194, 202), font=small)
    p2 = OUT / "biome_suite_cubes.png"
    grid.save(p2)
    print(f"{p2}  {grid.size}")
    # контактные листы тайлинга 4x4 — приёмка швов глазами
    sheet_names = ["living_flesh_block", "ossified_flesh_block", "fireproof_flesh_block",
                   "charred_flesh_block", "veined_soil", "porous_bone_block",
                   "necrotic_log_side", "necrotic_log_top", "spore_membrane_leaves",
                   "calcified_stone", "flesh_membrane_block", "flesh_membrane_block_binary"]
    for mode, fn in (("diffuse", "biome_suite_tiling_4x4.png"),
                     ("glow", "biome_suite_tiling_4x4_glow.png")):
        # масштаб листа считается от текселя: при 64² фиксированный SC=6
        # раздувал PNG до 4704x6352 (~30 МБ) — за пределами лимита артефактов
        SC, PAD, COLS = max(2, round(96 / TS)), 24, 3
        TW = TS * 4 * SC
        rows = (len(sheet_names) + COLS - 1) // COLS
        sh = Image.new("RGB", (COLS * (TW + PAD) + PAD, rows * (TW + PAD + 22) + PAD), (18, 16, 20))
        ds = ImageDraw.Draw(sh)
        for i, n in enumerate(sheet_names):
            tl = compose(n, 0, mode).resize((TS * SC, TS * SC), Image.NEAREST)
            big = Image.new("RGBA", (TW, TW), (30, 28, 32, 255))
            for yy in range(4):
                for xx in range(4):
                    big.alpha_composite(tl, (xx * TS * SC, yy * TS * SC))
            cx = PAD + (i % COLS) * (TW + PAD)
            cy = PAD + (i // COLS) * (TW + PAD + 22)
            ds.text((cx, cy), n, fill=(235, 230, 225), font=small)
            sh.paste(big.convert("RGB"), (cx, cy + 20))
        pp = OUT / fn
        sh.save(pp)
        print(f"{pp}  {sh.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
