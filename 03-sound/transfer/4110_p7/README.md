# Пакет 7 для Carnis 4.11.0 — «Дальнее»: слой охоты, четыре типа ткани блоков, чистка резерва

Дата передачи: 2026-12-03 · Автор: Звук · Ветка: `arena/de4498be-carnis-hub`
(от `main` `4bc8e17`) · Эталон: тег `v4.11.0` (`1f7fcaf`); пакет собирается поверх
Пакета 6 (`project-4.11.0-p6.zip`, sha256 `e5832585…a6840`).

Передача: Директор → Интегратор. Поставки Пакетов 0–6 не тронуты. Метки `# date:` в отчётах
гейтов и `date` в `overlay.json` — часы стенда (UTC, 2026-12-06); они ушли вперёд даты
передачи, ориентироваться на них не нужно. В плане `03-sound/CARNIS_Sound_Plan.md` этот
пакет — §8; нумерация пакетов в плане устарела (план не обновлялся после Пакета 2).
Приглушение за стенами (п. 4 §8) не делалось — план его не рекомендует.

## Что сделано

6 файлов Java и один новый, `sounds.json`, два файла lang, 5 новых звуков и удаление 76 файлов
резерва. Набор оставшихся событий (141), их порядок, `subtitle`, громкости и дальности те же,
что в Пакете 6.

| что | Пакета 6 → Пакета 7 |
|---|---:|
| файлов в пакете | 2194 → 2124 (+5 `.ogg`, +1 `.java`, −76 `.ogg`) |
| файлов Java в патче | 11 → 7 (6 изменённых + 1 новый) |
| событий в `sounds.json` | 218 → 154 (−77, +13) |
| записей в `sounds.json` | 652 → 611 |
| файлов, на которые ссылается `sounds.json` | 354 → 283 |
| файлов в банке `03-sound/sounds` | 368 → 373 |

Размеры: `sounds.json` 119 154 байт (diff +232 / −884 строк); Java — +181 / −203 строк в 6 файлах
и новый файл 54 строки; lang — +18 / −77 строк в каждом из двух файлов; 5 новых файлов —
158 337 байт, суммарная длительность 17,4 с; 76 удалённых файлов — 1 408 052 байт; пакет
33 876 184 байт.

Дерево Java пакета (457 файлов) скомпилировано настоящим javac (teavm-javac) против «шапочных»
заглушек зависимостей — 0 ошибок; проба с намеренно сломанным файлом дала ровно 3 ошибки
в нём; эталон P6 — тоже 0. Подробности и ограничения — `reports/java_check_p7.md`.

### Новые звуки (5)

| файл | событие | длит., с | LUFS-M | пик, дБFS | что |
|---|---|---:|---:|---:|---|
| `hive/hunt_pulse_01.ogg`, `hive/hunt_pulse_02.ogg` | `hive.hunt_pulse` | 8,00 | −20,0 | −6,4 / −6,0 | слой охоты: удары массы по сетке 3+3+2, гул малой секунды; бесшовная петля |
| `block/hive_block_break_04_wet.ogg` | `block.flesh_wet.break` | 0,70 | −18,0 | −7,7 | мокрый разрыв ткани |
| `block/hive_block_place_04_crunch.ogg` | `block.flesh_crunch.place` | 0,32 | −22,5 | −7,0 | постановка окостеневшего блока |
| `flesh/flesh_block_step_04.ogg` | `block.flesh_dense.step` | 0,36 | −19,5 | −5,8 | шаг по плотной ткани |

Паспорт сборки (`reports/build_report.json`): пик не выше −5,80 дБFS, истинный пик не выше
−5,79 dBTP, |ΔLUFS-M| ≤ 0,04 дБ, |Δдлит| ≤ 0,003 с. Сборка детерминирована: повторная сборка
5 файлов совпала с поставкой, с собранным пакетом и с банком побайтно (`reports/repro.txt`).

### Слой охоты

Включается по серверному сигналу (выбор Директора): пока у моба роя цель — игрок, сервер шлёт
пакет пульса, клиент держит не позиционную петлю `hive.hunt_pulse`.

