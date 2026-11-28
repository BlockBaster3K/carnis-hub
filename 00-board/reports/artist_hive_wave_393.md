# Художник · Волна Улья 3.9.3 — mind_eye + флора (нервный мох / пустулы / споровые ростки)

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Статус:** ГОТОВО К ПРИЁМКЕ (геометрия D5 = 0/0 ×4, палитра/глоу замерены, превью собраны)

---

## 0. Контекст и директивы Директора

1. **Перекраска infected отозвана.** Коммит `8d2c1cf` («перекраска ужасна») откачен
   ревертом `9436133` (запушен). Текстуры/ZIP/отчёт infected возвращены к состоянию
   `f63f78f` (animation-era). **Эти текстуры заморожены — не трогать** до отдельного решения.
2. **Новая волна — 4 модели по ТЗ Директора:** `mind_eye` (Око Разума, полная пересборка
   в стиле cerebral_nexus, BlockEntity), `nerve_moss`, `pustule_cluster`, `spore_sprout`
   (статичная флора).
3. **Свечение синапсов/узлов = ЦИАН `(0,255,255)` `#00FFFF`** — прямая директива Директора,
   осознанное исключение из Р-3 (`#FF5C39`) для нексус-подобных узлов Улья (канон GENESIS §6,
   как у принятого cerebral_nexus). Infected-мобы остаются `(255,92,57)`.

## 1. Решение по именованию (алиасы)

ТЗ Директора использует имена `mind_eye` / `nerve_moss`; roadmap/TASK_BOARD — `hive_eye` /
`neural_moss`. Это **одни и те же ассеты**, идентификаторы зафиксированы по ТЗ:

| ТЗ Директора (использовано) |Roadmap / board | identifier в geo |
|---|---|---|
| `mind_eye` | `hive_eye` (один из 7 блоков) | `geometry.carnis.mind_eye` |
| `nerve_moss` | `neural_moss` | `geometry.carnis.nerve_moss` |
| `spore_sprout` | `spore_sprout` | `geometry.carnis.spore_sprout` |
| `pustule_cluster` | `pustule_cluster` | `geometry.carnis.pustule_cluster` |

**Смена базиса принятого (флаг Интегратору):** `spore_sprout`, `neural_moss`(=nerve_moss),
`pustule_cluster` были ПРИНЯТЫ в 3.7.2 (`RECOLOR_ACCEPTED_372` / `KEEP_IDENTICAL` в
`tools/accept_3.7.2.py`). Настоящая полная пересборка по ТЗ Директора **меняет их базис**.
Это намеренное решение Директора (полная пересборка), а не случайный дрейф.
Интегратору: обновить реестр приёмки (accept-скрипты / список побайтовой сверки) под новые
байты — **зона Интегратора**, художник скрипты приёмки не правит.

## 2. mind_eye (Око Разума) — соответствие ТЗ

| Параметр | ТЗ | Факт | OK |
|---|---|---|---|
| Тип | BlockEntity, 1 канон-модель | BlockEntity, 1 geo | ✓ |
| format_version | 1.12.0, per-face UV | 1.12.0, per-face UV | ✓ |
| Текстура | 64×64, тексель 1:1 | 64×64, 1:1 | ✓ |
| Кубы | 28–34 | **30** | ✓ |
| Footprint | 16×16 | 16.1×16.1 | ✓ |
| Высота | 18–22 | **21.6** | ✓ |
| База | Y=0 | **0.00** | ✓ |
| inflate на слоях | 0.02–0.04 | 0.03–0.04 | ✓ |
| Палитра | 7 BASELINE | 7 цветов, топ 14.3% | ✓ |
| Альфа | 0/255 | {0,255} | ✓ |
| Глоу | циан (зрачок/радужка/узлы) | только (0,255,255), 128 px | ✓ |
| Анимации | idle/alert/death, 20 fps | 3 анимации, 20 fps, idle замкнут | ✓ |

**Иерархия костей (11):** root (венозный кратер 16×16) → root_tendrils (4 ризоида);
optic_trunk_base → optic_trunk_mid (наклон 6°X) → eye_socket → {bone_bracket_l/r,
eyelid_upper/lower, eyeball (8×8×8, центр-pivot) → pupil_fissure (утопленная вертик. щель)}.

