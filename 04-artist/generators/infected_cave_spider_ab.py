#!/usr/bin/env python3
"""Пещерный паук A/B: ванильный корпус, восемь ног, инфекция и анимации."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Cave_Spider_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','previews','viewer','animations'): (P/d).mkdir(parents=True,exist_ok=True)
faces=('up','down','east','west','north','south');S=256;scale=.7
vanilla=Image.open(P/'reference/cave_spider.png').convert('RGBA')

def surface(f,u,v):
 return {'north':(1-u,1-v,0), 'south':(u,1-v,1), 'east':(1,1-v,u), 'west':(0,1-v,1-u), 'up':(u,1,v), 'down':(u,0,1-v)}[f]

def infection(part,f,u,v,var):
 x,y,z=surface(f,u,v)
 if part=='head':
  cx,cy,cz,rx,ry,rz=((.92,.80,.10,.31,.33,.25) if var=='a' else (.08,.40,.12,.28,.34,.25))
 elif part=='body0':
  cx,cy,cz,rx,ry,rz=((.1,.86,.66,.42,.37,.48) if var=='a' else (.87,.75,.68,.40,.40,.48))
 elif part=='body1':
  cx,cy,cz,rx,ry,rz=((.25,1,.48,.42,.33,.43) if var=='a' else (.70,.72,.83,.55,.65,.62))
 else:
  # Восемь разных рисунков — продольные раны, а не повтор на всех ногах.
  side,index=part.split('_');index=int(index);flip=side=='left'
  cx=((.24+.13*index)% .8)+.08
  if flip: cx=1-cx
  cy,cz=(.7 if (index%2==0) else .3),(.48 if var=='a' else (.43+.04*index))
  rx,ry,rz=(.19+.02*((index+flip)%3),.85,.9)
  if var=='b':cx=max(.08,min(.92,1-cx+.1*math.sin(index)))
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)
 edge=.08*math.sin(15*x+18*y+12*z+int(part[-1]) if part[-1].isdigit() else 15*x+18*y+12*z)
 return max(0,min(1,(1.12+edge-d)/.32))

def tissue(u,v,seed):
 q=max(0,min(1,.5+(F.fbm(8*u,8*v,seed,3)-.5)*1.8))
 return (round(92+60*q),round(13+19*q),round(20+22*q))

def form_bones():
 # SpiderModel 1.20.1, CaveSpiderRenderer scale 0.7 baked into geometry.
 specs=[('head',[0,9,-3],[-4,5,-11],[8,8,8],[32,4]),('body0',[0,9,0],[-3,6,-3],[6,6,6],[0,0]),('body1',[0,9,9],[-5,5,3],[10,8,12],[0,12])]
 bones=[];srcs={}
 for name,p,o,sz,uv in specs:
  c={'origin':[v*scale for v in o],'size':[v*scale for v in sz]}
  bones.append({'name':name,'pivot':[v*scale for v in p],'parent':'death_root','cubes':[c]});srcs[name]=gr._cube_uv({'uv':uv},sz)
 # Gecko axes: Java y-rotation inverted; roll retains sign after y-axis conversion.
 zs=[2,1,0,-1];yaw=[45,22.5,-22.5,-45];roll=[-45,-33.3,-33.3,-45]
 for side in ('right','left'):
  for i,z in enumerate(zs):
   isleft=side=='left';name=f'{side}_{i}'; p=[4 if isleft else -4,9,z]
   o=[3 if isleft else -19,8,z-1];sz=[16,2,2]
   c={'origin':[v*scale for v in o],'size':[v*scale for v in sz]}
   b={'name':name,'parent':'death_root','pivot':[v*scale for v in p], 'rotation':[0, yaw[i]*(-1 if isleft else 1), -roll[i] if isleft else roll[i]],'cubes':[c]}
   bones.append(b);src=gr._cube_uv({'uv':[18,0]},sz)
   if isleft:src['east'],src['west']=src['west'],src['east']
   srcs[name]=src
 bones.append({'name':'death_root','pivot':[0,6.3,0]})
 # Обе крайние лапы на полу в покое при ванильном развороте ног.
 world=gr.bone_world_matrices(bones,gecko=True);low=0
 for b in bones:
  for c in b.get('cubes',[]):
   for face in gr.cube_corners(c['origin'],c['size']).values():
    for pt in face:low=min(low,float((world[b['name']]@gr.np.array([*pt,1]))[1]))
 shift=-low
 for b in bones:
  b['pivot'][1]+=shift
  for c in b.get('cubes',[]):c['origin'][1]+=shift
 return bones,srcs,shift

def add(bones,name,parent,origin,size,material,rotation=None):
 # Наросты заданы в исходной системе Minecraft, затем масштабированы под cave spider.
 o=[x*scale for x in origin];sz=[x*scale for x in size]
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
  result[f'animation.infected_cave_spider_{var}.{key}']={'loop':loop,'animation_length':length,'bones':tracks}
 def idle(p):
  a=math.sin(2*math.pi*p);out={'head':{'rotation':[1.5*a,0,0]}}
  if var=='b':out['acid_core']={'scale':[1+.015*a,1+.02*a,1+.025*a]}
  return out
 def walk(p):
  out={}
  # Чередование шага, вдохновлённое SpiderModel 1.20.1. Без корневого перемещения.
  t=2*math.pi*p
  for side in ('right','left'):
   sg=1 if side=='right' else -1
   for i in range(4):
    phase=[0,math.pi,math.pi/2,3*math.pi/2][i]
    yaw=sg*math.cos(2*t+phase)*21;lift=-sg*abs(math.sin(t+phase))*16
    out[f'{side}_{i}']={'rotation':[0,yaw,lift]}
  return out
 def attack(p):
  pulse=smooth(p,[(0,0),(.28,1),(.5,-.6),(.75,.3),(1,0)])
  out={'head':{'rotation':[5*pulse,0,0]}}
  if var=='a':
   out['right_3']={'rotation':[0,-16*pulse,23*pulse]};out['left_3']={'rotation':[0,16*pulse,-23*pulse]}
  else:out['acid_core']={'scale':[1+.12*pulse,1+.12*pulse,1+.16*pulse]}
  return out
 def hurt(p):
  k=smooth(p,[(0,0),(.25,1),(.55,-.4),(1,0)])
  return {'head':{'rotation':[6*k,0,0]},'body1':{'rotation':[-3*k,0,0]}}
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[c['origin'][i]-inf for i in range(3)];sz=[c['size'][i]+2*inf for i in range(3)]
   for face in gr.cube_corners(lo,sz).values():
    for p in face:pts.append((world[b['name']]@gr.np.array([*p,1]))[:3])
 pivot=gr.np.array(next(b['pivot'] for b in bones if b['name']=='death_root'))
 def death(p):
  angle=90*math.sqrt(max(0,min(1,p)));R=gr._gecko_R([0,0,angle]);low=min((R@(pt-pivot)+pivot)[1] for pt in pts)
  return {'death_root':{'rotation':[0,0,angle],'position':[0,-low,0]}}
 build('idle',2,True,idle);build('walk',1.4,True,walk);build('paralyze' if var=='a' else 'spit',1,False,attack)
 build('hurt',.5,False,hurt);build('death',.75,False,death)
 return result

def make(var):
 name='infected_cave_spider_'+var;bones,srcs,shift=form_bones();parts=[]
 for n in list(srcs):
  b=next(x for x in bones if x['name']==n);c=b['cubes'][0];src=srcs[n]
  parts.append((c,'base',src,n))
  shell={'origin':c['origin'][:],'size':c['size'][:],'inflate':.25};b['cubes'].append(shell);parts.append((shell,'decal',None,n))
 def organ(n,parent,o,sz,rot=None,mat='flesh'):
  item=add(bones,n,parent,o,sz,mat,rot);item[0]['origin'][1]+=shift;bones[-1]['pivot'][1]+=shift;parts.append(item)
 if var=='a':
  # Нервный узел врастает в левый верх брюшка; несколько неровных долей.
  organ('nerve_base','body1',[-3.6,12.4,4.4],[4.1,1.25,4.8],[0,4,-8])
  organ('nerve_lobe_a','body1',[-3.35,13.1,5.0],[2.15,1.35,2.0],[5,7,-12],mat='lobe_cyan')
  organ('nerve_lobe_b','body1',[-1.75,13.0,6.7],[1.8,1.1,1.8],[-5,-6,14])
  organ('nerve_lobe_c','body1',[-3.35,12.8,8.0],[1.6,1.0,1.4],[5,5,8])
  # Расползание нейросети: мясистые корни, костяные иглы и изменённая передняя нога.
  organ('nerve_root','body0',[-2.7,11.5,-1.5],[2.5,1.9,3.8],[0,0,-8])
  organ('nerve_bridge','body1',[-2.2,12,2.6],[1.4,1.5,3.1],[0,0,8])
  organ('neural_spine_1','body1',[-3.3,13.0,4.6],[.85,3.6,.85],[0,0,-14],mat='bone')
  organ('neural_spine_2','body1',[-1.4,13.2,7.2],[.8,2.7,.8],[8,0,17],mat='bone')
  organ('neural_spine_3','body0',[-2,12.4,-.6],[.65,2.3,.65],[0,0,-18],mat='bone')
  organ('head_rupture','head',[-4.4,9,-10.5],[2.6,3.0,2.0],[0,8,-8])
  organ('head_fang','head',[-3.8,6,-12.2],[1.0,2.0,2.2],[0,-12,10],mat='bone')
  organ('neural_cyst','left_3',[10,8,-2.3],[3.7,2.4,2.8],[0,0,4])
  organ('claw_socket','left_3',[14,8,-2.4],[2.6,2.8,3.0],[0,0,8])
  organ('claw_blade','left_3',[16,8.5,-2.2],[4.2,1.3,1.1],[0,-10,5],mat='bone')
  organ('claw_hook','left_3',[18.8,8.5,-1.5],[1.5,1.0,2.5],[0,25,0],mat='bone')
  organ('claw_prong','left_3',[16,7.9,-.2],[2.9,1,1],[0,12,0],mat='bone')
  organ('rear_wound','right_0',[-13,8,1],[3.0,2.4,2.4])
  organ('rear_needle','right_0',[-15,9,1.5],[2.8,.75,.8],[0,0,-8],mat='bone')
 else:
  # Неровная сбоку камера кислотной паутины, а не симметричный рюкзак.
  organ('acid_core','body1',[.6,11.8,7.6],[3.9,1.65,5.0],[0,-7,9])
  organ('acid_lobe_a','acid_core',[1.7,14.2,9.1],[2.1,1.5,2.2],[5,5,-13],mat='lobe_cyan')
  organ('acid_lobe_b','acid_core',[2.3,12.5,9.7],[1.9,1.35,1.8],[-5,-8,16])
  organ('acid_lobe_c','acid_core',[.85,12.6,11.2],[1.8,1.1,1.55],[5,5,-8])
  # Кислотная камера разрывает панцирь; задние фильеры и ловчая лапа.
  organ('acid_bulge','acid_core',[1.2,11.4,9],[4.2,3.4,4.7],[0,-5,8])
  organ('sac_lobe_outer','acid_core',[3.8,11.1,9.3],[2.3,2.6,3.1],[0,-8,12])
  organ('sac_lobe_rear','acid_core',[1.6,11.8,12.5],[2.4,2.3,2.5],[8,0,-9])
  organ('sac_rib_1','acid_core',[.4,13.7,8.4],[.85,2.4,1.0],[0,0,-15],mat='bone')
  organ('sac_rib_2','acid_core',[3.9,13.5,10.7],[.85,2.5,1.0],[0,0,18],mat='bone')
  organ('sac_rib_3','acid_core',[1.7,13.4,12.6],[.8,2,1],[12,0,4],mat='bone')
  organ('silk_gland','body1',[.3,7.0,14.4],[3.7,3.1,2.7],[0,0,8])
  organ('spinneret_base','body1',[1,7.5,16.5],[2.3,1.8,2.8],[0,0,0])
  organ('spinneret_tip','body1',[1.5,7.9,18.7],[1.2,1.0,2.0],[0,0,0],mat='bone')
  organ('face_plate','head',[1.8,8,-11.3],[2.7,2.6,1.3],[0,-4,-6])
  organ('fang_right','head',[2.2,5.6,-12.8],[.9,2.3,2.2],[0,-12,0],mat='bone')
  organ('fang_left','head',[-3.0,5.6,-12.2],[.8,1.8,1.5],[0,12,0],mat='bone')
  organ('trap_joint','right_3',[-13.8,8,-2.3],[3.0,2.5,3.0])
  organ('trap_outer','right_3',[-17.2,8,-2.7],[3.8,1.4,1.1],[0,-8,-5],mat='bone')
  organ('trap_inner','right_3',[-16.3,8,.1],[3.0,1.1,1.0],[0,10,0],mat='bone')
  organ('trap_hook','right_3',[-18.1,8,-1.8],[1.4,1,2.4],[0,-20,0],mat='bone')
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
   # 2 пикселя на исходную единицу ванили, формы других органов в том же масштабе.
   density=2/scale if mat in ('base','decal') else 4/scale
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
     if mat in ('base','decal'):
      sig=infection(n,f,u,v,var);sx,sy,sw,sh=srcs[n][f];flip=(n.startswith('left_')) != (f in ('east','west') and n!='head')
      base=vanilla.getpixel((min(63,int(sx+(1-u if flip else u)*sw)),min(31,int(sy+v*sh))))
      if mat=='decal' and sig<.48:continue
      seed=sum((j+1)*ord(ch) for j,ch in enumerate(n))*.013
      rgb=tissue(u,v,seed) if sig>=.48 else tuple(round(base[k]*(1-min(1,sig/.48))+tissue(u,v,seed)[k]*min(1,sig/.48)) for k in range(3))
      if mat=='decal':debug.putpixel((x+ix,y+iy),(255,255,255,255))
     else:
      rgb=tissue(u,v,i) if mat!='bone' else (int(176+22*u),int(168+18*u),int(145+16*u))
      # Нервы запечены в UV грани доли, не висят в воздухе.
      if mat=='lobe_cyan' and f=='up':
       dot=math.hypot(u-.54,v-.53)<.16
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
 for n in srcs:
  b=next(x for x in bones if x['name']==n);base,shell=b['cubes']
  for _ in range(12):
   for (f1,e1),(f2,e2),rev in edges:
    aa,bb=edge(shell,f1,e1),edge(shell,f2,e2);ba,bc=edge(base,f1,e1),edge(base,f2,e2)
    if rev:bb=bb[::-1];bc=bc[::-1]
    assert len(aa)==len(bb)==len(ba)==len(bc)
    for a,b,ca,cb in zip(aa,bb,ba,bc):
     pa,pb=tex.getpixel(a),tex.getpixel(b)
     if not(pa[3] or pb[3]):continue
     col=pa if pa[3] else pb
     if pa[3] and pb[3]:col=tuple(round((pa[k]+pb[k])/2) for k in range(3))+(255,)
     for dest in (a,b,ca,cb):tex.putpixel(dest,col)
 for n in srcs:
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
 data={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':S,'texture_height':S,'visible_bounds_width':3,'visible_bounds_height':2,'visible_bounds_offset':[0,.7,0]},'bones':bones}]}
 gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps(data,indent=2)+'\n');bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):
  im=gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=560,px_per_unit=13,gecko=True,edges=False);im.convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 clips=animations(var,bones);(P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 print(name,'bones',len(bones),'cubes',len(cc),'UV',len(rects),'overlap 0')
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[2.25,1.1,2.1],'center':[0,6,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}

manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for n in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ПЕЩЕРНЫЙ ПАУК — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=cave-r4"')
h=h.replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Нейро-парализатор\' : \'B — Кислотный ловчий\') + ` · ${m.cubes} кубов`;')
s=s.replace('const span = Math.max(modelH, 16);', 'const span = Math.max(modelH, 36);')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);').replace('сетка 20 fps','ключи 24/с')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=cave-r4`').replace('${name}.geo.json`','${name}.geo.json?v=cave-r4`').replace('${name}.png`','${name}.png?v=cave-r4`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=cave-r4`').replace("fetch('./models.json')","fetch('./models.json?v=cave-r4')")
js.write_text(s)
