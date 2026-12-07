#!/usr/bin/env python3
"""Проверка сегментов, UV, слоёв, клипов чешуйницы. Игровую проверку не заменяет."""
import json, sys
from pathlib import Path
from itertools import combinations
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
P=R/'04-artist/deliverables/Infected_Silverfish_AB_WIP';faces=('north','south','east','west','up','down')
sizes=[[3,2,2],[4,3,2],[6,4,3],[3,3,3],[2,2,3],[2,1,2],[1,1,2]]
for v in 'ab':
 name='infected_silverfish_'+v;g=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0];bones=g['bones'];bn={b['name']:b for b in bones};tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA');debug=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A')
 segments=[f'segment{i}' for i in range(7)]
 for i,n in enumerate(segments):
  assert bn[n]['parent']=='death_root' and bn[n]['cubes'][0]['size']==sizes[i] and len(bn[n]['cubes'])==2
 for i,j in enumerate([2,4,1]): assert bn[f'layer{i}']['parent']==f'segment{j}'
 assert bn['drill_shaft' if v=='a' else 'acid_core']['parent']==('segment0' if v=='a' else 'segment2')
 rect=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for uv in c['uv'].values():
    x,y=uv['uv'];w,h=uv['uv_size'];assert 0<=x<x+w<=256 and 0<=y<y+h<=256;rect.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not (x<X+W and X<x+w and y<Y+H and Y<y+h)
 inset=0
 for n in segments:
  base,skin=bn[n]['cubes'];assert skin['inflate']==.25;masks={}
  for f in faces:
   x,y=skin['uv'][f]['uv'];w,h=skin['uv'][f]['uv_size'];bx,by=base['uv'][f]['uv'];masks[f]=np.asarray(debug.crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     top=tex.getpixel((x+i,y+j))
     if top[3]:assert masks[f][j,i] and top==tex.getpixel((bx+i,by+j)),(v,n,f,'overlay')
     if masks[f][j,i] and not top[3]:inset+=1
  eroded=erode_faces(masks)
  for f in faces:
   x,y=skin['uv'][f]['uv'];w,h=skin['uv'][f]['uv_size'];assert np.array_equal(np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0,eroded[f])
 assert inset>50
 mask=glow.getchannel('A');assert {q[:3] for q in glow.getdata() if q[3]}=={(0,255,255)}
 organ=bn['nerve_lobe_a' if v=='a' else 'acid_lobe_a']['cubes'][0]['uv']['up'];x,y=organ['uv'];w,h=organ['uv_size'];assert mask.crop((x,y,x+w,y+h)).getbbox()
 assert all(x<=X<x+w and y<=Y<y+h for Y in range(256) for X in range(256) if mask.getpixel((X,Y)))
 assert (P/'textures'/f'{name}_glowmask.png').read_bytes()==(P/'textures'/f'{name}_e.png').read_bytes()
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations']
 assert {k.split('.')[-1] for k in anim}=={'idle','walk','drill' if v=='a' else 'burst','hurt','death'}
 for c in anim.values():
  assert set(c['bones']).issubset(bn)
  if c['loop']:
   for channels in c['bones'].values():
    for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
 assert set(anim[f'animation.{name}.walk']['bones'])==set(segments)
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[x-inf for x in c['origin']];sz=[x+2*inf for x in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for pt in face:pts.append((world[b['name']]@np.array([*pt,1]))[:3])
 assert abs(min(p[1] for p in pts))<.001
 root=anim[f'animation.{name}.death']['bones']['death_root'];pivot=np.array(bn['death_root']['pivot'])
 for t,rot in root['rotation'].items():
  mat=gr._gecko_R(rot);position=np.array(root['position'][t]);low=min((mat@(pt-pivot)+pivot+position)[1] for pt in pts);assert abs(low)<.01,(v,t,low)
 print(name,'7 segments, 3 layers, UV overlap 0, inset',inset,'5 clips, death key support OK')
