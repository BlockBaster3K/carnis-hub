#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Консолидированный resource-pack для Интегратора: ОДИН файл.

Состав:
  A) НОВЫЕ блоки Улья (био-архитектура ч.1) + их текстуры — полный пакет
     (models/block 11 + item 4, blockstates 4, textures/block 33). Это же
     включает ИСПРАВЛЕННЫЕ блоки (последние ревизии: cross-жгуты, герметичный
     котлован без Z-Fighting, серповидный бастион, шпиль без Z-Fighting).
  B) НОВЫЕ текстуры КВАДРАНТА ПЛОТИ (4 семейства: living/ossified/fireproof/
     charred flesh) — drop-in замена текстур существующих jar-блоков, слоты
     _0.._3 + варианты _block/_v1/_v2, diffuse + _e + _glowmask. Blockstate/Java
     для них НЕ нужны (перезаписывают существующие слоты).
  C) README-манифест (что новое / что исправлено / что drop-in).

ZIP воспроизводим байт-в-байт (сортировка, фикс-таймстемп 1980-01-01, права 0644).
Запуск: .venv/bin/python 04-artist/tools/pack_hive_consolidated.py
"""
from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
DEL = ART / "deliverables"
TB = ART / "textures" / "block"
HIVE_ZIP = DEL / "Carnis_HiveBioarchitecture.zip"
DEST = DEL / "Carnis_HivePlus_FleshQuadrants.zip"
FIXED = (1980, 1, 1, 0, 0, 0)
PREFIX = "assets/carnis/textures/block/"

QUADRANT = ("living_flesh", "ossified_flesh", "fireproof_flesh", "charred_flesh")


def quadrant_files():
    bases = []
    for fam in QUADRANT:
        bases += [fam + "_block", fam + "_block_v1", fam + "_block_v2"]
        bases += [f"{fam}_{v}" for v in range(4)]
    out = []
    for b in bases:
        for suf in ("", "_e", "_glowmask"):
            p = TB / f"{b}{suf}.png"
            if p.exists():
                out.append(p)
    return sorted(out, key=lambda p: p.name)


README = """# Carnis — Hive Bio-Architecture + Flesh Quadrants (консолидированная сдача)

ОДИН resource-pack для Интегратора. Ветка: `arena/cd54bfab-carnis-hub`.
Формат: Java Block Model (НЕ Bedrock geo), pack_format 15, текстуры 64×64 (4 px/воксель).
Свечение — циан #00FFFF через `_glowmask.png` / `_e.png` (нужен BER, см. ниже).

## A. НОВЫЕ блоки Улья (био-архитектура ч.1) — требуют регистрации
4 структуры / 11 моделей блоков + 4 item-модели + 4 blockstate:
- `spore_tendrils` (body/tip) — свисающая флора, **cross-модель** (2 плоскости 45°,
  пиксель-арт, прозрачный фон). `render_type: cutout` обязателен. Свойство TIP (bool).
- `synaptic_pylon` (base/lower/upper/crown) — спиральная колонна, PART (enum),
  башня 3–5 блоков. Без Z-Fighting (нахлёст сегментов 0.2, упоры выступают).
- `incubation_crucible` (rim/rim_corner/floor) — котлован, PART + FACING, чаши 3×3/5×5.
  **Герметичные сплошные стенки**, дно — сплошная плита (поры в текстуре/glow), без Z-Fighting.
- `rib_barricade` (post/side) — соединяемая био-ограда, multipart (post + side по
  сторонам). Серповидное искривлённое ребро (не прямой столб), кость слоновая.

Файлы: `assets/carnis/models/block/*.json`, `models/item/*_item.json`,
`blockstates/*.json`, `textures/block/{spore_tendrils_*,pylon_*,crucible_*,rib_barricade_*}.png`.
Регистрация/свойства/BlockItem — см. хэндофф
`00-board/prompts/integrator_hive_bioarchitecture_handoff_2026-11-30.md`.

## B. ИСПРАВЛЕННЫЕ блоки (последние ревизии) — это ТЕ ЖЕ модели из п. A
В пакет уже заложены все фиксы: невидимость (DEG/текстуры), 4 замечания Директора
(котлован/бастион/жгуты/шпиль), ревизия 2 (Z-Fighting котлована, бесшовные жгуты).
Отдельных «старых» версий нет — берите модели из этого пакета как есть.

## C. НОВЫЕ текстуры КВАДРАНТА ПЛОТИ — drop-in, БЕЗ правок blockstate/Java
4 семейства плоти, перезаписывают существующие jar-текстуры (слоты _0.._3):
- `living_flesh`, `ossified_flesh`, `fireproof_flesh`, `charred_flesh`.
На семейство: `_block`, `_block_v1`, `_block_v2` (3 варианта) + `_0.._3` (4 игровых
слота, _3 повторяет канон) × (diffuse + `_e` + `_glowmask`). Всего 84 файла.
Анимаций нет (.mcmeta удалены решением Директора). Просто положить в textures/block/.

## СВЕЧЕНИЕ (главный интеграционный флаг)
`_glowmask`/`_e` инертны без BlockEntity + BER. В jar glow реализован через
GeoBlockRenderer + OptionalGlowLayer (прецедент NervePillarRenderer). Интегратор
должен подключить emissive-проход для новых блоков Улья, иначе циан не светится.
Для квадранта плоти glow-маски — drop-in к существующему механизму свечения jar.

## Воспроизведение
- Улья: `generators/hive_bioarchitecture.py` → `tools/pack_hive_bio.py`.
- Квадрант: `generators/biome_block_suite.py` → `tools/pack_biome_suite.py`.
- Этот файл: `tools/pack_hive_consolidated.py` (детерминирован).
Отчёт: `00-board/reports/artist_hive_bioarchitecture.md` (§6.1–6.4).
"""

MCmeta = """{
  "pack": {
    "pack_format": 15,
    "description": "Carnis \\u2014 Hive Bio-Architecture + Flesh Quadrants (consolidated)"
  }
}
"""


def main():
    if not HIVE_ZIP.exists():
        raise SystemExit("нет Carnis_HiveBioarchitecture.zip — сначала pack_hive_bio.py")
    entries = {}
    # A+B: всё из hive-пакета кроме pack.mcmeta (перезапишем)
    with zipfile.ZipFile(HIVE_ZIP) as z:
        for name in z.namelist():
            if name == "pack.mcmeta":
                continue
            entries[name] = z.read(name)
    hive_count = len(entries)
    # C: текстуры квадранта плоти (drop-in)
    quad = quadrant_files()
    for p in quad:
        entries[PREFIX + p.name] = p.read_bytes()
    # манифест + mcmeta
    entries["README.md"] = README.encode("utf-8")
    entries["pack.mcmeta"] = MCmeta.encode("utf-8")

    DEST.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DEST, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(entries):
            zi = zipfile.ZipInfo(name, date_time=FIXED)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, entries[name])
    sha = hashlib.sha256(DEST.read_bytes()).hexdigest()
    print(f"{DEST}")
    print(f"  hive-записей: {hive_count} · квадрант текстур: {len(quad)} · всего: {len(entries)}")
    print(f"  байт: {DEST.stat().st_size}")
    print(f"  SHA-256: {sha}")


if __name__ == "__main__":
    main()
