#!/usr/bin/env python3
"""Structural checks only: the Forge callbacks and saves still need game tests."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
larva = (p / 'entity/BroodLarvaEntity.java').read_text()
econ = (p / 'economy/SpireEconomy.java').read_text()
beacon = (p / 'block/entity/SentinelBeaconBlockEntity.java').read_text()
block = (p / 'block/SentinelSpireBlock.java').read_text()
commands = (p / 'command/CarnisCommands.java').read_text()
branch = larva.split('            case SPIRE -> {', 1)[1].split('            case WHIP -> {', 1)[0]
assert 'buildPaidSpire(server, pos)' in branch and 'setBlockAndUpdate' not in branch
path = larva.split('private boolean buildPaidSpire(', 1)[1].split('private boolean upgradePaidDome(', 1)[0]
assert path.index('changes.capture') < path.index('SpireEconomy.begin') < path.index('SpireEconomy.start') < path.index('changes.set')
assert 'SpireEconomy.bindBuilt' in path and 'SpireEconomy.finish' in path and 'changes.rollback()' not in path and 'held=true' in path
assert 'SpireEconomy.canPlacePart' in path and 'SpireEconomy.acceptPart' in path and 'changes.unchanged(cell)' in path
assert 'economicIdentity.write(tag)' in beacon and 'HiveNodeIdentity.readBlock(tag)' in beacon
assert block.index('SpireEconomy.removed(server, pos)') < block.index('HiveMultipart.spireRemoved')
assert 'SpireEconomy.binding(source.getLevel(), pos)' in commands
assert 'prepareSpendDurably(plan)' in econ and 'hasPendingSpend' in econ
assert 'ticket.started' in econ and 'FAILED_WITHOUT_EFFECT' in econ
print('check_spire_overlay: PASS (source structure only)')
