#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_biome_suite.py — детерминированная упаковка BIOME BLOCK SUITE.

ZIP воспроизводим байт-в-байт: записи отсортированы, таймстемп фиксирован
(1980-01-01 — минимум формата ZIP), права и порядок одинаковы при каждом прогоне.
Без этого SHA плывёт от запуска к запуску и Интегратор не может сверить пакет.

Раскладка внутри архива повторяет ресурс-пак Minecraft:
    assets/carnis/textures/block/<имя>.png[.mcmeta]

Использование:
    .venv/bin/python 04-artist/tools/pack_biome_suite.py [--out <zip>]
"""
from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
SRC = ART / "textures" / "block"
DEST = ART / "deliverables" / "Carnis_BiomeBlockSuite.zip"
PREFIX = "assets/carnis/textures/block/"
FIXED = (1980, 1, 1, 0, 0, 0)

def variant_names(base):
    """Канон + два дополнительных варианта (ред. 3, требование Директора)."""
    return [base, base + "_v1", base + "_v2"]


QUADRANT = ("living_flesh", "ossified_flesh", "fireproof_flesh", "charred_flesh")
ANIMATED = ("living_flesh", "charred_flesh")
MATRIX = ("veined_soil", "porous_bone_block", "calcified_stone",
          "necrotic_log_side", "necrotic_log_top", "spore_membrane_leaves",
          "flesh_membrane_block", "flesh_membrane_block_binary")


def suite_files():
    """Только файлы этой сдачи — посторонние жидкости в пакете не нужны."""
    # Ред. 3: канон + _v1 + _v2 на каждый набор; игровые _0.._3 квадранта
    # перезаписываются вариантами (0,1,2,0), чтобы blockstate/Java не править.
    # .mcmeta больше нет — анимации отменены решением Директора.
    bases = []
    for fam in QUADRANT:
        bases += variant_names(fam + "_block")
        bases += [f"{fam}_{v}" for v in range(4)]
    for m in MATRIX:
        bases += variant_names(m)
    out = []
    for b in bases:
        for suffix in ("", "_e", "_glowmask"):
            png = SRC / f"{b}{suffix}.png"
            if png.exists():
                out.append(png)
    return sorted(out, key=lambda p: p.name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEST))
    a = ap.parse_args()
    files = suite_files()
    if not files:
        raise SystemExit("нет файлов — сначала запусти generators/biome_block_suite.py")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            zi = zipfile.ZipInfo(PREFIX + p.name, date_time=FIXED)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, p.read_bytes())
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"{out}")
    print(f"  записей: {len(files)}  байт: {out.stat().st_size}")
    print(f"  SHA-256: {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
