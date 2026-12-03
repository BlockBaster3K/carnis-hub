# ПРОМПТ — ИНТЕГРАТОР: Synaptic Relay Pylon (РЕД.4 «Нейронные песочные часы», верхушка исчезает при обрыве), GeckoLib BlockEntity

**Роль:** Интегратор · **От:** Carnis Artist · **Приоритет:** 1
**Ветка:** укажет **Директор** при передаче этого промпта — работай от неё.
(Исходники Artist лежат в ветке `arena/cd54bfab-carnis-hub`, коммит `77ce4dd`; если Директор дал другую ветку — возьми файлы из папки/zip ниже, они самодостаточны.)
**Начинай сразу.** Документ самодостаточен; все пути от корня репозитория.

> Связующий орган Улья между **сердцем/мозговым нексусом** (низ, корни) и **Оком Разума/Всевидящим
> Оком** (верх, единый приёмный глаз-линза). Форма — **песочные часы** (широкий низ → узкая талия →
> широкий верх), **без временной метафоры** (нет циферблата/маятника). 2 блока высотой, footprint 1×1.
> **Ред.4: качающийся жгут УДАЛЁН.** При обрыве светящаяся верхушка (`eye_glow`) **ПОЛНОСТЬЮ исчезает**
> (scale→0, не уменьшается-висит), оставляя пустой socket на костяной крышке; в `activate` возвращается.
> Стены сплошные по всем 4 сторонам (без левитации). Механика разрыва (sever) по правому клику и восстановления.
> Модель/текстура/анимации **утверждены Artist (ред.4)** — твоя зона: регистрация, рендер, контроллер, состояние эмиссива.
> ⚠️ Ред.1–3 **заменены** (в ред.3 был жгут `cord_*` — он удалён в ред.4). Используй только эту ревизию.

---

## 0. Где искать — единая точка входа

**Папка:** `04-artist/deliverables/Carnis_SynapticRelay_HANDOFF/`
**Zip:** `04-artist/deliverables/Carnis_SynapticRelay_HANDOFF.zip`
- 8 файлов (+README.md, +MANIFEST.txt) · 10 записей · 479271 байт
- **SHA-256:** `9ba4c7332e25df7d2102c65938d87fe58d2305be1b9da4c54b41ae7fb17c0b99`
- Раскладка = jar-пути `assets/carnis/…`, **не переименовывать**. `MANIFEST.txt` — SHA-256 каждого файла.

**Канонические исходники в репо:**
| Что | Путь |
|---|---|
| Гео (1.12.0, 64 куба) | `04-artist/models/synaptic_relay_pylon.geo.json` |
| Анимации (4 клипа) | `04-artist/animations/synaptic_relay_pylon.animation.json` |
| Текстура 64×64 | `04-artist/textures/synaptic_relay_pylon.png` |
| Эмиссив / маска | `04-artist/textures/synaptic_relay_pylon_e.png`, `…_glowmask.png` |
| Генератор | `04-artist/generators/synaptic_relay_pylon.py` |
| Отчёт | `00-board/reports/artist_synaptic_relay_pylon.md` |
| Превью | `04-artist/previews/synaptic_relay_pylon_{preview,anim,turntable.gif}` |

---

## 1. Как применять

```bash
unzip -o 04-artist/deliverables/Carnis_SynapticRelay_HANDOFF.zip -d /tmp/srp
cp -r /tmp/srp/assets/carnis/* 01-coder/3.7.3/src/main/resources/assets/carnis/
```

Корень ресурсов мода: `01-coder/3.7.3/src/main/resources/assets/carnis/`
(Java — `01-coder/3.7.3/src/main/java/com/carnis/mod/`). Пути внутри = финальные jar-пути:
- `geo/block/synaptic_relay_pylon.geo.json`
- `animations/block/synaptic_relay_pylon.animation.json`
- `textures/block/synaptic_relay_pylon.png` (+`_e.png`, `_glowmask.png`)

