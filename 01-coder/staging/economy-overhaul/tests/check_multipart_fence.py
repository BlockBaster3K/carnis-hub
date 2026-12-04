from pathlib import Path
p=Path(__file__).resolve().parents[1]/'overlay/src/main/java/com/carnis/mod'
helper=(p/'block/HiveMultipart.java').read_text()
for name in ('domeCoreRemoved','domeShellRemoved','spireRemoved','whipRemoved'):
    assert f'void {name}(' in helper
assert 'DestructionFence.allowed(level,trigger)' in helper and 'legacyEntity' in helper
assert 'DestructionFence.unclaimed(level,core)' in helper and 'DestructionFence.unclaimed(level,base.above())' in helper and 'DestructionFence.unclaimed(level,top.below(2))' in helper
assert 'otherCores(level,cells.get(j).pos(),core)' in helper and 'intact(level,cells.get(j))' in helper
for file,method in [('NerveDomeCoreBlockEntity.java','domeFunctional'),('SentinelBeaconBlockEntity.java','spireFunctional'),('ThornWhipBlockEntity.java','whipFunctional')]:
    content=(p/'block/entity'/file).read_text()
    assert f'HiveMultipart.{method}(server,pos)' in content
print('check_multipart_fence: PASS (source structure only)')
