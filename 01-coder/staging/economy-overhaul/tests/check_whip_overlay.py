#!/usr/bin/env python3
"""Structural checks only: Forge callbacks and world persistence still need game tests."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
larva = (p / 'entity/BroodLarvaEntity.java').read_text()
econ = (p / 'economy/WhipEconomy.java').read_text()
base = (p / 'block/ThornWhipBlock.java').read_text()
entity = (p / 'block/entity/ThornWhipBlockEntity.java').read_text()
commands = (p / 'command/CarnisCommands.java').read_text()
branch = larva.split('            case WHIP -> {', 1)[1].split('            case SPORE_BLOOMER -> {', 1)[0]
assert 'buildPaidWhip(server, pos)' in branch and 'setBlockAndUpdate' not in branch
path = larva.split('private boolean buildPaidWhip(', 1)[1].split('private boolean buildPaidSpire(', 1)[0]
assert 'dy <= 2' in path
assert path.index('changes.capture') < path.index('WhipEconomy.begin') < path.index('WhipEconomy.start') < path.index('changes.set')
assert 'VerticalBuildFence.withManualWhipTip' in path and 'THORN_WHIP_TIP' in path
assert 'WhipEconomy.canPlacePart' in path and 'WhipEconomy.acceptPart' in path and 'changes.unchanged(cell)' in path
assert 'WhipEconomy.bindBuilt' in path and 'WhipEconomy.finish' in path and 'changes.rollback()' not in path and 'held=true' in path
placement = base.split('void onPlace(', 1)[1].split('void onRemove(', 1)[0]
assert 'VerticalBuildFence.whipTipSuppressed(server,pos)' in placement and 'VerticalBuildFence.legacyWhipTipAllowed(server,pos)' in placement
assert 'server.setBlockAndUpdate(pos.above(),' in placement
assert 'ModBlocks.THORN_WHIP_TIP.get().defaultBlockState()' in placement
assert base.index('WhipEconomy.removed(server, pos)') < base.index('HiveMultipart.whipRemoved')
assert 'economicIdentity.write(tag)' in entity and 'HiveNodeIdentity.readBlock(tag)' in entity
assert 'WhipEconomy.binding(source.getLevel(), pos)' in commands
assert 'prepareSpendDurably(plan)' in econ and 'hasPendingSpend' in econ
assert 'ticket.started' in econ and 'FAILED_WITHOUT_EFFECT' in econ
print('check_whip_overlay: PASS (source structure only)')
