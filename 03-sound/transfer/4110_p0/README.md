# Пакет 0 для Carnis 4.11.0 — санитария звука

Дата передачи: 2026-12-03 · Автор: Звук · Ветка: `arena/de4498be-carnis-hub`
(от `main` `4bc8e17`) · Эталон: тег `v4.11.0` (`1f7fcaf`),
`01-coder/4.11.0/project-4.11.0-clean.zip` (33 599 708 Б, sha256 `fe03485d…c8314`).

Передача: Директор → Интегратор. Пакет и канонический банк не изменены — в этой папке
лежит всё, что нужно накатить, и отчёты прогонов.

## Что сделано

Пять файлов пакета, ничего кроме них:

| файл | правка | было → стало |
|---|---|---|
| `src/main/java/com/carnis/mod/init/ModSounds.java` | +104 константы `INFECTED_*` (26 мобов × 4 роли), −`FLESH_AMALGAM_AMBIENT` | 110 → 213 констант, diff +210/−2 |
| `src/main/resources/assets/carnis/sounds.json` | −событие `flesh_amalgam_ambient` | 214 → 213 событий, diff +0/−11 |
| `src/generated/resources/assets/carnis/lang/en_us.json` | +104 ключа субтитров, −9 сирот | 633 → 728 ключей, diff +104/−9 |
| `src/generated/resources/assets/carnis/lang/ru_ru.json` | то же | 633 → 728 ключей, diff +104/−9 |
| `src/main/resources/assets/carnis/sounds/entity/incubation_cyst_ambient_01.ogg` | краевая правка шва | шов 4,32 → 0,10 дБ, 32 621 → 32 376 Б |

**104 события.** В 4.11.0 в `sounds.json` и банке есть 132 события `entity.infected_*`,
но констант и субтитров у них не было: 28 событий 7 существующих сетов
(`enderman`, `slime`, `vindicator`, `pillager`, `witch`, `evoker`, `ravager`) и 104
события 26 мобов без сущностей. Зарегистрированы 104: `blaze`, `bogged`, `breeze`,
`cave_spider`, `creaking`, `drowned`, `elder_guardian`, `endermite`, `ghast`, `guardian`,
`hoglin`, `husk`, `illusioner`, `magma_cube`, `phantom`, `piglin`, `piglin_brute`,
`shulker`, `silverfish`, `stray`, `vex`, `warden`, `wither`, `wither_skeleton`, `zoglin`,
`zombie_villager` — по четыре роли (`ambient`, `attack`, `hurt`, `death`). Шаблон
субтитров: en «<Моб>: Idle / Attacks / Hurt / Dies», ru «<Моб>: урчит / атакует /
получает урон / погибает».

**9 удалённых ключей.** Восемь пар сирот, где ключ назывался иначе, чем событие
(`amalgam_shuffle`↔`hive_amalgam_shuffle`, `amalgam_slam`↔`hive_amalgam_slam`,
`hive_spawn_skeleton_{whip,blade,bonecrack}`↔`spawn_skeleton_*`,
`spawn_creeper_{sac,crawl,detonate}`↔`hive_spawn_creeper_*`), и ключ удалённого
события `flesh_amalgam_ambient`. `carnis.subtitle.flamethrower_fire` и
`carnis.research_journal.subtitle` (Patchouli) сохранены.

## Решения Звука (2026-12-03)

Директор: циста — «как будет лучше всего»; `flamethrower_fire` — оставить;
`flesh_amalgam_ambient` — удалить; allowlist и остальное — на Звуке.

1. **Циста — краевая правка, `stream` не трогаем.** Канонический `loopfix.py` к файлу
   неприменим: он поворачивает тело на 0,400 с и переуровнивает его (corr на нулевом
   лаге −0,04, Δcrest 0,87 дБ при допуске 0,37 дБ) — это уже другой звук. Краевая правка
   (`cyst_edge_fix.py`, ramp 0,40 с) сводит шов к 0,10 дБ и тела не касается: corr 0,999463,
   Δcrest 0,044 дБ, пик −9,47 dBFS. `stream: true` оставлен: это семантика события, а не
   дефект файла; в коде циста играется раз в 100 тиков (`IncubationCystBlock.java:49`).
   Смена на `false` — решение по коду, и она дала бы вторую дельту вне S17; готовый
   diff лежит в `alternatives/STREAM_FALSE.diff`.
   **Поправка (2026-12-03, по исходнику 1.20.1).** Прежняя формулировка «`stream: true`
   ограничивает число одновременных экземпляров четырьмя» неверна. `Library.init`
   направляет потоковые звуки в общий пул STREAMING размером
   `clamp(floor(sqrt(ALC_MONO_SOURCES)), 2, 8)` (на OpenAL Soft 1.23.1 по умолчанию
   256 моно-источников → 8 потоковых и 248 статических каналов). Пул общий на все
   `stream`-события банка; когда он занят, новый звук не играется (`acquireChannel`
   возвращает `null`). Не-петлевой поток конечен: канал освобождается по
   `Channel.stopped()`. Следствие для решения: `stream: true` не «ограничивает
   наложение цист», а делает их конкурентами за 8 общих каналов (см. «Что важно
   знать»).
