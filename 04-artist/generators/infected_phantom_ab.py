#!/usr/bin/env python3
"""Фантом A/B: ванильные крылья, узлы инфекции и анимации полёта."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Phantom_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','previews','viewer','animations'): (P/d).mkdir(parents=True,exist_ok=True)
faces=('up','down','east','west','north','south');S=512;scale=1
vanilla=Image.open(P/'reference/phantom.png').convert('RGBA')

def surface(f,u,v):
 return {'north':(1-u,1-v,0), 'south':(u,1-v,1), 'east':(1,1-v,u), 'west':(0,1-v,1-u), 'up':(u,1,v), 'down':(u,0,1-v)}[f]

def infection(part,f,u,v,var):
 x,y,z=surface(f,u,v)
 if part=='head':
  cx,cy,cz,rx,ry,rz=((.88,.75,.25,.30,.45,.5) if var=='a' else (.12,.75,.48,.26,.35,.5))
 elif part=='body':
  cx,cy,cz,rx,ry,rz=((.80,.42,.55,.48,.64,.7) if var=='a' else (.30,.35,.72,.55,.70,.7))
 elif 'wing' in part:
  side='right' if part.startswith('right') else 'left';tip=part.endswith('tip')
  cx=(.70 if side=='right' else .26) if not tip else (.75 if side=='right' else .25)
  cy=.55;cz=(.37 if var=='a' else .72)
  rx=(.37 if tip else .65);ry=1.1;rz=.47
  if var=='b':cx=1-cx
 elif part.startswith('tail'):
  cx,cy,cz,rx,ry,rz=((.80,.65,.25,.46,.62,.55) if var=='a' else (.30,.60,.32,.60,.75,.62))
 else: raise ValueError(part)
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)
 edge=.07*math.sin(15*x+17*y+13*z+len(part))
 return max(0,min(1,(1.12+edge-d)/.32))

def tissue(u,v,seed):
 q=max(0,min(1,.5+(F.fbm(8*u,8*v,seed,3)-.5)*1.8))
 return (round(92+60*q),round(13+19*q),round(20+22*q))

def form_bones():
 # Java PhantomModel: body -> wing base -> tip; body -> tail base -> tip.
 H=14
 specs=[
  ('body','death_root',[0,H,0],[-3,H-1,-8],[5,3,9],[0,8],[-5.73,0,0],False),
  ('head','body',[0,H-1,-7],[-4,H-2,-12],[7,3,5],[0,0],[11.46,0,0],False),
  ('left_wing_base','body',[2,H+2,-8],[2,H,-8],[6,2,9],[23,12],[0,0,0],False),
  ('left_wing_tip','left_wing_base',[8,H+2,-8],[8,H+1,-8],[13,1,9],[16,24],[0,0,0],False),
  ('right_wing_base','body',[-3,H+2,-8],[-9,H,-8],[6,2,9],[23,12],[0,0,0],True),
  ('right_wing_tip','right_wing_base',[-9,H+2,-8],[-22,H+1,-8],[13,1,9],[16,24],[0,0,0],True),
  ('tail_base','body',[0,H+2,1],[-2,H,1],[3,2,6],[3,20],[0,0,0],False),
  ('tail_tip','tail_base',[0,H+1.5,7],[-1,H+.5,7],[1,1,6],[4,29],[0,0,0],False)]
 bones=[{'name':'death_root','pivot':[0,H,-2]}];srcs={}
 for n,parent,p,o,sz,uv,rotation,mirror in specs:
  c={'origin':o,'size':sz};bones.append({'name':n,'parent':parent,'pivot':p,'rotation':rotation,'cubes':[c]})
  src=gr._cube_uv({'uv':uv},sz)
  if mirror:src['east'],src['west']=src['west'],src['east']
  srcs[n]=src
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
  result[f'animation.infected_phantom_{var}.{key}']={'loop':loop,'animation_length':length,'bones':tracks}
 def fly(p):
  t=2*math.pi*p;c=math.cos(t);tail=-(5+5*math.cos(2*t));out={}
  for side,sg in [('left',1),('right',-1)]:
   out[f'{side}_wing_base']={'rotation':[0,0,sg*16*c]}
   out[f'{side}_wing_tip']={'rotation':[0,0,sg*16*c]}
  out['tail_base']={'rotation':[tail,0,0]};out['tail_tip']={'rotation':[tail,0,0]}
  return out
 def idle(p):
  out=fly(p)
  if var=='b':out['spore_core']={'scale':[1+.025*math.sin(2*math.pi*p)]*3}
  return out
 def attack(p):
  k=smooth(p,[(0,0),(.3,1),(.6,.75),(1,0)])
  if var=='a':
   return {'body':{'rotation':[20*k,0,0]},'left_wing_base':{'rotation':[0,0,-24*k]},'right_wing_base':{'rotation':[0,0,24*k]},'left_wing_tip':{'rotation':[0,0,-12*k]},'right_wing_tip':{'rotation':[0,0,12*k]},'talon_left':{'rotation':[18*k,0,0]},'talon_right':{'rotation':[18*k,0,0]}}
  return {'spore_core':{'scale':[1+.24*k]*3},'body':{'rotation':[-7*k,0,0]}}
 def hurt(p):
  k=smooth(p,[(0,0),(.25,1),(.55,-.4),(1,0)])
  return {'body':{'rotation':[8*k,0,0]},'left_wing_base':{'rotation':[0,0,12*k]},'right_wing_base':{'rotation':[0,0,-12*k]}}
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
 build('idle',2.42,True,idle);build('fly',2.42,True,fly);build('dive' if var=='a' else 'release',1,False,attack)
 build('hurt',.5,False,hurt);build('death',.75,False,death)
 return result

def make(var):
 name='infected_phantom_'+var;bones,srcs,shift=form_bones();parts=[]
 for n in list(srcs):
  b=next(x for x in bones if x['name']==n);c=b['cubes'][0];src=srcs[n]
  parts.append((c,'base',src,n))
  shell={'origin':c['origin'][:],'size':c['size'][:],'inflate':.25};b['cubes'].append(shell);parts.append((shell,'decal',None,n))
 def organ(n,parent,o,sz,rot=None,mat='flesh'):
  item=add(bones,n,parent,o,sz,mat,rot);item[0]['origin'][1]+=shift;bones[-1]['pivot'][1]+=shift;parts.append(item)
 if var=='a':
  # Захватчик: сухожильная клетка под телом и пара разновеликих когтей.
  organ('grip_root','body',[-2.7,11,-4.5],[2.8,2.8,3.4],[0,0,8])
  organ('grip_nerve','body',[-2.5,15,-4.6],[2.4,1.5,2.5],[0,0,-8],mat='lobe_cyan')
  organ('talon_left','body',[1.1,7.8,-4],[1.8,5.5,1.8],[0,0,-9])
  organ('talon_l_blade','talon_left',[1.4,6.5,-5.6],[1.0,2.2,2.5],[0,-15,10],mat='bone')
  organ('talon_l_tip','talon_left',[1.7,6.3,-6.8],[.7,.9,1.6],[0,-10,0],mat='bone')
  organ('talon_right','body',[-3.2,8.4,-2.8],[2.0,4.6,1.8],[0,0,12])
  organ('talon_r_blade','talon_right',[-3.2,7.1,-4.3],[1.1,2.2,2.5],[0,12,-10],mat='bone')
  organ('talon_r_tip','talon_right',[-3.1,7,-5.4],[.8,.9,1.5],[0,12,0],mat='bone')
  organ('wound_shoulder','right_wing_base',[-8,15.4,-6.6],[3.5,1.5,4.1],[0,0,-5])
  organ('wing_spine_1','right_wing_base',[-7.3,16.3,-5.4],[.9,2.4,1.0],[0,0,18],mat='bone')
  organ('wing_spine_2','right_wing_tip',[-15.5,15.3,-5.2],[1.0,1.7,1.1],[0,0,15],mat='bone')
  organ('tail_scar','tail_base',[-1.6,15.3,2],[1.7,1.4,3.1])
  organ('tail_hook','tail_tip',[-1,14.9,11],[1.1,1.1,3.1],[0,-8,0],mat='bone')
  organ('body_rib','body',[1.3,15.4,-1.5],[1.1,2.1,1.2],[0,0,-16],mat='bone')
 else:
  # Бомбардировщик: полости на брюхе и крыле, соединённые с телом.
  organ('spore_core','body',[-2.8,10.0,-3.8],[4.3,3.8,4.5],[0,0,6])
  organ('spore_lobe_top','spore_core',[-2.5,13.1,-3.5],[2.1,1.2,2.3])
  organ('spore_lobe_1','spore_core',[-3.8,9.2,-2.8],[2.6,3.0,2.7],[0,0,8])
  organ('spore_lobe_2','spore_core',[-.8,9.2,-1.1],[2.2,2.6,2.3],[0,0,-8])
  organ('spore_lobe_3','spore_core',[-2.3,8.5,-4.2],[2,2.4,2.2],[5,0,0])
  organ('spore_rib_l','spore_core',[-3.1,11.1,-3.6],[.8,3,1.0],[0,0,18],mat='bone')
  organ('spore_rib_r','spore_core',[.9,11.0,-2.4],[.8,2.6,1.0],[0,0,-18],mat='bone')
  organ('wing_bulb','left_wing_base',[3.0,14.8,-4.4],[3,2.6,3.4],[0,0,-9])
  organ('wing_bulb_lobe','left_wing_base',[4.1,16.4,-3.7],[1.8,1.6,1.8],mat='lobe_cyan')
  organ('wing_bone','left_wing_base',[4.0,17.0,-3.3],[.8,2.2,.9],[0,0,-16],mat='bone')
  organ('tail_gland','tail_base',[-1.9,13.5,3.0],[2.6,2.0,2.6])
  organ('tail_pore','tail_base',[-1.3,13.6,5.2],[1.3,1.3,2.0],[0,0,0],mat='bone')
  organ('throat_sac','body',[-2.0,11.7,-7.1],[2.1,1.7,2.4])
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
      sig=infection(n,f,u,v,var);sx,sy,sw,sh=srcs[n][f];flip=(n.startswith('right_wing')) != (f in ('east','west') and n!='head')
      # На нижней грани геометрическое направление Z противоположно верхней.
      # Для перепонок сохраняем рваный ванильный силуэт, но согласуем обе
      # стороны: иначе видимый лоскут сверху исчезает при взгляде снизу.
      fu=1-u if flip else u
      vv=1-v if f=='down' and n.endswith('wing_tip') else v
      base=vanilla.getpixel((min(63,int(sx+fu*sw)),min(63,int(sy+vv*sh))))
      if f=='down' and n.endswith('wing_tip'):
       ux,uy,uw,uh=srcs[n]['up']
       upper=vanilla.getpixel((min(63,int(ux+fu*uw)),min(63,int(uy+(1-v)*uh))))
       if not upper[3]:continue
       if not base[3]:base=upper
      if not base[3] or (mat=='decal' and sig<.48):continue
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
     if not(pa[3] or pb[3]) or not(tex.getpixel(ca)[3] and tex.getpixel(cb)[3]):continue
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
 data={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':S,'texture_height':S,'visible_bounds_width':6,'visible_bounds_height':4,'visible_bounds_offset':[0,1,0]},'bones':bones}]}
 gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps(data,indent=2)+'\n');bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):
  im=gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=700,px_per_unit=9,gecko=True,edges=False);im.convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 clips=animations(var,bones);(P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 print(name,'bones',len(bones),'cubes',len(cc),'UV',len(rects),'overlap 0')
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[3.4,1.6,1.9],'center':[0,12,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}

manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for n in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ФАНТОМ — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=phantom-r3"')
h=h.replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Пикирующий потрошитель\' : \'B — Споровый бомбардировщик\') + ` · ${m.cubes} кубов`;')
s=s.replace('controls.maxPolarAngle = Math.PI * 0.55;', 'controls.maxPolarAngle = Math.PI * 0.98;')
s=s.replace('const span = Math.max(modelH, 16);', 'const span = Math.max(modelH, 52);')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);').replace('сетка 20 fps','ключи 24/с')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=phantom-r3`').replace('${name}.geo.json`','${name}.geo.json?v=phantom-r3`').replace('${name}.png`','${name}.png?v=phantom-r3`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=phantom-r3`').replace("fetch('./models.json')","fetch('./models.json?v=phantom-r3')")
js.write_text(s)
