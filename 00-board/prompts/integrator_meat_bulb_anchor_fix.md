# ПРОМПТ ИНТЕГРАТОРУ — meat_bulb / flesh_bulb: якорь и луковица совпадают (anchor-fix)

**Ветка источника:** `arena/cd54bfab-carnis-hub` · **Коммит фикса:** `ee32afc` (далее — коммит упаковки).
Рабочая ветка Интегратора — по указанию Директора; ассеты бери из ветки источника или из самодостаточного zip.
**Источник истины (самодостаточный пакет):** `04-artist/deliverables/Carnis_MeatBulb_AnchorFix_HANDOFF.zip`
SHA256 `63861a171956b509ef699cb22c47bd1965c30fa6456a95dbea4b5a07ec038ea6`.
**Отчёт Artist:** `00-board/reports/artist_meat_bulb_anchor_fix.md`. Начинай с §0.

## Карта «где что искать»

| Что | Где |
|---|---|
| Хэндофф-папка | `04-artist/deliverables/Carnis_MeatBulb_AnchorFix_HANDOFF/` |
| Хэндофф-zip (самодостаточен) | `04-artist/deliverables/Carnis_MeatBulb_AnchorFix_HANDOFF.zip` |
| ФИКС-модель | `assets/carnis/models/block/flesh_bulb_floor.json` (в пакете) |
| Превью-пруф до/после | `previews/meat_bulb_anchor_fix_topdown.png`, `..._iso.png` (в пакете) |
| README пакета (начни отсюда) | `Carnis_MeatBulb_AnchorFix_HANDOFF/README.md` |
| Манифест SHA256 | `Carnis_MeatBulb_AnchorFix_HANDOFF/MANIFEST.txt` |
| Генератор геометрии | `04-artist/generators/master_overhaul_step3.py` (`meat_floor_elements()`, `--meat-only`) |
| Полный мастер-хэндофф (контекст) | `04-artist/deliverables/Carnis_MasterOverhaul_HANDOFF.zip` |
| Ветка / коммит | `arena/cd54bfab-carnis-hub` / `ee32afc` |

---

## §0. Суть бага и вердикт

Напольная луковица `flesh_bulb_floor` была смещена к +X, а эмиссив-якорь (циан-маска) рисуется строго в
центре блока → маска и луковица не сходились. **Причина — сторона Artist:** асимметричная floor-геометрия.
Потолочная `flesh_bulb` уже центрирована. Artist пересобрал floor ЦЕНТРОВАННЫМ (тело 6..10 по X/Z, центр 8,8).
Твоя задача — применить центрированную модель и убедиться, что якорь совмещён с луковицей при любом появлении.

## §1. Замена модели (обязательно)

1. Скопируй из пакета `assets/carnis/models/block/flesh_bulb_floor.json` поверх
   `src/main/resources/assets/carnis/models/block/flesh_bulb_floor.json`.
   Файл уже в jar-именах (`#all = carnis:block/flesh_bulb`), UV = world×2 (текстура 32²).
   SHA256 `4ccdb847ee57f117a9d35ec58023d8438fd25528db1efca5611bfe1f05e6ef76`.
2. `flesh_bulb.json` (потолочная) и `blockstates/flesh_bulb.json`, `models/item/flesh_bulb.json` —
   без изменений (потолочная уже центрирована; item наследует floor).
3. Текстуры `flesh_bulb.png` / `flesh_bulb_e.png` / `flesh_bulb_glowmask.png` — без изменений
   (glowmask — крест в центре 16,16; циан `#00FFFF`, бинарная альфа).

## §2. Pulse-вариант (если есть)

В jar есть `flesh_bulb_floor_pulse.json` (инфлейт тела). Он тоже смещён — **центрируй его**: возьми
центрированное тело `6..10` и инфлейть симметрично вокруг (8,8), например `5.6..10.4` по X/Z, сохранив
центр 8,8. Росток/усики — вокруг центра. Не оставляй pulse-вариант смещённым: при пульсации луковица
«прыгнет» обратно относительно якоря.

## §3. Правило якоря (ключевое)

- Якорь (эмиссив-проход) должен рисоваться в **той же системе координат, что и базовая модель**.
- Центрированная модель устраняет рассинхрон от **случайной ротации** вокруг центра блока: тело — квадрат
  6..10, симметричный относительно (8,8), поэтому при любом повороте луковица остаётся на якоре.
- **Если** «случайное место в пределах блока» создаётся случайным **XZ-сдвигом** модели
  (`OffsetType.XZ` / `Block.getOffset` / ручной offset в рендере) — применяй **ТОТ ЖЕ сдвиг** к
  эмиссив-проходу якоря, либо отключи сдвиг (`OffsetType.NONE`). Центрирование модели НЕ компенсирует
  трансляцию всего блока: если модель уехала, а якорь остался в центре блока — рассинхрон вернётся.
- В текущем jar (3.9.0) `FleshBulbBlock` — `RenderShape.MODEL`, без `getOffsetType`/BER. Если ты не
  добавлял случайный сдвиг сам — достаточно §1+§2, Java-правка не нужна.

## §4. Приёмка

- Floor и ceiling: циан-крест якоря лежит по центру тела луковицы (вид сверху и iso).
- При любом появлении/вариации (hanging true/false, pulsing true/false) и при случайной ротации —
  якорь не отрывается от луковицы.
- Glowmask: только `#00FFFF`, альфа ⊆ {0,255}; оранжевый Р-3 для нервов запрещён (циан-догма Улья).
- Превью-эталон Artist: `04-artist/previews/meat_bulb_anchor_fix_topdown.png` (крест по центру луковицы).

## §5. Отчёт

В `00-board/reports/integrator_meat_bulb_anchor_fix.md`: какие файлы заменены, центрирован ли pulse,
применяется ли сдвиг к якорю (или OffsetType.NONE), скриншоты floor/ceiling до/после, SHA пакета.
