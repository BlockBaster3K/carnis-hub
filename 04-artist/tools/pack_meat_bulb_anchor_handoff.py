#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собирает самодостаточный хэндофф AnchorFix для meat_bulb / flesh_bulb.
Источник: Carnis_MasterOverhaul_HANDOFF (jar-имена) + превью/отчёт Artist.
Выход: Carnis_MeatBulb_AnchorFix_HANDOFF/ (+ README, MANIFEST) и .zip.
Ветка источника: arena/cd54bfab-carnis-hub (коммит фикса ee32afc).
"""
from __future__ import annotations
import hashlib, shutil, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
DEL = ART / "deliverables"
SRC = DEL / "Carnis_MasterOverhaul_HANDOFF" / "assets" / "carnis"
OUT = DEL / "Carnis_MeatBulb_AnchorFix_HANDOFF"
BRANCH = "arena/cd54bfab-carnis-hub"
FIX_COMMIT = "ee32afc"

README = f"""# CARNIS — meat_bulb / flesh_bulb ANCHOR-FIX · передача Интегратору

**Дата:** 2026-11-28 · **Автор:** Carnis Artist · **Ветка источника:** `{BRANCH}` · **Коммит фикса:** `{FIX_COMMIT}`
**Единая точка входа:** этот каталог. Пакет самодостаточен — ветка/коммит нужны только если берёшь файлы из git,
а не из zip.

## 0. Где что искать (карта)

| Что | Где |
|---|---|
| Эта папка (хэндофф) | `04-artist/deliverables/Carnis_MeatBulb_AnchorFix_HANDOFF/` |
| Тот же пакет одним zip | `04-artist/deliverables/Carnis_MeatBulb_AnchorFix_HANDOFF.zip` |
| Промпт Интегратору (начни с §0) | `00-board/prompts/integrator_meat_bulb_anchor_fix.md` |
| Отчёт Artist (диагноз+фикс) | `00-board/reports/artist_meat_bulb_anchor_fix.md` (копия в `reports/`) |
| Генератор (источник геометрии) | `04-artist/generators/master_overhaul_step3.py` (`meat_floor_elements()`, режим `--meat-only`) |
| Исходная модель Artist | `04-artist/blockmodels/meat_bulb_floor.json` |
| Полный мастер-хэндофф (контекст) | `04-artist/deliverables/Carnis_MasterOverhaul_HANDOFF.zip` |
| Ветка / коммит | `{BRANCH}` / `{FIX_COMMIT}` (и последующий коммит упаковки) |

## 1. Состав пакета

```
Carnis_MeatBulb_AnchorFix_HANDOFF/
├── README.md                         ← этот документ
├── MANIFEST.txt                      ← SHA256 всех файлов
├── assets/carnis/                    ← ГОТОВОЕ дерево: копируй поверх src/main/resources/assets/carnis/
│   ├── models/block/flesh_bulb_floor.json   ← ФИКС (центрированная напольная луковица)
│   ├── models/block/flesh_bulb.json         ← потолочная (без изменений, уже центрирована)
│   ├── models/item/flesh_bulb.json          ← item (наследует floor)
│   ├── blockstates/flesh_bulb.json          ← blockstate (варианты hanging/pulsing)
│   └── textures/block/flesh_bulb{{,_e,_glowmask}}.png  ← текстуры (без изменений)
├── previews/                         ← пруф до/после + превью floor/ceiling
└── reports/artist_meat_bulb_anchor_fix.md
```

## 2. Что ФИКС, а что справка

- **ФИКС (обязательно заменить):** `models/block/flesh_bulb_floor.json`. Напольная луковица была смещена
  к +X, а эмиссив-якорь рисуется в центре блока → рассинхрон. Теперь тело строго `6..10` по X/Z (центр 8,8),
  росток по центру, усики симметрично. SHA256 `4ccdb847ee57f117a9d35ec58023d8438fd25528db1efca5611bfe1f05e6ef76`.
- **Справка (без изменений):** потолочная `flesh_bulb.json` (уже центрирована), item, blockstate, текстуры.
  Glowmask — крест в центре текстуры (16,16), циан `#00FFFF`, бинарная альфа; через world-UV (`uv=world×2`)
  ложится ровно на верхнюю грань центрированного тела.

## 3. Как применять

