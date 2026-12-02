# Интегратор · 4.6.3 — щупальце заражает новых мобов второй волны · 2026-12-02

**Основание:** владелец 2026-12-02 (на тесте 4.6.1): «щупальце вообще не
может заразить никаких из новых мобов, добавленных ранее (из того перечня,
где находится слизень, мародёр, призыватель и т.п.)». Требование: новые
мобы заражаются и превращаются в заражённые версии **по аналогии с базовой
четвёркой** (зомби, скелет, паук, крипер).
**Номер версии:** патч **4.6.3** (mod_version 4.6.2→4.6.3).
**Статус:** стейджинг готов и упакован; релиз **НЕ запускался** — прямая
команда владельца на выпуск не давалась.
Вердикт: `00-board/reports/reviewer_4.6.3_verdict.md` («# ПРИНЯТО» как
кандидата; актуальный zip sha256 `a3bdd791…`).

## Что было не так (диагноз)

1. `IncubationEvents.isHostileHost` знал только базовую четвёрку
   (ZOMBIE/SKELETON/CREEPER/SPIDER/CAVE_SPIDER) → щупальце считало «второй
   волну» не hostile-носителями с шансом 0.85 (или не eligible) и главное —
   финал инкубации не был рассчитан на их типы.
2. `InfectionHandler.finish()` имел catch-all `else → INFECTED_SPIDER`:
   любой неизвестный hostile-тип (например, эндермен) превратился бы в
   паука. Расширения только `isHostileHost` было бы мало — нужен явный
   маппинг тип → заражённая версия.
3. Заражённые версии новых мобов существовали и зарегистрированы
   (вторая волна, 4.2.0): `INFECTED_ENDERMAN(+_B)`, `INFECTED_SLIME(+_B)`,
   `INFECTED_VINDICATOR(+_B)`, `INFECTED_PILLAGER(+_B)`, `INFECTED_WITCH(+_B)`,
   `INFECTED_EVOKER(+_B)`, `INFECTED_RAVAGER(+_B)` — атрибуты для всех уже
   прописаны в `ModEntityEvents`, spawn-яйца есть; не хватало только пути
   заражения/превращения.

## Что сделано (дельта 4.6.2 → 4.6.3)

1. **`IncubationEvents.isHostileHost`** — добавлены `ENDERMAN`, `SLIME`,
   `VINDICATOR`, `PILLAGER`, `WITCH`, `EVOKER`, `RAVAGER`. Открывает для них
   весь путь: `parasiticTendril.isEligible` → `InfectionHandler.begin` →
   инкубация (`supportsIncubation`) → `finish()`. Шанс щупальца — тот же,
   что для базовой четвёрки (45%, 30% при броне).
2. **`InfectionHandler.finish()`** — catch-all убран; новый
   `createInfectedConversion()`:
   - зомби/скелет/крипер/паук(+пещерный) — как раньше;
   - эндермен/мститель/разбойник/ведьма/призыватель/разоритель →
     случайный A/B (отдельные EntityType, как spawn-яйца), 50/50;
   - **слизень** → `INFECTED_SLIME`/`_B` с переносом размера
     (`host.getSlimeSize()` 1/2/4 → `InfectedSlimeBaseEntity.setSlimeSize`)
     **до** масштабирования здоровья (размер меняет `getMaxHealth()`);
   - неизвестный тип → `null` → носитель не трогается (без падения).
3. **`ClientLayerEvents`** — incubating-слой (`IncubatingEntityLayer`)
   навешен на ванильные рендереры `enderman`, `slime`, `vindicator`,
   `pillager`, `witch`, `evoker`, `ravager` (как на базовую четвёрку и
   всех прежних носителей).
