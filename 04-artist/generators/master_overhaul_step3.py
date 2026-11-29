#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 3 — СТАТИЧНЫЕ блоки (БЕЗ GeckoLib): ванильный Block Model JSON, tex 16/32.
tendon_spikes (6-8 elements, h10-12: plate Y=0.02 + 5 inward stakes + tendon threads) и
meat_bulb (5-7 elements, 10x12x10: root + petal bulb + whiskers, emissive seams).
Палитры — из release-jar carnis-3.18.0 (sinew_spikes / flesh_bulb), Директор: «по тому же пути».
Эмиссив циан #00FFFF (cyan_all). Blockstates + item models. Превью через geo_render (конвертация).
"""
from __future__ import annotations
import json, sys, zipfile, io
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr
REF = ART / "reference" / "integrator_3_18_0"
JAR = Path("/tmp/carnis-3.18.0.jar")
GLOW = (0, 255, 255, 255)
BM = ART / "blockmodels"; BM.mkdir(exist_ok=True)
TB = ART / "textures" / "block"; TB.mkdir(parents=True, exist_ok=True)
BS = ART / "blockstates"; BS.mkdir(exist_ok=True)


def el(frm, to, rot=None):
    e = {"from": frm, "to": to, "faces": {f: {"texture": "#all"} for f in ("up", "down", "north", "south", "east", "west")}}
    if rot: e["rotation"] = rot
    return e


def tendon_elements():
    E = [el([0, 0.02, 0], [16, 0.5, 16])]
    E.append(el([6, 0.5, 2], [10, 6, 5], {"origin": [8, 0.5, 3.5], "axis": "x", "angle": -22.5}))
    E.append(el([6, 0.5, 11], [10, 6, 14], {"origin": [8, 0.5, 12.5], "axis": "x", "angle": 22.5}))
    E.append(el([2, 0.5, 6], [5, 6, 10], {"origin": [3.5, 0.5, 8], "axis": "z", "angle": 22.5}))
    E.append(el([11, 0.5, 6], [14, 6, 10], {"origin": [12.5, 0.5, 8], "axis": "z", "angle": -22.5}))
    E.append(el([7, 0.5, 7], [9, 11, 9]))
    E.append(el([4, 0.5, 8], [12, 1.2, 9]))
    return E


def meat_elements():
    return [el([5, 0, 5], [11, 2, 11]), el([3, 2, 3], [13, 11, 13]), el([4, 11, 4], [12, 12, 12]),
            el([2, 6, 7], [3, 10, 9]), el([13, 6, 7], [14, 10, 9]), el([7, 6, 13], [9, 10, 14])]


def write_block(name, elements, tex):
    model = {"parent": "minecraft:block/block", "textures": {"particle": f"carnis:block/{name}", "all": f"carnis:block/{name}"},
             "elements": elements}
    (BM / f"{name}.json").write_text(json.dumps(model, ensure_ascii=False, indent=2))
    (BS / f"{name}.json").write_text(json.dumps({"variants": {"": {"model": f"carnis:block/{name}"}}}, indent=2))
    (BM / f"{name}_item.json").write_text(json.dumps({"parent": f"carnis:block/{name}"}, indent=2))


def copy_tex(name, jarpath, crop=None):
    z = zipfile.ZipFile(JAR); im = Image.open(io.BytesIO(z.read("assets/carnis/" + jarpath))).convert("RGBA")
    if crop: im = im.crop(crop)
    im.save(TB / f"{name}.png"); return im


def meat_glow(im):
    W, H = im.size; g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gp = g.load()
    # emissive seams: вертикальные/горизонтальные швы по сетке (циан)
    for y in range(H):
        for x in range(W):
            if x % 16 == 0 or y % 16 == 0 or (x + y) % 16 == 8:
                gp[x, y] = GLOW
    g.save(TB / "meat_bulb_glowmask.png"); g.save(TB / "meat_bulb_e.png")


def preview_geo(name, elements, texsize):
    bones = []; s = texsize / 16.0
    for i, e in enumerate(elements):
        f, t = e["from"], e["to"]; o = f; sz = [t[k] - f[k] for k in range(3)]
        uv = {}
        for face in gr.FACES:
            if face in ("up", "down"): u1, v1, u2, v2 = f[0], f[2], t[0], t[2]
            elif face in ("north", "south"): u1, v1, u2, v2 = f[0], f[1], t[0], t[1]
            else: u1, v1, u2, v2 = f[2], f[1], t[2], t[1]
            uv[face] = {"uv": [round(u1 * s, 2), round(v1 * s, 2)], "uv_size": [round((u2 - u1) * s, 2), round((v2 - v1) * s, 2)]}
        b = {"name": f"e{i}", "parent": None, "pivot": [0, 0, 0], "cubes": [{"origin": o, "size": sz, "uv": uv}]}
        if e.get("rotation"):
            r = e["rotation"]; ang = r["angle"]; ax = r["axis"]
            rot = [0, 0, 0]; rot[{"x": 0, "y": 1, "z": 2}[ax]] = ang
            b["rotation"] = rot; b["pivot"] = r["origin"]
        bones.append(b)
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.carnis.{name}",
            "texture_width": texsize, "texture_height": texsize}, "bones": bones}]}


def render(name, elements, texsize, tex):
    doc = preview_geo(name, elements, texsize)
    (ART / f"previews/{name}_block_preview.geo.json").write_text(json.dumps(doc, indent=2))
    b, c, _ = gr.load_geo(ART / f"previews/{name}_block_preview.geo.json")
    glow = Image.open(TB / f"{name}_glowmask.png").convert("RGBA") if (TB / f"{name}_glowmask.png").exists() else Image.new("RGBA", (texsize, texsize), (0, 0, 0, 0))
    im = gr.render_model(b, c, tex, glow, yaw_deg=200, canvas=300, px_per_unit=14, gecko=True).convert("RGB")
    im.save(ART / f"previews/{name}_preview.png"); return im


def main():
    ts = copy_tex("tendon_spikes", "textures/block/sinew_spikes.png", crop=(0, 0, 16, 16))
    mb = copy_tex("meat_bulb", "textures/block/flesh_bulb.png")
    meat_glow(mb)
    TE, ME = tendon_elements(), meat_elements()
    write_block("tendon_spikes", TE, 16); write_block("meat_bulb", ME, 32)
    for nm, E, tsz, tex in [("tendon_spikes", TE, 16, ts), ("meat_bulb", ME, 32, mb)]:
        hmax = max(e["to"][1] for e in E)
        bad = [e for e in E if any(e["to"][k] - e["from"][k] <= 0 for k in range(3)) or max(e["to"]) > 16 or min(e["from"]) < 0]
        render(nm, E, tsz, tex)
        px = [p for p in tex.getdata() if p[3] > 0]
        print(f"{nm}: elements={len(E)} hmax={hmax} tex={tsz} colors={len(set(px))} bounds_bad={len(bad)}")


if __name__ == "__main__":
    main()
