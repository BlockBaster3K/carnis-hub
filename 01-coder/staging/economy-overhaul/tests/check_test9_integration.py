#!/usr/bin/env python3
"""Wiring checks complement simulated journal/terrain tests; not a Forge world."""
from pathlib import Path
r=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
heart=(r/'block/entity/PulsingHeartBlockEntity.java').read_text()
handler=(r/'event/InfectionHandler.java').read_text()
mutation=(r/'world/infection/VeinMutationEngine.java').read_text()
tier=(r/'world/infection/VeinTierEngine.java').read_text()
seed=(r/'economy/SeedBufferEconomy.java').read_text()
gest=(r/'entity/ai/CarnisGestationGoal.java').read_text()
part=handler.split('private static void seedGround',1)[1].split('private static void finish',1)[0]
assert 'SeedBufferEconomy.seed' in part and 'familyOf(old)' in part and 'setBlockAndUpdate(ground, replacement)' in part
assert 'LIVING_FLESH.get().defaultBlockState()' not in part
assert 'SubstratePlacer.placePatch' not in gest
feeding=(r/'world/infection/FleshFeeding.java').read_text()
assert feeding.index('FleshVegetationEconomy.takeBudget') < feeding.index('level.setBlockAndUpdate(target, replacement)')
assert seed.index('prepareSpendDurably(plan)') < seed.index('setBlockAndUpdate(pos, replacement)') < seed.index('bindEconomicBuffer') < seed.index('settle(data, tx, true)')
assert 'FleshVeinsBlock.MAX_TIER' in (r/'economy/ReinfectBufferEconomy.java').read_text()
assert 'VEIN_SOIL_ANCHOR' in heart and 'VEINED_SOIL.get())) tickFlesh' in mutation
assert 'return mapped == null ? host' in (r/'world/infection/InfestationMappings.java').read_text()
assert 'observeCreatedBuffer(level, hostPos, pos, true)' in tier
assert 'nexusSupported(level, x, y, z, heart)' in heart and 'nexusSupported(level, site.x(), site.y(), site.z(), worldPosition)' in heart
assert 'bottom - 12' not in heart and 'SeedFleshEconomy.owner(level, p)' in heart
assert 'changes.unchanged(first)' in heart and 'changes.unchanged(second)' in heart and 'event=promotion_uncertain' in heart
print('check_test9_integration: PASS (structural, not Forge)')
