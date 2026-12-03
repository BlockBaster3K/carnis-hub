# Carnis 4.11.0 — заглушки → качественные модели · README Интегратору

**Задача Директора:** найти ВСЕ блоки-заглушки в 4.11.0 (названы `acid_flesh`, `carnis_web`)
и сделать качественные модели. Аудит нашёл **13 блоков** (12 заглушек + 1 fallback-иконка).

## Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`, ветка `arena/cd54bfab-carnis-hub`.
* Базовый коммит: `102ac96` (предыдущая задача — редизайн 3 хоррор-блоков — уже влита).
* Пакет: `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF/` (+ `.zip`).
* Генератор: `04-artist/generators/placeholder_blocks_411.py` (повторяемый, гейты внутри).
* Отчёт: `00-board/reports/artist_placeholder_blocks_4.11.0.md`.
* Промпт Интегратору: `00-board/prompts/integrator_placeholder_blocks_4.11.0.md`.

## Состав пакета

```
src/main/resources/assets/carnis/
  models/block/      10 JSON (3 cube_all + 6 объёмных + all_seeing_eye fallback)
  textures/block/    18 PNG (128×128, alpha {0,255})
generators/          placeholder_blocks_411.py + flesh_palette.py + geo_render.py
previews/            27 PNG (before/after по 13 блокам + лист текстур)
viewer/              live 3D-вьюер vanilla-моделей (Three.js) — запуск из корня пакета
README_INTEGRATOR.md
WIRING_PATCH.md      ← карта «откуда→куда», поблочная проводка, чек-лист
SHA256SUMS.txt
```

## Что сделано (аудит → результат)

**Кубы-терраин (cube_all, HD-текстура):** `acid_flesh`, `spire_flesh`, `nerve_dome_shell`,
`synapse_node`*, `incubation_cyst`*, `purifier_lamp`* (*— datagen `cubeAll`, сдаются только текстуры).

**Объёмные vanilla-модели:** `carnis_web` (был сплошной куб → сеть-ловушка, 42 el),
`abyssal_maw` (был куб → открытый зев с зубами, 45 el; кислота BER теперь видна),
`stomach_pool` (плоть стен + HD-кислота, 12 el), `biomass_remains` (дебрис, 17 el).

**Fallback-иконки (в мире GeckoLib HD не тронут):** `nerve_dome_core` (мини-купол),
`sentinel_spire` (игла с маяком), `all_seeing_eye` (глаз на стебле).

**Не заглушки (вне скоупа):** `flesh_veins*` (MultifaceBlock, прошлая арт-работа),
`thorn_whip_tip` (INVISIBLE), жидкости `gastric_acid`/`tainted_sludge` (ванильный fluid-формат),
HD-кубы `calcified_stone*`/`porous_bone*`/`veined_soil*`/`necrotic_log*`/`spore_membrane_leaves*` (уже 128²).

## Ключевые находки аудита

1. `carnis_web` рендерился **сплошным кубом** с текстурой-мишенью вместо сети.
2. `abyssal_maw` — куб, а `StomachPoolRenderer` рисует кислоту на y≈0.65 **внутри** куба → не видна.
   Новая модель — открытая полость 2..14, точно под inset BER-а (0.126–0.874).
3. `stomach_pool.png` был 16×64 (4 кадра), BER растягивал **все 4 кадра** на quad (mcmeta к raw
   `entityTranslucent` не применяется). Новая — однокадровая 128², mcmeta удалён.
4. `synapse_node`/`incubation_cyst`/`purifier_lamp` — datagen `cubeAll` с 16² текстурами
   (модели генерятся при сборке, в clean-zip их нет). Тоже заглушки.

## Проводка

**Java-код не меняется.** Скопировать `models/block/` + `textures/block/`, удалить
`stomach_pool.png.mcmeta`, перегенерировать datagen (`runData`). Детально — `WIRING_PATCH.md`.

## Live 3D-вьюер

Из **корня пакета**:
```
python3 -m http.server 8080
```
Открыть `/viewer/` — орбитальный просмотр всех 10 моделей с HD-текстурами, переключатель блоков,
каркас/текстура. Вьюер использует относительные пути `../src/main/resources/assets/carnis/…`.
**В jar не кладётся** — только для приёмки. Статичные before/after — в `previews/`.

## Приёмка

См. чек-лист в `WIRING_PATCH.md §5`. Гейты генератора: альфа {0,255}, 128×128, ссылки текстур
разрешаются, элементы не вырождены, циан только #00FFFF (+тёмный ореол). Все PASS.

## Что не трогать

`fleshborn`, `skystalker`; GeckoLib-гео/атласы/анимации блоков в мире; Java-классы;
`flesh_veins*`; жидкости. Циан `#00FFFF` на нервах/синапсах — постоянная директива.
