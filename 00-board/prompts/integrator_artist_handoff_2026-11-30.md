# ПРОМПТ — ИНТЕГРАТОР (сдача Artist 2026-11-30: BIOME BLOCK SUITE ред.3 + PARTICLES & FX SUITE)

**Роль:** Интегратор · **От:** Carnis Artist · **Приоритет:** 1 (обе сдачи утверждены Директором)
**Ветка:** `arena/cd54bfab-carnis-hub` · **Коммиты Artist:** `5522530` (блоки ред.3), `01deabe` (частицы)
**Начинай сразу.** Ассеты готовы и лежат в репо. Ниже — точные пути, что заменять, что добавлять, и что требует твоей Java.

> Документ самодостаточен: все пути от корня репозитория, ничего искать в чате не нужно.

---

## 0. Где искать

Корень ресурсов мода: **`01-coder/3.7.3/src/main/resources/assets/carnis/`**
Твоя рабочая Java: `01-coder/3.7.3/src/main/java/com/carnis/mod/`
Сгенерированные ресурсы (датоген): `01-coder/3.7.3/src/generated/resources/assets/carnis/`

### ⚠️ У двух пакетов РАЗНАЯ раскладка — не перепутай

| Пакет | Байт | Записей | Префикс внутри ZIP | Как класть |
|---|---:|---:|---|---|
| `04-artist/deliverables/Carnis_BiomeBlockSuite.zip` | 541 449 | 156 | `assets/carnis/textures/block/` | копировать **внутрь** `src/main/resources/assets/carnis/textures/block/` |
| `04-artist/deliverables/Carnis_ParticleFXSuite.zip` | 57 785 | 93 | `src/main/resources/assets/carnis/` | распаковать **поверх корня мода** `01-coder/3.7.3/` |

```bash
# блоки: префикс короче, распаковываем во временную папку и переносим
unzip -o 04-artist/deliverables/Carnis_BiomeBlockSuite.zip -d /tmp/blocks
cp /tmp/blocks/assets/carnis/textures/block/*.png \
   01-coder/3.7.3/src/main/resources/assets/carnis/textures/block/

# частицы: префикс полный, распаковка поверх корня мода
unzip -o 04-artist/deliverables/Carnis_ParticleFXSuite.zip -d 01-coder/3.7.3/
```

**SHA-256 для сверки:**
- блоки `a0caa1ba33555fed38ec040440c092680fc926c5af3cd6617757a800eefa49ee`
- частицы `8c44e500cf6c67bdc3cafa2bb1179e1a60f7edbd9dd2586bb878efa7fd4dfb10`

### Канонические исходники (если берёшь не из ZIP)

| Что | Путь |
|---|---|
| Текстуры блоков | `04-artist/textures/block/` |
| Текстуры частиц | `04-artist/textures/particle/` |
| JSON частиц | `04-artist/particles/` |
| Генератор блоков | `04-artist/generators/biome_block_suite.py` |
| Генератор частиц | `04-artist/generators/particle_fx_suite.py` |
| Отчёт по блокам | `00-board/reports/artist_biome_block_suite.md` |
| Отчёт по частицам | `00-board/reports/artist_particle_fx_suite.md` |
| Палитра (источник правды) | `04-artist/PALETTE.md` |

### Витрина для глазной проверки

```bash
.venv/bin/python 04-artist/tools/preview_server.py 8000 fx      # FX-дашборд
.venv/bin/python 04-artist/tools/preview_server.py 8000 blocks  # дашборд блоков
```
Отдаёт `04-artist/viewer/fx.html` и `blocks.html`. Превью-листы лежат в `04-artist/previews/`:
`biome_suite_tiling_8x8_random.png`, `biome_suite_variants.png`, `biome_suite_vs_jar.png`,
`fx_suite_sheets.png`, `fx_suite_inaction.png`.

---

## 1. Квадрант Плоти — ЗАМЕНА БЕЗ JAVA (делай первым)

**Что заменяет:** 16 существующих PNG в jar. Ничего регистрировать не нужно.

Блоки уже зарегистрированы в `init/ModBlocks.java` как `living_flesh`, `ossified_flesh`,
`fireproof_flesh`, `charred_flesh`. Датоген `datagen/ModBlockStateProvider.java`,
метод `fleshVariants()` (строка 75) строит **4 текстурных слота × 16 поворотов = 64 записи**
в blockstate, то есть игра уже выбирает вариант случайно.

