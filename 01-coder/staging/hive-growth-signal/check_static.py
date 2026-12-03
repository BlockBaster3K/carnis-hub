#!/usr/bin/env python3
"""Static source invariants and an abstract sampling check. No Java or Minecraft execution."""
import json
from math import gcd
from pathlib import Path
root = Path(__file__).resolve().parent / 'overlay'
java = root / 'src/main/java/com/carnis/mod'
feed = (java/'world/infection/FleshFeeding.java').read_text()
guard = (java/'entity/HiveSentinelEntity.java').read_text()
signal = (java/'entity/ai/SentinelProvocation.java').read_text()
for text in ('MAX_PROBES = 24', 'ATTEMPT_DIVISOR = 4', '3 + random.nextInt(3)',
             'step % 3 == 0 || step % 5 == 0', 'addBiomassPoints(biomass)',
             'growthSuppressionStrength.get()', 'HiveNetwork.heartAlive(level)'):
    assert text in feed, text
for step in range(1, 75):
    if gcd(step, 75) != 1: continue
    for start in range(75):
        assert len({(start+i*step) % 75 for i in range(24)}) == 24
for text in ('signalDigestionTarget', 'sentinel_signal_immune', 'RADIUS = 128D',
             'TamableAnimal', 'AbstractHorse', 'OwnableEntity', 'isLeashed()',
             'mob.getTarget() != null', 'WaterBoundPathNavigation', 'FlyingPathNavigation',
             'level.hasChunkAt(p)', '1200L'):
    assert text in signal, text
assert 'setTarget(' not in signal and 'HypnosisEvents' not in signal
assert 'SentinelProvocation.pulse(server, this)' in guard
assert 'originNexus = null; targetCache' not in guard
values = json.loads((root/'src/main/resources/data/carnis/tags/entity_types/sentinel_signal_immune.json').read_text())['values']
assert {'minecraft:wither', 'minecraft:ender_dragon', 'minecraft:warden', 'minecraft:elder_guardian'} <= set(x for x in values if isinstance(x, str))
for offset in range(1200):
    assert sum((tick+offset)%1200 == 0 for tick in range(1200)) == 1
assert 'mod_version=4.9.0' in (root/'gradle.properties').read_text()
print('Static invariants and abstract sampling/scheduling OK; no Java executed.')
