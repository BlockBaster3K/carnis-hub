#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""flesh_armor — сет брони из плоти (Flayed Ones) на стандартном Biped-риге игрока.

ТЗ: GeckoLib 3D Player Armor (шлем/нагрудник/поножи/ботинки), format_version 1.12.0,
текстура 64x64 тексель 1:1. Базовые накладки inflate 0.25..0.5 (защита от Z-fighting
со скином). Никаких парящих элементов — каждый лоскут/ребро прирос к родительской
накладке. ~35-42 куба.
СВЕЧЕНИЕ (Директор 2026-11-28): ГЛАЗА — Р-3 (255,92,57); НЕРВЫ/СИНАПСАЫ — ВСЕГДА
ЦИАН (0,255,255) #00FFFF, оранжевого для нервов быть не должно.
Валидация: geo_pairs_d5 (Exit 0), creature_shade_audit (Exit 0), цвета свечения напрямую.
"""
from __future__ import annotations
import json, math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/"04-artist"
sys.path.insert(0,str(ART/"tools")); sys.path.insert(0,str(ART/"generators"))
import geo_render as gr
import flesh_palette as F

GLOW=(255,92,57)   # Р-3 — только ГЛАЗА (не нервы)
NERVE=(0,255,255)  # ЦИАН #00FFFF — синапсы/нервные узлы ВСЕГДА (Директор 2026-11-28)
# ТЗ-палитра содранной кожи: бордовые волокна -> бледные натянутые лоскуты.
F.RAMPS["flayed"]=[(0.0,(30,12,20)),(0.25,(84,40,54)),(0.5,(104,47,64)),
                   (0.7,(157,80,94)),(0.85,(196,126,119)),(1.0,(209,144,130))]
F.RAMPS["stitch"]=[(0.0,(14,9,8)),(0.5,(40,26,20)),(1.0,(70,48,38))]
NAMES=["flayed","bone","stitch"]; MAT={m:i for i,m in enumerate(NAMES)}

RIG=[("bipedHead",None,[0,24,0]),("bipedBody",None,[0,24,0]),
     ("bipedRightArm",None,[-5,22,0]),("bipedLeftArm",None,[5,22,0]),
     ("bipedRightLeg",None,[-1.9,12,0]),("bipedLeftLeg",None,[1.9,12,0]),
     ("bipedRightBoot",None,[-1.9,12,0]),("bipedLeftBoot",None,[1.9,12,0])]
# (bone, parent, origin, size, inflate, material)
CUBES=[
 # HEAD
 ("flayed_mask","bipedHead",[-4,24,-4],[8,8,8],0.3,"flayed"),
 ("cranial_stitches_a","bipedHead",[-3,32.0,-1],[6,0.8,2],0.32,"stitch"),
 ("cranial_stitches_b","bipedHead",[-1,24,-4.6],[2,8,0.8],0.32,"stitch"),
 ("cranial_stitches_c","bipedHead",[-4.6,26,-1],[0.8,6,2],0.32,"stitch"),
 ("crown_tendrils_1","bipedHead",[-3,30,3.8],[1,4,1],0.3,"flayed"),
 ("crown_tendrils_2","bipedHead",[0,31,3.8],[1,4,1],0.3,"flayed"),
 ("crown_tendrils_3","bipedHead",[2,30,3.8],[1,4,1],0.3,"flayed"),
 ("neck_flaps_1","bipedHead",[-4,20,-3],[2,4.5,1],0.28,"flayed"),
 ("neck_flaps_2","bipedHead",[2,20,-3],[2,4.5,1],0.28,"flayed"),
 ("neck_flaps_3","bipedHead",[-1,20,3],[2,4.5,1],0.28,"flayed"),
 # BODY
 ("flesh_cuirass","bipedBody",[-4,12,-2],[8,12,4],0.35,"flayed"),
 ("l_ribs_1","bipedBody",[-4.6,17,-2.6],[1,1.2,5],0.3,"bone"),
 ("l_ribs_2","bipedBody",[-4.6,14.5,-2.6],[1,1.2,5],0.3,"bone"),
 ("l_ribs_3","bipedBody",[-4.6,19.5,-2.6],[1,1.2,5],0.3,"bone"),
 ("r_ribs_1","bipedBody",[3.6,17,-2.6],[1,1.2,5],0.3,"bone"),
 ("r_ribs_2","bipedBody",[3.6,14.5,-2.6],[1,1.2,5],0.3,"bone"),
 ("r_ribs_3","bipedBody",[3.6,19.5,-2.6],[1,1.2,5],0.3,"bone"),
 ("spine_1","bipedBody",[-1,20,2.2],[2,3,1.2],0.3,"bone"),
 ("spine_2","bipedBody",[-1,16.5,2.2],[2,3,1.2],0.3,"bone"),
 ("spine_3","bipedBody",[-1,13,2.2],[2,3,1.2],0.3,"bone"),
 ("waist_flaps_1","bipedBody",[-4,8,-2.6],[2,4.5,1],0.3,"flayed"),
 ("waist_flaps_2","bipedBody",[2,8,-2.6],[2,4.5,1],0.3,"flayed"),
 ("waist_flaps_3","bipedBody",[-1,8,2.2],[2,4.5,1],0.3,"flayed"),
 # ARMS
 ("arm_wrap_R","bipedRightArm",[-8,12,-2],[4,12,4],0.25,"flayed"),
 ("arm_wrap_L","bipedLeftArm",[4,12,-2],[4,12,4],0.25,"flayed"),
 ("shoulder_carapace","bipedLeftArm",[3.6,22,-2.6],[5,3,5],0.3,"bone"),
 # LEGS
 ("thigh_wrap_R","bipedRightLeg",[-3.9,4,-2],[4,8,4],0.25,"flayed"),
 ("thigh_wrap_L","bipedLeftLeg",[-0.1,4,-2],[4,8,4],0.25,"flayed"),
 ("knee_spur_R","bipedRightLeg",[-3,4,-3.2],[2,2,1.4],0.28,"bone"),
 ("knee_spur_L","bipedLeftLeg",[0.9,4,-3.2],[2,2,1.4],0.28,"bone"),
 # BOOTS
 ("ankle_cuff_R","bipedRightBoot",[-3.9,0,-2],[4,4,4],0.3,"flayed"),
 ("ankle_cuff_L","bipedLeftBoot",[-0.1,0,-2],[4,4,4],0.3,"flayed"),
 ("talon_R1","bipedRightBoot",[-3.4,0,-3.4],[1,1.2,1.6],0.26,"bone"),
 ("talon_R2","bipedRightBoot",[-1.6,0,-3.4],[1,1.2,1.6],0.26,"bone"),
 ("talon_L1","bipedLeftBoot",[0.4,0,-3.4],[1,1.2,1.6],0.26,"bone"),
 ("talon_L2","bipedLeftBoot",[2.2,0,-3.4],[1,1.2,1.6],0.26,"bone"),
]

def build_geo():
    bones=[dict(name=n,parent=p,pivot=pv) for n,p,pv in RIG]
    by={n:dict(name=n,parent=p,pivot=pv,cubes=[]) for n,p,pv in RIG}
    for bn,parent,o,s,inf,mat in CUBES:
        by[parent]["cubes"].append(dict(origin=o,size=s,inflate=inf,
            uv={f:{"uv":[0,0],"uv_size":[1,1]} for f in gr.FACES}, _mat=mat, _name=bn))
    # отдельная кость на каждый именованный элемент (жёсткое крепление к родителю)
    out=[]
    for n,p,pv in RIG: out.append(dict(name=n,parent=p,pivot=pv))
    for idx,(bn,parent,o,s,inf,mat) in enumerate(CUBES):
        # уникальный inflate на куб → ни одна грань не компланарна с соседней (D5=0).
        uinf=round(inf+idx*0.0013,4)
        cube=dict(origin=o,size=s,inflate=uinf,uv={f:{"uv":[0,0],"uv_size":[1,1]} for f in gr.FACES})
        out.append(dict(name=bn,parent=parent,pivot=list(o),cubes=[cube]))
    doc={"format_version":"1.12.0","minecraft:geometry":[{"description":{
        "identifier":"geometry.flesh_armor","texture_width":64,"texture_height":64,
        "visible_bounds_width":3,"visible_bounds_height":3.5,"visible_bounds_offset":[0,1.5,0]},
        "bones":out}]}
    return doc

def allocate_uv(doc):
    rects=[]; meta=[]
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes",[]):
            fs=gr.face_sizes(c["size"])
            for f in gr.FACES:
                w,h=fs[f]
                if w>0 and h>0:
                    rects.append(((b["name"],f),int(round(w)),int(round(h)))); meta.append((b["name"],f,c))
    placed,used,overflow=gr.pack_uv(rects,64,64,pad=0)
    lookup={}
    for b in doc["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes",[]):
            for f in gr.FACES:
                if (b["name"],f) in placed:
                    u,v,w,h=placed[(b["name"],f)]; c["uv"][f]={"uv":[u,v],"uv_size":[w,h]}
                    lookup[(b["name"],f)]=(u,v,w,h)
    return lookup,overflow

def paint(lookup):
    W=H=64
    tone=np.full((H,W),np.nan); rid=np.zeros((H,W),int)
    rng=random.Random(42)
    for (bn,f),(u,v,w,h) in lookup.items():
        mat=[m for (n,p,o,s,i,m) in CUBES if n==bn][0]
        salt=rng.randint(0,9999)
        for yy in range(h):
            for xx in range(w):
                px,py=u+xx,v+yy
                if not(0<=px<W and 0<=py<H): continue
                vf=yy/max(h-1,1)
                if mat=="bone":
                    # пористая кость: тёмное основание -> светлое острие + поры
                    t=0.25+0.65*(1-vf)+ (F.fbm(px*0.7,py*0.7,salt)-0.5)*0.25
                    if F.fbm(px*1.3,py*1.3,salt+5)>0.72: t-=0.25
                    rid[py,px]=MAT["bone"]
                elif mat=="stitch":
                    t=0.3+0.4*F.fbm(px*0.8,py*0.8,salt)
                    rid[py,px]=MAT["stitch"]
                else:
                    sw=F.sinew(px,py,salt); mot=F.fbm(px*0.3,py*0.3,salt+9); vn=F.vein(px,py,salt+50)
                    t=0.30+0.34*sw+0.14*(1-vf)+(mot-0.5)*0.16
                    if vn>0.55: t-=0.22*vn
                    rid[py,px]=MAT["flayed"]
                tone[py,px]=max(0,min(1,t))
    tex=F.flesh_tex(tone,rid,W,H,names=NAMES)
    tp=tex.load()
    # хирургические стежки поверх кожи: тёмные швы с поперечными скобами
    for (bn,f),(u,v,w,h) in lookup.items():
        mat=[m for (n,p,o,s,i,m) in CUBES if n==bn][0]
        if mat!="flayed" or w<4 or h<4: continue
        r2=random.Random(hash(bn)%9999)
        for _ in range(max(1,w//5)):
            sy=v+r2.randint(1,h-2)
            for xx in range(u+1,u+w-1):
                if 0<=xx<W and 0<=sy<H: tp[xx,sy]=(24,14,12,255)
                if (xx-u)%3==0 and 0<=xx<W:
                    for dy in (-1,1):
                        if 0<=sy+dy<H: tp[xx,sy+dy]=(40,26,20,255)
        # рваные края лоскутов
        for xx in range(u,u+w):
            for yy in (v,v+h-1):
                if 0<=xx<W and 0<=yy<H and r2.random()<0.4: tp[xx,yy]=(30,12,20,255)
    # Нервные узлы — циан (Директор: синапсы/нервы ВСЕГДА #00FFFF, не оранжевые).
    # Кончики затылочных нервных пучков + синаптические узлы груди (совпадают с emissive).
    def nerve_node(bn,f,fx,fy):
        if (bn,f) not in lookup: return
        u,v,w,h=lookup[(bn,f)]
        cx=u+int(fx*w); cy=v+int(fy*h)
        if 0<=cx<W and 0<=cy<H: tp[cx,cy]=NERVE+(255,)
    nerve_node("crown_tendrils_1","south",0.5,0.15)
    nerve_node("crown_tendrils_2","south",0.5,0.15)
    nerve_node("crown_tendrils_3","south",0.5,0.15)
    nerve_node("flesh_cuirass","north",0.3,0.35)
    nerve_node("flesh_cuirass","north",0.7,0.5)
    nerve_node("flesh_cuirass","north",0.5,0.7)
    return tex

def emissive(lookup):
    e=F.new_glow(64,64); ep=e.load()
    def put(bn,f,fx,fy,n=1,col=NERVE):
        if (bn,f) not in lookup: return
        u,v,w,h=lookup[(bn,f)]
        cx=u+int(fx*w); cy=v+int(fy*h)
        for dy in range(n):
            for dx in range(n):
                if 0<=cx+dx<64 and 0<=cy+dy<64: ep[cx+dx,cy+dy]=col+(255,)
    # глазницы маски (под прорезями) — ГЛАЗА, Р-3 (единственное не-нервное свечение)
    put("flayed_mask","north",0.3,0.45,2,col=GLOW); put("flayed_mask","north",0.65,0.45,2,col=GLOW)
    # НЕРВЫ — ЦИАН: межпозвоночные диски внешнего позвоночника (south/back)
    put("spine_1","south",0.5,0.9,1); put("spine_2","south",0.5,0.9,1); put("spine_3","south",0.5,0.9,1)
    # НЕРВЫ — ЦИАН: синаптические узлы стяжки швов на груди (north)
    put("flesh_cuirass","north",0.3,0.35,1); put("flesh_cuirass","north",0.7,0.5,1); put("flesh_cuirass","north",0.5,0.7,1)
    # НЕРВЫ — ЦИАН: кончики обнажённых нервных пучков на затылке
    put("crown_tendrils_1","south",0.5,0.15,1); put("crown_tendrils_2","south",0.5,0.15,1); put("crown_tendrils_3","south",0.5,0.15,1)
    return e

def main():
    doc=build_geo()
    lookup,overflow=allocate_uv(doc)
    tex=paint(lookup); e=emissive(lookup)
    (ART/"models/flesh_armor.geo.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2))
    tex.save(ART/"textures/flesh_armor.png"); e.save(ART/"textures/flesh_armor_e.png")
    ncube=sum(len(b.get("cubes",[])) for b in doc["minecraft:geometry"][0]["bones"])
    from collections import Counter
    cnt=Counter(p[:3] for p in tex.get_flattened_data() if p[3]>0)
    top=cnt.most_common(1)[0]; share=top[1]/sum(cnt.values())
    gpx=sum(1 for p in e.get_flattened_data() if p[3]>0)
    gcols={p[:3] for p in e.get_flattened_data() if p[3]>0}
    print(f"flesh_armor: cubes={ncube} UVoverflow={overflow} colors={len(cnt)} top_share={share:.1%} glow_px={gpx} glow_cols={gcols}")
    return dict(cubes=ncube,overflow=overflow,colors=len(cnt),share=share,glow_px=gpx,lookup=lookup)

if __name__=="__main__":
    main()