2. **`flamethrower_fire` оставлен** как задел по allowlist (Z-26/T-3190). Удаление
   события сделало бы файл `entity/flamethrower_fire.ogg` сиротой, а банк — не равным
   пакету. Diff на удаление — `alternatives/FLAMETHROWER_FIRE_remove.diff` (не применять
   без решения по файлу).
3. **`flesh_amalgam_ambient` удалён** как событие, константа и ключ. Файл
   `entity/flesh_amalgam_ambient.ogg` остался: его играет `hive.amalgam_breath`
   с volume 0.25. Это единственная дельта `sounds.json` против 4.11.0.
4. **Allowlist пополнен 104 строками** `INFECTED_*` — `allowlist/sound_orphans_allowlist.md`
   (полный файл) и `.diff` к версии тега. Без них `sound_orphans` даёт код 3.

## Как накатить (Интегратору)

1. **Пакет.** Патч кладётся поверх `src/` пакета, а внутренний `MANIFEST.txt`
   пересчитывается — оба шага делает один скрипт:

   ```bash
   python3 scripts/apply_patch.py \
       --pkg 01-coder/4.11.0/project-4.11.0-clean.zip \
       --patch package_patch \
       --out project-4.11.0-p0.zip \
       --manifest-out project-4.11.0-p0.manifest.txt
   ```

   Ожидаемый вывод: `OK: 2115 files, 5 replaced`. Пакет: 33 602 474 Б, sha256
   `39a2b8a9b91d18659b38f8a788c534187bd00733f037fe8367e377bf4c896583`; изменены 5 файлов
   и `MANIFEST.txt`, состав и метаданные записей не тронуты. Внешний манифест
   (`project-4.11.0-p0.manifest.txt`, sha256 `863734c8…4453`) лежит здесь для сверки.
   Сборка воспроизводится побайтово (`reports/reproducibility.txt`).

2. **Allowlist.** Скопировать `allowlist/sound_orphans_allowlist.md` в
   `00-board/reports/sound_orphans_allowlist.md` ветки релиза.

3. **Банк.** Канон `03-sound/sounds/` не тронут (правило 1 шины). Чтобы банк сошёлся с
   пакетом побайтово, наложить оверлей на банк того релиза, куда входит Пакет 0:
   `python3 scripts/apply_bank_overlay.py --bank 03-sound --dry-run`, затем без
   `--dry-run`. Подробности — `reports/bank_overlay.md`.

4. **Приёмка.** Прогнать гейты из таблицы ниже.

## Гейты

| гейт | 4.11.0 | Пакет 0 |
|---|---|---|
| `sound_orphans.py` (с новым allowlist) | 0 | **0** — сирот 0, ссылок в пустоту 0, недостижимых 0 |
| `sound_orphans.py --no-allowlist` | — | 3 — 105 недостижимых (так и должно быть) |
| `sounds_json_semantic.py` против 3.7.2 | 2 (132) | 2 (133) — 132 предсуществующих + удаление `flesh_amalgam_ambient` |
| `sounds_json_semantic.py --prev` 4.11.0 | — | 2 (1) — только удаление `flesh_amalgam_ambient` |
| `sounds_coverage_check.py` | — | 0 — 213 событий, 276 файлов, 276 ссылок |
| `crest_master.py` | 0 (152 файла) | 0 (153 файла) — циста: Δcrest 0,044 дБ при допуске 0,371 дБ |
| `bank_peak_audit.py` | 0 | 0 |
| `manifest_canon_test.py` (банк) | 0 | 0 |
| `infected_sound_audit.py` (`sounds_380`) | 0 | 0 |
| `volume_effective_check.py` | 3 | 3 — вывод до и после идентичен |
| `sound_report_all.py` | 3 | 3 — вывод до и после идентичен |
| `sound_check.py` (банк тега) | 1 (120 ошибок) | — предсуществующее, пакет его не касается |
| `verify_patch.py` | — | 0 — 38 проверок |

