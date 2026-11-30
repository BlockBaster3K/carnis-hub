#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Упаковщик пакета «Био-архитектура Улья, часть 1» в resource-pack ZIP.

Раскладка внутри ZIP (конвенция jar):
  assets/carnis/models/block/<model>.json      — 11 Java-моделей блоков
  assets/carnis/models/item/<block>.json       — 4 item-модели (без суффикса _item)
  assets/carnis/blockstates/<block>.json       — 4 blockstate
  assets/carnis/textures/block/<tex>.png       — 33 PNG (diffuse + _glowmask + _e)

Двойная сборка: два прогона упаковщика должны дать идентичный SHA256.
Использование: .venv/bin/python 04-artist/tools/pack_hive_bio.py
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
BM = ART / "blockmodels"
BS = ART / "blockstates"
TB = ART / "textures" / "block"
OUT = ART / "deliverables"
OUT.mkdir(exist_ok=True)
ZIP = OUT / "Carnis_HiveBioarchitecture.zip"

MODELS = ["spore_tendrils_body", "spore_tendrils_tip", "pylon_base", "pylon_lower",
          "pylon_upper", "pylon_crown", "crucible_rim", "crucible_rim_corner",
          "crucible_floor", "rib_barricade_post", "rib_barricade_side"]
ITEMS = {"spore_tendrils_item": "spore_tendrils", "synaptic_pylon_item": "synaptic_pylon",
         "incubation_crucible_item": "incubation_crucible", "rib_barricade_item": "rib_barricade"}
BLOCKSTATES = ["spore_tendrils", "synaptic_pylon", "incubation_crucible", "rib_barricade"]
A = "assets/carnis"


def build_bytes():
    buf = io.BytesIO()
    # фиксированный порядок и дата → детерминированный ZIP
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        def add(arc, data):
            zi = zipfile.ZipInfo(arc, date_time=(2026, 11, 30, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, data)
        for m in MODELS:
            add(f"{A}/models/block/{m}.json", (BM / f"{m}.json").read_bytes())
        for src, dst in ITEMS.items():
            add(f"{A}/models/item/{dst}.json", (BM / f"{src}.json").read_bytes())
        for b in BLOCKSTATES:
            add(f"{A}/blockstates/{b}.json", (BS / f"{b}.json").read_bytes())
        for m in MODELS:
            for s in ("", "_glowmask", "_e"):
                add(f"{A}/textures/block/{m}{s}.png", (TB / f"{m}{s}.png").read_bytes())
        # pack.mcmeta (resource pack format 15 для MC 1.20.1)
        add("pack.mcmeta", json.dumps({"pack": {"pack_format": 15,
            "description": "Carnis — Hive Bio-Architecture & Flora, Part 1"}}, indent=2).encode())
    return buf.getvalue()


def main():
    a = build_bytes()
    b = build_bytes()
    sha_a = hashlib.sha256(a).hexdigest()
    sha_b = hashlib.sha256(b).hexdigest()
    assert sha_a == sha_b, "двойная сборка не детерминирована"
    ZIP.write_bytes(a)
    with zipfile.ZipFile(io.BytesIO(a)) as z:
        names = z.namelist()
    print(f"ZIP: {ZIP}")
    print(f"записей: {len(names)}  размер: {len(a)} B")
    print(f"SHA256: {sha_a}")
    print(f"детерминизм двойной сборки: OK ({sha_a[:16]}… == {sha_b[:16]}…)")
    print("\nсостав:")
    for n in sorted(names):
        print("  " + n)


if __name__ == "__main__":
    main()
