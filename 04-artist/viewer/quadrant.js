// CARNIS · Квадрант плоти — живая бесшовная диорама.
//
// Ревизия «100% бесшовность при любом повороте»: Интегратор случайно разворачивает
// текстуру блока при постановке. Эта диорама показывает новые изотропные текстуры
// НА ОБЪЁМЕ: каждый блок получает случайный вариант + поворот 0/90/180/270 +
// отражение (поворот UV граней), и шов между соседями не должен читаться.
//
// Свечение — emissive-проход по _glowmask.png (циан), как в диораме Улья.
import * as THREE from 'three';
import { OrbitControls } from './OrbitControls.js';

const $ = (id) => document.getElementById(id);
const app = $('app');
const B = 16;                       // ребро блока в единицах MC (16 = 1 блок)

const FAMS = [
  { key: 'living',    name: 'living_flesh_block',    ru: 'Живая плоть' },
  { key: 'ossified',  name: 'ossified_flesh_block',  ru: 'Окостенелая' },
  { key: 'fireproof', name: 'fireproof_flesh_block', ru: 'Огнеупорная' },
  { key: 'charred',   name: 'charred_flesh_block',   ru: 'Обугленная' },
];
// MATRIX-блоки для полного рельефа («Скопление биома»). Бревно НАПРАВЛЕННОЕ:
// бок — вертикальная кора (без поворота), торец — годичные кольца.
const MATRIX = [
  { key: 'stone',  name: 'calcified_stone',        ru: 'Окаменевшая порода' },
  { key: 'bone',   name: 'porous_bone_block',      ru: 'Пористый костный блок' },
  { key: 'soil',   name: 'veined_soil',            ru: 'Оскверненная земля' },
  { key: 'leaves', name: 'spore_membrane_leaves',  ru: 'Споровая крона', cutout: true },
  { key: 'log',    name: 'necrotic_log_side', top: 'necrotic_log_top',
    ru: 'Некротическая древесина', directional: true },
];
const ALLBLOCKS = [...FAMS, ...MATRIX];
const VSUF = ['', '_v1', '_v2'];
const SCENES = [
  { key: 'quadrant',  title: 'Пол квадранта',  sub: '4 семьи, случайные повороты' },
  { key: 'variants',  title: 'Варианты',       sub: '4 семьи × 3 текстуры рядом' },
  { key: 'wall',      title: 'Стена',          sub: 'боковые грани, вперемешку' },
  { key: 'biome',     title: 'Скопление биома', sub: 'рельеф: порода/кость/почва + плоть + деревья' },
  { key: 'living',    title: 'Живая плоть',    sub: 'одна семья, 7×7' },
  { key: 'ossified',  title: 'Окостенелая',    sub: 'одна семья, 7×7' },
  { key: 'fireproof', title: 'Огнеупорная',    sub: 'одна семья, 7×7' },
  { key: 'charred',   title: 'Обугленная',     sub: 'одна семья, 7×7' },
];

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x141018);
scene.fog = new THREE.Fog(0x141018, 400, 1100);

const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.1, 3000);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
app.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.autoRotate = true;
controls.autoRotateSpeed = 0.7;
controls.maxPolarAngle = Math.PI * 0.52;

scene.add(new THREE.AmbientLight(0x9a8aa0, 0.75));
const key = new THREE.DirectionalLight(0xffe8e0, 1.15); key.position.set(80, 160, -60); scene.add(key);
const rim = new THREE.DirectionalLight(0x6a7aff, 0.4); rim.position.set(-90, 60, 100); scene.add(rim);
const cyanFill = new THREE.PointLight(0x00ffff, 0.9, 500, 1.6); cyanFill.position.set(40, 70, 60); scene.add(cyanFill);

