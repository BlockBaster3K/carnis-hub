#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Синаптический Ретранслятор (synaptic_relay_pylon) — «Биологические напольные часы».

BlockEntity Улья, 2 блока высотой, footprint 1×1. Кость/хитин + мышца + циан-нерв.
Канон: GeckoLib format_version 1.12.0 (per-face UV), 64×64 тексель 1:1, 28–36 кубов,
inflate 0.02 на слоях, base Y=0. Палитра ТЗ: кость #E8DEC8 / трещины #4A3C31,
плоть #8B1C24 / #4A0E13, синаптический циан #00FFFF→#00A8FF (директива PALETTE.md §0).
Эмиссив ТОЛЬКО: линза dial_core, нить маятника (cord_upper/lower), сенсорные узлы циферблата.

Иерархия (для механики разрыва):
  root → base_roots / rib_cage / clock_crown(→dial_core) / neural_cord_anchor(→cord_upper,cord_lower)

Анимации (synaptic_relay_pylon.animation.json):
  idle_active (loop 2.5s) — дыхание рёбер + маятник ±15° roll + пульс линзы;
  deactivate  (one-shot 0.6s, hold) — разрыв: cord_upper вверх/скручивается, cord_lower падает, линза гаснет;
  idle_severed(loop 3.0s) — культя подёргивается, маятник мёртв, эмиссив выключен (состояние рендера);
  activate    (one-shot 1.2s → idle_active) — концы срастаются, вспышка циан в циферблат.

Выход: models/synaptic_relay_pylon.geo.json, textures/synaptic_relay_pylon{,_e,_glowmask}.png,
animations/synaptic_relay_pylon.animation.json, previews (dashboard+anim+turntable.gif), ZIP, отчёт.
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

# ---------------- кости (иерархия ТЗ §3) ----------------
BONES = [
    dict(name="root", pivot=[0, 0, 0]),
    dict(name="base_roots", parent="root", pivot=[0, 0, 0]),
    dict(name="rib_cage", parent="root", pivot=[0, 8, 0]),
    dict(name="clock_crown", parent="root", pivot=[0, 22, 0]),
    dict(name="dial_core", parent="clock_crown", pivot=[0, 28.5, -6.0]),
    dict(name="neural_cord_anchor", parent="root", pivot=[0, 22, 0]),
    dict(name="cord_upper", parent="neural_cord_anchor", pivot=[0, 22, 0]),
    dict(name="cord_lower", parent="neural_cord_anchor", pivot=[0, 14, 0]),
]

