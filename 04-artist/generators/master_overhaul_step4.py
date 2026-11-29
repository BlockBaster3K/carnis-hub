#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 4 — моб scion_larva (22-26 кубов, ~0.6x0.4x1.2 блока).
head + body_1..4 + tail, серпы-мандибулы, 3 пары ног, спинной гребень, антенны.
Палитра — из release-jar carnis-3.18.0: brood_larva.png (зелёная личинка), мандибулы/гребень кость.
Эмиссив ЦИАН #00FFFF (cyan_all; legacy brood glow оранжевый -> заменён). idle/crawl/bite.
"""
from __future__ import annotations
import json, math, random, sys
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check, jit, kf

REF = ART / "reference" / "integrator_3_18_0"
GLOW = (0, 255, 255)


def src(fn):
    im = Image.open(REF / fn).convert("RGBA")
    px = im.load(); W, H = im.size
    opaque = [px[x, y] for y in range(H) for x in range(W) if px[x, y][3] > 0]
    rng = random.Random(5)
    for y in range(H):
        for x in range(W):
            if px[x, y][3] == 0:
                px[x, y] = opaque[rng.randrange(len(opaque))]
    return im.load(), im.size


SRC = {"larva": src("textures_entity_brood_larva.png"), "bone": src("textures_block_biomass_remains_bone.png")}


def paint_ref(lookup, cubes, W, H):
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    matby = {c["bone"]: c["mat"] for c in cubes}
    rng = random.Random(7)
    for (bn, f), (u, v, w, h) in lookup.items():
        px, (sw, sh) = SRC[matby.get(bn, "larva")]
        ox, oy = rng.randrange(sw), rng.randrange(sh)
        for j in range(h):
            for i in range(w):
                r, g, b, a = px[(u + i + ox) % sw, (v + j + oy) % sh]; tp[u + i, v + j] = (r, g, b, 255)
    return tex


def C(cubes, bone, o, s, mat, parent, pivot=None):
    cubes.append(dict(bone=bone, parent=parent, pivot=pivot or [o[0] + s[0] / 2, o[1], o[2] + s[2] / 2],
                      origin=[round(x, 3) for x in o], size=[round(x, 3) for x in s], mat=mat))


def build_scion_larva():
    rng = random.Random(4001); cubes = []; groups = [("larva_root", None, [0, 0, 0])]; R = "larva_root"
    C(cubes, "head", [-4, 1, -7], [8, 5, 5.5], "larva", R, pivot=[0, 2, -4])
    C(cubes, "mandible_l", [-4, 1.5, -10], [1.6, 1.6, 4], "bone", R, pivot=[-3, 2, -7])
    C(cubes, "mandible_r", [2.4, 1.5, -10], [1.6, 1.6, 4], "bone", R, pivot=[3, 2, -7])
    C(cubes, "mandible_l_tip", [-4.6, 1.5, -12], [1.2, 1.2, 2.5], "bone", R, pivot=[-3, 2, -7])
    C(cubes, "mandible_r_tip", [3.4, 1.5, -12], [1.2, 1.2, 2.5], "bone", R, pivot=[3, 2, -7])
    C(cubes, "body_1", [-4.5, 1, -2], [9, 5, 5], "larva", R, pivot=[0, 2, 0])
    C(cubes, "body_2", [-4, 1, 2.5], [8, 5, 5.5], "larva", R, pivot=[0, 2, 5])
    C(cubes, "body_3", [-3.5, 1, 7.5], [7, 4.5, 5], "larva", R, pivot=[0, 2, 10])
    C(cubes, "body_4", [-3, 1, 12], [6, 4, 4.5], "larva", R, pivot=[0, 2, 14])
    C(cubes, "tail", [-2, 1.5, 16], [4, 3, 3], "larva", R, pivot=[0, 2, 17])
    C(cubes, "bulge_a", [-5.4, 2, 0], [2, 3, 3], "larva", R)
    C(cubes, "bulge_b", [3.4, 2, 4], [2, 3, 3], "larva", R)
    for i, z in enumerate((-1, 4, 9)):
        C(cubes, f"leg_l_{i}", [-5.3, 0, z], [2, 2, 2], "larva", R, pivot=[-4.5, 1, z + 1])
        C(cubes, f"leg_r_{i}", [3.3, 0, z], [2, 2, 2], "larva", R, pivot=[4.5, 1, z + 1])
    for i, z in enumerate((0, 5, 10, 14)):
        C(cubes, f"crest_{i}", [-0.8, 4.5, z], [1.6, 3, 1.6], "bone", R)
    C(cubes, "ant_l", [-2, 5.5, -6], [0.8, 2.5, 0.8], "larva", R)
    C(cubes, "ant_r", [1.2, 5.5, -6], [0.8, 2.5, 0.8], "larva", R)
    return cubes, groups, 64


def larva_ops():
    ops = [("rect", "head", "north", 0.15, 0.3, 0.2, 0.25), ("rect", "head", "north", 0.65, 0.3, 0.2, 0.25)]
    ops += [("rect", f"crest_{i}", "up", 0.2, 0.2, 0.6, 0.6) for i in range(4)]
    return ops


def larva_anims():
    idle = {"animation_length": 2.0, "loop": True, "bones": {}}
    for i, b in enumerate(["body_1", "body_2", "body_3", "body_4", "tail"]):
        idle["bones"][b] = {"rotation": kf([(k * 0.1, [round(2 * math.sin(2 * math.pi * (k * 0.1 / 2) - i * 0.6), 2), 0, 0]) for k in range(21)])}
    crawl = {"animation_length": 1.0, "loop": True, "bones": {}}
    for i, b in enumerate(["body_1", "body_2", "body_3", "body_4", "tail"]):
        crawl["bones"][b] = {"rotation": kf([(k * 0.05, [round(6 * math.sin(2 * math.pi * (k * 0.05 / 1) - i * 0.7), 2), 0, 0]) for k in range(21)])}
    for i in range(3):
        ph = i * 0.33
        crawl["bones"][f"leg_l_{i}"] = {"rotation": kf([(k * 0.05, [round(20 * math.sin(2 * math.pi * (k * 0.05 + ph)), 2), 0, 0]) for k in range(21)])}
        crawl["bones"][f"leg_r_{i}"] = {"rotation": kf([(k * 0.05, [round(20 * math.sin(2 * math.pi * (k * 0.05 + ph + 0.5)), 2), 0, 0]) for k in range(21)])}
    bite = {"animation_length": 0.4, "loop": False, "bones": {
        "mandible_l": {"rotation": kf([(0, [0, 0, 0]), (0.15, [0, 0, -30]), (0.3, [0, 0, 10]), (0.4, [0, 0, 0])])},
        "mandible_r": {"rotation": kf([(0, [0, 0, 0]), (0.15, [0, 0, 30]), (0.3, [0, 0, -10]), (0.4, [0, 0, 0])])},
        "head": {"rotation": kf([(0, [0, 0, 0]), (0.15, [-12, 0, 0]), (0.4, [0, 0, 0])])}}}
    return {"animation.scion_larva.idle": idle, "animation.scion_larva.crawl": crawl, "animation.scion_larva.bite": bite}


MODELS = {"scion_larva": (build_scion_larva, "geometry.carnis.scion_larva", larva_anims, larva_ops)}


def build_one(name):
    builder, ident, af, of = MODELS[name]; cubes, groups, ts = builder()
    doc = assemble(cubes, groups, ts, ident); lookup, overflow = allocate_uv(doc)
    tex = paint_ref(lookup, cubes, ts, ts); e = emissive(lookup, of(), ts, ts); fl = floating_check(cubes)
    (ART / f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{name}.png"); e.save(ART / f"textures/{name}_e.png"); e.save(ART / f"textures/{name}_glowmask.png")
    (ART / f"animations/{name}.animation.json").write_text(json.dumps({"format_version": "1.8.0", "animations": af()}, ensure_ascii=False, indent=2))
    from collections import Counter
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    gpx = sum(1 for p in e.get_flattened_data() if p[3] > 0)
    print(f"{name}: cubes={len(cubes)} tex={ts} overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%} glow_px={gpx} floating={fl}")


if __name__ == "__main__":
    for n in MODELS:
        build_one(n)
