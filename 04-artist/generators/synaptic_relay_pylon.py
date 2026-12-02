#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Синаптический Ретранслятор (synaptic_relay_pylon) — РЕД.3 «Нейронные песочные часы» (без левитации).

Директор (ред.3): НИКАКАЯ часть не левитирует — сплошные ступенчатые стены по всем 4 сторонам\n(нет висящих колец), глаз-линза на сплошной костяной крышке, жгут закреплён снизу в ядре и сверху в крышке.\nДиректор (ред.2): убрать «часы» (кольцо точек-циферблата + маятник). Форма = ПЕСОЧНЫЕ ЧАСЫ
(широкий низ → узкая талия → широкий верх), БЕЗ временной метафоры. Бюджет кубов ×2 (56–72).
Контекст: связующий орган между сердцем Улья/мозговым нексусом (низ, корни) и Оком Разума/
Всевидящим Оком (верх, единый приёмный глаз-линза). Механика разрыва связи сохранена.

Канон: GeckoLib 1.12.0 (per-face UV), 64×64 тексель 1:1, inflate 0.02, base Y=0, H~32 (2 блока),
footprint ≤16. Палитра ТЗ: кость #E8DEC8/трещины #4A3C31, плоть #8B1C24/#4A0E13, циан #00FFFF→#00A8FF.
Эмиссив ТОЛЬКО: глаз-линза crown_eye, нервный жгут cord_upper/lower, сигнальные узлы/ганглий.

Иерархия:
  root → base_roots / lower_bulb / waist / upper_bulb(→crown_eye) / neural_cord_anchor(→cord_upper,cord_lower)