// ─────────────────────────── состояние ───────────────────────────
const S = { glow: true, glowInt: 1.8, rotate: true, spin: true, scene: 'biome', seed: 1337 };
let world = new THREE.Group(); scene.add(world);
let bounds = new THREE.Box3();
const matCache = {};                 // `${fam}_${v}` -> material
const geomCache = {};                // `${k}_${flip}` -> rotated box geometry
let texLoaded = 0, texFailed = 0;
// диффуз + glowmask на каждый вариант каждого блока; у бревна ещё торец
const TEX_TOTAL = ALLBLOCKS.reduce((n, b) => n + 3 * 2 * (b.top ? 2 : 1), 0);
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
    t.flipY = false;               // MC-текстура: v=0 сверху
    texLoaded++; texStatus(); onOk(t);
  }, undefined, (e) => { texFailed++; texStatus(); console.error('текстура не загружена:', url, e); });
}
function makeMat(fallback, cutout) {
  return new THREE.MeshStandardMaterial({
    color: fallback, roughness: 0.85, metalness: 0.0,
    emissive: 0x000000, emissiveIntensity: 0,
    transparent: !!cutout, alphaTest: cutout ? 0.5 : 0,
  });
}
function loadBlockMat(key, base, fallback, cutout) {
  const m = makeMat(fallback, cutout);
  matCache[key] = m;
  loadTex(`../textures/block/${base}.png`, (t) => {
    m.map = t; m.color.set(0xffffff); m.needsUpdate = true;
  });
  loadTex(`../textures/block/${base}_glowmask.png`, (t) => {
    m.emissiveMap = t; m.emissive.set(0x00ffff);
    m.emissiveIntensity = S.glow ? S.glowInt : 0; m.needsUpdate = true;
  });
  return m;
}
function buildMaterials() {
  // Fallback-цвет: блок виден сразу, диффуз догружается по URL и подменяет цвет;
  // glow — отдельный emissive-проход по _glowmask.png. Листва — cutout (alphaTest).
  const FALLBACK = { living: 0x9a4a52, ossified: 0x8a4a48, fireproof: 0xa05a60,
    charred: 0x4a3230, stone: 0x44434a, bone: 0x9a8f78, soil: 0x5a4a3c,
    leaves: 0x8a4442, log: 0x4a423c };
  for (const f of ALLBLOCKS) {
    for (let v = 0; v < 3; v++) {
      loadBlockMat(`${f.key}_${v}`, f.name + VSUF[v], FALLBACK[f.key] || 0x9a4a52, f.cutout);
      if (f.top)   // торец бревна — отдельные материалы для верхней/нижней грани
        loadBlockMat(`${f.key}_top_${v}`, f.top + VSUF[v], FALLBACK[f.key] || 0x4a423c, false);
    }
  }
}

// ─────────────────────────── геометрия: поворот UV граней ───────────────────────────
// Случайная постановка блока = поворот текстуры на каждой грани. Крутим UV вокруг
// (0.5,0.5) на k*90 + отражение. Геометрия кэшируется по (k,flip) — 8 вариантов.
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
  uv.needsUpdate = true;
  geomCache[ck] = g;
  return g;
}

