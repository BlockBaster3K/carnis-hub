#!/usr/bin/env python3
"""Structural guardrails, not a game/Forge lifecycle test."""
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
read = lambda p: (root / p).read_text(encoding='utf-8')
eye = read('block/entity/HiveEyeBlockEntity.java')
heart = read('block/entity/PulsingHeartBlockEntity.java')
larva = read('entity/BroodLarvaEntity.java')
helper = read('economy/EyeEconomy.java')
spawn = eye.split('private void spawnReinforcements(', 1)[1].split('private static Mob createRandomReinforcement(', 1)[0]
assert 'EyeEconomy.reinforce(' in spawn and 'level.addFreshEntity(' not in spawn
for entity in ('InfectedZombieEntity', 'InfectedSpiderEntity', 'InfectedSkeletonEntity', 'FleshAmalgamEntity'):
    assert entity in spawn
assert 'action == null' in spawn
assert 'ReinforcementResult.UNCERTAIN) return;' in spawn
assert 'ReinforcementResult.SKIPPED) {' in spawn
assert spawn.index('ReinforcementResult.UNCERTAIN) return;') < spawn.index('ReinforcementResult.SKIPPED) {')
assert 'data.flushDurably();' in helper[helper.index('public static ReinforcementResult reinforce'):helper.index('level.addFreshEntity(child)')]
post = helper.split('if (!level.addFreshEntity(child))',1)[1].split('private static void settleReinforcement',1)[0]
assert 'ReinforcementResult.UNCERTAIN' in post and 'forgetUnspawned' not in post and 'settleReinforcement(data, tx, false)' not in post
assert 'level.getEntity(childId) != child' in post and 'HiveFocusGame.memberHive(level, child)' in post
assert 'HeartOrganEconomy.begin(level, this, target, organKind)' in heart
assert 'HeartOrganEconomy.start(level, this, target, ticket)' in heart
assert 'HeartOrganEconomy.bindPlaced(level, this, target, ticket)' in heart
assert 'HeartOrganEconomy.settle(level, target, ticket, placed, rollback, !placementAttempted)' in heart
assert 'BasinEconomy.registerFromHeart(level, pos.above(), this)' not in heart
assert 'EyeEconomy.bindFromHeart(level, pos, heart, ticket.instance())' in read('economy/HeartOrganEconomy.java')
organ = read('economy/HeartOrganEconomy.java')
assert 'data.hasPendingSpend(hive, action(kind)) || data.hasPendingSpend(hive, legacyAction(kind))' in organ
assert 'FleshSupportEconomy.capture(level,target.below(),hive,null)' in organ
assert organ.count('FleshSupportEconomy.same(level,ticket.support,ticket.hive,ticket.tx)') == 3
assert 'level.getBlockEntity(heart.getBlockPos()) == heart' in organ
journal = read('economy/HiveSpendJournal.java')
assert 'heartSupported(plan.action())' in journal and 'HEART_EYE_SUPPORTED' in journal

assert 'EyeEconomy.beginUpgrade(server, pos, this)' in larva
assert 'EyeEconomy.settleUpgrade(server, pos, upgrade, true)' in larva
assert larva.count('EyeEconomy.mayUpgrade(') >= 2
assert 'prepareSpendDurably(plan)' in helper and 'forgetUnspawned(' in helper
for name in ('HiveEyeBlock', 'AllSeeingEyeBlock'):
    assert 'EyeEconomy.removed(' in read(f'block/{name}.java')
for name in ('HiveEyeBlockEntity', 'AllSeeingEyeBlockEntity'):
    text = read(f'block/entity/{name}.java')
    assert 'implements GeoBlockEntity' in text and 'EconomicEye' in text
    assert 'boolean economicEyeRemoved() { return isRemoved(); }' in text
    assert 'economicIdentity.write(tag)' in text and 'HiveNodeIdentity.readBlock(tag)' in text
print('check_eye_overlay: PASS (source structure only)')

interface = read('economy/EconomicEye.java')
assert 'boolean economicEyeRemoved();' in interface and 'boolean isRemoved();' not in interface
assert 'eye.economicEyeRemoved()' in helper and 'eye.isRemoved()' not in helper
