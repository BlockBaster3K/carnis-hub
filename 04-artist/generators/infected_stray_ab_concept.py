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

def surface_point(f, u, v):
    """Bedrock face UV -> нормализованная трёхмерная поверхность куба."""
    return {'north':(1-u,1-v,0), 'south':(u,1-v,1),
            'east':(1,1-v,u), 'west':(0,1-v,1-u),
            'up':(u,1,v), 'down':(u,0,1-v)}[f]


def surface_flesh(point, variant):
    """Непрерывная 3D-фактура: рядом с ребром обе грани пробуют одно поле."""
    x,y,z=point; phase=.37 if variant=='a' else 2.26
    t=.49+.085*math.sin(16*x+9*y+5*z+phase)+.055*math.sin(11*x-17*y+8*z)+.035*math.cos(27*z+6*x)
    t-=.07*max(0,math.sin(21*x+11*y-13*z+phase))**12
    return tuple(int(max(0,min(255,c))) for c in F.ramp_color('flesh',t))

def signal(part, x, y, f, variant):
    # Непрерывная асимметричная жила с ответвлениями; обе стороны конечностей обрабатываются независимо.
    # Каждая конечность имеет самостоятельные центры, направление, фазу и масштаб.
    if part=='head':
        # Непрерывная рана оборачивает настоящий угол головы через соседние грани.
        # x/y/z — нормализованные координаты поверхности, как в geo_render.cube_corners.
        px,py,pz=surface_point(f,x,y)
        cx=1 if variant=='a' else 0
        if variant=='a':
            radius=math.sqrt(((px-cx)/.59)**2+((py-1)/.67)**2+(pz/.65)**2)
        else:
            # B: более вертикальная вытянутая рана с отдельным нижним ответвлением.
            radius=math.sqrt(((px-cx)/.43)**2+((py-.91)/.85)**2+(pz/.50)**2)
        # Сплошное ядро в углу, затем широкая неровная кайма.
        rag=.07*math.sin(px*23+py*13+pz*17)
        return max(0,min(1,(1.30-radius+rag)/.34))
    px,py,pz=surface_point(f,x,y)
    # Одни и те же 3D-координаты на всех гранях — рана и вены переходят через рёбра.
    u=1-px; v=1-py
    if part != 'body':
        spec={
          'rightArm':(.20,.26,.16,.27, .8, 1.0),
          'leftArm': (.73,.51,.34,.63,2.6,-1.0),
          'rightLeg':(.42,.70,.77,.22,4.2, 1.0),
          'leftLeg': (.79,.24,.25,.78,5.9,-1.0),
        }[part]
        a,b,c,d,phase,sgn=spec
        if variant=='b':
            a=(a+.19)%1.; b=(b+.17)%1.; c=(c+.31)%1.; d=(d+.08)%1.;phase+=1.1
        node1=max(0,1-math.sqrt(((u-a)*1.05)**2+((v-b)*1.8)**2+(pz*.8)**2)/.50)
        node2=max(0,1-math.sqrt(((u-c)*1.35)**2+((v-d)*1.4)**2+((1-pz)*.8)**2)/.40)
        path=a+sgn*.19*(v-b)+.045*math.sin(v*12+phase)
        vein=max(0,1-abs(u-path)/.13)*max(0,1-abs(v-b)/.55)*max(0,1-pz/.62)
        return min(1,node1*.95+node2*.75+vein*.50)
    if variant=='a':
        center=.17+.43*v+.065*math.sin(v*13+pz*.3)
        main=max(0,1-abs(u-center)/.26)
        branch=max(0,1-abs(u-(.83-.56*v+.05*math.sin(v*17)))/.10)
        return min(1,main*.93+branch*.45)
    p1=math.hypot((u-.68)*1.15,(v-.24)*1.5)
    p2=math.hypot((u-.28)*1.5,(v-.69)*2.0)
    nodes=max(max(0,1-p1/.42), max(0,1-p2/.31))
    seam=max(0,1-abs(u-(.53+.12*math.sin(v*8)))/.10)*.55
    return min(1,nodes*.92+seam)

