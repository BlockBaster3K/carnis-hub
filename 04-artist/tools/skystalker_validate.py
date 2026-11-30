#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skystalker_validate.py — приёмка carnis_skystalker по ТЗ 2026-11-30.

ЗАЧЕМ СВОЙ ВАЛИДАТОР. ТЗ требует check_entities_tz3_rev31.py, но тот скрипт
жёстко зашит на b017/b018/b019 из deliverables/tz3_phase_3_1_rev31 и Небокрыла
не читает вовсе — его Exit 0 к этой сдаче НЕ относится. Здесь воспроизведены
его проверки (сетка 20 fps, замыкание loop, per-face UV без перекрытий,
бюджет граней, монокромная маска) применительно к carnis_skystalker.

Accept-скрипты Ревизора не редактируются (постоянное указание Директора).

Код возврата: 0 — всё сходится, 2 — есть замечания.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ART = Path(__file__).resolve().parents[1]
NAME = "carnis_skystalker"
CYAN = (0, 255, 255)
TS = 128
CUBE_BUDGET = (48, 58)
SPAN_BL = (2.8, 3.2)
LEN_BL = (2.0, 2.4)          # ТЗ «~2.2»
CONTRACT = {                   # имя -> (длительность, loop)
    "fly_glide": (2.0, True),
    "fly_dive": (0.8, True),
    "tail_harpoon_strike": (1.0, False),
    "death": (1.5, False),
}
SKELETON = [
    "root", "torso_main", "neck", "head_stalker", "crest_dorsal", "jaw_lower",
    "wing_left_base", "wing_left_mid", "wing_left_tip", "membrane_left",
    "wing_right_base", "wing_right_mid", "wing_right_tip", "membrane_right",
    "talon_leg_l", "talon_leg_r",
    "tail_chain_1", "tail_chain_2", "tail_chain_3", "tail_harpoon",
]

fails: list[str] = []
notes: list[str] = []


def ck(cond, msg):
    if cond:
        print(f"  OK   {msg}")
    else:
        print(f"  ПРОВАЛ {msg}")
        fails.append(msg)


