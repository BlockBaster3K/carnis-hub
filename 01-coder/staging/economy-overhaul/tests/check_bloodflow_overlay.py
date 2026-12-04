#!/usr/bin/env python3
"""Source shape only: game event ordering and Forge effects require real tests."""
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
block = (root / 'block/PulsingHeartBlock.java').read_text()
transfer = (root / 'world/BloodflowTransfer.java').read_text()
assert 'BloodflowTransfer.toLegacyHeart(' in block
assert 'if (transfer != com.carnis.mod.world.BloodflowTransfer.Result.SUCCESS)' in block
assert block.index('if (transfer != com.carnis.mod.world.BloodflowTransfer.Result.SUCCESS)') < block.index('serverPlayer.addEffect(')
assert 'heart.economicHiveId() != null' in transfer
uncertain=block.split('if (transfer == com.carnis.mod.world.BloodflowTransfer.Result.UNCERTAIN)',1)[1].split('else if',1)[0]
assert 'PlayerBiomassEvents.syncToPlayer(serverPlayer)' in uncertain and 'message.carnis.bloodflow_uncertain' in uncertain
assert 'addEffect' not in uncertain and 'event=bloodflow_player_uncertain' in uncertain
assert 'UNCERTAIN_PLAYERS' in transfer and 'IN_FLIGHT.add(player)' in transfer
assert 'DestructionFence.allowed(level,pos)' in transfer
heart=(root / 'economy/HiveHeartExperiment.java').read_text()
assert 'level.getBlockEntity(heart.getBlockPos()) != heart' in heart
offer=heart.split('Result offer(',1)[1].split('public static boolean consumePrey',1)[0]
assert offer.index('player.tryConsume(amount)') < offer.index('data.credit(hive, amount)') < offer.index('data.flushDurably()')
assert 'Result.UNCERTAIN' in offer and 'DestructionFence.unclaimed' in offer
assert transfer.index('heart.getBiomass() > Long.MAX_VALUE - amount') < transfer.index('player.tryConsume(amount)') < transfer.index('heart.addBiomass(amount)')
print('check_bloodflow_overlay: PASS (source shape only)')
