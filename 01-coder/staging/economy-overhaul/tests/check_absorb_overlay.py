#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
absorb=(p/'economy/AbsorbBufferEconomy.java').read_text()
buffer=(p/'economy/TissueBufferEconomy.java').read_text()
tier=(p/'world/infection/VeinTierEngine.java').read_text()
engine=(p/'world/infection/VeinMutationEngine.java').read_text()
feeding=(p/'world/infection/FleshFeeding.java').read_text()
structure=(p/'block/entity/HiveStructureBlockEntity.java').read_text()
journal=(p/'economy/HiveSpendJournal.java').read_text()
assert absorb.index('prepareSpendDurably(plan)') < absorb.index('level.setBlockAndUpdate(target, replacement)') < absorb.index('buffer.bindEconomicBuffer(hive, tx)') < absorb.index('settle(data, tx, true)')
assert 'ownerForSpend(level, pos, ownTx)' in absorb and 'level.getBlockEntity(pos) != source' in absorb
assert 'sameSource(level, sourcePos, toHost, source, hive, tx)' in absorb and 'held=true world_save_atomic=false' in absorb
assert 'expectedInstance(p.transaction(), kind).equals(p.targetInstance())' in buffer and 'p.targetPosition().longValue() == pos.asLong()' in buffer
assert 'HiveSpendJournal.State.COMMITTED' in buffer and 'claimsPromotionPosition' in buffer
assert 'VeinGrowthEconomy.owner(level, pos) != null) retryPaidAbsorption(level, pos)' in tier
paid=tier.split('private static void retryPaidAbsorption',1)[1]
assert 'InfestationMappings.blockOf(InfestationMappings.familyOf(host))' in paid and 'if (mapped == null) continue' in paid
assert paid.index('ABSORBING.add(node)') < paid.index('AbsorbBufferEconomy.convert') < paid.index('ABSORBING.remove(node)')
assert 'TissueBufferEconomy.legacySoilAllowed(level, source)' in engine
assert 'VeinTierEngine.retryAbsorption(level, pos);' in engine
assert 'TissueBufferEconomy.legacyMutationAllowed(level, hostPos)' in engine
assert 'TissueBufferEconomy.legacyMutationAllowed(level, hostPos)' in tier
assert 'WaterInfectionFence.target(level, source, target)' in feeding
assert all('ModBlocks.'+name+'.get()' in structure.split('public boolean bindEconomicBuffer',1)[1] for name in ['VEINED_SOIL','CALCIFIED_STONE','POROUS_BONE_BLOCK','NECROTIC_LOG','SPORE_MEMBRANE_LEAVES'])
assert 'relative(sourceFace).asLong()' in journal and 'claimsTargetExcept' in journal
print('check_absorb_overlay: PASS (source structure only)')
