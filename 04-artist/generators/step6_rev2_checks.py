#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Числовые проверки ШАГ 6 rev2: display-габариты/центровка, кости анимаций, жидкости, вёдра."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr

NAMES = ["purifying_flamethrower", "pneumatic_inoculator"]
fail = []


def corners(cubes):
    pts = []
    for c in cubes:
        o, s = c["origin"], c["size"]
        for dx in (0, s[0]):
            for dy in (0, s[1]):
                for dz in (0, s[2]):
                    pts.append([o[0] + dx, o[1] + dy, o[2] + dz])
    return np.array(pts, dtype=float)


for n in NAMES:
    doc = json.loads((ART / f"models/{n}.geo.json").read_text())
    geo = doc["minecraft:geometry"][0]
    bones = geo["bones"]; bn = {b["name"] for b in bones}
    cubes = [dict(origin=c["origin"], size=c["size"]) for b in bones for c in b.get("cubes", [])]
    P = corners(cubes)
    disp = json.loads((ART / f"itemmodels/{n}.json").read_text())["display"]
    print(f"=== {n}: костей {len(bones)}, кубов {len(cubes)}")
    for key, t in disp.items():
        R = gr._gecko_R(t["rotation"]); sc = np.array(t["scale"]); tr = np.array(t["translation"])
        Q = (R @ (P * sc).T).T + tr
        lo, hi = Q.min(axis=0), Q.max(axis=0); ext = hi - lo
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        print(f"   {key:24s} габарит px = {ext[0]:5.1f} x {ext[1]:5.1f} x {ext[2]:5.1f} | центр XY = ({cx:+.2f},{cy:+.2f})")
        if key == "gui":
            if ext[0] > 16 or ext[1] > 16:
                fail.append(f"{n}: GUI не влезает в 16px ({ext[0]:.1f}x{ext[1]:.1f})"); 
            if abs(cx) > 1.5 or abs(cy) > 1.5:
                fail.append(f"{n}: GUI не отцентрован ({cx:+.2f},{cy:+.2f})")
    anim = json.loads((ART / f"animations/{n}.animation.json").read_text())["animations"]
    for ak, av in anim.items():
        unknown = [b for b in av.get("bones", {}) if b not in bn]
        print(f"   анимация {ak}: неизвестных костей {unknown}")
        if unknown: fail.append(f"{n}/{ak}: неизвестные кости {unknown}")

print("=== жидкости и вёдра")
for nm in ("infected_slime", "gastric_juice"):
    for kind, size in (("still", 16), ("flow", 32)):
        p = ART / f"textures/block/{nm}_{kind}.png"; im = Image.open(p).convert("RGBA")
        ok = im.size == (size, size * 4)
        alphas = sorted({q[3] for q in im.get_flattened_data()})
        mc = json.loads((ART / f"textures/block/{nm}_{kind}.png.mcmeta").read_text())
        print(f"   {nm}_{kind}: {im.size} кадров {im.size[1]//size} alpha={alphas} frametime={mc['animation']['frametime']} {'OK' if ok else 'FAIL'}")
        if not ok or alphas != [255]: fail.append(f"{nm}_{kind}: размер/альфа")
    b = Image.open(ART / f"textures/item/{nm}_bucket.png").convert("RGBA")
    alphas = sorted({q[3] for q in b.get_flattened_data()})
    used = len({q[:3] for q in b.get_flattened_data() if q[3] > 0})
    print(f"   {nm}_bucket: {b.size} alpha={alphas} цветов={used}")
    if b.size != (16, 16) or alphas != [0, 255]: fail.append(f"{nm}_bucket: размер/альфа")

print("\nИТОГ:", "ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ" if not fail else "НАРУШЕНИЯ: " + "; ".join(fail))
sys.exit(1 if fail else 0)
