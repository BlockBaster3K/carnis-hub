#!/usr/bin/env python3
"""Static source checks and isolated models; not a Java or Minecraft test."""
from pathlib import Path
import json
from zipfile import ZipFile
root=Path(__file__).resolve().parent/'overlay'
mod=root/'src/main/java/com/carnis/mod'
tier=(mod/'world/infection/VeinTierEngine.java').read_text()
index=(mod/'world/infection/VeinPendingPulses.java').read_text()
infection=(mod/'event/InfectionHandler.java').read_text()
signal=(mod/'entity/ai/HiveCombatSignal.java').read_text()
order=(mod/'entity/ai/HiveRelayDefenseGoal.java').read_text()
for text in ('MAX_CASCADE = 24','MAX_CHAIN = 5','index.hasChildren(source, first.identity())',
             'i < MAX_CHAIN - 1','VeinPendingPulses.get(level).hasPending', 'retryAbsorption(level, link.pos())'):
    assert text in tier,text
for text in ('children = new HashMap<>()', 'result.linkChild(key, parent)', 'unlinkChild(key, old.parent())',
             'linkChild(key, node.parent())', 'public boolean hasChildren'):
    assert text in index,text
for kind in ('Zombie','Skeleton','Creeper','Spider'):
    assert f'import com.carnis.mod.entity.Infected{kind}Entity;' in infection
    assert f'instanceof Infected{kind}Entity' in infection
    with ZipFile(root.parents[2]/'4.9.0/project-4.9.0-clean.zip') as archive:
        model=archive.read(f'src/main/java/com/carnis/mod/client/model/Infected{kind}GeoModel.java').decode()
        assert 'isVariantA()' in model
assert infection.index('InfectedVariant.random(level.random)') < infection.index('converted.setHealth(')
with ZipFile(root.parents[2]/'4.9.0/project-4.9.0-clean.zip') as archive:
    assert 'return random.nextBoolean() ? B : A;' in archive.read('src/main/java/com/carnis/mod/entity/InfectedVariant.java').decode()
for name in ('InfectedZombieEntity','SecondWaveInfectedEntity','FleshbornEntity'):
    s=(mod/f'entity/{name}.java').read_text()
    assert 'getTarget() == target' in s and 'HiveCombatSignal.alert' in s
for text in ('QUIET_TICKS = 100L','now - last > QUIET_TICKS','now - last <= QUIET_TICKS',
             'HiveRelayDefenseGoal.orderedAttacker(mob)', 'new WeakHashMap<>()'):
    assert text in signal,text
assert 'tag.hasUUID(ATTACKER)' in order
values=json.loads((root/'src/main/resources/data/carnis/tags/items/raw_meats.json').read_text())['values']
assert {'id':'#forge:raw_meats','required':False} in values and 'minecraft:beef' in values
assert 'mod_version=4.9.1' in (root/'gradle.properties').read_text()
# Independent simple chain model: exactly one child, cap 5, root absorbs on fifth.
parents=[None]; tiers=[1]; children={}
for n in range(2,6):
    source=n-2
    assert source not in children and len(parents)<5
    children[source]=n-1; parents.append(source); tiers.append(1)
    cur=source; overflow=[]
    while cur is not None:
        if tiers[cur]<4: tiers[cur]+=1
        else: overflow.append(cur)
        cur=parents[cur]
    assert (0 in overflow)==(n==5)
assert len(parents)==5 and 0 in children
# Independent sound model: repeated acquisition within an active episode is quiet.
def sounds(times, quiet=100):
    last=None; out=[]
    for t in times:
        out.append(last is None or t-last>quiet); last=t
    return out
assert sounds([0,5,90,190,291]) == [True,False,False,False,True]
print('Static source invariants and abstract chain/sound models OK; Java and Minecraft not executed.')
