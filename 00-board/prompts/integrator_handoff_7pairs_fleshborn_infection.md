# ПРОМПТ — ИНТЕГРАТОР (сдача Artist: 7 пар мобов + Плоторождённый + Амальгама Плоти + экран заражения)

**Роль:** Интегратор · **От:** Carnis Artist · **Приоритет:** 1
**Ветка:** `arena/cd54bfab-carnis-hub` · **HEAD Artist:** `21b8375`
**Начинай сразу.** Все ассеты лежат в репозитории и прошли гейты. Ниже — точные пути,
идентификаторы, ключи анимаций и **единственный блок, где без правок Java не заработает** (§3).

**Объём сдачи: 16 моделей мобов (80 файлов ассетов) + 11 файлов экрана заражения (120 кадров внутри плёнок).**

| Блок | Что | Моделей/файлов | Java нужна? |
|---|---|---|---|
| **A** | 7 пар заражённых мобов (A/B) | 14 моделей | регистрация сущностей + рендерер |
| **B** | `carnis_fleshborn` — Плоторождённый | 1 модель | регистрация + рендерер |
| **C** | Экран заражения: 10 стадий × 12 кадров | 10 плёнок + 1 одиночный оверлей | **ДА, 3 правки — §3.3** |
| **D** | `flesh_amalgam` — Амальгама Плоти | 1 модель | **НЕТ — чистый drop-in, §4** |

---

## 0. Где искать

Всё в этом же репозитории. Корень ресурсов мода: **`src/main/resources/assets/carnis/`**.
Твоя рабочая Java: `01-coder/<версия>/src/main/java/com/carnis/mod/` (актуальная версия — **`3.7.3`**).

**Все пакеты этого хэндоффа имеют layout `src/main/resources/assets/carnis/…`** —
распаковывай поверх корня мода, пути совпадают один-в-один.

⚠️ Старый мастер-хэндофф (`Carnis_HANDOFF_2026-11-28.zip`, `Carnis_MasterOverhaul_HANDOFF.zip`)
имеет другой layout — `assets/carnis/…` без префикса. К этой сдаче он **не относится**,
но если берёшь что-то оттуда — копируй поверх `src/main/resources/assets/carnis/`.

Канонические исходники (если берёшь не из ZIP): `04-artist/models/<имя>.geo.json`,
`04-artist/textures/<имя>{,_glowmask,_e}.png`, `04-artist/animations/<имя>.animation.json`.

---

## 1. БЛОК A — 7 пар заражённых мобов (14 моделей)

### 1.1. Пакеты

| Пара | Пакет в `04-artist/deliverables/` | Байт | Записей |
|---|---|---|---|
| Эндермен A/B | `Carnis_3.10.0_infected_enderman_AB.zip` | 52 102 | 11 |
| Слизень A/B | `Carnis_3.11.0_infected_slime_AB_binary.zip` ← **бери этот** | 71 998 | 11 |
| Поборник · Разбойник · Ведьма · Заклинатель · Разоритель (5 пар, 10 моделей) | `Carnis_3.12.0_infection_wave2_roster.zip` | 486 930 | 51 |

**SHA-256:**
```
7bba958ff542809474d9929b3e3145153e6436880e45214037fbde6187e078bb  Carnis_3.10.0_infected_enderman_AB.zip
19356487a30d64de1d8e8f7b312eab5fa212ff78b152b01576929bdff48316af  Carnis_3.11.0_infected_slime_AB_binary.zip
3779095c775a8c34d80c6be74bd79d2e4ae521127970be7448db7bb47c93c0af  Carnis_3.12.0_infection_wave2_roster.zip
```

⚠️ **Про слизня.** Есть два пакета. `Carnis_3.11.0_infected_slime_AB.zip` (123 346 B) —
версия с **полутоновой альфой** мембраны (локальное исключение из стандарта, требует
`entityTranslucent`). `…_binary.zip` — та же геометрия и анимации, полупрозрачность
заменена стохастическим дизерингом, **вся альфа 0/255**, проходит
`alpha_audit --require-binary`. **Рекомендую `_binary` + `entityCutout`** — он не
ломает проектный стандарт альфы. Если хочешь настоящую прозрачную мембрану — бери
первый и рендери через `entityTranslucent`, но тогда исключение надо согласовать с Ревизором.

