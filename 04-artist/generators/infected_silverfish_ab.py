#!/usr/bin/env python3
"""Чешуйница A/B: ванильные сегменты, плавники, инфекция и анимации."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Silverfish_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','previews','viewer','animations'): (P/d).mkdir(parents=True,exist_ok=True)
faces=('up','down','east','west','north','south');S=256;scale=1.0
vanilla=Image.open(P/'reference/silverfish.png').convert('RGBA')

def surface(f,u,v):
 return {'north':(1-u,1-v,0), 'south':(u,1-v,1), 'east':(1,1-v,u), 'west':(0,1-v,1-u), 'up':(u,1,v), 'down':(u,0,1-v)}[f]

def infection(part,f,u,v,var):
 x,y,z=surface(f,u,v);i=int(part[-1]);side=(.72 if var=='a' else .27)
 cx=side+0.08*math.sin(i*1.8);cy=.72;cz=.5
 rx=(.51 if i in (1,2,3,4) else .35);ry=.65;rz=.8
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)
 return max(0,min(1,(1.12+.08*math.sin(15*x+18*y+12*z+i)-d)/.32))

def tissue(u,v,seed):
 q=max(0,min(1,.5+(F.fbm(8*u,8*v,seed,3)-.5)*1.8))
 return (round(92+60*q),round(13+19*q),round(20+22*q))

def form_bones():
 sizes=[(3,2,2),(4,3,2),(6,4,3),(3,3,3),(2,2,3),(2,1,2),(1,1,2)]
 uvs=[(0,0),(0,4),(0,9),(0,16),(0,22),(11,0),(13,4)]
 bones=[{'name':'death_root','pivot':[0,1.5,1]}];srcs={};z=-3.5;zs=[]
 for i,(w,h,d) in enumerate(sizes):
  n=f'segment{i}';o=[-w/2,0,z-d/2];c={'origin':o,'size':[w,h,d]}
  bones.append({'name':n,'parent':'death_root','pivot':[0,h,z],'cubes':[c]});srcs[n]=gr._cube_uv({'uv':uvs[i]},[w,h,d]);zs.append(z)
  if i<6:z+=(d+sizes[i+1][2])/2
 # Ванильные полупрозрачные боковые пластины следуют соответствующим сегментам.
 for n,i,w,h,d,uv in [('layer0',2,10,8,3,(20,0)),('layer1',4,6,4,3,(20,11)),('layer2',1,6,5,2,(20,18))]:
  c={'origin':[-w/2,0,zs[i]-d/2],'size':[w,h,d]}
  bones.append({'name':n,'parent':f'segment{i}','pivot':[0,h,zs[i]],'cubes':[c]})
  srcs[n]=gr._cube_uv({'uv':uv},[w,h,d])
 return bones,srcs,0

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
  result[f'animation.infected_silverfish_{var}.{key}']={'loop':loop,'animation_length':length,'bones':tracks}
 def idle(p):
  out={}
  for i in range(7):
   phase=2*math.pi*p+i*.15*math.pi
   out[f'segment{i}']={'rotation':[0,math.cos(phase)*9*(1+abs(i-2)),0], 'position':[math.sin(phase)*.628*abs(i-2),0,0]}
  if var=='b':
   out['acid_core']={'scale':[1+.025*math.sin(2*math.pi*p)]*3}
  return out
 def walk(p):
  out={}
  for i in range(7):
   phase=2*math.pi*p+i*.15*math.pi
   out[f'segment{i}']={'rotation':[0,math.cos(phase)*9*(1+abs(i-2)),0], 'position':[math.sin(phase)*.628*abs(i-2),0,0]}
  return out
 def attack(p):
  k=smooth(p,[(0,0),(.28,1),(.55,-.4),(1,0)])
  if var=='a':return {'segment0':{'rotation':[0,18*k,0]},'drill_shaft':{'rotation':[0,0,100*k]}}
  return {'acid_core':{'scale':[1+.20*k,1+.20*k,1+.20*k]},'segment0':{'rotation':[8*k,0,0]}}
 def hurt(p):
  k=smooth(p,[(0,0),(.25,1),(.6,-.3),(1,0)])
  return {'death_root':{'rotation':[0,0,10*k]}}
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
 build('idle',2,True,idle);build('walk',1.4,True,walk);build('drill' if var=='a' else 'burst',1,False,attack)
 build('hurt',.5,False,hurt);build('death',.75,False,death)
 return result

def make(var):
 name='infected_silverfish_'+var;bones,srcs,shift=form_bones();parts=[]
 for n in list(srcs):
  b=next(x for x in bones if x['name']==n);c=b['cubes'][0];src=srcs[n]
  if n.startswith('layer'):
   parts.append((c,'vanilla',src,n));continue
  parts.append((c,'base',src,n))
  shell={'origin':c['origin'][:],'size':c['size'][:],'inflate':.25};b['cubes'].append(shell);parts.append((shell,'decal',None,n))
 def organ(n,parent,o,sz,rot=None,mat='flesh'):
  item=add(bones,n,parent,o,sz,mat,rot);parts.append(item)
 if var=='a':
  # Проросший в передний сегмент бур и цепь костяных режущих пластин.
  organ('drill_socket','segment0',[-1.2,.3,-5.4],[2.2,2.0,1.5])
  organ('drill_shaft','segment0',[-.8,.7,-7.0],[1.5,1.3,2.0],mat='bone')
  organ('drill_tip','drill_shaft',[-.5,1.0,-8.2],[.9,.8,1.4],mat='bone')
  organ('drill_blade_l','drill_shaft',[-1.4,.9,-6.8],[1,1.0,1.6],[0,0,25],mat='bone')
  organ('drill_blade_r','drill_shaft',[.65,.9,-6.8],[1,1.0,1.6],[0,0,-25],mat='bone')
  organ('growth_1','segment1',[.2,2.1,-2.5],[1.8,1.6,2.0])
  organ('growth_2','segment2',[.8,3.3,-.1],[2.2,1.4,2.8])
  organ('growth_3','segment3',[.4,2.4,2.9],[1.6,1.1,2.0])
  organ('nerve_lobe_a','segment2',[1.1,4.4,.3],[1.3,.9,1.4],mat='lobe_cyan')
  organ('spine_a','segment1',[1.1,3.0,-2.2],[.65,2.4,.8],[0,0,-14],mat='bone')
  organ('spine_b','segment2',[2.1,4.0,1.2],[.8,2.5,.8],[0,0,-20],mat='bone')
  organ('spine_c','segment3',[.9,3,3.9],[.65,1.9,.7],[0,0,12],mat='bone')
  organ('carapace_shard','segment2',[-3.3,2.4,.2],[1,1.5,2.3],[0,0,18],mat='bone')
  organ('tail_hook','segment6',[-.3,.6,11.5],[.7,.7,2.1],[0,5,0],mat='bone')
 else:
  # Паразитический кислый мешок с рёбрами и лапами-клещами.
  organ('acid_core','segment2',[-2.8,3.0,-.3],[3.9,2.6,4.4],[0,0,-7])
  organ('acid_lobe_a','acid_core',[-2.3,5.3,.4],[1.9,1.2,2],mat='lobe_cyan')
  organ('acid_lobe_b','acid_core',[-3.1,4.2,2.2],[1.9,1.8,1.8],[0,0,8])
  organ('acid_lobe_c','acid_core',[-1.3,4.4,2.8],[1.7,1.6,1.8],[0,0,-7])
  organ('acid_rib_1','acid_core',[-2.9,5.0,.1],[.6,1.8,.7],[0,0,20],mat='bone')
  organ('acid_rib_2','acid_core',[.4,4.5,1.7],[.7,2,.7],[0,0,-18],mat='bone')
  organ('acid_rib_3','acid_core',[-2.3,5,3.5],[.6,1.6,.7],[12,0,0],mat='bone')
  organ('tick_joint_l','segment1',[-2.5,.7,-2.7],[1.5,1.6,1.8])
  organ('tick_claw_l','segment1',[-3.7,.5,-3.5],[1.5,.9,2.5],[0,15,0],mat='bone')
  organ('tick_joint_r','segment1',[1.8,.7,-2.7],[1.2,1.4,1.6])
  organ('tick_claw_r','segment1',[2.8,.5,-3.1],[1.1,.8,2.1],[0,-20,0],mat='bone')
  organ('tail_cyst','segment4',[-1.3,1.4,6],[1.9,1.5,2.2])
  organ('tail_needle','segment5',[-.5,.7,9.2],[.8,.8,2.5],mat='bone')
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
   density=2/scale if mat in ('base','decal','vanilla') else 4/scale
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
      sx,sy,sw,sh=src[f];base=vanilla.getpixel((min(63,int(sx+u*sw)),min(31,int(sy+v*sh))))
      if not base[3]:continue
      tex.putpixel((x+ix,y+iy),base);continue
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
 for n in [k for k in srcs if k.startswith('segment')]:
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
 for n in [k for k in srcs if k.startswith('segment')]:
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
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[1.2,0.7,1.5],'center':[0,3,1],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}

manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for n in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННАЯ ЧЕШУЙНИЦА — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=silver-r1"')
h=h.replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Сверлящий бур\' : \'B — Био-клещ\') + ` · ${m.cubes} кубов`;')
s=s.replace('const span = Math.max(modelH, 16);', 'const span = Math.max(modelH, 24);')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);').replace('сетка 20 fps','ключи 24/с')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=silver-r1`').replace('${name}.geo.json`','${name}.geo.json?v=silver-r1`').replace('${name}.png`','${name}.png?v=silver-r1`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=silver-r1`').replace("fetch('./models.json')","fetch('./models.json?v=silver-r1')")
js.write_text(s)
