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
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ART = Path(__file__).resolve().parents[1]
SRC = ART / "textures" / "block"
OUT = ART / "previews"
# РАБОЧЕЕ разрешение рендера. HD-ревизия: квадрант и MATRIX — 128² (разрешено
# Директором), мембраны остались 64². Все тайлы приводятся к TS при загрузке
# (64² апскейлится NEAREST — честные тексели, без выдуманной детализации).
TS = 128


VSUF = ("", "_v1", "_v2")     # три варианта текстуры на блок (ред. 3)


def _norm(im):
    if im.size != (TS, TS):
        im = im.resize((TS, TS), Image.NEAREST)
    return im


def tile(name, variant=0):
    """Текстура варианта. Анимаций нет (решение Директора) — кадр всегда один."""
    return _norm(Image.open(SRC / f"{name}{VSUF[variant % 3]}.png").convert("RGBA"))


def glow(name, variant=0):
    p = SRC / f"{name}{VSUF[variant % 3]}_e.png"
    if not p.exists():
        return Image.new("RGBA", (TS, TS), (0, 0, 0, 0))
    return _norm(Image.open(p).convert("RGBA"))


def compose(name, variant, mode):
    d = tile(name, variant)
    if mode == "diffuse":
        return d
    g = glow(name, variant)
    if mode == "emissive":
        base = Image.new("RGBA", (TS, TS), (0, 0, 0, 255))
        base.alpha_composite(g)
        return base
    arr = np.asarray(d).copy()
    arr[:, :, :3] = (arr[:, :, :3].astype(float) * .34).astype(np.uint8)
    dark = Image.fromarray(arr, "RGBA")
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
    # ФИЛЬТРАЦИЯ ПО МАСШТАБУ. Грань куба диорамы ~30 px при текстуре 128² —
    # NEAREST выбрасывает ~94% текселей и даёт муар вместо фактуры. При уменьшении
    # берём BILINEAR, при увеличении — NEAREST, чтобы сохранить честные тексели.
    # MIP-УРОВЕНЬ: сначала усредняем текстуру до размера грани (BOX = площадь),
    # и только потом аффиним. Один BILINEAR при 128→30 всё равно алиасит, потому
    # что берёт 4 отсчёта из 128 текселей; предварительное усреднение убирает муар.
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


def cube(dst, cx, cy, w, h, D, top, side, variant, mode):
    st = compose(side, variant, mode)
    tt = compose(top, variant, mode)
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

    def add(x, y, z, side, top=None, variant=0):
        out.append({"x": x, "y": y, "z": z, "side": side,
                    "top": top or side, "variant": variant})
    quad = ["living_flesh_block", "ossified_flesh_block",
            "fireproof_flesh_block", "charred_flesh_block"]
    # ── стратиграфия: камень → кость → перегной. Скол показывает все три слоя.
    # варианты в ландшафте раскладываются псевдослучайно — как это сделает игра
    vr = lambda x, y, z: (x * 7 + y * 13 + z * 5 + (x * y) % 3) % 3
    for y in range(8):
        for x in range(8):
            add(x, y, 0, "calcified_stone", variant=vr(x, y, 0))
            k = (x * 5 + y * 3) % 6
            add(x, y, 1, "porous_bone_block" if k < 3 else "calcified_stone",
                variant=vr(x, y, 1))
            m = (x * 3 + y * 5) % 9
            add(x, y, 2, "veined_soil" if m < 6 else
                ("porous_bone_block" if m < 8 else "charred_flesh_block"),
                variant=vr(x, y, 2))
    # ── бугор Плоти: ступени 4 → 2 → 1, четыре семьи квадранта
    for i, (x, y) in enumerate([(2, 2), (3, 2), (2, 3), (3, 3)]):
        add(x, y, 3, quad[i], variant=i % 3)
    add(3, 2, 4, "living_flesh_block", variant=1)
    add(2, 3, 4, "ossified_flesh_block", variant=2)
    add(3, 3, 5, "living_flesh_block", variant=2)
    # ── некротическое дерево: ствол 4 блока, крона крестом (не «столешница»)
    tx, ty = 6, 5
    for z in range(3, 7):
        add(tx, ty, z, "necrotic_log_side", "necrotic_log_top", variant=z % 3)
    for j, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        add(tx + dx, ty + dy, 6, "spore_membrane_leaves", variant=j % 3)
    add(tx, ty, 7, "spore_membrane_leaves", variant=1)
    # ── желе-лужа и костяной выступ у подножия
    add(1, 6, 3, "flesh_membrane_block", variant=0)
    add(2, 6, 3, "flesh_membrane_block", variant=1)
    add(1, 5, 3, "porous_bone_block", variant=2)
    add(5, 1, 3, "fireproof_flesh_block")
    return out


def showcase():
    """Витрина вариантов: 12 блоков × 3 текстуры, отдельной панелью.

    Требование Директора — все виды блоков И все их вариации на объёме.
    Отдельная сцена, а не хвост ландшафта: в общей сцене painter's algorithm
    рисовал витрину ПОВЕРХ дерева и бугра Плоти и прятал их.
    """
    out = []
    for i, name in enumerate(SHOWCASE):
        for v in range(3):
            # разнесены по обеим осям, чтобы кубы не заслоняли друг друга
            out.append({"x": v * 2, "y": i * 2, "z": 0,
                        "side": name, "top": name, "variant": v})
    return out


