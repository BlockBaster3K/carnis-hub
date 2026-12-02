# Carnis · Synaptic Relay Pylon — РЕД.2 «Нейронные песочные часы» (BlockEntity handoff)

**От:** Carnis Artist · **Кому:** Интегратор · **Ветка:** `arena/cd54bfab-carnis-hub`
Связующий орган между сердцем Улья/мозговым нексусом (низ, корни) и Оком Разума/Всевидящим Оком
(верх, единый приёмный глаз-линза). Форма = **песочные часы** (широкий низ → узкая талия → широкий
верх), БЕЗ временной метафоры (нет циферблата/маятника). 2 блока высотой, footprint 1×1.

## Состав (jar-пути, не переименовывать)
- `assets/carnis/geo/block/synaptic_relay_pylon.geo.json` — GeckoLib **1.12.0**, per-face UV,
  **72 куба** (бюджет 56–72, ×2), **inflate 0.02** на всех, 64×64, base Y=0, высота ~32.9 (2 блока).
- `assets/carnis/animations/block/synaptic_relay_pylon.animation.json` — 4 клипа:
  `idle_active` (loop 2.5s), `deactivate` (one-shot 0.6s, hold), `idle_severed` (loop 3.0s),
  `activate` (one-shot 1.2s → idle_active).
- `assets/carnis/textures/block/synaptic_relay_pylon.png` — диффуз 64×64 (кость/плоть/циан).
- `assets/carnis/textures/block/synaptic_relay_pylon_e.png` — эмиссив (== `_glowmask`).
- `assets/carnis/textures/block/synaptic_relay_pylon_glowmask.png` — маска, **чистый циан #00FFFF**.
- `previews/` — дашборд (8 ракурсов + зум глаза + атлас + глоумаска), полоса анимаций, turntable.gif.
- `MANIFEST.txt` — SHA-256 каждого файла.

## Иерархия костей (механика разрыва связи)
```
root
 ├── base_roots         (кальцинированный диск + когти + корни → к сердцу/нексусу)
 ├── lower_bulb         (нижний пузырь: рёбра + мясистые мембраны)
 ├── waist              (узкий перешеек + нервный обхват)
 ├── upper_bulb         (верхний пузырь: рёбра/хитин)
 │    └── crown_eye     (ЕДИНЫЙ приёмный глаз-линза → к Оку Разума)
 └── neural_cord_anchor (нервный жгут через талию)
      ├── cord_upper    (верхняя половина жгута)
      └── cord_lower    (нижняя половина жгута)
```

## Палитра / эмиссив (директива, не менять)
- Кость/хитин: ivory `#E8DEC8`, трещины `#4A3C31`. Плоть/мышца: `#8B1C24` / `#4A0E13`.
- Синаптический циан `#00FFFF→#00A8FF` — **только** глаз-линза `crown_eye`, нервный жгут
  (`cord_upper`/`cord_lower`), сигнальные узлы/ганглий. Glowmask = чистый `(0,255,255)`.
- Кость/плоть/хитин в эмиссив НЕ попадают.

## Wiring (твоя Java)
1. Регистрация блока + `BlockEntity` (2 блока высотой: мультиблок/свойства высоты; footprint 1×1).
   GeoBlockEntity-рендерер: geo `geometry.carnis.synaptic_relay_pylon`, текстура
   `textures/block/synaptic_relay_pylon.png`, emissive `_e.png`/`_glowmask.png`.
2. `RenderType` — cutout/alphaTest (альфа бинарна 0/255). Эмиссив — GeckoLib emissive
   (OptionalGlowLayer / RenderType emissive), циан.
3. Анимационный контроллер (state machine):
   - ACTIVE → `idle_active` (loop: дыхание пузырей + пульс глаза + органическое покачивание жгута).
   - Right-Click (разрыв) → `deactivate` (one-shot, **hold_on_last_frame**) → `idle_severed` (loop).
   - Reconnect → `activate` (one-shot) → `idle_active`.
4. **Эмиссив в severed-состоянии ВЫКЛЮЧЕН** (`idle_severed`): отключай emissive-слой/интенсивность
   для состояния SEVERED (геометрия сама по себе не гасит маску). В ACTIVE — включён.
5. Разрыв анимирует `cord_upper` (вверх/скручивается) и `cord_lower` (падает/висит) независимо —
   иерархия уже подготовлена. Жгут НЕ маятник: покачивание органическое (±4°), не ритмичное.

## Приёмка (проверено Artist)
- D5: 0 видимых компланарных пар, 0 мёртвых кубов. UV: 87.8% атласа, 0 пересечений, 0 overflow.
- Текстура: 943 цвета, топ 3.9%, альфа {0,255}; glowmask чистый циан (390 px).
- `alpha_audit --require-binary`: 3 PNG, 0 нарушений. Контракт-чек: формат/иерархия/бюджет/
  per-face UV/inflate/размер/эмиссив/ключи анимаций — всё пройдено.
- Live-витрина: `04-artist/viewer/entity.html?model=synaptic_relay_pylon` (:8005), 4 клипа.

**Вопросы/блокеры — Директору.** Accept-скрипты Ревизора не редактировать. Текстуры/гео утверждены —
не перерисовывать; твоя зона — регистрация/wiring/контроллер.
