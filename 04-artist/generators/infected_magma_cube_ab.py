#!/usr/bin/env python3
"""Заражённый магмовый куб A/B с тремя независимо вращающимися ванильными кольцами."""
import json,math,shutil,sys
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[2];P=R/'04-artist/deliverables/Infected_Magma_Cube_AB_WIP';sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','animations','previews','viewer'):(P/d).mkdir(parents=True,exist_ok=True)
S=256;faces=('up','down','east','west','north','south');vanilla=Image.open(P/'reference/magmacube.png').convert('RGBA')
def surface(f,u,v):return {'north':(1-u,1-v,0),'south':(u,1-v,1),'east':(1,1-v,u),'west':(0,1-v,1-u),'up':(u,1,v),'down':(u,0,1-v)}[f]
def point(c,f,u,v):return tuple(c['origin'][k]+q*c['size'][k] for k,q in enumerate(surface(f,u,v)))
def meat(p):
 x,y,z=p;q=max(0,min(1,.5+(F.fbm(.65*x+.3*z,.65*y+.2*z,2.3,3)-.5)*2));return (round(89+62*q),round(12+24*q),round(20+25*q))
def infection(n,f,u,v,var):
 x,y,z=surface(f,u,v)
 if n.startswith('segment'):y=(7-int(n[7:])+y)/8
 cx,cy,cz,rx,ry,rz=(.76,.75,.68,.67,.9,1.) if var=='a' else (.2,.48,.55,.63,.9,1.)
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)
 return max(0,min(1,(1.14+.07*math.sin(x*13+y*17+z*11)-d)/.4))

