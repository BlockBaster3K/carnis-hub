# CARNIS MASTER OVERHAUL — полная передача Интегратору (ШАГИ 1–7 + хотфикс мха + баг-репорт глаза)

**Дата сборки:** 2026-11-29 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Единая точка входа:** этот каталог. Всё, что создано за 7 шагов мастер-оверхолла, лежит здесь в **jar-именах**
(проверено по `carnis-3.18.0.jar`), готовое к замене старых ассетов.

```
Carnis_MasterOverhaul_HANDOFF/
├── README.md            ← этот документ (начни отсюда)
├── MANIFEST.txt         ← все файлы + SHA256 + из какого шага
├── assets/carnis/       ← ГОТОВОЕ ДЕРЕВО: копируй поверх src/main/resources/assets/carnis/
└── reports/             ← отчёты по шагам 1–7, хотфикс мха, баг-репорт «ока разума»
```

Те же файлы одним архивом: `04-artist/deliverables/Carnis_MasterOverhaul_HANDOFF.zip`.

---

## ⚠ ХОТФИКС 2026-11-28 — meat_bulb / flesh_bulb: якорь и луковица совпадают

**Баг:** напольная луковица (`flesh_bulb_floor`) была смещена к +X (тело x7.8..10.2 / в jar-модели x9..15),
а эмиссив-якорь (циан-маска) рисуется строго в центре блока → маска и луковица не сходились.
**Причина — сторона Artist:** асимметричная floor-геометрия при центрированном якоре. Потолочная
вариация (`flesh_bulb`) уже центрирована и бага не имела.
**Фикс:** `models/block/flesh_bulb_floor.json` пересобран ЦЕНТРОВАННЫМ — тело луковицы строго
`6..10` по X и Z (центр 8,8), росток по центру, усики свисают симметрично. Glowmask не менялся
(крест в центре текстуры 16,16 → через world-UV ложится ровно на верхнюю грань центрированного тела).
Теперь якорь и луковица совпадают для floor и ceiling и остаются совмещёнными при любой случайной
ротации вокруг центра блока. SHA нового floor-файла в MANIFEST: `4ccdb847…6ef76` `[STEP3+ANCHOR-FIX]`.
**Интегратору:** замени `flesh_bulb_floor.json` этим файлом; если есть `flesh_bulb_floor_pulse.json` —
центрируй и его (инфлейт тела вокруг 8,8). Если «случайное место» даёт случайный XZ-сдвиг модели
(`OffsetType.XZ`/`getOffset`) — применяй ТОТ ЖЕ сдвиг к эмиссив-проходу якоря (или `OffsetType.NONE`);
центрированная модель устраняет рассинхрон от ротации, но не от трансляции всего блока. Подробности:
`00-board/prompts/integrator_meat_bulb_anchor_fix.md`.

---

## 0. Как применять

1. Скопируй `assets/carnis/*` поверх `src/main/resources/assets/carnis/` (с перезаписью).
   Пути внутри дерева = финальные jar-пути, переименовывать ничего не нужно.
2. Выполни Java-пункты из §3 (идентификаторы/анимации/регистрации — зона Интегратора).
3. Сверься с таблицей идентификаторов §2: **имена файлов заменены на jar-имена, но IDENT внутри geo
   и ключи анимаций оставлены авторскими** (файлы байт-в-байт равны утверждённым артефактам, SHA в отчётах).
   Java должна ссылаться на авторские IDENT/ключи из таблицы — либо переименуй их в geo/animation под свои.
4. Статические JSON (blockstates/models) уже переписаны под новые имена и **самосогласованы** —
   аудит всех внутренних ссылок `carnis:` пройден (0 битых).

**Что НЕ входит в пакет (остаётся у Интегратора как есть):** ванильные fallback-модели блоков
(`models/block/pulsing_heart.json` и т.п. — particle/breaking), blockstates сердца/столпа/мха,
старые 2D-иконки `sinew_shield.png`, `bone_scythe.png`, `ossified_scythe.png` (нужны как fallback,
пока 3D-предметы не подключены, §3.11), варианты текстур `nerve_pillar_0..3.png`,
`sinew_spikes_0..3.png`, модели `flesh_bulb*_pulse.json`, `thorn_whip_tip.*`, `all_seeing_eye_iris.png`
(после перехода на BER/новую модель становятся неиспользуемыми — можно удалить).

