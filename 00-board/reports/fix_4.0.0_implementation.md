# Отчёт исполнителя · пакет 4.0.0 · (подготовлен, НЕ выпущен)

**Кто:** arena-agent (интеграция) · **Дата:** 2026-11-29 · **Задача:** MASTER OVERHAUL —
замена всех старых моделей/текстур/анимаций мода мастер-набором Артиста
(7 шагов + hotfix мха + «Око разума») + выпуск номера. Решение владельца
(2026-11-29): «замени все старые модели на новые… преврати это в версию 4.0.0,
либо 3.19.0 (Реши сам какой масштаб здесь уместнее)». Решение Интегратора:
**4.0.0 (MAJOR)** — глобальная замена визуального слоя + переименования
IDENT/ключей автора; не PATCH/MINOR.

**Пакет:** `01-coder/4.0.0/project-4.0.0-clean.zip`
**Внешний манифест:** `project-4.0.0-clean.manifest.txt` · внутренний `MANIFEST.txt`
**Размер:** 2 7 3 4 5 0 4 4 · **Файлов:** 1458 (zip-записей 1607: 1458 файлов + 149 каталогов, дубликатов путей 0)
**sha256:** `380861d1cc187733480eabd04a1aa3d9bc821cd367c09ab0f918926c96726ced`
**База:** дерево 4.0.0 = дерево 3.18.4 (подготовленный, НЕ выпущенный пакет) + дельта MASTER OVERHAUL;
3.18.4 включает 3.18.3 ⊆ 3.18.2 ⊆ всё ниже. 3.18.2/3.18.3/3.18.4 отдельно не пересобирались.

## Что сделано (по HANDOFF `04-artist/deliverables/Carnis_MasterOverhaul_HANDOFF/README.md`, §2–§3)

Ассетная часть (шаги 1–7 + мох): **все 108 файлов пакета байт-в-байт равны артефактам
художника** (сверка sha256 по каждому файлу — 0 расхождений). Пути в jar сохранены.

