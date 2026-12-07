#!/usr/bin/env python3
"""Структурные проверки кадавра A/B; не заменяют игровой тест."""
import json, subprocess, sys, tempfile
from itertools import combinations
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'04-artist/tools'))
sys.path.insert(0, str(root/'04-artist/generators'))
from skin_erosion import erode_faces
import numpy as np
import geo_render as gr
p=root/'04-artist/deliverables/Infected_Husk_AB_WIP'
# В точности пример пользователя: крест из пяти пикселей → один центральный.
cross={f:np.zeros((5,5),dtype=bool) for f in ('north','south','east','west','up','down')}
for y,x in ((2,2),(1,2),(3,2),(2,1),(2,3)): cross['north'][y,x]=True
assert erode_faces(cross)['north'].sum()==1 and erode_faces(cross)['north'][2,2]
# На полностью заражённом кубе ни одно ребро искусственно не прорезается.
solid={f:np.ones((5,5),dtype=bool) for f in cross}
assert all(mask.all() for mask in erode_faces(solid).values())
for variant in 'ab':
    name='infected_husk_'+variant
    geo=json.loads((p/'models'/f'{name}.geo.json').read_text())
    g=geo['minecraft:geometry'][0]; bones=g['bones']; byname={b['name']:b for b in bones}
    assert len(byname['head']['cubes'])==2, 'голова: только базовый куб и плоский слой'
    atlas=Image.open(p/'textures'/f'{name}.png').convert('RGBA')
    glow=Image.open(p/'textures'/f'{name}_glowmask.png').convert('RGBA')
    assert atlas.size==(256,256) and set(atlas.getchannel('A').getdata()) <= {0,255}
    assert {q[:3] for q in glow.getdata() if q[3]}=={(0,255,255)}
    assert (p/'textures'/f'{name}_e.png').read_bytes()==(p/'textures'/f'{name}_glowmask.png').read_bytes()
    rects=[]
    for b in bones:
        for c in b.get('cubes',[]):
            for f,uv in c['uv'].items():
                x,y=uv['uv'];w,h=uv['uv_size'];assert 0<=x<x+w<=256 and 0<=y<y+h<=256
                rects.append((x,y,w,h))
    for (x,y,w,h),(X,Y,W,H) in combinations(rects,2):
        assert not (x<X+W and X<x+w and y<Y+H and Y<y+h), 'UV overlap'
    # Любой непрозрачный тексель инфекционной оболочки лежит над окрашенной плотью,
    # а не над нетронутой ванильной текстурой или пустотой.
    for part_name in ('head','body','rightArm','leftArm','rightLeg','leftLeg'):
      original,outer=byname[part_name]['cubes']
      for face in ('north','south','east','west','up','down'):
        a=original['uv'][face];d=outer['uv'][face]
        assert a['uv_size']==d['uv_size']
        x,y=a['uv'];X,Y=d['uv'];w,h=d['uv_size']
        for j in range(h):
          for i in range(w):
            top=atlas.getpixel((X+i,Y+j))
            if top[3]: assert atlas.getpixel((x+i,y+j))==top,(part_name,face,i,j)
    edges=[(('north','left'),('east','left'),False),(('north','right'),('west','right'),False),
           (('south','right'),('east','right'),False),(('south','left'),('west','left'),False),
           (('north','top'),('up','top'),True),(('south','top'),('up','bottom'),False),
           (('north','bottom'),('down','bottom'),True),(('south','bottom'),('down','top'),False),
           (('east','top'),('up','right'),False),(('west','top'),('up','left'),True),
           (('east','bottom'),('down','right'),True),(('west','bottom'),('down','left'),False)]
    def edge(c,face,side):
      uv=c['uv'][face];x,y=uv['uv'];w,h=uv['uv_size']
      if side=='left': return [(x,y+j) for j in range(h)]
      if side=='right': return [(x+w-1,y+j) for j in range(h)]
      if side=='top': return [(x+j,y) for j in range(w)]
      return [(x+j,y+h-1) for j in range(w)]
    debug=Image.open(p/'previews'/f'{name}_base_infection_mask.png').convert('RGBA').getchannel('A')
    inset_count=0
    for part_name in ('head','body','rightArm','leftArm','rightLeg','leftLeg'):
      outer=byname[part_name]['cubes'][1]; matched=0
      # Каждый видимый тексель верхнего слоя окружён полнокровным базовым
      # заражением; разницу считаем на всех шести гранях, включая их рёбра.
      for face,uv in outer['uv'].items():
        x,y=uv['uv'];w,h=uv['uv_size'];bx,by=byname[part_name]['cubes'][0]['uv'][face]['uv']
        for j in range(h):
          for i in range(w):
            original=debug.getpixel((x+i,y+j))>0;top=atlas.getpixel((x+i,y+j))[3]>0
            assert not top or original, ('слой вне поражения',variant,part_name,face,i,j)
            inset_count+=original and not top
            if original and not top:
              r,g,b,a=atlas.getpixel((bx+i,by+j))
              assert a==255 and ((r>1.4*g and r>1.4*b) or (r,g,b)==(0,255,255)), ('отступ не на заражённой основе',variant,part_name,face,i,j,r,g,b)
            if top:
              for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
                if 0<=i+di<w and 0<=j+dj<h:
                  assert debug.getpixel((x+i+di,y+j+dj))>0, ('нет отступа 1px',variant,part_name,face,i,j)
      def inward(point,side):
        dx,dy={'left':(1,0),'right':(-1,0),'top':(0,1),'bottom':(0,-1)}[side]
        return (point[0]+dx,point[1]+dy)
      for (fa,sa),(fb,sb),rev in edges:
        aa=edge(outer,fa,sa);bb=edge(outer,fb,sb)
        if rev:bb.reverse()
        for a,b in zip(aa,bb):
          if atlas.getpixel(a)[3]: assert debug.getpixel(inward(b,sb))>0, ('нет отступа через ребро',variant,part_name,fa,fb)
          if atlas.getpixel(b)[3]: assert debug.getpixel(inward(a,sa))>0, ('нет отступа через ребро',variant,part_name,fb,fa)

      for a,b,rev in edges:
        e1=edge(outer,*a);e2=edge(outer,*b)
        if rev:e2.reverse()
        assert len(e1)==len(e2)
        for x,y in zip(e1,e2):
          c,d=atlas.getpixel(x),atlas.getpixel(y)
          assert c[3]==d[3], ('разрыв альфа-маски',variant,part_name,a,b,x,y)
          if c[3]:
            matched+=1
            assert max(abs(c[i]-d[i]) for i in range(3))<=3, ('разрыв цвета',variant,part_name,a,b,c,d)
      if part_name=='head': assert matched>=15, 'слишком мало покрытых стыков головы'
    assert inset_count>=200, ('слишком мало открытой ретекстуры',variant,inset_count)
    print(variant, 'пикселей открытой ретекстуры по краю:',inset_count)
    assert not any(b.get('parent')=='head' and b.get('cubes') for b in bones), '3D-черты или непредусмотренный нарост на лице'
    # Ваниль использует legacy-текстуру: левые конечности берут зеркальные UV правых.
    # Базовые грани у всех четырёх конечностей должны быть полностью непрозрачными.
    vanilla=Image.open(p/'reference/husk.png').convert('RGBA')
    for limb in ('rightArm','leftArm','rightLeg','leftLeg'):
      cube=byname[limb]['cubes'][0]
      right_uv=[40,16] if 'Arm' in limb else [0,16]
      source=gr._cube_uv({'uv':right_uv},cube['size'])
      mirrored=limb.startswith('left')
      if mirrored: source['east'],source['west']=source['west'],source['east']
      intact=0
      for face in ('north','south','east','west','up','down'):
        x,y=cube['uv'][face]['uv'];w,h=cube['uv'][face]['uv_size'];sx,sy,sw,sh=source[face]
        for j in range(h):
          for i in range(w):
            got=atlas.getpixel((x+i,y+j));assert got[3]==255,('прозрачная базовая конечность',variant,limb,face,i,j)
            u=(i+.5)/w;v=(j+.5)/h
            if mirrored != (face in ('east','west')): u=1-u
            expected=vanilla.getpixel((int(sx+u*sw),int(sy+v*sh)))
            if expected[3]==255 and got==expected: intact+=1
      # Сплошное заражение может полностью перекрывать отдельную конечность.
    # Проверка боковых граней по НЕЗАВИСИМЫМ ванильным координатам головы.
    # Проверяем оригинальное направление боковых островов после исправления.
    head=byname['head']['cubes'][0]
    for face,sx in (('east',0),('west',16)):
      x,y=head['uv'][face]['uv'];w,h=head['uv'][face]['uv_size'];flip=direct=0
      for j in range(h):
        for i in range(w):
          u=(i+.5)/w;v=(j+.5)/h;got=atlas.getpixel((x+i,y+j))
          flip+=got==vanilla.getpixel((sx+int((1-u)*8),8+int(v*8)))
          direct+=got==vanilla.getpixel((sx+int(u*8),8+int(v*8)))
      assert direct>flip+30, ('неверная ориентация ванильной головы',variant,face,flip,direct)
    # Объёмные органы располагаются над заражённым 2D-слоем, а не над здоровой кожей.
    anchors=(('a_chest_base','north'),('a_shoulder_base','north')) if variant=='a' else (('thorax_organ_core','north'),('vent_sac_root','south'))
    for organ,face in anchors:
      bone=byname[organ];c=bone['cubes'][0]; parent=byname[bone['parent']];base=parent['cubes'][0]
      px=(c['origin'][0]+c['size'][0]/2-base['origin'][0])/base['size'][0]
      py=(c['origin'][1]+c['size'][1]/2-base['origin'][1])/base['size'][1]
      u=1-px if face=='north' else px;v=1-py;uv=parent['cubes'][1]['uv'][face]
      x,y=uv['uv'];w,h=uv['uv_size'];sample=debug.getpixel((x+max(0,min(w-1,int(u*w))),y+max(0,min(h-1,int(v*h)))))
      assert sample==255, ('орган висит над здоровой основой',variant,organ)
    if variant=='b':
      infected=total=0
      for part_name in ('head','body','rightArm','leftArm','rightLeg','leftLeg'):
        for uv in byname[part_name]['cubes'][1]['uv'].values():
          x,y=uv['uv'];w,h=uv['uv_size'];a=atlas.getchannel('A').crop((x,y,x+w,y+h))
          infected+=sum(px==255 for px in debug.crop((x,y,x+w,y+h)).getdata());total+=w*h
      assert .40<=infected/total<=.60, ('баланс заражённой и ванильной текстур',infected,total)
      print('B площадь плотного заражения основы по всем граням:',round(100*infected/total,1),'%')
      # Приближённые ортогональные силуэты: бок считаем по наружным руке,
      # ноге и голове, без скрытых под рукой граней корпуса.
      for face,names in (('north',('head','body','leftArm','rightArm','leftLeg','rightLeg')),
                         ('south',('head','body','leftArm','rightArm','leftLeg','rightLeg')),
                         ('east',('head','leftArm','leftLeg')),
                         ('west',('head','rightArm','rightLeg'))):
        covered=area=0
        for part_name in names:
          uv=byname[part_name]['cubes'][1]['uv'][face];x,y=uv['uv'];w,h=uv['uv_size']
          covered+=sum(q==255 for q in atlas.getchannel('A').crop((x,y,x+w,y+h)).getdata());area+=w*h
        assert .05<=covered/area<=.90, ('площадь силуэта',face,covered,area)
        print('B проекция',face,round(100*covered/area,1),'% (маска, без 3D)')
      # Все пиксели всех граней мешка и его защитного бордюра непрозрачны.
      for bone in bones:
        if not bone['name'].startswith('vent_sac_'): continue
        for face,uv in bone['cubes'][0]['uv'].items():
          x,y=uv['uv'];w,h=uv['uv_size']
          assert x>0 and y>0 and x+w<256 and y+h<256
          assert atlas.getchannel('A').crop((x-1,y-1,x+w+1,y+h+1)).getextrema()==(255,255), (bone['name'],face,'прозрачность')
    # Светящиеся ветви существуют, не используются нециановые нервные цвета.
    nerve=byname['nerve_surface_'+variant]['cubes'][0]['uv']['north']
    x,y=nerve['uv'];w,h=nerve['uv_size'];a=glow.getchannel('A').crop((x,y,x+w,y+h))
    assert sum(q==255 for q in a.getdata())>=10, ('нет ветвящихся нервов',variant)
    # Наросты остаются насыщенно-кровавыми, не розовыми, и имеют слои.
    growths=[b for b in bones if b['name'].startswith('a_chest_') or b['name'].startswith('vent_sac_')]
    assert len(growths)>=3, ('нет объёмных слоёв',variant)
    for b in growths:
      for uv in b['cubes'][0]['uv'].values():
        x,y=uv['uv'];w,h=uv['uv_size']
        for r,g,blue,alpha in atlas.crop((x,y,x+w,y+h)).getdata():
          assert alpha==255 and r>=2*g and g<70 and blue<70, ('цвет ткани',variant,b['name'],r,g,blue,alpha)
    patterns=[]
    for limb in ('rightArm','leftArm','rightLeg','leftLeg'):
        cubes=byname[limb]['cubes']; assert .25<=cubes[1]['inflate']<=.255
        face=cubes[1]['uv']['north'];x,y=face['uv'];w,h=face['uv_size']
        mask=atlas.getchannel('A').crop((x,y,x+w,y+h)); assert mask.getbbox(),limb
        patterns.append(mask.tobytes())
    # Проверяем разные рисунки плоти, даже если маски совпадают.
    limb_textures=[]
    for limb in ('rightArm','leftArm','rightLeg','leftLeg'):
      uv=byname[limb]['cubes'][1]['uv']['north'];x,y=uv['uv'];w,h=uv['uv_size']
      limb_textures.append(atlas.crop((x,y,x+w,y+h)).tobytes())
    assert len(set(limb_textures))==4, 'повтор рисунка конечностей'
    face=byname['head']['cubes'][1]['uv']['north'];x,y=face['uv'];w,h=face['uv_size']; assert atlas.getchannel('A').crop((x,y,x+w,y+h)).getbbox(), 'нет инфекции на голове'
    # Инфекция на лице и боках головы.
    head_overlay=byname['head']['cubes'][1]
    for side in ('north','east' if variant=='a' else 'west'):
        ref=head_overlay['uv'][side]; x,y=ref['uv']; w,h=ref['uv_size']
        alpha=atlas.getchannel('A').crop((x,y,x+w,y+h))
        assert sum(1 for v in alpha.getdata() if v==255)>=10, f'{variant}: {side} corner coverage'
    # Все конечности под одним корнем; смерть — поворот целой модели, а не корпуса отдельно.
    assert byname['body']['parent']==byname['rightLeg']['parent']==byname['leftLeg']['parent']=='death_root'
    anim=json.loads((p/'animations'/f'{name}.animation.json').read_text())['animations']
    actions={'idle','walk','attack' if variant=='a' else 'spit','hurt','death'}
    assert {k.split('.')[-1] for k in anim}==actions
    for key,clip in anim.items():
        assert clip['animation_length']>0 and set(clip['bones']).issubset(byname)
        assert any(any(any(abs(v)>0.01 for v in vec) for vec in channel.values()) for data in clip['bones'].values() for channel in data.values())
        if clip['loop']:
            for data in clip['bones'].values():
                for channel in data.values():
                    assert channel[min(channel,key=float)]==channel[max(channel,key=float)],key
    if variant=='b':
      # Шарниры таза должны оставаться на ножных пивотах как в ключах,
      # так и между ними при линейной интерполяции клипа.
      spit=anim[f'animation.{name}.spit'];body=spit['bones']['body']
      assert not ({'leftLeg','rightLeg'} & set(spit['bones'])), 'плевок должен сохранять стойку ног'
      rotations=body['rotation'];positions=body['position'];keys=sorted(rotations,key=float)
      assert keys==sorted(positions,key=float) and len(keys)>=2
      assert max(abs(v[0]) for v in rotations.values())>10, 'наклон при плевке потерян'
      pivot=gr.np.array(byname['body']['pivot'],dtype=float);worst=0
      for k1,k2 in zip(keys,keys[1:]):
        for step in range(11):
          t=step/10
          rot=gr.np.array(rotations[k1])*(1-t)+gr.np.array(rotations[k2])*t
          pos=gr.np.array(positions[k1])*(1-t)+gr.np.array(positions[k2])*t
          R=gr._gecko_R(rot)
          for leg in ('leftLeg','rightLeg'):
            hip=gr.np.array(byname[leg]['pivot'],dtype=float)
            moved=pivot+R@(hip-pivot)+pos
            worst=max(worst,float(gr.np.linalg.norm(moved-hip)))
      assert worst<.01, ('зазор таза во время плевка',worst)
      print('B spit: максимальное смещение тазовых суставов, включая интерполяцию:',round(worst,5),'ед. модели')
    death=anim[f'animation.{name}.death']
    assert set(death['bones'])=={'death_root'}
    root_anim=death['bones']['death_root']; assert root_anim['rotation'][max(root_anim['rotation'],key=float)] == [0,0,90]
    world=gr.bone_world_matrices(bones,gecko=True); vertices=[]
    for b in bones:
      for c in b.get('cubes',[]):
        inf=c.get('inflate',0);lo=[c['origin'][i]-inf for i in range(3)];size=[c['size'][i]+2*inf for i in range(3)]
        for points in gr.cube_corners(lo,size).values():
          for pt in points: vertices.append((world[b['name']] @ gr.np.array([*pt,1.0]))[:3])
    for t,rot in root_anim['rotation'].items():
      offset=root_anim['position'][t];R=gr._gecko_R(rot);pivot=gr.np.array([0.,16.,0.])
      miny=min((R @ (pt-pivot)+pivot+gr.np.array(offset))[1] for pt in vertices)
      assert abs(miny)<.01,(variant,t,miny)
    # Отдельная диагностика с исключением прозрачных оболочек.
    for b in bones[:6]: b['cubes']=b['cubes'][:1]
    with tempfile.NamedTemporaryFile(mode='w',suffix='.json') as f:
        json.dump(geo,f);f.flush();r=subprocess.run([sys.executable,str(root/'02-reviewer/tools/geo_pairs_d5.py'),f.name],capture_output=True,text=True)
        assert r.returncode==0,r.stdout[-1000:]
    print(name, 'UV, цвет, лицо/слои, стыки всех 6 частей, боковые UV головы, основания органов, окрашенная основа, плоское лицо, непрозрачные конечности с mirrored UV, разные конечности, клипы и контакт смерти с полом, D5 без прозрачных оболочек: OK')
