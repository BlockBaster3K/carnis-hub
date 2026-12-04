#!/usr/bin/env python3
"""Structural checks only; Forge callbacks and actual saved chunks are not exercised."""
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
larva=(p/'entity/BroodLarvaEntity.java').read_text()
econ=(p/'economy/BloomerEconomy.java').read_text()
entity=(p/'block/entity/SporeBloomerBlockEntity.java').read_text()
block=(p/'block/SporeBloomerBlock.java').read_text()
commands=(p/'command/CarnisCommands.java').read_text()
branch=larva.split('            case SPORE_BLOOMER -> {',1)[1].split('            case PYLON -> {',1)[0]
assert 'buildPaidBloomer(server, pos)' in branch and 'setBlockAndUpdate' not in branch
path=larva.split('private boolean buildPaidBloomer(',1)[1].split('private boolean buildPaidWhip(',1)[0]
assert path.index('changes.capture') < path.index('BloomerEconomy.begin') < path.index('changes.unchanged') < path.index('BloomerEconomy.start') < path.index('changes.set')
assert 'BloomerEconomy.cancelBeforeStart' in path and 'BloomerEconomy.bindBuilt' in path and 'BloomerEconomy.finish' in path
assert 'changes.rollback()' not in path and 'held=true' in path
search=larva.split('private BlockPos findSporeBloomerSite(',1)[1].split('return best;',1)[0]
assert 'BloomerEconomy.mayBuild' in search
assert 'SPORE_BLOOMER -> isSporeBloomerSiteValid' in larva and larva.count('BloomerEconomy.mayBuild(')>=3
assert 'SporeSproutBlockEntity' in econ and 'FleshTransitionBlockEntity' in econ
assert 'prepareSpendDurably(plan)' in econ and 'FAILED_WITHOUT_EFFECT' in econ and 'ticket.started' in econ
assert 'economicIdentity.write(tag)' in entity and 'HiveNodeIdentity.readBlock(tag)' in entity
assert 'tag.putInt(COOLDOWN_TAG, eruptionCooldown)' in entity and 'pendingBurstTicks = tag.contains(PENDING_TAG)' in entity
assert block.index('BloomerEconomy.removed(server, pos)') < block.index('HiveNetwork.observe(server, pos, state, false)')
assert 'BloomerEconomy.binding(source.getLevel(), pos)' in commands
print('check_bloomer_overlay: PASS (source structure only)')