# ---------------- кубы: (bone, name, origin, size, inflate, mat) ----------------
# mat ∈ bone/chitin/flesh/muscle/cyan_lens/cyan_cord/node ; эмиссив = cyan_* / node.
SPEC = [
    # --- base_roots (Y0..8): кальцинированные когти вокруг тёмного мышечного ствола ---
    ("base_roots", "root_flare",  [-5, 0, -5],      [10, 1.6, 10], 0.02, "bone"),
    ("base_roots", "muscle_trunk",[-3, 1.6, -3],    [6, 6.4, 6],   0.02, "muscle"),
    ("base_roots", "claw_ne",     [3, 0, -6],       [3, 3.6, 3],   0.02, "bone"),
    ("base_roots", "claw_nw",     [-6, 0, -6],      [3, 3.6, 3],   0.02, "bone"),
    ("base_roots", "claw_se",     [3, 0, 3],        [3, 3.6, 3],   0.02, "bone"),
    ("base_roots", "claw_sw",     [-6, 0, 3],       [3, 3.6, 3],   0.02, "bone"),
    # --- rib_cage (Y8..22): открытая клетка из оссифицированных рёбер ---
    ("rib_cage", "pillar_ne",     [4.5, 8, -5.5],   [2, 14, 2],    0.02, "bone"),
    ("rib_cage", "pillar_nw",     [-6.5, 8, -5.5],  [2, 14, 2],    0.02, "bone"),
    ("rib_cage", "pillar_se",     [4.5, 8, 3.5],    [2, 14, 2],    0.02, "bone"),
    ("rib_cage", "pillar_sw",     [-6.5, 8, 3.5],   [2, 14, 2],    0.02, "bone"),
    ("rib_cage", "rib_n",         [-6, 13.5, -5.5], [12, 1.6, 1.6],0.02, "bone"),
    ("rib_cage", "rib_s",         [-6, 13.5, 3.9],  [12, 1.6, 1.6],0.02, "bone"),
    ("rib_cage", "rib_e",         [4.9, 17.5, -4],  [1.6, 1.6, 8], 0.02, "bone"),
    ("rib_cage", "rib_w",         [-6.5, 17.5, -4], [1.6, 1.6, 8], 0.02, "bone"),
    # --- clock_crown (Y22..34): гребень хитина/кости + круглый нейронный циферблат ---
    ("clock_crown", "crown_base", [-6, 22, -6],     [12, 2, 12],   0.02, "bone"),
    ("clock_crown", "crest_n",    [-5, 24, -6.2],   [10, 7, 1.6],  0.02, "chitin"),
    ("clock_crown", "crest_s",    [-5, 24, 4.6],    [10, 7, 1.6],  0.02, "chitin"),
    ("clock_crown", "crest_e",    [4.6, 24, -5],    [1.6, 7, 10],  0.02, "chitin"),
    ("clock_crown", "crest_w",    [-6.2, 24, -5],   [1.6, 7, 10],  0.02, "chitin"),
    # --- dial_core: центральная кристаллическая циан-линза ---
    ("dial_core", "lens",         [-1.8, 26.7, -6.8],[3.6, 3.6, 1.4],0.02,"cyan_lens"),
    # --- neural_cord_anchor: верхняя точка подвеса ---
    ("neural_cord_anchor", "anchor_knob", [-1.5, 21, -1.5],[3, 2, 3],0.02,"muscle"),
    # --- cord_upper: верхняя половина светящейся нити ---
    ("cord_upper", "cord_u_main", [-0.7, 15, -0.7], [1.4, 7, 1.4], 0.02, "cyan_cord"),
    ("cord_upper", "cord_u_taper",[-0.5, 13.8, -0.5],[1.0, 1.4, 1.0],0.02,"cyan_cord"),
    # --- cord_lower: нижняя половина + окулярный груз маятника (в клетке Y8..22) ---
    ("cord_lower", "cord_l_main", [-0.6, 11.0, -0.6],[1.2, 3.5, 1.2],0.02,"cyan_cord"),
    ("cord_lower", "bulb",        [-1.6, 9.2, -1.6],[3.2, 2.4, 3.2],0.02,"node"),
    ("cord_lower", "bulb_tip",    [-0.8, 8.6, -0.8],[1.6, 1.0, 1.6],0.02,"cyan_lens"),
]
# 7 сенсорных узлов циферблата (кольцо вокруг линзы, фронтальная плоскость Z-)
for k in range(7):
    ang = k * 2 * math.pi / 7
    x = 3.7 * math.sin(ang); y = 28.5 + 3.7 * math.cos(ang)
    SPEC.append(("clock_crown", f"dial_node_{k}", [round(x-0.5,3), round(y-0.5,3), -6.6],
                 [1, 1, 1], 0.02, "node"))

EMISSIVE_MATS = {"cyan_lens", "cyan_cord", "node"}

def build_cubes():
    cubes = []
    for k, (bone, name, o, s, inf, mat) in enumerate(SPEC):
        ox = round(o[0] + k*0.0073, 4); oz = round(o[2] + k*0.0081, 4)
        oy = round(o[1] + (k*0.0047 if o[1] > 0.5 else 0), 4)
        cubes.append(dict(bone=bone, name=name, origin=[ox, oy, oz], size=list(s),
                          inflate=inf, mat=mat, idx=k))
    return cubes

