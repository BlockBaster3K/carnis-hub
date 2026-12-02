"""Static handoff wiring checks. Run with python -m unittest discover -s tests."""
import json
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/carnis'
TEXTURES = ASSETS / 'textures/block'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def png_size(path):
    data = path.read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n' and data[12:16] == b'IHDR'
    return struct.unpack('>II', data[16:24])


class FleshVeinsResourcesTest(unittest.TestCase):
    def test_multipart_state_mapping_and_uvlock(self):
        entries = read_json(ASSETS / 'blockstates/flesh_veins.json')['multipart']
        self.assertEqual(len(entries), 72)
        found = set()
        for entry in entries:
            when, apply = entry['when'], entry['apply']
            face = next(iter(set(when) - {'tier', 'variant'}))
            tier, variant = int(when['tier']), int(when['variant']) + 1
            self.assertEqual(when[face], 'true')
            self.assertTrue(apply.get('uvlock'))
            self.assertEqual(apply['model'], f'carnis:block/vein_t{tier}_var{variant}_face')
            self.assertEqual({k: apply.get(k, 0) for k in ('x', 'y')}, {
                'north': {'x': 0, 'y': 0}, 'east': {'x': 0, 'y': 90},
                'south': {'x': 0, 'y': 180}, 'west': {'x': 0, 'y': 270},
                'up': {'x': 270, 'y': 0}, 'down': {'x': 90, 'y': 0},
            }[face])
            found.add((tier, variant, face))
        self.assertEqual(len(found), 72)

    def test_models_and_textures(self):
        for tier in range(1, 5):
            for variant in range(1, 4):
                name = f'vein_t{tier}_var{variant}'
                model = read_json(ASSETS / f'models/block/{name}_face.json')
                self.assertEqual(model['render_type'], 'minecraft:cutout')
                self.assertEqual(model['textures']['vein'], f'carnis:block/{name}')
                for element in model['elements']:
                    for face in element['faces'].values():
                        self.assertNotIn('tintindex', face)
                        self.assertEqual(face['uv'], [0, 0, 16, 16])
                for suffix in ('', '_e', '_glowmask'):
                    self.assertEqual(png_size(TEXTURES / f'{name}{suffix}.png'), (64, 64))
                self.assertEqual((TEXTURES / f'{name}_e.png').read_bytes(),
                                 (TEXTURES / f'{name}_glowmask.png').read_bytes())

    def test_item_and_living_flesh_resources(self):
        for tier in range(1, 5):
            model = read_json(ASSETS / f'models/item/flesh_veins_t{tier}.json')
            self.assertEqual(model['textures']['layer0'], f'carnis:block/vein_t{tier}_var1')
        self.assertEqual(read_json(ASSETS / 'models/item/flesh_veins.json')['textures']['layer0'],
                         'carnis:block/vein_t1_var1')
        blockstate = read_json(ROOT / 'src/generated/resources/assets/carnis/blockstates/living_flesh.json')
        variants = blockstate['variants']['']
        self.assertEqual(len(variants), 64)
        self.assertEqual({v['model'] for v in variants},
                         {f'carnis:block/living_flesh_{i}' for i in range(4)})
        for i in range(4):
            for suffix in ('', '_e', '_glowmask'):
                self.assertEqual(png_size(TEXTURES / f'living_flesh_{i}{suffix}.png'), (128, 128))
            self.assertEqual((TEXTURES / f'living_flesh_{i}_e.png').read_bytes(),
                             (TEXTURES / f'living_flesh_{i}_glowmask.png').read_bytes())


if __name__ == '__main__':
    unittest.main()
