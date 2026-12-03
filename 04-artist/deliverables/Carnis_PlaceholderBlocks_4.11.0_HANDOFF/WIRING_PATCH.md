# WIRING_PATCH — заглушки 4.11.0 → качественные модели (финальный скоуп, ревизия 3)

Пакет: `Carnis_PlaceholderBlocks_4.11.0_HANDOFF` · MC 1.20.1 · Forge 47.1.0+ · GeckoLib обязателен.
**Скоуп — 3 блока:** `acid_flesh`, `carnis_web`, `abyssal_maw`.
Подход (Директор): берём ГОТОВЫЕ качественные текстуры мода и минимально правим.

## 0. Главное

* **acid_flesh** — готовая живая плоть мода (`living_flesh_0`, HD128) + кислотные точки поверх.
  Геометрия cube_all не меняется. Java не нужна.
* **carnis_web** — **самая обычная паутина Minecraft** (`parent minecraft:block/cross`) +
  перерисованная заражённая текстура (flesh-нити + циан-узлы, alpha). **Нужна 1 строка Java —
  cutout render layer** (§3). Коллизия/поведение ловушки не меняются.
* **abyssal_maw** — за основу **Желудочный бассейн** (`stomach_pool`: пит пол+стены, полость 2..14),
  улучшен зубами по краю + текстуры чуть изменены + немного кислоты. BER кислоты уже проводим.
* **nerve_dome_shell / nerve_dome_core — НЕ ТРОГАТЬ** (Директор: заглушки выглядят хорошо).

## 1. Карта «откуда → куда»

| Файл пакета | Куда | Действие |
|---|---|---|
| `models/block/{acid_flesh,carnis_web,abyssal_maw}.json` | `models/block/` | заменить |
| `textures/block/{acid_flesh,carnis_web,abyssal_maw,abyssal_maw_teeth}.png` | `textures/block/` | заменить/добавить |

## 2. Поблочные пояснения

* **acid_flesh** — cube_all. Текстура = `living_flesh_0` (HD живая плоть мода) + ~35 кислотных
  точек-пустул (жёлто-зелёные, без стекания). Просто «кислотная плоть».
* **carnis_web** — `parent minecraft:block/cross` (ванильная паутина, две диагональные плоскости).
  Текстура `carnis_web.png` — заражённая паутина: flesh-нити (blood-рампа) + циан-узлы заражения,
  alpha {0,255}. Временная ловушка (8 с), `Properties.copy(COBWEB)` уже `noCollission`,
  `entityInside` замедляет — не трогать.
* **abyssal_maw** — геометрия `stomach_pool` (дно 0..3 + 4 стены 2px, полость 2..14) + 8 клыков
  по верхнему краю (3 ступени, разная длина, 29 el). Текстура `abyssal_maw.png` — бурная
  пищеварительная плоть (bile, как желудочный бассейн) + зелёные кислотные пятна; зубы —
  `abyssal_maw_teeth.png` (кость). Кислота `StomachPoolRenderer` (quad y≈0.65, inset 0.126–0.874)
  видна в полости. `COLLISION_SHAPE` (bottom 0.25) / `RenderShape.MODEL` не менять.

## 3. Единственная Java-правка (carnis_web cutout)

Паутина теперь использует alpha-текстуру (cross), поэтому нужен **cutout** render layer.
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
* `stomach_pool` — не меняется (пасть лишь берёт его за основу).

## 5. Чек-лист приёмки

- [ ] 3 модели + 4 текстуры скопированы; cutout-строка для CARNIS_WEB добавлена.
- [ ] acid_flesh — живая плоть мода + кислотные точки (без стекания).
- [ ] carnis_web — обычная паутина (cross), заражённая (плоть + циан), без чёрных граней.
- [ ] abyssal_maw — желудочный бассейн + зубы + кислота; кислота BER видна, коллизия прежняя.
- [ ] nerve_dome_shell/core — без изменений.
- [ ] Циан только #00FFFF; альфа {0,255}; все 128².
- [ ] Live-вьюер пакета (`python3 -m http.server` из корня → `/viewer/`) показывает 3 блока.
