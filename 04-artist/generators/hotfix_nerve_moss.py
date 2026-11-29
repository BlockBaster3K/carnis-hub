#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ХОТФИКС nerve_moss (jar-имя neural_moss) по замечанию Директора:
 «текстура прозрачная, через неё видно мир».

Диагноз (численно, на ассете из HANDOFF):
  * carpet_substrate.up  — 95 из 256 текселей alpha=0 (37% дыр) -> сквозь ковёр виден мир;
  * carpet_substrate.down — 16 из 64 текселей alpha=0;
  * всего в рабочих UV 111 прозрачных текселей из 578 (19.2%);
  * геометрия: ковёр y0.01..1.01, жилы/почки/росток начинаются с y1.014..1.029 ->
    AABB не пересекаются, все 4 элемента «парят» (держит только inflate) — нарушение канона.

Что делаем:
  1) ковёр (верх 16x16) перерисован как БЕСШОВНАЯ непрозрачная мозаика мха с нервными жилами;
  2) низ/торцы ковра и весь атлас — alpha=255 (ванильный fallback-модель тоже без дыр);
  3) элементы опущены до реального перекрытия с ковром, inflate у каждого свой;
  4) UV-раскладка и размеры кубов НЕ меняются -> drop-in замена, Интегратору не нужно переразводить.
Эмиссив (37 циан-пикселей на почках) сохранён без изменений.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "generators")); sys.path.insert(0, str(ART / "tools"))
from master_overhaul_step6_rev3 import pnoise
from master_overhaul_step1_rev2 import floating_check

GEO = ART / "models/nerve_moss.geo.json"
TEX = ART / "textures/nerve_moss.png"

# палитра мха — семейство существующей текстуры (бордо/плоть), промежуточные ступени интерполированы
MOSS = [(45, 15, 23), (55, 16, 25), (67, 18, 27), (78, 19, 30), (90, 20, 31), (104, 20, 33), (116, 23, 36), (134, 28, 42)]
VEIN = (140, 32, 47)      # нервная жила (светлее тела)
NODULE = (18, 8, 13)      # тёмный узелок
UNDER = [(30, 11, 17), (38, 13, 20), (45, 15, 23), (52, 16, 25)]


def carpet_tile(N=16, seed=29):
    """Бесшовный ковёр мха: периодический шум + ридж-жилы + узелки."""
    im = Image.new("RGBA", (N, N)); p = im.load()
    for y in range(N):
        for x in range(N):
            base = pnoise(x * 4 / N, y * 4 / N, 0, 4, 4, 1, seed)
            fine = pnoise(x * 8 / N, y * 8 / N, 0, 8, 8, 1, seed + 13)
            v = pnoise(x * 2 / N, y * 2 / N, 0, 2, 2, 1, seed + 7)
            ridge = 1.0 - min(1.0, abs(v - 0.5) / 0.07)
            t = max(0.0, min(0.999, base * 0.62 + fine * 0.38))
            c = MOSS[int(t * len(MOSS))]
            if ridge > 0.55:
                k = min(1.0, (ridge - 0.55) / 0.45)
                c = tuple(int(c[i] * (1 - k) + VEIN[i] * k) for i in range(3))
            if fine > 0.88:
                c = NODULE
            p[x, y] = (*c, 255)
    return im


def main():
    doc = json.loads(GEO.read_text())
    geo = doc["minecraft:geometry"][0]
    # --- 1. геометрия: реальное перекрытие, уникальный inflate -------------------------------
    NEW_Y = {"carpet_substrate": 0.0, "nerve_strand_primary": 0.94, "nerve_strand_secondary": 0.96,
             "sensory_bud_1": 0.92, "sensory_bud_2": 0.93, "micro_sprout": 0.95}
    NEW_INF = {"carpet_substrate": 0.0, "nerve_strand_primary": 0.030, "nerve_strand_secondary": 0.032,
               "sensory_bud_1": 0.040, "sensory_bud_2": 0.042, "micro_sprout": 0.044}
    cubes = []
    for b in geo["bones"]:
        for c in b.get("cubes", []):
            n = b["name"]
            c["origin"][1] = NEW_Y[n]
            if NEW_INF[n] == 0.0: c.pop("inflate", None)
            else: c["inflate"] = NEW_INF[n]
            cubes.append(dict(bone=n, origin=c["origin"], size=c["size"]))
    GEO.write_text(json.dumps(doc, ensure_ascii=False, indent=2))

    # --- 2. текстура: ковёр + полная непрозрачность атласа -----------------------------------
    im = Image.open(TEX).convert("RGBA"); px = im.load(); W, H = im.size
    tile = carpet_tile(16); tp = tile.load()
    for y in range(16):
        for x in range(16): px[x, y] = tp[x, y]                      # carpet_substrate.up
    rng = np.random.default_rng(41)
    for y in range(6, 10):
        for x in range(16, 32):                                      # carpet_substrate.down
            px[x, y] = (*UNDER[int(rng.integers(len(UNDER)))], 255)
    for (x0, y0, w) in ((14, 17, 16), (0, 18, 16), (16, 18, 16), (0, 19, 16)):
        for x in range(x0, x0 + w):                                  # торцы ковра (1 px)
            px[x, y0] = (*MOSS[1 + (x % 3)], 255)
    # весь остальной атлас — тоже непрозрачный (ванильный fallback берёт произвольные участки)
    filled = 0
    for y in range(H):
        for x in range(W):
            if px[x, y][3] == 0:
                px[x, y] = (*MOSS[int(rng.integers(len(MOSS)))], 255); filled += 1
    im.save(TEX)

    # --- 3. отчёт ---------------------------------------------------------------------------
    a = np.array(im); used = np.zeros((H, W), bool)
    for b in geo["bones"]:
        for c in b.get("cubes", []):
            for f, d in c["uv"].items():
                u, v = d["uv"]; w, h = d["uv_size"]
                used[int(v):int(v + abs(h)), int(u):int(u + abs(w))] = True
    holes = int((a[:, :, 3][used] == 0).sum())
    top = Counter(tuple(a[y, x, :3]) for y, x in zip(*np.where(used))).most_common(1)[0]
    ta = np.array(tile.convert("RGB"), dtype=float)
    rx = np.abs(ta[:, 0] - ta[:, -1]).mean() / max(np.abs(ta[:, 1:] - ta[:, :-1]).mean(), 1e-6)
    ry = np.abs(ta[0] - ta[-1]).mean() / max(np.abs(ta[1:] - ta[:-1]).mean(), 1e-6)
    print(f"nerve_moss: рабочих текселей {int(used.sum())}, прозрачных в них {holes}; "
          f"атлас залит целиком (+{filled} px), alpha={sorted(set(a[:,:,3].flatten().tolist()))}")
    print(f"  ковёр: цветов {len(set(tuple(tp[x,y]) for y in range(16) for x in range(16)))}, "
          f"top {top[1]/int(used.sum()):.1%}, бесшовность X x{rx:.2f} Y x{ry:.2f}")
    print(f"  floating: {floating_check(cubes)}")
    glow = np.array(Image.open(ART / "textures/nerve_moss_glowmask.png").convert("RGBA"))
    print(f"  glowmask: {int((glow[:,:,3]>0).sum())} px, цвета {set(map(tuple, glow[glow[:,:,3]>0][:,:3].tolist()))}")


if __name__ == "__main__":
    main()
