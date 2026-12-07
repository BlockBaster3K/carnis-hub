#!/usr/bin/env python3
"""Геометрия, UV и анимации пещерного паука; не заменяет игровой проверки."""
import json,sys
from pathlib import Path
from itertools import combinations
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
P=R/'04-artist/deliverables/Infected_Cave_Spider_AB_WIP';faces=('north','south','east','west','up','down')
for v in 'ab':
 name='infected_cave_spider_'+v;g=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0];bones=g['bones'];bn={b['name']:b for b in bones};tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA');debug=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A')
 legs=[f'{side}_{i}' for side in ('right','left') for i in range(4)];assert all(n in bn for n in legs)
 assert all(len(bn[n]['cubes'])==2 and bn[n]['parent']=='death_root' for n in legs)
 assert all(np.allclose(bn[n]['cubes'][0]['size'],[11.2,1.4,1.4]) for n in legs)
 # Проверяем именно направления в мировом пространстве: задние — к брюшку (+Z),
 # передние — к голове (−Z), а не только наличие восьми костей.
 world=gr.bone_world_matrices(bones,gecko=True)
 for side in ('right','left'):
  for i in range(4):
   b=bn[f'{side}_{i}'];o=b['cubes'][0]['origin'];sz=b['cubes'][0]['size'];p=np.array(b['pivot'])
   tip=np.array([o[0]+(sz[0] if side=='left' else 0),o[1]+sz[1]/2,o[2]+sz[2]/2,1]);delta=(world[b['name']]@tip)[:3]-p
   assert (delta[2]>0 if i<2 else delta[2]<0),(v,b['name'],delta)
   assert (delta[0]>0 if side=='left' else delta[0]<0),(v,b['name'],delta)
 assert bn['claw_socket' if v=='a' else 'trap_joint']['parent']==('left_3' if v=='a' else 'right_3')

 assert len(bn['head']['cubes'])==2
 assert {q[:3] for q in glow.getdata() if q[3]}=={(0,255,255)}
 assert (P/'textures'/f'{name}_glowmask.png').read_bytes()==(P/'textures'/f'{name}_e.png').read_bytes()
 rect=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for uv in c['uv'].values():
    x,y=uv['uv'];w,h=uv['uv_size'];assert 0<=x<x+w<=256 and 0<=y<y+h<=256;rect.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not (x<X+W and X<x+w and y<Y+H and Y<y+h)
 inset=0;patterns=[]
 for n in ['head','body0','body1']+legs:
  base,skin=bn[n]['cubes'];assert skin['inflate']==.25
  masks={}
  for f in faces:
   x,y=skin['uv'][f]['uv'];w,h=skin['uv'][f]['uv_size'];bx,by=base['uv'][f]['uv']
   assert tex.getchannel('A').crop((bx,by,bx+w,by+h)).getextrema()==(255,255),(v,n,f)
   masks[f]=np.asarray(debug.crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     top=tex.getpixel((x+i,y+j));
     if top[3]: assert masks[f][j,i] and top==tex.getpixel((bx+i,by+j)),(v,n,f,'base overlay mismatch')
     if masks[f][j,i] and not top[3]:inset+=1
  eroded=erode_faces(masks)
  for f in faces:
   x,y=skin['uv'][f]['uv'];w,h=skin['uv'][f]['uv_size'];assert np.array_equal(np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0,eroded[f]),(n,f,'erosion')
  if n in legs:
   f=skin['uv']['north'];x,y=f['uv'];w,h=f['uv_size'];patterns.append(tex.crop((x,y,x+w,y+h)).tobytes())
 assert inset>100 and len(set(patterns))==8,(v,inset,len(set(patterns)))
 if v=='b':
  # Брюшко B: задняя грань должна иметь плоть и эродированное 2D-наслоение,
  # а не только выступающий объём. Проверка цвета с основой выполняется выше.
  skin=bn['body1']['cubes'][1];uv=skin['uv']['south'];x,y=uv['uv'];w,h=uv['uv_size']
  underlying=np.asarray(debug.crop((x,y,x+w,y+h)))>0
  raised=np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0
  assert underlying.sum()>w*h*.30 and raised.sum()>w*h*.20
  assert np.any(underlying & ~raised), 'задняя грань без отступа слоя'

 organ=bn['nerve_lobe_a' if v=='a' else 'acid_lobe_a']['cubes'][0]['uv']['up'];x,y=organ['uv'];w,h=organ['uv_size'];mask=glow.getchannel('A');assert mask.crop((x,y,x+w,y+h)).getbbox()
 for Y in range(256):
  for X in range(256):
   if mask.getpixel((X,Y)):assert x<=X<x+w and y<=Y<y+h,'floating glow'
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations']
 assert {k.split('.')[-1] for k in anim}=={'idle','walk','paralyze' if v=='a' else 'spit','hurt','death'}
 for key,c in anim.items():
  assert set(c['bones']).issubset(bn)
  if c['loop']:
   for channels in c['bones'].values():
    for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
 walk=anim[f'animation.{name}.walk'];assert set(walk['bones'])==set(legs)
 for n in legs:
  samples=list(walk['bones'][n]['rotation'].values());assert max(s[1] for s in samples)-min(s[1] for s in samples)>30,(v,n)
 # Вращение каждой ноги происходит вокруг её фиксированной точки крепления.
 for n in legs:
  p=np.array(bn[n]['pivot']);b=bn[n];base=np.array(b['rotation'])
  for rot in walk['bones'][n]['rotation'].values():
   mat=gr._gecko_R(base+np.array(rot));assert np.linalg.norm(p+mat@(p-p)-p)<1e-8
 death=anim[f'animation.{name}.death'];root=death['bones']['death_root'];assert set(death['bones'])=={'death_root'} and list(root['rotation'].values())[-1]==[0,0,90]
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[c['origin'][i]-inf for i in range(3)];size=[c['size'][i]+2*inf for i in range(3)]
   for face in gr.cube_corners(lo,size).values():
    for pt in face:pts.append((world[b['name']]@np.array([*pt,1]))[:3])
 assert abs(min(p[1] for p in pts))<.001,(v,'rest floor')
 pivot=np.array(bn['death_root']['pivot'])
 for t,rot in root['rotation'].items():
  m=gr._gecko_R(rot);position=np.array(root['position'][t]);low=min((m@(pt-pivot)+pivot+position)[1] for pt in pts);assert abs(low)<.01,(v,t,low)
 print(name,'8 legs, UV/erosion/insets',inset,'patterns',len(set(patterns)),'5 clips; floor/death OK')
