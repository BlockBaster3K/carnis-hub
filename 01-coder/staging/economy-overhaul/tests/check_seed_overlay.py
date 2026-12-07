#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
handler=(p/'event/InfectionHandler.java').read_text()
seed=(p/'economy/SeedFleshEconomy.java').read_text()
flesh=(p/'block/entity/FleshTransitionBlockEntity.java').read_text()
mutation=(p/'world/infection/VeinMutationEngine.java').read_text()
feeding=(p/'world/infection/FleshFeeding.java').read_text()
area=handler.split('private static void seedGround',1)[1].split('private static void finish',1)[0]
assert area.index('if (!identity.isValid()) return') < area.index('boolean paid = identity.isBound()')
assert 'if (paid && com.carnis.mod.economy.HiveFocusGame.memberHive(level, host) == null) return' in area
assert 'if (paid) com.carnis.mod.economy.SeedBufferEconomy.seed(level, host, ground, old, replacement' in area
assert 'InfestationMappings.familyOf(old)' in area and 'ModBlocks.LIVING_FLESH.get().defaultBlockState()' not in area
assert '!paid && !com.carnis.mod.economy.LegacyMemberFence.allowed(level, host)' in area
assert 'DestructionFence.allowed(level, ground)' in area and 'DestructionFence.allowed(level, pos)' in area
assert area.index('if (paid) return;') < area.index('ModBlocks.FLESH_VEINS.get().getStateForPlacement')
assert seed.index('prepareSpendDurably(plan)') < seed.index('level.setBlockAndUpdate') < seed.index('flesh.bindEconomicIdentity(hive, tx)') < seed.index('settle(data, tx, true)')
assert 'setBlockAndUpdate(pos, expected)' not in seed and 'held=true world_save_atomic=false' in seed
assert 'HiveSpendJournal.State.COMMITTED' in seed and 'plan.targetPosition().longValue() == pos.asLong()' in seed
assert 'economicIdentity.write(tag)' in flesh and 'HiveNodeIdentity.readBlock(tag)' in flesh
assert 'SeedFleshEconomy.legacyFleshAllowed(level, source)' in mutation.split('private static void spread',1)[1]
assert 'WaterInfectionFence.capture(level, fleshPos)' in feeding and 'WaterInfectionFence.target(level, source, target)' in feeding
print('check_seed_overlay: PASS (source structure only)')
