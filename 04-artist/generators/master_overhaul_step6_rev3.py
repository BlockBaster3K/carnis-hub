#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 6 rev3 — правки Директора:
 1) вёдра: убрана «крышка» (светлая полоса обода во всю ширину) — теперь ОТКРЫТОЕ горло:
    тонкая дужка, эллипс поверхности жидкости, ближний/дальний край тонкими дугами;
 2) жидкости: БЕСШОВНЫЕ текстуры (тайлятся по X и Y и зациклены по времени по построению) —
    периодический value-noise (целочисленная решётка с заворотом), 3 октавы + блики/каустки,
    flow дополнительно скроллится на целое число пикселей за кадр. Стиль ванильной воды,
    палитра — плоть (бордо) и кислота (зелень). Оружие ШАГ 6 rev2 не меняется.
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "generators"))
from master_overhaul_step6_rev2 import build_one, MODELS  # оружие без изменений

TB = ART / "textures" / "block"; TI = ART / "textures" / "item"
MI = ART / "itemmodels"; MB = ART / "blockmodels"; BS = ART / "blockstates"

FRAMES = 16
MC = {"animation": {"frametime": 2}}          # как у ванильной воды: 16 кадров × 2 тика = 1.6 с
FLESH = [(84, 40, 54), (104, 47, 64), (157, 80, 94), (161, 90, 96), (179, 106, 105), (196, 126, 119), (209, 144, 130)]
ACID = [(24, 46, 10), (30, 58, 12), (47, 90, 18), (76, 138, 30), (111, 191, 42), (156, 255, 112), (198, 255, 150)]


def _h(i, j, k, seed):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 1274126177) & 0x7FFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _sm(t):
    return t * t * (3 - 2 * t)


def pnoise(u, v, w, L, M, T, seed):
    """Периодический value-noise: решётка L×M×T с заворотом => бесшовность по X, Y и времени."""
    i, j, k = math.floor(u), math.floor(v), math.floor(w)
    fu, fv, fw = _sm(u - i), _sm(v - j), _sm(w - k)
    def g(di, dj, dk):
        return _h((i + di) % L, (j + dj) % M, (k + dk) % T, seed)
    x00 = g(0, 0, 0) + (g(1, 0, 0) - g(0, 0, 0)) * fu
    x10 = g(0, 1, 0) + (g(1, 1, 0) - g(0, 1, 0)) * fu
    x01 = g(0, 0, 1) + (g(1, 0, 1) - g(0, 0, 1)) * fu
    x11 = g(0, 1, 1) + (g(1, 1, 1) - g(0, 1, 1)) * fu
    y0 = x00 + (x10 - x00) * fv
    y1 = x01 + (x11 - x01) * fv
    return y0 + (y1 - y0) * fw


def fluid_frame(N, ramp, f, flow=False, seed=17):
    """Кадр N×N: бесшовный по X/Y; по времени зациклен (w = f/FRAMES * T)."""
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); p = im.load()
    scroll = (f * N) // FRAMES if flow else 0          # целый сдвиг => идеальный цикл
    w = f / FRAMES * 4                                  # T = 4 узла решётки на цикл
    for y in range(N):
        for x in range(N):
            yy = (y + scroll) % N
            if flow:
                # вытянутые по течению струи + мелкая рябь
                a = pnoise(x * 8 / N, yy * 3 / N, w, 8, 3, 4, seed)
                b = pnoise(x * 16 / N, yy * 6 / N, w, 16, 6, 4, seed + 91)
                c = pnoise(x * 32 / N, yy * 12 / N, w, 32, 12, 4, seed + 177)
                t = a * 0.56 + b * 0.30 + c * 0.14
            else:
                a = pnoise(x * 4 / N, y * 4 / N, w, 4, 4, 4, seed)
                b = pnoise(x * 8 / N, y * 8 / N, w, 8, 8, 4, seed + 91)
                c = pnoise(x * 16 / N, y * 16 / N, w, 16, 16, 4, seed + 177)
                t = a * 0.52 + b * 0.32 + c * 0.16
            # каустика: тонкие светлые гребни там, где шум пересекает порог
            ridge = 1.0 - min(1.0, abs(t - 0.62) / 0.06)
            t = t * 0.88 + ridge * 0.16
            t = max(0.0, min(0.999, t))
            idx = int(t * len(ramp))
            r, g, b = ramp[idx]
            if ridge > 0.75:                            # блик на гребне
                r2, g2, b2 = ramp[min(len(ramp) - 1, idx + 1)]
                r = (r + r2) // 2; g = (g + g2) // 2; b = (b + b2) // 2
            p[x, y] = (r, g, b, 255)
    return im


