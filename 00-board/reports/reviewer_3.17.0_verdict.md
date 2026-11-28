# Вердикт Ревизора · пакет 3.17.0 · sha256 `4a65a44d…`

**Кто:** Ревизор (в этой сессии роль совмещена с Интегратором) · **Дата:** 2026-11-29 · **Задача:** приёмка MINOR 3.17.0 («Отпрыски» — структуры улья из личинок и биомассы + переходный блок плоти; объединены бывшие 3.16.0 и 3.17.0 по решению владельца 2026-11-29)
**Пакет:** `01-coder/3.17.0/project-3.17.0-clean.zip`
**Внешний манифест:** `project-3.17.0-clean.manifest.txt` (1369 строк)
**Размер:** 24 860 383 Б · **Каталоги в zip:** 0755+S_IFDIR, метки 1980-01-01 (воспроизводимая сборка) · **Дельта к 3.15.0:** +114 / 33 изменено / 0 удалено · **Файлов в пакете:** 1369
**sha256:** `4a65a44d58ded1a40f2934a87b03bfe8adbdd96cc6177af96e7b6b0b530ca02a`

# ПРИНЯТО

---

## 1. Гейт `tools/accept_3.17.0.py` (на отгружаемых байтах)

Код возврата **0**. Базовые правила 3.8.0 (подмена версии, MIN_BONES=12) — код **0**.
Итог:

```
ИТОГ: ПРИНЯТО — правила 3.8.0, S4-блоки, MIN_BONES=12 и блоки 3.17.0 пройдены.
```

Собственная дельта к принятому 3.15.0 (блок 1б, только объявленные файлы):

```
добавлено 114, изменено 33, удалено 0
  + src/main/java/com/carnis/mod/block/FleshTransitionBlock.java
  + src/main/java/com/carnis/mod/block/AbyssalMawBlock.java
  + src/main/java/com/carnis/mod/block/AcidFleshBlock.java, SpireFleshBlock.java,
    AllSeeingEyeBlock.java, NerveDomeCoreBlock.java, NerveDomeShellBlock.java,
    SentinelSpireBlock.java, ThornWhipBlock.java, ThornWhipTipBlock.java
  + src/main/java/com/carnis/mod/block/entity/*BlockEntity.java (5 шт.)
  + src/main/java/com/carnis/mod/fluid/ (GastricAcid*)
  + src/main/java/com/carnis/mod/entity/BroodLarvaEntity.java
    (+ BroodLarvaModel/Renderer, brood_larva.geo.json, brood_larva.animation.json)
  + 18 новых PNG (процедурные 16×16, одобрено владельцем 2026-11-28)
  + blockstates/models/item (48 шт.), loot_tables (11), recipes (6), damage_type/gastric_acid.json
  + patchouli entries ×2 локали (+16 файлов)
  ~ MANIFEST.txt, README.md, gradle.properties, mods.toml, lang ×2,
    HiveNetwork.java, ModBlocks/ModItems/ModCreativeTabs/ModEntities/ModBlockEntities/
    ModDamageTypes/ModFluids, PulsingHeartBlockEntity.java, StomachPoolBlockEntity.java,
    CarnisConfig.java, ClientModEvents.java, NeuroResonanceOverlay.java,
    StomachPoolRenderer.java, HypnosisEvents.java, CarnisEvents.java, AdaptationEvents.java,
    HiveSwarmCoordinator.java, StomachPoolAttractGoal.java, ModEntityEvents.java,
    tags/blocks/{carnis_blocks,hive_blocks,infectious_surfaces}.json,
    data/minecraft/tags/blocks/mineable/{hoe,pickaxe}.json, needs_{stone,iron}_tool.json
```

Ключевые блоки (все зелёные):

```
Манифест (внешний и внутренний) — сходится
2)  JSON: 548 файлов, битых 0
3)  Версия 3.17.0 в четырёх местах: 4 из 4
4)  Overlay: совпало 2 из 2
5)  image-7: код 0 · 6) A3R1: код 0 · 7) K8-S: код 0 (сирот 0)
8)  Ambient-фикс: PULSE_INTERVAL_TICKS = 450 в норме
A)  Анимации у существ реестра → код 0 (54 существа, провалов 0)
B)  Семантика громкостей → код 0
C)  core9 → код 0 (10/10; список расширен Brood Larva; shared accept_3.10.0.py не тронут)
D)  Java-ссылки на ресурсы: битых 0 из 68 (.java: 299)
E)  Наборы варианта B — полны
10) Нексус: без изменений — безопасное рождение на месте
11) SBL-пилот: без изменений
12) Биом abandoned_caves (7595 multi_noise) — без регрессий
13) Дерево достижений: 14 рубежей, без изменений
14) Документация: 3.17.0 первым, порядок версий, «+~1,5 МБ», «статус в 3.17.0»
15) Биом festered_caves (структур наследует) — без регрессий
16) Переход плоти: три блока, приоритет, «только плоть», рецепты, теги, лут, lang, журнал
17) Структуры «Отпрыски»: личинка, Пасть, кислота, узлы сети, иммунитет, конфиг
```

