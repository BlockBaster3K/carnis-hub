# ПРОМПТ ИНТЕГРАТОРУ — заглушки 4.11.0 → качественные модели (ФИНАЛ, ревизия 3)

Ты — Интегратор мода Carnis (MC 1.20.1, Forge 47.1.0+, GeckoLib обязателен). Художник доработал
**3 блока-заглушки** (скоуп Директора). Подход: готовые текстуры мода + минимальные правки.
Влей пакет. Единственная Java-правка — cutout для паутины.

## §0. Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`. Ветка Художника: `arena/cd54bfab-carnis-hub`.
* Пакет: `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF/` и `.zip`.
* ZIP: **907 978 B**, SHA256 `0866b839c83e37847216c41ab69c16648974b9354a542398fba3999d1cdc76c1`, 23 файла.
* Генератор: `04-artist/generators/placeholder_blocks_411.py`. Отчёт: `00-board/reports/artist_placeholder_blocks_4.11.0.md`.

## §1. Откуда → куда + git

```bash
git fetch origin
H=04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF
DST=01-coder/<проект-4.11.0>/src/main/resources/assets/carnis   # уточни путь проекта
cp $H/src/main/resources/assets/carnis/models/block/*.json   $DST/models/block/
cp $H/src/main/resources/assets/carnis/textures/block/*.png  $DST/textures/block/
```
Сверь целостность: `cd $H && sha256sum -c SHA256SUMS.txt` → 22/22 OK.

## §2. Состав

* `models/block/` — 3 JSON: `acid_flesh` (cube_all), `carnis_web` (parent minecraft:block/cross),
  `abyssal_maw` (объёмная, 29 el).
* `textures/block/` — 4 PNG 128×128, alpha {0,255}: `acid_flesh`, `carnis_web`, `abyssal_maw`, `abyssal_maw_teeth`.
* `generators/`, `previews/` (7), `viewer/` (live 3D), `README_INTEGRATOR.md`, `WIRING_PATCH.md`, `SHA256SUMS.txt`.

## §3. Поблочная проводка

* **acid_flesh** — cube_all. Текстура = живая плоть мода (`living_flesh_0`) + кислотные точки.
  Замени модель+текстуру. Java не нужна.
* **carnis_web** — `parent minecraft:block/cross` (ванильная паутина), заражённая alpha-текстура.
  **Добавь cutout render layer** в `ClientModEvents#onClientSetup` → `event.enqueueWork(() -> {…})`
  (строки ~140–160, рядом с EYE_RELAY/FLESH_VEINS):
  ```java
  net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
          com.carnis.mod.init.ModBlocks.CARNIS_WEB.get(), net.minecraft.client.renderer.RenderType.cutout());
  ```
  Коллизия/поведение ловушки (`Properties.copy(COBWEB)`, `entityInside`, 8 с) не менять.
* **abyssal_maw** — геометрия желудочного бассейна + зубы. `StomachPoolRenderer` (BER кислоты)
  уже зарегистрирован — кислота видна в полости 2..14. `COLLISION_SHAPE`/`RenderShape.MODEL` не менять.

## §4. Что НЕ трогать

* **`nerve_dome_shell`, `nerve_dome_core`** — заглушки оставлены как есть (Директор).
* `stomach_pool` — не меняется (пасть лишь берёт его за основу).
* GeckoLib-гео/атласы/анимации; Java-классы (кроме cutout-строки).
* `fleshborn`, `skystalker` (директива).

## §5. Чек-лист приёмки

- [ ] `sha256sum -c SHA256SUMS.txt` → 22/22.
- [ ] 3 модели + 4 текстуры на месте; cutout-строка для CARNIS_WEB добавлена.
- [ ] acid_flesh — живая плоть мода + кислотные точки (без стекания).
- [ ] carnis_web — обычная паутина (cross), заражённая (плоть + циан), без чёрных граней.
- [ ] abyssal_maw — желудочный бассейн + зубы + кислота; BER виден, коллизия прежняя.
- [ ] nerve_dome_shell/core — без изменений.
- [ ] Циан только #00FFFF; альфа {0,255}; все 128².
- [ ] Live-вьюер пакета (`python3 -m http.server` из корня → `/viewer/`) показывает 3 блока.

## §6. Сопроводительные документы

* `WIRING_PATCH.md`, `README_INTEGRATOR.md` (в пакете).
* `00-board/reports/artist_placeholder_blocks_4.11.0.md` — отчёт.
* Превью `previews/placeholder_411_*_before_after.png` — визуальная приёмка.
