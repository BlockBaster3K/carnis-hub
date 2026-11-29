#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 6 rev2 — правки Директора:
 1) огнемёт и инокулятор — ЧИСТЫЙ металл (сталь + латунь + тёмная рукоять), без «разноцветного» зерна;
 2) infected_slime — бордовый, цвета плоти; gastric_juice — зелёный, цвета кислоты;
 3) вёдра — простые иконки 16x16 в ванильном стиле;
 4) правильная посадка в руке и в GUI: кости root/turbine/fuel_feed/piston как в jar + display-трансформы.
Палитры построены на якорях из release-jar carnis-3.18.0 (bio_purifier / pneumatic_inoculator_geo).
Канон: format 1.12.0, per-face UV, уникальный inflate, без парящих кубов, эмиссив ЦИАН #00FFFF.
"""
from __future__ import annotations
import json, math, random, sys
from pathlib import Path
from collections import Counter
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check

TB = ART / "textures" / "block"; TI = ART / "textures" / "item"
MB = ART / "blockmodels"; MI = ART / "itemmodels"; BS = ART / "blockstates"; AN = ART / "animations"
for d in (TB, TI, MB, MI, BS, AN): d.mkdir(parents=True, exist_ok=True)
GLOW = (0, 255, 255)

# ---------------------------------------------------------------- палитры (якоря jar)
# bio_purifier: сталь (73,78,69)+(41,36,31); латунь (92,37,17)/(183,100,58)/(213,193,140)/(255,205,72); бронза (67,52,43)
# pneumatic_inoculator_geo: сталь (55,57,52)/(69,71,66)/(75,77,72)/(85,87,82)/(95,97,92);
#                           латунь (75,45,36)/(165,111,60)/(219,184,99)/(235,200,115); стекло (88,172,151)/(92,176,155)
RAMPS = {
    "fp_steel":  [(41, 36, 31), (57, 59, 52), (73, 78, 69), (88, 93, 83), (104, 110, 98)],
    "fp_brass":  [(92, 37, 17), (140, 74, 40), (183, 100, 58), (213, 193, 140), (255, 205, 72)],
    "fp_rubber": [(38, 32, 27), (52, 42, 35), (67, 52, 43), (80, 63, 52), (94, 76, 63)],
    "in_steel":  [(55, 57, 52), (69, 71, 66), (75, 77, 72), (85, 87, 82), (95, 97, 92)],
    "in_brass":  [(75, 45, 36), (120, 78, 48), (165, 111, 60), (219, 184, 99), (235, 200, 115)],
    "in_glass":  [(52, 104, 92), (70, 138, 122), (88, 172, 151), (92, 176, 155), (128, 206, 186)],
    "in_rubber": [(40, 30, 26), (58, 38, 32), (75, 45, 36), (90, 56, 46), (100, 56, 53)],
}
# сдвиг яркости по грани: верх светлее, низ темнее — читаемый объём вместо случайной мешанины
FACE_SHADE = {"up": 1.0, "north": 0.62, "south": 0.45, "east": 0.78, "west": 0.35, "down": 0.15}


def noise2(x, y, seed):
    """низкочастотный шум (без высокочастотной «шахматки»)"""
    return (math.sin((x + seed) * 0.55) + math.sin((y - seed) * 0.41) +
            math.sin((x + y) * 0.29 + seed)) / 3.0


def paint(lookup, cubes, W, H, seed=11):
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    matby = {c["bone"]: c["mat"] for c in cubes}
    for (bn, face), (u, v, w, h) in lookup.items():
        ramp = RAMPS[matby[bn]]; base = FACE_SHADE[face]
        for j in range(h):
            for i in range(w):
                X, Y = u + i, v + j
                n = noise2(X, Y, seed + sum(bn.encode()) % 17)  # стабильный хэш (hash() рандомизируется между запусками)
                t = max(0.0, min(1.0, base * 0.82 + 0.18 + n * 0.16))
                idx = min(len(ramp) - 1, int(t * len(ramp)))
                r, g, b = ramp[idx]
                # мягкая микро-вариация яркости (±4) — металл «дышит», но остаётся однотонным
                d = int(round(n * 4))
                tp[X, Y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), 255)
    return tex


def C(cubes, bone, o, s, mat, parent="root", pivot=None):
    cubes.append(dict(bone=bone, parent=parent, pivot=pivot or [o[0] + s[0] / 2, o[1], o[2] + s[2] / 2],
                      origin=[round(x, 3) for x in o], size=[round(x, 3) for x in s], mat=mat))


# ---------------------------------------------------------------- огнемёт (24 куба)
def build_flamethrower():
    c = []
    G = [("root", None, [0, 8, 0]), ("turbine", "root", [6, 9.5, 0]),
         ("fuel_feed", "root", [4.5, 13, -1.5]), ("pilot_light", "root", [0, 10.2, -24])]
    C(c, "body_tank",      [-4.5, 5, -3],      [9, 8, 11],      "fp_steel")
    C(c, "tank_band_0",    [-4.9, 5.4, -1.5],  [9.8, 7.2, 1.4], "fp_brass")
    C(c, "tank_band_1",    [-4.9, 5.4, 3.5],   [9.8, 7.2, 1.4], "fp_brass")
    C(c, "tank_cap_top",   [-2.5, 12.6, 1],    [5, 1.6, 5],     "fp_brass")
    C(c, "pressure_gauge", [-1.6, 13.8, 2],    [3.2, 2.2, 3.2], "fp_steel")
    C(c, "grip",           [-2, -3.5, 3],      [4, 9, 4.5],     "fp_rubber")
    C(c, "grip_cap",       [-2.3, -4.2, 2.7],  [4.6, 1.2, 5.1], "fp_brass")
    C(c, "trigger_guard",  [-1.6, 1.5, 0.5],   [3.2, 1.2, 3],   "fp_steel")
    C(c, "trigger",        [-1, 2.2, 1.2],     [2, 2.4, 1.2],   "fp_brass")
    C(c, "receiver",       [-3, 5.5, -8],      [6, 5, 6],       "fp_steel")
    C(c, "barrel",         [-1.6, 7, -22],     [3.2, 3.2, 15],  "fp_steel")
    C(c, "shroud_0",       [-2.2, 6.4, -20],   [4.4, 4.4, 2.2], "fp_steel")
    C(c, "shroud_1",       [-2.2, 6.4, -16],   [4.4, 4.4, 2.2], "fp_steel")
    C(c, "shroud_2",       [-2.2, 6.4, -12],   [4.4, 4.4, 2.2], "fp_steel")
    C(c, "muzzle",         [-2.4, 6.2, -24],   [4.8, 4.8, 2.4], "fp_brass")
    C(c, "nozzle_tip",     [-1.4, 7.2, -25.6], [2.8, 2.8, 1.8], "fp_steel")
    C(c, "pilot_burner",   [-0.7, 10.2, -24.6], [1.4, 1.6, 1.4], "fp_brass", parent="pilot_light", pivot=[0, 10.2, -24])
    C(c, "under_tube",     [-1.2, 4.2, -20],   [2.4, 2.4, 13],  "fp_steel")
    C(c, "tube_clamp_0",   [-1.6, 3.9, -17],   [3.2, 3.2, 1.2], "fp_brass")
    C(c, "tube_clamp_1",   [-1.6, 3.9, -11],   [3.2, 3.2, 1.2], "fp_brass")
    C(c, "turbine_housing", [4.4, 7.5, -1],    [1.4, 4, 4],     "fp_steel", parent="turbine", pivot=[6, 9.5, 0])
    C(c, "turbine_blade",  [5.6, 8.6, -0.2],   [0.5, 1.8, 2.4], "fp_brass", parent="turbine", pivot=[6, 9.5, 0])
    C(c, "fuel_hose",      [3.6, 12.2, -2],    [1.2, 1.2, 5],   "fp_brass", parent="fuel_feed", pivot=[4.5, 13, -1.5])
    C(c, "valve_wheel",    [-5.6, 8, 0],       [1.4, 3.2, 3.2], "fp_brass")
    return c, G, 64


def fp_ops():
    return [("rect", "pilot_burner", "up", 0.1, 0.1, 0.8, 0.8),
            ("rect", "nozzle_tip", "north", 0.25, 0.25, 0.5, 0.5)]


# ---------------------------------------------------------------- инокулятор (18 кубов)
def build_inoculator():
    c = []
    G = [("root", None, [0, 8, 0]), ("piston", "root", [0, 12, 3])]
    C(c, "cylinder_body",  [-2, 6, -6],        [4, 4, 12],      "in_steel")
    C(c, "cyl_band_0",     [-2.4, 5.6, -4],    [4.8, 4.8, 1.2], "in_brass")
    C(c, "cyl_band_1",     [-2.4, 5.6, 1],     [4.8, 4.8, 1.2], "in_brass")
    C(c, "trocar",         [-0.9, 7.1, -12],   [1.8, 1.8, 6.5], "in_steel")
    C(c, "trocar_tip",     [-0.5, 7.5, -14],   [1, 1, 2.2],     "in_steel")
    C(c, "trocar_collar",  [-1.4, 6.6, -7],    [2.8, 2.8, 1.4], "in_brass")
    C(c, "flask",          [-2.2, 5.5, 6],     [4.4, 5, 4.4],   "in_glass")
    C(c, "flask_liquid",   [-2.4, 6.2, 6.6],   [4.8, 2.6, 3.2], "in_glass")
    C(c, "flask_cap",      [-1.8, 10.3, 6.4],  [3.6, 1.4, 3.6], "in_brass")
    C(c, "grip",           [-1.6, 1.5, 2.5],   [3.2, 5, 3.4],   "in_rubber")
    C(c, "trigger",        [-1, 3.6, 1.8],     [2, 2.6, 1.6],   "in_brass")
    C(c, "gauge_housing",  [-2.2, 9.4, -3],    [4.4, 3, 4.4],   "in_steel")
    C(c, "gauge_face",     [-1.5, 12.2, -2.3], [3, 1.2, 3],     "in_glass")
    C(c, "piston_rod",     [-0.9, 9.6, 3],     [1.8, 4.4, 1.8], "in_steel", parent="piston", pivot=[0, 12, 3])
    C(c, "piston_cross",   [-3.2, 13.4, 2.4],  [6.4, 1.6, 3],   "in_steel", parent="piston", pivot=[0, 12, 3])
    C(c, "piston_knob_l",  [-3.8, 13, 2.8],    [1.4, 2.4, 2.2], "in_brass", parent="piston", pivot=[0, 12, 3])
    C(c, "piston_knob_r",  [2.4, 13, 2.8],     [1.4, 2.4, 2.2], "in_brass", parent="piston", pivot=[0, 12, 3])
    C(c, "back_cap",       [-2.3, 5.7, 5.2],   [4.6, 4.6, 1.4], "in_brass")
    return c, G, 64


def in_ops():
    return [("rect", "flask_liquid", "north", 0.15, 0.2, 0.7, 0.6),
            ("rect", "gauge_face", "up", 0.2, 0.2, 0.6, 0.6)]


MODELS = {
    "purifying_flamethrower": (build_flamethrower, "geometry.carnis.purifying_flamethrower", fp_ops),
    "pneumatic_inoculator": (build_inoculator, "geometry.carnis.pneumatic_inoculator", in_ops),
}


# ---------------------------------------------------------------- display-трансформы
def aabb(cubes):
    lo = [min(c["origin"][i] for c in cubes) for i in range(3)]
    hi = [max(c["origin"][i] + c["size"][i] for c in cubes) for i in range(3)]
    return lo, hi


def gui_transform(cubes, rot, target=13.5):
    """GUI: вписывание по 2D-ПРОЕКЦИИ силуэта в иконку 16px + точная центровка.
    scale = target / max(проекционный габарит X,Y); translation = -центр проекции (в т.ч. Z)."""
    import numpy as np
    pts = []
    for c in cubes:
        o, s = c["origin"], c["size"]
        for dx in (0, s[0]):
            for dy in (0, s[1]):
                for dz in (0, s[2]):
                    pts.append([o[0] + dx, o[1] + dy, o[2] + dz])
    P = np.array(pts, dtype=float); R = gr._gecko_R(rot)
    Q = (R @ P.T).T
    ext = Q.max(axis=0) - Q.min(axis=0)
    scale = round(target / max(ext[0], ext[1]), 3)
    Q = Q * scale
    center = (Q.max(axis=0) + Q.min(axis=0)) / 2
    return {"rotation": list(rot), "translation": [round(float(-v), 2) for v in center], "scale": [scale] * 3}


def display_json(name, cubes, particle):
    if name == "purifying_flamethrower":
        hand = {"thirdperson_righthand": {"rotation": [0, 90, -35], "translation": [0, 2, 1], "scale": [0.55] * 3},
                "thirdperson_lefthand": {"rotation": [0, 270, 35], "translation": [0, 2, 1], "scale": [0.55] * 3},
                "firstperson_righthand": {"rotation": [0, 90, 0], "translation": [1, 2, 1], "scale": [0.7] * 3},
                "firstperson_lefthand": {"rotation": [0, 270, 0], "translation": [-1, 2, 1], "scale": [0.7] * 3}}
        gui = gui_transform(cubes, [18, 112, 0], target=13.5)
    else:
        hand = {"thirdperson_righthand": {"rotation": [0, -90, 25], "translation": [1.5, 2.0, -1.0], "scale": [0.8] * 3},
                "thirdperson_lefthand": {"rotation": [0, 90, -25], "translation": [-1.5, 2.0, -1.0], "scale": [0.8] * 3},
                "firstperson_righthand": {"rotation": [0, -90, 15], "translation": [1.13, 3.2, 1.13], "scale": [0.7] * 3},
                "firstperson_lefthand": {"rotation": [0, 90, -15], "translation": [-1.13, 3.2, 1.13], "scale": [0.7] * 3}}
        gui = gui_transform(cubes, [20, -62, -12], target=13.5)
    disp = dict(hand); disp["gui"] = gui
    disp["ground"] = {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.5] * 3}
    disp["fixed"] = {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [0.6] * 3}
    disp["head"] = {"rotation": [0, 180, 0], "translation": [0, 8, 0], "scale": [0.6] * 3}
    return {"parent": "builtin/entity", "textures": {"particle": particle}, "display": disp}


def animations(name):
    if name == "purifying_flamethrower":
        return {"format_version": "1.8.0", "animations": {
            "animation.purifying_flamethrower.idle": {"loop": True, "animation_length": 2.0, "bones": {
                "root": {"rotation": {"0.0": [0, 0, 0], "1.0": [1.5, 0, -1.0], "2.0": [0, 0, 0]},
                          "position": {"0.0": [0, 0, 0], "1.0": [0, 0.12, 0], "2.0": [0, 0, 0]}},
                "turbine": {"rotation": {"0.0": [0, 0, 0], "2.0": [360, 0, 0]}},
                "fuel_feed": {"position": {"0.0": [0, 0, 0], "1.0": [0, 0.12, 0], "2.0": [0, 0, 0]}}}},
            "animation.purifying_flamethrower.firing": {"loop": True, "animation_length": 0.2, "bones": {
                "root": {"rotation": {"0.0": [0, 0, 0], "0.05": [-5, 0.8, -1.5], "0.2": [0, 0, 0]},
                          "position": {"0.0": [0, 0, 0], "0.05": [0, 0, 1.2], "0.2": [0, 0, 0]}},
                "turbine": {"rotation": {"0.0": [0, 0, 0], "0.2": [360, 0, 0]}},
                "pilot_light": {"scale": {"0.0": [1, 1, 1], "0.1": [1.15, 1.25, 1.15], "0.2": [1, 1, 1]}}}}}}
    return {"format_version": "1.8.0", "animations": {
        "animation.pneumatic_inoculator.idle": {"loop": True, "animation_length": 2.4, "bones": {
            "root": {"position": {"0.0": [0, 0, 0], "1.2": [0, 0.1, 0], "2.4": [0, 0, 0]}}}},
        "animation.pneumatic_inoculator.fire": {"loop": False, "animation_length": 0.35, "bones": {
            "root": {"rotation": {"0.0": [0, 0, 0], "0.06": [-8, 0, 1], "0.35": [0, 0, 0]},
                      "position": {"0.0": [0, 0, 0], "0.06": [0, 0, 1.4], "0.35": [0, 0, 0]}},
            "piston": {"position": {"0.0": [0, 0, 0], "0.06": [0, 0, -2.6], "0.3": [0, 0, -2.6], "0.35": [0, 0, 0]}}}}}}


def build_one(name):
    builder, ident, of = MODELS[name]; cubes, groups, ts = builder()
    doc = assemble(cubes, groups, ts, ident); lookup, overflow = allocate_uv(doc)
    tex = paint(lookup, cubes, ts, ts); e = emissive(lookup, of(), ts, ts); fl = floating_check(cubes)
    (ART / f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{name}.png"); e.save(ART / f"textures/{name}_e.png"); e.save(ART / f"textures/{name}_glowmask.png")
    (MI / f"{name}.json").write_text(json.dumps(display_json(name, cubes, f"carnis:item/{name}"), indent=2))
    (AN / f"{name}.animation.json").write_text(json.dumps(animations(name), ensure_ascii=False, indent=2))
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    gpx = sum(1 for p in e.get_flattened_data() if p[3] > 0)
    lo, hi = aabb(cubes)
    print(f"{name}: cubes={len(cubes)} overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%} "
          f"glow={gpx} floating={fl} aabb={[round(v,1) for v in lo]}..{[round(v,1) for v in hi]}")


# ---------------------------------------------------------------- жидкости
FLESH = [(84, 40, 54), (104, 47, 64), (157, 80, 94), (179, 106, 105), (196, 126, 119)]   # бордо / плоть
ACID = [(30, 58, 12), (47, 90, 18), (76, 138, 30), (111, 191, 42), (156, 255, 112)]      # кислота


def fluid_strip(ramp, size, frames, flow=False, seed=3):
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0)); sp = strip.load()
    for f in range(frames):
        ph = f * (2 * math.pi / frames)
        for y in range(size):
            for x in range(size):
                if flow:
                    v = (math.sin((y * 0.55) - ph) * 0.6 + math.sin((x * 0.31) + (y * 0.17) + ph) * 0.4)
                else:
                    v = (math.sin(x * 0.42 + ph) + math.sin(y * 0.37 - ph) + math.sin((x + y) * 0.23 + ph)) / 3
                t = (v + 1) / 2
                # лёгкая зернистость (детерминированный хэш) — жидкость читается пиксельно, не «размытым пятном»
                hsh = ((x * 73856093) ^ (y * 19349663) ^ (f * 83492791)) & 0xFF
                if hsh % 7 == 0:
                    t += 0.22 if (hsh >> 3) % 2 else -0.22
                t = max(0.0, min(1.0, t))
                idx = min(len(ramp) - 1, int(t * len(ramp)))
                r, g, b = ramp[idx]
                d = int(round(v * 5))
                sp[x, f * size + y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), 255)
    return strip


def bucket_icon(ramp, path):
    """простое ведро 16x16 в ванильном стиле: дужка, ободок, трапеция, жидкость сверху"""
    OUT = (54, 54, 58); DARK = (110, 110, 116); MID = (158, 158, 166); LIGHT = (205, 205, 212); HI = (232, 232, 238)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); p = im.load()

    def put(x, y, c):
        if 0 <= x < 16 and 0 <= y < 16: p[x, y] = (*c, 255)

    # дужка
    for x in range(5, 11): put(x, 1, OUT)
    put(4, 2, OUT); put(11, 2, OUT); put(3, 3, OUT); put(12, 3, OUT)
    put(4, 3, MID); put(11, 3, MID)
    # ободок
    for x in range(2, 14): put(x, 4, OUT); put(x, 5, HI if x < 8 else LIGHT)
    # жидкость
    for x in range(3, 13):
        put(x, 6, ramp[3]); put(x, 7, ramp[2])
    put(4, 6, ramp[4]); put(9, 6, ramp[4])
    # корпус-трапеция
    for y in range(8, 14):
        inset = 1 + (y - 8) // 2
        l, r = 2 + inset, 13 - inset
        put(l, y, OUT); put(r, y, OUT)
        for x in range(l + 1, r):
            put(x, y, LIGHT if x <= l + 2 else (MID if x < r - 2 else DARK))
    # дно
    for x in range(5, 11): put(x, 14, OUT)
    for x in range(6, 10): put(x, 13, DARK)
    im.save(path)


def fluids():
    mc = json.dumps({"animation": {"frametime": 6, "interpolate": True}}, indent=2)
    for nm, ramp in (("infected_slime", FLESH), ("gastric_juice", ACID)):
        fluid_strip(ramp, 16, 4, flow=False, seed=3).save(TB / f"{nm}_still.png")
        fluid_strip(ramp, 32, 4, flow=True, seed=7).save(TB / f"{nm}_flow.png")
        for k in ("still", "flow"): (TB / f"{nm}_{k}.png.mcmeta").write_text(mc)
        bucket_icon(ramp, TI / f"{nm}_bucket.png")
        (MI / f"{nm}_bucket.json").write_text(json.dumps(
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"carnis:item/{nm}_bucket"}}, indent=2))
        (MB / f"{nm}.json").write_text(json.dumps({"textures": {"particle": f"carnis:block/{nm}_still"}}, indent=2))
        (BS / f"{nm}.json").write_text(json.dumps({"variants": {"": {"model": f"carnis:block/{nm}"}}}, indent=2))
    print("fluids (бордо/кислота) + простые вёдра 16x16 + модели/блокстейты записаны")


if __name__ == "__main__":
    for n in MODELS: build_one(n)
    fluids()
