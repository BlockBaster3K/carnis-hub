# Artist — CARNIS MASTER OVERHAUL · ШАГ 3 rev2: статичные блоки (БЕЗ GeckoLib)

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

### 1.2 meat_bulb — Мясная Лампа, ДВЕ вариации (по 6 elements), **РАЗМЕР ~1/4 БЛОКА**
**Директор: луковица небольшая, ~1/4 блока.** Тело bulb = **4×4×4** (0.25 блока), общая высота floor ~5.8,
ширина с усиками ~5.2. Превью показывает контур полного блока для масштаба.
- **meat_bulb_floor** (`hanging=false`): стоит на земле — root снизу, bulb+petal сверху, **3 усика свисают вниз**.
- **meat_bulb_ceiling** (`hanging=true`): свисает с потолка — крепление сверху (y15–16), тело 4×4×4 ниже,
  petal снизу, **усики вниз**.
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
| meat_bulb_floor | 16af083560eb2d08 | 553debe74de0942f |
| meat_bulb_ceiling | 269ad67f34f5915b | 553debe74de0942f |

- Block models: `04-artist/blockmodels/{tendon_spikes,meat_bulb_floor,meat_bulb_ceiling}.json` (+ item)
- Blockstates: `04-artist/blockstates/{tendon_spikes,meat_bulb}.json`
- Текстуры: `04-artist/textures/block/{tendon_spikes,meat_bulb}.png` (+ meat `_e`/`_glowmask`)
- Превью: `{name}_preview.png` + `master_overhaul_step3_overview.png` (SHA 04ebe3e236a86195)
- Пакет: `04-artist/deliverables/Carnis_MasterOverhaul_STEP3.zip` (19017 B)
- Генератор: `04-artist/generators/master_overhaul_step3.py`

## 4. Статус

**ШАГ 3 rev2 сдан.** Применимые гейты — Exit 0; неприменимые честно помечены.
**Ожидаю утверждения Ревизора и Директора перед ШАГОМ 4** (моб: scion_larva). К ШАГУ 4 не приступаю.
