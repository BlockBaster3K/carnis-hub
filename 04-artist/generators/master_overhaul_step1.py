#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CARNIS MASTER OVERHAUL — ШАГ 1: архитектурные/монументальные узлы Улья (BlockEntity).

Директор + Lead Technical Reviewer, 2026-11-28. Строгий регламент, пошагово.
Канон: format_version 1.12.0 (per-face UV); плоть #542836->#D19082 (7 стопов PALETTE);
кость #450911->#8A7E68->#D1C4A5->#FFF8EA (тёмное эруптивное основание -> светлое острие).
ЭМИССИВ: Директор решил (ask_user 2026-11-28) — ВСЁ свечение ЦИАН #00FFFF (0,255,255),
оранжевого Р-3 нет нигде (приоритет над Р-3 в тексте ТЗ; конфликт с legacy glow_check — флаг Интегратору).
Z-fighting: уникальные inflate 0.02..0.04 на куб. Никаких парящих примитивов — монолитные цепи.
Модели: nerve_pillar (32-38 кубов, 16x16x48), biome_heart (40-48, 32^3), nerve_dome (28-34, 24x16x24).
"""
from __future__ import annotations
import json, math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/"04-artist"
sys.path.insert(0, str(ART/"tools")); sys.path.insert(0, str(ART/"generators"))
import geo_render as gr
import flesh_palette as F

GLOW = (0, 255, 255)  # ЦИАН — всё свечение overhaul (решение Директора)

# --- TZ-палитра (точные стопы из регламента) ---
F.RAMPS["oh_flesh"] = [(i/6.0, c) for i, c in enumerate([
    (84,40,54),(104,47,64),(157,80,94),(161,90,96),(179,106,105),(196,126,119),(209,144,130)])]
F.RAMPS["oh_bone"] = [(0.0,(69,9,17)),(0.35,(138,126,104)),(0.70,(209,196,165)),(1.0,(255,248,234))]
F.RAMPS["oh_membrane"] = [(0.0,(120,60,66)),(0.4,(179,106,105)),(0.75,(209,144,130)),(1.0,(228,178,164))]
F.RAMPS["oh_blood"] = [(0.0,(52,10,18)),(0.4,(104,24,36)),(0.75,(150,38,50)),(1.0,(190,64,70))]
NAMES = ["oh_flesh","oh_bone","oh_membrane","oh_blood"]; MAT = {m:i for i,m in enumerate(NAMES)}

# ============================ GEOMETRY ============================
def build_nerve_pillar():
    cubes=[]; groups=[("pillar_root",None,[0,0,0])]
    R="pillar_root"
    cubes.append(dict(bone="root_base",parent=R,pivot=[0,0,0],origin=[-8,0,-8],size=[16,4,16],mat="oh_flesh"))
    for i,(sx,sz) in enumerate([(-1,-1),(1,-1),(-1,1),(1,1)]):
        cubes.append(dict(bone=f"root_lobe_{i}",parent=R,pivot=[sx*5,0,sz*5],
            origin=[sx*5-2.5,0,sz*5-2.5],size=[5,4.5,5],mat="oh_flesh"))
    for v in range(4):
        for s in range(5):
            ang=math.radians(v*90+s*22); r=3.2
            cx=r*math.cos(ang); cz=r*math.sin(ang); y=3+s*8.4
            cubes.append(dict(bone=f"vein_{v}_{s}",parent=R,pivot=[cx,y,cz],
                origin=[round(cx-1.7,3),y,round(cz-1.7,3)],size=[3.4,9,3.4],mat="oh_flesh"))
    for i in range(4):
        ang=math.radians(i*90+45); gx=math.cos(ang); gz=math.sin(ang)
        G=f"bracket_{i}"; groups.append((G,R,[round(gx*2,3),42,round(gz*2,3)]))
        cubes.append(dict(bone=f"bracket_{i}_base",parent=G,pivot=[round(gx*2,3),42,round(gz*2,3)],
            origin=[round(gx*2-1,3),40,round(gz*2-1,3)],size=[2,6,2],mat="oh_bone"))
        cubes.append(dict(bone=f"bracket_{i}_tip",parent=G,pivot=[round(gx*2,3),42,round(gz*2,3)],
            origin=[round(gx*4.5-1,3),43,round(gz*4.5-1,3)],size=[2,5,2],mat="oh_bone"))
    cubes.append(dict(bone="synaptic_node",parent=R,pivot=[0,44,0],origin=[-2,43,-2],size=[4,5,4],mat="oh_flesh"))
    cubes.append(dict(bone="node_crown",parent=R,pivot=[0,47,0],origin=[-1,47,-1],size=[2,1,2],mat="oh_bone"))
    return cubes,groups,128

def build_biome_heart():
    cubes=[]; groups=[("heart_root",None,[0,0,0])]; R="heart_root"
    cubes.append(dict(bone="core_mass",parent=R,pivot=[0,10,0],origin=[-6,8,-6],size=[12,14,12],mat="oh_flesh"))
    # 4 камеры с асимметричной гипертрофией: main + lobe + apex
    CH=[("ventricle_L",[-14,6,-8],[10,16,12]),("ventricle_R",[4,6,-8],[9,14,12]),
        ("atrium_L",[-12,20,-6],[8,8,10]),("atrium_R",[4,20,-6],[7,7,10])]
    for nm,o,s in CH:
        cubes.append(dict(bone=nm,parent=R,pivot=[o[0]+s[0]/2,o[1],o[2]+s[2]/2],origin=o,size=s,mat="oh_flesh"))
        cubes.append(dict(bone=nm+"_lobe",parent=R,pivot=[o[0]+s[0]/2,o[1]+s[1]*0.4,o[2]+s[2]/2],
            origin=[o[0]-1.5,o[1]+s[1]*0.3,o[2]+s[2]*0.2],size=[s[0]*0.7,s[1]*0.5,s[2]*0.7],mat="oh_flesh"))
        # apex: желудочки — вниз (выступает ниже камеры), предсердия — вверх (не внутри соседа)
        if nm.startswith("ventricle"):
            ao=[o[0]+s[0]*0.3,4,o[2]+s[2]*0.3]
        else:
            ao=[o[0]+s[0]*0.3,o[1]+s[1]-1,o[2]+s[2]*0.3]
        cubes.append(dict(bone=nm+"_apex",parent=R,pivot=[o[0]+s[0]/2,o[1],o[2]+s[2]/2],
            origin=ao,size=[s[0]*0.4,3,s[2]*0.4],mat="oh_blood"))
    # 4 магистральные артерии (base+tip), оплетают сверху; цепь с перекрытием
    AR=[("aorta_L",[-9,22,-2],[-7,26,0]),("aorta_R",[5,22,-2],[7,26,0]),
        ("artery_ant",[-2,20,-6],[-1,25,-8]),("artery_post",[-2,20,6],[-1,25,9])]
    for nm,b,t in AR:
        cubes.append(dict(bone=nm+"_base",parent=R,pivot=b,origin=[b[0]-2,b[1],b[2]-2],size=[4,6,4],mat="oh_blood"))
        cubes.append(dict(bone=nm+"_tip",parent=R,pivot=t,origin=[t[0]-1.5,t[1],t[2]-1.5],size=[3,5,3],mat="oh_blood"))
    # 4 костяных дуговых якоря к полу (base+arc+tip)
    for i,(sx,sz) in enumerate([(-1,-1),(1,-1),(-1,1),(1,1)]):
        G=f"anchor_{i}"; groups.append((G,R,[sx*13,0,sz*13]))
        cubes.append(dict(bone=f"anchor_{i}_base",parent=G,pivot=[sx*13,0,sz*13],
            origin=[sx*13-2,0,sz*13-2],size=[4,5,4],mat="oh_bone"))
        cubes.append(dict(bone=f"anchor_{i}_arc",parent=G,pivot=[sx*13,0,sz*13],
            origin=[sx*11-1.5,4,sz*11-1.5],size=[3,9,3],mat="oh_bone"))
        cubes.append(dict(bone=f"anchor_{i}_tip",parent=G,pivot=[sx*13,0,sz*13],
            origin=[sx*9.5-1.25,11,sz*9.5-1.25],size=[2.5,6,2.5],mat="oh_bone"))
    # 2 аортальных клапана сверху (leaflet+rim)
    for i,(cx,cz) in enumerate([(-4,0),(4,0)]):
        cubes.append(dict(bone=f"valve_{i}_rim",parent=R,pivot=[cx,29,cz],origin=[cx-2.5,28,cz-2.5],size=[5,2,5],mat="oh_bone"))
        cubes.append(dict(bone=f"valve_{i}_leaflet",parent=R,pivot=[cx,29,cz],origin=[cx-1.5,29.5,cz-1.5],size=[3,2.5,3],mat="oh_membrane"))
    # 4 поверхностных узла (на поверхности камер/ядра)
    for i,(nx,ny,nz) in enumerate([(-10,14,-9),(9,12,-9),(-8,16,4),(6,16,5)]):
        cubes.append(dict(bone=f"nodule_{i}",parent=R,pivot=[nx,ny,nz],origin=[nx-1.5,ny,nz-1.5],size=[3,3,3],mat="oh_flesh"))
    return cubes,groups,128

def build_nerve_dome():
    cubes=[]; groups=[("dome_root",None,[0,0,0])]; R="dome_root"
    # эруптивный воротник крепления (кольцо из 4 сегментов по сторонам)
    COLLAR=[("collar_0",[-9,0,-12],[18,3,6]),("collar_1",[-9,0,6],[18,3,6]),
            ("collar_2",[-12,0,-9],[6,3,18]),("collar_3",[6,0,-9],[6,3,18])]
    for nm,o,s in COLLAR:
        cubes.append(dict(bone=nm,parent=R,pivot=[o[0]+s[0]/2,0,o[2]+s[2]/2],origin=o,size=s,mat="oh_flesh"))
    cubes.append(dict(bone="base_ring",parent=R,pivot=[0,0,0],origin=[-10,0,-10],size=[20,2,20],mat="oh_flesh"))
    # 6 радиальных костяных арок (base+mid+tip) с перекрытием, сходятся к замковому камню
    for i in range(6):
        ang=math.radians(i*60); cx=math.cos(ang); cz=math.sin(ang)
        G=f"arc_{i}"; groups.append((G,R,[round(cx*9,3),1,round(cz*9,3)]))
        for seg,rad,y,h,w in [("base",9,1,6,4.5),("mid",6,6,6,4.5),("tip",3,11,5,4)]:
            cubes.append(dict(bone=f"arc_{i}_{seg}",parent=G,pivot=[round(cx*9,3),1,round(cz*9,3)],
                origin=[round(cx*rad-w/2,3),y,round(cz*rad-w/2,3)],size=[w,h,w],mat="oh_bone"))
    # замковый камень на макушке (дышит по Y)
    cubes.append(dict(bone="keystone",parent=R,pivot=[0,15,0],origin=[-2.5,13.5,-2.5],size=[5,2.5,5],mat="oh_bone"))
    cubes.append(dict(bone="apex_rim",parent=R,pivot=[0,14,0],origin=[-3,13,-3],size=[6,1.5,6],mat="oh_flesh"))
    # 6 мембран между арками (тонкие панели, повёрнуты радиально костью)
    for i in range(6):
        ang=math.radians(i*60+30); cx=math.cos(ang); cz=math.sin(ang)
        G=f"membrane_{i}"; groups.append((G,R,[round(cx*6,3),5,round(cz*6,3)]))
        cubes.append(dict(bone=f"membrane_{i}_panel",parent=G,pivot=[round(cx*6,3),5,round(cz*6,3)],
            origin=[round(cx*6-3,3),4,round(cz*6-0.6,3)],size=[6,8,1.2],mat="oh_membrane",rot=[0,i*60+30,0]))
    return cubes,groups,128

# ============================ BUILD / UV / PAINT ============================
def assemble(cubes, groups, texsize, ident):
    bones=[dict(name=n,parent=p,pivot=pv) for n,p,pv in groups]
    for idx,c in enumerate(cubes):
        uinf=round(0.02+idx*0.00045,4)  # уникальный микро-оффсет 0.02..0.04 (анти D5-копланарность)
        bd=dict(name=c["bone"],parent=c["parent"],pivot=c["pivot"],
            cubes=[dict(origin=c["origin"],size=c["size"],inflate=uinf,
                uv={f:{"uv":[0,0],"uv_size":[1,1]} for f in gr.FACES})])
        if c.get("rot"): bd["rotation"]=c["rot"]
        bones.append(bd)
    doc={"format_version":"1.12.0","minecraft:geometry":[{"description":{
        "identifier":ident,"texture_width":texsize,"texture_height":texsize,
        "visible_bounds_width":3,"visible_bounds_height":4,"visible_bounds_offset":[0,1.5,0]},
        "bones":bones}]}
    return doc

def allocate_uv(doc):
    rects=[]; 
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes",[]):
            fs=gr.face_sizes(c["size"])
            for f in gr.FACES:
                w,h=fs[f]
                if w>0 and h>0: rects.append(((b["name"],f),int(round(w)),int(round(h))))
    placed,used,overflow=gr.pack_uv(rects,doc["minecraft:geometry"][0]["description"]["texture_width"],
        doc["minecraft:geometry"][0]["description"]["texture_height"],pad=0)
    lookup={}
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes",[]):
            for f in gr.FACES:
                if (b["name"],f) in placed:
                    u,v,w,h=placed[(b["name"],f)]; c["uv"][f]={"uv":[u,v],"uv_size":[w,h]}
                    lookup[(b["name"],f)]=(u,v,w,h)
    return lookup,overflow

def paint(doc, lookup, cubes, W, H):
    tone=np.full((H,W),np.nan); rid=np.zeros((H,W),int)
    matby={c["bone"]:c["mat"] for c in cubes}
    rng=random.Random(1234)
    for (bn,f),(u,v,w,h) in lookup.items():
        mat=matby.get(bn,"oh_flesh"); salt=rng.randint(0,9999)
        for yy in range(h):
            for xx in range(w):
                px,py=u+xx,v+yy
                if not(0<=px<W and 0<=py<H): continue
                vf=yy/max(h-1,1)
                if mat=="oh_bone":
                    t=0.2+0.7*(1-vf)+(F.fbm(px*0.6,py*0.6,salt)-0.5)*0.22
                    if F.fbm(px*1.4,py*1.4,salt+5)>0.74: t-=0.28  # поры
                elif mat=="oh_membrane":
                    t=0.45+0.3*F.fbm(px*0.4,py*0.4,salt)+(F.sinew(px,py,salt)-0.5)*0.15
                elif mat=="oh_blood":
                    t=0.3+0.35*F.sinew(px,py,salt)+(F.fbm(px*0.3,py*0.3,salt+9)-0.5)*0.2
                    if F.vein(px,py,salt+50)>0.55: t-=0.2
                else:
                    sw=F.sinew(px,py,salt); mot=F.fbm(px*0.3,py*0.3,salt+9); vn=F.vein(px,py,salt+50)
                    t=0.28+0.34*sw+0.16*(1-vf)+(mot-0.5)*0.16
                    if vn>0.55: t-=0.22*vn
                tone[py,px]=max(0,min(1,t)); rid[py,px]=MAT[mat]
    tex=F.flesh_tex(tone,rid,W,H,names=NAMES)
    return tex

def emissive(lookup, ops, W, H):
    e=F.new_glow(W,H); ep=e.load()
    for op in ops:
        kind=op[0]
        if kind=="rect":
            _,bn,f,fx,fy,fw,fh=op
            if (bn,f) not in lookup: continue
            u,v,w,h=lookup[(bn,f)]
            x0=u+int(fx*w); y0=v+int(fy*h); ww=max(1,int(fw*w)); hh=max(1,int(fh*h))
            for yy in range(y0,y0+hh):
                for xx in range(x0,x0+ww):
                    if 0<=xx<W and 0<=yy<H: ep[xx,yy]=GLOW+(255,)
        elif kind=="line":
            _,bn,f,fx,fy0,fy1=op
            if (bn,f) not in lookup: continue
            u,v,w,h=lookup[(bn,f)]
            xx=u+int(fx*w)
            for yy in range(v+int(fy0*h),v+int(fy1*h)):
                if 0<=xx<W and 0<=yy<H: ep[xx,yy]=GLOW+(255,)
    return e

# ============================ ANIMATIONS ============================
def anim_json(anims):
    return {"format_version":"1.8.0","animations":anims}

def kf(times_vals):
    return {f"{t:.2f}":v for t,v in times_vals}

def pillar_anims():
    idle={"animation_length":3.0,"loop":True,"bones":{}}
    for v in range(4):
        for s in range(5):
            pts=[]
            for k in range(31):
                t=k*0.1; wave=math.sin(2*math.pi*(t/3.0 - s*0.16))
                pts.append((t,[1,round(1+0.07*max(0,wave),3),1]))
            idle["bones"][f"vein_{v}_{s}"]={"scale":kf(pts)}
    for i in range(4):
        pts=[]
        for k in range(31):
            t=k*0.1; open_=0.5-0.5*math.cos(2*math.pi*t/3.0)
            ang=round(-18*open_,2)
            ax=[0,0,ang] if i%2==0 else [ang,0,0]
            pts.append((t,ax))
        idle["bones"][f"bracket_{i}"]={"rotation":kf(pts)}
    return {"animation.nerve_pillar.idle":idle}

def heart_anims():
    def pulse(period,amp):
        pts=[(0,[1,1,1]),(period*0.07,[amp,amp,amp]),(period*0.15,[1,1,1]),
             (period*0.26,[1+(amp-1)*0.7]*3),(period*0.4,[1,1,1]),(period,[1,1,1])]
        return {"scale":kf(pts)}
    idle={"animation_length":1.2,"loop":True,"bones":{"heart_root":pulse(1.2,1.12)}}
    over={"animation_length":0.6,"loop":True,"bones":{"heart_root":pulse(0.6,1.16)}}
    return {"animation.biome_heart.idle":idle,"animation.biome_heart.overload":over}

def dome_anims():
    pts=[]
    for k in range(41):
        t=k*0.1; y=round(math.sin(2*math.pi*t/4.0),3)
        pts.append((t,[0,y,0]))
    idle={"animation_length":4.0,"loop":True,"bones":{"keystone":{"position":kf(pts)}}}
    for i in range(6):
        mp=[]
        for k in range(41):
            t=k*0.1; sc=round(1+0.03*math.sin(2*math.pi*t/4.0+i),3)
            mp.append((t,[sc,1,sc]))
        idle["bones"][f"membrane_{i}"]={"scale":kf(mp)}
    return {"animation.nerve_dome.idle":idle}

# ============================ EMISSIVE OPS ============================
def pillar_emissive_ops():
    ops=[]
    for v in range(4):
        for s in range(5):
            ops.append(("line",f"vein_{v}_{s}","north",0.5,0.1,0.9))
            ops.append(("line",f"vein_{v}_{s}","south",0.5,0.1,0.9))
    for f in ("north","south","east","west"):
        ops.append(("rect","synaptic_node",f,0.2,0.3,0.6,0.4))
    ops.append(("rect","node_crown","up",0.0,0.0,1.0,1.0))
    return ops

def heart_emissive_ops():
    ops=[]
    for nm,_,_ in [("ventricle_L",0,0),("ventricle_R",0,0),("atrium_L",0,0),("atrium_R",0,0)]:
        ops.append(("line",nm,"north",0.5,0.2,0.85))
        ops.append(("line",nm,"south",0.5,0.2,0.85))
    for nm,_,_ in [("aorta_L",0,0),("aorta_R",0,0),("artery_ant",0,0),("artery_post",0,0)]:
        ops.append(("rect",nm+"_tip","up",0.2,0.2,0.6,0.6))
    for i in range(2):
        ops.append(("rect",f"valve_{i}_leaflet","up",0.25,0.25,0.5,0.5))
    return ops

def dome_emissive_ops():
    ops=[]
    for i in range(6):
        # концентрические кольца пор на мембране
        ops.append(("rect",f"membrane_{i}_panel","north",0.3,0.3,0.4,0.08))
        ops.append(("rect",f"membrane_{i}_panel","north",0.35,0.55,0.3,0.08))
        ops.append(("rect",f"membrane_{i}_panel","south",0.3,0.3,0.4,0.08))
    ops.append(("rect","keystone","down",0.2,0.2,0.6,0.6))
    ops.append(("rect","apex_rim","down",0.3,0.3,0.4,0.4))
    return ops

# ============================ MAIN ============================
MODELS={
 "nerve_pillar":(build_nerve_pillar,"geometry.carnis.nerve_pillar",pillar_anims,pillar_emissive_ops),
 "biome_heart":(build_biome_heart,"geometry.carnis.biome_heart",heart_anims,heart_emissive_ops),
 "nerve_dome":(build_nerve_dome,"geometry.carnis.nerve_dome",dome_anims,dome_emissive_ops),
}

def floating_check(cubes):
    boxes=[]
    for c in cubes:
        o=c["origin"]; s=c["size"]
        boxes.append((c["bone"],[o[k] for k in range(3)],[o[k]+s[k] for k in range(3)]))
    def ov(a,b): return all(min(a[2][k],b[2][k])>max(a[1][k],b[1][k])+1e-6 for k in range(3))
    return [n for n,lo,hi in boxes if not any(ov((n,lo,hi),ob) for ob in boxes if ob[0]!=n)]

def build_one(name):
    builder,ident,anims_fn,ops_fn=MODELS[name]
    cubes,groups,texsize=builder()
    doc=assemble(cubes,groups,texsize,ident)
    lookup,overflow=allocate_uv(doc)
    W=H=texsize
    tex=paint(doc,lookup,cubes,W,H)
    e=emissive(lookup,ops_fn(),W,H)
    floaters=floating_check(cubes)
    (ART/f"models/{name}.geo.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2))
    tex.save(ART/f"textures/{name}.png"); e.save(ART/f"textures/{name}_e.png"); e.save(ART/f"textures/{name}_glowmask.png")
    (ART/f"animations/{name}.animation.json").write_text(json.dumps(anim_json(anims_fn()),ensure_ascii=False,indent=2))
    from collections import Counter
    cnt=Counter(p[:3] for p in tex.get_flattened_data() if p[3]>0)
    top=cnt.most_common(1)[0]; share=top[1]/sum(cnt.values())
    gpx=sum(1 for p in e.get_flattened_data() if p[3]>0)
    gcols={p[:3] for p in e.get_flattened_data() if p[3]>0}
    ncube=len(cubes)
    print(f"{name}: cubes={ncube} tex={texsize} UVoverflow={overflow} colors={len(cnt)} top={share:.1%} glow_px={gpx} glow_cols={gcols} floating={floaters}")
    return dict(name=name,cubes=ncube,overflow=overflow,colors=len(cnt),share=share,glow_px=gpx,floating=floaters,lookup=lookup,texsize=texsize)

def main():
    res={}
    for name in MODELS: res[name]=build_one(name)
    return res

if __name__=="__main__":
    main()
