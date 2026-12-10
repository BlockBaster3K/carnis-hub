# Sound P0–P7 + economy integration

Поставка Звукаря: `e9fd1f810865d77135665655bb026fba42a88c6f`, ветка `arena/de4498be-carnis-hub`; пакет основан на чистом `v4.11.0` (`fe03485d83e5ad01803437dfab45286753509acea5ca46f2b364dd78615c8314`). Пакеты 0–7 воспроизведены по присланным скриптам; sha256 P7 — `26289ad30d8be8459356350ceb2c02f6eedaed7ad69138380eb39f5efaf25e91`, 2124 строки внешнего манифеста. Полученный zip не добавлен в git.

`overlay/` содержит только разницу готового P7 относительно чистой основы (316 замен/добавлений), `changes.json` — хеши обеих сторон и 76 удалений. `p7.manifest.txt` — полный манифест поставки; `tests/verify_provenance.py` сверяет реконструированное дерево с ним целиком. Папка `03-sound/sounds` этой ветки не перезаписывалась: она содержит отдельный действующий канон, история которого разошлась с веткой Звукаря. Полный новый банк можно восстановить командой `assemble_bank.py`: она берёт 283 игровых файла из проверенного объединённого дерева и 90 дополнительных файлов из `bank/`, после чего сверяет все 373 с манифестом Звукаря. Исходные поставки, измерения и scripts доступны в его коммите. Старые `03-sound/sounds` и `06-build/overlay.txt` остаются отдельным legacy-каноном; не накладывайте этот старый overlay поверх P7.

`assemble.py` применяет экономику и звук на чистую распакованную основу, строго проверяя хеши и удаляя перечисленные файлы. Для девяти пересечений Java использует трёхстороннее слияние от чистой основы, для двух языковых JSON — трёхстороннее слияние по ключам; конфликт останавливает сборку. После слияния две явные совместимые корректировки: `GASTRIC_BASIN_ANCHOR` использует `fleshWet()` вместо удалённого `organic()`; окно минимальной дистанции охоты сбрасывается после каждого сообщения, чтобы непрерывная погоня не навсегда удерживала старый минимум. Нет перебора сущностей или изменений частоты пакетов.

В игре сочетание не проверено. `AMALGAMATION_FUSE` остаётся намеренно недостижимым, потому что опасное автоматическое слияние отключено экономикой: candidate-specific allowlist фиксирует это, не маскируя прочие ошибки. Остальные границы — в `TEST-RELEASE.md` и `P7-HANDOFF.md`. Сборка — только экспериментальный prerelease, не замена стабильного `v4.11.0`.

Пример локальной сборки дерева (распаковка чистого ZIP производится отдельно):

```bash
python3 01-coder/staging/sound-overhaul/tests/verify_provenance.py --base /path/to/clean
python3 01-coder/staging/sound-overhaul/assemble.py --base /path/to/clean --out /path/to/new-output
python3 01-coder/staging/sound-overhaul/tests/verify_candidate.py --base /path/to/clean --candidate /path/to/new-output
python3 01-coder/staging/sound-overhaul/tests/sound_gate.py /path/to/new-output --quiet
python3 01-coder/staging/sound-overhaul/tests/test_hunt_pulse.py --candidate /path/to/new-output
python3 01-coder/staging/sound-overhaul/assemble_bank.py --candidate /path/to/new-output --out /path/to/new-bank
python3 tools/sound_check.py /path/to/new-bank
```

`--out` должен отсутствовать. Суммы проверяют целостность поставки, но не поведение Forge/игры. Звуковой уровень, сетевой протокол, возможные отмены событий и нагрузка требуют реального теста.

Публикация test.1 запускается только после повторных проверок и Forge reobf для того же коммита; тег стабильного релиза не меняется.
