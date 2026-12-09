#!/usr/bin/env python3
"""Заражённая вредина A/B: ванильные перепонки и авторские органы."""
import json,math,shutil,sys
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[2];P=R/'04-artist/deliverables/Infected_Vex_AB_WIP';sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','animations','previews','viewer'):(P/d).mkdir(parents=True,exist_ok=True)
S=256;faces=('up','down','east','west','north','south');vanilla=Image.open(P/'reference/vex.png').convert('RGBA')
def surface(f,u,v):return {'north':(1-u,1-v,0),'south':(u,1-v,1),'east':(1,1-v,u),'west':(0,1-v,1-u),'up':(u,1,v),'down':(u,0,1-v)}[f]
def pt(c,f,u,v):return tuple(c['origin'][k]+q*c['size'][k] for k,q in enumerate(surface(f,u,v)))
def meat(p):
 x,y,z=p;q=max(0,min(1,.5+(F.fbm(x*.65+z*.3,y*.65+z*.2,2.3,3)-.5)*2));return (round(89+62*q),round(12+24*q),round(20+25*q))
def infection(n,f,u,v,var):
 x,y,z=surface(f,u,v)
 if n=='head' and f=='north' and .15<x<.85 and .2<y<.8:return 0
 if n=='head':cx,cy,cz,rx,ry,rz=(.86,.8,.45,.4,.5,.8) if var=='a' else (.14,.7,.7,.4,.5,.8)
 elif n=='body' or n=='tunic':cx,cy,cz,rx,ry,rz=(.8,.38,.55,.7,.65,.9) if var=='a' else (.24,.55,.56,.7,.7,.9)
 else:cx,cy,cz,rx,ry,rz=(.5,.24,.55,.9,.55,.9) if (n=='right_arm')==(var=='a') else (.25,.8,.6,.6,.3,.8)
 d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2);return max(0,min(1,(1.15+.06*math.sin(x*13+y*17+z*11)-d)/.35))

