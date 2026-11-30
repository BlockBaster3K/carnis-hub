# ОТЧЁТ ARTIST — БИО-АРХИТЕКТУРА И ФЛОРА УЛЬЯ (ЧАСТЬ 1: СТРУКТУРЫ МУТАЦИИ)

**Дата:** 2026-11-30 · **Приоритет:** ВЫСОКИЙ · **Статус:** СДАНО
**Пакет:** 4 структуры / 11 Java-моделей блоков · **ZIP:** `04-artist/deliverables/Carnis_HiveBioarchitecture.zip`
**SHA256:** `484c986bd97556873df805d06710037ec64945d4f47611780888635c4b32824d` · 53 записи · 74 135 B

---

## 0. Решения Директора, изменившие ТЗ

| Пункт ТЗ | Решение Директора (`ask_user`, 2026-11-30) | Следствие |
|---|---|---|
| Bedrock geo `format_version 1.12.0`, тексель 1:1 | **Формат = ванильные Java Block Model JSON** (`elements`) | `format_version` к Java-моделям неприменим; `multipart` забора и 4 стейта шпиля нативны, BlockEntity не нужен |
| Р-3 для свечения | **Всё свечение циан `#00FFFF`** | Пункт ТЗ про Р-3 отменён целиком; Р-3 `(255,92,57)` не используется ни в диффузе, ни в glowmask |
| Текстуры 64×64 | подтверждено | 64×64 = **4 px на воксель**; в Java-моделях `uv` живёт в 0..16 и растягивается на всю текстуру → тексель 1:1 недостижим, детализация повышенная |

---

## 1. Состав пакета (11 моделей)

| Модель | Структура | Габарит W×H×D (вокс.) | Эл. | Цветов | Топ | Glow px |
|---|---|---|---|---|---|---|
| `spore_tendrils_body` | Споровые жгуты | 4.0×16.0×4.0 | 7 | 504 | 0.9% | 0 |
| `spore_tendrils_tip` | Споровые жгуты | 4.2×16.0×4.2 | 8 | 367 | 2.9% | 12 |
| `pylon_base` | Синаптический шпиль | 14.0×16.0×14.0 | 6 | 691 | 1.2% | 96 |
| `pylon_lower` | Синаптический шпиль | 10.0×16.0×10.0 | 8 | 499 | 1.2% | 40 |
| `pylon_upper` | Синаптический шпиль | 5.3×16.0×5.0 | 4 | 477 | 1.3% | 208 |
| `pylon_crown` | Синаптический шпиль | 7.6×16.0×5.0 | 6 | 494 | 1.6% | 140 |
| `crucible_rim` | Инкубационный котлован | 16.0×12.0×11.0 | 6 | 655 | 1.1% | 252 |
| `crucible_rim_corner` | Инкубационный котлован | 11.0×12.0×11.0 | 6 | 619 | 1.0% | 112 |
| `crucible_floor` | Инкубационный котлован | 16.0×4.2×16.0 | 7 | 765 | 1.0% | 52 |
| `rib_barricade_post` | Реберный бастион | 8.0×24.0×8.0 | 4 | 657 | 1.0% | 24 |
| `rib_barricade_side` | Реберный бастион | 1.8×18.2×8.0 | 9 | 285 | 2.8% | 16 |

Все габариты в пределах ТЗ: жгут 4×16×4, база 14×16×14, нижняя треть 10×16×10,
верхняя ≤6×16×6, корона ≤8×16×8, бортик котлована ~12 вокселей, стойка бастиона
24 вокселя (1.5 блока). Топ-цвет везде ≤2.9% (лимит PALETTE.md §4 — 35%).

### Соответствие ТЗ по структурам
1. **`spore_tendrils`** — свисающая блочная флора (аналог Weeping/Cave Vines).
   `body`: 3 скрученных сухожилия по 2 сегмента со сдвигом + центральная жила.
   `tip`: стебель + каплевидная железа + 4 эластичные створки; эмиссив — 3 точки
   спор на кончике (циан). Крепится к потолку, растёт вниз.
