#!/usr/bin/env python3
"""Проверка трёх орбит, масок и фаз, не заменяющая игровой осмотр."""
import json,math,sys
from itertools import combinations
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
from check_elder_guardian_zfight import collisions
P=R/'04-artist/deliverables/Infected_Blaze_AB_WIP'
for v in 'ab':
 name='infected_blaze_'+v;bones=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0]['bones'];bn={b['name']:b for b in bones};assert len(bn)==len(bones)
 assert bn['head']['cubes'][0]['size']==[8,8,8]
 for i in range(12):assert bn['rod'+str(i)]['parent']=='root' and bn['rod'+str(i)]['cubes'][0]['size']==[2,8,2]
 if v=='a':
  for i in (0,2,4,7,9,11):assert bn['blade'+str(i)]['parent']=='rod'+str(i)
 else:
  assert bn['mortar_core']['parent']=='head'
  for i in (1,4,8,11):assert bn['rod_sac'+str(i)]['parent']=='rod'+str(i)
 tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');mask=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA');assert {p[:3] for p in glow.getdata() if p[3]}=={(0,255,255)}
 rect=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for f,uv in c['uv'].items():
    x,y=uv['uv'];w,h=uv['uv_size'];assert (w,h)==gr.face_sizes(c['size'])[f];assert 0<=x<x+w<=256 and 0<=y<y+h<=256;rect.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not(x<X+W and X<x+w and y<Y+H and Y<y+h)
 inset=0
 for n in ['head']+['rod'+str(i) for i in range(12)]:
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
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations'];assert {k.split('.')[-1] for k in anim}=={'idle','orbit','vortex' if v=='a' else 'mortar','hurt','death'}
 for clip in anim.values():
  assert set(clip['bones']).issubset(bn)
  if clip['loop']:
   for channels in clip['bones'].values():
    for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
  for q in range(25):assert not collisions(bones,clip,clip['animation_length']*q/24),(v,q,collisions(bones,clip,clip['animation_length']*q/24))
 action=anim[f"animation.{name}.{'vortex' if v=='a' else 'mortar'}"]
 for channels in action['bones'].values():
  for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
 orbit=anim[f'animation.{name}.orbit'];assert orbit['animation_length']==10 and len(orbit['bones'])==12
 for i in range(12):
  b=bn['rod'+str(i)];track=orbit['bones']['rod'+str(i)]['position'];rad=9 if i<4 else 7 if i<8 else 5
  for key,d in track.items():
   t=float(key)*20;angle=(-math.pi*.1*t+i if i<4 else math.pi/4+math.pi*.03*t+i-4 if i<8 else .47123894-math.pi*.05*t+i-8)
   x=b['pivot'][0]+d[0];z=b['pivot'][2]+d[2];assert abs(x-rad*math.cos(angle))<.002 and abs(z-rad*math.sin(angle))<.002,(v,i,key)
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
 print(name,'12 rods, three orbits, UV 0, inset',inset,'5 clips, 25 phases & death keys OK')
