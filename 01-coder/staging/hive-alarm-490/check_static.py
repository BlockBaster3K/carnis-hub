#!/usr/bin/env python3
"""Source-level invariants only; does not compile or execute Minecraft."""
from pathlib import Path
root = Path(__file__).resolve().parent
staging = root.parent
out = root / 'overlay'
old = staging / 'combined-482/overlay'
for p in old.rglob('*'):
    if not p.is_file() or p.name in ('README.md', 'MANIFEST.txt', 'gradle.properties'): continue
    assert (out / p.relative_to(old)).read_bytes() == p.read_bytes(), p
java = out / 'src/main/java/com/carnis/mod'
alarm = (java / 'event/HiveRelayAlarm.java').read_text()
relay = (java / 'world/EyeRelayNetwork.java').read_text()
goal = (java / 'entity/ai/HiveRelayDefenseGoal.java').read_text()
old_attack = (java / 'event/HiveAttackEvents.java').read_text()
for text in ('LivingHurtEvent', 'LivingDestroyBlockEvent', 'ProjectileImpactEvent', 'ExplosionEvent.Detonate',
             'EyeRelayNetwork.get(level).linkedTo', 'HiveRelayDefenseGoal.order', 'tryConsumeBiomassPoints(cost)',
             'biomass.addBiomassPoints(cost)', 'GROUP = 4', 'CAP = 8'):
    assert text in alarm, text
assert 'if (activeEye(level, pos, great) == 0) return false;' in relay
assert 'disabledUntil <= level.getGameTime()' in relay
assert 'hasLineOfSight(attacker)' in goal and 'tag.remove(POS)' in goal
assert '@SubscribeEvent' not in old_attack
assert 'mod_version=4.9.0' in (out / 'gradle.properties').read_text()
print('Static invariants OK (does not execute Java).')
