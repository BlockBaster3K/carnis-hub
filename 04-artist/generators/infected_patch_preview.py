#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Боковая проекция (X-Y) ног пауков до/после патча, линия земли Y=0.
Доказательство устранения инверсии и контакта лап с землёй (GeckoLib-effective FK)."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import infected_patch as P

ROOT = P.ROOT
def font(sz):
    try: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', sz)
    except Exception: return ImageFont.load_default()

def hull(pts):
    pts = sorted(set(map(tuple, np.round(pts, 3))))
    if len(pts) <= 2: return pts
    def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[]
    for p in pts:
        while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0: lo.pop()
        lo.append(p)
    up=[]
    for p in reversed(pts):
        while len(up)>=2 and cross(up[-2],up[-1],p)<=0: up.pop()
        up.append(p)
    return lo[:-1]+up[:-1]

def draw_panel(geo, title, sub):
    W,H = 420, 360
    im = Image.new('RGB',(W,H),(20,18,24)); d=ImageDraw.Draw(im)
    bones=geo['bones']; Wm=P.fk(bones)
    # collect projected corners (X horizontal, Y vertical up)
    allp=[]
    for b in bones:
        for c in b.get('cubes',[]):
            pts=P.corners(Wm,b['name'],c)
            allp.append((b['name'],pts))
    xs=np.concatenate([p[:,0] for _,p in allp]); ys=np.concatenate([p[:,1] for _,p in allp])
    x0,x1=xs.min()-2,xs.max()+2; y0,y1=min(ys.min(),-1)-1, ys.max()+2
    sx=(W-40)/(x1-x0); sy=(H-70)/(y1-y0); s=min(sx,sy)
    ox=20-x0*s; oy=H-40+y0*s
    def tx(x,y): return (ox+x*s, oy-y*s)
    # ground line Y=0
    gx0,gy0=tx(x0,0); gx1,gy1=tx(x1,0)
    d.line([(gx0,gy0),(gx1,gy1)],fill=(90,200,120),width=2)
    d.text((gx1-70,gy0+4),"Y=0",fill=(90,200,120),font=font(12))
    for name,pts in allp:
        isleg = name.startswith('leg') or 'crusher' in name or '_lower' in name
        col=(190,110,110) if isleg else (120,110,130)
        if 'lower' in name or 'shield' in name: col=(220,140,120)
        h=hull(pts[:,[0,1]])
        poly=[tx(x,y) for x,y in h]
        if len(poly)>=3:
            d.polygon(poly,fill=col,outline=(30,25,30))
    d.text((10,8),title,fill=(235,225,225),font=font(16))
    d.text((10,28),sub,fill=(160,150,155),font=font(12))
    return im

def main():
    panels=[]
    for n,label in (('infected_spider','infected_spider (3.10.1)'),
                    ('infected_spider_b','infected_spider_b (Carapace Crusher)')):
        src = '/tmp/infected_src_3101' if n=='infected_spider' else '/tmp/infected_src'
        orig=json.load(open(f'{src}/geo/{n}.geo.json'))['minecraft:geometry'][0]
        fixed=json.load(open(f'{ROOT}/models/{n}.geo.json'))['minecraft:geometry'][0]
        panels.append(draw_panel(orig, label+' — ДО', 'инверсия: лапы вверх / не на земле'))
        panels.append(draw_panel(fixed, label+' — ПОСЛЕ', 'арка вниз, когти на Y=0 (GeckoLib FK)'))
    grid=Image.new('RGB',(840,720),(12,10,14))
    for i,im in enumerate(panels):
        grid.paste(im,((i%2)*420,(i//2)*360))
    out=f'{ROOT}/previews/infected_spider_fix.png'
    grid.save(out); print("preview:",out,grid.size)

if __name__=='__main__':
    main()
