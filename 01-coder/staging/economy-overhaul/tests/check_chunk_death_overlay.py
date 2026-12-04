#!/usr/bin/env python3
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod/event/ChunkInfectionEvents.java'
s = p.read_text()
assert 'LivingDeathEvent' not in s and 'addBiomassPoints' not in s
assert 'onDetonate' in s and 'shockChunkFor(' in s and 'infectedChunk(' in s
print('check_chunk_death_overlay: PASS (source structure only)')
