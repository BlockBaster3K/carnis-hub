#!/usr/bin/env python3
"""Run the repository's sound reachability check with the candidate-specific allowlist."""
import importlib.util
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('sound_orphans', root / 'tools/sound_orphans.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.ALLOWLIST = str(Path(__file__).with_name('sound_allowlist.md'))
raise SystemExit(module.main())
