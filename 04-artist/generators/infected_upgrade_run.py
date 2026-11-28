#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""8 шагов — апгрейд заражённых мобов, ревизия 2 (Директор).
Ваниль нетронута; инфекция = 2D-наслоение + хаотичные опухоли + белые кости + циан-синапсы
+ переходы. Скелет = кость + щупальце поверх (без торчащих костей). Челюсть зомби = rot."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import infected_upgrade as U

CONFIGS = {
 "infected_zombie": dict(
    vanilla_keep={"body","head","arm_right","leg_right","leg_left"},
    overlay=["body","head","leg_left"], jaw=set(), skeleton=False, seed=101, bridges=4),
 "infected_zombie_b": dict(
    vanilla_keep={"body","head","arm_right","leg_right","leg_left"},
    overlay=["body","head","leg_left","leg_right"], jaw={"mandible_left","mandible_right"},
    skeleton=False, seed=202, bridges=4),
 "infected_skeleton": dict(
    vanilla_keep={"body","head","arm_right","arm_left","leg_right","leg_left"},
    overlay=["body","head","arm_left","leg_left"], jaw=set(), skeleton=True, seed=303, bridges=5, density=0.55),
 "infected_skeleton_b": dict(
    vanilla_keep={"body","head","left_arm","right_arm","leg_right","leg_left"},
    overlay=["body","head","left_arm","leg_left"], jaw=set(), skeleton=True, seed=404, bridges=5, density=0.55),
 "infected_spider": dict(
    vanilla_keep={"body","head","abdomen","leg_front_right","leg_mid_front_right","leg_mid_back_right",
                  "leg_back_right","leg_mid_back_left","leg_back_left","leg_mid_left"},
    overlay=["abdomen","head","body"], jaw=set(), skeleton=False, seed=505, bridges=5),
 "infected_spider_b": dict(
    vanilla_keep={"body","head","abdomen","leg_mid_front_right","leg_mid_back_right","leg_back_right",
                  "leg_mid_left","leg_mid_back_left","leg_back_left"},
    overlay=["abdomen","head","body"], jaw=set(), skeleton=False, seed=606, bridges=5),
 "infected_creeper": dict(
    vanilla_keep={"body","head","leg_front_left","leg_back_left"},
    overlay=["body","head","leg_front_left","leg_back_left"], jaw=set(), skeleton=False, seed=707, bridges=5, density=0.8),
 "infected_creeper_b": dict(
    vanilla_keep={"body","head","leg0","leg1","leg2","leg3"},
    overlay=["body","head","leg0","leg2"], jaw=set(), skeleton=False, seed=808, bridges=4),
}

def run(name):
    print(f"\n===== ШАГ: {name} =====")
    m=U.build(name,CONFIGS[name])
    vis,dead=U.d5(name)
    print(f"  D5: видимых={len(vis)}, мёртвых={len(dead)}")
    for p in vis[:8]: print(f"    ВИДИМАЯ #{p['i']}+#{p['j']} {p['axis']} пл={p['plane']} площ={p['area']}")
    for dd in dead[:8]: print(f"    МЁРТВЫЙ #{dd['inner']} внутри #{dd['outer']}")
    U.preview(name,m)
    ok = not vis and not dead and m['glow_px']>0 and not m['overflow']
    print(f"  ИТОГ: {'ЧИСТО' if ok else 'ТРЕБУЕТ ДОРАБОТКИ'}")
    return ok

if __name__=="__main__":
    names=sys.argv[1:] or list(CONFIGS)
    results={n:run(n) for n in names}
    print("\nИТОГИ:",{k:('OK' if v else 'FAIL') for k,v in results.items()})
    sys.exit(0 if all(results.values()) else 2)
