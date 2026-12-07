#!/usr/bin/env python3
"""Зомби-житель A/B: исходная ваниль, авторская ретекстура, 2D-слой и объёмные детали."""
import json, math, random, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Zombie_Villager_AB_WIP'
sys.path[:0]=[str(R/'04-artist/tools'),str(R/'04-artist/generators')]
import geo_render as gr
import flesh_palette as F
from skin_erosion import erode_faces
for d in ('models','textures','previews','viewer','animations'): (P/d).mkdir(parents=True,exist_ok=True)
base=json.loads((P/'reference/legacy_infected_zombie_villager.geo.json').read_text())['minecraft:geometry'][0]
basebones=[b for b in base['bones'] if b['name'] in ('body','head','rightArm','leftArm','rightLeg','leftLeg')]
# У исходного ассета Интегратора отсутствовали ноги: восстанавливаем обе
# по классическому 64×64 атласу зомби-жителя, включая зеркальную левую.
basebones += [
 {'name':'rightLeg','pivot':[-2,12,0],'cubes':[{'origin':[-4,0,-2],'size':[4,12,4],'uv':[0,22]}]},
 {'name':'leftLeg','pivot':[2,12,0],'cubes':[{'origin':[0,0,-2],'size':[4,12,4],'uv':[0,22],'mirror':True}]},
]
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

