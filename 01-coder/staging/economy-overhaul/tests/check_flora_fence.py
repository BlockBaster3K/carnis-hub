#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
flesh=(p/'block/FleshBlock.java').read_text()
foraging=(p/'ecology/MaggotForaging.java').read_text()
brood=(p/'entity/BroodLarvaEntity.java').read_text()
randomtick=flesh.split('public void randomTick',1)[1].split('private static int countNearbyFlora',1)[0]
assert randomtick.count('FloraGrowthFence.legacyAllowed(level, pos, above)')==2
assert randomtick.index('FloraGrowthFence.legacyAllowed(level, pos, above)') < randomtick.index('ModBlocks.FLESH_BULB.get()') < randomtick.rindex('FloraGrowthFence.legacyAllowed(level, pos, above)') < randomtick.index('level.setBlockAndUpdate(above, plant)')
assert 'SeedFleshEconomy.owner(level, pos) != null' in randomtick
assert 'random.nextInt(12) == 11' in randomtick
assert 'BulbGrowthEconomy.grow(level, pos, above, bulb' in randomtick
owned=randomtick.split('} else if (com.carnis.mod.economy.SeedFleshEconomy.owner',1)[1]
assert 'countNearbyFlora' in owned and 'FloraSpacing.floraNearby' in owned
assert 'SPORE_SPROUT' not in owned and 'NEURAL_MOSS' not in owned and 'PUSTULE_CLUSTER' not in owned
growth=(p/'economy/BulbGrowthEconomy.java').read_text()
assert growth.index('prepareSpendDurably(plan)') < growth.index('level.setBlockAndUpdate(target, placed)') < growth.index('bulb.bindEconomicIdentity(hive, tx)') < growth.index('settle(data, tx, true)')
assert 'SeedFleshEconomy.ownerForSpend' in growth and 'now.object() == original.object()' in growth
assert 'isEdibleMeat(ItemStack stack)' in foraging
body=foraging.split('public static void onFleshRandomTick',1)[1]
assert 'addBiomassPoints' not in body and '.shrink(' not in body and '.discard(' not in body
assert 'new EatMeatGoal()' not in brood.split('registerGoals()',1)[1].split('@Override public boolean requiresCustomPersistence',1)[0]
print('check_flora_fence: PASS (source structure only)')
