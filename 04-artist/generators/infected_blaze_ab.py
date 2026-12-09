#!/usr/bin/env python3
"""Заражённый ифрит A/B с тремя независимо вращающимися ванильными кольцами."""
import json,math,shutil,sys
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[2];P=R/'04-artist/deliverables/Infected_Blaze_AB_WIP';sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','animations','previews','viewer'):(P/d).mkdir(parents=True,exist_ok=True)
S=256;faces=('up','down','east','west','north','south');vanilla=Image.open(P/'reference/blaze.png').convert('RGBA')
def surface(f,u,v):return {'north':(1-u,1-v,0),'south':(u,1-v,1),'east':(1,1-v,u),'west':(0,1-v,1-u),'up':(u,1,v),'down':(u,0,1-v)}[f]
def point(c,f,u,v):return tuple(c['origin'][k]+q*c['size'][k] for k,q in enumerate(surface(f,u,v)))
def meat(p):
 x,y,z=p;q=max(0,min(1,.5+(F.fbm(.65*x+.3*z,.65*y+.2*z,2.3,3)-.5)*2));return (round(89+62*q),round(12+24*q),round(20+25*q))
def infection(n,f,u,v,var):
 x,y,z=surface(f,u,v)
 if n=='head':
  if f=='north' and .16<x<.84 and .2<y<.8:return 0
  cx,cy,cz,rx,ry,rz=(.8,.72,.65,.58,.60,.8) if var=='a' else (.2,.62,.65,.58,.65,.8)
 else:
  i=int(n[3:]);cx=.48;cy=(.7 if (i%2==0)==(var=='a') else .3);cz=.5;rx=.95;ry=.54;rz=.95
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2);return max(0,min(1,(1.15+.06*math.sin(x*13+y*17+z*11)-d)/.35))
def rodpos(i,ticks):
 if i<4:angle=-math.pi*.1*ticks+i;r=9;y=-2+math.cos((2*i+ticks)*.25)
 elif i<8:angle=math.pi/4+math.pi*.03*ticks+(i-4);r=7;y=2+math.cos((2*i+ticks)*.25)
 else:angle=.47123894-math.pi*.05*ticks+(i-8);r=5;y=11+math.cos((1.5*i+ticks)*.5)
 # Частоты вертикальной вибрации приближены до 8 и 16 циклов/200 тиков,
 # чтобы образовать замкнутый 10-секундный цикл, как указано в README.
 if i<8:y=(-2 if i<4 else 2)+math.cos((2*i)*.25+2*math.pi*8*ticks/200)
 else:y=11+math.cos(1.5*i*.5+2*math.pi*16*ticks/200)
 return [r*math.cos(angle),24-y-8,r*math.sin(angle)]

