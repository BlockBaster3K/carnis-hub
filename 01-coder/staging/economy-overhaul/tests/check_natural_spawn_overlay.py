#!/usr/bin/env python3
"""Structural integration checks; not a Forge runtime test."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
tendril=(p/'entity/ParasiticTendrilEntity.java').read_text()
event=(p/'event/InfectionEvents.java').read_text()
handler=(p/'economy/TendrilInoculation.java').read_text()
focus=(p/'economy/HiveFocusGame.java').read_text()
area=(p/'economy/NaturalSeedArea.java').read_text()
feeding=(p/'entity/ai/CarnisFeedingGoal.java').read_text()
gestation=(p/'entity/ai/CarnisGestationGoal.java').read_text()
assert 'finalizeSpawn(' in tendril and 'NaturalSpawnSource.group(reason, result, getUUID())' in tendril
assert 'NaturalSpawnSource.source(reason, selected)' in tendril and 'putUUID(com.carnis.mod.economy.HiveFocusGame.NATURAL_SOURCE, source)' in tendril
assert 'first.getPersistentData().putUUID' in event and 'next.getPersistentData().putUUID' in event
assert 'NaturalSeedArea.check(level, center, null)' in event
assert handler.index('NaturalSeedArea.check(level, host.blockPosition(), seed)') < handler.index('begin.run()')
assert focus.index('NaturalSeedArea.check(level, origin, data, source)') < focus.index('data.startFocusDurably(plan)')
assert 'getChunkNow' in area and 'getChunk(' not in area
assert 'event=gestation_progress' in feeding and 'event=feeding_unconfirmed' in feeding
assert all('event='+s in gestation for s in ('gestation_blocked','gestation_started','gestation_interrupted'))
print('check_natural_spawn_overlay: PASS (source integration only)')
