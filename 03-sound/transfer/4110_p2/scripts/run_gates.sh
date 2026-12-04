#!/bin/bash
# Прогон гейтов тега v4.11.0 на Пакете 2 (поверх Пакета 1).
#
# Использование:
#   run_gates.sh <tools_repo> <p1_zip> <p2_zip> <p1_dir> <p2_dir> <out_dir> <p2_spec> <spec_stand> <p2_manifest> <calib_dir>
#
#   tools_repo   — корень релиза v4.11.0: tools/, 02-reviewer/tools/, 00-board/reports/ (allowlist Пакета 2),
#                  01-coder/3.7.2/project-3.7.2-clean.zip и 03-sound/ — банк с наложенными Пакетами 0 и 1
#   p1_zip       — project-4.11.0-p1.zip;  p1_dir — распакованный Пакет 1
#   p2_zip       — project-4.11.0-p2.zip;  p2_dir — распакованный Пакет 2
#   out_dir      — куда писать gate_*.txt
#   p2_spec      — spec/volume_spec_4110_p2.json из поставки
#   spec_stand   — каталог, где tools → <tools_repo>/tools, а 03-sound/spec/volume_spec_t3202.json — спека Пакета 2
#                  (гейт volume_double_check.py читает спеку только по этому пути)
#   p2_manifest  — project-4.11.0-p2.manifest.txt из сборки пакета
#   calib_dir    — калибровка Пакета 2: heard_all.json, callsites.json, proposal/proposed_volumes.json
#
# Банк Пакет 2 не трогает (новых звуков нет, 276 файлов .ogg пакета побайтово равны Пакету 1 —
# это проверяет gate_verify_patch.txt), поэтому банковые гейты (manifest_canon_test, sound_check,
# infected_sound_audit) здесь не повторяются: их результат на этом же банке зафиксирован в
# 4110_p1/reports.
T=$1; P1ZIP=$2; P2ZIP=$3; P1DIR=$4; P2DIR=$5; OUT=$6; P2SPEC=$7; SPECSTAND=$8; P2MAN=$9; CALIB=${10}
HERE=$(cd "$(dirname "$0")" && pwd)
DELIV=$(cd "$HERE/.." && pwd)
export PYTHONPATH=/tmp/pylibs
export PATH=/tmp/pkg0/bin:$PATH
export CARNIS_TOOLS="$T/tools"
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
# ── пакет: состав и смысл sounds.json
run gate_sound_orphans_p2.txt python3 tools/sound_orphans.py "$P2ZIP"
# отрицательный контроль: тот же allowlist на Пакете 1 — 29 событий недостижимы, код 3
run gate_sound_orphans_p1_with_p2_allowlist.txt python3 tools/sound_orphans.py "$P1ZIP"
run gate_sound_orphans_selftest.txt python3 -m unittest tools.sound_orphans_allowlist_test tools.sound_orphans_alias_test
run gate_s17_p2_vs_p1.txt python3 tools/sounds_json_semantic.py "$P2ZIP" --prev "$P1ZIP"
run gate_sounds_coverage_p2.txt python3 tools/sounds_coverage_check.py --pkg "$P2ZIP" --repo "$P2DIR"
# ── пакет: звук
run gate_crest_master_p2.txt python3 "$DELIV/../4110_p0/scripts/run_crest_master.py" "$P2DIR"
run gate_bank_peak_p2.txt python3 02-reviewer/tools/bank_peak_audit.py "$P2ZIP" --quiet
# ── пакет: громкость
# отрицательный контроль: спека Пакета 0 на Пакете 2 — не сходится, код 3
run gate_volume_effective_p2_old_spec.txt python3 tools/volume_effective_check.py --pkg "$P2DIR" --spec 03-sound/spec/volume_spec_t3202.json
# отрицательный контроль: спека Пакета 1 на Пакете 2 — не сходится, код 3 (hive.spawn_idle, hive.spawn_death)
run gate_volume_effective_p2_p1_spec.txt python3 tools/volume_effective_check.py --pkg "$P2DIR" --spec "$DELIV/../4110_p1/spec/volume_spec_4110_p1.json"
run gate_volume_effective_p2_new_spec.txt python3 tools/volume_effective_check.py --pkg "$P2DIR" --spec "$P2SPEC"
run gate_volume_double_p2.txt python3 tools/volume_double_check.py "$P2DIR"
run gate_volume_double_p2_new_spec.txt python3 "$SPECSTAND/tools/volume_double_check.py" "$P2DIR"
run gate_sound_report_all_p2.txt python3 tools/sound_report_all.py --pkg "$P2DIR"
# ── поставка: то, что гейты релиза не проверяют
run gate_p2_volume_check.txt python3 "$HERE/p2_volume_check.py" --pkg "$P2DIR" --prev "$P1DIR" \
  --heard "$CALIB/heard_all.json" --proposed "$CALIB/proposal/proposed_volumes.json" \
  --callsites "$CALIB/callsites.json" --spec "$P2SPEC" --report "$OUT/p2_volume_check.txt"
run gate_verify_patch.txt python3 "$HERE/verify_patch.py" --ref "$P1DIR" --patch "$DELIV/package_patch" \
  --zip "$P2ZIP" --ref-zip "$P1ZIP" --manifest "$P2MAN" --report "$OUT/verify_patch.txt"
echo "DONE"
