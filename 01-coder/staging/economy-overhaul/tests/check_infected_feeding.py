#!/usr/bin/env python3
"""Static coverage/priority checks; complements simulated goal test, not a Forge test."""
from pathlib import Path
import sys
r=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
wave=(r/'entity/SecondWaveInfectedEntity.java').read_text()
assert 'addGoal(3, new com.carnis.mod.entity.ai.CarnisFeedingGoal(this))' in wave
assert 'addGoal(3, new com.carnis.mod.entity.ai.CarnisGestationGoal(this))' in wave
assert 'addGoal(4, wanderGoal())' in wave
for name, priority, prefix in [('InfectedSpiderEntity',3,'com.carnis.mod.entity.ai.'),('InfectedCreeperEntity',2,''),('InfectedSkeletonEntity',1,'')]:
    text=(r/'entity'/f'{name}.java').read_text()
    for goal in ('CarnisFeedingGoal','CarnisGestationGoal'):
        assert f'addGoal({priority}, new {prefix}{goal}(this))' in text
feeding=(r/'entity/ai/CarnisFeedingGoal.java').read_text()
event=(r/'ecology/FeedingEvents.java').read_text()
assert 'SecondWaveInfectedEntity' in event and 'putUUID(CarnisFeedingGoal.PREY' in event
assert 'prey != null && !prey.equals(remains.prey())' in feeding
assert 'getChunkNow' in feeding and 'HiveRemainsSettlement.mayConsume(level, mob, pos)' in feeding
if len(sys.argv)>1:
    base=Path(sys.argv[1])/'src/main/java/com/carnis/mod/entity'
    variants=[p for p in base.glob('Infected*Entity.java') if 'public final class ' in p.read_text() and ('extends SecondWaveInfectedEntity' in p.read_text() or 'extends InfectedSlimeBaseEntity' in p.read_text())]
    assert len(variants)==14, len(variants)
    assert all('registerBaseGoals();' in p.read_text() for p in variants)
print('check_infected_feeding: PASS (source integration only)')
