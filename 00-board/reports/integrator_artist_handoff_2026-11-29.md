# Интегратор — приёмка артистического хендоффа 2026-11-29

**Дата:** 2026-11-29 · **Роль:** Интегратор · **Ветка-референс хендоффа:** `arena/cd54bfab-carnis-hub` (артефакты прочитаны через `git show FETCH_HEAD:…`, ветка НЕ переключалась)
**Рабочее дерево мода:** `/tmp/carnis-4000` (не git; дерево 4.0.0). Изменения не закоммичены.
**Копии отчётов:** `/tmp/carnis-4000/00-board/reports/` (артистские, 9 шт.) + этот отчёт; дубликат этого отчёта лежит в репозитории `/home/user/carnis-hub` → `00-board/reports/integrator_artist_handoff_2026-11-29.md`.

> **ЖЁСТКОЕ ОГРАНИЧЕНИЕ:** сборка/запуск/упаковка НЕ выполнялись. В этом окружении нет JDK/Gradle, а
> внешние maven-репозитории (maven.minecraftforge.net и т.п.) недоступны — компиляция, игра, jar,
> регистрация — **не проверялись вообще**. Ничего не выпускалось; выпуск — только после ревью Директора
> и команды «выпускай».

---

## 0. Состав хендоффа и целостность

| Пакет (в `04-artist/deliverables/`) | Размер | SHA-256 ZIP-префикс | Проверка |
|---|---|---|---|
| `Carnis_3.9.1_cerebral_nexus.zip` | 24 784 B | (zip blob 5941700a…) | unzip -t OK; применён |
| `Carnis_ItemDisplay_Fix.zip` | 77 984 B | (zip blob f4337ea9…) | unzip -t OK; применён |
| `Carnis_MasterOverhaul_HANDOFF.zip` | 242 551 B | (zip blob e6f8c48c…) | unzip -t OK; применён |

- Внутренний `MANIFEST.txt` мастер-оверхолла проверен программно: **118/118 строк сошлись по SHA-256**
  (109 ассетов + 9 отчётов), расхождений 0.
- После копирования выполнено пофайловое сравнение всего распакованного дерева с `/tmp/carnis-4000`:
  **0 расхождений** (109/109 файлов мастер-пакета, 4/4 нексуса-пакета, 3/3 предметного фикса).
- `HANDOFF_2026-11-28` (замороженный снапшот) **НЕ использовался** ни для одного файла.

---

## 1. NEXUS (одобрен) — применён

| Файл | Действие | Итог |
|---|---|---|
| `geo/entity/cerebral_nexus.geo.json` | REPLACE | byte-identical пакету |
| `textures/entity/cerebral_nexus.png` | REPLACE | byte-identical |
| `textures/entity/cerebral_nexus_glowmask.png` | REPLACE | byte-identical; 64×64, 1 цвет `(0,255,255,255)`, 110 px |
| `animations/entity/cerebral_nexus.animation.json` | без изменений | байт-в-байт совпал (idle/psychic_pulse/death) |
| `textures/entity/cerebral_nexus_e.png` | UPDATE (канон `04-artist/textures/`) | 194 B; 110 px, `(0,255,255,255)` — пиксель-в-пиксель как glowmask; **НЕ** из снапшота 11-28 |

**Приёмка (измерено мной по geo):**
- Опора (`root`, 4 куба): X[−8.00 … +8.01], Z[−8.00 … +8.01] = **16.01 px ≈ 1.001 блока** ✓ (было 24×24 px = 1.5 блока);
- куб `boss` — симметричный (центр (0,0)), кольцо-воротник под осью столба согласно художнику
  (расхождение < 0.01 юнита) — гейт «воротник под столбом» на совести художника, мной не перерисовывался;
- всего кубов: **45** (бюджет 35–45) ✓;
- IDENT `geometry.carnis.cerebral_nexus` — без изменений ✓; ключи `animation.cerebral_nexus.{idle,psychic_pulse,death}` — без изменений ✓;
- **Java не трогалась** (модель/рендерер/сущность/рег блок-сущности) ✓;
- рендер — `CerebralNexusRenderer` (GeoEntityRenderer + OptionalGlowLayer) — свечение пойдёт через glowmask ✓.

