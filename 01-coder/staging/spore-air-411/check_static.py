#!/usr/bin/env python3
"""Static invariants and independent model; does not execute Java or the game."""
from pathlib import Path
from zipfile import ZipFile
from collections import deque
import hashlib, json
stage = Path(__file__).resolve().parent
root = stage/'overlay'
mod = root/'src/main/java/com/carnis/mod'
base = stage.parents[1]/'4.10.0/project-4.10.0-clean.zip'
assert hashlib.sha256(base.read_bytes()).hexdigest() == 'aeb9d7829e9bd6184289f897acf5392fbc980b8e5b119f9a2560cacbc1be0789'
data = (mod/'world/SporeAirData.java').read_text()
events = (mod/'event/SporeAirEvents.java').read_text()
bloomer = (mod/'block/entity/SporeBloomerBlockEntity.java').read_text()
sprout = (mod/'block/entity/SporeSproutBlockEntity.java').read_text()
for t in ('MAX = 1000, TRANSFER = 50, WORK_BUDGET = 64', '{500, 750, 1000}', '{250, 500, 750}',
          'getChunkNow(', 'visited.add(next)', 'search.revision != connectivityRevision', 'Math.min(10L', 'e.amount - 5', 'hasSource(chunk)',
          'value.putLong("Pending", e.pending)', 'value.putInt("Rules", e.rules)', 'retryAfter.put(from, now + 120L)'):
    assert t in data,t
for t in ('event.getLevel() instanceof ServerLevel', 'event.phase == TickEvent.Phase.END',
          'entity.tickCount % 100', 'air >= 1000 ? 5.0F : air >= 750 ? 3.5F : air >= 500 ? 2.0F : 1.0F',
          'PlayerInfectionApi.addExposure(player, dose)', 'InfectionHandler.beginEnvironment(entity)',
          'air >= 1000 ? 1 : air >= 750 ? 30 : air >= 500 ? 60 : 120',
          'Math.abs((y + .5D) - player.getY()) > 10D', '!level.isEmptyBlock(p)'):
    assert t in events,t
assert 'MAX_ERUPTION_COOLDOWN = 120' in bloomer and 'SporeAirData.emit(server, pos, 10)' in bloomer
assert 'Math.floorMod(server.getGameTime() + pos.asLong(), 120L)' in sprout and 'SporeAirData.emit(server, pos, 1)' in sprout
assert 'new com.carnis.mod.item.SporeBloomerItem' in (mod/'init/ModItems.java').read_text()
assert 'implements GeoItem' in (mod/'item/SporeBloomerItem.java').read_text()
assert 'geo/block/spore_bloomer.geo.json' in (mod/'client/model/SporeBloomerItemModel.java').read_text()
assert 'new SporeBloomerItemModel()' in (mod/'client/renderer/SporeBloomerItemRenderer.java').read_text()
assert 'mod_version=4.11.0' in (root/'gradle.properties').read_text()
with ZipFile(base) as z:
    player = z.read('src/main/java/com/carnis/mod/capability/infection/PlayerInfectionApi.java').decode()
    assert 'IMMUNOSUPPRESSION' in player and 'NeuroWeave.infectionMultiplier' in player and 'AccessoryFilters.infectionMultiplier' in player
    item_model = json.loads(z.read('src/main/resources/assets/carnis/models/item/spore_bloomer.json'))
    assert item_model['parent'] == 'builtin/entity' and item_model['display']['gui']['rotation'] == [30,225,0]
    files = {i.filename:z.read(i) for i in z.infolist() if not i.is_dir()}
for f in root.rglob('*'):
    if f.is_file(): files[f.relative_to(root).as_posix()] = f.read_bytes()
manifest = {line[66:]:line[:64] for line in (stage/'project-4.11.0-clean.manifest.txt').read_text().splitlines()}
assert set(manifest)==set(files) and all(hashlib.sha256(v).hexdigest()==manifest[k] for k,v in files.items())

# Independent discrete-unit model for the tier transfer, not the Java implementation.
def distribute(source, neighbours, target):
    total = source + sum(neighbours)
    for i, n in enumerate(neighbours):
        if n < target: source -= 50; neighbours[i] += 50
    assert source + sum(neighbours) == total
    return source, neighbours
assert distribute(500, [0,0,0,0], 250) == (300,[50,50,50,50])
assert distribute(750, [0,0,0,0], 500) == (550,[50,50,50,50])
assert distribute(1000, [0,0,0,0], 750) == (800,[50,50,50,50])
assert distribute(500, [250]*4, 250) == (500,[250]*4)
assert distribute(750, [499,500,500,500], 500) == (700,[549,500,500,500])
# Full-chunk search visits a loaded full chunk at most once per packet, never enters unloaded chunks.
def route(full, loaded, start):
    q=deque([start]); seen={start}
    while q:
        x,z=q.popleft()
        for dx,dz in ((1,0),(0,1),(-1,0),(0,-1)):
            p=(x+dx,z+dz)
            if p in seen: continue
            seen.add(p)
            if p not in loaded: continue
            if p not in full: return p,seen
            q.append(p)
    return None,seen
assert route({(0,0),(1,0)}, {(0,0),(1,0),(2,0)}, (0,0))[0] == (2,0)
assert route({(0,0),(1,0)}, {(0,0),(1,0)}, (0,0))[0] is None
def dose(air): return 0 if air < 250 else 5 if air >= 1000 else 3.5 if air >= 750 else 2 if air >= 500 else 1
assert [dose(v) for v in (249,250,499,500,749,750,999,1000)] == [0,1,1,2,2,3.5,3.5,5]
assert max(0, 3-5)==0
print('Static source checks, 4.10.0 reconstruction, and independent transfer/search models OK; Java/game not run.')
