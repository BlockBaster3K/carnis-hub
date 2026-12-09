#!/usr/bin/env python3
"""Грани в позах GeckoLib: близкие параллельные перекрытия, без альфа-фильтра.
Проверяет конечное число фаз и не доказывает корректность промежутков и рендера игры.
"""
import json, sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'04-artist/tools'))
import geo_render as gr
P=R/'04-artist/deliverables/Infected_Elder_Guardian_AB_WIP'

def sample(track,t):
 pairs=sorted((float(k),np.array(v)) for k,v in track.items())
 for (a,x),(b,y) in zip(pairs,pairs[1:]):
  if t<=b:return x+(y-x)*max(0,min(1,(t-a)/(b-a)))
 return pairs[-1][1]

def matrices(bones,clip,t):
 result={}
 for bone in bones:
  name=bone['name'];pivot=np.array(bone['pivot']);ch=clip.get('bones',{}).get(name,{})
  rot=np.array(bone.get('rotation',[0,0,0]))+(sample(ch['rotation'],t) if 'rotation' in ch else 0)
  scale=sample(ch['scale'],t) if 'scale' in ch else np.ones(3)
  pos=sample(ch['position'],t) if 'position' in ch else np.zeros(3)
  rs=gr._gecko_R(rot)@np.diag(scale);local=np.eye(4);local[:3,:3]=rs;local[:3,3]=pivot+pos-rs@pivot
  result[name]=result[bone['parent']]@local if bone.get('parent') else local
 return result

def collisions(bones,clip,t,eps=.01):
 world=matrices(bones,clip,t);faces=[]
 for bone in bones:
  for idx,c in enumerate(bone.get('cubes',[])):
   inf=c.get('inflate',0);lo=[x-inf for x in c['origin']];size=[x+2*inf for x in c['size']]
   for face,corners in gr.cube_corners(lo,size).items():
    pts=np.array([(world[bone['name']]@np.array([*q,1]))[:3] for q in corners]);normal=np.cross(pts[1]-pts[0],pts[2]-pts[0]);normal/=np.linalg.norm(normal)
    faces.append((bone['name'],idx,face,pts,normal))
 normals=np.array([f[4] for f in faces]);first=np.array([f[3][0] for f in faces]); bad=[]
 for i,a in enumerate(faces):
  candidates=np.where((normals[i+1:]@a[4]>1-1e-8)&(abs((first[i+1:]-a[3][0])@a[4])<eps))[0]+i+1
  for j in candidates:
   b=faces[j]
   if a[:2]==b[:2]:continue
   overlap=True
   for corners in (a[3],b[3]):
    for edge in (corners[1]-corners[0],corners[3]-corners[0]):
     axis=np.cross(a[4],edge);axis/=np.linalg.norm(axis);pa=a[3]@axis;pb=b[3]@axis
     if min(pa.max(),pb.max())-max(pa.min(),pb.min())<=1e-5:overlap=False;break
    if not overlap:break
   if overlap:bad.append((a[:3],b[:3],round(float(abs(np.dot(a[4],b[3][0]-a[3][0]))),6)))
 return bad

if __name__=='__main__':
 for v in 'ab':
  name='infected_elder_guardian_'+v;bones=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0]['bones'];anims=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations']
  for key,clip in [('rest',{})]+list(anims.items()):
   length=clip.get('animation_length',0)
   for p in ([0] if not length else [q/48 for q in range(49)]):
    bad=collisions(bones,clip,p*length)
    if bad:print(v,key,round(p,3),bad[:12]);sys.exit(1)
  print(name,'rest + 49 phases per clip: parallel same-facing surfaces >= .01 apart')