### 1.2. Идентификаторы и ключи анимаций

Полный ключ — **`animation.<model>.<key>`**. Все `idle` и походные циклы `loop: true`,
боевые и `death` — `loop: false`. Сетка **20 fps**, все циклы замкнуты.

| Модель | IDENT | Кубов/костей | Атлас | Высота | Ключи анимаций |
|---|---|---|---|---|---|
| `infected_enderman` | `geometry.infected_enderman` | 63/83 | 128² | 3.04 | `idle`, `stalk_walk`, `chase_run`, `pounce_strike`, `death` |
| `infected_enderman_b` | `geometry.infected_enderman_b` | 66/87 | 128² | 3.17 | `idle`, `teleport_twitch`, `acoustic_pulse`, `death` |
| `infected_slime` | `geometry.infected_slime` | 80/88 | 128² | 1.31 | `idle`, `hop_move`, `gaze_attack`, `death` |
| `infected_slime_b` | `geometry.infected_slime_b` | 66/72 | 128² | 1.24 | `idle`, `hop_move`, `caustic_spew`, `rupture_death` |
| `infected_vindicator` | `geometry.infected_vindicator` | 69/85 | 128² | 2.24 | `idle`, `charge_run`, `overhead_cleave`, `death` |
| `infected_vindicator_b` | `geometry.infected_vindicator_b` | 80/97 | 128² | 2.31 | `idle`, `sprint`, `scissor_flurry`, `death` |
| `infected_pillager` | `geometry.infected_pillager` | 63/79 | 128² | 2.12 | `idle`, `aim_charge`, `shoot_recoil`, `death` |
| `infected_pillager_b` | `geometry.infected_pillager_b` | 65/86 | 128² | 2.25 | `idle`, `scatter_blast`, `death` |
| `infected_witch` | `geometry.infected_witch` | 77/101 | 128² | 2.75 | `idle`, `vent_miasma`, `staff_hex`, `death` |
| `infected_witch_b` | `geometry.infected_witch_b` | 72/94 | 128² | 2.75 | `idle`, `acid_lob`, `death` |
| `infected_evoker` | `geometry.infected_evoker` | 100/132 | 128² | 2.74 | `idle`, `cast_tendrils`, `death` |
| `infected_evoker_b` | `geometry.infected_evoker_b` | 93/124 | 128² | 2.21 | `idle`, `puppet_channel`, `death` |
| `infected_ravager` | `geometry.infected_ravager` | 109/132 | 256² | 2.73 | `idle`, `ram_charge`, `gore_buck`, `death` |
| `infected_ravager_b` | `geometry.infected_ravager_b` | 138/171 | 256² | 3.25 | `idle`, `siege_brace`, `volley_fire`, `death` |

⚠️ **Слизень B:** клип смерти называется **`rupture_death`**, а не `death`. Не промахнись.

### 1.3. Роли вариантов (для боевой логики)

| Пара | A | B |
|---|---|---|
| Эндермен | **Rift Stalker** — сверхскоростной охотник, квадропедальная кинематика | **Void Resonator** — пси-кастер, координатор роя |
| Слизень | **Ocular Gazer** — сенсорно-псионический ретранслятор | **Caustic Polyp** — зональный химический деструктор / мобильная мина |
| Поборник | **Grave Cleaver** — штурмовик прорыва | **Twin Reaver** — дуэлянт-ножницы |
| Разбойник | **Needle Arbalest** — снайпер | **Spore Scatterer** — AOE-разброс |
| Ведьма | **Miasma Incubator** — зональный дебаффер | **Caustic Spitter** — кислотная артиллерия |
| Заклинатель | **Tendril Weaver** — территориальный командир | **Neural Puppeteer** — ментальный манипулятор |
| Разоритель | **Brood Juggernaut** — таран | **Spined Siege Borer** — осадная био-артиллерия |

### 1.4. Фазы для привязки урона/снарядов

