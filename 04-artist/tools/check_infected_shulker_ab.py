#!/usr/bin/env python3
"""Проверка швов, привязки створки, UV и выбранных фаз; не игровой тест."""
import json,math,sys
from itertools import combinations
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
from check_elder_guardian_zfight import collisions
P=R/'04-artist/deliverables/Infected_Shulker_AB_WIP'
for v in 'ab':
 name='infected_shulker_'+v;g=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0];bones=g['bones'];bn={b['name']:b for b in bones};assert len(bn)==len(bones)
 assert bn['base']['cubes'][0]['size']==[16,8,16] and bn['lid']['cubes'][0]['size']==[16,12,16] and bn['head']['cubes'][0]['size']==[6,6,6]
 assert bn['inner_bed']['parent']=='base' and bn['head_stalk']['parent']=='base'
 assert bn['pulse_core']['parent']=='pulse_foot' if v=='b' else all(bn[f'upper_fang{i}']['parent']=='lid' for i in range(4))
 assert bn['lid']['cubes'][0]['inflate']==.12
 if v=='a':assert all(bn[f'lower_fang{i}']['parent']=='base' for i in range(3))
 rect=[]
 for bone in bones:
  for c in bone.get('cubes',[]):
   for f,uv in c['uv'].items():
    x,y=uv['uv'];w,h=uv['uv_size'];assert [w,h]==list(gr.face_sizes(c['size'])[f]);assert 0<=x<x+w<=256 and 0<=y<y+h<=256;rect.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not (x<X+W and X<x+w and y<Y+H and Y<y+h)
 tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');mask=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA')
 assert {p[:3] for p in glow.getdata() if p[3]}=={(0,255,255)} and glow.getchannel('A').getbbox()
 # Все внутренние стороны непрозрачны и привязаны к своей створке.
 for part in ('base','lid'):
  for suffix,face in [('west','east'),('east','west'),('front','south'),('back','north')]:
   b=bn[part+'_inner_'+suffix];assert b['parent']==part
   uv=b['cubes'][0]['uv'][face];x,y=uv['uv'];w,h=uv['uv_size']
   assert tex.getchannel('A').crop((x,y,x+w,y+h)).getextrema()==(255,255),(v,part,suffix)
 ceiling=bn['lid_inner_ceiling'];assert ceiling['parent']=='lid'
 uv=ceiling['cubes'][0]['uv']['down'];x,y=uv['uv'];w,h=uv['uv_size'];assert tex.getchannel('A').crop((x,y,x+w,y+h)).getextrema()==(255,255)
 inset=0
 for part in ('base','lid'):
  base,layer=bn[part]['cubes'];masks={}
  for f,uv in layer['uv'].items():
   x,y=uv['uv'];w,h=uv['uv_size'];bx,by=base['uv'][f]['uv'];a=np.asarray(mask.crop((x,y,x+w,y+h)))>0;masks[f]=a
   for j in range(h):
    for i in range(w):
     if tex.getpixel((x+i,y+j))[3]:assert tex.getpixel((x+i,y+j))==tex.getpixel((bx+i,by+j))
  shrink=erode_faces(masks)
  for f in masks:
   uv=layer['uv'][f];x,y=uv['uv'];w,h=uv['uv_size'];actual=np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0
   assert np.array_equal(actual,shrink[f]);inset+=int(masks[f].sum()-actual.sum())
 assert inset>0
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations'];assert {k.split('.')[-1] for k in anim}=={'idle','peek','snap' if v=='a' else 'pulse','hurt','death'}
 for c in anim.values():
  assert set(c['bones']).issubset(bn)
  if c['loop']:
   for ch in c['bones'].values():
    for values in ch.values():assert list(values.values())[0]==list(values.values())[-1]
  for q in range(25):assert not collisions(bones,c,c['animation_length']*q/24), (v,q,collisions(bones,c,c['animation_length']*q/24))
 peek=anim[f'animation.{name}.peek']['bones']['lid'];vals=list(peek['position'].values());assert abs(vals[0][1])<1e-4 and abs(max(p[1] for p in vals)-8*(1-math.sin(1.3*math.pi)))<.001
 assert max(p[1] for p in peek['rotation'].values())>10
 print(name,'UV 1:1, inset',inset,'lid, head, 5 clips, 25 phases close-parallel faces OK')
