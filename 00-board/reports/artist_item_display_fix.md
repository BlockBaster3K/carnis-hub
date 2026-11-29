# Артист — исправление посадки предметов: щит / огнемёт / инокулятор

**Дата:** 2026-11-29 · **Роль:** Художник · **Ветка:** `arena/cd54bfab-carnis-hub`
**Запрос Директора:** «Щит выглядит неправильно (как будто игрок держит его в руке как предмет, а не как реальный щит) — исправить положение и размеры»; «огнемёт держится в руке некорректно, а от первого лица перекрывает обзор»; «инокулятор держится в руке некорректно, а от первого лица перекрывает обзор».

---

## 1. Что было не так (корневые причины)

### Щит (`sinew_shield`)
- В jar (`carnis-3.18.0.jar`) модель предмета — **`minecraft:item/generated`** с плоской 2D-текстурой
  `item/sinew_shield.png`. То есть в руке это **плоский спрайт-карточка**, а не 3D-щит — это и есть жалоба «как предмет в руке».
- Java: `SinewShieldItem extends ShieldItem`, **без GeoItem-рендера** (`initializeClient` не переопределён).
  Forge-патч `ShieldItem` отдаёт ванильный `BlockEntityWithoutLevelRenderer`, который рисует **ванильную деревянную
  модель щита**, а не нашу flesh-geo. При `item/generated` рендерится плоский спрайт (что и видно на скриншоте).
- 3D-geo щита (`tendon_shield.geo.json`) и текстуры уже были в handoff (ШАГ 5), но **item-модели с display не было**,
  и без Java-wiring она не отрисовалась бы.

### Огнемёт (`bio_purifier`) и инокулятор (`pneumatic_inoculator`)
- Это GeoItem с GeckoLib-рендером; display-трансформы применялись, но **поворот клал ствол поперёк экрана**.
- Замер перспективным симулятором (вид от 1-го лица, FOV 70°, центральный квадрат 20% = зона прицела):
  - огнемёт: центр-покрытие **94%** (ствол прямо поперёк взгляда), общее 34%;
  - инокулятор: центр-покрытие **30%** (jar `s0.75`), общее ~23%.

### Общий баг левой руки (все три предмета)
- Прежние item-модели писали lefthand **«пре-зеркально»** (negate Y/Z rotation, negate X translation).
- **Проверено по исходнику vanilla 1.20.1** (`ItemTransform.apply(boolean flag, PoseStack)`):
  при `flag=true` движок **сам** зеркалит `ry→−ry, rz→−rz, tx→−tx` — в том числе для **явных** lefthand-записей
  (`ItemRenderer.render` вызывает `getTransform(ctx).apply(leftHand, ...)`). Десериализатор при отсутствии
  lefthand берёт righthand и тоже зеркалит.
- Следствие: «пре-зеркальная» запись **зеркалилась дважды** → левая рука рендерилась как правая
  (ствол смотрел внутрь, к телу). Это и есть «держится в руке некорректно» для левой руки.

## 2. Что сделано

### Новые display-трансформы (подобраны симулятором, обе руки)
| Предмет | 3-е лицо (R) | 1-е лицо (R) | Центр-покрытие 1-го лица |
|---|---|---|---|
| **Щит** | `rot[90,0,0] t[3,3,-2] s1.0` — вертикальный щит, умбон вперёд, покрывает торс, хват у руки | `rot[0,40,0] t[0,-8,-7] s1.05` — нижний-правый угол | **1%** (было: плоский спрайт поперёк) |
| **Огнемёт** | `rot[0,20,-40] t[0,-1,1] s0.55` — ствол вперёд-вниз | `rot[0,30,0] t[2,-2,1] s0.62` | **94% → 1%** |
| **Инокулятор** | `rot[0,20,-40] t[0,-1,1] s0.6` | `rot[0,30,0] t[2,-2,1] s0.72` | **30% → 1%** |

- **Lefthand = копия righthand** во всех трёх моделях (движок зеркалит сам). Баг двойного зеркалирования устранён.
- Щит: GUI центрирован (`rot[20,30,0] t[-1.22,-5.88,0] s0.7`, проекция 9.9×12.2 px в иконке 16 px);
  ground `t[0,2,0] s0.5`, fixed `rot[0,180,0] t[0,-7,0] s0.8`, head `rot[0,180,0] t[0,8,0] s0.8`.