2. **`synaptic_pylon`** — спиральная колонна-ретранслятор, 4 blockstate-варианта
   (`part=base|lower|upper|crown`), высота 3–5 блоков (lower повторяем), сужение
   к небу. База: кратер плоти + 4 костяных упора. Lower: витой ствол + спиральная
   синаптическая борозда. Upper: тонкий стебель нервного волокна. Crown: двурогий
   костяной камертон + парящий синаптический узел (яркий циан).
3. **`incubation_crucible`** — округлый кратер плоти и кости. `rim`: костяной
   парапет с рёбрами наружу + скошенная плоть внутрь. `corner`: угловой сегмент
   (без него чаша не замыкается). `floor`: заглубленный рельеф + дренажные поры +
   вены. Сборка чаш **3×3 и 5×5** (см. дашборд). Эмиссив: вентиляционные поры +
   капиллярная сетка внутренних стенок.
4. **`rib_barricade`** — соединяемая био-ограда (Fence / Iron Bars). `post`:
   эруптивное основание плоти + серповидное костяное ребро 24 вокселя.
   `side_connection`: крест-накрест натянутые сухожильные струны + зазубренные
   костяные шипы; генерируется в стороны при соседних блоках (multipart).
   Эмиссив: капли секреции на остриях зазубрин (циан).

---

## 2. Формат и раскладка

- **Модели:** `assets/carnis/models/block/*.json` — `parent: minecraft:block/block`,
  `render_type: minecraft:cutout`, `ambientocclusion`, `elements` с `from/to/faces`.
  UV всех граней в **[0,16]** (4 px/воксель при 64×64).
- **Item-модели:** `assets/carnis/models/item/<block>.json` — parent на блок-модель +
  полные display-трансформы по конвенции jar (`models/item/nerve_pillar.json`:
  gui rotation [30,225,0] scale 0.625; ground/fixed/thirdperson/firstperson).
  Бастион: gui scale 0.5 (стойка 24 вокселя).
- **Blockstates:** `assets/carnis/blockstates/*.json` (см. §3).
- **Текстуры:** `assets/carnis/textures/block/*.png` — 64×64, альфа строго {0,255};
  на каждую модель: диффуз + `_glowmask.png` + `_e.png` (копия glowmask).
- **Палитра:** непрерывные рампы `flesh_palette.py` (flesh/brown/bone/blood),
  кость ivory-белая по директиве «больше белого». Циан только в glowmask.

### Blockstates и требуемые Java-свойства (для Интегратора)
| Блок | Тип | Свойства | Повороты |
|---|---|---|---|
| `spore_tendrils` | variants | `TIP` BooleanProperty | tip=false→body, tip=true→tip |
| `synaptic_pylon` | variants | `PART` EnumProperty(base/lower/upper/crown) | — |
| `incubation_crucible` | variants | `PART` EnumProperty(rim/corner/floor) + `FACING` DirectionProperty | rim: south→0/west→90/north→180/east→270; corner: east→0/south→90/west→180/north→270; floor без поворота |
| `rib_barricade` | multipart | `NORTH/EAST/SOUTH/WEST` BooleanProperty (как Fence) | post всегда; side: north→0/east→90/south→180/west→270, `uvlock:true` |

**Конвенция поворота котлована:** `rim` — `facing` = внешняя нормаль парапета
(модель смотрит на юг, +z). `corner` — `facing` = первая стенка, вторая на 90°
по часовой (east→ЮВ, south→ЮЗ, west→СЗ, north→СВ). Поворот Minecraft `y` —
по часовой сверху (north→east при 90°).

---

## 3. Гейты (все Exit 0)