| где | что |
|---|---|
| `HiveSwarmCoordinator.onLivingTick` (сервер) | у каждого `HivemindLinkedMob` с целью-`ServerPlayer` (после проверки `validTarget`) — `sendHuntPulse`: охотник ближе 32 блоков, окно 40 тиков, в пакете — расстояние до ближайшего охотника; пакет не чаще раза в 10 тиков |
| `ModMessages` | новый тип пакета (id 4) в канале `carnis:messages`, `PROTOCOL_VERSION` «3» → «4»; `sendHuntPulse(player, nearest)` |
| `ClientboundHuntPulsePacket` (новый файл) | `record (float nearest)`, `PLAY_TO_CLIENT`; `nearest` зажимается в 0…64 |
| `HiveAmbientSoundHandler` (клиент) | `onHuntPulse(nearest)` заводит сигнал на 40 тиков; `updateHunt` каждый тик ведёт громкость петли через `HiveAmbientSoundInstance` (потолок 0,85, вход и выход по 40 тиков); без пакетов 40 тиков слой гаснет; `reset()` при смене мира слой останавливает |

Громкость по расстоянию до ближайшего охотника (`volume` 0,288 в `sounds.json`):

| блоков | множитель кода | слышимо, дБ |
|---|---:|---:|
| ближе 8 | 0,85 | −34,4 |
| 18 | 0,64 | −36,9 |
| дальше 28 | 0,425 | −40,4 |

Ближний уровень равен слою `hive.ambient_close` в игре (−34,4 дБ), дальний — фоновой подложке.
Запас сигнала: клиент ждёт 40 тиков, пакет приходит каждые 10 — четыре пакета в запасе.

### Материалы блоков

`CarnisSoundTypes`: `organic()` заменён четырьмя фабриками — `fleshSoft()`, `fleshDense()`,
`fleshWet()`, `fleshCrunch()`; у каждой свой разрыв, шаг и постановка (удар и падение — как
прежде). `ModBlocks`: 37 блоков плоти разложены по типам.

| тип | блоков | разрыв | шаг | постановка |
|---|---:|---|---|---|
| мягкая | 12 | `block.flesh_soft.break` (`hive_block_break_01_tear`) | `block.flesh_soft.step` (`flesh_block_step_01`) | `block.flesh_soft.place` (`hive_block_place_01_soft`) |
| плотная | 9 | `block.flesh_dense.break` (`hive_block_break_02_pop`) | `block.flesh_dense.step` (`flesh_block_step_04`, новый) | `block.flesh_dense.place` (`hive_block_place_02_dense`) |
| мокрая | 9 | `block.flesh_wet.break` (`hive_block_break_04_wet`, новый) | `block.flesh_wet.step` (`flesh_block_step_02`) | `block.flesh_wet.place` (`hive_block_place_03_wet`) |
| хруст | 7 | `block.flesh_crunch.break` (`hive_block_break_03_crunch`) | `block.flesh_crunch.step` (`flesh_block_step_03`) | `block.flesh_crunch.place` (`hive_block_place_04_crunch`, новый) |

- **Мягкая:** `FLESH_VEINS`, `BIOMASS_REMAINS`, `FLESH_BULB`, `CREEPING_TENDRILS`, `SPORE_SPROUT`,
  `SPORE_BLOOMER`, `CARNIS_WEB`, `NEURAL_MOSS`, `LIVING_FLESH`, `SPORE_TENDRILS`,
  `SPORE_TENDRILS_PLANT`, `SPORE_MEMBRANE_LEAVES`.
- **Плотная:** `SINEW_SPIKES`, `NERVE_PILLAR`, `FIREPROOF_FLESH`, `PULSING_HEART`, `SYNAPSE_NODE`,
  `NERVE_DOME_SHELL`, `NERVE_DOME_CORE`, `EYE_RELAY`, `SYNAPTIC_PYLON`.
- **Мокрая:** `TAINTED_SLUDGE`, `PUSTULE_CLUSTER`, `STOMACH_POOL`, `HIVE_EYE`, `INCUBATION_CYST`,
  `GASTRIC_ACID`, `ACID_FLESH`, `ABYSSAL_MAW`, `ALL_SEEING_EYE`.
