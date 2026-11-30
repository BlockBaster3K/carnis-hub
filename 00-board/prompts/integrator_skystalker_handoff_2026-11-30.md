# ПРОМПТ — ИНТЕГРАТОР: внедрение carnis_skystalker (Небокрыл Улья)

**Роль:** Интегратор · **От:** Carnis Artist · **Приоритет:** 1 (сдача утверждена Директором)
**Ветка:** `arena/cd54bfab-carnis-hub` · **Коммиты Artist:** `3d91967` (сдача), `06cf480` (ред. 2 — правка крыла)
**Целевая версия мода:** `01-coder/3.7.3/` · Minecraft 1.20.1 · Forge · **GeckoLib 4.4.4**
**Начинай сразу.** Ассеты готовы и лежат в репо. Ниже — точные пути, что кладётся без Java, что требует кода, и где ловушки.

> Документ самодостаточен: все пути от корня репозитория, номера строк сняты с текущих исходников.

---

## 0. Где искать

### Пакет сдачи

**`04-artist/deliverables/Carnis_3.14.0_carnis_skystalker.zip`**
6 записей · 29 496 B · SHA-256 `684ab427c838a1759d6359f3f14702f0ce808a5ddd76d40cec9e8bd1022ca05c`

Префикс внутри ZIP — **полный путь от корня мода**, поэтому распаковка поверх корня:

```bash
unzip -o 04-artist/deliverables/Carnis_3.14.0_carnis_skystalker.zip -d 01-coder/3.7.3/
sha256sum 04-artist/deliverables/Carnis_3.14.0_carnis_skystalker.zip   # сверь с суммой выше
```

Содержимое:

```
src/main/resources/assets/carnis/geo/entity/carnis_skystalker.geo.json
src/main/resources/assets/carnis/animations/entity/carnis_skystalker.animation.json
src/main/resources/assets/carnis/textures/entity/carnis_skystalker.png
src/main/resources/assets/carnis/textures/entity/carnis_skystalker_e.png
src/main/resources/assets/carnis/textures/entity/carnis_skystalker_glowmask.png
MANIFEST.txt
```

Раскладка совпадает с прошлыми сдачами сущностей (`Carnis_MasterOverhaul_STEP4.zip`, `scion_larva`).

### Канонические исходники (если берёшь не из ZIP)

| Что | Путь |
|---|---|
| Геометрия | `04-artist/models/carnis_skystalker.geo.json` |
| Анимации | `04-artist/animations/carnis_skystalker.animation.json` |
| Текстуры | `04-artist/textures/carnis_skystalker{,_e,_glowmask}.png` |
| Генератор | `04-artist/generators/skystalker.py` |
| Отчёт (метрики, флаги) | `00-board/reports/artist_skystalker.md` |
| Превью поз | `04-artist/previews/skystalker_flight_poses.png` |
| Превью правки крыла | `04-artist/previews/skystalker_wing_fix.png` |
| Атлас и карта UV | `04-artist/previews/skystalker_atlas.png` |

### Витрина для глазной сверки

```bash
.venv/bin/python 04-artist/tools/preview_server.py 8000 carnis_skystalker
```
Отдаёт `04-artist/viewer/entity.html?model=carnis_skystalker` — 4 клипа, тумблер свечения, вращение.
**Сверяй позу в игре с витриной:** численное совпадение математики витрины и офлайн-рендерера
проверено (`viewer_pose_check.py`, 224 пробы, расхождение 2.13e-14). Если в игре поза отличается —
дело в конвенции поворотов рендерера, не в ассете.

---

## 1. Что кладётся БЕЗ Java

Все пять ресурсов из §0. Ничего регистрировать для них не нужно — `GeoModel` ссылается на них
явными путями (§4). Текстуры 128×128, per-face UV, формат геометрии `1.12.0`, анимаций `1.8.0`.

**`_glowmask.png` подхватится сам.** `OptionalGlowLayer` выводит путь маски из пути текстуры
(`client/renderer/layer/OptionalGlowLayer.java:39–40`):

```java
ResourceLocation glowmask = new ResourceLocation(texture.getNamespace(),
        path.substring(0, path.length() - 4) + "_glowmask.png");
```

То есть достаточно подключить слой к рендереру (§4) — отдельная регистрация маски не нужна.
Файл `_e.png` — дубликат маски, оставлен для совместимости с прошлыми сдачами; мод его не читает.

---

## 2. ⚠️ Имена: точные строки и отклонение от конвенции jar

**Идентификатор геометрии:** `geometry.carnis.skystalker`

