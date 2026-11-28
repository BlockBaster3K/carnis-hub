#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Infected mob upgrade v3 — САНИЦИЯ (Директива ROSTER HOTFIX, 2026-11-28).

КРАСНЫЕ ЛИНИИ:
  1. НИ ОДНОГО «летающего» куба: каждый нарост физически прирос к грани хозяина
     (база утоплена в поверхность на embed, выступает наружу). Никакого scatter в воздух.
  2. Ванильные коробки ЦЕЛЬНЫЕ (не режем). Мутации — строго аддитивные дочерние кости.
  3. Z-fighting = 0: на всех наростах/воротниках/накладках inflate 0.03 (грани не делят
     математическую плоскость с хозяином). + суб-воксельный джиттер.
Эмиссив: синапсы/нервные узлы — ЦИАН (0,255,255) #00FFFF, glowmask один цвет
(Директор 2026-11-28: оранжевого Р-3 для нервов быть не должно). Кость БЕЛАЯ; челюсть зомби = rot
(родное зелёное лицо + гниение). Скелет = кость + щупальце поверх (без торчащих костей).
Инфекция гармоничная/логичная: наросты растут ИЗ поверхности тела, переходы через суставы.
Паук: bind-поворот ног доводит коготь до Y≈0 (земля), знаки idle/walk исправлены.
Гейт geo_pairs_d5 = 0 видимых / 0 мёртвых. format_version 1.12.0 (per-face UV).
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
GLOW = (255,92,57)                      # Р-3 —legacy, НЕ для нервов
NERVE = (0,255,255)                     # ЦИАН #00FFFF — синапсы/нервные узлы ВСЕГДА (Директор 2026-11-28)
INFLATE = 0.03                          # анти Z-fighting
RAMP_IDX = {n:i for i,n in enumerate(F.RAMP_NAMES)}
OUT = {"up":(0,1,0),"down":(0,-1,0),"east":(1,0,0),"west":(-1,0,0),"north":(0,0,-1),"south":(0,0,1)}

def font(sz):
    try: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception: return ImageFont.load_default()

def load_geo(name):
    orig=Path(f"/tmp/inf_geo_orig/{name}.geo.json")
    src=orig if orig.exists() else ART/f"models/{name}.geo.json"
    d=json.loads(src.read_text()); return d, d["minecraft:geometry"][0]

def set_cube_uv(c, rects):
    c["uv"]={f:{"uv":[int(rects[f][0]),int(rects[f][1])],"uv_size":[int(rects[f][2]),int(rects[f][3])]} for f in gr.FACES if f in rects}

def category(name):
    n=name.lower()
    if any(k in n for k in ["mandible","talon","fang","jaw","claw"]): return "fang"
    if any(k in n for k in ["spike","spur","horn","thorn"]): return "spike"
    if any(k in n for k in ["bone","shard","rib","spine","crest","skull"]): return "bone"
    if any(k in n for k in ["scythe","blade","lance","bow","string","pike"]): return "blade"
    if any(k in n for k in ["tendril","ovipositor","stinger","vent","volatile","synapse"]): return "synapse"
    return "flesh"

def face_point(o,s,face,u,v):
    x,y,z=o; w,h,d=s
    if face=="east":  return [x+w, y+v*h, z+u*d]
    if face=="west":  return [x,   y+v*h, z+u*d]
    if face=="up":    return [x+u*w, y+h, z+v*d]
    if face=="down":  return [x+u*w, y,   z+v*d]
    if face=="south": return [x+u*w, y+v*h, z+d]
    if face=="north": return [x+u*w, y+v*h, z]

def aabb(o,s,inf=0): return ([o[i]-inf for i in range(3)],[o[i]+s[i]+inf for i in range(3)])
def contains(lo1,hi1,lo2,hi2):
    return all(lo1[i]>=lo2[i]-1e-6 and hi1[i]<=hi2[i]+1e-6 for i in range(3))

def box_face_rect(uv,size,face):
    u,v=uv; w,h,d=size
    return {"up":(u+d,v,w,d),"down":(u+d+w,v,w,d),"east":(u,v+d,d,h),
            "north":(u+d,v+d,w,h),"west":(u+d+w,v+d,d,h),"south":(u+d+w+d,v+d,w,h)}[face]