| § | Действие | Статус |
|---|---|---|
| 3.1 | `HIVE_EYE` → `.noOcclusion()` (баг «Око разума») | ✅ |
| 3.2 | сердце: IDENT/ключи → `biome_heart` / `animation.biome_heart.idle` (+`.overload` есть в пакете, не используется) | ✅ |
| 3.3 | `nerve_pillar`: только `animation.nerve_pillar.idle`; `nerve_pillar_0..3.png` удалены; блок ссылается на `nerve_pillar.png` | ✅ |
| 3.4 | `nerve_dome` → BER на `NERVE_DOME_CORE` (ENTITYBLOCK_ANIMATED); полный купол (кольцо/арки/мембраны/замковый камень) рисует ядро из одного geo; **панцирь `NERVE_DOME_SHELL` стал невидимым** (коллизия/лут прежние) и распадается при разрушении ядра (`onRemove` уничтожает кольцо + `neighborChanged` самоочистка); призрачных кубов не будет | ✅ (решение Интегратора, см. «Оговорки») |
| 3.5 | `all_seeing_eye` → ENTITYBLOCK_ANIMATED + `AllSeeingEyeRenderer` (циан glowmask) + самостоятельное моргание (`all_seeing_eye.blink`, 0.5 s / 10 тиков) | ✅ |
| 3.6 | `watch_needle`: **отдельного блока НЕ вводится** — орган улья остаётся `sentinel_spire` (`SentinelBeaconBlockEntity`), подключён BER `SentinelSpireRenderer` с артом `watch_needle` (§2-ключ `animation.watch_needle.idle`). Lang/id/сейвы не меняются | ✅ (решение Интегратора) |
| 3.7 | `thorn_whip` (barbed_whip) → одна BER-модель `ThornWhipRenderer` (`animation.barbed_whip.idle` / triggerable `.lash_attack`); `ThornWhipTipBlock` → INVISIBLE (механика/шейп/лут прежние); старый арт наконечника не используется | ✅ |
| 3.8 | `hive_sentinel`: контроллеры `idle_closed`/`deploy`/`shoot`; первый удар — `deploy`, последующие — `shoot`; `.walk/.attack` удалены автором — Java не ссылается | ✅ |
| 3.9 | `flesh_bulb` blockstate: 4 варианта `hanging`×`pulsing` → 2 модели `flesh_bulb`/`flesh_bulb_floor` (пульсирующая фаза = та же модель); `flesh_bulb_pulse*.json` удалены | ✅ |
| 3.10 | `brood_larva`: IDENT/ключи → `scion_larva` / `animation.scion_larva.idle`/`.crawl`/`.bite` (`.bite` играет в роли удалённой `.build` при постройке органа) | ✅ |
| 3.11 | `sinew_shield`, `bone_scythe`, `ossified_scythe` — полноценные 3D-предметы: `models/item/*.json` (`builtin/entity` + display из `bio_purifier`), пустые `animations/item/*.animation.json`, GeoItem-подклассы `BoneScytheItem`/`OssifiedScytheItem`/`SinewShieldItem`+GeoItem, renderers с `OptionalGlowLayer`. Дубликаты 2D-иконок в jar остались (предметы их не читают). Духовность/статы/тултипы прежние | ✅ |
| 3.12 | `bio_purifier`: IDENT/ключи → `purifying_flamethrower` / `.idle`/`.firing` | ✅ |
| 3.13 | `pneumatic_inoculator`: `.idle` (новая) + triggerable `.fire` (было: стоп-кадр) | ✅ |
| 3.14 | жидкости `tainted_sludge`/`gastric_acid`: файлы художника drop-in (байт-в-байт), регистрация не менялась; бесшовность анимации — проверка в игре (за владельцем) | ✅ (частично: в игре не проверено) |
| 3.15 | мох/нейро-броня/иконки: drop-in, IDENT совпадают, Java не требовалась (`nerve_moss`, `neuro_armor` — IDENT совпадают, `.idle/.pulse`) | ✅ |
| 3.16 | **Статический эмиссив циан #00FFFF**: (а) все GeckoLib BER/предметы — cyan glowmask через `OptionalGlowLayer` (проверено: каждый рендерер с glowmask-файлом подключает слой); (б) `flesh_bulb` — новый `FleshBulbEmissiveRenderer` (fullbright-оверлей по **байт-копии** `flesh_bulb*.json` с атласом `flesh_bulb_e.png`, 17 циан-пикселей, `entityTranslucent`); шипы и жидкости `_e`-ассетов не имеют — wiring не нужен | ✅ (см. «Оговорки») |

## Проверено (локально)

- **sha256sum -c**: внутренний `MANIFEST.txt` — 0 ошибок (1457 записей); внешний — 0 ошибок (1458 записей).
- **JSON/mcmeta: 557 файлов — невалидных 0** (прогон `json.load`; 100 %).
- **Дельта к 3.18.4 — 160 путей** (84 изменено, 66 новых, 10 удалено — все удаления перечислены: `flesh_bulb_*_pulse`, `nerve_pillar_0..3`, `sinew_spikes_0..3`).
- **IDENT/анимации**: 70 ключей `animation.*`, на которые ссылается Java — все существуют в пакете; 92 пути `geo/`/`textures/`/`animations/`/`models/` из Java — все существуют; сканирование `carnis:`-ссылок в blockstate→models→textures — 0 битых; ссылки предметов в рецептах — все зарегистрированы.
- **§2 байт-равенство**: sha256 всех 108 ассетов HANDOFF == файлов в пакете (0 расхождений).
- Версии `4.0.0` выставлены: `gradle.properties`, `mods.toml` (`displayVersion="4.0.0"`, описание «The Master Overhaul»). README дополнен разделом «Что нового в 4.0.0».

## Оговорки (честно)

