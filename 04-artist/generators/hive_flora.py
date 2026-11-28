#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Флора Улья — 3 статичных блока (без анимаций), циан-свечение синапсов/узлов.
  spore_sprout   (Споровый Росток): изогнутый стебель + кубок-венчик + споровая сердцевина.
  pustule_cluster (Скопление Пустул): колония гнойно-споровых мешочков на подложке.
  nerve_moss     (Нервный Мох): ковёр мышечной паутины с нервными корешками (cutout).
Канон: 1.12.0 per-face UV, тексель 1:1, палитра Carnis Flesh Ramp, ЦИАН (0,255,255) по директиве.
Выход: models/<n>.geo.json, textures/<n>.png + _glowmask.png + _e.png, previews, ZIP.
"""
import json, math, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hive_art_lib as L
import flesh_palette as F
import geo_render as gr

W = H = 32

# cube spec: (name, origin, size, rot, inflate, mat, tag)
SPORE = [
    ("stem_base",   [-2,0.02,-2],   [4,3,4],   [0,0,0],    0.0,  "stem", ""),
    ("stem_mid",    [-1.5,3,-1.5],  [3,5,3],   [8,0,4],    0.03, "stem", ""),
    ("cup_core",    [-3,8,-3],      [6,3,6],   [-6,0,-3],  0.03, "cup",  ""),
    ("spore_cluster",[-1.5,9.4,-1.5],[3,3,3],  [0,0,0],    0.04, "spore","spore_top"),
    ("petal_n",     [-3,10,-4.6],   [6,2,1.6], [-28,0,0],  0.03, "petal",""),
    ("petal_s",     [-3,10,3.0],    [6,2,1.6], [28,0,0],   0.03, "petal",""),
    ("petal_w",     [-4.6,10,-3],   [1.6,2,6], [0,0,28],   0.03, "petal",""),
    ("petal_e",     [3.0,10,-3],    [1.6,2,6], [0,0,-28],  0.03, "petal",""),
]
PUSTULE = [
    ("flesh_base",   [-6,0.02,-6],  [12,1,12], [0,0,0],    0.0,  "base", ""),
    ("pustule_alpha",[-2.5,1,-2.5], [5,6,5],   [0,0,0],    0.03, "pustule","pustule_top"),
    ("pustule_beta", [2.2,1,1.0],   [4,4,4],   [0,0,0],    0.03, "pustule","pustule_top"),
    ("pustule_gamma",[-4.2,1,2.0],  [3,3,3],   [0,0,0],    0.03, "pustule",""),
    ("node_small_1", [3.0,1,-3.2],  [2,2,2],   [0,0,0],    0.03, "node", ""),
    ("node_small_2", [-1.0,1,4.0],  [2,2,2],   [0,0,0],    0.03, "node", ""),
    ("vein_ridge",   [-1.0,1.4,0.0],[5,1.6,2], [0,32,0],   0.04, "vein", ""),
]
MOSS = [
    ("carpet_substrate",   [-8,0.01,-8], [16,1,16],[0,0,0],   0.0,  "carpet",""),
    ("nerve_strand_primary",[-7,1.02,-1],[14,1,2], [0,20,0],  0.03, "strand",""),
    ("nerve_strand_secondary",[1,1.02,-3],[2,1,6], [0,-15,0], 0.03, "strand",""),
    ("sensory_bud_1",      [-4,1,-4],    [2,2,2],  [0,0,0],   0.04, "bud","bud_tip"),
    ("sensory_bud_2",      [3,1,2],      [2,3,2],  [0,0,0],   0.04, "bud","bud_tip"),
    ("micro_sprout",       [0,1,5],      [1,2,1],  [0,0,0],   0.04, "bud","bud_tip"),
]

def build_cubes(spec):
    cubes=[]; bones=[dict(name="root", pivot=[0,0,0])]
    for k,(name,o,s,rot,inf,mat,tag) in enumerate(spec):
        # уникальный джиттер ломает случайные компланарности Д5 (кроме Y основания)
        ox=round(o[0]+k*0.0073,4); oz=round(o[2]+k*0.0081,4); oy=round(o[1]+(k*0.0047 if o[1]>0.5 else 0),4)
        piv=[ox+s[0]/2, oy, oz+s[2]/2]
        bones.append(dict(name=name, parent="root", pivot=piv, rotation=rot if any(rot) else None))
        cubes.append(dict(bone=name, origin=[ox,oy,oz], size=list(s), inflate=inf, mat=mat, tag=tag, idx=k))
    return bones, cubes

RAMP={"stem":0,"cup":0,"petal":0,"spore":3,"base":0,"pustule":3,"node":0,
      "vein":3,"carpet":0,"strand":3,"bud":0}  # индексы в F.RAMP_NAMES (flesh/blood)

def paint(cubes, uvmap, total_h, carpet_cut=False):
    tone=np.full((H,W), np.nan); alpha=np.ones((H,W), bool)
    rampid=np.zeros((H,W), int)
    glow=L.new_glow(W,H); gp=glow.load()
    for c in cubes:
        mat=c["mat"]; tag=c["tag"]; rid=RAMP.get(mat,0)
        for f in gr.FACES:
            u,v,w,h=uvmap[(c["idx"],f)]
            for yy in range(h):
                for xx in range(w):
                    px,py=u+xx,v+yy
                    if not(0<=px<W and 0<=py<H): continue
                    hf=(yy/max(h-1,1))
                    sw=F.sinew(px,py,c["idx"])           # сухожильные тяжи
                    vn=F.vein(px,py,c["idx"]+50)         # ветвящиеся вены
                    mot=F.fbm(px*0.2,py*0.2,c["idx"]+9)  # органическая моттлинг
                    if mat=="stem":
                        t=0.16+0.24*sw+0.10*hf+(mot-0.5)*0.10
                    elif mat=="cup":
                        t=0.38+0.18*sw+(mot-0.5)*0.10
                    elif mat=="petal":
                        edge=min(xx,w-1-xx,yy,h-1-yy)/max(min(w,h)/2,1)
                        t=0.46+0.26*(1-edge)+0.10*sw     # светлая мясистая кайма
                    elif mat=="spore":
                        t=0.60+0.16*sw+(mot-0.5)*0.08
                    elif mat=="base":
                        t=0.10+0.12*sw+(mot-0.5)*0.10
                    elif mat=="pustule":
                        if f=="up": t=0.84+(mot-0.5)*0.06          # влажный бледный верх
                        elif f=="down": t=0.16
                        else: t=0.24+0.56*hf+0.10*sw+(mot-0.5)*0.08 # бордо→лосось
                    elif mat=="node":
                        t=0.32+0.14*hf+0.10*sw
                    elif mat=="vein":
                        t=0.30+0.18*sw+(mot-0.5)*0.08
                    elif mat=="carpet":
                        t=0.13+0.18*F.sinew(px,py,c["idx"],freq=0.7)+(mot-0.5)*0.12
                        if f in ("up","down") and carpet_cut:
                            dx=xx-(w-1)/2; dy=yy-(h-1)/2
                            r=max(abs(dx),abs(dy))/(w/2)
                            border=0.66+0.26*L.hash_noise(xx//2,yy//2,77)+0.06*math.sin(2.1*xx+1.7*yy)
                            if r>border: alpha[py,px]=False
                    elif mat=="strand":
                        t=0.28+0.18*sw+(mot-0.5)*0.08
                    elif mat=="bud":
                        t=0.40+0.18*hf+0.10*sw
                    else:
                        t=0.3+(mot-0.5)*0.1
                    if vn>0.55: t-=0.20*vn               # тёмные вены поверх
                    tone[py,px]=max(0.0,min(1.0,t)); rampid[py,px]=rid
                    # ЦИАН-свечение tagged граней (нервные узлы/синапсы)
                    if tag=="spore_top" and f=="up":
                        gp[px,py]=L.GLOW+(255,)
                    elif tag=="pustule_top" and f=="up":
                        gp[px,py]=L.GLOW+(255,)
                    elif tag=="bud_tip" and (f=="up" or (f in("north","south","east","west") and yy<max(1,h*0.4))):
                        gp[px,py]=L.GLOW+(255,)
    tex=F.flesh_tex(tone,rampid,W,H,alpha=alpha)
    return tex,glow

def gen(name, spec, carpet_cut=False):
    bones,cubes=build_cubes(spec)
    ground=[(c["idx"],"down") for c in cubes if c["origin"][1]<0.5]
    uvmap,used,overflow,over=L.pack_uv_for(cubes,W,H,ground=ground)
    geo=L.make_geo(f"geometry.carnis.{name}",bones,cubes,uvmap,W,H,vb_w=2,vb_h=2,vb_off=(0,0.5,0))
    geo_path=L.write_geo(geo,name)
    total_h=max(c["origin"][1]+c["size"][1] for c in cubes)
    tex,glow=paint(cubes,uvmap,total_h,carpet_cut)
    L.attach_uv(cubes,uvmap)
    L.save_tex(tex,glow,name)
    ok,vis,dead=L.report_gate(name,geo_path,tex,glow,used,W*H,overflow,over)
    # превью: облёт + настоящий зум ядра (подмножество кубов → авто-фит укрупняет)
    b2,c2,_=gr.load_geo(str(geo_path))
    core_bones={"spore_sprout":{"cup_core","spore_cluster","petal_n","petal_s","petal_w","petal_e"},
                "pustule_cluster":{"pustule_alpha","pustule_beta","pustule_gamma","vein_ridge"},
                "nerve_moss":{"sensory_bud_1","sensory_bud_2","micro_sprout","nerve_strand_primary","nerve_strand_secondary"}}[name]
    zc=[c for c in c2 if c["bone"] in core_bones] or c2
    zoom=(b2,zc,"core zoom",40.0)
    L.turntable(b2,c2,tex,glow,L.ART/f"previews/{name}_preview.png",
                f"{name} | Block/Flora | {len(cubes)} cubes | D5=0/0 | Carnis Flesh Ramp | synapse glow CYAN #00FFFF",zoom=zoom,S=220)
    return ok, geo_path, len(cubes)

def main():
    results={}
    for name,spec,cut in (("spore_sprout",SPORE,False),("pustule_cluster",PUSTULE,False),("nerve_moss",MOSS,True)):
        ok,gp,n=gen(name,spec,cut); results[name]=(ok,n)
    # пакет сдачи
    deliver=L.ART/"deliverables"; deliver.mkdir(parents=True,exist_ok=True)
    zpath=deliver/"Carnis_3.9.3_hive_flora.zip"
    base="src/main/resources/assets/carnis/"
    with zipfile.ZipFile(zpath,"w",zipfile.ZIP_DEFLATED) as z:
        for name in results:
            z.write(L.ART/f"models/{name}.geo.json", base+f"geo/block/{name}.geo.json")
            z.write(L.ART/f"textures/{name}.png", base+f"textures/block/{name}.png")
            z.write(L.ART/f"textures/{name}_glowmask.png", base+f"textures/block/{name}_glowmask.png")
        z.writestr("MANIFEST.txt","hive flora: spore_sprout/pustule_cluster/nerve_moss | static | Carnis Flesh Ramp | synapse glow CYAN #00FFFF (Director override)\n")
    print("\nПакет:",zpath)
    print("ИТОГИ:",{k:('OK' if v[0] else 'FAIL',v[1]) for k,v in results.items()})
    return 0 if all(v[0] for v in results.values()) else 2

if __name__=="__main__":
    sys.exit(main())
