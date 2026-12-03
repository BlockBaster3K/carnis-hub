#!/usr/bin/env python3
"""Byte-level integration audit, not compilation or a gameplay test."""
from pathlib import Path
from zipfile import ZipFile
root = Path(__file__).resolve().parents[2]
base = root/'01-coder/4.8.1/project-4.8.1-clean.zip'
package = root/'01-coder/4.9.0/project-4.9.0-clean.zip'
alarm = root/'01-coder/staging/hive-alarm-490/overlay'
growth = root/'01-coder/staging/hive-growth-signal/overlay'
with ZipFile(base) as z:
    expected = {i.filename:z.read(i) for i in z.infolist() if not i.is_dir()}
for p in alarm.rglob('*'):
    if p.is_file(): expected[p.relative_to(alarm).as_posix()] = p.read_bytes()
for rel in ('src/main/java/com/carnis/mod/world/infection/FleshFeeding.java',
            'src/main/java/com/carnis/mod/entity/ai/SentinelProvocation.java',
            'src/main/resources/data/carnis/tags/entity_types/sentinel_signal_immune.json'):
    expected[rel] = (growth/rel).read_bytes()
guard = 'src/main/java/com/carnis/mod/entity/HiveSentinelEntity.java'
s = (growth/guard).read_text()
a = '    public void setOriginNexus(java.util.UUID id)'
assert s.count(a)==1
s = s.replace(a, '    public java.util.UUID getOriginNexus() { return originNexus; }\n'+a)
expected[guard] = s.encode()
with ZipFile(package) as z:
    names = [i.filename for i in z.infolist() if not i.is_dir()]
    assert len(names) == len(set(names)), 'duplicate ZIP entry'
    assert set(names) == set(expected), (set(names)-set(expected), set(expected)-set(names))
    for name in names:
        if name in ('README.md', 'MANIFEST.txt'): continue
        assert z.read(name) == expected[name], name
    assert b'mod_version=4.9.0' in z.read('gradle.properties')
print('Combined package is byte-identical to selected staging, except merged guard and regenerated metadata.')
