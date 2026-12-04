#!/usr/bin/env python3
"""Static call-site index of the supplied unpacked 4.11.0 source; not an exhaustive semantic proof."""
import argparse
import csv
from pathlib import Path
import re
import sys

PATTERN = re.compile(r'\b(?:addBiomassPoints|tryConsumeBiomassPoints|getBiomassPoints|setBiomassPoints|addBiomass|getBiomass|setBiomass|tryConsume)\s*\(')
DECISION = {
    'block/AbyssalMawBlock.java': 'Replace item and mob revenue with owned hive + prey provenance',
    'block/PulsingHeartBlock.java': 'Personal ritual debit + real owned-hive transfer, atomicity needed',
    'block/StomachPoolBlock.java': 'Replace item and mob revenue with owned hive + prey provenance',
    'block/entity/PulsingHeartBlockEntity.java': 'Replace local storage and transfer with hive account + migration',
    'capability/biomass/PlayerBiomassData.java': 'Keep personal player account separate',
    'capability/biomass/PlayerBiomassEvents.java': 'Keep personal player synchronization',
    'client/data/ClientCarnisWorldData.java': 'Review client display; dimension-wide value is no longer a hive balance',
    'command/CarnisCommands.java': 'Separate hive diagnostics from personal add/set commands',
    'ecology/MaggotForaging.java': 'Attribute item feeding to owner; retain provenance',
    'entity/BroodLarvaEntity.java': 'Attribute item/remains feeding and building to owner',
    'entity/CerebralNexusEntity.java': 'Migrate existing Nexus balance and stop using separate account',
    'entity/ai/CarnisFeedingGoal.java': 'Pay only remaining prey yield, single stable prey identity',
    'event/AdaptationEvents.java': 'Replace dimension biomass presence check with local hive presence',
    'event/AmalgamationHandler.java': 'Replace global threshold with owned hive cost/transaction',
    'event/CarnisEvents.java': 'Replace hive kill revenue with one prey advance; keep personal rewards',
    'event/ChunkInfectionEvents.java': 'Remove automatic chunk-death revenue for hive economy',
    'event/HiveRelayAlarm.java': 'Reserve owned hive funds; refund failed spawn',
    'event/InfectionEvents.java': 'Replace global bootstrap cutoff with local seeding rule',
    'event/ProgressionEvents.java': 'Keep personal advancement rewards',
    'network/packet/SyncCarnisWorldDataPacket.java': 'Revise global sync, avoid presenting escrow as hive funds',
    'world/CarnisWorldData.java': 'Freeze old dimension biomass and migrate once; keep unrelated data',
    'world/infection/FleshFeeding.java': 'Credit owned hive and cap renewable farming',
    'world/infection/VeinMutationEngine.java': 'Reserve owned hive cost, refund failed mutations',
    'world/infection/VeinTierEngine.java': 'Reserve owned hive cost, refund unconverted blocks',
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('src', type=Path, help='unpacked 4.11.0 project directory')
    args = parser.parse_args()
    java = args.src / 'src/main/java/com/carnis/mod'
    if not java.is_dir(): parser.error('source directory missing')
    rows = []
    for f in sorted(java.rglob('*.java')):
        key = f.relative_to(java).as_posix()
        for lineno, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
            if PATTERN.search(line): rows.append((key, lineno, line.strip(), DECISION.get(key, 'REVIEW: unclassified call site')))
    out = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    out.writerow(('file', 'line', 'source', 'planned treatment'))
    out.writerows(rows)
    if any(row[-1].startswith('REVIEW:') for row in rows):
        print('Unclassified call sites detected', file=sys.stderr)
        return 1
    return 0
if __name__ == '__main__': raise SystemExit(main())
