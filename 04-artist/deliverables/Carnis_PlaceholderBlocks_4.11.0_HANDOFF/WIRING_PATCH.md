# WIRING_PATCH — заглушки 4.11.0 → качественные модели (финальный скоуп, ревизия 5)

Пакет: `Carnis_PlaceholderBlocks_4.11.0_HANDOFF` · MC 1.20.1 · Forge 47.1.0+ · GeckoLib обязателен.
**Скоуп — 3 блока:** `acid_flesh`, `carnis_web`, `abyssal_maw`.
Подход (Директор): ГОТОВЫЕ текстуры (мода/ваниль) + минимальные правки.

## 0. Главное

* **acid_flesh** — готовая живая плоть мода (`living_flesh_0`, HD128) + кислотные точки поверх.
  Геометрия cube_all не меняется. Java не нужна.
* **carnis_web** — **самая обычная паутина Minecraft**: готовая ванильная `cobweb.png` **16×16**
  (`parent minecraft:block/cross`) + **частичная** перекраска (заражение с одного края, белые
  нетронутые нити видны) + 3 циан-узла `#00FFFF`. **Нужна 1 строка Java — cutout** (§3).
* **abyssal_maw** — за основу **Желудочный бассейн**: готовая текстура `stomach_pool_0` **16×16** +
  минимальные правки (немного кислоты) + **клыки** из слоновой кости (`porous_bone` 16×16) по краю.
  **Z-fighting исправлен** (§2). BER кислоты уже проводим.
* **nerve_dome_shell / nerve_dome_core — НЕ ТРОГАТЬ** (Директор: заглушки выглядят хорошо).

## 1. Карта «откуда → куда»

| Файл пакета | Куда | Действие |
|---|---|---|
| `models/block/{acid_flesh,carnis_web,abyssal_maw}.json` | `models/block/` | заменить |
| `textures/block/{acid_flesh,carnis_web,abyssal_maw,abyssal_maw_teeth}.png` | `textures/block/` | заменить/добавить |

## 2. Поблочные пояснения

* **acid_flesh** — cube_all, HD128. Текстура = `living_flesh_0` + ~35 кислотных точек-пустул
  (жёлто-зелёные, без стекания). Просто «кислотная плоть».
* **carnis_web** — `parent minecraft:block/cross` (ванильная паутина, две диагональные плоскости).
  Текстура `carnis_web.png` **16×16** = ванильная `cobweb.png`, частично перекрашенная: заражённые
  нити flesh-красные, противоположный край остаётся **белым**, 3 циан-узла. Alpha {0,255}.
  Временная ловушка (8 с), `Properties.copy(COBWEB)` уже `noCollission`, `entityInside` замедляет — не трогать.
* **abyssal_maw** — геометрия `stomach_pool` (дно 0..3 + 4 стены 2px, полость 2..14) + **12 клыков**
  (3 на сторону, равномерно 4/8/12, свисают с края вниз-внутрь, острое сужение, 41 el).
  Текстура `abyssal_maw.png` **16×16** = готовая `stomach_pool_0` + несколько мелких кислотных пятен.
  Зубы — `abyssal_maw_teeth.png` **16×16** (кость из `porous_bone_block`, осветлённая до слоновой кости).
  **Z-fighting:** основание каждого клыка смещено внутрь (+0.2) и вверх (+0.2), чтобы ни одна грань
  не была компланарна наружной/внутренней/верхней грани стены. Гейт `coplanar_conflicts` = 0 пар.
  Кислота `StomachPoolRenderer` (quad y≈0.65, inset 0.126–0.874) видна в полости.
  `COLLISION_SHAPE` (bottom 0.25) / `RenderShape.MODEL` не менять.

## 3. Единственная Java-правка (carnis_web cutout)

Паутина использует alpha-текстуру (cross), поэтому нужен **cutout** render layer.
Точный якорь: `com.carnis.mod.client.ClientModEvents#onClientSetup` → `event.enqueueWork(() -> { … })`
(строки ~140–160, там уже регистрируются `EYE_RELAY`/`FLESH_VEINS`/`SPORE_MEMBRANE_LEAVES` как cutout).
Добавить рядом:

```java
net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
        com.carnis.mod.init.ModBlocks.CARNIS_WEB.get(), net.minecraft.client.renderer.RenderType.cutout());
```

Без этого alpha-пиксели паутины будут чёрными. Это единственная Java-правка пакета.

## 4. Что НЕ трогать

* `nerve_dome_shell`, `nerve_dome_core` — заглушки оставлены как есть (Директор).
* GeckoLib-гео/атласы/анимации; Java-классы блоков/BE/рендереров (кроме cutout-строки выше).
* `fleshborn`, `skystalker` (директива).
* `stomach_pool` — не меняется (пасть лишь берёт его текстуру/геометрию за основу).

## 5. Чек-лист приёмки

- [ ] 3 модели + 4 текстуры скопированы; cutout-строка для CARNIS_WEB добавлена.
- [ ] acid_flesh — живая плоть мода + кислотные точки (без стекания), HD128.
- [ ] carnis_web — ванильная паутина 16×16 (cross), частичная перекраска, белые участки видны, без чёрных граней.
- [ ] abyssal_maw — желудочный бассейн (16×16) + клыки + немного кислоты; **без z-fighting**; кислота BER видна, коллизия прежняя.
- [ ] nerve_dome_shell/core — без изменений.
- [ ] Циан только #00FFFF; альфа {0,255}; acid_flesh 128², web/maw/teeth 16².
- [ ] Live-вьюер пакета (`python3 -m http.server` из корня → `/viewer/`) показывает 3 блока.
