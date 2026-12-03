# ПРОМПТ ИНТЕГРАТОРУ — Carnis 4.9.0 · анимации мобов (walk-фикс + 9 новых walk + амальгама)

> Задача: интегрировать готовые Artist-анимации в мод Carnis **4.9.0** и включить локомоцию у 9 мобов. Artist-часть завершена и самодостаточна. Ниже — ТОЧНО: какая ветка, какой коммит, откуда что брать, куда класть и что править в Java.

---

## 0. Координаты источника (ветка / коммит / удалённый репозиторий)

| Что | Значение |
|---|---|
| **Удалённый репозиторий** | `https://github.com/BlockBaster3K/carnis-hub.git` (`origin`) |
| **Ветка-источник (Artist)** | `arena/cd54bfab-carnis-hub` |
| **Коммит с фиксом анимаций** | `364c086` («anim audit 4.9.0: … +9 natural walks … handoff+wiring note+report») |
| **Базовая версия мода** | Carnis **4.9.0** (MC 1.20.1, Forge 47.1.0+, GeckoLib обязателен) |
| **Рабочая ветка Интегратора** | назначается Директором отдельно (НЕ `arena/cd54bfab-carnis-hub`) |
| **Пакет (zip)** | `04-artist/deliverables/Carnis_AnimFix_4.9.0_HANDOFF.zip` |
| **Размер zip** | 788121 B |
| **SHA256 zip** | `ccc1db0ea733ea7368e4cb24e4b3290462355731fa67b6196edec7c620775423` |

> Все 18 animation-файлов в ветке (`04-artist/animations/`) **байт-в-байт идентичны** копиям внутри пакета. Можно брать любым из двух способов ниже — результат один.

---

## 1. ОТКУДА брать и КУДА класть (главная карта)

### Способ A — из самодостаточного пакета (рекомендуется)
1. Возьми `04-artist/deliverables/Carnis_AnimFix_4.9.0_HANDOFF.zip` из ветки `arena/cd54bfab-carnis-hub` (коммит `364c086`).
2. Проверь сумму: `sha256sum Carnis_AnimFix_4.9.0_HANDOFF.zip` → должно совпасть с SHA256 выше.
3. Распакуй. Внутри дерево `src/main/resources/assets/carnis/animations/entity/` — **вставь как есть** в мод (замени одноимённые файлы).
4. Проверь содержимое: `cd Carnis_AnimFix_4.9.0_HANDOFF && sha256sum -c SHA256SUMS.txt` → **30/30 OK**.

### Способ B — прямо из ветки git (без zip)
В своей рабочей ветке Интегратора выполни (подставь свою ветку как текущую):
```bash
git fetch origin arena/cd54bfab-carnis-hub
# забрать 18 анимаций из ветки Artist в рабочее дерево:
git checkout origin/arena/cd54bfab-carnis-hub -- \
  04-artist/animations/infected_zombie.animation.json \
  04-artist/animations/infected_zombie_b.animation.json \
  04-artist/animations/infected_skeleton.animation.json \
  04-artist/animations/infected_skeleton_b.animation.json \
  04-artist/animations/infected_spider.animation.json \
  04-artist/animations/infected_spider_b.animation.json \
  04-artist/animations/infected_creeper.animation.json \
  04-artist/animations/infected_creeper_b.animation.json \
  04-artist/animations/infected_enderman_b.animation.json \
  04-artist/animations/infected_evoker.animation.json \
  04-artist/animations/infected_evoker_b.animation.json \
  04-artist/animations/infected_pillager.animation.json \
  04-artist/animations/infected_pillager_b.animation.json \
  04-artist/animations/infected_witch.animation.json \
  04-artist/animations/infected_witch_b.animation.json \
  04-artist/animations/infected_ravager.animation.json \
  04-artist/animations/infected_ravager_b.animation.json \
  04-artist/animations/flesh_amalgam.animation.json
# затем скопировать каждый в src/main/resources/assets/carnis/animations/entity/<то же имя>
```
Или точечно: `git show origin/arena/cd54bfab-carnis-hub:04-artist/animations/<id>.animation.json > src/main/resources/assets/carnis/animations/entity/<id>.animation.json`.

### Карта «откуда → куда» (для всех 18)
```
ИСТОЧНИК (ветка arena/cd54bfab-carnis-hub):
  04-artist/animations/<id>.animation.json
  (= пакет: Carnis_AnimFix_4.9.0_HANDOFF/src/main/resources/assets/carnis/animations/entity/<id>.animation.json)
        │
        ▼  заменить одноимённый файл в моде 4.9.0
НАЗНАЧЕНИЕ (рабочая ветка Интегратора):
  src/main/resources/assets/carnis/animations/entity/<id>.animation.json
```
`<id>` ∈ { infected_zombie, infected_zombie_b, infected_skeleton, infected_skeleton_b, infected_spider, infected_spider_b, infected_creeper, infected_creeper_b, infected_enderman_b, infected_evoker, infected_evoker_b, infected_pillager, infected_pillager_b, infected_witch, infected_witch_b, infected_ravager, infected_ravager_b, flesh_amalgam }.

**Гео и текстуры НЕ менялись** — класть только анимации. Идентификаторы/кости/пивоты/ключи/длины сохранены (drop-in).

---

## 2. Что именно в этих 18 файлах

- **8 walk-фикс (перенос на 4.9.0):** `infected_{zombie,skeleton,spider,creeper}{,_b}` — ванильные амплитуды (ноги гуманоидов 80° p2p, паук/крипер 44°), обе руки скелета, все 8 ног паука. У этих 8 Java-локомоция УЖЕ указывает на walk — меняется только ресурс-клип, Java не трогать.
- **9 НОВЫХ walk:** `infected_enderman_b`, `infected_{evoker,pillager,witch}{,_b}`, `infected_ravager{,_b}` — добавлен клип `animation.<id>.walk`. **Требуют правки Java (см. §3), иначе будут скользить.**
- **1 усиление:** `flesh_amalgam` — walk поднят до ±39° ноги / ±25° руки. Java-локомоция уже на walk — только ресурс.

