#!/usr/bin/env python3
"""Утопленник A/B: исходная ваниль, авторская ретекстура, 2D-слой и объёмные детали."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Drowned_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','previews','viewer','animations'): (P/d).mkdir(parents=True,exist_ok=True)
base=json.loads((P/'reference/legacy_infected_drowned.geo.json').read_text())['minecraft:geometry'][0]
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


def surface_flesh(point, variant, part=None):
    """Пятнистая, а не полосатая ткань: глубокие кровавые тона."""
    x,y,z=point; phase=(.4 if variant=='a' else 2.4) + {'body':0,'head':.4,'rightArm':1.1,'leftArm':2.0,'rightLeg':3.2,'leftLeg':4.5}.get(part,0)
    q=F.fbm(7*x+3*z,7*y+2*z,phase,3)
    q=max(0,min(1,.5+(q-.5)*1.7))
    return (round(88+62*q),round(13+20*q),round(20+22*q))

def signal(part, u, v, face, variant):
    """Два разных связанных очага; непрерывное поле на рёбрах каждого куба."""
    x,y,z=surface_point(face,u,v)
    def patch(cx,cy,cz,rx,ry,rz):
        d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)
        rag=.07*math.sin(16*x+19*y+13*z)+.05*math.cos(23*x-11*y+8*z)
        return max(0,min(1,(1.15+rag-d)/.34))
    if part=='head':
        # Гарпунщик: рваная челюсть и правый нижний угол. Мина: иная рана на виске/макушке.
        return (max(patch(.94,.25,.04,.36,.36,.32),patch(.68,.17,.05,.22,.20,.22)) if variant=='a'
                else max(patch(.03,.75,.08,.30,.34,.28),patch(.12,1,.25,.26,.22,.29)))
    bounds={'body':(-4,12,-2,8,12,4),'rightArm':(-8,12,-2,4,12,4),
            'leftArm':(4,12,-2,4,12,4),'rightLeg':(-4,0,-2,4,12,4),
            'leftLeg':(0,0,-2,4,12,4)}
    ox,oy,oz,sx,sy,sz=bounds[part];X=ox+x*sx;Y=oy+y*sy;Z=oz+z*sz
    clusters=([(-3.7,19.4,-.6,4.2,4.8,4.0),(-6.1,17.1,-1,3.2,4.7,3.7),
                (-1.1,14.3,1.0,3.5,4.0,3.5),(-2.6,9.8,.0,2.8,4.6,3.2),
                (2.7,12.1,.4,2.2,3.0,2.8)] if variant=='a' else
              [(1.2,16.2,-.8,4.5,5.2,4.2),(4.6,18.4,-.4,2.7,3.6,3.3),
               (.8,11.7,.4,3.9,4.4,3.5),(-2.7,8.3,.3,2.9,4.5,3.3),
               (-4.6,19.3,1,2.6,3.1,3.2),(1.9,6.8,-.1,2.7,4.4,3.0)])
    score=0
    for cx,cy,cz,rx,ry,rz in clusters:
        d=math.sqrt(((X-cx)/rx)**2+((Y-cy)/ry)**2+((Z-cz)/rz)**2)
        rag=.10*math.sin(1.4*X+.8*Y+1.7*Z)+.065*math.sin(.75*X-1.5*Y+1.1*Z)
        score=max(score,max(0,min(1,(1.15+rag-d)/.34)))
    return score

def flesh(u,v,seed):
    t=.41+.14*math.sin(u*11+v*2+seed)+.08*math.sin(v*19+math.sin(u*7))+.07*F.fbm(u*7,v*7,seed)
    if abs(math.sin(u*24+math.sin(v*8)*1.6))>.965: t-=.14
    return tuple(int(max(0,min(255,c))) for c in F.ramp_color('flesh',t))

def injured_face(rgb,u,v,var,layer):
    # Деформация на 2D-изображении: разные рваные трещины, без объёмных лиц.
    if var=='a' and .15<u<.43 and .60<v<.90 and abs(v-(.66+.42*(u-.15)))<.035:
        return (52,19,24)
    if var=='b' and .67<u<.91 and .28<v<.66 and abs(u-(.78-.1*(v-.28)))<.035:
        return (52,19,24)
    return rgb

def build_animations(var, bones):
    """Читаемые локомоция и действия в геометрии; работа кодера по триггерам отдельно."""
    names={b['name'] for b in bones}
    result={}
    def build(kind,duration,loop,pose):
        tracks={};steps=round(duration*24)
        for i in range(steps+1):
            t=duration*i/steps;ts=f'{t:.4f}'
            for name,values in pose(t/duration).items():
                assert name in names,name
                for channel,vec in values.items():
                    tracks.setdefault(name,{}).setdefault(channel,{})[ts]=[round(v,3) for v in vec]
        if loop:
            for channels in tracks.values():
                for keys in channels.values():keys[list(keys)[-1]]=keys[list(keys)[0]][:]
        result[f'animation.infected_drowned_{var}.{kind}']={'loop':loop,'animation_length':duration,'bones':tracks}
    def smooth(p,stages):
        for i in range(len(stages)-1):
            a,va=stages[i];b,vb=stages[i+1]
            if p<=b:
                t=max(0,min(1,(p-a)/(b-a)));t=t*t*(3-2*t)
                return va+(vb-va)*t
        return stages[-1][1]
    def idle(p):
        a=math.sin(2*math.pi*p)
        out={'head':{'rotation':[-1.4*a,2*a,0]},'rightArm':{'rotation':[1.5*a,0,0]},'leftArm':{'rotation':[-1.5*a,0,0]}}
        if var=='b':out['mine_sac']={'scale':[1+.02*a,1+.025*a,1+.03*a]}
        return out
    def walk(p):
        a=math.sin(2*math.pi*p)
        return {'head':{'rotation':[-1*a,-1.8*a,0]},'rightArm':{'rotation':[-28*a,0,0]},
                'leftArm':{'rotation':[28*a,0,0]},'rightLeg':{'rotation':[40*a,0,0]},'leftLeg':{'rotation':[-40*a,0,0]}}
    def swim(p):
        # Java 1.20.1 DrownedModel: руки -144° ±0.35 рад, ноги ±0.55 рад,
        # лёгкое разведение рук; DrownedRenderer наклоняет модель примерно на -10°.
        # Цикл здесь зафиксирован по времени, а в игре зависит от состояния/скорости.
        a=math.sin(2*math.pi*p);r=180/math.pi
        return {'death_root':{'rotation':[-10,0,0]},
                'rightArm':{'rotation':[-144+(.35*r)*a,0,-.15*r]},
                'leftArm':{'rotation':[-144-(.35*r)*a,0,.15*r]},
                'rightLeg':{'rotation':[(.55*r)*a,0,0]},
                'leftLeg':{'rotation':[-(.55*r)*a,0,0]},'head':{'rotation':[0,0,0]}}
    def action(p):
        if var=='a':
            # Java держит поднятую руку в THROW_SPEAR; отдельной фазы выпуска
            # нет. Плавные замах/выпуск/возврат ниже — авторское дополнение.
            throw=smooth(p,[(0,0),(.26,-168),(.68,-168),(.78,-88),(.92,-18),(1,0)])
            return {'rightArm':{'rotation':[throw,0,0]},
                    'leftArm':{'rotation':[-12*math.sin(math.pi*p),0,0]}}
        # Напряжение мембраны перед детонацией; игрового взрыва здесь нет.
        pulse=smooth(p,[(0,0),(.25,.04),(.60,.18),(.76,.26),(.88,-.08),(1,0)])
        recoil=smooth(p,[(0,0),(.6,-9),(.78,18),(.9,5),(1,0)])
        return {'mine_sac':{'scale':[1+pulse,1+pulse*.8,1+pulse]},
                'head':{'rotation':[recoil,0,0]},'rightArm':{'rotation':[recoil*.5,0,0]},
                'leftArm':{'rotation':[recoil*.7,0,0]}}
    def hurt(p):
        x=smooth(p,[(0,0),(.25,16),(.55,-7),(1,0)])
        return {'head':{'rotation':[-x*.5,0,0]},'rightArm':{'rotation':[x*.9,0,0]},'leftArm':{'rotation':[x*.6,0,0]}}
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
    build('idle',2.0,True,idle);build('walk',1.0,True,walk);build('swim',3.15,True,swim)
    build('harpoon' if var=='a' else 'detonate',1.5 if var=='a' else 1.0,False,action)
    build('hurt',.5,False,hurt);build('death',.75,False,death)
    return result


def make(var):
 name='infected_drowned_'+var; rng=random.Random(394 if var=='a' else 588)
 bones=json.loads(json.dumps(basebones)); parts=[]; vanilla_sources={}
 for bi,b in enumerate(bones):
    c=b['cubes'][0]; c.pop('mirror',None)
    # Современный атлас drowned содержит самостоятельные левые конечности.
    source=gr._cube_uv({'uv':c['uv']},c['size']);vanilla_sources[b['name']]=source
    c.pop('uv',None);parts.append((c,'base',source,b['name']))
    # Ванильные лохмотья отдельно; заражение на каноническом skin-слое 0.25.
    garment_cube={'origin':c['origin'][:],'size':c['size'][:],'inflate':round(.245+bi*.0004,4)}
    b['cubes'].append(garment_cube);parts.append((garment_cube,'cloth',source,b['name']))
    decal={'origin':c['origin'][:],'size':c['size'][:],'inflate':round(.25+bi*.001,3)}
    b['cubes'].append(decal);parts.append((decal,'decal',None,b['name']))
 # Органический объём добавляется только на уже заражённых участках.
 if var=='a':
    # Опорная опухоль сухожильного гарпуна: асимметричная масса на спине у плеча.
    parts.append(addbone(bones,'anchor_root','body',[-3.25,18.0,1.76],[2.75,3.5,1.1],'flesh',[0,0,8]))
    parts.append(addbone(bones,'anchor_lobe_1','body',[-3.4,19.15,2.55],[1.6,1.8,.95],'flesh',[6,-5,15]))
    parts.append(addbone(bones,'anchor_lobe_2','body',[-2.15,18.05,2.53],[1.5,1.5,.94],'flesh',[-7,4,-14]))
    parts.append(addbone(bones,'anchor_lobe_3','body',[-2.9,17.65,2.48],[1.35,1.15,.84],'flesh',[4,4,7]))
    # Живые узлы на поражённом предплечье и над лопаткой — никакого встроенного оружия.
    parts.append(addbone(bones,'arm_nodule_root','rightArm',[-7.5,16.0,-2.50],[2.7,2.8,.74],'flesh',[0,0,8]))
    parts.append(addbone(bones,'arm_nodule_lobe','rightArm',[-7.15,16.5,-2.91],[1.6,1.7,.85],'flesh',[4,0,-12]))
    parts.append(addbone(bones,'synapse_0','body',[-2.9,19.0,3.35],[.44,.44,.4],'cyan'))
    parts.append(addbone(bones,'synapse_1','body',[-1.85,18.3,3.30],[.30,.30,.32],'cyan'))
    parts.append(addbone(bones,'nerve_back_a','body',[-3.12,18.0,3.46],[2.35,2.5,.02],'nerve_back'))
    parts.append(addbone(bones,'nerve_surface_a','rightArm',[-7.35,16.2,-2.99],[2.4,2.35,.02],'nerves'))
 else:
    # Асимметричная брюшная споровая камера, фокус угрозы у глубинной мины.
    parts.append(addbone(bones,'mine_sac','body',[-.4,14.5,-2.64],[3.65,4.0,1.15],'flesh',[0,0,-8]))
    parts.append(addbone(bones,'mine_lobe_1','mine_sac',[-.12,16.35,-3.15],[2.0,2.05,1.0],'flesh',[6,4,-14]))
    parts.append(addbone(bones,'mine_lobe_2','mine_sac',[1.45,15.1,-3.08],[1.65,1.8,1.02],'flesh',[-5,4,11]))
    parts.append(addbone(bones,'mine_lobe_3','mine_sac',[.12,14.45,-2.98],[1.5,1.45,.9],'flesh',[5,-5,-8]))
    # Малые рыхлые спутники облегают спину, не изображают отдельный ранец.
    parts.append(addbone(bones,'mine_back_root','body',[.65,18.1,1.76],[2.4,2.8,.95],'flesh',[0,0,12]))
    parts.append(addbone(bones,'mine_back_lobe','body',[1.18,18.65,2.42],[1.45,1.45,.8],'flesh',[5,-5,-13]))
    parts.append(addbone(bones,'synapse_0','mine_sac',[1.30,16.25,-3.39],[.38,.38,.34],'cyan'))
    parts.append(addbone(bones,'nerve_surface_b','mine_sac',[.03,15.0,-3.44],[2.8,3.0,.02],'nerves'))
 # Общий корень даёт единое ванильное опрокидывание всех конечностей при смерти.
 bones.append({'name':'death_root','pivot':[0,16,0]})
 for b in bones:
    if b['name'] in ('body','rightLeg','leftLeg'): b['parent']='death_root'
 # Все UV-грани получают свой остров на 256², 2 текселя/единица.
 rects=[]
 for i,(c,mat,src,part) in enumerate(parts):
    for f,(w,h) in gr.face_sizes(c['size']).items():
      density=4 if mat in ('nerves','nerve_back') else 2
      rects.append(((i,f),max(1,math.ceil(w*density)),max(1,math.ceil(h*density))))
 packed,area,overflow=gr.pack_uv(rects,tex_w=S,tex_h=S,pad=2)
 assert not overflow and gr.uv_overlap(packed)==0
 tex=Image.new('RGBA',(S,S)); glow=Image.new('RGBA',(S,S)); vanilla=Image.open(P/'reference/drowned.png').convert('RGBA'); garment=Image.open(P/'reference/drowned_outer_layer.png').convert('RGBA')
 def source_pixel(part,face,u,v):
    su,sv,sw,sh=vanilla_sources[part][face]
    flip=(face in ('east','west') and part!='head')
    return vanilla.getpixel((min(63,int(su+(1-u if flip else u)*sw)),min(63,int(sv+v*sh))))
 def infected_color(part,face,u,v,point):
    original=source_pixel(part,face,u,v)
    flesh_rgb=surface_flesh(point,var,part)
    # Свет исходного пикселя влияет на цвет, но без розового/телесного оттенка.
    luminance=(.3*original[0]+.59*original[1]+.11*original[2])/255
    factor=.86+.30*luminance
    color=tuple(min(255,round(c*factor)) for c in flesh_rgb)
    return color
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
          mirror_side=f in ('east','west') and part != 'head'
          source_u=(1-u) if mirror_side else u
          px=image.getpixel((min(63,int(su+source_u*sw)),min(63,int(sv+v*sh))))
          if mat=='cloth':
            if px[3]==0 or mask>=.12: continue
            tex.putpixel((x0+ix,y0+iy),px)
            continue
          if px[3]==0:
            if mat=='base' and mask>=.44: px=(*surface_flesh(point,var,part),255)
            else: continue
          # Ретекстура сохраняет первичный узор и добавляет построчный переход к плоти.
          # Основа под каждым пикселем инфекционного слоя — та же плоть, у края плавная рана.
          blend=max(0,min(1,(mask-.12)/.32)); blend=blend*blend*(3-2*blend)
          org=infected_color(part,f,u,v,point); rgb=tuple(round(px[k]*(1-blend)+org[k]*blend) for k in range(3))
          if blend>.05: changed+=1
        elif mat=='decal':
          # Рваные края; оболочка автономна и прозрачна в остальной области.
          # Общий 3D-контур без скачка фазы на ребре; внутри база уже окрашена.
          if mask < .48: continue
          rgb=infected_color(part,f,u,v,point); decalpx+=1
        elif mat=='flesh':
          # Неровная кровавая поверхность, тонкие тёмные провалы вместо розовых полос.
          q=max(0,min(1,.5+(F.fbm(7*u,7*v,i,3)-.5)*1.8)); rgb=(round(94+63*q),round(13+21*q),round(19+24*q))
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
        def near_segment(a,b,eps):
          ax,ay=a;bx,by=b;dx=bx-ax;dy=by-ay
          t=max(0,min(1,((u-ax)*dx+(v-ay)*dy)/(dx*dx+dy*dy)))
          return math.hypot(u-(ax+t*dx),v-(ay+t*dy)) < eps
        # Органический узел и отходящие от него веточки — плоская накладка на ткани.
        nerve_paths=([((.53,.45),(.38,.35)),((.53,.45),(.68,.38)),((.53,.45),(.49,.62)),
                     ((.49,.62),(.32,.76)),((.49,.62),(.67,.77)),((.38,.35),(.26,.20))]
                     if var=='a' else
                    [((.55,.58),(.40,.47)),((.55,.58),(.69,.50)),((.55,.58),(.52,.72)),
                     ((.40,.47),(.30,.32)),((.69,.50),(.80,.35)),((.52,.72),(.65,.83))])
        skin_paths=([((.28,.34),(.17,.28)),((.17,.28),(.08,.34)),((.28,.34),(.33,.49)),
                     ((.33,.49),(.44,.58)),((.44,.58),(.39,.72)),((.44,.58),(.53,.67))]
                    if var=='a' else
                    [((.33,.44),(.25,.35)),((.25,.35),(.12,.29)),((.33,.44),(.43,.53)),
                     ((.43,.53),(.54,.47)),((.43,.53),(.40,.67)),((.40,.67),(.53,.77))])
        surface_vein=(False and part=='body' and f=='north' and mat in ('base','decal') and mask>=.48 and
                      any(near_segment(a,b,.027) for a,b in skin_paths))
        embedded_cyan=((mat=='nerves' and f=='north') or (mat=='nerve_back' and f=='south')) and (
          math.hypot(u-(.53 if var=='a' else .55),v-(.45 if var=='a' else .58))<.13 or
          any(near_segment(a,b,.045) for a,b in nerve_paths))
        if mat in ('nerves','nerve_back') and not embedded_cyan: continue
        if embedded_cyan or surface_vein: rgb=(0,255,255)
        if part=='head' and f=='north' and mask>.12 and mat in ('base','cloth','decal'):
          rgb=injured_face(rgb,u,v,var,mat)
        tex.putpixel((x0+ix,y0+iy),(*rgb,255))
        if mat=='cyan' or embedded_cyan or surface_vein: glow.putpixel((x0+ix,y0+iy),(0,255,255,255))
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
  bodypart=next(b for b in bones if b['name']==part_name);basepart=bodypart['cubes'][0];outer=bodypart['cubes'][2]
  for _ in range(12):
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
 # Скин-слой уже базовой ретекстуры на один пиксель, включая рёбра:
 # виден инфицированный подслой, а не сплошная "одежда".
 removed=0
 debug_mask=Image.new('RGBA',(S,S))
 for part_name in ('body','head','rightArm','leftArm','rightLeg','leftLeg'):
  outer=next(b for b in bones if b['name']==part_name)['cubes'][2]
  masks={}
  for f in faces:
   uv=outer['uv'][f];x,y=uv['uv'];w,h=uv['uv_size']
   masks[f]=gr.np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     if masks[f][j,i]:
      debug_mask.putpixel((x+i,y+j),(255,255,255,255))
      cloth_uv=next(b for b in bones if b['name']==part_name)['cubes'][1]['uv'][f]['uv']
      tex.putpixel((cloth_uv[0]+i,cloth_uv[1]+j),(0,0,0,0))
  eroded=erode_faces(masks)
  for f in faces:
   uv=outer['uv'][f];x,y=uv['uv'];w,h=uv['uv_size']
   for j in range(h):
    for i in range(w):
     if masks[f][j,i] and not eroded[f][j,i]:
      tex.putpixel((x+i,y+j),(0,0,0,0));glow.putpixel((x+i,y+j),(0,0,0,0));removed+=1
 assert removed>0
 debug_mask.save(P/'previews'/f'{name}_base_infection_mask.png')
 assert changed>200 and decalpx>100
 assert set(a for *_,a in tex.getdata()) <= {0,255}
 assert {p[:3] for p in glow.getdata() if p[3]} == {(0,255,255)}
 # Заполняем однотексельный защитный бордюр вокруг непрозрачных островов
 # органов: выборка у края не попадает в пустую альфу соседней области.
 occupied=set()
 for x,y,w,h in packed.values():
  occupied.update((xx,yy) for yy in range(y,y+h) for xx in range(x,x+w))
 for i,(cube,mat,src,part) in enumerate(parts):
  if mat not in ('flesh','cyan','bone','icebone','sinew'): continue
  for f in faces:
   x,y,w,h=packed[(i,f)]
   for yy in range(max(0,y-1),min(S,y+h+1)):
    for xx in range(max(0,x-1),min(S,x+w+1)):
     if (xx,yy) not in occupied:
      tex.putpixel((xx,yy),tex.getpixel((max(x,min(x+w-1,xx)),max(y,min(y+h-1,yy)))))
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
 action='harpoon' if var=='a' else 'detonate'
 for col,(key,phase,label) in enumerate([('idle',.25,'IDLE'),('swim',.25,'SWIM'),(action,.52 if var=='a' else .73,action.upper()),('death',1.0,'DEATH')]):
    clip=clips[f'animation.infected_drowned_{var}.{key}']; pose={}
    for bn,channels in clip['bones'].items():
      pose[bn]={}
      for ch,values in channels.items():
        k=min(values,key=lambda k:abs(float(k)-phase*clip['animation_length']))
        pose[bn][ch]=values[k]
    frame=gr.render_model(bb,cc,tex,glow,yaw_deg=180,canvas=340,px_per_unit=10,anim=pose,gecko=True,edges=False).convert('RGB')
    sheet.paste(frame,(col*340,25));draw.text((col*340+10,4),label,font=font,fill=(200,220,220))
 sheet.save(P/'previews'/f'{name}_animation_sheet.png')
 print(name,'cubes',len(cc),'bones',len(bb),'UV',len(rects),'overlap 0; repainted pixels',changed,'overlay pixels before inset',decalpx,'inset pixels',removed)
 return {'name':name,'cubes':len(cc),'bones':len(bb),'atlas':[S,S],'size':[1.3,2.15,1.1],'center':[0,16,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':sum(1 for p in glow.getdata() if p[3]),'glow_colors':['#00FFFF'],'clips':[{'key':k,'name':k.split('.')[-1],'length':v['animation_length'],'loop':v.get('loop',False)} for k,v in clips.items()]}

def make_harpoon():
    """Отдельный предмет, не входящий в меш моба и не реализующий механику."""
    name='drowned_sinew_harpoon';bones=[{'name':'root','pivot':[0,8,0]}];parts=[]
    def add(n,o,size,mat,rot=None): parts.append(addbone(bones,n,'root',o,size,mat,rot))
    # Костяной наконечник и два коротких обратных зубца, плотная сухожильная рукоять.
    add('shaft',[-.27,3,-.27],[.54,9,.54],'sinew')
    add('grip',[-.48,5.2,-.48],[.96,2.3,.96],'flesh')
    add('socket',[-.58,11.1,-.58],[1.16,1.2,1.16],'flesh')
    add('blade',[-.48,12,-.35],[.96,2.6,.70],'bone')
    add('point',[-.26,14.5,-.24],[.52,.8,.48],'bone')
    add('barb_left',[-1.2,12.0,-.23],[.70,1.1,.46],'bone',[0,0,-28])
    add('barb_right',[.50,12.0,-.23],[.70,1.1,.46],'bone',[0,0,28])
    add('tendon_knot',[-.62,4.0,-.6],[1.24,.65,1.2],'flesh')
    rects=[((i,f),max(1,math.ceil(w*3)),max(1,math.ceil(h*3))) for i,(c,_,_,_) in enumerate(parts) for f,(w,h) in gr.face_sizes(c['size']).items()]
    packed,_,overflow=gr.pack_uv(rects,tex_w=128,tex_h=128,pad=2)
    assert not overflow and gr.uv_overlap(packed)==0
    tex=Image.new('RGBA',(128,128))
    for i,(c,mat,_,_) in enumerate(parts):
      c['uv']={}
      for f in faces:
        x,y,w,h=packed[i,f];c['uv'][f]={'uv':[x,y],'uv_size':[w,h]}
        for yy in range(h):
          for xx in range(w):
            u=(xx+.5)/w;v=(yy+.5)/h
            if mat=='bone':
              q=F.ramp_color('bone',.68+.12*math.sin(v*12+u*4));rgb=(int(q[0]*.80),int(q[1]*.88),int(q[2]*.90))
            else: rgb=flesh(u,v,i)
            tex.putpixel((x+xx,y+yy),(*rgb,255))
    tex.save(P/'textures'/f'{name}.png')
    data={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':128,'texture_height':128,'visible_bounds_width':2,'visible_bounds_height':2,'visible_bounds_offset':[0,.5,0]},'bones':bones}]}
    gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps(data,indent=2)+'\n')
    (P/'animations'/f'{name}.animation.json').write_text('{"format_version":"1.8.0","animations":{}}\n')
    bb,cc,_=gr.load_geo(gp);im=gr.render_model(bb,cc,tex,yaw_deg=180,canvas=560,px_per_unit=22,gecko=True,edges=False)
    im.convert('RGB').save(P/'previews'/f'{name}_dashboard.png')
    return {'name':name,'cubes':len(cc),'bones':len(bb),'atlas':[128,128],'size':[1,1,1],'center':[0,8,0],'box_uv':False,'glow':False,'glow_color':'#00FFFF','glow_px':0,'glow_colors':[],'clips':[]}

manifest=[make('a'),make('b'),make_harpoon()]
(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
# Превью остаётся автономным; общий вьюер взят из проекта и использует собственный кеш-ключ.
for n in ('three.module.js','OrbitControls.js','entity.js'): shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ УТОПЛЕННИК — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Два утопленника · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=drowned-r2"')
h=h.replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.', 'Это только опция песочницы; в ассетах автоматического угасания нет.')
h=h.replace('    · <a href="./index.html">Нексус (старая витрина)</a>', '')
h=h.replace('<div class="lbl">Яркость свечения:', '<label class="chk"><input type="checkbox" id="chk-harpoon" checked> гарпун в руке при замахе A</label>\n  <div class="note">Только предпросмотр: предмет исчезает при выпуске; игровая привязка отдельно.</div>\n  <div class="lbl">Яркость свечения:')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Глубинный гарпунщик\' : m.name.endsWith(\'_b\') ? \'B — Глубинная мина\' : \'Гарпун — отдельный предмет\') + ` · ${m.cubes} кубов`;')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);', 'const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=drowned-r2`')
s=s.replace('${name}.geo.json`','${name}.geo.json?v=drowned-r2`').replace('${name}.png`','${name}.png?v=drowned-r2`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=drowned-r2`').replace("fetch('./models.json')","fetch('./models.json?v=drowned-r2')")
s=s.replace('сетка 20 fps','ключи 24/с')
# Только UI песочницы: отдельная модель предмета временно следует за кистью.
s=s.replace('let current = null, animTime', 'let previewHarpoon = null;\nlet current = null, animTime')
s=s.replace('root.clear();', 'root.clear(); previewHarpoon = null;')
s=s.replace('  // ── сцена под габарит модели', '  if (name === \'infected_drowned_a\') await attachHarpoonPreview();\n\n  // ── сцена под габарит модели')
s=s.replace('  let gi = glowOn ? glowInt : 0;', '  if (previewHarpoon) previewHarpoon.visible = $(\'chk-harpoon\').checked && !!st && !!current && current.endsWith(\'.harpoon\') && st.tt < 1.14;\n  let gi = glowOn ? glowInt : 0;')
s += '\n' + (R/'04-artist/generators/drowned_viewer_weapon.js').read_text()
js.write_text(s)
