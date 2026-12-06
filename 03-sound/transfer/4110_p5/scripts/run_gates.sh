#!/bin/bash
# Гейты Пакета 5. Пакет меняет `sounds.json` и добавляет 70 файлов вариантов `.ogg`; Java не
# трогается, поэтому гейты по коду не повторяются — их результат на Пакете 5 тот же, что на
# Пакете 4. Контроль набора файлов — sound_orphans.py на собранном пакете (аргумент <zip>).
#
# Проверки, которым нужны банк Пакета 5, калибровка Пакета 2 и дерево Java (Г5, перекалибровка,
# варианты, «толпа» и сцены), запускаются отдельно — команды в README, раздел «Приёмка».
#
# Использование:
#   run_gates.sh <tools_repo> <p4_dir> <p5_dir> <p4_manifest> <delivery_dir> <out_dir> [<bank_dir> [<zip>]]
#
#   tools_repo    — корень хаба: 02-reviewer/tools/bank_peak_audit.py, tools/sound_check.py, tools/sound_orphans.py
#   p4_dir        — распакованный Пакет 4 (эталон)
#   p5_dir        — распакованный Пакет 5 (Пакет 4 + package_patch, MANIFEST.txt пересчитан)
#   p4_manifest   — project-4.11.0-p4.manifest.txt
#   delivery_dir  — каталог поставки 4110_p5
#   out_dir       — куда писать gate_*.txt
#   bank_dir      — (необязательно) банк 03-sound после оверлея Пакета 5 → gate_sound_check_bank.txt
#   zip           — (необязательно) собранный project-4.11.0-p5.zip → gate_sound_orphans_p5.txt
T=$1; P4DIR=$2; P5DIR=$3; P4MAN=$4; D=$5; OUT=$6; BANK=${7:-}; ZIP=${8:-}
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
run gate_bank_peak_p5.txt python3 02-reviewer/tools/bank_peak_audit.py "$P5DIR" --margin 0.20 --norm -1.00
# ── поставка: состав патча, sounds.json, звук каждого нового файла, оверлей, манифест
run gate_verify_patch.txt python3 "$HERE/verify_patch.py" \
  --ref "$P4DIR" --patch "$D/package_patch" --overlay "$D/bank_overlay/overlay.json" \
  --new-files "$D/diff/new_files.tsv" \
  --tree "$P5DIR" --manifest "$D/project-4.11.0-p5.manifest.txt" --prev-manifest "$P4MAN" \
  --report "$OUT/verify_patch.txt"
# ── банк после оверлея: манифесты против диска
if [ -n "$BANK" ]; then
  run gate_sound_check_bank.txt python3 tools/sound_check.py "$BANK"
fi
# ── собранный пакет: сироты и ссылки в пустоту
if [ -n "$ZIP" ]; then
  run gate_sound_orphans_p5.txt python3 tools/sound_orphans.py "$ZIP" --quiet
fi
