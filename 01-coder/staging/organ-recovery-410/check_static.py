#!/usr/bin/env python3
"""Static source checks and independent deadline model; no Java or game execution."""
from pathlib import Path
from zipfile import ZipFile
root=Path(__file__).resolve().parent/'overlay'
mod=root/'src/main/java/com/carnis/mod'
cd=(mod/'world/OrganRecoveryCooldown.java').read_text()
heart=(mod/'block/entity/PulsingHeartBlockEntity.java').read_text()
larva=(mod/'entity/BroodLarvaEntity.java').read_text()
sentinel=(mod/'entity/HiveSentinelEntity.java').read_text()
for kind in ('SENTINEL','EYE','ALL_SEEING_EYE','PILLAR','DOME','SPIRE','POOL','MAW'):
    assert kind in cd,kind
for text in ('DELAY = 1200L','extends SavedData','getDataStorage().computeIfAbsent',
             'now + DELAY','Kind.valueOf','heartKey','nexusKey','hasChunkAt',
             'HiveNetwork.Kind.HEART','public static void bind','next.is(ModBlocks.ALL_SEEING_EYE',
             'next.is(ModBlocks.NERVE_DOME_CORE','next.is(ModBlocks.ABYSSAL_MAW'):
    assert text in cd,text
for cls in ('HiveEyeBlock','AllSeeingEyeBlock','NervePillarBlock','NerveDomeCoreBlock',
            'SentinelSpireBlock','StomachPoolBlock','AbyssalMawBlock'):
    assert 'OrganRecoveryCooldown.removed' in (mod/f'block/{cls}.java').read_text(),cls
assert 'OrganRecoveryCooldown.destroyed' in sentinel
for text in ('Kind.SENTINEL','Kind.EYE','Kind.PILLAR','Kind.POOL','if (!organReady(level, kind)) return',
             'OrganRecoveryCooldown.bind(level, worldPosition, nexus.getUUID())'):
    assert text in heart,text
for text in ('Kind.MAW','Kind.ALL_SEEING_EYE','Kind.DOME','Kind.SPIRE',
             'recoveryReady(server, originOrSelf(), recoveryKind)','recoveryReady(server, pos, recoveryKind)',
             '!isTaskValid(server, task)'):
    assert text in larva,text
with ZipFile(root.parents[2]/'4.9.0/project-4.9.0-clean.zip') as z:
    # Communication-pylon cooldown implementation is unchanged by this overlay.
    assert not (mod/'world/EyeRelayNetwork.java').exists()
    assert 'destroyedUntil' in z.read('src/main/java/com/carnis/mod/world/EyeRelayNetwork.java').decode()
assert 'mod_version=4.10.0' in (root/'gradle.properties').read_text()
# Isolated specification model, not an execution of Java.
deadlines={('h:one','EYE'):1200, ('n:shared','EYE'):1200, ('h:one','POOL'):900}
def ready(owners, kind, t): return all(deadlines.get((owner,kind),0) <= t for owner in owners)
assert not ready(('h:one','n:shared'),'EYE',1199)
assert ready(('h:one','n:shared'),'EYE',1200)
assert ready(('h:one',),'POOL',900)
assert ready(('h:other',),'EYE',0)
assert not ready(('h:second','n:shared'),'EYE',1199)
print('Static invariants and abstract deadline model OK; Java and Minecraft not executed.')
