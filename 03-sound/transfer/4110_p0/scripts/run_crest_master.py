#!/usr/bin/env python3
"""Run the crest / attack gate (`tools/crest_master.py`) on an unpacked package.

`crest_master` is a module: the gate calls `check_crest_attack(extract_dir)`
and decides the exit code itself. This driver does the same and exits 1 when
the module returns at least one failure.

Usage:
    CARNIS_TOOLS=/path/to/repo/tools python3 run_crest_master.py <unpacked package>
The module reads the bank next to the tools (`../03-sound/masters`,
`../03-sound/baseline_master.json`), the table
`../00-board/reports/sound_crest_baseline.md` and the reference package
`../01-coder/3.7.2/project-3.7.2-clean.zip`; it needs numpy and PyAV.
"""
import os
import sys

sys.path.insert(0, os.environ.get("CARNIS_TOOLS", "tools"))

import crest_master as cm  # noqa: E402

if len(sys.argv) != 2:
    print(__doc__)
    sys.exit(1)

fails = cm.check_crest_attack(sys.argv[1])
print("ПРОВАЛЫ (%d):" % len(fails))
for f in fails:
    print("   - %s" % f)
sys.exit(1 if fails else 0)
