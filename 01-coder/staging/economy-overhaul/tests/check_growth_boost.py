#!/usr/bin/env python3
"""Check source wiring; the real in-game tick order still needs a Forge test."""
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
heart = (root / 'block/entity/PulsingHeartBlockEntity.java').read_text()
engine = (root / 'world/infection/VeinMutationEngine.java').read_text()
reinfection = (root / 'economy/ReinfectBufferEconomy.java').read_text()
boost = heart.split('private void boostPaidGrowth',1)[1].split('private boolean hasEconomicBroodWork',1)[0]
for text in ('HiveHeartExperiment.checked', 'GrowthBoostPolicy.RADIUS', 'GrowthBoostPolicy.count', 'GrowthBoostPolicy.canAttempt', 'VeinGrowthEconomy.owner', 'boostPaidSource', 'growthBoostCursor', 'event=growth_boost'):
    assert text in boost, text
assert 'FleshFeeding.feedFromFlesh' in boost and 'feeding_attempted' in boost
assert boost.index('FleshFeeding.feedFromFlesh') < boost.index('GrowthBoostPolicy.canAttempt')
assert 'if (economicHiveId() != null && !hasEconomicBroodWork(level)) return;' in heart
assert heart.index('RULE_MOBGRIEFING') < heart.index('boostPaidGrowth(level)')
assert 'owner(level, pos)' in engine.split('public static void boostPaidSource',1)[1].split('private static void tickVein',1)[0]
assert 'GrowthBoostPolicy.waitTicks' not in engine and 'MUTATION_TICKS' not in engine
assert 'observeCreatedBuffer(level, hostPos, pos, true)' in (root / 'world/infection/VeinTierEngine.java').read_text()
assert 'GrowthBoostPolicy.liveSurface' in engine and 'ReinfectBufferEconomy.convert' in engine
assert 'event=reinfect_settle' in reinfection
larva = (root / 'entity/BroodLarvaEntity.java').read_text()
for kind in ('MAW', 'ALL_SEEING_EYE', 'DOME'):
    assert f'!hasKnownUpgrade(server, HiveNetwork.Kind.{kind}, origin, 64)' in larva
    assert f'!isKnown(server, HiveNetwork.Kind.{kind}, origin, 64)' not in larva
assert 'HiveUpgradePresence.blocks' in larva
assert 'PromotionSatelliteSelector.select' in heart
assert 'p.distSqr(worldPosition) < 48D * 48D' in heart and 'a.distSqr(b) >= 32D * 32D' in heart
print('check_growth_boost: PASS (source structure only)')
