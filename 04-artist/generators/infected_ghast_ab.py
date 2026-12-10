#!/usr/bin/env python3
"""Заражённый гаст A/B с тремя независимо вращающимися ванильными кольцами."""
import json,math,shutil,sys
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[2];P=R/'04-artist/deliverables/Infected_Ghast_AB_WIP';sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','animations','previews','viewer'):(P/d).mkdir(parents=True,exist_ok=True)
S=256;faces=('up','down','east','west','north','south');vanilla=Image.open(P/'reference/ghast.png').convert('RGBA')
def surface(f,u,v):return {'north':(1-u,1-v,0),'south':(u,1-v,1),'east':(1,1-v,u),'west':(0,1-v,1-u),'up':(u,1,v),'down':(u,0,1-v)}[f]
def point(c,f,u,v):return tuple(c['origin'][k]+q*c['size'][k] for k,q in enumerate(surface(f,u,v)))
def meat(p):
 x,y,z=p;q=max(0,min(1,.5+(F.fbm(.65*x+.3*z,.65*y+.2*z,2.3,3)-.5)*2));return (round(89+62*q),round(12+24*q),round(20+25*q))
def infection(n,f,u,v,var):
 x,y,z=surface(f,u,v)
 if n=='body':
  cx,cy,cz,rx,ry,rz=(.75,.32,.58,.67,.68,.9) if var=='a' else (.22,.65,.65,.65,.70,.9)
 else:
  i=int(n[8:]);cx=.5;cy=.25 if (i%2==0)==(var=='a') else .62;cz=.5;rx=1.;ry=.48;rz=1.
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2);return max(0,min(1,(1.16+.06*math.sin(x*13+y*17+z*11)-d)/.34))
# java.util.Random seed 1660, nextInt(7)
seed=(1660 ^ 0x5DEECE66D)&((1<<48)-1)
def next_int7():
 global seed
 while True:
  seed=(seed*0x5DEECE66D+11)&((1<<48)-1);bits=seed>>17;v=bits%7
  if bits-v+6<2**31:return v
lengths=[8+next_int7() for _ in range(9)]

