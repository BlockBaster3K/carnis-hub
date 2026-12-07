#!/usr/bin/env python3
"""Проверки атласов, суставов и анимаций зомби-жителя; не заменяют испытание в игре."""
import json, sys, math
from itertools import combinations
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
P=R/'04-artist/deliverables/Infected_Zombie_Villager_AB_WIP';faces=('north','south','east','west','up','down')
for var in 'ab':
 name='infected_zombie_villager_'+var;geo=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0];bones=geo['bones'];bn={b['name']:b for b in bones}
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
  base,skin,*_=bn[part]['cubes'];assert .25<=skin['inflate']<=.255
  orig={}
  for face in faces:
   x,y=skin['uv'][face]['uv'];w,h=skin['uv'][face]['uv_size'];bx,by=base['uv'][face]['uv']
   assert tex.getchannel('A').crop((bx,by,bx+w,by+h)).getextrema()==(255,255), (var,part,face,'base missing')
   orig[face]=np.asarray(debug.getchannel('A').crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     top=tex.getpixel((x+i,y+j));basepx=tex.getpixel((bx+i,by+j))
     if orig[face][j,i]:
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
 assert len(bn['head']['cubes'])==2
 nose=bn['villager_nose'];assert nose['parent']=='head' and nose['cubes'][0]['origin']==[-1,23,-6] and nose['cubes'][0]['size']==[2,4,2]
 for uv in nose['cubes'][0]['uv'].values():
  x,y=uv['uv'];w,h=uv['uv_size'];assert tex.getchannel('A').crop((x,y,x+w,y+h)).getextrema()==(255,255)
 assert 'villager_robe' not in bn
 robe=bn['villager_robe_top'];assert robe['parent']=='body' and robe['cubes'][0]['size']==[8,12,6]
 for f in ('north','south','east','west'):
  x,y=robe['cubes'][0]['uv'][f]['uv'];w,h=robe['cubes'][0]['uv'][f]['uv_size'];assert tex.getchannel('A').crop((x,y,x+w,y+h)).getbbox(),(var,f,'missing torso clothing')
 for side,ox in [('right',-4),('left',0)]:
  leg=bn[side+'Leg'];part=bn['villager_robe_'+side];c=part['cubes'][0]
  assert part['parent']==leg['name'] and part['pivot']==leg['pivot']
  assert c['origin']==[ox,4,-2] and c['size']==[4,8,4] and c['inflate']==.16
  for f in ('north','south'):
   x,y=c['uv'][f]['uv'];w,h=c['uv'][f]['uv_size'];assert tex.getchannel('A').crop((x,y,x+w,y+h)).getbbox(),(var,side,f,'missing leg cloth')
 if var=='b':
  assert 'collector_node' not in bn and 'collector_nerve' not in bn
  lobe=bn['collector_lobe_1']['cubes'][0];uv=lobe['uv']['north'];x,y=uv['uv'];w,h=uv['uv_size']
  mask=glow.getchannel('A');assert mask.crop((x,y,x+w,y+h)).getbbox(), 'cyan absent from surface'
  all_lit={(x,y) for y in range(256) for x in range(256) if mask.getpixel((x,y))}
  assert all(x<=px<x+w and y<=py<y+h for px,py in all_lit),'cyan outside lobe surface'
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations']
 assert {x.split('.')[-1] for x in anim}==({'idle','walk','claw','call','hurt','death'} if var=='a' else {'idle','walk','consume','hurt','death'})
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
    cloth='villager_robe_'+('right' if leg=='rightLeg' else 'left')
    assert np.allclose(world[cloth],world[leg],atol=1e-10),(var,key,t,cloth,'cloth does not follow leg')
 assert worst<1e-5,(var,worst)
 death=anim[f'animation.{name}.death'];root=death['bones']['death_root'];assert set(death['bones'])=={'death_root'}
 assert list(root['rotation'].values())[-1]==[0,0,90]
 static=gr.bone_world_matrices(bones,gecko=True);points=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[c['origin'][i]-inf for i in range(3)];size=[c['size'][i]+2*inf for i in range(3)]
   for face in gr.cube_corners(lo,size).values():
    for p in face:points.append((static[b['name']]@np.array([*p,1]))[:3])
 for t,rotation in root['rotation'].items():
  R=gr._gecko_R(rotation);pos=np.array(root['position'][t]);pivot=np.array([0,16,0]);low=min((R@(pt-pivot)+pivot+pos)[1] for pt in points)
  assert abs(low)<.01,(var,t,low)
 print(name,'UV overlaps 0; inset',insets,'max hip gap',worst,'clips',len(anim))
print('Nose, individually leg-bound robe segments, UV and B surface-bound cyan OK')