- **Хруст:** `CHARRED_FLESH`, `OSSIFIED_FLESH`, `SPIRE_FLESH`, `SENTINEL_SPIRE`, `THORN_WHIP`,
  `THORN_WHIP_TIP`, `RIB_BARRICADE`.

У каждого события один файл и три записи с высотой 0,94 / 1,0 / 1,06 — вариация без новых файлов.

### Чистка резерва

Из мода убраны 77 событий: 76 без ссылок в коде мода (75 строк `INFECTED_*` из allowlist сирот
Пакета 2 и `flamethrower_fire`) и `hive.block_place`, у которого после перехода на четыре типа
не осталось вызовов. Убраны 77 объявлений `ModSounds`, 77 событий `sounds.json` (79 записей),
77 ключей субтитров в обоих lang-файлах и 76 файлов `.ogg` (1 408 052 байт, 1,34 МБ). В банке
хаба файлы остались — план прямо говорит «убрать из мода (в хабе они останутся)». Три прежних
файла `hive_block_place_*` в пакете остались (вместе с новым `hive_block_place_04_crunch`): их
играют события `block.flesh_*.place`.

С планом расходится число: §8 — «69 неиспользуемых файлов, ~9 МБ», §2.7 — «104 файла
(26 наборов), около 13 МБ». Обе цифры — оценки, сделанные до Пакета 2 (10 наборов подключено).
Точный аудит по ссылкам в коде Пакета 6: 76 событий без ссылок, 76 файлов, 1,34 МБ; все 76
помечены `used = False` в калибровке Пакета 2. Оценка памяти в плане завышена: §8 — примерно
в семь раз, §2.7 — в десять.

### Уровни (`reports/levels.txt`)

Модель тракта 1.20.1 — та же, что в гейте Г5 и калибровке Пакета 2; на 212 событиях калибровки
она воспроизводит `t_heard_now` с расхождением не больше 0,09 дБ. Все проверки пройдены.

| событие | метрика | `volume` | дальность | цель | слышимо |
|---|---|---:|---:|---:|---:|
| `block.flesh_soft.break` | imp | 0,471 | 16 | −22,8 | −22,80 |
| `block.flesh_soft.place` | imp | 0,745 | 10 | −22,2 | −22,20 |
| `block.flesh_soft.step` | imp | — | 8 | −31,3 | −33,13 |
| `block.flesh_dense.break` | imp | 0,388 | 16 | −22,8 | −22,80 |
| `block.flesh_dense.place` | imp | 0,652 | 10 | −22,2 | −22,20 |
| `block.flesh_dense.step` | imp | — | 8 | −31,3 | −33,30 |
| `block.flesh_wet.break` | imp | 0,507 | 16 | −22,8 | −22,79 |
| `block.flesh_wet.place` | imp | 0,669 | 10 | −22,2 | −22,20 |
| `block.flesh_wet.step` | imp | — | 8 | −31,3 | −33,35 |
| `block.flesh_crunch.break` | imp | 0,362 | 16 | −22,8 | −22,80 |
| `block.flesh_crunch.place` | imp | 0,648 | 10 | −22,2 | −22,20 |
| `block.flesh_crunch.step` | imp | — | 8 | −31,3 | −34,15 |
| `hive.hunt_pulse` | rms | 0,288 | 16 | −34,4 / −40,4 | −34,39 / −40,42 |

Цель — `t_heard_target` события-эталона плюс запас: разрыв −3 дБ (`hive.block_break`), постановка
−2 дБ (`hive.block_place`), шаг 0 дБ (`flesh_block_step`). У событий шага ключа `volume` нет:
громкость шага в игре — `volume` типа × 0,15 (`Entity.playStepSound`), а `volume` типа в
`flesh()` равен 1,0. Запись `sounds.json` не может быть больше 1,00 (правило Пакета 5), поэтому
до цели роли не дотянуть — как и эталон `flesh_block_step`, который в игре стоит на −33,5 дБ.
Сам эталон на 2,24 дБ ниже цели роли: в Пакете 5 его файлы стали тише на 1,1 дБ, а дальность
16 → 8 дала ещё 1,0 дБ. Новые шаги отстоят от эталона на +0,41…−0,60 дБ; до цели роли им не
хватает 1,8…2,85 дБ (в пределах ±3 дБ, но хруст почти на границе). Поднять шаг до цели можно
было бы только через `volume` типа (1,24…1,39): тогда разрыв и постановка стали бы громче на
1,0…1,5 дБ и их пришлось бы компенсировать в `sounds.json`. Это решение Директора.

