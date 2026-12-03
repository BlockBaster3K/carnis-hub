# ПРОМПТ ИНТЕГРАТОРУ — заглушки 4.11.0 → качественные модели (ФИНАЛ, ревизия 5)

Ты — Интегратор мода Carnis (MC 1.20.1, Forge 47.1.0+, GeckoLib обязателен). Художник доработал
**3 блока-заглушки** (скоуп Директора). Подход: готовые текстуры (мода/ваниль) + минимальные правки.
Влей пакет. Единственная Java-правка — cutout для паутины.

## §0. Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`. Ветка Художника: `arena/cd54bfab-carnis-hub`.
* Пакет: `04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF/` и `.zip`.
* ZIP: **724 215 B**, SHA256 `defe32082805b3ceef78d1f23242307a47cb3904d89057e6bcddd7f191f5eec5`, 24 файла.
* Генератор: `04-artist/generators/placeholder_blocks_411.py`. Отчёт: `00-board/reports/artist_placeholder_blocks_4.11.0.md`.

## §1. Откуда → куда + git

```bash
git fetch origin
H=04-artist/deliverables/Carnis_PlaceholderBlocks_4.11.0_HANDOFF
DST=01-coder/<проект-4.11.0>/src/main/resources/assets/carnis   # уточни путь проекта
cp $H/src/main/resources/assets/carnis/models/block/*.json   $DST/models/block/
cp $H/src/main/resources/assets/carnis/textures/block/*.png  $DST/textures/block/
```
Сверь целостность: `cd $H && sha256sum -c SHA256SUMS.txt` → 23/23 OK.

## §2. Состав

* `models/block/` — 3 JSON: `acid_flesh` (cube_all), `carnis_web` (parent minecraft:block/cross),
  `abyssal_maw` (объёмная, 41 el).
* `textures/block/` — 4 PNG, alpha {0,255}: `acid_flesh` **128²**; `carnis_web`, `abyssal_maw`,
  `abyssal_maw_teeth` **16²**.
* `generators/` (+ `reference/vanilla/cobweb.png`), `previews/` (7), `viewer/` (live 3D),
  `README_INTEGRATOR.md`, `WIRING_PATCH.md`, `SHA256SUMS.txt`.

## §3. Поблочная проводка

* **acid_flesh** — cube_all, HD128. Текстура = живая плоть мода (`living_flesh_0`) + кислотные точки.
  Замени модель+текстуру. Java не нужна.
* **carnis_web** — `parent minecraft:block/cross` (ванильная паутина 16×16), частично перекрашенная
  alpha-текстура (белые нетронутые нити видны). **Добавь cutout render layer** в
  `ClientModEvents#onClientSetup` → `event.enqueueWork(() -> {…})` (строки ~140–160, рядом с EYE_RELAY/FLESH_VEINS):
  ```java
  net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
          com.carnis.mod.init.ModBlocks.CARNIS_WEB.get(), net.minecraft.client.renderer.RenderType.cutout());
  ```
  Коллизия/поведение ловушки (`Properties.copy(COBWEB)`, `entityInside`, 8 с) не менять.
* **abyssal_maw** — геометрия желудочного бассейна + 12 клыков. Текстура = готовая `stomach_pool_0` 16×16
  + немного кислоты; зубы = `abyssal_maw_teeth` 16×16. Основания клыков смещены (+0.2) — **z-fighting
  исправлен** (гейт компланарных пар = 0). `StomachPoolRenderer` (BER кислоты) уже зарегистрирован —
  кислота видна в полости 2..14. `COLLISION_SHAPE`/`RenderShape.MODEL` не менять.

## §4. Что НЕ трогать

* **`nerve_dome_shell`, `nerve_dome_core`** — заглушки оставлены как есть (Директор).
* `stomach_pool` — не меняется (пасть лишь берёт его текстуру/геометрию за основу).
* GeckoLib-гео/атласы/анимации; Java-классы (кроме cutout-строки).
* `fleshborn`, `skystalker` (директива).

## §5. Чек-лист приёмки

- [ ] `sha256sum -c SHA256SUMS.txt` → 23/23.
- [ ] 3 модели + 4 текстуры на месте; cutout-строка для CARNIS_WEB добавлена.
- [ ] acid_flesh — живая плоть мода + кислотные точки (без стекания), HD128.
- [ ] carnis_web — ванильная паутина 16×16 (cross), частичная перекраска, белые участки видны, без чёрных граней.
- [ ] abyssal_maw — желудочный бассейн (16×16) + клыки + немного кислоты; BER виден, коллизия прежняя.
- [ ] nerve_dome_shell/core — без изменений.
- [ ] Циан только #00FFFF; альфа {0,255}; acid_flesh 128², web/maw/teeth 16².
- [ ] Live-вьюер пакета (`python3 -m http.server` из корня → `/viewer/`) показывает 3 блока.

## §6. Сопроводительные документы

* `WIRING_PATCH.md`, `README_INTEGRATOR.md` (в пакете).
* `00-board/reports/artist_placeholder_blocks_4.11.0.md` — отчёт.
* Превью `previews/placeholder_411_*_before_after.png` — визуальная приёмка.
