# Отчёт исполнителя · пакет 3.18.1 · (черновик под приёмку владельца)

**Кто:** arena-agent (интеграция) · **Дата:** 2026-11-29 · **Задача:** PATCH 3.18.1 —
шесть замечаний владельца к 3.18.0 одним патчем. 3.18.0 (тег `v3.18.0`, релиз,
jar `1461e1d`) не пересобиралась.

**Пакет:** `01-coder/3.18.1/project-3.18.1-clean.zip`
**Внешний манифест:** `project-3.18.1-clean.manifest.txt` · внутренний `MANIFEST.txt` (заголовок 3.18.1, sha256sum -c проходит)
**Размер:** 26 270 494 Б · **Файлов в пакете:** 1401 (zip-записей 1549: 1401 файл + 148 каталогов, дубликатов путей 0)
**sha256:** `a9f3c8c4fb7e4017fdf50676ee5f40c0538434a649dcf76b9fcdd7b7ce3f862a`
**База:** чистая распаковка принятого пакета 3.18.0 (`01-coder/3.18.0/project-3.18.0-clean.zip`) + правки ниже.

## Решения владельца (ask_user, 2026-11-29) — выполнены буквально

1. **#4 Око:** только `LightTexture.FULL_BRIGHT` на рендере тела; `lightLevel`
   блока НЕ трогали (решение владельца). Doc: тело рендерится ярко, свечение
   глазниц — как было.
2. **#9 Анимации:** имена клипов варианта B приведены к варианту A
   (`animation.<mob>.*`) в 4 файлах `_b`; Java унифицирована для
   zombie/spider/skeleton; у skeleton `bone_rattle` теперь одинаков для A и B;
   проверен — `attack_thrust` у B существует, `attack_whip`/`sniper_shot` на месте.
3. **#8 Curios:** слот `body` для ОБОИХ нагрудников (`fleshbound_chestplate`,
   `neuro_resonator_chestplate`), ванильная броня не менялась; собственная
   иконка слота 16×16 `slot/empty_body_slot.png` (не копия curios).
4. **#3 Фон таба:** сгенерированный тайл `gui/advancements/backgrounds/flesh_bg.png`
   (16×16, тёмно-мраморная плоть с венами), НЕ ванильные nether/stone.

## Что изменено (7 файлов Java/JSON + 4 новых ассета + метаданные)

- **#1 Плоть видима:** `FleshBlock#getRenderShape` → `RenderShape.MODEL`
  (наследие `BaseEntityBlock` отдавало `INVISIBLE`). Блок-сущность перехода
  (`FleshTransitionBlockEntity`) продолжает работать поверх модели; грани
  перехода, приоритет тиеров и N4-коллизия — без изменений.
- **#3** В `data/carnis/advancements/hive_first_block.json` → `display.background`
  = `carnis:textures/gui/advancements/backgrounds/flesh_bg.png`.
- **#4** `HiveEyeRenderer`: override `render(...)` — `packedLight` заменён на
  `LightTexture.FULL_BRIGHT` (0x00F000F0). `lightLevel` блока не менялся.
- **#6** `data/carnis/loot_tables/blocks/flesh_veins.json` → `pools: []`.
- **#8** `data/carnis/curios/entities/player.json` (+`body`) ·
  `data/carnis/curios/slots/body.json` (order 100, validator `curios:tag`,
  иконка `carnis:slot/empty_body_slot`) ·
  `data/curios/tags/items/body.json` (два нагрудника) · `slot/empty_body_slot.png` ·
  lang: `curios.identifier.body` (en/ru).
- **#9** 4 файла `infected_{creeper,zombie,spider,skeleton}_b.animation.json`:
  ключи `animation.<mob>_b.*` → `animation.<mob>.*` (байты клипов не менялись);
  Java: удалены `WALK_B/PULSE_B/ASSIMILATE_B/ATTACK_B` (zombie), унифицированы
  ветвления вариант-B (spider walk, skeleton idle/hurt/death/assimilate);
  `PIKE_THRUST` → `animation.infected_skeleton.attack_thrust`.
- **Метаданные:** `mod_version=3.18.1`, `mods.toml` version/displayVersion=3.18.1,
  README (раздел 3.18.1), CHANGELOG (3.18.1), лицензии: статус 3.18.1.

## Проверено локально (среда без JDK/Gradle — сборку делает CI)

- JSON: 534 файла пакета — синтаксис валиден, битых 0.
- Zip: воспроизводимые метки 1980-01-01, режимы 0644/0755, порядке по пути —
  как в приёмке 3.11.1; распаковка == дерево-источник (`diff -r` чисто).
- Внутренний `MANIFEST.txt` пересобран (sha256sum -c проходит), внешний —
  в `01-coder/3.18.1/`.
- Java-дифф — только правки выше; внешних ссылок на `animation.*_b.*` не осталось
  (кроме выбора ФАЙЛА варианта в GeoModel — намеренно).

## НЕ проверено (требует CI и игры)

- Компиляция/реобф в CI `build-jar` (пуш в `01-coder/**` запускает сборку).
- Внутриигровая проверка: видимость плоти, таб достижений, яркость глаза,
  трясунка/стоп-стойка мобов B, вставка нагрудников в слот Curios.
- Гейт `tools/accept_3.18.1.py` не создавался (патч-нота); приёмка — по CI-логу
  и чек-листу владельца. #7 (удушье личинок) не трогалось — вопрос владельцу
  не задавался.