| Файлы в пакете (16 шт.) | Куда |
|---|---|
| `living_flesh_0.png` … `living_flesh_3.png` | `…/textures/block/` (перезапись) |
| `ossified_flesh_0.png` … `_3.png` | там же |
| `fireproof_flesh_0.png` … `_3.png` | там же |
| `charred_flesh_0.png` … `_3.png` | там же |

Плюс `_e.png` и `_glowmask.png` на каждый слот (см. §4 — они пока инертны).

**Java, blockstate и модели НЕ меняются.** Перегенерация датогена не требуется.

### ⚠️ Важное следствие: канон выпадает вдвое чаще

ТЗ дало **3** текстуры на блок, а слотов в датогене **4**. Artist разложил их как
`(0, 1, 2, 0)` — слот `_3` дублирует канон. При 64 равновероятных записях это даёт:

| Вариант | Слоты | Вероятность |
|---|---|---|
| канон (`_block`) | `_0`, `_3` | **50 %** |
| вариант 1 (`_block_v1`) | `_1` | 25 % |
| вариант 2 (`_block_v2`) | `_2` | 25 % |

Три варианта на выбор:

1. **Оставить как есть** — ничего не делать. Разнообразие есть, но канон доминирует.
2. **Выровнять до 33/33/33** — в `fleshVariants()` поменять `for (int variant = 0; variant < 4; …)`
   на `< 3`, перегенерировать датоген. Слот `_3` останется в ресурсах неиспользованным.
   **Рекомендую этот вариант**, если Директор хочет равномерное разнообразие.
3. **Заказать 4-ю текстуру** — Artist добавит `_v3`, тогда 4 слота = 4 разных текстуры по 25 %.
   Это отдельная задача, требует решения Директора.

Artist не менял Java сам — это твоя зона.

---

## 2. Матрица конверсии + каноны — НОВЫЕ АССЕТЫ, нужна регистрация

**36 PNG** (12 наборов × 3 варианта) с именами `X.png`, `X_v1.png`, `X_v2.png`.
Эти имена **в jar отсутствуют** и ни на что не ссылаются. Их надо подключить.

| Набор (базовое имя) | Что это | Особые требования |
|---|---|---|
| `living_flesh_block` | живая плоть, канон ТЗ | дубль по смыслу для `living_flesh`; см. ниже |
| `ossified_flesh_block` | окостеневшая плоть | — |
| `fireproof_flesh_block` | огнеупорная плоть | — |
| `charred_flesh_block` | обугленная плоть | — |
| `veined_soil` | жилистая почва | новый блок |
| `porous_bone_block` | пористая кость | 100 % матовая, маска чёрная |
| `calcified_stone` | обызвествлённый камень | эмиссива нет |
| `necrotic_log_side` | кора некротического бревна | боковая грань |
| `necrotic_log_top` | спил бревна | верхняя/нижняя грань, `cube_column` |
| `spore_membrane_leaves` | споровая крона | **cutout**, альфа строго 0/255 |
| `flesh_membrane_block` | желатиновая мембрана | **translucent**, альфа 161…240 |
| `flesh_membrane_block_binary` | та же мембрана | **cutout**, альфа 0/255 — запасной вариант |

### Как подключать

**Квадрант (`*_block`)** — это канонические имена ТЗ. В игре квадрант уже работает через
слоты `_0.._3` (§1). Подключать `*_block` отдельными блоками **не нужно** — оставь их в
ресурсах как эталон/справочник, либо используй как источник для новых блоков, если решишь
расширять биом. Дублировать регистрации не надо.

**Часть 2 (8 наборов)** — блоков в `ModBlocks.java` нет. Нужно:
1. зарегистрировать блоки в `init/ModBlocks.java`;
2. добавить их в `datagen/ModBlockStateProvider.java`;
3. перегенерировать датоген (`runData`);
4. для разнообразия — повторить паттерн `fleshVariants()`, но на **3** варианта
   (`X`, `X_v1`, `X_v2`), чтобы не было перекоса из §1.

**Бревно** — модель `cube_column`: `side` = `necrotic_log_side`, `end` = `necrotic_log_top`.

**Мембрана** — в jar уже есть блок `hive_membrane` (`ModBlocks.java:131`) с моделью
`cube_all` и **без** render type, то есть непрозрачный. Два пути:
- переиспользовать `hive_membrane`: подменить её текстуру на `flesh_membrane_block`
  и выставить translucent;
