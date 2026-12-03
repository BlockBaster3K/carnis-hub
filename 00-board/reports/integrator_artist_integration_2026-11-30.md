# Отчёт Интегратора — восстановление `.wt-4.1.0` и внедрение сдачи Артиста (2026-11-30)

Статус ограничений (все в силе): **не компилировал, не коммитил, не пушил, не релизил**.
`.wt-4.1.0/` — untracked рабочее дерево в основной чекауте; ветка `arena/d474d740-carnis-hub`
@ `5c40daf` (локально позади `origin/arena/d474d740-carnis-hub` @ `7505491`).

## 1. Восстановление исходного дерева 4.x

**Инцидент:** каталог `.wt-4.1.0/` (WIP «4.1.0») оказался стёрт и пересоздан из релизного
пакета 4.0.3. Релизный артефакт — `01-coder/4.0.3/project-4.0.3-clean.zip` на ветке
`origin/arena/d474d740-carnis-hub` @ `7505491` (коммит «biomass docs»), sha256
`349e5ec9934317152b4bbf6bb567620ed1041f7ec8e14ee41f02687c3f5e1471`, 1474 файла / 336 java
(проверено после распаковки: 6 файлов заново, дерево идентично zip). Внедрены по порядку:

1. **biomass_usage patch** (`integrator_biomass_usage_2026-11-29.patch`) — GNU `patch -p1`, все hunks OK
   (MANIFEST.txt, lang en/ru, PulsingHeartBlock, PlayerBiomassData, CodexContent, CarnisConfig,
   ProgressionEvents, bloodflow_ritual patchouli ×2 + advancement).
2. **fleshborn_preparation patch** (`integrator_fleshborn_preparation_2026-11-29.patch`):
   - `git apply` изнутри `.wt-4.1.0/` молча ничего не сделал (пути патча резолвятся к корню
     родительского репозитория, файлы «ignored», exit 0) — НЕ повторять этот путь;
   - текстовые диффы применены GNU `patch -p1` (20 файлов, включая FleshbornEntity /
     FleshbornPounceGoal / FleshbornBirths / HiveSacrifices / GastricBasins / AmalgamationHandler /
     ModEntities / ModItems / ModCreativeTabs / ClientModEvents);
   - 3 бинарных PNG (`fleshborn.png`, `fleshborn_e.png`, `fleshborn_glowmask.png`) извлечены
     вручную: git binary diff = base85 + zlib, новые файлы, декодированы в дерево;
   - **дефект патча**: в `AmalgamationHandler.java` отсутствует `import java.util.Map;`
     (файл не компилировался бы). Импорт добавлен вручную; патч при этом не редактировался.

**Что было потеряно безвозвратно** (было uncommitted, отсутствует и в 4.0.3): весь код волны 2
(`SecondWaveInfectedEntity`, 14 классов мобов, `ModEntityEvents`-атрибуты, 4 снаряда —
`bone_needle`, `acid_lob`, `spore_pellet`, `acid_puddle`, 28 stub-моделей/рендереров,
14 яиц спавна, `FRENZY_AURA`, lang/тег `hive_members`) и WIP thread-3
(тег из точных 17 id, взрыв-иммунитет `protectHiveBlockEntitiesFromAnyExplosion`,
`.pushReaction(BLOCK)`×17, `isBasinSupportBlock`, ревалидация BroodLarvaEntity).
Потерян и исходный WIP по Плоторождённому в Java (заменён финальными ассетами Артиста).

## 2. Адаптация Java под финальную сдачу Артиста (Плоторождённый, Блок B)

Патч деливеред ссылки на WIP-набор (`fleshborn.geo.json`, ключи `idle/walk/attack_slash/death`
+ несуществующие в финале `pounce`/`hurt`). Финальная сдача `Carnis_3.13.0_carnis_fleshborn.zip`
(IDENT `geometry.carnis_fleshborn`, ключи `animation.carnis_fleshborn.{idle,walk,run,attack_slash,death}`,
циан `#00FFFF`) внедрена так:

