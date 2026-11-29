#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 3 rev2 — СТАТИЧНЫЕ блоки (БЕЗ GeckoLib), ванильный Block Model JSON.
Правки Директора:
 * meat_bulb — ДВЕ вариации: напольная (стоит на земле, усики свисают вниз) + потолочная (свисает с потолка).
 * tendon_spikes — палитра/паттерн КОСТИ, совпадает с окостенелыми блоками (ossified_flesh), и
   НАСТОЯЩИЕ острые шипы (base->tip сужение), чтобы урон при наступании был визуально очевиден.
Палитры из release-jar carnis-3.18.0. Эмиссив циан #00FFFF (cyan_all). Blockstates + item models.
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


def el(frm, to):
    return {"from": frm, "to": to, "faces": {f: {"texture": "#all"} for f in ("up", "down", "north", "south", "east", "west")}}


def tendon_elements():
    # настоящие острые шипы: широкое основание -> тонкое остриё; все смотрят ВВЕРХ (урон очевиден)
    E = [el([0, 0.02, 0], [16, 0.5, 16])]
    spots = [(4, 4), (12, 4), (4, 12), (12, 12), (8, 8)]
    for i, (cx, cz) in enumerate(spots):
        tall = 12 if i == 4 else 10
        bw = 1.4 if i == 4 else 1.2
        E.append(el([cx - bw, 0.5, cz - bw], [cx + bw, 4.0, cz + bw]))          # основание
        E.append(el([cx - 0.45, 4.0, cz - 0.45], [cx + 0.45, float(tall), cz + 0.45]))  # остриё
    return E


def meat_floor_elements():
    # ~1/4 блока, как flesh_bulb_floor v3.18.0: росток из смещённых сегментов, луковица свисает
    # вбок под своим весом (росток согнут). Масштаб 0.4 от jar-floor, посажено на землю.
    return [el([5.8, 0, 6.8], [7.4, 1.2, 9.2]),   # основание ростка на земле
            el([5.8, 1.2, 7.2], [7.0, 3.2, 8.8]),  # стебель нижний
            el([6.2, 3.2, 7.2], [7.8, 4.4, 8.8]),  # стебель верхний (сдвиг +x)
            el([7.4, 3.6, 7.2], [9.0, 4.8, 8.8]),  # изгиб ростка под весом
            el([7.8, 2.0, 6.4], [10.2, 4.0, 9.6]),  # луковица свисает вбок
            el([8.2, 1.2, 6.8], [9.8, 2.0, 9.2]),  # низ луковицы
            el([7.4, 2.4, 6.8], [7.8, 3.6, 9.2])]  # перемычка росток-луковица


def meat_ceiling_elements():
    # ПРЯМАЯ подвесная: под гравитацией смотрит строго вниз, без изгиба (росток вертикальный)
    return [el([7.5, 13, 7.5], [8.5, 16, 8.5]),      # вертикальный росток к потолку
            el([6, 9, 6], [10, 13, 10]),            # луковица прямо под ростком
            el([6.5, 8.2, 6.5], [9.5, 9, 9.5]),      # низ луковицы
            el([5.6, 6, 7.2], [6.2, 9, 8.8]),        # усики строго вниз
            el([9.8, 6, 7.2], [10.4, 9, 8.8]),
            el([7.2, 6, 9.8], [8.8, 9, 10.4])]


def face_uv(e, face, s):
    f, t = e["from"], e["to"]
    if face in ("up", "down"): u1, v1, u2, v2 = f[0], f[2], t[0], t[2]
    elif face in ("north", "south"): u1, v1, u2, v2 = f[0], f[1], t[0], t[1]
    else: u1, v1, u2, v2 = f[2], f[1], t[2], t[1]
    return [round(u1 * s, 2), round(v1 * s, 2), round(u2 * s, 2), round(v2 * s, 2)]


def write_block(name, elements, texsize, texname=None):
    s = texsize / 16.0
    els = []
    for e in elements:
        ee = {"from": e["from"], "to": e["to"], "faces": {f: {"texture": "#all", "uv": face_uv(e, f, s)} for f in e["faces"]}}
        els.append(ee)
    tn = texname or name  #FIX: текстура одна на обе вариации (meat_bulb.png), не per-variant
    model = {"parent": "minecraft:block/block", "textures": {"particle": f"carnis:block/{tn}", "all": f"carnis:block/{tn}"}, "elements": els}
    (BM / f"{name}.json").write_text(json.dumps(model, ensure_ascii=False, indent=2))