| Гейт | Инструмент | Результат |
|---|---|---|
| G1 структура моделей | `hive_bio_validate.py` | OK (parent/render_type/elements/textures) |
| G2 UV ≤ 16 | `hive_bio_validate.py` | OK (max 16.00, дефект прошлой сдачи не повторён) |
| G3 размеры/координаты | `hive_bio_validate.py` | OK (размеры > 0, координаты в [-16,32]) |
| G4 текстуры 64×64, альфа {0,255} | `hive_bio_validate.py` | OK (33 PNG) |
| G5 glow циан-only, без Р-3 | `hive_bio_validate.py` | OK |
| G6 диффуз без циана/Р-3 | `hive_bio_validate.py` | OK |
| G7 ссылки blockstates/item | `hive_bio_validate.py` | OK (16 ссылок + 4 item резолвятся) |
| G8 топ-цвет ≤ 35% | `hive_bio_validate.py` | OK (max 2.9%) |
| Детерминизм сборки | повторный проген | OK (52 файла, SHA идентичны) |
| Детерминизм ZIP | `pack_hive_bio.py` ×2 | OK (SHA идентичны) |

**Примечание по accept-скриптам репо:** `glow_check.py`, `alpha_audit.py`,
`geo_pairs_d5.py`, `check_entities_tz3_rev31.py` заточены под entity/geo-модели и
ростер `infected_*` — к Java-моделям блоков неприменимы (ложные проходы/Exit 2).
Artist их не правит; используется собственный `hive_bio_validate.py`. Флаг Директору.

---

## 4. Дефект прошлой сдачи (флаг, не правится)

В `04-artist/blockmodels/tendon_spikes.json` (пакет `master_overhaul_step3.py`)
UV-координаты доходят до **64.0** при допустимых 0..16 — множитель `texsize/16`
в `face_uv` выводит сэмплирование за пределы спрайта. В новом пакете множителя
нет, все UV обрезаны в [0,16]. Чужой ассет не редактировался; флаг Директору.

---

## 5. Интеграционные флаги (не решается ассетом)

1. **Свечение блоков инертно по умолчанию.** В jar glow работает только через
   `GeoBlockRenderer` + `OptionalGlowLayer` на BlockEntity (`NervePillarRenderer:11`,
   `ClientModEvents:54–61`). Java-модели без BlockEntity не получают glow автоматически.
   `_glowmask.png`/`_e.png` поставлены, но для их чтения нужен клиентский хук
   (кастомный `RenderType` с emissive-текстурой либо `BakedModel`-обёртка с
   glow-проходом). Решение — за Интегратором. См. хэндофф.
2. **Java-свойства блоков** (§2) должны быть объявлены и зарегистрированы
   Интегратором; blockstates-заготовки ссылаются на них.
3. **Логика роста/соединения** (жгуты растут вниз, бастион соединяется с соседями,
   котлован собирается в чашу) — гейм-логика Интегратора, ассет только визуал.

---

## 6. Дашборд-превью

`04-artist/previews/bio_architecture_dashboard.png` (1544×1544), 4 сцены по ТЗ:
- **Шпиль** во всю высоту: стыковка 4 стейтов (4-блочный) + 5-блочный (lower×2).
- **Бастион**: одиночная стойка + связка из 3 блоков (multipart side).
- **Котлован**: собранные чаши 3×3 и 5×5 (corner + rim + floor).
- **Жгуты**: свисают с потолка, body + tip, точки спор циан.

Контекст-потолок в сцене жгутов — вспомогательная плита (не сдаваемая модель).

---

## 7. Артефакты

- Генератор: `04-artist/generators/hive_bioarchitecture.py`
- Превью: `04-artist/tools/hive_bio_preview.py`
- Валидатор: `04-artist/tools/hive_bio_validate.py`
- Упаковщик: `04-artist/tools/pack_hive_bio.py`
- Модели: `04-artist/blockmodels/{11 моделей + 4 item}.json`
- Blockstates: `04-artist/blockstates/{4}.json`
- Текстуры: `04-artist/textures/block/{33 PNG}`
- ZIP: `04-artist/deliverables/Carnis_HiveBioarchitecture.zip`
- Хэндофф: `00-board/prompts/integrator_hive_bioarchitecture_handoff_2026-11-30.md`
