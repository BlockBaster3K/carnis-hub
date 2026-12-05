#!/usr/bin/env python3
"""Inspect actual Forge-reobfuscated bytecode; not an in-game lifecycle test."""
import re
import subprocess
import sys
from pathlib import Path

jar = Path(sys.argv[1])
if not jar.is_file():
    raise SystemExit(f'missing JAR: {jar}')

def javap(name):
    return subprocess.run(['javap', '-classpath', str(jar), '-c', '-p', name],
                          check=True, text=True, stdout=subprocess.PIPE).stdout

interface = javap('com.carnis.mod.economy.EconomicEye')
assert 'boolean economicEyeRemoved();' in interface
assert not re.search(r'boolean isRemoved\(\)', interface), 'mapped method leaked into interface'
helper = javap('com.carnis.mod.economy.EyeEconomy')
assert re.search(r'invokeinterface\s+#\d+\s*,\s*1\s+// InterfaceMethod com/carnis/mod/economy/EconomicEye\.economicEyeRemoved:\(\)Z', helper), 'helper must invoke mod-owned bridge'
for name in ('HiveEyeBlockEntity', 'AllSeeingEyeBlockEntity'):
    bytecode = javap('com.carnis.mod.block.entity.' + name)
    bridge = re.search(r'public boolean economicEyeRemoved\(\);\s+Code:(.*?)(?=\n\s*\n|\n\})', bytecode, re.S)
    assert bridge, f'{name} does not explicitly implement the bridge'
    assert re.search(r'invokevirtual\s+#\d+\s+// Method (?:[\w/$]+\.)?m_\d+_:\(\)Z', bridge.group(1)), f'{name} bridge does not call a reobfuscated Minecraft boolean method: {bridge.group(1)}'
    assert 'ireturn' in bridge.group(1)
    print(f'{name}: bridge and reobfuscated call present')
print('check_eye_reobf: PASS (bytecode shape only; no Forge runtime test)')
