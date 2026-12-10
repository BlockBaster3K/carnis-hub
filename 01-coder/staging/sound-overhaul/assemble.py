#!/usr/bin/env python3
"""Build the P7 + economy candidate from a clean extracted 4.11.0 tree.

Never overwrite an economic edit with a sound-side copy: merge both against the
pinned clean source, and fail on conflicts or an unexpected base/overlay file.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ECONOMY = HERE.parent / 'economy-overhaul' / 'overlay'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def safe_path(name):
    p = PurePosixPath(name)
    if not name.startswith('src/') or p.is_absolute() or any(x in ('.', '..') for x in p.parts) or str(p) != name:
        raise ValueError(f'unsafe manifest path: {name!r}')
    return Path(*p.parts)


def read_json(path):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError(f'duplicate JSON key {k!r} in {path}')
            result[k] = v
        return result
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs)


def merge_json(base, economy, sound):
    a, b, c = (read_json(p) for p in (base, economy, sound))
    if not all(isinstance(x, dict) for x in (a, b, c)):
        raise ValueError('expected JSON objects')
    missing = object()
    merged = {}
    for key in dict.fromkeys((*b, *c, *a)):
        old, ours, theirs = (d.get(key, missing) for d in (a, b, c))
        if ours == old:
            value = theirs
        elif theirs == old or ours == theirs:
            value = ours
        else:
            raise ValueError(f'conflicting JSON key: {key}')
        if value is not missing:
            merged[key] = value
    return (json.dumps(merged, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def assemble(base, economy, sound_root, out):
    manifest = read_json(sound_root / 'changes.json')
    changes = manifest['changes']
    names = [x['path'] for x in changes]
    if len(names) != len(set(names)) or names != sorted(names):
        raise ValueError('sound changes must be unique and sorted')
    expected_files = set()
    for entry in changes:
        name = entry['path']; rel = safe_path(name)
        old, new = entry['base_sha256'], entry['sound_sha256']
        if old == new or digest(base / rel) != old:
            raise ValueError(f'unexpected base file: {name}')
        if digest(sound_root / 'overlay' / rel) != new:
            raise ValueError(f'unexpected sound file: {name}')
        if new is not None:
            expected_files.add(name)
    actual_files = {p.relative_to(sound_root / 'overlay').as_posix() for p in (sound_root / 'overlay').rglob('*') if p.is_file()}
    if actual_files != expected_files:
        raise ValueError('sound overlay has unlisted or missing files')
    if out.exists():
        raise ValueError('output must not already exist')
    shutil.copytree(base, out)
    shutil.copytree(economy, out, dirs_exist_ok=True)
    merged_count = 0
    for entry in changes:
        rel = safe_path(entry['path']); src = sound_root / 'overlay' / rel
        target = out / rel; economic = economy / rel
        if entry['sound_sha256'] is None:
            if economic.exists():
                raise ValueError(f'economy modified file removed by sound: {rel}')
            target.unlink()
        elif not economic.is_file() or digest(economic) == entry['base_sha256']:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target)
        elif digest(economic) == entry['sound_sha256']:
            continue
        elif rel.suffix == '.java' and entry['base_sha256'] is not None:
            result = subprocess.run(['git', 'merge-file', '-p', str(economic), str(base / rel), str(src)], capture_output=True)
            if result.returncode:
                raise ValueError(f'Java merge conflict in {rel}: {result.stderr.decode(errors="replace")}')
            target.write_bytes(result.stdout); merged_count += 1
        elif rel.as_posix().startswith('src/generated/resources/assets/carnis/lang/') and rel.suffix == '.json' and entry['base_sha256'] is not None:
            target.write_bytes(merge_json(base / rel, economic, src)); merged_count += 1
        else:
            raise ValueError(f'unsupported concurrent edit: {rel}')
    # Economic-only basin rim did not exist in P7. Its texture matches acid flesh,
    # which Sound assigned to the wet family. The old factory was removed in P7.
    blocks = out / 'src/main/java/com/carnis/mod/init/ModBlocks.java'
    text = blocks.read_text(encoding='utf-8')
    old = '"gastric_basin_anchor", () -> new com.carnis.mod.block.GastricBasinAnchorBlock(\n                    BlockBehaviour.Properties.copy(Blocks.STONE).strength(0.8F, 1.5F)\n                            .noLootTable().sound(CarnisSoundTypes.organic())))'
    if text.count(old) != 1:
        raise ValueError('gastric basin compatibility site changed')
    text = text.replace(old, old.replace('CarnisSoundTypes.organic()', 'CarnisSoundTypes.fleshWet()'))
    if 'CarnisSoundTypes.organic()' in text:
        raise ValueError('obsolete organic sound type remains in ModBlocks')
    blocks.write_text(text, encoding='utf-8')
    # The P7 rolling minimum otherwise never increases while a chase remains
    # continuous. Reset after each send, accumulating a fresh minimum over the
    # next 10-tick window without scanning entities or changing packet cadence.
    coordinator = out / 'src/main/java/com/carnis/mod/entity/ai/HiveSwarmCoordinator.java'
    text = coordinator.read_text(encoding='utf-8')
    send = '        ModMessages.sendHuntPulse(player, tag.getFloat(HUNT_NEAREST));'
    if text.count(send) != 1:
        raise ValueError('hunt pulse compatibility site changed')
    text = text.replace(send, send + '\n        tag.putFloat(HUNT_NEAREST, (float) HUNT_RADIUS + 1.0F);')
    coordinator.write_text(text, encoding='utf-8')
    print(f'assembled sound P7 + economy: {len(changes)} sound changes, {merged_count} three-way merges, 2 integration fixes')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--base', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--economy', type=Path, default=ECONOMY)
    p.add_argument('--sound', type=Path, default=HERE)
    args = p.parse_args()
    try:
        assemble(args.base, args.economy, args.sound, args.out)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as error:
        print(f'assembly failed: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