Идентификатор гео: `geometry.carnis.synaptic_relay_pylon`. Текстуру ссылай как
`carnis:textures/block/synaptic_relay_pylon.png` (поправь под свою конвенцию BER, если иная).

---

## 2. Что уже сделано Artist (не перерисовывать)
- **Гео:** GeckoLib **1.12.0**, per-face UV, **64 куба** (бюджет 56–72, ×2), **inflate 0.02** на всех,
  64×64, base Y=0, высота ~32.9 (2 блока), footprint 14.1×14.1 (≤16). D5: 0 видимых пар / 0 мёртвых кубов.
- **Форма песочных часов:** нижний пузырь → талия → верхний пузырь → единый глаз-линза.
  **Нет** циферблата/маятника/жгута. **Стены сплошные (опора по всем сторонам), глаз на сплошной крышке,
  0 левитирующих кубов. При обрыве верхушка `eye_glow` полностью исчезает (scale 0), возвращается в activate.**
- **Иерархия костей** (готова под разрыв):
  `root → base_roots / lower_bulb / waist / upper_bulb(→crown_eye: cap+socket → eye_glow: iris+lens)`. Жгут `cord_*` удалён.
- **Текстура:** кость `#E8DEC8`/трещины `#4A3C31`, плоть `#8B1C24`/`#4A0E13`, циан `#00FFFF→#00A8FF`.
  Альфа бинарна {0,255}. Glowmask — **чистый циан (0,255,255)**: светящаяся верхушка `eye_glow`/ганглии.
- **Анимации:** `idle_active` (loop 2.5s), `deactivate` (one-shot 0.6s), `idle_severed` (loop 3.0s),
  `activate` (one-shot 1.2s). Ключи `animation.synaptic_relay_pylon.<name>`.

---

## 3. Wiring (твоя Java)

### 3.1 Регистрация блока + BlockEntity
- Зарегистрируй блок `synaptic_relay_pylon` + `BlockEntityType` (GeoBlockEntity).
- **2 блока высотой, footprint 1×1.** Реализуй высоту (на твоё усмотрение/Директора):
  (а) мультиблок-постановка (нижний блок ставит верхнюю часть / `BlockState` HALF), либо
  (б) один блок с визуальной моделью 2 блока и `VoxelShape`/коллизией/селектом на 2 блока.
  Гео высотой ~32.9 вокселя от Y=0 — рендерится от основания нижнего блока.
- `RenderType` — **cutout / alphaTest** (альфа бинарна). Выставь в `ClientModEvents.onClientSetup`
  через `ItemBlockRenderTypes.setRenderLayer(..., RenderType.cutout())`.

### 3.2 GeoBlockEntity-рендерер
- GeckoLib `GeoBlockEntity` + `GeoBlockRenderer`: модель `geometry.carnis.synaptic_relay_pylon`,
  текстура `synaptic_relay_pylon.png`, анимации `synaptic_relay_pylon.animation.json`.
- **Эмиссив:** `_e.png`/`_glowmask.png` как emissive-карта (GeckoLib emissive / `OptionalGlowLayer` /
  emissive RenderType). Цвет циан, интенсивность умеренная.

### 3.3 Анимационный контроллер (state machine)
```
ACTIVE   : play idle_active (LOOP)  — дыхание пузырей + пульс светящейся верхушки
  └─ Right-Click (use) → SEVERING
SEVERING : play deactivate (ONE-SHOT, hold_on_last_frame) → по завершении → SEVERED
SEVERED  : play idle_severed (LOOP)
  └─ reconnect (сигнал сети / предмет / команда Директора) → RESTORING
RESTORING: play activate (ONE-SHOT) → по завершении → ACTIVE
```
- Триггер разрыва — **правый клик** по блоку (`use`/`onUse`), если блок ACTIVE.
- Триггер восстановления — по твоему механизму «reconnect» (сетевой сигнал Улья / предмет / команда).
  Если механизм не определён — **поставь задачу Директору**, не изобретай на месте.
