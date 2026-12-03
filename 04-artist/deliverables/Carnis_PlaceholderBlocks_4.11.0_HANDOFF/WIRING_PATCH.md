# WIRING_PATCH — заглушки 4.11.0 → качественные модели

Пакет: `Carnis_PlaceholderBlocks_4.11.0_HANDOFF` · MC 1.20.1 · Forge 47.1.0+ · GeckoLib обязателен.
Базовый коммит ветки: `102ac96` (редизайн 3 хоррор-блоков уже влит). Этот пакет — следующая задача.

## 0. Главное

* **Java-код НЕ меняется.** Все модели — vanilla JSON (`elements`), рендерятся стандартным
  block-model движком. Единственное ресурсное действие — удалить устаревший
  `stomach_pool.png.mcmeta` (см. §3).
* **GeckoLib-блоки в мире НЕ тронуты.** `nerve_dome_core`, `sentinel_spire`, `all_seeing_eye`
  в мире рисуются BER-ом из `geo/block/*.geo.json` + HD-текстур. Пакет меняет только их
  **fallback-модель** (иконка предмета + партиклы разрушения). Гео/атласы не перезаписывать.
* **3 datagen-куба** (`synapse_node`, `incubation_cyst`, `purifier_lamp`) — модели генерит
  `ModBlockStateProvider` при сборке (`cubeAll`). Пакет сдаёт **только текстуры**; model-файлов
  для них нет и не нужно. После замены текстур перегенерировать ресурсы (`runData`) либо
  просто положить PNG — `cubeAll` ссылается на `block/<name>` и подхватит новую текстуру.

## 1. Карта «откуда → куда»

Корень пакета `src/main/resources/assets/carnis/` → в проект мода `src/main/resources/assets/carnis/`.

| Файл пакета | Куда в проекте | Действие |
|---|---|---|
| `models/block/{acid_flesh,spire_flesh,nerve_dome_shell}.json` | `models/block/` | заменить (cube_all, структура та же) |
| `models/block/{carnis_web,abyssal_maw,stomach_pool,biomass_remains}.json` | `models/block/` | заменить (были куб/примитив → объёмные) |
| `models/block/{nerve_dome_core,sentinel_spire,all_seeing_eye}.json` | `models/block/` | заменить (fallback item/партиклы) |
| `textures/block/*.png` (18 шт.) | `textures/block/` | заменить/добавить |
| `textures/block/stomach_pool.png.mcmeta` | — | **УДАЛИТЬ** в проекте (§3) |

Новые текстуры (которых не было): `carnis_web_node`, `abyssal_maw_teeth`, `stomach_pool_flesh`,
`all_seeing_eye_iris` (была 16² → HD), `all_seeing_eye_stalk`.

## 2. Поблочные пояснения

### Кубы-терраин (cube_all + HD128, геометрия не меняется)
* **acid_flesh** — кислотная плоть (барьер желудка). Оливковая плоть + кислотные пустулы + циан-нервы.
* **spire_flesh** — плоть шпиля. Костяная слоновая кость + вертикальные сухожильные тяжи + циан-нити.
* **nerve_dome_shell** — панцирь купола. Пурпурный хитин + циан-синапсы по границам плит.
* **synapse_node** *(datagen)* — нервный узел (POWER 0–15, свет 15). Красная плоть + циан-синаптическая сеть + ядра.
* **incubation_cyst** *(datagen)* — инкубационная киста. Плоть + эмбриональные карманы + циан-нервы.
* **purifier_lamp** *(datagen)* — лампа-очиститель (свет 15). Костяная рама + яркие циан-белые панели свечения.

### Объёмные vanilla-модели
* **carnis_web** — была **сплошной куб с мишенью**. Стала орбовидная сеть-ловушка: 8 спиц
  (4 оси + 4 диагонали ±45°), 2 кольца связей, циан-узлы, вертикальные якоря, мембранные лоскуты
  (42 elements). **Сплошные кубоиды → solid render layer, cutout НЕ нужен.**
  `Properties.copy(COBWEB)` уже даёт `noCollission` — коллизия не меняется. Ловушка временная (8 с).
* **abyssal_maw** — был куб, кислота BER внутри была **не видна**. Стал открытый зев: дно + стены
  (полость 2..14), десневой валик, 12 клыков (45 elements). Кислота `StomachPoolRenderer`
  (quad y≈0.65, inset 0.126–0.874) теперь **видна в полости** — проводка BER уже есть, не трогать.
  Коллизия (`COLLISION_SHAPE` bottom 0.25) не меняется.