**Ключи анимаций ровно такие, как в файле** (используй их дословно в `RawAnimation`):

| Клип | Ключ | Длина | loop |
|---|---|---|---|
| Парение | `animation.carnis_skystalker.fly_glide` | 2.0 s | да |
| Пикирование | `animation.carnis_skystalker.fly_dive` | 0.8 s | да |
| Хлыст гарпуном | `animation.carnis_skystalker.tail_harpoon_strike` | 1.0 s | нет |
| Гибель | `animation.carnis_skystalker.death` | 1.5 s | нет |

**Отклонение, о котором надо знать.** В jar ключи анимаций идут **без** префикса `carnis_`:
`animation.hive_sentinel.idle`, `animation.biomass_maggot.crawl`, `animation.flesh_amalgam.walk`.
Здесь префикс есть, потому что ТЗ называет сущность `carnis_skystalker` и текстуру
`carnis_skystalker.png`. Пути в `GeoModel` задаются явно, поэтому имена файлов не обязаны
совпадать с конвенцией — **работает как есть**.

Два варианта, выбирай осознанно:
1. **Оставить как сдано** (рекомендую) — в Java пиши ключи из таблицы выше дословно.
2. **Привести к конвенции jar** — переименовать файлы в `skystalker.*` и ключи в
   `animation.skystalker.<клип>`, поправить пути в `GeoModel`. Тогда переименуй **и** ключи
   внутри JSON, **и** строки в Java — иначе анимации молча не найдутся.

Что бы ни выбрал, `geometry.carnis.skystalker` менять не нужно — GeckoLib грузит геометрию по пути.

---

## 3. Java: регистрация сущности

`init/ModEntities.java` — образец на строке 33 (`HIVE_SENTINEL`). Добавь по тому же шаблону:

```java
public static final RegistryObject<EntityType<com.carnis.mod.entity.CarnisSkystalkerEntity>> SKYSTALKER =
        ENTITY_TYPES.register("carnis_skystalker", () -> EntityType.Builder
                .<com.carnis.mod.entity.CarnisSkystalkerEntity>of(
                        com.carnis.mod.entity.CarnisSkystalkerEntity::new, MobCategory.MONSTER)
                .sized(1.1F, 0.9F).clientTrackingRange(10).build("carnis:carnis_skystalker"));
```

**Про хитбокс.** Визуальный размах — 3.05 блока, но хитбокс не обязан ему соответствовать:
ядро корпуса всего 0.46 × 0.43 блока, полная высота модели 1.76, длина 2.26. Внешние крылья
логично оставить неосязаемыми — так делает ванильный Фантом (`sized(0.9F, 0.5F)` при размахе
около 2 блоков). `1.1 × 0.9` — стартовая рекомендация, подгони по ощущению боя.

Класс сущности — `entity/CarnisSkystalkerEntity.java`. Для апофического хищника:

```java
public final class CarnisSkystalkerEntity extends FlyingMob implements GeoEntity {
    // FlyingMob даёт FlyingMoveControl и полётную навигацию; см. §5 — готовного образца в моде НЕТ
}
```

Если нужны интерфейсы Улья (`HivemindLinkedMob`, `BiomassValued`) — вешай как у
`HiveSentinelEntity` (`entity/HiveSentinelEntity.java:32`), это отдельно от полёта.

---

## 4. Java: модель, рендерер, свечение

### Модель — три явных пути

Образец: `client/model/HiveSentinelModel.java` (целиком 9 строк).

```java
public final class CarnisSkystalkerModel extends GeoModel<CarnisSkystalkerEntity> {
    @Override public ResourceLocation getModelResource(CarnisSkystalkerEntity e) {
        return new ResourceLocation("carnis", "geo/entity/carnis_skystalker.geo.json"); }
    @Override public ResourceLocation getTextureResource(CarnisSkystalkerEntity e) {
        return new ResourceLocation("carnis", "textures/entity/carnis_skystalker.png"); }
    @Override public ResourceLocation getAnimationResource(CarnisSkystalkerEntity e) {
        return new ResourceLocation("carnis", "animations/entity/carnis_skystalker.animation.json"); }
}
```

### Рендерер — свечение одной строкой

Образец: `client/renderer/HiveSentinelRenderer.java` — там ровно тот же паттерн.

```java
public final class CarnisSkystalkerRenderer extends GeoEntityRenderer<CarnisSkystalkerEntity> {
    public CarnisSkystalkerRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, new CarnisSkystalkerModel());
        addRenderLayer(new OptionalGlowLayer<>(this));   // маска подхватится сама, §1
        shadowRadius = 0.8F;
    }
}
```

