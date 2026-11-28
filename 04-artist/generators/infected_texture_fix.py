#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Перекраска 8 инфицированных текстур под «золотые правила» проекта (A4-p7 / PALETTE.md).

Директива: прошлый художник рисовал вне BASELINE_PALETTE (19–576 цветов) и слепо
писал PASS. Здесь — приведение тел к канону:
  * ровно 7 непрозрачных цветов BASELINE_PALETTE (рампа плоти тень→свет);
  * альфа строго {0,255}, маска α>0 сохраняется ПОБИТОВО (силуэт не трогаем);
  * размер не меняется (64×64 у всех 8);
  * доля топ-краски ≤35 % (квантильный рецепт даёт ~14 %);
  * ШВЫ МЕЖ ГРАНЕЙ: затенение — функция 3D-позиции текселя на поверхности куба
    (свет по нормали + мировой высотный градиент + непрерывный 3D-шум), поэтому
    соседние грани на общем ребре получают близкий тон → без видимого шва.
    Оригинальная светотень подмешивается, чтобы сохранить рисунок (глаза/рот/трещины).
  * glowmask — правило Р-3 (ровно (255,92,57), α 0/255); уже соблюдено, сохраняем
    (у zombie_b — исправленная маска: свечение снято с рубахи).

Источник тел: A — jar 3.10.1 (/tmp/infected_tex_3101), _b — jar 3.9.0 (/tmp/infected_tex).
Выход: 04-artist/textures/<name>.png + <name>_glowmask.png.
Гео НЕ меняется. Валидация: shade_density, альфа-маска before/after, Р-3.
"""
import json, os, sys, math
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import infected_patch as P
import geo_render as gr

OUT = f'{ROOT}/textures'
A = ['infected_zombie','infected_skeleton','infected_spider','infected_creeper']
ALL = A + [n+'_b' for n in A]
# рампа BASELINE_PALETTE тень→свет (PALETTE.md §1)
RAMP = [(84,40,54),(104,47,64),(157,80,94),(161,90,96),(179,106,105),(196,126,119),(209,144,130)]
LIGHT = np.array([0.45, 0.80, -0.55]); LIGHT = LIGHT/np.linalg.norm(LIGHT)

def face_local_pos(face, ox, oy, oz, w, h, d, i, j, fw, fh):
    """3D-позиция текселя (i,j) в прямоугольнике грани fw×fh (локальные координаты куба)."""
    fx = (i+0.5)/fw; fy = (j+0.5)/fh
    if face == 'north':   return np.array([ox+fx*w, oy+(1-fy)*h, oz])
    if face == 'south':   return np.array([ox+(1-fx)*w, oy+(1-fy)*h, oz+d])
    if face == 'east':    return np.array([ox+w, oy+(1-fy)*h, oz+(1-fx)*d])
    if face == 'west':    return np.array([ox, oy+(1-fy)*h, oz+fx*d])
    if face == 'up':      return np.array([ox+fx*w, oy+h, oz+fy*d])
    if face == 'down':    return np.array([ox+fx*w, oy, oz+(1-fy)*d])

def noise3(p):
    """Непрерывный низкочастотный 3D-шум — одинаков на общих рёбрах граней (швы).
    Низкие частоты + вытянутость вдоль Y → направленные волокна кластерами,
    а не шахматный дизеринг (Directional Muscle Bundling, PALETTE/GENESIS)."""
    x,y,z = p
    return (math.sin(x*0.34+z*0.20+y*0.11+1.3)*0.5 +
            math.sin(z*0.30+x*0.14+y*0.09+2.1)*0.3 +
            math.sin(y*0.22+x*0.10+0.7)*0.2)

def build_world_map(geo, W, H):
    """texel → (world_pos, world_normal). Перекрытия UV усредняются."""
    bones = geo['bones']
    Wm = P.fk(bones)
    pos_sum = np.zeros((H, W, 3)); nrm_sum = np.zeros((H, W, 3)); cnt = np.zeros((H, W))
    for b in bones:
        bn = b['name']; M = Wm[bn]; R = M[:3,:3]
        for c in b.get('cubes', []):
            ox,oy,oz = c['origin']; w,h,d = c['size']
            faces = gr._cube_uv(c, c['size'])
            for face,(u,v,fw,fh) in faces.items():
                fw=int(round(fw)); fh=int(round(fh))
                if fw<=0 or fh<=0: continue
                nloc = np.array(gr.NORMALS[face], float); nw = R @ nloc
                for j in range(fh):
                    yy = int(v)+j
                    if yy<0 or yy>=H: continue
                    for i in range(fw):
                        xx = int(u)+i
                        if xx<0 or xx>=W: continue
                        lp = face_local_pos(face, ox,oy,oz, w,h,d, i,j, fw,fh)
                        wp = M @ np.array([lp[0],lp[1],lp[2],1.0])
                        pos_sum[yy,xx] += wp[:3]; nrm_sum[yy,xx] += nw; cnt[yy,xx] += 1
    has = cnt>0
    pos = np.zeros((H,W,3)); nrm = np.zeros((H,W,3))
    pos[has] = pos_sum[has]/cnt[has][:,None]
    nrm[has] = nrm_sum[has]/cnt[has][:,None]
    nl = np.linalg.norm(nrm[has], axis=1); nl[nl==0]=1
    nrm[has] = nrm[has]/nl[:,None]
    return pos, nrm, has

def recolor(n):
    src = '/tmp/infected_tex_3101' if n in A else '/tmp/infected_tex'
    im = Image.open(f'{src}/{n}.png').convert('RGBA')
    W,H = im.size
    arr = np.array(im); alpha = arr[:,:,3]
    opaque = alpha>0
    geo = json.load(open(f'{ROOT}/models/{n}.geo.json'))['minecraft:geometry'][0]
    pos, nrm, has = build_world_map(geo, W, H)
    # оригинальная светотень (сохраняет рисунок), нормировка по непрозрачным
    rgb = arr[:,:,:3].astype(float)
    lum = 0.299*rgb[:,:,0]+0.587*rgb[:,:,1]+0.114*rgb[:,:,2]
    # лёгкое сглаждение светотени — убирает мелкую «шахматку», сохраняет крупные черты
    from PIL import ImageFilter
    lum = np.array(Image.fromarray(np.clip(lum,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))).astype(float)
    lo, hi = lum[opaque].min(), lum[opaque].max()
    lum_n = (lum-lo)/(hi-lo+1e-9)
    # 3D-поле: свет по нормали + мировой высотный градиент + непрерывный шум
    ys = pos[:,:,1]
    ymin, ymax = ys[opaque & has].min(), ys[opaque & has].max()
    height_n = (ys-ymin)/(ymax-ymin+1e-9)
    light = np.clip(nrm @ LIGHT, -1, 1)*0.5+0.5
    noise = np.zeros((H,W))
    for y in range(H):
        for x in range(W):
            if opaque[y,x] and has[y,x]:
                noise[y,x] = noise3(pos[y,x])*0.5+0.5
    # fallback для непрозрачных текселей вне развёртки — UV-градиент
    uvgrad = np.broadcast_to(1.0 - (np.arange(H)[:,None]/H), (H,W))
    field = 0.20*light + 0.15*height_n + 0.10*noise
    score = 0.55*lum_n + field
    score[~has] = 0.55*lum_n[~has] + 0.30*uvgrad[~has] + 0.15*0.5
    # квантильное разбиение непрозрачных на 7 равных групп → рампа
    idxs = np.argwhere(opaque)
    vals = score[opaque]
    order = np.argsort(vals, kind='stable')
    N = len(order)
    out = arr.copy()
    for rank, k in enumerate(order):
        q = min(6, rank*7//N)
        y,x = idxs[k]
        out[y,x,:3] = RAMP[q]
    out[:,:,3] = alpha  # маска побитово сохранена
    out[~opaque] = [0,0,0,0]  # канонический прозрачный (PALETTE.md): убираем RGB-мусор в α=0
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(out).save(f'{OUT}/{n}.png')
    # glowmask: уже Р-3; zombie_b — исправленная (свечение снято с рубахи)
    if n=='infected_zombie_b' and os.path.exists(f'{OUT}/infected_zombie_b_glowmask.png'):
        pass  # уже исправлена в прошлой итерации
    else:
        gm = Image.open(f'{src}/{n}_glowmask.png').convert('RGBA')
        gm.save(f'{OUT}/{n}_glowmask.png')
    # отчёт
    from collections import Counter
    cnt = Counter(tuple(p) for p in out[opaque][:,:3])
    top = cnt.most_common(1)[0][1]/N*100
    mask_same = np.array_equal(out[:,:,3]>0, alpha>0)
    return dict(colors=len(cnt), top=round(top,1), mask_same=bool(mask_same),
                size=(W,H), mapped=int((opaque&has).sum()), opaque=int(N))

def main():
    print(f"{'model':<24}{'colors':<8}{'top%':<8}{'mask_same':<11}{'mapped/opaque'}")
    summary={}
    for n in ALL:
        r = recolor(n); summary[n]=r
        print(f"{n:<24}{r['colors']:<8}{r['top']:<8}{str(r['mask_same']):<11}{r['mapped']}/{r['opaque']}")
    json.dump(summary, open('/tmp/tex_fix_summary.json','w'), indent=2)
    return 0

if __name__ == '__main__':
    sys.exit(main())
