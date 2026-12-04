# Пакет 2 для Carnis 4.11.0 — «Голоса»

Дата передачи: 2026-12-04 · Автор: Звук · Ветка: `arena/de4498be-carnis-hub`
(от `main` `4bc8e17`) · Эталон: тег `v4.11.0` (`1f7fcaf`); пакет собирается поверх
Пакета 1 (`project-4.11.0-p1.zip`, sha256 `75e877ce…8334`).

Передача: Директор → Интегратор. Пакет и канонический банк не изменены — в этой папке
лежит всё, что нужно накатить, и отчёты прогонов. Метки `# date:` в отчётах гейтов —
часы стенда (UTC).

## Что сделано

12 файлов пакета, ничего кроме них. Звуковых файлов — ноль: 276 `.ogg` пакета побайтово
равны Пакету 1 (`reports/gate_verify_patch.txt`, раздел A).

| файл | правка | было → стало |
|---|---|---|
| `src/main/java/com/carnis/mod/entity/HiveVoices.java` | новый: перечисление «существо → четыре роли» | 50 строк |
| `…/entity/InfectedSpiderEntity.java` | голос обычного паука → набор `infected_cave_spider` | diff +16/−0 |
| `…/entity/BiomassMaggotEntity.java` | человеческий «ох» → `infected_silverfish` | diff +7/−0 |
| `…/entity/BroodLarvaEntity.java` | человеческий «ох» → `infected_endermite` | diff +7/−0 |
| `…/entity/ParasiticTendrilEntity.java` | человеческий «ох» → `infected_magma_cube` (хурт, смерть) | diff +6/−0 |
| `…/entity/HiveSentinelEntity.java` | общий шёпот → `infected_vex` (покой, хурт, смерть) | diff +7/−2 |
| `…/entity/CerebralNexusEntity.java` | тишина → `infected_warden` | diff +6/−0 |
| `…/entity/InfectedZombieEntity.java` | голос детёныша → `infected_husk` (все четыре роли); свой хурт при любом здоровье | diff +24/−3 |
| `…/entity/InfectedCreeperEntity.java` | голос детёныша → `infected_creaking` | diff +3/−3 |
| `…/entity/CarnisSkystalkerEntity.java` | голос детёныша → `infected_phantom` (хурт, смерть) | diff +2/−2 |
| `…/entity/InfectedSkeletonEntity.java` | голос детёныша → `infected_stray` (покой, хурт, смерть); свой хурт при любом здоровье | diff +14/−3 |
| `src/main/resources/assets/carnis/sounds.json` | 11 записей `volume` в 11 событиях | 213 событий, 276 записей; diff 11 строк |

Голос детёныша (`hive.spawn_*`) остаётся у флешборна — это существо самого Улья.

### Голоса: 29 событий у десяти существ

| существо | строка `HiveVoices` | набор | роли |
|---|---|---|---|
| Инфицированный паук | `INFECTED_SPIDER` | `infected_cave_spider` | покой, хурт, смерть |
| Опарыш | `MAGGOT` | `infected_silverfish` | покой, хурт, смерть |
| Личинка | `LARVA` | `infected_endermite` | покой, хурт, смерть |
| Тендрил | `TENDRIL` | `infected_magma_cube` | хурт, смерть |
| Сторож | `SENTINEL` | `infected_vex` | покой, хурт, смерть |
| Церебральный нексус | `NEXUS` | `infected_warden` | покой, хурт, смерть |
| Инфицированный зомби | `INFECTED_ZOMBIE` | `infected_husk` | покой, атака, хурт, смерть |
| Инфицированный крипер | `INFECTED_CREEPER` | `infected_creaking` | покой, хурт, смерть |
| Скайсталкер | `SKYSTALKER` | `infected_phantom` | хурт, смерть |
| Инфицированный скелет | `INFECTED_SKELETON` | `infected_stray` | покой, хурт, смерть |

Константы `ModSounds` и субтитры для всех сорока событий этих наборов зарегистрированы
ещё Пакетом 0 — в Пакете 2 их не добавлялось. В заделе остались 11 ролей: атака
(у девяти существ — у них нет своего звука атаки) и покой у тендрила и скайсталкера.
Они по-прежнему в allowlist, но с другой причиной (см. «Решения», п. 1).