### Регистрация рендерера

`client/ClientModEvents.java`, метод `onRegisterRenderers` (строка 35) — образец на строке 38:

```java
event.registerEntityRenderer(ModEntities.SKYSTALKER.get(),
        com.carnis.mod.client.renderer.CarnisSkystalkerRenderer::new);
```

---

## 5. ⚠️ Java: полётный ИИ — главная задача, готового образца в моде НЕТ

Проверено поиском по всем исходникам: `FlyingMob` / `FlyingMoveControl` **не используются нигде**.
Два моба, которые выглядят летающими, на деле стационарные турели:

| Моб | Что в коде | Вывод |
|---|---|---|
| `HiveSentinelEntity` | `setNoGravity(true)` в конструкторе (стр. 39) + `setDeltaMovement(0,0,0)` в `tick()` (стр. 53) | не летает, стоит |
| `CerebralNexusEntity` | `setNoGravity(true)` (стр. 25) + `setDeltaMovement(0,0,0)` (стр. 39) | не летает, стоит |

**Копировать их полёт нельзя — его там нет.** Небокрыл — первый настоящий летун мода.
Нужно написать локомоцию с нуля. Рекомендуемый путь:

1. Наследовать `FlyingMob` (даёт `FlyingMoveControl` и `PathNavigation` для воздуха) либо
   задать вручную `new FlyingMoveControl(this, 20, true)` и `new FlyingPathNavigation(this, level)`.
2. **Не** вызывать `setNoGravity(true)` вслепую — у `FlyingMob` вертикальная составляющая
   управляется контроллером; двойное управление даст дрожание.
3. Цели: барражирование по кругу над территорией Улья, выбор цели, пикирование, перехват.
   Атрибут `Attributes.FLYING_SPEED` в моде сейчас не используется — добавь его в `createAttributes()`.
4. Проверь, что моб не тонет в блоках при пикировании: `fly_dive` наклоняет корпус на 52°,
   но хитбокс остаётся осевым — навигация должна учитывать габарит, а не визуальный наклон.

### Сопоставление состояний и клипов

| Состояние ИИ | Клип | Переход |
|---|---|---|
| Барражирование / крейсерский полёт | `fly_glide` | по умолчанию |
| Пикирование на цель | `fly_dive` | когда цель ниже и в радиусе атаки |
| Перехват гарпуном | `tail_harpoon_strike` | по достижении дистанции удара, one-shot |
| Смерть | `death` | однократно, держать финальный кадр |

---

## 6. Java: анимационные контроллеры

**Идиом репозитория** — `entity/FleshAmalgamEntity.java:628–663`: один контроллер локомоции
через `state.setAndContinue(...)`, одноразовые клипы отдельными контроллерами
`state -> PlayState.STOP` + `.triggerableAnim(...)`. Простейший образец на один клип —
`entity/HiveSentinelEntity.java:91–94`. Ключи — **дословно из §2**.

```java
private static final RawAnimation GLIDE  = RawAnimation.begin().thenLoop("animation.carnis_skystalker.fly_glide");
private static final RawAnimation DIVE   = RawAnimation.begin().thenLoop("animation.carnis_skystalker.fly_dive");
private static final RawAnimation STRIKE = RawAnimation.begin().thenPlay("animation.carnis_skystalker.tail_harpoon_strike");
private static final RawAnimation DEATH  = RawAnimation.begin().thenPlayAndHold("animation.carnis_skystalker.death");

@Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
    controllers.add(
            new AnimationController<>(this, "flight_controller", 5,
                    state -> state.setAndContinue(isDiving() ? DIVE : GLIDE)),
            new AnimationController<>(this, "strike_controller", 2,
                    state -> PlayState.STOP).triggerableAnim("strike", STRIKE),
            new AnimationController<>(this, "damage_controller", 0,
                    state -> PlayState.STOP).triggerableAnim("death", DEATH)
    );
}
```

- `isDiving()` — твой флаг из ИИ (§5). Смешивание 5 тиков сглаживает парение↔пикирование;
  внутри клипов переходы уже сглажены ключами на сетке 20 fps.
- Удар: `triggerAnim("strike_controller", "strike")`. Смерть: `triggerAnim("damage_controller", "death")`.
- `thenPlayAndHold` держит финальный кадр схлопывания — прецедент в репо:
  `block/entity/PustuleClusterBlockEntity.java:21`. Амальгама использует `thenPlay`
  (`FleshAmalgamEntity.java:57`); для Небокрыла hold предпочтительнее, чтобы поза не отскакивала.