**Диффуз:** ствол/орбита — продольные мышечные пучки #542836→#682F40; склера #D19082
молочно-лососевая с ветвящимися сосудами; кольцевая радужка; кость — минеральный градиент
+ тёмный базальный воротник. **Эмиссия (циан):** зрачок, глубина радужки, светящееся кольцо
радужки, нервные узлы ствола; веки/кости — чёрные (без свечения).

**Анимации (20 fps):**
- **idle** (loop 4.0 s): саккады 5–12° X/Y с holds 0.6–1.0 s; быстрый блинк (close 0.1 s /
  open 0.15 s, ~на 2.0 s) — веки-створки полностью перекрывают око, зрачок сужается;
  синус-качание ствола. Цикл замкнут (первый ключ == последний).
- **alert** (one-shot 1.0 s): веки враспах, ствол +2 вокселя вверх, зрачок ×1.15.
- **death** (one-shot 1.5 s): веки захлопнуты, скобы смыкаются над глазом (Z-поворот),
  ствол валится вперёд-вниз на кратер (X-изгиб до 82°), зрачок гаснет.

## 3. Флора Улья — соответствие ТЗ (статичные блоки, БЕЗ анимаций)

| Блок | Кубы (ТЗ) | Кубы факт | Tex | Габарит | База Y | Глоу (циан) |
|---|---|---|---|---|---|---|
| spore_sprout | 5–8 | **8** | 32×32 | ≤16³ | 0.02 | верх spore_cluster |
| pustule_cluster | 5–7 | **7** | 32×32 | base 12×12, H≈7 | 0.02 | верхи alpha+beta |
| nerve_moss | 4–6 | **6** | 32×32 | 16×16, H 1–4 | 0.01 | верхушки bud + micro_sprout |

