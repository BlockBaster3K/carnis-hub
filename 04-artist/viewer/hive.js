// CARNIS · Био-архитектура Улья, часть 1 — живая диорама применения.
//
// Рендерит ванильные Java Block Model JSON (`elements`) в Three.js: каждый
// элемент — набор граней-квадов с per-face UV из текстуры 64x64 (uv-пространство
// 0..16 → 4 px/воксель). Свечение — emissive-проход по _glowmask.png (циан),
// симуляция клиентского хука Интегратора (OptionalGlowLayer в jar entity-only).
//
// Сцены и модели приходят из hive_payload.json (генератор tools/hive_diorama.py).
import * as THREE from 'three';
import { OrbitControls } from './OrbitControls.js';

const DEG = THREE.MathUtils.degToRad;
const $ = (id) => document.getElementById(id);
const app = $('app');

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x12101a);
scene.fog = new THREE.Fog(0x12101a, 260, 620);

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
controls.autoRotateSpeed = 0.8;
controls.maxPolarAngle = Math.PI * 0.52;

scene.add(new THREE.AmbientLight(0x9a8aa0, 0.7));
const key = new THREE.DirectionalLight(0xffe8e0, 1.2); key.position.set(60, 120, -40); scene.add(key);
const rim = new THREE.DirectionalLight(0x6a7aff, 0.45); rim.position.set(-70, 50, 80); scene.add(rim);
const cyanFill = new THREE.PointLight(0x00ffff, 1.2, 260, 1.6); cyanFill.position.set(20, 40, 40); scene.add(cyanFill);

// ─────────────────────────── состояние ───────────────────────────
const S = { glow: true, glowInt: 1.8, wire: false, liquid: true, rotate: true, scene: 'chamber' };
let DATA = null;
const texCache = {}, matCache = {}, geomCache = {};
let world = new THREE.Group(); scene.add(world);
let liquidMeshes = [];
let bounds = new THREE.Box3();

// ─────────────────────────── текстуры / материалы ───────────────────────────
const tl = new THREE.TextureLoader();
let texLoaded = 0, texFailed = 0;
function loadTex(url, onOk) {
  tl.load(url, (t) => {
    t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter;
    t.generateMipmaps = false; t.colorSpace = THREE.SRGBColorSpace;
    t.flipY = false;  // MC-текстура: v=0 сверху; сэмплируем y=v*4 без flip
    texLoaded++; onOk(t);
  }, undefined, (e) => { texFailed++; console.error('текстура не загружена:', url, e); });
}
function isCross(name) {
  return DATA.models[name] && DATA.models[name].elements.some((e) => e.rotation);
}
function material(name) {
  if (!matCache[name]) {
    // Fallback-цвет плоти: блок ВИДЕН сразу и даже при сбое загрузки текстуры.
    // Диффуз догружается по URL (проверенный паттерн entity.js) и подменяет цвет;
    // glow — отдельный emissive-проход по _glowmask.png. Сплошные блоки без
    // alphaTest; cross-модели (жгуты) — cutout alphaTest 0.5 (пиксель-арт X).
    const cross = isCross(name);
    const m = new THREE.MeshStandardMaterial({
      color: 0x9a4a52, emissive: 0x000000, emissiveIntensity: 0,
      roughness: 0.85, metalness: 0.0, side: THREE.DoubleSide,
      alphaTest: cross ? 0.5 : 0, transparent: false,
    });
    matCache[name] = m;
    loadTex(`../textures/block/${name}.png`, (t) => {
      m.map = t; m.color.set(0xffffff); m.needsUpdate = true;
    });
    loadTex(`../textures/block/${name}_glowmask.png`, (t) => {
      m.emissiveMap = t; m.emissive.set(0x00ffff);
      m.emissiveIntensity = S.glow ? S.glowInt : 0; m.needsUpdate = true;
    });
  }
  return matCache[name];
}

// ─────────────────────────── геометрия элементов ───────────────────────────
// Грань = quad [BL,BR,TR,TL] снаружи блока; UV-угол → (u/16, v/16), flipY=false.
function faceCorners(f, t, face) {
  const [x0, y0, z0] = f, [x1, y1, z1] = t;
  switch (face) {
    case 'up':    return { n: [0, 1, 0],  c: [[x0,y1,z1],[x1,y1,z1],[x1,y1,z0],[x0,y1,z0]] };
    case 'down':  return { n: [0,-1, 0],  c: [[x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1]] };
    case 'north': return { n: [0, 0,-1],  c: [[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0]] };
    case 'south': return { n: [0, 0, 1],  c: [[x1,y0,z1],[x0,y0,z1],[x0,y1,z1],[x1,y1,z1]] };
    case 'west':  return { n: [-1,0, 0],  c: [[x0,y0,z1],[x0,y0,z0],[x0,y1,z0],[x0,y1,z1]] };
    case 'east':  return { n: [1, 0, 0],  c: [[x1,y0,z0],[x1,y0,z1],[x1,y1,z1],[x1,y1,z0]] };
  }
}
const FACE_NAMES = ['up', 'down', 'north', 'south', 'east', 'west'];

