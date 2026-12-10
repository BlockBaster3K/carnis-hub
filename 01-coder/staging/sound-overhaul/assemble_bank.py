#!/usr/bin/env python3
"""Reconstruct the author's complete P7 bank without altering the legacy bank.

Requires a validated merged candidate: 283 in-game files plus the 90 bank-only
files retained here. The resulting 373 files are checked against the original
P7 bank manifest. Output must not already exist.
"""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import shutil

HERE=Path(__file__).resolve().parent
# Exact manifest bytes from sound branch e9fd1f8, independently pinned here.
MANIFEST_HASHES = {
    'MANIFEST_ogg.txt': '83e2d525db03d08df051ca91ce9d303448e0bd438862abd4b48428a93c0c8758',
    'SHA256SUMS_all.txt': 'd63390cb9678bde7f2af92b4a153e8c9d8504785328c31ca96c0fecc395ef6ab',
    'SHA256SUMS.txt': '9aac09355379fdefcef97fc879ca6fa3265898000cfa15e6ec2154a93e99b94f',
    'SHA256SUMS_wave22.txt': '26c8ee2d0deff647b8c998a4fc4246e0ecc196950da936284d12af299e55f1b1',
}

def main():
    p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists(): raise SystemExit('bank output must not already exist')
    for name, expected in MANIFEST_HASHES.items():
        if hashlib.sha256((HERE/'bank'/name).read_bytes()).hexdigest() != expected:
            raise SystemExit(f'author bank manifest mismatch: {name}')
    inventory={}
    for line in (HERE/'bank/SHA256SUMS_all.txt').read_text(encoding='utf-8').splitlines():
        digest,name=line.split('  ',1); rel=PurePosixPath(name)
        if rel.is_absolute() or any(part in ('.','..') for part in rel.parts) or str(rel)!=name or name in inventory:
            raise SystemExit(f'invalid bank path: {name}')
        inventory[name]=digest
    game=a.candidate/'src/main/resources/assets/carnis/sounds';extra=HERE/'bank/extra-sounds'
    game_files={f.relative_to(game).as_posix():f for f in game.rglob('*.ogg')}
    extras={f.relative_to(extra).as_posix():f for f in extra.rglob('*.ogg')}
    if set(game_files)&set(extras) or set(game_files)|set(extras)!=set(inventory):
        raise SystemExit('game and bank-only files do not match the author bank inventory')
    for name,source in (game_files|extras).items():
        if hashlib.sha256(source.read_bytes()).hexdigest()!=inventory[name]:
            raise SystemExit(f'bank sound checksum mismatch: {name}')
    for name,source in (game_files|extras).items():
        target=a.out/'sounds'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    for name in ('MANIFEST_ogg.txt','SHA256SUMS_all.txt','SHA256SUMS.txt','SHA256SUMS_wave22.txt'):
        shutil.copyfile(HERE/'bank'/name,a.out/name)
    print(f'P7 bank reconstructed: {len(game_files)} game + {len(extras)} bank-only files')
if __name__=='__main__':main()