- **spore_sprout:** изогнутый стебель (base→mid 8°→top counter-tilt) + кубок-венчик
  (4 лепестка, светлая кайма #A15A60) + утопленная споровая сердцевина (циан верх).
- **pustule_cluster:** колония гнойно-споровых мешочков (alpha 5×6×5, beta 4×4×4,
  gamma 3×3×3, 2 малых узла, диагональный vein_ridge) на подложке; тела #9D505E→#C47E77→#D19082.
- **nerve_moss:** ковёр мышечной паутины 16×16 с нервными корешками (primary/secondary),
  сенсорные почки; **cutout-прозрачность по рваному краю** (не идеальный квадрат), альфа {0,255}.
- **Анимационных файлов нет** (статичная флора) — требование ТЗ соблюдено.

## 4. Гейты приёмки — честно, без fake PASS

| Гейт | Область применения | Результат |
|---|---|---|
| `02-reviewer/tools/geo_pairs_d5.py` | универсальный (любой geo) | **Exit 0 ×4** (mind_eye/spore_sprout/pustule_cluster/nerve_moss): видимых 0, мёртвых 0 |
| `tools/glow_check.py` | **только infected A4-p7** (8 файлов, ждёт #FF5C39 + маску 3.6.0-R) | не применим к циан-моделям Улья; на флоре все 8 infected-файлов «ОТСУТСТВУЕТ» |
| `04-artist/generators/check_entities_tz3_rev31.py` | **только GLB b017/b018/b019** (tz3 phase) | регрессия не тронута, **Exit 0** для своих 3 сущностей |

**Пояснение:** `glow_check.py` и `check_entities_tz3_rev31.py` жёстко привязаны к другим
ассетам (infected-палитра / tz3-GLB) и не принимают mind_eye/флору на вход. Универсальный
геометрический гейт D5 пройден всеми 4 моделями (Exit 0). Соответствие палитры/глоу/UV
новых моделей подтверждено **прямым замером** (таблица ниже), а не подгонкой под чужой чекер.

**Прямые замеры (все 4 модели):**
- Палитра: ровно **7** непрозрачных цветов из BASELINE; топ-цвет **14.3%** (≤35%); альфа **{0,255}**.
- Глоу: **единственный** цвет свечения **(0,255,255)** циан; mind_eye 128 px, spore 9, pustule 41, moss 37.
- UV: тексель 1:1, **пересечений 0**, overflow False; mind_eye 81.1% заполнения, флора 56–66%.
- D5: видимых компланарных пар **0**, мёртвых кубов **0** (джиттер ломает случайные компланарности,
  inflate разводит слои; общий регион земли исключён из проверки пересечений).

## 5. Превью (дашборд)

- `previews/mind_eye_preview.png` — облёт 8 ракурсов + **зум глаза** (радужка+зрачок) + диффуз + глоумаска.
- `previews/mind_eye_anim.png` — idle (open/saccade/blink) + alert (wide) + death (shut/fallen).
- `previews/mind_eye_turntable.gif` — облёт 24 кадра с живой idle-анимацией.
- `previews/hive_flora_preview.png` — общий лист 3 блоков (full + core zoom).
- `previews/{spore_sprout,pustule_cluster,nerve_moss}_preview.png` — индивидуальные облёты.

## 6. Пакеты сдачи (drop-in)

- `deliverables/Carnis_3.9.3_mind_eye.zip` — 5 записей: geo/entity + textures/entity (+glowmask) + animations/entity + MANIFEST.
- `deliverables/Carnis_3.9.3_hive_flora.zip` — 10 записей: 3×(geo/block + textures/block + glowmask) + MANIFEST.

## 7. SHA256 (19 строк, реальные замеры)

| Файл | SHA256 |
|---|---|
| `mind_eye.geo.json` | `ff0a2d9ab25788b22d926e0d2d6e911d97ce5eeb9802a34a2fbdf83cf5965d79` |
| `mind_eye.png` | `e5d4e030522e4aaaa2dc4759085b452e973e6390757a0cfeaa490eedbaa3fa65` |
| `mind_eye_e.png` | `2ca6697d7d9cce75013fb434ba3d162a535a7cf3a80f10fe4b7afab08af0cecb` |
| `mind_eye_glowmask.png` | `2ca6697d7d9cce75013fb434ba3d162a535a7cf3a80f10fe4b7afab08af0cecb` |
| `mind_eye.animation.json` | `3dfcaeac7066ea1ec4b5ff318166b84ffef4dbca5723577b972359dd131da140` |
| `spore_sprout.geo.json` | `f878f8b9d2ac260c0ffae0dd05bbf753488a2a172d88c3e30abfecd25f5db923` |
| `spore_sprout.png` | `9b96aa75914808b3395fc8af6fbe33117c08ad7df6834868eea0d42ad7c622ca` |
| `spore_sprout_e.png` | `a519702b0a9e3f8aca0a3698f4dfd8a9a05058b677145114f3bc05c466295a20` |
| `spore_sprout_glowmask.png` | `a519702b0a9e3f8aca0a3698f4dfd8a9a05058b677145114f3bc05c466295a20` |
| `pustule_cluster.geo.json` | `5d4f6b412f8beaef5fa1f69b727d2a3821d13afd2253b8453633532b68320d6e` |
| `pustule_cluster.png` | `f843250821f39487dad05f1deb641e423fa50a4e8bb71ddc9f2f3816d4f7ef0b` |
| `pustule_cluster_e.png` | `c72421b7cfb57ee0141f4ee6606134751adee275edbeefd4ee2b95c54911806f` |
| `pustule_cluster_glowmask.png` | `c72421b7cfb57ee0141f4ee6606134751adee275edbeefd4ee2b95c54911806f` |
| `nerve_moss.geo.json` | `f90f09fb004a7447810bfb9f9c608a9727c22b71fa39006d39dfed3fa7145838` |
| `nerve_moss.png` | `a5c153f427b28b87f1314fc47586fd98b32ea15440a4541edf972ff2a4a5a557` |
| `nerve_moss_e.png` | `7b186c8105c0fe83f0ecbb9a81ea2f5bfa0df9199f378667701cf74d5681399f` |
| `nerve_moss_glowmask.png` | `7b186c8105c0fe83f0ecbb9a81ea2f5bfa0df9199f378667701cf74d5681399f` |
| `Carnis_3.9.3_mind_eye.zip` | `5c745e73c7737b0bf63f09019a4c96ef5fb3e510e9214ac5f84ca2e2088adee6` |
| `Carnis_3.9.3_hive_flora.zip` | `0982421d3fd90766bcd3fca0f30d0e0fd67b26caff9e0ccab6bc706dbb347475` |

## 8. Действия Интегратора (зона вне художника)

1. Обновить реестр приёмки 3.7.2 под новые байты `spore_sprout`/`neural_moss`(=nerve_moss)/
   `pustule_cluster` (смена базиса по решению Директора — полная пересборка).
2. Зарегистрировать `mind_eye` (=hive_eye) как BlockEntity: geo/entity + textures/entity +
   animations/entity; подключить idle/alert/death.
3. Подтвердить циан-исключение GENESIS §6 для узлов Улья в документации приёмки.
