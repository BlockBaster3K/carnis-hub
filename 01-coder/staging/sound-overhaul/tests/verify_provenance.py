#!/usr/bin/env python3
"""Verify all source-overlay changes reconstruct the published P7 manifest exactly."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P7_MANIFEST_SHA256 = '875db2cee5b0e5a7d42e2928e695fd085c6a4adb101c3b18f77a0731a5d37f2a'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--base', type=Path, required=True)
    args = parser.parse_args()
    manifest = ROOT / 'p7.manifest.txt'
    if sha(manifest) != P7_MANIFEST_SHA256:
        raise SystemExit('P7 manifest hash mismatch')
    expected = {}
    for line in manifest.read_text().splitlines():
        digest, name = line.split('  ', 1)
        if name in expected: raise SystemExit(f'duplicate manifest entry: {name}')
        expected[name] = digest
    expected.pop('MANIFEST.txt') # internal manifest differs between the clean and sound ZIPs
    actual = {p.relative_to(args.base).as_posix(): sha(p) for p in args.base.rglob('*') if p.is_file() and p.name != 'MANIFEST.txt'}
    changes = json.loads((ROOT/'changes.json').read_text())['changes']
    for change in changes:
        path = change['path']; old = change['base_sha256']; new = change['sound_sha256']
        if actual.get(path) != old: raise SystemExit(f'base mismatch: {path}')
        if new is None: actual.pop(path)
        else:
            if sha(ROOT/'overlay'/path) != new: raise SystemExit(f'overlay mismatch: {path}')
            actual[path] = new
    if actual != expected:
        bad = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
        raise SystemExit(f'P7 manifest mismatch ({len(bad)}): {bad[:20]}')
    print(f'P7 provenance PASS: {len(actual)} source files exactly match handoff manifest')
if __name__ == '__main__': main()