### Шов петли (`reports/loop_seam.txt`)

Девять длинных петель Пакета 4 побайтно те же. Две петли слоя охоты прошли гейт (методика
Пакета 4, допуски: «щелчок» ≤ 2,0, «пик» ≤ 2,0, «лок.» ≤ 8,0, шаг уровня и ВЧ на стыке не больше
максимума внутри файла):

| файл | щелчок | пик | лок. | шаг 30–120 Гц / макс. внутри | шаг 400–4000 Гц / макс. внутри | ВЧ / макс. файла |
|---|---:|---:|---:|---:|---:|---:|
| `hunt_pulse_01` | 1,13 | 0,78 | 1,26 | +3,2 / 5,1 | +0,8 / 5,6 | −1,3 / +11,9 |
| `hunt_pulse_02` | 1,39 | 1,25 | 5,21 | +4,5 / 4,9 | −2,7 / 3,3 | +1,6 / +13,0 |

Первая сборка слоя охоты гейт не прошла: «лок.» 51,23 и 9,66 при допуске 8,0, «пик» 7,74 при
допуске 2,0 (тот прогон в отчёты не попал). Причина: шум в рецепте фильтровался обычным
причинным фильтром, который стартует с нулевого состояния, поэтому начало кругового буфера не
совпадало с его продолжением. Исправлено в рецепте
(`03-sound/scripts/synth/recipes_p7.py`, `_circ`): шум и финальный ФНЧ фильтруются по кругу.
Файлы пересобраны; громкость в `sounds.json` не изменилась. У `hunt_pulse_02` «лок.» 5,21 —
скачок первой разности на стыке (≈ 0,008 полной шкалы, −42 дБFS) на первом отсчёте файла; в
исходнике до кодека шов гладкий («лок.» 1,1).

### Гейт Г5 (`reports/g5_recheck.txt`)

136 событий в игре, вне ±3 дБ — 0; 77 удалённых событий в гейт не входят. Уровень ни одного
события не изменился. В шапке отчёта «в игре 137» — это события калибровки с `used = True` до
чистки; `hive.block_place` из них удалён, в гейте остаётся 136. Самые большие отклонения те же,
что в Пакете 6: `entity.infected_witch.ambient`
−2,88, `block.hive_membrane.step` −2,86, `phantom_whisper` −2,85, `combat.flesh_hit_deep` −2,75,
`hive.ambient_close` −2,75, `hive.spawn_creeper_detonate` −2,73 дБ.

## Решения Звука (2026-12-03)

1. **Пакет 7 — «Дальнее» (план §8).** Слой охоты, четыре типа ткани блоков, чистка резерва.
   Приглушение за стенами не делалось.
2. **Триггер слоя охоты — сигнал с сервера** (выбор Директора): пакет `ClientboundHuntPulsePacket`,
   id 4, версия протокола 3 → 4. Срабатывает ровно тогда, когда у моба роя цель — игрок.
   Клиентский расчёт по движению мобов и откладывание слоя отклонены.
3. **Распределение 37 блоков по типам ткани — выбор Звука, с Директором не согласовано**
   (мягкая 12, плотная 9, мокрая 9, хруст 7). Меняется только `BLOCK_TYPES` в `p7_plan.py` и
   `p7_patch_code.py`.
4. **Высоты записей 0,94 / 1,0 / 1,06** у каждого события материалов — вариация одним файлом.
5. **Запасы ролей:** разрыв −3 дБ, постановка −2 дБ, шаг 0 дБ — как у событий-эталонов.
6. **У событий шага нет ключа `volume`** (см. «Уровни»): шаг играет `Entity.playStepSound` с
   громкостью `volume` типа × 0,15, а запись `sounds.json` не может быть больше 1,00 (правило
   Пакета 5). Шаги стоят рядом с текущим уровнем `flesh_block_step` в игре; поднять их до цели
   роли через `volume` типа — решение Директора (потребует пересчёта разрыва и постановки).
