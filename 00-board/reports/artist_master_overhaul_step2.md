# Artist — CARNIS MASTER OVERHAUL · ШАГ 2: био-турели / стражи (BlockEntity)

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Регламент:** Директор + Lead Technical Reviewer, строго пошагово (ШАГ 1→7), утверждение после каждого шага.
**Предыдущий:** ШАГ 1 rev2 утверждён Директором («давай дальше»); палитры — из release-jar (см. ниже).

## 0. Палитры — по тому же пути, что и dome (release-jar v3.18.0)

Директор: «по тому же пути ты можешь найти все нужные палитры для тех блоков, у которых указана своя
палитра». Источник — `carnis-3.18.0.jar` (release `v3.18.0`, блоб `06-build/jars/`, скачан через
`api.github.com/git/blobs`). Эталон сохранён в `04-artist/reference/integrator_3_18_0/`:

| Объект ШАГ 2 |_own palette_ | Источник (jar) |
|---|---|---|
| all_seeing_eye | да | `textures/block/all_seeing_eye.png` (7 цв) + `all_seeing_eye_iris.png` (7 цв); геометрия-эталон `geo/entity/hive_eye.geo.json` (30 кубов); кость `biomass_remains_bone.png` |
| watch_needle | нет своей → канон-блок | `living_flesh_0.png` (плоть), `biomass_remains_bone.png` (хитин/кость), `sinew_spikes.png` (игла) |
| barbed_whip | да | `textures/block/thorn_whip.png` (8 цв) + `thorn_whip_tip.png` (10 цв, крючья) |
| hive_sentinel | да | `textures/entity/hive_sentinel.png` (7 цв = плоть-рампа); хитин `ossified_flesh_0.png`, сенсоры `hive_membrane.png` |

Диффуз граней = тайлинг соответствующих блок/еталон-текстур → **совпадение с палитрой Интегратора
гарантировано**. Эмиссив: legacy-glow sentinel в jar оранжевый `#FF5C39` (Р-3) — **заменён на циан
#00FFFF** по директиве `cyan_all` (приоритет над Р-3; флаг Интегратору про `glow_check.py`).

## 1. Единый канон (соблюдён)

- `format_version 1.12.0`, per-face UV, тексель 1:1, tex 128².
- Z-fighting: уникальный микро-оффсет `inflate` на каждый куб (assemble rev2) — ни одна грань не компланарна.
- Запрет парящих: монолитные цепи base→mid→tip с перекрытием; floating=[] у всех четырёх.
- Органичный хаос: джиттер origins/сегментов (не «lego»).

## 2. Модели

### 2.1 all_seeing_eye — Всевидящее Око (31 куб, бюджет 30–36 ✓)
Силуэт по эталону `hive_eye.geo`: корневое гнездо+ободок → 4 корневых щупальца → оптический ствол
(base+mid) → глазница → **костяной обод-орбита** (2 кронштейна ×3) → **глазное яблоко** (iris) →
**3 века** (верхнее/нижнее/мигательное боковое) → зрачная щель (циан). Анимации: `idle` 4.0s саккады
(резкие повороты яблока), `blink` 0.5s (3 века). Эмиссив циан 12 px (зрачок).

### 2.2 watch_needle — Сторожевая Игла (28 кубов, бюджет 24–30 ✓, 12×12 h40)
Корневое гнездо+4 лопасти → **хитин-конус** (2 яруса) → **4-сегментная игла** (сужение 6→5→4→3) +
гребни + остриё → **3 антенны** (base+mid+tip) → 3 сухожилия. Анимация `idle` 2.0s: вибрация сегментов
+ волна острия. Эмиссив циан 36 px (борозды иглы+остриё).

### 2.3 barbed_whip — Колючая Плеть (27 кубов, бюджет 26–32 ✓)
**Кратер-сфинктер** (base_ring+rim+hole) → 4 зуба → **5 плетей** (base+mid+tip) с **костяными крючьями**
на концах. Анимации: `idle` 3.0s покачивание плетей, `lash_attack` 0.8s хлёст (вылет ~36 вокселей).
Эмиссив циан 31 px (полость кратера+крючья).

### 2.4 hive_sentinel — Страж Улья (36 кубов, бюджет 36–42 ✓)
Корневое гнездо+4 щупальца → ядро+наросты → 4 бронепластины + 3 спинных шипа → **сопло** (base+ring+tip,
циан) → 2 сенсора → **4 трёхсегментные хитин-створки** (+крючья). Анимации: `idle_closed` 3.0s дыхание,
`deploy` 1.0s раскрытие створок, `shoot` 0.6s пульс сопла. Эмиссив циан 7 px (сопло+сенсоры).

## 3. Валидация (честно)

| Гейт | all_seeing_eye | watch_needle | barbed_whip | hive_sentinel |
|---|---|---|---|---|
| `geo_pairs_d5.py` | **Exit 0** (0/0) | **Exit 0** (0/0) | **Exit 0** (0/0) | **Exit 0** (0/0) |
| `alpha_audit.py --require-binary` | **Exit 0** | **Exit 0** | **Exit 0** | **Exit 0** |
| `creature_shade_audit.py` (ZIP, без `_e`) | **Exit 0** (21 цв, 25.5%) | **Exit 0** (597 цв, 8.6%) | **Exit 0** (12 цв, 31.9%) | **Exit 0** (1068 цв, 15.7%) |
| floating / UV overflow | [] / False | [] / False | [] / False | [] / False |
| glow цвет | циан | циан | циан | циан |

Анимации: format 1.8.0, все кости существуют (unknown_bones=[] у всех). `glow_check.py` — НЕПРИМЕНИМ
(legacy-scope 8 infected); конфликт Р-3/циан — флаг Интегратору, скрипт не редактировался.

## 4. Артефакты и SHA256 (16)

| Модель | geo | diffuse | glowmask | animation |
|---|---|---|---|---|
| all_seeing_eye | 97bc867e02829106 | 3630e935d85e4f54 | 7b3cd0960f056260 | af8a3044d921ec4a |
| watch_needle | 186210ace3c4431f | d9ae812fb5c203ef | f9ab4ab9f7fa0f6c | 6e26bbd071537f47 |
| barbed_whip | 600210ee42121034 | d4d14894e71867ed | fe3e65b54dba5a2e | ce3f3e9a1b7f4669 |
| hive_sentinel | 6222d5386d03e7e2 | f1fcadb0c91f9415 | 09d5004f39397c36 | 6fdf7b201e323f34 |

- Модели/текстуры/анимации: `04-artist/{models,textures,animations}/{name}.*`
- Дашборды: `04-artist/previews/{name}_preview.png` + `master_overhaul_step2_overview.png` (SHA fbf4e2259b46572d)
- Пакет: `04-artist/deliverables/Carnis_MasterOverhaul_STEP2.zip` (32463 B, mod-layout)
- Генератор: `04-artist/generators/master_overhaul_step2.py` · дашборд: `step2_preview.py`

## 5. Статус

**ШАГ 2 сдан.** Гейты применимые — Exit 0. Дашборд и отчёт опубликованы.
**Ожидаю утверждения Ревизора и Директора перед ШАГОМ 3** (статичные блоки: tendon_spikes, meat_bulb).
К ШАГУ 3 не приступаю.
