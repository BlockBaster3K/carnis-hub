# Вердикт Ревизора · пакет 4.0.3 · sha256 `349e5ec9…`

**Кто:** Ревизор (роль совмещена с Интегратором в этой сессии; владелец 2026-11-29: «Ты и есть
Ревизор. Вердикты за тобой, просто делай перепроверку»). · **Дата:** 2026-11-29 (переоформлен дважды
в тот же день — после двух красных сборок CI, см. §0)
**Задача:** волна Stage 1–2 владельца (игровые решения 2026-11-29) + то, что не попало в 4.0.2:
арт-хендофф и Кодекс 2.0 Интегратора, фикс циан-шва Мясной луковицы, исправление entry.16.
Выпуск — по решению владельца («package403»), тем же конвейером (push → CI → релиз).

**Пакет:** `01-coder/4.0.3/project-4.0.3-clean.zip` · **Внешний манифест:** `project-4.0.3-clean.manifest.txt`
(1474 записи, `sha256sum -c` — **1474 OK, 0 расхождений**) · **Размер:** 19 398 147 Б
**Zip sha256:** `349e5ec9934317152b4bbf6bb567620ed1041f7ec8e14ee41f02687c3f5e1471` · **Zip-записей:** 1474
**Внутренний `MANIFEST.txt`:** 1473 записи, хеши перепроверены локально — **0 расхождений**;
`unzip -t` — ошибок архива нет; `00-board/` внутри пакета отсутствует (как и в 4.0.2).
**База:** пакет 4.0.2 (принят, 2026-11-29). Дельта 4.0.2 → 4.0.3 — **ровно 40 файлов** (см. §2);
после §0 в три из них внесены минимальные исправления (2 импорта, 1 извлечение метода). Удалений нет.

# ПРИНЯТО

> **Статус: пакет принят к выпуску через CI.** Это решение касается **пересобранного пакета
> `349e5ec9…`** (третья редакция, см. §0); прежние `876ecd…` и `5b6b2b56…` отклонены CI-сборками
> и недействительны, опубликованы не были. Компиляцию выполняет шаг Build в CI; при красной сборке
> релиза не будет (проверено на 4.0.1 и на двух первых сборках 4.0.3). Игровое поведение волны
> Stage 1–2 ни разу не проверялось в игре — см. §3. Владелец — единственный источник правды о том,
> как это играется.

## 0. Два инцидента первой и второй сборок и пересборка (важно)

**Сборка 2-й редакции, run `46316271930` (push, 2026-11-29): Build красный.**
`BroodLarvaEntity.java:350,354,356,358,361 — error: attempt to return out of a switch expression` (5 ошибок):
в `isTaskValid` ветка `case BASIN -> { … return false; … }` была switch-ВЫРАЖЕНИЕМ, а `return` внутри
него нелегален. Исправлено извлечением метода `isBasinSiteValid(ServerLevel, BlockPos)` (вся логика
перенесена без изменений) и заменой ветки на `case BASIN -> isBasinSiteValid(server, pos);`.
Сканирование всех прочих switch-выражений в дереве (с подсчётом вложенных блоков) — подобного
паттерна больше нет.

**Сборка 1-й редакции, run `46315415542` (workflow_dispatch, 2026-11-29): Build красный.**
`.github#1052`; диагностическая ветка `ci-log/46315415542-build`, `06-build/build_report.txt`:
`CarnisWorldData.java: cannot find symbol — class BlockPos`, **13 ошибок**; файл использовал `BlockPos`
(рекорд `BasinRecord`, регистр/lookup купелей) без импорта `net.minecraft.core.BlockPos`.
Сканер всех идентификаторов с заглавной буквы в добавленных строках дельты дополнительно выявил
**второй дефект того же класса**: `TaintedSludgeFluid.java` использовал `BlockState host = …` **без
импорта** `net.minecraft.world.level.block.state.BlockState` — исправлено тем же коммитом (стоял за
первым и не был бы виден до его починки).

