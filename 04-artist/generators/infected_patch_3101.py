#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИСПРАВЛЕННЫЙ источник: A-варианты (zombie/skeleton/spider/creeper) из версии 3.10.1,
_b-варианты из 3.9.0 (сохранены). Директор указал, что A-модели 3.9.0 были ошибкой.

Переиспользует функции Z-fighting-фикса и GeckoLib-FK из infected_patch.py.
3.10.1 spider — ремодель: 7 ходильных ног (инверсия Z) + передняя scythe-конечность
(намеренно поднята, не трогаем). Walk-анимация паука 3.10.1 использует ось Z (задирает
лапы) — конвертируется в Y (рыскание, лапы на земле).

Источник: /tmp/infected_src_3101 (A, jar 3.10.1) + /tmp/infected_src (_b, jar 3.9.0).
Выход: 04-artist/models|animations/infected_*, пакет Carnis_3.9.2_infected_patch.zip.
"""
import json, os, sys, zipfile, copy
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import infected_patch as P

A_NAMES = ['infected_zombie', 'infected_skeleton', 'infected_spider', 'infected_creeper']
B_NAMES = ['infected_zombie_b', 'infected_skeleton_b', 'infected_spider_b', 'infected_creeper_b']
SRC_A = '/tmp/infected_src_3101'
SRC_B = '/tmp/infected_src'

# 3.10.1 spider: 7 ходильных ног — инверсия Z исправлена, величина подогнана под Y≈0.25
SPIDER_3101_WALK_Z = {
    'leg_front_right': -20.5, 'leg_mid_front_right': -17.5, 'leg_mid_back_right': -17.5,
    'leg_back_right': -21.0, 'leg_mid_back_left': 17.5, 'leg_back_left': 21.5, 'leg_mid_left': 17.5,
}
WALK_LEGS_3101 = list(SPIDER_3101_WALK_Z.keys())

def fix_spider_3101(geo):
    changes = []
    for b in geo['bones']:
        if b['name'] in SPIDER_3101_WALK_Z:
            old = b.get('rotation', [0,0,0])[:]
            b['rotation'] = [old[0], old[1], SPIDER_3101_WALK_Z[b['name']]]
            changes.append((b['name'], old, b['rotation']))
    return changes

def spider_3101_walk(anim):
    """Конвертация walk-каналов ходильных ног Z -> Y (рыскание сохраняет высоту опоры).
    Scythe-конечность leg_front_left остаётся на Z (взмах оружием)."""
    ad = anim['animations'].get('animation.infected_spider.walk')
    if not ad: return 0
    n = 0
    for bn in WALK_LEGS_3101:
        ch = ad.get('bones', {}).get(bn)
        if not ch or 'rotation' not in ch: continue
        rot = ch['rotation']
        def conv(v): return [0, v[2], 0]   # Z-амплитуда -> Y
        if isinstance(rot, dict):
            ch['rotation'] = {k: conv(v) for k, v in rot.items()}
        elif isinstance(rot, list) and rot and isinstance(rot[0], dict):
            for k in rot: k['vector'] = conv(k.get('vector', [0,0,0]))
        n += 1
    return n

def verify_spider_3101(geo, anims):
    bones = geo['bones']
    def tips(anim):
        W = P.fk(bones, anim); ys = []
        for b in bones:
            if b['name'] in WALK_LEGS_3101:
                for c in b.get('cubes', []):
                    ys.append(P.corners(W, b['name'], c)[:,1].min())
        return ys
    idle = anims['animation.infected_spider.idle']; walk = anims['animation.infected_spider.walk']
    b = tips(None)
    idle_min = [min(tips(P.sample_anim(idle, t))) for t in np.linspace(0, idle.get('animation_length',3.0), 9)]
    walk_min = [min(tips(P.sample_anim(walk, t))) for t in np.linspace(0, walk.get('animation_length',1.0), 9)]
    return dict(bind=(min(b),max(b)), idle=(min(idle_min),max(idle_min)), walk=(min(walk_min),max(walk_min)))

def main():
    models = f'{ROOT}/models'; anims_dir = f'{ROOT}/animations'
    os.makedirs(models, exist_ok=True); os.makedirs(anims_dir, exist_ok=True)
    summary = {}; fixed_geos = {}; fixed_anims = {}
    order = A_NAMES + B_NAMES
    for n in order:
        is_a = n in A_NAMES
        src = SRC_A if is_a else SRC_B
        geo = json.load(open(f'{src}/geo/{n}.geo.json'))['minecraft:geometry'][0]
        removed = P.remove_dead_cubes(geo)
        ninv, vis, dead = P.fix_zfighting(geo)
        spider_changes = []; walk_conv = 0
        if n == 'infected_spider': spider_changes = fix_spider_3101(geo)
        elif n == 'infected_spider_b': spider_changes = P.fix_spider_b(geo)
        out_geo = {"format_version": "1.12.0", "minecraft:geometry": [geo]}
        json.dump(out_geo, open(f'{models}/{n}.geo.json', 'w'), ensure_ascii=False, indent=2)
        fixed_geos[n] = out_geo
        anim = json.load(open(f'{src}/anim/{n}.animation.json'))
        if n == 'infected_spider':
            walk_conv = spider_3101_walk(anim)
        elif n == 'infected_spider_b':
            anim['animations'][f'animation.{n}.idle'] = P.spider_idle(n)
            anim['animations'][f'animation.{n}.walk'] = P.spider_walk(n)
        json.dump(anim, open(f'{anims_dir}/{n}.animation.json', 'w'), ensure_ascii=False, indent=2)
        fixed_anims[n] = anim
        summary[n] = dict(source=('3.10.1' if is_a else '3.9.0'), removed=removed,
                          inflated=ninv, visible=vis, dead=dead, spider=spider_changes, walk_conv=walk_conv)
        print(f"{n} [{'3.10.1' if is_a else '3.9.0'}]: removed_dead={len(removed)} inflated={ninv} D5_vis={vis} D5_dead={dead} spider_changes={len(spider_changes)} walk_conv={walk_conv}")
    print("\n=== FK verification spiders (GeckoLib-effective) ===")
    r = verify_spider_3101(fixed_geos['infected_spider']['minecraft:geometry'][0], fixed_anims['infected_spider']['animations'])
    print(f"infected_spider (3.10.1): bind[{r['bind'][0]:.2f},{r['bind'][1]:.2f}] idle[{r['idle'][0]:.2f},{r['idle'][1]:.2f}] walk[{r['walk'][0]:.2f},{r['walk'][1]:.2f}]")
    rb = P.verify_spider('infected_spider_b', fixed_geos['infected_spider_b']['minecraft:geometry'][0], fixed_anims['infected_spider_b']['animations'])
    print(f"infected_spider_b (3.9.0): bind[{min(rb['bind']):.2f},{max(rb['bind']):.2f}] idle[{min(rb['idle']):.2f},{max(rb['idle']):.2f}] walk[{min(rb['walk']):.2f},{max(rb['walk']):.2f}]")
    # ZIP
    zip_path = f'{ROOT}/deliverables/Carnis_3.9.2_infected_patch.zip'
    base = 'src/main/resources/assets/carnis'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in order:
            z.write(f'{models}/{n}.geo.json', f'{base}/geo/entity/{n}.geo.json')
            z.write(f'{anims_dir}/{n}.animation.json', f'{base}/animations/entity/{n}.animation.json')
        man = ["Carnis 3.9.2 — технический патч инфицированных мобов (ИСПРАВЛЕННЫЙ источник)",
               "A-варианты (zombie/skeleton/spider/creeper): версия 3.10.1. _b-варианты: 3.9.0 (сохранены).",
               "Z-fighting: micro-inflate 0.02-0.05 (Д5 видимых=0), удаление мёртвых кубов.",
               "Пауки: bind-повороты под GeckoLib 4.4.4 + walk (Y-swing), лапы на Y=0.",
               "Текстуры НЕ менялись. Drop-in по путям entity/.", ""]
        for n in order:
            s = summary[n]
            man.append(f"{n} [{s['source']}]: inflate={s['inflated']} removed_dead={len(s['removed'])} D5_vis={s['visible']} D5_dead={s['dead']}")
        z.writestr('MANIFEST.txt', '\n'.join(man))
    print(f"\nПакет: {zip_path}")
    json.dump(summary, open('/tmp/patch_summary_3101.json', 'w'), ensure_ascii=False, indent=2, default=str)
    return 0

if __name__ == '__main__':
    sys.exit(main())
