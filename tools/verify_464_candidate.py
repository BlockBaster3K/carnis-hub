#!/usr/bin/env python3
"""Validate a candidate JAR against this checkout (never publishes it)."""
import sys
from pathlib import Path
from zipfile import ZipFile

root = Path('01-coder/4.6.3/project-4.6.3-clean')
jar = Path(sys.argv[1])
with ZipFile(jar) as z:
    names = set(z.namelist())
    required = [
        'com/carnis/mod/block/entity/FleshVeinsBlockEntity.class',
        'com/carnis/mod/client/renderer/FleshVeinsRenderer.class',
        'com/carnis/mod/client/renderer/FleshTransitionRenderer.class',
        'com/carnis/mod/compat/sbl/SmartBrainIntegration.class',
        'com/carnis/mod/compat/sbl/impl/SblSmartBrainHooks.class',
        'com/carnis/mod/mixin/FleshAmalgamEntitySmartBrainMixin.class',
    ]
    assert all(p in names for p in required), [p for p in required if p not in names]
    metadata = z.read('META-INF/mods.toml').decode()
    assert 'version="4.6.4"' in metadata and 'displayVersion="4.6.4"' in metadata
    assets = root / 'src/main/resources'
    files = list((assets / 'assets/carnis/textures/block').glob('vein_t*_var*.png'))
    files += [assets / f'assets/carnis/textures/block/living_flesh_{i}{suffix}.png'
              for i in range(4) for suffix in ('', '_e', '_glowmask')]
    files += list((assets / 'assets/carnis/models/block').glob('vein_t*_var*_face.json'))
    files += list((assets / 'assets/carnis/models/item').glob('flesh_veins*.json'))
    files += [assets / 'assets/carnis/blockstates/flesh_veins.json']
    for file in files:
        name = file.relative_to(assets).as_posix()
        assert z.read(name) == file.read_bytes(), f'missing or changed in JAR: {name}'
    assert len(files) == 66, len(files)
    print(f'{jar}: version, classes and {len(files)} handoff resources verified')