| Клип | Момент события |
|---|---|
| `shoot_recoil` (pillager A) | отдача **0.05 s**, окно попадания в начале |
| `scatter_blast` (pillager B) | выброс **0.40 s** |
| `acid_lob` (witch B) | навес **0.50 s** |
| `cast_tendrils` (evoker A) | раскрытие спиц **1.10 s** |
| `puppet_channel` (evoker B) | удержание канала, пик **1.20 s** |
| `ram_charge` / `gore_buck` (ravager A) | таран **0.35 s** / подброс **0.35 s** |
| `siege_brace` / `volley_fire` (ravager B) | стационар к **1.10 s**; 8 игл с шагом **0.17 s** от **0.10 s**, залп целиком **1.60 s** |

### 1.5. Эмиссив блока A

- Эндермен и слизень — **один цвет Р-3 `#FF5C39`**.
- Волна 2 (10 моделей) — **два цвета в одной маске**: Р-3 `#FF5C39` + циан `#00FFFF`.
  `OptionalGlowLayer` берёт маску как `emissiveMap`, поэтому оба цвета работают без правок.
- Альфа масок строго 0/255 у всех 14.

**Отчёты:** `artist_infected_enderman_AB.md`, `artist_infected_slime_AB.md`,
`artist_infection_wave2_roster.md` (10 разделов, §8 — обвязка).

---

## 2. БЛОК B — `carnis_fleshborn` (Плоторождённый)

**Пакет:** `04-artist/deliverables/Carnis_3.13.0_carnis_fleshborn.zip` — **18 179 B**, 6 записей.
**SHA-256:** `7fc82da1f49d116ba976bbfb10e825f19ccab330517bf5a2d29411dbf81c911a`
(упаковка детерминированная — SHA воспроизводим при пересборке).

| Параметр | Значение |
|---|---|
| IDENT | **`geometry.carnis_fleshborn`** |
| Ключи | `animation.carnis_fleshborn.{idle,walk,run,attack_slash,death}` |
| Кубов / костей | **55 / 79** |
| Атлас | **64×64**, тексель 1:1, per-face UV, заполнение 70.0 % |
| Высота | **2.06 блока** (2.06 × 0.68 × 0.55) |
| Эмиссив | **91 px, строго циан `#00FFFF` (0,255,255)** |
| Анимации | 5 клипов / **444 ключа**, сетка 20 fps, 0 незамкнутых loop |
| Ванильные доноры | **0** — модель построена с нуля |

**Длительности:** `idle` 2.5 loop · `walk` 1.0 loop · `run` 0.6 loop · `attack_slash` 0.8 one-shot · `death` 1.2 one-shot.

### 2.1. ⚠️ Цвет свечения изменён — не возьми старую версию

Исходное ТЗ требовало Р-3 `#FF5C39`. **Директор отменил это 2026-11-29**: Плоторождённый
переведён на **циан `#00FFFF`**, единый с волной 2 и Нексусом. Если у тебя в jar лежит
маска с оранжевым — она устарела, замени из пакета выше.

### 2.2. Угасание эмиссива в `death`

В ассетах угасание **геометрическое**: `scale` светящихся костей (`face_slit`,
`synapse_1/2`, `blade_groove_l/r`) идёт 1 → 1.1 (вспышка 0.35 s) → 0.55 (0.70 s) → **0.08** (1.20 s).
Это работает без Java. **Плавный яркостный fade — твоя зона:** добавь uniform в
`OptionalGlowLayer` и гаси его по прогрессу клипа `death`. В витрине это показано
чекбоксом «затухание эмиссива в death» (по умолчанию выключен, чтобы видеть ассет как есть).

### 2.3. Иерархия костей (если делаешь привязку эффектов к костям)

```
root → pelvis → spine_lower → spine_upper → chest_torso
                                 ├── neck → head_mask → occipital_tendrils
                                 ├── arm_left_shoulder → arm_left_elbow → hand_left_blade → blade_l
                                 └── arm_right_shoulder → arm_right_elbow → hand_right_blade → blade_r
       pelvis → leg_left_thigh → leg_left_knee → leg_left_foot → spur_l
       pelvis → leg_right_thigh → leg_right_knee → leg_right_foot → spur_r
```