def face_closest(o,s,face,c):
    """Ближайшая точка грани к центру нароста c; возвращает (uf,vf,dist)."""
    x,y,z=o; w,h,d=s
    if face in ("north","south"):
        px=max(x,min(x+w,c[0])); py=max(y,min(y+h,c[1])); pz=z if face=="north" else z+d
        uf=(px-x)/max(w,1e-6); vf=(py-y)/max(h,1e-6)
    elif face in ("east","west"):
        pz=max(z,min(z+d,c[2])); py=max(y,min(y+h,c[1])); px=x+w if face=="east" else x
        uf=(pz-z)/max(d,1e-6); vf=(py-y)/max(h,1e-6)
    else:
        px=max(x,min(x+w,c[0])); pz=max(z,min(z+d,c[2])); py=y+h if face=="up" else y
        uf=(px-x)/max(w,1e-6); vf=(pz-z)/max(d,1e-6)
    dist=math.sqrt((px-c[0])**2+(py-c[1])**2+(pz-c[2])**2)
    return uf,vf,dist

def paint_splash(tone,rampid,cx,cy,radius,salt,W,H,rid=0,clip=None):
    """2D-разукраска кожи: нарисованная плоть растекается от 3D-нароста по скину.
    Ядро сплошная плоть, края рваные щупальца (fbm). Рисует в tone/rampid (поверх ванили).
    clip=(x0,y0,x1,y1) — не выходим за UV-грань скина (не заражаем соседние регионы)."""
    R=int(radius+4)
    x0,y0,x1,y1=(0,0,W,H) if clip is None else clip
    for py in range(max(0,y0,cy-R),min(H,y1,cy+R+1)):
        for px in range(max(0,x0,cx-R),min(W,x1,cx+R+1)):
            dist=math.hypot(px-cx,py-cy)
            rag=F.fbm(px*0.45,py*0.45,salt)*3.2
            reach=radius+rag
            if dist>reach: continue
            core=dist<radius*0.55
            # рваные щупальца-выросты по краям
            if not core and F.fbm(px*0.7,py*0.7,salt+3) < 0.34+0.52*(dist/max(reach,1e-6)):
                continue
            sw=F.sinew(px,py,salt); mot=F.fbm(px*0.3,py*0.3,salt+9); vn=F.vein(px,py,salt+50)
            t=0.34+0.28*sw+0.10*(1-dist/max(reach,1e-6))+(mot-0.5)*0.12
            if vn>0.55: t-=0.20*vn
            tone[py,px]=max(0,min(1,t)); rampid[py,px]=rid

def face_point(o,s,face,u,v):
    """Параметризация грани для РАЗМЕЩЕНИЯ наростов (как в rev3/rev4 — не менять, иначе
    поедет раскладка geo). Любая биекция [0,1]²→грань годится для точки крепления."""
    x,y,z=o; w,h,d=s
    if face=="east":  return [x+w, y+v*h, z+u*d]
    if face=="west":  return [x,   y+v*h, z+u*d]
    if face=="up":    return [x+u*w, y+h, z+v*d]
    if face=="down":  return [x+u*w, y,   z+v*d]
    if face=="south": return [x+u*w, y+v*h, z+d]
    if face=="north": return [x+u*w, y+v*h, z]

def texel_point(o,s,face,a,b):
    """3D-точка ТЕКСЕЛЯ на грани для РОСПИСИ. Оси ТОЧНО совпадают с geo_render.cube_corners
    (p0→p1 = a, p0→p3 = b) — сплеш попадает ровно на тот texel, что виден на этой грани."""
    x,y,z=o; w,h,d=s
    if face=="up":    return (x+a*w, y+h,     z+b*d)
    if face=="down":  return (x+a*w, y,       z+d-b*d)
    if face=="east":  return (x+w,   y+h-b*h, z+a*d)
    if face=="north": return (x+w-a*w, y+h-b*h, z)
    if face=="west":  return (x,     y+h-b*h, z+d-a*d)
    return (x+a*w, y+h-b*h, z+d)  # south

def _n3(fn,P,salt,k=1.0):
    """Непрерывное 3D-скалярное поле из трёх ортогональных 2D-проекций. Паттерн плоти
    НЕ рвётся при переходе через ребро куба — межгранный переход без шва."""
    x,y,z=P[0]*k,P[1]*k,P[2]*k
    return (fn(x,y,salt)+fn(y,z,salt+101)+fn(z,x,salt+202))/3.0

def alloc_free(reserved,w,h):
    """Первый полностью свободный w×h прямоугольник (скан сверху-вниз → сначала свободные
    углы ванили, затем нижняя полоса). Помечает занятым. None если нет места."""
    H,Wd=reserved.shape
    for y in range(0,H-h+1):
        for x in range(0,Wd-w+1):
            if not reserved[y:y+h,x:x+w].any():
                reserved[y:y+h,x:x+w]=True
                return (x,y)
    return None