def main():
    geo = json.loads((ART / f"models/{NAME}.geo.json").read_text(encoding="utf-8"))
    g = geo["minecraft:geometry"][0]
    desc = g["description"]
    bones = g["bones"]
    names = {b["name"] for b in bones}
    cubes = [(b["name"], c) for b in bones for c in b.get("cubes", [])]

    print("1) Геометрия и бюджет")
    ck(geo["format_version"] == "1.12.0", f"format_version {geo['format_version']} == 1.12.0")
    lo, hi = CUBE_BUDGET
    ck(lo <= len(cubes) <= hi, f"кубов {len(cubes)} в бюджете {lo}-{hi}")
    ck(all(s in names for s in SKELETON), "все 20 шарниров иерархии ТЗ на месте")
    ck(desc["texture_width"] == desc["texture_height"] == TS, f"текстура {TS}x{TS}")
    root = next(b for b in bones if b["name"] == "root")
    ck(root["pivot"] == [0, 16, 0], f"root pivot {root['pivot']} == [0, 16, 0]")
    # иерархия: каждый куб-лист висит на шарнире, а не в воздухе
    ck(all(b.get("parent") in names for b in bones if b.get("parent")), "все parent разрешимы")

    xs = [c["origin"][0] for _, c in cubes] + [c["origin"][0] + c["size"][0] for _, c in cubes]
    zs = [c["origin"][2] for _, c in cubes] + [c["origin"][2] + c["size"][2] for _, c in cubes]
    span = (max(xs) - min(xs)) / 16.0
    length = (max(zs) - min(zs)) / 16.0
    ck(SPAN_BL[0] <= span <= SPAN_BL[1], f"размах {span:.2f} бл в {SPAN_BL}")
    ck(LEN_BL[0] <= length <= LEN_BL[1], f"длина {length:.2f} бл ~2.2")

    # связность: каждый куб обязан перекрываться хотя бы с одним другим
    # БЕЗ inflate — как floating_check в master_overhaul_step1_rev2.
    # Связь, держащаяся только на раздутии, хрупкая: её надо считать парящей.
    boxes = []
    for bn, c in cubes:
        o, sz = c["origin"], c["size"]
        boxes.append((bn, list(o), [o[k] + sz[k] for k in range(3)]))
    floating = [bn for bn, l0, h0 in boxes
                if not any(all(min(h0[k], h1[k]) > max(l0[k], l1[k]) + 1e-6
                               for k in range(3))
                           for ob, l1, h1 in boxes if ob != bn)]
    ck(not floating, f"парящих кубов: {len(floating)} {floating if floating else ''}")

    print("2) Per-face UV: полнота, границы, перекрытия")
    faces = ("up", "down", "east", "west", "north", "south")
    rects = []
    complete = True
    for bn, c in cubes:
        if set(c["uv"]) != set(faces):
            complete = False
        for f in faces:
            u, v = c["uv"][f]["uv"]
            w, h = c["uv"][f]["uv_size"]
            if w <= 0 or h <= 0:
                continue
            if not (0 <= u and 0 <= v and u + w <= TS and v + h <= TS):
                fails.append(f"UV вне текстуры: {bn}/{f}")
            rects.append((bn, f, u, v, w, h))
    ck(complete, "у каждого куба ровно 6 per-face UV")
    ck(not [x for x in fails if "UV вне текстуры" in x], "все UV внутри 128x128")
    grid = bytearray(TS * TS)
    over = 0
    for _, _, u, v, w, h in rects:
        for y in range(v, v + h):
            for x in range(u, u + w):
                p = y * TS + x
                over += grid[p]
                grid[p] = 1
    ck(over == 0, f"перекрытий UV: {over}")
    used = sum(grid)
    print(f"       занято {used}/{TS*TS} px² ({used/(TS*TS):.1%}), граней {len(rects)}")

    print("3) Текстуры")
    tex = Image.open(ART / f"textures/{NAME}.png").convert("RGBA")
    e = Image.open(ART / f"textures/{NAME}_e.png").convert("RGBA")
    gm = Image.open(ART / f"textures/{NAME}_glowmask.png").convert("RGBA")
    ck(tex.size == (TS, TS) and tex.mode == "RGBA", "диффуз 128x128 RGBA")
    ck(e.size == gm.size == (TS, TS), "_e и _glowmask того же размера")
    ck(e.tobytes() == gm.tobytes(), "_e и _glowmask идентичны")
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0)
    tot = sum(cnt.values())
    top = cnt.most_common(1)[0][1] / tot
    ck(len(cnt) >= 7, f"цветов диффуза {len(cnt)} >= 7")
    ck(top <= 0.35, f"топ-краска {top:.1%} <= 35%")
    gcols = {p[:3] for p in gm.get_flattened_data() if p[3] > 0}
    gpx = sum(1 for p in gm.get_flattened_data() if p[3] > 0)
    ck(gcols == {CYAN}, f"эмиссив строго циан {gcols} (решение Директора)")
    ck(gpx >= 80, f"эмиссив читаем: {gpx} px")
    ck(all(p[3] in (0, 255) for p in tex.get_flattened_data()), "альфа диффуза строго 0/255")

    print("4) Анимации: контракт ТЗ, сетка 20 fps, замыкание loop")
    doc = json.loads((ART / f"animations/{NAME}.animation.json").read_text(encoding="utf-8"))
    ck(doc["format_version"] == "1.8.0", "animation format_version 1.8.0")
    anims = doc["animations"]
    got = {k.split(".")[-1] for k in anims}
    ck(got == set(CONTRACT), f"набор анимаций {sorted(got)}")
    for short, (dur, loop) in CONTRACT.items():
        key = f"animation.{NAME}.{short}"
        a = anims[key]
        ck(abs(a["animation_length"] - dur) < 1e-9, f"{short}: длина {a['animation_length']}s == {dur}s")
        ck(bool(a["loop"]) is loop, f"{short}: loop={a['loop']}")
        bad_grid = bad_close = unknown = 0
        for bn, chans in a["bones"].items():
            if bn not in names:
                unknown += 1
            for ch, keys in chans.items():
                ts = sorted(float(k) for k in keys)
                for t in ts:
                    if abs(t * 20 - round(t * 20)) > 1e-6:
                        bad_grid += 1
                if loop:
                    first = keys[f"{ts[0]:.2f}"]
                    last = keys[f"{ts[-1]:.2f}"]
                    if any(abs(x - y) > 1e-6 for x, y in zip(first, last)):
                        bad_close += 1
                if abs(ts[-1] - dur) > 1e-6:
                    bad_grid += 1
        ck(unknown == 0, f"{short}: все кости существуют")
        ck(bad_grid == 0, f"{short}: ключи на сетке 20 fps и доходят до {dur}s")
        ck(bad_close == 0, f"{short}: {'loop замкнут (первый == последний)' if loop else 'one-shot, замыкание не требуется'}")

    print("5) Запаздывание wing_tip 0.2 с (ТЗ fly_glide)")
    gl = anims[f"animation.{NAME}.fly_glide"]["bones"]
    lag_ok = True
    for side in ("left", "right"):
        base = gl[f"wing_{side}_base"]["rotation"]
        tip = gl[f"wing_{side}_tip"]["rotation"]
        # инерционный прогиб: экстремум tip должен быть позже экстремума base
        def argmin(keys):
            return min(keys, key=lambda k: keys[k][2])
        tb, tt = float(argmin(base)), float(argmin(tip))
        shift = (tt - tb) % 2.0
        if abs(shift - 0.2) > 0.101:
            lag_ok = False
        print(f"       {side}: минимум base t={tb:.2f}, tip t={tt:.2f}, сдвиг {shift:.2f}s")
    ck(lag_ok, "запаздывание терминальной фаланги ~0.2 с")

    print()
    if fails:
        print(f"ИТОГ: ЕСТЬ ЗАМЕЧАНИЯ — {len(fails)}")
        for f in fails:
            print("  · " + f)
        return 2
    print("ИТОГ: СХОДИТСЯ (геометрия, UV, текстуры, анимации, лаг фаланги)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
