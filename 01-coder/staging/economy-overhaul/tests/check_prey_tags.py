#!/usr/bin/env python3
import json
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'overlay/src/main/resources/data/carnis/tags/entity_types'
sets = []
for key in ('small', 'large', 'excluded'):
    tag = json.loads((root / f'economy_{key}_prey.json').read_text())
    assert tag['replace'] is False and len(tag['values']) == len(set(tag['values']))
    assert all(v.startswith('minecraft:') for v in tag['values'])
    sets.append(set(tag['values']))
assert not (sets[0] & sets[1]) and not (sets[0] & sets[2]) and not (sets[1] & sets[2])
assert 'minecraft:cow' not in set.union(*sets)
print('check_prey_tags: PASS (default tag data, no Forge datapack loading)')