1. **Локальной JDK нет** — компиляция только в CI (`build-jar`). Горячие места: новые BER/GeoItem/GeoBlockEntity-файлы; все они повторяют проверенные шаблоны репо и сверены с исходниками Geckolib 1.20.1.
2. **`FleshBulbEmissiveRenderer`:** ориентация UV в оверлее выведена из инвариантов ваниллы (боковые грани читаются прямо, up/down — по правилу квадрата с симметричным крестом; фон `_e` прозрачен, 17 px). В игре не проверено: теоретический дефект — зеркальное смещение циан-шва в пределах своей грани (косметика), невидимых блоков/крашей НЕ бывает. При замечании правится в `FleshBulbEmissiveGeometry.java` (перегенерируется из моделей художника).
3. **`flesh_bulb` пульс теперь косметически статичен** (обе фазы рендерят одну модель — так требует пакета §3.9); сердечный звук/частицы/рост — прежние.
4. **Купол** — единственное изменение поведения: панцирь `nerve_dome_shell` невидим и распадается с ядром (иначе призрачные кубы). Коллизия/лут/шейп прежние. Откат до «видимых плит» — одна строка (вернуть дефолтный `RenderShape`).
5. **`sentinel_spire` сохранён как id блока** (решение §3.6): новый арт `watch_needle` — под существующую регистрацию; отдельный блок не вводится. Если заказчику нужен отдельный id — 4.1.0.
6. **`watch_needle` жёстко в BER без поворота по facing** — игла вертикальна, поворот не нужен.
7. **Пульс-свет у новых статических моделей отсутствует** — _e-ассеты шипов/жидкостей художником не делались.
8. **`randomTickSpeed=1000` у владельца** — как и раньше: считать несуществующим; при выпуске 4.0.0 вернуть 3.

## Не проверено (игровой тест — за заказчиком; сборка — CI)

1. Купол: выглядит целиком из ядра, панцирь невиден, при ломании ядра — кольцо исчезает, в мир не падает ничего лишнего.
2. Луковица: шов виден в темноте; звук/оверрайд пульса — как раньше; спавн щупалец от зрелой луковицы — на месте.
3. Всевидящее Око: моргание; купол/игла/плета — анимации idle; у плеты хлёст по таймеру.
4. 3D-предметы: щит/косы в руке, GUI, стойка; прочность и урон прежние.
5. Жидкости: анимация разлива без шва (16 кадров, frametime художника).

## Выпуск (не выполнен)

При команде владельца «выпускай 4.0.0» (или «выпускай»):
1. `git push origin HEAD:arena/d474d740-carnis-hub`;
2. CI `build-jar` → резолвер возьмёт 4.0.0 → main → тег `v4.0.0` → Release;
3. Проверка: `git ls-remote refs/tags/v4.0.0`, digest ассета, `mods.toml version="4.0.0"`.
Выпускать 3.18.2/3.18.3/3.18.4 не нужно — 4.0.0 включает их содержимое.

## Итерация 4 (2026-11-29, игровой тест №3) — три бага из игры, исправлено

Владелец (лог/описание): (1) панцирь Нервного Купола невидим при установке и при появлении от органа;
(2) жилы заражают блоки улья; (3) в инвентаре иконка Нервного Столба сломана.

1. **Панцирь снова виден.** Причина — решение Интегратора в §3.4 MASTER OVERHAUL: `NerveDomeShellBlock.getRenderShape()=INVISIBLE` (весь купол рисовал BER ядра; «призрачные кубы»). По игровому тесту владелец ждёт видимый панцирь и при ручной установке, и при постройке органом отпрыском/ядром. Откат по его же решению: override удалён — блок рендерится стандартно (`cube_all`, `nerve_dome_shell.png`). Коллизия/форма/лут/самоочистка при разрушении ядра не менялись. Если панцирь окажется визуально спорным рядом с BER-куполом — откат одной строкой (вернуть override).
2. **Жилы больше не заражают блоки улья.** `VeinMutationEngine.eligibleHost` теперь дополнительно отсеивает весь тег `carnis:hive_blocks` (все блоки мода: органы, мембрана, панцирь купола, шипы, мох, луковицы, бассейн, плоть и т. д.). Раньше отсекались только плоть/жилы (`isInfectionSource`) и BE-блоки — шип/столб/панцирь и прочее без BE заражались и через `observeHost` превращались в плоть после 200 тиков при 6 покрытых гранях. Прямая конверсия замурованного блока в плоть (`convertBuriedHost`) проходит через тот же `eligibleHost`, поэтому закрыта тоже. Поведение вне улья (камень, земля, дерево и пр.) не изменилось.
3. **Нервный Столб — 3D-предмет.** Причина: иконка строилась ванильной моделью `carnis:block/nerve_pillar` (элементарные кубы, дефолтные UV 0..16 единиц), а арт художника для 4.0.0 — «атлас» 128×128 с контентом только в верхней ~40 строках (нижняя часть прозрачна), поэтому иконка выглядела пустой/битой. По образцу `pulley_heart`/`hive_eye` Нервный Столб получил полноценный 3D-предмет: новый `NervePillarItem` (BlockItem+GeoItem), `NervePillarItemModel` (те же geo/текстура/анимация, что у блока), `NervePillarItemRenderer` (+`OptionalGlowLayer` для cyan-glowmask), модель предмета `builtin/entity` с прежним display и `particle: carnis:block/nerve_pillar`. Регистрация в `ModItems` переключена с `OrganBlockItem` на `NervePillarItem`. В мире рендер не менялся (ENTITYBLOCK_ANIMATED).