Новых провалов у Пакета 0 нет. Разбор — `reports/gates_summary.md`, сырые выводы —
`reports/gate_*.txt`.

## Что важно знать (не переоткрывать заново)

- **Циста.** `loop_seams.py` считает исходный файл петлёй с разрывом 4,32 дБ; после
  правки — «шов чист». В коде петли нет, но файл теперь безопасен и как one-shot, и как
  петля. Сравнение трёх вариантов — `reports/cyst_compare.txt`.
- **Пул потоковых каналов — 8 на всё.** `stream: true` стоит у 10 событий банка
  (`hive.ambient` и 4 зональных, `hive.ambient_close`, `heartbeat_loop`,
  `item.purifier.loop`, `block.synapse_node.pulse`, `entity.incubation_cyst.ambient`).
  Все они делят 8 каналов STREAMING; занятый пул не ставит звук в очередь, а молча
  пропускает его. Самый тяжёлый — `item.purifier.loop`: `BioPurifierItem.java:89`
  перезапускает файл (2,89 с) каждые 10 тиков, то есть до 6 копий сразу. Плюс
  кроссфейд зональных подложек держит два потока 2 с. Это риск не Пакета 0 (он
  `stream`-флаги не менял), но решение «оставить `stream: true` у цисты» стоит
  пересмотреть вместе с кодом: у коротких one-shot статический пул (248 каналов)
  надёжнее.
- **104 события не звучат.** Сущностей в 4.11.0 нет, а `bogged`, `breeze`, `creaking`
  не существуют в MC 1.20.1 — вызовов у них не появится без новой версии игры. Это
  задел: когда появится вызов, строку allowlist надо снять.
- **Новый allowlist на старом пакете.** На необновлённом 4.11.0 он печатает 104
  устаревшие строки; проверку это не валит (код 0).
- **S17 против 3.7.2 красный и на самом 4.11.0:** белый список S131 покрывает только
  8 префиксов вариантов 3.8.1, которых в 4.11.0 нет. Это устаревший эталон, не дефект
  Пакета 0.
- **`sound_check.py` банка тега красный** (120 ошибок): `SHA256SUMS_all.txt` и
  `MANIFEST_ogg.txt` отстают от банка. К Пакету 0 не относится.
- **`volume_effective_check` и `sound_report_all` дают код 3** до и после Пакета 0 с
  одинаковым выводом: `hive.spawn_idle` через непроверенный call-site
  (`Wave2Sounds.java:36`), двойное применение громкости, план правки канона.

## Что не проверено

- `javac`/Gradle в среде нет, в игре пакет не запускался. Синтаксис `ModSounds.java`
  проверен парсером (`scripts/java_syntax_check.py`): 213 констант, 213 уникальных
  ключей, методы на месте.
- Правка цисты оценена по метрикам, не на слух.

## Структура

| путь | что |
|---|---|
| `package_patch/` | 5 файлов патча в раскладке пакета |
| `diff/` | unified diff каждого текстового файла против 4.11.0 |
| `allowlist/` | обновлённый `sound_orphans_allowlist.md` и diff к версии тега |
| `bank_overlay/` | исправленная циста для банка |
| `project-4.11.0-p0.manifest.txt` | внешний манифест собранного пакета |
| `scripts/` | `cyst_edge_fix.py`, `build_patch.py`, `verify_patch.py`, `apply_patch.py`, `apply_bank_overlay.py`, `cyst_compare.py`, `run_crest_master.py`, `java_syntax_check.py` |
| `reports/` | гейты, сборка, воспроизводимость, сравнение цисты, оверлей банка |
| `alternatives/` | отклонённый `loopfix`-вариант цисты и два diff'а на случай другого решения |

Сам zip пакета (33,6 МБ) в поставку не положен: он собирается одной командой (шаг 1) и
воспроизводится побайтово.

## Дальше

Пакеты 1–4 (звук для сущностей и блоков 3.7.3 → 4.11.0) — после Пакета 0.
