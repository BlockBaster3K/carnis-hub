// CARNIS · Кровавая плоть + Вены заражения — 3D-витрина (ревизия Директора).
//
// Показывает НА ОБЪЁМЕ: новую живую плоть (3 варианта, кровавое мясо) и вены
// заражения (12 текстур: 4 тира × 3 варианта) как cutout-оверлей на гранях блока.
// Сцены: варианты плоти · вены на плоти · вены на грунте · бесшовный пол · диорама.
// Вены НЕ вращаются (директива ТЗ); общая периодическая кромка → любые варианты стыкуются.
import * as THREE from 'three';
import { OrbitControls } from './OrbitControls.js';

const $ = (id) => document.getElementById(id);
const app = $('app');
const B = 16;                       // ребро блока (16 = 1 блок MC)
const VSUF = ['', '_v1', '_v2'];
const TIERS = [1, 2, 3, 4];

const SCENES = [
  { key: 'flesh',       title: 'Плоть · варианты',   sub: '3 варианта кровавого мяса' },
  { key: 'veins_flesh', title: 'Вены на плоти',      sub: '12 шт: 4 тира × 3 варианта' },
  { key: 'veins_soil',  title: 'Вены на грунте',     sub: 'как заражённая стена в игре' },
  { key: 'floor',       title: 'Плоть · бесшовный пол', sub: '8×8, случайные варианты/повороты' },
  { key: 'diorama',     title: 'Диорама заражения',  sub: 'пол плоти + стена вен T1→T4' },
];

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x161012);
scene.fog = new THREE.Fog(0x161012, 480, 1300);

const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.1, 4000);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
app.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.6;
controls.maxPolarAngle = Math.PI * 0.52;

scene.add(new THREE.AmbientLight(0xa89098, 0.8));
const key = new THREE.DirectionalLight(0xffe8e0, 1.15); key.position.set(90, 170, -70); scene.add(key);
const rim = new THREE.DirectionalLight(0x7a6aff, 0.32); rim.position.set(-100, 70, 110); scene.add(rim);
const cyanFill = new THREE.PointLight(0x00ffff, 0.55, 600, 1.8); cyanFill.position.set(50, 80, 70); scene.add(cyanFill);

// ─────────────────────────── состояние ───────────────────────────
const S = { glow: true, glowInt: 1.6, rotate: true, spin: true, scene: 'diorama', seed: 20261128 };
const VEIN_GLOW_SCALE = 0.15;   // вены: мягкий влажный блик, НЕ свечение нервов (ред.11)
const veinGlow = () => S.glow ? S.glowInt * VEIN_GLOW_SCALE : 0;
let world = new THREE.Group(); scene.add(world);
let bounds = new THREE.Box3();
const fleshMat = [];                // [v] -> material (diffuse + cyan glow)
const veinMat = [];                 // [tier-1][v] -> cutout overlay material
let dirtMat = null;
let texLoaded = 0, texFailed = 0;
const TEX_TOTAL = 30;               // 3 плоти × (diffuse+glow) + 12 вен × (diffuse+glow)
function texStatus() {
  const el = $('tex-status');
  if (el) el.textContent = `текстуры: ${texLoaded}/${TEX_TOTAL}` + (texFailed ? ` (сбой ${texFailed})` : '');
}

// ─────────────────────────── текстуры / материалы ───────────────────────────
const tl = new THREE.TextureLoader();
function loadTex(url, onOk) {
  tl.load(url, (t) => {
    t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter;
    t.generateMipmaps = false; t.colorSpace = THREE.SRGBColorSpace;
    t.flipY = false;
    texLoaded++; texStatus(); onOk(t);
  }, undefined, (e) => { texFailed++; texStatus(); console.error('текстура не загружена:', url, e); });
}

