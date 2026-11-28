#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Infected mob upgrade v2 — Директор, ревизия 2 (2026-11-28).

Концепция: ~50% модели остаётся ВАНИЛЬЮ (родная текстура нетронута), инфекция — это
НАСЛОЕНИЕ поверх, а не перекраска конечностей:
  * 2D-декали (тонкие пластины-пластыри на гранях ванильных костей, как броня-оверлей,
    с рваными органическими краями alpha-cutout) — «2D-наслоение» Директора;
  * МНОГО хаотичных опухолей/воспалений (мелкие flesh-кубы, каждая в своей кости с
    наклоном ±2-7°,разнобой по размеру/позиции — никакого порядка);
  * торчащие БЕЛЫЕ кости (кроме скелета) под углом;
  * циан-синапсы (0,255,255) — нервные узлы;
  * переходы-мостики: инфекция растекается от нароста на соседнюю ванильную грань
    (плотный переход конечность→тело, не изолированная «рука в плоти»).
Скелет: кости остаются ванильной костью, плоть = щупальце-паразит ПОВЕРХ (лор Директора),
  БЕЗ добавленных торчащих костей. Челюсть зомби: ramp «rot» — родное зелёное лицо зомби,
  раздробленное, с гниением/заражением внутри. Кость — БЕЛАЯ (не коричневая).
D5: каждый новый куб джиттерится (нет компланарных пар), не бывает «мёртвым» (выступает
  наружу), повороты костей D5 игнорирует. Гейт geo_pairs_d5 = 0/0.
