#!/usr/bin/env python3
"""Verify source provenance, clip compatibility and overlay reconstruction, without running the game."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import re

stage = Path(__file__).resolve().parent
overlay = stage / 'overlay'
base_path = stage.parents[1] / '4.9.0/project-4.9.0-clean.zip'
handoff_path = stage / 'Carnis_AnimFix_4.9.0_HANDOFF.zip'
def sha(data): return hashlib.sha256(data).hexdigest()
assert sha(base_path.read_bytes()) == '400b6799db63b712a1eead2330f13ea8eba0143e0677e6805c947079d48ef757'
assert sha(handoff_path.read_bytes()) == 'ccc1db0ea733ea7368e4cb24e4b3290462355731fa67b6196edec7c620775423'
ids = {'flesh_amalgam', 'infected_enderman_b'} | {
    f'infected_{mob}{suffix}' for mob in ('zombie','skeleton','spider','creeper','evoker','pillager','witch','ravager') for suffix in ('','_b')}
assert len(ids) == 18
b_adapted = {f'infected_{mob}_b' for mob in ('zombie','skeleton','spider','creeper')}
wiring = {
    'InfectedEndermanBEntity':'infected_enderman_b', 'InfectedEvokerEntity':'infected_evoker',
    'InfectedEvokerBEntity':'infected_evoker_b', 'InfectedPillagerEntity':'infected_pillager',
    'InfectedPillagerBEntity':'infected_pillager_b', 'InfectedWitchEntity':'infected_witch',
    'InfectedWitchBEntity':'infected_witch_b', 'InfectedRavagerEntity':'infected_ravager',
    'InfectedRavagerBEntity':'infected_ravager_b'}
resource = 'src/main/resources/assets/carnis/animations/entity/'
java = 'src/main/java/com/carnis/mod/entity/'
root = 'Carnis_AnimFix_4.9.0_HANDOFF/'
with ZipFile(base_path) as base, ZipFile(handoff_path) as source:
    sums = source.read(root + 'SHA256SUMS.txt').decode().splitlines()
    assert len(sums) == 30
    for line in sums:
        digest, name = line.split('  ', 1)
        assert sha(source.read(root + name)) == digest, name
    source_ids = {Path(n).name.removesuffix('.animation.json') for n in source.namelist() if n.startswith(root+resource) and n.endswith('.animation.json')}
    assert source_ids == ids
    for mob in sorted(ids):
        path = resource + mob + '.animation.json'
        raw = source.read(root + path)
        adapted = raw
        if mob in b_adapted:
            adapted = raw.replace(('"animation.' + mob + '.').encode(), ('"animation.' + mob[:-2] + '.').encode())
            assert adapted != raw
        assert (overlay/path).read_bytes() == adapted, path
        new = json.loads(adapted)
        original = json.loads(base.read(path))
        assert {k:v for k,v in new.items() if k != 'animations'} == {k:v for k,v in original.items() if k != 'animations'}
        key = 'animation.' + (mob[:-2] if mob in b_adapted else mob) + '.walk'
        clip = new['animations'][key]
        old_other = {k:v for k,v in original['animations'].items() if k != key}
        new_other = {k:v for k,v in new['animations'].items() if k != key}
        assert old_other == new_other, 'non-walk clips changed: ' + mob
        assert clip['loop'] is True and clip['animation_length'] > 0
        if key in original['animations']:
            assert original['animations'][key]['animation_length'] == clip['animation_length'], mob
        geo_path = 'src/main/resources/assets/carnis/geo/entity/' + mob + '.geo.json'
        model = json.loads(base.read(geo_path))
        bones = {bone['name'] for geometry in model['minecraft:geometry'] for bone in geometry['bones']}
        assert set(clip['bones']) <= bones, (mob, set(clip['bones'])-bones)
        for bone, channels in clip['bones'].items():
            for channel, frames in channels.items():
                if not isinstance(frames, dict): continue
                try: ordered = sorted(frames.items(), key=lambda pair: float(pair[0]))
                except ValueError: continue
                if len(ordered) < 2: continue
                a,b = ordered[0][1],ordered[-1][1]
                if isinstance(a,list) and isinstance(b,list) and all(isinstance(v,(int,float)) for v in a+b):
                    assert len(a)==len(b) and all(abs(x-y)<=0.01 for x,y in zip(a,b)), (mob,bone,channel)
    for cls, mob in wiring.items():
        path = java + cls + '.java'
        old = base.read(path).decode()
        idle = f'    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.{mob}.idle");'
        assert old.count(idle) == 1
        expected = old.replace(idle, idle + f'\n    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.{mob}.walk");')
        assert expected.count('protected RawAnimation locomotionAnim() { return IDLE; }') == 1
        expected = expected.replace('protected RawAnimation locomotionAnim() { return IDLE; }', 'protected RawAnimation locomotionAnim() { return WALK; }')
        assert (overlay/path).read_text() == expected, cls
        anim = json.loads((overlay/(resource+mob+'.animation.json')).read_bytes())['animations']
        requested = set(re.findall(r'"(animation\.'+mob+r'\.[^"]+)"', expected))
        assert requested <= anim.keys(), (mob, requested - anim.keys())
    for mob in ('zombie','skeleton','spider','creeper'):
        entity = base.read(java + 'Infected' + mob.title() + 'Entity.java').decode()
        requested = set(re.findall(r'"(animation\.infected_'+mob+r'\.[^"]+)"', entity))
        assert requested
        for suffix in ('','_b'):
            clips = json.loads((overlay/(resource+'infected_'+mob+suffix+'.animation.json')).read_bytes())['animations']
            assert requested <= clips.keys(), (mob,suffix,requested-clips.keys())
    controller = base.read(java+'SecondWaveInfectedEntity.java').decode()
    for phrase in ('state.isMoving() && hasLocomotion()', 'WalkAnimationSync.factor(this)', 'return state.setAndContinue(locomotionAnim())', 'return state.setAndContinue(idleAnim())'):
        assert phrase in controller
    assert (overlay/'gradle.properties').read_bytes() == base.read('gradle.properties').replace(b'mod_version=4.9.0',b'mod_version=4.9.1')
    reconstructed = {entry.filename:base.read(entry) for entry in base.infolist() if not entry.is_dir()}
    for f in overlay.rglob('*'):
        if f.is_file(): reconstructed[f.relative_to(overlay).as_posix()] = f.read_bytes()
    expected = {line[66:]:line[:64] for line in (stage/'project-4.9.1-clean.manifest.txt').read_text().splitlines()}
    assert set(expected) == set(reconstructed)
    assert all(sha(data) == expected[path] for path,data in reconstructed.items())
print(f'30 package checksums, {len(ids)} resources, {len(wiring)} Java wirings, clip/bone/loop invariants and {len(reconstructed)} reconstructed hashes OK; no game or Java executed.')
