# ПРОМПТ ИНТЕГРАТОРУ — заглушки 4.11.0 → качественные модели

Ты — Интегратор мода Carnis (MC 1.20.1, Forge 47.1.0+, GeckoLib обязателен). Художник переделал
**13 блоков-заглушек** версии 4.11.0. Влей пакет. **Java-код не меняется** — только ресурсы.

## §0. Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`. Ветка Художника: `arena/cd54bfab-carnis-hub`.
* База: `102ac96` (редизайн 3 хоррор-блоков уже влит). Коммит этой задачи — см. §1.
* Пакет: `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF/` и `.zip`.
* ZIP: **2 501 029 B**, SHA256 `7e46a2619617fef749ec2cbb6aca98a53e920c73d449cc8a3fbd1440ef21a161`, 65 файлов.
* Генератор: `04-artist/generators/placeholder_blocks_411.py`. Отчёт: `00-board/reports/artist_placeholder_blocks_4.11.0.md`.

## §1. Откуда → куда + git

Источник в пакете: `src/main/resources/assets/carnis/`. Приёмник в проекте мода: тот же путь.

```bash
# из корня репозитория, ветка Интегратора
git fetch origin
H=04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF
DST=01-coder/<проект-4.11.0>/src/main/resources/assets/carnis   # уточни путь проекта
# модели (10) и текстуры (18)
cp $H/src/main/resources/assets/carnis/models/block/*.json   $DST/models/block/
cp $H/src/main/resources/assets/carnis/textures/block/*.png  $DST/textures/block/
# ОБЯЗАТЕЛЬНО: удалить устаревший mcmeta (текстура теперь однокадровая 128²)
rm -f $DST/textures/block/stomach_pool.png.mcmeta
# опционально: неиспользуемые остатки кадров
rm -f $DST/textures/block/stomach_pool_0.png $DST/textures/block/stomach_pool_1.png \
      $DST/textures/block/stomach_pool_2.png $DST/textures/block/stomach_pool_3.png
# перегенерировать datagen-ресурсы (synapse_node/incubation_cyst/purifier_lamp)
./gradlew runData
```

Сверь целостность: `cd $H && sha256sum -c SHA256SUMS.txt` → 64/64 OK.

## §2. Состав

* `models/block/` — 10 JSON: `acid_flesh`, `spire_flesh`, `nerve_dome_shell` (cube_all);
  `carnis_web`, `abyssal_maw`, `stomach_pool`, `biomass_remains` (объёмные);
  `nerve_dome_core`, `sentinel_spire`, `all_seeing_eye` (fallback item/партиклы).
* `textures/block/` — 18 PNG 128×128, alpha {0,255}.
* `generators/`, `previews/` (27 before/after + лист), `viewer/` (live 3D), `README_INTEGRATOR.md`,
  `WIRING_PATCH.md`, `SHA256SUMS.txt`.

## §3. Поблочная проводка

**Кубы-терраин** (`acid_flesh`, `spire_flesh`, `nerve_dome_shell`) — cube_all, замени текстуру+модель.
**datagen-кубы** (`synapse_node`, `incubation_cyst`, `purifier_lamp`) — модели генерит
`ModBlockStateProvider.cubeAll`; положи только PNG, `runData` подхватит. Model-файлов нет.

**carnis_web** — сеть-ловушка, сплошные кубоиды → **solid render layer, cutout НЕ регистрировать**.
`Properties.copy(COBWEB)` уже `noCollission`. Временная (8 с), `entityInside` замедляет — не трогать.

**abyssal_maw** — открытый зев (полость 2..14). `StomachPoolRenderer` (BER кислоты, quad y≈0.65,
inset 0.126–0.874) уже зарегистрирован — кислота теперь видна в полости. `COLLISION_SHAPE`
(bottom 0.25) и `OUTLINE_SHAPE` не менять. `RenderShape.MODEL` оставить.

**stomach_pool** — стены/дно → `stomach_pool_flesh.png`; кислота `stomach_pool.png` однокадровая
128² для BER (tint 0.68,1,0.36 → зелёный). **Удалить mcmeta** (§1). BER не менять.

**biomass_remains** — дебрис ≤3 px (`SHAPE box(0,0,0,16,3,16)`). Циан-тяж ссылается на
`carnis_web_node.png` (сдаётся). Коллизия та же.

**nerve_dome_core / sentinel_spire / all_seeing_eye** — fallback-модели только для иконки предмета
и партиклов. В мире рисуются BER из `geo/block/{nerve_dome,watch_needle,all_seeing_eye}.geo.json`
+ HD-атласы — **гео/атласы/анимации НЕ трогать**. `all_seeing_eye` fallback использует отдельные
`all_seeing_eye_stalk.png` + `all_seeing_eye_iris.png`; атлас `all_seeing_eye.png` не перезаписывать.

## §4. Что НЕ трогать

* Java-классы блоков/BE/рендереров — проводка корректна, меняется только арт.
* `geo/block/*`, `animations/block/*`, HD-атласы `nerve_dome.png`/`watch_needle.png`/`all_seeing_eye.png`.
* `fleshborn`, `skystalker` (директива).
* `flesh_veins*` (MultifaceBlock, прошлая арт-работа), жидкости, HD-кубы (calcified/porous/veined/necrotic/spore_membrane).

## §5. Чек-лист приёмки

- [ ] `sha256sum -c SHA256SUMS.txt` → 64/64.
- [ ] 10 моделей + 18 текстур на месте; `stomach_pool.png.mcmeta` удалён; ресурсы грузятся без ошибок.
- [ ] `runData` выполнен; synapse_node/incubation_cyst/purifier_lamp не «missing model».
- [ ] carnis_web — сеть (не куб), solid, без чёрных граней; замедляет сущностей.
- [ ] abyssal_maw — зев открыт, кислота BER видна, зубы на месте; коллизия прежняя.
- [ ] stomach_pool — плоть стен + зелёная кислота, без растянутых кадров.
- [ ] biomass_remains — дебрис ≤3 px, коллизия прежняя.
- [ ] Иконки nerve_dome_core/sentinel_spire/all_seeing_eye новые; в мире GeckoLib HD без изменений.
- [ ] Циан только #00FFFF на нервах; альфа {0,255}; все 128².
- [ ] Live-вьюер пакета (`python3 -m http.server` из корня → `/viewer/`) показывает все 13 блоков.

## §6. Сопроводительные документы

* `WIRING_PATCH.md` (в пакете) — полная карта, поблочные пояснения, mcmeta, чек-лист.
* `README_INTEGRATOR.md` (в пакете) — координаты, состав, находки аудита, вьюер.
* `00-board/reports/artist_placeholder_blocks_4.11.0.md` — отчёт Художника (аудит 105 моделей).
* Превью `previews/placeholder_411_*_before_after.png` — визуальная приёмка «до/после».
