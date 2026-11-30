#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Валидатор пакета «Био-архитектура Улья, часть 1» (Java-модели блоков).

Гейты:
  G1 структура модели: parent block/block, render_type, elements, textures.
  G2 UV всех граней в [0,16]  (дефект прошлой сдачи: tendon_spikes uv=64).
  G3 размеры элементов > 0; координаты в [-16,32] (лимит Minecraft).
  G4 текстуры 64x64, альфа строго {0,255}.
  G5 glowmask/_e: только циан (0,255,255) или прозрачно; Р-3 запрещён.
  G6 диффуз: без чистого циана и без Р-3 (255,92,57).
  G7 ссылки blockstates/item резолвятся в файлы моделей.
  G8 топ-цвет диффуза <= 35% (PALETTE.md §4).

Собственный тул Artist (accept-скрипты репо не правятся). Exit 0 = всё чисто.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
BM = ART / "blockmodels"
BS = ART / "blockstates"
TB = ART / "textures" / "block"

MODELS = ["spore_tendrils_body", "spore_tendrils_tip", "pylon_base", "pylon_lower",
          "pylon_upper", "pylon_crown", "crucible_rim", "crucible_rim_corner",
          "crucible_floor", "rib_barricade_post", "rib_barricade_side"]
ITEMS = ["spore_tendrils_item", "synaptic_pylon_item", "incubation_crucible_item",
         "rib_barricade_item"]
BLOCKSTATES = ["spore_tendrils", "synaptic_pylon", "incubation_crucible", "rib_barricade"]
CYAN = (0, 255, 255)
R3 = (255, 92, 57)
FACES = ("up", "down", "north", "south", "east", "west")

fails = []
warns = []


def fail(g, msg):
    fails.append(f"[{g}] {msg}")


def near(c, target, tol=30):
    return sum((a - b) ** 2 for a, b in zip(c[:3], target)) ** 0.5 <= tol


def check_model(name):
    p = BM / f"{name}.json"
    if not p.exists():
        fail("G1", f"{name}: файл отсутствует"); return
    d = json.loads(p.read_text())
    if d.get("parent") != "minecraft:block/block":
        fail("G1", f"{name}: parent != block/block")
    if "render_type" not in d:
        fail("G1", f"{name}: нет render_type")
    if "elements" not in d or not d["elements"]:
        fail("G1", f"{name}: нет elements"); return
    if "particle" not in d.get("textures", {}):
        fail("G1", f"{name}: нет particle-текстуры")
    for i, e in enumerate(d["elements"]):
        f, t = e["from"], e["to"]
        for k in range(3):
            if t[k] - f[k] <= 0:
                fail("G3", f"{name} el{i}: размер <= 0 по оси {k}")
            if f[k] < -16 or t[k] > 32:
                fail("G3", f"{name} el{i}: координата вне [-16,32]: {f[k]}..{t[k]}")
        for face, fd in e["faces"].items():
            uv = fd["uv"]
            if any(v < -0.001 or v > 16.001 for v in uv):
                fail("G2", f"{name} el{i} {face}: UV вне [0,16]: {uv}")


def check_textures(name):
    for suffix, kind in (("", "diffuse"), ("_glowmask", "glow"), ("_e", "glow")):
        p = TB / f"{name}{suffix}.png"
        if not p.exists():
            fail("G4", f"{name}{suffix}: отсутствует"); continue
        im = Image.open(p).convert("RGBA")
        if im.size != (64, 64):
            fail("G4", f"{name}{suffix}: размер {im.size} != 64x64")
        px = list(im.get_flattened_data())
        alphas = {q[3] for q in px}
        if not alphas <= {0, 255}:
            fail("G4", f"{name}{suffix}: альфа не {{0,255}}: {sorted(alphas)[:5]}")
        opaque = [q[:3] for q in px if q[3] > 0]
        if kind == "glow":
            bad = [c for c in opaque if c != CYAN]
            if bad:
                fail("G5", f"{name}{suffix}: не-циан в glow: {Counter(bad).most_common(3)}")
            if any(near(c, R3) for c in opaque):
                fail("G5", f"{name}{suffix}: Р-3 в glow")
        else:
            if any(c == CYAN for c in opaque):
                fail("G6", f"{name}: чистый циан в диффузе")
            if any(near(c, R3) for c in opaque):
                fail("G6", f"{name}: Р-3 в диффузе")
            cnt = Counter(opaque)
            tot = sum(cnt.values()) or 1
            top = cnt.most_common(1)[0][1] / tot
            if top > 0.35:
                fail("G8", f"{name}: топ-цвет {top:.1%} > 35%")


def check_refs():
    refs = set()
    for nm in BLOCKSTATES:
        d = json.loads((BS / f"{nm}.json").read_text())
        for v in d.get("variants", {}).values():
            for a in (v if isinstance(v, list) else [v]):
                refs.add(a["model"])
        for part in d.get("multipart", []):
            ap = part["apply"]
            for a in (ap if isinstance(ap, list) else [ap]):
                refs.add(a["model"])
    for r in sorted(refs):
        if not (BM / (r.split("/")[-1] + ".json")).exists():
            fail("G7", f"blockstate ссылка не резолвится: {r}")
    for nm in ITEMS:
        d = json.loads((BM / f"{nm}.json").read_text())
        par = d["parent"].split("/")[-1]
        if not (BM / f"{par}.json").exists():
            fail("G7", f"{nm}: parent не резолвится: {par}")


def main():
    for nm in MODELS:
        check_model(nm)
        check_textures(nm)
    check_refs()
    print(f"моделей: {len(MODELS)}  item: {len(ITEMS)}  blockstates: {len(BLOCKSTATES)}")
    print(f"текстур проверено: {len(MODELS) * 3} (diffuse + glowmask + _e)")
    if warns:
        print("WARN:")
        for w in warns:
            print("  " + w)
    if fails:
        print(f"\nFAIL: {len(fails)} нарушений")
        for f in fails[:40]:
            print("  " + f)
        sys.exit(2)
    print("\nOK: все гейты G1–G8 пройдены (UV<=16, циан-only glow, без Р-3, альфа 0/255, топ<=35%)")
    sys.exit(0)


if __name__ == "__main__":
    main()
