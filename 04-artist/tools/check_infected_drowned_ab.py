#!/usr/bin/env python3
"""Проверки атласов, суставов и анимаций утопленника; не заменяют испытание в игре."""
import json, sys, math
from itertools import combinations
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
P=R/'04-artist/deliverables/Infected_Drowned_AB_WIP';faces=('north','south','east','west','up','down')
for var in 'ab':
 name='infected_drowned_'+var;geo=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0];bones=geo['bones'];bn={b['name']:b for b in bones}
 tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA');debug=Image.open(P/'previews'/f'{name}_base_infection_mask.png').convert('RGBA')
 assert tex.size==(256,256) and set(tex.getchannel('A').getdata())<= {0,255}
 assert {x[:3] for x in glow.getdata() if x[3]}=={(0,255,255)}
 assert (P/'textures'/f'{name}_glowmask.png').read_bytes()==(P/'textures'/f'{name}_e.png').read_bytes()
 rects=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for uv in c['uv'].values():
    x,y=uv['uv'];w,h=uv['uv_size'];assert 0<=x<x+w<=256 and 0<=y<y+h<=256;rects.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rects,2): assert not (x<X+W and X<x+w and y<Y+H and Y<y+h)
 insets=0;patterns=[]
 for part in ('head','body','rightArm','leftArm','rightLeg','leftLeg'):
  base,cloth,skin=bn[part]['cubes'];assert .25<=skin['inflate']<=.255
  orig={}
  for face in faces:
   x,y=skin['uv'][face]['uv'];w,h=skin['uv'][face]['uv_size'];bx,by=base['uv'][face]['uv'];cx,cy=cloth['uv'][face]['uv']
   assert tex.getchannel('A').crop((bx,by,bx+w,by+h)).getextrema()==(255,255), (var,part,face,'base missing')
   orig[face]=np.asarray(debug.getchannel('A').crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     top=tex.getpixel((x+i,y+j));basepx=tex.getpixel((bx+i,by+j));cl=tex.getpixel((cx+i,cy+j))
     if orig[face][j,i]:
      assert not cl[3],(var,part,face,'cloth covers infection')
      if not top[3]:insets+=1
      if top[3]: assert top==basepx,(var,part,face,'base mismatch')
  eroded=erode_faces(orig)
  for face in faces:
   x,y=skin['uv'][face]['uv'];w,h=skin['uv'][face]['uv_size'];actual=np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0
   assert np.array_equal(actual,eroded[face]),(var,part,face,'inset')
  if part.endswith(('Arm','Leg')):
   uv=skin['uv']['north'];x,y=uv['uv'];w,h=uv['uv_size'];patterns.append(tex.crop((x,y,x+w,y+h)).tobytes())
 assert len(set(patterns))==4 and insets>100
 assert bn['body']['parent']==bn['rightLeg']['parent']==bn['leftLeg']['parent']=='death_root'
 assert len(bn['head']['cubes'])==3
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations']
 assert {x.split('.')[-1] for x in anim}=={'idle','walk','swim','harpoon' if var=='a' else 'detonate','hurt','death'}
 # Плавание ориентировано на DrownedModel 1.20.1, а не на наклон игрока.
 swim=anim[f'animation.infected_drowned_{var}.swim'];assert abs(swim['animation_length']-3.15)<1e-8
 for bone,ch in swim['bones'].items():
  if bone=='death_root':assert all(v==[-10,0,0] for v in ch['rotation'].values())
 for t,vec in swim['bones']['rightArm']['rotation'].items():
  phase=float(t)/3.15; expected=-144+math.degrees(.35)*math.sin(2*math.pi*phase)
  assert abs(vec[0]-expected)<.02 and abs(vec[2]+math.degrees(.15))<.002
 for t,vec in swim['bones']['leftLeg']['rotation'].items():
  expected=-math.degrees(.55)*math.sin(2*math.pi*float(t)/3.15)
  assert abs(vec[0]-expected)<.02
 if var=='a':
  throw=anim[f'animation.infected_drowned_{var}.harpoon'];assert throw['animation_length']==1.5
  ar=throw['bones']['rightArm']['rotation'];vals=[x[0] for x in ar.values()]
  assert min(vals)<-165 and abs(vals[0])<.01 and abs(vals[-1])<.01
  # Достаточная выдержка поднятой руки и последующий быстрый выпуск.
  assert sum(v<-165 for v in vals)>=12
 def sample(track,t):
  keys=sorted((float(k),v) for k,v in track.items())
  if t<=keys[0][0]:return keys[0][1]
  for (a,v),(b,w) in zip(keys,keys[1:]):
   if t<=b:return [x+(y-x)*(t-a)/(b-a) for x,y in zip(v,w)]
  return keys[-1][1]
 worst=0
 for key,clip in anim.items():
  assert set(clip['bones']).issubset(bn) and clip['animation_length']>0
  if clip['loop']:
   for channels in clip['bones'].values():
    for track in channels.values():
     assert list(track.values())[0]==list(track.values())[-1]
  # Проверяем суставы в ключах и между ними, а не только статичную модель.
  for t in np.linspace(0,clip['animation_length'],145):
   pose={b:{ch:sample(track,t) for ch,track in channels.items()} for b,channels in clip['bones'].items()}
   cache={}
   def matrix(n):
    if n in cache:return cache[n]
    bone=bn[n];p=np.array(bone.get('pivot',[0,0,0]),dtype=float);a=pose.get(n,{})
    r=np.array(bone.get('rotation',[0,0,0]))+np.array(a.get('rotation',[0,0,0]));scale=np.diag(a.get('scale',[1,1,1]));rot=gr._gecko_R(r)@scale
    m=np.eye(4);m[:3,:3]=rot;m[:3,3]=p-rot@p+np.array(a.get('position',[0,0,0]));parent=bone.get('parent');cache[n]=matrix(parent)@m if parent else m
    return cache[n]
   world={n:matrix(n) for n in bn}
   for leg in ('rightLeg','leftLeg'):
    pivot=np.array([*bn[leg]['pivot'],1.0]);a=world['body']@pivot;b=world[leg]@pivot
    worst=max(worst,float(np.linalg.norm(a[:3]-b[:3])))
 assert worst<1e-5,(var,worst)
 print(name,'UV overlaps 0; inset',insets,'max hip gap',worst,'clips',len(anim))
weapon=json.loads((P/'models/drowned_sinew_harpoon.geo.json').read_text())['minecraft:geometry'][0]
assert weapon['description']['identifier']=='geometry.drowned_sinew_harpoon'
assert len([c for b in weapon['bones'] for c in b.get('cubes',[])])>=6
assert not json.loads((P/'animations/drowned_sinew_harpoon.animation.json').read_text())['animations']
print('Separate harpoon model OK')