### Громкость: `sounds.json`

11 записей `volume`, все вниз; остальные 18 подключённых событий не тронуты — они уже
были в допуске. Ни одна запись не стала больше 1,0.

| событие | было | стало | событие | было | стало |
|---|---:|---:|---|---:|---:|
| `infected_cave_spider.hurt` | 1,0 | 0,516 | `infected_vex.death` | 1,0 | 0,537 |
| `infected_cave_spider.death` | 1,0 | 0,385 | `infected_husk.hurt` | 1,0 | 0,62 |
| `infected_magma_cube.hurt` | 1,0 | 0,472 | `infected_husk.death` | 1,0 | 0,512 |
| `infected_magma_cube.death` | 1,0 | 0,436 | `infected_phantom.hurt` | 1,0 | 0,678 |
| `infected_vex.ambient` | 0,8 | 0,294 | `infected_stray.ambient` | 0,8 | 0,279 |
| `infected_vex.hurt` | 1,0 | 0,439 | | | |

- **Г5** (слышимое против цели, допуск ±3 дБ): 137 событий в игре, вне допуска 0. У голосов
  худшее отклонение 2,68 дБ (`infected_silverfish.death`).
- **Пик одиночного голоса** — от −9,00 до −0,70 dBTP; ни один из 29 не выше 0 dBTP
  (худший `infected_stray.hurt`).
- Множитель в коде у всех 29 событий равен 1,0 — геттер или `playSound(…, 1.0F, 1.0F)`.
  Гейт `volume_effective_check` такого маршрута (`HiveVoices.ИМЯ.роль()`) не знает, поэтому
  эти 11 событий в спеку не вошли; их проверяет `scripts/p2_volume_check.py`.

### Код

- `HiveVoices` — перечисление, 10 строк, у каждой четыре поля `RegistryObject<SoundEvent>`
  и методы `ambient()`, `attack()`, `hurt()`, `death()`. Роль, которой у существа нет,
  возвращает `null` (Minecraft тогда не играет ничего).
- **Зомби и скелет** переопределяют `playHurtSound`: критический звук флешборна
  (`HiveEntity.playHurtSound`, Пакет 1) их собственный хурт больше не подменяет.
- **Сторож**: шёпот `phantom_whisper` в `tickIdle` заменён на `HiveVoices.SENTINEL.ambient()`.
  `phantom_whisper` остаётся использованным в шести других местах (галлюцинация, скайсталкер,
  рой, провокация сторожа), сиротой не стал.
- **Скелет**: `tickIdleBoneRattle` играет `HiveVoices.INFECTED_SKELETON.ambient()`;
  `hive.spawn_skeleton_bonecrack` остаётся использованным (`InfectedSkeletonEntity.java:183`).
- **Смерть детёныша** (`hive.spawn_death`) скелет явным вызовом больше не играет; константа
  осталась в `HiveEntity` и в запасном наборе `Wave2Sounds`.

### Запас и сцены (Г7)

- `stack_p1.py` на Пакете 2: 29 банков, перегруз при k=2 — 0 (худший максимум −0,34 dBTP,
  `combat.dismember`).
- `stack_scenes.py`: 4 сцены, в режиме «по одному файлу каждого события» перегруза нет
  (худший максимум −0,40 dBTP).
- `stack_p2.py` (голоса и сцены с ними, 20000 розыгрышей): перегруз есть — 13 из 29 голосов
  в «толпе» k=2 и 15 из 20 сцен. Это ожидаемо и гейтом Пакета 2 не является — см. «Решения», п. 4.

## Решения Звука (2026-12-04)

1. **Подключено 29 событий, а не 35.** В плане §5 было «35 констант и 35 субтитров»; на деле
   и константы, и субтитры всех сорока событий этих наборов уже есть с Пакета 0, а
   подключить можно только то, что существо играет: у девяти существ нет своей атаки,
   у тендрила и скайсталкера — своего покоя. Оставшиеся 11 ролей — задел: строки allowlist
   не сняты, а переформулированы («набор подключён, но роль не используется»).
2. **Зомби и скелет играют свой хурт при любом здоровье.** Иначе критический звук
   флешборна (Пакет 1) подменял бы их новый голос на низком здоровье — то есть ровно там,
   где голос слышен чаще всего.