Точки для партиклов: `face_slit` (лицевая расщелина), `synapse_1/2` (спина),
`blade_groove_l/r` (кромки серпов), `spur_l/r` (пяточные шпоры при спринте).

**Отчёт:** `00-board/reports/artist_carnis_fleshborn.md` (12 разделов).

---

## 3. БЛОК C — экран заражения

### 3.1. Два пакета

| Пакет | Байт | Что | Статус |
|---|---|---|---|
| `Carnis_InfectionOverlay_Revamp.zip` | 101 637 | одиночный `vein_overlay.png`, процедурная капиллярная сеть | **принят**, замена без Java |
| `Carnis_InfectionStages_10x.zip` | 10 886 934 | **10 стадий × 12 кадров = 120 кадров** | ассеты сданы, **нужны 3 правки Java** |

**SHA-256:**
```
eb83ac16a7df5531e049601db270ee788c36c86f856761e9a41889274602b86c  Carnis_InfectionOverlay_Revamp.zip
0280321db5e6d07be11fc16643afc5b824128370c6f38a59e47336716ab6212f  Carnis_InfectionStages_10x.zip
```

Целевые пути (совпадают с layout пакета):
```
src/main/resources/assets/carnis/textures/misc/vein_overlay.png          ← одиночный (принят)
src/main/resources/assets/carnis/textures/misc/vein_overlay_s01.png … s10.png  ← стадии
```

Каждая стадия — вертикальная киноплёнка **256 × 3072** (12 кадров по 256²).
Стадия N+1 **строго содержит** стадию N (гейт containment = 1.0000 на всех 9 переходах),
сосуды созревают по толщине и яркости. Одиночный `vein_overlay.png` не тронут.

### 3.2. ⚠️ Почему `.png.mcmeta` нет и не будет

Ванильная анимация через `.png.mcmeta` работает **только для спрайтов атласа**
(`TextureAtlasSprite`). Здесь `guiGraphics.blit(ResourceLocation, …)` биндит
`SimpleTexture` через `TextureManager` — **mcmeta игнорируется**. Кадры листает Java.
Проверено по коду контракта. Не пытайся добавить mcmeta — он ничего не даст.

### 3.3. Три правки Java — БЕЗ НИХ СТАДИИ НЕ ЗАРАБОТАЮТ

Файл: **`01-coder/3.7.3/src/main/java/com/carnis/mod/client/gui/InfectionVeinsOverlay.java`**
Номера строк — по текущему состоянию файла, чтобы не искать вслепую:
`infectionLevel` — строка **40**, гейт стадии — **42**, `level` — **46**,
`normalizedInfection` — **61**, `baseAlpha` — **66**, `TEXTURE_SIZE = 256` — **23**.

**Правка 1 — гейт стадии прячет оверлей ниже 25 %.**
Сейчас:
```java
if (com.carnis.mod.client.data.ClientInfectionData.stage() < 2) return;
```
`PlayerInfectionManager.stage(points)`: `1` при `<25`, `2` при `<50`, `3` при `<90`, иначе `4`.
Значит при 1–24 % оверлей не рисуется вообще — стадии 1 и 2 показать нечем.
```java
// ЗАМЕНИТЬ на:
if (infectionLevel <= 0.0F) return;
```

**Правка 2 — пол альфы, иначе младшая стадия невидима.**
Сейчас `baseAlpha = normalizedInfection`: при 5 % → `a ≈ 0.043`, картинку физически не видно.
```java
// БЫЛО: float baseAlpha = normalizedInfection;
float baseAlpha = 0.24F + 0.76F * normalizedInfection;
```

