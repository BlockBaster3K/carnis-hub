# ПРОМПТ ИНТЕГРАТОРУ — Carnis 4.11.0 · редизайн 3 хоррор-блоков

> Задача: интегрировать пересобранные Artist-модели блоков (**скопление пустул, нервный мох, сухожильные шипы**) в мод Carnis **4.11.0**. Artist-часть (geo/tex/glowmask/anim) завершена и самодостаточна. Ниже — ТОЧНО: какая ветка, какой коммит, откуда что брать, куда класть, что подключить в Java и как принять.

---

## 0. Координаты источника (ветка / коммит / удалённый репозиторий)

| Что | Значение |
|---|---|
| **Удалённый репозиторий** | `https://github.com/BlockBaster3K/carnis-hub.git` (`origin`) |
| **Ветка-источник (Artist)** | `arena/cd54bfab-carnis-hub` |
| **Коммит с пакетом** | `7c658aa` (полный `7c658aacef860bfbf0600a0551454f47eb5fc539`) |
| **Коммит с ассетами** | `a648364` (geo/tex/anim + генератор + превью) |
| **Базовая версия мода** | Carnis **4.11.0** (MC 1.20.1, Forge 47.1.0+, GeckoLib обязателен) |
| **Рабочая ветка Интегратора** | назначается Директором отдельно (НЕ `arena/cd54bfab-carnis-hub`) |
| **Пакет (zip)** | `04-artist/deliverables/Carnis_BlockRedesign_4.11.0_HANDOFF.zip` |
| **Размер zip** | 714799 B |
| **SHA256 zip** | `e62860518b697881a158242f9bda35fdca73d4a344f12df5e26fa55527ada2c5` |
| **Состав пакета** | 33 файла, `sha256sum -c` → 33/33 OK |

> Ассеты в ветке (`04-artist/models|textures|animations/`) **байт-в-байт идентичны** копиям внутри пакета. Брать можно любым способом ниже — результат один.

---

## 1. ОТКУДА брать и КУДА класть (главная карта)

### Способ A — из самодостаточного пакета (рекомендуется)
1. Возьми `04-artist/deliverables/Carnis_BlockRedesign_4.11.0_HANDOFF.zip` из ветки `arena/cd54bfab-carnis-hub` (коммит `7c658aa`).
2. Проверь: `sha256sum Carnis_BlockRedesign_4.11.0_HANDOFF.zip` → должно совпасть с SHA256 выше.
3. Распакуй. Дерево `src/main/resources/assets/carnis/` — **вставить как есть** в мод (заменить одноимённые файлы).
4. Проверь содержимое: `cd Carnis_BlockRedesign_4.11.0_HANDOFF && sha256sum -c SHA256SUMS.txt` → **33/33 OK**.

### Способ B — прямо из ветки git (без zip)
В своей рабочей ветке Интегратора:
```bash
git fetch origin arena/cd54bfab-carnis-hub
git checkout origin/arena/cd54bfab-carnis-hub -- \
  04-artist/models/pustule_cluster.geo.json \
  04-artist/models/neural_moss.geo.json \
  04-artist/models/sinew_spikes.geo.json \
  04-artist/animations/pustule_cluster.animation.json \
  04-artist/animations/neural_moss.animation.json \
  04-artist/animations/sinew_spikes.animation.json \
  04-artist/textures/pustule_cluster.png 04-artist/textures/pustule_cluster_glowmask.png 04-artist/textures/pustule_cluster_e.png \
  04-artist/textures/neural_moss.png 04-artist/textures/neural_moss_glowmask.png 04-artist/textures/neural_moss_e.png \
  04-artist/textures/sinew_spikes.png 04-artist/textures/sinew_spikes_glowmask.png 04-artist/textures/sinew_spikes_e.png
```
Или точечно: `git show origin/arena/cd54bfab-carnis-hub:<путь> > <назначение>`.

