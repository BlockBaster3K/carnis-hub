# Баг «Око разума» делает соседние грани прозрачными — диагноз и передача Интегратору

**Автор:** Carnis Artist · **Дата:** 2026-11-28 · **Статус:** передано Интегратору (Java-фикс, вне зоны Артиста)
**Запрос Директора:** «Когда ставится око разума, оно каким-то образом все окружающие грани превращает в прозрачные. Это на твоей стороне проблема, или на стороне Интегратора?»

## Вывод

**Это сторона Интегратора (Java-регистрация блока).** Ассеты Артиста тут ни при чём: блок рендерится целиком через
GeckoLib BER, у него нет статической модели, которую можно «починить текстурой». Причина — **отсутствует `.noOcclusion()`**
в свойствах блока: Minecraft считает невидимый BER-блок полноразмерным непрозрачным кубом и **вырезает грани соседних блоков**,
прилегающие к нему. Вокруг поставленного глаза появляются «дыры» в стенах/полу — ровно то, что на скриншоте Директора.

## Цепочка доказательств

1. **Идентификация блока.** `assets/carnis/lang/ru_ru.json` в `carnis-3.18.0.jar`:
   `"block.carnis.hive_eye": "Око разума"` — значит, речь о `hive_eye` (не `all_seeing_eye` = «Всевидящее око»; тот в Java 3.7.2 ещё не зарегистрирован, в баге не участвует).
2. **Статической модели нет.** jar `assets/carnis/models/block/hive_eye.json` содержит только `textures.particle`, **без `elements`**;
   blockstate — один вариант на эту модель; item-модель — `builtin/entity`.
3. **Рендер через BER.** `01-coder/3.7.2/src/main/java/com/carnis/mod/block/HiveEyeBlock.java:35–36`:
   ```java
   public RenderShape getRenderShape(BlockState state) {
       return RenderShape.ENTITYBLOCK_ANIMATED;
   }
   ```
   Тот же `ENTITYBLOCK_ANIMATED` подтверждён в скомпилированном классе внутри jar 3.18.0.
4. **Регистрация без `.noOcclusion()`.** `01-coder/3.7.2/src/main/java/com/carnis/mod/init/ModBlocks.java:122–128`:
   ```java
   public static final RegistryObject<Block> HIVE_EYE = BLOCKS.register(
           "hive_eye",
           () -> new HiveEyeBlock(BlockBehaviour.Properties.of()
                   .mapColor(MapColor.COLOR_RED)
                   .strength(1.6F, 3.0F)
                   .sound(CarnisSoundTypes.organic()))
   );
   ```
   В этом же файле ~10 других регистраций `.noOcclusion()` имеют — у `hive_eye` он пропущен.
5. **Механика бага.** Без `noOcclusion()` блок остаётся «твёрдым непрозрачным кубом» для окклюзии
   (`useShapeForLightOcclusion`/face-culling): соседний блок не рисует грань, прилегающую к глазу. Но сам глаз рисуется
   BER-ом и кубом НЕ является → сквозь «вырезанные» грани виден мир/пустота. Это классический паттерн: любой BER-блок
   (`ENTITYBLOCK_ANIMATED`) обязан объявлять `.noOcclusion()`.
6. **Массовая проверка.** Скрипт-скан всех 21 регистрации `ModBlocks.java` против 4 BER-блоков
   (`RenderShape.ENTITYBLOCK_ANIMATED`): **проблемный ровно один — `hive_eye`**. Остальные BER-блоки `noOcclusion` имеют.

## Фикс для Интегратора (одна строка)

`ModBlocks.java`, регистрация `HIVE_EYE`:

```java
() -> new HiveEyeBlock(BlockBehaviour.Properties.of()
        .mapColor(MapColor.COLOR_RED)
        .strength(1.6F, 3.0F)
        .sound(CarnisSoundTypes.organic())
        .noOcclusion())          // <-- добавить: BER-блок не должен вырезать грани соседей
```

Коллизию и остальные свойства не трогать — нужен только `.noOcclusion()`.
Если у глаза есть воксель-шейп меньше куба, `.noOcclusion()` всё равно необходим. Проверка после фикса: поставить `hive_eye`
вплотную к стене/полу — грани соседей должны оставаться видимыми; в F3+A (перезагрузка чанков) дыры не появляются.

**Файлы Артиста менять не требуется** — geo/текстуры глаза (ШАГ 2, коммит `f7e0f5f`) корректны.
Скриншот-подтверждение Директора: вложение `image-6.png` (сессия 2026-11-28).
