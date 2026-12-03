#!/usr/bin/env python3
"""Source invariants only: no Java, server or game execution."""
from pathlib import Path
root = Path(__file__).resolve().parent / 'overlay'
mod = root / 'src/main/java/com/carnis/mod'
p = (mod/'entity/ai/EyePatrol.java').read_text()
small = (mod/'block/entity/HiveEyeBlockEntity.java').read_text()
great = (mod/'block/entity/AllSeeingEyeBlockEntity.java').read_text()
events = (mod/'event/EyePatrolEvents.java').read_text()
sbl = (mod/'mixin/FleshAmalgamEntitySmartBrainMixin.java').read_text()
for text in ('NeuralMossBlock.isHive(mob)', 'instanceof CerebralNexusEntity', 'instanceof HiveSentinelEntity',
             '!level.hasChunkAt(pos)', 'EyeRelayNetwork.get(level).activeEye', 'relays >= 2 ? 48 : 24',
             'Integer.MAX_VALUE - 1', 'HiveRelayDefenseGoal.ordered', 'HiveSwarmCoordinator.defensePosition',
             'CarnisFeedingGoal.DEADLINE', 'MemoryModuleType.ATTACK_TARGET', 'MemoryModuleType.WALK_TARGET',
             'goal instanceof RandomStrollGoal', 'CirclingGoal', 'path.canReach()', 'path.getNodePos(i)',
             'activePath.getNextNodeIndex()', 'targetDistance >= currentDistance', 'tag.putLong(HOME',
             'tag.getString(DIM).equals', 'mob.getNavigation().moveTo(path, 0.8D)'):
    assert text in p, text
assert 'EyePatrol.scan(level, pos, false, 18)' in small
assert 'EyePatrol.scan(server, pos, true, eye.activeRelays >= 2 ? 48 : 24)' in great
assert 'if (eye.activeRelays == 0) return;' in great
assert 'EntityJoinLevelEvent' in events and 'EyePatrol.install(mob)' in events
assert '.startCondition(entity -> !com.carnis.mod.entity.ai.EyePatrol.hasActiveHome(entity))' in sbl
assert 'mod_version=4.10.0' in (root/'gradle.properties').read_text()
# Selection model: radius depends only on eye and active relays.
def radius(great, relays):
    return 0 if not relays else (48 if relays >= 2 else 24) if great else 18
assert [radius(False, n) for n in (0, 1)] == [0, 18]
assert [radius(True, n) for n in (0, 1, 2)] == [0, 24, 48]
print('Static invariants and radius model OK; Java and Minecraft not executed.')
