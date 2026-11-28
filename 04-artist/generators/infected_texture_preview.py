#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Before/after витрина перекраски 8 инфицированных текстур под BASELINE_PALETTE.
BEFORE — оригинал jar (A: 3.10.1, _b: 3.9.0); AFTER — исправленная (04-artist/textures).
Рендер idle t=0 в конвенции GeckoLib 4.4.4. Выход: previews/infected_texture_before_after.png."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo_render as gr, infected_patch as P
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = {'infected_zombie','infected_skeleton','infected_spider','infected_creeper'}
ALL = ['infected_zombie','infected_zombie_b','infected_skeleton','infected_skeleton_b',
       'infected_spider','infected_spider_b','infected_creeper','infected_creeper_b']
def font(sz):
    try: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', sz)
    except Exception: return ImageFont.load_default()
def main():
    C=230; LAB=30
    sheet=Image.new('RGB',(C*4,(C+LAB)*4),(14,12,18)); d=ImageDraw.Draw(sheet)
    for i,n in enumerate(ALL):
        bones,cubes,desc=gr.load_geo(f'{ROOT}/models/{n}.geo.json')
        src='/tmp/infected_tex_3101' if n in A else '/tmp/infected_tex'
        anim=json.load(open(f'{ROOT}/animations/{n}.animation.json'))['animations']
        pose=P.sample_anim(anim[f'animation.{n}.idle'],0.0)
        ot=Image.open(f'{src}/{n}.png').convert('RGBA'); og=Image.open(f'{src}/{n}_glowmask.png').convert('RGBA')
        nt=Image.open(f'{ROOT}/textures/{n}.png').convert('RGBA'); ng=Image.open(f'{ROOT}/textures/{n}_glowmask.png').convert('RGBA')
        before=gr.render_model(bones,cubes,ot,og,yaw_deg=35,canvas=C,px_per_unit=C/34,glow_boost=1.0,anim=pose,gecko=True).convert('RGB')
        after=gr.render_model(bones,cubes,nt,ng,yaw_deg=35,canvas=C,px_per_unit=C/34,glow_boost=1.0,anim=pose,gecko=True).convert('RGB')
        row=i//2; pair=i%2; x0=pair*2*C; y0=row*(C+LAB)
        sheet.paste(before,(x0,y0)); sheet.paste(after,(x0+C,y0))
        d.text((x0+6,y0+C+4),f"{n.replace('infected_','')} · BEFORE",fill=(200,150,150),font=font(13))
        d.text((x0+C+6,y0+C+4),"AFTER · 7-color BASELINE",fill=(150,210,160),font=font(13))
    sheet.save(f'{ROOT}/previews/infected_texture_before_after.png')
    print("before/after:", sheet.size)
if __name__=='__main__':
    main()
