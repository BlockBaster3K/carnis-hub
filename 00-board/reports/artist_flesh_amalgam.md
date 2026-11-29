# Artist — Амальгама Плоти (flesh_amalgam): новая модель по лору

**Дата:** 2026-11-29 · **Ветка:** `arena/cd54bfab-carnis-hub` · **Автор:** Carnis Artist
**Запрос Директора:** «сделай новую модель для моба Амальгама Плоти. Изучи что это за моб и как правильно (лорно) создать его. Текстуры, анимации — всё.»

## 1. Что это за моб (исследование лора и кода)

| Источник | Что дал |
|---|---|
| Patchouli `research_journal/ru_ru/entries/amalgam.json` | «Титанический симбиот возникает из **слияния заражённых форм у сердца**. **Костяные пластины и кислота** меняются вместе с адаптацией Улья. Ослабленный, он **поглощает останки и малые формы**; берегитесь **ударной волны и едкой желчи**.» Категория «aberrations», образ «То, что стоит в соборе». |
| Advancement `amalgam_down` | «Сокрушить ядро» / «Cut the Core» → у моба есть **ядро**. |
| `AmalgamationHandler.java` | Заражённые (зомби) у **PulsingHeart** сливаются в амальгаму (Fusion). |
| `FleshAmalgamEntity.java` | HP **240**, босс-бар (RED, NOTCHED_10), урон 14, скорость 0.22. Retaliation: **acid / thorns / reflection** → костяные пластины и шипы лорно оправданы. |
| `FleshAmalgamAbilityGoal.java` | **SLAM** (ударная волна, триггер на **12-м тике = 0.6 с** анимации), **PULL** (притяжение щупальцами, 8-й тик), **BILE** (3 плевка кислотой, 8-й тик). |
| `AmalgamBiomassFeast.java` | При HP < **40%** жрёт биомассу, **+25 HP**. |
| jar `geo/entity/flesh_amalgam.geo.json` | IDENT `geometry.carnis.flesh_amalgam`, 128², 13 костей, 17 кубов — generic «голем из плоти», оранжевые глаза. |
| jar текстуры | flesh-рампа (84,40,54)→(209,144,130), glowmask **оранжевый** (255,92,57) 26 px. |

**Вывод:** старая модель — просто «голем из плоти» и не передаёт главного — **сплава нескольких поглощённых форм**.
Новая модель строится вокруг лора слияния.

## 2. Дизайн (лорно)

- **Сплав поглощённых форм:** главная голова + **2 полупоглощённые головы** (на плече и боку), разномастная
  плоть (`flesh2` — серее/пурпурнее старой плоти), **швы слияния** (`blood`) на корпусе и боку.
- **Асимметрия:** левая рука — гигантский **кулак-молот с костяными костяшками** (SLAM), правая — длинная **когтистая**.
- **Костяные пластины** (адаптация Улья): спина, плечо, бровь, колено, копыто, локоть + шипы (thorns-retaliation).
- **Открытое ЯДРО в груди** (`chest_eye`, циан) — «Сокрушить ядро».
- **Кислотный мешок** за спиной (`acid`, желудочный зелёный) + проток — BILE.
- **Многосегментные щупальца** с циан-кончиками — PULL.
- **Весь эмиссив циан #00FFFF** (директива `cyan_all`, заменяет оранжевый jar).

## 3. Совместимость (drop-in, Java не требуется)

- IDENT `geometry.carnis.flesh_amalgam` — **совпадает** с jar.
- Все **13 jar-костей сохранены** (root, pelvis, body, torso, heads, head, chest_eye, left_arm, right_arm,
  left_leg, right_leg, left_tendril, right_tendril) + новые дочерние для анимации (jaw, head2, head3, forearm_l,
  claw_r, tend_l2/3, tend_r2/3, plates, sac). Проверено: `jar_bones ⊆ new_bones = True`.
- **7 ключей анимаций** `animation.flesh_amalgam.{idle,walk,attack,slam,roar,hurt,death}` — **идентичны jar**
  (`anim keys match = True`), длины сохранены (idle 3.0, walk 1.0, attack 0.3, roar 1.1, slam 1.0, hurt 0.35, death 1.0).
  **slam-импакт ровно 0.6 с** = 12-й тик Java-триггера ударной волны.
- Атлас **256×256** (jar 128²): `FleshAmalgamModel extends GeoModel` читает размер из geo, хардкода нет → безопасно.
- Renderer пути: `geo/entity/flesh_amalgam.geo.json`, `textures/entity/flesh_amalgam.png`,
  `animations/entity/flesh_amalgam.animation.json` — совпадают.

## 4. Гейты

| Гейт | Результат |
|---|---|
| `geo_pairs_d5.py` | **Exit 0** — 0 видимых, 0 мёртвых (4 утопленных куба выдвинуты наружу, не удалены) |
| `alpha_audit.py --require-binary` | **Exit 0** (2 PNG) |
| `creature_shade_audit.py` | **Exit 0** — 1493 цвета, top **0.7%** (≤35%, ≥7) |
| Прозрачность в рабочих UV | **0 из 10750** |
| Связность | floating **[]** |
| Z-fighting | **0 пар** |
| Inflate | 0.0301–0.2502, **60/60 уникальных** |
| Эмиссив | **53 px, чистый циан #00FFFF** (глаза ×4, ядро, кончики щупалец, шов) |
| Анимации | 7 ключей, unknown_bones **[]** |
| UV overflow | **False** |
| `glow_check.py` | НЕПРИМЕНИМ (legacy-scope); конфликт Р-3/циан — флаг Интегратору, скрипт не редактировался |

## 5. Артефакты (SHA16)

| Файл | SHA16 |
|---|---|
| `models/flesh_amalgam.geo.json` | 1f474f8dc92a476a |
| `textures/flesh_amalgam.png` | 15a33c9b9349e411 |
| `textures/flesh_amalgam_glowmask.png` | 340ee6d1024a1024 |
| `animations/flesh_amalgam.animation.json` | f2769689386dabba |
| `previews/flesh_amalgam_overview.png` | d058e969470e1085 |

ZIP `Carnis_FleshAmalgam.zip` **36863 B**: 5 файлов по jar-путям + MANIFEST.
Генераторы: `04-artist/generators/flesh_amalgam.py`, `flesh_amalgam_preview.py`.
Превью: `previews/flesh_amalgam_overview.png` (6 панелей: 3/4, спереди, сзади, slam-импакт, roar, материалы),
`previews/flesh_amalgam_preview.png`.

## 6. Флаги Интегратору

- Drop-in, Java-правок не требуется. Статический эмиссив (`_e`/glowmask) — wiring на стороне Интегратора, как обычно.
- Эмиссив циан вместо оранжевого jar — директива `cyan_all` (приоритет над Р-3); legacy `glow_check.py` не редактировался.
- Моб не входил в реестр 16 существ 3.7.3 (`creature_registry.md`) — это отдельный босс; при желании внести в реестр.
