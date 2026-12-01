# ПРОМПТ ИНТЕГРАТОРУ — БИО-АРХИТЕКТУРА И ФЛОРА УЛЬЯ (ЧАСТЬ 1)

**От:** Artist · **Дата:** 2026-11-30 · **Приоритет:** ВЫСОКИЙ
**Пакет:** `04-artist/deliverables/Carnis_HiveBioarchitecture.zip`
**SHA256:** `196effd0e2f9a43c159e458e27761c907abc7a014b6d6f2d6d19618d8fac4be3` · 53 записи · 81 199 B

> **Ревизия по замечаниям Директора (4 дефекта):** свойства/blockstates НЕ
> изменились, изменилась геометрия моделей. (1) `spore_tendrils` теперь
> **cross-модель** (две плоскости под 45°, `rotation` элемента, пиксель-арт с
> прозрачным фоном) — `render_type: cutout` обязателен, альфа-отсечение как у
> ванильных растений; collision можно оставить пустым/тонким. (2) `incubation_crucible`
> rim/corner — **сплошные герметичные стенки** (без щелей). (3) `rib_barricade_post`
> — искривлённое серповидное ребро (не прямой столб), кость светлее. (4) `synaptic_pylon`
> — устранён Z-Fighting (нахлёст сегментов 0.2, упоры выступают). Подробности —
> отчёт §6.3.
>
> **Ревизия 2 (ещё 2 дефекта):** (1) котлован «прозрачные части» = Z-Fighting
> накладного рельефа дна на базе — дно теперь сплошная плита (поры в текстуре/
> glow), rim/corner разнесены зазором 0.1; аудит компланарности 0 пар. (2) жгуты
> имели разрывы на стыках блоков — текстура теперь бесшовно тайлится по вертикали
> (периодическая волна, полная высота). Свойства/blockstates не менялись. §6.4.
**Отчёт Artist:** `00-board/reports/artist_hive_bioarchitecture.md`
**Целевая версия:** MC 1.20.1 / Forge / GeckoLib 4.4.4 (jar 3.7.3)

---

## 0. Что сдано и формат

4 структуры Улья, возводимые Личинками-Отпрысками, **11 ванильных Java-моделей
блоков** (`elements`, НЕ Bedrock geo). Решение Директора: формат Java, всё
свечение циан `#00FFFF`, текстуры 64×64. Пункты ТЗ про `format_version 1.12.0`,
тексель 1:1 и Р-3 отменены (см. отчёт §0).

Состав ZIP:
```
assets/carnis/models/block/{11 моделей}.json
assets/carnis/models/item/{spore_tendrils,synaptic_pylon,incubation_crucible,rib_barricade}.json
assets/carnis/blockstates/{spore_tendrils,synaptic_pylon,incubation_crucible,rib_barricade}.json
assets/carnis/textures/block/{11×3 PNG: diffuse + _glowmask + _e}
pack.mcmeta (pack_format 15)
```

Модели: `parent: minecraft:block/block`, `render_type: minecraft:cutout`,
UV всех граней в [0,16] (4 px/воксель при 64×64). Альфа строго {0,255}.
Item-модели несут полные display-трансформы по конвенции jar
(`models/item/nerve_pillar.json`).

---

## 1. Регистрация блоков (ModBlocks)

Образец репо — `init/ModBlocks.java:36–38` (`FLESH_VEINS`), `:45–46` (`FLESH_BULB`):
```java
public static final RegistryObject<Block> SPORE_TENDRILS = BLOCKS.register(
    "spore_tendrils", () -> new SporeTendrilsBlock(
        BlockBehaviour.Properties.copy(Blocks.WEEPING_VINES).noCollission().randomTicks()));
public static final RegistryObject<Block> SYNAPTIC_PYLON = BLOCKS.register(
    "synaptic_pylon", () -> new SynapticPylonBlock(
        BlockBehaviour.Properties.copy(Blocks.CRIMSON_STEM).strength(2.0F)));
public static final RegistryObject<Block> INCUBATION_CRUCIBLE = BLOCKS.register(
    "incubation_crucible", () -> new IncubationCrucibleBlock(
        BlockBehaviour.Properties.copy(Blocks.CRIMSON_STEM).strength(2.5F)));
public static final RegistryObject<Block> RIB_BARRICADE = BLOCKS.register(
    "rib_barricade", () -> new RibBarricadeBlock(
        BlockBehaviour.Properties.copy(Blocks.NETHER_BRICK_FENCE).strength(2.0F)));
```
`Properties.copy(...)` — отправная точка; силу/звук/свет подобрать под гейм-дизайн.

---

## 2. Свойства и blockstates (4 блока)

### 2.1 `spore_tendrils` — свисающая флора
- **Свойство:** `TIP = BooleanProperty.create("tip")` (прецедент
  `FleshBulbBlock.java:35` `HANGING`).
