#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 7 — neuro_resonator_armor (GeckoLib biped, 4 части, 36–44 куба).
ТЗ: шлем — камертоны + глазная мембрана; нагрудник — резонатор + экзо-рёбра;
поножи — пучки бёдер + щитки колен; ботинки — шпоры на пятках. Inflate 0.28–0.38.
Кости biped как в jar (head/body/right_arm/left_arm/right_leg/left_leg/right_boot/left_boot),
идентификатор geometry.carnis.neuro_armor — drop-in замена существующей брони.
Палитры — якоря jar: neuro_armor.png (55,64,63), neuro_resonator_layer_1.png (41,52,59)…(61,72,79),
(115,38,48) плоть, (41,124,130) бирюза. Эмиссив — ЦИАН #00FFFF (cyan_all), включая глазницы.
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
from collections import Counter
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import geo_render as gr
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check

NAME = "neuro_resonator_armor"
IDENT = "geometry.carnis.neuro_armor"      # drop-in: так зовут гео в jar
TS = 128
GLOW = (0, 255, 255)

RAMPS = {
    "steel": [(38, 47, 54), (44, 55, 62), (50, 61, 68), (55, 64, 63), (61, 72, 79), (72, 84, 90)],
    "flesh": [(72, 24, 32), (94, 31, 40), (115, 38, 48), (134, 48, 58), (150, 62, 70)],
    "teal":  [(28, 84, 88), (41, 124, 130), (52, 146, 152), (66, 172, 178)],
    "dark":  [(22, 26, 28), (30, 36, 38), (38, 44, 46), (46, 53, 56)],
}
FACE_SHADE = {"up": 1.0, "north": 0.62, "south": 0.45, "east": 0.78, "west": 0.35, "down": 0.15}


def noise2(x, y, seed):
    return (math.sin((x + seed) * 0.55) + math.sin((y - seed) * 0.41) + math.sin((x + y) * 0.29 + seed)) / 3.0


def paint(lookup, cubes, W, H, seed=23):
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    matby = {c["bone"]: c["mat"] for c in cubes}
    for (bn, face), (u, v, w, h) in lookup.items():
        ramp = RAMPS[matby[bn]]; base = FACE_SHADE[face]
        for j in range(h):
            for i in range(w):
                X, Y = u + i, v + j
                n = noise2(X, Y, seed + sum(bn.encode()) % 19)
                t = max(0.0, min(0.999, base * 0.82 + 0.18 + n * 0.16))
                r, g, b = ramp[min(len(ramp) - 1, int(t * len(ramp)))]
                d = int(round(n * 4))
                tp[X, Y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), 255)
    return tex


def C(cubes, bone, parent, o, s, mat, inf, pivot=None):
    cubes.append(dict(bone=bone, parent=parent, pivot=pivot or [o[0] + s[0] / 2, o[1] + s[1] / 2, o[2] + s[2] / 2],
                      origin=[round(x, 3) for x in o], size=[round(x, 3) for x in s], mat=mat, inf=inf))


