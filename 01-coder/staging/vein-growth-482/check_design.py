#!/usr/bin/env python3
"""Pure Python geometry/lineage model and source invariants; not Minecraft tests."""
from pathlib import Path
from zipfile import ZipFile

root = Path(__file__).resolve().parent
src = root / 'overlay/src/main/java/com/carnis/mod'
package = root.parents[1] / '4.8.1/project-4.8.1-clean.zip'
with ZipFile(package) as archive:
    base_mutation = archive.read('src/main/java/com/carnis/mod/world/infection/VeinMutationEngine.java').decode()
    base_map = archive.read('src/main/java/com/carnis/mod/world/infection/InfestationMappings.java').decode()
    java = (src / 'world/infection/VeinMutationEngine.java').read_text()
    for signature in ('private static boolean isFullyEnclosed(', 'private static boolean convertBuriedHost(',
                      'public static boolean infectHost('):
        def extract(text):
            start = text.index(signature)
            return text[start:text.index('\n    /**', start)]
        assert extract(base_mutation) == extract(java), signature
    for name in ('VEINED_SOIL', 'CALCIFIED_STONE', 'POROUS_BONE_BLOCK'):
        assert f'ModBlocks.{name}' in base_map
    assert 'InfestationMappings.isReinfectableBuffer(host)' in java
    assert 'private static final float SURFACE_CHANCE = 0.70F;' in java
    assert 'private static final long MUTATION_TICKS = 200L;' in java
    assert not (root / 'overlay/src/main/resources').exists(), 'resources must remain from 4.8.1'

# On a flat floor, the next support is diagonally adjacent to the vein cell,
# but face-adjacent to its own host; the next exposed vein is adjacent to the first.
def add(a, b): return tuple(x+y for x, y in zip(a, b))
dirs = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
vein, support = (0,1,0), (0,0,0)
next_support, next_vein = (1,0,0), (1,1,0)
assert next_support not in {add(vein, d) for d in dirs}
assert next_support in {add(support, d) for d in dirs}
assert max(abs(a-b) for a,b in zip(vein, next_vein)) <= 1

# Abstract state model: this checks the intended rules, not the Java implementation.
class World:
    def __init__(self):
        self.nodes, self.loaded, self.pending, self.converted = {}, set(), {}, []
    def add(self, name, parent=None, tier=1):
        self.nodes[name] = {'parent': parent, 'tier': tier}
        self.loaded.add(name)
    def can_grow(self, name):
        seen = set()
        for _ in range(23):
            if name is None or name not in self.nodes: return True
            if name in seen or name not in self.loaded or self.pending.get(name, 0): return False
            seen.add(name); name = self.nodes[name]['parent']
        return name is None
    def grow(self, parent, child):
        assert self.can_grow(parent)
        self.add(child, parent)
        name, seen, full = parent, set(), []
        for _ in range(24):
            if name is None or name not in self.nodes or name in seen: break
            seen.add(name); node = self.nodes[name]
            if node['tier'] == 4: full.append(name)
            else: node['tier'] += 1
            name = node['parent']
        self.converted.extend(full)
    def remove(self, name, absorbed=False):
        node = self.nodes.pop(name)
        self.pending.pop(name, None)
        if absorbed: return
        name, seen = node['parent'], set()
        for _ in range(24):
            if name is None or name not in self.nodes or name in seen: break
            seen.add(name); node = self.nodes[name]
            if name in self.loaded: node['tier'] = max(1, node['tier']-1)
            else: self.pending[name] = min(3, self.pending.get(name, 0)+1)
            name = node['parent']
    def drain(self, name):
        if name in self.nodes: self.nodes[name]['tier'] = max(1, self.nodes[name]['tier']-self.pending.pop(name,0))

w = World(); w.add('root')
w.grow('root','a'); assert w.nodes['root']['tier'] == 2
w.grow('a','b'); assert (w.nodes['root']['tier'],w.nodes['a']['tier']) == (3,2)
w.grow('a','side'); assert (w.nodes['root']['tier'],w.nodes['a']['tier']) == (4,3)
w.grow('side','tip'); assert 'root' in w.converted
w.remove('side'); assert (w.nodes['root']['tier'],w.nodes['a']['tier']) == (3,3)
# The new parent receives a cut immediately across an unloaded intermediate node.
w = World(); w.add('r', tier=4); w.add('mid','r',tier=4); w.add('leaf','mid'); w.loaded.remove('mid')
w.remove('leaf'); assert w.nodes['r']['tier'] == 3 and w.pending['mid'] == 1
assert not w.can_grow('mid'); w.loaded.add('mid'); assert not w.can_grow('mid')
w.drain('mid'); assert w.nodes['mid']['tier'] == 3 and w.can_grow('mid')
# t4 absorption removing its own cell must not apply a cut; surviving children
# no longer follow that removed token to its former upstream parent.
w = World(); w.add('old',tier=4); w.add('absorb','old',tier=4); w.add('child','absorb')
w.remove('absorb', absorbed=True); assert w.nodes['old']['tier'] == 4
assert w.can_grow('child'); w.grow('child','next'); assert w.nodes['old']['tier'] == 4
# t4 can target several hosts but never re-infect any of the three buffers.
buffer = {'veined_soil', 'calcified_stone', 'porous_bone_block'}
hosts = ['stone','dirt','bone','veined_soil','calcified_stone','porous_bone_block']
targets = [x for x in hosts if x not in buffer]
assert targets == ['stone','dirt','bone'] and len(targets)*5 == 15
print('OK: base source invariants and independent abstract geometry/lineage model')
print('NOT a Minecraft test, Java execution, compilation, or performance measurement')
