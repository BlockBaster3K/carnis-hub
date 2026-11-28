# HANDOFF Artist → Integrator — 2026-11-28

**Ветка:** `arena/cd54bfab-carnis-hub` · **Коммит:** `ec7b650` · **Автор:** Carnis Artist

Единая папка со ВСЕЙ переделанной работой Artist за сессию. Дерево `src/main/resources/assets/carnis/`
готово к вставке в мод (layout совпадает с принятыми ZIP 3.9.x). Превью — в `previews/`.

## 0. ПОСТОЯННАЯ ДИРЕКТИВА: нервы/синапсы — ВСЕГДА циан #00FFFF

Синапсы и нервные узлы в любом ассете — циан `(0,255,255)`. Оранжевый Р-3 `(255,92,57)` для нервов запрещён.
Всё свечение в этом handoff — циан, включая глазницы шлема брони (Директор 2026-11-28). См. `04-artist/PALETTE.md` §0.

## 1. Состав (14 моделей)

| Модель | Тип | identifier | кости/кубы | текстура | анимация |
|---|---|---|---|---|---|
| `cerebral_nexus` | entity | `geometry.carnis.cerebral_nexus` | 43/45 | 64x64 | да |
| `flesh_armor` | **броня игрока** (biped) | `geometry.flesh_armor` | 44/36 | 64x64 | — |
| `infected_creeper` | entity | `geometry.infected_creeper` | 37/31 | 64x64 | да |
| `infected_creeper_b` | entity | `geometry.infected_creeper_b` | 40/38 | 64x64 | да |
| `infected_skeleton` | entity | `geometry.infected_skeleton` | 32/31 | 64x64 | да |
| `infected_skeleton_b` | entity | `geometry.infected_skeleton_b` | 34/32 | 64x64 | да |
| `infected_spider` | entity | `geometry.infected_spider` | 41/39 | 64x64 | да |
| `infected_spider_b` | entity | `geometry.infected_spider_b` | 42/39 | 64x64 | да |
| `infected_zombie` | entity | `geometry.infected_zombie` | 35/36 | 64x64 | да |
| `infected_zombie_b` | entity | `geometry.infected_zombie_b` | 35/35 | 64x64 | да |
| `mind_eye` | entity | `geometry.carnis.mind_eye` | 11/30 | 64x64 | да |
| `nerve_moss` | block | `geometry.carnis.nerve_moss` | 7/6 | 32x32 | — |
| `pustule_cluster` | block | `geometry.carnis.pustule_cluster` | 8/7 | 32x32 | — |
| `spore_sprout` | block | `geometry.carnis.spore_sprout` | 9/8 | 32x32 | — |

**Группы:** cerebral_nexus (3.9.1) · mind_eye=hive_eye (3.9.3) · флора-блоки nerve_moss=neural_moss, pustule_cluster, spore_sprout (3.9.3) · infected ×8 (3.9.4 rev8) · flesh_armor (новый сет брони).

## 2. Файлы и SHA256

Каждая модель: `geo/<cat>/<name>.geo.json` + `textures/<cat>/<name>.png` (диффуз) + `<name>_glowmask.png` (эмиссив) + `<name>_e.png` (байт-идентичный алиас эмиссива) + `animations/entity/<name>.animation.json` (где есть).

| Модель | geo SHA | diffuse SHA | glowmask SHA |
|---|---|---|---|
| `cerebral_nexus` | `372a6b0a8ecfd455` | `17d1ee0247dd7337` | `5525ca2f05c12c50` |
| `flesh_armor` | `3892c7638d5f4217` | `6be527136fc3a620` | `12a6f2b0b71dd41d` |
| `infected_creeper` | `a6165d9d0c89df44` | `5f74b3b838db88d3` | `85fcdaaf5b593795` |
| `infected_creeper_b` | `20c43df154719323` | `a531bbbd7baf0e53` | `e03b3124af482368` |
| `infected_skeleton` | `35b5c55c07888bbe` | `4e236e5b62b016b6` | `e03b3124af482368` |
| `infected_skeleton_b` | `e99b58551b7e5417` | `5ce25d04c2e72be5` | `e03b3124af482368` |
| `infected_spider` | `5d1b6da496c84ab9` | `d8048fc23904b4fa` | `e03b3124af482368` |
| `infected_spider_b` | `7282f1efddc6f2e9` | `eb1d02b4126b9c07` | `e03b3124af482368` |
| `infected_zombie` | `d59f07661e4ca828` | `4978442a5bea471e` | `e03b3124af482368` |
| `infected_zombie_b` | `9aa5ec94ee4cfb60` | `1a88b74d017c6e3a` | `e03b3124af482368` |
| `mind_eye` | `ff0a2d9ab25788b2` | `83728f814b5bf01d` | `2ca6697d7d9cce75` |
| `nerve_moss` | `f90f09fb004a7447` | `92eebd518deb69ee` | `7b186c8105c0fe83` |
| `pustule_cluster` | `5d4f6b412f8beaef` | `c9cdc687d7423ea8` | `c72421b7cfb57ee0` |
| `spore_sprout` | `f878f8b9d2ac260c` | `95ce34939bea0457` | `a519702b0a9e3f8a` |

