# Отчёт Художника — Carnis 4.11.0 · объединённый пакет 6 блоков

**Дата:** 2026-11-28 · **Ветка:** `arena/cd54bfab-carnis-hub`
**Задача Директора:** объединить 3 результата по заглушкам (`acid_flesh`, `carnis_web`, `abyssal_maw`)
с предыдущим коммитом по 3 блокам (редизайн `pustule_cluster`, `neural_moss`, `sinew_spikes`)
в один пакет и оформить передачу Интегратору по прошлым требованиям и образцам.

## Итог

**6 блоков** в одном пакете `Carnis_Blocks6_4.11.0_HANDOFF`. Гейты PASS, вьюер объединён (2 страницы).

* **Пакет:** `04-artist/deliverables/Carnis_Blocks6_4.11.0_HANDOFF.zip`
  **1 506 589 B**, SHA256 `1591e49dea02b566e3ad16d3c3c330019e6a9cc56537e1c1a2f8096a99496f32`,
  **53 файла**, SHA256SUMS 52/52 OK (и после распаковки).
* **Промпт передачи:** `00-board/prompts/integrator_blocks6_4.11.0.md`.
* **Проводка:** 3 точечные Java-правки (moss-контроллер, spikes-конвертация, web-cutout); остальное drop-in.

## Происхождение

| Часть | Коммиты | Пакет-источник |
|---|---|---|
| Редизайн 3 блоков (GeckoLib) | `a648364` + `7c658aa` + `102ac96` | `Carnis_BlockRedesign_4.11.0_HANDOFF` |
| Заглушки 3 блока (vanilla) | `f2e40c70` → `0823bc95` → `fcce6c1f` | `Carnis_PlaceholderBlocks_4.11.0_HANDOFF` |

## Состав (6 блоков)

| Блок | Тип | Результат | Анимации |
|---|---|---|---|
| `pustule_cluster` | GeckoLib | 38 кубов: холм плоти, 8 пустул, рубцы, вены, циан-узлы | idle/pulse/burst |
| `neural_moss` | GeckoLib | 38 кубов: бесшовный ковёр, циан-жилы, почки, ризоиды | idle/pulse |
| `sinew_spikes` | GeckoLib | 43 куба: 6 костяных шипов, сухожильные тяжи, циан-узлы | idle/thrust |
| `acid_flesh` | vanilla cube_all | живая плоть мода (`living_flesh_0` HD128) + кислотные точки | — |
| `carnis_web` | vanilla cross | ванильная паутина 16², частичное заражение, белые нити видны, 3 циан-узла | — |
| `abyssal_maw` | vanilla elements | желудочный бассейн 16² + 12 клыков + немного кислоты; **без z-fighting** (41 el) | — |

## Проводка (сводка; детально — WIRING_PATCH.md)

* **pustule_cluster** — drop-in, Java не менять.
* **neural_moss** — добавить контроллер в `NeuralMossBlockEntity` (`animation.nerve_moss.idle`).
* **sinew_spikes** — конвертация ванильного блока в GeckoLib (шаблон `thorn_whip`), сохранить механику урона.
* **acid_flesh** — drop-in, Java не менять.
* **carnis_web** — drop-in + 1 строка cutout (`ClientModEvents#onClientSetup`).
* **abyssal_maw** — drop-in; BER кислоты уже проводим; коллизия прежняя.

## Гейты (все PASS)

* Циан только `#00FFFF`; оранжевого нет. Альфа {0,255}.
* Редизайн: HD128², 0 UV-overlap/overflow, 0 висящих кубов, Д5 пройден, loop замкнут.
* Заглушки: acid_flesh 128², web/maw/teeth 16²; гейт компланарных пар (z-fighting) = 0; ссылки разрешаются.

## Состав пакета (53 файла)

`src/main/resources/assets/carnis/` (3 гео + 3 анимации + 3 модели + 13 текстур), `generators/` (4 скрипта +
`reference/vanilla/cobweb.png`), `previews/` (17, вкл. `blocks6_FINAL_hero.png`), `viewer/` (лендинг +
redesign.html + placeholder.html + three.module.js + OrbitControls.js + README.md),
`README_INTEGRATOR.md`, `WIRING_PATCH.md`, `SHA256SUMS.txt`.

## Вьюер

Объединён: `viewer/index.html` (лендинг) → `redesign.html` (3 geo-панели с анимациями) и
`placeholder.html` (3 vanilla-блока). Общие Three.js-библиотеки, ассеты из дерева пакета, offline.
В jar не кладётся.

## Что не трогать

`nerve_dome_shell`, `nerve_dome_core`, `stomach_pool`; `fleshborn`, `skystalker`; инструменты Ревизора;
гео/атласы/анимации вне пакета; Java-классы кроме указанных в WIRING_PATCH.

**Директивы соблюдены:** циан `#00FFFF`; прогресс закоммичен; передача оформлена по образцу.