---

## 2. ITEM DISPLAY (в хендоффе помечен «pending approval» — выполнен по тексту задания интегратора; финальное «да» за Директором)

| Файл | Действие | Итог |
|---|---|---|
| `models/item/sinew_shield.json` | REPLACE | byte-identical; `builtin/entity` + display |
| `models/item/bio_purifier.json` | REPLACE | byte-identical; `builtin/entity` + display |
| `models/item/pneumatic_inoculator.json` | REPLACE | byte-identical; `builtin/entity` + display |

**Проверено программно (по JSON, не на глаз):**
- 1st/3rd person `_lefthand` == `_righthand` **точно** у всех трёх предметов (как и требует ванилла: `ItemTransform.apply(flag=true)` сам зеркалит ry/rz/tx) ✓;
- щит: 3rd person `rot[90,0,0] t[3,3,-2] s1.0`, 1st `rot[0,40,0] t[0,-8,-7] s1.05` (покрытие прицела 1% — по симулятору художника, см. `Carnis_ItemDisplay_Fix.zip/MANIFEST.txt`) ✓;
- огнемёт 1st `rot[0,30,0] t[2,-2,1] s0.62`; инокулятор 1st `rot[0,30,0] t[2,-2,1] s0.72`; у обоих 3rd `rot[0,20,-40]` ✓ (94%→1% и 30%→1% по художнику);
- GUI/ground/fixed/head не менялись против jar-версий, как и указано художником ✓.

### Щит — Java (требовался хендоффом)

В этом дереве `SinewShieldItem` **уже** реализует `GeoItem` и имеет `initializeClient → SinewShieldRenderer`
(+`OptionalGlowLayer`). Я **добавил** недостающее:

- `SinewShieldItem.registerControllers` — был пустым; добавлен контроллер `sinew_shield_idle`,
  `RawAnimation.begin().thenLoop("animation.sinew_shield.idle")`. `extends ShieldItem` — **сохранён** (механика блока/стойки).
- Создан `animations/item/sinew_shield.animation.json` (художник щит-анимацию не поставляет — файл был
  `"animations": {}`): минимальный idle, кости `item_root` (мягкий yaw/roll 0→1.5→3.0 s) и `umbo`
  (контр-микродвижение), `loop: true`. **Ключ: `animation.sinew_shield.idle`** — закреплён здесь как
  обязательная ссылка для Java/рендера.
- IDENT в geo — авторский `geometry.carnis.tendon_shield` (**не переименовывался**) ✓; текстура — `sinew_shield_geo.png`;
  прозрачные (полностью) `sinew_shield_geo_glowmask.png`/`_e.png` — `OptionalGlowLayer` такие файлы корректно
  пропускает (предупреждение раз в минуту, без падения) ✓.

### Косы (в хендоффе не значились, исправлен тот же класс бага)

- `models/item/bone_scythe.json` и `models/item/ossified_scythe.json`: в jar lefthand был **пре-зеркален**
  (`rot[0,270,±35]`, `t[-1,2,1]`) → двойное зеркалирование. Лефт-рука приведена к **точной копии**
  правой (правило «lefthand = копия», без ручного зеркала). Поза сохранена от jar (3rd `rot[0,90,-35]`, 1st `rot[0,90,0] s0.7`),
  GUI/ground/fixed/head не тронуты. `builtin/entity` уже был — Java-wiring (`BoneScytheItem`/`OssifiedScytheItem` implement `GeoItem` + рендереры + glow layer) уже присутствовал ✓.

---

## 3. FLESH AMALGAM — уже интегрирован, пакет не найден