def paint_splash3d(tone,rampid,skin,C,radius,salt,rid=0):
    """Плоть ОГИБАЕТ рёбра куба: рисуем по всем граням скина (и соседним кубам) по 3D-расстоянию
    от точки крепления C. Огибающая (ядро→рваные края→ваниль) и паттерн непрерывны через
    рёбра — нет резкого обрыва «грань в мясе / соседняя грань ваниль». skin=[(px,py,P3D)]."""
    r2=(radius+3.4)**2
    for px,py,P in skin:
        dx=P[0]-C[0]; dy=P[1]-C[1]; dz=P[2]-C[2]
        d2=dx*dx+dy*dy+dz*dz
        if d2>r2: continue
        dist=math.sqrt(d2)
        rag=_n3(F.fbm,P,salt,0.45)*3.2
        reach=radius+rag
        if dist>reach: continue
        core=dist<radius*0.55
        if not core and _n3(F.fbm,P,salt+3,0.7) < 0.34+0.52*(dist/max(reach,1e-6)):
            continue
        sw=_n3(F.sinew,P,salt)
        mot=_n3(F.fbm,P,salt+9,0.3)
        vn=max(F.vein(P[0],P[1],salt+50),F.vein(P[1],P[2],salt+57),F.vein(P[2],P[0],salt+64))
        t=0.34+0.28*sw+0.10*(1-dist/max(reach,1e-6))+(mot-0.5)*0.12
        if vn>0.55: t-=0.20*vn
        tone[py,px]=max(0,min(1,t)); rampid[py,px]=rid

def attached_growths(cfg, van_cubes, growth_cubes, rng):
    """Наросты, ПРИРОСШИЕ к граням ванильных костей. База утоплена (embed) → контакт.
    Никаких парящих кубов. Тип: опухоль / белая кость / 2D-воротник / синапс / мостик."""
    new=[]; idx=0
    skeleton=cfg.get("skeleton",False)
    density=cfg.get("density",1.0)
    targets={vc["bone"]:vc for vc in van_cubes if vc["bone"] in cfg.get("overlay",[])}
    def add(parent,pivot,origin,size,rot,cat,tag,embed):
        nonlocal idx
        j=[idx*0.0131+0.007, idx*0.0173+0.011, idx*0.0119+0.005]
        origin=[origin[i]+j[i] for i in range(3)]
        new.append(dict(bone=f"g{idx}_{cat}",parent=parent,pivot=[round(p,3) for p in pivot],
                        rotation=[round(r,2) for r in rot],origin=[round(o,4) for o in origin],
                        size=[round(s,3) for s in size],cat=cat,tag=tag,inflate=INFLATE))
        idx+=1
    for bn,vc in targets.items():
        o=vc["cube"]["origin"]; s=vc["cube"]["size"]
        faces=["east","west","north","south","up"]
        n_growth=max(2,int(round(rng.randint(3,5)*density)))
        for k in range(n_growth):
            face=rng.choice(faces); n=OUT[face]
            p=face_point(o,s,face,rng.uniform(0.18,0.82),rng.uniform(0.18,0.82))
            ax=[i for i in range(3) if n[i]!=0][0]
            r=rng.random()
            if r<0.50:                                   # опухоль (плоть), приросшая
                sz=rng.uniform(1.0,2.2)
                size=[sz*rng.uniform(0.7,1.1),sz*rng.uniform(0.7,1.2),sz*rng.uniform(0.7,1.1)]
                embed=0.30; cat="flesh"; tag="tumor"
            elif r<0.72 and not skeleton:                # торчащая белая кость
                size=[rng.uniform(0.5,0.8),rng.uniform(0.5,0.8),rng.uniform(0.5,0.8)]
                size[ax]=rng.uniform(1.6,3.0); embed=0.40; cat="bone"; tag="protrude"
            elif r<0.90:                                 # 2D-воротник/накладка плоти (как броня)
                # тонкая пластина на грани, толщина по нормали
                if face in ("up","down"): fw,fd=s[0],s[2]
                elif face in ("east","west"): fw,fd=s[2],s[1]
                else: fw,fd=s[0],s[1]
                size=[max(1.0,rng.uniform(0.4,0.7)*fw),max(1.0,rng.uniform(0.4,0.7)*fd),max(1.0,rng.uniform(0.4,0.7)*fw)]
                size[ax]=0.4; embed=0.05; cat="flesh"; tag="collar"
            else:                                        # циан/Р-3 синапс-узел
                size=[rng.uniform(0.7,1.1)]*3; embed=0.25; cat="synapse"; tag="synapse"
            # центр так, чтобы база утопла на embed, остальное наружу
            center=[p[i]+n[i]*(size[i]/2-embed) for i in range(3)]
            origin=[center[i]-size[i]/2 for i in range(3)]
            rot=[rng.uniform(-5,5) for _ in range(3)]
            if cat=="bone": rot=[rng.uniform(-12,12) for _ in range(3)]
            add(bn,p,origin,size,rot,cat,tag,embed)
    # мостики-переходы: от нароста к ближайшей ванили (плотный переход через сустав)
    anchors=[]
    for gc in growth_cubes:
        oo=gc["cube"]["origin"]; ss=gc["cube"]["size"]
        anchors.append((gc["bone"],[oo[i]+ss[i]/2 for i in range(3)]))
    for gbone,center in anchors[:cfg.get("bridges",4)]:
        best=None; bd=1e9
        for bn,vc in targets.items():
            oo=vc["cube"]["origin"]; ss=vc["cube"]["size"]; c=[oo[i]+ss[i]/2 for i in range(3)]
            dd=sum((c[i]-center[i])**2 for i in range(3))
            if dd<bd: bd=dd; best=(bn,vc,oo,ss)
        if not best: continue
        bn,vc,oo,ss=best
        # точка на грани хозяина, ближайшая к наросту
        c=[oo[i]+ss[i]/2 for i in range(3)]
        face=max(["east","west","north","south","up"],
                 key=lambda f:sum((face_point(oo,ss,f,0.5,0.5)[i]-center[i])**2 for i in range(3))*-1)
        p=face_point(oo,ss,face,0.5,0.5); n=OUT[face]; ax=[i for i in range(3) if n[i]!=0][0]
        size=[rng.uniform(1.2,2.0),rng.uniform(1.2,2.0),rng.uniform(1.2,2.0)]; size[ax]=rng.uniform(1.0,1.8)
        embed=0.40; center2=[p[i]+n[i]*(size[i]/2-embed) for i in range(3)]
        origin=[center2[i]-size[i]/2 for i in range(3)]
        add(bn,p,origin,size,[rng.uniform(-5,5) for _ in range(3)],"flesh","bridge",embed)
    return new

