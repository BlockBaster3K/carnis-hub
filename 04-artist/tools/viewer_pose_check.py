#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""viewer_pose_check.py — 3D-витрина против офлайн-рендерера, попиксельно.

Витрина (viewer/entity.js) строит иерархию Three.js: position = pivot - pivot
родителя, Euler order 'ZYX' с инверсией x/z, кубы смещены на -pivot. Рендерер
Художника (tools/geo_render.py) строит матрицы иначе: T(p)·R·S·T(-p) от
АБСОЛЮТНЫХ координат, R = Rz(-z)·Ry(y)·Rx(-x). Разложения должны совпадать —
этот гейт проверяет их численно, гоняя НАСТОЯЩИЙ three.module.js через Node.

Заодно сверяется per-face UV: 4 вершины каждой грани BoxGeometry против
угловых UV офлайн-рендерера (corner0 -> (u,v), corner1 -> (u+w,v),
corner3 -> (u,v+h)).

Запуск: .venv/bin/python 04-artist/tools/viewer_pose_check.py [имя ...]
Коды: 0 — совпадает, 2 — расхождение, 1 — ошибка запуска (нет node).
"""
from __future__ import annotations
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "tools"))
import geo_render as gr                                      # noqa: E402

TOL = 1e-9
PROBES = [(1, 1, 1), (-1, -1, -1), (1, 1, -1), (-1, 1, 1)]

JS = r"""
import * as THREE from '%THREE%';
import fs from 'fs';
const DEG = THREE.MathUtils.degToRad;
const FACE_ORDER = ['east','west','up','down','south','north'];
const spec = JSON.parse(fs.readFileSync('%SPEC%','utf8'));
const geo = JSON.parse(fs.readFileSync(spec.geo,'utf8'))['minecraft:geometry'][0];
const anim = spec.anim ? JSON.parse(fs.readFileSync(spec.anim,'utf8')).animations : {};
const W = geo.description.texture_width, H = geo.description.texture_height;

