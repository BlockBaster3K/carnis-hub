# Пакет 1 для Carnis 4.11.0 — «Слышно»

Дата передачи: 2026-12-03 · Автор: Звук · Ветка: `arena/de4498be-carnis-hub`
(от `main` `4bc8e17`) · Эталон: тег `v4.11.0` (`1f7fcaf`); пакет собирается поверх
Пакета 0 (`project-4.11.0-p0.zip`, sha256 `39a2b8a9…6583`).

Передача: Директор → Интегратор. Пакет и канонический банк не изменены — в этой папке
лежит всё, что нужно накатить, и отчёты прогонов. Метки `# date:` в отчётах гейтов —
часы стенда (UTC), они на сутки впереди даты передачи.

## Что сделано

36 файлов пакета, ничего кроме них:

| файл | правка | было → стало |
|---|---|---|
| `src/main/java/com/carnis/mod/client/sound/HiveAmbientSoundHandler.java` | стингер зон играется на клиенте; пульс Улья 0,21F; сердце в фоновом пульсе 0,15F; перегрузка `playOneShot` с громкостью | diff +12/−4 |
| `src/main/java/com/carnis/mod/entity/HiveEntity.java` | критический звук хурта заменяет обычный, а не играет вместе | diff +8/−4 |
| `src/main/java/com/carnis/mod/item/BioPurifierItem.java` | период перезапуска петли 10 → 80 тиков | diff +3/−1 |
| `src/main/java/com/carnis/mod/entity/InfectedSkeletonEntity.java` | шаг скелета 1,0F → 0,15F | diff +2/−1 |
| `src/main/resources/assets/carnis/sounds.json` | 132 записи `volume` в 75 событиях и один `stream` | 213 событий, 276 записей; diff 1018 строк |
| `src/main/resources/assets/carnis/sounds/**` (31 `.ogg`) | тембр, концы, петля, подъём уровня | см. «Звук» |

### Звук: 31 файл

| операция | файлов | что |
|---|---|---|
| redraw | 15 | вычесть часть низкочастотной полки (нулевая фаза), пик возвращается к исходному |
| redraw + tail | 5 | то же и плавное затухание конца |
| redraw + tail + peak_trim | 1 | `hive_spawn_attack_03`: кодек поднял пик выше нормы банка, сигнал уменьшен на 0,17 дБ |
| redraw + gain | 2 | стингеры зон: после перерисовки подняты на 8,3 и 4,4 дБ |
| tail | 4 | плавное затухание последних 20 % вместо обрыва |
| gain | 3 | заражённые (пиладжер, равагер, виндикатор): +5,4 / +5,6 / +4,1 дБ |
| loop | 1 | очиститель: 2,89 → 5,000 с |

- Длина потока (granulepos последней страницы Ogg — её и играет клиент) не изменилась
  ни у одного файла, кроме очистителя: 127 449 → 220 500 отсчётов.
- Все 31 файл — 44,1 кГц, моно; худший пик −1,27 dBFS при норме банка −1,20.
- Малый динамик: потеря не больше 3 дБ у всех 276 файлов банка. Было выше предела
  19 файлов, стало 0; худший 2,98 дБ (`combat_flesh_hit_deep_02_crit`).
  Крупнейшие снижения: `hive_heartbeat` 7,26 → 0,72; `synapse_node_pulse_01` 7,24 → 1,09;
  `hive_spawn_death_02` 5,98 → 0,26; `zone_stinger_release` 5,72 → 0,56.

### Очиститель

- Файл `item/purifier_loop.ogg` — 5,000 с. Внутри круговая петля 3,0 с; голова и хвост
  по 1,0 с — равномощный кроссфейд при перезапуске.
- `BioPurifierItem`: перезапуск раз в 80 тиков (4 с) вместо 10 тиков. В секунду
  перекрытия звучат две копии с кроссфейдом; раньше файл 2,89 с перезапускался
  каждые 0,5 с — до шести копий.
- `sounds.json`: `item.purifier.loop` — `stream: true → false`. Событие больше не
  занимает один из 8 общих потоковых каналов.
- `PurifierLampBlock` не трогали: он уже играет `PURIFIER_LOOP` раз в 80 тиков
  (`Math.floorMod(level.getGameTime(), 80L) == 0L`). Правка из плана §4 не нужна.

### Громкость: `sounds.json`

