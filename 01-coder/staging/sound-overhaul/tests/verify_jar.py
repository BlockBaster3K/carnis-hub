#!/usr/bin/env python3
"""Compare packaged sound assets to the fully validated merged source tree."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

def sha(data): return hashlib.sha256(data).hexdigest()
def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--jar', type=Path, required=True); parser.add_argument('--candidate', type=Path, required=True)
    args=parser.parse_args(); assets=args.candidate/'src/main/resources/assets/carnis'
    expected={'assets/carnis/'+p.relative_to(assets).as_posix(): sha(p.read_bytes()) for p in (assets/'sounds').rglob('*.ogg')}
    expected['assets/carnis/sounds.json']=sha((assets/'sounds.json').read_bytes())
    with zipfile.ZipFile(args.jar) as z:
        names=z.namelist()
        if len(names) != len(set(names)): raise SystemExit('duplicate ZIP entries')
        actual={n for n in names if n.startswith('assets/carnis/sounds/') and n.endswith('.ogg')}
        if actual != set(expected)-{'assets/carnis/sounds.json'}: raise SystemExit('JAR sound files differ from candidate')
        for name, digest in expected.items():
            if sha(z.read(name)) != digest: raise SystemExit(f'JAR sound data mismatch: {name}')
        for lang in ('en_us','ru_ru'):
            path=f'assets/carnis/lang/{lang}.json'
            source=args.candidate/f'src/generated/resources/{path}'
            if json.loads(z.read(path)) != json.loads(source.read_bytes()): raise SystemExit(f'JAR language mismatch: {lang}')
        for name in ('com/carnis/mod/network/packet/ClientboundHuntPulsePacket.class', 'com/carnis/mod/economy/OrganGrowthBudget.class'):
            if name not in names: raise SystemExit(f'JAR class missing: {name}')
    print(f'JAR verification PASS: {len(actual)} OGGs, sound JSON, languages and integration classes')
if __name__=='__main__': main()
