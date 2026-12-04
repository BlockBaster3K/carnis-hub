# Калибровка «что слышит игрок» — Carnis 4.11.0, Пакеты 0–1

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
| `data/*` | результаты прогона Пакета 0 от 2026-12-03 (архив) |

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

Проверено 2026-12-03 на версии скриптов Пакета 0: полный прогон в чистом каталоге даёт побайтово
те же `final_tables.txt`, `heard_events.tsv`, `heard_files.tsv`, `infected_targets.json`,
`roles_summary.json`, `proposed_volumes.json`, `p0_stack.json`, `p0_stack_proposed.*` и те же
`frag_*.md`, что лежат в `data/` и в документе. `p0_stack.txt` отличается только колонкой времени.

После этого `final_tables.py` и `stack_banks.py` изменены под Пакет 1 (см. «Пакет 1» ниже), поэтому
текущие скрипты файлы из `data/` побайтово не воспроизводят: `data/` — архив прогона Пакета 0.

## Что ручное

* `data/infected_pairs.json` — соответствие заражённого моба ванильному событию. Таблица составлена
  вручную: `bogged` в 1.20.1 нет, поэтому взят `stray`; `breeze` и `creaking` оставлены без аналога.
* Цели в `final_tables.py` (`TARGET`, `VCODE`, ситуации) — контракт Волны 7, значения `V_*` волн 8–17
  и предложения Звука; их источники — в столбце «источник» таблицы Б документа.

## Пакет 1 (2026-12-03)

`final_tables.py` и `stack_banks.py` изменены под Пакет 1:

- `VCODE`: `hive.pulse` 1,0 → 0,21 и `heartbeat_loop` 1,0 → 0,15 — громкости, которые Пакет 1
  перенёс на вызов (`HiveAmbientSoundHandler`);
- число копий очистителя берётся из длины файла в банке (2,9 с → 6 копий, 5,0 с → одна);
  `CARNIS_ITEM_LOOP_COPIES` переопределяет;
- порог «нужен подъём файла» — `v_json` выше 1,0 на 0,1 дБ;
- `heard_events.tsv` и таблицы получили столбцы `t_delta_final`, `t_v_json_final`, `t_headroom_db`;
  добавлена сводка гейта Г5 по итоговому `sounds.json`;
- запас под «толпу» и сцены применяется из `headroom.json` (`CARNIS_HEADROOM`);
- `stack_banks.py` больше не затирает `CARNIS_P0` жёстким путём.

Новые скрипты:

| путь | что |
|---|---|
| `scripts/scene_model.py` | модель наложения источников: «толпа» одного события и сцены из нескольких событий |
| `scripts/p1_headroom.py` | трим громкостей под «толпу» и сцены в пределах окна Г5 → `headroom.json`, таблица в stdout |
| `scripts/stack_p1.py` | гейт Г7 на банке Пакета 1 → `p1_stack.json`, таблица в stdout |
| `scripts/stack_scenes.py` | гейт «сцена» (бой, смерть, взрыв, акценты улья) → `p1_stack_scenes.json`, таблица в stdout |

Прогон Пакета 1 (`CARNIS_P0` — банк Пакета 1, `CARNIS_P0_PREV` — банк Пакета 0):

```bash
export CARNIS_P0=/tmp/work/p1cal/src/main/resources/assets/carnis   # sounds Пакета 1 + sounds.json Пакета 0
export CARNIS_P0_PREV=/tmp/work/p0/src/main/resources/assets/carnis
export CARNIS_CALIB_DATA=/tmp/work/calib_p1
export CARNIS_CALIB_OUT=/tmp/work/calib_p1
S=03-sound/calibration/scripts

python3 $S/final_tables.py > "$CARNIS_CALIB_DATA/final_tables.txt"
python3 $S/p1_headroom.py  > "$CARNIS_CALIB_DATA/headroom.txt"
CARNIS_HEADROOM=$CARNIS_CALIB_DATA/headroom.json python3 $S/final_tables.py > "$CARNIS_CALIB_DATA/final_tables.txt"
python3 $S/stack_p1.py --repeats 20000 --seed 20261204     > "$CARNIS_CALIB_DATA/p1_stack.txt"
python3 $S/stack_scenes.py --repeats 20000 --seed 20261204 > "$CARNIS_CALIB_DATA/p1_stack_scenes.txt"
```

Для предложения громкостей `final_tables.py` запускается на стенде, где `sounds` — банк Пакета 1,
а `sounds.json` — ещё Пакета 0: иначе предложение считается от уже применённых громкостей.
`p1_headroom.py` читает `heard_all.json` первого запуска; второй запуск `final_tables.py` —
с `CARNIS_HEADROOM`, чтобы применить запас. `stack_p1.py` и `stack_scenes.py` читают
`callsites.json`, `heard_all.json` и `p0_meter.json` из `CARNIS_CALIB_DATA`.

Итоговые `sounds.json` и `.ogg` собирают `03-sound/scripts/p1_apply_volumes.py` и
`03-sound/scripts/p1_build_files.py`; проверки — `03-sound/transfer/4110_p1/`.
