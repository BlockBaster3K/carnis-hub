#!/bin/bash
# Прогон гейтов тега v4.11.0 на Пакете 1 (поверх Пакета 0).
#
# Использование:
#   run_gates.sh <tools_repo> <ref_zip> <p0_zip> <p1_zip> <p0_dir> <p1_dir> <out_dir> <p1_spec> <spec_stand>
#
#   tools_repo  — корень релиза v4.11.0: tools/, 02-reviewer/tools/, 00-board/reports/ (allowlist Пакета 0),
#                 01-coder/3.7.2/project-3.7.2-clean.zip и 03-sound/ — банк с наложенными Пакетами 0 и 1
#   ref_zip     — project-4.11.0-clean.zip (тег)
#   p0_zip      — project-4.11.0-p0.zip;  p0_dir — распакованный Пакет 0
#   p1_zip      — project-4.11.0-p1.zip;  p1_dir — распакованный Пакет 1
#   out_dir     — куда писать gate_*.txt
#   p1_spec     — spec/volume_spec_4110_p1.json из поставки
#   spec_stand  — каталог, где tools → <tools_repo>/tools, а 03-sound/spec/volume_spec_t3202.json — спека Пакета 1
#                 (гейт volume_double_check.py читает спеку только по этому пути)
T=$1; REFZIP=$2; P0ZIP=$3; P1ZIP=$4; P0DIR=$5; P1DIR=$6; OUT=$7; P1SPEC=$8; SPECSTAND=$9
HERE=$(cd "$(dirname "$0")" && pwd)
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
run gate_sound_orphans_p0.txt python3 tools/sound_orphans.py "$P0ZIP"
run gate_sound_orphans_p1.txt python3 tools/sound_orphans.py "$P1ZIP"
run gate_s17_p1_vs_4110.txt python3 tools/sounds_json_semantic.py "$P1ZIP" --prev "$REFZIP"
run gate_s17_p1_vs_p0.txt python3 tools/sounds_json_semantic.py "$P1ZIP" --prev "$P0ZIP"
run gate_sounds_coverage_p1.txt python3 tools/sounds_coverage_check.py --pkg "$P1ZIP" --repo "$P1DIR"
# ── пакет: звук
run gate_crest_master_p1.txt python3 "$HERE/../../4110_p0/scripts/run_crest_master.py" "$P1DIR"
run gate_bank_peak_p1.txt python3 02-reviewer/tools/bank_peak_audit.py "$P1ZIP" --quiet
# ── пакет: громкость
run gate_volume_effective_p0.txt python3 tools/volume_effective_check.py --pkg "$P0DIR" --spec 03-sound/spec/volume_spec_t3202.json
run gate_volume_effective_p1_old_spec.txt python3 tools/volume_effective_check.py --pkg "$P1DIR" --spec 03-sound/spec/volume_spec_t3202.json
run gate_volume_effective_p1_new_spec.txt python3 tools/volume_effective_check.py --pkg "$P1DIR" --spec "$P1SPEC"
run gate_volume_double_p0.txt python3 tools/volume_double_check.py "$P0DIR"
run gate_volume_double_p1.txt python3 tools/volume_double_check.py "$P1DIR"
run gate_volume_double_p1_new_spec.txt python3 "$SPECSTAND/tools/volume_double_check.py" "$P1DIR"
run gate_sound_report_all_p0.txt python3 tools/sound_report_all.py --pkg "$P0DIR"
run gate_sound_report_all_p1.txt python3 tools/sound_report_all.py --pkg "$P1DIR"
# ── банк (с наложенными Пакетами 0 и 1)
run gate_manifest_canon_test.txt python3 tools/manifest_canon_test.py
run gate_sound_check_bank.txt python3 tools/sound_check.py
run gate_infected_sound_audit.txt python3 02-reviewer/tools/infected_sound_audit.py --sounds-dir 03-sound/sounds_380
# ── самопроверка гейта сирот (как в Пакете 0)
run gate_sound_orphans_selftest.txt python3 -m unittest tools.sound_orphans_allowlist_test tools.sound_orphans_alias_test
