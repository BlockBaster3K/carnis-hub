from pathlib import Path
root=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
s=(root/'world/infection/FleshFeeding.java').read_text()
assert 'WaterInfectionFence.capture(level, fleshPos)' in s
assert 'WaterInfectionFence.valid(level, source)' in s
assert s.count('WaterInfectionFence.target(level, source, target)') == 2
assert s.count('HiveNetwork.heartAlive(level)') >= 3
assert 'state.hasBlockEntity() || level.getBlockEntity(target) != null' in s
assert s.index('WaterInfectionFence.target(level, source, target)') < s.index('level.setBlockAndUpdate(target, replacement)')
assert s.index('level.setBlockAndUpdate(target, replacement)') < s.rindex('WaterInfectionFence.target(level, source, target)') < s.index('addBiomassPoints(turf ? 1L : 2L)')
assert s.index('addBiomassPoints(turf ? 1L : 2L)') < s.index('level.sendParticles(')
assert 'flesh_feeding_uncertain' in s
assert 'FleshFeeding.feedFromFlesh(level, pos, random)' in (root/'block/FleshBlock.java').read_text()
print('check_flesh_feeding_overlay: PASS (source structure only)')

assert 'FleshVegetationEconomy.capture(level, fleshPos)' in s
assert s.index('FleshVegetationEconomy.canCredit') < s.index('level.setBlockAndUpdate(target, replacement)')
assert s.index('level.setBlockAndUpdate(target, replacement)') < s.index('FleshVegetationEconomy.credit')
assert s.count('FleshVegetationEconomy.target(level, bound, target)') == 2
