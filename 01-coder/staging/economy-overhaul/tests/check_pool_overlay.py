#!/usr/bin/env python3
"""Source-shape checks; deliberately not a Forge/gameplay integration test."""
from pathlib import Path
base = Path(__file__).resolve().parent.parent / 'overlay/src/main/java/com/carnis/mod'
for name, kind in [('StomachPoolBlock.java', 'false'), ('AbyssalMawBlock.java', 'true')]:
    text = (base / 'block' / name).read_text()
    mark = text.index('DigestionSettlement.mark(server, pos, living)')
    hurt = text.index('living.hurt(server.damageSources().generic()', mark)
    finish = text.index('DigestionSettlement.complete(server, living, heart, ' + kind + ')', hurt)
    assert mark < hurt < finish, name
entity = (base / 'block/entity/StomachPoolBlockEntity.java').read_text()
start = entity.index('public boolean countInsideTick(')
end = entity.index('    public boolean isDigesting()', start)
body = entity[start:end]
assert body.index('DigestionSettlement.mark(') < body.index('mob.hurt(') < body.index('DigestionSettlement.complete(')
assert 'this instanceof AbyssalMawBlockEntity' in body
assert 'mob.discard()' not in body and 'mob.kill()' not in body
print('check_pool_overlay: PASS (source structure only)')