def make(var):
 name='infected_vex_'+var;bones=[{'name':'death_root','pivot':[0,10,0]},{'name':'root','parent':'death_root','pivot':[0,10,0]}];parts=[];sources={}
 def add(n,parent,o,size,mat='flesh',rot=None,pivot=None,inflate=0,src=None):
  c={'origin':o[:],'size':size[:]};b={'name':n,'parent':parent,'pivot':pivot or [o[i]+size[i]/2 for i in range(3)],'cubes':[c]}
  if rot:b['rotation']=rot
  if inflate:c['inflate']=inflate
  bones.append(b);parts.append((c,mat,src,n));return c
 add('body','root',[-1.5,7.5,-1],[3,4,2],'skin',pivot=[0,11.5,0],src=gr._cube_uv({'uv':[0,10]},[3,4,2]))
 add('tunic','body',[-1.5,5.5,-1],[3,5,2],'skin',pivot=[0,11.5,0],inflate=-.2,src=gr._cube_uv({'uv':[0,16]},[3,5,2]))
 add('head','root',[-2.5,11.5,-2.5],[5,5,5],'skin',pivot=[0,11.5,0],src=gr._cube_uv({'uv':[0,0]},[5,5,5]))
 add('right_arm','body',[-3,7.75,-1],[2,4,2],'skin',pivot=[-1.75,11.25,0],inflate=-.1,src=gr._cube_uv({'uv':[23,0]},[2,4,2]))
 add('left_arm','body',[1,7.75,-1],[2,4,2],'skin',pivot=[1.75,11.25,0],inflate=-.1,src=gr._cube_uv({'uv':[23,6]},[2,4,2]))
 # VexModel — нулевая толщина; здесь 0,1 для двусторонней геометрии,
 # одинаковая альфа и рисунок обеих больших граней.
 for side,sign in [('left',1),('right',-1)]:
  add(side+'_wing','body',[sign*.5-(.1 if sign<0 else 0),5.5,1],[.1,5,8],'wing',rot=[27,sign*63,-sign*27],pivot=[sign*.5,10.5,1])
 for n in ['body','head','right_arm','left_arm']:
  b=next(b for b in bones if b['name']==n);c=b['cubes'][0];shell={'origin':c['origin'][:],'size':c['size'][:],'inflate':({'body':.25,'head':.28,'right_arm':.31,'left_arm':.37}[n])};b['cubes'].append(shell);parts.append((shell,'decal',None,n))
 if var=='a':
  # Выросшая прямо из предплечья рапира и контрклинок на спине.
  add('lance_socket','right_arm',[-3.1,7.4,-1.45],[2,2,2],rot=[0,0,6])
  add('lance_cuff','right_arm',[-3.3,6.8,-1.5],[2,1,2],mat='bone',rot=[0,0,6])
  add('lance_root','right_arm',[-2.85,4.2,-.65],[1,4,1],mat='bone',rot=[0,0,5])
  add('lance_blade','lance_root',[-2.65,.4,-.55],[1,5,1],mat='bone',rot=[0,0,3])
  add('lance_tip','lance_root',[-2.5,-1.1,-.5],[1,2,1],mat='bone')
  add('right_shoulder','body',[-2.8,10.1,.3],[2,2,2])
  add('back_ridge','body',[-1.3,9,1.1],[2,2,2])
  add('ridge_needle','body',[-1.0,10.4,2],[1,3,1],mat='bone',rot=[16,0,0])
  add('core_node','body',[-1.2,10.5,1.22],[2,1,2],mat='cyan')
  add('tunic_torn','tunic',[-1.4,4.7,.1],[2,2,1])
 else:
  # Нервный узел с каналом к удавке; концы крюка на той же руке.
  add('neuro_root','body',[.1,8.6,.65],[2,3,2])
  add('neuro_node','neuro_root',[.45,10.9,1.0],[2,1,2],mat='cyan')
  add('neuro_rib','body',[1.0,9,1.8],[1,3,1],mat='bone',rot=[0,0,-12])
  add('siphon_cuff','left_arm',[.95,7.2,-1.3],[2,2,2])
  add('noose_stem','left_arm',[1.2,4.9,-.7],[1,3,1])
  add('noose_palm','noose_stem',[1.1,3.8,-.55],[2,2,1])
  add('noose_hook_outer','noose_stem',[2.7,2.1,-.8],[1,3,1],mat='bone',rot=[0,0,-18])
  add('noose_hook_inner','noose_stem',[.4,2.2,-.8],[1,3,1],mat='bone',rot=[0,0,18])
  add('noose_clasp','noose_stem',[.8,1.9,-.65],[2,1,1],mat='bone')
  add('tunic_gland','tunic',[-1.2,4.8,.2],[2,2,2])
 # translate all parts above ground without altering local joints
 world=gr.bone_world_matrices(bones,gecko=True);lowest=0
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[x-inf for x in c['origin']];sz=[x+2*inf for x in c['size']]
   for fc in gr.cube_corners(lo,sz).values():
    for p in fc:lowest=min(lowest,float((world[b['name']]@gr.np.array([*p,1]))[1]))
 if lowest<0:
  for b in bones:
   b['pivot'][1]-=lowest
   for c in b.get('cubes',[]):c['origin'][1]-=lowest
 rects=[]
 for i,(c,m,src,n) in enumerate(parts):
  for f,(w,h) in gr.face_sizes(c['size']).items():rects.append(((i,f),max(1,math.ceil(w)),max(1,math.ceil(h))))
 packed,_,overflow=gr.pack_uv(rects,tex_w=S,tex_h=S,pad=2);assert not overflow and not gr.uv_overlap(packed)
 tex=Image.new('RGBA',(S,S));mask=Image.new('RGBA',(S,S));glow=Image.new('RGBA',(S,S))
 for i,(c,m,src,n) in enumerate(parts):
  c['uv']={}
  for f in faces:
   x,y,w,h=packed[i,f];c['uv'][f]={'uv':[x,y],'uv_size':[w,h]}
   for j in range(h):
    for k in range(w):
     u=(k+.5)/w;v=(j+.5)/h;p=pt(c,f,u,v)
     if m=='wing':
      # Плоская ванильная грань 8×5; обе стороны читают одну маску.
      if f not in ('east','west'):continue
      uu=(1-u if (f=='west') else u);uu=1-uu if n=='left_wing' else uu
      col=vanilla.getpixel((min(31,16+int(8*uu)),min(31,22+int(5*v))))
      if not col[3]:continue
      t=meat(p);sig=.4 if ((uu>.55 and v>.52) if var=='a' else (uu<.4 and v>.6)) else 0
      rgb=tuple(round(col[q]*(1-sig)+t[q]*sig) for q in range(3))
     elif m in ('skin','decal'):
      source=src if src else next(src0 for c0,m0,src0,n0 in parts if n0==n and m0=='skin');sx,sy,sw,sh=source[f];fu=(1-u if f in ('east','west') else u);col=vanilla.getpixel((min(31,int(sx+fu*sw)),min(31,int(sy+v*sh))))
      if not col[3]:continue
      sig=infection(n,f,u,v,var)
      if m=='decal' and sig<.5:continue
      rgb=tuple(round(col[q]*(1-min(1,sig/.5))+meat(p)[q]*min(1,sig/.5)) for q in range(3))
      if m=='decal':mask.putpixel((x+k,y+j),(255,255,255,255))
     elif m=='bone':
      q=F.fbm(p[0]*.7+p[2]*.3,p[1]*.7+p[2]*.2,1.3,3);rgb=(round(184+25*q),round(184+24*q),round(178+23*q))
     else:
      rgb=meat(p)
      if m=='cyan' and f=='up' and k==w//2:
       rgb=(0,255,255);glow.putpixel((x+k,y+j),(*rgb,255))
     tex.putpixel((x+k,y+j),(*rgb,255))
 for n in ('body','head','right_arm','left_arm'):
  base,dec=next(b for b in bones if b['name']==n)['cubes'];masks={}
  for f in faces:
   x,y=dec['uv'][f]['uv'];w,h=dec['uv'][f]['uv_size'];masks[f]=gr.np.asarray(mask.getchannel('A').crop((x,y,x+w,y+h)))>0
  shrunk=erode_faces(masks)
  for f in faces:
   x,y=dec['uv'][f]['uv'];w,h=dec['uv'][f]['uv_size']
   for j in range(h):
    for k in range(w):
     if masks[f][j,k] and not shrunk[f][j,k]:tex.putpixel((x+k,y+j),(0,0,0,0))
 for path,im in [('textures/'+name+'.png',tex),('textures/'+name+'_e.png',glow),('textures/'+name+'_glowmask.png',glow),('previews/'+name+'_base_infection_mask.png',mask)]:im.save(P/path)
 gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps({'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':S,'texture_height':S,'visible_bounds_width':4,'visible_bounds_height':4,'visible_bounds_offset':[0,1,0]},'bones':bones}]},indent=2)+'\n')
 def makeclip(key,length,loop,fn):
  tracks={};steps=max(1,round(length*48))
  for i in range(steps+1):
   t=length*i/steps
   for bn,channels in fn(i/steps).items():
    for ch,vec in channels.items():tracks.setdefault(bn,{}).setdefault(ch,{})[f'{t:.5f}']=[round(q,3) for q in vec]
  if loop:
   for channels in tracks.values():
    for vals in channels.values():vals[list(vals)[-1]]=list(vals.values())[0][:]
  return {'loop':loop,'animation_length':length,'bones':tracks}
 def fly(p):
  c=math.cos(4*math.pi*p);a=5.73*math.cos(2*math.pi*p)
  return {'left_wing':{'rotation':[0,16.2*c,0]},'right_wing':{'rotation':[0,-16.2*c,0]},'right_arm':{'rotation':[0,0,36+a]},'left_arm':{'rotation':[0,0,-36-a]},'body':{'rotation':[9,0,0]}}
 def strike(p):
  k=math.sin(math.pi*p)**1.5
  if var=='a':return {'right_arm':{'rotation':[-110*k,15*k,-27*k]},'body':{'rotation':[16*k,0,0]},'left_wing':{'rotation':[0,-10*k,0]},'right_wing':{'rotation':[0,10*k,0]}}
  return {'left_arm':{'rotation':[-75*k,-15*k,25*k]},'noose_stem':{'rotation':[0,0,10*k]},'body':{'rotation':[12*k,0,0]}}
 def hurt(p):return {'body':{'rotation':[10*math.sin(math.pi*p),0,0]}}
 world=gr.bone_world_matrices(bones,gecko=True);pts=[]
 for b in bones:
  for c in b.get('cubes',[]):
   inf=c.get('inflate',0);lo=[q-inf for q in c['origin']];sz=[q+2*inf for q in c['size']]
   for face in gr.cube_corners(lo,sz).values():
    for q in face:pts.append((world[b['name']]@gr.np.array([*q,1]))[:3])
 pivot=gr.np.array(bones[0]['pivot'])
 def death(p):
  angle=90*math.sqrt(p);rot=gr._gecko_R([0,0,angle]);low=min((rot@(q-pivot)+pivot)[1] for q in pts);return {'death_root':{'rotation':[0,0,angle],'position':[0,-low if low<0 else -low*p*p*(3-2*p),0]}}
 data={}
 for key,length,loop,fn in [('idle',.7854,True,fly),('fly',.7854,True,fly),('thrust' if var=='a' else 'snare',1,False,strike),('hurt',.5,False,hurt),('death',.75,False,death)]:data[f'animation.{name}.{key}']=makeclip(key,length,loop,fn)
 (P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':data},indent=2)+'\n')
 bb,cc,_=gr.load_geo(gp)
 for angle,label in ((180,'hero'),(35,'back'),(90,'side')):gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=700,px_per_unit=16,gecko=True,edges=False).convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 print(name,len(bones),len(cc),'UV',len(rects),'overlap 0')
 return {'name':name,'cubes':len(cc),'bones':len(bones),'atlas':[S,S],'size':[1.4,1.8,1.4],'center':[0,12,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v['loop']} for k,v in data.items()]}