### Карта «откуда → куда» (15 файлов)
```
ИСТОЧНИК (ветка arena/cd54bfab-carnis-hub)              НАЗНАЧЕНИЕ (мод 4.11.0, рабочая ветка Интегратора)
04-artist/models/<n>.geo.json                       →  src/main/resources/assets/carnis/geo/block/<n>.geo.json
04-artist/animations/<n>.animation.json             →  src/main/resources/assets/carnis/animations/block/<n>.animation.json
04-artist/textures/<n>.png                          →  src/main/resources/assets/carnis/textures/block/<n>.png
04-artist/textures/<n>_glowmask.png                 →  src/main/resources/assets/carnis/textures/block/<n>_glowmask.png
04-artist/textures/<n>_e.png                        →  src/main/resources/assets/carnis/textures/block/<n>_e.png
```
`<n>` ∈ { `pustule_cluster`, `neural_moss`, `sinew_spikes` }.
(В пакете эти файлы уже лежат по путям назначения — просто скопировать дерево.)

**Идентификаторы сохранены:** `geometry.carnis.pustule_cluster`, `geometry.carnis.nerve_moss` (у мха jar-имя именно `nerve_moss`, файл — `neural_moss`), `geometry.carnis.sinew_spikes` (новый).

---

## 2. Что именно в пакете

| Блок | Было (4.11.0) | Стало | Кубы | Анимации |
|---|---|---|---|---|
| `pustule_cluster` | 7 кубов, плоская плита + 2 коробки | холм плоти, 8 пустул разного размера, рубцы заражения, вены, костяные осколки, циан-узлы | **38** | `idle` / `pulse` / `burst` |
| `neural_moss` | 6 кубов, плоский ковёр, дыры прозрачности, 0 анимаций | бесшовный ковёр, циан-жилы, сенсорные почки, микро-ростки, ризоиды | **38** | `idle` / `pulse` |
| `sinew_spikes` | ванильная модель, 11 элементов, статика | GeckoLib: 6 костяных шипов, сухожильные обмотки/тяжи, рубцы, циан-узлы | **43** | `idle` / `thrust` |

Плюс: `generators/` (воспроизводимость), `previews/` (hero + before/after + полосы анимаций), `viewer/` (3D-приёмка), `README_INTEGRATOR.md`, `WIRING_PATCH.md`, `SHA256SUMS.txt`.

---

## 3. Подключение в Java (зона Интегратора/Coder) — подробно в `WIRING_PATCH.md`

### 3a. `pustule_cluster` — DROP-IN, Java НЕ менять
Identifier, ключи `animation.pustule_cluster.{idle,pulse,burst}` и контроллер `"pustules"` (по `AGE`/`BURST`) сохранены. Новые кости `pustule_1..8` анимируются внутри тех же клипов. Просто заменить файлы ресурсов.

### 3b. `neural_moss` — добавить контроллер (блок уже GeckoLib)
`NeuralMossBlockEntity` уже `GeoBlockEntity`, рендерер зарегистрирован, но **контроллер пуст** → анимации не играют. Добавить:
```java
private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.nerve_moss.idle");

@Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
    controllers.add(new AnimationController<>(this, "moss", 0, a -> a.setAndContinue(IDLE)));
}
```
Опционально `animation.nerve_moss.pulse` — по сигналу/тревоге Улья (на усмотрение Интегратора).

### 3c. `sinew_spikes` — конвертация ванильного блока в GeckoLib (NEW)
Сейчас `SinewSpikesBlock extends Block`. Нужно (шаблон — `thorn_whip`):
1. `extends BaseEntityBlock`, `newBlockEntity(...)` → `SinewSpikesBlockEntity`, `getRenderShape → INVISIBLE`.
2. `SinewSpikesBlockEntity implements GeoBlockEntity` (образец `PustuleClusterBlockEntity`): контроллер `"spikes"` → `animation.sinew_spikes.idle`; triggerable `"thrust"` → `animation.sinew_spikes.thrust` (дёргать при успешном уроне).
3. `SinewSpikesModel extends DefaultedBlockGeoModel<>("sinew_spikes")` (образец `NeuralMossModel`).
4. `SinewSpikesRenderer extends GeoBlockRenderer<>` + `OptionalGlowLayer` (образец `NeuralMossRenderer`).
5. Регистрация `ModBlockEntities.SINEW_SPIKES` + `ClientModEvents.registerBlockEntityRenderer(...)`.
6. `blockstates/sinew_spikes.json` / `models/block/sinew_spikes.json` → entity-рендер; particle-текстура остаётся. Loot/recipes не менять.

