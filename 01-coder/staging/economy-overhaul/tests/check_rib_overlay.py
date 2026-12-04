#!/usr/bin/env python3
"""Structural checks only; real fence neighbor events and chunk saves are not exercised."""
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
larva=(p/'entity/BroodLarvaEntity.java').read_text()
econ=(p/'economy/RibEconomy.java').read_text()
entity=(p/'block/entity/HiveStructureBlockEntity.java').read_text()
block=(p/'block/RibBarricadeBlock.java').read_text()
commands=(p/'command/CarnisCommands.java').read_text()
changes=(p/'world/PromotionWorldChanges.java').read_text()
branch=larva.split('            case RIB -> {',1)[1].split('            case PUSTULE_BASIN -> {',1)[0]
assert 'buildPaidRib(server, pos)' in branch and 'setBlockAndUpdate' not in branch
path=larva.split('private boolean buildPaidRib(',1)[1].split('private boolean buildPaidSynapticPylon(',1)[0]
assert path.index('RibEconomy.chooseAxis') < path.index('changes.capture') < path.index('RibEconomy.begin') < path.index('RibEconomy.start') < path.index('changes.setMatching')
for token in ('changes.unchanged(cell)','RibEconomy.canPlacePart','RibEconomy.acceptPart','RibEconomy.bindBuilt','RibEconomy.finish','RibEconomy.cancelBeforeStart'):
    assert token in path
assert 'state -> state.is(ModBlocks.RIB_BARRICADE.get())' in path and 'changes.rollback()' not in path and 'manual_recovery=true' in path
assert larva.count('RibEconomy.chooseAxis(')>=3
assert 'java.util.function.Predicate<BlockState> accepted' in changes
assert 'BUILD_RIB_X' in econ and 'BUILD_RIB_Z' in econ and 'journalAxis' in econ and 'identityMatchesAll' in econ
assert 'prepareSpendDurably(plan)' in econ and 'FAILED_WITHOUT_EFFECT' in econ
binder=entity.split('boolean bindEconomicRib(',1)[1].split('@Override',1)[0]
assert 'ModBlocks.RIB_BARRICADE.get()' in binder and 'economicIdentity.bind' in binder
assert block.index('RibEconomy.removed(server, pos)') < block.index('HiveNetwork.observe(server, pos, state, false)')
assert 'RibEconomy.binding(source.getLevel(), pos)' in commands
assert 'FleshSupportEconomy.captureAnyFlesh' in econ and 'FleshSupportEconomy.sameAnyFlesh' in econ
assert 'ReinfectBufferEconomy.kind' in econ and 'new FleshSupportEconomy.Snapshot[5]' in econ
assert 'BufferSupportEconomy.capture' in econ and 'BufferSupportEconomy.same' in econ
assert 'TissueBufferEconomy.kind' in econ and 'new BufferSupportEconomy.Snapshot[5]' in econ
for method in ('start(', 'canPlacePart(', 'bindBuilt(', 'finish('):
    section=econ.split(' ' + method, 1)[1].split('\n    }', 1)[0]
    if method != 'start(':
        assert 'active(level,pos,builder,ticket)' in section, method
        section=econ.split(' boolean active(',1)[1].split('\n    }',1)[0]
    assert 'sameFlesh(level,pos,ticket)' in section, method
    assert 'sameBuffers(level,pos,ticket)' in section, method
assert 'RibBuildFence.complete(ticket.construction' in econ
contact=block.split('void entityInside(',1)[1].split('private static boolean isHiveMob',1)[0]
assert contact.count('RibContactFence.allowed(server,pos)') == 2
assert contact.index('RibContactFence.allowed(server,pos)') < contact.index('living.addEffect(') < contact.rindex('RibContactFence.allowed(server,pos)') < contact.index('living.hurt(')
print('check_rib_overlay: PASS (source structure only)')
