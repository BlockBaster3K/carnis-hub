#!/usr/bin/env python3
"""Static checks of handoff, UVs, fallback geometry and render wiring. Not a game test."""
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path
from zipfile import ZipFile
from generate_fallback import bake, extract

root = Path(__file__).resolve().parent
repo = root.parents[2]
base_path = repo / '01-coder/4.8.1/project-4.8.1-clean.zip'
artist_path = repo / '04-artist/deliverables/Carnis_MeatBulb_AnchorFix_HANDOFF.zip'
overlay = root / 'overlay'
asset = 'src/main/resources/assets/carnis/'
java = 'src/main/java/com/carnis/mod/client/renderer/'
assert hashlib.sha256(artist_path.read_bytes()).hexdigest() == '63861a171956b509ef699cb22c47bd1965c30fa6456a95dbea4b5a07ec038ea6'


def rgba_png(data):
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    i=8; compressed=b''; hdr=None
    while i < len(data):
        size=struct.unpack('>I',data[i:i+4])[0]; kind=data[i+4:i+8]; chunk=data[i+8:i+8+size]
        crc=struct.unpack('>I',data[i+8+size:i+12+size])[0]
        assert zlib.crc32(kind+chunk)&0xffffffff==crc
        if kind==b'IHDR': hdr=struct.unpack('>IIBBBBB',chunk)
        if kind==b'IDAT': compressed+=chunk
        i+=12+size
        if kind==b'IEND': break
    w,h,depth,color,compression,filter_method,interlace=hdr
    assert (depth,color,compression,filter_method,interlace)==(8,6,0,0,0)
    raw=zlib.decompress(compressed); stride=w*4; rows=[]; prev=[0]*stride; k=0
    for _ in range(h):
        mode=raw[k]; k+=1; current=list(raw[k:k+stride]); k+=stride
        for x in range(stride):
            a=current[x-4] if x>=4 else 0; b=prev[x]; c=prev[x-4] if x>=4 else 0
            p=a+b-c; pa,pb,pc=abs(p-a),abs(p-b),abs(p-c)
            predict={0:0,1:a,2:b,3:(a+b)//2,4:a if pa<=pb and pa<=pc else b if pb<=pc else c}[mode]
            current[x]=(current[x]+predict)&255
        rows.append(current);prev=current
    return w,h,[tuple(row[x:x+4]) for row in rows for x in range(0,stride,4)]

with ZipFile(base_path) as base, ZipFile(artist_path) as artist:
    manifest=artist.read('MANIFEST.txt').decode().splitlines()
    entries=[line.split('  ',1) for line in manifest if re.match(r'^[a-f0-9]{64}  ',line)]
    assert {name for _,name in entries} | {'MANIFEST.txt'} == {n for n in artist.namelist() if not n.endswith('/')}
    for digest,name in entries: assert hashlib.sha256(artist.read(name)).hexdigest() == digest, name
    raw=artist.read('assets/carnis/models/block/flesh_bulb_floor.json')
    assert hashlib.sha256(raw).hexdigest() == '4ccdb847ee57f117a9d35ec58023d8438fd25528db1efca5611bfe1f05e6ef76'
    incoming=json.loads(raw); floor=json.loads((overlay/asset/'models/block/flesh_bulb_floor.json').read_text())
    assert floor['parent']=='minecraft:block/block' and floor['textures']==incoming['textures']
    assert len(floor['elements'])==len(incoming['elements'])==7
    for original,converted in zip(incoming['elements'],floor['elements']):
        assert original['from']==converted['from'] and original['to']==converted['to']
        assert 'rotation' not in original and original['faces'].keys()==converted['faces'].keys()
        for face in original['faces']:
            a,b=original['faces'][face],converted['faces'][face]
            assert 'rotation' not in a and a['texture']==b['texture']
            assert all(abs(u/32-v/16)<1e-9 for u,v in zip(a['uv'],b['uv']))
            assert all(0<=v<=16 for v in b['uv'])
    body=floor['elements'][2]; assert body['from']==[6.0,3.0,6.0] and body['to']==[10.0,6.5,10.0]
    assert body['faces']['up']['uv']==[6.0,6.0,10.0,10.0]
    blocks=json.loads(base.read(asset+'blockstates/flesh_bulb.json'))['variants']
    for hanging in ('true','false'):
        for pulsing in ('true','false'):
            v=blocks[f'hanging={hanging},pulsing={pulsing}']; assert list(v)==['model']
            assert v['model']==('carnis:block/flesh_bulb' if hanging=='true' else 'carnis:block/flesh_bulb_floor')
    assert json.loads(base.read(asset+'models/item/flesh_bulb.json'))['parent']=='carnis:block/flesh_bulb_floor'
    assert asset+'models/block/flesh_bulb_floor_pulse.json' not in base.namelist()
    assert not (overlay/'src/main/resources/assets/carnis/textures').exists()
    e=base.read(asset+'textures/block/flesh_bulb_e.png'); assert e==artist.read('assets/carnis/textures/block/flesh_bulb_e.png')
    assert e==base.read(asset+'textures/block/flesh_bulb_glowmask.png')
    w,h,pixels=rgba_png(e); assert (w,h)==(32,32)
    visible=[(i%w,i//w,p) for i,p in enumerate(pixels) if p[3]]
    assert len(visible)==17 and all(p==(0,255,255,255) for x,y,p in visible)
    assert all(p[3] in (0,255) for p in pixels)
    assert {(x,y) for x,y,p in visible} == {(16,y) for y in range(12,21)} | {(x,16) for x in range(12,21)}
    # Current ceiling differs from handoff only by an existing texture_size metadata field.
    ca=json.loads(artist.read('assets/carnis/models/block/flesh_bulb.json'))
    cb=json.loads(base.read(asset+'models/block/flesh_bulb.json'));cb.pop('texture_size',None);assert ca==cb
    for path in ['blockstates/flesh_bulb.json','models/block/flesh_bulb.json','models/item/flesh_bulb.json']:
        assert not (overlay/asset/path).exists()
    original_geo=base.read(java+'FleshBulbEmissiveGeometry.java').decode()
    geometry=(overlay/java/'FleshBulbEmissiveGeometry.java').read_text()
    assert extract(original_geo,'HANGING') == extract(geometry,'HANGING')
    actual=extract(geometry,'FLOOR'); expected=bake(floor,16)
    assert len(actual)==len(expected)==42
    assert all(len(a)==len(b)==23 and all(abs(x-y)<0.0000011 for x,y in zip(a,b)) for a,b in zip(actual,expected))
    renderer=(overlay/java/'FleshBulbEmissiveRenderer.java').read_text()
    assert 'getOffset(level, be.getBlockPos())' in renderer and 'pose.translate(offset.x, offset.y, offset.z)' in renderer
    assert 'pose.pushPose()' in renderer and 'pose.popPose()' in renderer and 'GlowLight.alpha' in renderer
    baker=(overlay/java/'FleshBulbEmissiveBaker.java').read_text()
    assert 'FLOOR_MODEL_UV = 16.0F' in baker and 'LEGACY_HANG_UV = 32.0F' in baker
    assert baker.count('"textures/block/flesh_bulb_e.png"')==2
print('Handoff hashes, model geometry/UV, 4 variants, binary cyan cross, fallback and offset wiring: OK')
print('Static checks only: no Java compilation, Minecraft rendering, screenshots, or gameplay tests')