def build():
    c = []
    G = [("head", None, [0, 24, 0]), ("body", None, [0, 24, 0]),
         ("right_arm", None, [-5, 22, 0]), ("left_arm", None, [5, 22, 0]),
         ("right_leg", None, [-2, 12, 0]), ("left_leg", None, [2, 12, 0]),
         ("right_boot", None, [-2, 12, 0]), ("left_boot", None, [2, 12, 0]),
         ("membrane", "head", [0, 27.7, -4.2]), ("fork_l", "head", [-2.3, 31.4, 0]),
         ("fork_r", "head", [2.3, 31.4, 0]), ("resonator", "body", [0, 19.2, -2.4])]

    # --- ШЛЕМ (10): оболочка, надбровье, глазная мембрана, 2 камертона по 2 зубца, назатыльник
    C(c, "helm_shell", "head", [-4, 24, -4], [8, 8, 8], "steel", 0.300)
    C(c, "brow_ridge", "head", [-4.2, 29.4, -4.6], [8.4, 2, 1.2], "steel", 0.312)
    C(c, "eye_membrane", "membrane", [-3.2, 26.4, -4.5], [6.4, 2.6, 0.8], "teal", 0.324, pivot=[0, 27.7, -4.2])
    # камертон = U-образная вилка: зазор между зубцами 1.8 ед., чтобы после inflate (~0.32)
    # он остался видимым (~1.16 ед.) — иначе вилка слипается в столбик
    C(c, "fork_base_l", "fork_l", [-3.8, 31.4, -0.8], [3.0, 1.2, 1.6], "steel", 0.306, pivot=[-2.3, 31.4, 0])
    C(c, "fork_tine_l1", "fork_l", [-3.8, 32.4, -0.35], [0.6, 3.4, 0.7], "steel", 0.318, pivot=[-2.3, 31.4, 0])
    C(c, "fork_tine_l2", "fork_l", [-1.4, 32.4, -0.35], [0.6, 3.4, 0.7], "steel", 0.330, pivot=[-2.3, 31.4, 0])
    C(c, "fork_base_r", "fork_r", [0.8, 31.4, -0.8], [3.0, 1.2, 1.6], "steel", 0.309, pivot=[2.3, 31.4, 0])
    C(c, "fork_tine_r1", "fork_r", [0.8, 32.4, -0.35], [0.6, 3.4, 0.7], "steel", 0.321, pivot=[2.3, 31.4, 0])
    C(c, "fork_tine_r2", "fork_r", [3.2, 32.4, -0.35], [0.6, 3.4, 0.7], "steel", 0.333, pivot=[2.3, 31.4, 0])
    C(c, "nape_guard", "head", [-3.6, 23.4, 3.6], [7.2, 3, 1.2], "flesh", 0.315)

    # --- НАГРУДНИК (12): оболочка, резонатор (кольцо+ядро), 4 экзо-ребра, хребет, наплечники+наручи
    C(c, "chest_shell", "body", [-4, 12, -2], [8, 12, 4], "steel", 0.300)
    C(c, "resonator_ring", "resonator", [-2.8, 16.4, -2.6], [5.6, 5.6, 0.8], "steel", 0.312, pivot=[0, 19.2, -2.4])
    C(c, "resonator_core", "resonator", [-2.2, 17, -2.9], [4.4, 4.4, 1.2], "teal", 0.324, pivot=[0, 19.2, -2.4])
    C(c, "exo_rib_l0", "body", [-4.4, 19.5, -2.3], [1.2, 1, 4.6], "flesh", 0.330)
    C(c, "exo_rib_l1", "body", [-4.4, 17.2, -2.3], [1.2, 1, 4.6], "flesh", 0.336)
    C(c, "exo_rib_r0", "body", [3.2, 19.5, -2.3], [1.2, 1, 4.6], "flesh", 0.342)
    C(c, "exo_rib_r1", "body", [3.2, 17.2, -2.3], [1.2, 1, 4.6], "flesh", 0.348)
    C(c, "spine_plate", "body", [-1.4, 13, 1.8], [2.8, 10, 1], "steel", 0.306)
    C(c, "pauldron_r", "right_arm", [-8, 20, -2], [4.4, 4.4, 4], "steel", 0.318, pivot=[-5, 22, 0])
    C(c, "bracer_r", "right_arm", [-8, 16.2, -2], [4, 4.4, 4], "flesh", 0.327, pivot=[-5, 22, 0])
    C(c, "pauldron_l", "left_arm", [3.6, 20, -2], [4.4, 4.4, 4], "steel", 0.321, pivot=[5, 22, 0])
    C(c, "bracer_l", "left_arm", [4, 16.2, -2], [4, 4.4, 4], "flesh", 0.333, pivot=[5, 22, 0])

    # --- ПОНОЖИ (10): бедро, 2 пучка, щиток колена, защита голени — на каждую ногу
    for side, sx in (("r", -4.0), ("l", 0.0)):
        bone = "right_leg" if side == "r" else "left_leg"
        pv = [-2, 12, 0] if side == "r" else [2, 12, 0]
        b = 0.0 if side == "r" else 0.003
        C(c, f"thigh_shell_{side}", bone, [sx, 6, -2], [4, 6, 4], "steel", 0.300 + b, pivot=pv)
        C(c, f"thigh_bundle_{side}0", bone, [sx - 0.3, 8.5, -2.3], [1.3, 3, 4.6], "flesh", 0.312 + b, pivot=pv)
        C(c, f"thigh_bundle_{side}1", bone, [sx + 2.8, 8.5, -2.3], [1.2, 3, 4.6], "flesh", 0.324 + b, pivot=pv)
        C(c, f"knee_shield_{side}", bone, [sx - 0.2, 4.2, -2.8], [4.4, 3, 1.4], "steel", 0.336 + b, pivot=pv)
        C(c, f"shin_guard_{side}", bone, [sx, 1.5, -2.2], [4, 3.2, 4.4], "steel", 0.306 + b, pivot=pv)

    # --- БОТИНКИ (8): оболочка, носок, шпора на пятке, ободок щиколотки
    for side, sx in (("r", -4.0), ("l", 0.0)):
        bone = "right_boot" if side == "r" else "left_boot"
        pv = [-2, 12, 0] if side == "r" else [2, 12, 0]
        b = 0.0 if side == "r" else 0.003
        C(c, f"boot_shell_{side}", bone, [sx, 0, -2], [4, 3.4, 4], "steel", 0.300 + b, pivot=pv)
        C(c, f"toe_cap_{side}", bone, [sx - 0.1, 0, -3.4], [4.2, 2.2, 1.6], "steel", 0.312 + b, pivot=pv)
        C(c, f"heel_spur_{side}", bone, [sx + 1.4, 0.4, 1.8], [1.2, 1.2, 2.6], "steel", 0.324 + b, pivot=pv)
        C(c, f"ankle_band_{side}", bone, [sx - 0.2, 2.6, -2.2], [4.4, 1.4, 4.4], "flesh", 0.336 + b, pivot=pv)
    return c, G