7. **Громкость слоя охоты 0,288** (в первой версии плана было 0,242): цель −34,4 дБ — слышимый
   уровень, а 0,242 давал −35,9 дБ, потому что считался без панорамы (−1,49 дБ).
8. **Чистка резерва — 77 событий** (76 без ссылок и `hive.block_place`). Файлы убраны из мода,
   в банке хаба остались.
9. **Субтитры:** добавлены 18 ключей (5 событий Пакета 6 остались без ключей + 13 новых),
   77 ключей удалённых событий убраны. Тексты — выбор Звука, с Директором не согласованы.
10. **Java-патч не компилировался** — в среде нет JDK. Проверено: 7 файлов разбираются без ошибок
    (tree-sitter), патч побайтово воспроизводится `03-sound/scripts/p7_patch_code.py` из Пакета 6,
    все константы `ModSounds` объявлены и используются, удалённых событий в дереве не осталось.
11. **Zip пакета в поставку не положен** — как в Пакетах 1–6: собирается одной командой и
    воспроизводится побайтово.
12. **Витрина и видео не пересобирались** (`03-sound/render/`, вне git): они показывают банк
    Пакета 4 и `sounds.json` Пакета 2.

## Как накатить (Интегратору)

1. **Пакет.** Патч кладётся поверх Пакета 6, внутренний `MANIFEST.txt` пересчитывается:

   ```bash
   python3 03-sound/transfer/4110_p7/scripts/apply_patch.py \
       --pkg project-4.11.0-p6.zip --allow-new \
       --expect-new 03-sound/transfer/4110_p7/diff/new_files.txt \
       --expect-changed 03-sound/transfer/4110_p7/diff/changed_files.txt \
       --expect-removed 03-sound/transfer/4110_p7/diff/removed_files.txt \
       --patch 03-sound/transfer/4110_p7/package_patch \
       --out project-4.11.0-p7.zip \
       --manifest-out project-4.11.0-p7.manifest.txt
   ```

   Ожидаемый вывод (пути перечислены полностью):

   ```
   OK: 2124 files, 9 replaced (src/generated/resources/assets/carnis/lang/en_us.json, src/generated/resources/assets/carnis/lang/ru_ru.json, src/main/java/com/carnis/mod/client/sound/HiveAmbientSoundHandler.java, src/main/java/com/carnis/mod/entity/ai/HiveSwarmCoordinator.java, src/main/java/com/carnis/mod/init/ModBlocks.java, src/main/java/com/carnis/mod/init/ModSounds.java, src/main/java/com/carnis/mod/network/ModMessages.java, src/main/java/com/carnis/mod/sound/CarnisSoundTypes.java, src/main/resources/assets/carnis/sounds.json), 6 added (src/main/java/com/carnis/mod/network/packet/ClientboundHuntPulsePacket.java, src/main/resources/assets/carnis/sounds/block/hive_block_break_04_wet.ogg, src/main/resources/assets/carnis/sounds/block/hive_block_place_04_crunch.ogg, src/main/resources/assets/carnis/sounds/flesh/flesh_block_step_04.ogg, src/main/resources/assets/carnis/sounds/hive/hunt_pulse_01.ogg, src/main/resources/assets/carnis/sounds/hive/hunt_pulse_02.ogg), 76 removed
       package  c0f314f31e3f4946c2b010e0679ddc68bfe3df66cee7690903ae08971fbd5120  33876184 bytes
       MANIFEST 4e0426f308dcd25301b0db2949e5a53ec5bf6a72173d629582d98f7c31052425
   ```

   Пакет: 33 876 184 Б, sha256
   `c0f314f31e3f4946c2b010e0679ddc68bfe3df66cee7690903ae08971fbd5120`; внешний манифест
   (`project-4.11.0-p7.manifest.txt`, 2124 строки, sha256
   `fbf8e361a7cd66ced0cd6832ad7ee1fe71e6cc2836186da1559e7e2174800482`) лежит здесь для сверки.
   Скрипт отказывается накладывать патч с любым файлом, кроме `sounds.json`, `.java` внутри
   `src/main/java/` (замена и новые), `.ogg` внутри `assets/carnis/sounds/` (только новые) и
   `.json` внутри `src/generated/resources/assets/carnis/lang/`; `--allow-new` обязателен,
   `--expect-new`, `--expect-changed` и `--expect-removed` сверяют наборы. Удаление файлов —
   новое по сравнению с Пакетами 5–6.

