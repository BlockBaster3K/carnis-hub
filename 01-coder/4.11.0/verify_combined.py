#!/usr/bin/env python3
"""Reconstruct 4.11.0 from published 4.10.0 plus the spore-air overlay."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib, sys
root = Path(__file__).resolve().parents[2]
release = root/'01-coder/4.11.0'
base = root/'01-coder/4.10.0/project-4.10.0-clean.zip'
overlay = root/'01-coder/staging/spore-air-411/overlay'
package = release/'project-4.11.0-clean.zip'
manifest = release/'project-4.11.0-clean.manifest.txt'
sha = lambda data: hashlib.sha256(data).hexdigest()
assert sha(base.read_bytes()) == 'aeb9d7829e9bd6184289f897acf5392fbc980b8e5b119f9a2560cacbc1be0789'
with ZipFile(base) as z:
    entries = [i for i in z.infolist() if not i.is_dir()]
    assert len(entries) == len({i.filename for i in entries})
    files = {i.filename:z.read(i) for i in entries}
for f in sorted(overlay.rglob('*')):
    if f.is_file(): files[f.relative_to(overlay).as_posix()] = f.read_bytes()
assert b'mod_version=4.11.0' in files['gradle.properties']
readme = files['README.md'].decode(); marker = '## 4.10.0:'; assert readme.count(marker) == 1
files['README.md'] = readme.replace(marker, (release/'INTEGRATION_NOTES.md').read_text() + '\n' + marker, 1).encode()
files.pop('MANIFEST.txt')
files['MANIFEST.txt'] = ('Carnis 4.11.0 combined source; game and server tests not run.\n\n' + ''.join(f'{sha(v)}  {k}\n' for k,v in sorted(files.items()))).encode()
manifest_text = ''.join(f'{sha(v)}  {k}\n' for k,v in sorted(files.items()))
if sys.argv[1:] == ['--build']:
    with ZipFile(package,'w',compression=ZIP_DEFLATED,compresslevel=6) as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name,(2020,1,1,0,0,0)); info.compress_type=ZIP_DEFLATED; info.external_attr=0o100644 << 16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=6)
    manifest.write_text(manifest_text)
elif sys.argv[1:]: raise SystemExit('Usage: verify_combined.py [--build]')
with ZipFile(package) as z:
    actual=[i for i in z.infolist() if not i.is_dir()]
    assert len(actual) == len({i.filename for i in actual})
    assert set(files) == {i.filename for i in actual}
    for entry in actual: assert files[entry.filename] == z.read(entry), entry.filename
assert manifest.read_text() == manifest_text
print(f'OK: {len(files)} files, 4.10.0 + overlay, version/metadata, manifest; ZIP {sha(package.read_bytes())}')