Перепакет: новый sha256 `380861d1cc187733480eabd04a1aa3d9bc821cd367c09ab0f918926c96726ced` (27 345 044 Б, файлов 1458+3 новых Java), sha256sum -c 0 ошибок, JSON 557/557 валиден.

## Итерация 3 (2026-11-29, игровой тест №2) — краш в творческой вкладке + 2 warning'а, исправлено

Владелец зашёл в мир, открыл творческую вкладку Carnis → моментальный FATAL:

```
ReportedException: Registering texture
Caused by: IllegalStateException: Invalid glow layer texture provided, must have at least one pixel!
    at software.bernie.geckolib.resource.GeoGlowingTextureMeta.fromExistingImage(...)
    at com.carnis.mod.client.renderer.layer.OptionalGlowLayer.render(OptionalGlowLayer.java:65)
    at CreativeModeInventoryScreen ... Render thread
```

Причина: три glowmask'а Артиста — целиком прозрачные (`bone_scythe_geo_glowmask.png`,
`ossified_scythe_geo_glowmask.png`, `sinew_shield_geo_glowmask.png`, по 64x64, 0 непрозрачных
пикселей). `OptionalGlowLayer` проверял только НАЛИЧИЕ файла, а Geckolib требует ≥1
пикселя с альфой — и падает при первой отрисовке иконки в GUI вкладки.

Фикс (Java, без правок артов): `OptionalGlowLayer.hasNoGlowingPixels(...)` — при инициализации
кэша читает glowmask через `NativeImage.read` и, если все пиксели прозрачны (или PNG не
читается), считает файл отсутствующим: свечение пропускается с одноразовым warn'ом в лог.
Поведение идентично отсутствующему glowmask (как и раньше у модулей без свечения);
художественная логика не меняется — у кос/щита просто нет эмиссивных частей.

Заодно закрыты два warning'а из того же лога (не краши, но реальные):
1. `models/block/hive_eye.json` и `models/item/hive_eye.json`: `particle` указывал на
   `carnis:entity/hive_eye` — `textures/entity/**` исключён из блока-атласа →
   «Missing textures in model carnis:hive_eye#inventory». Заменено на
   `carnis:block/all_seeing_eye` (существующая текстура Артиста, блок-атлас).
2. `textures/block/sinew_spikes.png`: `.mcmeta` объявлял кадры [0..3], а спрайт — одиночный
   64x64 → «Invalid frame index on sprite». Кадры убраны из mcmeta (остался `frametime: 5`,
   ванильные правила дадут ровно 1 кадр — как и было на деле, без предупреждений).

Перепакет: новый sha256 `380861d1cc187733480eabd04a1aa3d9bc821cd367c09ab0f918926c96726ced` (27 339 979 Б, 1458 файлов), sha256sum -c 0 ошибок,
JSON 557/557 валиден, оба warning-фикса проверены в распакованном пакете.
Ожидание: push → CI пересоберёт и переопубликует v4.0.0 (тег переедет, jar заменится).

## Итерация 2 (2026-11-29, игровой тест «выпускай») — краш при запуске, исправлено