> **СОХРАНИТЬ механику урона:** `stepOn`/`entityInside`/`hurtAtFeet`, `NEXT_HIT`, `HIT_DAMAGE=2.0`, кулдаун 10 тиков, исключения (hive-мобы, `NEURO_RESONATOR_BOOTS`, резерв пищеварения), `canSurvive`/`updateShape`, `getCollisionShape → empty`.
> Без конвертации шипы останутся статичными (ванильными) — анимации не будет.

---

## 4. Что НЕ трогать
- Прочие блоки/мобы/предметы мода — вне скоупа этой передачи.
- Механика урона шипов, loot-таблицы, рецепты, креатив-табы — сохранить как есть.
- Инструменты Ревизора (`02-reviewer/tools/`) — не редактировать.
- `viewer/` — инструмент приёмки, **в jar не кладётся**.
- Тайминги клипов (`animation_length`) — не менять; они согласованы с контроллерами.

---

## 5. Приёмка (чек-лист)
1. `sha256sum Carnis_BlockRedesign_4.11.0_HANDOFF.zip` = `e62860518b697881a158242f9bda35fdca73d4a344f12df5e26fa55527ada2c5`.
2. `cd Carnis_BlockRedesign_4.11.0_HANDOFF && sha256sum -c SHA256SUMS.txt` → **33/33 OK**.
3. 15 файлов ресурсов вставлены по путям назначения (§1).
4. WIRING_PATCH применён: moss-контроллер; spikes-конвертация (или решение Директора оставить шипы ванильными).
5. **Визуальная проверка (до сборки):** из корня пакета `python3 -m http.server 8080` → `http://localhost:8080/viewer/`. Все 3 блока вживую; переключить анимации; тумблер циан-свечения.
6. Сборка мода 4.11.0 (Forge 47.1.0+, GeckoLib).
7. В игре:
   - **пустулы** дышат (`idle`), пульсируют при `AGE=3` (`pulse`), сдуваются и остаются сдутыми при `BURST` (`burst`, playAndHold);
   - **мох** «дышит» бегущей волной по циан-жилам, ковёр непрозрачный;
   - **шипы** покачиваются, вздымаются при уроне; урон/кулдаун/исключения работают как раньше;
   - циан `#00FFFF` только на узлах/жилах/почках, читается через `OptionalGlowLayer`.
8. Гейты на стороне Artist уже пройдены: Д5 (0 видимых пар, 0 мёртвых кубов), 0 висящих кубов, 0 UV-overlap/overflow, альфа {0,255}, loop замкнут, 0 мёртвых костей.

---

## 6. Сопроводительные документы (в той же ветке `arena/cd54bfab-carnis-hub`)
- **Отчёт Директору:** `00-board/reports/artist_block_redesign_4.11.0.md`.
- **README пакета:** `Carnis_BlockRedesign_4.11.0_HANDOFF/README_INTEGRATOR.md`.
- **Правка Java:** `Carnis_BlockRedesign_4.11.0_HANDOFF/WIRING_PATCH.md`.
- **Вьюер:** `Carnis_BlockRedesign_4.11.0_HANDOFF/viewer/` (+ `viewer/README.md`).
- **Превью:** `04-artist/previews/redesign_411_*.png` (hero + before/after), `*_strip.png` (полосы анимаций).
- **Генератор:** `04-artist/generators/horror_blocks_redesign_411.py` (зависимости `flesh_palette.py`, `tools/geo_render.py` — копии в пакете).
- **Канон Artist (если нужны правки/новые ассеты):** `00-board/prompts/external_ai_artist_onboarding.md`.

> Artist-ассеты готовы и самодостаточны. Java-подключение (особенно конвертация `sinew_spikes`) — зона Интегратора/Coder. Вопросы по составу/амплитудам/канону — к Artist (ветка `arena/cd54bfab-carnis-hub`).