manifest=[make('a'),make('b')];(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for f in ('three.module.js','OrbitControls.js','entity.js'):shutil.copy2(R/'04-artist/viewer'/f,P/'viewer'/f)
three=P/'viewer/three.module.js';three.write_text(three.read_text().replace('\t\t\t \tmaterial = getMaterial( data.material );','\t\t\t\tmaterial = getMaterial( data.material );'))
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННАЯ ВРЕДИНА — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Две вариации · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=vex-r3"').replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.','Только опция песочницы; в ассетах угасание не задано.').replace('    · <a href="./index.html">Нексус (старая витрина)</a>','')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'").replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Фантомная игла\' : \'B — Нейро-удавка\') + ` · ${m.cubes} кубов`;')
s=s.replace('controls.maxPolarAngle = Math.PI * 0.55;', 'controls.maxPolarAngle = Math.PI * 0.98;').replace('сетка 20 fps','ключи 48/с').replace('габарит В×Ш×Г','примерный габарит В×Ш×Г').replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);','const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=vex-r3`').replace('${name}.geo.json`','${name}.geo.json?v=vex-r3`').replace('${name}.png`','${name}.png?v=vex-r3`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=vex-r3`').replace("fetch('./models.json')","fetch('./models.json?v=vex-r3')");js.write_text(s)
(P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=viewer/"><title>Заражённая вредина</title><a href="viewer/">Открыть песочницу</a></html>\n')
