# WIRING_PATCH — заглушки 4.11.0 → качественные модели (финальный скоуп)

Пакет: `Carnis_PlaceholderBlocks_4.11.0_HANDOFF` · MC 1.20.1 · Forge 47.1.0+ · GeckoLib обязателен.
База ветки: `667eafcc`. **Скоуп сужен Директором до 5 блоков.**

## 0. Главное

* **Java-код и mcmeta НЕ меняются.** Чистый drop-in: скопировать модели + текстуры.
* **GeckoLib-блоки в мире НЕ тронуты.** `nerve_dome_core` в мире рисуется BER-ом из
  `geo/block/nerve_dome.geo.json` + `nerve_dome.png` (HD). Пакет меняет только его
  **fallback-модель** (иконка предмета + партиклы разрушения) и текстуру `nerve_dome_core.png`.
  Гео/атлас/анимацию купола не перезаписывать.
* Убраны из скоупа (Директор): `sentinel_spire`, `all_seeing_eye`, `biomass_remains`,
  `stomach_pool`, `purifier_lamp`, `incubation_cyst`, `synapse_node`, `spire_flesh`.

## 1. Карта «откуда → куда»

Корень пакета `src/main/resources/assets/carnis/` → в проект мода `src/main/resources/assets/carnis/`.

| Файл пакета | Куда | Действие |
|---|---|---|
| `models/block/{acid_flesh,nerve_dome_shell}.json` | `models/block/` | заменить (cube_all) |
| `models/block/{carnis_web,abyssal_maw,nerve_dome_core}.json` | `models/block/` | заменить (объёмные) |
| `textures/block/*.png` (7 шт.) | `textures/block/` | заменить/добавить |

Новые текстуры: `carnis_web_node`, `abyssal_maw_teeth`.

## 2. Поблочные пояснения

* **acid_flesh** — куб-барьер желудка. **Живая красная плоть** (волокнистая, влажная) +
  **вкрапления стекающей кислоты**: жёлто-зелёные потёки вниз с «каплями», кислотные карманы-пустулы,
  глянцевые блики, тонкие циан-нервы. Геометрия cube_all не меняется.
* **nerve_dome_shell** — панцирь Нервного Купола. Пурпурный хитин, **схожий с оригиналом**
  (`nerve_dome.png`): магента-узлы + циан-нервы в стиле **Нервного Столпа** (`nerve_pillar`,
  эволюция Столп → Купол). cube_all.
* **nerve_dome_core** — fallback item/партиклы: **рёберный купол как оригинал** (база + 6 рёбер +
  кейстоун + светящееся магента→циан ядро + мембранные панели, 28 el). В мире — GeckoLib
  `nerve_dome.geo` + `nerve_dome.png` (**без изменений**). Текстура `nerve_dome_core.png` — HD
  пурпур + магента-циан ядро (для иконки/партиклов).
* **abyssal_maw** — **намного красивее**: сочная живая плоть зева (красно-розовая, влажная,
  складчатая) + губа-валик + 8 изящных клыков разной длины + десневые складки (47 el).
  Полость 2..14 — кислота `StomachPoolRenderer` (quad y≈0.65, inset 0.126–0.874) **видна**.
  BER/коллизия (`COLLISION_SHAPE` bottom 0.25) не менять. `RenderShape.MODEL` оставить.
* **carnis_web** — сеть-ловушка (оставлена): 8 спиц (±45°), 2 кольца, циан-узлы, якоря, мембраны
  (42 el). Сплошные кубоиды → **solid layer, cutout НЕ нужен**. `Properties.copy(COBWEB)` уже
  `noCollission`. Временная (8 с), `entityInside` замедляет — не трогать.

## 3. Что НЕ трогать

* `geo/block/nerve_dome.geo.json`, `animations/block/nerve_dome.animation.json`,
  `textures/block/{nerve_dome,nerve_dome_e,nerve_dome_glowmask}.png` — купол в мире (GeckoLib HD).
* Java-классы блоков/BE/рендереров — проводка корректна.
* `fleshborn`, `skystalker` (директива).
* Убранные из скоупа блоки — не менять.

## 4. Чек-лист приёмки

- [ ] 5 model-файлов + 7 PNG скопированы; ресурсы грузятся без ошибок.
- [ ] acid_flesh — живая плоть со стекающей кислотой (не оливковый куб).
- [ ] nerve_dome_shell — пурпур + магента-узлы + циан, схож с оригинальным куполом/Столпом.
- [ ] nerve_dome_core — иконка рёберного купола с ядром; в мире GeckoLib HD без изменений.
- [ ] abyssal_maw — красивый зев: плоть + клыки + губа, кислота BER видна, коллизия прежняя.
- [ ] carnis_web — сеть (не куб), solid, без чёрных граней.
- [ ] Циан только #00FFFF на нервах; альфа {0,255}; все 128².
- [ ] Live-вьюер пакета (`python3 -m http.server` из корня → `/viewer/`) показывает 5 блоков.