**Правка 3 — выбор стадии и листание кадров.**
```java
private static final int BANDS = 10;
private static final int FRAMES = 12;
private static final int TICKS_PER_FRAME = 3;
private static final int FRAME_H = 256;
private static final int STRIP_H = FRAME_H * FRAMES;   // 3072

private static final ResourceLocation[] VEINS = new ResourceLocation[BANDS];
static {
    for (int i = 0; i < BANDS; i++) {
        VEINS[i] = new ResourceLocation(CarnisMod.MOD_ID,
                String.format("textures/misc/vein_overlay_s%02d.png", i + 1));
    }
}
```
В `render(...)`:
```java
int band = Mth.clamp((int) Math.ceil(infectionLevel / 10.0F), 1, BANDS);
long ticks = (long) Math.floor(level.getGameTime() + partialTick);
int frame = (int) Math.floorMod(ticks / TICKS_PER_FRAME, (long) FRAMES);
```
Оба прохода (розовый и тяжёлый) блитят **одну и ту же** плёнку с тем же кадром:
```java
private static void blitFullScreen(GuiGraphics g, int sw, int sh,
                                   ResourceLocation tex, int frame) {
    g.blit(tex, 0, 0, sw, sh,
           0.0F, frame * FRAME_H,          // u, v — смещение по кадру
           TEXTURE_SIZE, FRAME_H,          // ширина/высота области кадра
           TEXTURE_SIZE, STRIP_H);         // полные размеры плёнки
}
```
Зелёная вспышка (`stage >= 3`) и затемнение на 100 % остаются как есть.

**Отчёты:** `artist_infection_overlay.md` (одиночный), `artist_infection_stages.md`
(§2 — этот патч целиком, с доказательством пола альфы `infection_stages_alpha.png`).

---

## 4. БЛОК D — `flesh_amalgam` (Амальгама Плоти): DROP-IN, Java НЕ меняется

**Этот блок был пропущен в первой версии промпта — отсюда модель и не попала в сборку.**

**Пакет:** `04-artist/deliverables/Carnis_FleshAmalgam.zip` — **36 863 B**, 6 записей.
**SHA-256:** `a205f84122956346ea773540b4441670f393a356bb055d23ad23297d8c7de733`

### 4.1. Почему это чистая замена файлов, без единой строки Java

Сверено с jar версии **3.7.3** попунктно:

| Что | jar 3.7.3 (сейчас в моде) | Новая модель | Вывод |
|---|---|---|---|
| IDENT | `geometry.carnis.flesh_amalgam` | **тот же** | регистрация не меняется |
| `format_version` | `1.12.0` | `1.12.0` | парсер тот же |
| Кубов / костей | 18 / 13 | **60 / 84** | все 13 jar-костей **сохранены**, +71 новая |
| Атлас | 128² | **256²** | текстура в пакете того же размера |
| Ключи анимаций | idle, walk, attack, roar, slam, hurt, death | **те же 7** | контроллеры не меняются |
| Альфа | — | строго **0/255** | `entityCutout` подходит |

`FleshAmalgamModel.java` ссылается **только на три пути файлов** — ровно те, что лежат
в пакете. `FleshAmalgamRenderer.java` уже содержит `addRenderLayer(new OptionalGlowLayer<>(this))`.
`FleshAmalgamEntity.java` вызывает `animation.flesh_amalgam.{idle,walk,attack,slam,roar,hurt,death}` —
все семь ключей в новом ассете есть, совпадение 1:1. **Править Java не нужно.**

### 4.2. Что заменять (4 файла + алиас)

| Из пакета | Куда в моде |
|---|---|
| `geo/entity/flesh_amalgam.geo.json` | `src/main/resources/assets/carnis/geo/entity/flesh_amalgam.geo.json` |
| `textures/entity/flesh_amalgam.png` | `…/textures/entity/flesh_amalgam.png` |
| `textures/entity/flesh_amalgam_glowmask.png` | `…/textures/entity/flesh_amalgam_glowmask.png` |
| `animations/entity/flesh_amalgam.animation.json` | `…/animations/entity/flesh_amalgam.animation.json` |
| `textures/entity/flesh_amalgam_e.png` | legacy-алиас, обнови если есть в jar |

⚠️ **Текстура обязательно вместе с geo.** Атлас вырос 128² → 256²: если заменить только
geo, модель развернётся по старым UV и будет выглядеть рассыпанной.

### 4.3. Побочный эффект: чинится нарушение палитры

