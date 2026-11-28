#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""8 шагов — апгрейд заражённых мобов (50% ваниль / 50% плоть + 3D-наросты + циан-синапсы)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import infected_upgrade as U

# vanilla_keep — кости, остающиеся ванильными; upgrades — (parent,origin,size,cat,tag);
# synapse_extra — существующие кости, светящиеся циан (нервные узлы).
CONFIGS = {
 "infected_zombie": dict(
    vanilla_keep={"body","head","arm_right","leg_right"},
    synapse_extra={"flesh_nodule_shoulder","flesh_nodule_elbow"},
    upgrades=[
        ('flesh_nodule_shoulder', 'east', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('scythe_upper', 'south', [1.0, 1.0, 1.0], 'synapse', 'synapse'),
        ('scythe_upper', 'up', [1.0, 2.5, 1.0], 'spike', ''),
    ]),
 "infected_zombie_b": dict(
    vanilla_keep={"body","head","arm_right","leg_right"},
    synapse_extra=set(),
    upgrades=[
        ('mandible_left', 'north', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('shoulder_crest', 'west', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('mandible_right', 'north', [1.0, 1.8, 1.0], 'fang', ''),
    ]),
 "infected_skeleton": dict(
    vanilla_keep={"body","head","arm_left","leg_right","leg_left"},
    synapse_extra={"flesh_cranial_growth"},
    upgrades=[
        ('spine_cluster', 'south', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('flesh_torso_overgrowth', 'east', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('spine_cluster', 'up', [0.8, 2.5, 0.8], 'spike', ''),
    ]),
 "infected_skeleton_b": dict(
    vanilla_keep={"body","head","left_arm","leg_right","leg_left"},
    synapse_extra={"jaw_flesh_anchor"},
    upgrades=[
        ('flesh_right_chest', 'south', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('spine_flesh_root', 'south', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('spike_major_tip', 'south', [0.8, 2.0, 0.8], 'spike', ''),
    ]),
 "infected_spider": dict(
    vanilla_keep={"body","head","abdomen","leg_mid_back_left","leg_back_left","leg_mid_left"},
    synapse_extra={"flesh_abdomen_rupture"},
    upgrades=[
        ('flesh_abdomen_rupture', 'south', [1.4, 1.4, 1.4], 'synapse', 'synapse'),
        ('flesh_cranial_spider', 'north', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('thorax_spike_tip', 'up', [0.8, 2.2, 0.8], 'spike', ''),
    ]),
 "infected_spider_b": dict(
    vanilla_keep={"body","head","abdomen","leg_mid_back_right","leg_back_right","leg_mid_back_left","leg_back_left"},
    synapse_extra={"tail_flesh_engine"},
    upgrades=[
        ('flesh_abdomen_mass', 'south', [1.4, 1.4, 1.4], 'synapse', 'synapse'),
        ('tail_flesh_engine', 'south', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('abdomen_rib_1', 'up', [0.8, 2.2, 0.8], 'spike', ''),
    ]),
 "infected_creeper": dict(
    vanilla_keep={"body","head","leg_front_left","leg_back_left"},
    synapse_extra={"flesh_hump_core","flesh_lobe_upper"},
    upgrades=[
        ('flesh_hump_core', 'south', [1.4, 1.4, 1.4], 'synapse', 'synapse'),
        ('flesh_lobe_dorsal', 'south', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('flesh_lobe_upper', 'up', [0.8, 2.2, 0.8], 'spike', ''),
    ]),
 "infected_creeper_b": dict(
    vanilla_keep={"body","head","leg0"},
    synapse_extra={"flesh_shoulder_mass"},
    upgrades=[
        ('flesh_shoulder_mass', 'up', [1.3, 1.3, 1.3], 'synapse', 'synapse'),
        ('flesh_shoulder_mass', 'north', [1.2, 1.2, 1.2], 'synapse', 'synapse'),
        ('horn_tip', 'up', [0.8, 1.8, 0.8], 'spike', ''),
    ]),
}

def run(name):
    print(f"\n===== ШАГ: {name} =====")
    cfg=CONFIGS[name]
    m=U.build(name,cfg)
    vis,dead=U.d5(name)
    print(f"  D5: видимых={len(vis)}, мёртвых={len(dead)}")
    for p in vis[:6]: print(f"    ВИДИМАЯ #{p['i']}+#{p['j']} {p['axis']} пл={p['plane']} площ={p['area']}")
    for dd in dead[:6]: print(f"    МЁРТВЫЙ #{dd['inner']} внутри #{dd['outer']}")
    size=U.preview(name,m)
    print(f"  превью: {size}")
    ok = not vis and not dead and m['glow_px']>0
    print(f"  ИТОГ: {'ЧИСТО' if ok else 'ТРЕБУЕТ ДОРАБОТКИ'}")
    return ok

if __name__=="__main__":
    names=sys.argv[1:] or list(CONFIGS)
    results={n:run(n) for n in names}
    print("\nИТОГИ:",{k:('OK' if v else 'FAIL') for k,v in results.items()})
    sys.exit(0 if all(results.values()) else 2)
