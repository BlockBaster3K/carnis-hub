# README — Integrator · Carnis 4.11.0 · объединённый пакет 6 блоков

**База:** Carnis **4.11.0** (MC 1.20.1, Forge 47.1.0+, GeckoLib обязателен).
**Ветка-источник (Artist):** `arena/cd54bfab-carnis-hub`. Рабочая ветка Интегратора — от Директора.
**Задача Директора:** объединить 3 результата по заглушкам (`acid_flesh`, `carnis_web`, `abyssal_maw`)
с предыдущим коммитом по 3 блокам (редизайн `pustule_cluster`, `neural_moss`, `sinew_spikes`)
в один пакет и оформить передачу Интегратору.

## Происхождение (коммиты-источники)

| Часть | Коммиты | Пакет-источник |
|---|---|---|
| Редизайн 3 блоков (GeckoLib) | `a648364` + хэндофф `7c658aa` + промпт `102ac96` | `Carnis_BlockRedesign_4.11.0_HANDOFF` |
| Заглушки 3 блока (vanilla) | `f2e40c70` → `0823bc95` → `fcce6c1f` (ревизии 3–5) | `Carnis_PlaceholderBlocks_4.11.0_HANDOFF` |

## Что внутри

```
src/main/resources/assets/carnis/
  geo/block/{pustule_cluster,neural_moss,sinew_spikes}.geo.json
  animations/block/{pustule_cluster,neural_moss,sinew_spikes}.animation.json
  models/block/{acid_flesh,carnis_web,abyssal_maw}.json
  textures/block/  13 PNG (редизайн 9: base+_e+_glowmask ×3; заглушки 4)
generators/   horror_blocks_redesign_411.py + placeholder_blocks_411.py + flesh_palette.py + geo_render.py
              + reference/vanilla/cobweb.png (воспроизводимость)
previews/     16 PNG (hero/before-after/полосы анимаций редизайна + before-after заглушек + лист текстур)
viewer/       index.html (лендинг) + redesign.html + placeholder.html + three.module.js + OrbitControls.js
README_INTEGRATOR.md · WIRING_PATCH.md · SHA256SUMS.txt
```

## Было → стало

| Блок | Тип | Стало | Анимации |
|---|---|---|---|
| `pustule_cluster` | GeckoLib | 38 кубов: холм плоти, 8 пустул, рубцы, вены, циан-узлы | idle/pulse/burst |
| `neural_moss` | GeckoLib | 38 кубов: бесшовный ковёр, циан-жилы, почки, ризоиды | idle/pulse |
| `sinew_spikes` | GeckoLib | 43 куба: 6 костяных шипов, сухожильные тяжи, циан-узлы | idle/thrust |
| `acid_flesh` | vanilla cube_all | живая плоть мода (`living_flesh_0` HD128) + кислотные точки | — |
| `carnis_web` | vanilla cross | ванильная паутина 16², частичное заражение, белые нити видны, 3 циан-узла | — |
| `abyssal_maw` | vanilla elements | желудочный бассейн 16² + 12 клыков (слоновая кость) + немного кислоты; **без z-fighting** | — |

## Канон (соблюдён)

* **Циан `#00FFFF`** только на нервах/заражении/узлах; оранжевого нет.
* Альфа `{0,255}`; редизайн HD128² (тексель 2/юнит); заглушки: acid_flesh 128², web/maw/teeth 16².
* Редизайн: 0 UV-overlap/overflow, 0 висящих кубов, Д5 пройден, loop замкнут.
* Заглушки: гейт компланарных пар (z-fighting) = 0; ссылки текстур разрешаются.

## Визуальная приёмка (3D-вьюер)

Из **корня пакета**: `python3 -m http.server 8080` → `http://localhost:8080/viewer/`.
Лендинг ведёт на `redesign.html` (3 geo-панели с анимациями) и `placeholder.html` (3 vanilla-блока).
Ассеты — из дерева этого же пакета; интернет не нужен. **Вьюер в jar не кладётся.** Подробно — `viewer/README.md`.

## Подключение (см. WIRING_PATCH.md)

* **pustule_cluster** — drop-in, Java не менять.
* **neural_moss** — drop-in ассеты + добавить контроллер в `NeuralMossBlockEntity`.
* **sinew_spikes** — конвертировать ванильный блок в GeckoLib (шаблон `thorn_whip`), сохранить механику урона.
* **acid_flesh** — drop-in модель+текстура, Java не менять.
* **carnis_web** — drop-in + **1 строка Java: cutout render layer** (`ClientModEvents#onClientSetup`).
* **abyssal_maw** — drop-in модель+текстуры; BER кислоты уже проводим; коллизия прежняя.

## Приёмка

1. `cd Carnis_Blocks6_4.11.0_HANDOFF && sha256sum -c SHA256SUMS.txt` → все OK.
2. Вставить ассеты; применить WIRING_PATCH (moss-контроллер; spikes-конвертация; web-cutout).
3. В игре: пустулы дышат/пульсируют/сдуваются; мох «дышит» волной; шипы покачиваются/вздымаются;
   acid_flesh — кислотная плоть; carnis_web — заражённая паутина без чёрных граней; abyssal_maw — без мерцания.

## Контрольные суммы

`SHA256SUMS.txt` — по относительным путям (кроме самой себя). SHA самого ZIP — в промпте передачи
`00-board/prompts/integrator_blocks6_4.11.0.md`.

## Что НЕ трогать

`nerve_dome_shell`, `nerve_dome_core`, `stomach_pool`; `fleshborn`, `skystalker`; инструменты Ревизора;
гео/атласы/анимации вне пакета; Java-классы блоков/BE/рендереров кроме указанных в WIRING_PATCH.
