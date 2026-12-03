# Live 3D-вьюер — объединённая приёмка 6 блоков (Carnis 4.11.0)

Offline-вьюер для визуальной приёмки. Three.js лежит рядом (`three.module.js`, `OrbitControls.js`),
интернет не нужен. Ассеты берутся из дерева пакета `../src/main/resources/assets/carnis/`.

## Запуск

Из **корня пакета** (`Carnis_Blocks6_4.11.0_HANDOFF/`):

```bash
python3 -m http.server 8080
# открыть http://localhost:8080/viewer/
```

## Страницы

* `index.html` — лендинг с двумя разделами.
* `redesign.html` — редизайн (GeckoLib): `pustule_cluster`, `neural_moss`, `sinew_spikes`.
  Три панели, орбита/зум, тумблер циан-свечения, кнопки анимаций (Idle/Pulse/Burst, Idle/Pulse, Idle/Thrust).
* `placeholder.html` — заглушки (vanilla): `acid_flesh`, `carnis_web`, `abyssal_maw`.
  Переключатель блоков, орбита, каркас/вращение. Паутина — cross (DoubleSide), пасть — без z-fighting.

## Важно

* Вьюер — **инструмент приёмки, в jar не кладётся**.
* Боксы рендерятся `FrontSide` (как в игре), cross-плоскости паутины — `DoubleSide`.
* Если браузер кэширует старое — hard-refresh (Ctrl+Shift+R); ассеты грузятся с `?v=` (cache-busting).
