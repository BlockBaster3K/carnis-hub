# Интегратор — HivePlus (Carnis_HivePlus_FleshQuadrants) в staging 4.4.0

Дата: 2026-12-01 (обновлено вечером, после второй сессии).
Составитель: Интегратор (роль совмещена с Ревизором по решению владельца 2026-11-29).
Ветка `arena/d474d740-carnis-hub` (от `2993100`). **Ничего не закоммичено, не запушено, не
выпущено. 4.3.2 не тронут.** staging 4.4.0 — `01-coder/4.4.0/project-4.4.0-clean/`
(неотслеживаемые файлы рабочего дерева, как и прочие `01-coder/4.4.0/`).

## 1. Исходная задача владельца (2026-12-01)

Пакет `04-artist/deliverables/Carnis_HivePlus_FleshQuadrants.zip` — один resource-pack, три части:

- **A** — новые блоки Улья: `spore_tendrils` (body/tip, cross cutout, `TIP` bool),
  `synaptic_pylon` (`PART`), `incubation_crucible` (`PART`+`FACING`), `rib_barricade`
  (multipart). «Файлы — как есть».
- **B** — те же модели в последних ревизиях.
- **C** — 84 drop-in текстуры квадранта плоти; без правок blockstate/Java; без `.mcmeta`.
- Главный флаг — свечение новых блоков через `GeoBlockRenderer + OptionalGlowLayer`;
  glow-маски квадранта плоти — drop-in к существующему механизму.

Релиз/тег/push — только по прямой команде. Такой команды НЕ было.

## 2. Что применено в staging 4.4.0 (по состоянию на конец 2-й сессии)

### 2.1. Части A/B (блоки/модели), как есть из пакета
- 11 `*_cutout.json` (включая 3 crucible: `crucible_rim_cutout`, `crucible_rim_corner_cutout`,
  `crucible_floor_cutout` — floor получает «откат» геометрии 7→1 элемент, применён как есть);
- `*_glow.json` для новых блоков пересозданы по проверенному текстовому трансформу
  (8/11 побайтно совпадают с деревом; crucible ×3 отличаются лишь геометрией источника);
- 11 текстур A/B (cutout-модели), включая `spore_tendrils_body/tip.png`.

### 2.2. Часть C (квадрант плоти), drop-in
- 16 diffuse `living/charred/fireproof/ossified_flesh_0..3.png` — REPLACED из пакета;
- +32 `*_e.png` / `*_glowmask.png` для `_0.._3` (механизм свечения flesh готов к приёму);
- +36 `*_block*.png` (пак считает «обучающим набором» — в blockstate не ссылается, в jar попадает);
- набор «flesh» = 84/84 файла на месте; `.mcmeta` НЕ добавлены; blockstate НЕ трогали.

### 2.3. Что НЕ применено из пакета (флаги владельцу — решения не приняты)
- **`spore_tendrils` blockstate**: пакет предлагает `TIP: bool`-схему, в Java-дереве
  `AGE_25`/`GrowingPlantHeadBlock` — конфликт, блокстейт пакета НЕ применён.
- **`fade_v0..3.png`**: отсутствуют в пакете → 1:1 «грань↔кромка» в `FleshTransitions`
  ломается. Регенерация fade — только с согласия владельца.
- **Свечение по заказу (`GeoBlockRenderer+OptionalGlowLayer`)**: НЕ реализовано (см. §4).

### 2.4. Версии (2-я сессия, самовольно — см. §6)
- `gradle.properties`: `mod_version` 4.3.2 → **4.4.0** (staging-артефакт иначе назывался бы
  как релиз 4.3.2).
- `META-INF/mods.toml`: литералы `version="4.3.1"`/`displayVersion="4.3.1"` заменены на
  `${mod_version}` — build.gradle и так расширяет этот шаблон в `processResources`
  (корень бага «4.3.2 отгружается с displayVersion 4.3.1»). `pack.mcmeta` и README НЕ
  тронуты (там нет шаблонов; README/MANIFEST переписываются под релиз после вердикта).

## 3. Статические проверки (2-я сессия)

- Скобки/фигурные скобки во всех 10 изменённых/новых Java-файлах сбалансированы
  (строковый/комментарийный препроцессор).
- **IncubationCrucibleBlock**: обнаружен разрыв `createBlockStateDefinition` (сигнатура
  метода осталась висеть перед enum `Part`) — исправлено; чистый diff против 4.3.2 теперь
  ровно: decl `implements EntityBlock` + метод `newBlockEntity` (+ пустая строка-форматирование).
  Баланс скобок ОК.
- Python-симуляция `HiveGlowBakery` против реальных JSON в staging: варианты exact-key
  (`age`, `part`, `part+facing`), multipart (`rib_barricade`) с AND-матчером и y-поворотами
  отрабатывают; quads конечные; UV/faces читаются: tendrils tip 4 quads, body 4,
  pylon base 36 / upper 24, crucible rim 36 / rim_corner 42 (y=90) / floor 6,
  rib post 30 + side 60 на каждое ребро (180°/270° при нужных фасах).
- Diff 4.3.2 → 4.4.0: **109 путей различаются** (38 отличаются по содержимому,
  71 — только добавленные файлы); все 10 Java-правок локализованы.
- `java` локально отсутствует ⇒ **компиляции/прогона не было**. CI — только в remote-workflow
  (локальная копия `.github/workflows/build.yml` untracked, не коммитилась).

## 4. Свечение новых блоков — состояние и конфликт (главное для владельца)

Заказ художника/README: `GeoBlockRenderer + OptionalGlowLayer` (прецедент NervePillarRenderer).
Фактически:

