#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fx_dashboard.py — FX PREVIEW DASHBOARD (PARTICLES & FX SUITE).

Самодостаточный HTML: все PNG вшиты data:URI, внешних запросов нет.
Вкладка на каждую категорию FX + «В действии» (живая сцена на фоне Улья)
+ «Сводка» (все спрайт-шиты покадрово).

Что показывает вкладка эффекта:
  * покадровая раскладка шита, клик по кадру — стоп-кадр;
  * зацикленное проигрывание с регулировкой скорости (для FX анимация
    обязательна по ТЗ — в отличие от блоков, где она отменена);
  * режимы ДИФФУЗ / ЭМИССИВ / СВЕЧЕНИЕ (имитация fullbright 0xF000F0);
  * фон: шахматка (видна реальная альфа) или тёмный Улья;
  * числа приёмки и JSON-дескриптор частицы.

Использование:
    .venv/bin/python 04-artist/tools/fx_dashboard.py
"""
from __future__ import annotations

import base64
import json
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
import particle_fx_suite as G  # noqa: E402

ART = Path(__file__).resolve().parents[1]
SRC = ART / "textures" / "particle"
BLOCKS = ART / "textures" / "block"
PJ = ART / "particles"
OUT = ART / "viewer" / "fx.html"


def uri(p):
    if not p.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def frame_data(name, n, frames):
    """Кадры по отдельности: анимацию крутит JS, а не .mcmeta."""
    im = Image.open(SRC / f"{name}.png").convert("RGBA")
    gm = SRC / f"{name}_glowmask.png"
    g = Image.open(gm).convert("RGBA") if gm.exists() else None
    out = []
    for f in range(frames):
        fr = im.crop((0, f * n, n, (f + 1) * n))
        d = list(fr.get_flattened_data())
        vis = [p for p in d if p[3] > 0]
        c = Counter(p[:3] for p in vis)
        core = [p[:3] for p in d if p[3] == 255]
        cyan = sum(1 for p in d if p[3] > 0 and p[:3] == G.CYAN)
        out.append({
            "src": uri(SRC / f"{name}_{f}.png") if frames > 1 else uri(SRC / f"{name}.png"),
            "glow": (uri(SRC / f"{name}_{f}_glowmask.png") if frames > 1
                     else uri(SRC / f"{name}_glowmask.png")),
            "colors": len(c),
            "top": round(100 * c.most_common(1)[0][1] / len(vis), 1) if vis else 0,
            "core": len(core),
            "cyan": cyan,
            "visible": len(vis),
            "amax": max((p[3] for p in d), default=0),
        })
    return out


def hive_tile():
    """Тайл тёмного Улья 256×256 из реальных текстур блоков сдачи."""
    import random
    rng = random.Random(7)
    names = ["living_flesh_block", "ossified_flesh_block", "charred_flesh_block",
             "fireproof_flesh_block", "veined_soil", "porous_bone_block"]
    bg = Image.new("RGBA", (256, 256), (12, 9, 12, 255))
    for y in range(0, 256, 64):
        for x in range(0, 256, 64):
            n = rng.choice(names)
            v = rng.choice(["", "_v1", "_v2"])
            p = BLOCKS / f"{n}{v}.png"
            if not p.exists():
                p = BLOCKS / f"{n}.png"
            if p.exists():
                bg.alpha_composite(Image.open(p).convert("RGBA"), (x, y))
    bg.alpha_composite(Image.new("RGBA", (256, 256), (6, 4, 8, 196)))
    tmp = ART / "previews" / "_fx_hive_tile.png"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    bg.save(tmp)
    u = uri(tmp)
    tmp.unlink()
    return u


# (id, заголовок, файлы, размер кадра, кадров, описание)
SPEC = [
    ("spore_drift", "Споровая взвесь",
     [("spore_drift", 8, 1), ("spore_drift_fade", 8, 4)],
     "Постоянный дрейф микроспор в заражённых биомах и вокруг споровых цветков. "
     "Мягкие полупрозрачные микросферы с лёгким ядром, плавное появление и "
     "рассеивание. Приглушённая плоть → пылевой лососевый."),
    ("acid", "Кислота: пузыри и брызги",
     [("acid_bubble", 16, 6), ("caustic_pop", 16, 6)],
     "Кипение желудочного сока, следы атак едких слизней и плевуний. "
     "Кадры 0–2 надувание, 3 максимальное натяжение плёнки, 4–5 разрыв "
     "и разлёт микрокапель. Плёнка прозрачная, плотный только край и блик."),
    ("synapse_spark", "Синаптический разряд",
     [(f"synapse_spark_{i}", 8, 1) for i in range(4)],
     "Пси-атаки, пульсация Ока Разума, импульсы Нексуса, резонансная броня. "
     "Тонкие зигзаг-дуги с ветвлением. Свечение — ЦИАН #00FFFF по "
     "PALETTE.md §0 (решение Директора; пункт ТЗ про Р-3 отменён)."),
    ("bio_splatter", "Органический всплеск",
     [("bio_splatter", 8, 4)],
     "Попадания по мобам плоти, разрушение блоков Улья, взрывы пустул. "
     "Сгустки разного размера летят конусом от точки удара и оседают "
     "под гравитацией. Тёмно-бордовые и багровые тона канона."),
    ("psychic_shockwave", "Ментальная ударная волна",
     [("psychic_shockwave", 16, 4)],
     "Каст Void Screamer, импульс Cerebral Nexus, атака Ocular Gazer. "
     "Расширяющееся кольцо с интерференционной рябью по гребню, "
     "быстро гаснет к периферии. Эмиссив — циан по гребню."),
    ("miasma_cloud", "Миазмы",
     [("miasma_cloud", 16, 8)],
     "Завеса ядовитого пара от споровых мортир, чумных инкубаторов и "
     "разрывов пустул. Мягкий клубящийся комок, медленное вращение на 2π "
     "за цикл (петля бесшовная), таяние в объёме. Высокая полупрозрачность."),
]


def build_data():
    cats = []
    for cid, title, files, brief in SPEC:
        sets = []
        for name, n, frames in files:
            sets.append({"name": name, "n": n, "frames": frames,
                         "sheet": uri(SRC / f"{name}.png"),
                         "data": frame_data(name, n, frames)})
        pj = PJ / f"{cid}.json"
        if not pj.exists() and cid == "acid":
            pj = PJ / "acid_bubble.json"
        desc = json.loads(pj.read_text()) if pj.exists() else None
        cats.append({"id": cid, "title": title, "brief": brief,
                     "sets": sets, "json": desc, "json_name": pj.name})
    return cats


HTML = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Carnis · FX Preview Dashboard</title>
<style>
  :root{--bg:#0b0910;--card:#15121b;--line:#2a2533;--fg:#e8e2ea;--dim:#9a90a2;--cyan:#00ffff}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,Segoe UI,Roboto,sans-serif}
  header{padding:14px 18px;border-bottom:1px solid var(--line)}
  h1{margin:0;font-size:19px}
  .sub{color:var(--dim);font-size:12px;margin-top:4px}
  .layout{display:flex;min-height:calc(100vh - 70px)}
  nav{width:250px;flex:0 0 250px;border-right:1px solid var(--line);padding:10px}
  nav button{display:block;width:100%;text-align:left;background:none;border:0;color:var(--fg);
    padding:9px 10px;border-radius:7px;cursor:pointer;font-size:13px}
  nav button:hover{background:#1d1926}
  nav button.on{background:#232030;outline:1px solid var(--line)}
  nav small{display:block;color:var(--dim);font-size:11px}
  .grp{color:var(--cyan);font-size:11px;text-transform:uppercase;margin:12px 6px 4px;letter-spacing:.06em}
  main{flex:1;padding:16px 18px;min-width:0}
  h2{margin:0 0 6px;font-size:18px}
  .brief{color:var(--dim);max-width:900px;margin-bottom:12px}
  .bar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;background:var(--card);
    border:1px solid var(--line);border-radius:9px;padding:9px 12px;margin-bottom:14px}
  .bar label{color:var(--dim);font-size:12px}
  .seg{display:flex;border:1px solid var(--line);border-radius:7px;overflow:hidden}
  .seg button{background:none;border:0;color:var(--fg);padding:6px 11px;cursor:pointer;font-size:12px}
  .seg button.on{background:#2e2a3d;color:var(--cyan)}
  input[type=range]{width:120px}
  .cols{display:flex;gap:14px;flex-wrap:wrap;align-items:flex-start}
  .card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
  .card h3{margin:0 0 9px;font-size:13px;color:var(--dim);font-weight:600}
  canvas{display:block;image-rendering:pixelated;border-radius:6px}
  .frames{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}
  .frames canvas{border:1px solid var(--line);cursor:pointer}
  .frames canvas.on{border-color:var(--cyan)}
  table{border-collapse:collapse;font-size:12px}
  th{text-align:left;color:var(--dim);font-weight:500;padding:3px 10px 3px 0;white-space:nowrap}
  td{padding:3px 0}
  .ok{color:#6ee7a8}.warn{color:#ffb454}
  .chip{display:inline-block;padding:1px 7px;border-radius:9px;font-size:11px;background:#0d2b2b;color:var(--cyan)}
  .legend{color:var(--dim);font-size:11px;margin-top:8px;max-width:420px}
  pre{background:#0d0b12;border:1px solid var(--line);border-radius:7px;padding:9px;
    font-size:11px;overflow:auto;margin:0;color:#c8c2d0}
  .note{color:var(--dim);font-size:11px;margin-top:9px;max-width:340px}
  a{color:var(--cyan)}
</style>
</head>
<body>
<header>
  <h1>Carnis · FX Preview Dashboard</h1>
  <div class="sub">PARTICLES &amp; FX SUITE · 6 категорий · свечение нервов циан #00FFFF
    (PALETTE.md §0) · <a href="/viewer/blocks.html">BIOME BLOCK SUITE</a> ·
    <a href="/viewer/entity.html">3D модели</a></div>
</header>
<div class="layout"><nav id="nav"></nav><main id="main"></main></div>
<script id="payload" type="application/json">__DATA__</script>
<script>
const P = JSON.parse(document.getElementById('payload').textContent);
const CATS = P.cats, HIVE = P.hive;
const IMG = new Map();
function img(src){ if(!src) return null; if(IMG.has(src)) return IMG.get(src);
  const i=new Image(); i.src=src; IMG.set(src,i); return i; }
function ready(i){ return i && i.complete && i.naturalWidth>0; }
const S = {tab:0, mode:'diffuse', bg:'checker', zoom:12, speed:8, playing:true,
           frame:-1, set:0};
let raf=null, t0=performance.now();

function checker(ctx,w,h,q){
  for(let y=0;y<h;y+=q) for(let x=0;x<w;x+=q){
    ctx.fillStyle=((x/q+y/q)&1)?'#232029':'#1a171f'; ctx.fillRect(x,y,q,q);
  }
}
function backdrop(ctx,w,h){
  if(S.bg==='hive'){
    const t=img(HIVE);
    if(ready(t)){ const p=ctx.createPattern(t,'repeat'); ctx.fillStyle=p; ctx.fillRect(0,0,w,h); }
    else { ctx.fillStyle='#0c0a10'; ctx.fillRect(0,0,w,h); }
  } else checker(ctx,w,h,Math.max(6,S.zoom));
}
// рисование кадра с учётом режима; glow имитирует fullbright 0xF000F0
function drawFrame(ctx,d,x,y,size,mode){
  const im=img(d.src), g=img(d.glow);
  if(mode==='emissive'){
    if(ready(g)) ctx.drawImage(g,x,y,size,size);
    return;
  }
  if(ready(im)){
    if(mode==='glow'){
      // ореол: та же текстура крупнее и полупрозрачнее — так частица
      // светится сама, без внешнего освещения
      ctx.save(); ctx.globalAlpha=.40;
      ctx.drawImage(im,x-size*.45,y-size*.45,size*1.9,size*1.9); ctx.restore();
    }
    ctx.drawImage(im,x,y,size,size);
    if(mode==='glow' && ready(g)){
      ctx.save(); ctx.globalAlpha=.85; ctx.drawImage(g,x,y,size,size); ctx.restore();
    }
  }
}
function statTable(d,n,frames){
  const gate = d.colors>=7 && d.top<=35;
  return `<table>
    <tr><th>Кадр</th><td>${n}×${n} px · всего кадров ${frames}</td></tr>
    <tr><th>Цветов</th><td class="${d.colors>=7?'ok':'warn'}">${d.colors} ${d.colors>=7?'≥7 ✓':'<7 ✗'}</td></tr>
    <tr><th>Топ-краска</th><td class="${d.top<=35?'ok':'warn'}">${d.top}% ${d.top<=35?'≤35% ✓':'>35% ✗'}</td></tr>
    <tr><th>Видимых px</th><td>${d.visible} из ${n*n}</td></tr>
    <tr><th>Макс. альфа</th><td>${d.amax} <span style="color:#9a90a2">(мягкая, Alpha Blending)</span></td></tr>
    <tr><th>Непрозрачное ядро</th><td>${d.core} px</td></tr>
    <tr><th>Циан #00FFFF</th><td>${d.cyan? '<span class="chip">'+d.cyan+' px</span>':'нет'}</td></tr>
    <tr><th>Гейт палитры</th><td class="${gate?'ok':'warn'}">${gate?'ПРОЙДЕН':'ПРОВЕРИТЬ'}</td></tr>
  </table>`;
}

function renderCat(c){
  const st=c.sets[S.set] || c.sets[0];
  const main=document.getElementById('main');
  let setseg = c.sets.length>1 ? `<label>Спрайт</label><div class="seg" id="set">
      ${c.sets.map((s,i)=>`<button data-v="${i}">${s.name}</button>`).join('')}</div>` : '';
  main.innerHTML=`<h2>${c.title}</h2><div class="brief">${c.brief}</div>
    <div class="bar">
      <label>Режим</label><div class="seg" id="mode">
        <button data-v="diffuse">Диффуз</button>
        <button data-v="glow">Свечение</button>
        <button data-v="emissive">Эмиссив</button></div>
      <label>Фон</label><div class="seg" id="bg">
        <button data-v="checker">Шахматка</button>
        <button data-v="hive">Улья</button></div>
      ${setseg}
      <label>Масштаб</label><input type="range" id="zoom" min="4" max="28" value="${S.zoom}">
      <label>Кадров/с</label><input type="range" id="speed" min="1" max="24" value="${S.speed}">
      <button class="seg" id="play" style="padding:6px 11px;cursor:pointer">⏸ пауза</button>
    </div>
    <div class="cols">
      <div class="card"><h3>Проигрывание ${st.name}</h3>
        <canvas id="anim"></canvas>
        <div class="legend">Клик по кадру ниже — стоп-кадр. Кнопка «пуск» возвращает цикл.</div>
        <div class="frames" id="frames"></div>
      </div>
      <div class="card"><h3>Спрайт-шит целиком</h3><canvas id="sheet"></canvas>
        <div class="legend">Полоса кадров ровно как в файле ${st.name}.png
          (${st.n}×${st.n*st.frames}).</div>
      </div>
      <div class="card"><h3>Приёмка кадра</h3><div id="stats"></div>
        <div class="note">Альфа мягкая по ТЗ (Alpha Blending). Непрозрачное ядро
          приведено к канонической рампе; гейт ≥7 цветов / ≤35% считается по
          всем видимым пикселям — так работает shade_density.</div>
      </div>
      <div class="card"><h3>JSON-дескриптор 1.20.1</h3>
        <pre>${JSON.stringify(c.json,null,2)}</pre>
        <div class="note">Файл <code>assets/carnis/particles/${c.json_name}</code>.
          Порядок списка — порядок кадров по возрасту частицы (SpriteSet).
          Кадры отданы файлами, а не .mcmeta: анимация атласа крутится по
          общему времени, и все пузыри лопались бы синхронно.</div>
      </div>
    </div>`;
  seg('mode',S.mode,v=>{S.mode=v;paintCat(c);});
  seg('bg',S.bg,v=>{S.bg=v;paintCat(c);});
  if(c.sets.length>1) seg('set',S.set,v=>{S.set=+v;S.frame=-1;renderCat(c);});
  const z=document.getElementById('zoom');
  z.oninput=()=>{S.zoom=+z.value;paintCat(c);};
  const sp=document.getElementById('speed');
  sp.oninput=()=>{S.speed=+sp.value;};
  const pl=document.getElementById('play');
  pl.onclick=()=>{S.playing=!S.playing; if(S.playing)S.frame=-1;
    pl.textContent=S.playing?'⏸ пауза':'▶ пуск'; paintCat(c);};
  buildFrames(c,st);
  paintCat(c);
}
function buildFrames(c,st){
  const fr=document.getElementById('frames'); fr.innerHTML='';
  st.data.forEach((d,i)=>{
    const cv=document.createElement('canvas');
    const s=48; cv.width=cv.height=s;
    const x=cv.getContext('2d'); x.imageSmoothingEnabled=false;
    const paint=()=>{checker(x,s,s,8);drawFrame(x,d,0,0,s,'diffuse');};
    const im=img(d.src); im.onload=paint; paint();
    cv.onclick=()=>{S.frame=i;S.playing=false;
      document.getElementById('play').textContent='▶ пуск';paintCat(c);};
    fr.appendChild(cv);
  });
}
function curFrame(st){
  if(S.frame>=0) return Math.min(S.frame,st.frames-1);
  if(st.frames===1) return 0;
  const t=(performance.now()-t0)/1000*S.speed;
  return Math.floor(t)%st.frames;
}
function paintCat(c){
  const st=c.sets[S.set]||c.sets[0];
  const f=curFrame(st), d=st.data[f];
  const a=document.getElementById('anim');
  if(a){ const size=st.n*S.zoom; a.width=a.height=size;
    const x=a.getContext('2d'); x.imageSmoothingEnabled=false;
    backdrop(x,size,size); drawFrame(x,d,0,0,size,S.mode); }
  const sh=document.getElementById('sheet');
  if(sh){ const w=st.n*S.zoom, h=w*st.frames;
    sh.width=w; sh.height=h;
    const x=sh.getContext('2d'); x.imageSmoothingEnabled=false;
    backdrop(x,w,h);
    st.data.forEach((dd,i)=>drawFrame(x,dd,0,i*w,w,S.mode));
    x.strokeStyle='rgba(0,255,255,.25)';
    for(let i=1;i<st.frames;i++){x.beginPath();x.moveTo(0,i*w+.5);x.lineTo(w,i*w+.5);x.stroke();}
  }
  const s=document.getElementById('stats'); if(s) s.innerHTML=statTable(d,st.n,st.frames);
  const fr=document.getElementById('frames');
  if(fr) [...fr.children].forEach((cv,i)=>cv.classList.toggle('on',i===f));
}
function seg(id,val,cb){
  const el=document.getElementById(id); if(!el) return;
  [...el.children].forEach(b=>{
    b.classList.toggle('on', b.dataset.v==String(val));
    b.onclick=()=>{cb(b.dataset.v);
      [...el.children].forEach(q=>q.classList.toggle('on',q===b));};
  });
}

// ───────── живая сцена: система частиц на фоне Улья ─────────
const ZONES=[
  {t:'spore_drift · взвесь', kind:'spore'},
  {t:'acid_bubble + caustic_pop · кислота', kind:'acid'},
  {t:'synapse_spark · дуги (циан)', kind:'spark'},
  {t:'bio_splatter · импакт', kind:'splatter'},
  {t:'psychic_shockwave · кольцо (циан)', kind:'shock'},
  {t:'miasma_cloud · миазмы', kind:'miasma'},
];
function setByName(n){
  for(const c of CATS) for(const s of c.sets) if(s.name===n) return s;
  return null;
}
let parts=[];
function spawn(kind,w,h,rnd){
  if(kind==='spore') return {s:setByName('spore_drift_fade'),x:rnd()*w,y:rnd()*h,
    vx:(rnd()-.5)*6,vy:-4-rnd()*8,life:2.6+rnd()*2,age:rnd()*2,size:10+rnd()*14};
  if(kind==='acid') return {s:setByName(rnd()<.6?'acid_bubble':'caustic_pop'),
    x:20+rnd()*(w-40),y:h-20,vx:(rnd()-.5)*10,vy:-18-rnd()*22,
    life:1.5+rnd(),age:0,size:20+rnd()*16};
  if(kind==='spark') return {s:setByName('synapse_spark_'+Math.floor(rnd()*4)),
    x:20+rnd()*(w-40),y:20+rnd()*(h-40),vx:0,vy:0,life:.45+rnd()*.4,age:0,
    size:22+rnd()*18,glow:true};
  if(kind==='splatter') return {s:setByName('bio_splatter'),x:w*.5+(rnd()-.5)*60,
    y:h*.55,vx:(rnd()-.5)*30,vy:-10-rnd()*20,life:1.1+rnd()*.6,age:0,size:24+rnd()*14};
  if(kind==='shock') return {s:setByName('psychic_shockwave'),x:w*.5,y:h*.5,
    vx:0,vy:0,life:1.0,age:0,size:150,glow:true};
  return {s:setByName('miasma_cloud'),x:40+rnd()*(w-80),y:40+rnd()*(h-80),
    vx:(rnd()-.5)*8,vy:-3-rnd()*5,life:3.4+rnd()*2,age:rnd()*2,size:90+rnd()*70};
}
function renderScene(){
  const main=document.getElementById('main');
  main.innerHTML=`<h2>В действии · живая сцена на фоне Улья</h2>
    <div class="brief">Каждая зона — своя система частиц: возраст частицы выбирает
      кадр шита, как SpriteSet в Minecraft. Фон — реальные текстуры BIOME BLOCK
      SUITE, затемнённые до ночи. Свечение дуг и кольца имитирует fullbright
      0xF000F0 из класса частицы.</div>
    <div class="bar">
      <label>Режим</label><div class="seg" id="mode">
        <button data-v="diffuse">Диффуз</button>
        <button data-v="glow">Свечение</button>
        <button data-v="emissive">Эмиссив</button></div>
      <label>Скорость</label><input type="range" id="speed" min="1" max="24" value="${S.speed}">
      <button class="seg" id="play" style="padding:6px 11px;cursor:pointer">⏸ пауза</button>
    </div>
    <div class="cols" id="zones"></div>`;
  seg('mode',S.mode,v=>{S.mode=v;});
  const sp=document.getElementById('speed'); sp.oninput=()=>{S.speed=+sp.value;};
  const pl=document.getElementById('play');
  pl.onclick=()=>{S.playing=!S.playing;pl.textContent=S.playing?'⏸ пауза':'▶ пуск';};
  const host=document.getElementById('zones');
  parts=[];
  ZONES.forEach((z,i)=>{
    const card=document.createElement('div'); card.className='card';
    card.innerHTML='<h3>'+z.t+'</h3>';
    const cv=document.createElement('canvas'); cv.width=360; cv.height=240;
    card.appendChild(cv); host.appendChild(card);
    const rnd=(function(s){return()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296;};})(i*977+13);
    const arr=[];
    const N={spore:26,acid:12,spark:10,splatter:14,shock:3,miasma:6}[z.kind];
    for(let k=0;k<N;k++){const p=spawn(z.kind,360,240,rnd);p.age=rnd()*p.life;arr.push(p);}
    parts.push({cv,ctx:cv.getContext('2d'),kind:z.kind,arr,rnd});
  });
}
function paintScene(dt){
  for(const z of parts){
    const {ctx,cv,kind,arr,rnd}=z;
    ctx.imageSmoothingEnabled=false;
    const t=img(HIVE);
    if(ready(t)){const p=ctx.createPattern(t,'repeat');ctx.fillStyle=p;ctx.fillRect(0,0,cv.width,cv.height);}
    else {ctx.fillStyle='#0c0a10';ctx.fillRect(0,0,cv.width,cv.height);}
    ctx.imageSmoothingEnabled=true; ctx.imageSmoothingQuality='high';
    for(let i=0;i<arr.length;i++){
      let p=arr[i];
      if(S.playing){
        p.age+=dt*S.speed/8;
        p.x+=p.vx*dt*S.speed/8; p.y+=p.vy*dt*S.speed/8;
        if(kind==='splatter'||kind==='acid') p.vy+=34*dt*S.speed/8;
        if(p.age>=p.life){ arr[i]=spawn(kind,cv.width,cv.height,rnd); p=arr[i]; }
      }
      if(!p.s) continue;
      const f=Math.min(p.s.frames-1,Math.floor(p.age/p.life*p.s.frames));
      const d=p.s.data[f];
      drawFrame(ctx,d,p.x-p.size/2,p.y-p.size/2,p.size,
                p.glow&&S.mode==='diffuse'?'glow':S.mode);
    }
  }
}
function renderSummary(){
  const main=document.getElementById('main');
  main.innerHTML=`<h2>Сводка · все спрайт-шиты покадрово</h2>
    <div class="brief">Каждая карточка — один файл сдачи. Кадры разложены
      горизонтально, под ними номер. Шахматка показывает реальную альфу.</div>
    <div class="bar"><label>Режим</label><div class="seg" id="mode">
      <button data-v="diffuse">Диффуз</button>
      <button data-v="glow">Свечение</button>
      <button data-v="emissive">Эмиссив</button></div>
      <label>Масштаб</label><input type="range" id="zoom" min="3" max="14" value="${Math.min(S.zoom,10)}">
    </div><div class="cols" id="gal"></div>`;
  seg('mode',S.mode,v=>{S.mode=v;paintSummary();});
  const z=document.getElementById('zoom'); z.oninput=()=>{S.zoom=+z.value;paintSummary();};
  const gal=document.getElementById('gal');
  CATS.forEach(c=>c.sets.forEach(st=>{
    const card=document.createElement('div'); card.className='card';
    card.innerHTML='<h3>'+st.name+' · '+st.n+'×'+(st.n*st.frames)+'</h3>';
    const cv=document.createElement('canvas'); card.appendChild(cv);
    gal.appendChild(card); st._cv=cv;
  }));
  paintSummary();
}
function paintSummary(){
  CATS.forEach(c=>c.sets.forEach(st=>{
    const cv=st._cv; if(!cv) return;
    const w=st.n*S.zoom;
    cv.width=w*st.frames; cv.height=w;
    const x=cv.getContext('2d'); x.imageSmoothingEnabled=false;
    st.data.forEach((d,i)=>{checker(x,w,w,Math.max(4,S.zoom));
      x.save();x.translate(i*w,0);checker(x,w,w,Math.max(4,S.zoom));
      drawFrame(x,d,0,0,w,S.mode);x.restore();});
    x.strokeStyle='rgba(0,255,255,.22)';
    for(let i=1;i<st.frames;i++){x.beginPath();x.moveTo(i*w+.5,0);x.lineTo(i*w+.5,w);x.stroke();}
  }));
}
function buildNav(){
  const nav=document.getElementById('nav');
  let h='<div class="grp">Категории FX</div>';
  CATS.forEach((c,i)=>{h+=`<button data-tab="${i}">${c.title}<small>${c.sets.map(s=>s.name).join(', ')}</small></button>`;});
  h+='<div class="grp">Оценка</div><button data-tab="scene">В действии<small>живая сцена, Улья</small></button>';
  h+='<button data-tab="sum">Сводка<small>все шиты покадрово</small></button>';
  nav.innerHTML=h;
  [...nav.querySelectorAll('button')].forEach(b=>{
    b.onclick=()=>{S.tab=b.dataset.tab;S.frame=-1;S.set=0;S.playing=true;show();};
  });
}
function show(){
  [...document.getElementById('nav').querySelectorAll('button')].forEach(b=>
    b.classList.toggle('on',b.dataset.tab==String(S.tab)));
  if(S.tab==='scene') renderScene();
  else if(S.tab==='sum') renderSummary();
  else renderCat(CATS[S.tab]);
}
let last=performance.now();
function loop(now){
  const dt=Math.min(.05,(now-last)/1000); last=now;
  if(S.tab==='scene') paintScene(dt);
  else if(typeof S.tab==='number') paintCat(CATS[S.tab]);
  raf=requestAnimationFrame(loop);
}
buildNav(); show();
setTimeout(()=>{ if(S.tab==='sum')paintSummary(); },150);
raf=requestAnimationFrame(loop);
</script>
</body>
</html>
"""


def main():
    cats = build_data()
    payload = json.dumps({"cats": cats, "hive": hive_tile()},
                         ensure_ascii=False, separators=(",", ":"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(HTML.replace("__DATA__", payload), encoding="utf-8")
    n_files = sum(len(c["sets"]) for c in cats)
    n_frames = sum(len(s["data"]) for c in cats for s in c["sets"])
    print(f"{OUT}")
    print(f"  категорий: {len(cats)} (+ в действии, сводка)")
    print(f"  спрайт-шитов: {n_files}  кадров вшито: {n_frames}"
          f"  размер: {OUT.stat().st_size} байт")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
