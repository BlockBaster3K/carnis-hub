#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Infected mob upgrade — 50% vanilla / 50% infected (Carnis Flesh Ramp) + 3D growth upgrade.

Директива Директора (2026-11-28): оставить ~50% ванильной модели нетронутой (оригинальная
ванильная текстура), остальные ~50% сделать заражёнными (плоть/биохоррор, Carnis Flesh Ramp),
доапгрейдить клыки/шипы/кости/синапсы/объёмную плоть. ЦИАН (0,255,255) — нервные узлы/синапсы.
Конвейер: ваниль-копия → ре-UV наростов в свободную зону y32-64 → flesh-ramp → циан-глоу →
3D-апгрейд (новые синапсы/шипы/кости) → D5-гейт → превью → ZIP.
"""
from __future__ import annotations
import json, math, sys, zipfile, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/"04-artist"
sys.path.insert(0, str(ART/"tools")); sys.path.insert(0, str(ART/"generators"))
import geo_render as gr
import flesh_palette as F

VANILLA_DIR = Path("/tmp/vanilla")
GLOW = (0,255,255)

def font(sz):
    try: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception:
        from PIL import ImageFont as IF; return IF.load_default()
from PIL import ImageFont

def load_geo(name):
    # всегда стартуем с оригинала (идемпотентность): бэкап до апгрейда
    orig=Path(f"/tmp/inf_geo_orig/{name}.geo.json")
    src=orig if orig.exists() else ART/f"models/{name}.geo.json"
    d=json.loads(src.read_text())
    return d, d["minecraft:geometry"][0]

def cube_faces(c):
    """per-face UV rects {face:(u,v,w,h)}; поддерживает per-face и box UV."""
    uv=c["uv"]; out={}
    if isinstance(uv,dict) and "north" in uv:
        for f in gr.FACES:
            if f in uv:
                u,v=uv[f]["uv"]; w,h=uv[f]["uv_size"]; out[f]=(u,v,w,h)
    elif isinstance(uv,list):  # box UV [u,v]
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
    if any(k in n for k in ["tendril","ovipositor","stinger","vent","volatile","eye_tendril","synapse"]): return "synapse"
    return "flesh"

# категория → ramp + глоу
CAT_RAMP={"fang":"bone","spike":"bone","bone":"bone","blade":"bone","synapse":"flesh","flesh":"flesh"}
CAT_GLOW={"synapse"}   # циан только на синапсах (+ явно помеченные узлы)

def build(name, cfg):
    """cfg: vanilla_keep(set), infected_body(set), upgrades(list of (bone,origin,size,cat,tag)),
    synapse_extra(set of bone names to force-glow)."""
    doc,g=load_geo(name)
    mob=name.replace("infected_","").replace("_b","")
    van_tex=Image.open(VANILLA_DIR/f"{mob}.png").convert("RGBA")
    W,Hh=64,64
    tex=Image.new("RGBA",(W,Hh),(0,0,0,0))
    tex.paste(van_tex,(0,0))   # ванильная раскладка сверху (64x32 или 64x64)
    glow=F.new_glow(W,Hh); gp=glow.load()
    vanilla_keep=set(cfg["vanilla_keep"]); infected_body=set(cfg.get("infected_body",[]))
    synapse_extra=set(cfg.get("synapse_extra",[]))
    # собираем кубы
    cubes=[]
    for b in g["bones"]:
        for c in b.get("cubes",[]):
            cubes.append({"bone":b["name"],"cube":c,"cat":category(b["name"])})
    # добавляем апгрейд-кубы: (parent, direction, size, cat, tag) — выступают из грани родителя
    bone_by_name={b["name"]:b for b in g["bones"]}
    for i,(parent,direction,size,cat,tag) in enumerate(cfg.get("upgrades",[])):
        nb=f"upgrade_{i}"
        pb=bone_by_name.get(parent)
        if pb and pb.get("cubes"):
            pc=pb["cubes"][0]; po=pc["origin"]; ps=pc["size"]
        else:
            po=[0,12,0]; ps=[4,4,4]
        us=size; cx=po[0]+ps[0]/2; cy=po[1]+ps[1]/2; cz=po[2]+ps[2]/2
        jx=0.013*(i+1); jz=0.017*(i+1)
        if direction=="up":    origin=[cx-us[0]/2+jx, po[1]+ps[1]-0.05, cz-us[2]/2+jz]
        elif direction=="down":origin=[cx-us[0]/2+jx, po[1]-us[1]+0.05, cz-us[2]/2+jz]
        elif direction=="north":origin=[cx-us[0]/2+jx, cy-us[1]/2, po[2]-us[2]+0.05]
        elif direction=="south":origin=[cx-us[0]/2+jx, cy-us[1]/2, po[2]+ps[2]-0.05]
        elif direction=="east": origin=[po[0]+ps[0]-0.05, cy-us[1]/2, cz-us[2]/2+jz]
        elif direction=="west": origin=[po[0]-us[0]+0.05, cy-us[1]/2, cz-us[2]/2+jz]
        else: origin=[cx-us[0]/2, po[1]+ps[1], cz-us[2]/2]
        origin=[round(v,4) for v in origin]
        g["bones"].append({"name":nb,"parent":parent,"pivot":list(origin),
                           "cubes":[{"origin":origin,"size":list(size),"uv":{"north":{"uv":[0,0],"uv_size":[1,1]}}}]})
        c=g["bones"][-1]["cubes"][0]
        cubes.append({"bone":nb,"cube":c,"cat":cat,"tag":tag})
    # определяем ванильные vs заражённые
    van_cubes=[c for c in cubes if c["bone"] in vanilla_keep]
    inf_cubes=[c for c in cubes if c["bone"] not in vanilla_keep]
    # ре-UV заражённых в зону y32-64
    rects=[]
    for ci,c in enumerate(inf_cubes):
        fs=gr.face_sizes(c["cube"]["size"])
        for f in gr.FACES:
            w,h=fs[f]
            if w>0 and h>0: rects.append(((ci,f),int(round(w)),int(round(h))))
    placed,used,overflow=gr.pack_uv(rects,W,32,pad=0)
    if overflow:
        print(f"  [!] UV overflow в зоне y32-64: used={used}")
    # назначаем UV заражённым (offset y+32); нулевые грани = north
    for ci,c in enumerate(inf_cubes):
        r={}
        north=placed.get((ci,"north"))
        for f in gr.FACES:
            if (ci,f) in placed:
                u,v,w,h=placed[(ci,f)]; r[f]=(u,v+32,w,h)
            else:
                r[f]=(north[0],north[1]+32,1,1) if north else (0,32,1,1)
        set_cube_uv(c["cube"],r)
        c["rects"]=r
    # покрас заражённых flesh-ramp
    tone=np.full((Hh,W),np.nan); rampid=np.zeros((Hh,W),int)
    RAMP_IDX={"flesh":0,"blood":3,"bone":2,"brown":1}
    for c in inf_cubes:
        cat=c["cat"]; tag=c.get("tag",""); ramp=CAT_RAMP.get(cat,"flesh")
        rid=RAMP_IDX[ramp]
        is_syn = (cat in CAT_GLOW) or (c["bone"] in synapse_extra) or tag=="synapse"
        for f,(u,v,w,h) in c["rects"].items():
            if w<=0 or h<=0: continue
            for yy in range(h):
                for xx in range(w):
                    px,py=u+xx,v+yy
                    if not(0<=px<W and 0<=py<Hh): continue
                    hf=yy/max(h-1,1)
                    sw=F.sinew(px,py,hash(c["bone"])%1000); mot=F.fbm(px*0.25,py*0.25,hash(c["bone"])%500)
                    vn=F.vein(px,py,hash(c["bone"])%700)
                    if cat in ("fang","spike","bone","blade"):
                        # кость/клык/шип: минеральный градиент, тёмное основание, острый светлый кончик
                        t=0.30+0.55*hf+(mot-0.5)*0.08
                        if yy>h-2: t=0.16  # тёмное основание
                        if cat=="blade": t=0.45+0.45*hf+(mot-0.5)*0.06
                    elif cat=="synapse":
                        t=0.55+0.20*sw+(mot-0.5)*0.08
                    else:  # flesh
                        t=0.30+0.30*sw+0.12*hf+(mot-0.5)*0.12
                        if vn>0.55: t-=0.20*vn
                    tone[py,px]=max(0,min(1,t)); rampid[py,px]=rid
                    if is_syn:
                        gp[px,py]=GLOW+(255,)
    flesh=F.flesh_tex(tone,rampid,W,Hh)
    # композитим flesh поверх ванили (только заражённые пиксели)
    fp=flesh.load(); tp=tex.load()
    for y in range(Hh):
        for x in range(W):
            if fp[x,y][3]>0: tp[x,y]=fp[x,y]
    # сохраняем geo
    (ART/f"models/{name}.geo.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2))
    tex.save(ART/f"textures/{name}.png")
    glow.save(ART/f"textures/{name}_glowmask.png")
    glow.save(ART/f"textures/{name}_e.png")
    # метрики
    from collections import Counter
    op=[p[:3] for p in tex.get_flattened_data() if p[3]>0]; cnt=Counter(op)
    gop={p[:3] for p in glow.get_flattened_data() if p[3]>0}
    gpx=sum(1 for p in glow.get_flattened_data() if p[3]>0)
    # площадь ваниль/заражение
    va=sum(2*(c["cube"]["size"][0]*c["cube"]["size"][1]+c["cube"]["size"][0]*c["cube"]["size"][2]+c["cube"]["size"][1]*c["cube"]["size"][2]) for c in van_cubes)
    ia=sum(2*(c["cube"]["size"][0]*c["cube"]["size"][1]+c["cube"]["size"][0]*c["cube"]["size"][2]+c["cube"]["size"][1]*c["cube"]["size"][2]) for c in inf_cubes)
    print(f"  {name}: vanilla={100*va/(va+ia):.0f}% infected={100*ia/(va+ia):.0f}% | colors={len(cnt)} glow={gop} gpx={gpx} | inf_cubes={len(inf_cubes)}")
    return dict(van_pct=round(100*va/(va+ia)),inf_pct=round(100*ia/(va+ia)),colors=len(cnt),glow_px=gpx,tex=tex,glow=glow)

def d5(name):
    import importlib.util
    spec=importlib.util.spec_from_file_location("geo_pairs_d5",ROOT/"02-reviewer/tools/geo_pairs_d5.py")
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    cubes=mod.load_cubes(str(ART/f"models/{name}.geo.json"))
    pairs=mod.classify(mod.find_pairs(cubes),cubes)
    vis=[p for p in pairs if p["class"]=="ВИДИМАЯ"]; dead=mod.dead_cubes(cubes)
    return vis,dead

def render(name, yaw=30, canvas=280, ppu=None, boost=1.0, anim=None):
    b,c,_=gr.load_geo(str(ART/f"models/{name}.geo.json"))
    tex=Image.open(ART/f"textures/{name}.png"); glow=Image.open(ART/f"textures/{name}_glowmask.png")
    if ppu is None: ppu=canvas/34.0
    return gr.render_model(b,c,tex,glow,yaw_deg=yaw,canvas=canvas,px_per_unit=ppu,glow_boost=boost,anim=anim,gecko=True).convert("RGB")

def preview(name, metrics):
    S=250
    views=[render(name,yaw=y,canvas=S,ppu=S/34,boost=1.0) for y in (20,65,110,155,200,245,290,335)]
    glow=Image.open(ART/f"textures/{name}_glowmask.png").resize((S,S),Image.NEAREST).convert("RGB")
    panels=views+[glow]
    labels=[f"yaw {y}°" for y in (20,65,110,155,200,245,290,335)]+["glowmask CYAN"]
    cols=5; rows=(len(panels)+cols-1)//cols; lab=22
    sheet=Image.new("RGB",(cols*S,rows*(S+lab)+30),(14,12,18)); d=ImageDraw.Draw(sheet)
    d.text((8,6),f"{name} | {metrics['van_pct']}% vanilla / {metrics['inf_pct']}% infected | {metrics['colors']} colors | D5 gate | synapse CYAN #00FFFF",fill=(235,225,225),font=font(14))
    for i,im in enumerate(panels):
        x=(i%cols)*S; y=30+(i//cols)*(S+lab)
        sheet.paste(im,(x,y)); d.text((x+6,y+S+4),labels[i],fill=(180,170,175),font=font(12))
    sheet.save(ART/f"previews/{name}_upgrade.png"); return sheet.size

def package(names, zname):
    deliver=ART/"deliverables"; deliver.mkdir(exist_ok=True)
    base="src/main/resources/assets/carnis/"
    with zipfile.ZipFile(deliver/zname,"w",zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(ART/f"models/{n}.geo.json",base+f"geo/entity/{n}.geo.json")
            z.write(ART/f"textures/{n}.png",base+f"textures/entity/{n}.png")
            z.write(ART/f"textures/{n}_glowmask.png",base+f"textures/entity/{n}_glowmask.png")
            if (ART/f"animations/{n}.animation.json").exists():
                z.write(ART/f"animations/{n}.animation.json",base+f"animations/entity/{n}.animation.json")
        z.writestr("MANIFEST.txt","infected 8-mob upgrade | ~50% vanilla / ~50% Carnis Flesh Ramp | 3D growth upgrade | synapse glow CYAN #00FFFF | animations preserved\n")
    return deliver/zname

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