- Оружие: GUI/ground/fixed/head **без изменений** (утверждены на ШАГЕ 6 rev3).

### Инструмент verification
- `04-artist/generators/item_hand_preview.py`:
  - `fps_render` — перспектива от 1-го лица (камера смотрит −Z, FOV 70°), `coverage()` = доля непустых пикселей
    в центральном квадрате 20% (прицел) и общая;
  - `tp_player_render` — **точная vanilla-цепочка 3-го лица 1.20.1**: `Ry(180−yaw)·S(−1,−1,1)·S(0.9375)·T(0,−1.501,0)`
    → arm pivot → `ItemInHandLayer` (`Rx(−90)·Ry(180)·T(±1/16,0.125,−0.625)`) → display → компенсация GeckoLib
    (`−0.5+0.5`, `+0.01 Y`), с манекеном игрока;
  - обе функции зеркалит lefthand как vanilla (`ry/rz/tx`).
- Цепочка сверена по исходникам: `ItemTransform`, `ItemTransforms.Deserializer`, `ItemRenderer`, `ItemInHandLayer`,
  `LivingEntityRenderer.setupRotations`, `HumanoidModel`, `BlockEntityWithoutLevelRenderer`, GeckoLib 4.4.4
  (`GeoItemRenderer.actuallyRender` → `translate(0.5,0.51,0.5)`).

### Файлы
- `04-artist/itemmodels/{tendon_shield,purifying_flamethrower,pneumatic_inoculator}.json` — display обновлён.
- `04-artist/generators/master_overhaul_step6_rev2.py` — `display_json` обновлён (оружие), lefthand=копия;
  сверено: генератор воспроизводит те же значения, что в JSON (hand match=True, gui match=True).
- `04-artist/generators/build_master_handoff.py` — щит-item-модель добавлена в STEP5-маппинг + rewrite particle.
- Handoff: `models/item/sinew_shield.json` добавлен (109 asset-файлов), README §3.11 + §4 обновлены,
  аудит ссылок **0 битых**, ZIP **242551 B**.
- Отдельный пакет **`04-artist/deliverables/Carnis_ItemDisplay_Fix.zip`** (77984 B): 3 item-модели под jar-именами
  + превью до/после + MANIFEST с Java-требованием.
- Превью `04-artist/previews/item_display_fix_preview.png` (до/после, обе руки).

## 3. Гейты
- **D5** (`02-reviewer/tools/geo_pairs_d5.py`) по всем трём geo: **Exit 0, 0 видимых / 0 мёртвых / 0 Z-fight**
  (geo не менялись — менялся только display).
- JSON всех трёх item-моделей валиден; `parent: builtin/entity`; lefthand==righthand подтверждено.
- Аудит внутренних ссылок handoff: **0 битых**.
- Альфа/текстуры не менялись (display-only правка) — alpha_audit/shade неприменимы к этому изменению.

## 4. ⚠️ Требуется Java-wiring Интегратора (щит)
**Без этого щит останется плоским спрайтом независимо от item-модели.**
- `SinewShieldItem` должен реализовать `GeoItem` и переопределить `initializeClient` → `GeoItemRenderer`
  (паттерн `BioPurifierItem` / `PneumaticInoculatorRenderer`), **сохранив `extends ShieldItem`**.
- Механика блока не пострадает: `getUseAnimation()=BLOCK` в vanilla общий (`ItemInHandRenderer` case BLOCK и
  `HumanoidModel` ArmPose.BLOCK не привязаны к `Items.SHIELD`), поэтому позы блока работают для мод-щита.
- Подключить geo `geometry.carnis.tendon_shield`, текстуры `sinew_shield_geo*.png`, idle-анимацию (ключ по geo).
- Финальная сверка посадки в игре — за Интегратором (симулятор аппроксимирует якорь руки).

## 5. Итог
- Щит: плоский спрайт → **настоящий вертикальный 3D-щит** (положение и размеры исправлены), прицел свободен.
- Огнемёт/инокулятор: ствол больше не поперёк экрана, **прицел свободен (1%)**, естественный хват в 3-м лице.
- Баг двойного зеркалирования левой руки устранён во всех трёх предметах.
- Пакеты готовы к передаче Интегратору; Java-wiring щита flagged.
