# WIRING_PATCH — объединённый пакет 6 блоков (зона Интегратора/Coder)

База: Carnis **4.11.0** (MC 1.20.1, Forge 47.1.0+, GeckoLib). Artist-ассеты готовы и лежат в дереве пакета.
Ниже — подключение в Java для каждого блока. Часть А — редизайн (GeckoLib), Часть Б — заглушки (vanilla).

---

# ЧАСТЬ А — редизайн (GeckoLib)

## А1. `pustule_cluster` — DROP-IN, Java не менять
- Identifier сохранён: `geometry.carnis.pustule_cluster`.
- Ключи анимаций сохранены: `animation.pustule_cluster.{idle,pulse,burst}`.
- Контроллер `"pustules"` в `PustuleClusterBlockEntity` уже выбирает idle/pulse/burst по `AGE`/`BURST`.
- Новые кости `pustule_1..8` анимируются внутри тех же клипов. **Просто заменить** geo/tex/glowmask/anim.

## А2. `neural_moss` — добавить контроллер (блок уже GeckoLib)
- Identifier: `geometry.carnis.nerve_moss`. Файлы: `geo/block/neural_moss.geo.json`,
  `animations/block/neural_moss.animation.json`, `textures/block/neural_moss.png` (+glowmask/_e).
- `NeuralMossBlockEntity` уже `GeoBlockEntity`, рендерер зарегистрирован, но контроллер пуст → анимации не играют.

```java
// NeuralMossBlockEntity.java
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;

private static final RawAnimation IDLE  = RawAnimation.begin().thenLoop("animation.nerve_moss.idle");
private static final RawAnimation PULSE = RawAnimation.begin().thenLoop("animation.nerve_moss.pulse");

@Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
    controllers.add(new AnimationController<>(this, "moss", 0, a -> a.setAndContinue(IDLE)));
    // опционально PULSE по состоянию/сигналу Улья
}
```

## А3. `sinew_spikes` — конвертация ванильного блока в GeckoLib (NEW)
Сейчас `SinewSpikesBlock extends Block` (ванильная JSON-модель, без анимации). Artist сделал GeckoLib
`geometry.carnis.sinew_spikes` (~43 куба) + `animation.sinew_spikes.{idle,thrust}`. Перевести на GeckoLib
по образцу `thorn_whip`:

1. `SinewSpikesBlock extends BaseEntityBlock`; `newBlockEntity(...)` → `SinewSpikesBlockEntity`;
   `getRenderShape(...) → INVISIBLE`. **Сохранить** механику урона `stepOn`/`entityInside`/`hurtAtFeet`
   (NEXT_HIT, HIT_DAMAGE=2.0, кулдаун 10 тиков, исключение hive/ботинки/резерв пищеварения) и `canSurvive`/`updateShape`.
2. `SinewSpikesBlockEntity extends BlockEntity implements GeoBlockEntity` (образец `PustuleClusterBlockEntity`):
   ```java
   private static final RawAnimation IDLE   = RawAnimation.begin().thenLoop("animation.sinew_spikes.idle");
   private static final RawAnimation THRUST = RawAnimation.begin().thenPlay("animation.sinew_spikes.thrust");
   controllers.add(new AnimationController<>(this, "spikes", 0, a -> a.setAndContinue(IDLE)));
   controllers.add(new AnimationController<>(this, "thrust", 0, a -> PlayState.STOP).triggerableAnim("thrust", THRUST));
   ```
   В `hurtAtFeet` при успешном уроне дёргать `triggerAnim("thrust","thrust")` (сервер → клиент). Либо только idle.
3. `SinewSpikesModel extends DefaultedBlockGeoModel<SinewSpikesBlockEntity>`, базовое имя
   `new ResourceLocation(CarnisMod.MOD_ID, "sinew_spikes")` (образец `NeuralMossModel`). RenderType cutout/transparent.
4. `SinewSpikesRenderer extends GeoBlockRenderer<SinewSpikesBlockEntity>` (образец `NeuralMossRenderer`) + `OptionalGlowLayer`.
5. Регистрация: `ModBlockEntities.SINEW_SPIKES`; в `ClientModEvents.registerBlockEntityRenderers` →
   `event.registerBlockEntityRenderer(ModBlockEntities.SINEW_SPIKES.get(), SinewSpikesRenderer::new)`.
6. `blockstates/sinew_spikes.json` и `models/block/sinew_spikes.json` → builtin/entity-рендер; particle-текстура
   `carnis:block/sinew_spikes` остаётся. Loot/recipes не менять.
7. Коллизия: `getCollisionShape → empty` (как сейчас); `getShape` — под новую форму или `Shapes.block()`.

> Без конвертации шипы останутся ванильными (статичными). Это зона Интегратора/Coder.

---

# ЧАСТЬ Б — заглушки (vanilla)

## Б1. `acid_flesh` — DROP-IN, Java не менять
- `parent minecraft:block/cube_all`, HD128. Текстура = `living_flesh_0` (живая плоть мода) + кислотные точки.
- Просто заменить `models/block/acid_flesh.json` + `textures/block/acid_flesh.png`.

## Б2. `carnis_web` — DROP-IN + 1 строка Java (cutout)
- `parent minecraft:block/cross` (ванильная паутина 16×16), частично перекрашенная alpha-текстура
  (белые нетронутые нити видны, 3 циан-узла). Заменить модель+текстуру.
- **Cutout render layer** (иначе alpha-пиксели чёрные). Якорь:
  `com.carnis.mod.client.ClientModEvents#onClientSetup` → `event.enqueueWork(() -> { … })`
  (строки ~140–160, рядом с EYE_RELAY/FLESH_VEINS/SPORE_MEMBRANE_LEAVES):
  ```java
  net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
          com.carnis.mod.init.ModBlocks.CARNIS_WEB.get(), net.minecraft.client.renderer.RenderType.cutout());
  ```
- Коллизия/поведение ловушки (`Properties.copy(COBWEB)`, `entityInside`, 8 с) не менять.

## Б3. `abyssal_maw` — DROP-IN, Java не менять (BER уже проводим)
- Геометрия `stomach_pool` (дно 0..3 + 4 стены 2px, полость 2..14) + 12 клыков (41 el).
  Текстура `abyssal_maw.png` 16×16 = `stomach_pool_0` + немного кислоты; зубы `abyssal_maw_teeth.png` 16×16.
- **Z-fighting исправлен:** основания клыков смещены внутрь/вверх (+0.2), грани не компланарны стене
  (гейт `coplanar_conflicts` = 0).
- Кислота `StomachPoolRenderer` (quad y≈0.65, inset 0.126–0.874) уже зарегистрирована — видна в полости.
  `COLLISION_SHAPE` (bottom 0.25) / `RenderShape.MODEL` не менять.

---

# Общее

- Гео/текстуры/анимации/модели — из дерева пакета `src/main/resources/assets/carnis/`.
- Циан-свечение редизайна читается через `OptionalGlowLayer` (`*_glowmask.png`); `*_e.png` — алиас.
- Альфа {0,255}; редизайн HD128²; заглушки acid_flesh 128² / web/maw/teeth 16²; z-fighting = 0.
- **Единственные Java-правки:** moss-контроллер (А2), spikes-конвертация (А3), web-cutout (Б2).
  Остальное — drop-in. Инструменты Ревизора не редактировать.

## Что НЕ трогать

`nerve_dome_shell`, `nerve_dome_core`, `stomach_pool`; `fleshborn`, `skystalker`; гео/атласы/анимации вне пакета.