def make(var):
 name='infected_magma_cube_'+var;bones=[{'name':'death_root','pivot':[0,4,0]},{'name':'root','parent':'death_root','pivot':[0,4,0]}];parts=[];rods=[]
 def add(n,parent,o,sz,mat='flesh',rot=None,pivot=None,src=None):
  c={'origin':o[:],'size':sz[:]};b={'name':n,'parent':parent,'pivot':pivot or [o[i]+sz[i]/2 for i in range(3)],'cubes':[c]}
  if rot:b['rotation']=rot
  bones.append(b);parts.append((c,mat,src,n));return c
 # Ванильные восемь сегментов сверху вниз и внутреннее ядро 4³.
 for i in range(8):
  uv=[24,10] if i==2 else [24,19] if i==3 else [0,i]
  add('segment'+str(i),'root',[-4,7-i,-4],[8,1,8],'skin',pivot=[0,7-i,0],src=gr._cube_uv({'uv':uv},[8,1,8]))
 add('core','root',[-2,2.03,-2],[4,4,4],'skin',pivot=[0,4,0],src=gr._cube_uv({'uv':[0,16]},[4,4,4]))
 # Единственный скин-слой поверх верхнего сегмента, движется вместе с ним.
 b=next(b for b in bones if b['name']=='segment0');c=b['cubes'][0];dec={'origin':c['origin'][:],'size':c['size'][:],'inflate':.25};b['cubes'].append(dec);parts.append((dec,'decal',None,'segment0'))
 if var=='a':
  # Плоть прорастает сквозь панцирь и обволакивает основания разросшихся костей.
  add('armor_root','segment0',[-3.5,7.7,-2.5],[6,2,5],pivot=[0,8,0])
  add('flesh_mound','armor_root',[-2.8,8.8,-1.7],[4,2,3],rot=[0,2,0])
  add('flesh_lobe','armor_root',[.1,8.3,.5],[3,2,3],rot=[0,-4,0])
  # Высокий сломанный рог: корень в мясном бугре, косой ствол и надколотый кончик.
  add('horn_socket','armor_root',[-3,8.91,-1.8],[3,2,3],rot=[0,3,0])
  add('horn_base','horn_socket',[-2.7,9.5,-1.4],[2,2,2],mat='bone',rot=[0,-4,9],pivot=[-1.8,9.6,-.5])
  add('horn_stem','horn_base',[-3.15,10.8,-1.15],[1,2,1],mat='bone',rot=[-6,7,13],pivot=[-2.65,10.8,-.65])
  add('horn_tip','horn_stem',[-3.5,12.25,-1],[1,1,1],mat='bone',rot=[0,0,17],pivot=[-3,12.3,-.5])
  add('horn_chip','horn_base',[-1.3,10.7,-.55],[1,1,1],mat='bone',rot=[0,8,-12])
  # Другая сторона — короткий, раздробленный скол, а не зеркальный рог.
  add('plate_socket','armor_root',[.1,8.7,-1],[3,2,3],rot=[0,-3,0])
  add('plate_root','plate_socket',[.45,9.4,-1.25],[2,1,2],mat='bone',rot=[0,4,-6])
  add('plate_shard','plate_root',[1.4,9.9,-1.7],[1,2,1],mat='bone',rot=[8,-6,-17],pivot=[1.8,10,-1.2])
  add('plate_chip','plate_root',[.2,10.15,-.15],[1,1,1],mat='bone',rot=[0,5,11])
  # На переднем крае выдавленная наружу кость окружена мясным валиком.
  add('front_socket','armor_root',[-2.7,7.9,-4],[4,2,2],rot=[0,2,0])
  add('front_plate_a','front_socket',[-2.4,8.25,-4.5],[2,1,1],mat='bone',rot=[6,3,-4])
  add('front_plate_b','front_socket',[-.6,8.05,-4.55],[2,1,1],mat='bone',rot=[-4,-3,7])
  add('front_splinter','front_socket',[-1.8,8.9,-4.55],[1,1,1],mat='bone',rot=[8,4,-8])
  add('back_node_base','armor_root',[-1.7,9.2,1],[2,1,2]);add('armor_node','back_node_base',[-1.4,9.8,1.4],[1,1,1],mat='cyan')
  # Разные боковые наросты крепятся к своим пластинам и раскрываются вместе с ними.
  add('side_left_socket','segment4',[-5,2.65,-1.8],[2,2,3],rot=[0,2,2])
  add('side_left','side_left_socket',[-5.7,3,-1.45],[2,1,2],mat='bone',rot=[0,3,7])
  add('side_left_tip','side_left',[-6.25,3.15,-1],[1,1,1],mat='bone',rot=[4,5,12])
  add('side_left_chip','side_left_socket',[-4.9,3.85,-.4],[1,1,1],mat='bone',rot=[-6,4,8])
  add('side_right_socket','segment5',[3.1,1.8,.3],[2,2,3],rot=[0,-3,-3])
  add('side_right','side_right_socket',[4.1,2.15,.7],[2,1,2],mat='bone',rot=[0,-4,-7])
  add('side_right_chip','side_right_socket',[4.4,2.8,1.7],[1,1,1],mat='bone',rot=[5,-7,-12])

 else:
  # Смещённый вбок орган с мышечным ложем и неодинаковыми дольками.
  add('sac_base','segment0',[-3,7.7,-.8],[5,2,5],rot=[0,-2,0])
  add('sac_main','sac_base',[-2.8,8.9,-.4],[4,3,4],rot=[0,2,0],pivot=[-.8,9,1.6])
  add('sac_cap','sac_main',[-2.4,11,-.1],[3,2,3],rot=[0,-3,5])
  add('cap_lobe','sac_cap',[-2.3,12.35,.7],[2,1,2],rot=[0,3,-8])
  add('sac_node','cap_lobe',[-1.9,12.9,1],[1,1,1],mat='cyan')
  add('satellite_root','sac_base',[.1,8.5,1],[3,2,3],rot=[0,5,-3])
  add('satellite_bulb','satellite_root',[.9,9.35,1.3],[2,2,2],rot=[0,-4,-8])
  # Неровный костяной ободок на железе: основание утоплено в мясе, края надломлены.
  add('vent_root','sac_main',[-3.2,9.3,-.45],[2,2,2],rot=[0,-3,3])
  add('vent_rib','vent_root',[-3.5,9.7,-.25],[1,2,2],mat='bone',rot=[-4,5,9])
  add('vent_rib_tip','vent_rib',[-3.6,11.1,.2],[1,1,1],mat='bone',rot=[5,3,13])
  add('vent_chip','vent_root',[-2.7,10.6,-.75],[1,1,1],mat='bone',rot=[0,-6,-9])
  add('satellite_ridge','satellite_bulb',[1.65,10,1.55],[1,1,2],mat='bone',rot=[4,4,-9])
  add('satellite_chip','satellite_ridge',[2.05,10.55,2.1],[1,1,1],mat='bone',rot=[-5,2,-12])
  # Слева удлинённый клапан с несколькими осколками.
  add('sac_l','segment3',[-5.7,3.8,-2.4],[2,2,3],rot=[0,2,-7])
  add('sac_l_lobe','sac_l',[-6.5,4,-2],[2,2,2],rot=[0,-4,-5])
  add('rib_l','sac_l_lobe',[-6.95,4.2,-1.7],[1,2,1],mat='bone',rot=[0,4,-8])
  add('rib_l_tip','rib_l',[-7.1,5.5,-1.6],[1,1,1],mat='bone',rot=[4,3,-15])
  add('rib_l_chip','sac_l_lobe',[-6.35,4.1,-2.3],[1,1,1],mat='bone',rot=[2,5,8])
  # Справа другая форма — округлая капсула с изогнутым костным кольцом.
  add('sac_r','segment5',[3.4,1.8,.4],[2,2,3],rot=[0,-2,7])
  add('sac_r_lobe','sac_r',[4.5,1.9,.9],[2,2,2],rot=[0,4,6])
  add('rib_r','sac_r_lobe',[5.75,2.2,.9],[1,1,2],mat='bone',rot=[0,-4,-8])
  add('rib_r_tip','rib_r',[6.1,2.5,1.5],[1,1,1],mat='bone',rot=[-5,-3,-14])
  add('rib_r_chip','sac_r_lobe',[5,3.2,1.8],[1,1,1],mat='bone',rot=[4,3,-10])
  add('rear_node','segment6',[-1.7,1,3.45],[3,2,2],rot=[2,0,0])
  add('rear_vent','rear_node',[-1.2,1.4,4.8],[2,1,1],mat='bone',rot=[1,2,0])
  add('rear_tip','rear_vent',[-.5,1.8,5.25],[1,1,1],mat='bone',rot=[4,-5,8])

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
      # Жёлтые ванильные глаза остаются частью заражённой ткани, без прямоугольной защитной маски.
      if n in ('segment2','segment3') and f=='north' and col[0]>140 and col[1]>75 and col[1]>col[2]*1.5:
       rgb=(max(rgb[0],round(col[0]*.8)),max(rgb[1],round(col[1]*.7)),rgb[2])
      if m=='decal':mask.putpixel((x+k,y+j),(255,255,255,255))
     elif m=='bone':
      q=F.fbm(p[0]*.7+p[2]*.3,p[1]*.7+p[2]*.2,1.3,3);rgb=(round(184+25*q),round(184+24*q),round(178+23*q))
     else:
      rgb=meat(p)
      if m=='cyan' and f=='up' and k==w//2:rgb=(0,255,255);glow.putpixel((x+k,y+j),(*rgb,255))
     tex.putpixel((x+k,y+j),(*rgb,255))
 for n in ['segment0']:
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
 def jump(p):
  # Относительные смещения слоёв ванильной модели при положительном squish.
  q=max(0,math.sin(math.pi*p));squish=.28*q;lift=5.1*squish+3*math.sin(math.pi*p)**2
  out={'root':{'position':[0,lift,0]}}
  for i in range(8):out['segment'+str(i)]={'position':[0,(4-i)*1.7*squish,0]}
  return out
 def idle(p):
  q=.025*math.sin(math.pi*2*p);return {'root':{'scale':[1+q,1-q,1+q],'position':[0,max(0,-4*q),0]}}
 def attack(p):
  out=jump(p);k=math.sin(math.pi*p)
  if var=='b':out['sac_main']={'scale':[1+.2*k]*3}
  return out
 def hurt(p):return {'root':{'scale':[1+.1*math.sin(math.pi*p),1-.12*math.sin(math.pi*p),1+.1*math.sin(math.pi*p)]}}
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[q-inf for q in c['origin']];sz=[q+2*inf for q in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for q in face:pts.append((world[b['name']]@gr.np.array([*q,1]))[:3])
 pivot=gr.np.array(bones[0]['pivot'])
 def death(p):
  angle=90*math.sqrt(p);rot=gr._gecko_R([0,0,angle]);low=min((rot@(q-pivot)+pivot)[1] for q in pts);return {'death_root':{'rotation':[0,0,angle],'position':[0,(-low if low<0 else -low*p*p*(3-2*p))+.20*math.sin(math.pi*math.sqrt(p)),0]}}
 def clip(length,loop,fn):
  tracks={};steps=round(length*24)
  for i in range(steps+1):
   for n,channels in fn(i/steps).items():
    for ch,vec in channels.items():tracks.setdefault(n,{}).setdefault(ch,{})[f'{length*i/steps:.4f}']=[round(q,4) for q in vec]
  if loop:
   for channels in tracks.values():
    for vals in channels.values():vals[list(vals)[-1]]=list(vals.values())[0][:]
  return {'loop':loop,'animation_length':length,'bones':tracks}
 clips={f'animation.{name}.{key}':clip(length,loop,fn) for key,length,loop,fn in [('idle',2,True,idle),('jump',1.2,True,jump),('slam' if var=='a' else 'spray',1.2,False,attack),('hurt',.5,False,hurt),('death',.75,False,death)]}
 (P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=700,px_per_unit=17,gecko=True,edges=False).convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 print(name,'bones',len(bones),'cubes',len(cc),'UV',len(rect),'overlap 0')
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[1.3,1.2,1.3],'center':[0,5,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}
manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for f in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/f,P/'viewer'/f)
three=P/'viewer/three.module.js';three.write_text(three.read_text().replace('\t\t\t \tmaterial = getMaterial( data.material );','\t\t\t\tmaterial = getMaterial( data.material );'))
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ МАГМОВЫЙ КУБ — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=magma-r3"').replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'").replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Базальтовый дробитель\' : \'B — Лавовый распылитель\') + ` · ${m.cubes} кубов`;')
s=s.replace('controls.maxPolarAngle = Math.PI * 0.55;', 'controls.maxPolarAngle = Math.PI * 0.98;').replace('сетка 20 fps','ключи 24/с').replace('габарит В×Ш×Г','примерный габарит В×Ш×Г').replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=magma-r3`').replace('${name}.geo.json`','${name}.geo.json?v=magma-r3`').replace('${name}.png`','${name}.png?v=magma-r3`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=magma-r3`').replace("fetch('./models.json')","fetch('./models.json?v=magma-r3')");js.write_text(s)
(P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=viewer/"><title>Заражённый магмовый куб</title><a href="viewer/">Открыть песочницу</a></html>\n')
