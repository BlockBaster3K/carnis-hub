# ПРОМПТ — ИНТЕГРАТОР (единая сдача ВСЕХ текстур Художника)

**Роль:** Интегратор · **От:** Carnis Artist · **Приоритет:** 1
**Ветка:** `arena/cd54bfab-carnis-hub` · **Базовый коммит Artist:** ревизия «васкулярная сеть ред.2 + различимые варианты плоти» (поверх «кровавая плоть + вены HD»)
**Начинай сразу.** Все текстуры собраны в ОДИН пакет и лежат в репо. Ниже — где всё искать,
как класть, и что требует твоей Java. Документ самодостаточен: все пути от корня репозитория.

> Это **текстурный** хэндофф: все 452 актуальных текстур в финальных jar-именах, одним
> resource-pack. Модели, geo, анимации, blockstates и Java-wiring — в профильных пакетах
> (§3) и прежних промптах (§6). Текстуры оттуда сюда уже сведены, дублировать не нужно.

---

## 0. Где искать — единая точка входа

**Главный пакет (все текстуры):**
`04-artist/deliverables/Carnis_ALL_Textures_HANDOFF.zip`
- 452 текстур · 454 записи (+README.md, +MANIFEST.txt) · 13943863 байт
- **SHA-256:** `e0e50976c5af9b8d8bcad4260b176f2128f11732ed830b2c081d67e14f78ebf9`
- Раскладка внутри: `assets/carnis/textures/<категория>/…` — финальные jar-пути.
- `MANIFEST.txt` внутри: каждый файл → SHA-256 → из какого пакета → категория.

**Канонические исходники в репо (если берёшь не из ZIP):**

| Что | Путь |
|---|---|
| Текстуры блоков | `04-artist/textures/block/` |
| Текстуры сущностей/BER-блоков/3D-предметов (авторские имена) | `04-artist/textures/*.png` (корень) |
| Текстуры предметов (иконки) | `04-artist/textures/item/` |
| Текстуры частиц | `04-artist/textures/particle/` |
| Оверлеи инфекции | `04-artist/textures/infection/` |
| Палитра (источник правды) | `04-artist/PALETTE.md` |
| Генераторы | `04-artist/generators/` |
| Превью-листы | `04-artist/previews/` |
| Отчёты | `00-board/reports/artist_*.md` |

⚠️ **Авторские имена ≠ jar-имена.** В репо-корне текстур лежат авторские имена
(`biome_heart`, `nerve_pillar`, `scion_larva`, `tendon_shield`, …). В главном пакете они
**уже переименованы под jar** (`pulsing_heart`, `nerve_pillar`, `brood_larva`, `sinew_shield_geo`, …).
Таблица соответствий — §4 и `Carnis_MasterOverhaul_HANDOFF/README.md` §2. **Бери из главного
пакета — переименовывать ничего не нужно.**

---

## 1. Как применять главный пакет

```bash
# все текстуры разом — поверх ресурсов мода (перезапись)
unzip -o 04-artist/deliverables/Carnis_ALL_Textures_HANDOFF.zip -d /tmp/alltex
cp -r /tmp/alltex/assets/carnis/textures/* \
      01-coder/3.7.3/src/main/resources/assets/carnis/textures/
```

Корень ресурсов мода: **`01-coder/3.7.3/src/main/resources/assets/carnis/`**
(твоя рабочая Java — `01-coder/3.7.3/src/main/java/com/carnis/mod/`).

- Пути внутри пакета = финальные jar-пути. Ничего не переименовывай.
- Это **только текстуры**. Чтобы новые блоки/сущности/предметы появились, нужны модели,
  geo, blockstates и регистрация — см. §3 (какой профильный пакет что даёт).
- `_e.png` / `_glowmask.png` кладутся вместе с диффузом. Что из них реально светится — §5.

---

## 2. Состав по категориям (428 текстур)

