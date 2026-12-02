# Artist — Синаптический Ретранслятор (Synaptic Relay Pylon / Neural Chronometer)

**Роль:** 3D-художник (GeckoLib BlockEntity) · **Ветка:** `arena/cd54bfab-carnis-hub` · **Дата:** 2026-11-28
**ТЗ Директора:** стационарный BlockEntity Улья, 2 блока высотой, «биологические напольные часы»
(кость/хитин + мышца + пульсирующая нервная ткань), ретранслятор связи для Mind Eye / All-Seeing Eye.
Механика разрыва нерва (sever) через иерархию костей. Формат GeckoLib 1.12.0, 64×64 + эмиссив.

## 1. Габариты и бюджет (факт)
| Параметр | ТЗ | Факт |
|---|---|---|
| Footprint | 1×1 (≤16 вокселей) | 13.0×13.0 ✓ |
| Высота | 2 блока (32–36) | 32.8 ✓ |
| Кубы | 28–36 | **33** ✓ |
| Кости | иерархия §3 | 8 (точная) ✓ |
| Формат | 1.12.0 per-face UV | 1.12.0, per-face UV на всех ✓ |
| Текстура | 64×64 + эмиссив | 64×64 + `_e`/`_glowmask` ✓ |
| inflate | 0.02 | 0.02 на всех кубах ✓ |
| base Y | 0 | 0.00 ✓ |

## 2. Иерархия костей (механика разрыва)
```
root
 ├── base_roots        пьедестал + 4 костяных когтя вокруг мышечного ствола
 ├── rib_cage          4 столпа + рёбра (открытая клетка)
 ├── clock_crown       гребень хитина/кости + рама циферблата + 7 сенсорных узлов
 │    └── dial_core    центральная кристаллическая циан-линза
 └── neural_cord_anchor верхняя точка подвеса
      ├── cord_upper   верхняя половина светящейся нити
      └── cord_lower   нижняя половина + окулярный груз маятника
```
Нить маятника разделена на `cord_upper`/`cord_lower` (дети `neural_cord_anchor`) — разрыв
анимирует их независимо: верхняя культя скручивается вверх, нижняя падает и висит.

## 3. Палитра и эмиссив (директива PALETTE.md §0)
- Кость/хитин: ivory `#E8DEC8`, кальцинированные трещины `#4A3C31` (непрерывный ramp).
- Плоть/мышца: crimson `#8B1C24`, тёмный maroon `#4A0E13` в складках.
- Синаптический циан `#00FFFF→#00A8FF`: **только** линза `dial_core`, нить маятника
  (`cord_upper`/`cord_lower`), сенсорные узлы циферблата. Glowmask = чистый `(0,255,255)`, 280 px.
- Кость/плоть/хитин в эмиссив НЕ попадают. Диффуз непрерывный (767 цветов, топ 2.4%), альфа {0,255}.

## 4. Анимации (`synaptic_relay_pylon.animation.json`, format 1.8.0)
| Клип | Тип | Длина | Суть |
|---|---|---|---|
| `idle_active` | loop | 2.5s | дыхание рёбер (±1.5°/scale), маятник ±15° roll (`neural_cord_anchor`), пульс линзы |
| `deactivate` | one-shot, hold | 0.6s | разрыв: `cord_upper` вверх/скручивается, `cord_lower` падает, линза гаснет (scale→0.05) |
| `idle_severed` | loop | 3.0s | культя слабо подёргивается, маятник мёртв/висит, эмиссив выключен (состояние рендера) |
| `activate` | one-shot → idle_active | 1.2s | концы срастаются, вспышка циан в циферблат, маятник возобновляет качание |

`idle_active` и `idle_severed` замкнуты (первый ключ == последний). One-shot держат последний кадр
(hold_on_last_frame — контроллер Интегратора). Все кости анимаций существуют в geo.

## 5. Приёмка (гейты, всё ЧИСТО)
- **Д5** (`geo_pairs_d5`): 0 видимых компланарных пар, 0 мёртвых кубов.
- **UV**: 2004/4096 (48.9%), overflow=False, пересечений=0 (группировка одинаковых mat+size → общий регион).
- **Текстура**: 767 цветов, топ 2.4% (≤35%), альфа {0,255}; glowmask чистый циан {0,255,255}.
- **alpha_audit --require-binary**: 3 PNG, 0 нарушений, Exit 0.
- **Контракт-чек**: формат 1.12.0 / иерархия §3 / бюджет 33 / per-face UV / inflate 0.02 / 64×64 /
  эмиссив циан / 4 ключа анимаций — всё пройдено.
- **Live-витрина**: `04-artist/viewer/entity.html?model=synaptic_relay_pylon` (:8005), 4 клипа,
  viewer smoke «ВИТРИНА ЖИВА» (47 моделей).

## 6. Превью
- `04-artist/previews/synaptic_relay_pylon_preview.png` — 8 ракурсов + зум циферблата + атлас + глоумаска.
- `04-artist/previews/synaptic_relay_pylon_anim.png` — полоса: idle_active / deactivate / idle_severed / activate×2.
- `04-artist/previews/synaptic_relay_pylon_turntable.gif` — облёт с качанием маятника.

## 7. Пакеты
| Пакет | Записей | Байт | SHA-256 |
|---|---:|---:|---|
| `Carnis_synaptic_relay_pylon.zip` (jar-пути src/main/resources) | 6 | 12283 | `35586325cb2d6511ccd9f6c303e6611e586b33407a59d5b1ef5d365d5ac0c96a` |
| `Carnis_SynapticRelay_HANDOFF.zip` (+README/MANIFEST/previews) | 10 | 428791 | `460511b810a6d077c88d763927adf28fcf4c76ff858278bd7faecad87098c4dd` |

Пересборка: `04-artist/generators/synaptic_relay_pylon.py` (модель/текстура/анимации/превью),
`04-artist/tools/pack_synaptic_relay_handoff.py` (хэндофф-папка).

## 8. Wiring Интегратору (кратко; полный промпт — `integrator_synaptic_relay_pylon_handoff.md`)
- Регистрация блока + GeoBlockEntity, 2 блока высотой, footprint 1×1; render cutout/alphaTest.
- Контроллер: ACTIVE→`idle_active`; Right-Click→`deactivate`(hold)→`idle_severed`; reconnect→`activate`→`idle_active`.
- **Эмиссив в SEVERED выключить** (геометрия не гасит маску сама) — отдельное состояние рендера.
- Маятник — поворот `neural_cord_anchor`; разрыв — `cord_upper`/`cord_lower` независимо.

## 9. Флаги / решения
- **Имя файла анимаций:** ТЗ §5 упоминает `synaptic_relay.animation.json`, §6 чек-лист —
  `synaptic_relay_pylon.animation.json`. Принято единообразное `synaptic_relay_pylon.*`
  (совпадает с geo/текстурой); ключи `animation.synaptic_relay_pylon.{idle_active,idle_severed,deactivate,activate}`.
- **Эмиссив «off» в idle_severed** — это состояние рендера (Интегратор отключает emissive-слой),
  не свойство текстуры; маска остаётся циановой для ACTIVE. Задокументировано в промпте.
- Циферблат «круглый» аппроксимирован кольцом из 7 узлов + центральная линза на фронтальной грани
  (блочная среда, бюджет кубов). Гребень — 4 хитиновые пластины + костяная рама.
- Палитра ТЗ (кость/плоть/циан) вместо Carnis Flesh Ramp — точные hex Директора; непрерывная
  (сотни цветов), не 7-квантизация. Циан-директива PALETTE.md §0 соблюдена.