`Carnis_FleshAmalgam.zip` ни в ветке-референсе, ни в `deliverables/` не найден (grep по ветке обрезался, прямого файла нет).
Проверено по дереву 4.0.0:
- `geo/entity/flesh_amalgam.geo.json` — IDENT `geometry.carnis.flesh_amalgam` ✓;
- `animations/entity/flesh_amalgam.animation.json` — 7 ключей: `idle, walk, attack, roar, slam, hurt, death` — все 7 ссылаются из `FleshAmalgamEntity` ✓;
- `FleshAmalgamRenderer` (GeoEntityRenderer + OptionalGlowLayer, shadowRadius 0.85), зарегистрирован в `ClientModEvents`; сущность в `ModEntities` ✓.

**Действий не требуется; ждать отдельный ZIP не нужно** (если он появится с новым IDENT — это отдельная приёмка).
Заметка: legacy `flesh_amalgam_glowmask.png` — оранжевый `(255,92,57,255)`; вне хендоффа, **не перекрашивался**.

---

## 4. MASTER OVERHAUL — применён (109/109 файлов)

### 4.1 Копирование

`assets/carnis/*` из пакета скопированы поверх `src/main/resources/assets/carnis/` **с перезаписью**:
17 файлов заменили отличающиеся геокопии (замены перечислены ниже), 92 совпали байт-в-байт.
Имена файлов — jar-style; IDENT/ключи внутри geo/animation — **авторские, не переименовывались**.
`HANDOFF_2026-11-28` не использовался.

**Заменённые 17 файлов:**
`geo/block/{all_seeing_eye, nerve_dome, nerve_pillar, pulsing_heart, thorn_whip, watch_needle}.geo.json` ·
`geo/entity/{brood_larva, hive_sentinel}.geo.json` ·
`geo/item/{bio_purifier, bone_scythe, neuro_armor, ossified_scythe, pneumatic_inoculator, sinew_shield}.geo.json` ·
`models/item/{sinew_shield, bio_purifier, pneumatic_inoculator}.json` (последние 3 также в §2 — это одни и те же файлы).

Отчёты шагов 1–7, хотфикс мха и баг-репорт глаза скопированы в `00-board/reports/` (9 файлов) для сверки.

### 4.2 Java-чеклист художника (§3) — статус

