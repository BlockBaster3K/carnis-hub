# Artist — CARNIS MASTER OVERHAUL · ШАГ 6: инструменты + жидкости + вёдра

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Регламент:** Директор + Lead Technical Reviewer, строго пошагово (ШАГ 1→7), утверждение после каждого шага.

## 0. Палитры/эталоны — из release-jar v3.18.0 (по тому же пути)

| Объект | Источник (jar) |
|---|---|
| purifying_flamethrower | `geo/item/bio_purifier.geo.json` + `textures/item/bio_purifier.png` (дизельпанк сталь/латунь) |
| pneumatic_inoculator | `geo/item/pneumatic_inoculator.geo.json` + `textures/item/pneumatic_inoculator_geo.png` |
| infected_slime (fluid) | `tainted_sludge_still/flow.png` + mcmeta (анимированные полосы) |
| gastric_juice (fluid) | `gastric_acid_still/flow.png` → анимированные 4-кадровые полосы 16×64 + mcmeta |
| вёдра | `tainted_sludge_bucket.png` / `gastric_acid_bucket.png` (альфа бинаризована {0,255}) |

Эталон: `04-artist/reference/integrator_3_18_0/`. Металл инструментов: доминанта jar-палитры 62–70% —
добавлено **зерно металла** (смешивание с палитрой) для разброса top ≤35% (shade). Эмиссив циан (`cyan_all`):
фитиль/сопло flamethrower, колба/датчик inoculator.

## 1. Модели

### 1.1 purifying_flamethrower (24 куба, бюджет 18–24 ✓)
Дизельпанк: **бак-корпус** + боковые пластины + крышка → **пистолетная рукоять** + спуск → **бак давления**
(2 кольца) → **сопло + фитиль** (циан) → **два ствола** (4 кольца каждый) → **латунные клапаны** (2) + топливоподача.

### 1.2 pneumatic_inoculator (16–20 ✓, 18 кубов)
**Цилиндр** + **троакар** (+остриё) → **колба** (+горлышко + жидкость, циан) → **датчик** (+циферблат) →
**T-поршень** (шток + крестовина + 2 рукоятки) → рукоять + спуск + клапаны (2) + воротник + задняя крышка.

### 1.3 Жидкости + вёдра
- `infected_slime_still/flow.png` + `.mcmeta` (frametime 6, interpolate) — из jar tainted_sludge.
- `gastric_juice_still/flow.png` + `.mcmeta` — 4-кадровые анимированные полосы 16×64 (скролл jar gastric_acid).
- `infected_slime_bucket.png`, `gastric_juice_bucket.png` (item).

## 2. Валидация (честно)

| Гейт | flamethrower | inoculator | жидкости/вёдра |
|---|---|---|---|
| `geo_pairs_d5.py` | **Exit 0** (0/0) | **Exit 0** (0/0) | n/a (текстуры) |
| `alpha_audit.py --require-binary` | **Exit 0** | **Exit 0** | **Exit 0** (ведро бинаризовано) |
| `creature_shade_audit.py` | **Exit 0** (467 цв, 23.1%) | **Exit 0** (224 цв, 29.1%) | n/a (block/item вне entity-scope) |
| floating / overflow | [] / False | [] / False | — |

`glow_check.py` — НЕПРИМЕНИМ (legacy-scope). Конфликт Р-3/циан — флаг Интегратору.

## 3. Артефакты и SHA256 (16)

| Объект | geo | diffuse |
|---|---|---|
| purifying_flamethrower | d5bc9ddacaddf777 | 57cb0dc3e17a2d66 |
| pneumatic_inoculator | 6ebbad44a288ae32 | b5cad6c793c8b701 |

- `04-artist/models/{name}.geo.json`, `textures/{name}{,_e,_glowmask}.png`
- `04-artist/textures/block/{infected_slime,gastric_juice}_{still,flow}.png(+.mcmeta)`, `textures/item/*_bucket.png`
- Превью: `{name}_preview.png` + `master_overhaul_step6_overview.png` (SHA 375cfb4a3fa37ee7)
- Пакет: `04-artist/deliverables/Carnis_MasterOverhaul_STEP6.zip` (27873 B)
- Генератор: `04-artist/generators/master_overhaul_step6.py`

## 4. Статус

**ШАГ 6 сдан.** Гейты применимые — Exit 0. Дашборд и отчёт опубликованы.
**Ожидаю утверждения Ревизора и Директора перед ШАГОМ 7** (neuro_resonator_armor). К ШАГУ 7 не приступаю.