# ---------------- палитра ТЗ (непрерывные рампы) ----------------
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
        if crack > 0.5: t -= 0.40*crack          # тёмные кальцинированные трещины #4A3C31
        if yy > h-2: t = 0.12                      # тёмный базальный воротник
    elif mat in ("flesh","muscle"):
        t = 0.28 + 0.30*sw + 0.18*hf + (mot-0.5)*0.10
        if vn > 0.55: t -= 0.20*vn
    elif mat == "cyan_lens":
        r = math.hypot(xx-cx,yy-cy)/max(min(w,h)/2,1)
        t = 0.95 - 0.55*r + (mot-0.5)*0.05
    elif mat == "cyan_cord":
        t = 0.62 + 0.22*math.sin(yy*0.9+idx) + (mot-0.5)*0.06
        if xx in (0,w-1): t -= 0.25                # тёмные кромки нити
    elif mat == "node":
        r = math.hypot(xx-cx,yy-cy)/max(min(w,h)/2,1)
        t = 0.85 - 0.30*r + (mot-0.5)*0.06
    else:
        t = 0.4 + (mot-0.5)*0.1
    return max(0.0, min(1.0, t))

def paint_group(c, uvmap):
    """Рисует.region одной группы (mat+size) в атлас; возвращает dict px→(tone,mat,glow)."""
    out = {}
    mat = c["mat"]
    for f in gr.FACES:
        u,v,w,h = uvmap[(c["idx"],f)]
        for yy in range(h):
            for xx in range(w):
                px,py = u+xx, v+yy
                if not (0<=px<W and 0<=py<H): continue
                t = tone_for(mat, px, py, xx, yy, w, h, c["idx"])
                glow = mat in EMISSIVE_MATS
                out[(px,py)] = (t, mat, glow)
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

# ---------------- UV: группировка одинаковых (mat,size) → общий регион ----------------
def pack_grouped(cubes):
    groups = {}
    for c in cubes:
        groups.setdefault((c["mat"], tuple(c["size"])), []).append(c["idx"])
    rects = []; rep_of = {}; idx_group = {}
    for key, idxs in groups.items():
        ridx = idxs[0]; rep_of[key] = ridx
        c = cubes[ridx]; fs = gr.face_sizes(c["size"])
        for f in gr.FACES:
            rects.append(((ridx,f), fs[f][0], fs[f][1]))
        for i in idxs: idx_group[i] = key
    placed, used, overflow = gr.pack_uv(rects, W, H)
    over = gr.uv_overlap(placed)
    uvmap = {}
    for c in cubes:
        ridx = rep_of[idx_group[c["idx"]]]
        for f in gr.FACES:
            uvmap[(c["idx"],f)] = placed[(ridx,f)]
    return uvmap, used, overflow, over, groups, rep_of

# ---------------- анимации ----------------
def _kf(times, fn): return {("%.2f"%t): fn(t) for t in times}