В jar glowmask Амальгамы содержит **три посторонних цвета**: `#FB5630` (18 px),
`#FF3835` (4 px), `#FF4C39` (4 px) — ни один не равен Р-3. Новая маска — **строго
циан `#00FFFF`, 53 px**, альфа 0/255. Замена приводит моба к проектному стандарту.

### 4.4. Что изменилось по лору

Старая модель — generic «голем из плоти». Новая построена вокруг **сплава поглощённых
форм** (Patchouli `research_journal/ru_ru/entries/amalgam.json`): главная голова +
**2 полу-поглощённые** (`head2`, `head3`), челюсть (`jaw`), костяные пластины под
кислотную/шиповую отдачу, кислотный мешок на спине, щупальца из 3 звеньев.
Высота **2.69 блока**, габарит 1.97 × 2.69 × 1.06.

Точки для партиклов, если понадобятся: `chest_eye` (ядро), `head2`/`head3`
(поглощённые головы), `jaw`, `tend_l3`/`tend_r3` (кончики щупалец).

**Фазы способностей уже совпадают с Java:** `slam` — импакт на **0.60 s**
(`FleshAmalgamAbilityGoal` триггерит на 12-м тике), `roar` — раскрытие челюстей,
пик 0.55 s. Ничего пересчитывать не нужно.

**Отчёт:** `00-board/reports/artist_flesh_amalgam.md`.
**Рендеры:** `04-artist/previews/flesh_amalgam_clean_poses.png` (чистый, без каркаса —
так модель выглядит в игре), `flesh_amalgam_overview.png` (с каркасом, для проверки UV).
**Гейт:** `geo_pairs_d5` по новой geo — **Exit 0**.

---

## 5. Общая Java-обвязка для мобов

Рендер — **`GeoEntityRenderer` + `OptionalGlowLayer`**, как на уже принятых
`infected_enderman` / `infected_slime`.

- **`_glowmask.png` обязателен.** `OptionalGlowLayer` берёт путь диффуза и дописывает
  `_glowmask.png`. Без файла свечения не будет.
- **`_e.png` — legacy-алиас**, слой его не читает. Обнови, если он есть в jar,
  чтобы не остался старый цвет (особенно у Плоторождённого — см. §2.1).
- **Формат геометрии** `1.12.0`, per-face UV (у 8 легаси-мобов box-UV — они не в этой сдаче).
- **Анимации** формат `1.8.0`, GeckoLib, сетка 20 fps.

⚠️ **Префикс IDENT неоднороден — не угадывай, бери из таблиц:**
- блоки A и B (15 моделей): **`geometry.<model>`** (например `geometry.carnis_fleshborn`);
- блок D, Амальгама: **`geometry.carnis.flesh_amalgam`** — с `.carnis.` внутри, как в jar;
- Нексус из прошлого хэндоффа: `geometry.carnis.cerebral_nexus` — тоже с `.carnis.`.

⚠️ **Наклоны только анимацией.** Покоящаяся геометрия осевая: `geo_pairs_d5` строит AABB
без учёта rotation костей. Хищная стойка Плоторождённого и наклон 25° в спринте приходят
из `idle`/`run`, а не из geo. Если рендеришь модель без анимации — она будет стоять смирно.

---

## 6. Как перепроверить гейты (все должны быть Exit 0)

Из корня репозитория, интерпретатор **`.venv/bin/python`**:

```bash
# геометрия — по каждой модели
.venv/bin/python 02-reviewer/tools/geo_pairs_d5.py 04-artist/models/carnis_fleshborn.geo.json
.venv/bin/python 02-reviewer/tools/geo_pairs_d5.py 04-artist/models/flesh_amalgam.geo.json

# альфа по пакету
.venv/bin/python 02-reviewer/tools/alpha_audit.py \
  04-artist/deliverables/Carnis_3.13.0_carnis_fleshborn.zip \
  --baseline 04-artist/deliverables/Carnis_3.13.0_carnis_fleshborn.zip --require-binary

# Плоторождённый целиком (иерархия, тексель 1:1, циан, 20 fps, замкнутость)
.venv/bin/python 04-artist/generators/fleshborn_gate.py
.venv/bin/python 04-artist/generators/fleshborn_gate.py 04-artist/deliverables/Carnis_3.13.0_carnis_fleshborn.zip

# волна 2 — свечение (двухцветная маска)
.venv/bin/python 04-artist/generators/wave2_glow_gate.py
```

