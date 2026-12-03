# Carnis · Synaptic Relay Pylon — РЕД.4 «Нейронные песочные часы» (верхушка исчезает при обрыве)

**От:** Carnis Artist · **Кому:** Интегратор · **Ветка:** `arena/cd54bfab-carnis-hub`
Связующий орган между сердцем Улья/мозговым нексусом (низ, корни) и Оком Разума/Всевидящим Оком
(верх, единый приёмный глаз-линза). Форма = **песочные часы** (широкий низ → узкая талия → широкий
верх), БЕЗ временной метафоры. 2 блока высотой, footprint 1×1.

## Ред.4 — обрыв = исчезновение верхушки
- **Качающийся жгут УДАЛЁН** (кости `cord_upper`/`cord_lower`/`neural_cord_anchor` убраны).
- При обрыве светящаяся верхушка (`eye_glow`: iris+линза) **ПОЛНОСТЬЮ исчезает** (scale→0),
  НЕ уменьшается-висит. Остаётся неподвижная костяная крышка `cap` с тёмным пустым `socket`.
- В `activate` верхушка **возвращается** со вспышкой (scale 0→1). Эмиссив в SEVERED выключен.

## Опора / без левитации
- **Никакая часть не левитирует.** Стены пузырей и талии — СПЛОШНЫЕ ступенчатые по всем 4 сторонам.
- Глаз (`eye_glow`) сидит на **сплошной костяной крышке** (`cap`), крышка — на венце верхнего пузыря.
- Проверено Artist: 0 левитирующих кубов (каждый заземлён или касается соседа).

## Состав (jar-пути, не переименовывать)
- `assets/carnis/geo/block/synaptic_relay_pylon.geo.json` — GeckoLib **1.12.0**, per-face UV,
  **64 куба** (бюджет 56–72, ×2), **inflate 0.02** на всех, 64×64, base Y=0, высота ~33.0 (2 блока).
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
 ├── base_roots      (диск + когти + корни на земле → к сердцу/нексусу)
 ├── lower_bulb      (нижний пузырь: сплошные ступенчатые стены + мясистые мембраны)
 ├── waist           (сплошной узкий перешеек + нервные ганглии на стене)
 └── upper_bulb      (верхний пузырь: сплошные стены кость/хитин)
      └── crown_eye  (сплошная крышка cap + тёмный socket)
           └── eye_glow (светящаяся верхушка iris+линза; исчезает при обрыве, возвращается в activate)
```

## Палитра / эмиссив (директива, не менять)
- Кость/хитин: ivory `#E8DEC8`, трещины `#4A3C31`. Плоть/мышца: `#8B1C24` / `#4A0E13`.
- Синаптический циан `#00FFFF→#00A8FF` — **только** светящаяся верхушка `eye_glow` (iris+линза)
  и нервные ганглии на талии. Glowmask = чистый `(0,255,255)`.
- Кость/плоть/хитин в эмиссив НЕ попадают.

## Wiring (твоя Java)
1. Регистрация блока + `BlockEntity` (2 блока высотой: мультиблок/свойства высоты; footprint 1×1).
   GeoBlockEntity-рендерер: geo `geometry.carnis.synaptic_relay_pylon`, текстура
   `textures/block/synaptic_relay_pylon.png`, emissive `_e.png`/`_glowmask.png`.
2. `RenderType` — cutout/alphaTest (альфа бинарна 0/255). Эмиссив — GeckoLib emissive
   (OptionalGlowLayer / RenderType emissive), циан.
3. Анимационный контроллер (state machine):
   - ACTIVE → `idle_active` (loop: дыхание пузырей + пульс светящейся верхушки).
   - Right-Click (разрыв) → `deactivate` (one-shot, **hold_on_last_frame**) → `idle_severed` (loop).
   - Reconnect → `activate` (one-shot) → `idle_active`.
4. **Эмиссив в severed-состоянии ВЫКЛЮЧЕН** (`idle_severed`): отключай emissive-слой/интенсивность
   для состояния SEVERED (геометрия сама по себе не гасит маску). В ACTIVE — включён.
5. **Обрыв = исчезновение верхушки:** `deactivate`/`idle_severed` схлопывают `eye_glow` в scale 0
   (ПОЛНОСТЬЮ исчезает, не уменьшается-висит); `activate` возвращает (scale 0→1). Крышка `cap` и
   пустой `socket` остаются. Жгут удалён — покачивания нет. Можно также скрывать кость `eye_glow`
   и/или emissive в SEVERED для надёжности.

## Приёмка (проверено Artist)
- D5: 0 видимых компланарных пар, 0 мёртвых кубов. UV: 87.2% атласа, 0 пересечений, 0 overflow.
- Текстура: 871 цвет, топ 3.8%, альфа {0,255}; glowmask чистый циан (218 px).
- **0 левитирующих кубов**; глаз на крышке; жгут удалён; верхушка исчезает (scale 0) / возвращается.
- `alpha_audit --require-binary`: 3 PNG, 0 нарушений. Контракт-чек: формат/иерархия/бюджет/
  per-face UV/inflate/размер/эмиссив/ключи анимаций — всё пройдено.
- Live-витрина: `04-artist/viewer/entity.html?model=synaptic_relay_pylon` (:8005), 4 клипа.

**Вопросы/блокеры — Директору.** Accept-скрипты Ревизора не редактировать. Текстуры/гео утверждены —
не перерисовывать; твоя зона — регистрация/wiring/контроллер.
