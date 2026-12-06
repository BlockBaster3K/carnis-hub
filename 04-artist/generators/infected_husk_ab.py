#!/usr/bin/env python3
"""Кадавр A/B: исходная ваниль, авторская ретекстура, 2D-слой и объёмные детали."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Husk_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
for d in ('models','textures','previews','viewer','animations'): (P/d).mkdir(parents=True,exist_ok=True)
base=json.loads((P/'reference/legacy_infected_husk.geo.json').read_text())['minecraft:geometry'][0]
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
            radius=math.sqrt(((px-cx)/.50)**2+((py-1)/.48)**2+(pz/.52)**2)
        else:
            # B: более вертикальная вытянутая рана с отдельным нижним ответвлением.
            radius=math.sqrt(((px-cx)/.40)**2+((py-.55)/.72)**2+(pz/.48)**2)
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
    """Кадавр: разные 2D-раны и контуры лица, без объёмных глаз/рта."""
    if var=='a':
        # Разорванный рубец с высохшим потемневшим глазом и короткой трещиной.
        socket=((u-.22)/.145)**2+((v-(.35+.12*(u-.22)))/.095)**2
        if socket<1: return (37,26,23) if socket<.7 else (102,53,43)
        jaw=.73+.095*(u-.4)+.016*math.sin(u*23)
        if .18<u<.65 and abs(v-jaw)<.037:
            return (166,144,116) if int(u*22)%3==0 else (53,27,23)
        if .16<u<.38 and .4<v<.69 and abs(u-(.19+.36*(v-.4)))<.023: return (72,29,27)
    else:
        # У сифона преимущественно нижняя правая часть: вертикальный надрыв и кривой рот.
        if .39<v<.84 and abs(u-(.78-.22*(v-.4)+.025*math.sin(v*20)))<.055: return (45,23,22)
        jaw=.78-.20*(u-.55)+.025*math.sin(u*14)
        if .43<u<.89 and abs(v-jaw)<.052:
            return (154,130,107) if int(u*24)%4==0 else (54,24,22)
        if .51<u<.86 and .48<v<.76 and abs(v-(.52+.28*(u-.52)))<.026: return (104,43,35)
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
        result[f'animation.infected_husk_{var}.{kind}']={'loop':loop,'animation_length':duration,'bones':tracks}
    def idle(p):
        a=math.sin(2*math.pi*p)
        out={'body':{'rotation':[1.1*a,0,0]},'head':{'rotation':[-1.4*a,2*a,0]},
                'rightArm':{'rotation':[2*a,0,1*a]},'leftArm':{'rotation':[-2*a,0,-a]}}
        if var=='b':
          out['vent_sac_root']={'scale':[1+.025*a,1+.025*a,1+.04*a]}
          for j in range(8): out[f'vent_sac_lobe_{j:02}']={'position':[0,0,.12*a]}
        return out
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
        # Вдох, наклон вперёд и выброс облака: сифон не изображает стрельбу из оружия.
        breath=interp(p,[(0,0),(.28,-9),(.52,-14),(.67,23),(.8,9),(1,0)])
        pressure=interp(p,[(0,0),(.3,.10),(.53,.16),(.69,-.10),(.84,-.02),(1,0)])
        out={'body':{'rotation':[breath,0,0]},'head':{'rotation':[-breath*.5,0,0]},
             'leftArm':{'rotation':[breath*.55,0,-2]},'rightArm':{'rotation':[breath*.4,0,2]},
             'vent_sac_root':{'scale':[1+pressure*.5,1+pressure*.5,1+pressure]}}
        for j in range(8): out[f'vent_sac_lobe_{j:02}']={'position':[0,0,pressure*2]}
        return out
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
    build('attack' if var=='a' else 'spit',1.0,False,attack)
    build('hurt',.5,False,hurt);build('death',.75,False,death)
    return result


def make(var):
 name='infected_husk_'+var; rng=random.Random(394 if var=='a' else 588)
 bones=json.loads(json.dumps(basebones)); parts=[]
 for bi,b in enumerate(bones):
    c=b['cubes'][0]; c.pop('mirror',None)
    # Ванильный husk использует legacy-атлас: левые рука/нога не заполнены.
    # Берём соответствующую правую конечность с зеркальным разворотом UV.
    mirror=b['name'] in ('leftArm','leftLeg')
    source_uv=([40,16] if b['name']=='leftArm' else [0,16]) if mirror else c['uv']
    source=gr._cube_uv({'uv':source_uv},c['size'])
    if mirror: source['east'],source['west']=source['west'],source['east']
    c.pop('uv',None)
    parts.append((c,'base',source,b['name']))
    # Ванильная husk.png не содержит второго скин-слоя: используем один слой инфекции на 0.25.
    decal={'origin':c['origin'][:],'size':c['size'][:],'inflate':round(0.25 + bi*0.001, 3)};b['cubes'].append(decal)
    parts.append((decal,'decal',None,b['name']))
 # А: огрубевшая плоть и асимметричный панцирь; B: дыхательный резервуар.
 if var=='a':
    # Разные по форме полосы панциря на груди и спине, края прирощены к телу.
    for i in range(11):
      x=-3.15+i*.55;y=13.4+(i%3)*.06;z=-2.5-i*.018
      parts.append(addbone(bones,f'armour_chest_{i:02}','body',[round(x,3),round(y,3),round(z,3)],[.7,7.8-(i%4)*.4,.78],'flesh',[0,0,(i%3-1)*3]))
    for i in range(9):
      x=-3+i*.67;y=14+(i%3)*.12;z=1.78+i*.02
      parts.append(addbone(bones,f'armour_back_{i:02}','body',[round(x,3),round(y,3),round(z,3)],[.85,6.8+(i%2)*.5,1.0],'flesh',[0,0,(i%3-1)*3]))
    for i in range(8):
      parts.append(addbone(bones,f'left_shoulder_plate_{i:02}','leftArm',[4.05+(i%4)*.85+i*.013,20.1+(i//4)*1.45+i*.017,-2.85-i*.023],[1.0,1.65,1.05],'flesh',[0,0,(i%2-1)*5]))
    for i in range(5):
      parts.append(addbone(bones,f'right_forearm_plate_{i:02}','rightArm',[-7.75+i*.66,13.5+(i%2)*.08,-2.58-i*.018],[.77,4.4-(i%3)*.4,.92],'flesh',[0,0,(i%3-1)*3]))
    for i in range(5):
      parts.append(addbone(bones,f'leg_scar_knob_{i:02}','rightLeg',[-3.8+i*.68,4.2+i*.6,-2.57-i*.015],[.8,1.25,.8],'flesh',[0,0,3]))
    for i in range(3):
      parts.append(addbone(bones,'synapse_'+str(i),'body',[-1.85+i*1.2,16.0+i*2,-2.85-i*.02],[.52,.52,.62],'cyan'))
    parts.append(addbone(bones,'temple_growth_root','head',[3.68,28.9,-3.3],[1.05,1.7,1.65],'flesh'))
    parts.append(addbone(bones,'temple_growth_lobe_1','head',[4.10,29.4,-2.98],[.68,1.1,1.1],'flesh',[0,0,6]))
    parts.append(addbone(bones,'temple_growth_lobe_2','head',[3.98,30.3,-2.6],[.58,.62,.68],'flesh',[0,0,-4]))
 else:
    # Асимметричный мешок дыхательных тканей на СПИНЕ, соединён с грудью сухожилиями.
    parts.append(addbone(bones,'vent_sac_root','body',[-2.25,14.1,1.80],[4.3,7.8,2.15],'flesh'))
    for i in range(8):
      parts.append(addbone(bones,f'vent_sac_lobe_{i:02}','body',[-2.12+i*.51,14.8+(i%3)*.55,3.65+i*.015],[.67,5.3-(i%3)*.45,.83],'flesh',[0,0,(i%3-1)*3]))
    for i in range(8):
      parts.append(addbone(bones,f'thorax_membrane_{i:02}','body',[-2.8+i*.7,16.0+(i%3)*.12,-2.58-i*.02],[.9,4.9-(i%2)*.6,.84],'flesh',[0,0,(i%3-1)*4]))
    for i in range(7):
      parts.append(addbone(bones,f'breathing_rib_{i:02}','body',[-2.62+i*.78,19.1+(i%2)*.18,-3.22-i*.013],[.54,1.35,.82],'bone',[0,0,(i%3-1)*4]))
    for i in range(5):
      parts.append(addbone(bones,f'left_forearm_tendon_{i:02}','leftArm',[4.2+i*.65,14+i*.33,-2.65-i*.017],[.73,3.4-(i%2)*.35,.85],'flesh',[0,0,3]))
    for i in range(4):
      parts.append(addbone(bones,f'spore_node_{i:02}','body',[-1.7+i*1.05,20.2+(i%2)*.15,3.85+i*.02],[.67,.8,.7],'flesh'))
    for i in range(3):
      parts.append(addbone(bones,'synapse_'+str(i),'body',[-2.25+i*.95,18.05+(i%2)*1.3,-3.04-i*.03],[.52,.52,.62],'cyan'))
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
 tex=Image.new('RGBA',(S,S)); glow=Image.new('RGBA',(S,S)); vanilla=Image.open(P/'reference/husk.png').convert('RGBA'); garment=vanilla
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
          source_u=(1-u) if part in ('leftArm','leftLeg') else u
          px=image.getpixel((min(63,int(su+source_u*sw)),min(63,int(sv+v*sh))))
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
        elif mat=='flesh':
          rgb=flesh(u,v,i%13)
          if part.startswith(('armour_','left_shoulder_plate','right_forearm_plate')):
            # Сухая потрескавшаяся броня, не ярко-мокрая ткань.
            rgb=(min(255,int(rgb[0]*.88+15)),min(255,int(rgb[1]*.86+9)),min(255,int(rgb[2]*.72+4)))
          elif part.startswith(('vent_sac_','spore_node_')):
            rgb=(min(255,int(rgb[0]*.91+12)),min(255,int(rgb[1]*.83+12)),min(255,int(rgb[2]*.82+6)))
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
 # Сшиваем 12 физических рёбер каждой заражённой части по парным текселям,
 # одновременно продолжая подлежащий базовый слой плоти под 2D-оболочкой.
 # Пары рёбер применяются ко всем шести костям ниже.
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
 for part_name in ('body','head','rightArm','leftArm','rightLeg','leftLeg'):
  bodypart=next(b for b in bones if b['name']==part_name);basepart=bodypart['cubes'][0];outer=bodypart['cubes'][1]
  for (fa,ea),(fb,eb),rev in edges:
    qa=coords(outer,fa,ea);qb=coords(outer,fb,eb);ba=coords(basepart,fa,ea);bb=coords(basepart,fb,eb)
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
 action='attack' if var=='a' else 'spit'
 for col,(key,phase,label) in enumerate([('idle',.25,'IDLE'),('walk',.25,'WALK'),(action,.52 if var=='a' else .73,action.upper()),('death',1.0,'DEATH')]):
    clip=clips[f'animation.infected_husk_{var}.{key}']; pose={}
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

manifest=[make('a'),make('b')]
(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
# Превью остаётся автономным; общий вьюер взят из проекта и использует собственный кеш-ключ.
for n in ('three.module.js','OrbitControls.js','entity.js'): shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ КАДАВР — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Два кадавра · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=husk-r2"')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Иссохший крушитель\' : m.name.endsWith(\'_b\') ? \'B — Трупный сифон\' : \'—\') + ` · ${m.cubes} кубов`;')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);', 'const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=husk-r2`')
s=s.replace('${name}.geo.json`','${name}.geo.json?v=husk-r2`').replace('${name}.png`','${name}.png?v=husk-r2`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=husk-r2`').replace("fetch('./models.json')","fetch('./models.json?v=husk-r2')")
js.write_text(s)