2. **Банк.** Оверлей на банк того релиза, куда входит Пакет 6 (после оверлеев Пакетов 0, 1, 3,
   4, 5 и 6):

   ```bash
   python3 03-sound/transfer/4110_p7/scripts/apply_bank_overlay.py --bank 03-sound --dry-run
   python3 03-sound/transfer/4110_p7/scripts/apply_bank_overlay.py --bank 03-sound
   ```

   Ожидаемый вывод в раскладке тега: `OK: добавлено файлов 5 (sounds); строк манифестов
   добавлено 10, обновлено 0; манифесты: SHA256SUMS_all.txt, MANIFEST_canon_144.txt,
   SHA256SUMS_wave22.txt, SHA256SUMS.txt, MANIFEST_ogg.txt`. В раскладке канона шины — то же
   без `MANIFEST_canon_144.txt` (его там нет). Новые файлы кладутся в `sounds/` в обеих
   раскладках; файлы Пакета 6 не трогаются. Файлы резерва из банка не удаляются.

   Скрипт не идемпотентен: повторный запуск на наложенном банке даёт код 1 (файл уже есть в
   банке), ничего не пишется. `masters/` и `baseline_master.json` скрипт не трогает.

3. **Приёмка.** `bash scripts/run_gates.sh <tools_repo> <p6_dir> <p7_dir> <p6_manifest>
   <delivery_dir> <out_dir> [<bank_dir> [<zip>]]` (аргументы описаны в шапке скрипта).
   Проверки, которым нужны банк Пакета 7 и калибровка Пакета 2, запускаются отдельно (пути
   стенда; у Интегратора вместо `/tmp/work/p7_tree` — распакованный Пакет 7):

   ```bash
   cd 03-sound/transfer/4110_p7
   export PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs
   python3 scripts/g5_recheck.py --calib ../4110_p2/reports/calibration_after/heard_events.tsv \
       --bank /tmp/work/p7_tree/src/main/resources/assets/carnis \
       --prev-bank /tmp/work/p7_ref/src/main/resources/assets/carnis --report reports/g5_recheck.txt
   python3 scripts/levels.py --bank /tmp/work/p7_tree/src/main/resources/assets/carnis \
       --calib ../4110_p2/reports/calibration_after/heard_events.tsv --check --report reports/levels.txt
   python3 scripts/loop_seam_report.py \
       --old /tmp/work/p7_ref/src/main/resources/assets/carnis/sounds \
       --new /tmp/work/p7_tree/src/main/resources/assets/carnis/sounds --report reports/loop_seam.txt
   ```

   `levels.py --check` пересчитывает громкости `p7_plan` по файлам и сверяет с таблицей.
   `g5_recheck.py` прибавляет к отклонению калибровки Пакета 2 (`t_delta_final`) изменение
   метрики файлов, громкости и дальности относительно прежнего банка; удалённые события
   помечаются и в гейт не входят.

## Гейты