| Категория | Кол-во | Что внутри |
|---|---:|---|
| `textures/block/` | 224 | квадрант плоти (4 семьи × варианты × слоты), матрица конверсии (почва/кость/камень/бревно/крона/мембрана), улей (био-архитектура), BER-блоки (сердце/столп/купол/око/игла/плеть/мох/луковица/шипы), жидкости |
| `textures/entity/` | 79 | заражённые мобы (A/B-варианты), fleshborn, skystalker, амальгама, нексус, страж, личинка, око разума, флора |
| `textures/item/` | 25 | иконки брони (fleshbound / neuro_resonator), вёдра, 3D-предметы `*_geo.png` |
| `textures/particle/` | 86 | спрайты + покадровые + `_glowmask` (43 диффуза + 43 маски) |
| `textures/armor/` | 3 | `neuro_armor{,_e,_glowmask}.png` |
| `textures/misc/` | 11 | оверлеи инфекции `vein_overlay_s01..s10` + базовый `vein_overlay` |

Каждый набор идёт как `X.png` (диффуз) + `X_e.png` + `X_glowmask.png` (где применимо).
Заражённые мобы — пары `X.png` / `X_b.png` (вариант B). Квадрант — additionally слоты `_0.._3`.

---

## 3. Что drop-in, а что требует Java — маршрут по профильным пакетам

Текстуры уже в главном пакете. Ниже — **какой профильный пакет даёт модели/geo/регистрацию**
и какой промпт описывает Java-wiring. Применяй профильный пакет поверх главного (он добавит
модели/geo/blockstates; текстуры совпадут).

| Фича | Профильный пакет (модели/geo) | Промпт / отчёт (Java-wiring) | Статус |
|---|---|---|---|
| **Квадрант плоти** (16 слотов) | `Carnis_BiomeBlockSuite.zip` / `Carnis_HivePlus_FleshQuadrants.zip` | `integrator_artist_handoff_2026-11-30.md` §1 | **drop-in**, Java не нужна |
| **Матрица конверсии** (почва/кость/камень/бревно/крона/мембрана) | `Carnis_BiomeBlockSuite.zip` | `integrator_artist_handoff_2026-11-30.md` §2 | регистрация + render type |
| **Улей** (био-архитектура) | `Carnis_HivePlus_FleshQuadrants.zip` | `integrator_hive_bioarchitecture_handoff_2026-11-30.md` | регистрация + BER/cutout |
| **Частицы** | `Carnis_ParticleFXSuite.zip` | `integrator_artist_handoff_2026-11-30.md` §3 | 7 типов + провайдеры + fullbright |
| **Мастер-оверхол** (сердце/столп/купол/око/игла/плеть/страж/личинка/мох/луковица/шипы/жидкости/броня/3D-предметы) | `Carnis_MasterOverhaul_HANDOFF.zip` | `Carnis_MasterOverhaul_HANDOFF/README.md` §3 + `integrator_artist_handoff_2026-11-29.md` | BER + IDENT/анимации + GeoItem |
| **Заражённые мобы** (8 mob + wave2 + enderman/slime A/B) | `Carnis_3.12.0_infection_wave2_roster.zip`, `…_8mob_upgrade.zip`, `…_enderman_AB.zip`, `…_slime_AB_binary.zip` | `integrator_handoff_7pairs_fleshborn_infection.md` | замена + glowmask |
| **fleshborn / skystalker / амальгама / нексус** | `Carnis_3.13.0_carnis_fleshborn.zip`, `…_skystalker.zip`, `Carnis_FleshAmalgam.zip`, `Carnis_3.9.1_cerebral_nexus.zip` | `integrator_skystalker_handoff_2026-11-30.md`, `integrator_handoff_7pairs_fleshborn_infection.md`, `integrator_artist_handoff_2026-11-29.md` §1 | замена + glowmask |
| **Инфекция** (оверлеи 10 стадий) | `Carnis_InfectionStages_10x.zip`, `Carnis_InfectionOverlay_Revamp.zip` | `00-board/reports/artist_infection_stages.md` | HUD-оверлей |
| **Посадка предметов** (щит/огнемёт/инокулятор) | `Carnis_ItemDisplay_Fix.zip` | `integrator_artist_handoff_2026-11-29.md` §2 | GeoItem-wiring |

