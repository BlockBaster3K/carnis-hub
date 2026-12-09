#!/usr/bin/env python3
"""Древний страж A/B: ванильная основа и авторские заражённые органы."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Elder_Guardian_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','previews','viewer','animations'): (P/d).mkdir(parents=True,exist_ok=True)
faces=('up','down','east','west','north','south');S=512;scale=1
vanilla=Image.open(P/'reference/guardian_elder.png').convert('RGBA')

def surface(f,u,v):
 return {'north':(1-u,1-v,0), 'south':(u,1-v,1), 'east':(1,1-v,u), 'west':(0,1-v,1-u), 'up':(u,1,v), 'down':(u,0,1-v)}[f]

def infection(part,f,u,v,var):
 x,y,z=surface(f,u,v)
 if part.startswith('tail'):
  cx,cy,cz,rx,ry,rz=((.7,.72,.45,.48,.7,.75) if var=='a' else (.25,.60,.52,.48,.75,.7))
 elif part=='fin':
  cx,cy,cz,rx,ry,rz=((.5,.70,.5,.65,.48,.7) if var=='a' else (.5,.35,.48,.65,.48,.7))
 else:
  # Разные пятна на родных пластинах; центр лица вокруг глаза не затрагиваем.
  side=(.78 if var=='a' else .22)
  cx,cy,cz,rx,ry,rz=side,(.72 if var=='a' else .45),(.58 if var=='a' else .72),.48,.58,.7
  if part=='body_left':cx=.18 if var=='a' else .72
  if part=='body_right':cx=.82 if var=='a' else .28
  if f=='north' and part=='body_main' and .16<x<.84 and .18<y<.82:return 0
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)
 return max(0,min(1,(1.12+.07*math.sin(15*x+17*y+13*z+len(part))-d)/.32))

def body_flesh(c,f,u,v,var):
 """Одно поле заражения для всех пяти кубов единого панциря."""
 q=surface(f,u,v);o=c['origin'];sz=c['size'];X,Y,Z=(o[k]+q[k]*sz[k] for k in range(3))
 # Открытый глаз — область на лицевой грани основного куба.
 if f=='north' and c['size']==[12,12,16] and -4.1<X<4.1 and 12.16<Y<19.84:
  return 0,(X,Y,Z)
 clusters=([(4.0,22.2,-2.5,5.0,4.6,6.0),(7.0,17.7,-.4,3.8,6.4,6.5),(3.1,23.0,3.6,4.6,3.8,5.4)] if var=='a' else [(-4.0,11.5,1.2,5,5.4,6.2),(-7.0,15.0,-.2,3.8,6.0,6.2),(-3.0,20.2,3.0,4.6,4.0,5.3)])
 strength=0
 for cx,cy,cz,rx,ry,rz in clusters:
  d=math.sqrt(((X-cx)/rx)**2+((Y-cy)/ry)**2+((Z-cz)/rz)**2)
  rag=.055*math.sin(.8*X+1.1*Y+.9*Z)+.035*math.sin(1.4*X-.6*Y+1.2*Z)
  strength=max(strength,max(0,min(1,(1.12+rag-d)/.32)))
 return strength,(X,Y,Z)

def tissue_world(point):
 X,Y,Z=point
 q=F.fbm(.7*X+.31*Z,.7*Y+.29*Z,2.3,3)
 q=max(0,min(1,.5+(q-.5)*1.8))
 return (round(92+60*q),round(13+19*q),round(20+22*q))

def tissue(u,v,seed):
 q=max(0,min(1,.5+(F.fbm(8*u,8*v,seed,3)-.5)*1.8))
 return (round(92+60*q),round(13+19*q),round(20+22*q))

def form_bones():
 # GuardianModel 1.20.1; y преобразована из Java в высоту Bedrock (+8 для плавания).
 # Геометрия шипов независима; они направлены радиально к 12 точкам ванили.
 bones=[{'name':'death_root','pivot':[0,16,0]}, {'name':'body','parent':'death_root','pivot':[0,16,0]}];srcs={}
 def cube(n,parent,p,o,sz,uv,rot=None,mirror=False):
  c={'origin':o,'size':sz};b={'name':n,'parent':parent,'pivot':p,'cubes':[c]}
  if rot:b['rotation']=rot
  bones.append(b);src=gr._cube_uv({'uv':uv},sz)
  # У боковых пластин полезная грань атласа должна смотреть наружу.
  if n=='body_left':src['east'],src['west']=src['west'],src['east']
  if n=='fin':src['west']=src['east']
  srcs[n]=src
 cube('body_main','body',[0,16,0],[-6,10,-8],[12,12,16],[0,0])
 cube('body_left','body',[0,16,0],[-8,10,-6],[2,12,12],[0,28])
 cube('body_right','body',[0,16,0],[6,10,-6],[2,12,12],[0,28],mirror=True)
 cube('body_top','body',[0,16,0],[-6,22,-6],[12,2,12],[16,40])
 cube('body_bottom','body',[0,16,0],[-6,8,-6],[12,2,12],[16,40])
 cube('eye','body',[0,16,-8.32],[-1,15,-8.32],[2,2,1],[8,0])
 cube('tail0','body',[0,16,7],[-2,14,7],[4,4,8],[40,0])
 cube('tail1','tail0',[0,16,14],[-1.5,14.45,14],[3,3,7],[0,54])
 cube('tail2','tail1',[0,16,20],[-1,14.9,20],[2,2,6],[41,32])
 cube('fin','tail2',[0,16,20],[-.25,12.5,23],[1,9,9],[25,19])
 X=[0,0,8,-8,-8,8,8,-8,0,0,8,-8]
 Y=[-8,-8,-8,-8,0,0,0,0,8,8,8,8]
 Z=[8,-8,0,0,-8,-8,8,8,8,-8,0,0]
 for i,(x,y,z) in enumerate(zip(X,Y,Z)):
  d=math.sqrt(x*x+y*y+z*z);dx,dy,dz=x/d,-y/d,z/d
  rx=-math.degrees(math.asin(dz));rz=math.degrees(math.atan2(dx,dy))
  p=[x,16-y,z];cube(f'spike{i}','body',p,[x-1,p[1]-4.5,z-1],[2,9,2],[0,0],[rx,0,rz])
 return bones,srcs,0

def add(bones,name,parent,origin,size,material,rotation=None):
 # Наросты заданы в модельных единицах Minecraft.
 # Целые размеры гарантируют ровно один тексель на единицу каждой грани.
 # Незаметный сдвиг разносит совпадающие поверхности отдельных наростов.
 i=sum(1 for b in bones if b['name'] not in ('death_root','body'))
 o=[x*scale + (i*.011 if j==0 else i*.013 if j==1 else i*.017) for j,x in enumerate(origin)]
 sz=[max(1,round(x*scale)) for x in size]
 pivot=[round(o[j]+sz[j]/2,4) for j in range(3)]
 bone={'name':name,'parent':parent,'pivot':pivot,'cubes':[{'origin':o,'size':sz}]}
 if rotation:bone['rotation']=rotation
 bones.append(bone);return bone['cubes'][0],material,None,name

def animations(var,bones):
 names={b['name'] for b in bones};result={}
 def smooth(p,stages):
  for (a,v),(b,w) in zip(stages,stages[1:]):
   if p<=b:
    t=max(0,min(1,(p-a)/(b-a)));t=t*t*(3-2*t);return v+(w-v)*t
  return stages[-1][1]
 def build(key,length,loop,fn):
  tracks={};steps=round(length*24)
  for i in range(steps+1):
   t=length*i/steps;pose=fn(i/steps);ts=f'{t:.4f}'
   for name,channels in pose.items():
    assert name in names,(name,key)
    for ch,vec in channels.items():tracks.setdefault(name,{}).setdefault(ch,{})[ts]=[round(q,3) for q in vec]
  if loop:
   for channels in tracks.values():
    for values in channels.values():values[list(values)[-1]]=values[list(values)[0]][:]
  result[f'animation.infected_elder_guardian_{var}.{key}']={'loop':loop,'animation_length':length,'bones':tracks}
 def swim(p):
  t=2*math.pi*p;wave=math.sin(t);out={}
  for i,amp in enumerate([9,18,27]):out[f'tail{i}']={'rotation':[0,amp*wave,0]}
  out['eye']={'position':[1.1*math.sin(t*.999),.3*math.sin(t),0]}
  for i,b in enumerate([q for q in bones if q['name'].startswith('spike')]):
   x,y,z=b['pivot'];k=.01*math.cos(t+i);out[b['name']]={'position':[x*k,(y-16)*k,z*k]}
  return out
 def idle(p):
  out=swim(p)
  if var=='b':out['brood_core']={'scale':[1,1+.025*math.sin(2*math.pi*p),1]}
  return out
 def attack(p):
  k=smooth(p,[(0,0),(.25,1),(.57,.65),(1,0)])
  if var=='a':
   return {'mental_crown':{'scale':[1+.16*k]*3},'body':{'rotation':[-7*k,0,0]},'eye':{'position':[0,-.4*k,0]},'tail0':{'rotation':[0,5*k,0]}}
  return {'brood_core':{'scale':[1,1+.19*k,1]},'body':{'rotation':[7*k,0,0]},'tail0':{'rotation':[0,-8*k,0]},'tail1':{'rotation':[0,12*k,0]}}
 def hurt(p):
  k=smooth(p,[(0,0),(.25,1),(.55,-.4),(1,0)])
  return {'body':{'rotation':[6*k,0,0]},'tail0':{'rotation':[0,12*k,0]}}
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[c['origin'][i]-inf for i in range(3)];sz=[c['size'][i]+2*inf for i in range(3)]
   for face in gr.cube_corners(lo,sz).values():
    for p in face:pts.append((world[b['name']]@gr.np.array([*p,1]))[:3])
 pivot=gr.np.array(next(b['pivot'] for b in bones if b['name']=='death_root'))
 def death(p):
  angle=90*math.sqrt(max(0,min(1,p)));R=gr._gecko_R([0,0,angle]);low=min((R@(pt-pivot)+pivot)[1] for pt in pts)
  return {'death_root':{'rotation':[0,0,angle],'position':[0,max(-low,-low*(p*p*(3-2*p))),0]}}
 build('idle',2,True,idle);build('swim',1.5,True,swim);build('mental' if var=='a' else 'spawn',1,False,attack)
 build('hurt',.5,False,hurt);build('death',.75,False,death)
 return result

def make(var):
 name='infected_elder_guardian_'+var;bones,srcs,shift=form_bones();parts=[]
 for n in list(srcs):
  b=next(x for x in bones if x['name']==n);c=b['cubes'][0];src=srcs[n]
  if n=='eye' or n.startswith('spike'):
   parts.append((c,'vanilla',src,n));continue
  parts.append((c,'base',src,n))
  shell={'origin':c['origin'][:],'size':c['size'][:],'inflate':round(.25+.04*(['body_main','body_left','body_right','body_top','body_bottom'].index(n) if n.startswith('body_') else ['tail0','tail1','tail2','fin'].index(n)),3)};b['cubes'].append(shell);parts.append((shell,'decal',None,n))
 def organ(n,parent,o,sz,rot=None,mat='flesh'):
  item=add(bones,n,parent,o,sz,mat,rot);item[0]['origin'][1]+=shift;bones[-1]['pivot'][1]+=shift;parts.append(item)
 if var=='a':
  # Ментальный орган пророс через верхний панцирь: асимметричная
  # корона, разломы, костяные рёбра и нервные отростки.
  organ('mental_crown','body',[.1,22.3,-3.4],[5.3,2.4,5.3],[0,0,-8])
  organ('mental_lobe','mental_crown',[1.0,28.2,-2.7],[2.6,1.7,2.7],mat='lobe_cyan')
  organ('mental_lobe_2','mental_crown',[3.5,23.6,-.65],[2.2,2.0,2.4],[0,0,8])
  organ('mental_lobe_3','mental_crown',[.4,23.5,.9],[2.2,1.6,2.6],[0,0,-7])
  organ('crown_horn_front','mental_crown',[.5,24.0,-3.3],[1.0,4.6,1.3],[0,0,18],mat='bone')
  organ('crown_horn_side','mental_crown',[4.5,23.5,-1.8],[1.1,4.5,1.2],[0,0,-23],mat='bone')
  organ('crown_horn_rear','mental_crown',[3.9,27.5,2.3],[1.0,3.6,1.1],[13,0,0],mat='bone')
  organ('brain_root_side','body',[6.8,17.3,-3.6],[2.6,3.6,4.5],[0,0,-9])
  organ('sensory_ridge','body',[7.9,19.7,-2.0],[1.2,2.8,1.2],[0,0,-25],mat='bone')
  organ('broken_shield','body',[7.5,13.8,.1],[1.5,2.3,3.0],[0,0,-10],mat='bone')
  organ('brain_root_rear','body',[1.6,20.5,3.7],[2.8,2.5,3.4])
  organ('tail_neural','tail1',[-1.3,16.2,15.6],[2.7,2.0,3.4])
  organ('tail_hook','tail2',[-.9,16.0,23],[1.2,2.3,4.2],[0,0,6],mat='bone')
  organ('ventral_nerve','body',[3.0,6.0,1.2],[2.2,1.7,2.4])
  # Большой раскрытый нервный гребень: объёмные доли и антенны
  # вырастают из короны, не подменяя двенадцать ванильных шипов.
  organ('leviathan_brain','mental_crown',[-2.8,24.0,-3.8],[8.4,4.4,7.1])
  organ('brain_front_fold','mental_crown',[-2.4,27.3,-3.7],[3.2,2.6,3.1],[0,0,8],mat='lobe_cyan')
  organ('brain_rear_fold','mental_crown',[1.1,27.3,.3],[3.7,2.4,3.0],[0,0,-9])
  organ('antenna_left_root','mental_crown',[-5.6,24.2,-2.4],[3.4,1.5,1.6],[0,0,14],mat='bone')
  organ('antenna_left_tip','antenna_left_root',[-8.8,25.0,-2.8],[3.8,1.0,1.1],[0,0,18],mat='bone')
  organ('antenna_right_root','mental_crown',[5.0,24.1,-1.5],[3.5,1.5,1.6],[0,0,-14],mat='bone')
  organ('antenna_right_tip','antenna_right_root',[8.0,24.9,-1.9],[3.7,1.0,1.1],[0,0,-18],mat='bone')
  organ('crest_front','mental_crown',[-1.5,27.2,-4.3],[1.1,5.0,1.1],[0,0,13],mat='bone')
  organ('crest_back','mental_crown',[2.6,27.0,2.4],[1.0,4.1,1.0],[0,0,-14],mat='bone')
  organ('neural_drape','body',[6.8,14.8,-5.7],[3.0,4.9,2.8],[0,0,-8])
  organ('nerve_barb','body',[9.0,15.0,-5.5],[1.3,3.0,1.0],[0,0,-28],mat='bone')
 else:
  # Колыбель: нижняя камера с множеством долей, рёбрами и выходом,
  # а боковые кисты и хвостовой рукав показывают распространение.
  organ('brood_core','body',[-5.2,6.7,-.5],[5.0,3.4,6.0],[0,0,8])
  organ('brood_lobe_1','brood_core',[-5.6,5.2,-.8],[2.5,2.6,2.4],[0,0,8])
  organ('brood_lobe_2','brood_core',[-3.0,4.9,1.2],[2.6,2.7,2.5],[0,0,-8])
  organ('brood_lobe_3','brood_core',[-4.9,5.3,3.8],[2.2,2.4,2.4],[0,0,6])
  organ('brood_rib_front','brood_core',[-5.3,5.4,-.7],[.9,3.7,1.1],[0,0,13],mat='bone')
  organ('brood_rib_side','brood_core',[-.8,5.8,.8],[.9,3.5,1.1],[0,0,-16],mat='bone')
  organ('brood_rib_rear','brood_core',[-4.2,5.4,4.8],[.9,3.2,1.2],[0,0,9],mat='bone')
  organ('brood_outlet','brood_core',[-3.4,5.6,5.0],[1.8,1.8,2.5],[0,0,0],mat='bone')
  organ('brood_side_root','body',[-8.6,13.5,-1.7],[3.3,4.5,4.4],[0,0,8])
  organ('brood_side_lobe','brood_side_root',[-10.2,17.0,-1],[2.1,1.5,2.2],mat='lobe_cyan')
  organ('brood_side_cyst','brood_side_root',[-10.4,13.3,.8],[2.0,2.6,2.3])
  organ('brood_side_rib','brood_side_root',[-10,16,-2.2],[.8,2.9,1.0],[0,0,18],mat='bone')
  organ('brood_back','body',[-4.8,20.7,2.0],[3.2,2.2,3.5],[0,0,8])
  organ('brood_back_spine','body',[-4.4,22.2,3.4],[.9,2.7,1],[0,0,12],mat='bone')
  organ('brood_tail','tail1',[-2.4,15.4,15.3],[4,2.3,3.7])
  organ('brood_tail_tip','tail2',[-.9,16,22.3],[1.1,1.8,3.1],mat='bone')
  # Крупная утроба выступает за контур корпуса; отдельные капсулы
  # видны спереди и сбоку, а наружные дуги удерживают их как клетку.
  organ('nursery_saddle','brood_core',[-7.0,6.7,-5.0],[13.4,3.2,10.0])
  organ('capsule_front_left','brood_core',[-6.6,3.0,-5.2],[3.5,4.2,3.8],[0,0,8])
  organ('capsule_front_right','brood_core',[2.1,3.1,-5.0],[3.6,4.1,3.8],[0,0,-8])
  organ('capsule_middle','brood_core',[-1.8,2.7,-3.6],[3.6,4.4,4.2])
  organ('capsule_rear_left','brood_core',[-6.0,3.2,.4],[3.8,4.0,4.0],[0,0,7])
  organ('capsule_rear_right','brood_core',[2.0,3.2,.6],[3.6,4.0,4.0],[0,0,-7])
  organ('nursery_rim_front','brood_core',[-6.9,6.1,-6.1],[13.2,1.1,1.1],mat='bone')
  organ('nursery_rim_left','brood_core',[-7.2,6.0,-5.8],[1.1,1.1,10.0],mat='bone')
  organ('nursery_rim_right','brood_core',[5.4,5.8,-5.8],[1.1,1.1,10.6],mat='bone')
  organ('nursery_rim_back','brood_core',[-6.9,6.25,4.5],[13.2,1.1,1.1],mat='bone')
  organ('capsule_claw_left','brood_core',[-7.2,3.0,-4.6],[1.0,3.8,1.0],[0,0,12],mat='bone')
  organ('capsule_claw_right','brood_core',[5.7,3.0,-4.6],[1.0,3.8,1.0],[0,0,-12],mat='bone')
  organ('rear_brood_tube','body',[-3.8,9.0,6.6],[6.3,3.4,3.3])
  organ('rear_tube_rim','rear_brood_tube',[-3.4,9.3,9.1],[5.4,2.8,1.4],mat='bone')
  organ('outer_pod_left','brood_core',[-10.2,5.6,-4.5],[3.4,4.3,3.8],[0,0,9],mat='lobe_cyan')
  organ('outer_pod_right','brood_core',[6.8,5.6,-3.5],[3.4,4.5,3.8],[0,0,-9],mat='lobe_cyan')
  organ('outer_pod_left_strap','brood_core',[-10.2,5.2,-4.9],[1.0,4.0,1.0],[0,0,12],mat='bone')
  organ('outer_pod_right_strap','brood_core',[9.1,5.2,-3.9],[1.0,4.0,1.0],[0,0,-12],mat='bone')
 # После добавления когтей и прозрачных слоёв пересчитываем опору в покое.
 world=gr.bone_world_matrices(bones,gecko=True);lowest=0
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[x-inf for x in c['origin']];sz=[x+2*inf for x in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for pt in face:lowest=min(lowest,float((world[b['name']]@gr.np.array([*pt,1]))[1]))
 for b in bones:
  b['pivot'][1]-=lowest
  for c in b.get('cubes',[]):c['origin'][1]-=lowest
 rects=[]
 for i,(c,mat,src,n) in enumerate(parts):
  for f,(w,h) in gr.face_sizes(c['size']).items():
   # Один пиксель UV на одну единицу номинальной геометрии каждой грани.
   density=1
   rects.append(((i,f),max(1,math.ceil(w*density)),max(1,math.ceil(h*density))))
 packed,_,overflow=gr.pack_uv(rects,tex_w=S,tex_h=S,pad=2);assert not overflow and not gr.uv_overlap(packed)
 tex=Image.new('RGBA',(S,S));glow=Image.new('RGBA',(S,S));debug=Image.new('RGBA',(S,S));rng=random.Random(834 if var=='a' else 735)
 for i,(c,mat,src,n) in enumerate(parts):
  c['uv']={}
  for f in faces:
   x,y,w,h=packed[i,f];c['uv'][f]={'uv':[x,y],'uv_size':[w,h]}
   for iy in range(h):
    for ix in range(w):
     u=(ix+.5)/w;v=(iy+.5)/h
     if mat=='vanilla':
      sx,sy,sw,sh=src[f];flip=(f in ('east','west') and n!='eye')
      base=vanilla.getpixel((min(63,int(sx+(1-u if flip else u)*sw)),min(63,int(sy+v*sh))))
      if base[3]:tex.putpixel((x+ix,y+iy),base)
      continue
     if mat in ('base','decal'):
      unified=n.startswith('body_')
      sig,point=body_flesh(c,f,u,v,var) if unified else (infection(n,f,u,v,var),None)
      sx,sy,sw,sh=srcs[n][f];flip=(n=='body_right') != (f in ('east','west') and n!='eye')
      if n=='fin' and f=='west':flip=not flip
      fu=1-u if flip else u
      base=vanilla.getpixel((min(63,int(sx+fu*sw)),min(63,int(sy+v*sh))))
      if not base[3] or (mat=='decal' and sig<.48):continue
      seed=sum((j+1)*ord(ch) for j,ch in enumerate(n))*.013
      meat=tissue_world(point) if unified else tissue(u,v,seed)
      rgb=meat if sig>=.48 else tuple(round(base[k]*(1-min(1,sig/.48))+meat[k]*min(1,sig/.48)) for k in range(3))
      if mat=='decal':debug.putpixel((x+ix,y+iy),(255,255,255,255))
     else:
      # Деталь отмеряется в модельных единицах, а не растягивается
      # на всю грань органа; 1 единица грани = 1 пиксель атласа.
      q=surface(f,u,v);point=tuple(c['origin'][k]+q[k]*c['size'][k] for k in range(3))
      if mat!='bone':rgb=tissue_world(point)
      else:
       grain=F.fbm(point[0]*.7+point[2]*.31,point[1]*.7+point[2]*.29,1.3,3)
       rgb=(round(184+25*grain),round(184+24*grain),round(178+23*grain))
      # Нервы запечены в UV грани доли, не висят в воздухе.
      if mat=='lobe_cyan' and f=='up':
       dot=(ix==w//2 and iy==h//2) or math.hypot(u-.54,v-.53)<.16
       branch=(abs(u-(.54+.35*(v-.53)))<.07 and .15<v<.9) or (abs(v-(.53+.4*(u-.54)))<.07 and .2<u<.85)
       if dot or branch:rgb=(0,255,255);glow.putpixel((x+ix,y+iy),(0,255,255,255))
     tex.putpixel((x+ix,y+iy),(*rgb,255))
 # Рёбра маски каждой части сводим с соседями и синхронизируем цвет с основой.
 edges=[(('north','left'),('east','left'),False),(('north','right'),('west','right'),False),(('south','right'),('east','right'),False),(('south','left'),('west','left'),False),
        (('north','top'),('up','top'),True),(('south','top'),('up','bottom'),False),(('north','bottom'),('down','bottom'),True),(('south','bottom'),('down','top'),False),
        (('east','top'),('up','right'),False),(('west','top'),('up','left'),True),(('east','bottom'),('down','right'),True),(('west','bottom'),('down','left'),False)]
 def edge(c,f,side):
  uv=c['uv'][f];x,y=uv['uv'];w,h=uv['uv_size']
  return ([(x,y+j) for j in range(h)] if side=='left' else [(x+w-1,y+j) for j in range(h)] if side=='right' else [(x+j,y) for j in range(w)] if side=='top' else [(x+j,y+h-1) for j in range(w)])
 for n in [k for k in srcs if k!='eye' and not k.startswith('spike')]:
  b=next(x for x in bones if x['name']==n);base,shell=b['cubes']
  for _ in range(12):
   for (f1,e1),(f2,e2),rev in edges:
    aa,bb=edge(shell,f1,e1),edge(shell,f2,e2);ba,bc=edge(base,f1,e1),edge(base,f2,e2)
    if rev:bb=bb[::-1];bc=bc[::-1]
    assert len(aa)==len(bb)==len(ba)==len(bc)
    for a,b,ca,cb in zip(aa,bb,ba,bc):
     pa,pb=tex.getpixel(a),tex.getpixel(b)
     if not(pa[3] or pb[3]) or not(tex.getpixel(ca)[3] and tex.getpixel(cb)[3]):continue
     col=pa if pa[3] else pb
     if pa[3] and pb[3]:col=tuple(round((pa[k]+pb[k])/2) for k in range(3))+(255,)
     for dest in (a,b,ca,cb):tex.putpixel(dest,col)
 # Прямая сшивка UV между двумя разными кубами: край верхней и боковой пластины.
 # Это не стирает отступ от внешней границы инфекции при последующей эрозии.
 top=next(b for b in bones if b['name']=='body_top')['cubes']
 side=next(b for b in bones if b['name']==('body_right' if var=='a' else 'body_left'))['cubes']
 f=('east' if var=='a' else 'west');which=('left' if var=='a' else 'right')
 ta=edge(top[1],f,'bottom');tb=edge(top[0],f,'bottom');sa=edge(side[1],'up',which);sb=edge(side[0],'up',which)
 if var=='b':ta=ta[::-1];tb=tb[::-1]
 for t,bt,q,bq in zip(ta,tb,sa,sb):
  p1,p2=tex.getpixel(t),tex.getpixel(q)
  if not (p1[3] or p2[3]) or not (tex.getpixel(bt)[3] and tex.getpixel(bq)[3]):continue
  col=(tuple(round((p1[k]+p2[k])/2) for k in range(3))+(255,) if p1[3] and p2[3] else p1 if p1[3] else p2)
  for dest in (t,bt,q,bq):tex.putpixel(dest,col)
 for n in [k for k in srcs if k!='eye' and not k.startswith('spike')]:
  base,shell=next(x for x in bones if x['name']==n)['cubes'];masks={}
  for f in faces:
   x,y=shell['uv'][f]['uv'];w,h=shell['uv'][f]['uv_size'];masks[f]=gr.np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     if masks[f][j,i]:debug.putpixel((x+i,y+j),(255,255,255,255))
  shrink=erode_faces(masks)
  for f in faces:
   x,y=shell['uv'][f]['uv'];w,h=shell['uv'][f]['uv_size']
   for j in range(h):
    for i in range(w):
     if masks[f][j,i] and not shrink[f][j,i]:tex.putpixel((x+i,y+j),(0,0,0,0))
 tex.save(P/'textures'/f'{name}.png');glow.save(P/'textures'/f'{name}_glowmask.png');glow.save(P/'textures'/f'{name}_e.png');debug.save(P/'previews'/f'{name}_base_infection_mask.png')
 data={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':S,'texture_height':S,'visible_bounds_width':6,'visible_bounds_height':4,'visible_bounds_offset':[0,1,0]},'bones':bones}]}
 gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps(data,indent=2)+'\n');bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):
  im=gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=700,px_per_unit=9,gecko=True,edges=False);im.convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 clips=animations(var,bones);(P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 print(name,'bones',len(bones),'cubes',len(cc),'UV',len(rects),'overlap 0')
 world=gr.bone_world_matrices(bones,gecko=True); points=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[x-inf for x in c['origin']];sz=[x+2*inf for x in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for pt in face:points.append((world[b['name']]@gr.np.array([*pt,1]))[:3])
 points=gr.np.array(points);mins=points.min(axis=0)*2.35;maxs=points.max(axis=0)*2.35
 size=[round(float(x/16),2) for x in maxs-mins];center=[round(float(x),2) for x in (mins+maxs)/2]
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':size,'center':center,'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}

manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for n in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ДРЕВНИЙ СТРАЖ — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=elder-r5"')
h=h.replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Ментальный левиафан\' : \'B — Колыбель паразитов\') + ` · ${m.cubes} кубов`;')
s=s.replace('let root = new THREE.Group(); scene.add(root);', 'let root = new THREE.Group(); root.scale.setScalar(2.35); scene.add(root);')
s=s.replace('modelCenter.set(meta.center[0], meta.size[1] * 8, meta.center[2]);', 'modelCenter.set(meta.center[0], meta.center[1], meta.center[2]);')
s=s.replace('controls.maxPolarAngle = Math.PI * 0.55;', 'controls.maxPolarAngle = Math.PI * 0.98;')
s=s.replace('габарит В×Ш×Г', 'примерный габарит В×Ш×Г')
s=s.replace('const span = Math.max(modelH, 16);', 'const span = Math.max(modelH, 132);')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);').replace('сетка 20 fps','ключи 24/с')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=elder-r5`').replace('${name}.geo.json`','${name}.geo.json?v=elder-r5`').replace('${name}.png`','${name}.png?v=elder-r5`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=elder-r5`').replace("fetch('./models.json')","fetch('./models.json?v=elder-r5')")
js.write_text(s)