- ассеты установлены в `geo/entity/`, `animations/entity/`, `textures/entity/`
  (`carnis_fleshborn{,_e,_glowmask}.png`); устаревшие WIP-файлы `fleshborn.*` удалены из дерева;
- `FleshbornModel` — пути переведены на `carnis_fleshborn.*`; `FleshbornRenderer` без изменений
  (`OptionalGlowLayer` сам подхватит `carnis_fleshborn_glowmask.png`);
- `FleshbornEntity`: ключи переименованы; добавлен `RUN`-контроллер (клип `run`, порог
  горизонтальной скорости > 0.09 кв.блок/тик ≈ 0.3 блока/тик); `pounce`-триггер переведён на
  одноразовый `run` (клипа pounce в финале нет); `hurt`-триггер и перегрузка `hurt()` удалены;
  `death` остаётся triggerable (`die()`), `attack_slash` — по взмаху (`swinging`, как в базе).
- **Яркостный fade эмиссива в `death` НЕ реализован** (по ТЗ — опционально): требуется параметр
  в `OptionalGlowLayer` под GeckoLib 4.4.4 без возможности сборки/верификации. Сейчас угасание —
  только геометрическое (светящиеся кости → 0.08 из ассетов). Нужно решение владельца.
- `DamageSource` import оставлен (используется `die()`).

## 3. Блок C — экран заражения (`InfectionVeinsOverlay.java`)

3 правки по хэндоффу внесены (файл найден в новом дереве, пути 3.7.3 не воспроизводились):

1. гейт `stage() < 2 → return` убран: теперь `infectionLevel <= 0.0F → return`;
2. `baseAlpha = normalizedInfection` → `0.24F + 0.76F * normalizedInfection`;
3. добавлены `BANDS=10 / FRAMES=12 / TICKS_PER_FRAME=3 / FRAME_H=256 / STRIP_H=3072`,
   массив `VEINS[10]` (`vein_overlay_s01..s10.png`), выбор полосы `clamp(ceil(level/10),1,10)`,
   кадр `floorMod(floor(gameTime)/3, 12)`; оба прохода (розовый/тяжёлый) блитят одну плёнку
   с тем же кадром; новая сигнатура `blitFullScreen(g, sw, sh, texture, frame)` с UV-окном кадра.
   Зелёная вспышка (stage ≥ 3) и затемнение на 100 % не тронуты.

Ассеты: `vein_overlay.png` (256×256, принят из `Carnis_InfectionOverlay_Revamp.zip`) и
10 плёнок `vein_overlay_s01..s10.png` (256×3072, `Carnis_InfectionStages_10x.zip`) скопированы
в `textures/misc/`. Никакого `.mcmeta` (и не должно быть — `blit(ResourceLocation)` его игнорирует).

**Не проверено** (запрет сборки): компиляция, а главное — гейт приёмки «5 % → оверлей виден»
и поведение на 100 %. Только после разрешения на сборку/игру.

## 4. Блок A — 14 моделей (7 пар): ассеты внедрены, сущностей НЕТ

Установлено (пакеты `…3.10.0_enderman_AB`, `…3.11.0_slime_AB_binary`, `…3.12.0_wave2_roster`):
**21 файл заменён** (A-стабы, лежавшие в 4.0.3: текстуры+ glowmask + A-анимации ×7),
**49 новых файлов** (все B-варианты, `geo/entity/*.geo.json` ×14, `_e.png` ×14).
Проверено: бинарная альфа 0/255 у всех 30 diffuse/glowmask (15 моделей); размеры атласов
(128² ×12, 256² равагеры, 64² Плоторождённый); IDENT `geometry.<model>` ×14 сверены;
ключи анимаций сверены с таблицей хэндоффа §1.2 (в т.ч. слизень B: **`rupture_death`**, не `death`;
эндермен: `stalk_walk`/`chase_run`/`pounce_strike`/`teleport_twitch`/`acoustic_pulse`;
заклиный B — только `idle/puppet_channel/death`).