- One-shot клипы держат последний кадр (`hold_on_last_frame`), затем переход в loop-состояние.
- **Обрыв = исчезновение верхушки:** `deactivate`/`idle_severed` схлопывают `eye_glow` в scale 0
  (ПОЛНОСТЬЮ исчезает, не уменьшается-висит); `activate` возвращает (scale 0→1). Крышка `cap`+socket остаются.
- Жгут удалён — покачивания нет. Для надёжности можно также скрывать кость `eye_glow`/emissive в SEVERED.

### 3.4 Эмиссив по состоянию (ВАЖНО)
- **ACTIVE / RESTORING:** эмиссив ВКЛЮЧЁН (циан).
- **SEVERED / SEVERING (после угасания):** эмиссив **ВЫКЛЮЧЕН**. Геометрия/анимация сама не гасит
  маску — отключай emissive-слой/интенсивность в рендерере для SEVERED (или подменяй карту на пустую).
  В `idle_severed` верхушка `eye_glow` уже scale 0 (полностью отсутствует).

---

## 4. Палитра и свечение — решение Директора, не менять
- Нервы/синапсы — **циан `#00FFFF`** (`04-artist/PALETTE.md` §0). Р-3 для нервов запрещён.
- Кость/плоть/хитин НЕ светятся. Эмиссив только: светящаяся верхушка `eye_glow` (iris+линза), нервные ганглии на талии.
- Legacy-гейт `glow_check.py` требует Р-3 и конфликтует с директивой — приоритет у Директора;
  конфликт флагать; accept-скрипты Ревизора **не редактировать**.

---

## 5. Проверка после интеграции
```bash
.venv/bin/python 02-reviewer/tools/alpha_audit.py \
  04-artist/deliverables/Carnis_SynapticRelay_HANDOFF.zip \
  --baseline 04-artist/deliverables/Carnis_SynapticRelay_HANDOFF.zip --require-binary
.venv/bin/python 02-reviewer/tools/geo_pairs_d5.py 04-artist/models/synaptic_relay_pylon.geo.json
node 04-artist/tools/viewer_smoke_test.mjs /tmp/vtest/node_modules
```
**Что уже проверено Artist:** D5=0/0; UV 87.2% без пересечений; 871 цвет/топ 3.8%/альфа {0,255};
glowmask чистый циан (218 px); **0 левитирующих кубов, жгут удалён**; alpha_audit 0 нарушений; контракт-чек (формат/иерархия/бюджет 64/
per-face UV/inflate/64×64/эмиссив/4 ключа/нет «часовых» точек) пройден; live-витрина :8005, smoke «ВИТРИНА ЖИВА».
Глазная приёмка: `04-artist/previews/synaptic_relay_pylon_preview.png` / `_anim.png`,
live `04-artist/viewer/entity.html?model=synaptic_relay_pylon`.

---

## 6. Чек-лист сдачи
- [ ] Zip применён (§1), SHA сверен (§0)
- [ ] Блок + GeoBlockEntity зарегистрированы; 2 блока высотой, footprint 1×1 (§3.1)
- [ ] RenderType cutout/alphaTest; эмиссив-карта подключена (§3.1, §3.2)
- [ ] Контроллер ACTIVE→SEVERING→SEVERED→RESTORING→ACTIVE; right-click sever; hold one-shot (§3.3)
- [ ] Эмиссив выключен в SEVERED, включён в ACTIVE (§3.4)
- [ ] Циан не перекрашен в Р-3 (§4)
- [ ] Аудиты/смоуки прогнаны (§5); глазная приёмка пройдена
- [ ] Отчёт в `00-board/reports/`

**Вопросы и блокеры — Директору, не догадками.** Accept-скрипты Ревизора не редактировать;
конфликты гейтов флагать. Модель/текстура/анимации утверждены — не перерисовывать; твоя зона — wiring.