function proceduralDirt() {
  // Грунт-хост для вен (как земля на скрине Директора) — процедурный, без чужих вен.
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(128, 128);
  let a = 99173;
  const rnd = () => { a = (a * 1664525 + 1013904223) >>> 0; return a / 4294967296; };
  for (let i = 0; i < 128 * 128; i++) {
    const n = (rnd() - 0.5) * 34;
    const speck = rnd() < 0.06 ? -26 : 0;
    img.data[i * 4] = Math.max(0, Math.min(255, 134 + n + speck));
    img.data[i * 4 + 1] = Math.max(0, Math.min(255, 96 + n * 0.8 + speck));
    img.data[i * 4 + 2] = Math.max(0, Math.min(255, 67 + n * 0.6 + speck));
    img.data[i * 4 + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter;
  t.generateMipmaps = false; t.colorSpace = THREE.SRGBColorSpace; t.flipY = false;
  return t;
}

function buildMaterials() {
  for (let v = 0; v < 3; v++) {
    const m = new THREE.MeshStandardMaterial({ color: 0x8a2a30, roughness: 0.5, metalness: 0,
      emissive: 0x000000, emissiveIntensity: 0 });
    fleshMat[v] = m;
    loadTex(`../textures/block/living_flesh_block${VSUF[v]}.png`, (t) => {
      m.map = t; m.color.set(0xffffff); m.needsUpdate = true;
    });
    loadTex(`../textures/block/living_flesh_block${VSUF[v]}_glowmask.png`, (t) => {
      m.emissiveMap = t; m.emissive.set(0x00ffff);
      m.emissiveIntensity = S.glow ? S.glowInt : 0; m.needsUpdate = true;
    });
  }
  for (let ti = 0; ti < 4; ti++) {
    veinMat[ti] = [];
    for (let v = 0; v < 3; v++) {
      const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.62, metalness: 0,
        alphaTest: 0.5, transparent: false, side: THREE.FrontSide,
        emissive: 0x000000, emissiveIntensity: 0 });
      veinMat[ti][v] = m;
      const nm = `vein_t${ti + 1}_var${v + 1}`;
      loadTex(`../textures/block/${nm}.png`, (t) => { m.map = t; m.needsUpdate = true; });
      loadTex(`../textures/block/${nm}_glowmask.png`, (t) => {
        m.emissiveMap = t; m.emissive.set(0xffffff);   // natural wet highlight (ред.11), not cyan
        m.emissiveIntensity = veinGlow(); m.needsUpdate = true;
      });
    }
  }
  dirtMat = new THREE.MeshStandardMaterial({ map: proceduralDirt(), roughness: 0.95, metalness: 0 });
}

// ─────────────────────────── геометрия ───────────────────────────
const geomCache = {};
function boxGeom(k, flip) {
  const ck = `${k}_${flip}`;
  if (geomCache[ck]) return geomCache[ck];
  const g = new THREE.BoxGeometry(B, B, B);
  const uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) {
    let u = uv.getX(i) - 0.5, v = uv.getY(i) - 0.5;
    if (flip) u = -u;
    for (let r = 0; r < k; r++) { const t = u; u = v; v = -t; }
    uv.setXY(i, u + 0.5, v + 0.5);
  }
  uv.needsUpdate = true; geomCache[ck] = g; return g;
}
const veinGeom = new THREE.BoxGeometry(B + 0.3, B + 0.3, B + 0.3);  // зазор 0.15 → без z-fighting

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// блок: host-куб + опциональный cutout-оверлей вен (вены без поворота)
function addBlock(gx, gy, gz, hostMat, opts = {}) {
  const k = opts.k || 0, flip = !!opts.flip;
  const host = new THREE.Mesh(boxGeom(k, flip), hostMat);
  host.position.set(gx * B + B / 2, gy * B + B / 2, gz * B + B / 2);
  world.add(host);
  if (opts.vein) {
    const [tier, v] = opts.vein;
    const ov = new THREE.Mesh(veinGeom, veinMat[tier - 1][v]);
    ov.position.copy(host.position);
    ov.renderOrder = 2;
    world.add(ov);
  }
  return host;
}

// текстовый спрайт-подпись
function makeLabel(text, color = '#ff8a7a', size = 44) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 80;
  const ctx = c.getContext('2d');
  ctx.font = `bold ${size}px "DejaVu Sans", sans-serif`;
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillStyle = 'rgba(20,12,14,0.65)'; ctx.fillRect(0, 0, 256, 80);
  ctx.fillStyle = color; ctx.fillText(text, 128, 42);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: false }));
  sp.scale.set(B * 2.4, B * 0.75, 1);
  return sp;
}
function label(text, x, y, z, color) {
  const sp = makeLabel(text, color); sp.position.set(x, y, z); sp.renderOrder = 10; world.add(sp);
}

// ─────────────────────────── сцены ───────────────────────────
function buildFlesh(rng) {
  // 3 патча 3×3 (v0/v1/v2) в ряд, без поворота — текстура читается.
  const patch = 3, gap = 2;
  for (let v = 0; v < 3; v++) {
    const px = v * (patch + gap);
    for (let z = 0; z < patch; z++) for (let x = 0; x < patch; x++)
      addBlock(px + x, 0, z, fleshMat[v], { k: 0 });
    label('v' + v, (px + patch / 2) * B, B * 1.4, (patch / 2) * B, '#ffd0c0');
  }
}

