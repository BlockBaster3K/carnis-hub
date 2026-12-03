# ПРОМПТ ИНТЕГРАТОРУ — Carnis 4.11.0 · редизайн 3 хоррор-блоков

> Задача: интегрировать пересобранные Artist-модели блоков (скопление пустул, сухожильные шипы, нервный мох) в мод Carnis **4.11.0**. Artist-часть (geo/tex/glowmask/anim) готова. Ниже — ветка, откуда брать, куда класть, что подключить в Java.

## 0. Координаты источника
| Что | Значение |
|---|---|
| Репозиторий | `https://github.com/BlockBaster3K/carnis-hub.git` (`origin`) |
| Ветка-источник (Artist) | `arena/cd54bfab-carnis-hub` |
| База | Carnis **4.11.0** (MC 1.20.1, Forge 47.1.0+, GeckoLib) |
| Рабочая ветка Интегратора | назначается Директором отдельно |
| Пакет | `04-artist/deliverables/Carnis_BlockRedesign_4.11.0_HANDOFF.zip` |
| Размер zip | 442601 B |
| SHA256 zip | `f92a66d0b6dfd2c372d139e46642ed36d2409bac92b18fad2f46aa520664740e` |

## 1. Откуда → куда
**Способ A (рекомендуется):** взять пакет из ветки `arena/cd54bfab-carnis-hub`, проверить SHA256, распаковать. Дерево `src/main/resources/assets/carnis/` вставить как есть. `sha256sum -c SHA256SUMS.txt` → 29/29 OK.

**Способ B (из ветки):**
```bash
git fetch origin arena/cd54bfab-carnis-hub
git checkout origin/arena/cd54bfab-carnis-hub -- \
  04-artist/models/pustule_cluster.geo.json 04-artist/models/neural_moss.geo.json 04-artist/models/sinew_spikes.geo.json \
  04-artist/animations/pustule_cluster.animation.json 04-artist/animations/neural_moss.animation.json 04-artist/animations/sinew_spikes.animation.json \
  04-artist/textures/pustule_cluster.png 04-artist/textures/pustule_cluster_glowmask.png 04-artist/textures/pustule_cluster_e.png \
  04-artist/textures/neural_moss.png 04-artist/textures/neural_moss_glowmask.png 04-artist/textures/neural_moss_e.png \
  04-artist/textures/sinew_spikes.png 04-artist/textures/sinew_spikes_glowmask.png 04-artist/textures/sinew_spikes_e.png
```
**Карта назначения (мод 4.11.0):**
```
04-artist/models/<n>.geo.json            → src/main/resources/assets/carnis/geo/block/<n>.geo.json
04-artist/animations/<n>.animation.json  → src/main/resources/assets/carnis/animations/block/<n>.animation.json
04-artist/textures/<n>.png|_glowmask|_e  → src/main/resources/assets/carnis/textures/block/<n>.png|_glowmask|_e
```
`<n>` ∈ { pustule_cluster, neural_moss, sinew_spikes }.

## 2. Подключение в Java (подробно — WIRING_PATCH.md в пакете)
- **pustule_cluster — DROP-IN, Java не менять.** Identifier `geometry.carnis.pustule_cluster`, ключи `animation.pustule_cluster.{idle,pulse,burst}`, контроллер `"pustules"` (AGE/BURST) сохранены. Новые кости `pustule_1..8` анимируются в тех же клипах.
- **neural_moss — добавить контроллер.** Блок уже GeckoLib (`NeuralMossBlockEntity`, рендерер зарегистрирован), но контроллер пуст. Добавить:
  ```java
  private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.nerve_moss.idle");
  @Override public void registerControllers(AnimatableManager.ControllerRegistrar c) {
      c.add(new AnimationController<>(this, "moss", 0, a -> a.setAndContinue(IDLE)));
  }
  ```
  (Опционально `animation.nerve_moss.pulse` по сигналу Улья.)
- **sinew_spikes — конвертация ванильного блока в GeckoLib (NEW).** Сейчас `SinewSpikesBlock extends Block`. Перевести на `BaseEntityBlock` + `SinewSpikesBlockEntity implements GeoBlockEntity` + `SinewSpikesModel extends DefaultedBlockGeoModel("sinew_spikes")` + `SinewSpikesRenderer` + регистрация в `ModBlockEntities`/`ClientModEvents` (шаблон `thorn_whip`). **Сохранить** механику урона (`stepOn`/`entityInside`/`hurtAtFeet`, NEXT_HIT, HIT_DAMAGE=2.0, кулдаун, исключения). Анимации `animation.sinew_spikes.{idle,thrust}`; thrust — триггер при уроне. Blockstate/models перевести на entity-рендер; particle-текстура остаётся.

## 3. Приёмка
1. SHA256 zip совпадает; `sha256sum -c` → 29/29 OK.
2. Ассеты вставлены; WIRING_PATCH применён (moss-контроллер; spikes-конвертация).
3. Сборка 4.11.0. В игре: пустулы дышат/пульсируют/сдуваются (AGE/BURST); мох «дышит» волной по циан-жилам; шипы покачиваются и вздымаются при уроне. Циан-свечение на узлах/жилах/почках.
4. Д5/альфа/loop уже пройдены на стороне Artist (см. отчёт).

## 4. Документы (в той же ветке)
- Отчёт: `00-board/reports/artist_block_redesign_4.11.0.md`.
- README пакета + `WIRING_PATCH.md`.
- Превью: `04-artist/previews/redesign_411_*.png` (hero + before/after + полосы анимаций).
- Генератор: `04-artist/generators/horror_blocks_redesign_411.py` (+ `flesh_palette.py`, `tools/geo_render.py`).

> Artist-ассеты готовы и самодостаточны. Java-подключение (особенно конвертация spikes) — зона Интегратора/Coder. Вопросы по составу/канону — к Artist (ветка `arena/cd54bfab-carnis-hub`).