| гейт | Пакет 7 | что значит |
|---|---|---|
| `bank_peak_audit.py` (пакет) | **0** | 283 файла, пики ≤ −1,00 dBFS, запас ≥ 0,20 дБ (худший −2,53; худший из новых −5,80) |
| `verify_patch.py` | **0** | 40 проверок: состав (5), Java (13), `sounds.json` (7), звук (5), оверлей (1), манифест (3), lang (3), дерево (3) |
| `sound_orphans.py` (собранный zip) | **0** | сирот 0, ссылок в пустоту 0 |
| `sound_check.py` (канон шины) | **0** | 373 файла; `SHA256SUMS_all`, `MANIFEST_ogg`, `SHA256SUMS_wave22` сходятся |
| `timbre_check.py` (T-3106, эмбиент) | **0** | 9 петель и стингер: 10 файлов в приёмке (в Пакете 7 не менялись) |
| цепочка оверлеев (`reports/overlay_apply_test.txt`) | **0** | релиз → Пакет 0 → 1 → 3 → 4 → 5 → 6 → 7; 283 файла пакета совпадают с банком, 76 файлов резерва остались в банке |
| негативные тесты оверлея | 1 (ожидаемо) | файл уже есть в банке → код 1, ничего не записано; повторный запуск → код 1 |
| Г5 (`g5_recheck.py`) | **0** | 136 событий в игре, вне ±3 дБ — 0 |
| уровни (`levels.py --check`) | **0** | модель против калибровки, 13 новых событий, шаги, слой охоты |
| шов петель (`loop_seam_report.py`) | **0** | 9 длинных петель побайтно те же; 2 петли слоя охоты прошли |
| воспроизводимость (`reports/repro.txt`) | **0** | повторная сборка 5 файлов совпала с поставкой, пакетом и банком |
| javac по дереву Java (`reports/java_check_p7.md`) | **0** | этап 1: 6829 файлов classpath, 0 ошибок; этап 2: 457 файлов мода, 0 ошибок; проба `ZzzProbe` — 3 ожидаемые ошибки; P6 — 0 |
| `sound_check.py` (банк в раскладке тега после оверлея) | 1 | 30 ошибок: 15 предсуществующих строк без файла в двух манифестах |
| `check_baseline_master.py` (банк после оверлея) | 2 | 147 устаревших записей; столько же до оверлея Пакета 7 |

Новых провалов у Пакета 7 нет. Сырые выводы — `reports/gate_*.txt`. Цепочка оверлеев прогнана
скриптом стенда `.work/synth/overlay_chain_test_p7.py` (в поставку не входит): он копирует
`03-sound/` тега, накладывает оверлеи Пакетов 0, 1, 3, 4, 5 и 6, затем Пакета 7; отдельно —
раскладка канона шины из коммита `2dc0fe0` и два негативных теста.

## Красные гейты — почему

1. **`sound_check.py` на банке в раскладке тега (код 1, 30 ошибок).** 15 строк без файла
   (архивные варианты и `nervous_twitch`) в `SHA256SUMS_all.txt` и `MANIFEST_ogg.txt` —
   предсуществующие, оверлей их не трогает. На каноне шины таких строк нет (0 ошибок).
2. **`check_baseline_master.py` (код 2).** Пакет 7 не обновляет `baseline_master.json`: файлы
   собраны синтезом, мастеров нет. Число устаревших записей то же, что до оверлея Пакета 7 (147).
3. **Гейты по коду и `sounds.json` не повторялись.** `sounds.json` изменился сильно (77 событий
   удалено, 13 добавлено), поэтому гейты по коду и спекам громкостей надо прогнать заново.
   В этой среде их нет (`sounds_json_semantic`, `sounds_coverage_check`, `volume_effective_check`,
   `volume_double_check`, `sound_report_all`, `manifest_canon_test`, `infected_sound_audit`,
   `crest_master`), поэтому их результат на Пакете 7 не известен. Спека громкостей Пакета 2 и
   allowlist сирот описывают прежний состав: сирот в Пакете 7 нет (`sound_orphans.py` — 0);
   75 строк allowlist (`INFECTED_*`) убраны вместе с событиями — их надо снять, иначе чекер
   напечатает их как устаревшие.

## Что важно знать (не переоткрывать заново)

- **Версия протокола сети 3 → 4.** Клиент и сервер должны быть одной версии мода: со старой
  версией соединение не установится. Это цена серверного сигнала.
- **Распределение блоков по типам и тексты субтитров не согласованы** (решения, п. 3 и 9).
- **Файлы резерва остались в банке хаба** (76 файлов, 1,34 МБ): банк шины их по-прежнему
  описывает, в пакет они не входят. Если Директор захочет убрать их и из хаба, это отдельная
  правка `03-sound/sounds` и манифестов.
- **Событие `flesh_block_step` осталось** — его играет `InfectedSkeletonEntity`; события
  `hive.block_break` и `block.hive_membrane.*` тоже на месте.
