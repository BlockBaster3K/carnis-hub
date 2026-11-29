#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MASTER OVERHAUL ШАГ 1 rev2 — Директор: сердце под форму pulsing_heart (v3.18.0),
органичный хаос (не «лего»), БОЛЬШАЯ собственная палитра flesh_palette (не 7-стопов TZ)
для сердца и нервного столпа. nerve_dome — отдельная палитра Интегратора (запрошена).
Эмиссив: циан #00FFFF (решение Директора ask_user). Канон 1.12.0 per-face UV, inflate
0.02..0.04 уникальный, без парящих. Сердце ~44 куба, столп ~36.
"""
from __future__ import annotations
import json, math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; ART = ROOT/"04-artist"
sys.path.insert(0,str(ART/"tools")); sys.path.insert(0,str(ART/"generators"))
import geo_render as gr
import flesh_palette as F
GLOW=(0,255,255)
# БОЛЬШАЯ собственная палитра (непрерывная, сотни цветов) — flesh/blood/bone/sclera из flesh_palette.
NAMES=["flesh","blood","bone","sclera"]; MAT={m:i for i,m in enumerate(NAMES)}

def jit(rng,a): return round(rng.uniform(-a,a),3)

# ===================== BIOME_HEART v2 (форма pulsing_heart, органика) =====================
def build_biome_heart():
    rng=random.Random(3180); cubes=[]; groups=[("heart_root",None,[0,0,0])]; R="heart_root"
    def add(bone,o,s,mat,parent=R,pivot=None,inf=None):
        cubes.append(dict(bone=bone,parent=parent,pivot=pivot or [o[0]+s[0]/2,o[1],o[2]+s[2]/2],
            origin=[round(v,3) for v in o],size=[round(v,3) for v in s],mat=mat))
    # корневое гнездо + расползающиеся щупальца-корни (асимметрия)
    add("root_base",[-12,0,-10],[24,3,20],"flesh")
    add("tendril_n",[-3+jit(rng,1),0.5,-17],[6,3,12],"flesh")
    add("tendril_s",[-3+jit(rng,1),0.5,5],[6,3,12],"flesh")
    add("tendril_w",[-17,0.5,-3+jit(rng,1)],[12,2.5,5],"blood")
    add("tendril_e",[5,0.5,-3+jit(rng,1)],[12,2.5,5],"blood")
    # нижний apex (сердце сужается вниз) + нарост
    add("apex",[-5+jit(rng,0.6),2,-5+jit(rng,0.6)],[10,7,10],"flesh")
    add("apex_bulge",[-3+jit(rng,1),1.5,-2+jit(rng,1)],[6,4,6],"blood")
    # центральное ядро + асимметричные наросты
    add("core",[-9,7,-8],[18,16,16],"flesh")
    add("core_bulge_a",[-11+jit(rng,1),9+jit(rng,1),-6+jit(rng,1)],[6,7,7],"flesh")
    add("core_bulge_b",[5+jit(rng,1),11+jit(rng,1),-5+jit(rng,1)],[6,6,7],"flesh")
    # ДВЕ доли сверху (левая гипертрофирована — больше), как pulsing_heart
    add("left_lobe",[-12,18,-8],[12,13,16],"flesh")
    add("left_lobe_bulge_a",[-13+jit(rng,1),24+jit(rng,1),-6+jit(rng,1)],[7,6,8],"flesh")
    add("left_lobe_bulge_b",[-9+jit(rng,1),27+jit(rng,1),-2+jit(rng,1)],[6,5,7],"blood")
    add("right_lobe",[1,18,-8],[10,11,16],"flesh")
    add("right_lobe_bulge_a",[3+jit(rng,1),23+jit(rng,1),-6+jit(rng,1)],[6,6,8],"flesh")
    add("right_lobe_bulge_b",[5+jit(rng,1),25+jit(rng,1),-1+jit(rng,1)],[5,5,6],"blood")
    # мембрана-обёртка (inflate 0.35 как в референсе) + ихор-мешок (светится)
    add("membrane",[-10.5,10,-9.5],[21,12,19],"flesh",inf=0.35)
    add("ichor_sac",[-4,10,-11],[8,12,3],"blood",inf=0.1)
    add("ichor_sac_inner",[-2.5,12,-11.5],[5,8,2],"blood",inf=0.12)
    # артерии сверху (3, органичные изгибы base+tip)
    AR=[("artery_l",[-6,29,-2],[-7,32,0]),("artery_r",[3,28,-2],[4,32,-1]),("artery_c",[-1,30,3],[0,33,5])]
    for nm,b,t in AR:
        add(nm+"_base",[b[0]-1.5,b[1],b[2]-1.5],[3,5,3],"blood")
        add(nm+"_tip",[t[0]-1,t[1],t[2]-1],[2,4,2],"blood")
    # боковой сосуд + ветка
    add("side_vessel",[9,16,-2],[8,4,4],"blood")
    add("side_branch",[14,18,-1],[5,3,3],"blood")
    # органичные узлы/наросты по поверхности (хаотично, не симметрично)
    NOD=[(-11,12,-9,2.4),(-8,20,8,2.2),(10,13,-8,2.2),(11.5,21,7,2.0),(-6,8,-10,2.4),
         (10,9,3,2.0),(-10,15,3,2.2),(-2,28,-8,2.0),(4,10,-10,2.2),(-12.5,29,-6,2.0)]
    for i,(nx,ny,nz,sz) in enumerate(NOD):
        add(f"nodule_{i}",[nx-sz/2+jit(rng,0.4),ny+jit(rng,0.4),nz-sz/2+jit(rng,0.4)],[sz,sz,sz],"flesh")
    # венозные оплётки — снаружи мембраны (выступают, не зарыты)
    add("vein_wrap_a",[-10,13,-11],[20,2.5,2.5],"blood")
    add("vein_wrap_b",[-12,12,-2],[2.5,12,2.5],"blood")
    add("vein_wrap_c",[-8,9,-11],[2.5,9,2.5],"blood")
    return cubes,groups,128

# ===================== NERVE_PILLAR v2 (органичный хаос) =====================
def build_nerve_pillar():
    rng=random.Random(3181); cubes=[]; groups=[("pillar_root",None,[0,0,0])]; R="pillar_root"
    def add(bone,o,s,mat,parent=R,pivot=None):
        cubes.append(dict(bone=bone,parent=parent,pivot=pivot or [o[0]+s[0]/2,o[1],o[2]+s[2]/2],
            origin=[round(v,3) for v in o],size=[round(v,3) for v in s],mat=mat))
    add("root_base",[-8,0,-8],[16,4,16],"flesh")
    # асимметричные корневые лопасти (разный размер/вылет)
    for i,(sx,sz,sc) in enumerate([(-1,-1,1.1),(1,-1,0.85),(-1,1,0.95),(1,1,1.2)]):
        w=4.5*sc
        add(f"root_lobe_{i}",[sx*5-w/2+jit(rng,0.8),0,sz*5-w/2+jit(rng,0.8)],[w,4.5*sc,w],"flesh")
    # 4 витые жилы, 5 сегментов — хаотичный радиус/угол/размер (не идеальный геликс)
    for v in range(4):
        for s in range(5):
            ang=math.radians(v*90+s*22+jit(rng,9)); r=3.2+jit(rng,0.7)
            cx=r*math.cos(ang); cz=r*math.sin(ang); y=3+s*8.4+jit(rng,0.5)
            w=3.4+jit(rng,0.5); h=9+jit(rng,0.8)
            add(f"vein_{v}_{s}",[cx-w/2,y,cz-w/2],[w,h,w],"flesh")
    # 4 костяных ребра-кронштейна (разные углы раскрытия в bind)
    for i in range(4):
        ang=math.radians(i*90+45+jit(rng,5)); gx=math.cos(ang); gz=math.sin(ang)
        G=f"bracket_{i}"; groups.append((G,R,[round(gx*2,3),42,round(gz*2,3)]))
        add(f"bracket_{i}_base",[gx*2-1,40+jit(rng,0.3),gz*2-1],[2,6,2],"bone",parent=G,pivot=[round(gx*2,3),42,round(gz*2,3)])
        add(f"bracket_{i}_tip",[gx*3.5-1.25,43+jit(rng,0.3),gz*3.5-1.25],[2.5,5,2.5],"bone",parent=G,pivot=[round(gx*2,3),42,round(gz*2,3)])
    add("synaptic_node",[-2,43,-2],[4,5,4],"flesh")
    add("node_crown",[-1,47,-1],[2,1,2],"bone")
    # органичные узелки на жилы (хаос)
    for i in range(2):
        v=i; s=rng.randint(1,3); ang=math.radians(v*90+s*22); r=3.2
        cx=r*math.cos(ang); cz=r*math.sin(ang); y=3+s*8.4+3
        add(f"vein_nodule_{i}",[cx-1+jit(rng,0.5),y,cz-1+jit(rng,0.5)],[2,2,2],"blood")
    return cubes,groups,128

# ===================== общие helpers =====================
def assemble(cubes,groups,texsize,ident):
    bones=[dict(name=n,parent=p,pivot=pv) for n,p,pv in groups]
    for idx,c in enumerate(cubes):
        uinf=c.get("inf") if c.get("inf") is not None else round(0.02+idx*0.00045,4)
        uinf=round(uinf+ (idx%7)*0.0001,4)
        bd=dict(name=c["bone"],parent=c["parent"],pivot=c["pivot"],
            cubes=[dict(origin=c["origin"],size=c["size"],inflate=uinf,
                uv={f:{"uv":[0,0],"uv_size":[1,1]} for f in gr.FACES})])
        if c.get("rot"): bd["rotation"]=c["rot"]
        bones.append(bd)
    return {"format_version":"1.12.0","minecraft:geometry":[{"description":{
        "identifier":ident,"texture_width":texsize,"texture_height":texsize,
        "visible_bounds_width":3,"visible_bounds_height":4,"visible_bounds_offset":[0,1.5,0]},"bones":bones}]}

def allocate_uv(doc):
    rects=[]
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes",[]):
            fs=gr.face_sizes(c["size"])
            for f in gr.FACES:
                w,h=fs[f]
                if w>0 and h>0: rects.append(((b["name"],f),int(round(w)),int(round(h))))
    ts=doc["minecraft:geometry"][0]["description"]
    placed,used,overflow=gr.pack_uv(rects,ts["texture_width"],ts["texture_height"],pad=0)
    lookup={}
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes",[]):
            for f in gr.FACES:
                if (b["name"],f) in placed:
                    u,v,w,h=placed[(b["name"],f)]; c["uv"][f]={"uv":[u,v],"uv_size":[w,h]}; lookup[(b["name"],f)]=(u,v,w,h)
    return lookup,overflow

def paint(lookup,cubes,W,H):
    tone=np.full((H,W),np.nan); rid=np.zeros((H,W),int); matby={c["bone"]:c["mat"] for c in cubes}
    rng=random.Random(99)
    for (bn,f),(u,v,w,h) in lookup.items():
        mat=matby.get(bn,"flesh"); salt=rng.randint(0,9999)
        for yy in range(h):
            for xx in range(w):
                px,py=u+xx,v+yy
                if not(0<=px<W and 0<=py<H): continue
                vf=yy/max(h-1,1)
                if mat=="bone":
                    t=0.35+0.5*(1-vf)+(F.fbm(px*0.6,py*0.6,salt)-0.5)*0.2
                    if F.fbm(px*1.4,py*1.4,salt+5)>0.74: t-=0.25
                elif mat=="blood":
                    t=0.3+0.35*F.sinew(px,py,salt)+(F.fbm(px*0.3,py*0.3,salt+9)-0.5)*0.22
                    if F.vein(px,py,salt+50)>0.55: t-=0.2
                elif mat=="sclera":
                    t=0.5+0.3*F.fbm(px*0.35,py*0.35,salt)+(F.sinew(px,py,salt)-0.5)*0.12
                else:
                    sw=F.sinew(px,py,salt); mot=F.fbm(px*0.3,py*0.3,salt+9); vn=F.vein(px,py,salt+50)
                    t=0.28+0.34*sw+0.16*(1-vf)+(mot-0.5)*0.16
                    if vn>0.55: t-=0.22*vn
                tone[py,px]=max(0,min(1,t)); rid[py,px]=MAT[mat]
    return F.flesh_tex(tone,rid,W,H,names=NAMES)

def emissive(lookup,ops,W,H):
    e=F.new_glow(W,H); ep=e.load()
    for op in ops:
        if op[0]=="rect":
            _,bn,f,fx,fy,fw,fh=op
            if (bn,f) not in lookup: continue
            u,v,w,h=lookup[(bn,f)]; x0=u+int(fx*w); y0=v+int(fy*h)
            for yy in range(y0,y0+max(1,int(fh*h))):
                for xx in range(x0,x0+max(1,int(fw*w))):
                    if 0<=xx<W and 0<=yy<H: ep[xx,yy]=GLOW+(255,)
        elif op[0]=="line":
            _,bn,f,fx,fy0,fy1=op
            if (bn,f) not in lookup: continue
            u,v,w,h=lookup[(bn,f)]; xx=u+int(fx*w)
            for yy in range(v+int(fy0*h),v+int(fy1*h)):
                if 0<=xx<W and 0<=yy<H: ep[xx,yy]=GLOW+(255,)
    return e

def heart_ops():
    ops=[]
    # ихор-мешок светится (центр, как референс) + щели камер
    for f in ("north","south","east","west"): ops.append(("rect","ichor_sac",f,0.2,0.2,0.6,0.6))
    ops.append(("rect","ichor_sac_inner","north",0.2,0.2,0.6,0.6))
    for nm in ("left_lobe","right_lobe","core"):
        ops.append(("line",nm,"north",0.5,0.25,0.8)); ops.append(("line",nm,"south",0.5,0.25,0.8))
    for nm in ("artery_l","artery_r","artery_c"): ops.append(("rect",nm+"_tip","up",0.2,0.2,0.6,0.6))
    return ops

def pillar_ops():
    ops=[]
    for v in range(4):
        for s in range(5):
            ops.append(("line",f"vein_{v}_{s}","north",0.5,0.1,0.9)); ops.append(("line",f"vein_{v}_{s}","south",0.5,0.1,0.9))
    for f in ("north","south","east","west"): ops.append(("rect","synaptic_node",f,0.2,0.3,0.6,0.4))
    ops.append(("rect","node_crown","up",0,0,1,1))
    return ops

def kf(tv): return {f"{t:.2f}":v for t,v in tv}
def heart_anims():
    def pulse(p,a): return {"scale":kf([(0,[1,1,1]),(p*0.07,[a]*3),(p*0.15,[1,1,1]),(p*0.26,[1+(a-1)*0.7]*3),(p*0.4,[1,1,1]),(p,[1,1,1])])}
    return {"animation.biome_heart.idle":{"animation_length":1.2,"loop":True,"bones":{"heart_root":pulse(1.2,1.12)}},
            "animation.biome_heart.overload":{"animation_length":0.6,"loop":True,"bones":{"heart_root":pulse(0.6,1.16)}}}
def pillar_anims():
    idle={"animation_length":3.0,"loop":True,"bones":{}}
    for v in range(4):
        for s in range(5):
            idle["bones"][f"vein_{v}_{s}"]={"scale":kf([(k*0.1,[1,round(1+0.07*max(0,math.sin(2*math.pi*(k*0.1/3-s*0.16))),3),1]) for k in range(31)])}
    for i in range(4):
        idle["bones"][f"bracket_{i}"]={"rotation":kf([(k*0.1,([0,0,round(-18*(0.5-0.5*math.cos(2*math.pi*k*0.1/3)),2)] if i%2==0 else [round(-18*(0.5-0.5*math.cos(2*math.pi*k*0.1/3)),2),0,0])) for k in range(31)])}
    return {"animation.nerve_pillar.idle":idle}

def floating_check(cubes):
    boxes=[(c["bone"],c["origin"],[c["origin"][k]+c["size"][k] for k in range(3)]) for c in cubes]
    def ov(a,b): return all(min(a[2][k],b[2][k])>max(a[1][k],b[1][k])+1e-6 for k in range(3))
    return [n for n,lo,hi in boxes if not any(ov((n,lo,hi),ob) for ob in boxes if ob[0]!=n)]

MODELS={"biome_heart":(build_biome_heart,"geometry.carnis.biome_heart",heart_anims,heart_ops),
        "nerve_pillar":(build_nerve_pillar,"geometry.carnis.nerve_pillar",pillar_anims,pillar_ops)}

def build_one(name):
    builder,ident,af,of=MODELS[name]; cubes,groups,ts=builder()
    doc=assemble(cubes,groups,ts,ident); lookup,overflow=allocate_uv(doc)
    tex=paint(lookup,cubes,ts,ts); e=emissive(lookup,of(),ts,ts); fl=floating_check(cubes)
    (ART/f"models/{name}.geo.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2))
    tex.save(ART/f"textures/{name}.png"); e.save(ART/f"textures/{name}_e.png"); e.save(ART/f"textures/{name}_glowmask.png")
    (ART/f"animations/{name}.animation.json").write_text(json.dumps({"format_version":"1.8.0","animations":af()},ensure_ascii=False,indent=2))
    from collections import Counter
    cnt=Counter(p[:3] for p in tex.get_flattened_data() if p[3]>0); top=cnt.most_common(1)[0]
    gpx=sum(1 for p in e.get_flattened_data() if p[3]>0); gc={p[:3] for p in e.get_flattened_data() if p[3]>0}
    print(f"{name}: cubes={len(cubes)} tex={ts} overflow={overflow} colors={len(cnt)} top={top[1]/sum(cnt.values()):.1%} glow_px={gpx} glow={gc} floating={fl}")
    return dict(cubes=len(cubes),overflow=overflow,colors=len(cnt),floating=fl)

if __name__=="__main__":
    for n in MODELS: build_one(n)
