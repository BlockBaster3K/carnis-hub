# ПРОМПТ ИНТЕГРАТОРУ — заглушки 4.11.0 → качественные модели (ФИНАЛЬНЫЙ СКОУП)

Ты — Интегратор мода Carnis (MC 1.20.1, Forge 47.1.0+, GeckoLib обязателен). Художник доработал
**5 блоков-заглушек** версии 4.11.0 (скоуп сужен Директором). Влей пакет. **Java-код и mcmeta не
меняются** — только ресурсы.

## §0. Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`. Ветка Художника: `arena/cd54bfab-carnis-hub`.
* Пакет: `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF/` и `.zip`.
* ZIP: **1 293 754 B**, SHA256 `68570766d6cc5df7b9aa6b055109e32392ba4d93c70f96c2d10f27fd183025f9`, 32 файла.
* Генератор: `04-artist/generators/placeholder_blocks_411.py`. Отчёт: `00-board/reports/artist_placeholder_blocks_4.11.0.md`.

## §1. Откуда → куда + git

```bash
git fetch origin
H=04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF
DST=01-coder/<проект-4.11.0>/src/main/resources/assets/carnis   # уточни путь проекта
cp $H/src/main/resources/assets/carnis/models/block/*.json   $DST/models/block/
cp $H/src/main/resources/assets/carnis/textures/block/*.png  $DST/textures/block/
```
Сверь целостность: `cd $H && sha256sum -c SHA256SUMS.txt` → 31/31 OK.

## §2. Состав

* `models/block/` — 5 JSON: `acid_flesh`, `nerve_dome_shell` (cube_all);
  `carnis_web`, `abyssal_maw`, `nerve_dome_core` (объёмные).
* `textures/block/` — 7 PNG 128×128, alpha {0,255}:
  `acid_flesh`, `nerve_dome_shell`, `nerve_dome_core`, `abyssal_maw`, `abyssal_maw_teeth`,
  `carnis_web`, `carnis_web_node`.
* `generators/`, `previews/` (11), `viewer/` (live 3D), `README_INTEGRATOR.md`, `WIRING_PATCH.md`, `SHA256SUMS.txt`.

## §3. Поблочная проводка

* **acid_flesh** — cube_all, живая плоть + стекающая кислота. Замени модель+текстуру.
* **nerve_dome_shell** — cube_all, пурпурный панцирь (оригинал купола + стиль Нервного Столпа).
* **nerve_dome_core** — fallback item/партиклы (рёберный купол + ядро). В мире рисуется BER из
  `geo/block/nerve_dome.geo.json` + `nerve_dome.png` — **гео/атлас/анимацию НЕ трогать**.
  Меняется только fallback-модель + текстура `nerve_dome_core.png`.
* **abyssal_maw** — открытый зев (полость 2..14). `StomachPoolRenderer` (BER кислоты) уже
  зарегистрирован — кислота видна. `COLLISION_SHAPE`/`OUTLINE_SHAPE`/`RenderShape.MODEL` не менять.
* **carnis_web** — сеть-ловушка, сплошные кубоиды → **solid layer, cutout НЕ регистрировать**.
  `Properties.copy(COBWEB)` уже `noCollission`. Временная (8 с), `entityInside` не трогать.

## §4. Что НЕ трогать

* Java-классы блоков/BE/рендереров; mcmeta.
* `geo/block/nerve_dome.geo.json`, `animations/block/nerve_dome.animation.json`,
  `textures/block/{nerve_dome,nerve_dome_e,nerve_dome_glowmask}.png` (купол в мире, GeckoLib HD).
* `fleshborn`, `skystalker` (директива).
* Убранные из скоупа блоки: `sentinel_spire`, `all_seeing_eye`, `biomass_remains`, `stomach_pool`,
  `purifier_lamp`, `incubation_cyst`, `synapse_node`, `spire_flesh` — не менять.

## §5. Чек-лист приёмки

- [ ] `sha256sum -c SHA256SUMS.txt` → 31/31.
- [ ] 5 моделей + 7 текстур на месте; ресурсы грузятся без ошибок.
- [ ] acid_flesh — живая плоть со стекающей кислотой.
- [ ] nerve_dome_shell — пурпур + магента + циан (оригинал купола/Столпа).
- [ ] nerve_dome_core — иконка рёберного купола; в мире GeckoLib HD без изменений.
- [ ] abyssal_maw — красивый зев (плоть + клыки + губа), кислота BER видна, коллизия прежняя.
- [ ] carnis_web — сеть (не куб), solid, без чёрных граней.
- [ ] Циан только #00FFFF; альфа {0,255}; все 128².
- [ ] Live-вьюер пакета (`python3 -m http.server` из корня → `/viewer/`) показывает 5 блоков.

## §6. Сопроводительные документы

* `WIRING_PATCH.md`, `README_INTEGRATOR.md` (в пакете).
* `00-board/reports/artist_placeholder_blocks_4.11.0.md` — отчёт (референсы Столп/Купол).
* Превью `previews/placeholder_411_*_before_after.png` — визуальная приёмка.
