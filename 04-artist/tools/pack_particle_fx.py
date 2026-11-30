#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_particle_fx.py — детерминированный ZIP пакета PARTICLES & FX SUITE.

Раскладка внутри архива совпадает с путями ТЗ:
    src/main/resources/assets/carnis/textures/particle/*.png
    src/main/resources/assets/carnis/particles/*.json

Детерминированность (как в pack_biome_suite): фиксированная дата 1980-01-01,
права 0644, сортировка имён, deflate 9 — повторный прогон даёт тот же SHA-256.

Использование:
    .venv/bin/python 04-artist/tools/pack_particle_fx.py [--out путь]
"""
from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
TEX = ART / "textures" / "particle"
PJ = ART / "particles"
DEST = ART / "deliverables" / "Carnis_ParticleFXSuite.zip"
PREFIX = "src/main/resources/assets/carnis/"
FIXED = (1980, 1, 1, 0, 0, 0)


def suite_files():
    """Только файлы этой сдачи: спрайты, покадровые файлы, маски, JSON."""
    out = [(PREFIX + "textures/particle/" + p.name, p)
           for p in sorted(TEX.glob("*.png"), key=lambda q: q.name)]
    out += [(PREFIX + "particles/" + p.name, p)
            for p in sorted(PJ.glob("*.json"), key=lambda q: q.name)]
    return sorted(out, key=lambda t: t[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEST))
    a = ap.parse_args()
    files = suite_files()
    if not files:
        raise SystemExit("нет файлов — сначала запусти generators/particle_fx_suite.py")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arc, p in files:
            zi = zipfile.ZipInfo(arc, date_time=FIXED)
            zi.external_attr = 0o644 << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, p.read_bytes())
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"{out}")
    print(f"  записей: {len(files)}  байт: {out.stat().st_size}")
    print(f"  SHA-256: {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
