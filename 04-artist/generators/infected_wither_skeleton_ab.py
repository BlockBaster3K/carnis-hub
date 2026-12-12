#!/usr/bin/env python3
"""Заражённый скелет-иссушитель A/B с тремя независимо вращающимися ванильными кольцами."""
import json,math,shutil,sys
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[2];P=R/'04-artist/deliverables/Infected_Wither_Skeleton_AB_WIP';sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','animations','previews','viewer'):(P/d).mkdir(parents=True,exist_ok=True)
S=256;faces=('up','down','east','west','north','south');vanilla=Image.open(P/'reference/wither_skeleton.png').convert('RGBA')
def surface(f,u,v):return {'north':(1-u,1-v,0),'south':(u,1-v,1),'east':(1,1-v,u),'west':(0,1-v,1-u),'up':(u,1,v),'down':(u,0,1-v)}[f]
def point(c,f,u,v):return tuple(c['origin'][k]+q*c['size'][k] for k,q in enumerate(surface(f,u,v)))
def meat(p):
 x,y,z=p;q=max(0,min(1,.5+(F.fbm(.65*x+.3*z,.65*y+.2*z,2.3,3)-.5)*2));return (round(89+62*q),round(12+24*q),round(20+25*q))
def infection(n,f,u,v,var):
 x,y,z=surface(f,u,v);i={'head':0,'body':1,'rightArm':2,'leftArm':3,'rightLeg':4,'leftLeg':5}[n]
 if n=='head':
  cx,cy,cz=(.84,.72,.65) if var=='a' else (.22,.33,.6);rx,ry,rz=.6,.62,.85
 else:
  phase=i*.91+(0 if var=='a' else 1.6);cx=.5+.22*math.sin(phase);cy=.47+.16*math.sin(phase*1.7);cz=.50;rx=.78;ry=.61;rz=.92
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2);return max(0,min(1,(1.15+.06*math.sin(x*13+y*17+z*11)-d)/.35))

