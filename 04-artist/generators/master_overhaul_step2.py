#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 2 — био-турели/стражи: all_seeing_eye, watch_needle, barbed_whip,
hive_sentinel. Палитры — из release-jar carnis-3.18.0 (Директор: «по тому же пути найди все
нужные палитры для блоков со своей палитрой»). Эталон: 04-artist/reference/integrator_3_18_0/.
Эмиссив ЦИАН #00FFFF (cyan_all). Канон 1.12.0 per-face UV, inflate уникальный, без парящих,
органичный джиттер (не lego). Переиспользует assemble/allocate_uv/emissive/floating_check из rev2.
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
    return im.load(), im.size


# mat -> (pixels, size)
SRC = {
    "eye_body": src("textures_block_all_seeing_eye.png"),
    "iris": src("textures_block_all_seeing_eye_iris.png"),
    "bone": src("textures_block_biomass_remains_bone.png"),
    "flesh": src("textures_block_living_flesh_0.png"),
    "needle": src("textures_block_sinew_spikes.png"),
    "whip": src("textures_block_thorn_whip.png"),
    "hook": src("textures_block_thorn_whip_tip.png"),
    "sentinel": src("textures_entity_hive_sentinel.png"),
    "chitin": src("textures_block_ossified_flesh_0.png"),
    "membrane": src("textures_block_hive_membrane.png"),
}


def paint_ref(lookup, cubes, W, H):
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tp = tex.load()
    matby = {c["bone"]: c["mat"] for c in cubes}
    for (bn, f), (u, v, w, h) in lookup.items():
        px, (sw, sh) = SRC[matby.get(bn, "flesh")]
        for j in range(h):
            for i in range(w):
                r, g, b, a = px[(u + i) % sw, (v + j) % sh]
                tp[u + i, v + j] = (r, g, b, 255)
    return tex


def C(cubes, bone, o, s, mat, parent, pivot=None, rot=None):
    cubes.append(dict(bone=bone, parent=parent, pivot=pivot or [o[0] + s[0] / 2, o[1], o[2] + s[2] / 2],
                      origin=[round(x, 3) for x in o], size=[round(x, 3) for x in s], mat=mat, rot=rot))


