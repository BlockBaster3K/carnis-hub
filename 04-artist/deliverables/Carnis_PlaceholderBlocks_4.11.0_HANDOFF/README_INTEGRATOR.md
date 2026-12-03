# Carnis 4.11.0 — заглушки → качественные модели · README Интегратору (финальный скоуп)

**Задача Директора (ревизия 2):** доработать только `acid_flesh` (живая плоть + стекающая кислота),
`nerve_dome_shell` и `nerve_dome_core` (схоже с оригиналом; референс — Нервный Столп, эволюция
Столп → Купол), `abyssal_maw` (намного красивее). `carnis_web` оставлен из ревизии 1.
Остальные 8 блоков убраны из скоупа.

## Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`, ветка `arena/cd54bfab-carnis-hub`.
* Пакет: `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF/` (+ `.zip`).
* Генератор: `04-artist/generators/placeholder_blocks_411.py` (повторяемый, гейты внутри).
* Отчёт: `00-board/reports/artist_placeholder_blocks_4.11.0.md`.
* Промпт: `00-board/prompts/integrator_placeholder_blocks_4.11.0.md`.

## Состав пакета

```
src/main/resources/assets/carnis/
  models/block/      5 JSON (acid_flesh, nerve_dome_shell — cube_all;
                     carnis_web, abyssal_maw, nerve_dome_core — объёмные)
  textures/block/    7 PNG (128×128, alpha {0,255})
generators/          placeholder_blocks_411.py + flesh_palette.py + geo_render.py
previews/            11 PNG (before/after × 5 + лист текстур)
viewer/              live 3D-вьюер (Three.js) — запуск из корня пакета
README_INTEGRATOR.md · WIRING_PATCH.md · SHA256SUMS.txt
```

## Что сделано

| Блок | Результат |
|---|---|
| `acid_flesh` | живая красная плоть + стекающая кислота (потёки с «каплями», карманы, глянец) + циан-нервы |
| `nerve_dome_shell` | пурпурный панцирь как оригинал купола + магента-узлы + циан-нервы (стиль Нервного Столпа) |
| `nerve_dome_core` | fallback-иконка: рёберный купол (база + 6 рёбер + кейстоун + магента→циан ядро), 28 el |
| `abyssal_maw` | сочная плоть зева + губа-валик + 8 изящных клыков + складки, 47 el; кислота BER видна |
| `carnis_web` | орбовидная сеть-ловушка, 42 el (оставлена) |

**Референсы:** оригинальный `nerve_dome.geo`/`nerve_dome.png` (пурпурный рёберный купол) и
`nerve_pillar` (красная плоть + циан-нервные колонны) — купол эволюционирует из Столпа.

## Проводка

**Java-код и mcmeta не меняются.** Скопировать `models/block/` (5) + `textures/block/` (7).
Детально — `WIRING_PATCH.md`. Купол в мире (GeckoLib `nerve_dome.geo`) не трогать.

## Live 3D-вьюер

Из **корня пакета**: `python3 -m http.server 8080` → открыть `/viewer/`.
Орбитальный просмотр 5 блоков, переключатель слева, каркас/вращение снизу. Пути относительные
`../src/main/resources/assets/carnis/…`. **В jar не кладётся.** Статичные before/after — в `previews/`.

## Приёмка

Чек-лист — `WIRING_PATCH.md §4`. Гейты генератора: альфа {0,255}, 128×128, ссылки текстур
разрешаются, циан только #00FFFF. Все PASS.

## Что не трогать

`fleshborn`, `skystalker`; GeckoLib-гео/атлас/анимация купола в мире; Java-классы;
убранные из скоупа блоки. Циан `#00FFFF` на нервах — постоянная директива.