def fluid_strip(N, ramp, flow=False, seed=17):
    strip = Image.new("RGBA", (N, N * FRAMES))
    for f in range(FRAMES):
        strip.paste(fluid_frame(N, ramp, f, flow, seed), (0, f * N))
    return strip


def bucket_icon(ramp, path):
    """Простое ведро 16×16 БЕЗ крышки: открытое горло, эллипс жидкости, тонкие дуги краёв."""
    OUT = (52, 52, 56); DARK = (108, 108, 114); MID = (156, 156, 164); LIGHT = (200, 200, 208)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); p = im.load()

    def put(x, y, c):
        if 0 <= x < 16 and 0 <= y < 16: p[x, y] = (*c, 255)

    # дужка (тонкая, светлая — читается на любом фоне, не смыкается в «крышку»)
    for x in range(6, 10): put(x, 1, LIGHT)
    put(5, 2, MID); put(10, 2, MID); put(4, 3, MID); put(11, 3, MID)
    put(3, 4, DARK); put(12, 4, DARK)

    # корпус: почти прямые борта с лёгким сужением (ванильная форма)
    for y in range(5, 15):
        inset = (y - 5) // 4
        l, r = 2 + inset, 13 - inset
        put(l, y, OUT); put(r, y, OUT)
        for x in range(l + 1, r):
            put(x, y, LIGHT if x <= l + 1 else (MID if x < r - 1 else DARK))
    for x in range(5, 11): put(x, 14, OUT)

    # ОТКРЫТОЕ горло: металл края виден вокруг жидкости (эллипс утоплен на 1 px)
    cx, cy, rx, ry = 7.5, 6.2, 4.2, 1.5
    for y in range(4, 9):
        for x in range(3, 13):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1.0:
                if y <= 5: c = ramp[2]                       # дальний край поверхности — темнее
                elif y == 6: c = ramp[4] if 5 <= x <= 8 else ramp[3]   # блик слева
                else: c = ramp[1]                            # ближний край — тень
                put(x, y, c)
    # металлический край горла: тонкая светлая дуга сверху и тень снизу, НЕ сплошная полоса
    for x in range(4, 12): put(x, 4, MID if 5 <= x <= 10 else DARK)
    put(3, 5, LIGHT); put(12, 5, DARK)
    put(3, 7, DARK); put(12, 7, OUT)
    for x in range(5, 11): put(x, 8, MID)
    im.save(path)


def fluids():
    mc = json.dumps(MC, indent=2)
    for nm, ramp, seed in (("infected_slime", FLESH, 17), ("gastric_juice", ACID, 53)):
        fluid_strip(16, ramp, flow=False, seed=seed).save(TB / f"{nm}_still.png")
        fluid_strip(32, ramp, flow=True, seed=seed + 5).save(TB / f"{nm}_flow.png")
        for k in ("still", "flow"): (TB / f"{nm}_{k}.png.mcmeta").write_text(mc)
        bucket_icon(ramp, TI / f"{nm}_bucket.png")
        (MI / f"{nm}_bucket.json").write_text(json.dumps(
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"carnis:item/{nm}_bucket"}}, indent=2))
        (MB / f"{nm}.json").write_text(json.dumps({"textures": {"particle": f"carnis:block/{nm}_still"}}, indent=2))
        (BS / f"{nm}.json").write_text(json.dumps({"variants": {"": {"model": f"carnis:block/{nm}"}}}, indent=2))
    print(f"жидкости: бесшовные, {FRAMES} кадров, frametime 2; вёдра: открытое горло, без крышки")


if __name__ == "__main__":
    for n in MODELS: build_one(n)
    fluids()
