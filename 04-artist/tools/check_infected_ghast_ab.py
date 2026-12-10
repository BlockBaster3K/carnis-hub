#!/usr/bin/env python3
"""Проверка щупалец, масок и фаз, не заменяющая игровой осмотр."""
import json,math,sys
from itertools import combinations
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
from check_elder_guardian_zfight import collisions
P=R/'04-artist/deliverables/Infected_Ghast_AB_WIP'
for v in 'ab':
 name='infected_ghast_'+v;bones=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0]['bones'];bn={b['name']:b for b in bones};assert len(bn)==len(bones)
 assert bn['body']['cubes'][0]['size']==[16,16,16]
 for i in range(9):
  t=bn['tentacle'+str(i)];assert t['parent']=='root' and t['cubes'][0]['size'][0::2]==[2,2]
 if v=='a':
  assert bn['womb']['parent']=='body'
  for i in (0,2,6,8):assert bn['hook'+str(i)]['parent']=='tentacle'+str(i)
 else:
  assert bn['gland']['parent']=='body'
  for i in (1,3,5,7):assert bn['sac'+str(i)]['parent']=='tentacle'+str(i)
 tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');mask=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA');assert {p[:3] for p in glow.getdata() if p[3]}=={(0,255,255)}
 rect=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for f,uv in c['uv'].items():
    x,y=uv['uv'];w,h=uv['uv_size'];assert (w,h)==gr.face_sizes(c['size'])[f];assert 0<=x<x+w<=256 and 0<=y<y+h<=256;rect.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not(x<X+W and X<x+w and y<Y+H and Y<y+h)
 inset=0
 for n in ['body']+['tentacle'+str(i) for i in range(9)]:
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
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations'];assert {k.split('.')[-1] for k in anim}=={'idle','float','grab' if v=='a' else 'bomb','hurt','death'}
 for clip in anim.values():
  assert set(clip['bones']).issubset(bn)
  if clip['loop']:
   for channels in clip['bones'].values():
    for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
  for q in range(25):assert not collisions(bones,clip,clip['animation_length']*q/24),(v,q,collisions(bones,clip,clip['animation_length']*q/24))
 action=anim[f"animation.{name}.{'grab' if v=='a' else 'bomb'}"]
 for channels in action['bones'].values():
  for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
 orbit=anim[f'animation.{name}.float'];assert abs(orbit['animation_length']-10*math.pi/3)<1e-9 and len(orbit['bones'])==9
 for i in range(9):
  track=orbit['bones']['tentacle'+str(i)]['rotation']
  for key,rot in track.items():
   expected=math.degrees(.2*math.sin(float(key)*20*.3+i)+.4)
   assert abs(rot[0]-expected)<.004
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
 print(name,'9 tentacles, vanilla swing, UV 0, inset',inset,'5 clips, 25 phases & death keys OK')