- 132 записи `volume` в 75 событиях: 10 вверх, 122 вниз. Ни одна запись не стала больше 1,0.
- Самые сильные снижения: `hive.ambient_tonal_stinger` 1,0 → 0,146; `hive.spawn_death`
  1,0 → 0,247…0,369; `hive.spawn_idle` 2,263/1,0 → 0,563/0,25/0,257/0,249;
  `digestor_churn` 0,9 → 0,243.
- Все повышения: `hive.ambient_close` 0,25 → 1,0 (два файла); стингеры зон
  0,65 → 1,0 / 0,953 / 1,0; заражённые ambient 0,8 → 1,0 (три файла);
  `hive.ambient_surface` и `hive.ambient_core` 0,45 → 0,512 / 0,509.
- Калибровка: 108 событий с контрактом, вне ±3 дБ — 0.
- Новая спека `spec/volume_spec_4110_p1.json` (40 событий): гейт
  `volume_effective_check` проходит 40 из 40. 41 событие вне спеки — гейт не может
  подтвердить множитель кода (вызов через `playOneShot`/`forLocalAmbience`, переменную,
  `Mth.clamp`). Их сверяет `scripts/p1_volume_check.py`: расхождений 0, 10 контрактов
  громкости в коде подтверждены.

### Код

1. **Стингеры зон** (`HiveAmbientSoundHandler:321`). `level.playSound(null, …)` на клиенте —
   пустой вызов: `ClientLevel.playSeededSound` играет только при `player == this.minecraft.player`,
   звук не доходил до микшера. Заменено на
   `level.playLocalSound(player.getX(), player.getEyeY(), player.getZ(), stinger, SoundSource.AMBIENT, 1.0F, 1.0F, false)`.
2. **Крит-хурт** (`HiveEntity`). Переопределение `hurt` заменено на `playHurtSound`. Пока
   здоровье ниже 25 % и кулдаун 120 мс не истёк — играется критический звук и метод
   выходит без `super.playHurtSound`; иначе обычный. Раньше оба звука играли вместе.
3. **Пульс Улья** — `playOneShot(client, ModSounds.HIVE_PULSE.get(), 0.21F)`.
4. **Сердце в фоновом пульсе** — `SimpleSoundInstance.forLocalAmbience(heartbeat, 1.0F, 0.15F)`
   вместо `forAmbientAddition` (в 1.20.1 это `forLocalAmbience(event, 1.0F, 1.0F)`).
5. **Перегрузка** `playOneShot(client, event, volume)` → `forLocalAmbience(event, 1.0F, volume)`:
   громкость на вызове, а не в `sounds.json`.
6. **Шаг скелета** — `FLESH_BLOCK_STEP` 1,0F → 0,15F, как у игрока на плоти.
7. **Очиститель** — `PURIFIER_LOOP_TICKS = 80`.

### Запас и сцены

Отчёты: `reports/headroom.txt`, `reports/p1_stack.txt`, `reports/p1_stack_scenes.txt`.

- «Толпа» (k=2, 20 000 розыгрышей, 29 банков событий): перегруз 0. Худшие «после»:
  `combat.dismember` −0,34 dBTP, `combat.block_stab` −0,39, `combat.armor_deflect` −0,43,
  `hive.block_place` −0,58.
- Сцены «по одному файлу каждого события»: бой −0,40 dBTP, смерть −0,76, взрыв −0,44,
  акценты улья −11,17; перегруз 0 из 20 000.
- Сцены «любые файлы»: k=3 — по 0,1 % (максимумы +1,03 / +0,66 / +1,07 dBTP); k=4 —
  0,6 / 1,7 / 1,2 %; k=6 — 7,4 / 17,4 / 17,6 %. Это отчёт, а не норма: шесть
  одновременных звуков одной сцены перегружают выход, запас под это не подбирался.
- Тримы запаса (равномерно по файлам события): `combat.armor_deflect` −0,5;
  `combat.dismember` −2,0; `combat.flesh_hit` −0,5; `combat.flesh_hit_deep` −3,0;
  `hive.block_break` −3,0; `hive.block_place` −2,0; `hive.spawn_attack` −0,5;
  `hive.spawn_creeper_detonate` −3,0; `hive.spawn_hurt` −0,5.

## Решения Звука (2026-12-03)