3. **`hive.spawn_death` уходит из спеки громкостей.** Явный вызов константы у скелета исчез,
   гейт `volume_effective_check` подтвердить множитель не может. Громкости события не
   менялись; отсутствие множителя в коде и совпадение громкостей с Пакетом 1 проверяет
   `scripts/p2_volume_check.py` (раздел 3).
4. **Перегруз «толпы» однофайловых голосов — не гейт Пакета 2.** Два одинаковых файла,
   прозвучавшие в пределах 0…50 мс, складываются в один пик: у 13 из 29 голосов сумма выше
   0 dBTP (худший `infected_stray.hurt`: медиана +2,08, максимум +5,37 dBTP). У 23 из 28
   однофайловых голосов заражённых, подключённых ещё Пакетом 1, то же самое; ванильные
   голоса хурта в том же измерении дают пик до +1,0 dBTP. Снижать громкость дальше нельзя:
   события уже сидят в допуске Г5, а запас под «толпу» съел бы слышимость. Снижать это
   должен Пакет 3 (варианты, вариация высоты, переуровень файлов), а не `volume` в
   `sounds.json`; полностью перегруз не снимается — гарантированный запас в 6 дБ по пику
   файла потребовал бы переуровня файлов. Поэтому `stack_p2.py` запускается с
   `--informational` (код 0), а числа записаны здесь и в плане.
5. **Банк не трогали.** Новых звуков нет, оверлея нет, мастера не менялись. Банковые гейты
   (`manifest_canon_test`, `sound_check`, `infected_sound_audit`) на этом же банке прогнаны
   в Пакете 1 и здесь не повторяются.
6. **Калибровка — на стенде «код Пакета 2 + звук Пакета 1».** Предложения громкостей
   снимались до применения (`reports/calibration_before/`), затем применены
   (`reports/sounds_changes.json`) и перепроверены на пакете (`reports/calibration_after/`).
   8 предложений вне наборов Пакета 2 (блоки Улья, `combat.*`, `hive.ambient_close`,
   `phantom_whisper`) не применялись — как и в Пакете 1.

## Как накатить (Интегратору)

1. **Пакет.** Патч кладётся поверх Пакета 1, внутренний `MANIFEST.txt` пересчитывается:

   ```bash
   python3 03-sound/transfer/4110_p2/scripts/apply_patch.py \
       --pkg project-4.11.0-p1.zip --allow-new \
       --patch 03-sound/transfer/4110_p2/package_patch \
       --out project-4.11.0-p2.zip \
       --manifest-out project-4.11.0-p2.manifest.txt
   ```

   Ожидаемый вывод: `OK: 2116 files, 11 replaced (…), 1 added (…/HiveVoices.java)`. Пакет:
   33 624 837 Б, sha256 `a45392076503db8627757db3fc6dd5556ae3b3752497b41991c833b664873b91`;
   заменены 11 файлов и `MANIFEST.txt`, добавлен один файл, состав и метаданные записей
   не тронуты. Внешний манифест (`project-4.11.0-p2.manifest.txt`, 2116 строк, sha256
   `aab918faaaa824d35ad94f9d4b24f3c6ccc1a89b04f213fbd67b53385c2530e4`) лежит здесь для
   сверки. Сборка воспроизводится побайтово: повторная сборка дала тот же sha.

   `--allow-new` — единственное отличие от `apply_patch.py` Пакета 0: Пакет 2 добавляет
   новый файл, и скрипт разрешает это только для `.java` внутри `src/main/java/`.

2. **Allowlist.** `00-board/reports/sound_orphans_allowlist.md` заменяется на
   `allowlist/sound_orphans_allowlist.md` (76 строк вместо 105; diff — `allowlist/*.diff`).
   Со старым allowlist гейт сирот не падает (код 0), но печатает 29 устаревших строк.

3. **Спека громкостей.** `spec/volume_spec_4110_p2.json` — новая спека для
   `volume_effective_check.py` (39 событий). Спека Пакета 1 с Пакетом 2 расходится
   (см. «Красные гейты»). `volume_double_check.py` читает спеку только по жёстко заданному
   пути `03-sound/spec/volume_spec_t3202.json` от каталога `tools`.

