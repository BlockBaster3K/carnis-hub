#!/usr/bin/env python3
"""Structural integration checks only; not a Forge callback test."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
read = lambda f: (p / f).read_text(encoding='utf-8')
core = read('block/NerveDomeCoreBlock.java')
be = read('block/entity/NerveDomeCoreBlockEntity.java')
builder = read('entity/BroodLarvaEntity.java')
journal = read('economy/HiveSpendJournal.java')
data = read('economy/HiveEconomyData.java')
helper = read('economy/DomeEconomy.java')
assert 'buildShellRing(server, pos)' in core and 'DomeEconomy.removed(economicLevel, pos)' in core
assert 'economicIdentity.write(tag)' in be and 'HiveNodeIdentity.readBlock(tag)' in be
assert builder.count('DomeEconomy.mayUpgrade(') >= 2
section = builder.split('private boolean upgradePaidDome(', 1)[1].split('private boolean buildPaidBasin(', 1)[0]
assert section.index('changes.capture(core)') < section.index('DomeEconomy.begin(') < section.index('changes.set(core,')
assert 'changes.capture(core.offset(dx, 0, dz))' in section
assert 'DomeEconomy.bindBuilt(' in section and 'DomeEconomy.settle(' in section
assert 'DomeShellFence.withManualShells(' in section and 'DomeEconomy.acceptCore(' in section
assert 'changes.unchanged(shell)' in section and 'DomeEconomy.canPlaceShell(' in section
assert 'changes.set(shell,' in section and 'DomeEconomy.start(' in section and 'DomeEconomy.acceptShell(' in section
assert 'changes.rollback()' not in section and 'manual_recovery=true' in section
assert 'DomeShellFence.autoSuppressed(server, pos)' in core and 'DomeShellFence.legacyAllowed(server, shell)' in core
assert 'UPGRADE_DOME(120, false)' in journal and 'positions(Plan plan)' in journal
assert 'HiveSpendJournal.positions(plan)' in data and 'result.overlaps(p)' in journal
assert 'neighborhoodClear' in helper and 'newInstance(ticket.tx())' in helper
assert 'DomeEconomy.binding(source.getLevel(), pos)' in read('command/CarnisCommands.java')
print('check_dome_overlay: PASS (source structure only)')