# ============ ALL_SEEING_EYE — ПРОДВИНУТАЯ эволюция Ока Разума (НЕ копия hive_eye) ============
# Око Разума (hive_eye) — ранний простой орган. Всевидящее Око — будущая эволюция: тяжёлый
# бронированный постамент, мощный ствол с костяным позвонком, 4 костяных руки-клетки над большим
# яблоком, корона шипов, 3 века, боковые сенсоры. Самостоятельный силуэт, круче раннего ока.
def build_all_seeing_eye():
    rng = random.Random(2001); cubes = []; groups = [("eye_root", None, [0, 0, 0])]; R = "eye_root"
    C(cubes, "pedestal_base", [-8, 0, -8], [16, 3, 16], "eye_body", R)
    for i in range(4):
        a = math.radians(i * 90 + 45); gx, gz = math.cos(a), math.sin(a)
        C(cubes, f"root_tendril_{i}", [gx * 6 - 1.2, 0.5, gz * 6 - 1.2], [2.4, 2.5, 2.4], "eye_body", R)
    C(cubes, "stalk_base", [-3 + jit(rng, .2), 3, -3 + jit(rng, .2)], [6, 5, 6], "eye_body", R)
    C(cubes, "stalk_ring", [-3.5, 7, -3.5], [7, 2, 7], "bone", R)
    C(cubes, "stalk_mid", [-2.5 + jit(rng, .2), 8.5, -2.5 + jit(rng, .2)], [5, 6, 5], "eye_body", R)
    # 4 костяных руки-клетки, изгибаются над яблоком (орбита-эволюция)
    for i in range(4):
        a = math.radians(i * 90 + 45); gx, gz = math.cos(a), math.sin(a)
        G = f"orbit_arm_{i}"; groups.append((G, R, [gx * 3, 12, gz * 3])); pv = [gx * 3, 12, gz * 3]
        C(cubes, f"orbit_arm_{i}_base", [gx * 3 - 1.5, 11, gz * 3 - 1.5], [3, 5, 3], "bone", G, pivot=pv)
        C(cubes, f"orbit_arm_{i}_mid", [gx * 5.5 - 1.5, 14, gz * 5.5 - 1.5], [3, 5, 3], "bone", G, pivot=pv)
        C(cubes, f"orbit_arm_{i}_tip", [gx * 3.5 - 1, 18, gz * 3.5 - 1], [2, 5, 2], "bone", G, pivot=pv)
    # большое яблоко + радужка + зрачок
    C(cubes, "eyeball", [-4.5, 13, -4.5], [9, 9, 9], "iris", R, pivot=[0, 17, 0])
    C(cubes, "iris_plate", [-3, 15, -5.2], [6, 6, 1.2], "iris", R, pivot=[0, 17, 0])
    C(cubes, "iris_rim", [-3.5, 14.5, -5.0], [7, 7, 0.8], "bone", R, pivot=[0, 17, 0])
    C(cubes, "pupil_fissure", [-0.8, 15.5, -5.6], [1.6, 5, 0.8], "eye_body", R, pivot=[0, 17, 0])
    # 3 века
    C(cubes, "eyelid_upper", [-4.5, 20, -5.6], [9, 3, 1.5], "eye_body", R, pivot=[0, 21, -4])
    C(cubes, "eyelid_lower", [-4.5, 12, -5.6], [9, 3, 1.5], "eye_body", R, pivot=[0, 13, -4])
    C(cubes, "eyelid_side", [-5.2, 14, -4.5], [1.5, 7, 1.5], "eye_body", R, pivot=[-4.5, 17, -4])
    # корона шипов (эволюция) + тыльный шип + боковые сенсоры
    for i in range(4):
        a = math.radians(i * 90 + 20); gx, gz = math.cos(a), math.sin(a)
        C(cubes, f"crown_spike_{i}", [gx * 2 - 0.7, 21, gz * 2 - 0.7], [1.4, 4, 1.4], "bone", R)
    C(cubes, "back_spike", [-0.7, 18, 4], [1.4, 4, 1.4], "bone", R)
    C(cubes, "sensor_l", [-5.4, 16, -2], [1.4, 1.4, 1.4], "eye_body", R)
    C(cubes, "sensor_r", [4.0, 16, -2], [1.4, 1.4, 1.4], "eye_body", R)
    return cubes, groups, 128


def eye_ops():
    return [("rect", "pupil_fissure", "north", 0.1, 0.05, 0.8, 0.9),
            ("rect", "iris_plate", "north", 0.35, 0.35, 0.3, 0.3),
            ("rect", "sensor_l", "west", 0.1, 0.1, 0.8, 0.8),
            ("rect", "sensor_r", "east", 0.1, 0.1, 0.8, 0.8)]


def eye_anims():
    sac = kf([(0, [0, 0, 0]), (0.7, [0, 0, 0]), (0.8, [0, 22, 0]), (1.6, [0, 22, 0]),
              (1.7, [0, -18, 0]), (2.6, [0, -18, 0]), (2.7, [0, 6, 0]), (4.0, [0, 6, 0])])
    blink = kf([(0, [0, 0, 0]), (0.12, [38, 0, 0]), (0.24, [0, 0, 0]), (0.5, [0, 0, 0])])
    blink_lo = kf([(0, [0, 0, 0]), (0.12, [-38, 0, 0]), (0.24, [0, 0, 0]), (0.5, [0, 0, 0])])
    return {"animation.all_seeing_eye.idle": {"animation_length": 4.0, "loop": True, "bones": {"eyeball": {"rotation": sac}}},
            "animation.all_seeing_eye.blink": {"animation_length": 0.5, "loop": True, "bones": {
                "eyelid_upper": {"rotation": blink}, "eyelid_lower": {"rotation": blink_lo}, "eyelid_side": {"rotation": blink}}}}