- blockstate: `tip=false`→`spore_tendrils_body`, `tip=true`→`spore_tendrils_tip`.
- **Логика:** крепится к потолку, растёт вниз (аналог `WeepingVinesBlock`).
  Нижний сегмент = `tip=true`, проходные = `tip=false`. При росте вниз предыдущий
  tip становится body. `canSurvive` — опора сверху (плоть/кость), прецедент
  `CreepingTendrilsBlock.java:51–56`. `getStateForPlacement` —
  `FleshBulbBlock.java:57–62`.
- `registerDefaultState(stateDefinition.any().setValue(TIP, true))`,
  `createBlockStateDefinition(b -> b.add(TIP))` — образец `FleshBulbBlock.java:41,43`.

### 2.2 `synaptic_pylon` — спиральная колонна
- **Свойство:** `PART = EnumProperty.create("part", PylonPart.class)`,
  `PylonPart implements StringRepresentable` = `BASE, LOWER, UPPER, CROWN`
  (имена `base/lower/upper/crown`).
- blockstate: `part=base`→`pylon_base`, … `part=crown`→`pylon_crown`.
- **Логика сборки:** башня 3–5 блоков. Игрок/Личинка ставит `base`; при
  клике/росте вверх добавляются `lower` (повторяем 1–3 раза), затем `upper`,
  затем `crown`. Высота 3 = base+upper+crown; 5 = base+lower×2+upper+crown.
  Сужение к небу заложено в габариты (14→10→6→8 вокселей).
- Альтернатива: один блок-«семя», который при росте сам выставляет PART
  соседним блокам вверх (гейм-логика Интегратора).

### 2.3 `incubation_crucible` — котлован
- **Свойства:** `PART = EnumProperty.create("part", CruciblePart.class)` =
  `RIM, CORNER, FLOOR`; `FACING = DirectionProperty` (horizontal).
- blockstate: `part=rim`→`crucible_rim`, `part=corner`→`crucible_rim_corner`,
  `part=floor`→`crucible_floor`.
- **Конвенция поворота (ВАЖНО):**
  - `rim`: модель парапета смотрит на **ЮГ (+z)**; `facing` = внешняя нормаль
    парапета. Таблица: `south→y=0, west→90, north→180, east→270`.
  - `corner`: модель занимает угол **ВОСТОК+ЮГ**; `facing` = первая стенка,
    вторая на 90° по часовой. Таблица: `east→0 (ЮВ), south→90 (ЮЗ),
    west→180 (СЗ), north→270 (СВ)`.
  - `floor`: без поворота.
  - Поворот Minecraft `y` — по часовой сверху (north→east при 90°).
- **Сборка чаши 3×3 / 5×5:** углы = CORNER, борта = RIM (нормаль наружу),
  центр = FLOOR. Пример 3×3 (gx,gz от 0):
  ```
  (0,0)=CORNER facing=west   (1,0)=RIM facing=north   (2,0)=CORNER facing=north
  (0,1)=RIM facing=west      (1,1)=FLOOR              (2,1)=RIM facing=east
  (0,2)=CORNER facing=south  (1,2)=RIM facing=south   (2,2)=CORNER facing=east
  ```
  Для 5×5 — то же правило по периметру, центр 3×3 = FLOOR.
- **Гейм-логика:** котлован варит желудочный сок, зарождаются автохтонные мобы.
  FLOOR — заглубленный (4.2 вокселя), под заливку жидкости. Логика варки/спавна —
  Интегратор (BlockEntity или тик блока).

### 2.4 `rib_barricade` — соединяемая био-ограда
- **Свойства:** `NORTH/EAST/SOUTH/WEST = BooleanProperty` (как `FenceBlock`).
- blockstate: **multipart** — `post` всегда; `side` при `north/east/south/west=true`
  с поворотом `y=0/90/180/270`, `uvlock:true`.
- **Логика соединения:** в моде **нет fence-подобного блока** (grep по
  `FenceBlock/CrossCollisionBlock/IronBarsBlock/PipeBlock` пуст) — соединение
  пишется с нуля. Рекомендация: `extends FenceBlock` (ваниль) либо
  `CrossCollisionBlock` — они дают `getStateForPlacement`/`updateShape`/
  `connectsTo` бесплатно. Переопределить `connectsTo(BlockState)`: соединяться
  с другими `rib_barricade` и прочными блоками. Модель `side` ориентирована на
  СЕВЕР (z 0..8), как ванильный fence side.
- Стойка 24 вокселя (1.5 блока) — collision shape учесть (ваниль fence = 1.5 блока).

---

## 3. BlockItem + creative tab

Образец — `init/ModItems.java:32–33`:
```java
public static final RegistryObject<Item> SPORE_TENDRILS = ITEMS.register("spore_tendrils",
    () -> new BlockItem(ModBlocks.SPORE_TENDRILS.get(), new Item.Properties()));
// … synaptic_pylon, incubation_crucible, rib_barricade аналогично
```
Для organic-tooltip — `OrganicTooltipBlockItem` (`ModItems.java:33`).
Creative tab — `init/ModCreativeTabs.java`, добавить 4 item через `accept(...)`.
Item-модели уже в ZIP (`models/item/<block>.json`, parent на блок-модель).

---