**SHA-256 ключевых пакетов для сверки:**

| Пакет | SHA-256 |
|---|---|
| `Carnis_ALL_Textures_HANDOFF.zip` | `163c680a0acda1a2e9a1c6bf5c57c7ba88a18249886a94adc2339e60bdd18abe` |
| `Carnis_BiomeBlockSuite.zip` | `84403ae432da93f2469254e41e72b862f9e52dc216c472f10735b52cbd79dbda` |
| `Carnis_HivePlus_FleshQuadrants.zip` | `6819931fa98b4b545e651da3274935011ac46fbf9b87a666825af34bba0160ab` |
| `Carnis_ParticleFXSuite.zip` | `8c44e500cf6c67bdc3cafa2bb1179e1a60f7edbd9dd2586bb878efa7fd4dfb10` |
| `Carnis_MasterOverhaul_HANDOFF.zip` | `1ef6a2c2867f923cde7f80afb767841937909a44ad749f3c7cafd5abdefb1228` |
| `Carnis_3.12.0_infection_wave2_roster.zip` | `3779095c775a8c34d80c6be74bd79d2e4ae521127970be7448db7bb47c93c0af` |
| `Carnis_InfectionStages_10x.zip` | `0280321db5e6d07be11fc16643afc5b824128370c6f38a59e47336716ab6212f` |

⚠️ **Нексус бери только из `Carnis_3.9.1_cerebral_nexus.zip`** (или главного пакета).
Нексус из `Carnis_HANDOFF_2026-11-28.zip` **устарел** (старая опора 1.5 блока).

---

## 4. Авторские имена → jar-имена (важно для Java)

Файлы в главном пакете уже в jar-именах, но **IDENT внутри geo и ключи анимаций остались
авторскими**. Java должна ссылаться на авторские IDENT/ключи (или переименуй их в geo под свои).
Полная таблица — `Carnis_MasterOverhaul_HANDOFF/README.md` §2. Ключевое:

| Объект (jar-имя файла) | IDENT в geo | Ключи анимаций |
|---|---|---|
| pulsing_heart | `geometry.carnis.biome_heart` | `animation.biome_heart.idle` / `.overload` |
| brood_larva | `geometry.carnis.scion_larva` | `animation.scion_larva.idle` / `.crawl` / `.bite` |
| thorn_whip | `geometry.carnis.barbed_whip` | `animation.barbed_whip.idle` / `.lash_attack` |
| sinew_shield | `geometry.carnis.tendon_shield` | — |
| bio_purifier | `geometry.carnis.purifying_flamethrower` | `animation.purifying_flamethrower.idle` / `.firing` |
| neural_moss | `geometry.carnis.nerve_moss` | — |
| hive_sentinel | `geometry.carnis.hive_sentinel` | `.idle_closed` / `.deploy` / `.shoot` |
| nerve_pillar / nerve_dome / all_seeing_eye / watch_needle / pneumatic_inoculator / neuro_armor / bone_scythe / ossified_scythe | IDENT совпадает с именем | см. README §2 |

---

## 5. Палитра и свечение — решение Директора, не менять

**Нервы/синапсы — ВСЕГДА циан `#00FFFF`.** Источник: `04-artist/PALETTE.md` §0 (постоянная
директива). Р-3 `#FF5C39` — только для НЕ-нервного свечения (жар: жерла огнеупорной плоти,
тление обугленной). В заражённых мобах/броне/флоре/нексусе Р-3 **не используется**.
Legacy-гейт `glow_check.py` требует Р-3 и конфликтует с директивой — приоритет у Директора,
конфликт флагать, accept-скрипты Ревизора **не редактировать**.

