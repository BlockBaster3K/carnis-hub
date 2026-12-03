# Передача Интегратору — Carnis 4.9.0 · анимации мобов (walk-фикс + 9 новых walk)

## 0. Строка передачи
- **Пакет:** `04-artist/deliverables/Carnis_AnimFix_4.9.0_HANDOFF.zip`
- **Размер:** 788121 B
- **SHA256 (zip):** `ccc1db0ea733ea7368e4cb24e4b3290462355731fa67b6196edec7c620775423`
- **Ветка источника (Artist):** `arena/cd54bfab-carnis-hub`
- **База:** Carnis **4.9.0** (MC 1.20.1, Forge 47.1.0+, GeckoLib).
- **Рабочая ветка Интегратора:** назначается Директором отдельно.

## 1. Состав (18 animation-файлов)
Дерево `src/main/resources/assets/carnis/animations/entity/` — заменить одноимённые файлы в моде. Гео/текстуры **не менялись**.

- **8 walk-фикс (перенос на 4.9.0):** `infected_{zombie,skeleton,spider,creeper}{,_b}.animation.json` — ванильные амплитуды (ноги 80° p2p у гуманоидов, 44° у паука/крипера), обе руки скелета, все 8 ног паука.
- **9 НОВЫХ walk:** `infected_enderman_b`, `infected_{evoker,pillager,witch}{,_b}`, `infected_ravager{,_b}` — добавлен клип `animation.<id>.walk`.
- **1 усиление:** `flesh_amalgam.animation.json` — walk поднят до ±39° ноги / ±25° руки.

## 2. ОБЯЗАТЕЛЬНАЯ правка Java (иначе 9 мобов продолжат скользить)
См. `WIRING_PATCH.md` в пакете. Кратко: в 9 файлах `entity/Infected*Entity.java` добавить константу `WALK` и переключить `locomotionAnim()` с `IDLE` на `WALK`:

```java
private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.<id>.walk");
...
protected RawAnimation locomotionAnim() { return WALK; }   // было: return IDLE;
```

Файлы: `InfectedEndermanBEntity`, `InfectedEvokerEntity`, `InfectedEvokerBEntity`, `InfectedPillagerEntity`, `InfectedPillagerBEntity`, `InfectedWitchEntity`, `InfectedWitchBEntity`, `InfectedRavagerEntity`, `InfectedRavagerBEntity`. Точные строки и `<id>` — в таблице `WIRING_PATCH.md`.

> Artist-часть (клипы) готова и самодостаточна. Переключатель локомоции — зона Интегратора/Coder (базовый контроллер `SecondWaveInfectedEntity` играет `locomotionAnim()` только если `hasLocomotion()` истинно, т.е. `locomotionAnim() != idleAnim()`).

## 3. Что НЕ трогать
- `fleshborn`, `skystalker` — вне скоупа (директива Директора).
- `infected_enderman` (A), `infected_slime{,_b}`, `infected_vindicator{,_b}` — локомоция уже корректна.
- 8 мобов walk-фикса и `flesh_amalgam` — Java-локомоция уже указывает на walk; меняется только ресурс-клип.
- Удары/касты/смерть/idle всех мобов — без изменений (проверены, читаемые).

## 4. Приёмка
1. `cd Carnis_AnimFix_4.9.0_HANDOFF && sha256sum -c SHA256SUMS.txt` → 30/30 OK.
2. Вставить 18 анимаций; применить WIRING_PATCH к 9 entity.
3. В игре: 9 мобов при движении шагают (не скользят); 8 мобов walk-фикса и амальгама — полный размах шага; в стойке — idle; атаки читаемые.
4. Скорость шага масштабируется `WalkAnimationSync.factor` (clamp 0.55–2.0) — тайминги клипов не менять.

## 5. Отчёт
Подробный аудит всех мобов 4.9.0 — `00-board/reports/artist_anim_audit_4.9.0.md`. Превью — `previews/anim_490_master_overview.png`, `previews/anim_490_amalgam_before_after.png`.