def make(var):
 name='infected_blaze_'+var;bones=[{'name':'death_root','pivot':[0,15,0]},{'name':'root','parent':'death_root','pivot':[0,15,0]}];parts=[];rods=[]
 def add(n,parent,o,sz,mat='flesh',rot=None,pivot=None,src=None):
  c={'origin':o[:],'size':sz[:]};b={'name':n,'parent':parent,'pivot':pivot or [o[i]+sz[i]/2 for i in range(3)],'cubes':[c]}
  if rot:b['rotation']=rot
  bones.append(b);parts.append((c,mat,src,n));return c
 add('head','root',[-4,20,-4],[8,8,8],'skin',pivot=[0,24,0],src=gr._cube_uv({'uv':[0,0]},[8,8,8]))
 for i in range(12):
  pos=rodpos(i,0);rods.append(pos);add('rod'+str(i),'root',pos,[2,8,2],'skin',rot=[0,i*.6,0],pivot=pos[:],src=gr._cube_uv({'uv':[0,16]},[2,8,2]))
 for n in ['head']+['rod'+str(i) for i in range(12)]:
  b=next(b for b in bones if b['name']==n);c=b['cubes'][0];dec={'origin':c['origin'][:],'size':c['size'][:],'inflate':.25};b['cubes'].append(dec);parts.append((dec,'decal',None,n))
 if var=='a':
  # Белые костяные серпы прорастают непосредственно из отдельных стержней.
  for i in (0,2,4,7,9,11):
   x,y,z=rods[i];parent='rod'+str(i)
   add('root_spur'+str(i),parent,[x+1.7,y+2.1,z+.1],[1,4,2])
   add('blade'+str(i),parent,[x+2.4,y+.6,z+.4],[1,6,1],mat='bone',rot=[0,0,-8])
   add('blade_tip'+str(i),parent,[x+2.6,y+.1,z+.55],[1,2,1],mat='bone',rot=[0,0,-14])
  add('crown_root','head',[.8,26,1.4],[3,3,3]);add('crown_node','crown_root',[1.3,28.2,1.8],[2,1,2],mat='cyan')
  add('crown_spike','head',[2.9,27,2.2],[1,3,1],mat='bone',rot=[12,0,-18])
  add('ventral_core','head',[-2,17,-1.5],[3,4,3]);add('ventral_tooth','head',[-1.2,15.5,-1.3],[1,2,1],mat='bone')
 else:
  # Живая камера навесного выстрела, обрамлена костью; не летает отдельно от головы.
  add('mortar_core','head',[-3,15,-2.8],[6,5,6],pivot=[0,18,0])
  add('mortar_lobe','mortar_core',[-2.3,14,-2.3],[4,2,4])
  add('mortar_node','mortar_core',[2.5,18.0,1],[2,1,2],mat='cyan')
  add('mortar_rib_left','mortar_core',[-3.7,14.6,-2.6],[1,5,1],mat='bone',rot=[0,0,12])
  add('mortar_rib_right','mortar_core',[2.7,14.6,-2.6],[1,5,1],mat='bone',rot=[0,0,-12])
  add('mortar_lip_upper','mortar_core',[-2,17,-4.2],[4,1,2],mat='bone')
  add('mortar_lip_lower','mortar_core',[-2,14.9,-4.35],[4,1,2],mat='bone')
  add('mortar_lip_left','mortar_core',[-2.6,15.2,-4.5],[1,2,2],mat='bone')
  add('mortar_lip_right','mortar_core',[1.7,15.2,-4.65],[1,2,2],mat='bone')
  add('mortar_sac_back','mortar_core',[-2,15.5,2],[4,3,3])
  for i in (1,4,8,11):
   x,y,z=rods[i];parent='rod'+str(i)
   add('rod_sac'+str(i),parent,[x+1.5,y+2,z+.2],[2,3,2],rot=[0,0,2+i*.2]);add('sac_rib'+str(i),parent,[x+2.9,y+2.3,z+.4],[1,3,1],mat='bone',rot=[0,0,-8])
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
      if m=='decal':mask.putpixel((x+k,y+j),(255,255,255,255))
     elif m=='bone':
      q=F.fbm(p[0]*.7+p[2]*.3,p[1]*.7+p[2]*.2,1.3,3);rgb=(round(184+25*q),round(184+24*q),round(178+23*q))
     else:
      rgb=meat(p)
      if m=='cyan' and f=='up' and k==w//2:rgb=(0,255,255);glow.putpixel((x+k,y+j),(*rgb,255))
     tex.putpixel((x+k,y+j),(*rgb,255))
 for n in ['head']+['rod'+str(i) for i in range(12)]:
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
  out={}
  for i in range(12):
   q=rodpos(i,200*p);ref=rods[i];out['rod'+str(i)]={'position':[q[k]-ref[k] for k in range(3)]}
  return out
 def attack(p):
  k=math.sin(math.pi*p)**1.5
  if var=='a':
   out=orbit(.08*math.sin(math.pi*p))
   for i in (0,2,4,7,9,11):out['blade'+str(i)]={'rotation':[0,0,22*k]}
   return out
  return {'mortar_core':{'scale':[1+.16*k]*3},'head':{'rotation':[-12*k,0,0]}}
 def hurt(p):return {'head':{'rotation':[0,0,8*math.sin(math.pi*p)]}}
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
 clips={f'animation.{name}.{key}':clip(length,loop,fn) for key,length,loop,fn in [('idle',10,True,orbit),('orbit',10,True,orbit),('vortex' if var=='a' else 'mortar',1,False,attack),('hurt',.5,False,hurt),('death',.75,False,death)]}
 (P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=700,px_per_unit=9,gecko=True,edges=False).convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 print(name,'bones',len(bones),'cubes',len(cc),'UV',len(rect),'overlap 0')
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[2.3,2.4,2.3],'center':[0,15,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}
manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for f in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/f,P/'viewer'/f)
three=P/'viewer/three.module.js';three.write_text(three.read_text().replace('\t\t\t \tmaterial = getMaterial( data.material );','\t\t\t\tmaterial = getMaterial( data.material );'))
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ИФРИТ — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=blaze-r2"').replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'").replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Термальный вихрь\' : \'B — Напалмовая мортира\') + ` · ${m.cubes} кубов`;')
s=s.replace('controls.maxPolarAngle = Math.PI * 0.55;', 'controls.maxPolarAngle = Math.PI * 0.98;').replace('сетка 20 fps','ключи 24/с').replace('габарит В×Ш×Г','примерный габарит В×Ш×Г').replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=blaze-r2`').replace('${name}.geo.json`','${name}.geo.json?v=blaze-r2`').replace('${name}.png`','${name}.png?v=blaze-r2`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=blaze-r2`').replace("fetch('./models.json')","fetch('./models.json?v=blaze-r2')");js.write_text(s)
(P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=viewer/"><title>Заражённый ифрит</title><a href="viewer/">Открыть песочницу</a></html>\n')
