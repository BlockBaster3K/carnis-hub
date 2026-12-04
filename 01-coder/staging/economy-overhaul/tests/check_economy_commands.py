#!/usr/bin/env python3
"""Read-only structural checks; command registration requires a Forge test."""
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
commands = (root / 'command/CarnisCommands.java').read_text()
diag = (root / 'economy/HiveGameDiagnostics.java').read_text()
assert 'Commands.literal("economy")' in commands
assert 'Commands.literal("heart")' in commands and 'Commands.literal("nexus")' in commands
assert 'BlockPosArgument.getBlockPos(context, "pos")' in commands
assert 'HiveEconomyStore.attachExisting(source.getLevel())' in commands
assert 'HiveEconomyData.emptyImage' not in commands and 'bootstrapNew' not in commands
assert 'level.hasChunkAt(pos)' in diag and 'level.isInWorldBounds(pos)' in diag
assert 'getChunk(' not in diag and 'getChunkAt(' not in diag
assert 'UNLOADED_OR_ABSENT' in diag and 'data.removeBlock' not in diag and 'data.removeEntity' not in diag
assert 'EyeEconomy.binding(source.getLevel(), pos)' in commands
organ = commands.split('private static int inspectEconomyOrgan(', 1)[1].split('private static int ', 1)[0]
gate = organ.split('if (binding == null', 1)[1].split('var hive = binding.hive()', 1)[0]
for kind, economy in [('EYE','Eye'), ('PILLAR','Pillar'), ('DOME','Dome'), ('SPIRE','Spire'), ('WHIP','Whip'), ('BLOOMER','Bloomer'), ('SYNAPTIC_PYLON','SynapticPylon'), ('RIB','Rib')]:
    assert 'BlockKind.' + kind in gate, kind + ' rejected by command gate'
    assert economy + 'Economy.binding(source.getLevel(), pos)' in organ
for kind in ('FLUID_BASIN','DIGESTIVE_ORGAN'):
    assert 'BlockKind.' + kind in gate

assert 'plan.sourcePosition()' in commands and 'plan.sourceInstance()' in commands
assert 'BULB_BIRTH' in commands and 'BulbBirthEconomy.childId(tx, 0)' in commands and 'BulbBirthEconomy.childId(tx, 1)' in commands
assert 'Личная биомасса:' in commands and 'Старый фонд измерения (не казна улья):' in commands
print('check_economy_commands: PASS (source structure only)')
