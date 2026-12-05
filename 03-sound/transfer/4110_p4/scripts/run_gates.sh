#!/bin/bash
# Гейты Пакета 4. Пакет меняет только банк (276 .ogg): Java и sounds.json не трогались,
# поэтому гейты по коду, спекам громкостей и покрытию не повторяются — их результат на
# Пакете 4 тот же, что на Пакете 3 (состав sounds.json и набор файлов совпадают).
# Контроль набора файлов — sound_orphans.py на собранном пакете (аргумент <zip>).
#
# Использование:
#   run_gates.sh <tools_repo> <p3_dir> <p4_dir> <p3_manifest> <delivery_dir> <out_dir> [<bank_dir> [<zip>]]
#
#   tools_repo    — корень хаба: 02-reviewer/tools/bank_peak_audit.py, tools/sound_check.py, tools/sound_orphans.py
#   p3_dir        — распакованный Пакет 3 (эталон)
#   p4_dir        — распакованный Пакет 4 (Пакет 3 + package_patch, MANIFEST.txt пересчитан)
#   p3_manifest   — project-4.11.0-p3.manifest.txt
#   delivery_dir  — каталог поставки 4110_p4
#   out_dir       — куда писать gate_*.txt
#   bank_dir      — (необязательно) банк 03-sound после оверлея Пакета 4 → gate_sound_check_bank.txt
#   zip           — (необязательно) собранный project-4.11.0-p4.zip → gate_sound_orphans_p4.txt
T=$1; P3DIR=$2; P4DIR=$3; P3MAN=$4; D=$5; OUT=$6; BANK=${7:-}; ZIP=${8:-}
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
run gate_bank_peak_p4.txt python3 02-reviewer/tools/bank_peak_audit.py "$P4DIR" --margin 0.20 --norm -1.00
# ── поставка: состав патча, звук каждого файла, оверлей, манифест
run gate_verify_patch.txt python3 "$HERE/verify_patch.py" \
  --ref "$P3DIR" --patch "$D/package_patch" --overlay "$D/bank_overlay/overlay.json" \
  --tree "$P4DIR" --manifest "$D/project-4.11.0-p4.manifest.txt" --prev-manifest "$P3MAN" \
  --unchanged item/purifier_loop.ogg \
  --report "$OUT/verify_patch.txt"
# ── банк после оверлея: манифесты против диска
if [ -n "$BANK" ]; then
  run gate_sound_check_bank.txt python3 tools/sound_check.py "$BANK"
fi
# ── собранный пакет: сироты и ссылки в пустоту
if [ -n "$ZIP" ]; then
  run gate_sound_orphans_p4.txt python3 tools/sound_orphans.py "$ZIP" --quiet
fi