| § | Пункт | Статус |
|---|---|---|
| 3.1 | `.noOcclusion()` в `HIVE_EYE` (ModBlocks) | **уже было** (строка регистрации HIVE_EYE, `.noOcclusion()`) ✓ — баг «Ока Разума» закрыт ранее, ассеты не тронуты |
| 3.2 | Сердце → `geometry.carnis.biome_heart`, `animation.biome_heart.idle`/`.overload` | ссылки Java → `animation.biome_heart.idle` (BlockEntity + Item) ✓; `.overload` в Java не заведён (решение прежнее, импульс — отдельно) |
| 3.3 | Столп: только `animation.nerve_pillar.idle`; `_0.._3` варианты не использовать | код ссылается только на `.idle` ✓; референсов `nerve_pillar_N` в ресурсах/Java **нет** ✓; `nerve_pillar.png.mcmeta` (frames:[0], frametime 6) не тронут ✓ |
| 3.4 | Купол: `nerve_dome` geo + BER | `NerveDomeRenderer` (GeoBlockRenderer + OptionalGlowLayer) зарегистрирован на `NERVE_DOME_CORE` ✓; статичные `nerve_dome_core/shell` модели и их текстуры оставлены (валидны, используются как particle/fallback; content не удалялся) ✓ |
| 3.5 | Всевидящее Око: BER + `.noOcclusion()` | `AllSeeingEyeRenderer` + `OptionalGlowLayer` зарегистрирован ✓; регистрация в ModBlocks уже `.noOcclusion()` ✓ |
| 3.6 | Сторожевая Игла: новый блок + BER + `.noOcclusion()` | в jar-моде «игла» = `sentinel_spire` (`WatchNeedleGeoModel` → `geo/block/watch_needle.geo.json`, IDENT `geometry.carnis.watch_needle`, `animation.watch_needle.idle`), BER `SentinelSpireRenderer` зарегистрирован ✓, `SENTINEL_SPIRE` — с `.noOcclusion()` ✓ |
| 3.7 | Плеть: BER + `.noOcclusion()` | `ThornWhipRenderer` + `OptionalGlowLayer` на `THORN_WHIP` ✓ `.noOcclusion()` есть ✓; `thorn_whip_tip` (статичный блок-наконечник) **сохранён** — контент не удалялся; художник считает его неиспользуемым, это предмет отдельного решения Директора |
| 3.8 | Страж: ключи `idle_closed/deploy/shoot` | `HiveSentinelEntity` ссылается ровно на эти три ✓ |
| 3.9 | Луковица: blockstate покрывает `hanging`×`pulsing` | `blockstates/flesh_bulb.json` покрывает все 4 комбинации → одна модель (`flesh_bulb` / `flesh_bulb_floor`) ✓; пульс — через `_e`/glowmask; BER `FleshBulbEmissiveRenderer` дорисовывает `flesh_bulb_e.png` ✓ (уже был, хеш `_e` совпал с пакетом) |
| 3.10 | Личинка → `geometry.carnis.scion_larva`, `animation.scion_larva.{idle,crawl,bite}` | ссылки Java → `scion_larva.*` (включая `bite`) ✓; **добавил** `OptionalGlowLayer` в `BroodLarvaRenderer` (cyan-glowmask личинки раньше не рендерился) ✓ |
| 3.11 | Щит и косы 3D | §2 выше ✓ (щит — GeoItem + idle; косы — GeoItem уже были; модели созданы/исправлены) |
| 3.12 | Огнемёт → `purifying_flamethrower.{idle,firing}` | ссылки Java → `animation.purifying_flamethrower.idle/firing` ✓ |
| 3.13 | Инокулятор: IDENT совпадает; `.idle` + `.fire` | ссылки Java → `animation.pneumatic_inoculator.idle/fire` ✓; **добавил** `OptionalGlowLayer` в `PneumaticInoculatorRenderer` ✓ |
| 3.14 | Жидкости drop-in | `ModFluids` регистрируют `tainted_sludge`/`gastric_acid` (+ buckets, `.mcmeta` 16 кадров) ✓; **замечание ниже про frametime** |
| 3.15 | Мох/броня/иконки — drop-in | `NeuralMossRenderer` (BER + glow) ✓; `NeuroArmorRenderer` → `geo/item/neuro_armor.geo.json`, IDENT совпал, biped-кости прежние ✓; иконки нейро/плотевого сетов скопированы ✓ |
| 3.16 | Статичный эмиссив — циан `#00FFFF`, wiring за Интегратором | см. §4.4 — все мастер-ассеты с эмиссивом подключены через `OptionalGlowLayer`/`FleshBulbEmissiveRenderer`; все _e/_glowmask мастер-пакета = `(0,255,255)` либо полностью прозрачны ✓ |

### 4.3 Сверка идентификаторов/ключей (измерено)

- Все 71 java-ссылки `"animation.*"` разрешимы во всех `animations/**/*.json` — **0 пропущенных ключей** ✓
  (включая `biome_heart.idle`, `nerve_pillar.idle`, `barbed_whip.idle/lash_attack`, `hive_sentinel.idle_closed/deploy/shoot`,
  `scion_larva.idle/crawl/bite`, `purifying_flamethrower.*`, `pneumatic_inoculator.*`, `watch_needle.idle`, `sinew_shield.idle`).
- IDENT `geometry.carnis.*` во всех geo — **0 дубликатов**; авторские IDENT сохранены дословно ✓.
- Все 550 `*.json` в `src/` парсятся ✓.
- Аудит ссылок ассеты↔модели↔блокстейты↔звуки: **0 битых** (звуки → .ogg, модели → текстуры/parents, blockstates → модели, атлас → `tainted_sludge_still/flow`) ✓.

### 4.4 Glow-гейт (решение интегратора, зафиксировано)

- Директива **cyan_all** (`#00FFFF`) — приоритет над R-3. Все glowmask/_e файлы **этого хендоффа** проверены
  пиксельно: непрозрачные пиксели либо `(0,255,255,255)`, либо файл полностью прозрачен
  (`bone_scythe_geo_[e|glowmask]`, `ossified_scythe_geo_[e|glowmask]`, `sinew_shield_geo_[e|glowmask]` — заглушки художника).
