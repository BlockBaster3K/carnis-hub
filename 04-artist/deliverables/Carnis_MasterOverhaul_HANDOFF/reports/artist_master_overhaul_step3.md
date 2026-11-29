# Artist — CARNIS MASTER OVERHAUL · ШАГ 3 rev2: статичные блоки (БЕЗ GeckoLib)

> **АДДЕНДУМ 2026-11-29 (упаковочный фикс при сборке мастер-handoff):** полный аудит внутренних ссылок
> всех ZIP выявил, что `models/block/meat_bulb_{floor,ceiling}.json` ссылались на **несуществующие** текстуры
> `carnis:block/meat_bulb_floor` / `carnis:block/meat_bulb_ceiling` (атлас один — `meat_bulb.png`).
> Исправлено: обе модели → `carnis:block/meat_bulb`; генератор `master_overhaul_step3.py` получил параметр
> `texname`; ZIP пересобран (**19145 B**), аудит ссылок — OK. Геометрия/UV не менялись. В мастер-пакете
> модели уже под jar-именами `flesh_bulb` / `flesh_bulb_floor` со ссылкой `carnis:block/flesh_bulb`.

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Регламент:** Директор + Lead Technical Reviewer, строго пошагово (ШАГ 1→7), утверждение после каждого шага.
**Формат:** ванильный **Block Model JSON** (`elements` + `faces`), **без GeckoLib**.
**Ревизия Директора (rev2):** meat_bulb → 2 вариации (пол/потолок); tendon_spikes → палитра/паттерн кости
(совпадение с окостенелыми блоками) + НАСТОЯЩИЕ острые шипы (урон при наступании визуально очевиден).

## 0. Палитры — из release-jar v3.18.0 (по тому же пути)

| Блок | Палитра/паттерн | Источник (jar) | Tex |
|---|---|---|---|
| tendon_spikes | **кость / окостенелые блоки** | `textures/block/ossified_flesh_0.png` (цвет+паттерн ossified) | 64 (как ossified) |
| meat_bulb (обе вариации) | плоть-лампа | `textures/block/flesh_bulb.png` | 32 |

Текстуры = копии jar-палитр → совпадение цветом и паттерном гарантировано. Эмиссив meat_bulb — циан
#00FFFF (`cyan_all`), тонкие швы (glowmask/_e).

## 1. Модели

### 1.1 tendon_spikes — Сухожильные Шипы (11 elements, ОСТРЫЕ, h12)
Пластина Y=0.02 → **5 настоящих шипов**, каждый = широкое основание (2.4–2.8²) → **тонкое остриё
(0.9², до h10–12)**, все смотрят ВВЕРХ. Силуэт явно «колючий»: наступая, игрок видит острые пики —
визуальная причина урона. Палитра/паттерн **ossified (кость)**, совпадает с окостенелыми блоками.
**Примечание:** бюджет elements поднят с 6–8 до 11 по правке Директора (каждому из 5 шипов нужно
остриё = 2 elements); приоритет — визуальная очевидность урона. Текс 64 (нативный ossified, паттерн 1:1).

### 1.2 meat_bulb — Мясная Лампа, ДВЕ вариации (по 7 elements), **~1/4 БЛОКА, росток как в v3.18.0**
**Директор: вид как в 1.18.0 — росток держит луковицу на земле, но вес луковицы сгибает росток; тот же
росток для потолочной.** Воспроизведён изогнутый росток из смещённых сегментов (как `flesh_bulb_floor`
jar): основание на земле → стебель нижний → стебель верхний (сдвиг) → изгиб под весом → **луковица
свисает вбок** + низ луковицы + перемычка. Масштаб 0.4 от jar-floor → ~1/4 блока (h floor 4.8).
- **meat_bulb_floor** (`hanging=false`): росток на земле, согнут весом, луковица свисает вбок.
- **meat_bulb_ceiling** (`hanging=true`): **ПРЯМАЯ** — вертикальный росток к потолку (y13–16), луковица
  строго под ним, усики вниз; под гравитацией смотрит прямо, БЕЗ изгиба (правка Директора).
**Эмиссив минимизирован** (правка Директора): один короткий тонкий шов-крест, **17 px** циана (было ~190).
Превью показывает контур полного блока для масштаба.
Blockstate `meat_bulb.json`: `hanging=false→floor`, `hanging=true→ceiling`. Item-model = floor.
Эмиссивные швы циан (glowmask/_e).

## 2. Валидация (честно)

| Гейт | tendon_spikes | meat_bulb floor/ceiling | Примечание |
|---|---|---|---|
| `alpha_audit.py --require-binary` | **Exit 0** | **Exit 0** | альфа {0,255} |
| bounds elements (0..16, y≤16, size>0) | **0 нарушений** | **0 нарушений** | кастомная проверка |
| top-цвет (прямая, ≤35%) | **0.4%** (3540 цв) | **5.7%** (62 цв) | shade-метрика напрямую |
| `geo_pairs_d5.py` | **НЕПРИМЕНИМ** | **НЕПРИМЕНИМ** | статичный vanilla-блок, нет GeckoLib/inflate |
| `creature_shade_audit.py` | **НЕПРИМЕНИМ** | **НЕПРИМЕНИМ** | ZIP-scope = `textures/entity` |
| `glow_check.py` | **НЕПРИМЕНИМ** | **НЕПРИМЕНИМ** | legacy-scope 8 infected |

Конфликт Р-3/циан — флаг Интегратору. Эмиссив static-блока (wiring glowmask/_e) — на стороне Интегратора.

## 3. Артефакты и SHA256 (16)

| Блок | model | texture |
|---|---|---|
| tendon_spikes | 1bb667ed1bda311b | 226cc002366c529a |
| meat_bulb_floor | adeac9add043336b | 553debe74de0942f |
| meat_bulb_ceiling | d893e9c5a478f286 | 553debe74de0942f |

- Block models: `04-artist/blockmodels/{tendon_spikes,meat_bulb_floor,meat_bulb_ceiling}.json` (+ item)
- Blockstates: `04-artist/blockstates/{tendon_spikes,meat_bulb}.json`
- Текстуры: `04-artist/textures/block/{tendon_spikes,meat_bulb}.png` (+ meat `_e`/`_glowmask`)
- Превью: `{name}_preview.png` + `master_overhaul_step3_overview.png` (SHA 99ae5a2a5edb9540)
- Пакет: `04-artist/deliverables/Carnis_MasterOverhaul_STEP3.zip` (18970 B) · meat glowmask SHA 723d1f575c95256d (17 px)
- Генератор: `04-artist/generators/master_overhaul_step3.py`

## 4. Статус

**ШАГ 3 rev2 сдан.** Применимые гейты — Exit 0; неприменимые честно помечены.
**Ожидаю утверждения Ревизора и Директора перед ШАГОМ 4** (моб: scion_larva). К ШАГУ 4 не приступаю.
