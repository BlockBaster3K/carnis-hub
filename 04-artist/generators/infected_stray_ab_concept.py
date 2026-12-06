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
    if part=='head': return 0.0
    if variant=='a':
        # Длинные рваные сухожильные полосы связывают грудь и клинки.
        center=.17+.43*y+.065*math.sin(y*13+(0 if f in ('north','south') else 1))
        main=max(0,1-abs(x-center)/.26)
        branch=max(0,1-abs(x-(.83-.56*y+.05*math.sin(y*17)))/.10)
        return min(1,(main*.93+branch*.45)*(1 if part in ('body','rightArm','leftArm') else .65))
    # Две камеры и расходящиеся от них прожилки: B не отражение A.
    p1=math.hypot((x-.68)*1.15,(y-.24)*1.5)
    p2=math.hypot((x-.28)*1.5,(y-.69)*2.0)
    nodes=max(max(0,1-p1/.42), max(0,1-p2/.31))
    seam=max(0,1-abs(x-(.53+.12*math.sin(y*8)))/.10)*.55
    strength=1 if part in ('body','leftArm') else .62
    return min(1,(nodes*.92+seam)*strength)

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
 # Обе роли используют подлежащую костную анатомию и плоские текстурные оболочки.
 if var=='a':
    # Плоть-фиксаторы на обоих предплечьях и два разновеликих обледенелых лезвия.
    for limb,x in [('rightArm',-6),('leftArm',4)]:
      for i in range(4):
        parts.append(addbone(bones,f'{limb}_binding_{i}',limb,[x-.05,14.0+i*1.9,-1.62-i*.02],[1.85,.7,.82],'flesh',[0,0,(-1)**i*4]))
      # Лезвие закреплено от запястья вверх вдоль руки; узкая заострённая нижняя кромка.
      parts.append(addbone(bones,f'{limb}_blade_root',limb,[x+.25,13.2,-2.3],[1.25,5.7,1.35],'bone'))
      parts.append(addbone(bones,f'{limb}_blade_edge',limb,[x+.42,9.7,-2.15],[.9,3.9,1.02],'icebone'))
      parts.append(addbone(bones,f'{limb}_blade_tip',limb,[x+.61,8.1,-2.0],[.5,1.8,.7],'bone'))
      for i in range(3):
        parts.append(addbone(bones,f'{limb}_frost_tooth_{i}',limb,[x+1.21,11.1+i*2,-2.02-i*.03],[.55,.68,.64],'icebone',[0,0,-12]))
    # Корпус: кости и рубцы держат заражение, не превращая скелет в целую мясную тушу.
    for i in range(10):
      parts.append(addbone(bones,f'chest_sinew_{i:02}','body',[round(-2.6+i*.43,2),round(13.7+i*.83,2),-2.66-i*.012],[1.12,.65,.69],'flesh',[0,0,7]))
    for i in range(7):
      parts.append(addbone(bones,f'spine_root_{i:02}','body',[round(-1.15+i*.2,2),round(14.2+i*1.17,2),1.83+i*.02],[1.05,.8,.77],'flesh',[0,0,-4]))
    for i in range(6):
      parts.append(addbone(bones,f'torn_back_{i:02}','body',[-3.4+i*1.05,11.46-(i%3)*.43,2.13+i*.01],[.69,2.7+(i%3)*.3,.28],'cloth_frost',[0,0,(i%3-1)*3]))
    for i in range(3):
      parts.append(addbone(bones,'synapse_'+str(i),'body',[-1.9+i*.92,16.8+i*2,-2.92-i*.02],[.55,.55,.58],'cyan'))
 else:
    # Вариант B: утолщённый стрелковый узел и закреплённая на руке костяная баллиста.
    for i in range(12):
      y=16.3+(i//4)*1.03+(i%4)*.013; x=-3.0+(i%4)*1.17
      parts.append(addbone(bones,f'ballista_chest_{i:02}','body',[round(x,2),round(y,2),-2.72-(i%4)*.04],[1.23,1.0,.83],'flesh',[0,0,(i%3-1)*4]))
    for i in range(8):
      parts.append(addbone(bones,f'back_rib_{i:02}','body',[-2.4+i*.53,17.1+(i%2)*.4,1.85+i*.02],[.61,3.2,.95],'flesh',[0,0,(i%3-1)*3]))
    for i in range(4):
      parts.append(addbone(bones,f'launcher_anchor_{i}','leftArm',[4.10,13.4+i*1.55,-2.07-i*.02],[1.7,.87,1.18],'flesh'))
    # Ложе, дуга из ступенчатых рёбер и напряжённая тетива. Габарит ясно отличается от клинков A.
    parts.append(addbone(bones,'ballista_stock','leftArm',[4.5,16.9,-5.15],[1.0,1.0,4.1],'bone'))
    parts.append(addbone(bones,'ballista_socket','leftArm',[4.08,16.55,-3.30],[1.8,1.6,1.65],'flesh'))
    for side in (-1,1):
      for j in range(5):
        x=5.0 + side*(.9+j*.92)
        if side<0: x-=1.05
        parts.append(addbone(bones,f'bow_rib_{side}_{j}','leftArm',[round(x,3),round(17.0+j*.16,3),round(-3.42+j*.18-(.9 if side==-1 and j==4 else 0),3)],[1.08,.62,.72],'bone',[0,0,side*(2+j*3)]))
      # От концов дуги к ложу: тонкая живая тетива.
      for j in range(5):
        x=5.0+side*(.45+j*.91)
        if side<0: x-=.98
        parts.append(addbone(bones,f'bow_tendon_{side}_{j}','leftArm',[round(x,3),round(17.45+j*.105,3),round(-4.34+j*.18,3)],[1.02,.18,.20],'sinew',[0,0,side*(3+j)]))
    # Хрупкая костяная стрела и стабилизаторы, тело связано с ложем.
    parts.append(addbone(bones,'frost_arrow_shaft','leftArm',[4.79,17.25,-7.2],[.42,.42,4.2],'icebone'))
    parts.append(addbone(bones,'frost_arrow_head','leftArm',[4.58,17.04,-7.75],[.84,.84,.85],'bone'))
    parts.append(addbone(bones,'frost_arrow_tip','leftArm',[4.78,17.24,-8.2],[.44,.44,.5],'icebone'))
    for i in range(8):
      parts.append(addbone(bones,f'long_back_rag_{i:02}','body',[-3.4+i*.9,9.9-(i%3)*.43,2.13+i*.015],[.75,4.8+(i%3)*.3,.3],'cloth_frost',[0,0,(i%3-1)*3]))
    # Колчан по спине, фрагменты стрел над плечом — не на лице.
    parts.append(addbone(bones,'quiver_root','body',[1.45,16.0,1.83],[2.1,7.7,1.45],'flesh'))
    for i in range(4):
      parts.append(addbone(bones,f'quiver_arrow_{i}','body',[1.55+i*.47,22.1-i*.13,2.27+i*.035],[.32,3.6,.32],'bone',[0,0,(i-2)*4]))
    for i in range(3):
      parts.append(addbone(bones,'synapse_'+str(i),'body',[-2.0+i*.75,18.0+(i%2)*1.1,-2.97-i*.02],[.52,.52,.58],'cyan'))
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
        elif mat=='bone':
          tone=.72+.12*math.sin(v*12+u*4)+.06*F.fbm(u*6,v*6,i)
          rgb=tuple(int(c) for c in F.ramp_color('bone',tone))
        elif mat=='icebone':
          # Холодная костная кромка, не циановая нервная палитра.
          t=.70+.14*math.sin(v*10+u*5); bone=F.ramp_color('bone',t)
          rgb=(int(bone[0]*.76),int(bone[1]*.85),int(bone[2]*.90))
        elif mat=='sinew': rgb=flesh(u,v,i%13)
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
 for angle,label in [(180,'hero'),(35,'back')]:
    im=gr.render_model(bb,cc,tex,glow,yaw_deg=angle,canvas=560,px_per_unit=12,gecko=True,edges=False)
    im.convert('RGB').save(P/'previews'/f'{name}_{label}.png')
 shutil.copy2(P/'previews'/f'{name}_hero.png',P/'previews'/f'{name}_dashboard.png')
 (P/'animations'/f'{name}.animation.json').write_text('{"format_version":"1.8.0","animations":{}}\n')
 print(name,'cubes',len(cc),'bones',len(bb),'UV',len(rects),'overlap 0; repainted pixels',changed,'overlay pixels',decalpx)
 return {'name':name,'cubes':len(cc),'bones':len(bb),'atlas':[S,S],'size':[1.8,2.15,1.5],'center':[0,16,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[]}

manifest=[make('a'),make('b')]
(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
# Превью остаётся автономным; общий вьюер взят из проекта и использует собственный кеш-ключ.
for n in ('three.module.js','OrbitControls.js','entity.js'): shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ЗИМОГОР — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Ретекстура + слои заражения · статические модели').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=stray-r3"')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Ледяной костолом\' : \'B — Хладогенный снайпер\') + ` · ${m.cubes} кубов`;')
s=s.replace('${name}.geo.json`','${name}.geo.json?v=stray-r3`').replace('${name}.png`','${name}.png?v=stray-r3`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=stray-r3`').replace("fetch('./models.json')","fetch('./models.json?v=stray-r3')")
js.write_text(s)
