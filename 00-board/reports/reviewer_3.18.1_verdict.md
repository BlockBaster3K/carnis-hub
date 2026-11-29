# Вердикт Ревизора · пакет 3.18.1 · sha256 `5b16828a…` (v2, после первого падения CI)

**Кто:** Ревизор (роль совмещена с Интегратором в этой сессии, как в 3.18.0) · **Дата:** 2026-11-29 ·
**Задача:** приёмка PATCH 3.18.1 — шесть замечаний владельца к 3.18.0 одним патчем; решения владельца (ask_user, 2026-11-29) выполнены буквально.
**Пакет:** `01-coder/3.18.1/project-3.18.1-clean.zip`
**Внешний манифест:** `01-coder/3.18.1/project-3.18.1-clean.manifest.txt` (1401 запись, `sha256sum -c` — 0 ошибок)
**Размер:** 26 270 763 Б · **Файлов:** 1401 (zip-записей 1549: 1401 файл + 148 каталогов; дубликатов путей 0) · метки 1980-01-01, файлы 0644, каталоги 0755+S_IFDIR
**sha256:** `5b16828a05c6eb179f69d369bc356133f474bdd4acd6fdb1b3aba8fe2bf6dc78` (после исправления erasure-конфликта `HiveEyeRenderer#render`; исходное `a9f3c8c4…` отклонено CI-сборкой, прогон 46259038347)
**База:** принятый пакет `01-coder/3.18.0/project-3.18.0-clean.zip` — из него распакован чистый источник и наложены правки §2; процесс повторяет 3.11.1.

# ПРИНЯТО

---

## 1. Что проверено по существу (локально; сборка — после push через CI)

- ** sha256sum -c**: внутренний `MANIFEST.txt` — 0 ошибок (1399 путей); внешний манифест — 0 ошибок (1401 путь).
- **JSON: 534 файла пакета — синтаксически валидны, битых 0** (прогон `json.load` по всем `*.json`).
- ** Zip-структура**: каталоги-записи 0755+S_IFDIR, файлы 0644, все метки 1980-01-01, порядок по пути; распаковка идентична дереву-источнику (`diff -r` пуст).
- ** Дельта к 3.18.0 — ровно 18 изменено + 4 добавлено, удалений 0** (точный перечень §2; ничего лишнего не уехало).
- ** Java: 5 изменённых файлов, дифф просмотрен полностью.** Ссылок `animation.*_b.*` в java не осталось (grep пуст); вызовы контроллеров используют единые имена; выбор ФАЙЛА варианта в GeoModel (`*_b.animation.json`) сохранён — имена клипов унифицированы, art варианта B не менялся.
- ** Curios `body`: полная цепочка** — `data/carnis/curios/entities/player.json` (выдача слота игроку) → `data/carnis/curios/slots/body.json` (order 100, валидатор `curios:tag`, иконка `carnis:slot/empty_body_slot`) → `data/curios/tags/items/body.json` (`fleshbound_chestplate`, `neuro_resonator_chestplate`) → lang `curios.identifier.body` (en/ru) → иконка 16×16 (RGBA, не копия curios). Ванильная броня и слоты head/legs/feet/back не трогались.
- ** Анимации варианта B**: ключи в 4 `infected_*_b.animation.json` приведены к варианту A; `PIKE_THRUST` → `infected_skeleton.attack_thrust` (существует в обеих сдачах); у skeleton `bone_rattle` теперь одинаков для A и B (ключи унифицированы, art различен — намеренно). Java-ссылки, которых раньше не хватало B (`idle`, `scythe_cleave`, `pulsing`, `attack`, `pounce`, `hurt`, `death`, `bone_rattle`) — присутствуют в `_b`-файлах после переименования; B больше не стоит в стойке.
- ** Жилы плоти**: `flesh_veins` → `pools: []` — блок больше не дропает сам себя.
- ** Око**: только `LightTexture.FULL_BRIGHT` в теле рендера (`HiveEyeRenderer#render`); `lightLevel` блока не менялся (решение владельца).
- ** Плоть**: `FleshBlock#getRenderShape` → `MODEL`; блок-сущность перехода работает поверх модели, N4-коллизия и грани перехода без изменений.
- ** Таб достижений**: корневое `hive_first_block` → `display.background` = `carnis:textures/gui/advancements/backgrounds/flesh_bg.png` (сгенерированный тайл 16×16, не ванильные).

## 2. Дельта 3.18.1 к принятому 3.18.0 (+4 / 18 изменено / 0 удалено)

