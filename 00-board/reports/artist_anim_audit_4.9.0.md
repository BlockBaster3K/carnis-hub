# Отчёт Директору — повторный аудит анимаций всех мобов · Carnis 4.9.0

**Дата:** 2026-11-28 · **Сторона:** Artist · **Ветка:** `arena/cd54bfab-carnis-hub`
**База:** Carnis **4.9.0** (исходники тега `v4.9.0`, `01-coder/4.9.0/project-4.9.0-clean.zip`; CDN ассетов релиза заблокирован — jar 4.9.0 не tracked, источник истины — clean-zip).
**Скоуп:** все мобы 4.9.0 **кроме** `fleshborn` (плоторождённый) и `skystalker` (нетопырь) — по директиве «у них всё в порядке», не тронуты.

---

## 1. Резюме

Прогнан **повторный полный аудит** анимаций каждого моба 4.9.0 (локомоция, удары/касты, idle, смерть, спец-анимации). Найдено и исправлено **три группы проблем на стороне Artist**:

1. **8 мобов** (zombie/skeleton/spider/creeper A/B) — в 4.9.0 остались **старые зажатые walk** (прошлый фикс `67e8494` не был интегрирован). Возвращены ванильные амплитуды.
2. **9 мобов** (enderman_b, evoker A/B, pillager A/B, witch A/B, ravager A/B) — **вообще не имели walk-клипа** и скользили в idle-позе. Добавлены полноценные walk.
3. **flesh_amalgam** — семенящий walk (±21°) поднят до ванильного размаха (±39°).

**Итого изменено 18 animation-файлов.** Остальные мобы и все удары/касты/idle/смерть проверены и признаны корректными — не менялись.

> **Важно (честно):** для 9 «скользящих» мобов причина **двухсторонняя**. Artist-часть (отсутствие walk-клипа) устранена. Но в Java 4.9.0 у этих 9 `locomotionAnim()` возвращает `IDLE` — без переключения на walk (зона Интегратора/Coder, 2 строки в каждом из 9 файлов) клип не заиграет. Точная правка приложена (`WIRING_PATCH.md`). Это не дефект Artist-клипов, а недостающий переключатель локомоции в коде.

---

## 2. Методика

- Ростер подтверждён по `init/ModEntities.java` + grep регистраций: **11 infected ×A/B = 22** + кастомные `hive_sentinel`, `cerebral_nexus`, `parasitic_tendril`, `brood_larva`, `biomass_maggot`, `flesh_amalgam` (+ исключённые fleshborn/skystalker).
- Проводка локомоции разобрана по `SecondWaveInfectedEntity` (контроллер `"movement"`, `hasLocomotion()`, `WalkAnimationSync.factor`) и `locomotionAnim()` каждого `Infected*Entity`.
- Для каждой анимации каждого моба измерены амплитуды (rotation/position/scale p2p), loop-замкнутость, наличие мёртвых костей, соответствие ключей Java↔ресурс.
- ~26 прочих `infected_*` анимаций в ресурсах 4.9.0 — **мёртвые** (ни одна сущность их не ссылается): blaze/bogged/breeze/cave_spider/creaking/drowned/elder_guardian/endermite/ghast/guardian/hoglin/husk/illusioner/magma_cube/phantom/piglin/piglin_brute/shulker/silverfish/stray/vex/warden/wither/wither_skeleton/zoglin/zombie_villager. Игровыми мобами не считаются.
- Гипотеза «нет Molang → скорость не масштабируется» **опровергнута**: скорость шага задаёт код (`WalkAnimationSync.factor = clamp(h/0.2, 0.55, 2.0)`). Лечится амплитуда/покрытие, не тайминг.

---

## 3. Найденное и исправленное

### 3a. 8 мобов — зажатые walk (перенос фикса на 4.9.0)
| Моб A/B | Ноги p2p: 4.9.0 → фикс | Детали |
|---|---|---|
| zombie | 48° → **80°** | рука ±30° |
| skeleton | 50° → **80°** | **обе** руки ±28° (левая была ±6°, заморожена) |
| spider | 18° → **44°** | все 8 ног, диагональный tetrapod + подъём стопы (передние были заморожены) |
| creeper | 24° → **44°** | 4 ноги + подъём |

### 3b. 9 мобов — отсутствие walk (скольжение в idle)
Локомоция 4.9.0 = `IDLE` → `hasLocomotion()` ложно → при движении играет idle. Добавлены walk-клипы:
- **Гуманоиды** (ноги ±40°, руки ±28° в противофазе, покачивание корпуса/головы, loop 1.0 s): `infected_enderman_b`, `infected_evoker{,_b}`, `infected_pillager{,_b}`, `infected_witch{,_b}`.
- **Четвероногие** (диагональная походка ±28.5°, подъём стоп, loop 0.8 s): `infected_ravager{,_b}`.
- **Требуется правка Java** (Интегратор): `locomotionAnim()` → `WALK` в 9 entity. См. `WIRING_PATCH.md`.

