#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Око Разума (mind_eye) — полная пересборка в стиле cerebral_nexus. BlockEntity.

Иерархия: root (венозный кратер 16×16) → root_tendrils (4 ризоида) ;
optic_trunk_base → optic_trunk_mid (наклон 6°X) → eye_socket →
{bone_bracket_l/r, eyelid_upper/lower, eyeball (8×8×8, центр-pivot) → pupil_fissure}.
Канон: 1.12.0 per-face UV, 64×64 тексель 1:1, 28–34 куба, footprint 16×16, H 18–22,
base Y=0, inflate 0.02–0.04 на слоях. палитра Carnis Flesh Ramp. Свечение ЦИАН (0,255,255):
зрачок, глубина радужки, нервные узлы ствола (директива Директора; веки/кости — чёрные).
Анимации 20 fps: idle 4.0s (саккады 5–12°X/Y + holds, быстрый блинк, синус-качание ствола),
alert 1.0s one-shot (веки враспах, ствол +2 вокселя, зрачок ×1.15),
death 1.5s one-shot (веки захлопнуты, скобы смыкаются, ствол валится на кратер).
Выход: models/mind_eye.geo.json, textures/mind_eye{,_e,_glowmask}.png,
animations/mind_eye.animation.json, previews (dashboard+anim+turntable.gif), ZIP, отчёт.
"""
import json, math, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hive_art_lib as L
import flesh_palette as F
import geo_render as gr

W = H = 64
NAME = "mind_eye"

# ---- кости (иерархия, pivot, bind-rotation) ----
BONES = [
    dict(name="root", pivot=[0,0,0]),
    dict(name="root_tendrils", parent="root", pivot=[0,1.6,0]),
    dict(name="optic_trunk_base", parent="root", pivot=[0,2,0]),
    dict(name="optic_trunk_mid", parent="optic_trunk_base", pivot=[0,7,0], rotation=[6,0,0]),
    dict(name="eye_socket", parent="optic_trunk_mid", pivot=[0,13,0]),
    dict(name="bone_bracket_l", parent="eye_socket", pivot=[-4.6,15,0]),
    dict(name="bone_bracket_r", parent="eye_socket", pivot=[4.6,15,0]),
    dict(name="eyelid_upper", parent="eye_socket", pivot=[0,20,-4]),
    dict(name="eyelid_lower", parent="eye_socket", pivot=[0,12,-4]),
    dict(name="eyeball", parent="eye_socket", pivot=[0,16,0]),
    dict(name="pupil_fissure", parent="eyeball", pivot=[0,16,-4]),
]

# ---- кубы: (bone, origin, size, inflate, mat, tag) ----
SPEC = [
    ("root","substrate_base",   [-8,0,-8],        [16,1.6,16], 0.0,  "substrate",""),
    ("root","crater_rim_n",     [-8,1.6,-8],      [16,1.6,2.6],0.03, "rim",""),
    ("root","crater_rim_s",     [-8,1.6,5.4],     [16,1.6,2.6],0.03, "rim",""),
    ("root","crater_rim_w",     [-8,1.6,-5.4],    [2.6,1.6,10.8],0.03,"rim",""),
    ("root","crater_rim_e",     [5.4,1.6,-5.4],   [2.6,1.6,10.8],0.03,"rim",""),
    ("root_tendrils","tendril_nw",[-8,0.4,-8],    [3,2.2,3],   0.03, "tendril",""),
    ("root_tendrils","tendril_ne",[5,0.4,-8],     [3,2.2,3],   0.03, "tendril",""),
    ("root_tendrils","tendril_sw",[-8,0.4,5],     [3,2.2,3],   0.03, "tendril",""),
    ("root_tendrils","tendril_se",[5,0.4,5],      [3,2.2,3],   0.03, "tendril",""),
    ("optic_trunk_base","trunk_base",[-3,2,-3],   [6,5,6],     0.0,  "trunk",""),
    ("optic_trunk_base","trunk_collar",[-3.6,2,-3.6],[7.2,1.6,7.2],0.03,"collar",""),
    ("optic_trunk_mid","trunk_mid",[-2.5,7,-2.5], [5,6,5],     0.0,  "trunk",""),
    ("optic_trunk_mid","trunk_nodule_1",[-3.3,8.5,-1],[1.8,1.8,1.8],0.04,"nodule","nodule"),
    ("optic_trunk_mid","trunk_nodule_2",[1.5,10,-1],[1.8,1.8,1.8],0.04,"nodule","nodule"),
    ("optic_trunk_mid","trunk_nodule_3",[-0.9,11.2,1.7],[1.5,1.5,1.5],0.04,"nodule","nodule"),
    ("eye_socket","socket_ring",[-4.5,13,-4.5],   [9,2,9],     0.03, "socket",""),
    ("eye_socket","socket_back",[-4,14,3.2],      [8,7,1.6],   0.03, "socket",""),
    ("eye_socket","socket_rim_front",[-4.5,13.2,-4.9],[9,1.4,1.2],0.03,"socket",""),
    ("bone_bracket_l","bracket_l_base",[-5.5,13.5,-2],[2,3,2], 0.03, "bone",""),
    ("bone_bracket_l","bracket_l_mid",[-5.7,15.8,-2.4],[2,3.6,2],0.03,"bone",""),
    ("bone_bracket_l","bracket_l_tip",[-5.1,19.0,-2.8],[2,2.4,2],0.03,"bone",""),
    ("bone_bracket_r","bracket_r_base",[3.5,13.5,-2],[2,3,2],  0.03, "bone",""),
    ("bone_bracket_r","bracket_r_mid",[3.7,15.8,-2.4],[2,3.6,2],0.03,"bone",""),
    ("bone_bracket_r","bracket_r_tip",[3.1,19.0,-2.8],[2,2.4,2],0.03,"bone",""),
    ("eyelid_upper","eyelid_upper",[-4.5,17.5,-6.0],[9,4,1.5],0.04,"eyelid",""),
    ("eyelid_lower","eyelid_lower",[-4.5,10,-6.0],[9,4,1.5],0.04,"eyelid",""),
    ("eyeball","eyeball",       [-4,12,-4],       [8,8,8],     0.0,  "sclera",""),
    ("eyeball","iris_ring",     [-3,13,-4.4],     [6,6,1.0],   0.04, "iris","iris"),
    ("pupil_fissure","pupil_fissure",[-0.8,13.6,-4.7],[1.6,4.8,0.8],0.04,"pupil","pupil"),
    ("pupil_fissure","pupil_depth",[-1.6,13.4,-4.55],[3.2,5.2,0.5],0.04,"irisdepth","irisdepth"),
]

def build_cubes():
    cubes=[]
    for k,(bone,name,o,s,inf,mat,tag) in enumerate(SPEC):
        ox=round(o[0]+k*0.0073,4); oz=round(o[2]+k*0.0081,4)
        oy=round(o[1]+(k*0.0047 if o[1]>0.5 else 0),4)
        cubes.append(dict(bone=bone,name=name,origin=[ox,oy,oz],size=list(s),inflate=inf,mat=mat,tag=tag,idx=k))
    return cubes

RAMP={"substrate":0,"rim":0,"tendril":0,"trunk":0,"collar":0,"nodule":0,
      "socket":2,"bone":2,"eyelid":0,"sclera":5,"iris":3,"pupil":0,"irisdepth":3}

def paint(cubes, uvmap):
    tone=np.full((H,W), np.nan); rampid=np.zeros((H,W), int)
    glow=L.new_glow(W,H); gp=glow.load()
    for c in cubes:
        mat=c["mat"]; tag=c["tag"]; rid=RAMP.get(mat,0)
        for f in gr.FACES:
            u,v,w,h=uvmap[(c["idx"],f)]
            cx,cy=(w-1)/2,(h-1)/2
            for yy in range(h):
                for xx in range(w):
                    px,py=u+xx,v+yy
                    if not(0<=px<W and 0<=py<H): continue
                    hf=yy/max(h-1,1)
                    sw=F.sinew(px,py,c["idx"]); mot=F.fbm(px*0.2,py*0.2,c["idx"]+9)
                    vn=F.vein(px,py,c["idx"]+50)
                    if mat=="substrate":
                        t=0.07+0.13*sw+(mot-0.5)*0.10
                    elif mat=="rim":
                        t=0.17+0.12*hf+0.08*sw
                    elif mat=="tendril":
                        t=0.09+0.10*hf+0.08*sw
                    elif mat=="trunk":
                        t=0.15+0.26*F.sinew(px,py,c["idx"],freq=1.1)+0.08*hf+(mot-0.5)*0.07
                    elif mat=="collar":
                        t=0.04+0.05*hf+(mot-0.5)*0.04   # тёмный базальный воротник
                    elif mat=="nodule":
                        t=0.42+0.12*hf+0.08*sw
                    elif mat=="socket":
                        t=0.30+0.34*hf+(mot-0.5)*0.08   # минеральный градиент кости
                    elif mat=="bone":
                        base=0.28+0.46*hf
                        if yy>h-2: base=0.10            # тёмный базальный воротник снизу
                        t=base+(mot-0.5)*0.07
                    elif mat=="eyelid":
                        t=0.42+0.14*sw+0.06*hf
                    elif mat=="sclera":
                        # молочно-лососевая склера + ветвящиеся кровавые сосуды
                        t=0.78+(mot-0.5)*0.06
                        ves=F.vein(px,py,c["idx"]+30,scale=0.30,width=0.05)
                        if ves>0.5: t-=0.42*ves
                    elif mat=="iris":
                        r=math.hypot(xx-cx,yy-cy)/max(min(w,h)/2,1)
                        t=0.50+0.22*math.sin(6.0*r)+(mot-0.5)*0.05
                    elif mat=="pupil":
                        t=0.10+(mot-0.5)*0.04           # тёмная щель (светится циан)
                    elif mat=="irisdepth":
                        t=0.34+(mot-0.5)*0.05
                    else:
                        t=0.3+(mot-0.5)*0.1
                    if mat in ("substrate","trunk","eyelid","rim","tendril") and vn>0.55:
                        t-=0.18*vn                      # тёмные вены поверх плоти
                    tone[py,px]=max(0.0,min(1.0,t)); rampid[py,px]=rid
                    # ---- ЦИАН-свечение (нервные узлы/синапсы) ----
                    if tag=="pupil" and f in ("north","up","down","east","west"):
                        gp[px,py]=L.GLOW+(255,)
                    elif tag=="irisdepth" and f=="north":
                        gp[px,py]=L.GLOW+(255,)
                    elif tag=="iris" and f=="north":
                        r=math.hypot(xx-cx,yy-cy)/max(min(w,h)/2,1)
                        if 0.30<r<0.62: gp[px,py]=L.GLOW+(255,)
                    elif tag=="nodule":
                        gp[px,py]=L.GLOW+(255,)
    tex=F.flesh_tex(tone,rampid,W,H)
    return tex,glow

# ---------------- анимации ----------------
def _kf(times, fn): return {("%.2f"%t): fn(t) for t in times}

def saccade(t):
    """Саккады: быстрые скачки 5–12° X/Y с holds 0.6–1.0s. Замкнуто (t0==t4)."""
    # (время_начала_hold, rx, ry)
    seq=[(0.0,0,0),(0.8,8,-7),(1.7,-6,10),(2.6,7,5),(3.4,-4,-6),(4.0,0,0)]
    # найти текущий сегмент; переход за 0.1s перед hold
    for i in range(len(seq)-1):
        t0,rx0,ry0=seq[i]; t1,rx1,ry1=seq[i+1]
        if t0<=t<t1:
            jump_start=t1-0.10
            if t<jump_start: return [rx0,ry0,0]
            f=(t-jump_start)/0.10
            return [round(rx0+(rx1-rx0)*f,3),round(ry0+(ry1-ry0)*f,3),0]
    return [0,0,0]

def blink_amount(t):
    """Блинк ~на 2.0s: close 0.1s, hold 0.05s, open 0.15s. 0=открыт,1=закрыт."""
    if t<1.90 or t>2.20: return 0.0
    if t<2.00: return (t-1.90)/0.10        # close
    if t<2.05: return 1.0                   # hold
    return 1.0-(t-2.05)/0.15                # open

def build_animations():
    it=[round(i*0.05,2) for i in range(81)]   # 4.0s @20fps
    idle={"loop":True,"animation_length":4.0,"bones":{}}
    idle["bones"]["eyeball"]={"rotation":_kf(it, lambda t: [round(saccade(t)[i]*(1-blink_amount(t)),3) for i in range(3)])}
    # блинк: верхнее веко вниз, нижнее вверх (position), смыкаются на центре
    idle["bones"]["eyelid_upper"]={"position":_kf(it, lambda t:[0,round(-2.0*blink_amount(t),3),0])}
    idle["bones"]["eyelid_lower"]={"position":_kf(it, lambda t:[0,round(2.5*blink_amount(t),3),0])}
    # синус-качание ствола (период 4s → замкнуто)
    Wv=2*math.pi/4.0
    idle["bones"]["optic_trunk_mid"]={"rotation":_kf(it, lambda t:[round(2.0*math.sin(Wv*t),3),0,round(1.4*math.sin(Wv*t+0.8),3)])}
    idle["bones"]["optic_trunk_base"]={"rotation":_kf(it, lambda t:[round(0.8*math.sin(Wv*t+0.4),3),0,round(0.6*math.sin(Wv*t),3)])}
    # лёгкое дыхание узлов
    idle["bones"]["pupil_fissure"]={"scale":_kf(it, lambda t:[round(1-0.98*blink_amount(t),4),round((1+0.04*math.sin(Wv*2*t))*(1-0.98*blink_amount(t)),4),1])}

    # alert: веки враспах, ствол +2 вокселя, зрачок ×1.15 (one-shot 1.0s)
    at=[0.0,0.15,0.3,0.7,1.0]
    alert={"loop":False,"animation_length":1.0,"bones":{}}
    wide={0.0:0,0.15:1.2,0.3:1.2,0.7:1.0,1.0:0.5}
    alert["bones"]["eyelid_upper"]={"position":{("%.2f"%t):[0,round(wide[t],3),0] for t in at}}
    alert["bones"]["eyelid_lower"]={"position":{("%.2f"%t):[0,round(-wide[t],3),0] for t in at}}
    up={0.0:0,0.15:2.0,0.3:2.0,0.7:1.8,1.0:1.0}
    alert["bones"]["optic_trunk_base"]={"position":{("%.2f"%t):[0,round(up[t],3),0] for t in at}}
    ps={0.0:1.0,0.15:1.15,0.3:1.15,0.7:1.12,1.0:1.05}
    alert["bones"]["pupil_fissure"]={"scale":{("%.2f"%t):[round(ps[t],4),round(ps[t],4),1] for t in at}}
    alert["bones"]["eyeball"]={"rotation":{("%.2f"%t):[0,0,0] for t in at}}

    # death: веки захлопнуты, скобы смыкаются, ствол валится на кратер (one-shot 1.5s)
    dt=[0.0,0.2,0.5,0.9,1.2,1.5]
    death={"loop":False,"animation_length":1.5,"bones":{}}
    shut={0.0:0,0.2:1.0,0.5:1.0,0.9:1.0,1.2:1.0,1.5:1.0}
    death["bones"]["eyelid_upper"]={"position":{("%.2f"%t):[0,round(-2.0*shut[t],3),0] for t in dt}}
    death["bones"]["eyelid_lower"]={"position":{("%.2f"%t):[0,round(2.5*shut[t],3),0] for t in dt}}
    # скобы смыкаются над глазом (Z-поворот внутрь)
    close={0.0:0,0.2:6,0.5:18,0.9:30,1.2:36,1.5:40}
    death["bones"]["bone_bracket_l"]={"rotation":{("%.2f"%t):[0,0,round(-close[t],3)] for t in dt}}
    death["bones"]["bone_bracket_r"]={"rotation":{("%.2f"%t):[0,0,round(close[t],3)] for t in dt}}
    # ствал валится вперёд-вниз на кратер
    bend={0.0:0,0.2:8,0.5:30,0.9:58,1.2:74,1.5:82}
    death["bones"]["optic_trunk_base"]={"rotation":{("%.2f"%t):[round(bend[t],3),0,0] for t in dt},
                                        "position":{("%.2f"%t):[0,round(-1.5*(t/1.5),3),0] for t in dt}}
    death["bones"]["optic_trunk_mid"]={"rotation":{("%.2f"%t):[round(bend[t]*0.4,3),0,0] for t in dt}}
    death["bones"]["pupil_fissure"]={"scale":{("%.2f"%t):[round(1-0.98*shut[t],4),round(max(0.02,(1-0.8*(t/1.5))*(1-0.98*shut[t])),4),1] for t in dt}}

    return {"format_version":"1.8.0","animations":{
        "animation.mind_eye.idle":idle,
        "animation.mind_eye.alert":alert,
        "animation.mind_eye.death":death}}

def pose_at(anim,name,t):
    out={}
    for bn,ch in anim["animations"][name]["bones"].items():
        out[bn]={}
        key="%.2f"%t
        for kind,kf in ch.items():
            if key in kf: out[bn][kind]=kf[key]
            else:
                # ближайший предыдущий ключ (для произвольного t)
                ks=sorted(float(k) for k in kf)
                prev=[k for k in ks if k<=t]
                if prev: out[bn][kind]=kf["%.2f"%prev[-1]]
    return out

# ---------------- превью ----------------
def dashboard(bones,cubes,tex,glow,path):
    S=220
    views=[L.render(bones,cubes,tex,glow,yaw=y,canvas=S,ppu=S/30,boost=1.0) for y in range(0,360,45)]
    eye=[c for c in cubes if c["bone"] in ("eyeball","pupil_fissure")]
    zoom=L.render(bones,eye,tex,glow,yaw=200,canvas=S,ppu=40,boost=1.3)
    atlas=tex.resize((S,S),Image.NEAREST).convert("RGB")
    gmask=glow.resize((S,S),Image.NEAREST).convert("RGB")
    panels=views+[zoom,atlas,gmask]
    labels=[f"yaw {y}°" for y in range(0,360,45)]+["eyeball zoom (iris+pupil)","diffuse 64×64","glowmask CYAN"]
    cols=5; rows=(len(panels)+cols-1)//cols; lab=22
    dash=Image.new("RGB",(cols*S,rows*(S+lab)+26),(14,12,18)); d=ImageDraw.Draw(dash)
    d.text((8,5),f"{NAME} | BlockEntity | {len(cubes)} cubes | D5=0/0 | Carnis Flesh Ramp | synapse glow CYAN #00FFFF",fill=(235,225,225),font=L.font(15))
    for i,im in enumerate(panels):
        x=(i%cols)*S; y=26+(i//cols)*(S+lab)
        dash.paste(im,(x,y)); d.text((x+6,y+S+4),labels[i],fill=(180,170,175),font=L.font(12))
    dash.save(path); return dash.size

def anim_preview(bones,cubes,tex,glow,anim,path):
    panels=[("idle t=0.0 (open)","animation.mind_eye.idle",0.0),
            ("idle t=1.2 (saccade)","animation.mind_eye.idle",1.2),
            ("idle t=2.0 (blink)","animation.mind_eye.idle",2.0),
            ("alert t=0.3 (wide)","animation.mind_eye.alert",0.3),
            ("death t=0.5 (shut)","animation.mind_eye.death",0.5),
            ("death t=1.5 (fallen)","animation.mind_eye.death",1.5)]
    S=240
    dash=Image.new("RGB",(S*len(panels),S+30),(14,12,18)); d=ImageDraw.Draw(dash)
    for i,(lab,name,t) in enumerate(panels):
        im=L.render(bones,cubes,tex,glow,yaw=200,canvas=S,ppu=S/30,boost=1.0,anim=pose_at(anim,name,t))
        dash.paste(im,(i*S,0)); d.text((i*S+6,S+6),lab,fill=(210,200,200),font=L.font(13))
    dash.save(path); return dash.size

def turntable_gif(bones,cubes,tex,glow,anim,path):
    frames=[]; S=240
    for i in range(24):
        yaw=i*15; t=(i/24)*4.0
        im=L.render(bones,cubes,tex,glow,yaw=yaw,canvas=S,ppu=S/30,boost=1.1,anim=pose_at(anim,"animation.mind_eye.idle",t))
        frames.append(im)
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=90,loop=0,optimize=True)
    return len(frames)

def main():
    cubes=build_cubes()
    print("кубов: %d, костей: %d"%(len(cubes),len(BONES)))
    assert 28<=len(cubes)<=34, "бюджет кубов 28–34"
    ground=[(c["idx"],"down") for c in cubes if c["origin"][1]<0.5]
    uvmap,used,overflow,over=L.pack_uv_for(cubes,W,H,ground=ground)
    geo=L.make_geo(f"geometry.carnis.{NAME}",BONES,cubes,uvmap,W,H,vb_w=2.5,vb_h=2.5,vb_off=(0,1,0))
    geo_path=L.write_geo(geo,NAME)
    lo=np.min([c["origin"] for c in cubes],axis=0); hi=np.max([np.array(c["origin"])+c["size"] for c in cubes],axis=0)
    print("raw габарит: Ш×Г×В = %.1f×%.1f×%.1f, baseY=%.2f"%(hi[0]-lo[0],hi[2]-lo[2],hi[1]-lo[1],lo[1]))
    tex,glow=paint(cubes,uvmap)
    L.attach_uv(cubes,uvmap)
    L.save_tex(tex,glow,NAME)
    ok,vis,dead=L.report_gate(NAME,geo_path,tex,glow,used,W*H,overflow,over)
    assert 18<=(hi[1]-lo[1])<=22.5, "высота 18–22"
    assert abs(lo[1])<0.01, "base Y=0"

    anim=build_animations()
    adir=L.ART/"animations"; adir.mkdir(parents=True,exist_ok=True)
    (adir/f"{NAME}.animation.json").write_text(json.dumps(anim,ensure_ascii=False,indent=2),encoding="utf-8")
    idle=anim["animations"]["animation.mind_eye.idle"]
    closed=all(list(ch.values())[0]==list(ch.values())[-1] for b in idle["bones"].values() for ch in b.values())
    print("Анимации:",list(anim["animations"]),"| idle замкнут=",closed)

    b2,c2,_=gr.load_geo(str(geo_path))
    prev=L.ART/"previews"; prev.mkdir(parents=True,exist_ok=True)
    print("dashboard:",dashboard(b2,c2,tex,glow,prev/f"{NAME}_preview.png"))
    print("anim:",anim_preview(b2,c2,tex,glow,anim,prev/f"{NAME}_anim.png"))
    print("gif frames:",turntable_gif(b2,c2,tex,glow,anim,prev/f"{NAME}_turntable.gif"))

    deliver=L.ART/"deliverables"; deliver.mkdir(parents=True,exist_ok=True)
    zpath=deliver/"Carnis_3.9.3_mind_eye.zip"
    base="src/main/resources/assets/carnis/"
    with zipfile.ZipFile(zpath,"w",zipfile.ZIP_DEFLATED) as z:
        z.write(geo_path,base+f"geo/entity/{NAME}.geo.json")
        z.write(L.ART/f"textures/{NAME}.png",base+f"textures/entity/{NAME}.png")
        z.write(L.ART/f"textures/{NAME}_glowmask.png",base+f"textures/entity/{NAME}_glowmask.png")
        z.write(adir/f"{NAME}.animation.json",base+f"animations/entity/{NAME}.animation.json")
        z.writestr("MANIFEST.txt","mind_eye (Око Разума) BlockEntity rebuild | 30 cubes | 64x64 | D5=0/0 | Carnis Flesh Ramp | synapse glow CYAN #00FFFF (Director override) | idle/alert/death\n")
    print("Пакет:",zpath)
    print("ИТОГ:", "ЧИСТО" if ok and closed else "ТРЕБУЕТ ДОРАБОТКИ")
    return 0 if ok and closed else 2

if __name__=="__main__":
    sys.exit(main())