- **Сервер хранит окно погони в `player.getPersistentData()`**: четыре ключа — `carnis:hunt_dim`,
  `carnis:hunt_until`, `carnis:hunt_nearest`, `carnis:hunt_sent_at` (по образцу `carnis:frenzy_*`).
- **Шаги на 1,8…2,85 дБ тише цели роли** (решение, п. 6): это уровень текущего
  `flesh_block_step` в игре, а не ошибка расчёта; как поднять их до цели — в разделе «Уровни».
- **Из Пакета 6 остаётся в силе:** `phantom_whisper` на границе допуска Г5 (−2,85 дБ);
  `baseline_master.json` устарел для всего банка. Подробности — в `../4110_p6/README.md`.

## Что не проверено

- В игре пакет не запускался. Дерево Java скомпилировано настоящим javac (teavm-javac) против
  «шапочных» заглушек зависимостей — 0 ошибок на 457 файлах (`reports/java_check_p7.md`); это
  проверка сигнатур и типов, а не поведения. Момент срабатывания слоя охоты, затухание,
  громкость по расстоянию и сетевой обмен в игре не проверялись; миксины, рефмапы и сборка
  ForgeGradle — тоже.
- Звук оценён по метрикам (BS.1770, спектральные признаки, модель тракта 1.20.1), не на слух.
- Гейты, которых нет в этой среде, не запускались (см. «Красные гейты», п. 3).
- Перегруз «толпы» и сцен (`p5_stack.py`) на Пакете 7 не пересчитывался: банк прежних событий
  не менялся, а новые события одиночные.

## Структура

| путь | что |
|---|---|
| `package_patch/` | 6 файлов Java, 1 новый файл Java, `sounds.json`, 2 файла lang и 5 `.ogg` в раскладке пакета |
| `diff/` | `sounds.json.diff`, 6 `*.java.diff`, `ClientboundHuntPulsePacket.java.diff`, `en_us.json.diff`, `ru_ru.json.diff` — unified diff; `changed_files.txt` — 9 заменяемых файлов; `new_files.tsv` — 5 строк «событие, исходный файл, новый файл, sha256, размер»; `new_files.txt` — список новых файлов для `apply_patch.py`; `removed_files.tsv` — 76 строк «событие, файл, sha256, размер»; `removed_files.txt` — список удаляемых файлов |
| `bank_overlay/` | 5 `.ogg` для банка и `overlay.json` |
| `project-4.11.0-p7.manifest.txt` | внешний манифест собранного пакета (2124 строки) |
| `scripts/` | `apply_patch.py`, `apply_bank_overlay.py`, `make_overlay_manifest.py`, `make_sounds_json.py`, `p7_plan.py`, `verify_patch.py`, `levels.py`, `g5_recheck.py`, `loop_seam_report.py`, `run_gates.sh` |
| `reports/gate_*.txt` | гейты: пик банка, проверка патча, сироты, манифесты банка, тембр эмбиента |
| `reports/verify_patch.txt` | разбор проверки патча по разделам A–H |
| `reports/levels.txt` | модель против калибровки, уровни новых событий, шаги, слой охоты |
| `reports/g5_recheck.txt` | гейт Г5 на банке Пакета 7 |
| `reports/loop_seam.txt` | шов девяти длинных петель и двух петель слоя охоты |
| `reports/repro.txt` | воспроизводимость сборки 5 файлов |
| `reports/build_report.json` | паспорт сборки: длительность, LUFS-M, пик, истинный пик по каждому файлу |
| `reports/overlay_apply_test.txt` | цепочка оверлеев и негативные тесты |
| `reports/java_check_p7.md` | проверка дерева Java настоящим javac: итог, автоправки шапочек, пробелы SDK, ограничения |
| `reports/java_check_*.json`, `reports/java_check_*.txt` | сырые выводы: этапы 1 и 2 для P7 и P6, проба, журналы прогонов, автоправки |
| `reports/ZzzProbe.java` | файл с тремя намеренными ошибками для пробы |
| `SHA256SUMS_4110_p7.txt` | sha256 всех файлов поставки |
