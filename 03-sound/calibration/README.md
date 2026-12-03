# Калибровка «что слышит игрок» — Carnis 4.11.0, Пакет 0

Вход для `03-sound/CARNIS_Mastery_Research.md`. Скрипты считают слышимый уровень события
(метрика файла + громкости `sounds.json` и кода + панорама + расстояние), сравнивают его с контрактом
Волны 7 и ванилью 1.20.1 и выдают пофайловые предложения по `volume`.

## Что лежит здесь

| путь | что |
|---|---|
| `scripts/audit.py` | call-sites мода → `callsites.json`, сводка в stdout |
| `scripts/final_tables.py` | модель, цели, предложения → `heard_all.json`, `heard_events.tsv`, `heard_files.tsv`, `infected_targets.json`, `roles_summary.json`, `proposed_volumes.json`, `final_tables.txt` |
| `scripts/stack_banks.py` | «толпа» при текущих громкостях → `p0_stack.json`, таблица в stdout |
| `scripts/stack_proposed.py` | «толпа» после предложенных громкостей → `p0_stack_proposed.json`, `.txt` |
| `scripts/make_doc_tables.py` | markdown-фрагменты `frag_*.md` для документа |
| `data/infected_pairs.json` | ручная таблица «заражённый моб → ванильный аналог» (26 мобов × 4 роли) |
| `data/*` | результаты прогона от 2026-12-03 |

Промежуточные файлы (`p0_meter.json`, `callsites.json`, `heard_all.json`) в репозиторий не положены:
они воспроизводятся командами ниже.

## Что нужно извне

1. **Дерево Пакета 0** (`CARNIS_P0`) — распакованный `project-4.11.0-p0.zip`; сборка описана в
   `03-sound/transfer/4110_p0/README.md` (§«Как накатить»). Нужны `sounds.json` и `sounds/`.
2. **Исходники мода** (`CARNIS_MOD_SRC`) — `src/main/java` тега `v4.11.0` (`1f7fcaf`).
3. **Ванильные ассеты 1.20.1** (`CARNIS_VANILLA`) — `sounds.json` и `sounds/` из
   `InventivetalentDev/minecraft-assets` (тег `1.20.1`) плюс `ref_meter_all.json`: замер всех
   ванильных файлов через `soundlab.py meter … --json ref_meter_all.json`.
4. **Python**: `numpy`, `scipy`, `av` (PyAV); `ffmpeg` в `PATH`.

## Прогон

```bash
export CARNIS_P0=/tmp/pkg0/p0src/src/main/resources/assets/carnis
export CARNIS_MOD_SRC=/tmp/p4110/src/main/java
export CARNIS_VANILLA=/tmp/vanilla/1.20.1
export CARNIS_CALIB_DATA=/tmp/calib          # рабочий каталог: входы и выходы
export CARNIS_CALIB_OUT=/tmp/calib
mkdir -p "$CARNIS_CALIB_DATA"
S=03-sound/calibration/scripts

python3 03-sound/scripts/soundlab.py meter $(find "$CARNIS_P0/sounds" -name '*.ogg' | sort) \
        --json "$CARNIS_CALIB_DATA/p0_meter.json"
python3 $S/audit.py            > "$CARNIS_CALIB_DATA/audit.txt"
python3 $S/final_tables.py     > "$CARNIS_CALIB_DATA/final_tables.txt"
python3 $S/stack_banks.py      > "$CARNIS_CALIB_DATA/p0_stack.txt"
python3 $S/stack_proposed.py   > "$CARNIS_CALIB_DATA/p0_stack_proposed.txt"
python3 $S/make_doc_tables.py
```

`final_tables.py` ищет `infected_pairs.json` в `CARNIS_CALIB_DATA`, а если его там нет — в `../data`.
`make_doc_tables.py` по умолчанию читает `../data`; для прогона укажите `CARNIS_CALIB_DATA=$CARNIS_CALIB_OUT`.

Проверено 2026-12-03: полный прогон в чистом каталоге даёт побайтово те же `final_tables.txt`,
`heard_events.tsv`, `heard_files.tsv`, `infected_targets.json`, `roles_summary.json`,
`proposed_volumes.json`, `p0_stack.json`, `p0_stack_proposed.*` и те же `frag_*.md`, что лежат в `data/`
и в документе. `p0_stack.txt` отличается только колонкой времени.

## Что ручное

* `data/infected_pairs.json` — соответствие заражённого моба ванильному событию. Таблица составлена
  вручную: `bogged` в 1.20.1 нет, поэтому взят `stray`; `breeze` и `creaking` оставлены без аналога.
* Цели в `final_tables.py` (`TARGET`, `VCODE`, ситуации) — контракт Волны 7, значения `V_*` волн 8–17
  и предложения Звука; их источники — в столбце «источник» таблицы Б документа.
