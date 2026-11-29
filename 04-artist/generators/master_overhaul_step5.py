#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 5 — 3D-предметы: tendon_shield (14-18), bone_scythe (16-20), ossified_scythe (22-26).
Палитры из release-jar carnis-3.18.0: sinew_shield (плоть щита), bone_scythe, ossified_scythe, кость.
Канон 1.12.0 per-face UV, inflate уникальный, без парящих. Эмиссив не задан ТЗ -> glowmask пуст.
"""
from __future__ import annotations
import json, random, sys
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check

REF = ART / "reference" / "integrator_3_18_0"


def src(fn):
    im = Image.open(REF / fn).convert("RGBA"); px = im.load(); W, H = im.size
    opaque = [px[x, y] for y in range(H) for x in range(W) if px[x, y][3] > 0]
    rng = random.Random(5)
    for y in range(H):
        for x in range(W):
            if px[x, y][3] == 0: px[x, y] = opaque[rng.randrange(len(opaque))]
    return im.load(), im.size


SRC = {"tissue": src("textures_item_sinew_shield.png"), "bone": src("textures_block_biomass_remains_bone.png"),
       "bscythe": src("textures_item_bone_scythe.png"), "ossified": src("textures_item_ossified_scythe.png"),
       "flesh": src("textures_block_living_flesh_0.png")}


def paint_ref(lookup, cubes, W, H):
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    matby = {c["bone"]: c["mat"] for c in cubes}; rng = random.Random(7)
    for (bn, f), (u, v, w, h) in lookup.items():
        px, (sw, sh) = SRC[matby.get(bn, "bone")]; ox, oy = rng.randrange(sw), rng.randrange(sh)
        for j in range(h):
            for i in range(w):
                r, g, b, a = px[(u + i + ox) % sw, (v + j + oy) % sh]; tp[u + i, v + j] = (r, g, b, 255)
    return tex


def C(cubes, bone, o, s, mat, parent="item_root", pivot=None):
    cubes.append(dict(bone=bone, parent=parent, pivot=pivot or [o[0] + s[0] / 2, o[1], o[2] + s[2] / 2],
                      origin=[round(x, 3) for x in o], size=[round(x, 3) for x in s], mat=mat))


def build_tendon_shield():
    cubes = []; G = [("item_root", None, [0, 0, 0])]
    C(cubes, "handle", [-1, 0, -1], [2, 6, 2], "flesh")
    C(cubes, "grip_wrap", [-1.3, 2, -1.3], [2.6, 2.5, 2.6], "bone")
    C(cubes, "tissue_plate", [-6, 5.5, -1], [12, 10.5, 2], "tissue")
    C(cubes, "umbo", [-2, 10, -2], [4, 4, 2], "bone")
    C(cubes, "umbo_tip", [-1, 11, -2.6], [2, 2, 1], "bone")
    C(cubes, "jaw_l", [-6.4, 5.5, -1.4], [2, 10.5, 1.6], "bone")
    C(cubes, "jaw_r", [4.4, 5.5, -1.4], [2, 10.5, 1.6], "bone")
    C(cubes, "jaw_top", [-6.4, 15, -1.4], [12.8, 1.6, 1.6], "bone")
    C(cubes, "jaw_bottom", [-6.4, 5.0, -1.4], [12.8, 1.6, 1.6], "bone")
    C(cubes, "rim_spike_l", [-7.4, 10, -1], [1.4, 3, 1.4], "bone")
    C(cubes, "rim_spike_r", [6.0, 10, -1], [1.4, 3, 1.4], "bone")
    for i, x in enumerate((-4, -1, 2, 4)):
        C(cubes, f"jaw_tooth_{i}", [x, 16.2, -1.2], [1.2, 1.6, 1.2], "bone")
    return cubes, G, 64


def build_bone_scythe():
    cubes = []; G = [("item_root", None, [0, 0, 0])]
    C(cubes, "pommel", [-1.6, 0, -1.6], [3.2, 1.5, 3.2], "bone")
    C(cubes, "grip", [-1.3, 1, -1.3], [2.6, 4, 2.6], "flesh")
    C(cubes, "shaft_0", [-1, 0.5, -1], [2, 6, 2], "bscythe")
    C(cubes, "shaft_1", [-1, 5.5, -1], [2, 6, 2], "bscythe")
    C(cubes, "shaft_2", [-1, 11, -1], [2, 6, 2], "bscythe")
    C(cubes, "shaft_3", [-1, 16.5, -1], [2, 5.5, 2], "bscythe")
    C(cubes, "shaft_ridge", [0.8, 8, -0.6], [1, 8, 1.2], "bone")
    C(cubes, "collar", [-1.6, 19, -1.6], [3.2, 3, 3.2], "flesh")
    C(cubes, "collar_2", [-1.4, 17.5, -1.4], [2.8, 2, 2.8], "flesh")
    C(cubes, "blade_0", [0.5, 20, -1], [5, 3, 2], "bscythe")
    C(cubes, "blade_1", [4.5, 21, -1], [5, 3, 2], "bscythe")
    C(cubes, "blade_2", [8.5, 22, -1], [4.5, 3, 2], "bscythe")
    C(cubes, "blade_tip", [12, 23, -0.8], [2.5, 2, 1.6], "bone")
    for i, x in enumerate((3, 6.5, 10)):
        C(cubes, f"blade_tooth_{i}", [x, 22.5 + i, -0.8], [1.2, 1.6, 1.4], "bone")
    return cubes, G, 64


def build_ossified_scythe():
    cubes = []; G = [("item_root", None, [0, 0, 0])]
    C(cubes, "pommel", [-1.6, 0, -1.6], [3.2, 1.5, 3.2], "ossified")
    C(cubes, "shaft_0", [-1, 0.5, -1], [2, 6, 2], "ossified")
    C(cubes, "shaft_1", [-1, 5.5, -1], [2, 6, 2], "ossified")
    C(cubes, "shaft_2", [-1, 11, -1], [2, 6, 2], "ossified")
    C(cubes, "shaft_3", [-1, 16.5, -1], [2, 5.5, 2], "ossified")
    for i, y in enumerate((3, 8, 13)):
        C(cubes, f"scale_l_{i}", [-1.8, y, -0.8], [1, 3, 1.6], "ossified")
        C(cubes, f"scale_r_{i}", [0.8, y + 1.5, -0.8], [1, 3, 1.6], "ossified")
    C(cubes, "collar", [-1.6, 19, -1.6], [3.2, 3, 3.2], "flesh")
    C(cubes, "collar_2", [-1.4, 17.5, -1.4], [2.8, 2, 2.8], "flesh")
    C(cubes, "blade_0", [0.5, 20, -1], [5, 3, 2], "ossified")
    C(cubes, "blade_1", [4.5, 21, -1], [5, 3, 2], "ossified")
    C(cubes, "blade_2", [8.5, 22, -1], [4.5, 3, 2], "ossified")
    C(cubes, "counter_0", [-4.5, 19, -1], [4, 2.5, 2], "bone")
    C(cubes, "counter_1", [-7.5, 18, -1], [3.5, 2.5, 2], "bone")
    C(cubes, "counter_tip", [-9.5, 17, -0.8], [2.5, 2, 1.6], "bone")
    for i, (x, y) in enumerate(((2, 22.5), (4.5, 23.5), (7, 23.5), (9.5, 24.5), (11.5, 24.5))):
        C(cubes, f"shark_tooth_{i}", [x, y, -0.8], [1.1, 1.8, 1.4], "bone")
    return cubes, G, 64


MODELS = {"tendon_shield": (build_tendon_shield, "geometry.carnis.tendon_shield"),
          "bone_scythe": (build_bone_scythe, "geometry.carnis.bone_scythe"),
          "ossified_scythe": (build_ossified_scythe, "geometry.carnis.ossified_scythe")}


def build_one(name):
    builder, ident = MODELS[name]; cubes, groups, ts = builder()
    doc = assemble(cubes, groups, ts, ident); lookup, overflow = allocate_uv(doc)
    tex = paint_ref(lookup, cubes, ts, ts); e = emissive(lookup, [], ts, ts); fl = floating_check(cubes)
    (ART / f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{name}.png"); e.save(ART / f"textures/{name}_e.png"); e.save(ART / f"textures/{name}_glowmask.png")
    from collections import Counter
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    print(f"{name}: cubes={len(cubes)} tex={ts} overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%} floating={fl}")


if __name__ == "__main__":
    for n in MODELS: build_one(n)
