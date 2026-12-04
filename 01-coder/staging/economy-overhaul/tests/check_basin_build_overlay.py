#!/usr/bin/env python3
"""Structure checks only; cannot prove runtime callback order or real world saves."""
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
larva=(p/'entity/BroodLarvaEntity.java').read_text()
econ=(p/'economy/BasinEconomy.java').read_text()
data=(p/'economy/HiveEconomyData.java').read_text()
for method in ('findBasinSite(', 'findPustuleSite('):
    body=larva.split(method,2)[-1].split('return best;',1)[0]
    assert 'BasinEconomy.mayBuildBasin(' in body
valid=larva.split('private boolean isTaskValid(',1)[1].split('private boolean build(',1)[0]
assert valid.count('BasinEconomy.mayBuildBasin(')==2
body=larva.split('private boolean buildPaidBasin(',1)[1].split('private final class EatMeatGoal',1)[0]
assert body.index('changes.capture') < body.index('BasinEconomy.beginBasinBuild') < body.index('BasinEconomy.startBasinBuild') < body.index('changes.set')
assert 'changes.unchanged(cell)' in body and 'BasinEconomy.canReplaceBasinCell' in body
assert 'changes.rollback()' not in body and 'held=true' in body and 'manual_recovery=true' in body
assert body.count('settleBasinBuild(server, center, ticket, false, true)')==1
assert body.index('settleBasinBuild(server, center, ticket, false, true)') < body.index('changes.set')
assert 'FleshTransitionBlockEntity' in econ and 'state.hasBlockEntity() || be != null' in econ
assert 'FleshSupportEconomy.capture(level,cell,hive,null)' in econ
assert 'FleshSupportEconomy.same(level,original,ticket.hive,ticket.tx)' in econ
assert 'claimsSpendPositionExcept(cell.asLong(),ticket.tx)' in econ and 'claimsPromotionPosition(cell.asLong())' in econ
assert 'allBasinFleshUnchanged(level,pos,ticket)' in econ.split('boolean startBasinBuild(',1)[1].split('\n    }',1)[0]
assert 'unchangedBasinFlesh(level,cell,ticket,index)' in econ.split('boolean canReplaceBasinCell(',1)[1].split('\n    }',1)[0]
assert 'ticket.started && current' in econ and '!ticket.started && noWorldAction' in econ
assert 'spends.claimsTarget(cell)' in data and 'promotions.claimsBlock(cell, plan.targetInstance())' in data
for branch, nextbranch, call in [('MAW','EYE','BasinEconomy.settleUpgrade'),('EYE','DOME','EyeEconomy.settleUpgrade')]:
    section=larva.split('            case '+branch+' -> {',1)[1].split('            case '+nextbranch+' -> {',1)[0]
    assert 'if (!changed)' in section and call+'(server, pos, upgrade, false)' not in section
print('check_basin_build_overlay: PASS (source structure only)')
