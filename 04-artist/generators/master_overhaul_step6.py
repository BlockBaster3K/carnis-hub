#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 6 — purifying_flamethrower (18-24), pneumatic_inoculator (16-20) +
жидкости infected_slime / gastric_juice (still/flow 16x16 animated) + вёдра.
Палитры/эталоны из release-jar carnis-3.18.0: bio_purifier, pneumatic_inoculator_geo,
tainted_sludge (=infected_slime), gastric_acid (=gastric_juice), bucket-текстуры.
Эмиссив ЦИАН #00FFFF (cyan_all). Канон 1.12.0 per-face UV, inflate уникальный, без парящих.
"""
from __future__ import annotations
import json, random, sys, zipfile, io
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check

REF = ART / "reference" / "integrator_3_18_0"; JAR = Path("/tmp/carnis-3.18.0.jar")
GLOW = (0, 255, 255)
TB = ART / "textures" / "block"; TB.mkdir(parents=True, exist_ok=True)
TI = ART / "textures" / "item"; TI.mkdir(parents=True, exist_ok=True)


def src(fn):
    im = Image.open(REF / fn).convert("RGBA"); px = im.load(); W, H = im.size
    opaque = [px[x, y] for y in range(H) for x in range(W) if px[x, y][3] > 0]
    rng = random.Random(5)
    for y in range(H):
        for x in range(W):
            if px[x, y][3] == 0: px[x, y] = opaque[rng.randrange(len(opaque))]
    return im.load(), im.size


SRC = {"purifier": src("textures_item_bio_purifier.png"), "inoculator": src("textures_item_pneumatic_inoculator_geo.png")}


PAL = {}
def _pal(mat):
    if mat not in PAL:
        px, (sw, sh) = SRC[mat]
        PAL[mat] = sorted({px[x, y] for y in range(sh) for x in range(sw)})
    return PAL[mat]


def paint_ref(lookup, cubes, W, H):
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    matby = {c["bone"]: c["mat"] for c in cubes}; rng = random.Random(7)
    for (bn, f), (u, v, w, h) in lookup.items():
        mat = matby.get(bn, "purifier"); px, (sw, sh) = SRC[mat]; pal = _pal(mat)
        ox, oy = rng.randrange(sw), rng.randrange(sh)
        for j in range(h):
            for i in range(w):
                X, Y = u + i, v + j
                r, g, b, a = px[(X + ox) % sw, (Y + oy) % sh]
                h2 = (((X // 2) * 73856093) ^ ((Y // 2) * 19349663)) & 0xFFFF
                if h2 % 100 < 65:  # зерно металла: разброс доминанты
                    q = pal[h2 % len(pal)]
                    r = int(r * 0.5 + q[0] * 0.5); g = int(g * 0.5 + q[1] * 0.5); b = int(b * 0.5 + q[2] * 0.5)
                tp[X, Y] = (r, g, b, 255)
    return tex


def C(cubes, bone, o, s, mat, parent="item_root", pivot=None):
    cubes.append(dict(bone=bone, parent=parent, pivot=pivot or [o[0] + s[0] / 2, o[1], o[2] + s[2] / 2],
                      origin=[round(x, 3) for x in o], size=[round(x, 3) for x in s], mat=mat))


def build_purifying_flamethrower():
    cubes = []; G = [("item_root", None, [0, 0, 0])]
    C(cubes, "body_tank", [-5, 4, -6], [10, 9, 12], "purifier")
    C(cubes, "side_plate_l", [-5.8, 4, -5], [1, 9, 10], "purifier")
    C(cubes, "side_plate_r", [4.8, 4, -5], [1, 9, 10], "purifier")
    C(cubes, "top_cap", [-5, 12.5, -5], [10, 1.5, 10], "purifier")
    C(cubes, "grip", [-2.5, -3, 1], [5, 8, 5], "purifier")
    C(cubes, "trigger", [-2, -1, -5], [4, 6, 4], "purifier")
    C(cubes, "pressure_tank", [-4, 13.5, -3], [8, 6, 8], "purifier")
    C(cubes, "tank_ring_0", [-4.4, 14, -3.4], [8.8, 1.3, 8.8], "purifier")
    C(cubes, "tank_ring_1", [-4.4, 17.5, -3.4], [8.8, 1.3, 8.8], "purifier")
    C(cubes, "nozzle", [-1.3, 19.5, 0], [2.6, 2.6, 2.6], "purifier")
    C(cubes, "wick", [-0.8, 21.5, 0.5], [1.6, 2, 1.6], "purifier")
    C(cubes, "barrel_l", [-4, 6.5, -25], [2.6, 2.6, 20], "purifier")
    C(cubes, "barrel_r", [1.4, 6.5, -25], [2.6, 2.6, 20], "purifier")
    for i, z in enumerate((-20, -16, -12, -8)):
        C(cubes, f"barrel_ring_l_{i}", [-4.4, 6, z], [3.4, 3.6, 0.9], "purifier")
        C(cubes, f"barrel_ring_r_{i}", [1.0, 6, z], [3.4, 3.6, 0.9], "purifier")
    C(cubes, "brass_valve_l", [-5.5, 8, -2], [1.2, 3, 3], "purifier")
    C(cubes, "brass_valve_r", [4.3, 8, -2], [1.2, 3, 3], "purifier")
    C(cubes, "fuel_feed", [4, 12.5, -3.5], [1, 1, 5], "purifier")
    return cubes, G, 64


def flamethrower_ops():
    return [("rect", "wick", "up", 0.1, 0.1, 0.8, 0.8), ("rect", "nozzle", "up", 0.2, 0.2, 0.6, 0.6)]


def build_pneumatic_inoculator():
    cubes = []; G = [("item_root", None, [0, 0, 0])]
    C(cubes, "cylinder_body", [-2, 6, -7], [4, 4, 13], "inoculator")
    C(cubes, "trocar", [-1, 7, -13], [2, 2, 7], "inoculator")
    C(cubes, "trocar_tip", [-0.6, 7.4, -15], [1.2, 1.2, 2.5], "inoculator")
    C(cubes, "flask", [-2, 6, 6], [4, 5, 4], "inoculator")
    C(cubes, "flask_neck", [-1.5, 4, 6.5], [3, 2.5, 3], "inoculator")
    C(cubes, "flask_liquid", [-1.5, 6.5, 6.5], [3, 5, 3], "inoculator")
    C(cubes, "gauge", [-2, 10, -3], [4, 3, 6], "inoculator")
    C(cubes, "gauge_face", [-1, 12.5, -2], [2, 1, 4], "inoculator")
    C(cubes, "piston_rod", [-1, 11, -2], [2, 3, 2], "inoculator")
    C(cubes, "piston_cross", [-3, 13.5, -1.5], [6, 1.5, 3], "inoculator")
    C(cubes, "piston_handle_l", [-3.5, 13, -1], [1.5, 2.5, 2], "inoculator")
    C(cubes, "piston_handle_r", [2, 13, -1], [1.5, 2.5, 2], "inoculator")
    C(cubes, "grip", [-1.5, 2, 2], [3, 5, 3], "inoculator")
    C(cubes, "trigger", [-1, 4, -1], [2, 3, 2], "inoculator")
    C(cubes, "valve_l", [-2.8, 7, -1], [1, 3, 3], "inoculator")
    C(cubes, "valve_r", [1.8, 7, -1], [1, 3, 3], "inoculator")
    C(cubes, "collar", [-2.3, 6, -7.5], [4.6, 4.6, 1.5], "inoculator")
    C(cubes, "back_cap", [-2.3, 6, 5], [4.6, 4.6, 1.5], "inoculator")
    return cubes, G, 64


def inoculator_ops():
    return [("rect", "flask_liquid", "north", 0.2, 0.2, 0.6, 0.6), ("rect", "gauge_face", "up", 0.2, 0.2, 0.6, 0.6)]


MODELS = {"purifying_flamethrower": (build_purifying_flamethrower, "geometry.carnis.purifying_flamethrower", flamethrower_ops),
          "pneumatic_inoculator": (build_pneumatic_inoculator, "geometry.carnis.pneumatic_inoculator", inoculator_ops)}


def build_one(name):
    builder, ident, of = MODELS[name]; cubes, groups, ts = builder()
    doc = assemble(cubes, groups, ts, ident); lookup, overflow = allocate_uv(doc)
    tex = paint_ref(lookup, cubes, ts, ts); e = emissive(lookup, of(), ts, ts); fl = floating_check(cubes)
    (ART / f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{name}.png"); e.save(ART / f"textures/{name}_e.png"); e.save(ART / f"textures/{name}_glowmask.png")
    from collections import Counter
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    gpx = sum(1 for p in e.get_flattened_data() if p[3] > 0)
    print(f"{name}: cubes={len(cubes)} tex={ts} overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%} glow_px={gpx} floating={fl}")


def fluids():
    z = zipfile.ZipFile(JAR)
    mc = json.dumps({"animation": {"frametime": 6, "interpolate": True}})
    # infected_slime = tainted_sludge (already animated strips)
    for kind in ("still", "flow"):
        d = z.read(f"assets/carnis/textures/block/tainted_sludge_{kind}.png")
        (TB / f"infected_slime_{kind}.png").write_bytes(d); (TB / f"infected_slime_{kind}.png.mcmeta").write_text(mc)
    # gastric_juice = gastric_acid (single 16x16) -> animated 4-frame strip 16x64
    for kind in ("still", "flow"):
        base = Image.open(io.BytesIO(z.read(f"assets/carnis/textures/block/gastric_acid_{kind}.png"))).convert("RGBA")
        strip = Image.new("RGBA", (16, 64))
        import numpy as np
        a = np.array(base)
        for f in range(4):
            strip.paste(Image.fromarray(np.roll(a, f * 4, axis=0)), (0, f * 16))
        strip.save(TB / f"gastric_juice_{kind}.png"); (TB / f"gastric_juice_{kind}.png.mcmeta").write_text(mc)
    # buckets (бинаризация альфы {0,255} — стандарт проекта)
    for srcname, dst in (("tainted_sludge_bucket", "infected_slime_bucket"), ("gastric_acid_bucket", "gastric_juice_bucket")):
        im = Image.open(io.BytesIO(z.read(f"assets/carnis/textures/item/{srcname}.png"))).convert("RGBA")
        px = im.load()
        for y in range(im.size[1]):
            for x in range(im.size[0]):
                r, g, b, a = px[x, y]; px[x, y] = (r, g, b, 255 if a > 0 else 0)
        im.save(TI / f"{dst}.png")
    print("fluids+buckets written")


if __name__ == "__main__":
    for n in MODELS: build_one(n)
    fluids()
