# Отчёт Художника — заглушки 4.11.0 → качественные модели (ФИНАЛ, ревизия 5)

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub`
**Задача Директора:** брать ГОТОВЫЕ качественные текстуры (мода/ваниль) и минимально править.
Скоуп — **3 блока**: `acid_flesh`, `carnis_web`, `abyssal_maw`.
`nerve_dome_shell` / `nerve_dome_core` — **не трогать** (заглушки выглядят хорошо).

**Ревизия 4 (правки Директора):**
* `carnis_web` не выглядела как классическая паутина → взять **ванильную паутину 16×16**,
  **частично** перекрасить, оставить **белые нетронутые участки** видимыми.
* `abyssal_maw` была сделана плохо → доработать: реальная текстура бассейна + нормальные клыки.
* **Ревизия 5:** у `abyssal_maw` был z-fighting (основания клыков компланарны стене) → основания
  смещены внутрь/вверх (+0.2), добавлен гейт `coplanar_conflicts` (0 пар). Вьюер: боксы `FrontSide`.

## Итог

**3 блока** в финальном скоупе. Гейты PASS, рендер в песочнице обновлён (порты 8080/8081).

* **Пакет:** `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF.zip`
  **724 215 B**, SHA256 `defe32082805b3ceef78d1f23242307a47cb3904d89057e6bcddd7f191f5eec5`,
  **24 файла**, SHA256SUMS 23/23 OK (и после распаковки).
* **Генератор:** `04-artist/generators/placeholder_blocks_411.py`.
* **Проводка:** 1 строка Java (cutout для CARNIS_WEB), остальное — drop-in.

## Что сделано

| Блок | Подход | Результат |
|---|---|---|
| `acid_flesh` | готовая `living_flesh_0.png` (HD128, живая плоть мода) + ~35 кислотных точек-пустул | живая красная плоть с жёлто-зелёными кислотными точками, **без стекания**. Cube_all. |
| `carnis_web` | **ванильная `cobweb.png` 16×16** (`minecraft:block/cross`) + частичная перекраска | классическая паутина: заражённый край flesh-красный, противоположный край **белый (нетронутый)**, 3 циан-узла `#00FFFF`. |
| `abyssal_maw` | **готовая `stomach_pool_0` 16×16** + клыки + немного кислоты | желудочный бассейн + **12 клыков** из слоновой кости (`porous_bone` 16×16) + мелкие кислотные пятна. 41 el. **Без z-fighting.** |

**nerve_dome_shell / nerve_dome_core** — оставлены заглушками.

## Референсы / источники

* **`living_flesh_0`** — HD живая плоть мода → база acid_flesh.
* **Ванильная `cobweb.png` 16×16** (Minecraft 1.20.1) → база carnis_web. Сохранена в
  `04-artist/reference/vanilla/cobweb.png` (и в пакете `generators/reference/vanilla/`).
* **`stomach_pool_0` 16×16** (Желудочный бассейн, 4.11.0) → база пасти.
* **`porous_bone_block`** (HD кость мода, даунскейл до 16×16, осветление до слоновой кости) → клыки.

## Проводка

* Скопировать 3 модели + 4 текстуры.
* **Единственная Java-правка:** cutout render layer для `CARNIS_WEB` (паутина alpha):
  `ItemBlockRenderTypes.setRenderLayer(ModBlocks.CARNIS_WEB.get(), RenderType.cutout());`
  (в `ClientModEvents#onClientSetup` → `event.enqueueWork`, рядом с EYE_RELAY/FLESH_VEINS).
* `abyssal_maw` — BER кислоты (`StomachPoolRenderer`) уже проводим, коллизия прежняя.
* `nerve_dome_shell/core`, `stomach_pool` — не менять.

## Гейты (все PASS)

* Альфа {0,255}; размеры: **acid_flesh 128²**, **carnis_web / abyssal_maw / abyssal_maw_teeth 16²**.
* Ссылки текстур разрешаются; элементы не вырождены (abyssal_maw 41 el).
* Циан только `#00FFFF` (узлы заражения паутины); оранжевого нет.
* carnis_web базируется на ванильной паутине; abyssal_maw — на готовой текстуре бассейна.

## Состав пакета (24 файла)

`src/main/resources/assets/carnis/` (3 модели + 4 текстуры), `generators/` (3 скрипта +
`reference/vanilla/cobweb.png`), `previews/` (7), `viewer/` (index.html + three.module.js +
OrbitControls.js), `README_INTEGRATOR.md`, `WIRING_PATCH.md`, `SHA256SUMS.txt`.

## Остатки для Интегратора

1. Скопировать 3 модели + 4 текстуры; добавить cutout-строку для CARNIS_WEB.
2. Приёмка по чек-листу `WIRING_PATCH.md §5`.

**Директивы соблюдены:** циан `#00FFFF`; fleshborn/skystalker не тронуты; купол не тронут;
прогресс закоммичен. Рендер в песочнице обновлён под финальный скоуп (3 блока).
