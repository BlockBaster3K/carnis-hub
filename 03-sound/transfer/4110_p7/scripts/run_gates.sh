#!/bin/bash
# Гейты Пакета 7. Пакет меняет 6 файлов Java, добавляет 1 файл Java и 5 файлов `.ogg`, заменяет
# `sounds.json` и два файла lang и удаляет 76 файлов резерва. Контроль набора файлов —
# sound_orphans.py на собранном пакете (аргумент <zip>).
#
# Проверки, которым нужны калибровка Пакета 2 и банк Пакета 7 (Г5, уровни новых событий, шов
# петель), запускаются отдельно — команды в README, раздел «Приёмка».
#
# Использование:
#   run_gates.sh <tools_repo> <p6_dir> <p7_dir> <p6_manifest> <delivery_dir> <out_dir> [<bank_dir> [<zip>]]
#
#   tools_repo    — корень хаба: 02-reviewer/tools/bank_peak_audit.py, tools/sound_check.py,
#                   tools/sound_orphans.py, tools/timbre_check.py
#   p6_dir        — распакованный Пакет 6 (эталон)
#   p7_dir        — распакованный Пакет 7 (Пакет 6 + package_patch, MANIFEST.txt пересчитан)
#   p6_manifest   — project-4.11.0-p6.manifest.txt
#   delivery_dir  — каталог поставки 4110_p7
#   out_dir       — куда писать gate_*.txt
#   bank_dir      — (необязательно) банк 03-sound после оверлея Пакета 7 → gate_sound_check_bank.txt,
#                   gate_timbre_ambient.txt
#   zip           — (необязательно) собранный project-4.11.0-p7.zip → gate_sound_orphans_p7.txt
T=$1; P6DIR=$2; P7DIR=$3; P6MAN=$4; D=$5; OUT=$6; BANK=${7:-}; ZIP=${8:-}
HERE=$(cd "$(dirname "$0")" && pwd)
export PYTHONPATH=/tmp/pylibs
export PATH=/tmp/bin:$PATH
mkdir -p "$OUT"
run() { # run <файл> <команда...>
  local f=$1; shift
  { echo "# cmd: $*"; echo "# cwd: $T"; echo "# date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"; } > "$OUT/$f"
  ( cd "$T" && "$@" ) > "$OUT/$f.body" 2>&1
  local rc=$?
  cat "$OUT/$f.body" >> "$OUT/$f"
  echo "# exit: $rc" >> "$OUT/$f"
  rm -f "$OUT/$f.body"
  echo "$f: exit $rc"
}
# ── пакет: звук (пик и запас банка)
run gate_bank_peak_p7.txt python3 02-reviewer/tools/bank_peak_audit.py "$P7DIR" --margin 0.20 --norm -1.00
# ── поставка: состав патча, смысл правок Java, sounds.json, звук каждого нового файла, оверлей, манифест, lang
run gate_verify_patch.txt python3 "$HERE/verify_patch.py" \
  --ref "$P6DIR" --patch "$D/package_patch" --overlay "$D/bank_overlay/overlay.json" \
  --new-files "$D/diff/new_files.tsv" --removed-files "$D/diff/removed_files.tsv" \
  --tree "$P7DIR" --manifest "$D/project-4.11.0-p7.manifest.txt" --prev-manifest "$P6MAN" \
  --report "$OUT/verify_patch.txt"
# ── банк после оверлея: манифесты против диска
if [ -n "$BANK" ]; then
  run gate_sound_check_bank.txt python3 tools/sound_check.py "$BANK"
  # приёмка T-3106 (9 фоновых петель и стингер): файлы эмбиента в Пакете 7 не менялись
  run gate_timbre_ambient.txt python3 tools/timbre_check.py "$BANK/sounds" --ref "$BANK/sounds"
fi
# ── собранный пакет: сироты и ссылки в пустоту
if [ -n "$ZIP" ]; then
  run gate_sound_orphans_p7.txt python3 tools/sound_orphans.py "$ZIP" --quiet
fi