**Что реально светится, а что инертно:**

| Ассет | Кто читает маску | Статус |
|---|---|---|
| Сущности (`textures/entity/*_glowmask.png`) | `client/renderer/layer/OptionalGlowLayer.java` | **работает** |
| 3D-предметы (`textures/item/*_geo_glowmask.png`) | GeoItem-renderer + OptionalGlowLayer | **работает** (после wiring) |
| **Блоки** (`textures/block/*_e.png`, `*_glowmask.png`) | никто | **инертно** (задел) |
| **Частицы** (`textures/particle/*_glowmask.png`) | никто | **инертно**; светятся через `getLightColor()=0xF000F0` |

- Блоки/частицы: маски класть можно и нужно (не мешают), но сами по себе не светят.
  Эмиссив блоков — отдельный механизм (кастомный RenderType / шейдер / emissive quad);
  если Директор хочет светящиеся капилляры — ставь задачу Директору, не изобретай на месте.
- Частицы: `getLightColor()=0xF000F0` + `PARTICLE_SHEET_TRANSLUCENT` — твоя правка
  (`integrator_artist_handoff_2026-11-30.md` §3).

---

## 6. Актуальная ревизия блоков (image-27) — что изменилось

Последняя сдача блоков (`92ca1c3`, отчёт `00-board/reports/artist_biome_block_suite.md` §14):

- **Разрешение 128²** у квадранта и матрицы (мембраны остались 64² — не трогать).
- **Плоть красная** (рампы сняты с моделей Художника): R−G living 55 / fireproof 52 / ossified 41.
- **Бесшовность «как ванильная земля»:** общая тор-база + затухание вариант-деталей у кромки.
  Сдвиг бесшовен; поворот незаметен. Палиндромная симметрия убрана (не было «бабочек»).
- **Бревно НАПРАВЛЕННОЕ** (низ→верх): `necrotic_log_side` НЕ rotation-safe by design;
  торец `necrotic_log_top` — кольца. Модель `cube_column`: side=бок, end=торец. В вьюере
  ствол ставится без поворота. **Не крути бревно при постановке** — направленность сохранена.
- **Render type:** `spore_membrane_leaves` и `flesh_membrane_block_binary` — **cutout**
  (альфа 0/255); `flesh_membrane_block` — **translucent** (альфа 161…240). Выставь в
  `client/ClientModEvents.onClientSetup` через `ItemBlockRenderTypes.setRenderLayer`.
- **Квадрант:** слоты `_0.._3` = варианты `(0,1,2,0)` → канон выпадает 50%. Решение о
  выравнивании до 33/33/33 — за Интегратором/Директором (`…2026-11-30.md` §1).
- **Анимации блоков плоти отменены** (статичны). ⚠️ НЕ трогай 5 чужих `.mcmeta`:
  `nerve_pillar`, `sinew_spikes`, `stomach_pool`, `tainted_sludge_flow`, `tainted_sludge_still`.

**Глазная приёмка блоков:** площадка 8×8 каждого блока — ни шва, ни сетки, ни «бабочек»;
варианты чередуются. Эталон — `04-artist/previews/biome_suite_tiling_4x4.png`,
`quadrant_seamless_rotation.png`. Интерактив: `04-artist/viewer/quadrant.html`
(сцена «Скопление биома» по умолчанию), сервер `04-artist/tools/preview_server.py`.

---

## 7. Проверка после интеграции

```bash
# аудиты (accept-скрипты Ревизора НЕ редактировать)
.venv/bin/python 04-artist/tools/shade_density.py <zip>          # по диффуз-онли ZIP
.venv/bin/python 02-reviewer/tools/alpha_audit.py <zip> --baseline <baseline.zip>
.venv/bin/python tools/creature_shade_audit.py <zip> --tex-dir textures/block

# смоуки дашбордов
node 04-artist/tools/blocks_dashboard_smoke.mjs /tmp/vtest/node_modules   # 71/71
node 04-artist/tools/fx_dashboard_smoke.mjs /tmp/vtest/node_modules       # 125/125
node 04-artist/tools/quadrant_smoke_test.mjs /tmp/vtest/node_modules      # 8 сцен / 970 мешей
```

