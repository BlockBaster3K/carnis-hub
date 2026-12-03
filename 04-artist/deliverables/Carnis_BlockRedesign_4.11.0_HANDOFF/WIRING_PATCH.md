# WIRING_PATCH — подключение редизайна 3 блоков (зона Интегратора/Coder)

База: Carnis **4.11.0**. Artist-ассеты (geo/tex/glowmask/anim) готовы и лежат в дереве пакета.
Ниже — что нужно подключить в Java для каждого блока.

---

## 1. `pustule_cluster` — DROP-IN, Java не менять
- Identifier сохранён: `geometry.carnis.pustule_cluster`.
- Ключи анимаций сохранены: `animation.pustule_cluster.{idle,pulse,burst}`.
- Контроллер `"pustules"` в `PustuleClusterBlockEntity` уже выбирает idle/pulse/burst по `AGE`/`BURST`.
- Новые кости `pustule_1..8` анимируются внутри тех же клипов. **Просто заменить** geo/tex/glowmask/anim файлы. Рендерер/регистрация не меняются.

## 2. `neural_moss` — добавить контроллер (блок уже GeckoLib)
- Identifier сохранён: `geometry.carnis.nerve_moss`. Файлы: `geo/block/neural_moss.geo.json`, `animations/block/neural_moss.animation.json`, `textures/block/neural_moss.png` (+glowmask).
- `NeuralMossBlockEntity` уже `GeoBlockEntity`, рендерер `NeuralMossRenderer` зарегистрирован. **Сейчас контроллер пуст** (`registerControllers(...) { }`) → анимации не играют.
- Добавить контроллер, играющий `idle` (loop). Новые клипы: `animation.nerve_moss.idle` (3.0 s, бегущая волна по жилам/почкам), `animation.nerve_moss.pulse` (1.2 s, сигнал-вспышка почек).

```java
// NeuralMossBlockEntity.java
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;

private static final RawAnimation IDLE  = RawAnimation.begin().thenLoop("animation.nerve_moss.idle");
private static final RawAnimation PULSE = RawAnimation.begin().thenLoop("animation.nerve_moss.pulse");

@Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
    controllers.add(new AnimationController<>(this, "moss", 0, a -> a.setAndContinue(IDLE)));
    // опционально: PULSE по состоянию/сигналу Улья (если появится блок-стейт/триггер)
}
```
> Если нужен только idle — достаточно первой строки контроллера. PULSE оставлен на усмотрение Интегратора (например, при тревоге Улья).

## 3. `sinew_spikes` — конвертация ванильного блока в GeckoLib (NEW)
Сейчас `SinewSpikesBlock extends Block` (ванильная JSON-модель, без анимации). Artist сделал GeckoLib-модель `geometry.carnis.sinew_spikes` (~40 кубов) + анимации `animation.sinew_spikes.{idle,thrust}`. Чтобы она играла, блок нужно перевести на GeckoLib по образцу `thorn_whip`:

**Чек-лист (шаблон — `ThornWhipBlock` / `ThornWhipBlockEntity` / `BarbedWhipGeoModel` / рендерер):**
1. `SinewSpikesBlock extends BaseEntityBlock` (вместо `Block`); добавить `newBlockEntity(...)` → `SinewSpikesBlockEntity`, `getRenderShape(...) → INVISIBLE`. **Сохранить** механику урона `stepOn`/`entityInside`/`hurtAtFeet` (NEXT_HIT, HIT_DAMAGE=2.0, кулдаун 10 тиков, исключение hive/ботинки/резерв пищеварения) и `canSurvive`/`updateShape`.
2. Новый `SinewSpikesBlockEntity extends BlockEntity implements GeoBlockEntity` (образец `PustuleClusterBlockEntity`):
   ```java
   private static final RawAnimation IDLE   = RawAnimation.begin().thenLoop("animation.sinew_spikes.idle");
   private static final RawAnimation THRUST = RawAnimation.begin().thenPlay("animation.sinew_spikes.thrust");
   // контроллер "spikes": idle по умолчанию; thrust — триггер при срабатывании урона
   controllers.add(new AnimationController<>(this, "spikes", 0, a -> a.setAndContinue(IDLE)));
   controllers.add(new AnimationController<>(this, "thrust", 0, a -> PlayState.STOP)
       .triggerableAnim("thrust", THRUST));
   ```
   В `hurtAtFeet` при успешном уроне дёргать триггер: `triggerAnim("thrust", "thrust")` (через блок-сущность на сервере → клиент). Либо проще: только idle, а thrust оставить опциональным.
3. `SinewSpikesModel extends DefaultedBlockGeoModel<SinewSpikesBlockEntity>` с базовым именем `new ResourceLocation(CarnisMod.MOD_ID, "sinew_spikes")` (образец `NeuralMossModel`). RenderType — cutout/transparent как у moss.
4. `SinewSpikesRenderer extends GeoBlockRenderer<SinewSpikesBlockEntity>` (образец `NeuralMossRenderer`), с `OptionalGlowLayer` для циан-glowmask.
5. Регистрация: `ModBlockEntities.SINEW_SPIKES` (`BlockEntityType.Builder.of(SinewSpikesBlockEntity::new, ModBlocks.SINEW_SPIKES.get())`); в `ClientModEvents.registerBlockEntityRenderers` → `event.registerBlockEntityRenderer(ModBlockEntities.SINEW_SPIKES.get(), SinewSpikesRenderer::new)`.
6. `blockstates/sinew_spikes.json` и `models/block/sinew_spikes.json`: перевести на builtin/entity-рендер (ванильная модель больше не нужна; particle-текстура `carnis:block/sinew_spikes` остаётся для частиц). Loot/recipes не менять.
7. Коллизия: `getCollisionShape → empty` (как сейчас), `getShape` — под новую форму (основание + шипы) или оставить `Shapes.block()` для простоты (урон по AABB feet сохраняется).

> Это полная конвертация блока — зона Интегратора/Coder. Artist-ассеты готовы; без конвертации шипы останутся ванильными (статичными). Если Директор решит оставить шипы ванильными — можно использовать только новую текстуру/гео как ванильную модель, но тогда анимации не будет.

---

## Общее
- Гео/текстуры/анимации — из дерева пакета `src/main/resources/assets/carnis/`.
- Циан-свечение читается через `OptionalGlowLayer` (`*_glowmask.png`); `*_e.png` — алиас.
- Альфа {0,255}, Д5 пройден (0 видимых пар, 0 мёртвых кубов), loop замкнут.
- Инструменты Ревизора не редактировать.