---

## 1. Состав по шагам (что заменяет что)

### ШАГ 1 — сердце, столп, купол (коммит `fe16a5c`)

| Объект | Файлы в `assets/carnis/` | Заменяет в jar | Статус |
|---|---|---|---|
| Сердце (`biome_heart` → **pulsing_heart**) | `geo/block/pulsing_heart.geo.json`, `textures/block/pulsing_heart{,_glowmask,_e}.png`, `animations/block/pulsing_heart.animation.json` | те же пути | замена + Java §3.2 (IDENT/анимации) |
| Столп (**nerve_pillar**) | `geo/block/nerve_pillar.geo.json`, `textures/block/nerve_pillar{,_glowmask,_e}.png`, `animations/block/nerve_pillar.animation.json` | те же пути | замена + Java §3.3 (анимации/варианты) |
| Купол (**nerve_dome**) | `geo/block/nerve_dome.geo.json`, `textures/block/nerve_dome{,_glowmask,_e}.png`, `animations/block/nerve_dome.animation.json` | в jar купол — ванильные `nerve_dome_core/shell` | **новый BER** §3.4 |

### ШАГ 2 — био-турели (коммит `f7e0f5f`)

| Объект | Файлы в `assets/carnis/` | Заменяет в jar | Статус |
|---|---|---|---|
| Всевидящее око (**all_seeing_eye**) | `geo/block/all_seeing_eye.geo.json`, `textures/block/all_seeing_eye{,_glowmask,_e}.png`, `animations/block/all_seeing_eye.animation.json` | ванильная `models/block/all_seeing_eye.json` + текстуры | **новый BER** §3.5 (эволюция, НЕ копия hive_eye) |
| Сторожевая игла (**watch_needle**) | `geo/block/watch_needle.geo.json`, `textures/block/watch_needle{,_glowmask,_e}.png`, `animations/block/watch_needle.animation.json` | в jar нет | **новый блок** §3.6 |
| Плеть (`barbed_whip` → **thorn_whip**) | `geo/block/thorn_whip.geo.json`, `textures/block/thorn_whip{,_glowmask,_e}.png`, `animations/block/thorn_whip.animation.json` | ванильные `thorn_whip{,_tip}` | **перевод на BER** §3.7 |
| Страж (**hive_sentinel**) | `geo/entity/hive_sentinel.geo.json`, `textures/entity/hive_sentinel{,_glowmask,_e}.png`, `animations/entity/hive_sentinel.animation.json` | те же пути | замена + Java §3.8 (ключи анимаций) |

### ШАГ 3 — статичные блоки, БЕЗ GeckoLib (коммит `dd8d476` + упаковочный фикс 2026-11-29)

| Объект | Файлы в `assets/carnis/` | Заменяет в jar | Статус |
|---|---|---|---|
| Шипы (`tendon_spikes` → **sinew_spikes**) | `models/block/sinew_spikes.json`, `models/item/sinew_spikes.json`, `blockstates/sinew_spikes.json`, `textures/block/sinew_spikes.png` | те же пути | **drop-in** (варианты `_0.._3.png` больше не нужны) |
| Луковица (`meat_bulb` → **flesh_bulb**) | `models/block/flesh_bulb.json` (потолок), `models/block/flesh_bulb_floor.json` (пол), `models/item/flesh_bulb.json`, `blockstates/flesh_bulb.json`, `textures/block/flesh_bulb{,_e,_glowmask}.png` | те же пути | **drop-in**; blockstate покрывает `hanging`×`pulsing` (обе фазы pulsing → одна модель, §3.9) |

### ШАГ 4 — личинка (коммит `7f04497`)

| Объект | Файлы в `assets/carnis/` | Заменяет в jar | Статус |
|---|---|---|---|
| Личинка (`scion_larva` → **brood_larva**) | `geo/entity/brood_larva.geo.json`, `textures/entity/brood_larva{,_glowmask,_e}.png`, `animations/entity/brood_larva.animation.json` | те же пути | замена + Java §3.10 (IDENT/анимации) |

