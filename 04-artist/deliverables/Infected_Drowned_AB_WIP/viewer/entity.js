// CARNIS 3D Viewer — универсальная витрина существ Улья.
//
// Конвенция поворотов совпадает с офлайн-рендерером Художника
// (04-artist/tools/geo_render.py::_gecko_R): R = Rz(-rz) @ Ry(+ry) @ Rx(-rx).
// В Three.js это порядок Эйлера 'ZYX' с инверсией x и z. Старая витрина
// Нексуса использует 'XYZ' — для статичной модели это неотличимо, но для
// анимированного позвоночника Плоторождённого давало бы неверные позы.
//
// Размещение кубов относительно pivot кости + position-канал аддитивно —
// проверено эквивалентным matrix-разложению geo_render (T(p)·R·S·T(-p)).
import * as THREE from 'three';
import { OrbitControls } from './OrbitControls.js';

const DEG = THREE.MathUtils.degToRad;
const FACE_ORDER = ['east', 'west', 'up', 'down', 'south', 'north']; // +x,-x,+y,-y,+z,-z
const app = document.getElementById('app');
const $ = (id) => document.getElementById(id);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x14121a);

const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.1, 2000);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
app.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.autoRotate = true;
controls.autoRotateSpeed = 1.0;
controls.maxPolarAngle = Math.PI * 0.55;

scene.add(new THREE.AmbientLight(0xc7bdc2, 1.05));
const key = new THREE.DirectionalLight(0xffe8e0, 1.15); key.position.set(24, 44, -28); scene.add(key);
const rim = new THREE.DirectionalLight(0xd2c8cc, 0.85); rim.position.set(-28, 22, 32); scene.add(rim);
const glowLight = new THREE.PointLight(0x00ffff, 2.0, 90, 1.8); scene.add(glowLight);

const ground = new THREE.Mesh(new THREE.CircleGeometry(1, 64),
  new THREE.MeshStandardMaterial({ color: 0x1c1822, roughness: 1, metalness: 0 }));
ground.rotation.x = -Math.PI / 2; ground.position.y = -0.06; scene.add(ground);
let grid = null;