function buildVeinsGrid(host) {
  const sp = 2.7;                   // spacing в блоках
  for (let ti = 0; ti < 4; ti++) {
    for (let v = 0; v < 3; v++) {
      addBlock(v * sp, 0, ti * sp, host === 'flesh' ? fleshMat[v] : dirtMat, { vein: [ti + 1, v] });
    }
    label('T' + (ti + 1), -sp * 0.75 * B, B * 0.7, ti * sp * B + B / 2, '#ff6a5a');
  }
  for (let v = 0; v < 3; v++)
    label('v' + v, v * sp * B + B / 2, B * 0.7, -sp * 0.75 * B, '#ffd0c0');
}

function buildFloor(rng) {
  const N = 8;
  for (let z = 0; z < N; z++) for (let x = 0; x < N; x++) {
    const v = S.spin ? Math.floor(rng() * 3) : 0;
    const k = S.spin ? Math.floor(rng() * 4) : 0;
    const flip = S.spin ? rng() < 0.5 : false;
    addBlock(x, 0, z, fleshMat[v], { k, flip });
  }
}

function buildDiorama(rng) {
  const W = 12, D = 10;
  const rv = () => Math.floor(rng() * 3);
  // пол — живая плоть, случайные варианты/повороты (бесшовно)
  for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) {
    const v = S.spin ? rv() : 0, k = S.spin ? Math.floor(rng() * 4) : 0, flip = S.spin ? rng() < 0.5 : false;
    const nearWall = z <= 2 && x % 2 === 0;
    const vein = nearWall ? [z === 1 ? 3 : 2, rv()] : null;   // заражение ползёт в плоть
    addBlock(x, 0, z, fleshMat[v], { k, flip, vein });
  }
  // задняя стена — грунт с венами T1→T4 слева направо (градация заражения)
  for (let x = 0; x < W; x++) {
    const tier = Math.min(4, 1 + Math.floor(x / 3));
    for (let y = 1; y <= 4; y++)
      addBlock(x, y, 0, dirtMat, { vein: [tier, rv()] });
  }
  // угол, почти поглощённый: колонна плоти с T4
  for (let y = 1; y <= 3; y++) addBlock(W - 1, y, D - 1, fleshMat[rv()], { vein: [4, rv()] });
  // бугор плоти в центре с T3
  [[5, 5], [6, 5], [5, 6], [6, 6]].forEach(([x, z]) => addBlock(x, 1, z, fleshMat[rv()], { vein: [3, rv()] }));
  addBlock(6, 2, 5, fleshMat[rv()], { vein: [4, rv()] });
  label('T1 → T4  (стена заражения)', W / 2 * B, B * 5.6, 0, '#ff6a5a');
}

function buildScene(key) {
  scene.remove(world);
  world = new THREE.Group(); scene.add(world);
  const rng = mulberry32(S.seed);
  let count = 0;
  if (key === 'flesh') buildFlesh(rng);
  else if (key === 'veins_flesh') buildVeinsGrid('flesh');
  else if (key === 'veins_soil') buildVeinsGrid('soil');
  else if (key === 'floor') buildFloor(rng);
  else buildDiorama(rng);
  count = world.children.filter(c => c.isMesh).length;
  // подложка
  const bb = new THREE.Box3().setFromObject(world);
  const c = bb.getCenter(new THREE.Vector3()), sz = bb.getSize(new THREE.Vector3());
  const ground = new THREE.Mesh(new THREE.CircleGeometry(Math.max(sz.x, sz.z) * 1.5, 64),
    new THREE.MeshStandardMaterial({ color: 0x201418, roughness: 1, metalness: 0 }));
  ground.rotation.x = -Math.PI / 2; ground.position.set(c.x, bb.min.y - 0.6, c.z);
  world.add(ground);
  world.updateMatrixWorld(true);
  bounds = new THREE.Box3().setFromObject(world);
  frameCamera();
  const sc = SCENES.find(s => s.key === key);
  $('scene-name').textContent = sc.title;
  $('scene-count').textContent = `${count} мешей · ${SCENES.indexOf(sc) + 1}/${SCENES.length}`;
  const extra = {
    flesh: 'Три варианта кровавого мяса (канон/_v1/_v2). Сеть — красная фасция, не белый жир. Свечение нервов циан.',
    veins_flesh: 'Строки — 4 разнесённых тира T1…T4, столбцы — различимые вариации v0…v2 (крупная/средняя/мелкая сеть). Гребни-капилляры как у плоти; провалы открыты.',
    veins_soil: 'Те же 12 вен на грунте — заражённая стена. Общая периодическая кромка → стыки любых вариантов бесшовны.',
    floor: 'Бесшовный пол 8×8: случайный вариант + поворот каждого блока. Шов сдвига не читается (поворот плоти изотропен).',
    diorama: 'Пол из живой плоти + задняя стена грунта с венами T1→T4 слева направо. Заражение ползёт в плоть у стены; угол поглощён (T4).',
  }[key];
  $('desc').innerHTML = `<b>${sc.title}</b><br>${sc.sub}. ${extra}`;
  $('meta').innerHTML = `плоть: 3 варианта · вены: 12 (4×3) · повороты: ${S.spin ? 'случайные' : 'выкл'} · seed ${S.seed}`;
}

