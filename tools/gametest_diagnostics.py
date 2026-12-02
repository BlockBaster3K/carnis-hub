#!/usr/bin/env python3
"""Summarize game server failure in a single GitHub Actions annotation."""
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text(errors='replace').splitlines()
selected = set()
for i, line in enumerate(lines):
    if any(key in line for key in ('InvocationTargetException', 'Caused by:', '[main/ERROR]', '[Server thread/ERROR]', 'FAILED', 'Failed to start', 'Error:')):
        selected.update(range(max(0, i - 2), min(len(lines), i + 9)))
text = '\n'.join(lines[i] for i in sorted(selected))[-16000:]
if not text:
    text = '\n'.join(lines[-100:])[-16000:]
escaped = text.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
print(f'::error title=Game test {sys.argv[2]}::{escaped}')