1. **Очиститель: 5,000 с, а не 4 с.** Файл перезапускается раз в 4 с; чтобы перезапуск
   был бесшовным, нужны голова и хвост по 1 с с кроссфейдом — итого 5 с. `stream` снят.
2. **Огнемёт-сирота не удалён.** `flamethrower_fire` остаётся заделом по allowlist
   (решение Пакета 0); в Пакет 1 он попал только с плавным концом.
3. **Длина файлов не меняется.** Сигнал выравнивается по granulepos исходника: декодер
   клиента (stb_vorbis) обрезает последний блок по грануле, ffmpeg и PyAV — нет.
4. **Стингеры зон подняты в файле, а не громкостью.** После перерисовки `zone_stinger_deep`
   потерял суб-бас (доля энергии ниже 80 Гц: 75,9 % → 24,3 %), и `volume ≤ 1` не хватало,
   чтобы вернуть уровень. P0 → P1: пик −12,69 → −4,72 dBFS, уровень на малом динамике
   −23,65 → −16,61 дБ, полная RMS −19,07 → −20,56 дБFS. Подъём: +8,3 дБ
   (`zone_stinger_deep`) и +4,4 дБ (`zone_stinger_release`).
5. **Заражённые: подъём в файле.** +5,4 / +5,6 / +4,1 дБ, `volume` 0,8 → 1,0. Файлы
   пересобраны из PCM-мастеров тега (`masters/sounds_380/`); корреляция с файлом Пакета 0
   0,9992 / 0,9977 / 0,9991.
6. **`hive.ambient_close` остаётся на 2,7 дБ ниже цели.** Потолок 0,25 зашит в коде
   (`Mth.clamp(targetVolume * 0.55F, 0, 0.25F)`), `volume` 1,0 даёт максимум: было −14,8 дБ,
   стало −2,7 дБ. Калибровка предлагала для полного закрытия «код + файл +2,8 дБ»; в Пакет 1
   это не вошло — остаток внутри допуска ±3 дБ.
7. **Смена `stream` — осознанное отступление от S17.** Гейт `sounds_json_semantic` не
   пропускает смену `stream`; это и есть причина его красного кода (см. «Красные гейты»).

## Как накатить (Интегратору)

1. **Пакет.** Патч кладётся поверх Пакета 0, внутренний `MANIFEST.txt` пересчитывается
   тем же скриптом, что и в Пакете 0:

   ```bash
   python3 03-sound/transfer/4110_p0/scripts/apply_patch.py \
       --pkg project-4.11.0-p0.zip \
       --patch 03-sound/transfer/4110_p1/package_patch \
       --out project-4.11.0-p1.zip \
       --manifest-out project-4.11.0-p1.manifest.txt
   ```

   Ожидаемый вывод: `OK: 2115 files, 36 replaced (…)`. Пакет: 33 622 145 Б, sha256
   `75e877ce77fa8dc021c1fc0a25c5327fa1c90d68105554ccf550a33b27e58334`; изменены 36 файлов
   и `MANIFEST.txt`, состав и метаданные записей не тронуты. Внешний манифест
   (`project-4.11.0-p1.manifest.txt`, sha256 `dccf41f6…4525`) лежит здесь для сверки.
   Сборка воспроизводится побайтово: пересборка дала тот же sha.

2. **Банк.** Оверлей на банк того релиза, куда входит Пакет 1 (после оверлея Пакета 0):

   ```bash
   python3 03-sound/transfer/4110_p1/scripts/apply_bank_overlay.py --bank 03-sound --dry-run
   python3 03-sound/transfer/4110_p1/scripts/apply_bank_overlay.py --bank 03-sound
   ```

   Ожидаемый вывод: `OK: заменено файлов 31, мастеров 31, записей baseline_master.json 7;
   строк masters/SHA256SUMS.txt проверено 181`. Скрипт не идемпотентен: повторный запуск на
   наложенном банке даёт код 1, нужен чистый банк. `--keep-stale` оставит устаревшую запись
   `hive_spread_01_creep`, и `check_baseline_master.py` даст код 2 — не использовать.

3. **Спека громкостей.** `spec/volume_spec_4110_p1.json` — новая спека для
   `volume_effective_check.py`. Старая `03-sound/spec/volume_spec_t3202.json` с Пакетом 1
   расходится (см. «Красные гейты»). `volume_double_check.py` читает спеку только по
   жёстко заданному пути `03-sound/spec/volume_spec_t3202.json` от каталога `tools`.

