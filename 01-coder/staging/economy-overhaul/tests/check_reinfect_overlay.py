#!/usr/bin/env python3
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
m=(p/'world/infection/VeinMutationEngine.java').read_text()
r=(p/'economy/ReinfectBufferEconomy.java').read_text()
s=(p/'economy/SeedFleshEconomy.java').read_text()
j=(p/'economy/HiveSpendJournal.java').read_text()
t=(p/'world/infection/VeinTierEngine.java').read_text()
assert 'observePaidHost(level, host, boosted)' in m
paid=m.split('private static void observePaidHost',1)[1].split('private static void observeHost',1)[0]
for token in ['Integer.bitCount(faces) != 1', 'TissueBufferEconomy.owner(level, hostPos)', 'VeinGrowthEconomy.owner(level, candidate)', 'onlyFace(', 'paidCoverage(', 'InfestationMappings.conversionTarget', 'HiveNetwork.heartAlive', 'findAnchor(', 'ReinfectBufferEconomy.convert']:
    assert token in paid, token
assert 'TissueBufferEconomy.legacyBufferAllowed(level, hostPos)' in m
assert 'PaidObservation' not in m and 'waitTicks' not in paid
assert 'observeCreatedBuffer(level, hostPos, pos, true)' in t
assert r.index('prepareSpendDurably(plan)') < r.index('level.setBlockAndUpdate') < r.index('flesh.bindEconomicIdentity(hive, tx)') < r.index('settle(data, tx, true)')
assert 'FAILED_WITHOUT_EFFECT' in r and 'held=true world_save_atomic=false' in r
assert 'state.isAir() && be == null' in r and 'onlyFace(' in r
assert 'expectedInstance(plan.transaction(), kind).equals(plan.targetInstance())' in s
assert 'reinfectFace(plan.action())' in j and 'heldReinfectionCounts' in j
assert 'hostBecameFlesh' in t and 'HiveBody.isFlesh' in t
print('check_reinfect_overlay: PASS (source structure only)')
