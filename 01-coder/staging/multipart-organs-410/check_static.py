#!/usr/bin/env python3
"""Source invariants and independent shape models; not a Minecraft/Java test."""
from pathlib import Path
from zipfile import ZipFile

stage = Path(__file__).resolve().parent
mod = stage / 'overlay/src/main/java/com/carnis/mod'
def text(name): return (mod / ('block/' + name + '.java')).read_text()
helper = text('HiveMultipart')
pylon = text('SynapticPylonBlock')
for fragment in ('old.is(next.getBlock())', 'hasChunkAt', 'top.below(i)',
                 'top.below(3)', 'otherCores', 'completeDome',
                 'level.removeBlock(core, false)', 'pos.above() : pos.below()'):
    assert fragment in helper, fragment
for name, method in [('SpireFleshBlock', 'spireRemoved'), ('SentinelSpireBlock', 'spireRemoved'),
                     ('NerveDomeCoreBlock', 'domeCoreRemoved'), ('NerveDomeShellBlock', 'domeShellRemoved'),
                     ('ThornWhipBlock', 'whipRemoved'), ('ThornWhipTipBlock', 'whipRemoved')]:
    assert 'HiveMultipart.' + method in text(name), name
assert 'neighborChanged(' not in text('NerveDomeShellBlock')
assert 'neighborChanged(' not in text('ThornWhipTipBlock')
for fragment in ('Part.BASE, Part.LOWER, Part.UPPER, Part.CROWN', 'pos.below(part.ordinal())',
                 'p.equals(pos) ? state : server.getBlockState(p)', 'server.removeBlock(p, false)',
                 'getStateForPlacement(', 'setPlacedBy('):
    assert fragment in pylon, fragment
assert 'instanceof com.carnis.mod.entity.InfectedSpiderEntity' in text('CarnisWebBlock')
assert 'entity.makeStuckInBlock(state, new Vec3(0.25D, 0.05D, 0.25D))' in text('CarnisWebBlock')
assert 'mod_version=4.10.0' in (stage/'overlay/gradle.properties').read_text()
with ZipFile(stage.parents[1]/'4.9.0/project-4.9.0-clean.zip') as z:
    larva = z.read('src/main/java/com/carnis/mod/entity/BroodLarvaEntity.java').decode()
    assert 'pos.above(2), ModBlocks.SPIRE_FLESH' in larva
    assert 'pos.above(3), ModBlocks.SENTINEL_SPIRE' in larva
    relay = z.read('src/main/java/com/carnis/mod/block/EyeRelayBlock.java').decode()
    assert 'otherState.getValue(UPPER) != upper' in relay and 'relay.removed(server)' in relay
    spider = z.read('src/main/java/com/carnis/mod/entity/InfectedSpiderEntity.java').decode()
    assert 'class InfectedSpiderEntity' in spider and 'setCombatVariant(InfectedVariant variant)' in spider

# Independent model, not a translation or execution of callbacks.
parts = ('base', 'lower', 'upper', 'crown')
def pylon_remainder(column, hit):
    root = hit - parts.index(column[hit])
    full = all(column.get(root+i) == part for i, part in enumerate(parts))
    return {y: p for y, p in column.items() if y != hit and (not full or not root <= y < root+4)}
for hit in range(4):
    column = dict(enumerate(parts)); column.update({i+4:p for i,p in enumerate(parts)})
    assert pylon_remainder(column, hit) == {i+4:p for i,p in enumerate(parts)}
for missing in range(4):
    for hit in range(4):
        if hit == missing: continue
        column = {i:p for i,p in enumerate(parts) if i != missing}
        assert pylon_remainder(column, hit) == {i:p for i,p in column.items() if i != hit}

def dome_complete(core, shells, cores):
    corners = {(core[0]+x, core[1]+z) for x in (-1,1) for z in (-1,1)}
    return corners <= shells and all(sum((s[0]+x,s[1]+z) in cores for x in (-1,1) for z in (-1,1)) == 1 for s in corners)
corners = {(-1,-1),(-1,1),(1,-1),(1,1)}
assert dome_complete((0,0), corners, {(0,0)})
assert not dome_complete((0,0), corners - {(1,1)}, {(0,0)})
assert not dome_complete((0,0), corners, {(0,0),(2,0)})
for hit in range(3):
    spire = {0:'flesh',1:'flesh',2:'spire'}
    assert [spire[i] for i in range(3)] == ['flesh','flesh','spire'] and hit in spire
print('Static invariants and abstract shape models OK; Java and Minecraft not executed.')
