import sys, math
sys.path.insert(0, '04-artist/tools')
import geo_render as gr
from PIL import Image, ImageDraw, ImageFont
ART = '04-artist'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def font(s):
    try: return ImageFont.truetype(FONT, s)
    except Exception: return None


def load(n):
    b, c, _ = gr.load_geo(f'{ART}/models/{n}.geo.json')
    tex = Image.open(f'{ART}/textures/{n}.png').convert('RGBA')
    glow = Image.open(f'{ART}/textures/{n}_glowmask.png').convert('RGBA')
    return b, c, tex, glow


def render(b, c, tex, glow, yaw, canvas, ppu, anim=None):
    return gr.render_model(b, c, tex, glow, yaw_deg=yaw, canvas=canvas, px_per_unit=ppu, glow_boost=1.0, anim=anim, gecko=True).convert('RGB')


def action_pose(n):
    if n == 'all_seeing_eye': return {'eyeball': {'rotation': [0, 22, 0]}, 'eyelid_upper': {'rotation': [20, 0, 0]}}
    if n == 'watch_needle': return {'seg_3': {'rotation': [4, 0, 4]}, 'tip': {'rotation': [6, 0, 0]}}
    if n == 'barbed_whip': return {f'tendril_{i}': {'rotation': [-70, 0, 0]} for i in range(1, 6)}
    if n == 'hive_sentinel': return {f'flap_{i}': {'rotation': [-30, 0, 0]} for i in range(4)}
    return None


CFG = {'all_seeing_eye': (40, 'ALL_SEEING_EYE — 31 cubes | stalk + bone-rim orbit + eyeball + 3 lids | jar palette + iris'),
       'watch_needle': (46, 'WATCH_NEEDLE — 28 cubes, 12x12x40 | chitin cone + 4-seg needle + 3 antennae + tendons'),
       'barbed_whip': (40, 'BARBED_WHIP — 27 cubes | sphincter crater + 5 tendrils w/ bone hooks | thorn_whip palette'),
       'hive_sentinel': (40, 'HIVE_SENTINEL — 36 cubes | nozzle + 4 three-seg chitin shield flaps | sentinel palette')}
S = 230; cols = 4
for n, (fit, title) in CFG.items():
    b, c, tex, glow = load(n); ppu = S / fit
    views = [render(b, c, tex, glow, y, S, ppu) for y in (20, 90, 160, 230, 300)]
    act = render(b, c, tex, glow, 200, S, ppu, anim=action_pose(n))
    gp = glow.resize((S, S), Image.NEAREST).convert('RGB')
    panels = views + [act, gp]; labels = ['yaw 20', 'yaw 90', 'yaw 160', 'yaw 230', 'yaw 300', 'ACTION pose', 'emissive CYAN #00FFFF']
    rows = (len(panels) + cols - 1) // cols; lab = 24
    sheet = Image.new('RGB', (cols * S, rows * (S + lab) + 34), (14, 12, 18)); d = ImageDraw.Draw(sheet)
    d.text((8, 8), title, fill=(235, 225, 225), font=font(13))
    for i, im in enumerate(panels):
        x = (i % cols) * S; y = 34 + (i // cols) * (S + lab); sheet.paste(im, (x, y)); d.text((x + 6, y + S + 4), labels[i], fill=(180, 220, 225), font=font(11))
    sheet.save(f'{ART}/previews/{n}_preview.png'); print(n, 'preview', sheet.size)
OV = Image.new('RGB', (4 * 300, 340), (14, 12, 18)); d = ImageDraw.Draw(OV)
d.text((8, 8), 'CARNIS MASTER OVERHAUL — STEP 2 (bio-turrets) | jar v3.18.0 palettes | ALL glow CYAN | D5 0/0 x4 | alpha 0/255 | shade OK', fill=(235, 225, 225), font=font(13))
for i, n in enumerate(['all_seeing_eye', 'watch_needle', 'barbed_whip', 'hive_sentinel']):
    b, c, tex, glow = load(n); im = render(b, c, tex, glow, 200, 300, 300 / CFG[n][0])
    OV.paste(im, (i * 300, 34)); d.text((i * 300 + 8, 318), n, fill=(180, 220, 225), font=font(13))
OV.save(f'{ART}/previews/master_overhaul_step2_overview.png'); print('overview', OV.size)