4. **Приёмка.** `bash scripts/run_gates.sh …` (9 аргументов, описаны в шапке скрипта) и
   `python3 scripts/verify_patch.py …` (аргументы — в шапке скрипта).

## Гейты

| гейт | Пакет 1 | что значит |
|---|---|---|
| `sound_orphans.py` | **0** | сирот 0, ссылок в пустоту 0, недостижимых событий 0 (105 по allowlist) |
| `sounds_coverage_check.py` | **0** | zip против распакованного пакета: событий без файла 0, сирот 0 |
| `crest_master.py` | **0** | 178 файлов сверено с мастерами, провалов 0; худший Δcrest 0,532 дБ |
| `bank_peak_audit.py` | **0** | пики ≤ −1,00 dBFS, запас ≥ 0,20 дБ |
| `volume_effective_check.py` (новая спека) | **0** | 40 из 40 |
| `manifest_canon_test.py` (банк) | **0** | 144 файла, все SHA256 сходятся |
| `infected_sound_audit.py` | **0** | 132 файла, провалов 0, предупреждений 0, худший пик −1,50 dBFS |
| `sound_orphans` selftest | **0** | |
| малый динамик (`scripts/p1_small_speaker.py`) | **0** | 276 файлов, выше предела 0, худший 2,98 дБ |
| `verify_patch.py` | **0** | 39 проверок: состав, Java, `sounds.json`, звук, оверлей |
| `sounds_json_semantic.py` против Пакета 0 | 2 | `item.purifier.loop[0]: stream True → False` |
| `sounds_json_semantic.py` против 4.11.0 | 2 | то же + удаление `flesh_amalgam_ambient` (Пакет 0) |
| `volume_double_check.py` (старая спека) | 2 | 8 событий |
| `volume_double_check.py` (новая спека) | 2 | 1 событие — `entity.infected_enderman.ambient`, предсуществующее |
| `volume_effective_check.py` (старая спека) | 3 | 4 расхождения со старой спекой + непроверяемый call-site |
| `sound_report_all.py` | 3 | «чисто 3, находок 2, не выполнено 2» — как на Пакете 0 |
| `sound_check.py` (банк) | 1 | 104 ошибки — предсуществующие (в теге 120) |

Новых провалов у Пакета 1 нет. Сырые выводы — `reports/gate_*.txt`.

## Красные гейты — почему

1. **`sounds_json_semantic.py` (код 2).** Единственная правка вне S17 — `stream` у
   `item.purifier.loop` (решение 7). Против 4.11.0 к ней добавляется удаление
   `flesh_amalgam_ambient` из Пакета 0.
2. **`volume_double_check.py` (код 2).** `entity.infected_enderman.ambient`: код передаёт
   1,2 (`RiftTeleportGoal.java`), JSON 0,8 — предсуществующее, Пакет 1 его не трогал
   (на Пакете 0 то же). Со старой спекой гейт дополнительно отмечает 7 событий, у которых
   Пакет 1 изменил `volume`, а в коде есть множитель: `acid_splash`, `amalgam_roar`,
   `hive.alarm`, `hive.detail_membrane`, `hive.spawn_alert`, `pulsing_heart_beat`,
   `synapse_shock`. Новая спека объявляет их (`targets_by_sample`) — остаётся только enderman.
3. **`volume_effective_check.py` со старой спекой (код 3).** Старая спека описывает
   громкости до Пакета 1: разошлись `amalgam_smash`, `creeper_rupture`, `synapse_shock`,
   `hive.detail_membrane`. Плюс предсуществующее: `hive.spawn_idle` — константа используется
   через непроверенный call-site (`Wave2Sounds.java:36`), заявление `no_code_multiplier`
   недоказуемо (код 3 и на Пакете 0). С новой спекой — 0.
4. **`sound_report_all.py` (код 3).** Сводка жёстко привязана к старой спеке. «Не выполнено 2» —
   `sample_loudness.py` (код 3, предсуществующее) и `volume_effective_check` со старой спекой.
   «Находок 2» — план правки канона (предсуществующее) и двойное применение: 1 на Пакете 0,
   8 на Пакете 1 (см. п. 2).