function frameCamera() {
  const c = bounds.getCenter(new THREE.Vector3()), sz = bounds.getSize(new THREE.Vector3());
  const r = Math.max(sz.x, sz.y, sz.z);
  camera.position.set(c.x + r * 0.95, c.y + r * 0.8, c.z + r * 1.2);
  controls.target.copy(c); controls.update();
}
function viewPreset(kind) {
  const c = bounds.getCenter(new THREE.Vector3()), sz = bounds.getSize(new THREE.Vector3());
  const r = Math.max(sz.x, sz.y, sz.z);
  if (kind === 'front') camera.position.set(c.x, c.y + r * 0.25, c.z + r * 1.55);
  else if (kind === 'top') camera.position.set(c.x + 0.01, c.y + r * 1.8, c.z + r * 0.3);
  else { frameCamera(); return; }
  controls.target.copy(c); controls.update();
}

// ─────────────────────────── управление ───────────────────────────
function setGlow(on) {
  S.glow = on; $('btn-glow').classList.toggle('active', on);
  for (const m of fleshMat) m.emissiveIntensity = on ? S.glowInt : 0;
  for (const row of veinMat) for (const m of row) m.emissiveIntensity = veinGlow();
}
function setRotate(on) { S.rotate = on; $('btn-rotate').classList.toggle('active', on); controls.autoRotate = on; }
function setSpin(on) { S.spin = on; $('btn-spin').classList.toggle('active', on); buildScene(S.scene); }
function shuffle() { S.seed = (S.seed * 1664525 + 1013904223) >>> 0; buildScene(S.scene); }
function selectScene(key) {
  S.scene = key;
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('active', b.dataset.scene === key));
  buildScene(key);
}
function wireUI() {
  const tabs = $('tabs');
  for (const sc of SCENES) {
    const b = document.createElement('button');
    b.dataset.scene = sc.key; b.innerHTML = `${sc.title}<small>${sc.sub}</small>`;
    b.onclick = () => selectScene(sc.key); tabs.appendChild(b);
  }
  $('btn-glow').onclick = () => setGlow(!S.glow);
  $('btn-rotate').onclick = () => setRotate(!S.rotate);
  $('btn-spin').onclick = () => setSpin(!S.spin);
  $('btn-shuffle').onclick = shuffle;
  $('btn-reset').onclick = frameCamera;
  $('glow-int').oninput = (e) => {
    S.glowInt = e.target.value / 10; $('glow-val').textContent = S.glowInt.toFixed(1);
    if (S.glow) { for (const m of fleshMat) m.emissiveIntensity = S.glowInt;
      for (const row of veinMat) for (const m of row) m.emissiveIntensity = veinGlow(); }
  };
  document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => {
    document.querySelectorAll('[data-view]').forEach(x => x.classList.remove('active'));
    b.classList.add('active'); viewPreset(b.dataset.view);
  });
  addEventListener('keydown', (e) => {
    const n = parseInt(e.key);
    if (n >= 1 && n <= SCENES.length) selectScene(SCENES[n - 1].key);
    else if (e.key.toLowerCase() === 'g') setGlow(!S.glow);
    else if (e.key.toLowerCase() === 'r') setRotate(!S.rotate);
    else if (e.key.toLowerCase() === 's') shuffle();
  });
  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });
}

async function main() {
  buildMaterials();
  wireUI();
  selectScene('diorama');
  $('loading').style.display = 'none';
  renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
  window.__fleshveins = { world: () => world, bounds: () => bounds, state: S, selectScene,
    setGlow, setSpin, shuffle, fleshMat, veinMat, texStatus: () => ({ loaded: texLoaded, failed: texFailed }) };
}
main().catch(err => { $('loading').textContent = 'ОШИБКА: ' + err.message; console.error(err); });