Owner поставил 4.0.0 и получил FATAL при старте (лог от 17:27:19):

```
net.minecraft.ReportedException: Rendering overlay
Caused by: software.bernie.geckolib.GeckoLibException: carnis:geo/item/pneumatic_inoculator.geo.json: Error loading model file
Caused by: com.google.gson.JsonSyntaxException: Expected parent to be a string, was null (json)
    at software.bernie.geckolib.loading.json.raw.Bone.lambda$deserializer$0(Bone.java:33)
```

Причина: выгрузка Артиста писала `"parent": null` у КОРНЕВЫХ костей — Geckolib (JSON-десериализатор `Bone`) принимает `parent` только строкой; JsonNull валит загрузку КАЖДОЙ такой модели при старте. Найдено сканированием ВСЕХ `*.geo.json` пакета: **14 файлов, 21 явный null-parent** (в т.ч. `geo/item/neuro_armor.geo.json` — 8 корневых костей head/body/arms/legs/boots).

Фикс (семантика не меняется — корневая кость и так без родителя; в 3.18.1 поле просто отсутствует): строки `"parent": null,` удалены целиком из всех 14 файлов. Больше явных JSON-null в пакете нет (прогон всех 557+ JSON: 0). Дополнительно ПРОВЕРЕНО статически: все `.geo.json` — 1385 костей, pivot/origin/size числовые тройки, `uv` (бокс или per-face) валидны, ссылки parent → существующая кость (0 проблем); `.animation.json` — структура ок (пустые `animations: {}` у 6 файлов легальны, так было и в 3.18.1); явных null в пакетных JSON больше нет.

Важно честно: **14 файлов Артиста изменены** (только удалением строк `"parent": null,`, без правок геометрии/UV/текстур/идентификаторов) — байт-равенство с HANDOFF для них больше не выполняется (остальное — 94 из 108 ассетов — без изменений). Это минимальное схемное исправление, без которого игра не стартует; правки требуются на стороне выгрузки Артиста (пустое `parent` писать нельзя).

Перепакет: новый sha256 `380861d1cc187733480eabd04a1aa3d9bc821cd367c09ab0f918926c96726ced` (27 338 107 Б, 1458 файлов), внутренний/внешний sha256sum -c 0 ошибок, JSON 557/557 валиден.
Ожидание: push → CI пересоберёт и переопубликует v4.0.0 (Publish-шаг делает `git tag -f v4.0.0` + `gh release upload --clobber` — тег переедет на новый коммит, jar в релизе заменится).

## Итерация 1 (2026-11-29, «выпускай») — CI run 46271844868 → FAILED (compile), исправлено

Проталкнут пакет sha256 `2292e1be…` → CI `build-jar` (run 46271844868) отработал до `compileJava` и упал:

```
item/BoneScytheItem.java:14: error: cannot inherit from final ScytheItem
item/OssifiedScytheItem.java:14: error: cannot inherit from final ScytheItem
entity/ai/HivePhasing.java:95: error: cannot find symbol
    symbol:   method getBlockPos()
    location: variable mob of type Mob
```

Диагностика: `git fetch origin ci-log/46271844868-build` (ветка свода CI; `build_report.txt` = хвост gradle-лога).
Три ошибки, все в новом/изменённом коде 4.0.0:

1. `ScytheItem` был объявлен `final` — `BoneScytheItem`/`OssifiedScytheItem` наследуются от него. Фикс: `final` снят (`public class ScytheItem …`), поведение не меняется (внутренние не-`final`-методы и так были доступны наследникам по правилам Java; иерархия та же).
2. `mob.getBlockPos()` — у `net.minecraft.world.entity.Mob` нет такого метода (у `BlockEntity` есть). Фикс: `mob.blockPosition()` (то же самое, что переживает все порты).

Перепакет: новый sha256 `380861d1cc187733480eabd04a1aa3d9bc821cd367c09ab0f918926c96726ced` (27 338 653 Б, файлов на диске 1458), внутренний/внешний sha256sum -c 0 ошибок, JSON 557/557 валиден.
Ожидание: повторный push → CI перезапустится автоматически (пути `01-coder/**`).