## 4. СВЕЧЕНИЕ БЛОКОВ — ГЛАВНЫЙ ИНТЕГРАЦИОННЫЙ ФЛАГ

**Проблема:** в jar glow работает ТОЛЬКО через `GeoBlockRenderer` +
`OptionalGlowLayer` на BlockEntity:
```java
// NervePillarRenderer.java:9–12
public final class NervePillarRenderer extends GeoBlockRenderer<NervePillarBlockEntity> {
    public NervePillarRenderer(BlockEntityRendererProvider.Context context) {
        super(new NervePillarModel());
        addRenderLayer(new OptionalGlowLayer<>(this));   // ← читает _glowmask.png
    }
}
```
Регистрация BER — `client/ClientModEvents.java:54–61`
(`event.registerBlockEntityRenderer(ModBlockEntities.NERVE_PILLAR.get(),
NervePillarRenderer::new)`).

**Мои Java-модели без BlockEntity** → `_glowmask.png`/`_e.png` инертны по
умолчанию. Циан-свечение (борозда шпиля, узел короны, поры котлована, капли
бастиона, точки спор) НЕ загорится само.

**Варианты решения (выбор Интегратора):**
- **A. Кастомный emissive RenderType.** Зарегистрировать `RenderType` с
  emissive-текстурой (`_glowmask.png`), применить через `render_type` модели
  либо `BakedModel`-обёртку, добавляющую glow-проход. Сохраняет Java-модели
  (решение Директора), BlockEntity не нужен. Рекомендуется.
- **B. BlockEntity + GeoBlockRenderer на каждый светящийся блок.** Повторяет
  паттерн `NervePillarRenderer`, но требует geo-моделей (противоречит решению
  Директора о Java-формате) и BlockEntity на 11 блоков. Тяжёлый путь.
- **C. Отложить glow.** Сдать блоки без свечения, glow — отдельным заходом.

Artist рекомендует **A**: ассет уже содержит `_glowmask.png` (циан-only),
нужен лишь клиентский хук чтения. `OptionalGlowLayer.java:39–40` выводит путь
`_glowmask.png` из пути текстуры — логику можно переиспользовать.

---

## 5. Чек-лист приёмки Интегратора

- [ ] 4 блока зарегистрированы в `ModBlocks`, 4 BlockItem в `ModItems`, creative tab.
- [ ] Свойства объявлены: TIP (bool), PART pylon (enum), PART crucible (enum) +
      FACING, NORTH/EAST/SOUTH/WEST barricade (bool).
- [ ] blockstates из ZIP резолвятся (16 ссылок + 4 item — проверено Artist, Exit 0).
- [ ] Повороты котлована соответствуют §2.3 (rim/corner таблицы).
- [ ] Логика роста жгутов вниз (tip→body при удлинении).
- [ ] Логика сборки шпиля (base→lower×N→upper→crown, 3–5 блоков).
- [ ] Логика соединения бастиона (FenceBlock/CrossCollisionBlock, connectsTo).
- [ ] Сборка котлована 3×3/5×5 (corner+rim+floor), варка/спавн мобов.
- [ ] **Свечение:** выбран вариант §4 (рекомендуется A), циан-маски читаются.
- [ ] Текстуры 64×64 загружаются корректно (4 px/воксель), cutout-альфа работает.
- [ ] Дашборд Artist сверен с in-game рендером (стыковка стейтов, связка бастиона).

---

## 6. Флаги Директору (не решается Интегратором молча)

1. **Accept-скрипты репо не покрывают Java-модели блоков.** `glow_check.py`,
   `alpha_audit.py`, `geo_pairs_d5.py`, `check_entities_tz3_rev31.py` заточены
   под entity/geo и ростер `infected_*` → ложные проходы/Exit 2. Artist использовал
   собственный `hive_bio_validate.py` (гейты G1–G8, Exit 0). Accept-скрипты не
   правились (standing instruction).
2. **Дефект прошлой сдачи:** `04-artist/blockmodels/tendon_spikes.json`
   (пакет `master_overhaul_step3.py`) — UV до 64.0 при допустимых 0..16
   (множитель `texsize/16` в `face_uv`). Новый пакет дефект не повторяет
   (UV обрезаны в [0,16]). Чужой ассет не редактировался.
3. **Свечение блоков** (§4) — требует архитектурного решения Интегратора;
   ассет glow-маски поставил, рендер-хук — вне зоны Artist.

---

## 7. Воспроизведение пакета (Artist)

```bash
.venv/bin/python 04-artist/generators/hive_bioarchitecture.py   # 11 моделей + текстуры + blockstates
.venv/bin/python 04-artist/tools/hive_bio_validate.py           # гейты G1–G8, Exit 0
.venv/bin/python 04-artist/tools/hive_bio_preview.py            # дашборд 4 сцены
.venv/bin/python 04-artist/tools/pack_hive_bio.py               # ZIP ×2, SHA идентичны
```
Детерминизм подтверждён: 52 файла пакета, повторный проген → SHA идентичны;
двойная сборка ZIP → SHA идентичны.