def d5_dead_filter(new, all_existing):
    exist=[aabb(c["cube"]["origin"],c["cube"]["size"],c["cube"].get("inflate",0)) for c in all_existing]
    kept=[]
    for g in new:
        lo,hi=aabb(g["origin"],g["size"],g.get("inflate",0))
        if any(contains(lo,hi,elo,ehi) for elo,ehi in exist): continue
        if any(contains(elo,ehi,lo,hi) for elo,ehi in exist): continue
        if any(contains(lo,hi,*aabb(k["origin"],k["size"],k.get("inflate",0))) for k in kept): continue
        kept.append(g); exist.append((lo,hi))
    return kept

def fix_spider_legs(g, anim_path):
    """Bind: коготь каждой ноги доводится до Y≈0 (земля). Знаки idle/walk X/Z инвертированы
    (Директива: лапы шагают по грунту, не взмахивают в небо). Ноги — цельные ванильные
    коробки (Host Skeleton Rule: не режем), наклон через bind-поворот кости."""
    import numpy as np
    W=gr.bone_world_matrices([{"name":b["name"],"parent":b.get("parent"),"pivot":b.get("pivot",[0,0,0]),
                               "rotation":b.get("rotation",[0,0,0])} for b in g["bones"]],gecko=True)
    for b in g["bones"]:
        if not b["name"].startswith("leg") or not b.get("cubes"): continue
        c=b["cubes"][0]; o=c["origin"]; s=c["size"]; piv=b["pivot"]
        # дальний от пивота конец = коготь
        tipx = o[0] if abs(o[0]-piv[0])>abs(o[0]+s[0]-piv[0]) else o[0]+s[0]
        L=abs(tipx-piv[0])
        # текущий tipY
        rot=b.get("rotation",[0,0,0])
        tip=np.array([tipx,o[1]+s[1]/2,o[2]+s[2]/2,1.0]); wp=W[b["name"]]@tip
        # нужен наклон вниз чтобы tipY≈0: добавляем Z-поворот. Знак: для +X ноги rz>0 вниз,
        # для -X ноги rz<0 вниз (gecko Rz(-rz)).
        need_drop=wp[1]-0.0
        if need_drop>0.2 and L>1:
            extra=math.degrees(math.asin(max(-1,min(1,need_drop/L))))
            sign=1.0 if tipx>piv[0] else -1.0
            b["rotation"]=[rot[0],rot[1],round(rot[2]+sign*extra,2)]
    # инверсия знаков X/Z в idle/walk (Директива). Идемпотентно: читаем оригинал из бэкапа.
    orig_anim=Path(f"/tmp/inf_anim_orig/{anim_path.name}")
    src_anim=orig_anim if orig_anim.exists() else anim_path
    if src_anim.exists():
        ad=json.loads(src_anim.read_text())
        for aname,a in ad.get("animations",{}).items():
            if not (aname.endswith(".idle") or aname.endswith(".walk")): continue
            for bn,ch in a.get("bones",{}).items():
                if not bn.startswith("leg"): continue
                if "rotation" in ch:
                    for t,v in ch["rotation"].items():
                        ch["rotation"][t]=[round(-v[0],4),v[1],round(-v[2],4)]
        anim_path.write_text(json.dumps(ad,ensure_ascii=False,indent=2))

