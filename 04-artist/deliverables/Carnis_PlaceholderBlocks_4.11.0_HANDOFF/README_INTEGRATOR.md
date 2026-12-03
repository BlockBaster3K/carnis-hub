# Carnis 4.11.0 — заглушки → качественные модели · README Интегратору (ревизия 3)

**Задача Директора (ревизия 3):** брать ГОТОВЫЕ качественные текстуры мода и минимально править.
Скоуп — **3 блока**: `acid_flesh`, `carnis_web`, `abyssal_maw`.
`nerve_dome_shell` / `nerve_dome_core` — **не трогать** (заглушки выглядят хорошо).

## Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`, ветка `arena/cd54bfab-carnis-hub`.
* Пакет: `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF/` (+ `.zip`).
* Генератор: `04-artist/generators/placeholder_blocks_411.py`.
* Отчёт: `00-board/reports/artist_placeholder_blocks_4.11.0.md`.
* Промпт: `00-board/prompts/integrator_placeholder_blocks_4.11.0.md`.

## Состав пакета

```
src/main/resources/assets/carnis/
  models/block/      3 JSON (acid_flesh cube_all; carnis_web cross; abyssal_maw объёмная)
  textures/block/    4 PNG (128×128, alpha {0,255})
generators/          placeholder_blocks_411.py + flesh_palette.py + geo_render.py
previews/            7 PNG (before/after × 3 + лист текстур)
viewer/              live 3D-вьюер (Three.js) — запуск из корня пакета
README_INTEGRATOR.md · WIRING_PATCH.md · SHA256SUMS.txt
```

## Что сделано

| Блок | Подход | Результат |
|---|---|---|
| `acid_flesh` | готовая `living_flesh_0` (HD плоть мода) + кислотные точки | живая плоть с жёлто-зелёными пустулами, без стекания |
| `carnis_web` | ванильная паутина `minecraft:block/cross` + перерисовка | заражённая паутина: flesh-нити + циан-узлы, alpha |
| `abyssal_maw` | Желудочный бассейн (`stomach_pool`) + зубы + кислота | бурый пищеварительный пит + 8 клыков + зелёные кислотные пятна |

## Проводка

Скопировать `models/block/` (3) + `textures/block/` (4). **Единственная Java-правка:**
cutout render layer для `CARNIS_WEB` (паутина теперь alpha). Детально — `WIRING_PATCH.md §3`.
`nerve_dome_shell/core` не менять.

## Live 3D-вьюер

Из **корня пакета**: `python3 -m http.server 8080` → `/viewer/`. 3 блока, орбита, каркас/вращение.
Пути `../src/main/resources/assets/carnis/…`. **В jar не кладётся.** Before/after — в `previews/`.

## Приёмка

Чек-лист — `WIRING_PATCH.md §5`. Гейты: альфа {0,255}, 128×128, циан только #00FFFF. Все PASS.

## Что не трогать

`nerve_dome_shell`, `nerve_dome_core`, `stomach_pool`; GeckoLib-гео/атласы/анимации; Java-классы
(кроме cutout-строки); `fleshborn`, `skystalker`. Циан `#00FFFF` — постоянная директива.
