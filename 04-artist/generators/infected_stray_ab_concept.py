#!/usr/bin/env python3
"""Две статичные модели заражённого зимогора для художественного согласования."""
import json, random, sys, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[2]; P=R/'04-artist/deliverables/Infected_Stray_AB_WIP'
sys.path.insert(0,str(R/'04-artist/tools')); import geo_render as gr
for d in ['models','textures','previews','viewer']: (P/d).mkdir(parents=True,exist_ok=True)
base=json.loads((P/'reference/legacy_infected_stray.geo.json').read_text())['minecraft:geometry'][0]
# Стандартная анатомия зимогора; наследование по конечностям сохранено.
vanilla=[b for b in base['bones'] if b['name'] in ('body','head','rightArm','leftArm','rightLeg','leftLeg')]
faces=('up','down','east','west','north','south')
def uv(x,y,w=8,h=8): return {f:{'uv':[x,y],'uv_size':[w,h]} for f in faces}
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
for var in ['a','b']:
 name='infected_stray_'+var; rng=random.Random(482 if var=='a' else 836)
 tex=Image.new('RGBA',(64,128));tex.paste(Image.open(P/'reference/stray.png').convert('RGBA'),(0,0));tex.paste(Image.open(P/'reference/stray_overlay.png').convert('RGBA'),(0,32))
 pix=tex.load()
 palettes=[(89,47,51),(132,70,69),(75,104,105),(178,190,185),(0,255,255)]
 for i,col in enumerate(palettes):
  for y in range(64,80):
   for x in range(i*12,i*12+12):
    n=rng.randrange(-15,16) if i!=4 else 0; pix[x,y]=tuple(max(0,min(255,c+n)) for c in col)+(255,)
 glow=Image.new('RGBA',tex.size); gd=ImageDraw.Draw(glow);gd.rectangle((48,64,59,79),fill=(0,255,255,255))
 tex.save(P/'textures'/f'{name}.png');glow.save(P/'textures'/f'{name}_glowmask.png')
 bones=json.loads(json.dumps(vanilla));
 # На лице только двумерный ванильный рисунок; слой капюшона — стандартная прозрачная текстура.
 for b in bones:
  c=b['cubes'][0]; c.pop('inflate',None)
  layer=json.loads(json.dumps(c)); layer['uv']=[c['uv'][0],c['uv'][1]+32];layer['inflate']=0.25
  b['cubes'].append(layer)
 def add(n,parent,o,s,material,rotation=None):
  item={'name':n,'parent':parent,'pivot':[round(o[i]+s[i]/2,2) for i in range(3)],'cubes':[{'origin':o,'size':s,'uv':uv(material*12,64,10,14)}]}
  if rotation: item['rotation']=rotation
  bones.append(item)
 # Нерегулярная паразитическая ткань поверх костей и лохмотьев, лицо оставлено нетронутым.
 side=1 if var=='a' else -1
 for i in range(18):
  y=12.4+i*.62; x=side*(0.5+1.8*((i%6)/5)); z=-2.35-0.35*(i%3)
  add('torso_tendon_%02d'%i,'body',[round(x,2),round(y,2),round(z,2)],[1.2,1.0,0.8],i%2,[0,0,side*(i%3-1)*7])
 for i in range(12):
  y=13+i*.8; x=side*(1.2+0.2*(i%3));z=2.0+(i%2)*.3
  add('back_tendon_%02d'%i,'body',[round(x,2),round(y,2),z],[1.15,1.2,1.1],i%2,[0,0,side*5])
 for sideidx,limb in enumerate(['rightArm','leftArm','rightLeg','leftLeg']):
  b=next(v for v in bones if v['name']==limb); o=b['cubes'][0]['origin']; sz=b['cubes'][0]['size']
  for i in range(5 if (sideidx%2==(0 if var=='a' else 1)) else 3):
   yy=o[1]+1+i*2; xx=o[0]+(0 if sideidx%2==0 else sz[0]-0.8); zz=o[2]-0.32
   add('%s_flesh_%d'%(limb,i),limb,[xx,yy,zz],[0.9,1.45,0.75],(i+sideidx)%2,[0,0,(-1)**i*6])
 # Узлы исключительно #00FFFF, на туловище и конечностях, но не на лице.
 for i,(x,y,z,par) in enumerate([(side*1.2,20,-3.3,'body'),(side*2.3,16,-3.1,'body'),(side*1.6,22,3,'body')]):
  add('synapse_%d'%i,par,[x,y,z],[0.55,0.55,0.55],4)
 # Разные силуэты: A — обрывки спины; B — наросты на плечах и плащ.
 if var=='a':
  for i in range(8): add('frost_cloth_%d'%i,'body',[-3.8+i*.95,12.1-(i%3)*.7,2.25],[.8,3+(i%3)*.8,.45],2,[0,0,(i%3-1)*5])
  for i in range(5): add('shoulder_flesh_%d'%i,'body',[2.8+i*.5,22.1-i*.35,0],[1,1.2,1.4],1,[0,0,-15])
 else:
  for i in range(10): add('rag_back_%d'%i,'body',[-3.8+i*.75,10-(i%3)*.65,2.2],[.68,7+(i%3)*.5,.5],2,[0,0,(i%3-1)*4])
  for i in range(8): add('carapace_%d'%i,'body',[-4.8+i*.55,22.8-i*.2,-.8],[1.1,1.1,2],(i%2),[0,0,12])
 geo={'format_version':'1.12.0','minecraft:geometry':[{'description':{'identifier':'geometry.'+name,'texture_width':64,'texture_height':128,'visible_bounds_width':3,'visible_bounds_height':3.5,'visible_bounds_offset':[0,1.4,0]},'bones':bones}]}
 gp=P/'models'/f'{name}.geo.json';gp.write_text(json.dumps(geo,indent=2,ensure_ascii=False)+'\n')
 bb,cc,_=gr.load_geo(gp); img=gr.render_model(bb,cc,tex,glow,yaw_deg=35,canvas=520,px_per_unit=11,gecko=True,edges=False);bg=Image.new('RGBA',img.size,(22,20,28,255));bg.alpha_composite(img);bg.convert('RGB').save(P/'previews'/f'{name}_dashboard.png')
 (P/'animations').mkdir(exist_ok=True);(P/'animations'/f'{name}.animation.json').write_text('{"format_version":"1.8.0","animations":{}}\n')
 meta={'name':name,'cubes':len(cc),'bones':len(bb),'atlas':[64,128],'size':[1.3,2.15,1.1],'center':[0,16,0],'box_uv':False,'glow':True,'glow_color':'#00FFFF','glow_px':192,'glow_colors':['#00FFFF'],'clips':[]}
 if var=='a': manifest=[]
 manifest.append(meta);print(name,len(cc),'cubes',len(bb),'bones')
(P/'viewer/models.json').write_text(json.dumps({'models':manifest},indent=2)+'\n')
for n in ['three.module.js','OrbitControls.js','entity.js']:
 shutil.copy2(R/'04-artist/viewer'/n,P/'viewer'/n)
h=(R/'04-artist/viewer/entity.html').read_text().replace('CARNIS 3D VIEWER','ЗАРАЖЁННЫЙ ЗИМОГОР — A / B').replace('Витрина существ Улья · геометрия Bedrock 1.12.0','Статичные варианты на согласование · геометрия Bedrock 1.12.0').replace('#ff5c39','#00ffff')
(P/'viewer/index.html').write_text(h)
js=P/'viewer/entity.js';js.write_text(js.read_text().replace('0xff5c39','0x00ffff').replace("'#ff5c39'","'#00ffff'"))
