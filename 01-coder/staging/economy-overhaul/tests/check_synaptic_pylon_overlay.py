#!/usr/bin/env python3
"""Structural checks only; does not run Forge or actual multipart callbacks."""
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
larva=(p/'entity/BroodLarvaEntity.java').read_text()
econ=(p/'economy/SynapticPylonEconomy.java').read_text()
entity=(p/'block/entity/HiveStructureBlockEntity.java').read_text()
block=(p/'block/SynapticPylonBlock.java').read_text()
commands=(p/'command/CarnisCommands.java').read_text()
branch=larva.split('            case PYLON -> {',1)[1].split('            case RIB -> {',1)[0]
assert 'buildPaidSynapticPylon(server, pos)' in branch and 'setBlockAndUpdate' not in branch
path=larva.split('private boolean buildPaidSynapticPylon(',1)[1].split('private boolean buildPaidBloomer(',1)[0]
assert path.index('changes.capture') < path.index('SynapticPylonEconomy.begin') < path.index('SynapticPylonEconomy.start') < path.index('changes.set')
for token in ('changes.unchanged(pos.above(dy))','changes.unchanged(cell)','SynapticPylonEconomy.canPlacePart','SynapticPylonEconomy.acceptPart','SynapticPylonEconomy.bindBuilt','SynapticPylonEconomy.finish','SynapticPylonEconomy.cancelBeforeStart'):
    assert token in path
assert all('SynapticPylonBlock.Part.'+part in path for part in ('BASE','LOWER','UPPER','CROWN'))
assert 'changes.rollback()' not in path and 'manual_recovery=true' in path
assert 'SynapticPylonEconomy.mayBuild(server, above, this)' in larva
assert 'case PYLON -> isPylonSiteValid(server, pos)' in larva and 'SynapticPylonEconomy.mayBuild(server, pos, this)' in larva
assert 'NeuralMossBlockEntity' in econ and 'FleshTransitionBlockEntity' in econ
assert 'prepareSpendDurably(plan)' in econ and 'identityMatchesAll' in econ and 'FAILED_WITHOUT_EFFECT' in econ
assert 'economicIdentity.write(tag)' in entity and 'HiveNodeIdentity.readBlock(tag)' in entity
binder=entity.split('boolean bindEconomicPylon(',1)[1].split('@Override',1)[0]
assert 'ModBlocks.SYNAPTIC_PYLON.get()' in binder
onremove=block.split('public void onRemove(',1)[1].split('super.onRemove',1)[0]
assert 'com.carnis.mod.economy.SynapticPylonEconomy.removed(server, pos)' in onremove
assert onremove.index('SynapticPylonEconomy.removed') < onremove.index('HiveNetwork.observe') < onremove.index('PylonWorldFence.cascade')
assert 'PylonWorldFence.assembleLegacy(server,pos)' in block and 'PylonWorldFence.auraAllowed(level,pos)' in block
assert 'getStateForPlacement(' in block and 'setPlacedBy(' in block
placement=block.split('getStateForPlacement(',1)[1].split('setPlacedBy(',1)[0]
assert 'DestructionFence.allowed(server,p)' in placement and 'getBlockState(p).isAir()' in placement
item=block.split('setPlacedBy(',1)[1].split('// --- Аура',1)[0]
assert 'PylonWorldFence.assembleLegacy(server,pos)' in item and 'server.removeBlock' not in item
assert block.index('PylonWorldFence.auraAllowed(level,pos)') < block.index('mob.addEffect(')
assert 'PylonBuildFence.complete(ticket.construction' in econ and 'PylonBuildFence.entity(ticket.construction' in econ
assert 'SynapticPylonEconomy.binding(source.getLevel(), pos)' in commands
print('check_synaptic_pylon_overlay: PASS (source structure only)')
