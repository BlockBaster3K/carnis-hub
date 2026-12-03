# 3D-вьюер заглушек 4.11.0

Запуск из **корня пакета**:
```
python3 -m http.server 8080
```
Открыть `http://localhost:8080/viewer/`.

Вьюер грузит vanilla-модели из `../src/main/resources/assets/carnis/models/block/` и текстуры оттуда же. Переключатель блоков слева, орбита мышью, каркас/вращение снизу.
datagen-кубы (synapse_node/incubation_cyst/purifier_lamp) показываются синтетическим кубом (в игре их модель генерит ModBlockStateProvider).

**В jar не кладётся.** Только для приёмки. Статичные before/after — в `../previews/`.