# ===================== WATCH_NEEDLE (хитин-конус + 4-сегм игла + 3 антенны) =====================
def build_watch_needle():
    rng = random.Random(2002); cubes = []; groups = [("needle_root", None, [0, 0, 0])]; R = "needle_root"
    C(cubes, "root_base", [-6, 0, -6], [12, 3, 12], "flesh", R)
    for i in range(4):
        a = math.radians(i * 90 + 20); gx, gz = math.cos(a), math.sin(a)
        C(cubes, f"root_lobe_{i}", [gx * 5 - 1.5, 0.5, gz * 5 - 1.5], [3, 2.5, 3], "flesh", R)
    C(cubes, "cone_1", [-5 + jit(rng, .3), 3, -5 + jit(rng, .3)], [10, 4, 10], "bone", R)
    C(cubes, "cone_2", [-4 + jit(rng, .3), 7, -4 + jit(rng, .3)], [8, 4, 8], "bone", R)
    # 4 сегмента иглы (сужение) + остриё
    seg = [("seg_0", 6, 11), ("seg_1", 5, 18), ("seg_2", 4, 25), ("seg_3", 3, 32)]
    for nm, w, y in seg:
        C(cubes, nm, [-w / 2 + jit(rng, .4), y, -w / 2 + jit(rng, .4)], [w, 8, w], "needle", R)
        C(cubes, nm + "_ridge", [w / 2 - 0.6 + jit(rng, .2), y + 2, -0.6], [1.4, 4, 1.4], "bone", R)
    C(cubes, "tip", [-1 + jit(rng, .2), 39, -1 + jit(rng, .2)], [2, 4, 2], "needle", R)
    # 3 антенны (base+mid+tip) + 3 сухожилия
    for i in range(3):
        a = math.radians(i * 120 + 40); gx, gz = math.cos(a), math.sin(a)
        G = f"antenna_{i}"; groups.append((G, R, [gx * 4, 9, gz * 4]))
        C(cubes, f"antenna_{i}_base", [gx * 4 - 1, 9, gz * 4 - 1], [2, 5, 2], "bone", G, pivot=[gx * 4, 9, gz * 4])
        C(cubes, f"antenna_{i}_mid", [gx * 5 - 0.8, 13, gz * 5 - 0.8], [1.6, 5, 1.6], "bone", G, pivot=[gx * 4, 9, gz * 4])
        C(cubes, f"antenna_{i}_tip", [gx * 6.2 - 0.6, 17, gz * 6.2 - 0.6], [1.2, 4, 1.2], "needle", G, pivot=[gx * 4, 9, gz * 4])
        C(cubes, f"tendon_{i}", [gx * 2 - 0.7, 4, gz * 2 - 0.7], [1.4, 8, 1.4], "flesh", R)
    return cubes, groups, 128


def needle_ops():
    ops = [("rect", "tip", f, 0.2, 0.2, 0.6, 0.6) for f in ("north", "south", "east", "west")]
    ops += [("line", f"seg_{i}", "north", 0.5, 0.1, 0.9) for i in range(4)]
    return ops


def needle_anims():
    vib = {f"seg_{i}": {"rotation": kf([(k * 0.1, [round(1.6 * math.sin(2 * math.pi * (k * 0.1 / 0.6) + i), 2), 0,
                                                   round(1.6 * math.cos(2 * math.pi * (k * 0.1 / 0.6) + i), 2)]) for k in range(21)])} for i in range(4)}
    vib["tip"] = {"rotation": kf([(k * 0.1, [round(4 * math.sin(2 * math.pi * k * 0.1 / 2), 2), 0, 0]) for k in range(21)])}
    return {"animation.watch_needle.idle": {"animation_length": 2.0, "loop": True, "bones": vib}}


# ===================== BARBED_WHIP (кратер-сфинктер + 5 плетей с крючьями) =====================
def build_barbed_whip():
    rng = random.Random(2003); cubes = []; groups = [("whip_root", None, [0, 0, 0])]; R = "whip_root"
    C(cubes, "base_ring", [-7, 0, -7], [14, 3, 14], "whip", R)
    C(cubes, "crater_rim", [-5 + jit(rng, .3), 2.5, -5 + jit(rng, .3)], [10, 3, 10], "whip", R)
    C(cubes, "crater_hole", [-3, 4, -3], [6, 2, 6], "whip", R)
    for i in range(4):
        a = math.radians(i * 90 + 45); gx, gz = math.cos(a), math.sin(a)
        C(cubes, "crater_tooth_%d" % i, [gx * 5.5 - 0.8, 5, gz * 5.5 - 0.8], [1.6, 2.5, 1.6], "hook", R)
    for i in range(5):
        a = math.radians(i * 72 + jit(rng, 8)); gx, gz = math.cos(a), math.sin(a)
        G = f"tendril_{i+1}"; groups.append((G, R, [gx * 4, 5, gz * 4]))
        pv = [gx * 4, 5, gz * 4]
        C(cubes, f"tendril_{i+1}_base", [gx * 4 - 1.4, 4, gz * 4 - 1.4], [2.8, 6, 2.8], "whip", G, pivot=pv)
        C(cubes, f"tendril_{i+1}_mid", [gx * 6 - 1.1, 8 + jit(rng, .4), gz * 6 - 1.1], [2.2, 6, 2.2], "whip", G, pivot=pv)
        C(cubes, f"tendril_{i+1}_tip", [gx * 8 - 0.9, 12 + jit(rng, .4), gz * 8 - 0.9], [1.8, 6, 1.8], "whip", G, pivot=pv)
        C(cubes, f"tendril_{i+1}_hook", [gx * 9.5 - 0.7, 16 + jit(rng, .4), gz * 9.5 - 0.7], [1.4, 4, 1.4], "hook", G, pivot=pv)
    return cubes, groups, 128