- либо зарегистрировать новый блок.

Выставление слоя — в `client/ClientModEvents.java`, метод `onClientSetup` (строка 77),
там уже есть два вызова `ItemBlockRenderTypes.setRenderLayer` для слажда. Добавь по образцу:

```java
ItemBlockRenderTypes.setRenderLayer(ModBlocks.HIVE_MEMBRANE.get(), RenderType.translucent());
// для кроны и binary-мембраны:
ItemBlockRenderTypes.setRenderLayer(ModBlocks.SPORE_MEMBRANE_LEAVES.get(), RenderType.cutout());
```

⚠️ Если translucent не выставить, `flesh_membrane_block` будет выглядеть как грязное
непрозрачное стекло. Если нужен гарантированно cutout-рендер — бери
`flesh_membrane_block_binary`, у него альфа строго 0/255.

---

## 3. Частицы — текстуры и JSON кладутся, типы надо зарегистрировать

**Пакет распакован поверх корня мода (§0) даёт:**
- `…/assets/carnis/textures/particle/` — **86 PNG** (43 диффуза + 43 `_glowmask`);
- `…/assets/carnis/particles/` — **7 JSON**-дескрипторов формата 1.20.1.

43 диффуза = **11 спрайт-шитов/спрайтов** + **32 покадровых файла**.

| Категория | Шиты | Кадр | Кадров | JSON |
|---|---|---|---:|---|
| Споровая взвесь | `spore_drift.png` 8×8, `spore_drift_fade.png` 8×32 | 8×8 | 1 + 4 | `spore_drift.json` |
| Кислота | `acid_bubble.png` 16×96, `caustic_pop.png` 16×96 | 16×16 | 6 + 6 | `acid_bubble.json`, `caustic_pop.json` |
| Синаптический разряд | `synapse_spark_0..3.png` 8×8 | 8×8 | 4 спрайта | `synapse_spark.json` |
| Органический всплеск | `bio_splatter.png` 8×32 | 8×8 | 4 | `bio_splatter.json` |
| Ментальная волна | `psychic_shockwave.png` 16×64 | 16×16 | 4 | `psychic_shockwave.json` |
| Миазмы | `miasma_cloud.png` 16×128 | 16×16 | 8 | `miasma_cloud.json` |

### Почему кадры файлами, а не `.mcmeta`

JSON ссылается на **отдельные покадровые файлы** (`carnis:acid_bubble_0` … `_5`), а не на
полосу с анимацией. Причина: анимация атласа крутится по **общему времени**, поэтому все
пузыри в мире лопались бы синхронно. Список в `textures` vanilla читает как кадры
**по возрасту частицы** (`SpriteSet.get(age, lifetime)`) — так у каждой частицы свой
жизненный цикл. Полосы кадров сданы отдельно, как требует ТЗ, и в JSON не участвуют.

`synapse_spark.json` ссылается на все 4 спрайта — за свою жизнь разряд мерцает четырьмя
разными дугами.

### Что требует твоей Java

В `init/ModParticles.java` зарегистрированы только `biomass_spark` и `purifier_flame`.
Нужно добавить **7 типов** и повесить провайдеры:

```java
public static final RegistryObject<SimpleParticleType> SPORE_DRIFT =
        PARTICLES.register("spore_drift", () -> new SimpleParticleType(false));
// … acid_bubble, caustic_pop, synapse_spark, bio_splatter,
//    psychic_shockwave, miasma_cloud
```

Провайдеры — по образцу `client/particle/BiomassSparkParticle.java`. Регистрация —
`client/ClientModEvents.java`, метод `onRegisterParticles` (строка 69), через
`event.registerSpriteSet(ModParticles.X.get(), XParticle.Provider::new)`.

**Обязательно для светящихся частиц** (`synapse_spark`, `psychic_shockwave`):

```java
@Override public int getLightColor(float partialTick) { return 0xF000F0; }
@Override public ParticleRenderType getRenderType() {
    return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
}
```

Без fullbright дуги и кольцо будут тонуть в темноте биома — вся их выразительность
построена на самосвечении. Для остальных пяти типов fullbright не нужен.

⚠️ **`PARTICLE_SHEET_TRANSLUCENT` обязателен для всех шести категорий**: альфа мягкая
(Alpha Blending), на `PARTICLE_SHEET_OPAQUE` края станут рваными.

