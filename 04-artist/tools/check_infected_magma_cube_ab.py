#!/usr/bin/env python3
"""Проверка сегментов, масок и фаз, не заменяющая игровой осмотр."""
import json,math,sys
from itertools import combinations
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
from check_elder_guardian_zfight import collisions, matrices
P=R/'04-artist/deliverables/Infected_Magma_Cube_AB_WIP'
for v in 'ab':
 name='infected_magma_cube_'+v;bones=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0]['bones'];bn={b['name']:b for b in bones};assert len(bn)==len(bones)
 for i in range(8):
  t=bn['segment'+str(i)];assert t['parent']=='root' and t['cubes'][0]['size']==[8,1,8]
 assert bn['core']['cubes'][0]['size']==[4,4,4]
 if v=='a':
  assert bn['armor_root']['parent']=='segment0' and bn['side_left_socket']['parent']=='segment4' and bn['side_left']['parent']=='side_left_socket'
 else:assert bn['sac_base']['parent']=='segment0' and bn['sac_r']['parent']=='segment5'
 # Все детали нароста реально пересекаются с родителем в 3D, а не просто привязаны к его кости.
 world=gr.bone_world_matrices(bones,gecko=True)
 def box(b):
  c=b['cubes'][0];m=world[b['name']];center=np.array(c['origin'])+np.array(c['size'])/2
  return (m@np.r_[center,1])[:3],m[:3,:3],np.array(c['size'])/2
 def attached(b,parent):
  c,a,h=box(b);d,r,k=box(parent)
  axes=[a[:,i] for i in range(3)]+[r[:,i] for i in range(3)]+[np.cross(a[:,i],r[:,j]) for i in range(3) for j in range(3)]
  return all(abs((d-c)@v)<=sum(h*abs(a.T@v))+sum(k*abs(r.T@v))+1e-7 for v in axes if np.linalg.norm(v)>1e-8)
 for b in bones:
  parent=bn.get(b.get('parent'))
  if b.get('cubes') and parent and parent.get('cubes'):assert attached(b,parent),(b['name'],parent['name'])
 tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');mask=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA');assert {p[:3] for p in glow.getdata() if p[3]}=={(0,255,255)}
 rect=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for f,uv in c['uv'].items():
    x,y=uv['uv'];w,h=uv['uv_size'];assert (w,h)==gr.face_sizes(c['size'])[f];assert 0<=x<x+w<=256 and 0<=y<y+h<=256;rect.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not(x<X+W and X<x+w and y<Y+H and Y<y+h)
 inset=0
 for n in ['segment0']:
  base,skin=bn[n]['cubes'];masks={}
  for f in skin['uv']:
   uv=skin['uv'][f];x,y=uv['uv'];w,h=uv['uv_size'];bx,by=base['uv'][f]['uv'];masks[f]=np.asarray(mask.crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     if tex.getpixel((x+i,y+j))[3]:assert tex.getpixel((x+i,y+j))==tex.getpixel((bx+i,by+j))
  erosion=erode_faces(masks)
  for f in masks:
   uv=skin['uv'][f];x,y=uv['uv'];w,h=uv['uv_size'];m=np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0;assert np.array_equal(m,erosion[f]);inset+=int(masks[f].sum()-m.sum())
 assert inset>0
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations'];assert {k.split('.')[-1] for k in anim}=={'idle','jump','slam' if v=='a' else 'spray','hurt','death'}
 for clip in anim.values():
  assert set(clip['bones']).issubset(bn)
  if clip['loop']:
   for channels in clip['bones'].values():
    for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
  for q in range(25):
   t=clip['animation_length']*q/24
   assert not collisions(bones,clip,t),(v,q,collisions(bones,clip,t))
   world=matrices(bones,clip,t)
   for b in bones:
    parent=bn.get(b.get('parent'))
    if b.get('cubes') and parent and parent.get('cubes'):assert attached(b,parent),(v,q,b['name'],parent['name'])
   for b in bones:
    for cube in b.get('cubes',[]):
     inf=cube.get('inflate',0);lo=[x-inf for x in cube['origin']];size=[x+2*inf for x in cube['size']]
     for face in gr.cube_corners(lo,size).values():
      for pt in face:assert (world[b['name']]@np.array([*pt,1]))[1]>=-.015,(v,q,t,b['name'])
 action=anim[f"animation.{name}.{'slam' if v=='a' else 'spray'}"]
 for channels in action['bones'].values():
  for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
 jump=anim[f'animation.{name}.jump'];assert jump['animation_length']==1.2
 for i in range(8):
  track=jump['bones']['segment'+str(i)]['position']
  for key,vec in track.items():
   squish=.28*math.sin(math.pi*float(key)/1.2);assert abs(vec[1]-(4-i)*1.7*squish)<.0004
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[t-inf for t in c['origin']];sz=[t+2*inf for t in c['size']]
   for fc in gr.cube_corners(lo,sz).values():
    for p in fc:pts.append((world[b['name']]@np.array([*p,1]))[:3])
 root=anim[f'animation.{name}.death']['bones']['death_root'];pivot=np.array(bn['death_root']['pivot']);lows=[]
 for t,rot in root['rotation'].items():
  mat=gr._gecko_R(rot);pos=np.array(root['position'][t]);low=min((mat@(p-pivot)+pivot+pos)[1] for p in pts);assert low>=-.015,(v,t,low);lows.append(low)
 assert abs(lows[-1])<.015
 print(name,'8 segments, jump spacing, UV 0, inset',inset,'5 clips, 25 phases & death keys OK')