def whip_ops():
    ops = [("rect", "crater_hole", "up", 0.15, 0.15, 0.7, 0.7)]
    ops += [("rect", f"tendril_{i}_hook", f, 0.2, 0.2, 0.6, 0.6) for i in range(1, 6) for f in ("north", "up")]
    return ops


def whip_anims():
    idle = {"animation_length": 3.0, "loop": True, "bones": {}}
    for i in range(1, 6):
        idle["bones"][f"tendril_{i}"] = {"rotation": kf([(k * 0.15, [round(6 * math.sin(2 * math.pi * (k * 0.15 / 3) + i), 2), 0,
                                                       round(6 * math.cos(2 * math.pi * (k * 0.15 / 3) + i), 2)]) for k in range(21)])}
    lash = {"animation_length": 0.8, "loop": False, "bones": {}}
    for i in range(1, 6):
        lash["bones"][f"tendril_{i}"] = {"rotation": kf([(0, [0, 0, 0]), (0.25, [-70, 0, 0]), (0.5, [20, 0, 0]), (0.8, [0, 0, 0])])}
    return {"animation.barbed_whip.idle": idle, "animation.barbed_whip.lash_attack": lash}


# ===================== HIVE_SENTINEL (сопло + 4 трёхсегм хитин-створки) =====================
def build_hive_sentinel():
    rng = random.Random(2004); cubes = []; groups = [("sentinel_root", None, [0, 0, 0])]; R = "sentinel_root"
    C(cubes, "base", [-7, 0, -7], [14, 3, 14], "sentinel", R)
    for i in range(4):
        a = math.radians(i * 90 + 45); gx, gz = math.cos(a), math.sin(a)
        C(cubes, f"root_tendril_{i}", [gx * 6 - 1.2, 0.5, gz * 6 - 1.2], [2.4, 2.5, 2.4], "sentinel", R)
    C(cubes, "body_core", [-5 + jit(rng, .3), 3, -5 + jit(rng, .3)], [10, 10, 10], "sentinel", R)
    C(cubes, "core_bulge_a", [-6 + jit(rng, .4), 5, -2], [3, 6, 4], "sentinel", R)
    C(cubes, "core_bulge_b", [3 + jit(rng, .4), 6, -2], [3, 5, 4], "sentinel", R)
    for i in range(4):
        a = math.radians(i * 90); gx, gz = math.cos(a), math.sin(a)
        C(cubes, f"armor_plate_{i}", [gx * 5 - 1.5, 5, gz * 5 - 1.5], [3, 7, 3], "chitin", R)
    for i in range(3):
        C(cubes, f"back_spine_{i}", [-3 + i * 3 + jit(rng, .3), 12, 4], [1.6, 4, 1.6], "chitin", R)
    C(cubes, "nozzle_base", [-2, 12, -2], [4, 4, 4], "chitin", R)
    C(cubes, "nozzle_ring", [-2.5, 15, -2.5], [5, 1.6, 5], "chitin", R)
    C(cubes, "nozzle_tip", [-1.5, 16, -1.5], [3, 3, 3], "chitin", R)
    C(cubes, "sensor_eye_l", [-3.4, 9, -5.4], [1.6, 1.6, 1.2], "membrane", R)
    C(cubes, "sensor_eye_r", [1.8, 9, -5.4], [1.6, 1.6, 1.2], "membrane", R)
    for i in range(4):
        a = math.radians(i * 90 + 45); gx, gz = math.cos(a), math.sin(a)
        G = f"flap_{i}"; groups.append((G, R, [gx * 5, 8, gz * 5])); pv = [gx * 5, 8, gz * 5]
        C(cubes, f"flap_{i}_seg0", [gx * 5 - 1.5, 7, gz * 5 - 1.5], [3, 5, 3], "chitin", G, pivot=pv)
        C(cubes, f"flap_{i}_seg1", [gx * 8 - 1.2, 9, gz * 8 - 1.2], [2.4, 5, 2.4], "chitin", G, pivot=pv)
        C(cubes, f"flap_{i}_seg2", [gx * 10.5 - 1, 11, gz * 10.5 - 1], [2, 4, 2], "chitin", G, pivot=pv)
        C(cubes, f"flap_{i}_hook", [gx * 12 - 0.7, 13, gz * 12 - 0.7], [1.4, 3, 1.4], "chitin", G, pivot=pv)
    return cubes, groups, 128