def flesh(u,v,seed):
    t=.41+.14*math.sin(u*11+v*2+seed)+.08*math.sin(v*19+math.sin(u*7))+.07*F.fbm(u*7,v*7,seed)
    if abs(math.sin(u*24+math.sin(v*8)*1.6))>.965: t-=.14
    return tuple(int(max(0,min(255,c))) for c in F.ramp_color('flesh',t))

def injured_face(rgb,u,v,var,layer):
    """Плоское поражённое лицо; разные раны, не зеркальное отражение."""
    if var=='a':
        eye=((u-.22)/.17)**2+((v-(.35+.20*(u-.22)))/.11)**2
        if eye<1: return (29,16,20) if eye<.75 else (85,35,44)
        jaw=.72+.19*(u-.43)+.024*math.sin(u*25)
        if .16<u<.82 and abs(v-jaw)<.050:
            return (184,184,172) if int(u*18)%3!=0 and v<jaw+.015 else (48,21,27)
        if .15<u<.60 and .43<v<.76 and abs(u-(.27+.42*(v-.43)))<.022: return (64,24,33)
    else:
        # Не отражение A: разорванная вертикальная глазница и отдельная костная щербина.
        fissure=abs(u-(.74+.055*math.sin(v*15))) < (.075 if .27<v<.49 else .036)
        if .24<v<.67 and fissure: return (29,17,24)
        if .62<u<.91 and .44<v<.65 and abs(v-(.55-.36*(u-.72)))<.028: return (195,194,181)
        jaw=.75-.12*(u-.48)+.016*math.sin(u*17)
        if .38<u<.84 and abs(v-jaw)<.044:
            return (177,178,168) if int(u*21)%4==0 else (46,19,25)
        if .53<u<.82 and .38<v<.72 and abs(u-(.61+.17*v))<.022: return (90,36,45)
    return rgb

