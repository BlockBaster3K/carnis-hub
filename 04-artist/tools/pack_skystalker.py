#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_skystalker.py — детерминированный ZIP сдачи carnis_skystalker.

Раскладка совпадает с прошлыми сдачами сущностей (MasterOverhaul STEP4):
    src/main/resources/assets/carnis/geo/entity/carnis_skystalker.geo.json
    src/main/resources/assets/carnis/textures/entity/carnis_skystalker{,_e,_glowmask}.png
    src/main/resources/assets/carnis/animations/entity/carnis_skystalker.animation.json
    MANIFEST.txt

Детерминированность: дата 1980-01-01, права 0644, сортировка, deflate 9 —
повторный прогон даёт тот же SHA-256.

Использование:
    .venv/bin/python 04-artist/tools/pack_skystalker.py [--out путь]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
NAME = "carnis_skystalker"
DEST = ART / "deliverables" / "Carnis_3.14.0_carnis_skystalker.zip"
PREFIX = "src/main/resources/assets/carnis/"
FIXED = (1980, 1, 1, 0, 0, 0)


def payload():
    return [
        (PREFIX + f"geo/entity/{NAME}.geo.json", ART / f"models/{NAME}.geo.json"),
        (PREFIX + f"animations/entity/{NAME}.animation.json", ART / f"animations/{NAME}.animation.json"),
        (PREFIX + f"textures/entity/{NAME}.png", ART / f"textures/{NAME}.png"),
        (PREFIX + f"textures/entity/{NAME}_e.png", ART / f"textures/{NAME}_e.png"),
        (PREFIX + f"textures/entity/{NAME}_glowmask.png", ART / f"textures/{NAME}_glowmask.png"),
    ]


def manifest(files):
    geo = json.loads((ART / f"models/{NAME}.geo.json").read_text(encoding="utf-8"))
    g = geo["minecraft:geometry"][0]
    cubes = sum(len(b.get("cubes", [])) for b in g["bones"])
    anim = json.loads((ART / f"animations/{NAME}.animation.json").read_text(encoding="utf-8"))
    lines = [
        "CARNIS — carnis_skystalker (Небокрыл Улья)",
        "Сдача Artist 2026-11-30. ТЗ: Flying Living Mob / Apex Airborne Predator.",
        "",
        f"геометрия: {g['description']['identifier']}, format_version {geo['format_version']}",
        f"кубов: {cubes} (бюджет ТЗ 48-58), костей: {len(g['bones'])}",
        f"текстура: {g['description']['texture_width']}x{g['description']['texture_height']}, per-face UV",
        "эмиссив: ЦИАН #00FFFF (решение Директора; пункт ТЗ про Р-3 отменён)",
        "",
        "анимации (20 fps):",
    ]
    for k, v in anim["animations"].items():
        lines.append(f"  {k} — {v['animation_length']}s, loop={v['loop']}")
    lines += [
        "",
        "РАСКЛАДКА: распаковать ПОВЕРХ КОРНЯ МОДА (01-coder/<версия>/).",
        "",
        "ТРЕБУЕТ JAVA ИНТЕГРАТОРА:",
        "  1. регистрация сущности + GeoEntityRenderer, geo/animation-ресурсы;",
        "  2. свечение: OptionalGlowLayer читает _glowmask только у сущностей —",
        "     подключить слой к рендереру Небокрыла;",
        "  3. затухание эмиссива в death (последние 0.6 с) — нужен рендер-хук,",
        "     анимацией GeckoLib яркость маски не гасится;",
        "  4. полётный ИИ: fly_glide <-> fly_dive по состоянию пикирования,",
        "     tail_harpoon_strike по цели, death однократно.",
        "",
        "ФАЙЛЫ:",
    ]
    lines += [f"  {arc}" for arc, _ in files]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEST))
    a = ap.parse_args()
    files = sorted(payload(), key=lambda t: t[0])
    missing = [str(p) for _, p in files if not p.exists()]
    if missing:
        raise SystemExit("нет файлов: " + ", ".join(missing) + " — запусти generators/skystalker.py")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arc, p in files:
            zi = zipfile.ZipInfo(arc, date_time=FIXED)
            zi.external_attr = 0o644 << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, p.read_bytes())
        zi = zipfile.ZipInfo("MANIFEST.txt", date_time=FIXED)
        zi.external_attr = 0o644 << 16
        zi.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(zi, manifest(files).encode("utf-8"))
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"{out}")
    print(f"  записей: {len(files) + 1}  байт: {out.stat().st_size}")
    print(f"  SHA-256: {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
