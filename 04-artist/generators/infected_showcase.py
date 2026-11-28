#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Витрина 8 инфицированных мобов (патч 3.9.2 + апгрейд анимаций): рендер idle→walk→attack
в ТОЧНОЙ конвенции GeckoLib 4.4.4 (gecko=True). Текстуры A — jar 3.10.1, _b — jar 3.9.0;
глоумаска zombie_b — исправленная (свечение снято с ткани рубахи, узлы горят).
Выход: previews/infected_all8_animated.gif (4×2 дашборд) + infected_all8_sheet.png (поза удара)."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo_render as gr
import infected_patch as P

NAMES = ['infected_zombie', 'infected_zombie_b', 'infected_skeleton', 'infected_skeleton_b',
         'infected_spider', 'infected_spider_b', 'infected_creeper', 'infected_creeper_b']
TEX = '/tmp/infected_tex'          # _b variants (3.9.0)
TEX_A = '/tmp/infected_tex_3101'   # A variants (3.10.1)
TEX_FIX = f'{ROOT}/textures'       # исправленные текстуры/маски
A_SET = {'infected_zombie', 'infected_skeleton', 'infected_spider', 'infected_creeper'}

def font(sz):
    try: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', sz)
    except Exception: return ImageFont.load_default()

def load(n):
    bones, cubes, desc = gr.load_geo(f'{ROOT}/models/{n}.geo.json')
    texdir = TEX_A if n in A_SET else TEX
    tex = Image.open(f'{texdir}/{n}.png').convert('RGBA')
    glowpath = f'{TEX_FIX}/{n}_glowmask.png' if os.path.exists(f'{TEX_FIX}/{n}_glowmask.png') else f'{texdir}/{n}_glowmask.png'
    glow = Image.open(glowpath).convert('RGBA')
    anim = json.load(open(f'{ROOT}/animations/{n}.animation.json'))['animations']
    idle = anim[f'animation.{n}.idle']; walk = anim[f'animation.{n}.walk']; attack = anim[f'animation.{n}.attack']
    return bones, cubes, tex, glow, idle, walk, attack

def render_pose(bones, cubes, tex, glow, anim_def, t, cell, yaw=35.0):
    pose = P.sample_anim(anim_def, t)
    im = gr.render_model(bones, cubes, tex, glow, yaw_deg=yaw, canvas=cell,
                         px_per_unit=cell/34.0, glow_boost=1.0, anim=pose, gecko=True)
    return im.convert('RGB')

def main():
    data = {n: load(n) for n in NAMES}
    # ── static contact sheet: поза удара (кульминация attack) ──
    C = 300; LAB = 34
    sheet = Image.new('RGB', (C*4, (C+LAB)*2), (14, 12, 18))
    d = ImageDraw.Draw(sheet)
    for i, n in enumerate(NAMES):
        bones, cubes, tex, glow, idle, walk, attack = data[n]
        T = attack.get('animation_length', 0.6)
        im = render_pose(bones, cubes, tex, glow, attack, 0.48*T, C)
        x = (i % 4)*C; y = (i//4)*(C+LAB)
        sheet.paste(im, (x, y))
        d.text((x+8, y+C+6), n.replace('infected_', ''), fill=(225, 215, 215), font=font(17))
        d.text((x+8, y+C+22), 'attack strike · GeckoLib FK', fill=(150, 140, 150), font=font(11))
    sheet.save(f'{ROOT}/previews/infected_all8_sheet.png')
    print('sheet:', sheet.size)

    # ── animated grid GIF: idle (0..1.5) -> walk (1.5..3.0) -> attack (3.0..4.5) ──
    C = 240; LAB = 30; FPS = 12; DUR = 4.5
    frames = []
    nfr = int(DUR*FPS)
    for fr in range(nfr):
        t = fr/FPS
        phase = 'IDLE' if t < 1.5 else ('WALK' if t < 3.0 else 'ATTACK')
        grid = Image.new('RGB', (C*4, (C+LAB)*2 + 26), (14, 12, 18))
        gd = ImageDraw.Draw(grid)
        gd.text((10, 5), f'infected mobs · patch 3.9.2 · {phase} · upgraded anims · GeckoLib 4.4.4',
                fill=(235, 225, 225), font=font(15))
        for i, n in enumerate(NAMES):
            bones, cubes, tex, glow, idle, walk, attack = data[n]
            if phase == 'IDLE':
                ad = idle; lt = t % max(idle.get('animation_length', 2.0), 0.1)
            elif phase == 'WALK':
                ad = walk; lt = (t-1.5) % max(walk.get('animation_length', 1.0), 0.1)
            else:
                ad = attack; lt = min(t-3.0, attack.get('animation_length', 0.6))
            im = render_pose(bones, cubes, tex, glow, ad, lt, C)
            x = (i % 4)*C; y = 26 + (i//4)*(C+LAB)
            grid.paste(im, (x, y))
            gd.text((x+6, y+C+4), n.replace('infected_', ''), fill=(215, 205, 205), font=font(14))
        frames.append(grid)
    frames[0].save(f'{ROOT}/previews/infected_all8_animated.gif', save_all=True,
                   append_images=frames[1:], duration=int(1000/FPS), loop=0, optimize=True)
    print('gif:', frames[0].size, f'{nfr} frames')

if __name__ == '__main__':
    main()