**Контрольная проверка 3-й редакции:** синтаксис всех **336** Java-файлов прогнан через
`tree_sitter_java` (Java 17-грамматика) — **0 ошибок**; сканер импортов идентификаторов — чисто
(1 ложное срабатывание в комментарии); API-сигнатуры новых вызовов сверены вручную
(`VeinMutationEngine.infectHost(level, hostPos, host)`, `HiveNetwork.heartAlive(level)`,
`ModBlocks.GASTRIC_ACID`, `StomachPoolBlockEntity.isReservedForDigestion(level, mob)`).
Компиляции локально по-прежнему не было (нет JDK); финальный гейт — Build в CI, см. §3.1 и §4.

## 1. Что проверено фактически (локально; сборка и релиз — в CI)

- **Целостность:** внешний манифест `sha256sum -c` — 1474/1474; внутренний `MANIFEST.txt` — 1473 записи,
  хеши сошлись (`README.md`, `mods.toml`, `gradle.properties`, все 558 `*.json`/`.mcmeta` и т.д.).
  `unzip -t` — ошибок архива нет.
- **JSON/mcmeta: 558 — 0 невалидных.** Явных `"parent": null` — **0** (весь пакет, как в 4.0.2).
- **Geo самопроверка (65 файлов):** костные имена уникальны, `parent`-ссылки резолвятся, у каждой
  кости есть `pivot` — замечаний нет. (Инструмент `04-artist/tools/geo_check.py` на этом окружении
  выводит пустой лог — проверялось собственным проходом по `minecraft:geometry`.)
- **`mods.toml` = `4.0.3`, `displayVersion` = `4.0.3`, `gradle.properties mod_version=4.0.3`,
  `MANIFEST.txt` заголовок «Carnis 4.0.3 release package»** — согласовано; JAR будет `carnis-4.0.3.jar`.
- **Lang:** `en_us.json` / `ru_ru.json` — по **531** ключу, множества идентичны; новые
  `message.carnis.gastric_basin_amalgam` и переписанные `codex.carnis.entry.36.{body,note}` присутствуют
  в обеих локалях. **CodexContent.java:** все **167/167** ключей из кода есть в обоих lang.
- **Иконки эффектов** (bleeding/vulnerability/venom/paralysis): PNG 18×18 RGBA — декодируются,
  прозрачный фон, без mcmeta (как существующие).