def make(var):
 name='infected_ghast_'+var;bones=[{'name':'death_root','pivot':[0,15,0]},{'name':'root','parent':'death_root','pivot':[0,15,0]}];parts=[];rods=[]
 def add(n,parent,o,sz,mat='flesh',rot=None,pivot=None,src=None):
  c={'origin':o[:],'size':sz[:]};b={'name':n,'parent':parent,'pivot':pivot or [o[i]+sz[i]/2 for i in range(3)],'cubes':[c]}
  if rot:b['rotation']=rot
  bones.append(b);parts.append((c,mat,src,n));return c
 add('body','root',[-8,20,-8],[16,16,16],'skin',pivot=[0,28,0],src=gr._cube_uv({'uv':[0,0]},[16,16,16]))
 for i in range(9):
  x=(i%3-(i//3%2)*.5+.25-1)*5;z=(i//3-1)*5;length=lengths[i];pos=[x-1,20-length,z-1];rods.append(pos)
  add('tentacle'+str(i),'root',pos,[2,length,2],'skin',pivot=[x,20,z],src=gr._cube_uv({'uv':[0,0]},[2,length,2]))
 for n in ['body']+['tentacle'+str(i) for i in range(9)]:
  b=next(b for b in bones if b['name']==n);c=b['cubes'][0];dec={'origin':c['origin'][:],'size':c['size'][:],'inflate':.25};b['cubes'].append(dec);parts.append((dec,'decal',None,n))
 if var=='a':
  # Утроба спаяна с нижней гранью; крючья растут из четырёх щупалец.
  add('womb','body',[-5,15.8,-4],[10,4,8],rot=[0,1.3,0],pivot=[0,20,0])
  add('womb_left','womb',[-5.6,14,-3],[2,4,6],rot=[0,0,-7]);add('womb_right','womb',[3.6,14,-3],[2,4,6],rot=[0,0,7])
  add('womb_lower','womb',[-3,13.5,-2],[6,2,4]);add('womb_node','womb',[-2.8,13,-2.5],[2,1,2],mat='cyan')
  for i in (0,2,6,8):
   x,y,z=rods[i];parent='tentacle'+str(i)
   add('hook_root'+str(i),parent,[x-.4,y-1,z-.4],[3,3,3]);add('hook'+str(i),parent,[x+.7,y-4,z+.3],[1,4,1],mat='bone',rot=[0,0,-15],pivot=[x+1,y,z+1]);add('hook_tip'+str(i),'hook'+str(i),[x+1.4,y-4,z+.3],[2,1,1],mat='bone',rot=[0,2,18])
  add('back_growth','body',[-5,26,7.6],[6,6,3]);add('back_crest','body',[-3.5,30,9.8],[2,5,1],mat='bone',rot=[-12,0,0])
 else:
  # Крупный железистый мешок и парные пищеводы, крепящиеся к телу.
  add('gland','body',[-5,14.5,2],[10,7,7],rot=[0,1.1,0],pivot=[0,20,4]);add('gland_lobe','gland',[-3.5,12,3],[7,3,5]);add('gland_node','gland',[3.5,16,8.5],[2,2,1],mat='cyan')
  for sign in (-1,1):
   x=sign*5;tag='l' if sign<0 else 'r'
   add('duct_'+tag,'body',[x-1,16,-1],[2,6,5],rot=[0,1.2,sign*8]);add('duct_rib_'+tag,'body',[x-1,15,-1.5],[2,5,1],mat='bone',rot=[0,1.2,sign*8])
  for i in (1,3,5,7):
   x,y,z=rods[i];add('sac'+str(i),'tentacle'+str(i),[x-1,y+1,z-.7],[4,4,3],rot=[0,0,(i-4)*2]);add('sac_ridge'+str(i),'tentacle'+str(i),[x+2.5,y+1.5,z],[1,3,1],mat='bone',rot=[0,0,-10])
  add('top_sac','body',[-6,33,2],[5,4,5]);add('top_rib','body',[-5,35,5.5],[3,3,1],mat='bone',rot=[12,0,0])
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
      if not col[3]:continue
      sig=infection(n,f,u,v,var)
      if m=='decal' and sig<.5:continue
      raw=meat(p);rgb=tuple(round(col[q]*(1-min(1,sig/.5))+raw[q]*min(1,sig/.5)) for q in range(3))
      # Глаза и рот сохраняются как тёмные пиксели внутри заражённой ткани,
      # а не как прямоугольная область незаражённой кожи.
      if n=='body' and f=='north' and sum(col[:3])/3<170:
       strength=min(1,sig/.5);rgb=tuple(round(q*(1-.68*strength)) for q in rgb)
      if m=='decal':mask.putpixel((x+k,y+j),(255,255,255,255))
     elif m=='bone':
      q=F.fbm(p[0]*.7+p[2]*.3,p[1]*.7+p[2]*.2,1.3,3);rgb=(round(184+25*q),round(184+24*q),round(178+23*q))
     else:
      rgb=meat(p)
      if m=='cyan' and f=='up' and k==w//2:rgb=(0,255,255);glow.putpixel((x+k,y+j),(*rgb,255))
     tex.putpixel((x+k,y+j),(*rgb,255))
 for n in ['body']+['tentacle'+str(i) for i in range(9)]:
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
 def orbit(p):
  # 0.3 rad/tick ≈ 10 cycles in 10.472 s; sampled loop closes exactly.
  ticks=p*(20*math.pi/.3)
  return {'tentacle'+str(i):{'rotation':[math.degrees(.2*math.sin(ticks*.3+i)+.4),0,0]} for i in range(9)}
 def attack(p):
  k=math.sin(math.pi*p)**1.5
  if var=='a':
   return {**{'tentacle'+str(i):{'rotation':[30*k,0,(-1 if i%3==0 else 1 if i%3==2 else 0)*18*k]} for i in range(9)},'womb':{'scale':[1+.1*k,1+.1*k,1+.1*k]}}
  return {'gland':{'scale':[1+.18*k]*3},'body':{'rotation':[-8*k,0,0]}}
 def hurt(p):return {'body':{'rotation':[0,0,7*math.sin(math.pi*p)]}}
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[q-inf for q in c['origin']];sz=[q+2*inf for q in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for q in face:pts.append((world[b['name']]@gr.np.array([*q,1]))[:3])
 pivot=gr.np.array(bones[0]['pivot'])
 def death(p):
  angle=90*math.sqrt(p);rot=gr._gecko_R([0,0,angle]);low=min((rot@(q-pivot)+pivot)[1] for q in pts);return {'death_root':{'rotation':[0,0,angle],'position':[0,-low if low<0 else -low*p*p*(3-2*p),0]}}
 def clip(length,loop,fn):
  tracks={};steps=round(length*24)
  for i in range(steps+1):
   for n,channels in fn(i/steps).items():
    for ch,vec in channels.items():tracks.setdefault(n,{}).setdefault(ch,{})[f'{length*i/steps:.4f}']=[round(q,4) for q in vec]
  if loop:
   for channels in tracks.values():
    for vals in channels.values():vals[list(vals)[-1]]=list(vals.values())[0][:]
  return {'loop':loop,'animation_length':length,'bones':tracks}
 clips={f'animation.{name}.{key}':clip(length,loop,fn) for key,length,loop,fn in [('idle',10*math.pi/3,True,orbit),('float',10*math.pi/3,True,orbit),('grab' if var=='a' else 'bomb',1,False,attack),('hurt',.5,False,hurt),('death',.75,False,death)]}
 (P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=700,px_per_unit=8,gecko=True,edges=False).convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 print(name,'bones',len(bones),'cubes',len(cc),'UV',len(rect),'overlap 0')
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[2.2,2.4,2.2],'center':[0,20,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}
manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for f in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/f,P/'viewer'/f)
three=P/'viewer/three.module.js';three.write_text(three.read_text().replace('\t\t\t \tmaterial = getMaterial( data.material );','\t\t\t\tmaterial = getMaterial( data.material );'))
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ГАСТ — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=ghast-r2"').replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'").replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Воздушная утроба\' : \'B — Желчный бомбардир\') + ` · ${m.cubes} кубов`;')
s=s.replace('controls.maxPolarAngle = Math.PI * 0.55;', 'controls.maxPolarAngle = Math.PI * 0.98;').replace('сетка 20 fps','ключи 24/с').replace('габарит В×Ш×Г','примерный габарит В×Ш×Г').replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=ghast-r2`').replace('${name}.geo.json`','${name}.geo.json?v=ghast-r2`').replace('${name}.png`','${name}.png?v=ghast-r2`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=ghast-r2`').replace("fetch('./models.json')","fetch('./models.json?v=ghast-r2')");js.write_text(s)
(P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=viewer/"><title>Заражённый гаст</title><a href="viewer/">Открыть песочницу</a></html>\n')