⚠️ **Два гейта структурно не принимают новые сущности** и это НЕ дефект ассетов:
`tools/glow_check.py` держит жёсткий ростер A4-p7 и «ровно 7 цветов»;
`check_entities_tz3_rev31.py` — хардкод GLB-партии `b017–b019`. Артист accept-скрипты
не правит, поэтому переносимые критерии воспроизведены в `wave2_glow_gate.py` и
`fleshborn_gate.py`. Предложение Ревизору по параметризации — §9 отчёта Плоторождённого.

---

## 7. Витрина — посмотреть глазами до внедрения

Панель превью Arena → **Carnis 3D Viewer :8000**. Открывает **Амальгаму Плоти**,
в выпадающем списке — **все 44 модели** репозитория, включая все 16 из этой сдачи.
Точка входа задаётся аргументом: `preview_server.py 8000 <модель>`.
Покадровый слайдер, скорость, яркость эмиссива, каркас, 4 ракурса; пробел — пауза,
←/→ — шаг 0.05 s (кадр сетки 20 fps).

Запуск, если сервер не поднят:
```bash
.venv/bin/python 04-artist/tools/preview_server.py 8000
```

Математика витрины сверена с офлайн-рендерером: `viewer_pose_check.py` гоняет настоящий
`three.module.js` через Node — **44/44 модели, расхождение ≤ 2.8e-14**. То есть витрина
показывает ровно ту геометрию, которую принял Д5.

Дашборды-рендеры: `04-artist/previews/<model>_AB_dashboard.png` (пары),
`carnis_fleshborn_dashboard.png`, `infection_wave2_roster_overview.png` (+ облегчённые
JPEG и 2 половинки PNG, если GitHub не отдаёт большой PNG).

---

## 8. Что НЕ брать

- `Carnis_HANDOFF_2026-11-28.zip` / `deliverables/HANDOFF_2026-11-28/` — замороженный
  снапшот со **старой** опорой Нексуса (1.5 блока). Актуальный Нексус —
  `Carnis_3.9.1_cerebral_nexus.zip`, см. прошлый промпт `integrator_artist_handoff_2026-11-29.md`.
- `Carnis_3.11.0_infected_slime_AB.zip` — только если согласовал полупрозрачность (§1.1).
- Любые `*_preview.geo.json` в `04-artist/previews/` — это превью-артефакты, не ассеты.
- Маска Плоторождённого с оранжевым свечением — устарела (§2.1).

---

## 9. Чеклист приёмки

- [ ] 14 моделей блока A распакованы, сущности зарегистрированы, IDENT из §1.2.
- [ ] Слизень B: клип смерти `rupture_death`, не `death`.
- [ ] Плоторождённый распакован, IDENT `geometry.carnis_fleshborn`, свечение **циан**.
- [ ] У всех 16 моделей есть `_glowmask.png` рядом с диффузом.
- [ ] `_e.png` обновлён там, где он был в jar (иначе останется старый цвет).
- [ ] **Амальгама: geo + текстура 256² + glowmask + анимации заменены ВМЕСТЕ** (§4.2).
- [ ] Амальгама в игре: сплав поглощённых форм, циан-ядро, не старый «голем из плоти».
- [ ] Одиночный `vein_overlay.png` заменён.
- [ ] 10 плёнок `vein_overlay_s01…s10.png` лежат в `textures/misc/`.
- [ ] **Три правки `InfectionVeinsOverlay.java` внесены** (§3.3) — иначе стадии мертвы.
- [ ] Проверено в игре: при 5 % заражения оверлей **виден** (правки 1 и 2).
- [ ] Проверено в игре: капилляры пульсируют, на 100 % — полная картина.
- [ ] Наклоны корпуса берутся из анимаций, не из geo (§5).
- [ ] Опционально: яркостный fade эмиссива в `death` Плоторождённого (§2.2).

**Вопросы по ассетам — Артисту. Java — твоя зона, Артист её не правит.**