4. **Не трогали (область вне задачи):**
   - дротик-мутация (`DartTreatmentEvents.startMutation`/`convert`) и
     purifier-рецепты `(purify)` — по-прежнему только базовая четвёрка;
   - `HiveEyeBlockEntity.createRandomReinforcement` (спавн
     `INFECTED_ZOMBIE/SPIDER/SKELETON/FLESH_AMALGAM`);
   - баланс, механики, реестры, ассеты — без изменений.
   - Виртуальный дротик (viral dart): новые мобы и раньше шли путём
     `beginAccelerated()` (а не `startMutation`), теперь `finish()`
     приводит их к верным заражённым версиям.
   - Magma Cube НЕ включён: заражённой версии у Carnis нет — `finish()`
     на нём отработал бы в `null` (безопасно, но и превращения нет).
     Маго-куб не входил в перечень владельца; если нужен — отдельная
     задача (нужен новый entity + модель).
5. `mod_version` 4.6.2→4.6.3; `README.md` (раздел 4.6.3; 4.6.2 отмечена
   выпущенной), корневой `CHANGELOG.md`, `tools/package_4.6.3.py` (адаптация
   `tools/package_4.6.2.py`, правила сборки не менялись), `MANIFEST.txt`
   пересобран.

## Проверки (честно)

* манифест↔zip: внутр. (2014 записей) и внешний (2015 строк) — **0
  расхождений**, `unzip -t` чисто, записей в zip 2163 (2015 файлов + 148
  каталогов), epoch 1980-01-01, оба манифеста сверены пофайлово по sha256;
* `tools/animation_keyframe_check.py` на zip: **74 файла анимаций OK,
  3278 каналов**, порядок ключей GeckoLib корректен;
* JSON: все **692** `.json` парсятся; lang en_us/ru_ru **631/631**, наборы
  ключей идентичны; `mod_version=4.6.3` (CI «Assert version»: каталог
  пакета `4.6.3` → ожидается `4.6.3` — совпадёт);
* баланс скобок по всему дереву (`src/`, строки и комментарии исключены) —
  422 файла, **0 расхождений**;
* дифф 4.6.2 → 4.6.3 целиком: 3 java-файла
  (`IncubationEvents`, `InfectionHandler`, `ClientLayerEvents`),
  `README.md`, `gradle.properties`, `MANIFEST.txt` (+ zip/манифест),
  корневые `CHANGELOG.md` и `tools/package_4.6.3.py` вне пакета;
  `BroodLarvaEntity.java` **байт-идентичен** 4.6.2;
* accept-скрипты (`verdict_decision.py`, `ci_resolver_dryrun.py`,
  `animation_keyframe_check.py`) не редактировались.

**НЕ проверялось (честно):** в игре не проверялось НИЧЕГО (ни заражение
эндермена, ни A/B-разнообразие, ни перенос размера слизня, ни анимации
заражённых после превращения). javac-компиляции 4.6.3 до этого отчёта не
было (в среде нет JDK) — первый фактический прогон компилятора даст CI.
CI зелёный ≠ «в игре работает».

## Выпуск

**НЕ выпускалась.** Release/workflow_dispatch не запускался; тега `v4.6.3`
нет. Выпуск — только по прямой команде владельца (`workflow_dispatch`
`build-jar`, `package=01-coder/4.6.3/project-4.6.3-clean.zip`), после
живого теста или с его понимания «в игре НЕ проверялась».

---

## Дополнение 2026-12-02 (Интегратор, выпуск 4.6.3): дефект компиляции и починка

**Первый фактический прогон javac (CI run 46878513998, workflow_dispatch,
ветка `arena/183bee1c-carnis-hub`) упала на `compileJava`.** Риск, честно
помеченный в вердикте («отдельной javac-компиляции 4.6.3 не было»),
материализовался:

```
InfectionHandler.java:203: error: cannot find symbol
        slime.setSlimeSize(source.getSlimeSize());
                                   ^
  symbol:   method getSlimeSize()
  location: variable source of type Slime
```

