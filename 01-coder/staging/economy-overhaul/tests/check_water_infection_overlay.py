from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
water=(p/'event/WaterInfectionEvents.java').read_text()
sludge=(p/'fluid/TaintedSludgeFluid.java').read_text()
assert 'WaterInfectionFence.capture(level, fleshPos)' in water and 'WaterInfectionFence.valid(level, waterSource)' in water
assert water.count('WaterInfectionFence.target(level, source, pos)') >= 4
assert 'WaterInfectionFence.target(level, source, pos.above())' in water and 'WaterInfectionFence.target(level, source, pos.below())' in water
assert sludge.count('DestructionFence.allowed(server, pos)') >= 3 and sludge.count('DestructionFence.allowed(server, other)') >= 2
assert 'super.tick(level, pos, state)' in sludge
print('check_water_infection_overlay: PASS (source structure only)')