* **stomach_pool** — яма была, но стены красились кислотой. Теперь стены/дно — `stomach_pool_flesh.png`
  (желчно-бурая плоть + rugae + циан), кислота — `stomach_pool.png` **однокадровая 128²** для BER.
  BER tint `(0.68,1,0.36)` → итог кислотный зелёный. Сфинктерные складки по краю (12 elements).
* **biomass_remains** — плоский слой → богатый дебрис: сплэт + мясные комки + костяные осколки +
  рёберные дуги + циан-нервный тяж (17 elements, все y≤3 под `SHAPE box(0,0,0,16,3,16)`).
  Циан-тяж использует `carnis_web_node.png` (общий узел, сдаётся в пакете).

### Fallback-иконки (в мире — GeckoLib HD, не трогать)
* **nerve_dome_core** — мини-купол (воротник + ступенчатый купол + циан-вершина, 10 el).
  В мире: `nerve_dome.geo.json` + `nerve_dome.png` (128²) — **без изменений**.
* **sentinel_spire** — игла с маяком-глазом (основание + лопасти + конус + игла + циан-маяк, 10 el).
  В мире: `watch_needle.geo.json` + `watch_needle.png` — **без изменений**.
* **all_seeing_eye** — глаз на стебле (основание + стебель + яблоко + циан-радужка, 5 el).
  В мире: `all_seeing_eye.geo.json` + `all_seeing_eye.png` (128² атлас) — **без изменений**.
  ⚠ fallback использует **отдельные** `all_seeing_eye_stalk.png` + `all_seeing_eye_iris.png`;
  гео-атлас `all_seeing_eye.png` НЕ перезаписывать.

## 3. Обязательное ресурсное действие

**Удалить** `src/main/resources/assets/carnis/textures/block/stomach_pool.png.mcmeta`.
Старая текстура была 16×64 (4 кадра, `frames:[0,1,2,3,2,1]`); новая — однокадровая 128².
BER (`StomachPoolRenderer`) тянет её как raw `entityTranslucent`-текстуру (mcmeta-анимация к raw
не применяется — старые 4 кадра растягивались на quad). Оставлять mcmeta с 6 кадрами на
128²-текстуре нельзя. После удаления `stomach_pool.png` используется только BER-ом.

Опциональная чистка: `stomach_pool_0.png … stomach_pool_3.png` — неиспользуемые остатки кадров,
можно удалить (ни одна модель/BER их не ссылает).

## 4. Что НЕ трогать

* `geo/block/*.geo.json`, `animations/block/*.animation.json` — GeckoLib-блоки в мире.
* `textures/block/{nerve_dome,watch_needle,all_seeing_eye}.png` — HD-атласы гео (128²).
* `fleshborn`, `skystalker` — вне скоупа (директива).
* Java-классы блоков/BE/рендереров — проводка уже корректна, меняется только арт.
* `flesh_veins*` (MultifaceBlock) — отдельная система с прошлой арт-работой, не заглушка Интегратора.
* Жидкости `gastric_acid_still`, `tainted_sludge_still` (16×256) — ванильный формат fluid-кадров, отдельная категория.

## 5. Чек-лист приёмки

- [ ] 10 model-файлов скопированы в `models/block/`, 18 PNG в `textures/block/`.
- [ ] `stomach_pool.png.mcmeta` удалён; игра не падает при загрузке ресурсов.
- [ ] `runData` перегенерирован (или текстуры datagen-кубов подхвачены) — synapse_node/incubation_cyst/purifier_lamp не «missing».
- [ ] carnis_web в мире — сеть-ловушка (не куб), solid layer, без чёрных граней.
- [ ] abyssal_maw — открытый зев, кислота BER видна внутри, зубы на месте.
- [ ] stomach_pool — плоть стен + зелёная кислота (BER tint), без растянутых кадров.
- [ ] biomass_remains — дебрис ≤3 px высотой, коллизия не изменилась.
- [ ] Иконки nerve_dome_core/sentinel_spire/all_seeing_eye в креативе — новые (купол/игла/глаз), в мире GeckoLib HD без изменений.
- [ ] Циан только на нервах/синапсах/узлах (#00FFFF); оранжевого нет.
- [ ] Альфа текстур {0,255}; все 128×128.