// ─────────────────────────── детерминированный RNG ───────────────────────────
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ─────────────────────────── раскладка сцен ───────────────────────────
function sceneBlocks(key, seed) {
  const rng = mulberry32(seed);
  const rnd = () => ({ variant: Math.floor(rng() * 3), k: Math.floor(rng() * 4), flip: rng() < 0.5 });
  const blocks = [];
  if (key === 'quadrant') {
    const patch = 6, gap = 1;
    FAMS.forEach((f, fi) => {
      const px = (fi % 2) * (patch + gap), pz = Math.floor(fi / 2) * (patch + gap);
      for (let z = 0; z < patch; z++) for (let x = 0; x < patch; x++)
        blocks.push({ x: px + x, y: 0, z: pz + z, fam: fi, ...rnd() });
    });
  } else if (key === 'variants') {
    // Витрина: строка = семья, столбцы = канон / v1 частый / v2 крупный.
    // Каждый патч 3×3 — ОДИН вариант без поворота, чтобы текстура читалась.
    const patch = 3, gap = 2;
    FAMS.forEach((f, fi) => {
      for (let v = 0; v < 3; v++) {
        const px = v * (patch + gap), pz = fi * (patch + gap);
        for (let z = 0; z < patch; z++) for (let x = 0; x < patch; x++)
          blocks.push({ x: px + x, y: 0, z: pz + z, fam: fi, variant: v, k: 0, flip: false });
      }
    });
  } else if (key === 'wall') {
    for (let y = 0; y < 6; y++) for (let x = 0; x < 12; x++)
      blocks.push({ x, y, z: 0, fam: (x + Math.floor(y / 2)) % 4, ...rnd() });
  } else if (key === 'biome') {
    // ПОЛНЫЙ рельеф: стратиграфия (камень→кость→почва), бугор Плоти (4 семьи),
    // некротические деревья (ствол-бревно + споровая крона). Как в статичном
    // рендере blocks_iso_preview, но живьём и крупнее.
    const W = 13, D = 13;
    const STONE = 4, BONE = 5, SOIL = 6, LEAVES = 7, LOG = 8;
    const height = (x, z) => Math.max(0, Math.round(
      1.6 + 1.7 * Math.sin(x * 0.5) * Math.cos(z * 0.45) + 0.9 * Math.sin((x + z) * 0.32)));
    for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) {
      const h = height(x, z);
      for (let y = 0; y <= h; y++) {
        let fam;
        if (y === 0) fam = STONE;
        else if (y === 1) fam = ((x * 5 + z * 3) % 6 < 3) ? BONE : STONE;
        else fam = ((x * 3 + z * 5) % 9 < 6) ? SOIL : (((x + z) % 3) ? BONE : STONE);
        blocks.push({ x, y, z, fam, ...rnd() });
      }
    }
    // бугор Плоти: ступени из 4 семейств
    [[5, 5], [6, 5], [5, 6], [6, 6]].forEach(([x, z], i) =>
      blocks.push({ x, y: height(x, z) + 1, z, fam: i, ...rnd() }));
    blocks.push({ x: 6, y: height(6, 5) + 2, z: 5, fam: 0, ...rnd() });
    blocks.push({ x: 5, y: height(5, 6) + 2, z: 6, fam: 1, ...rnd() });
    // некротическое дерево №1: ствол 4 блока + крона крестом
    const tree = (tx, tz, th) => {
      const tb = height(tx, tz) + 1;
      for (let y = tb; y < tb + th; y++) blocks.push({ x: tx, y, z: tz, fam: LOG, ...rnd() });
      [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(([dx, dz]) =>
        blocks.push({ x: tx + dx, y: tb + th - 1, z: tz + dz, fam: LEAVES, ...rnd() }));
      blocks.push({ x: tx, y: tb + th, z: tz, fam: LEAVES, ...rnd() });
    };
    tree(10, 4, 4);
    tree(3, 10, 3);
  } else {
    const fi = FAMS.findIndex(f => f.key === key);
    for (let z = 0; z < 7; z++) for (let x = 0; x < 7; x++)
      blocks.push({ x, y: 0, z, fam: fi, ...rnd() });
  }
  return blocks;
}

function buildScene(key) {
  scene.remove(world);
  world = new THREE.Group(); scene.add(world);
  const blocks = sceneBlocks(key, S.seed);
  const isVar = key === 'variants';   // витрина: вариант фиксирован, без поворота
  for (const b of blocks) {
    const f = ALLBLOCKS[b.fam];
    const directional = !!f.directional;   // бревно: низ→верх, без поворота
    const k = (S.spin && !isVar && !directional) ? b.k : 0;
    const flip = (S.spin && !isVar && !directional) ? b.flip : false;
    const v = isVar ? b.variant : (S.spin ? b.variant : 0);
    let mesh;
    if (f.top) {
      // Бревно: 4 боковые грани — кора, верх/низ — спил. Группы BoxGeometry:
      // [+x, -x, +y, -y, +z, -z].
      const side = matCache[`${f.key}_${v}`], top = matCache[`${f.key}_top_${v}`];
      mesh = new THREE.Mesh(boxGeom(k, flip), [side, side, top, top, side, side]);
    } else {
      mesh = new THREE.Mesh(boxGeom(k, flip), matCache[`${f.key}_${v}`]);
    }
    mesh.position.set(b.x * B + B / 2, b.y * B + B / 2, b.z * B + B / 2);
    world.add(mesh);
  }
  // подложка-пол
  const bb = new THREE.Box3().setFromObject(world);
  const c = bb.getCenter(new THREE.Vector3()), sz = bb.getSize(new THREE.Vector3());
  const ground = new THREE.Mesh(new THREE.CircleGeometry(Math.max(sz.x, sz.z) * 1.4, 64),
    new THREE.MeshStandardMaterial({ color: 0x241a26, roughness: 1, metalness: 0 }));
  ground.rotation.x = -Math.PI / 2; ground.position.set(c.x, bb.min.y - 0.5, c.z);
  world.add(ground);
  world.updateMatrixWorld(true);
  bounds = new THREE.Box3().setFromObject(world);
  frameCamera();
  const sc = SCENES.find(s => s.key === key);
  $('scene-name').textContent = sc.title;
  $('scene-count').textContent = `${blocks.length} блоков · ${SCENES.indexOf(sc) + 1}/${SCENES.length}`;
  const extra = isVar
    ? 'Строка — семья; столбцы: <b>v0</b> / <b>v1</b> / <b>v2</b>. Одинаковая чёткость и тон (одна «опера»), различие — плотность/рисунок жил. Все варианты кросс-бесшовны любой стороной.'
    : (S.spin ? 'Каждый блок: случайный вариант + поворот — шов не читается.'
              : 'Эталонная раскладка (повороты выключены, вариант 0).');
  $('desc').innerHTML = `<b>${sc.title}</b><br>${sc.sub}. ${extra}`;
  $('meta').innerHTML = `варианты: канон/_v1/_v2 · повороты: ${S.spin ? 'случайные' : 'выкл'} · seed ${S.seed}`;
}