def build_animations():
    it = [round(i*0.05,2) for i in range(51)]   # 2.5s @20fps
    Wv = 2*math.pi/2.5
    idle = {"loop": True, "animation_length": 2.5, "bones": {}}
    idle["bones"]["neural_cord_anchor"] = {"rotation": _kf(it, lambda t:[0,0,round(15*math.sin(Wv*t),3)])}
    idle["bones"]["cord_lower"] = {"rotation": _kf(it, lambda t:[0,0,round(4*math.sin(Wv*t-0.4),3)])}
    idle["bones"]["rib_cage"] = {
        "rotation": _kf(it, lambda t:[round(1.5*math.sin(Wv*t),3),0,0]),
        "scale": _kf(it, lambda t:[round(1+0.012*math.sin(Wv*t),4),round(1+0.018*math.sin(Wv*t),4),round(1+0.012*math.sin(Wv*t),4)])}
    idle["bones"]["dial_core"] = {"scale": _kf(it, lambda t:[round(1+0.06*math.sin(2*math.pi*t/1.25),4)]*3)}

    # deactivate: разрыв (one-shot 0.6s, hold last)
    dt = [0.0,0.1,0.25,0.4,0.6]
    deact = {"loop": False, "animation_length": 0.6, "bones": {}}
    ux = {0.0:0,0.1:-15,0.25:-45,0.4:-55,0.6:-55}; uy = {0.0:0,0.1:1,0.25:3,0.4:4,0.6:4}
    us = {0.0:1,0.1:0.9,0.25:0.7,0.4:0.6,0.6:0.6}
    deact["bones"]["cord_upper"] = {
        "rotation": {("%.2f"%t):[ux[t],0,0] for t in dt},
        "position": {("%.2f"%t):[0,uy[t],0] for t in dt},
        "scale": {("%.2f"%t):[1,us[t],1] for t in dt}}
    lx = {0.0:0,0.1:10,0.25:25,0.4:30,0.6:30}; ly = {0.0:0,0.1:-1,0.25:-2.5,0.4:-3,0.6:-3}
    deact["bones"]["cord_lower"] = {
        "rotation": {("%.2f"%t):[lx[t],0,0] for t in dt},
        "position": {("%.2f"%t):[0,ly[t],0] for t in dt}}
    ds = {0.0:1,0.1:1.1,0.25:0.4,0.4:0.05,0.6:0.05}; dz = {0.0:0,0.1:8,0.25:-6,0.4:0,0.6:0}
    deact["bones"]["dial_core"] = {
        "scale": {("%.2f"%t):[ds[t]]*3 for t in dt},
        "rotation": {("%.2f"%t):[0,0,dz[t]] for t in dt}}
    deact["bones"]["neural_cord_anchor"] = {"rotation": {("%.2f"%t):[0,0,0] for t in dt}}

    # idle_severed: мёртвый маятник + слабые подёргивания культи (loop 3.0s)
    st = [round(i*0.1,2) for i in range(31)]
    def twitch(t):
        for c,a in ((0.7,6),(1.9,-5)):
            if abs(t-c) < 0.10: return a
        return 0
    sev = {"loop": True, "animation_length": 3.0, "bones": {}}
    sev["bones"]["cord_upper"] = {
        "rotation": _kf(st, lambda t:[-55,0,twitch(t)]),
        "position": _kf(st, lambda t:[0,4,0]),
        "scale": _kf(st, lambda t:[1,0.6,1])}
    sev["bones"]["cord_lower"] = {
        "rotation": _kf(st, lambda t:[30,0,round(1.5*math.sin(2*math.pi*t/3.0),3)]),
        "position": _kf(st, lambda t:[0,-3,0])}
    sev["bones"]["dial_core"] = {"scale": _kf(st, lambda t:[0.05]*3)}
    sev["bones"]["neural_cord_anchor"] = {"rotation": _kf(st, lambda t:[0,0,0])}

    # activate: срастание + вспышка (one-shot 1.2s → idle_active)
    at = [0.0,0.2,0.5,0.8,1.0,1.2]
    act = {"loop": False, "animation_length": 1.2, "bones": {}}
    aux = {0.0:-55,0.2:-40,0.5:-15,0.8:0,1.0:3,1.2:0}; auy = {0.0:4,0.2:3,0.5:1,0.8:0,1.0:0,1.2:0}
    aus = {0.0:0.6,0.2:0.75,0.5:0.95,0.8:1,1.0:1.03,1.2:1}
    act["bones"]["cord_upper"] = {
        "rotation": {("%.2f"%t):[aux[t],0,0] for t in at},
        "position": {("%.2f"%t):[0,auy[t],0] for t in at},
        "scale": {("%.2f"%t):[1,aus[t],1] for t in at}}
    alx = {0.0:30,0.2:22,0.5:8,0.8:0,1.0:-2,1.2:0}; aly = {0.0:-3,0.2:-2,0.5:-0.5,0.8:0,1.0:0,1.2:0}
    act["bones"]["cord_lower"] = {
        "rotation": {("%.2f"%t):[alx[t],0,0] for t in at},
        "position": {("%.2f"%t):[0,aly[t],0] for t in at}}
    ads = {0.0:0.05,0.2:0.2,0.5:0.7,0.8:1.15,1.0:1.05,1.2:1}
    act["bones"]["dial_core"] = {"scale": {("%.2f"%t):[ads[t]]*3 for t in at}}
    arz = {0.0:0,0.2:0,0.5:0,0.8:0,1.0:8,1.2:0}
    act["bones"]["neural_cord_anchor"] = {"rotation": {("%.2f"%t):[0,0,arz[t]] for t in at}}

    return {"format_version":"1.8.0","animations":{
        f"animation.{NAME}.idle_active": idle,
        f"animation.{NAME}.deactivate": deact,
        f"animation.{NAME}.idle_severed": sev,
        f"animation.{NAME}.activate": act}}