def build_animations(var, bones):
    """Читаемые локомоция и действия в геометрии; работа кодера по триггерам отдельно."""
    names={b['name'] for b in bones}
    result={}
    def build(kind,duration,loop,pose):
        tracks={}
        steps=round(duration*12)
        for i in range(steps+1):
            t=duration*i/steps; ts=f'{t:.4f}'; p=pose(t/duration)
            for name, values in p.items():
                assert name in names, name
                for channel,vec in values.items():
                    tracks.setdefault(name,{}).setdefault(channel,{})[ts]=[round(v,3) for v in vec]
        if loop:
            for channels in tracks.values():
                for keys in channels.values(): keys[list(keys)[-1]]=keys[list(keys)[0]][:]
        result[f'animation.infected_stray_{var}.{kind}']={'loop':loop,'animation_length':duration,'bones':tracks}
    def idle(p):
        a=math.sin(2*math.pi*p)
        return {'body':{'rotation':[1.1*a,0,0]},'head':{'rotation':[-1.4*a,2*a,0]},
                'rightArm':{'rotation':[2*a,0,1*a]},'leftArm':{'rotation':[-2*a,0,-a]}}
    def walk(p):
        a=math.sin(2*math.pi*p);bob=(1-math.cos(4*math.pi*p))*.22
        return {'body':{'position':[0,bob,0],'rotation':[2*a,0,1.3*a]},
                'head':{'rotation':[-1*a,-1.8*a,0]},
                'rightArm':{'rotation':[-28*a,0,0]},'leftArm':{'rotation':[28*a,0,0]},
                'rightLeg':{'rotation':[40*a,0,0]},'leftLeg':{'rotation':[-40*a,0,0]}}
    def interp(p,stages):
        for i in range(len(stages)-1):
            a,va=stages[i];b,vb=stages[i+1]
            if p<=b:
                k=max(0,min(1,(p-a)/(b-a)));k=k*k*(3-2*k)
                return va+(vb-va)*k
        return stages[-1][1]
    def attack(p):
        if var=='a':
            x=interp(p,[(0,0),(.25,48),(.52,-95),(.78,-32),(1,0)])
            y=interp(p,[(0,0),(.25,-26),(.52,16),(.78,6),(1,0)])
            return {'body':{'rotation':[0,y*.25,y*.15]},'rightArm':{'rotation':[x,y,0]},'leftArm':{'rotation':[x*.48,-y*.6,0]},'head':{'rotation':[0,-y*.18,0]}}
        x=interp(p,[(0,0),(.3,-76),(.64,-76),(.73,-88),(.86,-60),(1,0)])
        recoil=interp(p,[(0,0),(.64,0),(.73,7),(.87,-2),(1,0)])
        return {'body':{'rotation':[recoil,0,0]},'leftArm':{'rotation':[x,-12,0]},'rightArm':{'rotation':[x*.75,14,0]},'head':{'rotation':[-recoil*.3,0,0]}}
    def hurt(p):
        x=interp(p,[(0,0),(.25,16),(.55,-7),(1,0)])
        return {'body':{'rotation':[x,0,x*.25]},'head':{'rotation':[-x*.5,0,0]},'rightArm':{'rotation':[x*.9,0,0]},'leftArm':{'rotation':[x*.6,0,0]}}
    # Контакт с полом для единообразного поворота всей модели как жёсткого тела.
    world=gr.bone_world_matrices(bones,gecko=True); vertices=[]
    for bone in bones:
      for cube in bone.get('cubes',[]):
        inf=cube.get('inflate',0); lo=[cube['origin'][j]-inf for j in range(3)]
        size=[cube['size'][j]+2*inf for j in range(3)]
        for points in gr.cube_corners(lo,size).values():
          for point in points:
            p3=world[bone['name']] @ gr.np.array([*point,1.0]);vertices.append(p3[:3])
    def death(p):
        angle=90*math.sqrt(max(0,min(1,p)))
        a=math.radians(angle)
        # GeckoLib rotation Z имеет обратный знак; двигаем корень ровно до пола.
        lowest=min(16-math.sin(a)*q[0]+math.cos(a)*(q[1]-16) for q in vertices)
        return {'death_root':{'rotation':[0,0,angle], 'position':[0,-lowest,0]}}
    build('idle',2.0,True,idle);build('walk',1.0,True,walk)
    build('attack' if var=='a' else 'shoot',1.0,False,attack)
    build('hurt',.5,False,hurt);build('death',.75,False,death)
    return result


