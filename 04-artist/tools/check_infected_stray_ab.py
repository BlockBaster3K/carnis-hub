#!/usr/bin/env python3
"""Структурные проверки зимогора A/B и отдельной баллисты; не заменяют игровой тест."""
import json, subprocess, sys, tempfile
from itertools import combinations
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[2]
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
    patterns=[]
    for limb in ('rightArm','leftArm','rightLeg','leftLeg'):
        cubes=byname[limb]['cubes']; assert cubes[1]['inflate']==.25 and .5<=cubes[2]['inflate']<=.505
        face=cubes[2]['uv']['north'];x,y=face['uv'];w,h=face['uv_size']
        mask=atlas.getchannel('A').crop((x,y,x+w,y+h)); assert mask.getbbox(),limb
        patterns.append(mask.tobytes())
    assert len(set(patterns))==4, 'повторяющийся рисунок конечностей'
    face=byname['head']['cubes'][2]['uv']['north'];x,y=face['uv'];w,h=face['uv_size']; assert atlas.getchannel('A').crop((x,y,x+w,y+h)).getbbox(), 'нет инфекции на голове'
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
    # Отдельная диагностика с исключением прозрачных оболочек.
    for b in bones[:6]: b['cubes']=b['cubes'][:1]
    with tempfile.NamedTemporaryFile(mode='w',suffix='.json') as f:
        json.dump(geo,f);f.flush();r=subprocess.run([sys.executable,str(root/'02-reviewer/tools/geo_pairs_d5.py'),f.name],capture_output=True,text=True)
        assert r.returncode==0,r.stdout[-1000:]
    print(name, 'UV, цвет, лицо/слои, разные конечности, клипы, D5 без прозрачных оболочек: OK')
weapon=p/'models/frost_spore_ballista.geo.json'; assert weapon.exists()
r=subprocess.run([sys.executable,str(root/'02-reviewer/tools/geo_pairs_d5.py'),str(weapon)],capture_output=True,text=True)
assert r.returncode==0,r.stdout[-1000:]
print('frost_spore_ballista: отдельная модель; D5 OK')
