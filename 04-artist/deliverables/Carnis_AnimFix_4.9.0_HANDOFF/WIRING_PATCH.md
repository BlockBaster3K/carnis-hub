# WIRING_PATCH — переключение локомоции на walk для 9 мобов (зона Интегратора/Coder)

**Зачем:** у этих 9 мобов 4.9.0 `locomotionAnim()` возвращает `IDLE`. Базовый контроллер
`SecondWaveInfectedEntity` (метод `registerControllers`, контроллер `"movement"`) устроен так:

```java
if (state.isMoving() && hasLocomotion()) {           // hasLocomotion() = locomotionAnim() != idleAnim()
    state.getController().setAnimationSpeed(WalkAnimationSync.factor(this));
    RawAnimation fast = fastLocomotionAnim();        // null по умолчанию
    if (fast != null && getDeltaMovement().horizontalDistance() > 0.26D) return state.setAndContinue(fast);
    return state.setAndContinue(locomotionAnim());
}
return state.setAndContinue(idleAnim());
```

Пока `locomotionAnim() == IDLE`, условие `hasLocomotion()` ложно → при движении всегда играет idle → моб **скользит**. Artist добавил walk-клипы (этот пакет); осталось переключить локомоцию на них.

## Правка (одинаковая для всех 9 файлов)

Пакет: `src/main/java/com/carnis/mod/entity/`. В каждом файле:

**(1)** сразу после строки с константой `IDLE` (строка 16) добавить константу `WALK`:
```java
private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.<ID>.walk");
```
**(2)** метод `locomotionAnim()` (строка 36 или 37) заменить:
```java
// было:
protected RawAnimation locomotionAnim() { return IDLE; }
// стало:
protected RawAnimation locomotionAnim() { return WALK; }
```

`<ID>` и точные строки — в таблице:

| Файл | `<ID>` (ключ `animation.<ID>.walk`) | IDLE (после неё вставить WALK) | locomotionAnim() |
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

> Номера строк — по исходникам тега `v4.9.0` (`01-coder/4.9.0/project-4.9.0-clean.zip`). Если файл уже правился — ориентироваться по тексту строки, не по номеру.

## Пример (InfectedEvokerEntity.java)

```java
private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_evoker.idle");
private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.infected_evoker.walk");   // +NEW
...
@Override
protected RawAnimation locomotionAnim() { return WALK; }   // было: return IDLE;
```

## Проверка после правки
- В игре моб при движении шагает ногами (не скользит), в стойке — idle.
- Скорость шага растёт со скоростью моба (`WalkAnimationSync.factor`, clamp 0.55–2.0).
- `fastLocomotionAnim()` не трогаем (у этих 9 быстрого клипа нет — это нормально; walk покрывает всю скорость).
- Триггеры атак/кастов (контроллер `action`) не затрагиваются.

## Что НЕ требуется
- `infected_enderman` (A), `infected_slime{,_b}`, `infected_vindicator{,_b}` — локомоция уже корректна, править не нужно.
- 8 мобов walk-фикса (zombie/skeleton/spider/creeper A/B) — у них `locomotionAnim()` уже указывает на walk; меняется только сам клип (ресурс).
- `flesh_amalgam` — отдельный контроллер, walk уже подключён; меняется только клип.
- `fleshborn`, `skystalker` — вне скоупа (директива Директора).