**Что уже проверено Artist (сверь после своих правок):**
- Блоки: PNG-гейты BAD none; шов/внутр.градиент ≤1.0 (rotation-safe), бревно translate 0.18 /
  rotate 22.97 (направленное); резкость вариантов 1.00–1.11; альфа 255 (cutout 0/255);
  glow чистый циан; `_e==_glowmask`; слоты `_0.._3==(0,1,2,0)`.
- Все 428 текстур главного пакета декодируются без ошибок; размеры согласованы
  (блоки 128², мембраны 64², сущности 64², иконки 16², броня 128²).

**Известные конфликты гейтов (флаги, не ошибки):** `glow_check.py` (жёсткий ростер + Р-3),
`shade_density.py` считает `_e` диффузом (гоняй по диффуз-онли), `PALETTE.md` §5 (7 цветов /
альфа 0/255) неприменим к частицам (Alpha Blending по ТЗ). **Слизень** `infected_slime{,_b}` —
полупрозрачный кокон (мягкая альфа, локальное исключение по директиве); в пакете основной
вариант, бинарный cutout — запасной (`…_slime_AB_binary.zip`). Не «чини» подгонкой ассетов.

---

## 9. Ревизия «васкулярная сеть ред.2 + различимые варианты плоти» (Директор)

**Отчёты:** `00-board/reports/artist_vascular_veins.md` (актуальный) +
`artist_blood_flesh_veins.md` (предыдущая ревизия). Всё уже в главном пакете (§0).

**A) Живая плоть — кровавое мясо + РАЗЛИЧИМЫЕ варианты.** `living_flesh_{0..3}.png`
(+`_block/_v1/_v2`) глубокий crimson (средний RGB ~(90,34,39)). Три варианта теперь
визуально разные: интерьерное различие 8.6→27.8 RGB (своя мраморная сеть: v0 мелкая,
v1 средняя, v2 крупная), кросс-бесшовность сохранена (шов/интерьер 1.21). Drop-in
перезапись слотов, Java/blockstate не нужны. Glow нервов циан #00FFFF. Прочие семейства
НЕ менялись (63 файла байт-идентичны).

**B) Васкулярная сеть — 12 вен 128²** `vein_t{1..4}_var{1..3}.png` + эмиссив
`vein_t{1..4}_var{1..3}_e.png` (`textures/block/`). Cutout, объёмный цилиндрический
шейдинг (контактная AO-тень → тёмный скат → тело → хребтовый валик → влажные блики),
иерархия стволов/ветвей/капилляров, узлы-аневризмы, подкожное ныряние. Палитра —
аналог живой плоти (кровавый crimson). **Эмиссив циан #00FFFF:** синапсы 1–2 px по
центрам магистралей + ядра узлов, бока чёрные.
- Покрытие по тирам (ред.12, 64×64, 4 равномерных тира): **T1 ~9.0% / T2 ~16.8% / T3 ~24.6% / T4 ~31.4%**.
  Вены 64×64, эволюция T1→T4 по вариациям; выпуклые капиллярные гребни КАК У ПЛОТИ,
  открытые провалы; общая периодическая кромка → любые стыки бесшовны; тёмная кровь, объём,
  мягкие влажные блики (эмиссив приглушён, НЕ циан); БЕЗ заливки/обводки/шума/центрального креста.
  Гладкие влажные канаты, белый глянец #FFFFFF/#FF8A9B, тень #0D0103, тело #D41434;
  T4 клубок канатов (не сетка); без шума/крестовин.
  T1 одиночный ствол+капилляры (~80% камень); T2 магистраль+узел+рукава; T3 ствол+
  мешок+вторичные; T4 сросшиеся пласты+каверны. Тир = градация заражения.