const tl = new THREE.TextureLoader();
function pixelTex(url) {
  const t = tl.load(url);
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.NearestFilter;
  t.generateMipmaps = false;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

let manifest = [], meta = null, boneMap = {}, clips = {}, clipKeys = [];
let root = new THREE.Group(); scene.add(root);
let mat = null, disposables = [];
let previewHarpoon = null;
let current = null, animTime = 0, playing = true, glowOn = true, speed = 1, glowInt = 1.6;
let viewMode = 'hero', modelH = 32, modelCenter = new THREE.Vector3(0, 16, 0);

// ── UV ──
function faceRects(c) {
  const uv = c.uv;
  if (uv && !Array.isArray(uv)) {
    const out = {};
    for (const f of FACE_ORDER) if (uv[f]) out[f] = [uv[f].uv[0], uv[f].uv[1], uv[f].uv_size[0], uv[f].uv_size[1]];
    return out;
  }
  const [u, v] = uv, [w, h, d] = c.size;   // классический box-UV Bedrock
  return { up: [u + d, v, w, d], down: [u + d + w, v, w, d], east: [u, v + d, d, h],
           north: [u + d, v + d, w, h], west: [u + d + w, v + d, d, h], south: [u + d + w + d, v + d, w, h] };
}

function makeCube(c, pivot, W, H) {
  const [w, h, d] = c.size;
  const inf = c.inflate || 0;
  const geo = new THREE.BoxGeometry(w + 2 * inf, h + 2 * inf, d + 2 * inf);
  const rects = faceRects(c);
  const uv = geo.attributes.uv;
  for (let fi = 0; fi < 6; fi++) {
    const r = rects[FACE_ORDER[fi]];
    if (!r) continue;
    const [ru, rv, rw, rh] = r;
    for (let vi = 0; vi < 4; vi++) {
      const idx = fi * 4 + vi;
      const u0 = fi < 2 ? 1 - uv.getX(idx) : uv.getX(idx), v0 = uv.getY(idx);
      uv.setXY(idx, (ru + u0 * rw) / W, 1 - (rv + (1 - v0) * rh) / H);
    }
  }
  uv.needsUpdate = true;
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.set(c.origin[0] + w / 2 - pivot[0], c.origin[1] + h / 2 - pivot[1], c.origin[2] + d / 2 - pivot[2]);
  disposables.push(geo);
  return mesh;
}

function disposeModel() {
  root.clear(); previewHarpoon = null;
  for (const d of disposables) d.dispose();
  disposables = [];
  if (mat) { if (mat.map) mat.map.dispose(); if (mat.emissiveMap) mat.emissiveMap.dispose(); mat.dispose(); }
  boneMap = {}; clips = {}; clipKeys = []; current = null;
}

// ── загрузка модели ──
async function loadModel(name) {
  $('loading').style.display = 'flex';
  $('loading').textContent = 'ЗАГРУЗКА: ' + name.toUpperCase() + '…';
  disposeModel();
  meta = manifest.find((m) => m.name === name);
  const geo = await (await fetch(`../models/${name}.geo.json?v=drowned-r2`)).json();
  const g = geo['minecraft:geometry'][0];
  const W = g.description.texture_width, H = g.description.texture_height;

  const tex = pixelTex(`../textures/${name}.png?v=drowned-r2`);
  const glowTex = meta.glow ? pixelTex(`../textures/${name}_glowmask.png?v=drowned-r2`) : null;
  mat = new THREE.MeshStandardMaterial({
    map: tex, emissiveMap: glowTex, emissive: new THREE.Color(glowTex ? 0xffffff : 0x000000),
    emissiveIntensity: glowInt, roughness: 0.82, metalness: 0.0, alphaTest: 0.5,
  });

  clips = {};
  try {
    const anim = await (await fetch(`../animations/${name}.animation.json?v=drowned-r2`)).json();
    clips = anim.animations || {};
  } catch (e) { clips = {}; }
  clipKeys = Object.keys(clips);

  for (const b of g.bones) {
    const grp = new THREE.Group(); grp.name = b.name;
    boneMap[b.name] = { group: grp, pivot: b.pivot || [0, 0, 0], rot: b.rotation || [0, 0, 0], parent: b.parent };
  }
  for (const b of g.bones) {
    const info = boneMap[b.name];
    const pp = b.parent && boneMap[b.parent] ? boneMap[b.parent].pivot : [0, 0, 0];
    info.group.position.set(info.pivot[0] - pp[0], info.pivot[1] - pp[1], info.pivot[2] - pp[2]);
    info.basePos = info.group.position.clone();
    setRot(info, info.rot);
    if (b.parent && boneMap[b.parent]) boneMap[b.parent].group.add(info.group); else root.add(info.group);
  }
  for (const b of g.bones) {
    const info = boneMap[b.name];
    for (const c of (b.cubes || [])) info.group.add(makeCube(c, info.pivot, W, H));
  }

  if (name === 'infected_drowned_a') await attachHarpoonPreview();

  // ── сцена под габарит модели
  modelH = Math.max(8, meta.size[1] * 16);
  modelCenter.set(meta.center[0], meta.size[1] * 8, meta.center[2]);
  const span = Math.max(modelH, meta.size[0] * 16, meta.size[2] * 16);
  ground.scale.set(span * 1.15, span * 1.15, 1);
  if (grid) { scene.remove(grid); grid.geometry.dispose(); grid.material.dispose(); }
  grid = new THREE.GridHelper(span * 2.3, Math.round(span * 2.3 / 2), 0x4a3a4a, 0x2a2430);
  grid.visible = $('btn-grid').classList.contains('active');
  scene.add(grid);
  scene.fog = new THREE.Fog(0x14121a, span * 2.6, span * 6);
  controls.minDistance = span * 0.5;
  controls.maxDistance = span * 5;
  const gc = meta.glow_color || '#00ffff';
  glowLight.color.set(gc);
  glowLight.distance = span * 2.2;
  glowLight.position.set(modelCenter.x, modelH * 0.82, modelCenter.z - span * 0.18);
  document.documentElement.style.setProperty('--accent', gc);

  // ── HUD
  const cl = meta.clips;
  $('meta').innerHTML =
    `<b>${meta.cubes}</b> кубов · <b>${meta.bones}</b> костей · атлас <b>${meta.atlas[0]}×${meta.atlas[1]}</b><br>` +
    `габарит В×Ш×Г <b>${meta.size[1]}×${meta.size[0]}×${meta.size[2]}</b> блока · ${meta.box_uv ? 'box-UV' : 'per-face UV'}<br>` +
    (meta.glow
      ? `эмиссив <b>${meta.glow_px} px</b> · ${meta.glow_colors.map((c) => `<span style="color:${c}">${c}</span>`).join(' ')}`
      : `<span class="warn">без glowmask</span>`) +
    `<br>${cl.length ? `${cl.length} клипов · ключи 24/с` : '<span class="warn">статичная модель</span>'}`;
  const box = $('clips'); box.innerHTML = '';
  if (!clipKeys.length) {
    box.innerHTML = '<span class="note">анимаций нет — покоящаяся геометрия</span>';
  }
  for (const k of clipKeys) {
    const c = clips[k];
    const b = document.createElement('button');
    b.textContent = k.split('.').pop();
    b.title = `${c.animation_length}s · ${c.loop ? 'loop' : 'one-shot'}`;
    b.dataset.key = k;
    b.onclick = () => setClip(k);
    box.appendChild(b);
  }
  const dash = $('dash-link');
  dash.href = `../previews/${name}_dashboard.png`;
  dash.textContent = `дашборд ${name}`;

  setView(viewMode);
  if (clipKeys.length) {
    const idle = clipKeys.find((k) => k.endsWith('.idle')) || clipKeys[0];
    setClip(idle);
  } else {
    resetBones();
    $('clip-name').textContent = 'покой';
    $('clip-len').textContent = ''; $('clip-loop').textContent = '';
    $('timeline').value = 0;
  }
  history.replaceState(null, '', '?model=' + encodeURIComponent(name));
  $('loading').style.display = 'none';
}

function setRot(info, r) {
  // GeckoLib: Rz(-z)·Ry(y)·Rx(-x) → Three.js Euler order 'ZYX'
  info.group.rotation.set(DEG(-r[0]), DEG(r[1]), DEG(-r[2]), 'ZYX');
}

function resetBones() {
  for (const k in boneMap) {
    const info = boneMap[k];
    setRot(info, info.rot);
    info.group.scale.set(1, 1, 1);
    info.group.position.copy(info.basePos);
  }
}

// ── анимации ──
// Ключи в ассетах разнородны: новые пишут '0.00', легаси — '0', '0.0',
// '0.0000', '0.0833'. Поиск по toFixed(2) терял легаси-каналы, поэтому
// ключи парсятся в числа один раз и кэшируются по объекту канала.
const chanCache = new WeakMap();
function entries(kf) {
  let e = chanCache.get(kf);
  if (!e) {
    e = Object.keys(kf).map((k) => [parseFloat(k), kf[k]]).sort((a, b) => a[0] - b[0]);
    chanCache.set(kf, e);
  }
  return e;
}
function asVec(v) {
  if (Array.isArray(v)) return v;
  if (typeof v === 'number') return [v, v, v];
  if (v && Array.isArray(v.post)) return v.post;
  if (v && Array.isArray(v.pre)) return v.pre;
  return null;
}
function sample(kf, t) {
  const e = entries(kf);
  if (!e.length) return null;
  if (t <= e[0][0]) return asVec(e[0][1]);
  if (t >= e[e.length - 1][0]) return asVec(e[e.length - 1][1]);
  for (let i = 0; i < e.length - 1; i++) {
    const [a, va0] = e[i], [b, vb0] = e[i + 1];
    if (a <= t && t <= b) {
      const va = asVec(va0), vb = asVec(vb0);
      if (!va || !vb) return va;
      const f = b > a ? (t - a) / (b - a) : 0;
      return va.map((x, j) => x + (vb[j] - x) * f);
    }
  }
  return asVec(e[e.length - 1][1]);
}

function applyPose(name, t) {
  const clip = clips[name];
  if (!clip) return null;
  const L = clip.animation_length || 0.05;
  const loop = clip.loop === true || clip.loop === 'loop';
  const tt = loop ? (t % L) : Math.min(t, L);
  resetBones();
  for (const bn in clip.bones) {
    const info = boneMap[bn]; if (!info) continue;
    const ch = clip.bones[bn];
    if (ch.rotation) {
      const v = sample(ch.rotation, tt);
      if (v) setRot(info, [info.rot[0] + v[0], info.rot[1] + v[1], info.rot[2] + v[2]]);
    }
    if (ch.scale) { const v = sample(ch.scale, tt); if (v) info.group.scale.set(v[0], v[1], v[2]); }
    if (ch.position) {
      const v = sample(ch.position, tt);
      if (v) info.group.position.set(info.basePos.x + v[0], info.basePos.y + v[1], info.basePos.z + v[2]);
    }
  }
  return { tt, L, loop };
}

function setClip(name) {
  current = name; animTime = 0; playing = true;
  $('btn-play').textContent = 'пауза'; $('btn-play').classList.add('active');
  $('clip-name').textContent = name.split('.').pop();
  const c = clips[name];
  $('clip-len').textContent = '/ ' + (c.animation_length || 0).toFixed(2) + 's';
  $('clip-loop').textContent = c.loop ? '· loop' : '· one-shot';
  for (const b of $('clips').querySelectorAll('button')) b.classList.toggle('active', b.dataset.key === name);
}

function setView(mode) {
  viewMode = mode;
  const span = Math.max(modelH, 16);
  const dist = span * 1.75;
  const dirs = { front: [0, 0.06, -1], back: [0, 0.06, 1], left: [1, 0.06, 0], hero: [0.62, 0.30, -1] };
  const d = new THREE.Vector3(...(dirs[mode] || dirs.hero)).normalize().multiplyScalar(dist);
  controls.target.copy(modelCenter);
  camera.position.copy(modelCenter).add(d);
  controls.update();
  for (const b of document.querySelectorAll('[data-view]')) b.classList.toggle('active', b.dataset.view === mode);
}

// ── UI ──
$('model-select').onchange = (e) => loadModel(e.target.value).catch(showErr);
$('btn-play').onclick = () => {
  playing = !playing;
  $('btn-play').textContent = playing ? 'пауза' : 'играть';
  $('btn-play').classList.toggle('active', playing);
};
$('btn-restart').onclick = () => { animTime = 0; playing = true; $('btn-play').textContent = 'пауза'; $('btn-play').classList.add('active'); };
$('timeline').oninput = (e) => {
  const c = clips[current]; if (!c) return;
  playing = false; $('btn-play').textContent = 'играть'; $('btn-play').classList.remove('active');
  animTime = (e.target.value / 1000) * (c.animation_length || 1);
};
$('speed').oninput = (e) => { speed = e.target.value / 100; $('speed-val').textContent = speed.toFixed(1) + '×'; };
$('glow-int').oninput = (e) => { glowInt = e.target.value / 10; $('glow-val').textContent = glowInt.toFixed(1); };
$('btn-glow').onclick = (e) => { glowOn = !glowOn; e.target.classList.toggle('active', glowOn); };
$('btn-rotate').onclick = (e) => { controls.autoRotate = !controls.autoRotate; e.target.classList.toggle('active', controls.autoRotate); };
$('btn-wire').onclick = (e) => { if (mat) mat.wireframe = !mat.wireframe; e.target.classList.toggle('active', mat.wireframe); };
$('btn-grid').onclick = (e) => {
  const on = !e.target.classList.contains('active');
  e.target.classList.toggle('active', on);
  ground.visible = on; if (grid) grid.visible = on;
};
$('btn-reset').onclick = () => setView('hero');
for (const b of document.querySelectorAll('[data-view]')) b.onclick = () => setView(b.dataset.view);
addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
addEventListener('keydown', (e) => {
  if (e.code === 'Space') { e.preventDefault(); $('btn-play').click(); }
  if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') {
    e.preventDefault();
    playing = false; $('btn-play').textContent = 'играть'; $('btn-play').classList.remove('active');
    animTime = Math.max(0, animTime + (e.code === 'ArrowRight' ? 0.05 : -0.05));
  }
});

