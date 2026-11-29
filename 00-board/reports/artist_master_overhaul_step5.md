# Artist — CARNIS MASTER OVERHAUL · ШАГ 5: 3D-предметы

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Регламент:** Директор + Lead Technical Reviewer, строго пошагово (ШАГ 1→7), утверждение после каждого шага.

## 0. Палитры — из release-jar v3.18.0 (по тому же пути)

| Предмет | Палитра | Источник (jar) |
|---|---|---|
| tendon_shield | плоть щита + кость | `textures/item/sinew_shield.png` (плоть), `biomass_remains_bone.png` (кость) |
| bone_scythe | кость+плоть | `textures/item/bone_scythe.png`, плоть `living_flesh_0.png` |
| ossified_scythe | хитин/окость + кость | `textures/item/ossified_scythe.png`, кость `biomass_remains_bone.png` |

Эталон сохранён: `04-artist/reference/integrator_3_18_0/textures_item_*.png`. Диффуз = тайлинг эталонных
текстур (прозрачные пиксены источника → opaque палитры, per-face оффсет). Эмиссив ТЗ не задан → glowmask пуст.

## 1. Модели

### 1.1 tendon_shield — Сухожильный Щит (15 кубов, бюджет 14–18 ✓)
**Костяные челюсти-обод** (left/right/top/bottom + 4 зуба + 2 боковых шипа) → **тканевая пластина**
(плоть) → **умбон** (центральный босс + остриё) → **рукоять** + костяная обмотка.

### 1.2 bone_scythe — Костяная Коса (16 кубов, бюджет 16–20 ✓)
**Хребтовый Shaft** (4 сегмента + костяной гребень) → **3-звенное лезвие** (+остриё + 3 зуба) →
**плотяной воротник** (2) → рукоять + pommel.

### 1.3 ossified_scythe — Окостенелая Коса (24 куба, бюджет 22–26 ✓)
Shaft (4) + **хитиновые чешуи** (6 по стволу) → 3-звенное лезвие → **counter-sickle** (обратный серп,
3 звена, кость) → **акульи зубы** (5 на лезвии) → воротник (2) + pommel.

## 2. Валидация (честно)

| Гейт | tendon_shield | bone_scythe | ossified_scythe |
|---|---|---|---|
| `geo_pairs_d5.py` | **Exit 0** (0/0) | **Exit 0** (0/0) | **Exit 0** (0/0) |
| `alpha_audit.py --require-binary` | **Exit 0** | **Exit 0** | **Exit 0** |
| `creature_shade_audit.py` (ZIP, без `_e`) | **Exit 0** (312 цв, 10.1%) | **Exit 0** (224 цв, 3.9%) | **Exit 0** (164 цв, 4.4%) |
| floating / UV overflow | [] / False | [] / False | [] / False |

`glow_check.py` — НЕПРИМЕНИМ (legacy-scope). Эмиссив не задан ТЗ (glowmask пуст).

## 3. Артефакты и SHA256 (16)

| Предмет | geo | diffuse |
|---|---|---|
| tendon_shield | 9222b2ad47394662 | c69313fec2f624ab |
| bone_scythe | cc52a1a3351f27ad | 9d3c6ace803519a2 |
| ossified_scythe | a8cfc8a5dcf62d4b | a2bd20733a57cb58 |

- `04-artist/models/{name}.geo.json`, `textures/{name}{,_e,_glowmask}.png`
- Превью: `{name}_preview.png` + `master_overhaul_step5_overview.png` (SHA 7bccf4d64b909721)
- Пакет: `04-artist/deliverables/Carnis_MasterOverhaul_STEP5.zip` (15718 B)
- Генератор: `04-artist/generators/master_overhaul_step5.py`

## 4. Статус

**ШАГ 5 сдан.** Гейты применимые — Exit 0. Дашборд и отчёт опубликованы.
**Ожидаю утверждения Ревизора и Директора перед ШАГОМ 6** (purifying_flamethrower, pneumatic_inoculator,
жидкости infected_slime/gastric_juice + вёдра). К ШАГУ 6 не приступаю.