- `PlayState` импортируется из `software.bernie.geckolib.core.object.PlayState`
  (как в `FleshAmalgamEntity.java:49`).

**Что уже сделано в ассете и повторять не надо:** лаг терминальной фаланги 0.2 с,
волна хвоста с фазовым сдвигом по сегментам, посегментная гибкость полотна
(корень на плече, середина на локте, конец на кисти), крутка по хорде.
Петли замкнуты покадрово — стыка не будет.

---

## 7. Java: атрибуты

`event/ModEntityEvents.java`, метод `onCreateEntityAttributes` — образец на строке 32.

```java
event.put(ModEntities.SKYSTALKER.get(),
        com.carnis.mod.entity.CarnisSkystalkerEntity.createAttributes().build());
```

В классе сущности — по образцу `HiveSentinelEntity.createAttributes()` (стр. 40), но **без**
`MOVEMENT_SPEED = 0.0` (это признак стационарной турели):

```java
public static AttributeSupplier.Builder createAttributes() {
    return Monster.createMonsterAttributes()
            .add(Attributes.MAX_HEALTH, 40.0D)
            .add(Attributes.ARMOR, 4.0D)
            .add(Attributes.ATTACK_DAMAGE, 7.0D)
            .add(Attributes.MOVEMENT_SPEED, 0.3D)
            .add(Attributes.FLYING_SPEED, 0.6D)
            .add(Attributes.FOLLOW_RANGE, 48.0D);
}
```

Числа — стартовая рекомендация под «апофического хищника», баланс за Директором.

---

## 8. Что ассетом НЕ решается — нужен рендер-хук

1. **Затухание эмиссива в `death`** (ТЗ §3.4). Анимацией GeckoLib яркость glowmask не гасится.
   Геометрическое схлопывание крыльев и штопор сданы; затухание требует множителя яркости
   в `OptionalGlowLayer` (или отдельного слоя) на последних **0.6 с** клипа `death`
   (то есть с 0.9 по 1.5 с). Ассет к этому готов, размечать заново нечего.
2. **Настоящая полупрозрачность мембран.** ТЗ просит «полупрозрачный эффект капиллярной сетки» —
   эффект достигнут цветом (подсветка изнутри + явные жилки), альфа диффуза строго 0/255.
   Если нужна реальная translucency — переопредели `getRenderType` на
   `RenderType.entityTranslucent(getTextureResource(e))`. Это решение Интегратора;
   текстура к переключению готова, но учти сортировку прозрачных граней у широких полотен.

---

## 9. Яйцо спавна, креатив-таб, локализация

- **Яйцо:** `init/ModItems.java`, образец `HIVE_SENTINEL_SPAWN_EGG` на строке 39 —
  `ForgeSpawnEggItem(ModEntities.SKYSTALKER, <фон>, <пятна>, new Item.Properties())`.
  Подсказка по цвету: фон в тон плоти, пятна циан `0x00FFFF` — совпадёт со свечением моба.
- **Креатив-таб:** `init/ModCreativeTabs.java`, добавь `output.accept(...)` рядом с остальными.
- **Локализация:** каталога `assets/carnis/lang/` в 3.7.3 **нет вообще** — ключ
  `entity.carnis.carnis_skystalker` пока негде переводить. Если заводишь lang-файлы,
  это отдельная задача, не блокер этой сдачи.
- **Спавн в биоме:** `SpawnPlacements` в моде не используется. Для летающего моба нужен
  спавн в воздухе (`MobSpawnTypes`/heightmap не подойдёт напрямую) — ставь вопрос Директору,
  если естественный спавн требуется в этой итерации.

---

## 10. Проверка после интеграции

### Гейты Художника (можешь перепрогнать, все Exit 0 на момент сдачи)

```bash
.venv/bin/python 02-reviewer/tools/geo_pairs_d5.py 04-artist/models/carnis_skystalker.geo.json
.venv/bin/python 04-artist/tools/near_coplanar_audit.py 04-artist/models/carnis_skystalker.geo.json
.venv/bin/python 04-artist/tools/skystalker_validate.py
.venv/bin/python 04-artist/tools/viewer_pose_check.py carnis_skystalker
node 04-artist/tools/viewer_smoke_test.mjs carnis_skystalker /tmp/vtest/node_modules
```

