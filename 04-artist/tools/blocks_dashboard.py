#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""blocks_dashboard.py — ДАШБОРД ТАЙЛИНГА BIOME BLOCK SUITE.

Самодостаточный HTML: все PNG вшиты как data:URI, внешних запросов нет — файл
открывается и с диска, и через панель превью. Отдельная вкладка на КАЖДЫЙ блок
(требование Директора), плюс «Диорама» (изометрический срез ландшафта) и «Сводка».

Что показывает вкладка:
  * бесшовная сетка 2x2 / 4x4 / 8x8 — приёмка швов глазами;
  * режимы ДИФФУЗ / ЭМИССИВ / СВЕЧЕНИЕ (диффуз притушен, маска горит);
  * покадровая анимация перистальтики и тления (кадры и frametime из .mcmeta);
  * варианты _0.._3 квадранта — то, что реально увидит игрок;
  * изометрический куб блока (три грани, честное затенение);
  * числа приёмки: цветов, доля топ-краски, альфа, шов, пикселей эмиссива.

Использование:
    .venv/bin/python 04-artist/tools/blocks_dashboard.py
"""
from __future__ import annotations

import base64
import json
from collections import Counter
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
import biome_block_suite as G  # noqa: E402

from PIL import Image  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blocks_iso_preview import scene as diorama_scene, bounds as dio_bounds  # noqa: E402

ART = Path(__file__).resolve().parents[1]
# Тексель берём из генератора: редакция 2 подняла блоки до 64x64, и хардкод 16
# резал бы кадр на четверть и считал бы метрики по угловому лоскуту.
TS = G.TS
SRC = ART / "textures" / "block"
OUT = ART / "viewer" / "blocks.html"


def uri(name):
    p = SRC / f"{name}.png"
    if not p.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def meta(name):
    p = SRC / f"{name}.png.mcmeta"
    if not p.exists():
        return None
    return json.loads(p.read_text())["animation"]


def tex(name):
    """Запись текстуры: кадры, frametime, числа приёмки по каждому кадру."""
    p = SRC / f"{name}.png"
    if not p.exists():
        return None
    im = Image.open(p).convert("RGBA")
    frames = im.height // TS
    m = meta(name) or {}
    per = []
    for f in range(frames):
        fr = im.crop((0, f * TS, TS, (f + 1) * TS))
        st = G.stats(fr)
        sy, sx = G.seam_ratio(fr)
        per.append({"colors": st["colors"], "top": round(st["top"] * 100, 1),
                    "alpha": st["alpha"], "seam": [round(sx, 2), round(sy, 2)],
                    "lonely": G.lonely(fr)})
    e = Image.open(SRC / f"{name}_e.png").convert("RGBA") if (SRC / f"{name}_e.png").exists() else None
    glow = []
    if e:
        for f in range(e.height // TS):
            fr = e.crop((0, f * TS, TS, (f + 1) * TS))
            c = Counter(q[:3] for q in fr.get_flattened_data() if q[3] > 0)
            glow.append({"cyan": c.get(G.CYAN, 0), "r3": c.get(G.R3, 0)})
    return {"name": name, "src": uri(name), "glow": uri(name + "_e"),
            "frames": frames, "frametime": m.get("frametime", 0),
            "interpolate": bool(m.get("interpolate", False)),
            "per": per, "emissive": glow}


def build_data():
    quad = [
        ("living_flesh", "Квадрант Плоти · живая плоть",
         "Влажные продольные волокна и выпуклые венозные жгуты. Перистальтика "
         "6 кадров, циановые дорожки капилляров идут по оси русла."),
        ("ossified_flesh", "Квадрант Плоти · окостеневшая плоть",
         "Кальцинированные бляшки-остеодермы в живой плоти, сухой матовый минерал. "
         "Циан — микротрещины между пластинами."),
        ("fireproof_flesh", "Квадрант Плоти · огнеупорная плоть",
         "Ороговевший кератин, черепица чешуй, микропоры-термоотводы. "
         "Жерла пор горят Р-3 — это жар, а не нерв."),
        ("charred_flesh", "Квадрант Плоти · обугленная плоть",
         "Угольная растрескавшаяся корка, мёртвые фибры, сухой пепел. "
         "Единичные разломы тления Р-3 дышат по фазе."),
    ]
    blocks = []
    for fam, title, brief in quad:
        blocks.append({
            "id": fam, "title": title, "brief": brief, "kind": "quadrant",
            "main": tex(fam + "_block"),
            "variants": [tex(f"{fam}_{v}") for v in range(4)],
        })
    blocks.append({
        "id": "veined_soil", "title": "Матрица · жилистая почва",
        "brief": "Серо-коричневый перегной и сеть белесых фибриновых нитей. "
                 "Циан — точечные синапсы на узлах ветвления.",
        "kind": "single", "main": tex("veined_soil"), "variants": []})
    blocks.append({
        "id": "porous_bone_block", "title": "Матрица · пористая кость",
        "brief": "Слоистая известковая кость, остеоны и сквозные микропоры. "
                 "100% матовая: эмиссив отсутствует, маска чёрная.",
        "kind": "single", "main": tex("porous_bone_block"), "variants": []})
    blocks.append({
        "id": "necrotic_log", "title": "Матрица · некротическое бревно",
        "brief": "Серая растрескавшаяся кора с багровым мышечным лубом; спил — "
                 "искажённые годичные кольца и мышечная сердцевина. "
                 "Циан светится только в трещинах центра спила.",
        "kind": "log", "main": tex("necrotic_log_side"),
        "top": tex("necrotic_log_top"), "variants": []})
    blocks.append({
        "id": "spore_membrane_leaves", "title": "Матрица · споровая мембрана",
        "brief": "Cutout-крона: концентрические поры со сквозными дырами, "
                 "альфа строго 0/255. Циан — кромки пор.",
        "kind": "single", "main": tex("spore_membrane_leaves"), "variants": []})
    blocks.append({
        "id": "calcified_stone", "title": "Матрица · обызвествлённый камень",
        "brief": "Тёмный камень с вросшими костяными наростами и зубовидными "
                 "гребнями. Эмиссив ТЗ не задаёт — маска чёрная.",
        "kind": "single", "main": tex("calcified_stone"), "variants": []})
    blocks.append({
        "id": "flesh_membrane_block", "title": "Матрица · мембрана плоти",
        "brief": "Желатиновый амортизатор: просвечивающий волокнистый матрикс и "
                 "мягкое внутреннее свечение. Translucent — вариант ТЗ; "
                 "Binary — то же покрытие с альфой строго 0/255.",
        "kind": "membrane", "main": tex("flesh_membrane_block"),
        "alt": tex("flesh_membrane_block_binary"), "variants": []})
    return blocks


HTML = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Carnis · Дашборд тайлинга BIOME BLOCK SUITE</title>
<style>
  :root{
    --bg:#0d0b0f; --panel:#151217; --panel2:#1d1920; --line:#2e2731;
    --ink:#e8e2e6; --dim:#9a909c; --cyan:#00ffff; --r3:#ff5c39; --flesh:#a8384a;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
       font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
  header{padding:14px 20px;border-bottom:1px solid var(--line);
         background:linear-gradient(180deg,#1a1419,#100d12)}
  h1{margin:0;font-size:17px;letter-spacing:.3px}
  h1 span{color:var(--cyan)}
  .sub{color:var(--dim);font-size:12px;margin-top:3px}
  .layout{display:flex;min-height:calc(100vh - 64px)}
  nav{width:250px;flex:0 0 250px;border-right:1px solid var(--line);
      background:var(--panel);padding:10px 0;overflow-y:auto}
  nav .grp{color:var(--dim);font-size:11px;text-transform:uppercase;
           letter-spacing:.8px;padding:12px 16px 6px}
  nav button{display:block;width:100%;text-align:left;background:none;border:0;
             color:var(--ink);padding:9px 16px;cursor:pointer;font-size:13px;
             border-left:3px solid transparent}
  nav button:hover{background:var(--panel2)}
  nav button.on{background:var(--panel2);border-left-color:var(--cyan);color:#fff}
  nav button small{display:block;color:var(--dim);font-size:11px}
  main{flex:1;padding:20px 24px;overflow-x:hidden}
  h2{margin:0 0 4px;font-size:19px}
  .brief{color:var(--dim);max-width:820px;margin-bottom:16px;font-size:13px}
  .bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:14px;
       padding:10px 12px;background:var(--panel);border:1px solid var(--line);border-radius:8px}
  .bar label{color:var(--dim);font-size:12px;margin-right:2px}
  .seg{display:flex;border:1px solid var(--line);border-radius:6px;overflow:hidden}
  .seg button{background:var(--panel2);border:0;color:var(--dim);padding:6px 11px;
              cursor:pointer;font-size:12px}
  .seg button.on{background:var(--cyan);color:#06121a;font-weight:600}
  select,input[type=range]{background:var(--panel2);color:var(--ink);
        border:1px solid var(--line);border-radius:6px;padding:5px 8px;font-size:12px}
  .play{background:var(--panel2);border:1px solid var(--line);color:var(--ink);
        border-radius:6px;padding:6px 12px;cursor:pointer;font-size:12px}
  .play.on{border-color:var(--cyan);color:var(--cyan)}
  .cols{display:flex;gap:22px;flex-wrap:wrap;align-items:flex-start}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px}
  .card h3{margin:0 0 10px;font-size:13px;color:var(--dim);font-weight:600;
           text-transform:uppercase;letter-spacing:.6px}
  canvas{display:block;image-rendering:pixelated;border-radius:4px}
  table{border-collapse:collapse;font-size:12px}
  td,th{padding:4px 10px 4px 0;text-align:left;white-space:nowrap}
  th{color:var(--dim);font-weight:600}
  .ok{color:#5fd38a}.warn{color:var(--r3)}
  .chip{display:inline-block;padding:2px 8px;border-radius:20px;font-size:11px;
        border:1px solid var(--line);color:var(--dim);margin-right:6px}
  .chip.c{border-color:#0a6b6b;color:var(--cyan)}
  .chip.r{border-color:#7a3320;color:var(--r3)}
  .note{color:var(--dim);font-size:12px;margin-top:10px;max-width:760px}
  .frames{display:flex;gap:6px;margin-top:10px;flex-wrap:wrap}
  .frames canvas{border:1px solid var(--line);cursor:pointer}
  .frames canvas.on{border-color:var(--cyan)}
  .legend{color:var(--dim);font-size:12px;margin-top:8px}
</style>
</head>
<body>
<header>
  <h1>CARNIS · <span>BIOME BLOCK SUITE</span> — дашборд тайлинга</h1>
  <div class="sub">10 блоков · <span id="tslabel"></span> · тексель 1:1 · бесшовность конструкцией ·
       циан = нервы/синапсы, Р-3 = жар · вкладка на каждый блок</div>
</header>
<div class="layout"><nav id="nav"></nav><main id="main"></main></div>
<script id="payload" type="application/json">__DATA__</script>
<script>
const PAYLOAD = JSON.parse(document.getElementById('payload').textContent);
const BLOCKS = PAYLOAD.blocks, SCENE = PAYLOAD.scene, TS = PAYLOAD.ts;
const CYAN='#00ffff', R3='#ff5c39';
const IMG = new Map();
function img(src){
  if(!src) return null;
  if(IMG.has(src)) return IMG.get(src);
  const i=new Image(); i.src=src; IMG.set(src,i); return i;
}
function ready(i){ return i && i.complete && i.naturalWidth>0; }

// ───────── состояние вкладки ─────────
// Масштаб задаётся в пикселях на тексель; при 64² тот же зум, что при 16²,
// раздул бы холст до 1536 px. Диапазон пересчитывается от размера текселя.
const ZMIN=Math.max(1,Math.round(48/TS)), ZMAX=Math.max(2,Math.round(224/TS));
const ZDEF=Math.min(ZMAX,Math.max(ZMIN,Math.round(96/TS)));
const S = {tab:0, mode:'diffuse', grid:4, zoom:ZDEF, variant:-1, frame:0,
           playing:true, side:'side', binary:false};
let timer=null;

// ───────── отрисовка тайлинга ─────────
function checker(ctx,w,h,s){
  for(let y=0;y<h;y+=s) for(let x=0;x<w;x+=s){
    ctx.fillStyle = ((x/s+y/s)&1) ? '#26222a' : '#1b181e';
    ctx.fillRect(x,y,s,s);
  }
}
function paintTile(ctx, tex, frame, dx, dy, size, mode, glowTex){
  const d=img(tex.src), g=glowTex?img(tex.glow):null;
  const sy=frame*TS;
  if(mode==='emissive'){
    ctx.fillStyle='#000'; ctx.fillRect(dx,dy,size,size);
    if(ready(g)) ctx.drawImage(g,0,sy,TS,TS,dx,dy,size,size);
    return;
  }
  if(ready(d)){
    if(mode==='glow'){
      ctx.drawImage(d,0,sy,TS,TS,dx,dy,size,size);
      ctx.fillStyle='rgba(0,0,0,.66)'; ctx.fillRect(dx,dy,size,size);
      if(ready(g)) ctx.drawImage(g,0,sy,TS,TS,dx,dy,size,size);
    } else {
      ctx.drawImage(d,0,sy,TS,TS,dx,dy,size,size);
    }
  }
}
function drawGrid(cv, tex, glowTex){
  const n=S.grid, z=S.zoom, size=TS*z, W=n*size;
  cv.width=W; cv.height=W;
  const ctx=cv.getContext('2d'); ctx.imageSmoothingEnabled=false;
  checker(ctx,W,W,Math.max(4,z*2));
  for(let y=0;y<n;y++) for(let x=0;x<n;x++)
    paintTile(ctx,tex,S.frame,x*size,y*size,size,S.mode,glowTex);
  // сетка границ блока — видно, где шов 0/(TS-1)
  if(document.getElementById('showseams') && document.getElementById('showseams').checked){
    ctx.strokeStyle='rgba(0,255,255,.28)'; ctx.lineWidth=1;
    for(let i=1;i<n;i++){
      ctx.beginPath();ctx.moveTo(i*size+.5,0);ctx.lineTo(i*size+.5,W);ctx.stroke();
      ctx.beginPath();ctx.moveTo(0,i*size+.5);ctx.lineTo(W,i*size+.5);ctx.stroke();
    }
  }
}

// ───────── изометрическая грань (аффинное отображение текстуры) ─────────
function face(ctx, tex, frame, O,U,V, shade, mode, glowTex){
  const d=img(tex.src);
  ctx.save();
  ctx.transform(U[0],U[1],V[0],V[1],O[0],O[1]);
  ctx.beginPath(); ctx.rect(0,0,1,1); ctx.clip();
  // при уменьшении (грань меньше текселя) сглаживаем, иначе муар;
  // при увеличении держим чёткие тексели
  const area=Math.abs(U[0]*V[1]-V[0]*U[1]);
  ctx.imageSmoothingEnabled = area < TS*TS*0.9;
  ctx.imageSmoothingQuality = 'high';   // усреднение вместо 4 отсчётов → без муара
  if(mode==='emissive'){
    ctx.fillStyle='#000'; ctx.fillRect(0,0,1,1);
    const g=img(tex.glow); if(ready(g)) ctx.drawImage(g,0,frame*TS,TS,TS,0,0,1,1);
  } else if(ready(d)){
    ctx.drawImage(d,0,frame*TS,TS,TS,0,0,1,1);
    if(mode==='glow'){
      ctx.fillStyle='rgba(0,0,0,.66)'; ctx.fillRect(0,0,1,1);
      const g=img(tex.glow); if(ready(g)) ctx.drawImage(g,0,frame*TS,TS,TS,0,0,1,1);
    }
  }
  ctx.restore();
  if(shade>0){
    ctx.save(); ctx.beginPath();
    ctx.moveTo(O[0],O[1]); ctx.lineTo(O[0]+U[0],O[1]+U[1]);
    ctx.lineTo(O[0]+U[0]+V[0],O[1]+U[1]+V[1]); ctx.lineTo(O[0]+V[0],O[1]+V[1]);
    ctx.closePath(); ctx.fillStyle='rgba(0,0,0,'+shade+')'; ctx.fill(); ctx.restore();
  }
}
function cube(ctx, cx, cy, w, h, D, topTex, sideTex, frame, mode){
  // верх — ромб; лево/право — параллелограммы. Порядок: лево, право, верх.
  face(ctx, sideTex, frame, [cx-w,cy], [w,h], [0,D], .34, mode);
  face(ctx, sideTex, frame, [cx,cy+h], [w,-h], [0,D], .16, mode);
  face(ctx, topTex,  frame, [cx-w,cy], [w,-h], [w,h], 0,   mode);
}

// ───────── вкладка блока ─────────
function currentTex(b){
  if(b.kind==='quadrant' && S.variant>=0) return b.variants[S.variant];
  if(b.kind==='log') return S.side==='top' ? b.top : b.main;
  if(b.kind==='membrane' && S.binary) return b.alt;
  return b.main;
}
function statTable(t){
  const p=t.per[Math.min(S.frame,t.per.length-1)];
  const e=t.emissive && t.emissive.length ? t.emissive[Math.min(S.frame,t.emissive.length-1)] : null;
  const alpha = p.alpha.length>2 ? p.alpha[0]+'…'+p.alpha[p.alpha.length-1]
                                 : p.alpha.join('/');
  const seamOk = Math.max(...p.seam)<=1.35;
  let glow='нет';
  if(e && (e.cyan||e.r3)){
    glow = (e.cyan? '<span class="chip c">циан '+e.cyan+' px</span>':'')
         + (e.r3? '<span class="chip r">Р-3 '+e.r3+' px</span>':'');
  }
  return `<table>
    <tr><th>Текстура</th><td>${t.name}.png</td></tr>
    <tr><th>Кадров</th><td>${t.frames}${t.frametime?' · frametime '+t.frametime+' ticks':''}${t.interpolate?' · interpolate':''}</td></tr>
    <tr><th>Цветов</th><td class="${p.colors>=7?'ok':'warn'}">${p.colors} ${p.colors>=7?'≥7 ✓':'<7 ✗'}</td></tr>
    <tr><th>Топ-краска</th><td class="${p.top<=35?'ok':'warn'}">${p.top}% ${p.top<=35?'≤35% ✓':'>35% ✗'}</td></tr>
    <tr><th>Альфа</th><td>${alpha}</td></tr>
    <tr><th>Шов X/Y</th><td class="${seamOk?'ok':'warn'}">${p.seam[0]} / ${p.seam[1]}</td></tr>
    <tr><th>Одиночки</th><td class="${p.lonely===0?'ok':'warn'}">${p.lonely}</td></tr>
    <tr><th>Эмиссив</th><td>${glow}</td></tr>
  </table>`;
}
function renderBlock(b){
  const t=currentTex(b);
  const main=document.getElementById('main');
  let bar=`<div class="bar">
    <label>Режим</label><div class="seg" id="mode">
      <button data-v="diffuse">Диффуз</button>
      <button data-v="glow">Свечение</button>
      <button data-v="emissive">Эмиссив</button></div>
    <label>Сетка</label><div class="seg" id="grid">
      <button data-v="2">2×2</button><button data-v="4">4×4</button>
      <button data-v="8">8×8</button></div>
    <label>Масштаб</label><input type="range" id="zoom" min="${ZMIN}" max="${ZMAX}" value="${S.zoom}">
    <label><input type="checkbox" id="showseams"> границы блоков</label>`;
  if(b.kind==='quadrant'){
    bar+=`<label>Вариант</label><select id="variant">
      <option value="-1">канон ТЗ (_block)</option>
      ${b.variants.map((v,i)=>`<option value="${i}">${v.name}</option>`).join('')}
    </select>`;
  }
  if(b.kind==='log'){
    bar+=`<label>Грань</label><div class="seg" id="side">
      <button data-v="side">Кора (_side)</button>
      <button data-v="top">Спил (_top)</button></div>`;
  }
  if(b.kind==='membrane'){
    bar+=`<label>Альфа</label><div class="seg" id="binary">
      <button data-v="0">Translucent (ТЗ)</button>
      <button data-v="1">Binary 0/255</button></div>`;
  }
  if(t.frames>1){
    bar+=`<button class="play" id="play">⏸ пауза</button>
      <label>кадр <b id="fnum">${S.frame+1}</b>/${t.frames}</label>`;
  }
  bar+=`</div>`;
  main.innerHTML=`<h2>${b.title}</h2><div class="brief">${b.brief}</div>${bar}
    <div class="cols">
      <div class="card"><h3>Бесшовная сетка <span id="glabel">${S.grid}×${S.grid}</span></h3>
        <canvas id="gridcv"></canvas>
        <div class="legend">Шов 0/${TS-1} не должен читаться. Сетка границ — вспомогательная.</div>
        ${t.frames>1?'<div class="frames" id="frames"></div>':''}
      </div>
      <div class="card"><h3>Изометрический куб ${TS}³</h3><canvas id="iso"></canvas>
        <div class="legend">Три грани: верх без затемнения, право −16%, лево −34%.</div>
      </div>
      <div class="card"><h3>Приёмка</h3><div id="stats">${statTable(t)}</div>
        <div class="note">Палитра — <code>04-artist/PALETTE.md</code>: нервы и синапсы
        всегда циан <code>#00FFFF</code>; Р-3 <code>#FF5C39</code> только для жара.</div>
      </div>
    </div>`;
  wire(b,t);
  drawAll(b,t);
}
function drawAll(b,t){
  const gc=document.getElementById('gridcv');
  if(gc) drawGrid(gc,t,true);
  const ic=document.getElementById('iso');
  if(ic){
    const w=54,h=27,D=54;
    ic.width=w*2+40; ic.height=h*2+D+40;
    const ctx=ic.getContext('2d'); ctx.imageSmoothingEnabled=false;
    ctx.clearRect(0,0,ic.width,ic.height);
    const topTex = b.kind==='log' ? b.top : t;
    const sideTex = b.kind==='log' ? b.main : t;
    cube(ctx, ic.width/2, 20+h, w,h,D, topTex, sideTex, S.frame, S.mode);
  }
  const st=document.getElementById('stats'); if(st) st.innerHTML=statTable(t);
  const gl=document.getElementById('glabel'); if(gl) gl.textContent=S.grid+'×'+S.grid;
  const fn=document.getElementById('fnum'); if(fn) fn.textContent=S.frame+1;
  const fr=document.getElementById('frames');
  if(fr && !fr.childElementCount){
    for(let f=0;f<t.frames;f++){
      const c=document.createElement('canvas'); c.width=c.height=48;
      const x=c.getContext('2d'); x.imageSmoothingEnabled=false;
      const d=img(t.src);
      const paint=()=>{x.clearRect(0,0,48,48);
        if(ready(d)) x.drawImage(d,0,f*TS,TS,TS,0,0,48,48);};
      d.onload=paint; paint();
      c.onclick=()=>{S.frame=f;S.playing=false;syncPlay();drawAll(b,t);markFrame();};
      fr.appendChild(c);
    }
    markFrame();
  }
}
function markFrame(){
  const fr=document.getElementById('frames'); if(!fr) return;
  [...fr.children].forEach((c,i)=>c.classList.toggle('on',i===S.frame));
}
function syncPlay(){
  const p=document.getElementById('play'); if(!p) return;
  p.textContent=S.playing?'⏸ пауза':'▶ пуск'; p.classList.toggle('on',S.playing);
}
function seg(id,val,cb){
  const el=document.getElementById(id); if(!el) return;
  [...el.children].forEach(btn=>{
    btn.classList.toggle('on', btn.dataset.v==String(val));
    btn.onclick=()=>{cb(btn.dataset.v);
      [...el.children].forEach(q=>q.classList.toggle('on',q===btn));};
  });
}
function wire(b,t){
  seg('mode',S.mode,v=>{S.mode=v;drawAll(b,t);});
  seg('grid',S.grid,v=>{S.grid=+v;drawAll(b,t);});
  seg('side',S.side,v=>{S.side=v;S.frame=0;renderBlock(b);});
  seg('binary',S.binary?1:0,v=>{S.binary=v==='1';S.frame=0;renderBlock(b);});
  const z=document.getElementById('zoom');
  if(z) z.oninput=()=>{S.zoom=+z.value;drawAll(b,t);};
  const ss=document.getElementById('showseams'); if(ss) ss.onchange=()=>drawAll(b,t);
  const v=document.getElementById('variant');
  if(v){v.value=String(S.variant);
    v.onchange=()=>{S.variant=+v.value;S.frame=0;renderBlock(b);};}
  const p=document.getElementById('play');
  if(p){syncPlay();p.onclick=()=>{S.playing=!S.playing;syncPlay();};}
}

// ───────── диорама: изометрический срез ландшафта ─────────
// Сцена приходит из Python (blocks_iso_preview.scene) — тот же список, что в
// статичном PNG отчёта. Дублировать композицию в JS нельзя: разъедется.
const T={};
function byName(n){
  if(T[n]) return T[n];
  for(const b of BLOCKS){
    for(const t of [b.main,b.top,b.alt,...(b.variants||[])])
      if(t && t.name===n){T[n]=t;return t;}
  }
  return null;
}
function diorama(){
  return SCENE.map(c=>({x:c.x,y:c.y,z:c.z,
                        t:byName(c.side), top:byName(c.top)}));
}
function renderDiorama(){
  const main=document.getElementById('main');
  main.innerHTML=`<h2>Диорама · изометрический срез ландшафта</h2>
    <div class="brief">Срез биома: жилистая почва и обызвествлённый камень внизу,
      пористая кость, бугор квадранта Плоти, некротическое дерево со споровой
      кроной и желатиновая мембрана у подножия. Все грани — реальные текстуры
      сдачи, покадровая анимация плоти и тления работает и здесь.</div>
    <div class="bar">
      <label>Режим</label><div class="seg" id="mode">
        <button data-v="diffuse">Диффуз</button>
        <button data-v="glow">Свечение</button>
        <button data-v="emissive">Эмиссив</button></div>
      <label>Масштаб</label><input type="range" id="zoom" min="14" max="46" value="${Math.max(14,S.dzoom||26)}">
      <button class="play" id="play">⏸ пауза</button>
      <label>кадр <b id="fnum">${S.frame+1}</b>/6</label>
    </div>
    <div class="card"><canvas id="dio"></canvas>
      <div class="legend">Верхняя грань ствола — <code>necrotic_log_top</code>,
        боковые — <code>necrotic_log_side</code>. Порядок отрисовки — по глубине
        (x+y+z), поэтому перекрытия честные.</div></div>`;
  seg('mode',S.mode,v=>{S.mode=v;drawDio();});
  const z=document.getElementById('zoom');
  z.oninput=()=>{S.dzoom=+z.value;drawDio();};
  const p=document.getElementById('play');
  syncPlay(); p.onclick=()=>{S.playing=!S.playing;syncPlay();};
  drawDio();
}
function drawDio(){
  const cv=document.getElementById('dio'); if(!cv) return;
  const w=S.dzoom||26, h=Math.round(w/2), D=w;
  const cells=diorama();
  let xs=[],ys=[];
  for(const c of cells){
    const cx=(c.x-c.y)*w, cy=(c.x+c.y)*h-c.z*D;
    xs.push(cx-w,cx+w); ys.push(cy,cy+h+D);
  }
  const pad=16, x0=Math.min(...xs), y0=Math.min(...ys);
  cv.width=Math.round(Math.max(...xs)-x0)+pad*2;
  cv.height=Math.round(Math.max(...ys)-y0)+pad*2;
  const ctx=cv.getContext('2d'); ctx.imageSmoothingEnabled=false;
  ctx.clearRect(0,0,cv.width,cv.height);
  const ox=pad-x0, oy=pad-y0;
  cells.sort((a,b)=>(a.x+a.y+a.z)-(b.x+b.y+b.z));
  for(const c of cells){
    const cx=ox+(c.x-c.y)*w, cy=oy+(c.x+c.y)*h-c.z*D;
    cube(ctx,cx,cy,w,h,D,c.top||c.t,c.t,S.frame,S.mode);
  }
  const fn=document.getElementById('fnum'); if(fn) fn.textContent=S.frame+1;
}

// ───────── сводка: все фактуры сеткой 4×4 ─────────
function renderSummary(){
  const main=document.getElementById('main');
  const list=[];
  for(const b of BLOCKS){
    list.push(b.main);
    if(b.top) list.push(b.top);
    if(b.alt) list.push(b.alt);
  }
  main.innerHTML=`<h2>Сводка · все фактуры 4×4</h2>
    <div class="brief">Каждая плитка — сетка 4×4 из одного блока ${TS}×${TS}.
      Режим и масштаб наследуются с вкладок.</div>
    <div class="bar"><label>Режим</label><div class="seg" id="mode">
      <button data-v="diffuse">Диффуз</button>
      <button data-v="glow">Свечение</button>
      <button data-v="emissive">Эмиссив</button></div></div>
    <div class="cols" id="gal"></div>`;
  seg('mode',S.mode,v=>{S.mode=v;renderSummary();});
  const gal=document.getElementById('gal');
  list.forEach(t=>{
    const card=document.createElement('div'); card.className='card';
    card.innerHTML='<h3>'+t.name+'</h3>';
    const c=document.createElement('canvas'); card.appendChild(c);
    gal.appendChild(card);
    const n=4,z=Math.max(1,Math.round(64/TS)),size=TS*z,Wd=n*size;
    c.width=Wd;c.height=Wd;
    const ctx=c.getContext('2d');ctx.imageSmoothingEnabled=false;
    checker(ctx,Wd,Wd,8);
    const paint=()=>{for(let y=0;y<n;y++)for(let x=0;x<n;x++)
      paintTile(ctx,t,0,x*size,y*size,size,S.mode,true);};
    const d=img(t.src); d.onload=paint; paint();
  });
}

// ───────── навигация ─────────
function buildNav(){
  const nav=document.getElementById('nav');
  let html='<div class="grp">Обзор</div>';
  html+=`<button data-tab="dio">Диорама<small>изометрический срез</small></button>`;
  html+=`<button data-tab="sum">Сводка<small>все фактуры 4×4</small></button>`;
  html+='<div class="grp">Квадрант Плоти</div>';
  BLOCKS.forEach((b,i)=>{
    if(i===4) html+='<div class="grp">Матрица конверсии</div>';
    html+=`<button data-tab="${i}">${b.title.split('·')[1].trim()}<small>${b.main.name}</small></button>`;
  });
  nav.innerHTML=html;
  [...nav.querySelectorAll('button')].forEach(btn=>{
    btn.onclick=()=>{
      const v=btn.dataset.tab;
      S.tab = v==='dio'?'dio':v==='sum'?'sum':+v;
      S.frame=0; S.variant=-1; S.side='side'; S.binary=false;
      show();
    };
  });
}
function show(){
  [...document.getElementById('nav').querySelectorAll('button')].forEach(b=>
    b.classList.toggle('on', b.dataset.tab==String(S.tab)));
  if(S.tab==='dio') renderDiorama();
  else if(S.tab==='sum') renderSummary();
  else renderBlock(BLOCKS[S.tab]);
}
function tick(){
  if(S.playing){
    let n=6;
    if(typeof S.tab==='number'){const t=currentTex(BLOCKS[S.tab]);n=t.frames;}
    if(n>1){
      S.frame=(S.frame+1)%n;
      if(S.tab==='dio') drawDio();
      else if(typeof S.tab==='number'){
        const b=BLOCKS[S.tab],t=currentTex(b);
        drawAll(b,t); markFrame();
      }
    }
  }
  timer=setTimeout(tick, 160);
}
const _tl=document.getElementById('tslabel'); if(_tl) _tl.textContent=TS+'×'+TS;
buildNav(); show();
// перерисовать, когда data:URI додекодировались
setTimeout(()=>{ if(S.tab==='dio')drawDio(); else if(S.tab==='sum')renderSummary();
                 else {const b=BLOCKS[S.tab];drawAll(b,currentTex(b));} },120);
tick();
</script>
</body>
</html>
"""


def main():
    blocks = build_data()
    scene = diorama_scene()
    payload = json.dumps({"blocks": blocks, "scene": scene, "ts": TS},
                         ensure_ascii=False, separators=(",", ":"))
    html = HTML.replace("__DATA__", payload)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    n_tex = sum(1 for b in blocks for t in
                [b.get("main"), b.get("top"), b.get("alt")] + (b.get("variants") or []) if t)
    print(f"{OUT}")
    print(f"  вкладок блоков: {len(blocks)} (+ диорама, сводка)")
    print(f"  текстур вшито: {n_tex}  кубов диорамы: {len(scene)}"
          f"  размер: {OUT.stat().st_size} байт")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