## 3. Соглашения и алиасы

- **Эмиссив:** мод читает `<texture>_glowmask.png` (`OptionalGlowLayer.java`). Файл `_e.png` — байт-идентичный алиас; оставлен для совместимости с ТЗ брони. Оба один цвет `(0,255,255)`.
- **Алиасы имён:** `mind_eye` = `hive_eye`; `nerve_moss` = `neural_moss` (один ассет, имя по ТЗ vs roadmap). identifier зафиксирован по ТЗ: `geometry.carnis.mind_eye`, `geometry.carnis.nerve_moss`.
- **flesh_armor:** geometry.flesh_armor, 36 кубов, Biped-риг игрока, inflate 0.25–0.5 (анти Z-fighting), per-face UV 1.12.0, 64×64. Анимации нет — следует анимациям игрока.
- **infected ×8:** диффуз/гео байт-идентичны принятому rev7; в rev8 изменён только цвет glowmask (синапсы → циан). Наросты attached, inflate 0.03, ваниль целая, паук ноги на земле.

## 4. Флаги Интегратору

1. **glow_check.py конфликтует с директивой:** legacy-гейт (A4-p7, ТЗ 3.7.0 §2.3) требует Р-3 `(255,92,57)` в glowmask, но нервы теперь циан по директиве Директора. crit3 даёт FAIL — это ожидаемо, приоритет у директивы. Требуется обновить гейт под циан для нервов либо вывести нервное свечение из-под него. Artist accept-скрипты не редактирует.
2. **Смена базиса перекраски:** nexus 3.9.1, флора 3.7.2, infected 3.9.4 — обновить реестры приёмки под новые байты (см. отчёты).
3. **flesh_armor — новый ассет брони**, не infected; нужен отдельный гейт свечения (циан) и регистрация armor-модели.

## 5. Где лежит остальная работа Artist (полный список)

- **Блочные текстуры (35 шт, Gate_A_35 + варианты):** `04-artist/src/main/resources/assets/carnis/textures/block/` — уже в mod-layout.
- **Исходники моделей/текстур/анимаций:** `04-artist/models/`, `04-artist/textures/`, `04-artist/animations/`.
- **Генераторы:** `04-artist/generators/` (flesh_armor.py, infected_upgrade.py, cerebral_nexus.py, hive_flora.py, mind_eye.py, flesh_palette.py и др.).
- **Палитра:** `04-artist/PALETTE.md` (§0 — правило циана).
- **Отчёты:** `00-board/reports/artist_*.md` (ключевые: artist_nerve_cyan_directive_rev8.md, artist_flesh_armor.md, artist_infected_cyan_nodes_rev7.md, artist_flesh_palette_393.md, artist_hive_wave_393.md, artist_cerebral_nexus.md).
- **ROADMAP:** `00-board/ROADMAP_artist.md`.
- **Исторические ZIP-пакеты (уже сдавались):** `04-artist/deliverables/` — horror blocks/items/tools/weapons (3.4.10–3.5.1), effect_icons, ossified_flesh D6, flora D7, tendrils A3A6/A3R1, palette A4p7, T3115/T3122/T3141, creatures 3.7.3, ТЗ-2/ТЗ-3, Gate_A_35; а также текущие 3.9.x: cerebral_nexus, infected_patch, hive_flora, mind_eye, infected_8mob_upgrade.

## 6. Превью (аудит-дашборды)

В `previews/`: flesh_armor_preview.png (360° + зум шлема/позвоночника), infected_8mob_upgrade_overview.png + ×8 покадровых, cerebral_nexus_preview/hero, mind_eye_preview, hive_flora_preview + по блокам. GIF-турнтаблы: `04-artist/previews/cerebral_nexus_turntable.gif`, `mind_eye_turntable.gif`, `infected_all8_animated.gif`.
