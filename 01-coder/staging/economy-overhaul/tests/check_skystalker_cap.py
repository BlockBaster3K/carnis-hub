#!/usr/bin/env python3
"""Source-shape regression only, not a Forge population test."""
from pathlib import Path
root = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
s = (root / 'world/SkystalkerBirths.java').read_text()
c = (root / 'config/CarnisConfig.java').read_text()
assert 'SPAWN_CHANCE = 0.10F' in s and 'FleshbornBirths.isInfectionPhaseAtLeastTwo' in s
assert 'CAP_RADIUS = 32.0D' in s and 'Entity::isAlive' in s
assert 'cap <= 0' in s and '.size() >= cap' in s
assert s.index('.size() >= cap') < s.index('ModEntities.SKYSTALKER.get().create(server)')
assert '.defineInRange("basin_skystalker_cap", 2, 0, 32)' in c
assert 'CarnisSkystalkerEntity.java' not in s
print('check_skystalker_cap: PASS (source structure only)')
