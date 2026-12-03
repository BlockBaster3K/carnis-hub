#!/usr/bin/env python3
"""Recreate the bulb floor fallback using the runtime baker's quad conventions."""
import json
import re
from pathlib import Path
from zipfile import ZipFile

root = Path(__file__).resolve().parent
package = root.parents[1] / '4.8.1/project-4.8.1-clean.zip'
assets = 'src/main/resources/assets/carnis/models/block/'
java = 'src/main/java/com/carnis/mod/client/renderer/FleshBulbEmissiveGeometry.java'
output = root / 'overlay' / java
floor_model = root / 'overlay' / assets / 'flesh_bulb_floor.json'
faces = ('up', 'down', 'north', 'south', 'east', 'west')


def bake(model, scale):
    quads = []
    for element in model['elements']:
        assert 'rotation' not in element
        x1,y1,z1 = [float(x)/16 for x in element['from']]
        x2,y2,z2 = [float(x)/16 for x in element['to']]
        positions = {
            'up': ([(x1,y2,z1),(x1,y2,z2),(x2,y2,z2),(x2,y2,z1)],(0,1,0)),
            'down': ([(x1,y1,z2),(x1,y1,z1),(x2,y1,z1),(x2,y1,z2)],(0,-1,0)),
            'north': ([(x2,y2,z1),(x2,y1,z1),(x1,y1,z1),(x1,y2,z1)],(0,0,-1)),
            'south': ([(x1,y2,z2),(x1,y1,z2),(x2,y1,z2),(x2,y2,z2)],(0,0,1)),
            'east': ([(x2,y2,z2),(x2,y1,z2),(x2,y1,z1),(x2,y2,z1)],(1,0,0)),
            'west': ([(x1,y2,z1),(x1,y1,z1),(x1,y1,z2),(x1,y2,z2)],(-1,0,0)),
        }
        for face in faces:
            if face not in element['faces']:
                continue
            data = element['faces'][face]
            assert 'rotation' not in data and len(data['uv']) == 4
            u1,v1,u2,v2 = [float(x)/scale for x in data['uv']]
            points, normal = positions[face]
            q = []
            for (x,y,z),(u,v) in zip(points,[(u1,v1),(u1,v2),(u2,v2),(u2,v1)]):
                q.extend([x + normal[0]*0.0025, y + normal[1]*0.0025,
                          z + normal[2]*0.0025, u, v])
            q.extend(normal); quads.append(q)
    return quads


def extract(source, name):
    part = source.split('public static final float[][] ' + name + ' = {',1)[1].split('\n    };',1)[0]
    return [[float(n) for n in re.findall(r'[-+]?\d+\.\d+',row)]
            for row in re.findall(r'\{([^{}]+)\}',part)]


if __name__ == "__main__":
    with ZipFile(package) as archive:
        original = archive.read(java).decode()
        for name, filename in [('HANGING','flesh_bulb.json'),('FLOOR','flesh_bulb_floor.json')]:
            expected = extract(original, name)
            calculated = bake(json.loads(archive.read(assets+filename)),32)
            assert len(expected)==len(calculated), name
            for index,(a,b) in enumerate(zip(expected,calculated)):
                assert len(a)==len(b)==23 and all(abs(x-y)<0.0000011 for x,y in zip(a,b)), (name,index)
        floor = bake(json.loads(floor_model.read_text()),16)
        start = original.index('    public static final float[][] FLOOR = {')
        end = original.index('\n    };',start)+len('\n    };')
        lines=['    public static final float[][] FLOOR = {']
        for quad in floor:
            lines.append('        { '+', '.join(f'{v:.6f}F' for v in quad)+' },')
        lines.append('    };')
        updated = original[:start]+'\n'.join(lines)+original[end:]
        updated=updated.replace('при замене модели художником\n * обновляется рантайм-путь автоматически, таблицы — только вручную.',
                                'при замене модели художником\n * обновляется рантайм-путь автоматически; floor-таблица обновлена для anchor-fix.')
        output.write_text(updated)
        print('Verified 4.8.1 hanging/floor fallback against runtime conventions; regenerated',len(floor),'floor quads')