def signal(part,u,v,face,variant):
    x,y,z=surface_point(face,u,v)
    if part=='head':
        def patch(cx,cy,cz,rx,ry,rz):
            d=math.sqrt(((x-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)
            return max(0,min(1,(1.15+.06*math.sin(15*x+19*y+11*z)-d)/.32))
        return (max(patch(.88,.42,.04,.32,.38,.29),patch(.96,.29,.27,.26,.29,.33)) if variant=='a'
          else max(patch(.05,.70,.08,.28,.36,.29),patch(.20,.9,.03,.25,.25,.24)))
    bounds={'body':(-4,12,-3,8,12,6),'rightArm':(-8,12,-2,4,12,4),
        'leftArm':(4,12,-2,4,12,4),'rightLeg':(-4,0,-2,4,12,4),'leftLeg':(0,0,-2,4,12,4)}
    ox,oy,oz,sx,sy,sz=bounds[part];X=ox+x*sx;Y=oy+y*sy;Z=oz+z*sz
    clusters=([(-2.6,20.3,-2,3.8,4.4,4.0),(-5.8,17.5,-.8,3.1,5.3,3.4),
        (-1.0,14.7,-1.8,3.2,3.5,3.5),(2.5,10.2,0,2.5,3.9,3.2),(-2.6,7.5,0,2.4,3.4,3.0)] if variant=='a' else
      [(1.1,17.7,-1.5,4.5,5.1,4.4),(4.9,17.7,-.5,2.9,4.3,3.2),
       (-1,12.7,-1,4.2,4.4,4.0),(-2.8,7.5,.6,2.6,4.2,3.3),
       (2.7,8.8,-.1,2.9,4.5,3.4),(-4.7,20,1.2,2.6,3.2,3.2)])
    score=0
    for cx,cy,cz,rx,ry,rz in clusters:
        d=math.sqrt(((X-cx)/rx)**2+((Y-cy)/ry)**2+((Z-cz)/rz)**2)
        edge=.10*math.sin(1.4*X+.8*Y+1.5*Z)+.06*math.sin(.8*X-1.5*Y+1.1*Z)
        score=max(score,max(0,min(1,(1.15+edge-d)/.32)))
    return score

def flesh(u,v,seed):
    t=.41+.14*math.sin(u*11+v*2+seed)+.08*math.sin(v*19+math.sin(u*7))+.07*F.fbm(u*7,v*7,seed)
    if abs(math.sin(u*24+math.sin(v*8)*1.6))>.965: t-=.14
    return tuple(int(max(0,min(255,c))) for c in F.ramp_color('flesh',t))

def injured_face(rgb,u,v,var,layer):
    """Разные рваные рубцы на родной 2D-текстуре; без объёмных черт лица."""
    if var=='a':
        # Сухая диагональная трещина височной кромки; глаза остаются ванильными.
        if .10<u<.32 and .40<v<.78 and abs(u-(.16+.25*(v-.40)))<.020:
            return (77,42,32)
    else:
        # Нижнечелюстная рана сифона: сломанная диагональная кромка, не рот-смайл.
        if .68<u<.94 and .60<v<.90 and abs(v-(.78-.34*(u-.68)))<.027:
            return (56,25,23)
        if .73<u<.92 and .68<v<.82 and abs(u-(.83+.14*(v-.7)))<.020:
            return (104,49,39)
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
        result[f'animation.infected_zombie_villager_{var}.{kind}']={'loop':loop,'animation_length':duration,'bones':tracks}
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
        if var=='b':out['collector_core']={'scale':[1+.02*a,1+.025*a,1+.03*a]}
        return out
    def walk(p):
        a=math.sin(2*math.pi*p)
        return {'head':{'rotation':[-1*a,-1.8*a,0]},'rightArm':{'rotation':[-28*a,0,0]},
                'leftArm':{'rotation':[28*a,0,0]},'rightLeg':{'rotation':[40*a,0,0]},'leftLeg':{'rotation':[-40*a,0,0]}}
    def action(p):
        if var=='a':
            swipe=smooth(p,[(0,0),(.22,35),(.46,-100),(.68,-45),(1,0)])
            return {'rightArm':{'rotation':[swipe,0,-7*math.sin(math.pi*p)]},
                    'leftArm':{'rotation':[swipe*.65,0,0]},'head':{'rotation':[-4*math.sin(math.pi*p),0,0]}}
        pulse=smooth(p,[(0,0),(.3,.12),(.65,.19),(.83,-.05),(1,0)])
        return {'collector_core':{'scale':[1+pulse*.7,1+pulse*.6,1+pulse]},
                'rightArm':{'rotation':[-34*math.sin(math.pi*p),0,0]},
                'leftArm':{'rotation':[-25*math.sin(math.pi*p),0,0]}}
    def call(p):
        wave=math.sin(math.pi*p)
        return {'head':{'rotation':[-12*wave,0,-4*wave]},'rightArm':{'rotation':[-32*wave,0,0]},
                'leftArm':{'rotation':[-22*wave,0,0]},'throat_lobe':{'scale':[1+.10*wave,1+.12*wave,1+.1*wave]}}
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
    build('idle',2.0,True,idle);build('walk',1.0,True,walk)
    build('claw' if var=='a' else 'consume',1.0,False,action)
    if var=='a':build('call',1.4,False,call)
    build('hurt',.5,False,hurt);build('death',.75,False,death)
    return result


def make(var):
 name='infected_zombie_villager_'+var; rng=random.Random(394 if var=='a' else 588)
 bones=json.loads(json.dumps(basebones)); parts=[]; vanilla_sources={}
 for bi,b in enumerate(bones):
    c=b['cubes'][0]; c.pop('mirror',None)
    # Ванильный атлас зомби-жителя содержит общие UV правых конечностей.
    # Берём соответствующую правую конечность с зеркальным разворотом UV.
    mirror=b['name'] in ('leftArm','leftLeg')
    source_uv=([44,22] if b['name']=='leftArm' else [0,22]) if mirror else c['uv']
    source=gr._cube_uv({'uv':source_uv},c['size'])
    if mirror: source['east'],source['west']=source['west'],source['east']
    vanilla_sources[b['name']]=source
    c.pop('uv',None)
    parts.append((c,'base',source,b['name']))
    # Используем отдельный прозрачный слой инфекции на 0.25.
    decal={'origin':c['origin'][:],'size':c['size'][:],'inflate':round(0.25 + bi*0.001, 3)};b['cubes'].append(decal)
    parts.append((decal,'decal',None,b['name']))
    if b['name'] in ('rightArm','leftArm'):
      sleeve={'origin':c['origin'][:],'size':c['size'][:],'inflate':.16};b['cubes'].append(sleeve)
      parts.append((sleeve,'clothing',source,b['name']))
 # Узнаваемый ванильный нос — единственное разрешённое объёмное лицо,
 # без дополнительных 3D-черт; геометрия и UV как у ZombieVillagerModel.
 nose={'name':'villager_nose','parent':'head','pivot':[0,24,0],
       'cubes':[{'origin':[-1,23,-6],'size':[2,4,2]}]}
 bones.append(nose); parts.append((nose['cubes'][0],'nose',gr._cube_uv({'uv':[24,0]},[2,4,2]),'villager_nose'))
 # Халат разделён по уровню таза: верх к корпусу, две нижние полы
 # к соответствующим ногам; острова UV — фрагменты единого ванильного халата.
 full=gr._cube_uv({'uv':[0,38]},[8,20,6])
 top={f:(x,y,w,12 if f in ('north','south','east','west') else h) for f,(x,y,w,h) in full.items()}
 robe={'name':'villager_robe_top','parent':'body','pivot':[0,24,0],
       'cubes':[{'origin':[-4,12,-3],'size':[8,12,6],'inflate':.05}]}
 bones.append(robe);parts.append((robe['cubes'][0],'robe_top',top,'robe_top'))
 for side,ox,pivot in [('right',-4,[-2,12,0]),('left',0,[2,12,0])]:
    uv={}
    for f,(x,y,w,h) in full.items():
      if f in ('north','south'):
        # north и south имеют противоположное направление горизонтального UV.
        offset=(4 if (side=='right') == (f=='north') else 0)
        uv[f]=(x+offset,y+12,4,8)
      elif f in ('east','west'): uv[f]=(x,y+12,w,8)
      else: uv[f]=(x,y,4,h)
    robe={'name':'villager_robe_'+side,'parent':side+'Leg','pivot':pivot,
          'cubes':[{'origin':[ox,4,-2],'size':[4,8,4],'inflate':.16}]}
    bones.append(robe);parts.append((robe['cubes'][0],'robe_'+side,uv,'robe_'+side))
 # Органический объём добавляется только на уже заражённых участках.
 if var=='a':
    # Глоточный резонатор расположен на воротнике, а не на лице.
    parts.append(addbone(bones,'throat_base','body',[-2.45,20.1,-3.45],[2.9,2.35,.95],'flesh',[0,0,10]))
    parts.append(addbone(bones,'throat_lobe','body',[-2.18,20.5,-4.03],[1.8,1.45,.92],'flesh',[5,-4,-12]))
    parts.append(addbone(bones,'throat_lobe_small','body',[-.85,19.85,-3.84],[1.15,1.2,.8],'flesh',[-5,3,16]))
    parts.append(addbone(bones,'claw_base','rightArm',[-7.6,13.15,-2.45],[2.8,2.8,.85],'flesh',[0,0,8]))
    parts.append(addbone(bones,'claw_lobe_1','rightArm',[-7.35,13.4,-2.92],[1.6,1.55,.82],'flesh',[4,0,-12]))
    parts.append(addbone(bones,'claw_lobe_2','rightArm',[-6.0,13.0,-2.78],[1.2,1.35,.7],'flesh',[-4,0,12]))
    parts.append(addbone(bones,'throat_nerve','body',[-2.14,20.38,-4.12],[1.9,1.7,.02],'nerves'))
    parts.append(addbone(bones,'shoulder_node','body',[-2.05,20.8,-4.18],[.37,.36,.26],'cyan'))
    # Синаптические доли на лопатке — основание голосового резонатора.
    parts.append(addbone(bones,'voice_back_base','body',[-3.15,19.2,2.8],[2.4,2.7,.9],'flesh',[0,0,11]))
    parts.append(addbone(bones,'voice_back_lobe','body',[-2.85,19.65,3.43],[1.45,1.5,.7],'flesh',[4,-4,-13]))
    parts.append(addbone(bones,'voice_back_nerve','body',[-2.94,19.4,4.15],[1.7,1.7,.02],'nerve_back'))
 else:
    # Коллектор: смещённая кормовая камера, а не центральный рюкзак.
    parts.append(addbone(bones,'collector_core','body',[.2,15.0,-3.60],[3.4,4.35,1.2],'flesh',[0,0,-10]))
    parts.append(addbone(bones,'collector_lobe_1','collector_core',[.32,17.15,-4.08],[2.0,2.0,1.0],'flesh',[5,3,-14]))
    parts.append(addbone(bones,'collector_lobe_2','collector_core',[1.76,15.85,-4.05],[1.55,2.0,.95],'flesh',[-4,5,13]))
    parts.append(addbone(bones,'collector_lobe_3','collector_core',[.38,14.72,-4.0],[1.55,1.5,.85],'flesh',[5,-4,-9]))
    parts.append(addbone(bones,'collector_back','body',[.8,18.0,2.75],[2.6,2.8,.95],'flesh',[0,0,13]))
    parts.append(addbone(bones,'collector_back_lobe','body',[1.25,18.45,3.38],[1.5,1.6,.83],'flesh',[5,0,-12]))
    # Нервы B нарисованы прямо на поверхности доли collector_lobe_1.

 # Общий корень даёт единое ванильное опрокидывание всех конечностей при смерти.
 bones.append({'name':'death_root','pivot':[0,16,0]})
 for b in bones:
    if b['name'] in ('body','rightLeg','leftLeg'): b['parent']='death_root'
 # Все UV-грани получают свой остров на 256², 2 текселя/единица.
 rects=[]
 for i,(c,mat,src,part) in enumerate(parts):
    for f,(w,h) in gr.face_sizes(c['size']).items():
      density=4 if mat in ('nerves','nerve_back') or part=='collector_lobe_1' else 2
      rects.append(((i,f),max(1,math.ceil(w*density)),max(1,math.ceil(h*density))))
 packed,area,overflow=gr.pack_uv(rects,tex_w=S,tex_h=S,pad=2)
 assert not overflow and gr.uv_overlap(packed)==0
 tex=Image.new('RGBA',(S,S)); glow=Image.new('RGBA',(S,S)); vanilla=Image.open(P/'reference/zombie_villager.png').convert('RGBA')
 garment=Image.open(P/'reference/plains.png').convert('RGBA')
 if var=='b': garment.alpha_composite(Image.open(P/'reference/librarian.png').convert('RGBA'))
 def source_pixel(part,face,u,v):
    su,sv,sw,sh=vanilla_sources[part][face]
    flip=(part in ('leftArm','leftLeg')) != (face in ('east','west') and part!='head')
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
        u=(ix+.5)/w;v=(iy+.5)/h
        if mat in ('robe_top','robe_right','robe_left'):
          U=u;V=v
          if mat!='robe_top' and f in ('north','south'):
            U=.5*u+(.5 if (mat=='robe_right') == (f=='north') else 0)
          if mat!='robe_top' and f in ('north','south','east','west'): V=1+v*8/12
          mask=signal('body',U,V,f,var)
        else: mask=signal(part,u,v,f,var) if mat in ('base','clothing','decal') else 0
        point=surface_point(f,u,v)
        if mat in ('clothing','robe_top','robe_right','robe_left','nose'):
          if mat in ('robe_right','robe_left') and (f in ('up','down') or (mat=='robe_right' and f=='east') or (mat=='robe_left' and f=='west')): continue
          if mat=='robe_top' and f=='down': continue
          su,sv,sw,sh=src[f]; mirror=part in ('leftArm','leftLeg')
          flip=mirror != (f in ('east','west') and part not in ('head','villager_nose'))
          image=vanilla if mat=='nose' else garment
          px=image.getpixel((min(63,int(su+(1-u if flip else u)*sw)),min(63,int(sv+v*sh))))
          if not px[3] or (mat!='nose' and mask>=.12): continue
          tex.putpixel((x0+ix,y0+iy),px)
          continue
        if mat=='base':
          su,sv,sw,sh=src[f]; image=vanilla if mat=='base' else garment
          mirror_limb=part in ('leftArm','leftLeg')
          mirror_side=f in ('east','west') and part != 'head'
          source_u=(1-u) if mirror_limb != mirror_side else u
          px=image.getpixel((min(63,int(su+source_u*sw)),min(63,int(sv+v*sh))))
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
        # На B циан встроен в UV передней грани ткани: физически не висит в воздухе.
        on_lobe=(part=='collector_lobe_1' and mat=='flesh' and f=='north' and
          (math.hypot(u-.52,v-.50)<.16 or any(near_segment(a,b,.07) for a,b in nerve_paths)))
        embedded_cyan=embedded_cyan or on_lobe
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
  bodypart=next(b for b in bones if b['name']==part_name);basepart=bodypart['cubes'][0];outer=bodypart['cubes'][1]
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
  outer=next(b for b in bones if b['name']==part_name)['cubes'][1]
  masks={}
  for f in faces:
   uv=outer['uv'][f];x,y=uv['uv'];w,h=uv['uv_size']
   masks[f]=gr.np.asarray(tex.getchannel('A').crop((x,y,x+w,y+h)))>0
   for j in range(h):
    for i in range(w):
     if masks[f][j,i]:
      debug_mask.putpixel((x+i,y+j),(255,255,255,255))
      b=next(b for b in bones if b['name']==part_name)
      if part_name in ('rightArm','leftArm'):
       cx,cy=b['cubes'][2]['uv'][f]['uv'];tex.putpixel((cx+i,cy+j),(0,0,0,0))
      if part_name=='body' and f in ('north','south','east','west'):
       uv=next(b for b in bones if b['name']=='villager_robe_top')['cubes'][0]['uv'][f]
       cx,cy=uv['uv'];tex.putpixel((cx+i,cy+j),(0,0,0,0))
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
 action='claw' if var=='a' else 'consume'
 for col,(key,phase,label) in enumerate([('idle',.25,'IDLE'),('walk',.25,'WALK'),(action,.52 if var=='a' else .73,action.upper()),('death',1.0,'DEATH')]):
    clip=clips[f'animation.infected_zombie_villager_{var}.{key}']; pose={}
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

manifest=[make('a'),make('b')]
(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
# Превью остаётся автономным; общий вьюер взят из проекта и использует собственный кеш-ключ.
for n in ('three.module.js','OrbitControls.js','entity.js'): shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ЗОМБИ-ЖИТЕЛЬ — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Два зомби-жителя · анимированный просмотр').replace('#ff5c39','#00ffff').replace('src="./entity.js"','src="./entity.js?v=villager-r4"')
h=h.replace('В самих ассетах\n    угасание геометрическое (scale светящихся костей), поэтому по умолчанию выключено.', 'Это опция песочницы; автоматическое угасание в ассетах не задано.')
h=h.replace('    · <a href="./index.html">Нексус (старая витрина)</a>', '')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';s=js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'")
s=s.replace('new THREE.AmbientLight(0x9a8a90, 0.62)', 'new THREE.AmbientLight(0xc7bdc2, 1.05)').replace('new THREE.DirectionalLight(0x7a8aff, 0.42)', 'new THREE.DirectionalLight(0xd2c8cc, 0.85)')
s=s.replace('o.textContent = `${m.name} · ${m.cubes} кубов${m.clips.length ? \'\' : \' (статика)\'}`;', 'o.textContent = (m.name.endsWith(\'_a\') ? \'A — Искажённая сирена\' : m.name.endsWith(\'_b\') ? \'B — Трофический коллектор\' : \'—\') + ` · ${m.cubes} кубов`;')
s=s.replace('const u0 = uv.getX(idx), v0 = uv.getY(idx);', 'const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);')
s=s.replace('${name}.animation.json`','${name}.animation.json?v=villager-r4`')
s=s.replace('${name}.geo.json`','${name}.geo.json?v=villager-r4`').replace('${name}.png`','${name}.png?v=villager-r4`').replace('${name}_glowmask.png`','${name}_glowmask.png?v=villager-r4`').replace("fetch('./models.json')","fetch('./models.json?v=villager-r4')")
s=s.replace('сетка 20 fps','ключи 24/с')
js.write_text(s)