Анимации: idle_active (loop 2.5s, дыхание пузырей + пульс глаза + органическое покачивание жгута,
БЕЗ маятника), deactivate (0.6s hold, разрыв), idle_severed (3.0s loop), activate (1.2s → idle_active).
"""
import json, math, sys, zipfile, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hive_art_lib as L
import flesh_palette as F
import geo_render as gr

W = H = 64
NAME = "synaptic_relay_pylon"

BONES = [
    dict(name="root", pivot=[0, 0, 0]),
    dict(name="base_roots", parent="root", pivot=[0, 0, 0]),
    dict(name="lower_bulb", parent="root", pivot=[0, 6, 0]),
    dict(name="waist", parent="root", pivot=[0, 15.5, 0]),
    dict(name="upper_bulb", parent="root", pivot=[0, 24, 0]),
    dict(name="crown_eye", parent="upper_bulb", pivot=[0, 30.5, 0]),
    dict(name="neural_cord_anchor", parent="root", pivot=[0, 22, 0]),
    dict(name="cord_upper", parent="neural_cord_anchor", pivot=[0, 22, 0]),
    dict(name="cord_lower", parent="neural_cord_anchor", pivot=[0, 15, 0]),
]

SPEC = []  # (bone, name, origin, size, inflate, mat)
def add(bone, name, o, s, mat, inf=0.02):
    SPEC.append((bone, name, list(o), list(s), inf, mat))

def wall_stack(bone, tag, profile, thick, mat):
    """СПЛОШНАЯ ступенчатая стена по 4 сторонам (без зазоров по Y) — опора, не левитация.
    profile: список (y0, y1, r). Каждый сегмент опирается на предыдущий (нет висящих колец)."""
    for j,(y0,y1,r) in enumerate(profile):
        h = round(y1-y0, 4)
        add(bone, f"{tag}{j}_n", [-r, y0, -r], [2*r, h, thick], mat)
        add(bone, f"{tag}{j}_s", [-r, y0, r-thick], [2*r, h, thick], mat)
        add(bone, f"{tag}{j}_e", [r-thick, y0, -r+thick], [thick, h, 2*r-2*thick], mat)
        add(bone, f"{tag}{j}_w", [-r, y0, -r+thick], [thick, h, 2*r-2*thick], mat)

# ---- base_roots: кальцинированный диск + когти + корни (к сердцу/нексусу), всё на земле ----
add("base_roots", "root_flare", [-6, 0, -6], [12, 1.6, 12], "bone")
add("base_roots", "muscle_core", [-3, 1.6, -3], [6, 4, 6], "muscle")   # верх Y5.6 — якорь жгута снизу
for i,(sx,sz) in enumerate([(1,-1),(-1,-1),(1,1),(-1,1)]):
    add("base_roots", f"claw_{i}", [sx*4-1.5, 0, sz*5-1.5], [3, 3.4, 3], "bone")
    add("base_roots", f"tendril_{i}", [sx*6-1, 0, sz*6-1], [2, 2.2, 2], "muscle")

# ---- lower_bulb: сплошной широкий низ → талия (ступенчатые стены + мясистые мембраны) ----
wall_stack("lower_bulb", "lo", [(1.6,4.4,7.0),(4.4,7.2,6.0),(7.2,10.0,4.8),(10.0,13.2,3.4)], 1.3, "bone")
for i,(o,s) in enumerate([([-5,3,-6.3],[10,5,0.9]),([-5,3,5.4],[10,5,0.9]),
                          ([5.4,3,-5],[0.9,5,10]),([-6.3,3,-5],[0.9,5,10])]):
    add("lower_bulb", f"mem_lo_{i}", o, s, "flesh")

# ---- waist: сплошной узкий перешеек + нервные ганглии (обхватывают стену) ----
wall_stack("waist", "wa", [(13.2,16.8,2.4)], 1.2, "bone")
add("waist", "nerve_wrap_a", [-2.9, 13.6, -0.6], [1.3, 2.6, 1.2], "node")
add("waist", "nerve_wrap_b", [1.6, 14.2, -0.6], [1.3, 2.6, 1.2], "node")

# ---- upper_bulb: сплошной талия → широкий верх → венец (кость/хитин) ----
wall_stack("upper_bulb", "ua", [(16.8,19.6,3.0),(19.6,22.4,4.6)], 1.3, "bone")
wall_stack("upper_bulb", "ub", [(22.4,25.2,6.0),(25.2,27.6,6.4),(27.6,29.6,4.6)], 1.3, "chitin")
for i,(o,s) in enumerate([([-5.5,20,-6.0],[11,6,0.8]),([-5.5,20,5.2],[11,6,0.8]),
                          ([5.2,20,-5.5],[0.8,6,11]),([-6.0,20,-5.5],[0.8,6,11])]):
    add("upper_bulb", f"mem_up_{i}", o, s, "chitin")

# ---- crown_eye: СПЛОШНАЯ костяная крышка на венце + глаз-линза НА ней (не висит) ----
add("crown_eye", "cap", [-3.8, 29.6, -3.8], [7.6, 0.8, 7.6], "bone")       # опирается на венец U4
add("crown_eye", "iris_ring", [-2.8, 30.4, -2.8], [5.6, 0.6, 5.6], "cyan_lens")  # на крышке
add("crown_eye", "lens", [-2.2, 30.9, -2.2], [4.4, 1.7, 4.4], "cyan_lens")       # на iris

# ---- нервный жгут: закреплён СНИЗУ в muscle_core (Y5.6) и СВЕРХУ в крышке (Y29.6) ----
add("neural_cord_anchor", "ganglion", [-1.3, 14.0, -1.3], [2.6, 2.8, 2.6], "node")  # ганглий на талии
add("cord_upper", "cord_u_main", [-0.7, 15.0, -0.7], [1.4, 14.6, 1.4], "cyan_cord")  # Y15..29.6 → крышка
add("cord_upper", "sig_node_u", [-0.95, 20.5, -0.95], [1.9, 1.6, 1.9], "node")
add("cord_lower", "cord_l_main", [-0.6, 5.6, -0.6], [1.2, 9.6, 1.2], "cyan_cord")    # Y5.6..15.2 → ядро
add("cord_lower", "sig_node_l", [-0.95, 9.0, -0.95], [1.9, 1.6, 1.9], "node")

EMISSIVE_MATS = {"cyan_lens", "cyan_cord", "node"}

def build_cubes():
    cubes = []
    for k, (bone, name, o, s, inf, mat) in enumerate(SPEC):
        ox = round(o[0] + k*0.0073, 4); oz = round(o[2] + k*0.0081, 4)
        oy = round(o[1] + (k*0.0047 if o[1] > 0.5 else 0), 4)
        cubes.append(dict(bone=bone, name=name, origin=[ox, oy, oz], size=list(s),
                          inflate=inf, mat=mat, idx=k))
    return cubes

RAMPS = {
    "bone":   [(0.00,(74,60,49)),(0.35,(120,108,88)),(0.60,(180,168,142)),(0.82,(220,210,186)),(1.00,(232,222,200))],
    "chitin": [(0.00,(40,34,28)),(0.40,(86,76,60)),(0.70,(140,128,104)),(1.00,(196,184,156))],
    "flesh":  [(0.00,(74,14,19)),(0.40,(110,22,30)),(0.70,(139,28,36)),(1.00,(176,44,56))],
    "muscle": [(0.00,(40,8,12)),(0.40,(74,14,19)),(0.70,(100,20,28)),(1.00,(139,28,36))],
    "cyan_lens":[(0.00,(0,90,120)),(0.40,(0,168,255)),(0.75,(0,255,255)),(1.00,(190,255,255))],
    "cyan_cord":[(0.00,(0,70,90)),(0.45,(0,150,170)),(0.80,(0,255,255)),(1.00,(150,255,255))],
    "node":   [(0.00,(0,120,140)),(0.50,(0,220,230)),(1.00,(180,255,255))],
}
def ramp_color(name, t):
    pts = RAMPS[name]; t = max(0.0, min(1.0, t))
    for i in range(len(pts)-1):
        t0,c0 = pts[i]; t1,c1 = pts[i+1]
        if t <= t1:
            f = (t-t0)/max(t1-t0,1e-6)
            return (c0[0]+(c1[0]-c0[0])*f, c0[1]+(c1[1]-c0[1])*f, c0[2]+(c1[2]-c0[2])*f)
    return tuple(float(v) for v in pts[-1][1])

def tone_for(mat, px, py, xx, yy, w, h, idx):
    hf = yy/max(h-1,1); cx,cy = (w-1)/2,(h-1)/2
    sw = F.sinew(px,py,idx); mot = F.fbm(px*0.2,py*0.2,idx+9); vn = F.vein(px,py,idx+50)
    if mat in ("bone","chitin"):
        t = 0.30 + 0.46*hf + 0.10*sw + (mot-0.5)*0.08
        crack = F.vein(px,py,idx+20,scale=0.30,width=0.05)
        if crack > 0.5: t -= 0.40*crack
        if yy > h-2: t = 0.12
    elif mat in ("flesh","muscle"):
        t = 0.28 + 0.30*sw + 0.18*hf + (mot-0.5)*0.10
        if vn > 0.55: t -= 0.20*vn
    elif mat == "cyan_lens":
        r = math.hypot(xx-cx,yy-cy)/max(min(w,h)/2,1)
        t = 0.95 - 0.55*r + (mot-0.5)*0.05
    elif mat == "cyan_cord":
        t = 0.62 + 0.22*math.sin(yy*0.9+idx) + (mot-0.5)*0.06
        if xx in (0,w-1): t -= 0.25
    elif mat == "node":
        r = math.hypot(xx-cx,yy-cy)/max(min(w,h)/2,1)
        t = 0.85 - 0.30*r + (mot-0.5)*0.06
    else:
        t = 0.4 + (mot-0.5)*0.1
    return max(0.0, min(1.0, t))

def paint_group(c, uvmap):
    out = {}; mat = c["mat"]
    for f in gr.FACES:
        u,v,w,h = uvmap[(c["idx"],f)]
        for yy in range(h):
            for xx in range(w):
                px,py = u+xx, v+yy
                if not (0<=px<W and 0<=py<H): continue
                out[(px,py)] = (tone_for(mat,px,py,xx,yy,w,h,c["idx"]), mat, mat in EMISSIVE_MATS)
    return out

def finalize(pixels):
    tex = Image.new("RGBA",(W,H),(0,0,0,0)); tp = tex.load()
    glow = L.new_glow(W,H); gp = glow.load()
    for (px,py),(t,mat,gl) in pixels.items():
        r,g,b = ramp_color(mat, t)
        gn = (F._hash(px,py,7)-0.5)*2.2
        r += gn + (t-0.5)*1.5; g += gn*0.8; b += gn*0.9 - (t-0.5)*1.2
        tp[px,py] = (max(0,min(255,int(round(r)))),max(0,min(255,int(round(g)))),
                     max(0,min(255,int(round(b)))),255)
        if gl: gp[px,py] = L.GLOW+(255,)
    return tex, glow

def pack_grouped(cubes):
    groups = {}
    for c in cubes:
        groups.setdefault((c["mat"], tuple(c["size"])), []).append(c["idx"])
    rects = []; rep_of = {}; idx_group = {}; ground = set()
    for key, idxs in groups.items():
        ridx = idxs[0]; rep_of[key] = ridx
        c = cubes[ridx]; fs = gr.face_sizes(c["size"])
        if c["origin"][1] < 0.5:           # наземные кубы: нижние грани → общий регион земли
            ground.add((ridx,"down"))
        for f in gr.FACES:
            if (ridx,f) in ground: continue
            rects.append(((ridx,f), fs[f][0], fs[f][1]))
        for i in idxs: idx_group[i] = key
    if ground: rects.append((("ground","down"), 12, 3))
    placed, used, overflow = gr.pack_uv(rects, W, H)
    if ground:
        g = placed[("ground","down")]
        for k in ground: placed[k] = g
    uniq = {k:v for k,v in placed.items() if k not in ground and k != ("ground","down")}
    over = gr.uv_overlap(uniq)
    uvmap = {}
    for c in cubes:
        ridx = rep_of[idx_group[c["idx"]]]
        for f in gr.FACES:
            uvmap[(c["idx"],f)] = placed[(ridx,f)]
    return uvmap, used, overflow, over, groups, rep_of

def _kf(times, fn): return {("%.2f"%t): fn(t) for t in times}

def build_animations():
    it = [round(i*0.05,2) for i in range(51)]   # 2.5s @20fps
    Wv = 2*math.pi/2.5
    idle = {"loop": True, "animation_length": 2.5, "bones": {}}
    # органическое покачивание жгута (НЕ маятник): медленная асимметричная волна ±4°
    idle["bones"]["neural_cord_anchor"] = {"rotation": _kf(it, lambda t:[round(2.0*math.sin(Wv*t+0.7),3),0,round(4.0*math.sin(Wv*t),3)])}
    idle["bones"]["lower_bulb"] = {"scale": _kf(it, lambda t:[round(1+0.014*math.sin(Wv*t),4),round(1+0.02*math.sin(Wv*t),4),round(1+0.014*math.sin(Wv*t),4)])}
    idle["bones"]["upper_bulb"] = {"scale": _kf(it, lambda t:[round(1+0.014*math.sin(Wv*t+1.1),4),round(1+0.02*math.sin(Wv*t+1.1),4),round(1+0.014*math.sin(Wv*t+1.1),4)])}
    idle["bones"]["crown_eye"] = {"scale": _kf(it, lambda t:[round(1+0.06*math.sin(2*math.pi*t/1.25),4)]*3)}
    idle["bones"]["cord_upper"] = {"scale": _kf(it, lambda t:[1,round(1+0.03*math.sin(Wv*2*t),4),1])}

    dt = [0.0,0.1,0.25,0.4,0.6]
    deact = {"loop": False, "animation_length": 0.6, "bones": {}}
    ux = {0.0:0,0.1:-15,0.25:-45,0.4:-55,0.6:-55}; uy = {0.0:0,0.1:1,0.25:3,0.4:4,0.6:4}
    us = {0.0:1,0.1:0.9,0.25:0.7,0.4:0.6,0.6:0.6}
    deact["bones"]["cord_upper"] = {"rotation":{("%.2f"%t):[ux[t],0,0] for t in dt},
        "position":{("%.2f"%t):[0,uy[t],0] for t in dt}, "scale":{("%.2f"%t):[1,us[t],1] for t in dt}}
    lx = {0.0:0,0.1:10,0.25:25,0.4:30,0.6:30}; ly = {0.0:0,0.1:-1,0.25:-2.5,0.4:-3,0.6:-3}
    deact["bones"]["cord_lower"] = {"rotation":{("%.2f"%t):[lx[t],0,0] for t in dt},
        "position":{("%.2f"%t):[0,ly[t],0] for t in dt}}
    ds = {0.0:1,0.1:1.1,0.25:0.4,0.4:0.05,0.6:0.05}; dz = {0.0:0,0.1:8,0.25:-6,0.4:0,0.6:0}
    deact["bones"]["crown_eye"] = {"scale":{("%.2f"%t):[ds[t]]*3 for t in dt},
        "rotation":{("%.2f"%t):[0,0,dz[t]] for t in dt}}
    deact["bones"]["neural_cord_anchor"] = {"rotation":{("%.2f"%t):[0,0,0] for t in dt}}

    st = [round(i*0.1,2) for i in range(31)]
    def twitch(t):
        for c,a in ((0.7,6),(1.9,-5)):
            if abs(t-c) < 0.10: return a
        return 0
    sev = {"loop": True, "animation_length": 3.0, "bones": {}}
    sev["bones"]["cord_upper"] = {"rotation":_kf(st, lambda t:[-55,0,twitch(t)]),
        "position":_kf(st, lambda t:[0,4,0]), "scale":_kf(st, lambda t:[1,0.6,1])}
    sev["bones"]["cord_lower"] = {"rotation":_kf(st, lambda t:[30,0,round(1.5*math.sin(2*math.pi*t/3.0),3)]),
        "position":_kf(st, lambda t:[0,-3,0])}
    sev["bones"]["crown_eye"] = {"scale":_kf(st, lambda t:[0.05]*3)}
    sev["bones"]["neural_cord_anchor"] = {"rotation":_kf(st, lambda t:[0,0,0])}

    at = [0.0,0.2,0.5,0.8,1.0,1.2]
    act = {"loop": False, "animation_length": 1.2, "bones": {}}
    aux = {0.0:-55,0.2:-40,0.5:-15,0.8:0,1.0:3,1.2:0}; auy = {0.0:4,0.2:3,0.5:1,0.8:0,1.0:0,1.2:0}
    aus = {0.0:0.6,0.2:0.75,0.5:0.95,0.8:1,1.0:1.03,1.2:1}
    act["bones"]["cord_upper"] = {"rotation":{("%.2f"%t):[aux[t],0,0] for t in at},
        "position":{("%.2f"%t):[0,auy[t],0] for t in at}, "scale":{("%.2f"%t):[1,aus[t],1] for t in at}}
    alx = {0.0:30,0.2:22,0.5:8,0.8:0,1.0:-2,1.2:0}; aly = {0.0:-3,0.2:-2,0.5:-0.5,0.8:0,1.0:0,1.2:0}
    act["bones"]["cord_lower"] = {"rotation":{("%.2f"%t):[alx[t],0,0] for t in at},
        "position":{("%.2f"%t):[0,aly[t],0] for t in at}}
    ads = {0.0:0.05,0.2:0.2,0.5:0.7,0.8:1.15,1.0:1.05,1.2:1}
    act["bones"]["crown_eye"] = {"scale":{("%.2f"%t):[ads[t]]*3 for t in at}}
    arz = {0.0:0,0.2:0,0.5:0,0.8:0,1.0:5,1.2:0}
    act["bones"]["neural_cord_anchor"] = {"rotation":{("%.2f"%t):[0,0,arz[t]] for t in at}}

    return {"format_version":"1.8.0","animations":{
        f"animation.{NAME}.idle_active": idle, f"animation.{NAME}.deactivate": deact,
        f"animation.{NAME}.idle_severed": sev, f"animation.{NAME}.activate": act}}

def pose_at(anim, name, t):
    out = {}
    for bn,ch in anim["animations"][name]["bones"].items():
        out[bn] = {}; key = "%.2f"%t
        for kind,kf in ch.items():
            if key in kf: out[bn][kind] = kf[key]
            else:
                ks = sorted(float(k) for k in kf); prev = [k for k in ks if k<=t]
                if prev: out[bn][kind] = kf["%.2f"%prev[-1]]
    return out

def dashboard(bones,cubes,tex,glow,path,ncubes):
    S=220
    views=[L.render(bones,cubes,tex,glow,yaw=y,canvas=S,ppu=S/34,boost=1.0) for y in range(0,360,45)]
    crown=[c for c in cubes if c["bone"]=="crown_eye"]
    zoom=L.render(bones,crown,tex,glow,yaw=200,canvas=S,ppu=34,boost=1.3)
    atlas=tex.resize((S,S),Image.NEAREST).convert("RGB")
    gmask=glow.resize((S,S),Image.NEAREST).convert("RGB")
    panels=views+[zoom,atlas,gmask]
    labels=[f"yaw {y}°" for y in range(0,360,45)]+["crown eye zoom","diffuse 64×64","glowmask CYAN"]
    cols=5; rows=(len(panels)+cols-1)//cols; lab=22
    dash=Image.new("RGB",(cols*S,rows*(S+lab)+26),(14,12,18)); d=ImageDraw.Draw(dash)
    d.text((8,5),f"{NAME} rev3 | hourglass relay (no levitation) | {ncubes} cubes | D5=0/0 | bone/flesh/cyan | glow CYAN #00FFFF",fill=(235,225,225),font=L.font(15))
    for i,im in enumerate(panels):
        x=(i%cols)*S; y=26+(i//cols)*(S+lab)
        dash.paste(im,(x,y)); d.text((x+6,y+S+4),labels[i],fill=(180,170,175),font=L.font(12))
    dash.save(path); return dash.size

def anim_preview(bones,cubes,tex,glow,anim,path):
    panels=[("idle_active t=0.6 (breathe)",f"animation.{NAME}.idle_active",0.6),
            ("deactivate t=0.6 (severed)",f"animation.{NAME}.deactivate",0.6),
            ("idle_severed t=0.7 (twitch)",f"animation.{NAME}.idle_severed",0.7),
            ("activate t=0.8 (re-weave)",f"animation.{NAME}.activate",0.8),
            ("activate t=1.2 (restored)",f"animation.{NAME}.activate",1.2)]
    S=240
    dash=Image.new("RGB",(S*len(panels),S+30),(14,12,18)); d=ImageDraw.Draw(dash)
    for i,(lab,name,t) in enumerate(panels):
        im=L.render(bones,cubes,tex,glow,yaw=200,canvas=S,ppu=S/34,boost=1.0,anim=pose_at(anim,name,t))
        dash.paste(im,(i*S,0)); d.text((i*S+6,S+6),lab,fill=(210,200,200),font=L.font(13))
    dash.save(path); return dash.size

def turntable_gif(bones,cubes,tex,glow,anim,path):
    frames=[]; S=240
    for i in range(25):
        yaw=i*14.4; t=(i/25)*2.5
        im=L.render(bones,cubes,tex,glow,yaw=yaw,canvas=S,ppu=S/34,boost=1.1,anim=pose_at(anim,f"animation.{NAME}.idle_active",t))
        frames.append(im)
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=90,loop=0,optimize=True)
    return len(frames)

def main():
    cubes=build_cubes()
    print("кубов: %d, костей: %d"%(len(cubes),len(BONES)))
    assert 56<=len(cubes)<=72, "бюджет кубов 56–72 (×2)"
    uvmap,used,overflow,over,groups,rep_of=pack_grouped(cubes)
    geo=L.make_geo(f"geometry.carnis.{NAME}",BONES,cubes,uvmap,W,H,vb_w=2.5,vb_h=3.0,vb_off=(0,1.2,0))
    geo_path=L.write_geo(geo,NAME)
    lo=np.min([c["origin"] for c in cubes],axis=0); hi=np.max([np.array(c["origin"])+c["size"] for c in cubes],axis=0)
    print("raw габарит: Ш×Г×В = %.1f×%.1f×%.1f, baseY=%.2f"%(hi[0]-lo[0],hi[2]-lo[2],hi[1]-lo[1],lo[1]))
    pixels={}
    for key,ridx in rep_of.items():
        pixels.update(paint_group(cubes[ridx],uvmap))
    tex,glow=finalize(pixels)
    L.attach_uv(cubes,uvmap)
    L.save_tex(tex,glow,NAME)
    ok,vis,dead=L.report_gate(NAME,geo_path,tex,glow,used,W*H,overflow,over)
    assert (hi[1]-lo[1])>=30, "высота >=30"
    assert abs(lo[1])<0.05, "base Y=0"
    assert (hi[0]-lo[0])<=16.5 and (hi[2]-lo[2])<=16.5, "footprint <=16"

    anim=build_animations()
    adir=L.ART/"animations"; adir.mkdir(parents=True,exist_ok=True)
    (adir/f"{NAME}.animation.json").write_text(json.dumps(anim,ensure_ascii=False,indent=2),encoding="utf-8")
    idle=anim["animations"][f"animation.{NAME}.idle_active"]
    closed=all(list(ch.values())[0]==list(ch.values())[-1] for b in idle["bones"].values() for ch in b.values())
    sev=anim["animations"][f"animation.{NAME}.idle_severed"]
    sev_closed=all(list(ch.values())[0]==list(ch.values())[-1] for b in sev["bones"].values() for ch in b.values())
    print("Анимации:",list(anim["animations"]),"| idle замкнут=",closed,"| severed замкнут=",sev_closed)

    b2,c2,_=gr.load_geo(str(geo_path))
    prev=L.ART/"previews"; prev.mkdir(parents=True,exist_ok=True)
    print("dashboard:",dashboard(b2,c2,tex,glow,prev/f"{NAME}_preview.png",len(cubes)))
    print("anim:",anim_preview(b2,c2,tex,glow,anim,prev/f"{NAME}_anim.png"))
    print("gif frames:",turntable_gif(b2,c2,tex,glow,anim,prev/f"{NAME}_turntable.gif"))

    deliver=L.ART/"deliverables"; deliver.mkdir(parents=True,exist_ok=True)
    zpath=deliver/f"Carnis_{NAME}.zip"
    base="src/main/resources/assets/carnis/"
    with zipfile.ZipFile(zpath,"w",zipfile.ZIP_DEFLATED) as z:
        z.write(geo_path,base+f"geo/block/{NAME}.geo.json")
        z.write(L.ART/f"textures/{NAME}.png",base+f"textures/block/{NAME}.png")
        z.write(L.ART/f"textures/{NAME}_e.png",base+f"textures/block/{NAME}_e.png")
        z.write(L.ART/f"textures/{NAME}_glowmask.png",base+f"textures/block/{NAME}_glowmask.png")
        z.write(adir/f"{NAME}.animation.json",base+f"animations/block/{NAME}.animation.json")
        z.writestr("MANIFEST.txt",f"{NAME} rev2 (hourglass relay) | {len(cubes)} cubes | 64x64 | D5=0/0 | glow CYAN #00FFFF | idle_active/deactivate/idle_severed/activate\n")
    sha=hashlib.sha256(zpath.read_bytes()).hexdigest()
    print("Пакет:",zpath.name,"байт:",zpath.stat().st_size,"SHA-256:",sha)
    print("ИТОГ:", "ЧИСТО" if ok and closed and sev_closed else "ТРЕБУЕТ ДОРАБОТКИ")
    return 0 if ok and closed and sev_closed else 2

if __name__=="__main__":
    sys.exit(main())