1. Скопируй `assets/carnis/*` поверх `src/main/resources/assets/carnis/` (с перезаписью). Главное —
   `flesh_bulb_floor.json`. Остальные файлы байт-в-байт равны текущим (можно не трогать).
2. **Pulse-вариант:** если у тебя есть `flesh_bulb_floor_pulse.json` — центрируй и его: тело вокруг (8,8),
   например `5.6..10.4` по X/Z, сохранив центр 8,8. Иначе при пульсации луковица «прыгнет» относительно якоря.
   (Blockstate Artist сводит pulsing к тем же моделям; если оставляешь раздельные pulse-модели — центрируй их.)
3. **Правило якоря:** якорь рисуется в той же системе координат, что и модель. Центрированная модель
   совмещена с якорем при любой случайной **ротации** вокруг центра блока. Если «случайное место» создаётся
   случайным **XZ-сдвигом** модели (`OffsetType.XZ`/`getOffset`) — применяй ТОТ ЖЕ сдвиг к эмиссив-проходу
   якоря либо `OffsetType.NONE`. В jar 3.9.0 `FleshBulbBlock` — `RenderShape.MODEL` без `getOffsetType`/BER:
   если случайный сдвиг не добавлялся — достаточно замены модели, Java-правка не нужна.

## 4. Приёмка

- Floor и ceiling: циан-крест якоря по центру тела луковицы (вид сверху + iso).
- При любом появлении/вариации (hanging, pulsing) и случайной ротации якорь не отрывается от луковицы.
- Glowmask: только `#00FFFF`, альфа ⊆ {{0,255}}; оранжевый Р-3 для нервов запрещён (циан-догма Улья).
- Эталон: `previews/meat_bulb_anchor_fix_topdown.png` (крест по центру луковицы).

## 5. Целостность

`MANIFEST.txt` — SHA256 каждого файла. Сверь папку/zip с манифестом перед применением.
"""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets/carnis/models/block").mkdir(parents=True)
    (OUT / "assets/carnis/models/item").mkdir(parents=True)
    (OUT / "assets/carnis/blockstates").mkdir(parents=True)
    (OUT / "assets/carnis/textures/block").mkdir(parents=True)
    (OUT / "previews").mkdir(parents=True)
    (OUT / "reports").mkdir(parents=True)
    # assets (jar-names) from MasterOverhaul handoff
    for rel in ["models/block/flesh_bulb_floor.json", "models/block/flesh_bulb.json",
                "models/item/flesh_bulb.json", "blockstates/flesh_bulb.json",
                "textures/block/flesh_bulb.png", "textures/block/flesh_bulb_e.png",
                "textures/block/flesh_bulb_glowmask.png"]:
        shutil.copy(SRC / rel, OUT / "assets/carnis" / rel)
    # previews + report
    for p in ["meat_bulb_anchor_fix_topdown.png", "meat_bulb_anchor_fix_iso.png",
              "meat_bulb_floor_preview.png", "meat_bulb_ceiling_preview.png"]:
        shutil.copy(ART / "previews" / p, OUT / "previews" / p)
    shutil.copy(ROOT / "00-board/reports/artist_meat_bulb_anchor_fix.md",
                OUT / "reports/artist_meat_bulb_anchor_fix.md")
    (OUT / "README.md").write_text(README)
    # MANIFEST (all files except MANIFEST itself)
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "MANIFEST.txt")
    lines = ["CARNIS meat_bulb/flesh_bulb ANCHOR-FIX HANDOFF",
             f"Branch {BRANCH} · fix commit {FIX_COMMIT} · generated 2026-11-28 by 04-artist/tools/pack_meat_bulb_anchor_handoff.py",
             "assets/carnis/* -> copy over src/main/resources/assets/carnis/ ; see README §3.", ""]
    for p in files:
        lines.append(f"{sha(p.read_bytes())}  {p.relative_to(OUT)}")
    (OUT / "MANIFEST.txt").write_text("\n".join(lines) + "\n")
    # zip
    zp = DEL / "Carnis_MeatBulb_AnchorFix_HANDOFF.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob("*")):
            if p.is_file():
                z.write(p, str(p.relative_to(OUT)))
    print(f"handoff folder: {OUT}")
    print(f"files: {len(files)+1} (incl MANIFEST)")
    print(f"zip: {zp}  bytes={zp.stat().st_size}  SHA256={sha(zp.read_bytes())}")


if __name__ == "__main__":
    main()
