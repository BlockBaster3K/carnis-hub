#!/usr/bin/env python3
"""Геометрические проверки древнего стража, не заменяющие проверку в игре."""
import json,sys
from pathlib import Path
from itertools import combinations
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
from skin_erosion import erode_faces
P=R/'04-artist/deliverables/Infected_Elder_Guardian_AB_WIP';faces=('north','south','east','west','up','down');S=512
for v in 'ab':
 name='infected_elder_guardian_'+v;g=json.loads((P/'models'/f'{name}.geo.json').read_text())['minecraft:geometry'][0];bones=g['bones'];bn={b['name']:b for b in bones};assert len(bn)==len(bones)
 tex=Image.open(P/'textures'/f'{name}.png').convert('RGBA');glow=Image.open(P/'textures'/f'{name}_glowmask.png').convert('RGBA');debug=Image.open(P/'previews'/f'{name}_base_infection_mask.png').getchannel('A')
 segments=['body_main','body_left','body_right','body_top','body_bottom','tail0','tail1','tail2','fin'];spikes=[f'spike{i}' for i in range(12)]
 assert all(bn[n]['parent']=='body' and len(bn[n]['cubes'])==1 and bn[n]['cubes'][0]['size']==[2,9,2] for n in spikes)
 assert bn['eye']['parent']=='body' and len(bn['eye']['cubes'])==1
 # Глаз перед наложением и заражение оставляет чистую зону его движения.
 assert bn['eye']['cubes'][0]['origin'][2] < bn['body_main']['cubes'][0]['origin'][2]-.25
 uv=bn['body_main']['cubes'][1]['uv']['north'];x,y=uv['uv'];w,h=uv['uv_size']
 assert tex.getchannel('A').crop((x+int(w*.25),y+int(h*.25),x+int(w*.75),y+int(h*.75))).getbbox() is None

 assert bn['tail0']['parent']=='body' and bn['tail1']['parent']=='tail0' and bn['tail2']['parent']=='tail1' and bn['fin']['parent']=='tail2'
 assert bn['tail_neural' if v=='a' else 'brood_tail']['parent']=='tail1'
 for n in spikes:
  b=bn[n];axis=gr._gecko_R(b['rotation'])@np.array([0,1,0]);p=np.array(b['pivot'])-np.array([0,16,0]);assert np.dot(axis,p)/np.linalg.norm(p)>.999,(n,axis,p)
 for n,f in [('body_left','west'),('body_right','east'),('body_main','north'),('body_top','up'),('body_bottom','down')]:
  uv=bn[n]['cubes'][0]['uv'][f];x,y=uv['uv'];w,h=uv['uv_size'];assert tex.getchannel('A').crop((x,y,x+w,y+h)).getextrema()==(255,255),(v,n,f,'outer surface missing')
 fin=bn['fin']['cubes'][0];patterns=[]
 for f in ('east','west'):
  uv=fin['uv'][f];x,y=uv['uv'];w,h=uv['uv_size'];patterns.append(np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0)
 assert patterns[0].sum()>0 and np.array_equal(patterns[0],patterns[1][:,::-1]),(v,'fin transparency differs')
 rect=[]
 for b in bones:
  for c in b.get('cubes',[]):
   for f,uv in c['uv'].items():
    x,y=uv['uv'];w,h=uv['uv_size'];assert 0<=x<x+w<=S and 0<=y<y+h<=S;rect.append((x,y,w,h))
    assert [w,h]==list(gr.face_sizes(c['size'])[f]),(v,b['name'],f,'not 1:1',c['size'],w,h)
 for (x,y,w,h),(X,Y,W,H) in combinations(rect,2):assert not(x<X+W and X<x+w and y<Y+H and Y<y+h)
 inset=0
 for n in segments:
  base,skin=bn[n]['cubes'];assert .25<=skin['inflate']<=.36;masks={}
  for f in faces:
   uv=skin['uv'][f];x,y=uv['uv'];w,h=uv['uv_size'];bx,by=base['uv'][f]['uv'];masks[f]=np.asarray(debug.crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     top=tex.getpixel((x+i,y+j))
     if top[3]:assert masks[f][j,i] and top==tex.getpixel((bx+i,by+j)),(v,n,f,'skin mismatch')
     if masks[f][j,i] and not top[3]:inset+=1
  eroded=erode_faces(masks)
  for f in faces:
   uv=skin['uv'][f];x,y=uv['uv'];w,h=uv['uv_size'];assert np.array_equal(np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0,eroded[f]),(v,n,f)
 assert inset>20
 if True:
  # Переходы между РАЗНЫМИ кубами ванильного корпуса, а не только внутри каждого.
  def face_patch(n,layer,f,img):
   uv=bn[n]['cubes'][layer]['uv'][f];x,y=uv['uv'];w,h=uv['uv_size']
   return np.asarray(img.crop((x,y,x+w,y+h)))
  side_name='body_right' if v=='a' else 'body_left';side_idx=0 if v=='a' else -1;topface='east' if v=='a' else 'west'
  top=face_patch('body_top',1,topface,debug)[-1,:]>0
  if v=='b':top=top[::-1]
  side=face_patch(side_name,1,'up',debug)[:,side_idx]>0
  assert top.sum()>2 and np.array_equal(top,side),'разрыв между верхней и боковой пластинами'
  c1=face_patch('body_top',0,topface,tex)[-1,:,:3].astype(int)
  if v=='b':c1=c1[::-1]
  c2=face_patch(side_name,0,'up',tex)[:,side_idx,:3].astype(int)
  assert np.abs(c1[top]-c2[top]).mean()<6,'скачок цвета плоти на шве'
  main=face_patch('body_main',1,'up',debug)>0
  front=face_patch('body_top',1,'north',debug)[-1,::-1]>0
  back=face_patch('body_top',1,'south',debug)[-1,:]>0
  assert np.count_nonzero(main[1,:]!=front)<=2 and np.count_nonzero(main[-2,:]!=back)<=2,'разрыв на уступе панциря'
 mask=glow.getchannel('A');assert {p[:3] for p in glow.getdata() if p[3]}=={(0,255,255)}
 uv=bn['mental_lobe' if v=='a' else 'brood_side_lobe']['cubes'][0]['uv']['up'];x,y=uv['uv'];w,h=uv['uv_size'];assert mask.crop((x,y,x+w,y+h)).getbbox()
 glow_bones=['mental_lobe','brain_front_fold'] if v=='a' else ['brood_side_lobe','outer_pod_left','outer_pod_right']
 allowed=set()
 for n in glow_bones:
  uv=bn[n]['cubes'][0]['uv']['up'];x,y=uv['uv'];w,h=uv['uv_size'];assert mask.crop((x,y,x+w,y+h)).getbbox()
  allowed.update((X,Y) for Y in range(y,y+h) for X in range(x,x+w))
 assert all((X,Y) in allowed for Y in range(S) for X in range(S) if mask.getpixel((X,Y)))
 if v=='a':assert all(n in bn for n in ['leviathan_brain','antenna_left_tip','antenna_right_tip','crest_front'])
 else:assert all(bn[n]['parent']=='brood_core' for n in ['outer_pod_left','outer_pod_right','capsule_middle','nursery_rim_front'])
 anim=json.loads((P/'animations'/f'{name}.animation.json').read_text())['animations'];assert {k.split('.')[-1] for k in anim}=={'idle','swim','mental' if v=='a' else 'spawn','hurt','death'}
 for c in anim.values():
  assert set(c['bones']).issubset(bn)
  if c['loop']:
   for channels in c['bones'].values():
    for track in channels.values():assert list(track.values())[0]==list(track.values())[-1]
 swim=anim[f'animation.{name}.swim']['bones'];assert set(swim)==set(spikes+['eye','tail0','tail1','tail2'])
 for i,n in enumerate(['tail0','tail1','tail2']):
  vals=list(swim[n]['rotation'].values());assert max(p[1] for p in vals)-min(p[1] for p in vals)>[17,35,53][i]
 # Проверка совпадающих фронтальных граней в позе покоя с учётом
 # поворотов ВСЕХ родителей; прозрачность не используется как оправдание.
 world=gr.bone_world_matrices(bones,gecko=True);surfaces=[]
 for b in bones:
  for ci,c in enumerate(b.get('cubes',[])):
   inf=c.get('inflate',0);lo=[x-inf for x in c['origin']];sz=[x+2*inf for x in c['size']]
   for face,corners in gr.cube_corners(lo,sz).items():
    p=np.array([(world[b['name']]@np.array([*q,1]))[:3] for q in corners]);n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n)
    surfaces.append((b['name'],ci,face,p,n))
 for a,b in combinations(surfaces,2):
  if a[:2]==b[:2] or np.dot(a[4],b[4])<1-1e-8 or abs(np.dot(a[4],b[3][0]-a[3][0]))>1e-7:continue
  # Separating axis test: строго положительное перекрытие прямоугольников.
  overlap=True
  for pts2 in (a[3],b[3]):
   for edge in (pts2[1]-pts2[0],pts2[3]-pts2[0]):
    axis=np.cross(a[4],edge);axis/=np.linalg.norm(axis)
    pa=a[3]@axis;pb=b[3]@axis
    if min(pa.max(),pb.max())-max(pa.min(),pb.min())<=1e-6:overlap=False;break
   if not overlap:break
  assert not overlap,(v,'coplanar front faces',a[:3],b[:3])
 pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[x-inf for x in c['origin']];sz=[x+2*inf for x in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for pt in face:pts.append((world[b['name']]@np.array([*pt,1]))[:3])
 root=anim[f'animation.{name}.death']['bones']['death_root'];pivot=np.array(bn['death_root']['pivot']);assert list(root['position'].values())[0]==[0,0,0]
 lows=[]
 for t,rot in root['rotation'].items():
  mat=gr._gecko_R(rot);pos=np.array(root['position'][t]);low=min((mat@(pt-pivot)+pivot+pos)[1] for pt in pts);assert low>=-.01,(v,t,low);lows.append(low)
 assert abs(lows[-1])<.01
 print(name,'12 radial spikes, eye, tail, outer hull/fin, UV 0, inset',inset,'5 clips, death keys OK')
