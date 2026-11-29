# ПРОМПТ — ИНТЕГРАТОР (сдача Artist 2026-11-29: нексус + посадка предметов)

**Роль:** Интегратор · **От:** Carnis Artist · **Приоритет:** 1 (нексус утверждён Директором)
**Ветка:** `arena/cd54bfab-carnis-hub` · **Коммит Artist:** `c07756b` (посадка — `90712d1`)
**Начинай сразу.** Ассеты готовы и лежат в репо; ниже — точные пути и что заменять.

---

## 0. Где искать

Всё в этом же репозитории. Корень ресурсов мода: **`src/main/resources/assets/carnis/`**.
Твоя рабочая Java — `01-coder/<версия>/src/main/java/com/carnis/mod/` (эталон паттернов ниже — `3.7.2`).

Два формата layout в пакетах (целевой путь один и тот же):
- `src/main/resources/assets/carnis/…` — нексус, посадка, амальгама, STEP1–7 → распаковать поверх корня мода.
- `assets/carnis/…` — мастер-хэндофф → копировать поверх `src/main/resources/assets/carnis/`.

⚠️ **НЕ бери нексус из `Carnis_HANDOFF_2026-11-28.zip` / `deliverables/HANDOFF_2026-11-28/`** —
это замороженный снапшот со **старой** опорой 1.5 блока. Актуальный нексус — только в пакете из §1.

---

## 1. Мозговой нексус — УТВЕРЖДЕНО, замена без Java

**Пакет:** `04-artist/deliverables/Carnis_3.9.1_cerebral_nexus.zip` (24784 B, layout `src/main/resources/…`).

Что заменяет (4 файла + алиас):

| Из пакета | Куда в моде |
|---|---|
| `geo/entity/cerebral_nexus.geo.json` | `src/main/resources/assets/carnis/geo/entity/cerebral_nexus.geo.json` |
| `textures/entity/cerebral_nexus.png` | `…/textures/entity/cerebral_nexus.png` |
| `textures/entity/cerebral_nexus_glowmask.png` | `…/textures/entity/cerebral_nexus_glowmask.png` |
| `animations/entity/cerebral_nexus.animation.json` | `…/animations/entity/cerebral_nexus.animation.json` |

Канонические исходники (если берёшь не из ZIP): `04-artist/models/cerebral_nexus.geo.json`,
`04-artist/textures/cerebral_nexus{,_glowmask,_e}.png`, `04-artist/animations/cerebral_nexus.animation.json`.

- **Java не меняется.** `CerebralNexusModel` уже ссылается ровно на эти пути; IDENT
  `geometry.carnis.cerebral_nexus` прежний; ключи анимаций `animation.cerebral_nexus.{idle,psychic_pulse,death}`.
- `_glowmask.png` **обязателен**: `OptionalGlowLayer` берёт путь диффуза и дописывает `_glowmask.png`.
- `cerebral_nexus_e.png` — legacy-алиас (слой его не читает). Обнови, если он есть в jar, чтобы не остался старый.
- Что изменилось: опора 24×24 (1.5 блока) → **16×16 (1 блок)**; воротник на верхней грани теперь
  в центре грани = ось столба. Столб/мозг/рёбра/жгуты — геометрия побайтово прежняя.

**Проверка:** в игре опора занимает ровно 1 блок, тёмное кольцо воротника — под столбом.
Отчёт Artist: `00-board/reports/artist_cerebral_nexus_base_fix.md`.

---

## 2. Посадка предметов (щит / огнемёт / инокулятор) — ждёт утверждения Директора

**Пакет:** `04-artist/deliverables/Carnis_ItemDisplay_Fix.zip` (77984 B) — 3 item-модели,
`parent: builtin/entity` + исправленные `display`. Класть в `…/assets/carnis/models/item/`:

| Файл в пакете (jar-имя) | Авторский исходник |
|---|---|
| `models/item/sinew_shield.json` | `04-artist/itemmodels/tendon_shield.json` |
| `models/item/bio_purifier.json` | `04-artist/itemmodels/purifying_flamethrower.json` |
| `models/item/pneumatic_inoculator.json` | `04-artist/itemmodels/pneumatic_inoculator.json` |

Эти же 3 модели **уже внутри мастер-хэндоффа** (байт-в-байт идентичны) — если применяешь §4,
отдельный Fix-ZIP не нужен.

### 2.1. ⚠️ Щиту нужен Java-wiring (без него останется плоским спрайтом)

Сейчас: `01-coder/3.7.2/…/item/SinewShieldItem.java` → `public final class SinewShieldItem extends ShieldItem`
без GeoItem-рендера; jar-модель была `item/generated` (2D).