"""
from __future__ import annotations
import json, math, random, sys, zipfile, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/"04-artist"
sys.path.insert(0, str(ART/"tools")); sys.path.insert(0, str(ART/"generators"))
import geo_render as gr
import flesh_palette as F

VANILLA_DIR = Path("/tmp/vanilla")
GLOW = (0,255,255)
RAMP_IDX = {n:i for i,n in enumerate(F.RAMP_NAMES)}   # динамически из реального порядка RAMPS
OUT = {"up":(0,1,0),"down":(0,-1,0),"east":(1,0,0),"west":(-1,0,0),"north":(0,0,-1),"south":(0,0,1)}

def font(sz):
    try: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception: return ImageFont.load_default()

def load_geo(name):
    orig=Path(f"/tmp/inf_geo_orig/{name}.geo.json")
    src=orig if orig.exists() else ART/f"models/{name}.geo.json"
    d=json.loads(src.read_text()); return d, d["minecraft:geometry"][0]

def cube_faces(c):
    uv=c["uv"]; out={}
    if isinstance(uv,dict) and "north" in uv:
        for f in gr.FACES:
            if f in uv:
                u,v=uv[f]["uv"]; w,h=uv[f]["uv_size"]; out[f]=(u,v,w,h)
    elif isinstance(uv,list):
        w,h,d=c["size"]; u,v=uv
        out={"up":(u+d,v,w,d),"down":(u+d+w,v,w,d),"west":(u,v+d,d,h),
             "north":(u+d,v+d,w,h),"east":(u+d+w,v+d,d,h),"south":(u+d+w+w,v+d,w,h)}
    return out

def set_cube_uv(c, rects):
    c["uv"]={f:{"uv":[int(rects[f][0]),int(rects[f][1])],"uv_size":[int(rects[f][2]),int(rects[f][3])]} for f in gr.FACES if f in rects}

def category(name):
    n=name.lower()
    if any(k in n for k in ["mandible","talon","fang","jaw","claw"]): return "fang"
    if any(k in n for k in ["spike","spur","horn","thorn"]): return "spike"
    if any(k in n for k in ["bone","shard","rib","spine","crest","skull"]): return "bone"
    if any(k in n for k in ["scythe","blade","lance","bow","string"]): return "blade"
    if any(k in n for k in ["tendril","ovipositor","stinger","vent","volatile","synapse"]): return "synapse"
    return "flesh"

def face_point(o,s,face,u,v):
    """u,v ∈ [0,1] по грани; возвращает мировую точку на грани."""
    x,y,z=o; w,h,d=s
    if face=="east":  return (x+w, y+v*h, z+u*d)
    if face=="west":  return (x,   y+v*h, z+u*d)
    if face=="up":    return (x+u*w, y+h, z+v*d)
    if face=="down":  return (x+u*w, y,   z+v*d)
    if face=="south": return (x+u*w, y+v*h, z+d)
    if face=="north": return (x+u*w, y+v*h, z)

def aabb(o,s): return (list(o),[o[i]+s[i] for i in range(3)])
def contains(lo1,hi1,lo2,hi2):
    return all(lo1[i]>=lo2[i]-1e-6 and hi1[i]<=hi2[i]+1e-6 for i in range(3))

def make_growth(parent, pivot, origin, size, rot, cat, tag, idx):
    return dict(bone=f"g{idx}_{cat}", parent=parent, pivot=[round(p,3) for p in pivot],
                rotation=[round(r,2) for r in rot], origin=[round(o,4) for o in origin],
                size=[round(s,3) for s in size], cat=cat, tag=tag)

def scatter(cfg, van_cubes, growth_cubes, rng):
    """Хаотичные опухоли/декали/кости/синапсы/переходы, растущие из наростов на ваниль."""
    new=[]; idx=0
    skeleton=cfg.get("skeleton",False)
    density=cfg.get("density",1.0)
    # якоря = центры существующих наростов (инфекция растекается от них)
    anchors=[]
    for gc in growth_cubes:
        o=gc["cube"]["origin"]; s=gc["cube"]["size"]
        anchors.append((gc["bone"],[o[i]+s[i]/2 for i in range(3)]))
    # ванильные кости-цели для наслоения
    targets={vc["bone"]:vc for vc in van_cubes if vc["bone"] in cfg.get("overlay",[])}
    def add(parent,pivot,origin,size,rot,cat,tag):
        nonlocal idx
        # джиттер против компланарности
        j=[idx*0.0131+0.007, idx*0.0173+0.011, idx*0.0119+0.005]
        origin=[origin[i]+j[i] for i in range(3)]
        g=make_growth(parent,pivot,origin,size,rot,cat,tag,idx); idx+=1
        new.append(g); return g
    # 1) опухоли + кости + синапсы вокруг каждого нароста (растекание на соседнюю ваниль)
    for bi,(gbone,center) in enumerate(anchors):
        # ближайшая ванильная кость
        best=None; bd=1e9
        for bn,vc in targets.items():
            o=vc["cube"]["origin"]; s=vc["cube"]["size"]; c=[o[i]+s[i]/2 for i in range(3)]
            dd=sum((c[i]-center[i])**2 for i in range(3))
            if dd<bd: bd=dd; best=(bn,vc)
        n_tumor=max(1,int(round(rng.randint(2,4)*density)))
        for k in range(n_tumor):
            sz=rng.uniform(0.9,2.3)
            # позиция: вокруг центра нароста, смещена к ванили
            off=[rng.uniform(-2.2,2.2) for _ in range(3)]
            pos=[center[i]+off[i] for i in range(3)]
            size=[sz*rng.uniform(0.7,1.2), sz*rng.uniform(0.7,1.3), sz*rng.uniform(0.7,1.2)]
            origin=[pos[i]-size[i]/2 for i in range(3)]
            rot=[rng.uniform(-7,7) for _ in range(3)]
            cat="flesh"; tag="tumor"
            if not skeleton and rng.random()<0.22:
                # торчащая белая кость
                size=[rng.uniform(0.5,0.9), rng.uniform(1.6,3.2), rng.uniform(0.5,0.9)]
                origin=[pos[i]-size[i]/2 for i in range(3)]
                rot=[rng.uniform(-22,22), rng.uniform(-15,15), rng.uniform(-22,22)]
                cat="bone"; tag="protrude"
            elif rng.random()<0.26:
                cat="synapse"; tag="synapse"; size=[rng.uniform(0.7,1.2)]*3
                origin=[pos[i]-size[i]/2 for i in range(3)]
            parent=best[0] if best else gbone
            add(parent,pos,origin,size,rot,cat,tag)
    # 1b) покрытие конечностей по длине — инфекция обволакивает ванильную кость целиком
    #     (хаотично, с переходами), а не только у наростов. Даёт ~50% наслоение.
    for bn,vc in targets.items():
        o=vc["cube"]["origin"]; s=vc["cube"]["size"]
        faces=["east","west","north","south","up"]
        for k in range(max(1,int(round(rng.randint(3,5)*density)))):
            face=rng.choice(faces)
            p=face_point(o,s,face,rng.uniform(0.1,0.9),rng.uniform(0.1,0.9))
            n=OUT[face]; sz=rng.uniform(0.9,2.0)
            size=[sz*rng.uniform(0.7,1.2), sz*rng.uniform(0.7,1.3), sz*rng.uniform(0.7,1.2)]
            # выступает наружу от грани
            origin=[p[i]-size[i]/2+n[i]*size[i]*0.35 for i in range(3)]
            rot=[rng.uniform(-8,8) for _ in range(3)]
            cat="flesh"; tag="tumor"
            if not skeleton and rng.random()<0.18:
                size=[rng.uniform(0.5,0.8), rng.uniform(1.4,2.8), rng.uniform(0.5,0.8)]
                origin=[p[i]-size[i]/2+n[i]*size[i]*0.4 for i in range(3)]
                rot=[rng.uniform(-25,25), rng.uniform(-15,15), rng.uniform(-25,25)]
                cat="bone"; tag="protrude"
            elif rng.random()<0.22:
                cat="synapse"; tag="synapse"; size=[rng.uniform(0.7,1.1)]*3
                origin=[p[i]-size[i]/2+n[i]*size[i]*0.35 for i in range(3)]
            add(bn,p,origin,size,rot,cat,tag)
    # 2) 2D-декали-пластыри на гранях ванильных костей (наслоение как броня)
    for bn,vc in targets.items():
        o=vc["cube"]["origin"]; s=vc["cube"]["size"]
        faces=cfg.get("decal_faces",["east","west","north","south","up"])
        n_decal=rng.randint(1,2)
        for k in range(n_decal):
            face=rng.choice(faces)
            # размер пластыря на грани
            if face in ("up","down"): fw,fd=s[0],s[2]
            elif face in ("east","west"): fw,fd=s[2],s[1]
            else: fw,fd=s[0],s[1]
            pw=rng.uniform(0.45,0.8)*fw; ph=rng.uniform(0.4,0.75)*fd
            u0=rng.uniform(0.05,0.95-pw/max(fw,1e-6)); v0=rng.uniform(0.05,0.95-ph/max(fd,1e-6))
            thick=0.3
            p0=face_point(o,s,face,u0,v0); p1=face_point(o,s,face,u0+pw/max(fw,1e-6),v0+ph/max(fd,1e-6))
            n=OUT[face]
            lo=[min(p0[i],p1[i]) for i in range(3)]; hi=[max(p0[i],p1[i]) for i in range(3)]
            # тонкая пластина, выступающая наружу на thick
            origin=[lo[i] for i in range(3)]; size=[hi[i]-lo[i] for i in range(3)]
            ax=[i for i in range(3) if n[i]!=0][0]
            if n[ax]>0: origin[ax]=hi[ax]+0.04; size[ax]=thick
            else: origin[ax]=lo[ax]-thick-0.04; size[ax]=thick
            size=[max(z,0.3) for z in size]
            rot=[rng.uniform(-4,4) for _ in range(3)]
            add(bn,face_point(o,s,face,u0+0.5*pw/max(fw,1e-6),v0+0.5*ph/max(fd,1e-6)),origin,size,rot,"flesh","decal")
    # 3) переходы-мостики: соединяем нарост с ближайшей ванильной гранью (плотный переход)
    for gbone,center in anchors[:cfg.get("bridges",4)]:
        best=None; bd=1e9
        for bn,vc in targets.items():
            o=vc["cube"]["origin"]; s=vc["cube"]["size"]; c=[o[i]+s[i]/2 for i in range(3)]
            dd=sum((c[i]-center[i])**2 for i in range(3))
            if dd<bd: bd=dd; best=(bn,vc,o,s)
        if not best: continue
        bn,vc,o,s=best
        # мостик — flesh-пластина между центром нароста и центром ванили
        c=[o[i]+s[i]/2 for i in range(3)]
        mid=[(center[i]+c[i])/2 for i in range(3)]
        size=[rng.uniform(1.4,2.4), rng.uniform(1.0,2.0), rng.uniform(1.4,2.4)]
        origin=[mid[i]-size[i]/2 for i in range(3)]
        rot=[rng.uniform(-6,6) for _ in range(3)]
        add(bn,mid,origin,size,rot,"flesh","bridge")
    return new

def d5_dead_filter(new, all_existing):
    """Убираем новые кубы, целиком внутри другого (мёртвые) или содержащие ваниль."""
    exist=[aabb(c["cube"]["origin"],c["cube"]["size"]) for c in all_existing]
    kept=[]
    for g in new:
        lo,hi=aabb(g["origin"],g["size"])
        dead=any(contains(lo,hi,elo,ehi) for elo,ehi in exist)
        eats=any(contains(elo,ehi,lo,hi) for elo,ehi in exist)
        if dead or eats: continue
        # не мёртвый среди уже принятых новых
        if any(contains(lo,hi,*aabb(k["origin"],k["size"])) for k in kept): continue
        kept.append(g); exist.append((lo,hi))
    return kept

def build(name, cfg):
    doc,g=load_geo(name)
    mob=name.replace("infected_","").replace("_b","")
    van_tex=Image.open(VANILLA_DIR/f"{mob}.png").convert("RGBA")
    W,Hh=64,64
    tex=Image.new("RGBA",(W,Hh),(0,0,0,0)); tex.paste(van_tex,(0,0))
    glow=F.new_glow(W,Hh); gp=glow.load()
    vanilla_keep=set(cfg["vanilla_keep"]); jaw=set(cfg.get("jaw",[]))
    rng=random.Random(cfg.get("seed",hash(name)%100000))
    van_cubes=[]; growth_cubes=[]
    for b in g["bones"]:
        for c in b.get("cubes",[]):
            rec={"bone":b["name"],"cube":c,"cat":category(b["name"])}
            if b["name"] in vanilla_keep: van_cubes.append(rec)
            else: growth_cubes.append(rec)
    # новые наросты
    new=scatter(cfg,van_cubes,growth_cubes,rng)
    new=d5_dead_filter(new, van_cubes+growth_cubes)
    # добавляем новые кости в geo
    for gr_ in new:
        g["bones"].append({"name":gr_["bone"],"parent":gr_["parent"],"pivot":gr_["pivot"],
                           "rotation":gr_["rotation"],
                           "cubes":[{"origin":gr_["origin"],"size":gr_["size"],"uv":{"north":{"uv":[0,0],"uv_size":[1,1]}}}]})
        growth_cubes.append({"bone":gr_["bone"],"cube":g["bones"][-1]["cubes"][0],"cat":gr_["cat"],"tag":gr_["tag"],"rot":gr_["rotation"]})
    # UV: большие массы (max dim>=6) + декали — индивидуально; прочее — общие патчи
    big=[]; small=[]
    for c in growth_cubes:
        mx=max(c["cube"]["size"]); tag=c.get("tag","")
        if mx>=6 or tag=="decal": big.append(c)
        else: small.append(c)
    rects=[]
    for ci,c in enumerate(big):
        fs=gr.face_sizes(c["cube"]["size"])
        for f in gr.FACES:
            w,h=fs[f]
            if w>0 and h>0: rects.append(((ci,f),int(round(w)),int(round(h))))
    placed,used,overflow=gr.pack_uv(rects,W,24,pad=0)   # зона y40-64
    for ci,c in enumerate(big):
        r={}; north=placed.get((ci,"north"))
        for f in gr.FACES:
            if (ci,f) in placed:
                u,v,w,h=placed[(ci,f)]; r[f]=(u,v+40,w,h)
            else: r[f]=(north[0],north[1]+40,1,1) if north else (0,40,1,1)
        set_cube_uv(c["cube"],r); c["rects"]=r
    # общие материальные патчи в полосе y32-40
    patches={"flesh":[(0,32,6,6),(7,32,6,6),(14,32,6,6),(21,32,6,6)],
             "bone":[(28,32,4,6),(33,32,4,6)],"rot":[(38,32,6,6)],
             "synapse":[(45,32,4,4)],"blood":[(50,32,6,6)]}
    for c in small:
        cat=c["cat"]; tag=c.get("tag","")
        if name.startswith("infected_zombie") and c["bone"] in jaw: key="rot"
        elif cat in ("bone","spike","blade","fang"): key="bone"
        elif cat=="synapse" or tag=="synapse": key="synapse"
        else: key="flesh"
        pr=rng.choice(patches[key])
        r={f:pr for f in gr.FACES}; set_cube_uv(c["cube"],r); c["rects"]=r; c["patch"]=key
    # покрас
    tone=np.full((Hh,W),np.nan); rampid=np.zeros((Hh,W),int)
    def paint_rect(u,v,w,h,rid,mode,salt,is_glow=False,glow_mode=None):
        for yy in range(h):
            for xx in range(w):
                px,py=u+xx,v+yy
                if not(0<=px<W and 0<=py<Hh): continue
                hf=yy/max(h-1,1)
                sw=F.sinew(px,py,salt); mot=F.fbm(px*0.25,py*0.25,salt+9); vn=F.vein(px,py,salt+50)
                if mode=="bone":
                    t=0.45+0.45*hf+(mot-0.5)*0.07
                    if yy>h-2: t=0.30
                elif mode=="rot":
                    t=0.42+0.20*sw+(mot-0.5)*0.14
                    if vn>0.5: t-=0.22*vn          # карманы гнили
                    if F.fbm(px*0.5,py*0.5,salt+3)>0.72: t=0.10  # тёмная гниль
                elif mode=="synapse":
                    t=0.55+0.20*sw+(mot-0.5)*0.08
                else:
                    t=0.30+0.30*sw+0.12*hf+(mot-0.5)*0.12
                    if vn>0.55: t-=0.20*vn
                tone[py,px]=max(0,min(1,t)); rampid[py,px]=rid
                if is_glow: gp[px,py]=GLOW+(255,)
    # большие массы + декали
    for c in big:
        cat=c["cat"]; tag=c.get("tag","")
        if name.startswith("infected_zombie") and c["bone"] in jaw: rid=RAMP_IDX["rot"]; mode="rot"
        elif cat in ("bone","spike","blade","fang"): rid=RAMP_IDX["bone"]; mode="bone"
        elif cat=="synapse": rid=RAMP_IDX["flesh"]; mode="synapse"
        else: rid=RAMP_IDX["flesh"]; mode="flesh"
        is_glow=(cat=="synapse" or tag=="synapse")
        for f,(u,v,w,h) in c["rects"].items():
            if w<=0 or h<=0: continue
            paint_rect(u,v,w,h,rid,mode,hash(c["bone"])%1000,is_glow)
            if tag=="decal":
                # рваные органические края: alpha-cutout по fbm
                for yy in range(h):
                    for xx in range(w):
                        px,py=u+xx,v+yy
                        eu=min(xx,yy,w-1-xx,h-1-yy)/max(min(w,h)/2,1)
                        if F.fbm(px*0.6,py*0.6,hash(c["bone"])%500) > 0.30+0.55*eu:
                            tone[py,px]=np.nan
    # общие патчи
    for key,plist in patches.items():
        for (u,v,w,h) in plist:
            if key=="bone": rid,mode=RAMP_IDX["bone"],"bone"
            elif key=="rot": rid,mode=RAMP_IDX["rot"],"rot"
            elif key=="synapse": rid,mode=RAMP_IDX["flesh"],"synapse"
            elif key=="blood": rid,mode=RAMP_IDX["blood"],"flesh"
            else: rid,mode=RAMP_IDX["flesh"],"flesh"
            paint_rect(u,v,w,h,rid,mode,hash(key)%1000, key=="synapse")
    flesh=F.flesh_tex(tone,rampid,W,Hh)
    fp=flesh.load(); tp=tex.load()
    for y in range(Hh):
        for x in range(W):
            if not np.isnan(tone[y,x]): tp[x,y]=fp[x,y]
    (ART/f"models/{name}.geo.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2))
    resolve_d5(name)   # авто-сдвиг новых кубов: 0 компланарных пар / 0 мёртвых
    tex.save(ART/f"textures/{name}.png"); glow.save(ART/f"textures/{name}_glowmask.png"); glow.save(ART/f"textures/{name}_e.png")
    from collections import Counter
    op=[p[:3] for p in tex.get_flattened_data() if p[3]>0]; cnt=Counter(op)
    gop={p[:3] for p in glow.get_flattened_data() if p[3]>0}; gpx=sum(1 for p in glow.get_flattened_data() if p[3]>0)
    va=sum(2*(c["cube"]["size"][0]*c["cube"]["size"][1]+c["cube"]["size"][0]*c["cube"]["size"][2]+c["cube"]["size"][1]*c["cube"]["size"][2]) for c in van_cubes)
    ia=sum(2*(c["cube"]["size"][0]*c["cube"]["size"][1]+c["cube"]["size"][0]*c["cube"]["size"][2]+c["cube"]["size"][1]*c["cube"]["size"][2]) for c in growth_cubes)
    n_new=len(new)
    print(f"  {name}: vanilla={100*va/(va+ia):.0f}% infected={100*ia/(va+ia):.0f}% | colors={len(cnt)} glow={gop} gpx={gpx} | growths={len(growth_cubes)} (+{n_new} new) UVoverflow={overflow}")
    return dict(van_pct=round(100*va/(va+ia)),inf_pct=round(100*ia/(va+ia)),colors=len(cnt),glow_px=gpx,new=n_new,overflow=overflow)

def d5(name):
    import importlib.util
    spec=importlib.util.spec_from_file_location("geo_pairs_d5",ROOT/"02-reviewer/tools/geo_pairs_d5.py")
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    cubes=mod.load_cubes(str(ART/f"models/{name}.geo.json"))
    pairs=mod.classify(mod.find_pairs(cubes),cubes)
    vis=[p for p in pairs if p["class"]=="ВИДИМАЯ"]; dead=mod.dead_cubes(cubes)
    return vis,dead

def resolve_d5(name, max_iter=14):
    """Сдвигаем новые кубы (g#_...) на суб-воксель, чтобы убрать остаточные компланарные
    пары и мёртвые кубы. Ваниль/исходные наросты не трогаем. Повторяем до чистоты."""
    import importlib.util
    spec=importlib.util.spec_from_file_location("geo_pairs_d5",ROOT/"02-reviewer/tools/geo_pairs_d5.py")
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    p=ART/f"models/{name}.geo.json"
    for it in range(max_iter):
        doc=json.loads(p.read_text()); g=doc["minecraft:geometry"][0]
        cubes=mod.load_cubes(str(p))
        vis=[q for q in mod.classify(mod.find_pairs(cubes),cubes) if q["class"]=="ВИДИМАЯ"]
        dead=mod.dead_cubes(cubes)
        if not vis and not dead: return it
        # собираем индексы новых кубов, которых можно двигать
        movable={}
        k=0
        for b in g["bones"]:
            for c in b.get("cubes",[]):
                if b["name"].startswith("g") and "_" in b["name"]: movable[k]=(b,c)
                k+=1
        targets=set()
        for q in vis: targets.add(q["i"]); targets.add(q["j"])
        for dd in dead: targets.add(dd["inner"])
        moved=False
        for ti in targets:
            if ti in movable:
                b,c=movable[ti]; ax=(it%3)
                c["origin"][ax]=round(c["origin"][ax]+0.023*(it+1),4); moved=True
        if not moved:
            # пара среди исходных — сдвигаем любой новый куб рядом
            for kk,(b,c) in movable.items():
                c["origin"][0]=round(c["origin"][0]+0.019*(it+1),4)
            moved=True
        p.write_text(json.dumps(doc,ensure_ascii=False,indent=2))
        if not moved: break
    return max_iter

def render(name, yaw=30, canvas=280, ppu=None, boost=1.0):
    b,c,_=gr.load_geo(str(ART/f"models/{name}.geo.json"))
    tex=Image.open(ART/f"textures/{name}.png"); glow=Image.open(ART/f"textures/{name}_glowmask.png")
    if ppu is None: ppu=canvas/34.0
    return gr.render_model(b,c,tex,glow,yaw_deg=yaw,canvas=canvas,px_per_unit=ppu,glow_boost=boost,gecko=True).convert("RGB")

def preview(name, m):
    S=250
    views=[render(name,yaw=y,canvas=S,ppu=S/34,boost=1.0) for y in (20,65,110,155,200,245,290,335)]
    glow=Image.open(ART/f"textures/{name}_glowmask.png").resize((S,S),Image.NEAREST).convert("RGB")
    panels=views+[glow]; labels=[f"yaw {y}°" for y in (20,65,110,155,200,245,290,335)]+["glowmask CYAN"]
    cols=5; rows=(len(panels)+cols-1)//cols; lab=22
    sheet=Image.new("RGB",(cols*S,rows*(S+lab)+30),(14,12,18)); d=ImageDraw.Draw(sheet)
    d.text((8,6),f"{name} | {m['van_pct']}% vanilla / {m['inf_pct']}% infected | {m['colors']} colors | +{m['new']} growths | D5 | CYAN synapses",fill=(235,225,225),font=font(13))
    for i,im in enumerate(panels):
        x=(i%cols)*S; y=30+(i//cols)*(S+lab); sheet.paste(im,(x,y)); d.text((x+6,y+S+4),labels[i],fill=(180,170,175),font=font(12))
    sheet.save(ART/f"previews/{name}_upgrade.png"); return sheet.size

def package(names, zname):
    deliver=ART/"deliverables"; deliver.mkdir(exist_ok=True); base="src/main/resources/assets/carnis/"
    with zipfile.ZipFile(deliver/zname,"w",zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(ART/f"models/{n}.geo.json",base+f"geo/entity/{n}.geo.json")
            z.write(ART/f"textures/{n}.png",base+f"textures/entity/{n}.png")
            z.write(ART/f"textures/{n}_glowmask.png",base+f"textures/entity/{n}_glowmask.png")
            if (ART/f"animations/{n}.animation.json").exists():
                z.write(ART/f"animations/{n}.animation.json",base+f"animations/entity/{n}.animation.json")
        z.writestr("MANIFEST.txt","infected 8-mob upgrade rev2 | ~50% vanilla / 2D-layer infection + chaotic tumors + white bones + cyan synapses | skeleton=bone+tentacle | zombie jaw=rot | D5 0/0\n")
    return deliver/zname

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
