#!/usr/bin/env python3
"""Validate overlay translations against the 4.11 archive when available."""
import json
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
overlay = root / 'overlay/src'
hud = (overlay / 'main/java/com/carnis/mod/client/hud/BiomassHudOverlay.java').read_text()
assert 'Component.translatable("hud.carnis.personal_biomass")' in hud
assert 'ClientPlayerBiomassData.get()' in hud
for locale in ['en_us', 'ru_ru']:
    rel = Path('generated/resources/assets/carnis/lang') / (locale + '.json')
    data = json.loads((overlay / rel).read_text())
    assert data['hud.carnis.personal_biomass'] and data['message.carnis.bloodflow_unavailable'] and data['message.carnis.bloodflow_uncertain']
    if len(sys.argv) == 2:
        old = json.loads((Path(sys.argv[1]) / 'src' / rel).read_text())
        assert all(data.get(key) == value for key, value in old.items()), 'translation lost: ' + locale
        assert set(data) - set(old) == {'hud.carnis.personal_biomass', 'message.carnis.bloodflow_unavailable', 'message.carnis.bloodflow_uncertain', 'block.carnis.gastric_basin_anchor'}
print('check_hud_overlay: PASS (localization/source shape only)')
