#!/usr/bin/env python3
"""Reconstruct 4.10.0 from 4.9.0 + six audited overlays, and verify byte identity."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import hashlib, sys
root = Path(__file__).resolve().parents[2]
release = root / '01-coder/4.10.0'
base = root / '01-coder/4.9.0/project-4.9.0-clean.zip'
package = release / 'project-4.10.0-clean.zip'
manifest = release / 'project-4.10.0-clean.manifest.txt'
stages = ['tendril-stealth-410','eye-patrol-410','feedback-491','organ-recovery-410','multipart-organs-410','artist-animation-fix-491']
sha = lambda data: hashlib.sha256(data).hexdigest()
assert sha(base.read_bytes()) == '400b6799db63b712a1eead2330f13ea8eba0143e0677e6805c947079d48ef757'
with ZipFile(base) as z:
    entries = [i for i in z.infolist() if not i.is_dir()]
    assert len({i.filename for i in entries}) == len(entries)
    files = {i.filename:z.read(i) for i in entries}
seen = {}
exceptions = {'README.md','MANIFEST.txt','gradle.properties'}
merge = {'src/main/java/com/carnis/mod/block/NerveDomeCoreBlock.java', 'src/main/java/com/carnis/mod/block/SentinelSpireBlock.java'}
for stage in stages:
    overlay = root / '01-coder/staging' / stage / 'overlay'
    for f in sorted(overlay.rglob('*')):
        if not f.is_file(): continue
        rel = f.relative_to(overlay).as_posix()
        if rel in exceptions: continue
        if rel in seen:
            assert rel in merge and seen[rel] == 'organ-recovery-410' and stage == 'multipart-organs-410', (rel, seen[rel], stage)
            cooldown = files[rel].decode()
            multipart = f.read_text()
            hook = '        if (level instanceof net.minecraft.server.level.ServerLevel cooldownLevel)\n            com.carnis.mod.world.OrganRecoveryCooldown.removed(cooldownLevel, pos, state, next);\n'
            assert cooldown.count(hook) == 1 and hook not in multipart
            anchor = '        super.onRemove(state, level, pos, next, moving);'
            assert multipart.count(anchor) == 1
            files[rel] = multipart.replace(anchor, hook + anchor).encode()
        else:
            files[rel] = f.read_bytes()
        seen[rel] = stage
assert all(seen[k] == 'multipart-organs-410' for k in merge)
props = files['gradle.properties']; assert props.count(b'mod_version=4.9.0') == 1
files['gradle.properties'] = props.replace(b'mod_version=4.9.0', b'mod_version=4.10.0')
readme = files['README.md'].decode(); marker = '## 4.9.0:'; assert readme.count(marker) == 1
files['README.md'] = readme.replace(marker, (release/'INTEGRATION_NOTES.md').read_text() + marker, 1).encode()
files.pop('MANIFEST.txt')
files['MANIFEST.txt'] = ('Carnis 4.10.0 combined source; game and server tests not run.\n\n' + ''.join(f'{sha(data)}  {name}\n' for name,data in sorted(files.items()))).encode()
manifest_text = ''.join(f'{sha(data)}  {name}\n' for name,data in sorted(files.items()))
# Check the paths which bridge multipart deletion to cooldown and ordinary block removal.
for rel, method in [('NerveDomeCoreBlock.java','domeCoreRemoved'),('SentinelSpireBlock.java','spireRemoved')]:
    text = files['src/main/java/com/carnis/mod/block/'+rel].decode()
    assert text.count('OrganRecoveryCooldown.removed') == 1 and text.count('HiveMultipart.'+method) == 1
helper = files['src/main/java/com/carnis/mod/block/HiveMultipart.java'].decode()
assert 'level.removeBlock(core, false)' in helper and 'level.removeBlock(part, false)' in helper
if sys.argv[1:] == ['--build']:
    with ZipFile(package, 'w', compression=ZIP_DEFLATED, compresslevel=6) as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (2020,1,1,0,0,0)); info.compress_type = ZIP_DEFLATED; info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
    manifest.write_text(manifest_text)
elif sys.argv[1:]: raise SystemExit('Usage: verify_combined.py [--build]')
with ZipFile(package) as z:
    actual = [i for i in z.infolist() if not i.is_dir()]
    assert len(actual) == len({i.filename for i in actual})
    assert set(files) == {i.filename for i in actual}
    for entry in actual: assert files[entry.filename] == z.read(entry), entry.filename
assert manifest.read_text() == manifest_text
print(f'OK: {len(files)} files, all six overlays, two explicit callback merges, SHA manifest; ZIP {sha(package.read_bytes())}')