### ШАГ 5 — 3D-предметы (коммит `ccbb2d4`)

| Объект | Файлы в `assets/carnis/` | Заменяет в jar | Статус |
|---|---|---|---|
| Щит (`tendon_shield` → **sinew_shield**) | `geo/item/sinew_shield.geo.json`, `textures/item/sinew_shield_geo{,_glowmask,_e}.png`, **`models/item/sinew_shield.json`** (display подобран) | 2D-иконка `sinew_shield.png` (остаётся fallback) | **подключение 3D** §3.11 |
| Костяная коса (**bone_scythe**) | `geo/item/bone_scythe.geo.json`, `textures/item/bone_scythe_geo{,_glowmask,_e}.png` | 2D-иконка (fallback) | **подключение 3D** §3.11 |
| Окостенелая коса (**ossified_scythe**) | `geo/item/ossified_scythe.geo.json`, `textures/item/ossified_scythe_geo{,_glowmask,_e}.png` | 2D-иконка (fallback) | **подключение 3D** §3.11 |

### ШАГ 6 — оружие, жидкости, вёдра (коммит `bba2839`, rev3)

| Объект | Файлы в `assets/carnis/` | Заменяет в jar | Статус |
|---|---|---|---|
| Огнемёт (`purifying_flamethrower` → **bio_purifier**) | `geo/item/bio_purifier.geo.json`, `textures/item/bio_purifier{,_glowmask,_e}.png`, `models/item/bio_purifier.json` (display!), `animations/item/bio_purifier.animation.json` | те же пути | замена + Java §3.12 (IDENT/анимации) |
| Инокулятор (**pneumatic_inoculator**) | `geo/item/pneumatic_inoculator.geo.json`, `textures/item/pneumatic_inoculator_geo{,_glowmask,_e}.png`, `models/item/pneumatic_inoculator.json` (display!), `animations/item/pneumatic_inoculator.animation.json` | те же пути (текстура в jar — `_geo.png`) | замена, IDENT совпадает; анимации §2 |
| Заражённая слизь (`infected_slime` → **tainted_sludge**) | `textures/block/tainted_sludge_{still,flow}.png` + `.mcmeta`, `textures/item/tainted_sludge_bucket.png`, `models/item/tainted_sludge_bucket.json`, `models/block/tainted_sludge.json`, `blockstates/tainted_sludge.json` | те же пути | **drop-in** (бордовая плоть, бесшовная анимация) |
| Желудочный сок (`gastric_juice` → **gastric_acid**) | `textures/block/gastric_acid_{still,flow}.png` + `.mcmeta`, `textures/item/gastric_acid_bucket.png`, `models/item/gastric_acid_bucket.json`, `models/block/gastric_acid.json`, `blockstates/gastric_acid.json` | те же пути | **drop-in** (зелёная кислота, бесшовная анимация) |

`.mcmeta`: `frametime 6, interpolate true` (конвенция jar). Вёдра — 16×16 ванильного вида, альфа {0,255}.

### ХОТФИКС — нервный мох (коммит `f503f4b`)

| Объект | Файлы в `assets/carnis/` | Заменяет в jar | Статус |
|---|---|---|---|
| Мох (`nerve_moss` → **neural_moss**) | `geo/block/neural_moss.geo.json`, `textures/block/neural_moss{,_e,_glowmask}.png` | те же пути | **drop-in** (IDENT совпадает; ковёр непрозрачный, 578/578 UV-текселей) |

### ШАГ 7 — броня + иконки (коммиты `ddc1b7f` → `cf7245a` → `c77ea00`, rev3)

| Объект | Файлы в `assets/carnis/` | Заменяет в jar | Статус |
|---|---|---|---|
| Нейро-резонаторная броня (**neuro_armor**) | `geo/item/neuro_armor.geo.json`, `textures/armor/neuro_armor{,_glowmask,_e}.png`, `animations/armor/neuro_armor.animation.json` | те же пути | **drop-in** (IDENT и biped-кости совпадают; 88 кубов, покрытие тела 100% — «стерильность») |
| Иконки нейро-сета | `textures/item/neuro_resonator_{helmet,chestplate,leggings,boots}.png` | те же пути | **drop-in** (16×16, альфа {0,255}) |
| Иконки плотевых | `textures/item/fleshbound_{helmet,chestplate,leggings,boots}.png` | те же пути | **drop-in** |

