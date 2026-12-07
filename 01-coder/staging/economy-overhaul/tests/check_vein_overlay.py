#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
econ=(p/'economy/VeinGrowthEconomy.java').read_text()
engine=(p/'world/infection/VeinMutationEngine.java').read_text()
tier=(p/'world/infection/VeinTierEngine.java').read_text()
vein=(p/'block/entity/FleshVeinsBlockEntity.java').read_text()
assert econ.index('prepareSpendDurably(plan)') < econ.index('level.setBlockAndUpdate(target, placed)') < econ.index('vein.bindEconomicIdentity(hive, tx)') < econ.index('VeinTierEngine.onChildGrown') < econ.index('settle(data, tx, true)')
assert 'Plan.veinWithSource(tx, hive, face, target.asLong(), source.asLong(), origin.instance())' in econ
assert 'sameSource(level, source, origin, tx)' in econ and 'sameSource(level, source, origin, null)' in econ
assert 'sameSupport(level, target, face, support, hive, tx)' in econ and 'source.entity() == now.entity()' in econ
assert 'TissueBufferEconomy.ownerForSpend(level, support, tx)' in econ
assert 'HiveSpendJournal.State.COMMITTED' in econ and 'p.targetPosition().longValue() == pos.asLong()' in econ
assert 'held=true world_save_atomic=false' in econ and 'setBlockAndUpdate(target, ' in econ and 'removeBlock(target' not in econ
assert 'economicIdentity.write(tag)' in vein and 'HiveNodeIdentity.readBlock(tag)' in vein
assert 'if (paid && (vein || !existing.isAir())) continue;' in engine
assert 'vein && !com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, outside)' in engine
assert 'TissueBufferEconomy.legacyMutationAllowed(level, outside)' in engine
assert 'if (paid) return false;' in engine.split('private static boolean tryHost',1)[1]
assert 'VeinGrowthEconomy.grow(level, source, outside' in engine
assert 'VeinGrowthEconomy.legacyVeinAllowed(level, outside)' in engine.split('private static void observeHost',1)[1].split('private static void spread',1)[0]
assert 'VeinGrowthEconomy.legacyVeinAllowed(level, pos)' in tier.split('public static void retryAbsorption',1)[1]
print('check_vein_overlay: PASS (source structure only)')