- **Все новые ссылки в изменённом Java-коде проверены по именам в пакете** (ручное ревью каждого
  hunk'a + автоматический сканер идентификаторов с заглавной буквы по всем добавленным строкам дельты):
  `ModDamageTypes.GASTRIC_ACID` / `gastricAcid()`, `ModFluids.GASTRIC_ACID_SOURCE/FLOWING`,
  `ModBlocks.GASTRIC_ACID`, `ModSounds.AMALGAM_ROAR`, `ModEntities.FLESH_AMALGAM`,
  `StomachPoolBlockEntity.isReservedForDigestion`, `NeuralMossBlock.isHive(Entity)`,
  `HiveNetwork.heartAlive/hasLiveHeart`, `HiveNetwork.Kind.REMAINS`,
  `CarnisConfig.SERVER.{organMinSpacing, broodLarvaTaskRadius, floraChancePercent, floraLocalCap,
  allSeeingEyeRadius, gastricAcidDamage, growthSuppressionStrength}`, `PLAYER_SCAN_RADIUS` (18D, static),
  `ModBlockTags.HIVE_BLOCKS`, `ModMessages.sendToPlayersInLevel`, `FloraSpacing.floraNearby/isFlora`,
  `FleshBulbBlock.HANGING`/`PULSING`, blockstate `flesh_bulb.json` (все 4 варианта hanging×pulsing).
- **Путь смерти от кислоты** подтверждён добором: урон наносится `ModDamageTypes.gastricAcid(server)`
  (`GastricAcidBlock.entityInside`) — тот же ключ слушает `GastricBasins.onGastricAcidDeath`, т.е.
  счётчик перевариваний для Амальгамы реально растёт. `data/carnis/damage_type/gastric_acid.json` существует.
- **Реестр купелей** в `CarnisWorldData` (ListTag `GastricBasins`, `BasinX/Y/Z/Digested`) — save/load
  round-trip ревьюирован; `DATA_VERSION` трогать не пришлось (аддитивно).
- **Дельта к принятому 4.0.2** — те же 40 файлов, что и в первой сборке, + три исправления по §0;
  ничего постороннего (билд-артефактов, `.DS_Store`, editor-файлов) в пакете нет.
- **Синтаксис:** `tree_sitter_java` — 336/336 файлов без ошибок; пофайловое сравнение с 4.0.2 — см. §2.

## 2. Дельта 4.0.2 → 4.0.3 (40 файлов)

**Meta (4):** `README.md` (+секция «Что нового в 4.0.3», невыпущенные ключи конфига задокументированы
bilingua), `gradle.properties`, `META-INF/mods.toml` (version), `MANIFEST.txt` (регенерирован).

**Игровые решения владельца, Stage 1–2 (26):** `GastricBasins.java` (новый: загон Ока/Всевидящего Ока
≤3 подвластных в целую купель, 45т slowdown; каждые 3 переваренных соком не-члена Улья → попытка
рождения FLESH_AMALGAM с dedup 96 блоков; prune протухших записей реестра),
`BroodLarvaEntity.java` (купель «вровень»: центр 3×3 — сок в полу, 5×5 кольцо — плоть, низ — твёрдый;
stuck-детекция 60/200/400т; радиус задачи из конфига; поглощение останков +20 б.),
`FleshFeeding.java` (новый: плоть локально поедает растительность — дёрн/мицелий → земля (+1 б.),
растения → воздух (+2 б.); бросок 1/8, ≤2 конверсии; только при живом якоре),
`VeinMutationEngine.java` (+`infectHost`: прямая конверсия в плоть, −5 б./блок),
`TaintedSludgeFluid.java` (стена слизи в смежную воду + просачивание ≤2 блоков/волна при живом якоре),
`TaintedSludgeBlock.java`/`GastricAcidBlock.java` (своим Улей не бьют),
`ThornWhipBlockEntity.java`/`SinewSpikesBlock.java`/`StomachPoolBlockEntity.java` (+`isReservedForDigestion`:
добыча, зарезервированная на бассейн/пасть, плетями и шипами не бьётся),
`PulsingHeartBlockEntity.java` (спутники на поверхности плоти; dyRank-приоритет dy=0 → −2; колонна плоти
под Нексусом; органы ставятся НА плоть; `organMinSpacing` из конфига, 0 = выкл.),
`BroodLarvaEntity`/`FleshBlock.java` (веса флоры 4/4/3/1, луковица — флора; per-flesh пожирание),
`FloraSpacing.java` (isFlora + луковица), `BiomassRemainsBlock.java` (индекс Kind.REMAINS),
`HiveNetwork.java` (Kind.REMAINS), `HiveEyeBlockEntity.java`/`AllSeeingEyeBlockEntity.java` (herd-вызов),
`CarnisSporeBombEntity.java`/`FleshSpatProjectileEntity.java` (свой Улей не бьют),
`HiveGrowthSuppressionEvents.java` (старый сферический проход пожирания УДАЛЁН — заменён per-flesh),
`CarnisConfig.java` (`brood_larva_task_radius` 96/16…192; `organ_min_spacing` 7/0…32; RU-комментарии).

**Кодекс и иконки (невыпущенная волна Интегратора, 8):**
`CodexContent.java` (вкладка V «Эффекты», 7 страниц; +7 страниц снаряжения; всего 54),
`CodexCarnisScreen.java` (NUMERALS «V», GLFW_KEY_5, значок-капля),
`lang/en_us.json`/`ru_ru.json` (имена эффектов; entry.36 переписан — «аппетит каждой плоти локален»;
+`message.carnis.gastric_basin_amalgam`; 531 ключ parity),
`patchouli stomach_pool/thorn_whip` (RU/EN — исключение для зарезервированной добычи),
`textures/mob_effect/{bleeding,vulnerability,venom,paralysis}.png` (18×18 RGBA),
`mods.toml`/lang содержат исправление **entry.16** (термошок 3 c, не 4).

**Фикс свечения Луковицы (3):** `FleshBulbEmissiveBaker.java` (новый: квады печкуются в рантайме из
блокстейта и тех же моделей, что запекает блок; откат на таблицы + warn при любой ошибке),
`FleshBulbEmissiveRenderer.java` (выбор через Baker, PULSING property),
`FleshBulbEmissiveGeometry.java` (комментарий: «откат», таблицы не менялись).

**Три исправления по §0 (в тех же файлах):** `CarnisWorldData.java` (+`net.minecraft.core.BlockPos`),
`TaintedSludgeFluid.java` (+`net.minecraft.world.level.block.state.BlockState`),
`BroodLarvaEntity.java` (извлечение `isBasinSiteValid`; логика BASIN без изменений).

## 3. Оговорки (важно, всё — правдиво)

1. **Компиляция — только в CI.** JDK в среде приёмки нет; локально Java не собиралась. Это дважды
   стоило красной сборки (`46315415542`, `46316271930`) — оба раза ловил CI, а не я; локально
   синтаксис закрыт только tree-sitter. Финальный гейт — Build-шаг; после публикации этого вердикта
   первое, что сделает CI — компиляция 3-й редакции.
2. **Игровое поведение волны Stage 1–2 в игре не проверялось вообще** (слизь→плоть, купель→Амальгама,
   загон Ока, stuck-личинка, Нексус на плоти, органы на плоти, per-flesh пожирание). Числа купели —
   решения Интегратора, владелец одобрил механику (2026-11-29, «accept»); цифры (порог 3, стадо 3,
   радиус 96, 45т) — за владельцем на будущее.
3. **Предметно известные ограничения:** ~~flame_tank не даёт огнестойкость~~ — исправлено
   2026-11-29 поздним вечером: механизм работает (`AccessoryCurioEvents` + `AccessoryFilters`,
   нужен Curios «back»); страница в Кодексе добавлена (entry.55). Ложное ограничение снято;
   анимации заражённых — запрос владельца без ответа.
4. **Иконки эффектов — программные заглушки**, не работа Артиста; замена 1:1 файлами с теми же именами
   тривиальна.
5. **`FleshFeeding`/купель могут заметно менять темп разрастания Улья** — баланс смотрит владелец в
   игре; откат — файлы FleshBlock/GastricBasins/HiveGrowthSuppressionEvents по отдельности.
6. **4.0.2 не переиздан**: release v4.0.2 остаётся опубликованным; 4.0.3 — новая версия. Прежние
   редакции 4.0.3 (`876ecd…`, `5b6b2b56…`) ни разу не были опубликованы и не должны ими стать.
7. Релиз v4.0.3 поедет по стандартному пути (Build → R14 → тег `v4.0.3` → release с jar) после этого
   вердикта; канал jar — `06-build/jars/carnis-4.0.3.jar` в `main` + релиз (тот же, что для 4.0.2).

## 4. Почему ПРИНЯТО

- Fail-closed конвейер отработал дважды ровно так, как задуман: **ни одна** редакция 4.0.3 не ушла в
  релиз при нерабочей сборке; обе диагностические ветки `ci-log/…-build` дали хвосты gradle; причины
  найдены по делу, а не вслепую, и каждая закрыта минимальным исправлением без посторонних правок.
- Третья редакция перепроверена целиком заново: целостность (внешняя и внутренняя), 558 JSON,
  geo 65/65, lang parity 531=531, PNG 18×18, согласованность версий 4.0.3, отсутствие удалений и
  посторонних файлов относительно принятого 4.0.2, tree-sitter 336/336.
- Компиляцию делает CI (fail-closed), поведение в игре — зона владельца; ограничения объявлены явно.
- Выпуск через конвейер одобрен владельцем 2026-11-29 (пакет и вердикт — его же решение:
  «package403», «ты и есть Ревизор»).