Ванильный `net.minecraft.world.entity.monster.Slime` в mappings 1.20.1 не
имеет `getSlimeSize()`: размер возвращает `getSize()` (а задаёт
`setSize(int, boolean)`). Метод `getSlimeSize()` есть только у
`InfectedSlimeBaseEntity` — то есть путаница «наш метод → ванильный Slime».

**Починка (минимальная, одна строка):**

```java
slime.setSlimeSize(source.getSize());
```

Порядок «перенос размера → масштабирование здоровья» сохранён: `getSize()`
ванильного слизня (1/2/4) передаётся в `InfectedSlimeBaseEntity#setSlimeSize`
**до** `converted.setHealth(...)`, как и задумывалось.

**Пересборка пакета** `tools/package_4.6.3.py` (правила прежние):
новый zip 45 186 928 Б, sha256
`a3bdd791e77394aa858d62cdb8c08cf23eba1513363d5494b9583e7de28e2fe2`
(был `589b3cf8…`, 45 186 933 Б). Внутренний MANIFEST.txt пересобран,
внешний манифест обновлён: 2015 строк, 0 расхождений; zip↔каталог побайтно
0 расхождений; `unzip -t` чист; `tools/animation_keyframe_check.py` —
74 файла / 3278 каналов OK.

Остальные потенциальные места риска из вердикта (тернар разнотипных
`EntityType<…>` в `createInfectedConversion` — выбран if/return, типы
сходятся на `Mob`; `EntityType.RAVAGER` в 1.20.1) подтверждены компилятором
в следующих прогонах CI. В игре по-прежнему НЕ проверялось ничего
(ни заражение, ни перенос размера, ни A/B-варианты).

---

## Итог выпуска 4.6.3 (2026-12-02)

**Релиз выпущен по прямой команде владельца.**

| Что | Факт |
|---|---|
| Первый CI (run 46878513998) | `Build` ❌ — `Slime#getSlimeSize()` (см. выше); диагноз из `ci-log/46878513998-build` |
| Починка | `InfectionHandler.finish()`: `source.getSlimeSize()` → `source.getSize()`; коммит `0cb08f7` |
| Пакет | zip 45 186 928 Б, sha256 `a3bdd791e77394aa858d62cdb8c08cf23eba1513363d5494b9583e7de28e2fe2`; манифесты 0 расхождений; вердикт перепривязан |
| CI (run 46880102281, push) | **все шаги success**: Build, Normalize, Verify overlay, R14, Publish |
| Коммит jar в `main` | `8d12008` `build: carnis-4.6.3.jar из 01-coder/4.6.3/project-4.6.3-clean.zip (run 46880102281)` |
| Тег | `v4.6.3` → `8d120080d115c7de6ec15377bb6692a8ff18e9b0` (проверено `git cat-file -e`: JAR в коммите тега есть) |
| Релиз | https://github.com/BlockBaster3K/carnis-hub/releases/tag/v4.6.3 · `carnis-4.6.3.jar` 33 627 478 Б · sha256 `066adf71388000dcaeacbe7c4589aba5fd0cbc186eff8ccb74961b93eddba4e3` (совпадает с blob `06-build/jars/carnis-4.6.3.jar` в `main`) |
| JAR | `mods.toml version=4.6.3`, `Implementation-Version: 4.6.3`, timestamp 0, 2232 записи / 515 class, GeckoLib 4.4.4; байткод `InfectionHandler` вызывает `Slime.m_33632_()I` (getSize) и `InfectedSlimeBaseEntity.setSlimeSize(I)V` |
| R14 локально | `tools/release_jar_check.py`: 1355/1355 ассетов совпали по sha256, 0 расхождений, лишних только 47 датаген, код 0 |

**В игре по-прежнему НЕ проверялось ничего** (ни заражение, ни A/B,
ни перенос размера слизня) — решение владельца на выпуск принято с этим
пониманием. Ветка `arena/183bee1c-carnis-hub` запушена; `main` получил
только коммит JAR от CI (как в 4.6.0–4.6.2), пакет живёт в ветке задачи.