def copy_tex(name, jarpath):
    z = zipfile.ZipFile(JAR); im = Image.open(io.BytesIO(z.read("assets/carnis/" + jarpath))).convert("RGBA")
    im.save(TB / f"{name}.png"); return im


def meat_glow(im):
    W, H = im.size; g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gp = g.load()
    # эмиссив минимальный: один короткий тонкий шов-крест (мало циана)
    for y in range(H):
        for x in range(W):
            if (x == W // 2 and H // 2 - 4 <= y <= H // 2 + 4) or (y == H // 2 and W // 2 - 4 <= x <= W // 2 + 4):
                gp[x, y] = GLOW
    g.save(TB / "meat_bulb_glowmask.png"); g.save(TB / "meat_bulb_e.png")


def preview_geo(name, elements, texsize):
    bones = []; s = texsize / 16.0
    for i, e in enumerate(elements):
        f, t = e["from"], e["to"]; sz = [t[k] - f[k] for k in range(3)]
        uv = {}
        for face in gr.FACES:
            a = face_uv(e, face, s); uv[face] = {"uv": [a[0], a[1]], "uv_size": [a[2] - a[0], a[3] - a[1]]}
        bones.append({"name": f"e{i}", "parent": None, "pivot": [0, 0, 0], "cubes": [{"origin": f, "size": sz, "uv": uv}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.carnis.{name}",
            "texture_width": texsize, "texture_height": texsize}, "bones": bones}]}


def render(name, elements, texsize, tex):
    doc = preview_geo(name, elements, texsize)
    (ART / f"previews/{name}_block_preview.geo.json").write_text(json.dumps(doc, indent=2))
    b, c, _ = gr.load_geo(ART / f"previews/{name}_block_preview.geo.json")
    glow = Image.open(TB / "meat_bulb_glowmask.png").convert("RGBA") if name.startswith("meat") else Image.new("RGBA", (texsize, texsize), (0, 0, 0, 0))
    im = gr.render_model(b, c, tex, glow, yaw_deg=200, canvas=300, px_per_unit=14, gecko=True).convert("RGB")
    if name.startswith("meat"):
        from PIL import ImageDraw
        d = ImageDraw.Draw(im); s = 16 * 14; x0 = (300 - s) // 2; y0 = (300 - s) // 2
        d.rectangle([x0, y0, x0 + s, y0 + s], outline=(90, 90, 100))
        d.text((x0 + 2, y0 + 2), "1 block", fill=(120, 120, 130))
    im.save(ART / f"previews/{name}_preview.png"); return im


def main():
    # tendon_spikes: палитра/паттерн окостенелых блоков (ossified), 64px как у ossified
    ts = copy_tex("tendon_spikes", "textures/block/ossified_flesh_0.png")
    mb = copy_tex("meat_bulb", "textures/block/flesh_bulb.png")
    meat_glow(mb)
    TE, MF, MC = tendon_elements(), meat_floor_elements(), meat_ceiling_elements()
    write_block("tendon_spikes", TE, ts.size[0])
    write_block("meat_bulb_floor", MF, 32, texname="meat_bulb"); write_block("meat_bulb_ceiling", MC, 32, texname="meat_bulb")
    (BS / "tendon_spikes.json").write_text(json.dumps({"variants": {"": {"model": "carnis:block/tendon_spikes"}}}, indent=2))
    (BS / "meat_bulb.json").write_text(json.dumps({"variants": {
        "hanging=false": {"model": "carnis:block/meat_bulb_floor"},
        "hanging=true": {"model": "carnis:block/meat_bulb_ceiling"}}}, indent=2))
    (BM / "tendon_spikes_item.json").write_text(json.dumps({"parent": "carnis:block/tendon_spikes"}, indent=2))
    (BM / "meat_bulb_item.json").write_text(json.dumps({"parent": "carnis:block/meat_bulb_floor"}, indent=2))
    for nm, E, tsz, tex in [("tendon_spikes", TE, ts.size[0], ts), ("meat_bulb_floor", MF, 32, mb), ("meat_bulb_ceiling", MC, 32, mb)]:
        hmax = max(e["to"][1] for e in E)
        bad = [e for e in E if any(e["to"][k] - e["from"][k] <= 0 for k in range(3)) or max(e["to"]) > 16 or min(e["from"]) < 0]
        render(nm, E, tsz, tex)
        px = [p for p in tex.getdata() if p[3] > 0]
        print(f"{nm}: elements={len(E)} hmax={hmax} tex={tsz} colors={len(set(px))} bounds_bad={len(bad)}")


if __name__ == "__main__":
    main()
