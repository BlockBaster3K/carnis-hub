# Вердикт Ревизора · пакет 4.2.0 · sha256 `a74dbf25…`

**Кто:** Ревизор (роль совмещена с Интегратором; владелец 2026-11-29: «Ты и есть Ревизор.
Вердикты за тобой, просто делай перепроверку»). · **Дата:** 2026-11-30
**Задача:** выпуск волны 2 заражённых в составе 4.2.0 по решению владельца:
«Wave-2 rebuild authorized (wave_full): код потерян 2026-11-29; восстановить по
отчёту-заготовке и финальному контракту Артиста».

**Пакет:** `01-coder/4.2.0/project-4.2.0-clean.zip` · **Внешний манифест:**
`project-4.2.0-clean.manifest.txt` (1632 записи, sha256sum — **1632 OK, 0 расхождений**)
**Zip sha256:** `a74dbf2553040d940bb55197cf49cb15524ab59255c586341fbcc1d01278284c` ·
**Zip-записей:** 1632 · **Размер:** 42 200 696 Б
**Внутренний `MANIFEST.txt`:** 1631 запись, перепроверены локально — **1631/1631 match**;
`unzip -t` — ошибок архива нет; `00-board/` внутри пакета отсутствует.
**База:** 4.1.0 (принят, tag `v4.1.0`, итерация 4 `a417572`).
**Дельта 4.1.0 → 4.2.0: +84 файла, ~14 изменено, −1 (регенерация `MANIFEST.txt`).**
**Верификация кода:** локально НЕ компилировался (в окружении интегратора нет JDK,
репозиторий Forge недоступен по сети — доступны только github.com / npm / pypi).
Сборка и R14 выполняются CI тем же конвейером, что и 4.1.0
(push → repo_tree_guard → sound-orphanтесты → Build → Normalize → R14 → бот-коммит
jar в `main` → тег `v4.2.0` → `gh release`). При красном CI релиза не будет.

# ПРИНЯТО

> **Статус: пакет принят к выпуску через CI 2026-11-30.** Решение касается ровно
> этого пакета `a74dbf25…`. Ничего из 4.2.0 в игре не проверялось: все 14 сущностей,
> AI, баланс — только статика + CI. Владелец — единственный источник правды о том,
> как это играется. **Тег `v4.2.0` ставится CI автоматически при зелёном прогоне —
> по standing-правилу владельца выпуск выполняется только по его прямой команде;
> этот вердикт не является такой командой.**

## 1. Что вошло в 4.2.0

- **Волна 2 заражённых — полное восстановление после потери кода 2026-11-29**
  (по `integrator_second_wave_prefabrication_2026-11-29.md`, ребилд в `.wt-4.2.0/`):
  7 пар `infected_<mob>` / `infected_<mob>_b` на общем предке
  `SecondWaveInfectedEntity` (`HiveEntity` + `HivemindLinkedMob` + `GeoEntity`),
  отдельные EntityType, spawn-по-миру не добавляется — только яйца.
  - A/B пары: enderman (Rift Stalker / Void Resonator), slime (Ocular Gazer /
    Caustic Polyp), vindicator (Grave Cleaver / Twin Reaver), pillager (Needle
    Arbalest / Spore Scatterer), witch (Miasma Incubator / Caustic Spitter),
    evoker (Tendril Weaver / Neural Puppeteer), ravager (Brood Juggernaut /
    Spined Siege Borer).
  - **Решения владельца, зафиксированные в коде:** слизни — ванильная прыжковая
    локомоция (SlimeBounceMoveControl, размеры 1/2/4 — 45/35/20 %, HP/урон ×2/×4,
    HP/speed по классам); loot-таблицы — все 14 (infected pattern);
    `carnis:fleshborn` добавлен в тег `hive_members` (теперь **24 id**);
    28 звуковых событий `entity.infected_<pair>.{ambient,attack,hurt,death}`
    зарегистрированы (обе редакции пары звучат одним сетом — своих .ogg у B нет);
    таран (SiegeRamGoal) — буквальная трактовка «8b»: подброс 1.1 вверх и 2.4
    отбрасывание по горизонтали + `hurtMarked` + перезарядка щита 5 с;
    «закопка» равагера-B (SiegeModeGoal + `hurt()` ×0.5 на дистанции ≥15 блоков);
    `frenzy_aura` (FrenzyAuraMobEffect, +25 % скорости и атакующего урона,
    NEURAL-канал Evoker B).
