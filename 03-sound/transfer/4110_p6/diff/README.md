# diff/ — что изменилось в Пакете 6

Пакет 6 меняет 11 файлов Java и `sounds.json` и добавляет 8 файлов `.ogg`. Здесь лежат
настоящие unified diff и таблица новых файлов:

| файл | что |
|---|---|
| `sounds.json.diff` | unified diff `sounds.json` Пакета 5 → Пакета 6: +69 / −0 строк. Накладывается обычным `patch` |
| `*.java.diff` | unified diff 11 файлов Java Пакета 5 → Пакета 6: +122 / −11 строк |
| `changed_files.txt` | 12 файлов, которые патч заменяет, путями от корня пакета — список для `apply_patch.py --expect-changed` |
| `new_files.tsv` | 8 строк: событие, исходный файл (или материал), новый файл, его sha256 и размер |
| `new_files.txt` | те же 8 новых файлов путями от корня пакета — список для `apply_patch.py --expect-new` |

`new_files.tsv` получена скриптом `scripts/make_sounds_json.py` по таблице файлов Пакета 6
(`03-sound/scripts/synth/variants_p6.py`) и совпадает с тем, что проверяет
`scripts/verify_patch.py`: набор новых файлов равен набору из `bank_overlay/overlay.json`
(раздел A).

Что видно в diff `sounds.json`:

- у события `phantom_whisper` добавлены две записи вариантов — копии прежней записи с другими
  именами файлов (`phantom_whisper_02`, `phantom_whisper_03`);
- в конец добавлены пять событий: `player_heartbeat`, `infection_stage_1`, `infection_stage_2`,
  `infection_stage_3`, `spore_puff` — у записей только `name`, `volume`, `attenuation_distance`.

`subtitle`, порядок событий, порядок записей и набор ключей у прежних 213 событий не менялись;
громкости и дальности прежних событий не трогались.

Что видно в diff Java:

- `ModSounds`: пять новых констант (`PLAYER_HEARTBEAT`, `INFECTION_STAGE_1…3`, `SPORE_PUFF`);
- `PlayerHallucinationHandler`: сердцебиение по стадиям, стингеры стадий, шёпот со случайным
  положением и высотой тона, шипение крипера на 3-й стадии; `HEARTBEAT_LOOP` из обработчика убран;
- семь файлов снарядов и облаков: звук попадания (см. таблицу в `README.md`);
- `MiasmaAuraGoal`: облако ауры безмолвно.
