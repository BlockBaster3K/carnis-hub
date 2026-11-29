# Artist — CARNIS MASTER OVERHAUL · ШАГ 4: моб scion_larva

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Регламент:** Директор + Lead Technical Reviewer, строго пошагово (ШАГ 1→7), утверждение после каждого шага.

## 0. Палитра — из release-jar v3.18.0 (по тому же пути)

Эталон личинки в jar — `brood_larva` (entity geo/texture/glowmask/animation). Палитра **зелёная**
(9 цв: #4C6326 #5E7A2E #7E9A3E #9CFF70 …). Текстура scion_larva = тайлинг `brood_larva.png`
(прозрачные пиксели источника заменены opaque-цветами палитры, per-face оффсет для равномерности).
Мандибулы/гребень — кость `biomass_remains_bone.png`. Legacy-glow brood оранжевый #FF5C39 (Р-3) —
**заменён на циан #00FFFF** (`cyan_all`). Эталон: `04-artist/reference/integrator_3_18_0/*brood_larva*`.

## 1. Модель — scion_larva (24 куба, бюджет 22–26 ✓, ~0.6×0.4×1.2 блока)

Гусеница-личинка: **head** → **body_1..4** (сужение к хвосту) → **tail**; **серпы-мандибулы**
(left/right + tips, кость); **3 пары ног**; **спинной гребень** (4 костяных шипа); 2 антенны;
2 боковых нароста. Глаза — циан (2 прямоугольника на head), гребень — циан-вершины.
Анимации: `idle` 2.0s волна тела, `crawl` 1.0s ундуляция + шаги ног (фазовый сдвиг), `bite` 0.4s
(мандибулы ±30° + кивок head). format 1.12.0 per-face UV, tex 64, inflate уникальный, floating=[].

## 2. Валидация (честно)

| Гейт | scion_larva |
|---|---|
| `geo_pairs_d5.py` | **Exit 0** (0 видимых / 0 мёртвых) |
| `alpha_audit.py --require-binary` | **Exit 0** (альфа {0,255}) |
| `creature_shade_audit.py` (ZIP, без `_e`) | **Exit 0** (16 цв, top 21.5% #5E7A2E) |
| floating / UV overflow | [] / False |
| glow цвет | циан (0,255,255), 6 px |
| анимации | idle/crawl/bite, unknown_bones=[] |

`glow_check.py` — НЕПРИМЕНИМ (legacy-scope 8 infected); конфликт Р-3/циан — флаг Интегратору.

## 3. Артефакты и SHA256 (16)

| geo | diffuse | glowmask | animation |
|---|---|---|---|
| 8b4cd3e721278474 | e6f0757d57f9c5dd | 6a1636158ef073e1 | 8f5e1e832affa00e |

- `04-artist/models/scion_larva.geo.json`, `textures/scion_larva{,_e,_glowmask}.png`, `animations/scion_larva.animation.json`
- Превью: `04-artist/previews/scion_larva_preview.png` (SHA 823c229f97c4d6de)
- Пакет: `04-artist/deliverables/Carnis_MasterOverhaul_STEP4.zip` (8241 B)
- Генератор: `04-artist/generators/master_overhaul_step4.py`

## 4. Статус

**ШАГ 4 сдан.** Гейты применимые — Exit 0. Дашборд и отчёт опубликованы.
**Ожидаю утверждения Ревизора и Директора перед ШАГОМ 5** (3D-предметы: tendon_shield, bone_scythe,
ossified_scythe). К ШАГУ 5 не приступаю.