4. **Приёмка.** `bash scripts/run_gates.sh …` (10 аргументов, описаны в шапке скрипта).
   Отдельные проверки поставки — `scripts/verify_patch.py`, `scripts/p2_volume_check.py`,
   `scripts/p2_allowlist.py`, `scripts/make_volume_spec.py` (аргументы — в шапках).

## Гейты

| гейт | Пакет 2 | что значит |
|---|---|---|
| `sound_orphans.py` | **0** | сирот 0, ссылок в пустоту 0, недостижимых событий 0 (76 по allowlist) |
| `sounds_json_semantic.py` против Пакета 1 | **0** | 11 записей `volume`, больше ничего |
| `sounds_coverage_check.py` | **0** | zip против распакованного пакета: событий без файла 0, сирот 0 |
| `crest_master.py` | **0** | 178 файлов сверено с мастерами, провалов 0 |
| `bank_peak_audit.py` | **0** | пики ≤ −1,00 dBFS, запас ≥ 0,20 дБ (худший −1,20) |
| `volume_effective_check.py` (спека Пакета 2) | **0** | 39 из 39 |
| `sound_orphans` selftest | **0** | 9 тестов |
| `p2_volume_check.py` | **0** | 8 проверок: `sounds.json` против решения, маршрут `HiveVoices`, `hive.spawn_death`, состав Java |
| `verify_patch.py` | **0** | 16 проверок: состав, Java (воспроизведение патча), `sounds.json`, звук |
| `sound_orphans.py` на Пакете 1 с allowlist Пакета 2 | 3 | отрицательный контроль: ровно 29 недостижимых событий |
| `volume_effective_check.py` (спека Пакета 1) | 3 | `hive.spawn_death`: вызов константы у скелета не найден |
| `volume_effective_check.py` (спека Пакета 0) | 3 | 4 расхождения со старой спекой + непроверяемый `hive.spawn_idle` — как на Пакете 1 |
| `volume_double_check.py` (спека Пакета 2) | 2 | 1 событие — `entity.infected_enderman.ambient`, предсуществующее |
| `volume_double_check.py` (спека Пакета 0) | 2 | 8 событий — как на Пакете 1 |
| `sound_report_all.py` | 3 | «чисто 3, находок 2, не выполнено 2» — как на Пакетах 0 и 1 |

Новых провалов у Пакета 2 нет. Сырые выводы — `reports/gate_*.txt`.

## Красные гейты — почему

1. **`volume_effective_check.py` со спекой Пакета 1 (код 3).** В спеке Пакета 1 у
   `hive.spawn_death` записан call-site `InfectedSkeletonEntity.java`; в Пакете 2 скелет
   играет `HiveVoices.INFECTED_SKELETON.death()`, и гейт не находит вызов. Поэтому
   `hive.spawn_death` из спеки выведен, а спека пересобрана (`scripts/make_volume_spec.py`,
   отчёт `reports/volume_spec_p2.txt`).
2. **`volume_effective_check.py` со спекой Пакета 0 (код 3).** Те же 4 расхождения, что на
   Пакете 1 (`amalgam_smash`, `creeper_rupture`, `synapse_shock`, `hive.detail_membrane`),
   плюс предсуществующее: `hive.spawn_idle` — константа используется через непроверенный
   call-site (`Wave2Sounds.java:36`), заявление `no_code_multiplier` недоказуемо.
3. **`volume_double_check.py` (код 2).** `entity.infected_enderman.ambient`: код передаёт 1,2
   (`RiftTeleportGoal.java`), JSON 0,8 — предсуществующее, Пакет 2 его не трогал. Со старой
   спекой гейт, как и на Пакете 1, отмечает ещё 7 событий с множителем в коде. Единственное
   отличие вывода от Пакета 1 — счётчик событий с `volume` ≠ 1,0: 102 → 111.
4. **`sound_report_all.py` (код 3).** Сводка жёстко привязана к старой спеке; вывод
   побайтово тот же, что на Пакете 1 (кроме пути к пакету).
5. **`sound_orphans.py` на Пакете 1 с allowlist Пакета 2 (код 3).** Это отрицательный
   контроль, а не провал: 29 событий, снятых с allowlist, на Пакете 1 действительно
   недостижимы. С allowlist Пакета 2 на Пакете 2 — код 0.

