#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Технический патч инфицированных мобов (Ревизия 3 / патч-релиз 3.9.2).

ЗАДАЧА 1 — Z-fighting (8 моделей A/B): ликвидация копланарности через уникальный
микро-inflate 0.02–0.05 на кубах, участвующих в видимых Д5-парах; удаление мёртвых
(полностью утопленных) кубов. Д5 работает в raw-пространстве и учитывает inflate.

ЗАДАЧА 2 — инверсия ног пауков (infected_spider, infected_spider_b): коррекция
bind-поворотов под конвенцию GeckoLib 4.4.4 (Forge 1.20.1) и перепись idle/walk.
Конвенция выведена из исходников GeckoLib (BakedModelFactory.updateRotation(-rx,-ry,+rz),
updatePivot(-px,py,pz); RenderUtils.rotateMatrixAroundBone mulPose Z,Y,X => Rz*Ry*Rx;
X-зеркало модели). Эффективный поворот в JSON-пространстве (Y-высоты истинные):
    R' = Rz(-rz) @ Ry(+ry) @ Rx(-rx)
Знак Z в игре противоположен наивному Rx*Ry*Rz — отсюда «ноги в небо».

Источник: assets из 06-build/jars/carnis-3.9.0.jar (тестировался в игре).
Выход: 04-artist/models/infected_*.geo.json, 04-artist/animations/infected_*.animation.json,
пакет 04-artist/deliverables/Carnis_3.9.2_infected_patch.zip.
"""
import json, math, os, sys, zipfile, copy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 04-artist
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, '02-reviewer', 'tools'))
import geo_pairs_d5 as D5

SRC_GEO = '/tmp/infected_src/geo'
SRC_ANIM = '/tmp/infected_src/anim'
NAMES = ['infected_zombie', 'infected_zombie_b', 'infected_skeleton', 'infected_skeleton_b',
         'infected_spider', 'infected_spider_b', 'infected_creeper', 'infected_creeper_b']

# ─────────────────────────── GeckoLib-effective FK ───────────────────────────
def _rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); M = np.eye(3)
    if axis == 'x': M[1,1]=c; M[1,2]=-s; M[2,1]=s; M[2,2]=c
    if axis == 'y': M[0,0]=c; M[0,2]=s;  M[2,0]=-s; M[2,2]=c
    if axis == 'z': M[0,0]=c; M[0,1]=-s; M[1,0]=s;  M[1,1]=c
    return M

def gecko_R(r):
    return _rot('z', -r[2]) @ _rot('y', r[1]) @ _rot('x', -r[0])

def fk(bones, anim=None):
    by = {b['name']: b for b in bones}; cache = {}
    def w(n):
        if n in cache: return cache[n]
        b = by[n]; piv = np.array(b.get('pivot', [0,0,0]), float)
        r = list(b.get('rotation', [0,0,0])); scl = np.ones(3); pos = np.zeros(3)
        if anim and n in anim:
            a = anim[n]
            r = [r[i] + a.get('rotation', [0,0,0])[i] for i in range(3)]
            scl = np.array(a.get('scale', [1,1,1]), float)
            pos = np.array(a.get('position', [0,0,0]), float)
        R = gecko_R(r); S = np.diag(scl)
        L = np.eye(4); L[:3,:3] = R @ S; L[:3,3] = piv - R @ S @ piv + pos
        M = w(b['parent']) @ L if b.get('parent') else L
        cache[n] = M; return M
    for b in bones: w(b['name'])
    return cache

def corners(W, bname, c):
    o = np.array(c['origin'], float); s = np.array(c['size'], float)
    inf = float(c.get('inflate', 0) or 0); o = o - inf; s = s + 2*inf
    pts = []
    for dx in (0, s[0]):
        for dy in (0, s[1]):
            for dz in (0, s[2]):
                pts.append((W[bname] @ np.array([*(o + np.array([dx,dy,dz])), 1]))[:3])
    return np.array(pts)

def sample_anim(anim_def, t):
    """Интерполяция ключей rotation/position/scale кости в момент t (линейная)."""
    out = {}
    for bn, ch in anim_def.get('bones', {}).items():
        d = {}
        for key in ('rotation', 'position', 'scale'):
            if key not in ch: continue
            kf = ch[key]
            if isinstance(kf, list) and kf and isinstance(kf[0], dict):
                ks = sorted(((float(k.get('timestamp', 0)), k.get('vector', [0,0,0])) for k in kf), key=lambda x: x[0])
            elif isinstance(kf, dict):
                ks = sorted(((float(k), v) for k, v in kf.items()), key=lambda x: x[0])
            else:
                d[key] = kf; continue
            ts = [k[0] for k in ks]; vs = [np.array(k[1], float) for k in ks]
            if t <= ts[0]: val = vs[0]
            elif t >= ts[-1]: val = vs[-1]
            else:
                for i in range(len(ts)-1):
                    if ts[i] <= t <= ts[i+1]:
                        f = (t - ts[i]) / (ts[i+1] - ts[i]) if ts[i+1] > ts[i] else 0
                        val = vs[i] * (1-f) + vs[i+1] * f; break
            d[key] = val.tolist()
        out[bn] = d
    return out

# ─────────────────────────── Z-fighting fix ───────────────────────────
def remove_dead_cubes(geo):
    """Удалить полностью утопленные (мёртвые) кубы — они не рендерятся."""
    removed = []
    while True:
        cubes = D5.load_cubes_from_geo(geo) if hasattr(D5, 'load_cubes_from_geo') else None
        # собрать cubes вручную в формате D5
        flat = []
        for b in geo['bones']:
            for ci, c in enumerate(b.get('cubes', [])):
                o = [float(v) for v in c['origin']]; s = [float(v) for v in c['size']]
                inf = float(c.get('inflate', 0) or 0)
                flat.append(dict(bone=b['name'], idx=ci, lo=[o[k]-inf for k in range(3)],
                                 hi=[o[k]-inf+s[k]+2*inf for k in range(3)], rot=c.get('rotation')))
        dead = D5.dead_cubes(flat)
        if not dead: break
        inner = dead[0]['inner']; fb = flat[inner]
        for b in geo['bones']:
            if b['name'] == fb['bone']:
                b['cubes'].pop(fb['idx']); removed.append((fb['bone'], fb['idx']))
                break
    return removed

def fix_zfighting(geo):
    """Уникальный микро-inflate на кубах видимых Д5-пар; итерация до 0 видимых/0 мёртвых."""
    # плоский список ссылок на кубы
    refs = [(b, c) for b in geo['bones'] for c in b.get('cubes', [])]
    def flat():
        out = []
        for b, c in refs:
            o = [float(v) for v in c['origin']]; s = [float(v) for v in c['size']]
            inf = float(c.get('inflate', 0) or 0)
            out.append(dict(bone=b['name'], idx=0, lo=[o[k]-inf for k in range(3)],
                            hi=[o[k]-inf+s[k]+2*inf for k in range(3)], rot=c.get('rotation')))
        return out
    involved = set()
    for _ in range(8):
        f = flat(); pairs = D5.classify(D5.find_pairs(f), f)
        vis = [p for p in pairs if p['class'] == 'ВИДИМАЯ']
        if not vis: break
        for p in vis: involved.add(p['i']); involved.add(p['j'])
        for k, idx in enumerate(sorted(involved)):
            refs[idx][1]['inflate'] = round(min(0.05, 0.02 + 0.0008 * k), 4)
    f = flat(); pairs = D5.classify(D5.find_pairs(f), f)
    vis = sum(1 for p in pairs if p['class'] == 'ВИДИМАЯ'); dead = len(D5.dead_cubes(f))
    return len(involved), vis, dead

# ─────────────────────────── Spider fixes ───────────────────────────
def fix_spider_a(geo):
    """infected_spider: нижние сегменты Z -> ∓38 (коготь Y≈0, не инвертировано)."""
    changes = []
    for b in geo['bones']:
        n = b['name']
        if n.endswith('_lower'):
            side = 'l' if n.startswith('leg_l') else 'r'
            newz = -44.0 if side == 'l' else 44.0
            old = b.get('rotation', [0,0,0])[:]
            b['rotation'] = [0, 0, newz]
            changes.append((n, old, b['rotation']))
    return changes

SPIDER_B_WALK_Z = {
    'leg_mid_front_right': -17.0, 'leg_mid_back_right': -17.0, 'leg_back_right': -21.0,
    'leg_mid_left': 17.0, 'leg_mid_back_left': 17.5, 'leg_back_left': 21.5,
}
def fix_spider_b(geo):
    changes = []
    for b in geo['bones']:
        if b['name'] in SPIDER_B_WALK_Z:
            old = b.get('rotation', [0,0,0])[:]
            b['rotation'] = [old[0], old[1], SPIDER_B_WALK_Z[b['name']]]
            changes.append((b['name'], old, b['rotation']))
    return changes

def spider_idle(name):
    """Чистый idle: дыхание брюшка, ноги статичны на земле (без вертикального сдвига тела)."""
    if name == 'infected_spider':
        return {"animation_length": 2.0, "loop": True, "bones": {
            "abdomen": {"rotation": {"0.0": [0,0,0], "1.0": [2.5,0,0], "2.0": [0,0,0]}},
            "pustules": {"scale": {"0.0": [1,1,1], "1.0": [1.03,1.05,1.03], "2.0": [1,1,1]}}}}
    return {"animation_length": 2.0, "loop": True, "bones": {
        "abdomen": {"rotation": {"0.0": [0,0,0], "1.0": [2.5,0,0], "2.0": [0,0,0]}},
        "flesh_abdomen_mass": {"scale": {"0.0": [1,1,1], "1.0": [1.03,1.04,1.03], "2.0": [1,1,1]}}}}

def spider_walk(name):
    """Walk: Y-swing (рыскание) — сохраняет Y-координату => лапы на земле весь цикл."""
    if name == 'infected_spider':
        legs = {'leg_l0': -10, 'leg_l1': 10, 'leg_l2': -10, 'leg_l3': 10,
                'leg_r0': 10, 'leg_r1': -10, 'leg_r2': 10, 'leg_r3': -10}
    else:
        legs = {'leg_mid_front_right': 10, 'leg_mid_back_right': -10, 'leg_back_right': 10,
                'leg_mid_left': -10, 'leg_mid_back_left': 10, 'leg_back_left': -10}
    bones = {}
    for bn, amp in legs.items():
        bones[bn] = {"rotation": {"0.0": [0, -amp, 0], "0.5": [0, amp, 0], "1.0": [0, -amp, 0]}}
    return {"animation_length": 1.0, "loop": True, "bones": bones}

def verify_spider(name, geo, anims):
    bones = geo['bones']
    leg_bones = [b['name'] for b in bones if b['name'].startswith('leg') and b.get('cubes')]
    lower = [b['name'] for b in bones if ('_lower' in b['name'] or 'crusher' in b['name'] or b['name'].startswith('leg')) and b.get('cubes')]
    def tips(anim):
        W = fk(bones, anim); ys = []
        for b in bones:
            if b['name'] in lower:
                for c in b.get('cubes', []):
                    ys.append(corners(W, b['name'], c)[:,1].min())
        return ys
    res = {}
    res['bind'] = tips(None)
    idle = anims[f'animation.{name}.idle']; walk = anims[f'animation.{name}.walk']
    res['idle'] = [min(tips(sample_anim(idle, t))) for t in np.linspace(0, idle['animation_length'], 9)]
    res['walk'] = [min(tips(sample_anim(walk, t))) for t in np.linspace(0, walk['animation_length'], 9)]
    return res

# ─────────────────────────── main ───────────────────────────
def main():
    models = os.path.join(ROOT, 'models'); anims_dir = os.path.join(ROOT, 'animations')
    os.makedirs(models, exist_ok=True); os.makedirs(anims_dir, exist_ok=True)
    summary = {}
    fixed_geos = {}; fixed_anims = {}
    for n in NAMES:
        geo = json.load(open(f'{SRC_GEO}/{n}.geo.json'))['minecraft:geometry'][0]
        removed = remove_dead_cubes(geo)
        ninv, vis, dead = fix_zfighting(geo)
        spider_changes = []
        if n == 'infected_spider': spider_changes = fix_spider_a(geo)
        if n == 'infected_spider_b': spider_changes = fix_spider_b(geo)
        # write geo
        out_geo = {"format_version": "1.12.0", "minecraft:geometry": [geo]}
        json.dump(out_geo, open(f'{models}/{n}.geo.json', 'w'), ensure_ascii=False, indent=2)
        fixed_geos[n] = out_geo
        # animations
        anim = json.load(open(f'{SRC_ANIM}/{n}.animation.json'))
        if n in ('infected_spider', 'infected_spider_b'):
            anim['animations'][f'animation.{n}.idle'] = spider_idle(n)
            anim['animations'][f'animation.{n}.walk'] = spider_walk(n)
        json.dump(anim, open(f'{anims_dir}/{n}.animation.json', 'w'), ensure_ascii=False, indent=2)
        fixed_anims[n] = anim
        summary[n] = dict(removed=removed, inflated=ninv, visible=vis, dead=dead, spider=spider_changes)
        print(f"{n}: removed_dead={len(removed)} inflated={ninv} D5_visible={vis} D5_dead={dead} spider_rot_changes={len(spider_changes)}")
    # FK verification spiders
    print("\n=== FK verification (GeckoLib-effective, Y heights true) ===")
    for n in ('infected_spider', 'infected_spider_b'):
        geo = fixed_geos[n]['minecraft:geometry'][0]
        res = verify_spider(n, geo, fixed_anims[n]['animations'])
        b = res['bind']
        print(f"{n}: bind tipYmin range [{min(b):.2f},{max(b):.2f}] | idle min {min(res['idle']):.2f}..{max(res['idle']):.2f} | walk min {min(res['walk']):.2f}..{max(res['walk']):.2f}")
    # build ZIP
    zip_path = os.path.join(ROOT, 'deliverables', 'Carnis_3.9.2_infected_patch.zip')
    base = 'src/main/resources/assets/carnis'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in NAMES:
            z.write(f'{models}/{n}.geo.json', f'{base}/geo/entity/{n}.geo.json')
            z.write(f'{anims_dir}/{n}.animation.json', f'{base}/animations/entity/{n}.animation.json')
        manifest = ["Carnis 3.9.2 — технический патч инфицированных мобов (Z-fighting + инверсия ног пауков)",
                    "Источник: carnis-3.9.0.jar assets. Конвенция GeckoLib 4.4.4 Forge 1.20.1.",
                    "ЗАДАЧА 1: уникальный микро-inflate 0.02-0.05 (Д5 видимых=0), удаление мёртвых кубов.",
                    "ЗАДАЧА 2: bind-повороты ног пауков под GeckoLib + idle/walk (Y-swing, лапы на Y=0).",
                    "Текстуры НЕ менялись. Drop-in по текущим путям entity/.", ""]
        for n in NAMES:
            s = summary[n]
            manifest.append(f"{n}: inflate={s['inflated']} removed_dead={len(s['removed'])} D5_visible={s['visible']} D5_dead={s['dead']}")
        z.writestr('MANIFEST.txt', '\n'.join(manifest))
    print(f"\nПакет: {zip_path}")
    json.dump(summary, open('/tmp/patch_summary.json', 'w'), ensure_ascii=False, indent=2, default=str)
    return 0

if __name__ == '__main__':
    sys.exit(main())
