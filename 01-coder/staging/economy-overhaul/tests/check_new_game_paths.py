#!/usr/bin/env python3
"""Guard integration shape only; not a substitute for a Forge build or game test."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
spawn = (p / 'event/InfectionEvents.java').read_text()
tendril = (p / 'entity/ParasiticTendrilEntity.java').read_text()
conversion = (p / 'event/InfectionHandler.java').read_text()
gestation = (p / 'entity/ai/CarnisGestationGoal.java').read_text()
bulb = (p / 'block/entity/FleshBulbBlockEntity.java').read_text()
basin = (p / 'world/GastricBasins.java').read_text()
builder = (p / 'entity/BroodLarvaEntity.java').read_text()
maw = (p / 'block/entity/AbyssalMawBlockEntity.java').read_text()
kills = (p / 'event/HiveKillSettlement.java').read_text()
commands = (p / 'command/CarnisCommands.java').read_text()
heart = (p / 'block/entity/PulsingHeartBlockEntity.java').read_text()
birth = (p / 'economy/HeartBirthEconomy.java').read_text()
remains = (p / 'ecology/RemainsEvents.java').read_text()
feeding = (p / 'world/HiveRemainsSettlement.java').read_text()
digestion = (p / 'world/DigestionSettlement.java').read_text()
larva_path = heart.split('private void maybeSpawnBroodLarva(', 1)[1].split('private boolean hasOrgan(', 1)[0]
assert 'HeartBirthEconomy.spawn(level, this, spawnPos, larva' in larva_path
assert 'HiveHeartExperiment.reserve' not in larva_path
assert 'HeartBirthEconomy.spawn(level, this, above, guard' in heart
assert heart.count('HeartSentinelBirth.attempt(level,') == 2
assert 'LegacyHeartSiteFence.allowed(level, pos)' in heart
sentinel = heart.split('if (economicHiveId() != null && organ == 1)',1)[1].split('/**',1)[0]
assert 'removeBlock(pos' not in sentinel and 'changes.rollback()' not in sentinel
assert 'changes.capture(target)' in heart and 'changes.rollback()' in heart
sentinel_helper = (p / 'economy/HeartSentinelBirth.java').read_text()
assert 'level.noCollision(guard)' in sentinel_helper and 'level.addFreshEntity(guard)' in sentinel_helper
assert 'removeBlock' not in sentinel_helper and 'setBlock' not in sentinel_helper
assert birth.index('prepareSpendDurably(plan)') < birth.index('bindProduced(level, hive, child)') < birth.index('attempt.run()')
assert 'HiveFocusGame.forgetUnspawned' in birth and 'heart_birth_uncertain' in birth
assert 'NATURAL_SOURCE' in spawn and 'NaturalSeedArea.check' in spawn and 'getBiomassPoints() >= BIOMASS_LIMIT' not in spawn
inoculation = (p / 'economy/TendrilInoculation.java').read_text()
assert 'TendrilInoculation.begin(server, this, host' in tendril
assert 'HiveFocusGame.infect' in inoculation and 'HiveFocusGame.inherit' in inoculation
assert inoculation.index('putBoolean(UNRESOLVED, true)') < inoculation.index('begin.run()') < inoculation.index('remove(UNRESOLVED)')
assert 'TendrilInoculation.unresolved(host)' in conversion
assert 'LegacyMemberFence.allowed(server, BiomassMaggotEntity.this)' in (p / 'entity/BiomassMaggotEntity.java').read_text()
assert 'LegacyMemberFence.allowed(level, livingKiller)' in (p / 'event/LegacyKillSettlement.java').read_text()
assert 'TendrilInoculation.unresolved(victim)' in remains
assert conversion.index('HiveFocusGame.inherit(level, host, converted)') < conversion.index('level.addFreshEntity(converted)')
assert 'HiveFocusGame.mature(level, mob, heart)' in gestation and 'setBlockAndUpdate(heartPos, old)' in gestation and 'setBlockAndUpdate(heartPos, ModBlocks.PULSING_HEART' in gestation and 'target.isAir()' in gestation
assert 'bindEconomicIdentity' in bulb and 'BulbBirthEconomy.hatch(level, pos, bulb, children)' in bulb
assert 'bindFromMember' not in bulb
assert 'data.tryReserve(hive, tx, 25' not in bulb
maggot = (p / 'entity/BiomassMaggotEntity.java').read_text()
bulb_build = (p / 'economy/BulbConstructionEconomy.java').read_text()
assert 'BulbConstructionEconomy.build(server, site, BiomassMaggotEntity.this, bulb' in maggot
assert 'validTarget(WorkType.BURROW, site)' in maggot and 'DestructionFence.allowed(server, target)' in maggot
assert 'BulbConstructionEconomy.mayBuild(server, pos, BiomassMaggotEntity.this, bulb)' in maggot
assert 'if (!id.isValid()) {' in maggot and 'event=bulb_burrow_rejected' in maggot
assert 'pos.equals(rejectedBurrowSite) && tickCount < rejectedBurrowUntil' in maggot
assert 'FleshSupportEconomy.captureAnyFlesh' in bulb_build and 'FleshSupportEconomy.sameAnyFlesh' in bulb_build
assert 'BulbConstructionEconomy.legacyHatchAllowed(level, pos, bulb)' in bulb
assert bulb_build.index('data.prepareSpendDurably(plan)') < bulb_build.index('level.setBlockAndUpdate(pos, placed)') < bulb_build.index('bulb.bindEconomicIdentity(hive, tx)') < bulb_build.index('settle(data, tx, true)')
assert 'data.hasConsumedBulbBuilder(member)' in bulb_build and 'claimsSpendPositionExcept' in bulb_build
bulb_birth = (p / 'economy/BulbBirthEconomy.java').read_text()
assert bulb_birth.index('prepareSpendDurably(plan)') < bulb_birth.index('level.removeBlock(pos, false)') < bulb_birth.index('level.addFreshEntity(child)')
assert 'hasConsumedBulb(instance)' in bulb_birth and 'hasPendingSpend(hive, HiveSpendJournal.Action.BULB_BIRTH)' in bulb_birth
assert 'data.claimsSpendPosition(pos.asLong())' in bulb_birth
assert 'BasinEconomy.registerPhysicalFromMember(server, pos, this)' in builder
assert 'buildPaidBasin(server, pos, 2)' in builder and 'buildPaidBasin(server, pos, 1)' in builder
assert 'BasinEconomy.beginBasinBuild' in builder and 'BasinEconomy.settleBasinBuild' in builder
assert 'BasinEconomy.beginUpgrade(server, pos, this)' in builder and 'BasinEconomy.settleUpgrade(server, pos, upgrade, true)' in builder
assert 'goalSelector.addGoal(2, new EatMeatGoal())' not in builder
pool = (p / 'block/StomachPoolBlock.java').read_text()
maw_block = (p / 'block/AbyssalMawBlock.java').read_text()
assert 'BasinEconomy.physicalRemoved' in pool and 'BasinEconomy.physicalRemoved' in maw_block
assert 'CarnisWorldData.get(server).addBiomassPoints' not in pool and 'CarnisWorldData.get(server).addBiomassPoints' not in maw_block
pool_entity = (p / 'block/entity/StomachPoolBlockEntity.java').read_text()
assert 'economicIdentity.write(tag)' in pool_entity and 'HiveNodeIdentity.readBlock(tag)' in pool_entity
assert 'event.isCanceled()' in basin and 'Pose.DYING' in basin and 'reason=ambiguous_owner' in basin
assert 'BasinEconomy.consumePrey' in basin and 'reason=progress_not_crash_safe' in basin
assert 'BasinEconomy.noteBasinPrey' in basin and 'BasinEconomy.noteBasinSacrifice' in basin
assert 'BasinEconomy.resetBasinAssembly' not in basin and 'basin_sacrifice_recorded' in basin
assert 'GASTRIC_BASIN_ANCHOR' in basin
anchor = (p / 'block/entity/GastricBasinAnchorBlockEntity.java').read_text()
assert 'BasinAnchorIdentity.read(tag)' in anchor and 'progress.write()' in anchor
assert 'BasinEconomy.fluidAnchorRemoved' in (p / 'block/GastricBasinAnchorBlock.java').read_text()
assert 'Action.MAW_LARVA, larva' in maw and 'BasinEconomy.spawn' in maw and 'server.addFreshEntity(larva)' not in maw
basin_economy = (p / 'economy/BasinEconomy.java').read_text()
assert basin_economy.index('prepareSpendDurably(plan)', basin_economy.index('public static Ticket begin(')) < basin_economy.index('bindProduced(level, ticket.hive(), entity)') < basin_economy.index('level.addFreshEntity(entity)')
assert 'hasPendingSpend(b.hive(), action)' in basin_economy and 'forgetUnspawned' in basin_economy
for name, action, child in [('FleshbornBirths.java', 'BASIN_FLESHBORN', 'fleshborn'), ('SkystalkerBirths.java', 'BASIN_SKYSTALKER', 'stalker')]:
    path = (p / 'world' / name).read_text()
    assert f'Action.{action}, {child}' in path and f'BasinEconomy.spawn(server, ticket, {child})' in path
    assert f'server.addFreshEntity({child})' not in path
amalgam = basin.split('private static void spawnAmalgam(', 1)[1]
assert 'addFreshEntity' not in amalgam and 'BasinEconomy.spawn' not in amalgam
assert 'event.isCanceled()' in kills and 'Pose.DYING' in kills and 'awardPreyKillDurably' in kills
assert 'level.getEntity(killer.getUUID()) != killer' in kills and 'level.getEntity(item.prey()) != victim' in kills
assert 'consumePreyDurably' in basin_economy
ledger = (p / 'economy/HiveEconomyData.java').read_text()
assert 'awardPreyKillDurably' in ledger and 'consumePreyDurably' in ledger and ledger.count('if (accepted) flushDurably();') == 2
assert 'Pose.DYING' in remains and 'markVictim' in remains
assert 'current.data().consumePrey' in feeding and 'remains.prey()' in feeding
assert 'BasinEconomy.binding' in digestion and 'target.instance.equals' in digestion
assert 'target.prey != prey' in digestion and 'server.getEntity(target.preyId) != prey' in digestion
assert 'server.getBlockEntity(target.organ) != target.source' in digestion
assert 'level.getEntity(victim.getUUID()) != victim' in basin_economy
assert 'pending.entrySet()' in basin and 'server.getEntity(entry.getKey()) != victim' in basin
assert '!entry.getKey().equals(victim.getUUID())' in basin
assert 'literal("organ")' in commands and 'literal("member")' in commands
print('check_new_game_paths: PASS (source structure only)')
assert 'BlockPos heartPos = mob.blockPosition()' in gestation
assert 'target.isAir()' in gestation and 'level.getBlockEntity(heartPos) == null' in gestation
assert 'DestructionFence.unclaimed(level, support)' in gestation and 'DestructionFence.allowed(level, heartPos)' in gestation
assert 'setBlockAndUpdate(ground, ModBlocks.PULSING_HEART' not in gestation