# Все наборы текстур сдачи: 4 семьи квадранта + 8 наборов Матрицы.
SHOWCASE = ["living_flesh_block", "ossified_flesh_block", "fireproof_flesh_block",
            "charred_flesh_block", "veined_soil", "porous_bone_block",
            "necrotic_log_side", "necrotic_log_top", "spore_membrane_leaves",
            "calcified_stone", "flesh_membrane_block", "flesh_membrane_block_binary"]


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


def render(mode, w=30, cells=None):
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
        cube(im, cx, cy, w, h, D, c["top"], c["side"], c.get("variant", 0), mode)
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
    d.text((16, 40), "срез биома + витрина: 12 блоков × 3 варианта справа, "
                     "в ландшафте варианты разложены случайно",
           fill=(154, 144, 156), font=small)
    sheet.paste(a.convert("RGB"), (10, 62))
    sheet.paste(b.convert("RGB"), (a.width + 24, 62))
    p = OUT / "biome_suite_diorama.png"
    sheet.save(p)
    print(f"{p}  {sheet.size}")
    # ── витрина вариантов: строка = блок, столбец = вариант. Сеткой, а не
    # изометрической «лестницей»: в лестнице строки не читаются и варианты
    # одного блока невозможно сравнить глазами.
    cw2, ch2, LW = 132, 150, 250
    vs = Image.new("RGB", (LW + 3 * cw2 + 40, 70 + len(SHOWCASE) * ch2), (13, 11, 15))
    dv = ImageDraw.Draw(vs)
    dv.text((16, 12), "ВИТРИНА ВАРИАНТОВ · 12 блоков × 3 текстуры",
            fill=(232, 226, 230), font=font)
    dv.text((16, 40), "строка — блок; столбцы — канон / v1 / v2",
            fill=(154, 144, 156), font=small)
    for i, n in enumerate(SHOWCASE):
        cy0 = 70 + i * ch2
        dv.text((14, cy0 + 52), n, fill=(214, 208, 216), font=small)
        for v in range(3):
            cell = Image.new("RGBA", (cw2, ch2), (13, 11, 15, 255))
            cube(cell, cw2 // 2, 26, 44, 22, 44, n, n, v, "glow")
            vs.paste(cell.convert("RGB"), (LW + v * cw2, cy0))
            dv.text((LW + v * cw2 + 8, cy0 + ch2 - 18), f"вариант {v}",
                    fill=(150, 144, 156), font=small)
    pv = OUT / "biome_suite_variants.png"
    vs.save(pv)
    print(f"{pv}  {vs.size}")
    # витрина кубов: ВСЕ блоки × ВСЕ три варианта — требование Директора,
    # чтобы варианты сравнивались на объёме, а не по плоскому тайлу
    w, h, D = 46, 23, 46
    cw, ch = 150, 168
    COLS = 6
    pairs = [(n, v) for n in SHOWCASE for v in range(3)]
    rows = (len(pairs) + COLS - 1) // COLS
    grid = Image.new("RGB", (cw * COLS, (ch + 26) * rows), (13, 11, 15))
    dg = ImageDraw.Draw(grid)
    for i, (n, v) in enumerate(pairs):
        cell = Image.new("RGBA", (cw, ch), (21, 18, 23, 255))
        cube(cell, cw // 2, 30, w, h, D, n, n, v, "diffuse")
        cx, cy = (i % COLS) * cw, (i // COLS) * (ch + 26)
        grid.paste(cell.convert("RGB"), (cx, cy))
        label = (n.replace("_block", "").replace("spore_membrane_leaves", "spore_membrane")
                 .replace("flesh_membrane_binary", "membrane_bin")
                 .replace("flesh_membrane", "membrane")
                 .replace("necrotic_log_", "log_") + f" v{v}")
        lf = small
        try:
            while dg.textlength(label, font=lf) > cw - 12 and lf.size > 9:
                lf = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                                        lf.size - 1)
        except OSError:
            pass
        dg.text((cx + 8, cy + ch + 4), label, fill=(200, 194, 202), font=lf)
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
        # масштаб листа считается от текселя: при 128² SC=1 даёт честный 1:1
        # (тексель = пиксель), лист остаётся компактным (~1600×2200)
        SC, PAD, COLS = max(1, round(96 / TS)), 24, 3
        TW = TS * 4 * SC
        rows = (len(sheet_names) + COLS - 1) // COLS
        sh = Image.new("RGB", (COLS * (TW + PAD) + PAD, rows * (TW + PAD + 22) + PAD), (18, 16, 20))
        ds = ImageDraw.Draw(sh)
        rnd = random.Random(12345)
        for i, n in enumerate(sheet_names):
            big = Image.new("RGBA", (TW, TW), (30, 28, 32, 255))
            for yy in range(4):
                for xx in range(4):
                    # случайный из трёх в КАЖДОЙ клетке: игра раздаёт их
                    # случайно, поэтому шов между разными вариантами — приёмка
                    tl = compose(n, rnd.randrange(3), mode).resize(
                        (TS * SC, TS * SC), Image.NEAREST)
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