---

## 3. ОБЯЗАТЕЛЬНАЯ правка Java для 9 мобов (зона Интегратора/Coder)

Полная таблица и обоснование — в пакете: `Carnis_AnimFix_4.9.0_HANDOFF/WIRING_PATCH.md`. Кратко:

Базовый контроллер `SecondWaveInfectedEntity` (`registerControllers`, контроллер `"movement"`) играет `locomotionAnim()` при движении ТОЛЬКО если `hasLocomotion()` истинно, т.е. `locomotionAnim() != idleAnim()`. Сейчас у 9 мобов `locomotionAnim() { return IDLE; }` → всегда idle → скольжение.

**В каждом из 9 файлов** `src/main/java/com/carnis/mod/entity/`:
```java
// (1) после константы IDLE (строка 16) добавить:
private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.<ID>.walk");
// (2) метод locomotionAnim() (строка 36 или 37) заменить:
protected RawAnimation locomotionAnim() { return WALK; }   // было: return IDLE;
```

| Файл | `<ID>` | IDLE (вставить WALK после) | locomotionAnim() |
|---|---|---|---|
| `InfectedEndermanBEntity.java` | `infected_enderman_b` | 16 | 37 |
| `InfectedEvokerEntity.java` | `infected_evoker` | 16 | 36 |
| `InfectedEvokerBEntity.java` | `infected_evoker_b` | 16 | 36 |
| `InfectedPillagerEntity.java` | `infected_pillager` | 16 | 37 |
| `InfectedPillagerBEntity.java` | `infected_pillager_b` | 16 | 36 |
| `InfectedWitchEntity.java` | `infected_witch` | 16 | 37 |
| `InfectedWitchBEntity.java` | `infected_witch_b` | 16 | 36 |
| `InfectedRavagerEntity.java` | `infected_ravager` | 16 | 37 |
| `InfectedRavagerBEntity.java` | `infected_ravager_b` | 16 | 37 |

> Номера строк — по исходникам тега `v4.9.0` (`01-coder/4.9.0/project-4.9.0-clean.zip`). Если файл уже правился — ориентируйся по тексту строки, не по номеру. `fastLocomotionAnim()` не трогай (у этих 9 быстрого клипа нет — walk покрывает всю скорость). Контроллер `action` (атаки/касты) не затрагивается.

---

## 4. Что НЕ трогать

- `fleshborn` (плоторождённый), `skystalker` (нетопырь) — вне скоупа (директива Директора «у них всё в порядке»).
- `infected_enderman` (A), `infected_slime{,_b}`, `infected_vindicator{,_b}` — локомоция уже корректна (`stalk_walk`/`chase_run`, `hop_move`, `charge_run`/`sprint`).
- 8 мобов walk-фикса и `flesh_amalgam` — Java уже на walk; меняется только ресурс-клип.
- Удары/касты/idle/смерть всех мобов — без изменений (проверены, читаемые).
- Гео/текстуры — не менялись.
- Инструменты Ревизора (`02-reviewer/tools/`) — не редактировать.

---

## 5. Приёмка (чек-лист)

1. `sha256sum Carnis_AnimFix_4.9.0_HANDOFF.zip` = `ccc1db0ea733ea7368e4cb24e4b3290462355731fa67b6196edec7c620775423`.
2. `cd Carnis_AnimFix_4.9.0_HANDOFF && sha256sum -c SHA256SUMS.txt` → **30/30 OK**.
3. 18 анимаций вставлены в `src/main/resources/assets/carnis/animations/entity/`.
4. WIRING_PATCH применён к 9 entity (WALK-константа + `locomotionAnim()`).
5. Сборка мода 4.9.0 (Forge 47.1.0+, GeckoLib).
6. В игре:
   - 9 мобов при движении **шагают ногами** (не скользят), в стойке — idle;
   - 8 мобов walk-фикса и амальгама — полный ванильный размах шага;
   - скорость шага растёт со скоростью моба (`WalkAnimationSync.factor`, clamp 0.55–2.0);
   - атаки/касты читаемые, без регрессий.
7. Тайминги клипов (`animation_length`) не менять — скорость масштабирует код.

---

## 6. Сопроводительные документы (в той же ветке `arena/cd54bfab-carnis-hub`)

- **Отчёт Директору (полный аудит всех мобов 4.9.0):** `00-board/reports/artist_anim_audit_4.9.0.md`.
- **README пакета:** `Carnis_AnimFix_4.9.0_HANDOFF/README_INTEGRATOR.md`.
- **Правка Java:** `Carnis_AnimFix_4.9.0_HANDOFF/WIRING_PATCH.md`.
- **Превью-пруфы:** `04-artist/previews/anim_490_master_overview.png` (все 18 в пике шага), `anim_490_amalgam_before_after.png`.
- **Генераторы (воспроизводимость):** `04-artist/generators/infected_anim_upgrade.py` (`--walk-only`, 8 мобов), `infected_walk_additions.py` (9 новых walk), `flesh_amalgam.py` (усиление walk; применять только walk-ключ, не перезапуская гео/текстуры).

> Если что-то из Java-проводки потребует большего, чем 2 строки на моб — это уже зона Coder; Artist-клипы готовы и самодостаточны. Вопросы по составу/амплитудам — к Artist (ветка `arena/cd54bfab-carnis-hub`).
