# ПРОМПТ — ИНТЕГРАТОР: Synaptic Relay Pylon (Neural Chronometer), GeckoLib BlockEntity

**Роль:** Интегратор · **От:** Carnis Artist · **Приоритет:** 1
**Ветка:** `arena/cd54bfab-carnis-hub` (Директор укажет её тебе; работай от неё)
**Начинай сразу.** Документ самодостаточен; все пути от корня репозитория.

> Стационарный BlockEntity Улья, 2 блока высотой, «биологические напольные часы»: кость/хитин +
> мышца + циан-нерв. Ретранслятор связи для Mind Eye / All-Seeing Eye. Механика разрыва нерва
> (sever) по правому клику и восстановления. Модель/текстура/анимации **утверждены Artist** —
> твоя зона: регистрация, рендер, анимационный контроллер, состояние эмиссива.

---

## 0. Где искать — единая точка входа

**Папка:** `04-artist/deliverables/Carnis_SynapticRelay_HANDOFF/`
**Zip:** `04-artist/deliverables/Carnis_SynapticRelay_HANDOFF.zip`
- 8 файлов (+README.md, +MANIFEST.txt) · 10 записей · 428791 байт
- **SHA-256:** `460511b810a6d077c88d763927adf28fcf4c76ff858278bd7faecad87098c4dd`
- Раскладка = jar-пути `assets/carnis/…`, **не переименовывать**. `MANIFEST.txt` — SHA-256 каждого файла.

**Канонические исходники в репо:**
| Что | Путь |
|---|---|
| Гео (1.12.0, 33 куба) | `04-artist/models/synaptic_relay_pylon.geo.json` |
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

Идентификатор гео: `geometry.carnis.synaptic_relay_pylon`. Текстуру в рендерере ссылай как
`carnis:textures/block/synaptic_relay_pylon.png` (путь поправь под свою конвенцию BER, если она иная).

---

## 2. Что уже сделано Artist (не перерисовывать)
- **Гео:** GeckoLib **1.12.0**, per-face UV, **33 куба** (бюджет 28–36), **inflate 0.02** на всех,
  64×64, base Y=0, высота ~32.8 (2 блока), footprint 13×13 (≤16). D5: 0 видимых пар / 0 мёртвых кубов.
- **Иерархия костей** (готова под разрыв):
  `root → base_roots / rib_cage / clock_crown(→dial_core) / neural_cord_anchor(→cord_upper, cord_lower)`.
- **Текстура:** кость `#E8DEC8`/трещины `#4A3C31`, плоть `#8B1C24`/`#4A0E13`, циан `#00FFFF→#00A8FF`.
  Альфа бинарна {0,255}. Glowmask — **чистый циан (0,255,255)**, только линза/нить/узлы циферблата.
- **Анимации:** `idle_active` (loop 2.5s), `deactivate` (one-shot 0.6s), `idle_severed` (loop 3.0s),
  `activate` (one-shot 1.2s). Ключи `animation.synaptic_relay_pylon.<name>`.

---

## 3. Wiring (твоя Java)

### 3.1 Регистрация блока + BlockEntity
- Зарегистрируй блок `synaptic_relay_pylon` + `BlockEntityType` (GeoBlockEntity).
- **2 блока высотой, footprint 1×1.** Реализуй высоту одним из способов (на твоё усмотрение/Директора):
  (а) мультиблок-постановка (нижний блок ставит верхнюю часть / `BlockState` HALF), либо
  (б) один блок с визуальной моделью 2 блока и `VoxelShape` высотой 2, коллизия/селект на 2 блока.
  Гео уже высотой ~32.8 вокселя от Y=0 — рендерится от основания нижнего блока.
- `RenderType` — **cutout / alphaTest** (альфа бинарна). Выставь в `ClientModEvents.onClientSetup`
  через `ItemBlockRenderTypes.setRenderLayer(..., RenderType.cutout())`.

### 3.2 GeoBlockEntity-рендерер
- GeckoLib `GeoBlockEntity` + `GeoBlockRenderer`: модель `geometry.carnis.synaptic_relay_pylon`,
  текстура `synaptic_relay_pylon.png`, анимации `synaptic_relay_pylon.animation.json`.
- **Эмиссив:** подключи `_e.png`/`_glowmask.png` как emissive-карту (GeckoLib emissive /
  `OptionalGlowLayer` / emissive RenderType). Цвет циан, интенсивность умеренная.

### 3.3 Анимационный контроллер (state machine)
```
ACTIVE   : play idle_active (LOOP)
  └─ Right-Click (use) → SEVERING
SEVERING : play deactivate (ONE-SHOT, hold_on_last_frame) → по завершении → SEVERED
SEVERED  : play idle_severed (LOOP)
  └─ reconnect (сигнал сети / предмет / команда Директора) → RESTORING
RESTORING: play activate (ONE-SHOT) → по завершении → ACTIVE
```
- Триггер разрыва — **правый клик** по блоку (`use`/`onUse`), если блок ACTIVE.
- Триггер восстановления — по твоему механизму «reconnect» (сетевой сигнал Улья / предмет /
  команда). Если механизм не определён — **поставь задачу Директору**, не изобретай на месте.
- One-shot клипы держат последний кадр (`hold_on_last_frame`), затем переход в loop-состояние.
- Маятник качается поворотом `neural_cord_anchor` (±15° roll) — уже в `idle_active`.
- Разрыв анимирует `cord_upper` (вверх/скручивается) и `cord_lower` (падает/висит) независимо.

### 3.4 Эмиссив по состоянию (ВАЖНО)
- **ACTIVE / RESTORING:** эмиссив ВКЛЮЧЁН (циан).
- **SEVERED / SEVERING (после угасания):** эмиссив **ВЫКЛЮЧЕН**. Геометрия/анимация сама по себе
  не гасит маску — отключай emissive-слой/интенсивность в рендерере для состояния SEVERED
  (или подменяй emissive-карту на пустую). В `idle_severed` линза уже scale→0.05 (визуально погасшая).

---

## 4. Палитра и свечение — решение Директора, не менять
- Нервы/синапсы — **циан `#00FFFF`** (`04-artist/PALETTE.md` §0). Р-3 для нервов запрещён.
- Кость/плоть/хитин НЕ светятся. Эмиссив только: линза `dial_core`, нить `cord_upper/lower`, узлы циферблата.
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
**Что уже проверено Artist:** D5=0/0; UV 48.9% без пересечений; 767 цветов/топ 2.4%/альфа {0,255};
glowmask чистый циан; alpha_audit 0 нарушений; контракт-чек (формат/иерархия/бюджет/per-face UV/
inflate/64×64/эмиссив/4 ключа) пройден; live-витрина :8005, 4 клипа, smoke «ВИТРИНА ЖИВА».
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
