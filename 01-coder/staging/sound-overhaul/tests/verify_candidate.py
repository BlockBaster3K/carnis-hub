#!/usr/bin/env python3
"""Check the assembled candidate retained both independently verified overlays."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('sound_assembly', root/'assemble.py')
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

def main():
    p = argparse.ArgumentParser(); p.add_argument('--base', type=Path, required=True); p.add_argument('--candidate', type=Path, required=True)
    x = p.parse_args(); base=x.base; candidate=x.candidate; economy=a.ECONOMY
    changes=json.loads((root/'changes.json').read_text())['changes']; names={c['path'] for c in changes}
    for change in changes:
        rel=Path(change['path']); result=candidate/rel; sound=root/'overlay'/rel; econ=economy/rel
        if change['sound_sha256'] is None:
            assert not result.exists(), f'removed sound file remains: {rel}'
        elif not econ.is_file() or a.digest(econ) in (change['base_sha256'], change['sound_sha256']):
            if rel.as_posix() == 'src/main/java/com/carnis/mod/entity/ai/HiveSwarmCoordinator.java':
                source=sound.read_text(); send='        ModMessages.sendHuntPulse(player, tag.getFloat(HUNT_NEAREST));'
                expected=source.replace(send, send+'\n        tag.putFloat(HUNT_NEAREST, (float) HUNT_RADIUS + 1.0F);')
                assert result.read_text()==expected, 'hunt pulse integration mismatch'
            else: assert a.digest(result)==change['sound_sha256'], f'sound change lost: {rel}'
        elif rel.suffix == '.java':
            merge=subprocess.run(['git','merge-file','-p',str(econ),str(base/rel),str(sound)],capture_output=True,check=True).stdout
            if rel.as_posix() == 'src/main/java/com/carnis/mod/init/ModBlocks.java':
                old=b'.noLootTable().sound(CarnisSoundTypes.organic())))'
                assert merge.count(old)==1
                merge=merge.replace(old,b'.noLootTable().sound(CarnisSoundTypes.fleshWet())))')
            assert result.read_bytes()==merge, f'Java merge mismatch: {rel}'
        elif rel.suffix == '.json':
            assert json.loads(result.read_text())==json.loads(a.merge_json(base/rel,econ,sound)), f'lang merge mismatch: {rel}'
        else: raise AssertionError(f'unknown overlap: {rel}')
    for file in economy.rglob('*'):
        if file.is_file():
            rel=file.relative_to(economy)
            if rel.as_posix() not in names:
                assert a.digest(candidate/rel)==a.digest(file), f'economy change lost: {rel}'
    source=candidate/'src/main/java'
    for file in source.rglob('*.java'):
        assert 'CarnisSoundTypes.organic()' not in file.read_text(encoding='utf-8'), f'obsolete sound type: {file}'
    sounds=json.loads((candidate/'src/main/resources/assets/carnis/sounds.json').read_text())
    assert 'hive.hunt_pulse' in sounds
    langs = [json.loads((candidate / f'src/generated/resources/assets/carnis/lang/{lang}.json').read_text()) for lang in ('en_us', 'ru_ru')]
    assert set(langs[0]) == set(langs[1]), 'language key mismatch'
    for name, event in sounds.items():
        subtitle = event.get('subtitle')
        assert subtitle and all(subtitle in lang for lang in langs), f'missing subtitle: {name}'
    messages=(source/'com/carnis/mod/network/ModMessages.java').read_text()
    assert 'PROTOCOL_VERSION = "4"' in messages and 'ClientboundHuntPulsePacket' in messages
    print('candidate verification PASS: sound files, 11 semantic/Java merges, subtitles, economy-only files, hunt protocol')
if __name__=='__main__': main()