### 3c. flesh_amalgam — семенящий walk
Ноги ±21°/руки ±11° → **ноги ±39°/руки ±25°**. Тяжёлое покачивание таза сохранено. Модель/текстуры/прочие анимации не тронуты.

---

## 4. Проверено и признано корректным (НЕ менялось)

- **Локомоция уже правильная:** `infected_enderman` (`stalk_walk` 38° + `chase_run` 66°), `infected_slime{,_b}` (`hop_move` — прыжок squash/stretch, Y≈5.8), `infected_vindicator` (`charge_run` 64°), `infected_vindicator_b` (`sprint` 90°).
- **Удары/касты читаемые** (замах→импакт→восстановление): zombie 96/70°, skeleton 120° (+scythe/thrust/whip/sniper), spider 90/65° (+pounce), creeper 42° (+detonate/fuse/horn/mortar), enderman `pounce_strike` 122°, enderman_b `acoustic_pulse` 76°, vindicator `overhead_cleave` 191° / `scissor_flurry` 76°, ravager `gore_buck` 64° / `ram_charge` 70°, witch `staff_hex` 82° / `acid_lob` 68°, evoker `cast_tendrils` 144° / `puppet_channel` 52°, pillager `scatter_blast` 74° / `shoot_recoil` 29°.
- **Слизни** — анимация через scale/position (прыжок, дилатация радужки `gaze_attack`, пузыри/венты `caustic_spew`). rotation=0 не означает «заморожен» — для блобов это естественно.
- **Кастомные 4.9.0:**
  - `biomass_maggot` — `crawl` через **перистальтику** (scale сегментов ±0.2), не заморожен; `eat` 26°/`burrow` 40°/`attack` 18° читаемые.
  - `brood_larva` — `crawl` 6 ног ±40° + волна тела ±12°, `bite` 40°. Ключи `animation.scion_larva.*` — префикс `scion_larva` совпадает с Java (`BroodLarvaEntity`), рассинхрона нет.
  - `parasitic_tendril` — стационарный; контроллер `whip` играет `idle` ±50°. `walk`-клип в ресурсе есть, но сущностью не используется (не баг).
  - `hive_sentinel` — стационарная турель (`idle_closed`/`deploy` 40°/`shoot`); `cerebral_nexus` — стационарный (`idle` 12°/`psychic_pulse` 49°/`death` 38°).

---

## 5. Гейты (18/18 walk пройдены)

- Валидный JSON; `loop=true`; loop-замкнутость (первый=последний ключ, допуск 0.01).
- Мёртвых костей нет (все кости клипа есть в geo 4.9.0).
- Амплитуда ног ≥ ванильной: гуманоиды 80° p2p, паук/крипер 44°, ravager 57°, amalgam 78°.
- Прочие анимации каждого файла **байт-идентичны** до фикса (кроме целевого walk).
- Гео/текстуры не тронуты (проверено `git status`).
- Пакет: `sha256sum -c` → **30/30 OK**.

---

## 6. Превью (пруфы)

- `04-artist/previews/anim_490_master_overview.png` — все 18 мобов в пике шага (t=0.25).
- `04-artist/previews/anim_490_amalgam_before_after.png` — амальгама до/после.
- `04-artist/previews/infected_walk_add_{evoker,ravager}.png` — походка новых walk.
- `04-artist/previews/infected_walk_fix_overview.png` — 8 мобов walk-фикса.

---

## 7. Передача

- **Пакет:** `04-artist/deliverables/Carnis_AnimFix_4.9.0_HANDOFF.zip` (788121 B, SHA256 `ccc1db0ea733ea7368e4cb24e4b3290462355731fa67b6196edec7c620775423`).
- **Промпт Интегратору:** `00-board/prompts/integrator_anim_4.9.0.md` (ветка источника `arena/cd54bfab-carnis-hub`, рабочая ветка Интегратора — от Директора).
- **Состав пакета:** 18 анимаций + 3 генератора + превью + `README_INTEGRATOR.md` + `WIRING_PATCH.md` + `SHA256SUMS.txt`.
- **Генераторы (воспроизводимость):** `infected_anim_upgrade.py` (`--walk-only`, 8 мобов), `infected_walk_additions.py` (9 новых walk), `flesh_amalgam.py` (усиление walk; применять только walk-ключ, не перезапуская гео/текстуры).

## 8. Остаток для Интегратора (вне зоны Artist)
Переключить `locomotionAnim()` → `WALK` в 9 entity (2 строки каждый, `WIRING_PATCH.md`). Без этого 9 мобов продолжат скользить, несмотря на готовые клипы. Artist-часть завершена и самодостаточна.
