# Artist — CARNIS MASTER OVERHAUL · ШАГ 3: статичные блоки (БЕЗ GeckoLib)

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Регламент:** Директор + Lead Technical Reviewer, строго пошагово (ШАГ 1→7), утверждение после каждого шага.
**Формат:** ванильный **Block Model JSON** (`elements` + `faces`), **без GeckoLib**, tex **16/32 px**.

## 0. Палитры — из release-jar v3.18.0 (по тому же пути)

| Блок |_own palette_ | Источник (jar) | Tex |
|---|---|---|---|
| tendon_spikes | да | `textures/block/sinew_spikes.png` (кадр 0, 16×16, 7 цв) | 16 |
| meat_bulb | да | `textures/block/flesh_bulb.png` (32×32, 62 цв) | 32 |

Эталон сохранён: `04-artist/reference/integrator_3_18_0/textures_block_{sinew_spikes,flesh_bulb}.png`.
Текстуры блоков = копии jar-палитр → совпадение с Интегратором гарантировано. Эмиссив meat_bulb —
**циан #00FFFF** (`cyan_all`), тонкие швы (glowmask/_e).

## 1. Модели

### 1.1 tendon_spikes — Сухожильные Шипы (7 elements, бюджет 6–8 ✓, h11 ∈ 10–12 ✓)
`plate` Y=0.02 (16×0.48×16) → **5内向них шипов**: 4 краевых с наклоном внутрь (rotation ±22.5°) +
1 центральный высокий (h11) → `tendon_thread` (тонкая нить-перемычка). Палитра sinew (7 цв).

### 1.2 meat_bulb — Мясная Лампа (6 elements, бюджет 5–7 ✓, 10×12×10 ✓)
`root` (6×2×6) → `bulb` (10×9×10) → `petal` (верхняя крышка, h12) → **3 усика** (whiskers).
Эмиссивные швы циан (glowmask/_e): редкие вертикальные/горизонтальные/диагональные линии.

## 2. Валидация (честно)

| Гейт | tendon_spikes | meat_bulb | Примечание |
|---|---|---|---|
| `alpha_audit.py --require-binary` | **Exit 0** | **Exit 0** | альфа {0,255} (4 PNG) |
| bounds elements (0..16, y≤16, size>0) | **0 нарушений** | **0 нарушений** | кастомная проверка |
| top-цвет (прямая, ≤35%) | **21.5%** (7 цв) | **5.7%** (62 цв) | shade-метрика напрямую |
| `geo_pairs_d5.py` | **НЕПРИМЕНИМ** | **НЕПРИМЕНИМ** | статичный vanilla-блок, нет GeckoLib-геометрии/inflate |
| `creature_shade_audit.py` | **НЕПРИМЕНИМ** | **НЕПРИМЕНИМ** | ZIP-scope жёстко `textures/entity`, block-текстуры вне scope |
| `glow_check.py` | **НЕПРИМЕНИМ** | **НЕПРИМЕНИМ** | legacy-scope 8 infected |

Конфликт Р-3/циан — флаг Интегратору (скрипты не редактировались). Эмиссив static-блока wiring — на
стороне Интегратора (даны glowmask/_e циан).

## 3. Артефакты и SHA256 (16)

| Блок | model | texture | glowmask |
|---|---|---|---|
| tendon_spikes | 24dbe3aec90e9aca | b22e61599d88fd27 | — |
| meat_bulb | e70c01245c2ea86c | 553debe74de0942f | 2db10e1665ecb749 |

- Block models: `04-artist/blockmodels/{name}.json` (+ `_item.json`), blockstates: `04-artist/blockstates/{name}.json`
- Текстуры: `04-artist/textures/block/{name}.png` (+ meat_bulb `_e`/`_glowmask`)
- Превью: `04-artist/previews/{name}_preview.png` + `master_overhaul_step3_overview.png` (SHA 6dba1aa5d053de7b)
- Пакет: `04-artist/deliverables/Carnis_MasterOverhaul_STEP3.zip` (6114 B, mod-layout models/block + models/item + blockstates + textures/block)
- Генератор: `04-artist/generators/master_overhaul_step3.py`

## 4. Статус

**ШАГ 3 сдан.** Применимые гейты — Exit 0; неприменимые честно помечены. Дашборд и отчёт опубликованы.
**Ожидаю утверждения Ревизора и Директора перед ШАГОМ 4** (моб: scion_larva). К ШАГУ 4 не приступаю.