def make_weapon():
    """Независимая geo-модель предмета для последующей отдельной проводки кодером."""
    name='frost_spore_ballista'; bones=[{'name':'root','pivot':[0,8,0]}];parts=[]
    def add(n,o,s,m,rot=None):
        # Нормализованный предмет центрирован в окне просмотра.
        o=[round(o[0]-5,3),round(o[1]-9.5,3),round(o[2]+3,3)]
        parts.append(addbone(bones,n,'root',o,s,m,rot))
    add('stock',[4.5,16.9,-5.15],[1.,1.,4.1],'bone')
    add('grip',[4.08,16.55,-3.30],[1.8,1.6,1.65],'flesh')
    for side in (-1,1):
      for j in range(5):
        x=5+side*(.9+j*.92)-(1.05 if side<0 else 0)
        add(f'bow_rib_{side}_{j}',[x,17+j*.16,-3.42+j*.18-(.9 if side==-1 and j==4 else 0)],[1.08,.62,.72],'bone',[0,0,side*(2+j*3)])
      for j in range(5):
        x=5+side*(.45+j*.91)-(.98 if side<0 else 0)
        add(f'bow_tendon_{side}_{j}',[x,17.45+j*.105,-4.34+j*.18],[1.02,.18,.20],'flesh',[0,0,side*(3+j)])
    add('arrow_shaft',[4.79,17.25,-7.2],[.42,.42,4.2],'icebone')
    add('arrow_head',[4.58,17.04,-7.75],[.84,.84,.85],'bone')
    add('arrow_tip',[4.78,17.24,-8.2],[.44,.44,.5],'icebone')
    rects=[((i,f),max(1,math.ceil(w*2)),max(1,math.ceil(h*2))) for i,(c,_,_,_) in enumerate(parts) for f,(w,h) in gr.face_sizes(c['size']).items()]
    packed,_,overflow=gr.pack_uv(rects,tex_w=128,tex_h=128,pad=1)
    assert not overflow and gr.uv_overlap(packed)==0
    tex=Image.new('RGBA',(128,128));
    for i,(c,mat,_,_) in enumerate(parts):
        c['uv']={}
        for f in faces:
          x,y,w,h=packed[i,f]; c['uv'][f]={'uv':[x,y],'uv_size':[w,h]}
          for yy in range(h):
           for xx in range(w):
            u=(xx+.5)/w;v=(yy+.5)/h
            if mat=='flesh': rgb=flesh(u,v,i)
            elif mat=='bone': rgb=tuple(int(q) for q in F.ramp_color('bone',.72+.12*math.sin(v*12+u*4)))
            else:
                q=F.ramp_color('bone',.70+.14*math.sin(v*10+u*5));rgb=(int(q[0]*.76),int(q[1]*.85),int(q[2]*.90))
            tex.putpixel((x+xx,y+yy),(*rgb,255))
    tex.save(P/'textures'/f'{name}.png')
    data={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':128,'texture_height':128,'visible_bounds_width':2,'visible_bounds_height':2,'visible_bounds_offset':[0,.5,0]},'bones':bones}]}
    gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps(data,indent=2)+'\n')
    bb,cc,_=gr.load_geo(gp);im=gr.render_model(bb,cc,tex,yaw_deg=180,canvas=560,px_per_unit=22,gecko=True,edges=False);im.convert('RGB').save(P/'previews'/f'{name}_dashboard.png')
    (P/'animations'/f'{name}.animation.json').write_text('{"format_version":"1.8.0","animations":{}}\n')
    print(name,'cubes',len(cc),'UV',len(rects),'overlap 0')
    return {'name':name,'cubes':len(cc),'bones':len(bb),'atlas':[128,128],'size':[1.2,1,1.1],'center':[0,8,0],'box_uv':False,'glow':False,'glow_color':'#00FFFF','glow_px':0,'glow_colors':[],'clips':[]}