**Ключевое: сущностей `infected_<mob>` в коде 4.x нет и не было.** Весь код волны 2 был потерян
(см. §1). Следствия:

- ассеты блока A сейчас **ничем не референсятся** — это финал для будущего ребилда волны 2;
- при ребилде нельзя целиться в потерянный контракт `idle|walk|attack|hurt|death` — только в ключи
  из таблицы §1.2 (и фазы выстрелов §1.4: `shoot_recoil` 0.05с, `scatter_blast` 0.40с,
  `acid_lob` 0.50с, `cast_tendrils` 1.10с, `puppet_channel` пик 1.20с,
  `ram_charge`/`gore_buck` 0.35с, `siege_brace`/`volley_fire` 1.10с/шаг 0.17с);
- слизень B: death-клип = `rupture_death`; пакет рекомендован `_binary` + `entityCutout`
  (проектный стандарт альфы — бинарная; полупрозрачный мембранный вариант требует согласования
  исключения с Ревизором — см. хэндофф §1.1);
- 4 × снаряда, 2 атрибута волны 2, `FRENZY_AURA`, яйца спавна, lang-ключи — тоже всё потеряно,
  ребилд по отчёту `integrator_second_wave_prefabrication_2026-11-29.md` целиком.

**Мёртвые стабы 4.0.3 сохранены как есть**: `geo/infected_<id>.geo.json` (31 шт., вкл. 7 стабов
волны 2) — unreferenced, в jar мёртвым грузом. Решение об удалении — за владельцем.

**Звуки волны 2**: в 4.0.3 отгружены `.ogg` (4 на моба ×7 A-вариантов) и записи `sounds.json`
`entity.<id>.{ambient,attack,hurt,death}`, но **нет ни одного зарегистрированного SoundEvent**
и нет субтитров в lang → звуки инертны. В 4.0.3 мобы играют общие `HIVE_SPAWN_*`. При ребилде —
либо регистрировать `ModSounds` для `entity.infected_<id>.*` (+ lang субтитры ×56), либо как в базе.

## 5. Факты проверки

- 342 java-файлов — tree-sitter clean (после правок); 556 JSON валидны (вкл. все изменённые).
- PNG: бинарная альфа — все diffuse/glowmask 15 моделей; размеры vein-плёнок и одиночного оверлея — по спеку.
- GeckoLib 4.4.4 против кода НЕ верифицировался (нет зависимостей в дереве; сборка запрещена владельцем).
  tree-sitter ≠ компиляция.
- Сборка/игра не выполнялись. Все **«Проверено в игре»** пункты чеклиста Артиста §8 открыты.

## 6. Открытые решения владельца

1. **Ребилд волны 2** (14 сущностей + `SecondWaveInfectedEntity` + 4 снаряда +
   `ModEntityEvents`-атрибуты + 14 яиц + lang + тег `hive_members` + `FRENZY_AURA`) по отчёту
   2026-11-29 — делать или отложить? Целиться в ключи Артиста (см. §4).
2. **Thread-3** (тег 17 id, взрыв-иммунитет, basin support blocks, «динамит») — ребилд после решения;
   blast-immunity keep/revert.
3. Удалять ли 31 мёртвый `geo/infected_*.geo.json` стаб и инертные записи `sounds.json` / .ogg
   волны 2 из 4.0.3-производного дерева?
4. `carnis_fleshborn` в тег `hive_members` — добавлять? (refs: он `HivemindLinkedMob` и так проходит.)
5. Яркостный fade эмиссива Плоторождённого в `death` (uniform в `OptionalGlowLayer`) — делать?
6. Коммиты: оставить всё в дереве до общего «да», или поэтапно коммитить по блокам (biomass+B / C / A)?
7. Доводить ли 4.1.0 до версии/релиза (bump, CI, tag) или заморозить?
8. Релевантность базиса: релизные исходники живут на `origin/arena/d474d740-carnis-hub` @ `7505491`;
   локальная ветка @ `5c40daf` позади — ок ли строить 4.1.0 на ветке (с последующим PR)?