## 2. Что именно принималось и что пришлось исправить по ходу приёмки

- **Урон кислоты в call-site.** Первая сборка ставила в `AbyssalMawBlock` громкость
  анимации `0.9F` поверх `volume: 0.9` в sounds.json — двойное применение
  (объём 0.81), сторож 3.8.0 это поймал. Исправлено на `1.0F` (громкость — из JSON);
  после правки сторож чист («ни одно событие не задаёт громкость в двух местах»).
- **Glowmask личинки.** `brood_larva_glowmask.png` была сплошным непрозрачным
  прямоугольником с двумя цветами — не соответствует правилу Р-3. Пересобрана из
  светящегося пикселя (156,255,112) → ровно (255,92,57), 31 px, альфа бинарная.
- **Полнота анимаций личинки.** По правилам репозитория существо с кодом в игре
  обязано проходить аудит (idle/walk/attack/hurt/death, ≥4 костей в ключах).
  В `brood_larva.animation.json` добавлены `walk`, `attack`, `hurt`, `death`
  (idle/crawl/build остались; движение в игре играет `crawl` — так же, как у
  принятого `biomass_maggot`, у которого walk/attack/hurt/death тоже в файле,
  но в коде не запускаются). `brood_larva` добавлен в `04-artist/creature_registry.md`
  (9 → 10 мобов); `accept_3.17.0.py` расширяет CORE9 только для своей приёмки.
- **Тег `infectious_surfaces`** — переходная плоть является живой плотью улья,
  как и живые аналоги: добавлена во все три карнис-тега (carnis/hive/infectious).

## 3. Что проверено помимо гейта (вручную по коду)

- `.gitignore`: добавлен `06-build/3.17.0-src/` (рабочее дерево в репозиторий не попадёт).
- Конфигурация сборки: `mod_version=3.17.0` (gradle.properties), `mods.toml` ×2 — единообразно.
- Оверлей `06-build/overlay.txt`: 2 из 2 ожидаемых перекрытия сходятся.
- Регистрация: блоки (13 новых), блок-сущности, сущность, яйцо вызова,
  творческая вкладка, жидкости, тип урона, теги mineable/needs_* — все ссылки резолвятся
  (скриптовая сверка init-классов); балансы скобок и JSON: OK.
- `HiveNetwork`: новые узлы `MAW`, `ALL_SEEING_EYE`, `DOME`, `SPIRE`, `WHIP`,
  `nearestLoadedAny` (ближайший среди равнозначных органов).
- `AbyssalMawBlockEntity` — наследник `StomachPoolBlockEntity`; клиент/серверные
  тикли зарегистрированы; цель аттракта и оверлей резонанса видят Пасть наравне с Бассейном.
- Взрывной иммунитет `removeIf` (CarnisEvents): новые органические блоки добавлены.
- Lang: en_us ↔ ru_ru паритет ключей (421 = 421); advancement-дерево не менялось.

## 4. Ограничения (честно)

- Игровой тест не проводился (нет живого сервера): проверка статическая
  и компиляцией в CI; поведенческая проверка — заказчику.
- ТЗ на переходный блок отсутствует: блок описан владельцем в чате (2026-11-29),
  реализовано дословно: блок держится только на строго нижнем тире плоти
  (живая → сожжённая; огнеупорная → живая/сожжённая; окостеневшая →
  огнеупорная/живая/сожжённая), на любых других блоках не ставится и не держится;
  приоритет окостенелая > огнеупорная > живая > сожжённая; сожжённая перехода не имеет.
  Для конвертации НЕ-плоти — плотяные жилы (3.9.0), как и сказал владелец.
- У блока перехода нет ТЗ на автогенерацую: блок ставится игроком; улей сам
  переходные блоки не ставит. Если переход должен быть и «самопроизвольным»
  (улей кладёт оболочку на границе тиров) — это отдельная задача.
- Анимация `walk` добавлена ради контракта аудита (как у `biomass_maggot`);
  движение в игре воспроизводит `crawl`.
- `BroodLarvaEntity` не атакует (строитель); `attack` — необходимый по контракту
  аудита набор, не игровая механика.
- Живучесть/баланс цифр (HP 14, скорость 0.22, digest 150 тиков, лимиты Пасти,
  стоимости личинок) — дефолты авторов; ждёт заказчика в игре.

Вердикт положительный на отгружаемые байты: sha256 `4a65a44d58ded1a40f2934a87b03bfe8adbdd96cc6177af96e7b6b0b530ca02a`.