- `tools/glow_check.py` — legacy-скоуп (ровно 8 infected-мобов, оранжевый `(255,92,57)`), **к мастер-ассетам не применялся и не редактировался**;
  конфликт Р-3/циан зафиксирован художником в отчётах — разрешаю в пользу cyan_all для этого хендоффа.
- Legacy-ассеты вне хендоффа (оранжевый `infected_*`, `parasitic_tendril`, `biomass_maggot`, `flesh_amalgam`) — **не перекрашивались**.
  Заметка к сведению Директора: у `ParasiticTendrilRenderer`/`BiomassMaggotRenderer` glowmask’и в ресурсах есть, но слои их не подключены —
  прежнее поведение сохранено (это не баг данного хендоффа).
- `BroodLarvaRenderer` и `PneumaticInoculatorRenderer` — добавлены `OptionalGlowLayer` (единственные master-ассеты с циан-масками, у которых glow не был подключён).

### 4.5 Замечания/решения (все явные)

1. **`.mcmeta` жидкостей:**README ¶шаг 6 говорит «frametime 6, interpolate true», но сам пакет поставляет
   `frametime: 2` **без** `interpolate`. Приняты **байты пакета** (правило «byte-identical»); бесшовность
   16-кадровой анимации проверить в игре.
2. `thorn_whip_tip` сохранён (см. 3.7) — удаление = потеря контента, требуется решение Директора.
3. `all_seeing_eye_iris.png` сохранён (ссылается статичная модель; художник разрешил удалить после BER, но удаление не требовалось).
4. `nerve_dome_core`/`nerve_dome_shell` статические модели и текстуры сохранены как fallback/particle (контент не удалялся).
5. Предпросмотр `item_display_fix_preview.png` из ItemDisplay-фикса в ресурсы не копировался (не ассет).
6. **Никаких новых предметов/блоков/мобов не добавлено; ничего не удалено.**
7. Версия `gradle.properties` = 4.0.0, не менялась. Теги/теги-эндпоинты не трогались.

---

## 5. Итоговый перечень изменений

**Заменено (ассеты, byte-identical после копирования):** 3 (nexus) + 1 (`cerebral_nexus_e.png`, канон) + 3 (item display) + 17 (master) = 24 файла.
**Новое:** `animations/item/sinew_shield.animation.json` (idle, ключ `animation.sinew_shield.idle`).
**Изменено:** `models/item/bone_scythe.json`, `models/item/ossified_scythe.json` (lefthand = точная копия righthand).
**Java (3 файла):** `SinewShieldItem.java` (+idle-контроллер `sinew_shield_idle`), `BroodLarvaRenderer.java` (+OptionalGlowLayer), `PneumaticInoculatorRenderer.java` (+OptionalGlowLayer).
**00-board/reports/:** 9 артистских отчётов скопированы + этот отчёт.
**Репозиторий `/home/user/carnis-hub`:** только аддитивная копия этого отчёта (`00-board/reports/integrator_artist_handoff_2026-11-29.md`); `04-artist/**` не тронут.

## 6. Что НЕ проверено и что требуется от Директора

- ❌ Сборка/компиляция/запуск (нет JDK/Gradle, maven закрыт). Явные риски компиляции сняты чтением кода, но **не гарантированы**.
- ❌ Визуальная приёмка в игре: 3D-щит в руке, покрытие прицела 1% (по симулятору художника), нексус 1 блок + воротник под столбом, BER купола/ока/иглы, бесшовность жидкостей, свечение (cyan) всех BER, позы кос.
- ❌ Выпуск. Требуется: ревью Директора → «выпускай» → сборка → полный чеклист в игре → упаковка по правилам репозитория.
- В том же дереве лежит неприменённое/непроверенное фриза-митигационное изменение (Track A) — оно так же не скомпилировано; отчёты по нему отдельно.

**Подпись интегратора:** ассеты применены байт-в-байт; IDENT/ключи не переименовывались; lefthand нигде не пре-зеркалён; контент не удалён; сборка и выпуск не выполнялись.