def pose_at(anim, name, t):
    out = {}
    for bn,ch in anim["animations"][name]["bones"].items():
        out[bn] = {}
        key = "%.2f"%t
        for kind,kf in ch.items():
            if key in kf: out[bn][kind] = kf[key]
            else:
                ks = sorted(float(k) for k in kf); prev = [k for k in ks if k<=t]
                if prev: out[bn][kind] = kf["%.2f"%prev[-1]]
    return out

# ---------------- превью ----------------
def dashboard(bones,cubes,tex,glow,path,ncubes):
    S=220
    views=[L.render(bones,cubes,tex,glow,yaw=y,canvas=S,ppu=S/34,boost=1.0) for y in range(0,360,45)]
    crown=[c for c in cubes if c["bone"] in ("clock_crown","dial_core")]
    zoom=L.render(bones,crown,tex,glow,yaw=200,canvas=S,ppu=34,boost=1.3)
    atlas=tex.resize((S,S),Image.NEAREST).convert("RGB")
    gmask=glow.resize((S,S),Image.NEAREST).convert("RGB")
    panels=views+[zoom,atlas,gmask]
    labels=[f"yaw {y}°" for y in range(0,360,45)]+["crown zoom (dial+lens)","diffuse 64×64","glowmask CYAN"]
    cols=5; rows=(len(panels)+cols-1)//cols; lab=22
    dash=Image.new("RGB",(cols*S,rows*(S+lab)+26),(14,12,18)); d=ImageDraw.Draw(dash)
    d.text((8,5),f"{NAME} | BlockEntity 2-block | {ncubes} cubes | D5=0/0 | bone/flesh/cyan | synapse glow CYAN #00FFFF",fill=(235,225,225),font=L.font(15))
    for i,im in enumerate(panels):
        x=(i%cols)*S; y=26+(i//cols)*(S+lab)
        dash.paste(im,(x,y)); d.text((x+6,y+S+4),labels[i],fill=(180,170,175),font=L.font(12))
    dash.save(path); return dash.size

def anim_preview(bones,cubes,tex,glow,anim,path):
    panels=[("idle_active t=0.6 (swing)",f"animation.{NAME}.idle_active",0.6),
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
    assert 28<=len(cubes)<=36, "бюджет кубов 28–36"
    uvmap,used,overflow,over,groups,rep_of=pack_grouped(cubes)
    geo=L.make_geo(f"geometry.carnis.{NAME}",BONES,cubes,uvmap,W,H,vb_w=2.5,vb_h=3.0,vb_off=(0,1.2,0))
    geo_path=L.write_geo(geo,NAME)
    lo=np.min([c["origin"] for c in cubes],axis=0); hi=np.max([np.array(c["origin"])+c["size"] for c in cubes],axis=0)
    print("raw габарит: Ш×Г×В = %.1f×%.1f×%.1f, baseY=%.2f"%(hi[0]-lo[0],hi[2]-lo[2],hi[1]-lo[1],lo[1]))
    # paint per group template
    pixels={}
    for key,ridx in rep_of.items():
        pixels.update(paint_group(cubes[ridx],uvmap))
    tex,glow=finalize(pixels)
    L.attach_uv(cubes,uvmap)
    L.save_tex(tex,glow,NAME)
    ok,vis,dead=L.report_gate(NAME,geo_path,tex,glow,used,W*H,overflow,over)
    assert (hi[1]-lo[1])>=30, "высота >=30 (2 блока)"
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
        z.writestr("MANIFEST.txt",f"{NAME} (Synaptic Relay Pylon) BlockEntity | {len(cubes)} cubes | 64x64 | D5=0/0 | bone/flesh/cyan | synapse glow CYAN #00FFFF | idle_active/deactivate/idle_severed/activate\n")
    sha=hashlib.sha256(zpath.read_bytes()).hexdigest()
    print("Пакет:",zpath.name,"байт:",zpath.stat().st_size,"SHA-256:",sha)
    print("ИТОГ:", "ЧИСТО" if ok and closed and sev_closed else "ТРЕБУЕТ ДОРАБОТКИ")
    return 0 if ok and closed and sev_closed else 2

if __name__=="__main__":
    sys.exit(main())
