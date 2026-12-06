#!/usr/bin/env python3
"""Структурные проверки зимогора A/B и отдельной баллисты; не заменяют игровой тест."""
import json, subprocess, sys, tempfile
from itertools import combinations
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'04-artist/tools'))
import geo_render as gr
p=root/'04-artist/deliverables/Infected_Stray_AB_WIP'
for variant in 'ab':
    name='infected_stray_'+variant
    geo=json.loads((p/'models'/f'{name}.geo.json').read_text())
    g=geo['minecraft:geometry'][0]; bones=g['bones']; byname={b['name']:b for b in bones}
    assert len(byname['head']['cubes'])==3, 'голова: только базовый куб и два плоских слоя'
    assert all(x not in byname for x in ('ballista_stock','ballista_socket','frost_arrow_shaft','frost_arrow_tip'))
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
      original,_,outer=byname[part_name]['cubes']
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
    outer=byname['head']['cubes'][2]; matched=0
    for a,b,rev in edges:
      e1=edge(outer,*a);e2=edge(outer,*b)
      if rev:e2.reverse()
      for x,y in zip(e1,e2):
        c,d=atlas.getpixel(x),atlas.getpixel(y)
        assert c[3]==d[3], ('разрыв альфа-маски на ребре головы',variant,a,b,x,y)
        if c[3]:
          matched+=1
          assert max(abs(c[i]-d[i]) for i in range(3))<=3, ('разрыв цвета',variant,a,b,c,d)
    assert matched>=15, 'слишком мало покрытых стыков головы'
    assert all(n in byname for n in ('temple_growth_root','temple_growth_lobe_1','temple_growth_lobe_2'))
    assert all(byname[n]['parent']=='head' for n in ('temple_growth_root','temple_growth_lobe_1','temple_growth_lobe_2'))
    patterns=[]
    for limb in ('rightArm','leftArm','rightLeg','leftLeg'):
        cubes=byname[limb]['cubes']; assert cubes[1]['inflate']==.25 and .5<=cubes[2]['inflate']<=.505
        face=cubes[2]['uv']['north'];x,y=face['uv'];w,h=face['uv_size']
        mask=atlas.getchannel('A').crop((x,y,x+w,y+h)); assert mask.getbbox(),limb
        patterns.append(mask.tobytes())
    assert len(set(patterns))==4, 'повторяющийся рисунок конечностей'
    face=byname['head']['cubes'][2]['uv']['north'];x,y=face['uv'];w,h=face['uv_size']; assert atlas.getchannel('A').crop((x,y,x+w,y+h)).getbbox(), 'нет инфекции на голове'
    # Угол заражён не изолированной точкой: ядро покрывает стык передней и верхней граней.
    head_overlay=byname['head']['cubes'][2]
    for side in ('north','up'):
        ref=head_overlay['uv'][side]; x,y=ref['uv']; w,h=ref['uv_size']
        alpha=atlas.getchannel('A').crop((x,y,x+w,y+h))
        assert sum(1 for v in alpha.getdata() if v==255)>=15, f'{variant}: {side} corner coverage'
    # Все конечности под одним корнем; смерть — поворот целой модели, а не корпуса отдельно.
    assert byname['body']['parent']==byname['rightLeg']['parent']==byname['leftLeg']['parent']=='death_root'
    anim=json.loads((p/'animations'/f'{name}.animation.json').read_text())['animations']
    actions={'idle','walk','attack' if variant=='a' else 'shoot','hurt','death'}
    assert {k.split('.')[-1] for k in anim}==actions
    for key,clip in anim.items():
        assert clip['animation_length']>0 and set(clip['bones']).issubset(byname)
        assert any(any(any(abs(v)>0.01 for v in vec) for vec in channel.values()) for data in clip['bones'].values() for channel in data.values())
        if clip['loop']:
            for data in clip['bones'].values():
                for channel in data.values():
                    assert channel[min(channel,key=float)]==channel[max(channel,key=float)],key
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
    print(name, 'UV, цвет, лицо/слои, стыки головы, окрашенная основа, опухоль, разные конечности, клипы и контакт смерти с полом, D5 без прозрачных оболочек: OK')
weapon=p/'models/frost_spore_ballista.geo.json'; assert weapon.exists()
r=subprocess.run([sys.executable,str(root/'02-reviewer/tools/geo_pairs_d5.py'),str(weapon)],capture_output=True,text=True)
assert r.returncode==0,r.stdout[-1000:]
print('frost_spore_ballista: отдельная модель; D5 OK')