## Что важно знать (не переоткрывать заново)

- **Гейты не видят маршрут `HiveVoices`.** `volume_effective_check.py` и
  `volume_double_check.py` разбирают только вызовы `playSound` / `playLocalSound` с именем
  константы `ModSounds` в аргументах. 11 событий с новой громкостью и `hive.spawn_death`
  в спеку не входят; их множитель (1,0) и громкости проверяет `scripts/p2_volume_check.py`.
- **В заделе по этим наборам осталось 11 ролей.** Снимать их строки из allowlist можно
  только когда существо начнёт играть эту роль.
- **Однофайловые голоса перегружают «толпу».** 13 из 29 при k=2, 15 из 20 сцен — см.
  «Решения», п. 4. Числа: `reports/p2_stack_voices.txt`, `reports/p2_stack.json`.
- **Из Пакета 1 остаётся незакрытым:** `hive.ambient_close` (нужна правка кода),
  `entity.infected_enderman.ambient` (1,2 в коде против 0,8 в JSON), перегруз при шести
  одновременных звуках одной сцены.
- **Красные гейты тега остаются красными:** `sound_check.py` банка, `sample_loudness.py`,
  план правки канона, `hive.spawn_idle` через `Wave2Sounds`.

## Что не проверено

- `javac`/Gradle в среде нет, в игре пакет не запускался. Синтаксис всех 11 файлов проверен
  парсером tree-sitter (0 ошибок); смысл правок — `scripts/verify_patch.py` (раздел B:
  патч побайтово воспроизводится скриптом `03-sound/scripts/p2_patch_code.py` из Пакета 1)
  и `scripts/p2_volume_check.py` (разделы 2–4). Импорты и отсутствие ссылок на удалённый
  `ModSounds` проверены чтением, не компилятором.
- Звук оценён по метрикам (BS.1770, модель малого динамика), не на слух.
- Перегруз в сценах посчитан по таблицам «услышанного» уровня калибровки, а не в игре.

## Структура

| путь | что |
|---|---|
| `package_patch/` | 12 файлов патча в раскладке пакета (11 Java, `sounds.json`) |
| `diff/` | unified diff 12 файлов против Пакета 1 |
| `spec/volume_spec_4110_p2.json` | спека громкостей Пакета 2 (39 событий) |
| `allowlist/` | обновлённый allowlist «задел» (76 строк) и diff к нему |
| `project-4.11.0-p2.manifest.txt` | внешний манифест собранного пакета (2116 строк) |
| `scripts/` | `apply_patch.py`, `make_volume_spec.py`, `p2_volume_check.py`, `p2_allowlist.py`, `verify_patch.py`, `run_gates.sh` |
| `reports/gate_*.txt` | 15 гейтов и отрицательных контролей |
| `reports/audit.txt` | разбор кода Пакета 2: 213 констант, 10 строк `HiveVoices`, 29 событий, 137 событий с call-sites |
| `reports/calibration_before/`, `reports/calibration_after/` | калибровка до и после применения громкостей: `final_tables.txt`, `heard_events.tsv`, `proposed_volumes.json` |
| `reports/sounds_changes.json` | 11 применённых записей `volume` |
| `reports/p2_stack_banks.txt`, `p2_stack_scenes.txt`, `p2_stack_voices.txt`, `p2_stack.json` | Г7 на Пакете 2 и отчёт по голосам |
| `reports/volume_spec_p2.txt` | что вошло в спеку и что не вошло |
| `SHA256SUMS_4110_p2.txt` | суммы всех файлов поставки |

Сам zip пакета (33,6 МБ) в поставку не положен: он собирается одной командой (шаг 1) и
воспроизводится побайтово. Скрипты, которыми получены код и громкости, лежат в хабе:
`03-sound/scripts/p2_patch_code.py`, `03-sound/scripts/p2_apply_volumes.py`,
`03-sound/calibration/scripts/stack_p2.py`.

## Дальше

Пакеты 3–4 по плану `03-sound/CARNIS_Sound_Plan.md` (§6–§7). Пакет 3 снимает «пулемёт»:
варианты и вариация высоты — в том числе у 29 голосов Пакета 2, которые сейчас состоят
из одного файла без вариации высоты; там же снижается перегруз «толпы» из «Решений», п. 4.