- **Ред.4 (анти-обои):** древовидная ациклическая сеть, массивные артерии 8-14 px,
  мокрые блики #E88D9B/#FFF0F2, тень #120103, тело #8A1424; 1 асимметричный коннектор/
  грань (Y40/X85), без центральной крестовины и замкнутых петель; циан только на оси.
- **Твоя Java:** `FleshVeinsBlock` (multipart cutout, копия GLOW_LICHEN) — выбор тира
  по стадии заражения (T1→T4) + случайный вариант из 3 (`vein_t{tier}_var{1..3}`).
  Модель `flesh_veins_face`: `render_type: minecraft:cutout`, `#vein` → диффуз
  тира/варианта. **Эмиссив** `_e.png` — через glow-слой рендера блока (OptionalGlowLayer
  / BER), либо `_glowmask.png` как emissiveMap. Профильный пакет: `Carnis_VascularVeins_HD.zip`.
- **Коннект гарантирован:** все 12 делят байт-идентичные краевые шлюзы {36,64,92} на
  4 гранях → любая вариация любого тира стыкуется с любой (свой/соседний тир) без швов.
  Капилляры у кромок растворяются stipple-fade. Поворот НЕ поддержан (директива) —
  бесшовность только сдвигом; при постановке не вращай текстуру вен.
- **Переименование:** старая система `flesh_veins_t*` УДАЛена → обнови ссылки текстур
  в blockstate/модели/Java на `vein_t*_var*` (+`_e`).
- Альфа бинарна (cutout); `alpha_audit --require-binary` 24 PNG 0 нарушений Exit 0.
- Превью: `04-artist/previews/vein_vascular_dashboard.png` (матрица 4×3, кросс-тир стык,
  3 фона, зум 400%), `flesh_veins_iso_showcase.png` / `flesh_veins_iso_diorama.png`.
- Live-витрина: `04-artist/viewer/flesh_veins.html` (:8004), smoke-тест 5 сцен OK.

---

## 8. Чек-лист сдачи Интегратора

- [ ] Главный пакет текстуры применён (§1), SHA сверен (§0)
- [ ] Профильные пакеты применены ради моделей/geo/blockstates (§3)
- [ ] Квадрант: 16 слотов перезаписаны, Java не тронута; решение по 50/25/25 принято (§6)
- [ ] Ревизия: living_flesh кровавый + различимые варианты drop-in; вены vein_t*_var* 12 шт + эмиссив _e (циан) — тир по стадии + случайный вариант, cutout, без вращения; ссылки на vein_* обновлены (§9)
- [ ] Матрица: блоки зарегистрированы, датоген перегенерирован; render type мембраны/кроны (§6)
- [ ] Бревно не крутится при постановке (направленное, §6)
- [ ] Улей: регистрация + BER/cutout по профильному промпту (§3)
- [ ] Частицы: 7 типов + провайдеры + fullbright + TRANSLUCENT (§3, §5)
- [ ] Мастер-оверхол: BER + IDENT/анимации + GeoItem по README §3 (§3, §4)
- [ ] Заражённые мобы / боссы: замена + glowmask (§3)
- [ ] Инфекция: HUD-оверлей 10 стадий (§3)
- [ ] Циан не перекрашен в Р-3 (§5); эмиссив блоков поставлен Директору, если нужен (§5)
- [ ] 5 чужих `.mcmeta` целы (§6)
- [ ] Аудиты и смоуки прогнаны (§7); глазная приёмка пройдена (§6)
- [ ] Отчёт в `00-board/reports/`

**Вопросы и блокеры — Директору, не догадками.** Accept-скрипты Ревизора не редактировать;
конфликты гейтов флагать. Текстуры не перерисовывать — они утверждены; твоя зона — wiring.