def sentinel_ops():
    ops = [("rect", "nozzle_tip", f, 0.2, 0.2, 0.6, 0.6) for f in ("north", "south", "east", "west", "up")]
    ops += [("rect", "sensor_eye_l", "north", 0.1, 0.1, 0.8, 0.8), ("rect", "sensor_eye_r", "north", 0.1, 0.1, 0.8, 0.8)]
    return ops


def sentinel_anims():
    closed = {"animation_length": 3.0, "loop": True, "bones": {"body_core": {"scale": kf([(0, [1, 1, 1]), (1.5, [1.03, 1.03, 1.03]), (3, [1, 1, 1])])}}}
    deploy = {"animation_length": 1.0, "loop": False, "bones": {}}
    shoot = {"animation_length": 0.6, "loop": True, "bones": {"nozzle_tip": {"scale": kf([(0, [1, 1, 1]), (0.2, [1.2, 1.2, 1.2]), (0.6, [1, 1, 1])])}}}
    for i in range(4):
        deploy["bones"][f"flap_{i}"] = {"rotation": kf([(0, [0, 0, 0]), (0.6, [-40, 0, 0]), (1.0, [-30, 0, 0])])}
        shoot["bones"][f"flap_{i}"] = {"rotation": kf([(0, [-30, 0, 0]), (0.3, [-34, 0, 0]), (0.6, [-30, 0, 0])])}
    return {"animation.hive_sentinel.idle_closed": closed, "animation.hive_sentinel.deploy": deploy,
            "animation.hive_sentinel.shoot": shoot}


MODELS = {"all_seeing_eye": (build_all_seeing_eye, "geometry.carnis.all_seeing_eye", eye_anims, eye_ops),
          "watch_needle": (build_watch_needle, "geometry.carnis.watch_needle", needle_anims, needle_ops),
          "barbed_whip": (build_barbed_whip, "geometry.carnis.barbed_whip", whip_anims, whip_ops),
          "hive_sentinel": (build_hive_sentinel, "geometry.carnis.hive_sentinel", sentinel_anims, sentinel_ops)}


def build_one(name):
    builder, ident, af, of = MODELS[name]; cubes, groups, ts = builder()
    doc = assemble(cubes, groups, ts, ident); lookup, overflow = allocate_uv(doc)
    tex = paint_ref(lookup, cubes, ts, ts); e = emissive(lookup, of(), ts, ts); fl = floating_check(cubes)
    (ART / f"models/{name}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{name}.png"); e.save(ART / f"textures/{name}_e.png"); e.save(ART / f"textures/{name}_glowmask.png")
    (ART / f"animations/{name}.animation.json").write_text(json.dumps({"format_version": "1.8.0", "animations": af()}, ensure_ascii=False, indent=2))
    from collections import Counter
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    gpx = sum(1 for p in e.get_flattened_data() if p[3] > 0); gc = {p[:3] for p in e.get_flattened_data() if p[3] > 0}
    print(f"{name}: cubes={len(cubes)} tex={ts} overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%} glow_px={gpx} glow={gc} floating={fl}")
    return dict(cubes=len(cubes), overflow=overflow, colors=len(cnt), floating=fl)


if __name__ == "__main__":
    for n in MODELS:
        build_one(n)