PARTS = {"helmet": ["head", "membrane", "fork_l", "fork_r"],
         "chestplate": ["body", "resonator", "right_arm", "left_arm"],
         "leggings": ["right_leg", "left_leg"],
         "boots": ["right_boot", "left_boot"]}


def ops():
    o = [("rect", "eye_membrane", "north", 0.08, 0.15, 0.84, 0.7),
         ("rect", "resonator_core", "north", 0.15, 0.15, 0.7, 0.7)]
    for t in ("fork_tine_l1", "fork_tine_l2", "fork_tine_r1", "fork_tine_r2"):
        o.append(("rect", t, "up", 0.1, 0.1, 0.8, 0.8))
    for s in ("r", "l"):
        o.append(("rect", f"knee_shield_{s}", "north", 0.35, 0.3, 0.3, 0.4))
        o.append(("rect", f"heel_spur_{s}", "south", 0.2, 0.2, 0.6, 0.6))
    return o


def anims():
    return {"format_version": "1.8.0", "animations": {
        "animation.neuro_armor.idle": {"loop": True, "animation_length": 3.0, "bones": {
            "resonator": {"scale": {"0.0": [1, 1, 1], "1.5": [1.05, 1.05, 1.08], "3.0": [1, 1, 1]}},
            "membrane": {"scale": {"0.0": [1, 1, 1], "1.5": [1.02, 1.04, 1], "3.0": [1, 1, 1]}},
            "fork_l": {"rotation": {"0.0": [0, 0, 0], "0.75": [0, 0, 1.4], "1.5": [0, 0, 0], "2.25": [0, 0, -1.4], "3.0": [0, 0, 0]}},
            "fork_r": {"rotation": {"0.0": [0, 0, 0], "0.75": [0, 0, -1.4], "1.5": [0, 0, 0], "2.25": [0, 0, 1.4], "3.0": [0, 0, 0]}}}},
        "animation.neuro_armor.pulse": {"loop": False, "animation_length": 0.6, "bones": {
            "resonator": {"scale": {"0.0": [1, 1, 1], "0.12": [1.18, 1.18, 1.3], "0.6": [1, 1, 1]}},
            "membrane": {"scale": {"0.0": [1, 1, 1], "0.12": [1.06, 1.12, 1], "0.6": [1, 1, 1]}},
            "fork_l": {"rotation": {"0.0": [0, 0, 0], "0.1": [0, 0, 4], "0.3": [0, 0, -3], "0.6": [0, 0, 0]}},
            "fork_r": {"rotation": {"0.0": [0, 0, 0], "0.1": [0, 0, -4], "0.3": [0, 0, 3], "0.6": [0, 0, 0]}}}}}}


def main():
    cubes, groups = build()
    doc = assemble(cubes, groups, TS, IDENT)
    # канон: микро-inflate уникален у каждого куба (иначе компланарные грани)
    seen = set()
    for b in doc["minecraft:geometry"][0]["bones"]:
        for cc in b.get("cubes", []):
            v = cc["inflate"]
            while round(v, 5) in seen: v = round(v + 0.00005, 5)
            assert 0.28 <= v <= 0.38, f"inflate вне ТЗ: {v}"
            cc["inflate"] = round(v, 5); seen.add(round(v, 5))
    lookup, overflow = allocate_uv(doc)
    tex = paint(lookup, cubes, TS, TS); e = emissive(lookup, ops(), TS, TS)
    (ART / f"models/{NAME}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{NAME}.png"); e.save(ART / f"textures/{NAME}_e.png"); e.save(ART / f"textures/{NAME}_glowmask.png")
    (ART / f"animations/{NAME}.animation.json").write_text(json.dumps(anims(), ensure_ascii=False, indent=2))

    # связность внутри каждой части брони (кубов одной biped-цепочки)
    geo = doc["minecraft:geometry"][0]
    parent = {b["name"]: b.get("parent") for b in geo["bones"]}
    def root(n):
        while parent.get(n): n = parent[n]
        return n
    report = {}
    for part, roots in PARTS.items():
        cs = [dict(bone=c["bone"], origin=c["origin"], size=c["size"]) for c in cubes if root(c["parent"]) in roots]
        report[part] = (len(cs), floating_check(cs))
    infs = [cc["inflate"] for b in geo["bones"] for cc in b.get("cubes", [])]
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    gpx = sum(1 for p in e.get_flattened_data() if p[3] > 0)
    gc = {p[:3] for p in e.get_flattened_data() if p[3] > 0}
    print(f"{NAME}: cubes={len(cubes)} tex={TS} overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%}")
    print(f"  inflate {min(infs):.4f}..{max(infs):.4f} (ТЗ 0.28–0.38), уникальных {len(set(infs))}/{len(infs)}")
    print(f"  glow {gpx} px, цвета {gc}")
    for p, (n, fl) in report.items(): print(f"  {p}: {n} кубов, floating={fl}")
    # проверка имён костей анимаций
    bn = {b["name"] for b in geo["bones"]}
    for k, v in anims()["animations"].items():
        unk = [b for b in v["bones"] if b not in bn]
        print(f"  анимация {k}: неизвестных костей {unk}")


if __name__ == "__main__":
    main()