function showErr(err) {
  $('loading').style.display = 'flex';
  $('loading').textContent = 'ОШИБКА: ' + err.message;
  console.error(err);
}

// ── цикл ──
const clock = new THREE.Clock();
function tick() {
  requestAnimationFrame(tick);
  const dt = Math.min(clock.getDelta(), 0.05);
  if (playing) animTime += dt * speed;
  const st = current ? applyPose(current, animTime) : null;
  if (st) {
    $('clip-time').textContent = st.tt.toFixed(2) + 's';
    if (playing) $('timeline').value = Math.round((st.tt / st.L) * 1000);
    // death держит финальную позу; прочие one-shot возвращаются в idle, как в игре
    if (!st.loop && st.tt >= st.L && playing) {
      if (current.endsWith('.death')) { playing = false; $('btn-play').textContent = 'играть'; $('btn-play').classList.remove('active'); }
      else { const idle = clipKeys.find((k) => k.endsWith('.idle')); if (idle) setClip(idle); }
    }
  }
  if (previewHarpoon) previewHarpoon.visible = $('chk-harpoon').checked && !!st && !!current && current.endsWith('.harpoon') && st.tt < 1.14;
  let gi = glowOn ? glowInt : 0;
  if ($('chk-fade').checked && current && current.endsWith('.death') && st) {
    gi *= Math.max(0, 1 - st.tt / st.L);   // симуляция uniform-а OptionalGlowLayer
  }
  if (mat) mat.emissiveIntensity = gi;
  const pulse = 0.5 + 0.5 * Math.sin(animTime * (2 * Math.PI / 2.5));
  glowLight.intensity = glowOn ? (0.9 + 0.8 * pulse) * (gi / 1.6) : 0;
  controls.update();
  renderer.render(scene, camera);
}