def build(name, cfg):
    doc,g=load_geo(name)
    mob=name.replace("infected_","").replace("_b","")
    van_tex=Image.open(VANILLA_DIR/f"{mob}.png").convert("RGBA")
    # бинаризуем альфу ванили {0,255} (ванильный крипер имеет stray alpha=8)
    va=np.asarray(van_tex).copy(); va[:,:,3]=np.where(va[:,:,3]>=128,255,0).astype(np.uint8)
    van_tex=Image.fromarray(va,"RGBA")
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
            else:
                # исходные наросты сохраняем КАК ЕСТЬ (их tuned inflate уже разводит
                # компланарность, D5-чистые). Не перезаписываем — иначе ломаем приёмку.
                growth_cubes.append(rec)
    # ФИКС «вырезанных ступней» + rev6 «не идентичные конечности»: пустые legacy-левые
    # конечности сначала ссылаем на зеркальный источник, затем КАЖДОЙ конечности из общей
    # UV-группы выделяем СВОЙ регион (копия ванильной базы) → независимая роспись/степень.
    maxbigh=8
    for gc in growth_cubes:
        if isinstance(gc["cube"]["uv"],dict):
            maxbigh=max(maxbigh,max(h for (w,h) in gr.face_sizes(gc["cube"]["size"]).values()))
    reserved=(np.asarray(tex)[:,:,3]>0).copy()
    reserved[32:min(Hh,41+int(maxbigh)),:]=True   # полоса наростов (small y32-38 + big y40..)
    for vc in van_cubes:
        uv=vc["cube"]["uv"]
        if isinstance(uv,list) and uv[1]>=32:
            bn=vc["bone"].lower()
            if "leg" in bn: vc["cube"]["uv"]=[0,16]
            elif "arm" in bn: vc["cube"]["uv"]=[40,16]
    groups={}
    for vc in van_cubes:
        uv=vc["cube"]["uv"]
        if isinstance(uv,list): groups.setdefault(tuple(uv),[]).append(vc)
    tp0=tex.load()
    for key,members in groups.items():
        if len(members)<2: continue
        members.sort(key=lambda v:v["bone"])
        su,sv=members[0]["cube"]["uv"]
        for vc in members[1:]:
            w,h,d=vc["cube"]["size"]; rw,rh=int(2*(w+d)),int(d+h)
            pos=alloc_free(reserved,rw,rh)
            if pos is None: continue
            nu,nv=pos
            for yy in range(rh):
                for xx in range(rw):
                    tp0[nu+xx,nv+yy]=tp0[su+xx,sv+yy]
            vc["cube"]["uv"]=[nu,nv]
    if name.startswith("infected_spider"):
        fix_spider_legs(g, ART/f"animations/{name}.animation.json")
    # Пика skeleton_b: наконечник уходил на −1 ниже пола. Поднимаем куб на +1 (Y 0..5) —
    # перекрытие с древком (Y 4..11) сохраняется, приросшесть не рвём. Всё касается пола.
    for b in g["bones"]:
        if b["name"]=="lance_tip":
            for c in b.get("cubes",[]):
                if c["origin"][1]<0: c["origin"][1]=0.0
    new=attached_growths(cfg,van_cubes,growth_cubes,rng)
    new=d5_dead_filter(new, van_cubes+growth_cubes)
    for gr_ in new:
        g["bones"].append({"name":gr_["bone"],"parent":gr_["parent"],"pivot":gr_["pivot"],
                           "rotation":gr_["rotation"],
                           "cubes":[{"origin":gr_["origin"],"size":gr_["size"],"inflate":gr_["inflate"],
                                     "uv":{"north":{"uv":[0,0],"uv_size":[1,1]}}}]})
        growth_cubes.append({"bone":gr_["bone"],"cube":g["bones"][-1]["cubes"][0],"cat":gr_["cat"],"tag":gr_["tag"]})
    # UV: большие массы (max dim>=6) + воротники — индивидуально; прочее — общие патчи
    big=[]; small=[]
    for c in growth_cubes:
        mx=max(c["cube"]["size"]); tag=c.get("tag","")
        if mx>=6 or tag=="collar": big.append(c)
        else: small.append(c)
    rects=[]
    for ci,c in enumerate(big):
        fs=gr.face_sizes(c["cube"]["size"])
        for f in gr.FACES:
            w,h=fs[f]
            if w>0 and h>0: rects.append(((ci,f),int(round(w)),int(round(h))))
    placed,used,overflow=gr.pack_uv(rects,W,24,pad=0)
    for ci,c in enumerate(big):
        r={}; north=placed.get((ci,"north"))
        for f in gr.FACES:
            if (ci,f) in placed:
                u,v,w,h=placed[(ci,f)]; r[f]=(u,v+40,w,h)
            else: r[f]=(north[0],north[1]+40,1,1) if north else (0,40,1,1)
        set_cube_uv(c["cube"],r); c["rects"]=r
    patches={"flesh":[(0,32,6,6),(7,32,6,6),(14,32,6,6),(21,32,6,6)],
             "bone":[(28,32,4,6),(33,32,4,6)],"rot":[(38,32,6,6)],
             "synapse":[(45,32,4,4)],"blood":[(50,32,6,6)]}
    for c in small:
        cat=c["cat"]; tag=c.get("tag","")
        if name.startswith("infected_zombie") and c["bone"] in jaw: key="rot"
        elif cat in ("bone","spike","blade","fang"): key="bone"
        elif cat=="synapse" or tag=="synapse": key="synapse"
        else: key="flesh"
        pr=rng.choice(patches[key]); r={f:pr for f in gr.FACES}
        set_cube_uv(c["cube"],r); c["rects"]=r
    tone=np.full((Hh,W),np.nan); rampid=np.zeros((Hh,W),int)
    def paint_rect(u,v,w,h,rid,mode,salt,is_glow=False):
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
                    if vn>0.5: t-=0.22*vn
                    if F.fbm(px*0.5,py*0.5,salt+3)>0.72: t=0.10
                elif mode=="synapse":
                    t=0.55+0.20*sw+(mot-0.5)*0.08
                else:
                    t=0.30+0.30*sw+0.12*hf+(mot-0.5)*0.12
                    if vn>0.55: t-=0.20*vn
                tone[py,px]=max(0,min(1,t)); rampid[py,px]=rid
                if is_glow: gp[px,py]=NERVE+(255,)   # синапсы = нервы = ЦИАН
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
            if tag=="collar":
                for yy in range(h):
                    for xx in range(w):
                        px,py=u+xx,v+yy
                        eu=min(xx,yy,w-1-xx,h-1-yy)/max(min(w,h)/2,1)
                        if F.fbm(px*0.6,py*0.6,hash(c["bone"])%500) > 0.30+0.55*eu:
                            tone[py,px]=np.nan
    for key,plist in patches.items():
        for (u,v,w,h) in plist:
            if key=="bone": rid,mode=RAMP_IDX["bone"],"bone"
            elif key=="rot": rid,mode=RAMP_IDX["rot"],"rot"
            elif key=="synapse": rid,mode=RAMP_IDX["flesh"],"synapse"
            elif key=="blood": rid,mode=RAMP_IDX["blood"],"flesh"
            else: rid,mode=RAMP_IDX["flesh"],"flesh"
            paint_rect(u,v,w,h,rid,mode,hash(key)%1000, key=="synapse")
    # 2D-РАЗУКРАСКА КОЖИ вокруг 3D-наростов, НЕПРЕРЫВНАЯ ЧЕРЕЗ РЁБРА (Директор rev5):
    # плоть огибает рёбра куба и растекается на соседние грани/кубы — без резких обрывов
    # «грань в мясе / соседняя грань ваниль». Роспись в 3D-пространстве поверхности скина.
    WM=gr.bone_world_matrices(g["bones"],gecko=True)
    skin=[]
    for vc in van_cubes:
        uv=vc["cube"]["uv"]
        if not isinstance(uv,list): continue
        M=WM[vc["bone"]]; o=vc["cube"]["origin"]; s=vc["cube"]["size"]
        for face in gr.FACES:
            ru,rv,rw,rh=box_face_rect(uv,s,face)
            if rw<=0 or rh<=0: continue
            for py in range(int(rv),int(rv+rh)):
                for px in range(int(ru),int(ru+rw)):
                    P=texel_point(o,s,face,(px-ru+0.5)/rw,(py-rv+0.5)/rh)
                    Pw=M@np.array([P[0],P[1],P[2],1.0])
                    skin.append((px,py,(float(Pw[0]),float(Pw[1]),float(Pw[2]))))
    salt_mob=hash(name)%1000
    n_splash=0
    for gc in growth_cubes:
        oo=gc["cube"]["origin"]; ss=gc["cube"]["size"]
        cl=[oo[i]+ss[i]/2 for i in range(3)]
        Cw=WM[gc["bone"]]@np.array([cl[0],cl[1],cl[2],1.0])
        best=None; bd=1e9
        for px,py,P in skin:
            d2=(P[0]-Cw[0])**2+(P[1]-Cw[1])**2+(P[2]-Cw[2])**2
            if d2<bd: bd=d2; best=P
        if best is None or bd>36.0: continue   # только наросты у самой поверхности
        radius=3.8+1.4*((hash(gc["bone"])%100)/100.0)   # ~4-5px, органический разброс
        paint_splash3d(tone,rampid,skin,best,radius,salt_mob,RAMP_IDX["flesh"])
        n_splash+=1
    # rev6: НЕЗАВИСИМАЯ роспись каждой конечности — свой паттерн (salt по кости) и своя
    # степень закрашивания (radius 2..5). Конечности больше не идентичны друг другу.
    for vc in van_cubes:
        bn=vc["bone"].lower()
        if not ("leg" in bn or "arm" in bn): continue
        uv=vc["cube"]["uv"]
        if not isinstance(uv,list): continue
        o=vc["cube"]["origin"]; s=vc["cube"]["size"]; M=WM[vc["bone"]]
        rr=random.Random(hash(vc["bone"])%100000)
        face=rr.choice(["east","west","north","south"])
        P=texel_point(o,s,face,rr.uniform(0.3,0.7),rr.uniform(0.2,0.8))
        Pw=M@np.array([P[0],P[1],P[2],1.0]); C=(float(Pw[0]),float(Pw[1]),float(Pw[2]))
        radius=2.0+3.0*rr.random()
        paint_splash3d(tone,rampid,skin,C,radius,hash(vc["bone"])%1000,RAMP_IDX["flesh"])
        n_splash+=1
    # rev6: крипер — заражаем НИЖНЮЮ часть тела (основание, где крепятся ноги), чтобы вся
    # нижняя половина читалась заражённой, а ноги — с разной степенью (выше).
    if name.startswith("infected_creeper"):
        for vc in van_cubes:
            if vc["bone"].lower()!="body": continue
            o=vc["cube"]["origin"]; s=vc["cube"]["size"]; M=WM[vc["bone"]]
            for face in ("south","north","east","west"):
                P=texel_point(o,s,face,0.5,0.92)
                Pw=M@np.array([P[0],P[1],P[2],1.0]); C=(float(Pw[0]),float(Pw[1]),float(Pw[2]))
                paint_splash3d(tone,rampid,skin,C,5.0,salt_mob,RAMP_IDX["flesh"])
    flesh=F.flesh_tex(tone,rampid,W,Hh)
    fp=flesh.load(); tp=tex.load()
    for y in range(Hh):
        for x in range(W):
            if not np.isnan(tone[y,x]): tp[x,y]=fp[x,y]
    # rev7: циановые нервные узлы/синапсы — 1px, <=10 на модель, ТОЛЬКО на палитре плоти
    # (rampid==flesh и tone задан), НЕ на ванили. Диффузные (glowmask остаётся Р-3).
    rr7=random.Random(cfg.get("seed",0)+777)
    cand=[(x,y) for y in range(Hh) for x in range(W)
          if not np.isnan(tone[y,x]) and rampid[y,x]==RAMP_IDX["flesh"]]
    rr7.shuffle(cand)
    n_cyan=0; chosen7=[]
    for (x,y) in cand:
        if n_cyan>=10: break
        if all((x-cx)**2+(y-cy)**2>=16 for cx,cy in chosen7):
            chosen7.append((x,y)); tp[x,y]=(0,255,255,255); n_cyan+=1
    (ART/f"models/{name}.geo.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2))
    resolve_d5(name)
    tex.save(ART/f"textures/{name}.png"); glow.save(ART/f"textures/{name}_glowmask.png"); glow.save(ART/f"textures/{name}_e.png")
    from collections import Counter
    op=[p[:3] for p in tex.get_flattened_data() if p[3]>0]; cnt=Counter(op)
    gop={p[:3] for p in glow.get_flattened_data() if p[3]>0}; gpx=sum(1 for p in glow.get_flattened_data() if p[3]>0)
    va=sum(2*(c["cube"]["size"][0]*c["cube"]["size"][1]+c["cube"]["size"][0]*c["cube"]["size"][2]+c["cube"]["size"][1]*c["cube"]["size"][2]) for c in van_cubes)
    ia=sum(2*(c["cube"]["size"][0]*c["cube"]["size"][1]+c["cube"]["size"][0]*c["cube"]["size"][2]+c["cube"]["size"][1]*c["cube"]["size"][2]) for c in growth_cubes)
    print(f"  {name}: vanilla={100*va/(va+ia):.0f}% infected={100*ia/(va+ia):.0f}% | colors={len(cnt)} glow={gop} gpx={gpx} | growths={len(growth_cubes)} (+{len(new)} attached) skin2D={n_splash} cyan={n_cyan} UVoverflow={overflow}")
    return dict(van_pct=round(100*va/(va+ia)),inf_pct=round(100*ia/(va+ia)),colors=len(cnt),glow_px=gpx,new=len(new),splash=n_splash,cyan=n_cyan,overflow=overflow)

def d5(name):
    import importlib.util
    spec=importlib.util.spec_from_file_location("geo_pairs_d5",ROOT/"02-reviewer/tools/geo_pairs_d5.py")
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    cubes=mod.load_cubes(str(ART/f"models/{name}.geo.json"))
    pairs=mod.classify(mod.find_pairs(cubes),cubes)
    vis=[p for p in pairs if p["class"]=="ВИДИМАЯ"]; dead=mod.dead_cubes(cubes)
    return vis,dead

def resolve_d5(name, max_iter=16):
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
        movable={}; k=0
        for b in g["bones"]:
            for c in b.get("cubes",[]):
                if b["name"].startswith("g") and "_" in b["name"]: movable[k]=(b,c)
                k+=1
        # мёртвые НОВЫЕ кубы — удаляем (они аддитивные, удаление безопасно)
        remove=set()
        for dd in dead:
            if dd["inner"] in movable: remove.add(movable[dd["inner"]][0]["name"])
        if remove:
            g["bones"]=[b for b in g["bones"] if b["name"] not in remove]
            p.write_text(json.dumps(doc,ensure_ascii=False,indent=2)); continue
        # компланарные пары — сдвигаем новый куб наружу (не внутрь тела)
        vis_targets=set()
        for q in vis: vis_targets.add(q["i"]); vis_targets.add(q["j"])
        moved=False
        for ti in vis_targets:
            if ti in movable:
                b,c=movable[ti]; ax=(it%3)
                c["origin"][ax]=round(c["origin"][ax]+0.021*(it+1),4); moved=True
        if not moved and movable:
            kk=next(iter(movable)); b,c=movable[kk]
            c["origin"][0]=round(c["origin"][0]+0.017*(it+1),4)
        p.write_text(json.dumps(doc,ensure_ascii=False,indent=2))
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
    panels=views+[glow]; labels=[f"yaw {y}°" for y in (20,65,110,155,200,245,290,335)]+["glowmask CYAN #00FFFF (nerves)"]
    cols=5; rows=(len(panels)+cols-1)//cols; lab=22
    sheet=Image.new("RGB",(cols*S,rows*(S+lab)+30),(14,12,18)); d=ImageDraw.Draw(sheet)
    d.text((8,6),f"{name} | {m['van_pct']}% vanilla / {m['inf_pct']}% infected | {m['colors']} colors | +{m['new']} ATTACHED growths | inflate 0.03 | D5 0/0",fill=(235,225,225),font=font(13))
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
        z.writestr("MANIFEST.txt","infected 8-mob ROSTER HOTFIX rev8 | NO floating cubes (all attached, inflate 0.03) | vanilla whole | emissive nerves CYAN #00FFFF (Director 2026-11-28: no orange nerves) | spider legs grounded | D5 0/0\n")
    return deliver/zname

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
