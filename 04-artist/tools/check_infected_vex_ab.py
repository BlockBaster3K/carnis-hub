#!/usr/bin/env python3
"""Проверка вредины A/B; не заменяет игровую проверку и визуальный осмотр."""
import json,math,sys
from itertools import combinations
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
from check_elder_guardian_zfight import collisions
P=R/'04-artist/deliverables/Infected_Vex_AB_WIP'
for v in 'ab':
 name='infected_vex_'+v;bones=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0]['bones'];bn={b['name']:b for b in bones};assert len(bn)==len(bones)
 assert bn['head']['cubes'][0]['size']==[5,5,5] and bn['body']['cubes'][0]['size']==[3,4,2]
 assert all(bn[n]['parent']=='body' for n in ('right_arm','left_arm','right_wing','left_wing','tunic'))
 if v=='a':assert bn['lance_root']['parent']=='right_arm' and bn['lance_blade']['parent']=='lance_root'
 else:assert bn['noose_stem']['parent']=='left_arm' and bn['noose_hook_inner']['parent']=='noose_stem'
 tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');mask=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA')
 rect=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for f,uv in c['uv'].items():
    x,y=uv['uv'];w,h=uv['uv_size'];expected=gr.face_sizes(c['size'])[f];assert (w,h)==tuple(max(1,math.ceil(t)) for t in expected);assert 0<=x<x+w<=256 and 0<=y<y+h<=256;rect.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not(x<X+W and X<x+w and y<Y+H and Y<y+h)
 for wing in ('left_wing','right_wing'):
  c=bn[wing]['cubes'][0];patterns=[];colours=[]
  for face in ('east','west'):
   uv=c['uv'][face];x,y=uv['uv'];w,h=uv['uv_size'];assert (w,h)==(8,5);patterns.append(np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0);colours.append(np.asarray(tex.crop((x,y,x+w,y+h)))[:,:,:3].astype(int))
  assert patterns[0].sum()>4 and np.array_equal(patterns[0],patterns[1][:,::-1]),(v,wing,'wing masks')
  assert np.abs(colours[0]-colours[1][:,::-1])[patterns[0]].mean()<3,(v,wing,'wing colour differs across faces')
 assert {p[:3] for p in glow.getdata() if p[3]}=={(0,255,255)}
 inset=0
 for n in ('body','head','right_arm','left_arm'):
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
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations'];assert {k.split('.')[-1] for k in anim}=={'idle','fly','thrust' if v=='a' else 'snare','hurt','death'}
 for c in anim.values():
  assert set(c['bones']).issubset(bn)
  if c['loop']:
   for channels in c['bones'].values():
    for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
  for q in range(25):assert not collisions(bones,c,c['animation_length']*q/24),(v,q,collisions(bones,c,c['animation_length']*q/24))
 fly=anim[f'animation.{name}.fly']['bones'];left=list(fly['left_wing']['rotation'].values());right=list(fly['right_wing']['rotation'].values());assert all(abs(a[1]+b[1])<.001 for a,b in zip(left,right));assert max(q[1] for q in left)-min(q[1] for q in left)>30
 # Опора смерти в дискретных ключах без учёта альфы.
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
 print(name,'UV 1:1 nominal, inset',inset,'wings mirrored, 5 clips, 25 phases and death keys OK')