function frameCamera() {
  const c = bounds.getCenter(new THREE.Vector3());
  const sz = bounds.getSize(new THREE.Vector3());
  const r = Math.max(sz.x, sz.y, sz.z);
  camera.position.set(c.x + r * 0.95, c.y + r * 0.85, c.z + r * 1.15);
  controls.target.copy(c);
  controls.update();
}
function viewPreset(kind) {
  const c = bounds.getCenter(new THREE.Vector3());
  const sz = bounds.getSize(new THREE.Vector3());
  const r = Math.max(sz.x, sz.y, sz.z);
  if (kind === 'front') camera.position.set(c.x, c.y + r * 0.2, c.z + r * 1.5);
  else if (kind === 'top') camera.position.set(c.x + 0.01, c.y + r * 1.8, c.z + r * 0.3);
  else { frameCamera(); return; }
  controls.target.copy(c);
  controls.update();
}

// ─────────────────────────── управление ───────────────────────────
function setGlow(on) {
  S.glow = on; $('btn-glow').classList.toggle('active', on);
  for (const m of Object.values(matCache)) m.emissiveIntensity = on ? S.glowInt : 0;
}
function setRotate(on) {
  S.rotate = on; $('btn-rotate').classList.toggle('active', on);
  controls.autoRotate = on;
}
function setSpin(on) {
  S.spin = on; $('btn-spin').classList.toggle('active', on);
  buildScene(S.scene);
}
function shuffle() {
  S.seed = (S.seed * 1664525 + 1013904223) >>> 0;
  buildScene(S.scene);
}
function selectScene(key) {
  S.scene = key;
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('active', b.dataset.scene === key));
  buildScene(key);
}

function wireUI() {
  const tabs = $('tabs');
  for (const sc of SCENES) {
    const b = document.createElement('button');
    b.dataset.scene = sc.key;
    b.innerHTML = `${sc.title}<small>${sc.sub}</small>`;
    b.onclick = () => selectScene(sc.key);
    tabs.appendChild(b);
  }
  $('btn-glow').onclick = () => setGlow(!S.glow);
  $('btn-rotate').onclick = () => setRotate(!S.rotate);
  $('btn-spin').onclick = () => setSpin(!S.spin);
  $('btn-shuffle').onclick = shuffle;
  $('btn-reset').onclick = frameCamera;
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
    if (n >= 1 && n <= SCENES.length) selectScene(SCENES[n - 1].key);
    else if (e.key === 'g' || e.key === 'G' || e.key === 'п') setGlow(!S.glow);
    else if (e.key === 'r' || e.key === 'R' || e.key === 'к') setRotate(!S.rotate);
    else if (e.key === 's' || e.key === 'S' || e.key === 'ы') shuffle();
  });
  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });
}

// ─────────────────────────── запуск ───────────────────────────
async function main() {
  buildMaterials();
  wireUI();
  selectScene('biome');   // «Скопление биома» — сцена по умолчанию (оценка Директора)
  $('loading').style.display = 'none';
  renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
  window.__quadrant = { world: () => world, bounds: () => bounds, state: S,
    selectScene, setGlow, setSpin, shuffle, matCache, geomCache,
    texStatus: () => ({ loaded: texLoaded, failed: texFailed }) };
}
main().catch(err => { $('loading').textContent = 'ОШИБКА: ' + err.message; console.error(err); });
