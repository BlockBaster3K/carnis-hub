#!/usr/bin/env python3
"""Static invariants and independent time model; no Java or game execution."""
from pathlib import Path
from zipfile import ZipFile
root = Path(__file__).resolve().parent
java = root/'overlay/src/main/java/com/carnis/mod'
e = (java/'entity/ParasiticTendrilEntity.java').read_text()
h = (java/'entity/ai/HuntHiveGoal.java').read_text()
v = (java/'event/TendrilStealthEvents.java').read_text()
m = (java/'client/model/ParasiticTendrilModel.java').read_text()
r = (java/'client/renderer/ParasiticTendrilRenderer.java').read_text()
for x in ('STEALTH_TICKS = 100', 'STEALTH_INTERVAL = 600', 'now + STEALTH_TICKS',
          'now + STEALTH_INTERVAL', 'entityData.set(STEALTH, true)', 'tryStealth(getTarget())',
          'CarnisStealthUntil', 'CarnisStealthReadyAt', 'getTarget() == target'):
    assert x in e, x
assert '!tendril.isStealthed()' in h and 'canContinueToUse()' in h
for x in ('LivingChangeTargetEvent', 'event.setCanceled(true)', 'mob.setTarget(null)',
          'MemoryModuleType.ATTACK_TARGET', 'SwellGoal', 'goal.stop()', 'creeper.setSwellDir(-1)',
          '!creeper.isIgnited()'):
    assert x in v, x
assert 'entityTranslucent(texture)' in m and 'super.getRenderType(e, texture)' in m
assert 'Color.ofRGBA(1F, 1F, 1F, .5F)' in r and 'Color.WHITE' in r
# Infection attempt stays byte-for-byte the same as published 4.9.0.
with ZipFile(root.parents[1]/'4.9.0/project-4.9.0-clean.zip') as archive:
    old = archive.read('src/main/java/com/carnis/mod/entity/ParasiticTendrilEntity.java').decode()
    start, end = '@Override public boolean doHurtTarget(', '@Override public void registerControllers('
    assert e[e.index(start):e.index(end)] == old[old.index(start):old.index(end)]
# Independent timing model including unloaded world time; it doesn't execute the Java code.
until, ready = 100, 600
assert all(t < until for t in (0, 1, 99)) and not 100 < until
assert all(t < ready for t in (100, 200, 599)) and not 600 < ready
assert 700 < 700 + 100 and 700 + 600 == 1300
assert 'mod_version=4.10.0' in (root/'overlay/gradle.properties').read_text()
print('Static invariants and abstract timing OK; Java and Minecraft not executed.')
