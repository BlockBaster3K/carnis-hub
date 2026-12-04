#!/usr/bin/env python3
"""Structural guardrails only; no Forge callback or game test."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod'
read = lambda f: (p / f).read_text(encoding='utf-8')
heart = read('block/entity/PulsingHeartBlockEntity.java')
organ = read('economy/HeartOrganEconomy.java')
pillar = read('block/NervePillarBlock.java')
entity = read('block/entity/NervePillarBlockEntity.java')
builder = read('entity/BroodLarvaEntity.java')
commands = read('command/CarnisCommands.java')
assert 'HeartOrganEconomy.Kind.PILLAR' in heart
assert 'changes.capture(target)' in heart and '!placementAttempted' in heart
assert 'HiveHeartExperiment.reserve(' not in heart
assert 'if (!economicIdentityValid()) return; // never run free legacy actions' in heart
assert 'if (!economicIdentityValid()) return 0;' in heart
assert 'proof = !ticket.started && rollbackVerified && noPlacementAttempted' in organ
assert 'FleshSupportEconomy.same(level,ticket.support,ticket.hive,ticket.tx)' in organ
assert 'HeartOrganEconomy.start(level, this, target, ticket)' in heart
assert 'PillarEconomy.bindFromHeart' in organ and 'PillarEconomy.binding' in organ
assert 'halveRemainingShock(' in pillar and 'PillarEconomy.removed(' in pillar
assert 'OrganRecoveryCooldown.removed' in read('block/HiveEyeBlock.java')
assert 'OrganRecoveryCooldown.removed' in read('block/StomachPoolBlock.java')
assert 'HiveNodeIdentity.readBlock(tag)' in entity and 'economicIdentity.write(tag)' in entity
assert builder.count('DomeEconomy.mayUpgrade(') >= 2
assert 'upgradePaidDome(server, pos)' in builder and 'DomeEconomy.begin(server, core, this)' in builder
assert 'DomeEconomy.bindBuilt(server, core, this, ticket)' in builder
assert 'PillarEconomy.binding(source.getLevel(), pos)' in commands
print('check_pillar_overlay: PASS (source structure only)')
