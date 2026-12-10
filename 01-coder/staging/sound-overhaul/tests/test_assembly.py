#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('sound_assembly', Path(__file__).resolve().parents[1] / 'assemble.py')
assembly = importlib.util.module_from_spec(spec)
spec.loader.exec_module(assembly)

class AssemblyTests(unittest.TestCase):
    def test_paths_reject_escape(self):
        for path in ('/src/a', 'src/../escape', 'src/./bad', 'other/a', 'src//a'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                assembly.safe_path(path)
        self.assertEqual(str(assembly.safe_path('src/a/b')), 'src/a/b')

    def test_json_merge_preserves_both_and_removals(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); base, economy, sound = [d / x for x in ('base', 'economy', 'sound')]
            base.write_text(json.dumps({'common': 'old', 'removed': 'old'}))
            economy.write_text(json.dumps({'common': 'old', 'removed': 'old', 'economy': 'yes'}))
            sound.write_text(json.dumps({'common': 'new', 'sound': 'yes'}))
            self.assertEqual(json.loads(assembly.merge_json(base, economy, sound)),
                             {'common': 'new', 'economy': 'yes', 'sound': 'yes'})
            economy.write_text(json.dumps({'common': 'different', 'removed': 'old'}))
            with self.assertRaisesRegex(ValueError, 'conflicting JSON key'):
                assembly.merge_json(base, economy, sound)
            economy.write_text('{"x":1,"x":2}')
            with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
                assembly.merge_json(base, economy, sound)

    def test_assembler_fails_on_untrusted_base_and_extra_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); base = root/'base'; econ = root/'economy'; sound = root/'sound'
            for p in (base/'src', econ, sound/'overlay/src'):
                p.mkdir(parents=True)
            (base/'src/a').write_text('base')
            (sound/'overlay/src/a').write_text('sound')
            entry = {'path': 'src/a', 'base_sha256': assembly.digest(base/'src/a'),
                     'sound_sha256': assembly.digest(sound/'overlay/src/a')}
            (sound/'changes.json').write_text(json.dumps({'changes': [entry]}))
            (base/'src/a').write_text('tampered')
            with self.assertRaisesRegex(ValueError, 'unexpected base file'):
                assembly.assemble(base, econ, sound, root/'out1')
            (base/'src/a').write_text('base')
            (sound/'overlay/src/extra').write_text('unlisted')
            with self.assertRaisesRegex(ValueError, 'unlisted or missing'):
                assembly.assemble(base, econ, sound, root/'out2')

if __name__ == '__main__':
    unittest.main()