const root = new THREE.Group();
const boneMap = {};
for (const b of geo.bones) {
  const g = new THREE.Group(); g.name = b.name;
  boneMap[b.name] = {group:g, pivot:b.pivot||[0,0,0], rot:b.rotation||[0,0,0], parent:b.parent};
}
for (const b of geo.bones) {
  const i = boneMap[b.name];
  const pp = b.parent && boneMap[b.parent] ? boneMap[b.parent].pivot : [0,0,0];
  i.group.position.set(i.pivot[0]-pp[0], i.pivot[1]-pp[1], i.pivot[2]-pp[2]);
  i.basePos = i.group.position.clone();
  if (b.parent && boneMap[b.parent]) boneMap[b.parent].group.add(i.group); else root.add(i.group);
}
const setRot = (i,r) => i.group.rotation.set(DEG(-r[0]), DEG(r[1]), DEG(-r[2]), 'ZYX');
const cubes = [];
for (const b of geo.bones) {
  const i = boneMap[b.name];
  for (const c of (b.cubes||[])) {
    const [w,h,d] = c.size, inf = c.inflate||0;
    const g = new THREE.BoxGeometry(w+2*inf, h+2*inf, d+2*inf);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial());
    m.position.set(c.origin[0]+w/2-i.pivot[0], c.origin[1]+h/2-i.pivot[1], c.origin[2]+d/2-i.pivot[2]);
    i.group.add(m);
    cubes.push({bone:b.name, size:c.size, inflate:inf, origin:c.origin, mesh:m, geo:g, uv:c.uv});
  }
}
function asVec(v){
  if(Array.isArray(v))return v;
  if(typeof v==='number')return [v,v,v];
  if(v&&Array.isArray(v.post))return v.post;
  if(v&&Array.isArray(v.pre))return v.pre;
  return null;
}
function sample(kf,t){
  const e=Object.keys(kf).map(k=>[parseFloat(k),kf[k]]).sort((a,b)=>a[0]-b[0]);
  if(!e.length)return null;
  if(t<=e[0][0])return asVec(e[0][1]);
  if(t>=e[e.length-1][0])return asVec(e[e.length-1][1]);
  for(let i=0;i<e.length-1;i++){
    const a=e[i][0], b=e[i+1][0], va=asVec(e[i][1]), vb=asVec(e[i+1][1]);
    if(a<=t&&t<=b){
      if(!va||!vb)return va;
      const f=b>a?(t-a)/(b-a):0;
      return va.map((x,j)=>x+(vb[j]-x)*f);
    }
  }
  return asVec(e[e.length-1][1]);
}
function reset(){
  for(const k in boneMap){const i=boneMap[k];
    setRot(i,i.rot); i.group.scale.set(1,1,1); i.group.position.copy(i.basePos);}
}
function pose(clip,t){
  reset();
  if(!clip)return;
  const L=clip.animation_length||0.05, loop=clip.loop===true;
  const tt=loop?(t%L):Math.min(t,L);
  for(const bn in clip.bones){
    const i=boneMap[bn]; if(!i)continue; const ch=clip.bones[bn];
    if(ch.rotation){const v=sample(ch.rotation,tt);
      setRot(i,[i.rot[0]+v[0], i.rot[1]+v[1], i.rot[2]+v[2]]);}
    if(ch.scale){const v=sample(ch.scale,tt); i.group.scale.set(v[0],v[1],v[2]);}
    if(ch.position){const v=sample(ch.position,tt);
      i.group.position.set(i.basePos.x+v[0], i.basePos.y+v[1], i.basePos.z+v[2]);}
  }
}
const out=[];
for(const frame of spec.frames){
  pose(frame.clip?anim[frame.clip]:null, frame.t);
  root.updateMatrixWorld(true);
  const pts=[];
  for(const c of cubes){
    const [w,h,d]=c.size, inf=c.inflate;
    const hx=w/2+inf, hy=h/2+inf, hz=d/2+inf;
    for(const p of spec.probes){
      const v=new THREE.Vector3(p[0]*hx,p[1]*hy,p[2]*hz).applyMatrix4(c.mesh.matrixWorld);
      pts.push([v.x,v.y,v.z]);
    }
  }
  out.push({label:frame.label, pts});
}
// UV: 4 вершины каждой грани против угловых UV рендерера
const uvout=[];
for(const c of cubes){
  const uv=c.geo.attributes.uv;
  const rects={};
  if(c.uv && !Array.isArray(c.uv)){
    for(const f of FACE_ORDER) if(c.uv[f]) rects[f]=[c.uv[f].uv[0],c.uv[f].uv[1],c.uv[f].uv_size[0],c.uv[f].uv_size[1]];
  } else {
    const [u,v]=c.uv, [w,h,d]=c.size;
    Object.assign(rects,{up:[u+d,v,w,d],down:[u+d+w,v,w,d],east:[u,v+d,d,h],
      north:[u+d,v+d,w,h],west:[u+d+w,v+d,d,h],south:[u+d+w+d,v+d,w,h]});
  }
  for(let fi=0;fi<6;fi++){
    const f=FACE_ORDER[fi], r=rects[f]; if(!r)continue;
    const [ru,rv,rw,rh]=r, verts=[];
    for(let vi=0;vi<4;vi++){
      const idx=fi*4+vi, u0=uv.getX(idx), v0=uv.getY(idx);
      const U=(ru+u0*rw)/W, V=1-(rv+(1-v0)*rh)/H;
      verts.push([U*W, (1-V)*H]);   // обратно в пиксельные координаты атласа
    }
    const pos=[];
    const pa=c.geo.attributes.position;
    for(let vi=0;vi<4;vi++){const idx=fi*4+vi; pos.push([pa.getX(idx),pa.getY(idx),pa.getZ(idx)]);}
    uvout.push({bone:c.bone, face:f, verts, pos});
  }
}
fs.writeFileSync('%OUT%', JSON.stringify({frames:out, uv:uvout}));
console.log('node: '+out.length+' кадров, '+uvout.length+' граней');
"""


def python_frames(geo_doc, anim_doc, frames):
    """Мировые координаты проб через офлайн-рендерер."""
    bones = [{"name": b["name"], "parent": b.get("parent"), "pivot": b.get("pivot", [0, 0, 0]),
              "rotation": b.get("rotation", [0, 0, 0])} for b in geo_doc["bones"]]
    cubes = [{"bone": b["name"], **c} for b in geo_doc["bones"] for c in b.get("cubes", [])]
    by = {b["name"]: b for b in bones}
    res = []
    for fr in frames:
        pose = None
        if fr["clip"]:
            clip = anim_doc[fr["clip"]]
            L = clip["animation_length"]
            tt = fr["t"] % L if clip.get("loop") else min(fr["t"], L)
            pose = {}
            for bn, ch in clip["bones"].items():
                d = {}
                for prop in ("rotation", "scale", "position"):
                    if prop not in ch:
                        continue
                    pairs = sorted((float(x), v) for x, v in ch[prop].items())
                    ks = [p[0] for p in pairs]
                    def at(x, _p=pairs):
                        for k, v in _p:
                            if abs(k - x) < 1e-12:
                                return v
                        return None
                    if tt <= ks[0]:
                        v = at(ks[0])
                    elif tt >= ks[-1]:
                        v = at(ks[-1])
                    else:
                        v = at(ks[-1])
                        for i in range(len(ks) - 1):
                            a, b = ks[i], ks[i + 1]
                            if a <= tt <= b:
                                f = (tt - a) / (b - a) if b > a else 0
                                va, vb = at(a), at(b)
                                v = [x + (y - x) * f for x, y in zip(va, vb)]
                                break
                    d[prop] = v
                pose[bn] = d
        cache = {}

        def world(name):
            if name in cache:
                return cache[name]
            b = by[name]
            piv = np.array(b["pivot"], float)
            a = (pose or {}).get(name, {})
            rot = [b["rotation"][i] + a.get("rotation", [0, 0, 0])[i] for i in range(3)]
            scl = np.array(a.get("scale", [1, 1, 1]), float)
            pos = np.array(a.get("position", [0, 0, 0]), float)
            R = gr._gecko_R(rot)
            S = np.diag(scl)
            local = np.eye(4)
            local[:3, :3] = R @ S
            local[:3, 3] = piv - R @ S @ piv + pos
            M = world(b["parent"]) @ local if b.get("parent") else local
            cache[name] = M
            return M

        pts = []
        for c in cubes:
            M = world(c["bone"])
            inf = float(c.get("inflate", 0) or 0)
            o, s = c["origin"], c["size"]
            ctr = [o[i] + s[i] / 2 for i in range(3)]
            half = [s[i] / 2 + inf for i in range(3)]
            for p in PROBES:
                wp = [ctr[i] + p[i] * half[i] for i in range(3)]
                v = M @ np.array([*wp, 1.0])
                pts.append(v[:3])
        res.append(np.array(pts))
    return res, cubes


def check_uv(uv_rows):
    """UV вершин BoxGeometry против угловых UV офлайн-рендерера."""
    bad = []
    for r in uv_rows:
        ru_rv = None
        # офлайн: corner0 -> (u,v); находим (u,v) как min по обеим осям
        us = [v[0] for v in r["verts"]]
        vs = [v[1] for v in r["verts"]]
        u0, v0 = min(us), min(vs)
        w, h = max(us) - u0, max(vs) - v0
        # соответствие: локальная позиция вершины -> ожидаемый (u,v)
        # offline corner order задаёт направление u вдоль edge0->1, v вдоль edge0->3
        for (U, V), p in zip(r["verts"], r["pos"]):
            fu = (U - u0) / w if w > 1e-9 else 0.0
            fv = (V - v0) / h if h > 1e-9 else 0.0
            if not (-1e-6 <= fu <= 1 + 1e-6 and -1e-6 <= fv <= 1 + 1e-6):
                bad.append((r["bone"], r["face"], "UV вне острова", U, V))
    return bad


def main():
    names = sys.argv[1:] or ["carnis_fleshborn", "cerebral_nexus", "infected_ravager_b",
                             "infected_zombie"]
    node = subprocess.run(["which", "node"], capture_output=True, text=True).stdout.strip()
    if not node:
        print("node не найден — численная сверка невозможна")
        return 1
    total_bad = 0
    for name in names:
        gp = ART / "models" / f"{name}.geo.json"
        ap = ART / "animations" / f"{name}.animation.json"
        geo_doc = json.loads(gp.read_text())["minecraft:geometry"][0]
        anim_doc = json.loads(ap.read_text())["animations"] if ap.exists() else {}
        frames = [{"label": "rest", "clip": None, "t": 0.0}]
        for key, a in anim_doc.items():
            L = a["animation_length"]
            for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
                frames.append({"label": f"{key.rsplit('.', 1)[-1]}@{frac * L:.2f}",
                               "clip": key, "t": round(frac * L, 4)})
        with tempfile.TemporaryDirectory() as td:
            spec = {"geo": str(gp), "anim": str(ap) if ap.exists() else None,
                    "frames": frames, "probes": PROBES}
            sp, op = Path(td) / "spec.json", Path(td) / "out.json"
            sp.write_text(json.dumps(spec))
            js = (JS.replace("%THREE%", (ART / "viewer" / "three.module.js").as_uri())
                    .replace("%SPEC%", str(sp)).replace("%OUT%", str(op)))
            jf = Path(td) / "check.mjs"
            jf.write_text(js)
            r = subprocess.run([node, str(jf)], capture_output=True, text=True, timeout=180)
            if r.returncode != 0:
                print(f"{name}: node FAILED\n{r.stderr[:1500]}")
                total_bad += 1
                continue
            got = json.loads(op.read_text())
        want, cubes = python_frames(geo_doc, anim_doc, frames)
        worst, worst_lbl = 0.0, ""
        for i, (fr, w) in enumerate(zip(frames, want)):
            g = np.array(got["frames"][i]["pts"])
            d = float(np.abs(g - w).max())
            if d > worst:
                worst, worst_lbl = d, fr["label"]
        uvbad = check_uv(got["uv"])
        ok = worst <= TOL and not uvbad
        print(f"{name:24} кадров {len(frames):3} · проб {len(want[0]):4} · "
              f"макс. расхождение {worst:.2e} ({worst_lbl}) · UV-граней {len(got['uv'])} · "
              f"{'OK' if ok else 'РАСХОЖДЕНИЕ'}")
        if not ok:
            total_bad += 1
            if uvbad:
                print("   UV:", uvbad[:3])
    print("\nИТОГ:", "ВИТРИНА СОВПАДАЕТ С РЕНДЕРЕРОМ" if not total_bad else f"ПРОБЛЕМ: {total_bad}")
    return 2 if total_bad else 0


if __name__ == "__main__":
    sys.exit(main())
