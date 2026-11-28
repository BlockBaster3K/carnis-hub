# README — Integrator

Папка `src/main/resources/assets/carnis/` — готовое дерево ресурсов. Вставить в мод как есть.

1. Гео: `geo/entity/` (11) + `geo/block/` (3). Identifier внутри файлов.
2. Текстуры: `textures/entity/` + `textures/block/`. Эмиссив = `*_glowmask.png` (мод читает его через OptionalGlowLayer); `*_e.png` — идентичный алиас.
3. Анимации: `animations/entity/` (10). Блоки и броня без анимаций.
4. Всё свечение — циан #00FFFF (директива: нервы/синапсы всегда циан, оранжевого нет).
5. Алиасы: mind_eye=hive_eye, nerve_moss=neural_moss.
6. Флаг: glow_check.py (legacy Р-3) конфликтует с директивой — обновить гейт. Подробности в MANIFEST.md §4.

Полный состав, SHA256 и список всей работы — в MANIFEST.md. Контрольные суммы — SHA256SUMS.txt.