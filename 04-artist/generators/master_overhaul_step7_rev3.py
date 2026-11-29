#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 7 rev3 — правка Директора: броня должна закрывать и руки ПОЛНОСТЬЮ
(«стерильность»: сет целиком изолирует игрока от заражения).
Добавлены нижняя муфта предплечья и герметичный ободок запястья на каждую руку -> 88 кубов (потолок бюджета ×2).
Добавлен численный гейт покрытия: сетка точек по всем 6 граням каждой части тела игрока,
точка считается закрытой, если попадает внутрь раздутого куба брони.
Наследует покраску/разведение плоскостей/анимации из rev2.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools")); sys.path.insert(0, str(ART / "generators"))
import master_overhaul_step7_rev2 as R
from master_overhaul_step1_rev2 import assemble, allocate_uv, emissive, floating_check

NAME = R.NAME; IDENT = R.IDENT; TS = R.TS

# ванильные части тела игрока (geo-единицы): (имя, lo, hi)
BODY = [("head", [-4, 24, -4], [4, 32, 4]),
        ("body", [-4, 12, -2], [4, 24, 2]),
        ("right_arm", [-8, 12, -2], [-4, 24, 2]),
        ("left_arm", [4, 12, -2], [8, 24, 2]),
        ("right_leg", [-4, 0, -2], [0, 12, 2]),
        ("left_leg", [0, 0, -2], [4, 12, 2])]


def build():
    cubes, groups = R.build()
    # --- ПОЛНОЕ ПОКРЫТИЕ РУК: нижняя муфта + герметичный ободок запястья ---
    for side, sx in (("r", -8.05), ("l", 3.95)):
        bone = "right_arm" if side == "r" else "left_arm"
        pv = [-5, 22, 0] if side == "r" else [5, 22, 0]
        o = 0.0 if side == "r" else 0.002
        R.C(cubes, f"sleeve_lower_{side}", bone, [sx, 11.9, -2.05], [4.1, 4.2, 4.1], "steel", 0.286 + o, pivot=pv)
        R.C(cubes, f"wrist_cuff_{side}", bone, [sx - 0.15, 11.8, -2.2], [4.4, 1.3, 4.4], "dark", 0.292 + o, pivot=pv)
    return cubes, groups


def coverage(doc):
    """Доля закрытых точек поверхности тела (сетка 7x7 на каждой из 6 граней, вынос 0.06 наружу)."""
    boxes = []
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            i = c.get("inflate", 0.0); o = c["origin"]; s = c["size"]
            boxes.append(([o[k] - i for k in range(3)], [o[k] + s[k] + i for k in range(3)]))
    res = {}
    for name, lo, hi in BODY:
        total = hit = 0
        for ax in range(3):
            others = [k for k in range(3) if k != ax]
            for side in (lo[ax], hi[ax]):
                out = side - 0.06 if side == lo[ax] else side + 0.06
                for a in np.linspace(lo[others[0]] + 0.15, hi[others[0]] - 0.15, 7):
                    for b2 in np.linspace(lo[others[1]] + 0.15, hi[others[1]] - 0.15, 7):
                        p = [0.0, 0.0, 0.0]; p[ax] = out; p[others[0]] = a; p[others[1]] = b2
                        total += 1
                        if any(all(bl[k] <= p[k] <= bh[k] for k in range(3)) for bl, bh in boxes): hit += 1
        res[name] = (hit, total)
    return res


def main():
    cubes, groups = build()
    gn = {g[0] for g in groups}
    for c in cubes:
        assert c["bone"] != c["parent"] and c["bone"] not in gn, f"конфликт имени кости {c['bone']}"
    doc = assemble(cubes, groups, TS, IDENT)
    seen = set()
    for b in doc["minecraft:geometry"][0]["bones"]:
        for cc in b.get("cubes", []):
            v = cc["inflate"]
            while round(v, 5) in seen: v = round(v + 0.00005, 5)
            assert 0.28 <= v <= 0.38, f"inflate вне ТЗ: {v}"
            cc["inflate"] = round(v, 5); seen.add(round(v, 5))
    moved, left = R.repair_zfight(doc)
    allc = [cc for b in doc["minecraft:geometry"][0]["bones"] for cc in b.get("cubes", [])]
    seen2 = set()
    for cc in allc:
        v0 = cc["inflate"]
        if round(v0, 5) in seen2:
            for eps in (0.00005, -0.00005, 0.0001, -0.0001, 0.00015, -0.00015):
                nv = round(v0 + eps, 5)
                if not (0.28 <= nv <= 0.38) or round(nv, 5) in seen2: continue
                cc["inflate"] = nv
                if not R.zfight_check(doc): break
                cc["inflate"] = v0
        seen2.add(round(cc["inflate"], 5))
    byn = {b["name"]: b["cubes"][0] for b in doc["minecraft:geometry"][0]["bones"] if b.get("cubes")}
    for c in cubes:
        c["origin"] = list(byn[c["bone"]]["origin"]); c["size"] = list(byn[c["bone"]]["size"])
    lookup, overflow = allocate_uv(doc)
    tex = R.paint(lookup, cubes, TS, TS); e = emissive(lookup, R.ops(), TS, TS)
    (ART / f"models/{NAME}.geo.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    tex.save(ART / f"textures/{NAME}.png"); e.save(ART / f"textures/{NAME}_e.png"); e.save(ART / f"textures/{NAME}_glowmask.png")
    (ART / f"animations/{NAME}.animation.json").write_text(json.dumps(R.anims(), ensure_ascii=False, indent=2))

    geo = doc["minecraft:geometry"][0]; parent = {b["name"]: b.get("parent") for b in geo["bones"]}
    def root(n):
        while parent.get(n): n = parent[n]
        return n
    infs = [cc["inflate"] for b in geo["bones"] for cc in b.get("cubes", [])]
    cnt = Counter(p[:3] for p in tex.get_flattened_data() if p[3] > 0); top = cnt.most_common(1)[0]
    zf = R.zfight_check(doc); cov = coverage(doc)
    print(f"{NAME}: cubes={len(cubes)} (бюджет 72–88) overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%}")
    print(f"  inflate {min(infs):.4f}..{max(infs):.4f}, уникальных {len(set(infs))}/{len(infs)}; Z-fighting: {len(zf)}")
    print(f"  glow {sum(1 for p in e.get_flattened_data() if p[3]>0)} px циан")
    for part, roots in R.PARTS.items():
        cs = [dict(bone=c["bone"], origin=c["origin"], size=c["size"]) for c in cubes if root(c["parent"]) in roots]
        print(f"  {part}: {len(cs)} кубов, floating={floating_check(cs)}")
    print("  ПОКРЫТИЕ ТЕЛА (стерильность):")
    for k, (h, t) in cov.items():
        print(f"    {k}: {h}/{t} = {h/t:.1%}")
    tot = sum(h for h, _ in cov.values()); tt = sum(t for _, t in cov.values())
    print(f"    ИТОГО: {tot}/{tt} = {tot/tt:.2%}")


if __name__ == "__main__":
    main()