def make(var):
 name='infected_stray_'+var; rng=random.Random(394 if var=='a' else 588)
 bones=json.loads(json.dumps(basebones)); parts=[]
 for bi,b in enumerate(bones):
    c=b['cubes'][0]; c.pop('mirror',None); source=gr._cube_uv(c,c['size']); c.pop('uv',None)
    parts.append((c,'base',source,b['name']))
    # 0.25 model units = стандартное расширение наружного скин-слоя, не целый блоковый пиксель.
    shell={'origin':c['origin'][:],'size':c['size'][:],'inflate':0.25};b['cubes'].append(shell)
    parts.append((shell,'cloth',source,b['name']))
    # Дополнительная двумерная прозрачная оболочка, включая голову.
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
    # Вариант B: стрелковый узел и колчан; баллиста — отдельный предмет.
    for i in range(12):
      y=16.3+(i//4)*1.03+(i%4)*.013; x=-3.0+(i%4)*1.17
      parts.append(addbone(bones,f'ballista_chest_{i:02}','body',[round(x,2),round(y,2),-2.72-(i%4)*.04],[1.23,1.0,.83],'flesh',[0,0,(i%3-1)*4]))
    for i in range(8):
      parts.append(addbone(bones,f'back_rib_{i:02}','body',[-2.4+i*.53,17.1+(i%2)*.4,1.85+i*.02],[.61,3.2,.95],'flesh',[0,0,(i%3-1)*3]))
    for i in range(3):
      parts.append(addbone(bones,f'forearm_tendon_{i}','leftArm',[4.10,13.4+i*1.9,-1.68-i*.025],[1.7,.76,.85],'flesh'))
    for i in range(8):
      parts.append(addbone(bones,f'long_back_rag_{i:02}','body',[-3.4+i*.9,9.9-(i%3)*.43,2.13+i*.015],[.75,4.8+(i%3)*.3,.3],'cloth_frost',[0,0,(i%3-1)*3]))
    # Колчан по спине, фрагменты стрел над плечом — не на лице.
    parts.append(addbone(bones,'quiver_root','body',[1.45,16.0,1.83],[2.1,7.7,1.45],'flesh'))
    for i in range(4):
      parts.append(addbone(bones,f'quiver_arrow_{i}','body',[1.55+i*.47,22.1-i*.13,2.27+i*.035],[.32,3.6,.32],'bone',[0,0,(i-2)*4]))
    for i in range(3):
      parts.append(addbone(bones,'synapse_'+str(i),'body',[-2.0+i*.75,18.0+(i%2)*1.1,-2.97-i*.02],[.52,.52,.58],'cyan'))
 # Опухоль именно на виске/капюшоне: вырастает из основы, не объёмные глаза или рот.
 if var=='a':
    parts.append(addbone(bones,'temple_growth_root','head',[3.68,29.0,-3.32],[1.08,1.8,1.8],'flesh'))
    parts.append(addbone(bones,'temple_growth_lobe_1','head',[4.10,29.5,-2.98],[.72,1.18,1.14],'flesh',[0,0,6]))
    parts.append(addbone(bones,'temple_growth_lobe_2','head',[3.96,30.4,-2.68],[.62,.64,.72],'flesh',[0,0,-4]))
 else:
    parts.append(addbone(bones,'temple_growth_root','head',[-4.64,28.65,-2.75],[1.02,2.15,1.50],'flesh'))
    parts.append(addbone(bones,'temple_growth_lobe_1','head',[-4.95,28.95,-2.55],[.68,1.18,.84],'flesh',[0,0,-5]))
    parts.append(addbone(bones,'temple_growth_lobe_2','head',[-4.76,30.05,-2.15],[.56,.82,.62],'flesh',[0,0,7]))
 # Общий корень даёт единое ванильное опрокидывание всех конечностей при смерти.
 bones.append({'name':'death_root','pivot':[0,16,0]})
 for b in bones:
    if b['name'] in ('body','rightLeg','leftLeg'): b['parent']='death_root'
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
        u=(ix+.5)/w;v=(iy+.5)/h; mask=signal(part,u,v,f,var) if mat in ('base','cloth','decal') else 0
        point=surface_point(f,u,v)
        if mat in ('base','cloth'):
          su,sv,sw,sh=src[f]; image=vanilla if mat=='base' else garment
          px=image.getpixel((min(63,int(su+u*sw)),min(31,int(sv+v*sh))))
          if px[3]==0:
            if mat=='base' and mask>=.44: px=(*surface_flesh(point,var),255)
            else: continue
          # Ретекстура сохраняет первичный узор и добавляет построчный переход к плоти.
          # Основа под каждым пикселем инфекционного слоя — та же плоть, у края плавная рана.
          blend=max(0,min(1,(mask-.12)/.32)); blend=blend*blend*(3-2*blend)
          org=surface_flesh(point,var); rgb=tuple(round(px[k]*(1-blend)+org[k]*blend) for k in range(3))
          if blend>.05: changed+=1
        elif mat=='decal':
          # Рваные края; оболочка автономна и прозрачна в остальной области.
          # Общий 3D-контур без скачка фазы на ребре; внутри база уже окрашена.
          if mask < .48: continue
          rgb=surface_flesh(point,var); decalpx+=1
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
        if part=='head' and f=='north' and mat in ('base','cloth','decal'):
          rgb=injured_face(rgb,u,v,var,mat)
        tex.putpixel((x0+ix,y0+iy),(*rgb,255))
        if mat=='cyan' and f=='north': glow.putpixel((x0+ix,y0+iy),(0,255,255,255))
    c['uv']=mapping
 # Сшиваем 12 физических рёбер заражённой головы по парным текселям,
 # одновременно продолжая подлежащий базовый слой плоти под 2D-оболочкой.
 head=next(b for b in bones if b['name']=='head'); basehead=head['cubes'][0]; outer=head['cubes'][2]
 edges=[(('north','left'),('east','left'),False), (('north','right'),('west','right'),False),
        (('south','right'),('east','right'),False), (('south','left'),('west','left'),False),
        (('north','top'),('up','top'),True), (('south','top'),('up','bottom'),False),
        (('north','bottom'),('down','bottom'),True), (('south','bottom'),('down','top'),False),
        (('east','top'),('up','right'),False), (('west','top'),('up','left'),True),
        (('east','bottom'),('down','right'),True), (('west','bottom'),('down','left'),False)]
 def coords(cube,face,edge):
    ref=cube['uv'][face]; x,y=ref['uv'];w,h=ref['uv_size']
    if edge=='left': return [(x,y+j) for j in range(h)]
    if edge=='right': return [(x+w-1,y+j) for j in range(h)]
    if edge=='top': return [(x+j,y) for j in range(w)]
    return [(x+j,y+h-1) for j in range(w)]
 for (fa,ea),(fb,eb),rev in edges:
    qa=coords(outer,fa,ea);qb=coords(outer,fb,eb);ba=coords(basehead,fa,ea);bb=coords(basehead,fb,eb)
    if rev: qb=qb[::-1];bb=bb[::-1]
    assert len(qa)==len(qb)==len(ba)==len(bb)
    for pa,pb,ua,ub in zip(qa,qb,ba,bb):
       a=tex.getpixel(pa);b=tex.getpixel(pb)
       if not (a[3] or b[3]): continue
       rgba=a if a[3] else b
       if a[3] and b[3]: rgba=tuple(round((a[i]+b[i])/2) for i in range(3))+(255,)
       for dest in (pa,pb,ua,ub): tex.putpixel(dest,rgba)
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
 clips=build_animations(var,bones)
 (P/'animations'/f'{name}.animation.json').write_text(json.dumps({'format_version':'1.8.0','animations':clips},indent=2)+'\n')
 # Статичные кадры дополняют интерактивные клипы и показывают работу суставов.
 sheet=Image.new('RGB',(4*340,380),(24,22,26)); draw=ImageDraw.Draw(sheet)
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
 action='attack' if var=='a' else 'shoot'
 for col,(key,phase,label) in enumerate([('idle',.25,'IDLE'),('walk',.25,'WALK'),(action,.52 if var=='a' else .73,action.upper()),('death',1.0,'DEATH')]):
    clip=clips[f'animation.infected_stray_{var}.{key}']; pose={}
    for bn,channels in clip['bones'].items():
      pose[bn]={}
      for ch,values in channels.items():
        k=min(values,key=lambda k:abs(float(k)-phase*clip['animation_length']))
        pose[bn][ch]=values[k]
    frame=gr.render_model(bb,cc,tex,glow,yaw_deg=180,canvas=340,px_per_unit=10,anim=pose,gecko=True,edges=False).convert('RGB')
    sheet.paste(frame,(col*340,25));draw.text((col*340+10,4),label,font=font,fill=(200,220,220))
 sheet.save(P/'previews'/f'{name}_animation_sheet.png')
 print(name,'cubes',len(cc),'bones',len(bb),'UV',len(rects),'overlap 0; repainted pixels',changed,'overlay pixels',decalpx)
 return {'name':name,'cubes':len(cc),'bones':len(bb),'atlas':[S,S],'size':[1.3,2.15,1.1],'center':[0,16,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v.get('loop',False)} for k,v in clips.items()]}

manifest=[make('a'),make('b'),make_weapon()]
(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
# Превью остаётся автономным; общий вьюер взят из проекта и использует собственный кеш-ключ.
for n in ('three.module.js','OrbitControls.js','entity.js'): shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ЗИМОГОР — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Два зимогора и отдельная баллиста · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=stray-r6"')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Ледяной костолом\' : m.name.endsWith(\'_b\') ? \'B — Хладогенный снайпер\' : \'Баллиста — отдельный предмет\') + ` · ${m.cubes} кубов`;')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);', 'const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=stray-r6`')
s=s.replace('${name}.geo.json`','${name}.geo.json?v=stray-r6`').replace('${name}.png`','${name}.png?v=stray-r6`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=stray-r6`').replace("fetch('./models.json')","fetch('./models.json?v=stray-r6')")
js.write_text(s)