Сделать по паттерну **`BioPurifierItem`** (`01-coder/3.7.2/…/item/BioPurifierItem.java`, строки 46–73):
1. `implements GeoItem`, сохранив `extends ShieldItem` (механика блока не ломается).
2. `private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);`
3. `initializeClient(Consumer<IClientItemExtensions>)` → `getCustomRenderer()` возвращает
   `GeoItemRenderer` (создай `SinewShieldRenderer` по образцу
   `client/renderer/item/BioPurifierRenderer.java`, добавь `OptionalGlowLayer`).
4. `registerControllers(...)` + `getAnimatableInstanceCache()`.
5. Модель щита: `getModelResource` → `geo/item/sinew_shield.geo.json`,
   `getTextureResource` → `textures/item/sinew_shield_geo.png`, IDENT в geo — **`geometry.carnis.tendon_shield`**
   (авторский, не переименован). Либо ссылайся на него как есть, либо переименуй IDENT осознанно.

**⚠️ Анимации щита Artist НЕ поставляет** — в STEP5/хэндоффе файла `*shield*.animation.json` нет.
Нужен минимальный idle-JSON от тебя (или статичный контроллер без анимации). Ключ зафиксируй в отчёте.

Geo/текстуры щита и оружия (jar-имена, уже в мастер-хэндоффе):
`geo/item/sinew_shield.geo.json`, `textures/item/sinew_shield_geo{,_e,_glowmask}.png`;
`geo/item/bio_purifier.geo.json`, `geo/item/pneumatic_inoculator.geo.json` + их текстуры и
`animations/item/{bio_purifier,pneumatic_inoculator}.animation.json`.
В STEP5 те же ассеты под **авторскими** именами (`geo/entity/tendon_shield.geo.json` и т.п.) — не путай.

**Проверка посадки (ожидаемо):** центр прицела в 1-м лице свободен — покрытие **1%** у всех трёх
(было 94% у огнемёта, 30% у инокулятора, щит — плоский спрайт). Обе руки: `lefthand` = копия
`righthand`, vanilla сама зеркалит `ry/rz/tx` — **не зеркаль вручную**.
Отчёт Artist: `00-board/reports/artist_item_display_fix.md`.

---

## 3. Амальгама плоти (если ещё не интегрирована)

**Пакет:** `04-artist/deliverables/Carnis_FleshAmalgam.zip` (36863 B, layout `src/main/resources/…`):
`geo/entity/flesh_amalgam.geo.json`, `textures/entity/flesh_amalgam{,_glowmask,_e}.png`,
`animations/entity/flesh_amalgam.animation.json`.
IDENT `geometry.carnis.flesh_amalgam`; ключи: `animation.flesh_amalgam.{idle,walk,attack,slam,roar,hurt,death}`.
Рендер — по образцу `FleshAmalgamRenderer` (уже есть в 3.7.2, с `OptionalGlowLayer`).

---

## 4. Мастер-хэндофф — всё остальное (шаги 1–7 + хотфикс мха)

**Пакет:** `04-artist/deliverables/Carnis_MasterOverhaul_HANDOFF.zip` (242551 B, 109 ассетов + 9 отчётов).
Layout: `assets/carnis/…` → копировать поверх `src/main/resources/assets/carnis/` с перезаписью.

**Начни с `README.md` внутри пакета:** §0 как применять, §1 что заменяет что (по шагам),
§2 таблица IDENT/ключей анимаций, **§3 — Java-задачи Интегратора (чек-лист, твоя зона)**,
§4 что исправлено при упаковке (в т.ч. посадка предметов), §5 приёмка и коммиты.
Имена файлов уже jar-овые; **IDENT внутри geo и ключи анимаций оставлены авторскими** — Java должна
ссылаться на них (либо переименуй осознанно). Статические JSON самосогласованы, аудит ссылок `carnis:` — 0 битых.
Нексус (§1) и амальгама (§3) в этот пакет **не входят** — они отдельными ZIP.

---

## 5. Чего не делать

- Не менять IDENT/ключи анимаций «на глаз» — сверься с README §2 хэндоффа.
- Не зеркалить `lefthand` вручную (двойное зеркалирование — уже исправленный баг).
- Не править файлы Artist (`04-artist/**`) — это источник сдачи; копируй в дерево мода.
- Не ослаблять accept-гейты ради прохождения. Весь эмиссив — **циан `#00FFFF`** (директива `cyan_all`,
  приоритет над Р-3); конфликт с legacy `glow_check.py` зафиксирован в отчётах хэндоффа — скрипт
  Артистом не редактировался, решение по гейту за тобой.

## 6. Критерий приёмки

Нексус: опора 1 блок, воротник под столбом, свечение циан, D5 чисто. Посадка: щит — объёмный 3D
(после Java-wiring), прицел свободен в 1-м лице у всех трёх, обе руки одинаковы. Внутренние ссылки
`carnis:` — 0 битых. Отчёт: `00-board/reports/integrator_artist_handoff_2026-11-29.md`.