### БАГ-РЕПОРТ — «Око разума» (передача Интегратору)

`reports/artist_eye_transparency_handoff.md` — **Java-фикс одной строкой**: `hive_eye` зарегистрирован
без `.noOcclusion()` при BER-рендере → грани соседей вырезаются. Добавить `.noOcclusion()` в
`ModBlocks.java` (регистрация `HIVE_EYE`). Ассеты глаза не меняются.

---

## 2. Идентификаторы и ключи анимаций (ВАЖНО для Java)

Файлы переименованы под jar, **содержимое geo/animation — авторское, байт-в-байт утверждённое**.
Java должна ссылаться на столбец «IDENT/анимации в пакете» (или переименуй их внутри файлов под свои старые).

| Объект (jar-имя файла) | IDENT в geo пакета | IDENT в jar 3.18.0 | Ключи анимаций в пакете | Ключи в jar 3.18.0 |
|---|---|---|---|---|
| pulsing_heart | `geometry.carnis.biome_heart` | `geometry.carnis.pulsing_heart` | `animation.biome_heart.idle`, `.overload` | `animation.pulsing_heart.pulse` |
| nerve_pillar | `geometry.carnis.nerve_pillar` | совпадает | `animation.nerve_pillar.idle` | `.idle`, `.pulse` |
| nerve_dome | `geometry.carnis.nerve_dome` | — (ванильная модель) | `animation.nerve_dome.idle` | — |
| all_seeing_eye | `geometry.carnis.all_seeing_eye` | — | `animation.all_seeing_eye.idle`, `.blink` | — |
| watch_needle | `geometry.carnis.watch_needle` | — | `animation.watch_needle.idle` | — |
| thorn_whip | `geometry.carnis.barbed_whip` | — | `animation.barbed_whip.idle`, `.lash_attack` | — |
| hive_sentinel | `geometry.carnis.hive_sentinel` | совпадает | `animation.hive_sentinel.idle_closed`, `.deploy`, `.shoot` | `.idle`, `.walk`, `.attack`, `.hurt`, `.death` |
| brood_larva | `geometry.carnis.scion_larva` | `geometry.carnis.brood_larva` | `animation.scion_larva.idle`, `.crawl`, `.bite` | `.idle`, `.crawl`, `.build`, `.walk`, `.attack`, `.hurt`, `.death` |
| sinew_shield | `geometry.carnis.tendon_shield` | — (2D) | — | — |
| bone_scythe | `geometry.carnis.bone_scythe` | — (2D) | — | — |
| ossified_scythe | `geometry.carnis.ossified_scythe` | — (2D) | — | — |
| bio_purifier | `geometry.carnis.purifying_flamethrower` | `geometry.carnis.bio_purifier` | `animation.purifying_flamethrower.idle`, `.firing` | `animation.bio_purifier.idle`, `.firing` |
| pneumatic_inoculator | `geometry.carnis.pneumatic_inoculator` | совпадает | `animation.pneumatic_inoculator.idle`, `.fire` | `.fire` |
| neural_moss | `geometry.carnis.nerve_moss` | совпадает | — | (пусто) |
| neuro_armor | `geometry.carnis.neuro_armor` | совпадает | `animation.neuro_armor.idle`, `.pulse` | (пусто) |

---

## 3. Java-задачи Интегратора (чек-лист)

1. **Баг «Око разума» (срочно):** `.noOcclusion()` в регистрацию `HIVE_EYE` (`ModBlocks.java`).
   Подробности и доказательства — `reports/artist_eye_transparency_handoff.md`.
2. **Сердце:** ссылки Java → `geometry.carnis.biome_heart`, анимации `animation.biome_heart.idle` / `.overload`
   (старый ключ `pulse` заменён на `idle`; `overload` — для перегрузки, если нужна).
3. **Столп:** осталась только `animation.nerve_pillar.idle` (старый `pulse` удалён — убери ссылку или смапь на idle).
   Варианты `nerve_pillar_0..3.png` больше не используются: на все стадии укажи `nerve_pillar.png`.