---

## 4. Свечение: что реально работает, а что инертно

Это самый важный технический флаг сдачи.

| Ассет | Кто читает маску | Статус |
|---|---|---|
| Сущности (`textures/entity/*_glowmask.png`) | `client/renderer/layer/OptionalGlowLayer.java` | **работает** |
| **Блоки** (`textures/block/*_e.png`, `*_glowmask.png`) | никто | **инертно** |
| **Частицы** (`textures/particle/*_glowmask.png`) | никто | **инертно** |

Проверено поиском по `01-coder/3.7.3/src/main/java`: обращений к `_glowmask` вне
`OptionalGlowLayer` нет, а `OptionalGlowLayer` — это `RenderLayer` **сущности**, для блоков
и частиц он не вызывается.

**Что это значит:**
- 52 `_e.png` + 52 `_glowmask.png` у блоков и 43 маски у частиц лежат как **задел** и как
  источник режима «СВЕЧЕНИЕ» в дашборде. Класть их можно и нужно (не мешают), но сами по
  себе они ничего не засветят.
- **Частицы** светятся через `getLightColor() = 0xF000F0` — см. §3, это твоя правка.
- **Блоки** для эмиссива требуют отдельного механизма (кастомный `RenderType` / шейдер /
  `BakedModel` с emissive quad). В 3.7.3 такого нет. Если Директор хочет светящиеся
  капилляры и жерла у блоков — это отдельная задача, ставь её Директору, не изобретай
  на месте. Циановые/Р-3 пиксели уже размечены в масках, размечать заново не придётся.

---

## 5. Палитра — решение Директора, не менять

**Свечение нервов и синапсов — ВСЕГДА циан `#00FFFF`.** Источник: `04-artist/PALETTE.md` §0
(постоянная директива). Р-3 `#FF5C39` допустим только для не-нервного свечения (жар).

ТЗ на частицы требовало Р-3 для `synapse_spark` и `psychic_shockwave`, что противоречило §0.
Конфликт вынесен Директору, решение — **циан**. Проверено: **Р-3 в пакете частиц 0 px**.

- Не перекрашивай циан в Р-3 «по тексту ТЗ» — это отменённый пункт.
- В блоках Р-3 используется законно: жерла огнеупорной плоти и тление обугленной — это жар,
  не нерв. Всего по 36 вариантам: циан 3223 px, Р-3 904 px, посторонних цветов 0.

---

## 6. Анимации

- **Блоки Плоти — статичны.** Решение Директора: анимации им не нужны. Все `.mcmeta`
  прошлой редакции удалены, кадров ровно 1. В jar у слотов `_0.._3` `.mcmeta` и так нет —
  удалять нечего.
- ⚠️ **НЕ трогай 5 чужих `.mcmeta`** в `textures/block/`: `nerve_pillar`, `sinew_spikes`,
  `stomach_pool`, `tainted_sludge_flow`, `tainted_sludge_still`. Они к этой сдаче
  не относятся и должны остаться анимированными.
- **Частицы — анимированы**, но не через `.mcmeta`, а через список кадров в JSON (§3).

---

## 7. Проверка после интеграции

```bash
# аудиты (accept-скрипты Ревизора НЕ редактировать)
.venv/bin/python 04-artist/tools/shade_density.py <zip>
.venv/bin/python 02-reviewer/tools/alpha_audit.py <zip> --baseline <baseline.zip>
.venv/bin/python tools/creature_shade_audit.py <zip> --tex-dir textures/block

# смоуки дашбордов
node 04-artist/tools/blocks_dashboard_smoke.mjs /tmp/vtest/node_modules   # ожидание 71/71
node 04-artist/tools/fx_dashboard_smoke.mjs /tmp/vtest/node_modules       # ожидание 125/125
```

**Что уже проверено Artist (можешь не повторять, но сверь после своих правок):**

| Проверка | Блоки | Частицы |
|---|---|---|
| `shade_density` | СХОДИТСЯ (52 диффуза) | СХОДИТСЯ (43 диффуза) |
| `alpha_audit` | АЛЬФА В ПОРЯДКЕ (156 PNG) | АЛЬФА В ПОРЯДКЕ (86 PNG) |
| `creature_shade_audit` | ВСЕ В НОРМЕ (52) | ВСЕ В НОРМЕ (43) |
| Худший шов / кросс-шов | 0.87 / 1.30 при пороге 1.35 | — |
| Одиночные пиксели | 0 | — |
| Посторонних цветов эмиссива | 0 | 0 |