- **4 снаряда:** `BONE_NEEDLE` (Arrow, без гравитации, +2.5 magic on-hit,
  piercing 1), `ACID_LOB` / `SPORE_PELLET` (ThrowableItemProjectile),
  `ACID_PUDDLE` (AreaEffectCloud, 8 с, VENOM, только не-ульянцы).
- **Регистрация:** `ModEntities` (+14 EntityType + 4 projectile),
  `ModEntityEvents` (атрибуты ×14), `ModItems` (+14 яиц), `ModCreativeTabs`,
  `ModSounds` (28), `ModEffects` (FRENZY_AURA),
  `sounds.json` (те же 28 имён → подтитры `carnis.subtitle.infected_*`).
- **Рендер:** единый `SecondWaveInfectedModel` (пути из registry-имени:
  `geo/entity/<id>.geo.json`, 14 рендереров с `OptionalGlowLayer` + HurtFlash),
  `BoneNeedleRenderer` (процедурный, текстура `bone_needle.png`),
  projectiles — ThrownItemRenderer / NoopRenderer.
- **Данные:** 14 loot-таблиц (infected pattern), тег `hive_members` → 24 id,
  lang en_us/ru_ru — 615/615 ключей (+71 каждый: entity/egg/tooltip ×3,
  субтитры ×28, `effect.carnis.frenzy_aura`), паритет сохранён.
- **Версия:** `mod_version=4.2.0` (gradle.properties), `version`/`displayVersion`
  (mods.toml), новый раздел «Что нового в 4.2.0» в README.md (4.1.0 оставлен историей).

## 2. Дефекты/риски, найденные при интеграции

1. **Потерянный код волны 2** — восстановлен по заготовке + финальному контракту
   Артиста (IDENT `geometry.<model>`, ключи клипов, 20 fps). Slime B: клип смерти
   `rupture_death` (не `death`); триггер `deathTriggerName()` перекрыт.
2. **Доступ к `getAmbientSound()` из пакета `entity.ai`** — защищённый метод,
   SonicScreamGoal не скомпилировался бы: добавлен публичный `screamSound()`
   в `SecondWaveInfectedEntity`. Заодно убран неверифицированный API
   `damageSources().sonicBoom` → проверенный `mobAttack`.
3. **`rotlerp` у `MoveControl`** — видимость суперкласс-метода не верифицирована;
   реализован локальный аналог на `Mth.wrapDegrees`.
4. **Слизень: размеры в рантайме** — `getDimensions()` scalable + `refreshDimensions()`
   на `onSyncedDataUpdated(SIZE)`; ENTITY_TYPE `.sized(2.08,2.08)` — заготовка,
   фактический размер всегда из синхронизированного SIZE (vanilla-pattern).

В игре НЕ проверялось ничего: боевые формулы, длительности, радиусы, скорость
локомоции, «влезание» в ≥4-блоковые пролёты слизня 1×1, поведение тарана — всё
за владельцем. Баланс — первый прогон.

## 3. Выполненные проверки

