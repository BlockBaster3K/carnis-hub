#!/usr/bin/env python3
"""Wiring checks only; cannot emulate real Forge callbacks or chunk persistence."""
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'overlay/src/main/java/com/carnis/mod/economy'
helper = (p / 'FleshSupportEconomy.java').read_text()
for token in ('economicIdentityValid()', 'claimsPromotionPosition', 'claimsSpendPositionExcept',
              'SeedFleshEconomy.ownerForSpend', 'HiveSpendJournal.State.HELD', 'now.entity() == original.entity()'):
    assert token in helper
for name, minimum in [('SpireEconomy',2), ('WhipEconomy',2), ('BloomerEconomy',3), ('SynapticPylonEconomy',2)]:
    s = (p / (name + '.java')).read_text()
    assert 'FleshSupportEconomy.capture' in s and s.count('FleshSupportEconomy.same(') >= minimum
    for section in ('start(', 'bindBuilt(', 'finish('):
        part = s.split(' ' + section,1)[1].split('\n    }',1)[0]
        if name in ('SpireEconomy','WhipEconomy','SynapticPylonEconomy') and section != 'start(':
            assert ('active(level,support,builder,ticket)' in part or 'active(level,pos,builder,ticket)' in part), (name,section)
            assert 'FleshSupportEconomy.same(' in s.split(' boolean active(',1)[1].split('\n    }',1)[0]
        else:
            assert 'FleshSupportEconomy.same(' in part, (name, section)
print('check_flesh_support_overlay: PASS (source structure only)')
