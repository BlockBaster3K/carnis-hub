# ПРОМПТ ИНТЕГРАТОРУ — Carnis 4.11.0 · объединённый пакет 6 блоков

Ты — Интегратор мода Carnis (MC 1.20.1, Forge 47.1.0+, GeckoLib обязателен). Художник объединил
**6 блоков** в один пакет: редизайн 3 GeckoLib-блоков (`pustule_cluster`, `neural_moss`, `sinew_spikes`)
+ 3 заглушки vanilla (`acid_flesh`, `carnis_web`, `abyssal_maw`). Влей пакет и примени точечные Java-правки.

## §0. Координаты

* Репозиторий: `BlockBaster3K/carnis-hub`. Ветка Художника: `arena/cd54bfab-carnis-hub`.
* Пакет: `04-artist/deliverables/Carnis_Blocks6_4.11.0_HANDOFF/` и `.zip`.
* ZIP: **1 506 589 B**, SHA256 `1591e49dea02b566e3ad16d3c3c330019e6a9cc56537e1c1a2f8096a99496f32`, **53 файла**, sums 52/52.
* Коммиты-источники: редизайн `a648364` (+хэндофф `7c658aa`, промпт `102ac96`);
  заглушки `f2e40c70` → `0823bc95` → `fcce6c1f` (ревизии 3–5). Объединённый коммит — HEAD ветки.
* Генераторы: `04-artist/generators/{horror_blocks_redesign_411,placeholder_blocks_411}.py`.
* Отчёт: `00-board/reports/artist_blocks6_4.11.0.md`.

## §1. Откуда → куда + git

```bash
git fetch origin
H=04-artist/deliverables/Carnis_Blocks6_4.11.0_HANDOFF
DST=01-coder/<проект-4.11.0>/src/main/resources/assets/carnis   # уточни путь проекта
cp -r $H/src/main/resources/assets/carnis/geo/block/.        $DST/geo/block/
cp -r $H/src/main/resources/assets/carnis/animations/block/. $DST/animations/block/
cp -r $H/src/main/resources/assets/carnis/models/block/.     $DST/models/block/
cp -r $H/src/main/resources/assets/carnis/textures/block/.   $DST/textures/block/
```
Сверь целостность: `cd $H && sha256sum -c SHA256SUMS.txt` → 52/52 OK.

## §2. Состав

* `geo/block/` — 3 GeckoLib-гео: `pustule_cluster`, `neural_moss`, `sinew_spikes`.
* `animations/block/` — 3 анимации: те же имена (`idle/pulse/burst`, `idle/pulse`, `idle/thrust`).
* `models/block/` — 3 vanilla: `acid_flesh` (cube_all), `carnis_web` (cross), `abyssal_maw` (41 el).
* `textures/block/` — 13 PNG: редизайн 9 (base+_e+_glowmask ×3, HD128²); заглушки 4
  (`acid_flesh` 128²; `carnis_web`/`abyssal_maw`/`abyssal_maw_teeth` 16²). Альфа {0,255}.
* `generators/` (+ `reference/vanilla/cobweb.png`), `previews/` (17, вкл. герой 6 блоков),
  `viewer/` (лендинг + redesign.html + placeholder.html + Three.js), `README_INTEGRATOR.md`,
  `WIRING_PATCH.md`, `SHA256SUMS.txt`.

## §3. Поблочная проводка (детально — WIRING_PATCH.md)

**Часть А — редизайн (GeckoLib):**
* **pustule_cluster** — DROP-IN, Java не менять (identifier/ключи/контроллер сохранены).
* **neural_moss** — DROP-in ассеты + **добавить контроллер** в `NeuralMossBlockEntity` (играет `animation.nerve_moss.idle`).
* **sinew_spikes** — **конвертировать ванильный блок в GeckoLib** (BaseEntityBlock + BlockEntity + Model +
  Renderer + регистрация, шаблон `thorn_whip`). Сохранить механику урона. Без конвертации анимации не будет.

**Часть Б — заглушки (vanilla):**
* **acid_flesh** — DROP-IN модель+текстура (HD128), Java не менять.
* **carnis_web** — DROP-IN + **1 строка Java: cutout** в `ClientModEvents#onClientSetup` → `event.enqueueWork`:
  ```java
  net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
          com.carnis.mod.init.ModBlocks.CARNIS_WEB.get(), net.minecraft.client.renderer.RenderType.cutout());
  ```
  Коллизия/поведение ловушки (`Properties.copy(COBWEB)`, `entityInside`, 8 с) не менять.
* **abyssal_maw** — DROP-IN модель+текстуры (16²); BER кислоты (`StomachPoolRenderer`) уже проводим;
  `COLLISION_SHAPE`/`RenderShape.MODEL` не менять. **Z-fighting исправлен** (основания клыков смещены +0.2).

## §4. Что НЕ трогать

* `nerve_dome_shell`, `nerve_dome_core`, `stomach_pool` — заглушки/блок оставлены как есть.
* `fleshborn`, `skystalker` (директива).
* GeckoLib-гео/атласы/анимации вне пакета; Java-классы блоков/BE/рендереров кроме указанных в §3.
* Инструменты Ревизора не редактировать.

## §5. Чек-лист приёмки

- [ ] `sha256sum -c SHA256SUMS.txt` → 52/52.
- [ ] 3 гео + 3 анимации + 3 модели + 13 текстур на месте.
- [ ] pustule_cluster — drop-in, дышит/пульсирует/сдувается по AGE/BURST.
- [ ] neural_moss — контроллер добавлен, «дышит» волной по жилам.
- [ ] sinew_spikes — конвертирован в GeckoLib, покачивается/вздымается при уроне; механика урона сохранена.
- [ ] acid_flesh — живая плоть мода + кислотные точки (без стекания), HD128.
- [ ] carnis_web — cutout-строка добавлена; ванильная паутина 16², частичное заражение, белые нити видны, без чёрных граней.
- [ ] abyssal_maw — желудочный бассейн + клыки + немного кислоты; **без z-fighting**; BER виден, коллизия прежняя.
- [ ] Циан только #00FFFF; альфа {0,255}; размеры по §2.
- [ ] Live-вьюер пакета (`python3 -m http.server` из корня → `/viewer/`) показывает все 6 блоков.

## §6. Сопроводительные документы

* `WIRING_PATCH.md`, `README_INTEGRATOR.md` (в пакете).
* `00-board/reports/artist_blocks6_4.11.0.md` — отчёт Художника.
* Превью `previews/*_before_after.png` + `blocks6_FINAL_hero.png` — визуальная приёмка.
* Исходные промпты: `integrator_block_redesign_4.11.0.md`, `integrator_placeholder_blocks_4.11.0.md`.
