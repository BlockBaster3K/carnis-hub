#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_flesh_veins_handoff.py — ФОКУСНЫЙ хэндофф «вены ред.13 + ретекстур блока плоти».

Собирает ОДНУ папку (+zip) для Интегратора: васкулярная сеть (12 вен × diffuse/_e/_glowmask)
и кровавый ретекстур living_flesh (block/_v1/_v2 + слоты _0.._3 × diffuse/_e/_glowmask),
плюс README.md, MANIFEST.txt (SHA-256) и превью-листы. Раскладка внутри = финальные
jar-пути assets/carnis/textures/block/… → ничего не переименовывать.

Запуск: .venv/bin/python 04-artist/tools/pack_flesh_veins_handoff.py
"""
from __future__ import annotations

import hashlib
import shutil
import zipfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
TB = ART / "textures" / "block"
PREV = ART / "previews"
DEL = ART / "deliverables"
NAME = "Carnis_FleshVeins_HANDOFF"
PREFIX = "assets/carnis/textures/block/"

VEINS = [f"vein_t{t}_var{v}" for t in (1, 2, 3, 4) for v in (1, 2, 3)]
FLESH = ["living_flesh_block", "living_flesh_block_v1", "living_flesh_block_v2",
         "living_flesh_0", "living_flesh_1", "living_flesh_2", "living_flesh_3"]
SUF = ["", "_e", "_glowmask"]
PREVIEWS = ["vein_vascular_dashboard.png", "flesh_veins_iso_showcase.png",
            "flesh_veins_iso_diorama.png"]

README = """# Carnis · ФОКУСНЫЙ хэндофф: вены (ред.13) + ретекстур блока плоти

**От:** Carnis Artist · **Кому:** Интегратор · **Ветка:** `arena/cd54bfab-carnis-hub`
**Содержимое:** васкулярная сеть Улья (12 вен) + кровавый ретекстур `living_flesh`.
Раскладка внутри = финальные jar-пути `assets/carnis/textures/block/…` — **не переименовывать**.

## Состав
- `assets/carnis/textures/block/vein_t{1..4}_var{1..3}.png` — диффуз вен (64×64, cutout).
- `…/vein_t{1..4}_var{1..3}_e.png` — эмиссив вен (натуральные влажные блики, **НЕ циан**).
- `…/vein_t{1..4}_var{1..3}_glowmask.png` — маска бликов вен (== `_e`).
- `…/living_flesh_block{,_v1,_v2}.png` + `…/living_flesh_{0..3}.png` — кровавый ретекстур
  плоти (128², 3 различимых варианта; слоты `_0.._3` = варианты `(0,1,2,0)`).
- `…/living_flesh_*_e.png` / `_glowmask.png` — свечение **нервов плоти: циан #00FFFF**.
- `previews/` — дашборд вен + iso-витрина + диорама (справочно).
- `MANIFEST.txt` — SHA-256 каждого файла.

## Тиры вен (градация заражения) и вариации
| Тир | среднее покрытие | характер |
|---|---|---|
| T1 | ~5%  | самый редкий: единичные первичные тяжи |
| T2 | ~9%  | первичная сеть |
| T3 | ~17% | вторичная сеть |
| T4 | ~25% | густая сеть, провалы открыты |
Вариации `var1/var2/var3` различимы масштабом/извилистостью (крупная/средняя/мелкая сеть).
Стиль: выпуклые капиллярные гребни как у плоти; тёмная кровь; открытые провалы; без заливки,
шума, мультяшной обводки и центральных крестов.

## Бесшовность
Общая периодическая (torus) кромка у всех 12 вен → **любая вариация любого тира стыкуется
с любой** без швов. Поворот вен НЕ поддержан (директива ТЗ) — не вращай текстуру при постановке.
Плоть бесшовна сдвигом/поворотом (изотропная torus-база).

## Wiring (твоя Java)
1. **Плоть — drop-in.** Перезапись `living_flesh_*` поверх ресурсов; модели/blockstates/Java
   не нужны. Свечение нервов — циан #00FFFF через существующий glow-механизм.
2. **Вены — `FleshVeinsBlock`** (multipart cutout, по образцу GLOW_LICHEN / sculk_vein):
   тир по стадии заражения (T1→T4) + случайный вариант из 3 (`vein_t{tier}_var{1..3}`).
   Модель `flesh_veins_face`: `render_type: minecraft:cutout`; `#vein` → диффуз тира/варианта.
3. **Эмиссив вен** `_e.png`/`_glowmask.png` — через glow-слой рендера блока (OptionalGlowLayer
   / BER) либо как emissiveMap; приглушённый натуральный блик, **НЕ циан**. Если механизм
   emissive-блоков отсутствует — поставь задачу Директору, не изобретай на месте.
4. **Render type:** вены и `flesh_membrane_block_binary`/`spore_membrane_leaves` — cutout;
   `flesh_membrane_block` — translucent (вне этого пакета, см. общий хэндофф).
5. Старая система `flesh_veins_t*` удалена → обнови ссылки blockstate/модели/Java на `vein_t*_var*`.

## Приёмка (уже проверено Artist)
- `alpha_audit --require-binary` по вен: 0 нарушений, альфа 0/255, RGB=0 на прозрачных.
- Гейты: 64×64, кровавая палитра, градация T1<T2<T3<T4, кромка байт-идентична у 12 вен.
- Smoke витрины 5 сцен OK; iso-витрина/диорама пересобраны.
- Плоть: 3 варианта различимы, кросс-бесшовность сохранена; прочие семейства плоти НЕ менялись.

**Вопросы/блокеры — Директору.** Accept-скрипты Ревизора не редактировать; конфликты гейтов
флагать. Текстуры утверждены — не перерисовывать; твоя зона — wiring.
"""


def main():
    root = DEL / NAME
    if root.exists():
        shutil.rmtree(root)
    (root / "assets" / "carnis" / "textures" / "block").mkdir(parents=True)
    (root / "previews").mkdir(parents=True)
    man = ["# MANIFEST — Carnis FleshVeins HANDOFF (вены ред.13 + ретекстур living_flesh)", ""]
    files = []
    for base in VEINS + FLESH:
        for suf in SUF:
            src = TB / f"{base}{suf}.png"
            dst = root / PREFIX / f"{base}{suf}.png"
            shutil.copy2(src, dst)
            files.append((PREFIX + f"{base}{suf}.png", dst))
    for p in PREVIEWS:
        shutil.copy2(PREV / p, root / "previews" / p)
    for rel, dst in files:
        man.append(f"{rel}  sha256={hashlib.sha256(dst.read_bytes()).hexdigest()}")
    (root / "MANIFEST.txt").write_text("\n".join(man) + "\n", encoding="utf-8")
    (root / "README.md").write_text(README, encoding="utf-8")
    zpath = DEL / f"{NAME}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob("*")):
            if f.is_file():
                zi = zipfile.ZipInfo(str(f.relative_to(root)), date_time=(1980, 1, 1, 0, 0, 0))
                zi.external_attr = 0o644 << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, f.read_bytes())
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    print(f"папка: {root}")
    print(f"текстур: {len(files)}  zip: {zpath.name}  байт: {zpath.stat().st_size}")
    print(f"SHA-256: {sha}")
    return sha


if __name__ == "__main__":
    main()
