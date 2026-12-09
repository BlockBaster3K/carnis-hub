#!/usr/bin/env python3
"""Заражённый шалкер A/B: ванильная створка и авторские органы."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[2];P=R/'04-artist/deliverables/Infected_Shulker_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for folder in ('models','textures','previews','viewer','animations'): (P/folder).mkdir(parents=True,exist_ok=True)
S=256;faces=('up','down','east','west','north','south');vanilla=Image.open(P/'reference/shulker.png').convert('RGBA')
def surf(f,u,v):return {'north':(1-u,1-v,0),'south':(u,1-v,1),'east':(1,1-v,u),'west':(0,1-v,1-u),'up':(u,1,v),'down':(u,0,1-v)}[f]
def worldpt(c,f,u,v):return tuple(c['origin'][i]+a*c['size'][i] for i,a in enumerate(surf(f,u,v)))
def flesh(p):
 x,y,z=p;q=max(0,min(1,.5+(F.fbm(.63*x+.31*z,.63*y+.29*z,2.3,3)-.5)*1.8));return tuple(round(a+b*q) for a,b in [(88,65),(11,25),(19,27)])
def wound(p,var,part):
 x,y,z=p
 if part=='head':
  if z < -2.9 and abs(x)<2.5 and 7<y<11.5:return 0
  return .52 if (x>1.4 if var=='a' else x<-1.4) and z>-.5 else 0
 # Заражение ползёт от створки к бортам; разные области A/B.
 cs=([(4,16,-5,6,5,6),(8,11,-3,4.8,7,5),(-4,5,-7,5,5,4)] if var=='a' else [(-4,16,3,7,5,6),(-8,11,3,5,7,6),(4,3,7,5,4,4)])
 val=0
 for X,Y,Z,rx,ry,rz in cs:
  d=math.sqrt(((x-X)/rx)**2+((y-Y)/ry)**2+((z-Z)/rz)**2);val=max(val,max(0,min(1,(1.17+.06*math.sin(x*.8+y+z*.6)-d)/.4)))
 return val

def make(var):
 name='infected_shulker_'+var
 bones=[{'name':'root','pivot':[0,0,0]}];parts=[]
 def cube(n,parent,o,sz,mat='flesh',rotation=None,src=None,inflate=0,pivot=None):
  o=list(o);sz=list(sz);pivot=pivot or [round(o[i]+sz[i]/2,4) for i in range(3)]
  c={'origin':o,'size':sz};b={'name':n,'parent':parent,'pivot':pivot,'cubes':[c]}
  if rotation:b['rotation']=rotation
  if inflate:c['inflate']=inflate
  bones.append(b);parts.append((c,mat,src,n));return c
 base=cube('base','root',[-8,0,-8],[16,8,16],'skin',src=gr._cube_uv({'uv':[0,28]},[16,8,16]),pivot=[0,0,0])
 lid=cube('lid','root',[-8,4,-8],[16,12,16],'skin',src=gr._cube_uv({'uv':[0,0]},[16,12,16]),inflate=.12,pivot=[0,4,0])
 head=cube('head','root',[-3,6,-3],[6,6,6],'head',src=gr._cube_uv({'uv':[0,52]},[6,6,6]),pivot=[0,9,0])
 for n,c in [('base',base),('lid',lid)]:
  shell={'origin':c['origin'][:],'size':c['size'][:],'inflate':(.26 if n=='base' else .40)}
  next(b for b in bones if b['name']==n)['cubes'].append(shell);parts.append((shell,'decal',None,n))
 # Внутри пустой ванильной скорлупы видна живая подложка и опора головы.
 cube('inner_bed','base',[-7,.3,-7],[14,1,14],'flesh')
 cube('head_stalk','base',[-2,1,-2],[4,6,4],'flesh')
 # Внутренняя облицовка — реальные кубы с нормалями внутрь, а не
 # настройка DoubleSide песочницы; каждая часть следует своей створке.
 for part in ('base','lid'):
  lidpart=part=='lid';y=4.45 if lidpart else .35;h=11 if lidpart else 7
  offset=.20 if lidpart else 0
  cube(part+'_inner_west',part,[-7.9+offset,y,-7.16+offset],[1,h,14],'inner')
  cube(part+'_inner_east',part,[6.9-offset,y+.08,-7.08+offset],[1,h,14],'inner')
  cube(part+'_inner_front',part,[-7.15+offset,y+.16,-7.9+offset],[14,h,1],'inner')
  cube(part+'_inner_back',part,[-6.85+offset,y+.24,6.9-offset],[14,h,1],'inner')
 cube('lid_inner_ceiling','lid',[-6.73,14.9,-6.82],[14,1,14],'inner')
 if var=='a':
  # Силуэт замаскированной раковины, а при раскрытии — захват.
  cube('jaw_rim','lid',[-6,5,-10.1],[12,2,2],'flesh')
  cube('upper_gum','lid',[-5,4,-10.5],[10,2,2],'flesh')
  for i,x in enumerate([-5,-2,1,4]):cube(f'upper_fang{i}','lid',[x,2.5,-10.85],[1,3,1],'bone',rotation=[0,0,(-8 if i%2 else 8)])
  cube('lower_gum','base',[-6,2,-10.15],[12,2,2],'flesh')
  for i,x in enumerate([-4,-1,2]):cube(f'lower_fang{i}','base',[x,3,-10.65],[1,3,1],'bone',rotation=[0,0,(7 if i%2 else -7)])
  cube('upper_break','lid',[3,15,-4],[5,2,6],'flesh')
  cube('upper_lobe','upper_break',[4,16.3,-2],[3,2,3],'cyan')
  cube('upper_hook','lid',[6,14,-7],[2,4,2],'bone',rotation=[0,0,-18])
  cube('side_tendon','lid',[7.5,8,-4],[2,5,5],'flesh')
  cube('hinge_root','base',[-9,2,2],[2,4,4],'flesh')
  cube('hinge_barb','base',[-10,4,1.7],[2,2,2],'bone',rotation=[0,0,18])
 else:
  # Пульсар: орган на верхней крышке, обрамлённый костяными дугами.
  cube('pulse_foot','lid',[-4,15,-3],[8,2,7],'flesh')
  cube('pulse_core','pulse_foot',[-2,16,-2],[4,3,4],'cyan',pivot=[0,17.5,0])
  cube('pulse_lobe_back','pulse_foot',[-2,16,2],[4,2,3],'flesh')
  cube('arc_left','pulse_foot',[-6,15,-2],[2,5,2],'bone',rotation=[0,0,18])
  cube('arc_left_tip','arc_left',[-6,19,-2.5],[3,2,2],'bone',rotation=[0,0,-25])
  cube('arc_right','pulse_foot',[4,15,-2],[2,5,2],'bone',rotation=[0,0,-18])
  cube('arc_right_tip','arc_right',[3,19,-2.5],[3,2,2],'bone',rotation=[0,0,25])
  cube('rear_ridge','lid',[-6,14,6],[5,3,3],'flesh')
  cube('rear_spine','lid',[-4,16,7],[2,3,2],'bone',rotation=[12,0,0])
  cube('side_cyst','lid',[-9,8,1],[3,5,5],'flesh')
  cube('side_node','side_cyst',[-10,11.25,2],[2,2,2],'cyan')
  cube('side_clasp','base',[6,2,4],[3,4,3],'flesh')
  cube('clasp_spine','base',[8,4,5.25],[2,3,2],'bone',rotation=[0,0,-20])
 # Детерминированная UV-упаковка: точно 1 тексель на модельную единицу.
 rects=[]
 for i,(c,mat,src,n) in enumerate(parts):
  for f,(w,h) in gr.face_sizes(c['size']).items():rects.append(((i,f),int(w),int(h)))
 packed,_,overflow=gr.pack_uv(rects,tex_w=S,tex_h=S,pad=2);assert not overflow and not gr.uv_overlap(packed)
 tex=Image.new('RGBA',(S,S));glow=Image.new('RGBA',(S,S));mask=Image.new('RGBA',(S,S))
 for i,(c,mat,src,n) in enumerate(parts):
  c['uv']={}
  for f in faces:
   x,y,w,h=packed[i,f];c['uv'][f]={'uv':[x,y],'uv_size':[w,h]}
   for iy in range(h):
    for ix in range(w):
     u=(ix+.5)/w;v=(iy+.5)/h;pt=worldpt(c,f,u,v)
     if mat in ('skin','decal','head'):
      # Ванильная грань основания содержит разрозненные полосы: вместо
      # подвешенных в воздухе пикселей полом служит внутреннее ложе.
      if n=='base' and f=='up':continue
      source=src if src else next(src0 for c0,m,src0,n0 in parts if n0==n and m=='skin')
      sx,sy,sw,sh=source[f];flip=f in ('east','west');col=vanilla.getpixel((min(63,int(sx+(1-u if flip else u)*sw)),min(63,int(sy+v*sh))))
      if col[3]==0:continue
      sig=wound(pt,var,n)
      # Перекрытая крышкой половина основы не получает внешнего overlay.
      if mat=='decal' and n=='base' and pt[1]>3.5:continue
      if mat=='decal' and sig<.5:continue
      meat=flesh(pt);rgb=tuple(round(col[k]*(1-min(1,sig/.5))+meat[k]*min(1,sig/.5)) for k in range(3))
      if mat=='decal':mask.putpixel((x+ix,y+iy),(255,255,255,255))
     elif mat=='inner':
      q=F.fbm(pt[0]*.6+pt[2]*.21,pt[1]*.65+pt[2]*.27,4.1,3)
      purple=(round(81+25*q),round(55+20*q),round(80+26*q));raw=flesh(pt)
      sig=wound(pt,var,'lid' if n.startswith('lid_') else 'base')
      rgb=tuple(round(purple[k]*(1-sig)+raw[k]*sig) for k in range(3))
     elif mat=='bone':
      t=F.fbm(pt[0]*.7+pt[2]*.31,pt[1]*.7+pt[2]*.29,1.3,3);rgb=(round(184+25*t),round(184+24*t),round(178+23*t))
     else:
      rgb=flesh(pt)
      if mat=='cyan' and f=='up' and ((ix==w//2 and iy==h//2) or (w>=3 and abs(ix-w//2)<=0 and 0<iy<h-1)):
       rgb=(0,255,255);glow.putpixel((x+ix,y+iy),(0,255,255,255))
     tex.putpixel((x+ix,y+iy),(*rgb,255))
 # 2D слой с отступом от границ инфекции, учитываем соседние грани.
 for n in ('base','lid'):
  b=next(b for b in bones if b['name']==n);a,dec=b['cubes'];masks={}
  for f in faces:
   x,y=dec['uv'][f]['uv'];w,h=dec['uv'][f]['uv_size'];masks[f]=gr.np.asarray(mask.getchannel('A').crop((x,y,x+w,y+h)))>0
  shrink=erode_faces(masks)
  for f in faces:
   x,y=dec['uv'][f]['uv'];w,h=dec['uv'][f]['uv_size']
   for j in range(h):
    for k in range(w):
     if masks[f][j,k] and not shrink[f][j,k]:tex.putpixel((x+k,y+j),(0,0,0,0))
 tex.save(P/'textures'/f'{name}.png');glow.save(P/'textures'/f'{name}_glowmask.png');glow.save(P/'textures'/f'{name}_e.png');mask.save(P/'previews'/f'{name}_base_infection_mask.png')
 data={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':S,'texture_height':S,'visible_bounds_width':4,'visible_bounds_height':4,'visible_bounds_offset':[0,1,0]},'bones':bones}]}
 gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps(data,indent=2)+'\n')
 def smooth(p):return p*p*(3-2*p)
 def peek(p):
  a=(.5+p)*math.pi;return 8*(1-math.sin(a)),22.5*(1-math.sin(a))**4 if p>.3 else 0
 def loop_wave(p):return (1-math.cos(2*math.pi*p))/2
 def clip(key,length,loop,fn):
  tracks={};N=round(24*length)
  for i in range(N+1):
   t=length*i/N
   for n,channels in fn(i/N).items():
    for ch,vec in channels.items():tracks.setdefault(n,{}).setdefault(ch,{})[f'{t:.4f}']=[round(x,4) for x in vec]
  if loop:
   for ch in tracks.values():
    for vals in ch.values():vals[list(vals)[-1]]=list(vals.values())[0][:]
  return {'loop':loop,'animation_length':length,'bones':tracks}
 def pose(peek_amt):
  h,yaw=peek(peek_amt);return {'lid':{'position':[0,h,0],'rotation':[0,yaw,0]}}
 def idle(p):return pose(.08*loop_wave(p))
 def peek_loop(p):return pose(.8*loop_wave(p))
 def action(p):
  if var=='a':
   openness=smooth(min(1,p/.30)) if p<.30 else (1-smooth(min(1,(p-.30)/.32)) if p<.62 else 0)
   return pose(openness)
  k=math.sin(math.pi*p);out=pose(.75*k);out['pulse_core']={'scale':[1+.12*k]*3};return out
 def hurt(p):return {'lid':{'position':[0,1.4*math.sin(math.pi*p),0]},'head':{'rotation':[0,0,5*math.sin(math.pi*p)]}}
 def death(p):return {'lid':{'position':[0,2.0*math.sin(math.pi*p),0],'rotation':[0,0,0]},'head':{'rotation':[0,0,0]}}
 clips={f'animation.{name}.{k}':clip(k,l,loop,fn) for k,l,loop,fn in [('idle',2,True,idle),('peek',2,True,peek_loop),('snap' if var=='a' else 'pulse',1,False,action),('hurt',.5,False,hurt),('death',.75,False,death)]}
 (P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):
  im=gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=700,px_per_unit=12,gecko=True,edges=False);im.convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 print(name,len(bones),len(cc),len(rects),'uv overlap 0')
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[2.0,3.1,2.0],'center':[0,10,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in clips.items()]}
manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for f in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/f,P/'viewer'/f)
three=P/'viewer/three.module.js';three.write_text(three.read_text().replace('\t\t\t \tmaterial = getMaterial( data.material );','\t\t\t\tmaterial = getMaterial( data.material );'))
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ШАЛКЕР — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=shulker-r6"').replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Живой капкан\' : \'B — Гравитационный пульсар\') + ` · ${m.cubes} кубов`;')
s=s.replace('controls.maxPolarAngle = Math.PI * 0.55;', 'controls.maxPolarAngle = Math.PI * 0.98;').replace('сетка 20 fps','ключи 24/с').replace('габарит В×Ш×Г','примерный габарит В×Ш×Г')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=shulker-r6`').replace('${name}.geo.json`','${name}.geo.json?v=shulker-r6`').replace('${name}.png`','${name}.png?v=shulker-r6`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=shulker-r6`').replace("fetch('./models.json')","fetch('./models.json?v=shulker-r6')")
js.write_text(s)
(P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=viewer/"><title>Заражённый шалкер</title><a href="viewer/">Открыть песочницу</a></html>\n')
