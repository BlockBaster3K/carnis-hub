# Carnis 4.11.0 — заглушки → качественные модели · README Интегратору (ревизия 5)

**Задача Директора:** брать ГОТОВЫЕ качественные текстуры (мода/ваниль) и минимально править.
Скоуп — **3 блока**: `acid_flesh`, `carnis_web`, `abyssal_maw`.
`nerve_dome_shell` / `nerve_dome_core` — **не трогать** (заглушки выглядят хорошо).
**Ревизия 5:** исправлен z-fighting у `abyssal_maw` (основания клыков смещены, грани не компланарны стене).

## Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`, ветка `arena/cd54bfab-carnis-hub`.
* Пакет: `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF/` (+ `.zip`).
* Генератор: `04-artist/generators/placeholder_blocks_411.py`.
* Отчёт: `00-board/reports/artist_placeholder_blocks_4.11.0.md`.
* Промпт: `00-board/prompts/integrator_placeholder_blocks_4.11.0.md`.

## Состав пакета

```
src/main/resources/assets/carnis/
  models/block/      3 JSON (acid_flesh cube_all; carnis_web cross; abyssal_maw объёмная 41 el)
  textures/block/    4 PNG (acid_flesh 128²; carnis_web/abyssal_maw/abyssal_maw_teeth 16²; alpha {0,255})
generators/          placeholder_blocks_411.py + flesh_palette.py + geo_render.py + reference/vanilla/cobweb.png
previews/            7 PNG (before/after × 3 + лист текстур)
viewer/              live 3D-вьюер (Three.js) — запуск из корня пакета
README_INTEGRATOR.md · WIRING_PATCH.md · SHA256SUMS.txt
```

## Что сделано

| Блок | Подход | Результат |
|---|---|---|
| `acid_flesh` | готовая `living_flesh_0` (HD плоть мода) + кислотные точки | живая плоть с жёлто-зелёными пустулами, без стекания |
| `carnis_web` | **ванильная `cobweb.png` 16×16** (`minecraft:block/cross`) + частичная перекраска | классическая паутина: заражённый край красный, противоположный **белый**, 3 циан-узла |
| `abyssal_maw` | **готовая `stomach_pool_0` 16×16** + клыки + немного кислоты | желудочный бассейн + 12 клыков из слоновой кости + мелкие кислотные пятна; **без z-fighting** |

## Проводка

Скопировать `models/block/` (3) + `textures/block/` (4). **Единственная Java-правка:**
cutout render layer для `CARNIS_WEB` (паутина alpha). Детально — `WIRING_PATCH.md §3`.
`nerve_dome_shell/core` не менять.

## Live 3D-вьюер

Из **корня пакета**: `python3 -m http.server 8080` → `/viewer/`. 3 блока, орбита, каркас/вращение.
Боксы рендерятся `FrontSide` (как в игре, без z-fighting), cross-плоскости паутины — `DoubleSide`.
Пути `../src/main/resources/assets/carnis/…`. **В jar не кладётся.** Before/after — в `previews/`.

## Приёмка

Чек-лист — `WIRING_PATCH.md §5`. Гейты: альфа {0,255}, циан только #00FFFF,
acid_flesh 128² / web/maw/teeth 16², **z-fighting (компланарные пары) = 0**. Все PASS.

## Что не трогать

`nerve_dome_shell`, `nerve_dome_core`, `stomach_pool`; GeckoLib-гео/атласы/анимации; Java-классы
(кроме cutout-строки); `fleshborn`, `skystalker`. Циан `#00FFFF` — постоянная директива.