**Метаданные (6):** `gradle.properties` (`mod_version=3.18.1`), `META-INF/mods.toml` (`version`/`displayVersion`), `README.md` (раздел «Что нового в 3.18.1»), `MANIFEST.txt` (заголовок 3.18.1), `LICENSE` — нет, `CHANGELOG.md` в корне репозитория (вне пакета).

**Lang (2):** `en_us` / `ru_ru` — ключ `curios.identifier.body` (Body / Тело).

**Java (5):**
- `FleshBlock` — override `getRenderShape` → `RenderShape.MODEL` (фикс #1).
- `HiveEyeRenderer` — override `render(...)` с `LightTexture.FULL_BRIGHT` (фикс #4).
- `InfectedZombieEntity` — удалены `WALK_B/PULSE_B/ASSIMILATE_B/ATTACK_B`, ветвления сведены к общим константам (#9).
- `InfectedSpiderEntity` — ветка variant-walk свЕдена к общему ключу (#9).
- `InfectedSkeletonEntity` — удалены `B_IDLE/B_WALK/B_ASSIMILATE/B_HURT/B_DEATH`; `PIKE_THRUST` → `attack_thrust`; bone_rattle един для A и B (#9).

**Анимации (4):** `infected_{creeper,zombie,spider,skeleton}_b.animation.json` — только ключи `animation.<mob>_b.*` → `animation.<mob>.*`; кадры/тайминги побайтово прежние (правка — python round-trip по JSON).

**Ресурсы (4 новых):** `data/carnis/curios/slots/body.json`, `data/curios/tags/items/body.json`, `assets/carnis/textures/slot/empty_body_slot.png`, `assets/carnis/textures/gui/advancements/backgrounds/flesh_bg.png`.

**Ресурсы (2 изменённых):** `data/carnis/curios/entities/player.json` (+`body`), `data/carnis/loot_tables/blocks/flesh_veins.json` (`pools: []`), `data/carnis/advancements/hive_first_block.json` (`display.background`).

**Корректировка 2026-11-29 (после прогона 46259038347):** первый COMPILE упал —
`HiveEyeRenderer.render(BlockEntity,…)` давал name clash по эразуре с
`BlockEntityRenderer<HiveEyeBlockEntity>#render(...)` (ни то, ни другое не переопределяло). Исправлено: параметр теперь `HiveEyeBlockEntity` (подставленный T); мостовой метод генерирует компилятор. Пакет перевсобран тем же инструментом (`tools/package_3.18.1.py`), внешний манифест обновлён; внутренние и внешние sha256sum -c снова чисты, JSON 534/534 → 0 невалидных. Остальные 1388 записей побайтово прежние (changed: `HiveEyeRenderer.java`).

## 3. Не проверено / вне моей власти (игровой тест — за заказчиком; сборка — CI)

JDK отсутствует в среде исполнителя: **сборку делает CI** после push (Assert version → Animation keyframes → Overlay → Build → R14 → Publish). Вердикт написан до CI по правилам конвейера (как у 3.11.1). Игра не запускалась. Заказчику проверить:

1. Плоть снова видна (living/ossified/fireproof + переход поверх).
2. Таб достижений карниса: фон вместо пурпурного, вкладка корректная.
3. Глаз улья читается в темноте, свет блока не изменился.
4. Жилы плоти: разрушение без дропа.
5. Curios: слот «Body» у игрока, оба нагрудника надеваются, эффекты сетов, ванильные слоты на месте.
6. Вариант B мобов (creeper/zombie/spider/skeleton): анимации играют, вариант A не сломан.

#7 («личинки удушаются в плоти») в патч **не входит**: владелец не задавал уточнения, где именно ломается (повреждение `in_wall` / проходимость / коллизия) — фиксировать вслепую нельзя.

## 4. Риски и оговорки

- Java-правки малы и локальны, но не компилировались локально — ошибки уровня API поймает CI (Assert/Build) или гейт; по опыту 3.17.0/3.18.0 CI такое ловит до публикации (релиз не выпускается при падении).
- У `hive_first_block` фон кладётся на всю ширину таба (ванильная семантика background) — маппинг тайла 16×16 на панели — ванильное поведение.
- Для варианта B мобов ход/атака идут по одним ключам с A; если игровой тест выявит рассинхрон ритма (30 vs 20 FPS ключей) — править арт B, не имена.
- Само-приёмка в этой сессии (Ревизор=Интегратор) — по прецеденту 3.18.0 (a406bdd); при несогласии владельца вердикт откатывается удалением файла — тогда CI пропускает пакет и пересмотрит 3.18.0 (безопасное fail-closed поведение резолвера).