**Известные конфликты гейтов (флаги, не ошибки сдачи):**
1. `tools/glow_check.py` — жёсткий ростер `infected_*`, блоки и частицы не принимает.
   Палитра свечения проверена отдельным прогоном, посторонних цветов нет.
2. `shade_density.py` считает `_e.png` диффузом и занижает плотность — гоняй его по
   **диффуз-онли** ZIP (без `_e` и `_glowmask`).
3. `PALETTE.md` §5 (альфа строго 0/255, ровно 7 цветов) **к частицам неприменим** по
   решению Директора: ТЗ требует Alpha Blending. Ядро частиц приведено к канонической
   рампе (154 px ядра, 0 вне рампы), гейт ≥7 цветов считается по всем видимым пикселям.
4. `creature_shade_audit.py` требует префикс `src/main/resources/` внутри ZIP и
   `--tex-dir textures/block` (или `textures/particle`).

---

## 8. Глазная приёмка в игре

1. **Квадрант:** поставь площадку 8×8 из каждого блока. Не должно быть видно ни шва,
   ни повторяющегося мотива, ни сетки полос каждые 64 px. Варианты должны чередоваться.
   Эталон — `04-artist/previews/biome_suite_tiling_8x8_random.png`.
2. **Слои:** на близком расстоянии видно, что тяжи лежат ДРУГ НА ДРУГЕ (тень под ближним),
   а не нарисованы в одной плоскости. Это главное требование ред.3.
3. **Мембрана:** просвечивает; если выглядит мутным непрозрачным стеклом — не выставлен
   translucent (§2).
4. **Крона:** сквозные дыры видны насквозь; если дыры чёрные — не выставлен cutout.
5. **Частицы:** дуги и кольцо светятся в темноте (fullbright, §3); пузыри лопаются
   **вразнобой**, а не синхронно; миазмы клубятся и петля не дёргается на стыке 7→0.
   Эталон — `04-artist/previews/fx_suite_inaction.png`.

---

## 9. Ранее сданные пакеты (уже переданы, не переделывать)

Если нужен полный контекст по остальным ассетам Художника — они в `04-artist/deliverables/`
и разобраны в предыдущем промпте: **`00-board/prompts/integrator_artist_handoff_2026-11-29.md`**
(нексус, посадка предметов, амальгама) и
`00-board/prompts/integrator_handoff_7pairs_fleshborn_infection.md` (пары мобов, инфекция).

Мастер-пакет со снапшотом: `Carnis_MasterOverhaul_HANDOFF.zip`.
⚠️ Нексус из `Carnis_HANDOFF_2026-11-28.zip` **устарел** (старая опора 1.5 блока) —
актуальный только в `Carnis_3.9.1_cerebral_nexus.zip`.

Эта сдача (§1–§6) их не пересекает: блоков Плоти и частиц в тех пакетах нет.

---

## 10. Чек-лист сдачи Интегратора

- [ ] 16 слотов квадранта перезаписаны, Java/blockstate не тронуты (§1)
- [ ] Решение по перекосу 50/25/25 принято и зафиксировано (§1)
- [ ] Часть 2: блоки зарегистрированы, датоген перегенерирован (§2)
- [ ] `translucent` для мембраны, `cutout` для кроны и binary (§2)
- [ ] 7 типов частиц зарегистрированы, провайдеры повешены (§3)
- [ ] `getLightColor() = 0xF000F0` у `synapse_spark` и `psychic_shockwave` (§3)
- [ ] `PARTICLE_SHEET_TRANSLUCENT` у всех шести категорий (§3)
- [ ] Вопрос об эмиссиве блоков поставлен Директору, если он нужен (§4)
- [ ] Циан не перекрашен в Р-3 (§5)
- [ ] 5 чужих `.mcmeta` целы (§6)
- [ ] Аудиты и смоуки прогнаны (§7)
- [ ] Глазная приёмка пройдена (§8)
- [ ] Отчёт в `00-board/reports/`

**Вопросы и блокеры — Директору, не догадками.** Accept-скрипты Ревизора не редактировать;
конфликты гейтов флагать, а не «чинить» подгонкой ассетов.