def make(var):
 name='infected_wither_skeleton_'+var;bones=[{'name':'death_root','pivot':[0,12,0]},{'name':'root','parent':'death_root','pivot':[0,12,0]}];parts=[];rods=[]
 def add(n,parent,o,sz,mat='flesh',rot=None,pivot=None,src=None):
  c={'origin':o[:],'size':sz[:]};b={'name':n,'parent':parent,'pivot':pivot or [o[i]+sz[i]/2 for i in range(3)],'cubes':[c]}
  if rot:b['rotation']=rot
  bones.append(b);parts.append((c,mat,src,n));return c
 # SkeletonModel: тело 8×12×4, череп 8³ и тонкие конечности 2×12×2.
 add('body','root',[-4,12,-2],[8,12,4],'skin',pivot=[0,24,0],src=gr._cube_uv({'uv':[16,16]},[8,12,4]))
 add('head','body',[-4,24,-4],[8,8,8],'skin',pivot=[0,24,0],rot=[0,.4,0],src=gr._cube_uv({'uv':[0,0]},[8,8,8]))
 for n,x,uv in [('rightArm',-6,[40,16]),('leftArm',4,[40,16]),('rightLeg',-3,[0,16]),('leftLeg',1,[0,16])]:
  arm='Arm' in n;y=12 if arm else 0;pivot=[x+1,22 if arm else 12,0]
  add(n,'body' if arm else 'root',[x,y,-1],[2,12,2],'skin',pivot=pivot,src=gr._cube_uv({'uv':uv},[2,12,2]))
 for n in ['body','head','rightArm','leftArm','rightLeg','leftLeg']:
  b=next(b for b in bones if b['name']==n);c=b['cubes'][0];dec={'origin':c['origin'][:],'size':c['size'][:],'inflate':{'body':.25,'head':.29,'rightArm':.31,'leftArm':.34,'rightLeg':.25,'leftLeg':.25}[n]};b['cubes'].append(dec);parts.append((dec,'decal',None,n))
 if var=='a':
  # Оружие растёт из правого предплечья, каждый скол имеет собственное основание.
  add('blade_root','rightArm',[-6.7,10.5,-1.5],[3,4,3],rot=[0,1.3,0])
  add('blade_grip','blade_root',[-6.3,8.5,-1.2],[2,3,2],rot=[0,-2,0])
  add('blade_guard','blade_root',[-7.5,10.5,-1.3],[4,1,2],mat='bone',rot=[0,2,4])
  add('blade_base','blade_grip',[-6.7,4.3,-2],[3,5,2],mat='bone',rot=[0,3,1])
  add('blade_edge','blade_base',[-7,2.3,-1.8],[1,3,1],mat='bone',rot=[1,2,5])
  add('blade_tip','blade_edge',[-7.2,1,-1.65],[1,2,1],mat='bone',rot=[0,3,10])
  add('blade_tooth','blade_base',[-4.2,6.2,-1.5],[1,2,1],mat='bone',rot=[-3,4,-16])
  add('blade_ridge','blade_base',[-6.1,5.4,-2.7],[1,3,1],mat='bone',rot=[4,2,-4])
  add('blade_node','blade_root',[-6.5,13.8,.1],[1,1,1],mat='cyan')
  # Смещённая плечевая рана и неровный костный гребень, не закрывающий лицо.
  add('shoulder_root','body',[-4.8,20.1,1],[4,4,3],rot=[0,2,0])
  add('shoulder_lobe','shoulder_root',[-4.4,22,2.5],[3,3,2],rot=[-3,0,0])
  add('shoulder_bone','shoulder_lobe',[-4,23,3.5],[2,3,1],mat='bone',rot=[-10,3,-8])
  add('shoulder_tip','shoulder_bone',[-3.8,25.2,3.6],[1,2,1],mat='bone',rot=[-12,3,-12])
  add('shoulder_chip','shoulder_lobe',[-2.2,22.6,3.9],[1,2,1],mat='bone',rot=[-9,-4,8])
  add('back_mass','body',[-1,16,1.5],[4,5,3],rot=[0,-2,0]);add('back_node','back_mass',[.1,19,4],[2,1,1],mat='cyan')
  add('back_ridge','back_mass',[1,16.5,3.8],[1,3,1],mat='bone',rot=[-7,2,-7])
  add('leg_root','leftLeg',[.9,6,.7],[3,4,2],rot=[1,2,2]);add('leg_spur','leg_root',[2.4,7,1.9],[1,3,1],mat='bone',rot=[-7,3,-10])
 else:
  # Спинная железа-кадило с веером шипов и отдельной асимметричной порой.
  add('ash_root','body',[-2.7,16,1.4],[5,7,3],rot=[0,1.5,0])
  add('ash_sac','ash_root',[-2,19,3.5],[4,4,3],rot=[-3,2,0],pivot=[0,20,4]);add('ash_lobe','ash_sac',[-1.3,22,4.2],[3,3,2],rot=[-4,-3,0])
  add('ash_node','ash_lobe',[-.6,24.4,4.3],[1,1,1],mat='cyan')
  add('spine_socket_l','ash_root',[-3.5,20,2.7],[2,3,2],rot=[0,2,1])
  add('spine_l_base','spine_socket_l',[-3.3,21,3.8],[1,6,1],mat='bone',rot=[-13,4,-15])
  add('spine_l_tip','spine_l_base',[-3.7,26,4.3],[1,3,1],mat='bone',rot=[-15,4,-18])
  add('spine_socket_r','ash_root',[1,18,2.6],[2,3,2],rot=[0,-2,-2])
  add('spine_r_base','spine_socket_r',[1.6,18.8,3.6],[1,5,1],mat='bone',rot=[-10,-3,18])
  add('spine_r_tip','spine_r_base',[2,22.8,4],[1,3,1],mat='bone',rot=[-12,-3,22])
  add('spine_small','ash_root',[-1,17,4],[1,3,1],mat='bone',rot=[-10,4,7])
  # Рука-проектор: мясная муфта и раздробленный костяной венчик.
  add('vent_socket','leftArm',[3.7,12.3,-1.4],[3,4,3],rot=[0,-2,0])
  add('vent_bulb','vent_socket',[4.3,10.6,-1],[2,3,2],rot=[0,3,3])
  add('vent_left','vent_bulb',[3.9,10,-1.3],[1,2,1],mat='bone',rot=[0,-4,10])
  add('vent_right','vent_bulb',[5.6,10.2,-1.1],[1,2,1],mat='bone',rot=[-2,4,-12])
  add('vent_tip','vent_left',[3.7,9,-1.2],[1,2,1],mat='bone',rot=[0,-3,12])
  add('vent_node','vent_socket',[5.6,15.5,-.3],[1,1,1],mat='cyan')
  add('hip_root','rightLeg',[-3.3,7,.7],[2,4,2],rot=[2,1,-2]);add('hip_spike','hip_root',[-3,8,2],[1,3,1],mat='bone',rot=[-8,-3,8])
 # Пересчёт положения по опоре: не изменяет локальные связи и фазы колец.
 world=gr.bone_world_matrices(bones,gecko=True);lowest=0
 for b in bones:
  for c in b.get('cubes',[]):
   for face in gr.cube_corners([q-c.get('inflate',0) for q in c['origin']],[q+2*c.get('inflate',0) for q in c['size']]).values():
    for p in face:lowest=min(lowest,float((world[b['name']]@gr.np.array([*p,1]))[1]))
 if lowest<0:
  for b in bones:
   b['pivot'][1]-=lowest
   for c in b.get('cubes',[]):c['origin'][1]-=lowest
 rect=[]
 for i,(c,m,src,n) in enumerate(parts):
  for f,(w,h) in gr.face_sizes(c['size']).items():rect.append(((i,f),int(w),int(h)))
 packed,_,overflow=gr.pack_uv(rect,tex_w=S,tex_h=S,pad=2);assert not overflow and not gr.uv_overlap(packed)
 tex=Image.new('RGBA',(S,S));mask=Image.new('RGBA',(S,S));glow=Image.new('RGBA',(S,S))
 for i,(c,m,src,n) in enumerate(parts):
  c['uv']={}
  for f in faces:
   x,y,w,h=packed[i,f];c['uv'][f]={'uv':[x,y],'uv_size':[w,h]}
   for j in range(h):
    for k in range(w):
     u=(k+.5)/w;v=(j+.5)/h;p=point(c,f,u,v)
     if m in ('skin','decal'):
      src=src if src else next(s0 for c0,m0,s0,n0 in parts if n0==n and m0=='skin');sx,sy,sw,sh=src[f];fu=1-u if f in ('east','west') else u;col=vanilla.getpixel((min(63,int(sx+fu*sw)),min(31,int(sy+v*sh))))
      # В ванильном атласе рёбра нарисованы с прозрачными просветами. Здесь
      # заражённая ткань заполняет их тёмной подложкой, связывая грудь с тазом.
      if not col[3]:
       if n!='body':continue
       col=(32,20,22,255)
      sig=infection(n,f,u,v,var)
      if m=='decal' and sig<.5:continue
      raw=meat(p);rgb=tuple(round(col[q]*(1-min(1,sig/.5))+raw[q]*min(1,sig/.5)) for q in range(3))
      # Ванильные чёрные глазницы/рот видны даже там, где плоть закрыла кость.
      if n=='head' and f=='north' and max(col[:3])<5:rgb=(18,9,12)
      if m=='decal':mask.putpixel((x+k,y+j),(255,255,255,255))
     elif m=='bone':
      q=F.fbm(p[0]*.7+p[2]*.3,p[1]*.7+p[2]*.2,1.3,3);rgb=(round(184+25*q),round(184+24*q),round(178+23*q))
     else:
      rgb=meat(p)
      if m=='cyan' and f=='up' and k==w//2:rgb=(0,255,255);glow.putpixel((x+k,y+j),(*rgb,255))
     tex.putpixel((x+k,y+j),(*rgb,255))
 for n in ['body','head','rightArm','leftArm','rightLeg','leftLeg']:
  base,dec=next(b for b in bones if b['name']==n)['cubes'];masks={}
  for f in faces:
   x,y=dec['uv'][f]['uv'];w,h=dec['uv'][f]['uv_size'];masks[f]=gr.np.asarray(mask.getchannel('A').crop((x,y,x+w,y+h)))>0
  eroded=erode_faces(masks)
  for f in faces:
   x,y=dec['uv'][f]['uv'];w,h=dec['uv'][f]['uv_size']
   for j in range(h):
    for k in range(w):
     if masks[f][j,k] and not eroded[f][j,k]:tex.putpixel((x+k,y+j),(0,0,0,0))
 for path,im in [('textures/'+name+'.png',tex),('textures/'+name+'_e.png',glow),('textures/'+name+'_glowmask.png',glow),('previews/'+name+'_base_infection_mask.png',mask)]:im.save(P/path)
 gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps({'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':S,'texture_height':S,'visible_bounds_width':5,'visible_bounds_height':4,'visible_bounds_offset':[0,1,0]},'bones':bones}]},indent=2)+'\n')
 def idle(p):
  k=math.sin(2*math.pi*p);return {'body':{'rotation':[1.2*k,0,.5*k]},'head':{'rotation':[-k,1.2*k,0]},'rightArm':{'rotation':[1.5*k,0,0]},'leftArm':{'rotation':[-1.5*k,0,0]}}
 def walk(p):
  k=math.sin(2*math.pi*p);angle=abs(math.radians(28*k));lift=max(0,1.25*math.sin(angle)-12.25*(1-math.cos(angle)))+.015*abs(k)
  return {'root':{'position':[0,lift,0]},'rightLeg':{'rotation':[28*k,0,0]},'leftLeg':{'rotation':[-28*k,0,0]},'rightArm':{'rotation':[-22*k,0,0]},'leftArm':{'rotation':[22*k,0,0]},'body':{'rotation':[0,0,1.2*k]}}
 def attack(p):
  k=math.sin(math.pi*p)
  if var=='a':return {'rightArm':{'rotation':[-100*k,-18*k,12*k]},'body':{'rotation':[0,-9*k,4*k]},'leftArm':{'rotation':[-28*k,0,-10*k]}}
  return {'leftArm':{'rotation':[-85*k,0,-12*k]},'rightArm':{'rotation':[-38*k,0,9*k]},'ash_sac':{'scale':[1+.12*k]*3}}
 def hurt(p):
  k=math.sin(math.pi*p);return {'body':{'rotation':[8*k,0,4*k]},'head':{'rotation':[-4*k,0,0]},'rightArm':{'rotation':[-8*k,0,0]}}
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[q-inf for q in c['origin']];sz=[q+2*inf for q in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for q in face:pts.append((world[b['name']]@gr.np.array([*q,1]))[:3])
 pivot=gr.np.array(bones[0]['pivot'])
 def death(p):
  angle=90*math.sqrt(p);rot=gr._gecko_R([0,0,angle]);low=min((rot@(q-pivot)+pivot)[1] for q in pts);return {'death_root':{'rotation':[0,0,angle],'position':[0,(-low if low<0 else -low*p*p*(3-2*p))+.40*math.sin(math.pi*math.sqrt(p)),0]}}
 def clip(length,loop,fn):
  tracks={};steps=round(length*24)
  for i in range(steps+1):
   for n,channels in fn(i/steps).items():
    for ch,vec in channels.items():tracks.setdefault(n,{}).setdefault(ch,{})[f'{length*i/steps:.4f}']=[round(q,4) for q in vec]
  if loop:
   for channels in tracks.values():
    for vals in channels.values():vals[list(vals)[-1]]=list(vals.values())[0][:]
  return {'loop':loop,'animation_length':length,'bones':tracks}
 clips={f'animation.{name}.{key}':clip(length,loop,fn) for key,length,loop,fn in [('idle',2,True,idle),('walk',1,True,walk),('slash' if var=='a' else 'cast',1,False,attack),('hurt',.5,False,hurt),('death',.75,False,death)]}
 (P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=700,px_per_unit=8,gecko=True,edges=False).convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 print(name,'bones',len(bones),'cubes',len(cc),'UV',len(rect),'overlap 0')
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[1.4,2.5,1.2],'center':[0,17,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}
manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for f in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/f,P/'viewer'/f)
three=P/'viewer/three.module.js';three.write_text(three.read_text().replace('\t\t\t \tmaterial = getMaterial( data.material );','\t\t\t\tmaterial = getMaterial( data.material );'))
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ СКЕЛЕТ-ИССУШИТЕЛЬ — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=wither-r2"').replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'").replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Палач некроза\' : \'B — Пепельный заклинатель\') + ` · ${m.cubes} кубов`;')
s=s.replace('controls.maxPolarAngle = Math.PI * 0.55;', 'controls.maxPolarAngle = Math.PI * 0.98;').replace('сетка 20 fps','ключи 24/с').replace('габарит В×Ш×Г','примерный габарит В×Ш×Г').replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=wither-r2`').replace('${name}.geo.json`','${name}.geo.json?v=wither-r2`').replace('${name}.png`','${name}.png?v=wither-r2`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=wither-r2`').replace("fetch('./models.json')","fetch('./models.json?v=wither-r2')");js.write_text(s)
(P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=viewer/"><title>Заражённый скелет-иссушитель</title><a href="viewer/">Открыть песочницу</a></html>\n')
