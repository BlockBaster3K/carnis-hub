#!/usr/bin/env python3
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
feeding = (root / 'entity/ai/CarnisFeedingGoal.java').read_text()
maggot = (root / 'entity/BiomassMaggotEntity.java').read_text()
larva = (root / 'entity/BroodLarvaEntity.java').read_text()
legacy = (root / 'world/LegacyFeedingSettlement.java').read_text()
settlement = (root / 'world/HiveRemainsSettlement.java').read_text()
start = feeding.index('boolean consumed = '); finish = feeding.index('        } else {', start); chunk = feeding[start:finish]
assert 'HiveRemainsSettlement.consume' in chunk and 'if (consumed)' in chunk
assert chunk.index('if (consumed)') < chunk.index('tag.putInt(ASSIMILATED, assimilated)')
assert 'addBiomassPoints' not in feeding and 'LegacyFeedingSettlement' not in feeding
assert 'HiveRemainsSettlement.mayConsume(level, mob, pos)' in feeding
assert 'HiveRemainsSettlement.mayConsume(server, this, pos)' in maggot
assert 'HiveRemainsSettlement.consume(server, BiomassMaggotEntity.this, target)' in maggot
assert 'HiveRemainsSettlement.mayConsume(level, this, p)' in larva
assert 'HiveRemainsSettlement.mayConsume(server, this, pos)' in larva
larva_remains = larva.split('if (task.type() == BuildType.REMAINS &&', 1)[1].split('if (distanceSquared <= 2.25D)', 1)[0]
assert 'HiveRemainsSettlement.consume' in larva_remains and 'addBiomassPoints' not in larva_remains
assert 'LegacyFeedingSettlement' not in maggot and 'LegacyFeedingSettlement' not in larva
assert 'return false;' in legacy and 'removeBlock' not in legacy
assert 'hasPendingPromotion(hive)' in settlement and 'isWriteFailed()' in settlement
assert settlement.index('ForgeEventFactory.getMobGriefingEvent') < settlement.index('Candidate current = candidate') < settlement.index('level.removeBlock(pos, false)')
assert 'level.getEntity(eater.getUUID()) != eater' in settlement and 'DestructionFence.allowed(level, pos)' in settlement
assert settlement.index('level.removeBlock(pos, false)') < settlement.index('!level.getBlockState(pos).isAir()') < settlement.index('current.data().consumePreyDurably') < settlement.index('return true;', settlement.index('current.data().consumePreyDurably'))
remains = (root / 'ecology/RemainsEvents.java').read_text()
assert remains.index('DestructionFence.allowed(level, pos)') < remains.index('level.setBlockAndUpdate(pos, remains)')
assert 'level.isEmptyBlock(pos) && level.getBlockEntity(pos) == null' in remains
assert 'level.getEntity(prey) == victim' in remains and 'level.getEntity(killer.getUUID()) != killer' in remains
assert remains.index('getMobGriefingEvent(level, victim)') < remains.index('|| !confirmedDying(level, victim, prey)')
assert remains.index('putBoolean("carnis:remains_created", true)') < remains.index('level.setBlockAndUpdate(pos, remains)')
assert remains.index('level.setBlockAndUpdate(pos, remains)') < remains.index('reason=post_place_changed') < remains.index('remainsEntity.markVictim(level, victim)')
feast = (root / 'entity/ai/AmalgamBiomassFeast.java').read_text()
assert 'HiveRemainsSettlement.mayConsume(level, boss, pos)' in feast
assert 'if (com.carnis.mod.world.HiveRemainsSettlement.consume(level, boss, pos))' in feast
assert 'setBlockAndUpdate' not in feast and '.discard()' not in feast
assert feast.index('HiveRemainsSettlement.consume') < feast.index('feed(level, Vec3.atCenterOf(pos))')
print('check_feeding_overlay: PASS (source structure only)')