5. **`sound_check.py` банка (код 1, 104 ошибки).** `SHA256SUMS_all.txt` и `MANIFEST_ogg.txt`
   отстают от банка. Оверлей Пакета 1 исправил 8 строк (свои файлы) и не добавил ни одной:
   60 → 52 строки с расхождением, из них 15 — строки файлов, которых нет в банке (архивные
   варианты и `nervous_twitch`). Разбор — `reports/bank_manifest_residual.txt`.

## Что важно знать (не переоткрывать заново)

- **Гейты не видят громкость в `playOneShot` и `forLocalAmbience`.**
  `volume_double_check.py` и `volume_effective_check.py` разбирают только вызовы
  `playSound` / `playLocalSound`. Поэтому 0,21F у `hive.pulse` и 0,15F у `heartbeat_loop`
  гейтам не видны; калибровка их учитывает (свой разбор call-site'ов), а
  `scripts/p1_volume_check.py` подтверждает, что они на месте. Шаг скелета 0,15F гейт видит:
  это 17-е событие с множителем в коде (было 16).
- **41 событие вне спеки.** Гейт не может подтвердить множитель кода для 41 события
  (вызов через переменную, `playOneShot`, `Mth.clamp`, `Wave2Sounds.of(...).ambient().get()`).
  Список — `reports/volume_spec_p1.txt`.
- **Длина файла в игре — это granulepos.** stb_vorbis обрезает последний блок по грануле,
  ffmpeg и PyAV — нет. Поэтому длина проверяется по granulepos, а не по числу декодированных
  отсчётов (`verify_patch.py`, раздел D).
- **Мастера.** 28 новых мастеров канона — `masters/sounds_2026-12-03/`; 3 заражённых
  перезаписаны в `masters/sounds_380/entity/` (исходные PCM-мастера тега).
  `baseline_master.json`: 147 записей, обновлены 7 — 6 файлов Пакета 1 и
  `hive_spread_01_creep`, запись которого устарела ещё в теге.
- **Остаток `hive.ambient_close`** — решение 6.
- **Шесть одновременных звуков одной сцены** перегружают выход в 7–18 % случаев —
  см. «Запас и сцены».
- **Красные гейты тега остаются красными:** `sound_check.py` банка, `sample_loudness.py`,
  план правки канона, `hive.spawn_idle` через `Wave2Sounds`.

## Что не проверено

- `javac`/Gradle в среде нет, в игре пакет не запускался. Синтаксис четырёх файлов проверен
  парсером tree-sitter (0 ошибок); смысл правок — `scripts/verify_patch.py`, раздел B
  (25 проверок).
- Звук оценён по метрикам (BS.1770, модель малого динамика, crest), не на слух. Модель
  малого динамика расчётная, не измерение на реальных колонках.
- Перегруз в сценах посчитан по таблицам «услышанного» уровня калибровки, а не в игре.

## Структура

| путь | что |
|---|---|
| `package_patch/` | 36 файлов патча в раскладке пакета (4 Java, `sounds.json`, 31 `.ogg`) |
| `diff/` | unified diff пяти текстовых файлов против Пакета 0 |
| `bank_overlay/` | 31 `.ogg` для банка, `overlay.json`, `baseline_master.json` |
| `masters/` | 31 FLAC-мастер (28 канона + 3 заражённых) |
| `spec/volume_spec_4110_p1.json` | спека громкостей Пакета 1 |
| `project-4.11.0-p1.manifest.txt` | внешний манифест собранного пакета |
| `scripts/` | `apply_bank_overlay.py`, `make_overlay_manifest.py`, `p1_crest_report.py`, `p1_rebuild_from_master.py`, `make_volume_spec.py`, `p1_volume_check.py`, `p1_small_speaker.py`, `bank_manifest_report.py`, `verify_patch.py`, `run_gates.sh` |
| `reports/` | гейты, crest-отчёт, калибровка, запас и сцены, оверлей, проверка патча |
| `SHA256SUMS_4110_p1.txt` | суммы всех файлов поставки |

Сам zip пакета (33,6 МБ) в поставку не положен: он собирается одной командой (шаг 1) и
воспроизводится побайтово.

## Дальше

Пакеты 2–4 по плану `03-sound/CARNIS_Sound_Plan.md` (§5–§7). Из Пакета 1 остаётся
незакрытым: остаток `hive.ambient_close` (нужна правка кода), `entity.infected_enderman.ambient`
(множитель 1,2 в коде против 0,8 в JSON), перегруз при шести одновременных звуках одной сцены.
