#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_all_textures.py — ЕДИНЫЙ пакет ВСЕХ текстур Художника для Интегратора.

Собирает все АКТУАльные jar-готовые текстуры из текущих deliverable-пакетов в ОДИН
resource-pack `assets/carnis/textures/…`. Это «собери все текстуры в одно место»:
Интегратору не нужно открывать 20 ZIP — всё здесь, в финальных jar-именах.

Только ТЕКСТУРЫ (block/entity/item/particle/armor/infection/…). Модели, geo,
анимации, blockstates и Java-wiring остаются в профильных пакетах — см.
промпт `00-board/prompts/integrator_all_textures_handoff.md`.

Конфликты (один путь в нескольких пакетах) решаются порядком PACKS: более поздний
пакет побеждает. Все конфликты — это один и тот же ассет в консолидированном
пакете и его источнике, либо A/B-варианты (берём финальный).

ZIP воспроизводим байт-в-байт: сортировка, фикс-таймстемп 1980-01-01, права 0644.
Запуск: .venv/bin/python 04-artist/tools/pack_all_textures.py [--out <zip>]
"""
from __future__ import annotations

import argparse
import hashlib
import zipfile
from collections import defaultdict
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
DEL = ART / "deliverables"
DEST = DEL / "Carnis_ALL_Textures_HANDOFF.zip"
FIXED = (1980, 1, 1, 0, 0, 0)

# Порядок = приоритет. Более поздний пакет побеждает при совпадении пути.
# Текстуры нормализуются к assets/carnis/… (префикс src/main/resources/ снимается).
PACKS = [
    "Carnis_3.9.2_infected_patch.zip",
    "Carnis_3.9.3_hive_flora.zip",
    "Carnis_3.9.3_mind_eye.zip",
    "Carnis_3.9.4_infected_8mob_upgrade.zip",
    "Carnis_3.10.0_infected_enderman_AB.zip",
    # Слизень: бинарный — ЗАПАСНОЙ (cutout), основной — полупрозрачный AB (директива).
    # AB кладём ПОСЛЕ binary, чтобы в пакет попал основной полупрозрачный вариант.
    "Carnis_3.11.0_infected_slime_AB_binary.zip",
    "Carnis_3.11.0_infected_slime_AB.zip",
    "Carnis_3.12.0_infection_wave2_roster.zip",
    "Carnis_InfectionOverlay_Revamp.zip",
    "Carnis_InfectionStages_10x.zip",
    "Carnis_3.9.1_cerebral_nexus.zip",
    "Carnis_FleshAmalgam.zip",
    "Carnis_3.13.0_carnis_fleshborn.zip",
    "Carnis_3.14.0_carnis_skystalker.zip",
    "Carnis_MasterOverhaul_HANDOFF.zip",
    "Carnis_ParticleFXSuite.zip",
    "Carnis_HiveBioarchitecture.zip",
    "Carnis_HivePlus_FleshQuadrants.zip",
    "Carnis_BiomeBlockSuite.zip",
    # Васкулярная сеть Улья HD (ред.8, 12 вен + 12 эмиссивов, бесшовная плотная сеть, натуральные блики).
    "Carnis_VascularVeins_HD.zip",
]


def norm(n: str) -> str:
    if n.startswith("src/main/resources/"):
        n = n[len("src/main/resources/"):]
    return n


def category(path: str) -> str:
    # assets/carnis/textures/<cat>/…
    parts = path.split("/")
    try:
        i = parts.index("textures")
        return parts[i + 1]
    except (ValueError, IndexError):
        return "other"


def collect():
    """path -> (bytes, source_package). Поздний пакет побеждает."""
    chosen = {}
    for pkg in PACKS:
        p = DEL / pkg
        if not p.exists():
            raise SystemExit(f"нет пакета: {p}")
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if "/textures/" in n and n.endswith(".png"):
                    chosen[norm(n)] = (z.read(n), pkg)
    return chosen


README = """# CARNIS — ALL TEXTURES HANDOFF (единый пакет всех текстур Художника)

**Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist · **Только ТЕКСТУРЫ.**
Один resource-pack со ВСЕМИ актуальными текстурами в финальных jar-именах.
Интегратору не нужно открывать профильные ZIP ради текстур — всё здесь.

```
assets/carnis/textures/
├── block/        блоки (квадрант плоти, матрица конверсии, улей, BER-блоки)
├── entity/       сущности (заражённые мобы, fleshborn, skystalker, амальгама, нексус, страж, личинка)
├── item/         предметы (иконки брони, вёдра, 3D-предметы *_geo)
├── particle/     частицы (спрайты + покадровые + glowmask)
├── armor/        броня (neuro_armor)
└── …             infection / misc / gui / hallucination / models (по составу)
```

## Как применять
Скопируй `assets/carnis/textures/*` поверх `src/main/resources/assets/carnis/textures/`
(с перезаписью). Пути = финальные jar-пути, переименовывать ничего не нужно.

⚠️ Это ТОЛЬКО текстуры. Модели, geo, анимации, blockstates и Java-wiring — в профильных
пакетах и промптах. Полный маршрут и что требует Java:
**`00-board/prompts/integrator_all_textures_handoff.md`** (начни оттуда).

## Происхождение
Каждый файл собран из актуального deliverable-пакета; источник и SHA-256 — в `MANIFEST.txt`.
Конфликты (один путь в нескольких пакетах) решены в пользу более позднего пакета.
Свечение нервов — циан #00FFFF (директива `cyan_all`, `04-artist/PALETTE.md` §0).

## Сборка
`.venv/bin/python 04-artist/tools/pack_all_textures.py` — воспроизводим байт-в-байт.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEST))
    a = ap.parse_args()
    chosen = collect()
    if not chosen:
        raise SystemExit("нет текстур")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    # MANIFEST: путь · sha256 · источник · категория
    lines = ["# MANIFEST — Carnis ALL TEXTURES HANDOFF",
             "# path · sha256 · source_package · category", ""]
    bycat = defaultdict(int)
    for path in sorted(chosen):
        data, pkg = chosen[path]
        sha = hashlib.sha256(data).hexdigest()
        cat = category(path)
        bycat[cat] += 1
        lines.append(f"{path}  {sha}  {pkg}  {cat}")
    manifest = "\n".join(lines) + "\n"

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(chosen):
            data, _ = chosen[path]
            zi = zipfile.ZipInfo(path, date_time=FIXED)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, data)
        for name, content in (("README.md", README), ("MANIFEST.txt", manifest)):
            zi = zipfile.ZipInfo(name, date_time=FIXED)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, content.encode("utf-8"))

    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"{out}")
    print(f"  текстур: {len(chosen)}  записей: {len(chosen) + 2}  байт: {out.stat().st_size}")
    print(f"  SHA-256: {sha}")
    print("  по категориям:")
    for cat in sorted(bycat):
        print(f"    {cat:14s} {bycat[cat]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
