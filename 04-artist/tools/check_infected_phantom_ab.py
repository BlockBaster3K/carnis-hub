#!/usr/bin/env python3
"""Проверки модели фантома; не заменяет игровой проверки."""
import json,sys,math
from pathlib import Path
from itertools import combinations
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
P=R/'04-artist/deliverables/Infected_Phantom_AB_WIP';faces=('north','south','east','west','up','down');S=512
srcim=Image.open(P/'reference/phantom.png').convert('RGBA')
parts=['body','head','left_wing_base','left_wing_tip','right_wing_base','right_wing_tip','tail_base','tail_tip']
uvs=[[0,8],[0,0],[23,12],[16,24],[23,12],[16,24],[3,20],[4,29]]
for v in 'ab':
 name='infected_phantom_'+v;g=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0];bones=g['bones'];bn={b['name']:b for b in bones};assert len(bn)==len(bones)
 tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA');debug=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A')
 for side in ('left','right'):
  assert bn[side+'_wing_base']['parent']=='body' and bn[side+'_wing_tip']['parent']==side+'_wing_base'
  base=bn[side+'_wing_base'];tip=bn[side+'_wing_tip'];expected=base['pivot'][0]+(6 if side=='left' else -6)
  assert np.allclose(tip['pivot'],[expected,base['pivot'][1],base['pivot'][2]])
 assert bn['tail_tip']['parent']=='tail_base' and bn['tail_base']['parent']=='body'
 if v=='a':assert bn['talon_l_blade']['parent']=='talon_left' and bn['wing_spine_2']['parent']=='right_wing_tip'
 else:assert bn['wing_bulb_lobe']['parent']=='left_wing_base' and bn['spore_lobe_1']['parent']=='spore_core'
 rect=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for uv in c['uv'].values():
    x,y=uv['uv'];w,h=uv['uv_size'];assert 0<=x<x+w<=S and 0<=y<y+h<=S;rect.append((x,y,w,h))
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not (x<X+W and X<x+w and y<Y+H and Y<y+h)
 inset=0;holes=0
 for n,uvbox in zip(parts,uvs):
  base,skin=bn[n]['cubes'];assert skin['inflate']==.25;masks={}
  src=gr._cube_uv({'uv':uvbox},base['size'])
  if n.startswith('right_wing'):src['east'],src['west']=src['west'],src['east']
  for f in faces:
   x,y=skin['uv'][f]['uv'];w,h=skin['uv'][f]['uv_size'];bx,by=base['uv'][f]['uv'];masks[f]=np.asarray(debug.crop((x,y,x+w,y+h)))>0
   sx,sy,sw,sh=src[f];flip=(n.startswith('right_wing')) != (f in ('east','west') and n!='head')
   for j in range(h):
    for i in range(w):
     top=tex.getpixel((x+i,y+j));under=tex.getpixel((bx+i,by+j))
     u=(i+.5)/w;vv=(j+.5)/h;fu=1-u if flip else u
     # У кончика крыла снизу используется силуэт верхней грани;
     # UV верхней грани развёрнута относительно мирового Z.
     ax,ay,aw,ah=src['up'] if f=='down' and n.endswith('wing_tip') else (sx,sy,sw,sh)
     av=1-vv if f=='up' and n.endswith('wing_tip') else vv
     source=srcim.getpixel((min(63,int(ax+fu*aw)),min(63,int(ay+av*ah))))
     assert bool(under[3])==bool(source[3]),(v,n,f,i,j,'incorrect silhouette')
     if not source[3]:
      assert not top[3],(v,n,f,i,j,'lost transparency');holes+=1
     if top[3]:assert masks[f][j,i] and top==under,(v,n,f,'overlay mismatch')
     if masks[f][j,i] and not top[3]:inset+=1
  eroded=erode_faces(masks)
  for f in faces:
   x,y=skin['uv'][f]['uv'];w,h=skin['uv'][f]['uv_size'];assert np.array_equal(np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0,eroded[f]),(v,n,f)
 # Одна и та же физическая мембрана видна сверху и снизу.
 for side in ('left','right'):
  c=bn[side+'_wing_tip']['cubes'][0];m=[]
  for f in ('up','down'):
   uv=c['uv'][f];x,y=uv['uv'];w,h=uv['uv_size'];m.append(np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0)
  assert np.array_equal(m[0],m[1][::-1,:]),(v,side,'wing silhouette mismatch')
  # Передняя кромка Z− цельная; вырезы на задней Z+, как в Java UV.
  assert np.all(m[0][0]) and np.any(~m[0][-1]),(v,side,'wing silhouette reversed')
 assert inset>100 and holes>50,(v,inset,holes)
 mask=glow.getchannel('A');assert {q[:3] for q in glow.getdata() if q[3]}=={(0,255,255)}
 organ=bn['grip_nerve' if v=='a' else 'wing_bulb_lobe']['cubes'][0]['uv']['up'];x,y=organ['uv'];w,h=organ['uv_size'];assert mask.crop((x,y,x+w,y+h)).getbbox()
 assert all(x<=X<x+w and y<=Y<y+h for Y in range(S) for X in range(S) if mask.getpixel((X,Y)))
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations']
 assert {k.split('.')[-1] for k in anim}=={'idle','fly','dive' if v=='a' else 'release','hurt','death'}
 for c in anim.values():
  assert set(c['bones']).issubset(bn)
  if c['loop']:
   for channels in c['bones'].values():
    for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
 fly=anim[f'animation.{name}.fly']['bones']
 for side in ('left','right'):
  for seg in ('base','tip'):
   track=fly[side+'_wing_'+seg]['rotation'];assert len(track)>20 and max(x[2] for x in track.values())-min(x[2] for x in track.values())>30
 for t,vec in fly['left_wing_base']['rotation'].items():
  assert vec[2]==-fly['right_wing_base']['rotation'][t][2] and vec[2]==fly['left_wing_tip']['rotation'][t][2]
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[x-inf for x in c['origin']];sz=[x+2*inf for x in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for pt in face:pts.append((world[b['name']]@np.array([*pt,1]))[:3])
 root=anim[f'animation.{name}.death']['bones']['death_root'];pivot=np.array(bn['death_root']['pivot']);low=[]
 assert list(root['position'].values())[0]==[0,0,0]
 for t,rot in root['rotation'].items():
  mat=gr._gecko_R(rot);position=np.array(root['position'][t]);floor=min((mat@(pt-pivot)+pivot+position)[1] for pt in pts);assert floor>=-.01,(v,t,floor);low.append(floor)
 assert abs(low[-1])<.01
 print(name,'wing hierarchy, vanilla alpha holes',holes,'UV 0, inset',inset,'5 clips, death key floor OK')