4. **Купол:** новый GeckoLib-geo `nerve_dome`. Подключи BER к блоку купола (сейчас ванильные core/shell-модели).
   Как свести core/shell к одной BER-модели — решение Интегратора (например, рендер geo на core-блоке).
5. **Всевидящее око:** новый BER-блок (продвинутая эволюция hive_eye). Зарегистрируй/переведи на
   `ENTITYBLOCK_ANIMATED` + renderer; ванильная модель и `all_seeing_eye_iris.png` больше не нужны.
   **Не забудь `.noOcclusion()`** (тот же паттерн, что баг hive_eye!).
6. **Сторожевая игла:** новый блок + BER + `.noOcclusion()`.
7. **Плеть:** переведи `thorn_whip` на BER (`geometry.carnis.barbed_whip`, анимации `.idle` / `.lash_attack`),
   `.noOcclusion()`. Старые `thorn_whip_tip` модель/текстура не используются.
8. **Страж:** IDENT тот же, но контроллер анимаций → `idle_closed` / `deploy` / `shoot`
   (старые `idle/walk/attack/hurt/death` удалены — это турель, не ходячий моб).
9. **Луковица:** blockstate пакета покрывает `hanging`×`pulsing` (4 варианта, pulsing=true → та же модель).
   Если хочешь визуальный пульс — делай через эмиссив `_e`/glowmask (wiring на тебе).
   Старые `flesh_bulb_pulse` / `flesh_bulb_floor_pulse` модели не используются.
10. **Личинка:** ссылки Java → `geometry.carnis.scion_larva`, анимации `animation.scion_larva.idle` / `.crawl` / `.bite`.
11. **Щит и косы (3D):** `models/item/sinew_shield.json` **уже в пакете** (display подобран симулятором:
    щит вертикальный, умбон вперёд, от 1-го лица в нижнем-правом углу, прицел свободен). Для кос создай
    `models/item/{bone_scythe,ossified_scythe}.json` по образцу `bio_purifier.json`. Подключи GeckoLib
    item-renderer к предметам, текстуры `*_geo.png`. **ВАЖНО про щит:** `SinewShieldItem extends ShieldItem`
    без GeoItem-рендера, а jar-модель — `item/generated` (плоский спрайт). Чтобы 3D-щит отрисовался,
    `SinewShieldItem` должен реализовать `GeoItem` + `initializeClient` → `GeoItemRenderer` (паттерн
    `BioPurifierItem`), сохранив `extends ShieldItem` (механика блока; `getUseAnimation=BLOCK` в vanilla
    общий, поэтому позы блока работают). Без этого Java-wiring щит останется плоским спрайтом.
    Старые 2D-иконки оставь до подключения (сейчас на них ссылаются ванильные item-модели).
12. **Огнемёт:** ссылки Java → `geometry.carnis.purifying_flamethrower`,
    анимации `animation.purifying_flamethrower.idle` / `.firing`. Display-трансформы уже в item-модели пакета
    (**исправлена посадка в руке**: ствол не поперёк экрана, прицел свободен; lefthand = копия righthand).
13. **Инокулятор:** IDENT совпадает; анимации `.idle` (новая) / `.fire`; текстура `pneumatic_inoculator_geo.png`.
    Display-посадка также исправлена (прицел свободен; lefthand = копия righthand).
14. **Жидкости:** имена `tainted_sludge` / `gastric_acid` — если уже зарегистрированы, всё drop-in.
    Проверь в игре бесшовность анимации (16 кадров, frametime 6).
15. **Мох, броня, иконки:** drop-in, Java не требуется.
16. **Статический эмиссив** (`*_e.png` / `*_glowmask.png` у блоков/предметов) — wiring на стороне Интегратора,
    как и договаривались на шагах 3/6. Весь эмиссив — **циан #00FFFF** (директива `cyan_all`, приоритет над Р-3;
    конфликт с legacy `glow_check.py` зафиксирован в отчётах — скрипт Артистом не редактировался).

---

## 4. Что исправлено при упаковке (2026-11-29)