function pushQuad(pos, nor, uv, idx, fc, uvRect) {
  const [u1, v1, u2, v2] = uvRect;
  const uvs = [[u1, v2], [u2, v2], [u2, v1], [u1, v1]].map(([u, v]) => [u / 16, v / 16]);
  const base = pos.length / 3;
  for (let i = 0; i < 4; i++) {
    pos.push(...fc.c[i]); nor.push(...fc.n); uv.push(...uvs[i]);
  }
  idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
}

// Поворот элемента (Java rotation: origin/axis/angle) — для cross-моделей (X).
function rotVec(v, axis, ang) {
  const a = ang * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  let [x, y, z] = v;
  if (axis === 'y') { return [x * c + z * s, y, -x * s + z * c]; }
  if (axis === 'x') { return [x, y * c - z * s, y * s + z * c]; }
  return [x * c - y * s, x * s + y * c, z];
}
function rotPoint(p, rot) {
  const o = rot.origin;
  const r = rotVec([p[0] - o[0], p[1] - o[1], p[2] - o[2]], rot.axis, rot.angle);
  return [r[0] + o[0], r[1] + o[1], r[2] + o[2]];
}

function blockGeometry(name) {
  if (geomCache[name]) return geomCache[name];
  const pos = [], nor = [], uv = [], idx = [];
  for (const e of DATA.models[name].elements) {
    const rot = e.rotation;
    for (const face of FACE_NAMES) {
      const fd = e.faces[face];
      if (!fd) continue;
      let fc = faceCorners(e.from, e.to, face);
      if (rot) {
        fc = { n: rotVec(fc.n, rot.axis, rot.angle), c: fc.c.map((p) => rotPoint(p, rot)) };
      }
      pushQuad(pos, nor, uv, idx, fc, fd.uv);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  geomCache[name] = g;
  return g;
}

function boxGeometry(from, to) {
  const pos = [], nor = [], uv = [], idx = [];
  const w = to[0] - from[0], h = to[1] - from[1], d = to[2] - from[2];
  for (const face of FACE_NAMES) {
    const fc = faceCorners(from, to, face);
    const a = (face === 'up' || face === 'down') ? [w, d] : (face === 'north' || face === 'south') ? [w, h] : [d, h];
    pushQuad(pos, nor, uv, idx, fc, [0, 0, Math.min(a[0], 16), Math.min(a[1], 16)]);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

// Размещение блока: поворот вокруг центра (8,8) по часовой (конвенция MC y).
function placeBlock(name, x, y, z, ry) {
  const g = new THREE.Group();
  g.position.set(x + 8, y, z + 8);
  g.rotation.y = -DEG(ry);  // DEG — функция degToRad, вызывать, не умножать!
  const mesh = new THREE.Mesh(blockGeometry(name), material(name));
  mesh.userData.struct = true; mesh.userData.texName = name;
  mesh.position.set(-8, 0, -8);
  g.add(mesh);
  world.add(g);
}

// ─────────────────────────── контекст сцены ───────────────────────────
function addGround() {
  const ground = new THREE.Mesh(new THREE.CircleGeometry(220, 64),
    new THREE.MeshStandardMaterial({ color: 0x241a26, roughness: 1, metalness: 0 }));
  ground.rotation.x = -Math.PI / 2; ground.position.y = -0.1; world.add(ground);
  const grid = new THREE.GridHelper(240, 30, 0x3a2f44, 0x2a2434);
  grid.position.y = 0.0; world.add(grid);
}
function addCeiling(c) {
  const mesh = new THREE.Mesh(boxGeometry(c.from, c.to), material(c.tex));
  mesh.userData.struct = true; mesh.userData.texName = c.tex;
  world.add(mesh);
}
function addLiquid(rects) {
  for (const [x0, y, z0, x1, z1] of rects) {
    const g = new THREE.PlaneGeometry(x1 - x0, z1 - z0);
    const m = new THREE.MeshStandardMaterial({
      color: 0x4aff8a, emissive: 0x1a5a30, emissiveIntensity: 0.7,
      transparent: true, opacity: 0.55, roughness: 0.3, metalness: 0.1, side: THREE.DoubleSide,
    });
    const mesh = new THREE.Mesh(g, m);
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.set((x0 + x1) / 2, y, (z0 + z1) / 2);
    world.add(mesh); liquidMeshes.push(mesh);
  }
}

// ─────────────────────────── сборка сцены ───────────────────────────
function buildScene(key) {
  scene.remove(world);
  world = new THREE.Group(); scene.add(world);
  liquidMeshes = [];
  const sc = DATA.scenes[key];
  if (sc.ground) addGround();
  for (const [m, x, y, z, ry] of sc.parts) placeBlock(m, x, y, z, ry);
  if (sc.ceiling) addCeiling(sc.ceiling);
  if (sc.liquid && sc.liquid.length) addLiquid(sc.liquid);
  liquidMeshes.forEach(m => m.visible = S.liquid);
  world.updateMatrixWorld(true);
  bounds.makeEmpty();
  world.traverse(o => {
    if (o.isMesh && o.userData.struct) {
      o.geometry.computeBoundingBox();
      bounds.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld));
    }
  });
  applyCamera(sc.cam);
  $('scene-name').textContent = sc.title.split('·')[0].trim();
  $('scene-count').textContent = `${sc.parts.length} блоков · ${DATA.order.indexOf(key) + 1}/${DATA.order.length}`;
  $('desc').innerHTML = `<b>${sc.title}</b><br>${sc.desc}`;
  const cnt = {};
  for (const [m] of sc.parts) cnt[m] = (cnt[m] || 0) + 1;
  $('meta').innerHTML = 'модели в сцене: ' + Object.entries(cnt).map(([m, n]) => `${m}×${n}`).join(', ');
}

function applyCamera(cam) {
  camera.position.set(cam[0], cam[1], cam[2]);
  controls.target.set(cam[3], cam[4], cam[5]);
  controls.update();
}
function viewPreset(kind) {
  const c = bounds.getCenter(new THREE.Vector3());
  const sz = bounds.getSize(new THREE.Vector3());
  const r = Math.max(sz.x, sz.y, sz.z);
  if (kind === 'front') camera.position.set(c.x, c.y + r * 0.25, c.z + r * 1.5);
  else if (kind === 'top') camera.position.set(c.x + 0.01, c.y + r * 1.7, c.z + r * 0.4);
  else { const cam = DATA.scenes[S.scene].cam; camera.position.set(cam[0], cam[1], cam[2]); }
  controls.target.copy(c);
  if (kind === 'hero') { const cam = DATA.scenes[S.scene].cam; controls.target.set(cam[3], cam[4], cam[5]); }
  controls.update();
}

// ─────────────────────────── управление ───────────────────────────
function setGlow(on) {
  S.glow = on; $('btn-glow').classList.toggle('active', on);
  for (const m of Object.values(matCache)) m.emissiveIntensity = on ? S.glowInt : 0;
}
function setWire(on) {
  S.wire = on; $('btn-wire').classList.toggle('active', on);
  for (const m of Object.values(matCache)) m.wireframe = on;
}
function setLiquid(on) {
  S.liquid = on; $('btn-liquid').classList.toggle('active', on);
  liquidMeshes.forEach(m => m.visible = on);
}
function setRotate(on) {
  S.rotate = on; $('btn-rotate').classList.toggle('active', on);
  controls.autoRotate = on;
}
function selectScene(key) {
  S.scene = key;
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('active', b.dataset.scene === key));
  buildScene(key);
}

function wireUI() {
  const tabs = $('tabs');
  const subs = { chamber: 'все 4 структуры', tendrils: 'рост с потолка', pylon: 'сеть 3/4/5 блоков',
                 crucible: 'чаши 3×3 / 5×5', barricade: 'периметр + ворота' };
  for (const key of DATA.order) {
    const b = document.createElement('button');
    b.dataset.scene = key;
    b.innerHTML = `${DATA.scenes[key].title.split('·')[0].trim()}<small>${subs[key]}</small>`;
    b.onclick = () => selectScene(key);
    tabs.appendChild(b);
  }
  $('btn-glow').onclick = () => setGlow(!S.glow);
  $('btn-wire').onclick = () => setWire(!S.wire);
  $('btn-liquid').onclick = () => setLiquid(!S.liquid);
  $('btn-rotate').onclick = () => setRotate(!S.rotate);
  $('btn-reset').onclick = () => applyCamera(DATA.scenes[S.scene].cam);
  $('glow-int').oninput = (e) => {
    S.glowInt = e.target.value / 10; $('glow-val').textContent = S.glowInt.toFixed(1);
    if (S.glow) for (const m of Object.values(matCache)) m.emissiveIntensity = S.glowInt;
  };
  document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => {
    document.querySelectorAll('[data-view]').forEach(x => x.classList.remove('active'));
    b.classList.add('active'); viewPreset(b.dataset.view);
  });
  addEventListener('keydown', (e) => {
    const n = parseInt(e.key);
    if (n >= 1 && n <= DATA.order.length) selectScene(DATA.order[n - 1]);
    else if (e.key === 'g' || e.key === 'G' || e.key === 'п') setGlow(!S.glow);
    else if (e.key === 'r' || e.key === 'R' || e.key === 'к') setRotate(!S.rotate);
  });
  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });
}

// ─────────────────────────── запуск ───────────────────────────
async function main() {
  const resp = await fetch('./hive_payload.json');
  DATA = await resp.json();
  wireUI();
  selectScene('chamber');
  $('loading').style.display = 'none';
  renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
  // тест-хук для смоук-теста (jsdom): инспекция графа сцены без браузера
  window.__hive = { world: () => world, bounds: () => bounds, state: S,
                    data: () => DATA, selectScene, setGlow, setLiquid, matCache, geomCache,
                    texStatus: () => ({ loaded: texLoaded, failed: texFailed }) };
}
main().catch(err => { $('loading').textContent = 'ОШИБКА: ' + err.message; console.error(err); });