(async () => {
  try {
    manifest = (await (await fetch('./models.json?v=drowned-r2')).json()).models;
    const sel = $('model-select');
    for (const m of manifest) {
      const o = document.createElement('option');
      o.value = m.name;
      o.textContent = (m.name.endsWith('_a') ? 'A — Глубинный гарпунщик' : m.name.endsWith('_b') ? 'B — Глубинная мина' : 'Гарпун — отдельный предмет') + ` · ${m.cubes} кубов`;
      sel.appendChild(o);
    }
    // ?model= надёжнее хэша: прокси превью может терять фрагмент URL
    const want = new URLSearchParams(location.search).get('model')
      || decodeURIComponent(location.hash.slice(1));
    const start = manifest.some((m) => m.name === want) ? want : manifest[0].name;
    sel.value = start;
    await loadModel(start);
    tick();
  } catch (err) { showErr(err); }
})();

// Предпросмотр отдельной геометрии в правой руке; не часть игровой модели.
async function attachHarpoonPreview() {
  const response = await fetch('../models/drowned_sinew_harpoon.geo.json?v=drowned-r2');
  if (!response.ok) throw new Error('Не удалось загрузить модель гарпуна');
  const data = await response.json();
  const geometry = data['minecraft:geometry'][0];
  const texture = pixelTex('../textures/drowned_sinew_harpoon.png?v=drowned-r2');
  const material = new THREE.MeshStandardMaterial({map:texture, roughness:.82, metalness:0, alphaTest:.5});
  disposables.push(texture, material);
  const local = {};
  for (const b of geometry.bones) local[b.name] = {group:new THREE.Group(), pivot:b.pivot || [0,0,0], rot:b.rotation || [0,0,0]};
  for (const b of geometry.bones) {
    const info = local[b.name], parent = b.parent ? local[b.parent] : null;
    const pp = parent ? parent.pivot : [0,0,0];
    info.group.position.set(...info.pivot.map((v,i)=>v-pp[i]));
    setRot(info,info.rot);
    if (parent) parent.group.add(info.group);
    for (const c of b.cubes || []) {
      const mesh = makeCube(c,info.pivot,128,128); mesh.material=material; info.group.add(mesh);
    }
  }
  previewHarpoon = new THREE.Group();
  // Рукоять модели в локальной точке y≈6.35, кисть в y≈-9.5 от плеча.
  previewHarpoon.rotation.x = 100 * Math.PI / 180;
  previewHarpoon.position.set(0, -9.5 - 6.35 * Math.cos(previewHarpoon.rotation.x), -6.35 * Math.sin(previewHarpoon.rotation.x));
  previewHarpoon.add(local.root.group);
  previewHarpoon.visible=false;
  boneMap.rightArm.group.add(previewHarpoon);
}
