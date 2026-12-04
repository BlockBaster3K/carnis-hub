#!/usr/bin/env python3
"""Read-only checks of 4.11.0 + staging overlay; no Forge compilation."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

parser = argparse.ArgumentParser()
parser.add_argument('archive', type=Path)
parser.add_argument('--syntax', action='store_true', help='also parse Java using installed tree-sitter and tree-sitter-java')
args = parser.parse_args()
expected = 'fe03485d83e5ad01803437dfab45286753509acea5ca46f2b364dd78615c8314'
with args.archive.open('rb') as src:
    h = hashlib.sha256()
    for chunk in iter(lambda: src.read(1024 * 1024), b''): h.update(chunk)
assert h.hexdigest() == expected, 'wrong 4.11.0 base'
overlay = Path(__file__).resolve().parents[1] / 'overlay'
replacements = {p.relative_to(overlay).as_posix(): p for p in overlay.rglob('*') if p.is_file()}
with zipfile.ZipFile(args.archive) as archive:
    names = archive.namelist()
    assert len(names) == len(set(names)), 'duplicate ZIP entry'
    for name in names:
        path = PurePosixPath(name)
        assert not path.is_absolute() and '..' not in path.parts, 'unsafe ZIP path'
    names = set(names) | set(replacements)
    def content(name):
        return replacements[name].read_bytes() if name in replacements else archive.read(name)
    json_files = sorted(n for n in names if n.startswith('src/') and n.endswith('.json'))
    for name in json_files:
        try: json.loads(content(name))
        except Exception as exc: raise ValueError(f'invalid JSON: {name}') from exc
    print(f'base SHA OK; {len(json_files)} merged JSON files parse')
    if args.syntax:
        from tree_sitter import Language, Parser
        import tree_sitter_java
        java = Parser(Language(tree_sitter_java.language()))
        java_files = sorted(n for n in names if n.startswith('src/') and n.endswith('.java'))
        for name in java_files:
            if java.parse(content(name)).root_node.has_error: raise ValueError(f'Java syntax error: {name}')
        print(f'{len(java_files)} merged Java files parse (not compiled)')
print('check_combined: PASS (static checks only)')