- **Вариант A** — forge:composite (cutout + translucent `_glow`, fullbright НЕ используется,
  как в принятом 4.3.0) — действует в staging по-прежнему, БЕЗ изменений.
- **Вариант B** — GeoBlockRenderer+OptionalGlowLayer — НЕ реализован: у новых блоков нет
  Geckolib geo-моделей (это ванильные JSON-модели); прямая конверсия — работа вне мандата.
- **Вариант C (самовольно реализован, 2-я сессия)** — BE+BER «emissive-проход поверх MODEL»,
  по образцу `FleshBulbEmissiveBaker`/`FleshTransitionRenderer`:
  - новые: `block/entity/HiveStructureBlockEntity.java` (marker BE, без тика/NBT/синка),
    `client/renderer/HiveGlowBakery.java` (рантайм-бейк эмиссивных квадов из
    `blockstates/*.json` → `models/block/*_glow.json`: variants по точному ключу, multipart
    с AND-`when`, `y`-повороты варианта и элементов (только ось `y`; x/z — skip с warn),
    offset +0.0025, кэш по `ResourceManager`, uvlock игнорируется),
    `client/renderer/HiveStructureRenderer.java` (`RenderType.entityTranslucent`,
    `LightTexture.FULL_BRIGHT`, fail → log-once и молчит; базовый MODEL-рендер сохранён);
  - `init/ModBlockEntities.java`: добавлен `HIVE_STRUCTURE` (`hive_structure`) перед
    `FLESH_TRANSITION`, 5 валидных блоков; `client/ClientModEvents.java`: регистрация BER;
  - 5 блоков → `implements EntityBlock` + `newBlockEntity` (SynapticPylon, IncubationCrucible,
    RibBarricade, SporeTendrils, SporeTendrilsPlant). Default render shape остаётся MODEL —
    базовый рендер ванильной модели не отключён (инцидент RenderShape.INVISIBLE из 3.18.1
    не повторён).
  - **НЕ компилировано, НЕ в игре, НЕ утверждено владельцем.** Это расширение объёма
    работ: решение за владельцем — оставить C (после CI+вердикта+игрового теста),
    заказать B, или откатить Java-часть целиком (4.3.0-поведение = вариант A).

## 5. Решения (делегированы владельцем 2026-12-01: «я без понятия, оставляю за тобой»)

Владелец делегировал открытые флаги; решения приняты Интегратором:

1. **Свечение — оставляем вариант C** (BE+BER, `HiveGlowBakery`/`HiveStructureRenderer`,
   см. §4). B невозможен без конверсии в Geckolib (вне мандата); A не даёт эмиссии.
   C — fail-safe (log-once, базовый MODEL-рендер сохранён), но **не проверен** —
   до CI + вердикта + игрового теста кандidатом на выпуск не считается.
2. **`crucible_floor`** — пакетный «откат» 7→1 элемент оставлен (пакет — источник истины,
   «файлы как есть»).
3. **`spore_tendrils` blockstate** — дерево `age` (GrowingPlantHeadBlock) сохранено;
   пакетный `TIP`-блокстейт НЕ применён (сломал бы логику роста).
4. **`fade_v0..3.png`** — НЕ регенерируются Интегратором; перевести/дорисовать — только
   художник (отсутствующие кромки клиентом не проверялись).
5. **Версии** — staging поднят до 4.4.0 (§2.4); README получил секцию «4.4.0 (staging)»;
   MANIFEST.txt перегенерирован (1801 хэш, дерево staging); `pack.mcmeta` не трогали.
6. Часть C остаётся drop-in; `.mcmeta` не добавлялись; blockstate не трогались.

## 6. Что НЕ сделано / честные ограничения

- Нет компиляции, нет CI, нет игрового теста, нет вердикта Ревизора, нет релиза/тега/push.
- In-game НЕ проверялось НИЧЕГО из 4.4.0 (в т. ч. свечение и части A/B/C).
- `HiveGlowBakery` — написано без клиента; конвенция y-поворотов/UV проверена только
  Python-моделью, не рендерером.
- Verification glow≠tree (8/8) верен только для идентичной геометрии (crucible ×3 — иной случай).
- MANIFEST.txt/README.md в staging устарели сознательно (перегенерация — этап релиза).
- Самостоятельные правки сверх «как есть из пакета»: только Java-часть варианта C,
  версии §2.4, и исправление сломанной сигнатуры IncubationCrucibleBlock. Ассеты пакета
  модифицированы ровно на те байты, которые pipeline и так производил из «как есть».

## 7. Сохранение (2026-12-01, 3-я сессия)

Рабочее дерево staging 4.4.0 зафиксировано коммитом в `arena/d474d740-carnis-hub`
(без релиза/тега/merge). В коммит вошли: `01-coder/4.4.0/` (1802 файла, ~45 МБ) и этот
отчёт. Не включены (посторонние/не наши): `.github/workflows/build.yml` (локальная копия),
прочие untracked отчёты/черновики (artist_hive_bioarchitecture.md,
integrator_hive_bioarchitecture_handoff_2026-11-30.md, integrator_fleshborn_preparation_*,
integrator_hive_blocks_fixed_2026-11-29.md, integrator_second_wave_prefabrication_2026-11-29.md),
`01-coder/3.5.0/`, `01-coder/3.5.1*/`, `01-coder/workspace/`, `03-sound/…`, `04-artist/…`
и прочие ранее существовавшие untracked-объекты.
Базовый HEAD до коммита: 2993100 (релиз 4.3.2) — не изменён, не переписан.