| Гейт | Ожидание |
|---|---|
| `geo_pairs_d5` | ПРИЁМКА — 0 видимых пар, 0 мёртвых кубов |
| `near_coplanar_audit` | РИСКОВ Z-FIGHTING НЕТ (порог 0.02) |
| `skystalker_validate` | СХОДИТСЯ — геометрия, UV, текстуры, анимации, лаг фаланги, парящие |
| `viewer_pose_check` | ВИТРИНА СОВПАДАЕТ С РЕНДЕРЕРОМ |
| `viewer_smoke_test` | ВИТРИНА ЖИВА |

Палитровые (`shade_density`, `alpha_audit`, `creature_shade_audit`) гоняй по **диффуз-онли** ZIP:
оба первых считают `_e.png` диффузом, и монокромная маска закономерно превышает порог ≤35 %.

### Глазная приёмка в игре

1. **Парение:** взмах редкий и мощный, терминальная фаланга заметно запаздывает;
   полотно изгибается по размаху, а не поворачивается плоской доской.
2. **Пикирование:** корпус носом вниз, крылья стреловидной дельтой, хвост в линию.
3. **Хлыст:** гарпун уходит через спину вперёд (в ассете накопленный поворот 231°).
4. **Гибель:** крылья схлопываются, корпус штопорит вниз, финальный кадр держится.
5. **Свечение в темноте:** циановые термоямки на морде, поры вдоль гребня, желоб гарпуна.
   Если не светится — не подключён `OptionalGlowLayer` (§4).
6. **Крыло у корня:** полотно врастает в корпус через мясной наплыв, стыка «в упор» нет;
   мерцания граней нет (ред. 2 закрыла 30 почти-компланарных пар).

Эталон — `previews/skystalker_flight_poses.png` и `previews/skystalker_wing_fix.png`.

---

## 11. Флаги: два валидатора из ТЗ неприменимы

Не считай их Exit-коды приёмкой Небокрыла.

1. **`tools/glow_check.py`** — ростер жёстко зашит на `infected_creeper/skeleton/spider/zombie`
   и их маски; Небокрыла не проверяет вовсе. Дополнительно требует Р-3 `(255,92,57)`, что
   противоречит решению Директора о циане. Палитра свечения проверена независимо:
   единственный цвет `(0,255,255)`, посторонних 0.
2. **`04-artist/generators/check_entities_tz3_rev31.py`** — читает только
   `deliverables/tz3_phase_3_1_rev31/{b017,b018,b019}`. Его **Exit 0 — ложный проход** для этой
   сдачи. Реальные проверки воспроизведены в `04-artist/tools/skystalker_validate.py`
   (сетка 20 fps, замыкание петель, per-face UV, бюджет кубов, монокромная маска, парящие).

Accept-скрипты Ревизора **не редактировать** — конфликты флагать Директору.

---

## 12. Чек-лист сдачи Интегратора

- [ ] Пять ресурсов распакованы поверх корня мода, SHA сверен (§0)
- [ ] Решение по именам принято: оставить `carnis_skystalker` или привести к конвенции jar (§2)
- [ ] Ключи анимаций в Java совпадают с JSON дословно (§2, §6)
- [ ] Сущность зарегистрирована, хитбокс подобран (§3)
- [ ] `GeoModel` + рендерер, `OptionalGlowLayer` подключён (§4)
- [ ] Рендерер зарегистрирован в `ClientModEvents` (§4)
- [ ] Полётная локомоция написана с нуля — образца в моде нет (§5)
- [ ] Четыре состояния ИИ сопоставлены клипам, удар триггерится (§5, §6)
- [ ] Атрибуты зарегистрированы, `MOVEMENT_SPEED` не обнулён, `FLYING_SPEED` добавлен (§7)
- [ ] Вопрос об эмиссив-затухании в `death` решён или поставлен Директору (§8)
- [ ] Вопрос о translucency мембран решён (§8)
- [ ] Яйцо спавна и креатив-таб (§9)
- [ ] Гейты прогнаны, глазная приёмка пройдена (§10)
- [ ] Отчёт в `00-board/reports/`

**Вопросы и блокеры — Директору, не догадками.**

---

## 13. Прочие сдачи Художника (контекст, не переделывать)

Если нужен общий контекст по ассетам: `00-board/prompts/integrator_artist_handoff_2026-11-30.md`
(блоки Плоти ред. 3 + пакет частиц), `integrator_artist_handoff_2026-11-29.md` (нексус, броня,
амальгама), `integrator_handoff_7pairs_fleshborn_infection.md` (пары мобов, инфекция).
Эта сдача их не пересекает: Небокрыла в тех пакетах нет.