| Проверка | Результат |
|---|---|
| `sha256sum -c project-4.2.0-clean.manifest.txt` (из распакованного пакета) | **1632 OK, 0 расхождений** |
| Внутренний `MANIFEST.txt` ↔ дерево пакета | **1631/1631 match** |
| `unzip -t project-4.2.0-clean.zip` | ошибок архива нет |
| JSON-валидность (`src/**/*.json|.mcmeta`) | **613 файлов, 0 невалидных** |
| Java (tree-sitter, синтаксис) | **397 файлов, ошибок 0** |
| Animation keyframe check (`tools/animation_keyframe_check.py`) | **72 файла, 3155 каналов — OK** |
| Sound orphan tests (`sound_orphans_*_test.py`) | **OK (4 + 5 тестов)** |
| `02-reviewer/tools/repo_tree_guard.py` | **СХОДИТСЯ — дерево цело** |
| Паритет lang en/ru (generated) | **615 = 615** |
| Подтитры sounds.json ↔ lang | **28 событий → ключи присутствуют, en+ru** |
| Отсылки анимационных ключей (RawAnimation/.thenPlay/.thenLoop) ↔ anim JSON | **все ключи существуют** (idle/walk/…/rupture_death) |
| Glowmask у 14 моделей | **все на месте** (`textures/entity/<id>_glowmask.png`) |
| Гео/анимации/текстуры 14 моделей | **все на месте** |
| `.ogg` для 28 звуковых событий | **132/132 ссылок в sounds.json резолвятся** |
| Паритет свежих глазурированных ключей (`carnis.subtitle.*`, 28) | **en+ru присутствуют** |
| Атрибуты 14 сущностей зарегистрированы (`EntityAttributeCreationEvent`) | да |
| Яйца 14 сущностей (Item + model + вкладка) | да |
| `hive_members` | **24 id** (14 волны 2 + `carnis:fleshborn`, по решению владельца) |
| CI-обязательные инструменты (guard, sound-orphan) | запущены локально — OK |
| Пакет содержит `00-board/` | нет |
| Явный JSON-null в пакете (geo/anim) | 0 (волна 2 собрана из сдачи Artist без null-ключей) |
| `.jar`/`.class` внутри пакета | нет |
| Локальная компиляция | **НЕ выполнялась** (нет JDK/Forge-зеркала) |

## 4. Что не вошло и не проверено (открыто, за владельцем)

- **Локальная сборка** — не было. CI — компилятор записи. При красном Build — см. §5.
- **Игровое тестирование** — ничего: все 14 мобов, яйца, горшок биомассы, лужи,
  залпы игл, таран — только статика + CI.
- **Thread-3** (тег из 17 id hive_blocks, взрыв-иммунитет block entities, basin
  support blocks, BroodLarva revalidation, «динамит») — НЕ входит.
- **Мёртвые остатки 4.1.0** (31 стаб `geo/infected_*.geo.json`, инертные записи
  sounds.json вне волны 2) — оставлены как в 4.1.0.
- **Нет спавна волны 2 по миру** — единственный источник — яйца (как и в задаче).
- **SiegeRamGoal knock (1.1 up / 2.4 horizontal)** — буквальная трактовка «8b» по
  решению владельца; «правильное» feel-значение — за первым прогоном.
- **Диагностика issue 2** (слизень не ассимилируется / issue 2 — скелет) — вне
  вердикта; чеклист владельцу отправляется отдельно.

## 5. Решение

Пакет `a74dbf25…` принят к выпуску по прямой задаче владельца 2026-11-30
(issue 3 — волна 2, «Ships as 4.2.0»). Выпуск — стандартным конвейером:
пуш `arena/d474d740-carnis-hub` с этим пакетом → CI (дерево, тесты звуков,
Build, R14) → бот-коммит `06-build/jars/carnis-4.2.0.jar` в `main` → тег
`v4.2.0` → `gh release` с ассетом. **При красном CI релиза не будет.**
**Standing-правило владельца: `v4.2.0` не ставится без его прямой команды** —
этот вердикт её не заменяет и не отменяет. Если владелец скажет «выпускай» —
пуш пакета в ветку запускает конвейер целиком.
