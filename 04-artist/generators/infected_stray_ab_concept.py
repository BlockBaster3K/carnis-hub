#!/usr/bin/env python3
"""Зимогор A/B: исходная ваниль, авторская ретекстура, 2D-слой и объёмные детали."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Stray_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
for d in ('models','textures','previews','viewer','animations'): (P/d).mkdir(parents=True,exist_ok=True)
base=json.loads((P/'reference/legacy_infected_stray.geo.json').read_text())['minecraft:geometry'][0]
basebones=[b for b in base['bones'] if b['name'] in ('body','head','rightArm','leftArm','rightLeg','leftLeg')]
faces=('up','down','east','west','north','south')
S=256

def addbone(bones,name,parent,o,s,material,rot=None):
    b={'name':name,'parent':parent,'pivot':[round(o[i]+s[i]/2,3) for i in range(3)],'cubes':[{'origin':o,'size':s}]}
    if rot: b['rotation']=rot
    bones.append(b); return (b['cubes'][0], material, None, name)

def signal(part, x, y, f, variant):
    # Непрерывная асимметричная жила с ответвлениями; обе стороны конечностей обрабатываются независимо.
    direction=1 if variant=='a' else -1
    if part=='head': return 0.0
    u=x if direction==1 else 1-x
    center=.19 + .36*y + .075*math.sin(y*11+(0 if f in ('north','south') else 1))
    d=abs(u-center)
    main=max(0, 1-d/.28)
    branch=max(0,1-abs(u-(.82-.50*y+.05*math.sin(y*17)))/.12)
    if part=='body': return min(1,main*.95+branch*.40)
    if (part in ('rightArm','leftLeg')) == (variant=='a'): return min(1,main*.82+branch*.35)
    return min(1,main*.55+branch*.20)

def flesh(u,v,seed):
    t=.41+.14*math.sin(u*11+v*2+seed)+.08*math.sin(v*19+math.sin(u*7))+.07*F.fbm(u*7,v*7,seed)
    if abs(math.sin(u*24+math.sin(v*8)*1.6))>.965: t-=.14
    return tuple(int(max(0,min(255,c))) for c in F.ramp_color('flesh',t))

def make(var):
 name='infected_stray_'+var; rng=random.Random(394 if var=='a' else 588)
 bones=json.loads(json.dumps(basebones)); parts=[]
 for bi,b in enumerate(bones):
    c=b['cubes'][0]; c.pop('mirror',None); source=gr._cube_uv(c,c['size']); c.pop('uv',None)
    parts.append((c,'base',source,b['name']))
    # 0.25 model units = стандартное расширение наружного скин-слоя, не целый блоковый пиксель.
    shell={'origin':c['origin'][:],'size':c['size'][:],'inflate':0.25};b['cubes'].append(shell)
    parts.append((shell,'cloth',source,b['name']))
    if b['name']!='head':
      # Дополнительная двумерная прозрачная оболочка над одеждой на 0.25 ед.
      decal={'origin':c['origin'][:],'size':c['size'][:],'inflate':round(0.50 + bi*0.001, 3)};b['cubes'].append(decal)
      parts.append((decal,'decal',None,b['name']))
 # Плотные органические острова соединены с телом, а не заменяют кости. Лицо не затрагивается.
 side=1 if var=='a' else -1
 for i in range(9):
    # поперечные сухожильные ребра, привязанные к передней стороне корпуса
    y=13.4+i*.98; x=side*(.65+.21*i); x=x if side==1 else x-1.4
    parts.append(addbone(bones,f'front_sinew_{i:02}','body',[round(x,2),round(y,2),-2.72],[1.35,.60,.72],'flesh',[0,0,side*(5+(i%3)*2)]))
 for i in range(7):
    x=side*(1.0+i*.25);x=x if side==1 else x-1.3
    parts.append(addbone(bones,f'back_sinew_{i:02}','body',[round(x,2),round(13.5+i*1.2,2),1.80],[1.3,.85,.9],'flesh',[0,0,side*5]))
 for limb in ('rightArm','leftArm','rightLeg','leftLeg'):
    b=next(z for z in bones if z['name']==limb);o=b['cubes'][0]['origin'];
    if (limb in ('rightArm','leftLeg')) != (var=='a'): continue
    for i in range(5):
      parts.append(addbone(bones,f'{limb}_root_{i}',limb,[o[0]-.1,o[1]+1.1+i*2.0,o[2]-.65],[1.0,1.15,.75],'flesh',[0,0,(i%3-1)*6]))
 # Компактные синапсы вросли в ткань: отдельные UV, эмиссив только на передней грани.
 for i,y in enumerate((16.5,20.2,22.0)):
    x=side*(.9+(y-16.5)*.22);x=x if side>0 else x-.65
    parts.append(addbone(bones,'synapse_'+str(i),'body',[x,y,-2.89],[.65,.65,.65],'cyan'))
 # Два разных силуэта: разорванный край плаща на спине и плоть в области плеча.
 for i in range(6 if var=='a' else 10):
    x=-3.5+i*(1.1 if var=='a' else .72); y=11.47-(i%3)*.43-(1.1 if var=='b' else 0)
    parts.append(addbone(bones,'torn_back_%02d'%i,'body',[round(x,2),round(y,2),2.13],[.72,2.8+(i%3)*.35,.28],'cloth_frost',[0,0,(i%3-1)*3]))
 for i in range(6 if var=='a' else 10):
    x=(2.4+i*.35) if var=='a' else (-4.53+i*.32)
    parts.append(addbone(bones,'shoulder_%02d'%i,'body',[round(x,2),round(21.9+(i%3)*.28,2),round(-2.88-i*.035,3)],[.85,.72,1.7],'flesh',[0,0,side*8]))
 # Все UV-грани получают свой остров на 256², 2 текселя/единица.
 rects=[]
 for i,(c,mat,src,part) in enumerate(parts):
    for f,(w,h) in gr.face_sizes(c['size']).items(): rects.append(((i,f),max(1,math.ceil(w*2)),max(1,math.ceil(h*2))))
 packed,area,overflow=gr.pack_uv(rects,tex_w=S,tex_h=S,pad=1)
 assert not overflow and gr.uv_overlap(packed)==0
 tex=Image.new('RGBA',(S,S)); glow=Image.new('RGBA',(S,S)); vanilla=Image.open(P/'reference/stray.png').convert('RGBA'); garment=Image.open(P/'reference/stray_overlay.png').convert('RGBA')
 changed=0;decalpx=0
 for i,(c,mat,src,part) in enumerate(parts):
    mapping={}
    for f in faces:
      x0,y0,w,h=packed[(i,f)];mapping[f]={'uv':[x0,y0],'uv_size':[w,h]}
      for iy in range(h):
       for ix in range(w):
        u=(ix+.5)/w;v=(iy+.5)/h; mask=signal(part,u,v,f,var)
        if mat in ('base','cloth'):
          su,sv,sw,sh=src[f]; image=vanilla if mat=='base' else garment
          px=image.getpixel((min(63,int(su+u*sw)),min(31,int(sv+v*sh))))
          if px[3]==0: continue
          # Ретекстура сохраняет первичный узор и добавляет построчный переход к плоти.
          blend=max(0,min(.78,(mask-.25)*1.3))*(.58 if mat=='base' else .80)
          org=flesh(u,v,i%13); rgb=tuple(round(px[k]*(1-blend)+org[k]*blend) for k in range(3))
          if blend>.05: changed+=1
        elif mat=='decal':
          # Рваные края; оболочка автономна и прозрачна в остальной области.
          noise=F.fbm(u*11,v*12, i+5)
          if mask < .39 + .17*(noise-.5): continue
          rgb=flesh(u,v,i%13); decalpx+=1
        elif mat=='flesh': rgb=flesh(u,v,i%13)
        elif mat=='cyan': rgb=(0,255,255)
        else:
          q=math.sin(v*22+u*5)*6+rng.randrange(-7,8);rgb=(int(69+q),int(99+q),int(102+q))
        tex.putpixel((x0+ix,y0+iy),(*rgb,255))
        if mat=='cyan' and f=='north': glow.putpixel((x0+ix,y0+iy),(0,255,255,255))
    c['uv']=mapping
 assert changed>200 and decalpx>100
 assert set(a for *_,a in tex.getdata()) <= {0,255}
 assert {p[:3] for p in glow.getdata() if p[3]} == {(0,255,255)}
 tex.save(P/'textures'/f'{name}.png');glow.save(P/'textures'/f'{name}_glowmask.png');glow.save(P/'textures'/f'{name}_e.png')
 data={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':S,'texture_height':S,'visible_bounds_width':3,'visible_bounds_height':3.5,'visible_bounds_offset':[0,1.4,0]},'bones':bones}]}
 gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps(data,indent=2)+'\n')
 bb,cc,_=gr.load_geo(gp)
 for angle,label in [(35,'hero'),(180,'back')]:
    im=gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=560,px_per_unit=12,gecko=True,edges=False)
    im.convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 (P/'animations'/f'{name}.animation.json').write_text('{"format_version":"1.8.0","animations":{}}\n')
 print(name,'cubes',len(cc),'bones',len(bb),'UV',len(rects),'overlap 0; repainted pixels',changed,'overlay pixels',decalpx)
 return {'name':name,'cubes':len(cc),'bones':len(bb),'atlas':[S,S],'size':[1.3,2.15,1.1],'center':[0,16,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[]}

manifest=[make('a'),make('b')]
(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
# Превью остаётся автономным; общий вьюер взят из проекта и использует собственный кеш-ключ.
for n in ('three.module.js','OrbitControls.js','entity.js'): shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ЗИМОГОР — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Ретекстура + слои заражения · статические модели').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=stray-r2"')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('${name}.geo.json`','${name}.geo.json?v=stray-r2`').replace('${name}.png`','${name}.png?v=stray-r2`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=stray-r2`').replace("fetch('./models.json')","fetch('./models.json?v=stray-r2')")
js.write_text(s)
