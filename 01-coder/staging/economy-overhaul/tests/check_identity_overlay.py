#!/usr/bin/env python3
"""Integration shape only: does not execute block/entity code or real NBT."""
from pathlib import Path
p = Path(__file__).resolve().parent.parent / 'overlay/src/main/java/com/carnis/mod'
h = (p / 'block/entity/PulsingHeartBlockEntity.java').read_text()
n = (p / 'entity/CerebralNexusEntity.java').read_text()
assert 'economicIdentity.write(tag)' in h and 'HiveNodeIdentity.readBlock(tag)' in h
assert 'economicIdentity().write(tag)' in n and 'HiveNodeIdentity.readEntity(tag, getUUID())' in n
assert 'if (!economicIdentity.isValid()) return;' in h
assert 'promoteBound(level, guard, first, second, site)' in h
assert h.index('data.preparePromotionDurably(plan)') < h.index('changes.set(first,')
assert 'data.finishPromotion(plan.tx()' in h and 'data.abortPromotion(plan.tx()' in h
assert 'world_save_atomic=false' in h
assert 'CompoundTag originalHeartData = saveWithoutMetadata()' in h
assert 'restoredHeart.load(originalHeartData)' in h
assert h.index('CompoundTag originalHeartData = saveWithoutMetadata()') < h.index('level.removeBlock(worldPosition, false)')
print('check_identity_overlay: PASS (source structure only)')