- **ШАГ 3, битые ссылки текстур:** `meat_bulb_{floor,ceiling}.json` ссылались на несуществующие
  `carnis:block/meat_bulb_floor` / `meat_bulb_ceiling`; обе модели теперь ссылаются на единый атлас
  `meat_bulb.png` (в пакете — `flesh_bulb.png`). Генератор и ZIP ШАГА 3 исправлены в репо (19145 B).
- Полный аудит внутренних ссылок `carnis:` по всем 8 пакетам + этому дереву — **0 битых**.
- Иконки нейро-сета в jar имели небинарную альфу (1–4) → заменены на {0,255} (санкция Директора).

### Исправление посадки предметов (Директор: щит/огнемёт/инокулятор, 2026-11-29)

- **Щит:** был плоским 2D-спрайтом (`item/generated`) — «как предмет в руке». Добавлена `models/item/sinew_shield.json`
  (`builtin/entity` + display): 3-е лицо — вертикальный щит, умбон вперёд, покрывает торс (`rot[90,0,0] t[3,3,-2] s1.0`);
  1-е лицо — нижний-правый угол, прицел свободен (`rot[0,40,0] t[0,-8,-7] s1.05`, центр-покрытие 1%). **Нужен Java-wiring** (§3.11).
- **Огнемёт/инокулятор:** ствол больше не поперёк экрана. 1-е лицо `rot[0,30,0] t[2,-2,1]` (огнемёт `s0.62`, инокулятор `s0.72`):
  центр-покрытие прицела **94%→1%** и **30%→1%**. 3-е лицо `rot[0,20,-40]` — ствол вперёд-вниз (естественный хват).
- **Lefthand = копия righthand.** Vanilla `ItemTransform.apply(flag=true)` сам зеркалит `ry/rz/tx`; прежняя
  «пре-зеркальная» запись давала двойное зеркалирование (левая рука как правая). Исправлено во всех трёх моделях.
- Проверено перспективным FPS-симулятором + точной vanilla-цепочкой 3-го лица (`04-artist/generators/item_hand_preview.py`),
  D5 по всем трём geo — 0 мёртвых/0 Z-fight. Отдельный пакет: `deliverables/Carnis_ItemDisplay_Fix.zip` (+превью до/после).

## 5. Приёмка и коммиты

| Шаг | Коммит | Гейты |
|---|---|---|
| 1 | `fe16a5c` | D5 0/0 ×3, alpha {0,255}, shade OK |
| 2 | `f7e0f5f` | D5 0/0 ×4, alpha {0,255}, shade OK |
| 3 | `dd8d476` | статичные модели, alpha {0,255}, references OK (после фикса) |
| 4 | `7f04497` | D5 0/0, alpha {0,255}, shade OK |
| 5 | `ccbb2d4` | D5 0/0 ×3, alpha {0,255}, shade OK |
| 6 | `bba2839` | seam ≤1.6 / loop ≤1.3, alpha {0,255}, GUI/hand display |
| мох | `f503f4b` | 578/578 непрозрачных UV, floating [], D5 0/0 |
| 7 | `c77ea00` | 88 кубов, покрытие 100%, D5 0/0, Z-fight 0, alpha {0,255} |

Подробные числа, SHA16 артефактов и превью — в `reports/` и в репо `04-artist/previews/`.

## 6. Исходники в репо (для сверки, не для копирования в jar)

- Генераторы: `04-artist/generators/master_overhaul_step{1_rev2,2,3,4,5,6_rev3,7_rev2,7_rev3}.py`,
  `hotfix_nerve_moss*.py`, `armor_icons.py`, `build_master_handoff.py` (сборка этого пакета).
- Авторские ассеты: `04-artist/models/`, `04-artist/textures/`, `04-artist/animations/`,
  `04-artist/blockmodels/`, `04-artist/blockstates/`.
- Пошаговые ZIP (история, авторские имена): `04-artist/deliverables/Carnis_MasterOverhaul_STEP{1..7}.zip`,
  `Carnis_Hotfix_NerveMoss.zip`.
- Превью: `04-artist/previews/master_overhaul_step*_overview.png`, `armor_icons_preview.png` и др.
- Отчёты: `00-board/reports/artist_master_overhaul_step{1..7}.md`, `artist_hotfix_nerve_moss.md`,
  `artist_eye_transparency_handoff.md` (копии в `reports/`).
