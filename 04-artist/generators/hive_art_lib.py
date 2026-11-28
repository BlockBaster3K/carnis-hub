#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Общая библиотека художеств Улья (mind_eye / spore_sprout / pustule_cluster / nerve_moss).

Канон: format_version 1.12.0 (per-face UV), тексель 1:1, палитра PALETTE.md (7 цветов),
ЦИАН-свечение синапсов/узлов (0,255,255) — прямая директива Директора (как cerebral_nexus,
догма GENESIS §6; осознанное исключение из Р-3 для нексус-подобных узлов Улья).
D5-чистая геометрия (0 видимых компланарных пар + 0 мёртвых кубов), inflate на слоях.
"""
from __future__ import annotations
import importlib.util, json, math, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "04-artist"
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr  # noqa: E402

BASELINE = [(84,40,54),(104,47,64),(157,80,94),(161,90,96),(179,106,105),(196,126,119),(209,144,130)]
GLOW = (0,255,255)  # ЦИАН — директива Директора для синапсов/узлов Улья

def font(sz):
    try: return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except Exception: return ImageFont.load_default()

def hash_noise(x, y, salt=0):
    h = (x*73856093) ^ (y*19349663) ^ (salt*83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

def pack_uv_for(cubes, W, H, ground=()):
    """Упаковка всех граней кубов (тексель 1:1). ground — ключи (idx,'down'), общий регион земли."""
    rects = []
    if ground:
        rects.append((("ground","down"), 16, 4))
    for c in cubes:
        fs = gr.face_sizes(c["size"])
        for f in gr.FACES:
            if (c["idx"], f) in ground:
                continue
            rects.append(((c["idx"], f), fs[f][0], fs[f][1]))
    uvmap, used, overflow = gr.pack_uv(rects, W, H)
    if ground:
        g = uvmap[("ground","down")]
        for k in ground:
            uvmap[k] = g
    uniq = {k: v for k, v in uvmap.items() if k not in ground and k != ("ground","down")}
    over = gr.uv_overlap(uniq)
    return uvmap, used, overflow, over

def make_geo(identifier, bones, cubes, uvmap, W, H, vb_w=2, vb_h=2.5, vb_off=(0,1,0)):
    bj = []
    for b in bones:
        d = {"name": b["name"], "pivot": b["pivot"]}
        if b.get("parent"): d["parent"] = b["parent"]
        if b.get("rotation"): d["rotation"] = b["rotation"]
        bc = []
        for c in cubes:
            if c["bone"] != b["name"]: continue
            uv = {}
            for f in gr.FACES:
                u,v,w,h = uvmap[(c["idx"], f)]
                uv[f] = {"uv":[u,v], "uv_size":[w,h]}
            cube = {"origin": c["origin"], "size": c["size"], "uv": uv}
            if c.get("inflate"): cube["inflate"] = c["inflate"]
            bc.append(cube)
        if bc: d["cubes"] = bc
        bj.append(d)
    return {"format_version":"1.12.0", "minecraft:geometry":[{
        "description":{"identifier":identifier, "texture_width":W, "texture_height":H,
                       "visible_bounds_width":vb_w, "visible_bounds_height":vb_h,
                       "visible_bounds_offset":list(vb_off)}, "bones":bj}]}

def d5_check(geo_path):
    spec = importlib.util.spec_from_file_location("geo_pairs_d5", ROOT/"02-reviewer/tools/geo_pairs_d5.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    cubes = mod.load_cubes(str(geo_path))
    pairs = mod.classify(mod.find_pairs(cubes), cubes)
    visible = [p for p in pairs if p["class"]=="ВИДИМАЯ"]
    dead = mod.dead_cubes(cubes)
    return visible, dead, pairs, cubes

def quantize_tex(tone, W, H, alpha=None):
    """tone: HxW float (nan=пусто). Квантиль → 7 BASELINE. alpha: HxW bool (cutout)."""
    mask = ~np.isnan(tone)
    if alpha is not None: mask = mask & alpha
    vals = tone[mask]
    order = np.argsort(vals, kind="stable")
    ranks = np.empty(len(vals), dtype=int)
    ranks[order] = np.arange(len(vals))*7//max(len(vals),1)
    idximg = np.zeros((H,W), dtype=int); idximg[mask] = ranks
    tex = Image.new("RGBA",(W,H),(0,0,0,0)); tp = tex.load()
    for y in range(H):
        for x in range(W):
            if mask[y,x]: tp[x,y] = BASELINE[idximg[y,x]]+(255,)
    return tex

def new_glow(W,H): return Image.new("RGBA",(W,H),(0,0,0,0))

def tex_stats(tex, glow):
    from collections import Counter
    op = [p[:3] for p in tex.getdata() if p[3]>0]
    cnt = Counter(op); top = cnt.most_common(1)[0] if op else ((0,0,0),0)
    alphas = sorted({p[3] for p in tex.getdata()})
    gop = {p[:3] for p in glow.getdata() if p[3]>0}
    gpx = sum(1 for p in glow.getdata() if p[3]>0)
    return dict(colors=len(cnt), top_pct=round(100*top[1]/max(len(op),1),1),
                alphas=alphas, glow_colors=gop, glow_px=gpx)

def attach_uv(cubes, uvmap):
    for c in cubes:
        c["uv"] = {f:{"uv":list(uvmap[(c["idx"],f)][:2]),"uv_size":list(uvmap[(c["idx"],f)][2:])} for f in gr.FACES}

def render(bones, cubes, tex, glow, yaw=30, canvas=300, ppu=None, boost=1.0, anim=None):
    if ppu is None: ppu = canvas/30.0
    return gr.render_model(bones, cubes, tex, glow, yaw_deg=yaw, canvas=canvas,
                           px_per_unit=ppu, glow_boost=boost, anim=anim, gecko=True).convert("RGB")

def turntable(bones, cubes, tex, glow, path, title, zoom=None, S=240):
    """Облёт 8 ракурсов + зум-панель + глоумаска."""
    views = [render(bones,cubes,tex,glow,yaw=y,canvas=S,ppu=S/26,boost=1.0) for y in range(0,360,45)]
    panels = views[:]
    if zoom is not None:
        zb, zc, zlabel, zppu = zoom
        panels.append(render(zb,zc,tex,glow,yaw=25,canvas=S,ppu=zppu,boost=1.2))
    gmask = glow.resize((S,S), Image.NEAREST).convert("RGB")
    panels.append(gmask)
    cols = 5; rows = (len(panels)+cols-1)//cols
    lab = 22
    sheet = Image.new("RGB",(cols*S, rows*(S+lab)+26),(14,12,18)); d = ImageDraw.Draw(sheet)
    d.text((8,5), title, fill=(235,225,225), font=font(15))
    labels = [f"yaw {y}°" for y in range(0,360,45)]
    if zoom is not None: labels.append(zoom[2])
    labels.append("glowmask CYAN (zoom)")
    for i,im in enumerate(panels):
        x=(i%cols)*S; y=26+(i//cols)*(S+lab)
        sheet.paste(im,(x,y)); d.text((x+6,y+S+4), labels[i] if i<len(labels) else "", fill=(180,170,175), font=font(12))
    sheet.save(path); return sheet.size

def write_geo(geo, name):
    models = ART/"models"; models.mkdir(parents=True, exist_ok=True)
    p = models/f"{name}.geo.json"
    p.write_text(json.dumps(geo, ensure_ascii=False, indent=2), encoding="utf-8")
    return p

def save_tex(tex, glow, name):
    texd = ART/"textures"; texd.mkdir(parents=True, exist_ok=True)
    tex.save(texd/f"{name}.png")
    glow.save(texd/f"{name}_glowmask.png")
    glow.save(texd/f"{name}_e.png")  # алиас GENESIS _e.png
    return texd

def report_gate(name, geo_path, tex, glow, uv_used, uv_total, overflow, over):
    visible, dead, pairs, _ = d5_check(geo_path)
    st = tex_stats(tex, glow)
    print(f"\n=== {name} ===")
    print(f"  UV: {uv_used}/{uv_total} ({100*uv_used/uv_total:.1f}%), overflow={overflow}, пересечений={over}")
    print(f"  Д5: видимых={len(visible)}, мёртвых={len(dead)}, пар={len(pairs)}")
    for p in visible[:8]:
        print(f"    ВИДИМАЯ #{p['i']}+#{p['j']} {p['axis']}{'+' if p['sign']>0 else '-'} пл={p['plane']} площ={p['area']}")
    for dd in dead[:8]:
        print(f"    МЁРТВЫЙ #{dd['inner']} внутри #{dd['outer']}")
    print(f"  Текстура: цветов={st['colors']}, топ={st['top_pct']}%, альфы={st['alphas']}")
    print(f"  Glow: цветов={st['glow_colors']}, px={st['glow_px']}")
    # Палитра плоти (Carnis Flesh Ramp): непрерывная, сотни цветов (не 7-квантизация).
    ok = (not overflow) and over==0 and not visible and not dead and st['colors']>=24 \
         and st['top_pct']<=35 and st['glow_colors']=={GLOW} and set(st['alphas'])<={0,255}
    print(f"  ИТОГ: {'ЧИСТО' if ok else 'ТРЕБУЕТ ДОРАБОТКИ'}")
    return ok, visible, dead
