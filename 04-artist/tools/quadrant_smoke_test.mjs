// quadrant_smoke_test.mjs — смоук-тест живой диорамы квадранта без браузера.
//
// jsdom + заглушка WebGLRenderer (вся математика Three.js настоящая). Проверяет:
// экран загрузки скрыт, 7 вкладок сцен созданы, граф сцены содержит меши,
// переключение всех 7 сцен не роняет страницу, UV геометрии в [0,1] (повороты!),
// emissive-свечение / случайные повороты / перемешивание работают.
// Коды: 0 — жива, 2 — дефект, 1 — нет jsdom.
//
// Запуск: node 04-artist/tools/quadrant_smoke_test.mjs [путь_к_node_modules]
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ART = path.resolve(HERE, '..');
const VIEWER = path.join(ART, 'viewer');

const candidates = [process.argv[2], '/tmp/vtest/node_modules', path.join(ART, '../node_modules')].filter(Boolean);
let JSDOM = null;
for (const c of candidates) {
  const p = path.join(c, 'jsdom/lib/api.js');
  if (fs.existsSync(p)) { JSDOM = (await import(pathToFileURL(p).href)).JSDOM; break; }
}
if (!JSDOM) { console.log('jsdom не найден. Установите: npm install jsdom --prefix /tmp/vtest'); process.exit(1); }

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'carnis-quadrant-'));
fs.writeFileSync(path.join(tmp, 'three-stub.mjs'),
  `export * from ${JSON.stringify(pathToFileURL(path.join(VIEWER, 'three.module.js')).href)};\n` +
  `export class WebGLRenderer {\n` +
  `  constructor(){ this.domElement = document.createElement('canvas'); this.outputColorSpace=''; }\n` +
  `  setSize(){} setPixelRatio(){} render(){ globalThis.__renderCalls=(globalThis.__renderCalls||0)+1; }\n` +
  `  setAnimationLoop(cb){ globalThis.__loop = cb; }\n` +
  `}\n`);
const stubUrl = pathToFileURL(path.join(tmp, 'three-stub.mjs')).href;
fs.writeFileSync(path.join(tmp, 'OrbitControls-run.mjs'),
  fs.readFileSync(path.join(VIEWER, 'OrbitControls.js'), 'utf8').replace("from 'three'", `from ${JSON.stringify(stubUrl)}`));
fs.writeFileSync(path.join(tmp, 'quadrant-run.mjs'),
  fs.readFileSync(path.join(VIEWER, 'quadrant.js'), 'utf8')
    .replace("from 'three'", `from ${JSON.stringify(stubUrl)}`)
    .replace("from './OrbitControls.js'", `from ${JSON.stringify(pathToFileURL(path.join(tmp, 'OrbitControls-run.mjs')).href)}`));

const dom = new JSDOM(fs.readFileSync(path.join(VIEWER, 'quadrant.html'), 'utf8'),
  { url: 'http://localhost/viewer/quadrant.html' });
const { window } = dom;
Object.assign(globalThis, { window, document: window.document, innerWidth: 1280, innerHeight: 800,
  devicePixelRatio: 1, HTMLElement: window.HTMLElement, Image: window.Image });
Object.defineProperty(globalThis, 'navigator', { value: window.navigator, configurable: true });
globalThis.addEventListener = window.addEventListener.bind(window);
globalThis.requestAnimationFrame = window.requestAnimationFrame = (cb) => { setTimeout(() => cb(performance.now()), 0); return 1; };

const errors = [];
window.addEventListener('error', (e) => errors.push('window: ' + e.message));
process.on('unhandledRejection', (e) => errors.push('rejection: ' + (e && e.message)));

await import(pathToFileURL(path.join(tmp, 'quadrant-run.mjs')).href);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const $ = (id) => window.document.getElementById(id);
await sleep(120);

const fails = [];
const check = (cond, msg) => { if (!cond) fails.push(msg); };

check($('loading').style.display === 'none', 'экран загрузки не скрыт');
const tabs = window.document.querySelectorAll('#tabs button');
check(tabs.length === 8, `вкладок ${tabs.length} != 8`);
check(!!window.__quadrant, 'тест-хук __quadrant отсутствует');

const Q = window.__quadrant;
const KEYS = ['quadrant', 'variants', 'wall', 'biome', 'living', 'ossified', 'fireproof', 'charred'];

// прогон всех сцен: граф содержит меши, UV в [0,1], переключение не роняет
let totalMeshes = 0, uvBad = 0, uvChecked = 0, nanMatrices = 0;
for (const key of KEYS) {
  Q.selectScene(key);
  await sleep(20);
  const world = Q.world();
  let meshes = 0;
  world.updateMatrixWorld(true);
  world.traverse((o) => {
    if (o.isMesh) {
      meshes++;
      if (o.matrixWorld.elements.some((v) => !Number.isFinite(v))) nanMatrices++;
      const uv = o.geometry.getAttribute('uv');
      if (uv) for (let i = 0; i < uv.count; i++) {
        const u = uv.getX(i), v = uv.getY(i); uvChecked++;
        if (u < -0.001 || u > 1.001 || v < -0.001 || v > 1.001) uvBad++;
      }
    }
  });
  totalMeshes += meshes;
  check(meshes > 0, `сцена ${key}: нет мешей`);
  check($('scene-name').textContent.length > 0, `сцена ${key}: имя не установлено`);
  check($('desc').innerHTML.length > 20, `сцена ${key}: описание пустое`);
  console.log(`  ${key}: мешей=${meshes}`);
}
check(uvBad === 0, `UV вне [0,1]: ${uvBad}/${uvChecked}`);
check(nanMatrices === 0, `NaN-матрицы: ${nanMatrices} мешей`);

// toggles
Q.setGlow(false);
check(Object.values(Q.matCache).every((m) => m.emissiveIntensity === 0), 'glow off не обнулил emissive');
Q.setGlow(true);
check(Object.values(Q.matCache).every((m) => m.emissiveIntensity > 0), 'glow on не восстановил emissive');
// случайные повороты: выкл -> все геометрии канонические (k=0,flip=false)
Q.selectScene('quadrant'); await sleep(20);
Q.setSpin(false); await sleep(20);
check(Object.keys(Q.geomCache).length >= 1, 'повороты выкл: геометрия не построена');
Q.setSpin(true); await sleep(20);
check(Object.keys(Q.geomCache).length > 1, 'случайные повороты не дали разных геометрий');
// перемешивание меняет seed
const seedBefore = Q.state.seed;
Q.shuffle(); await sleep(20);
check(Q.state.seed !== seedBefore, 'перемешивание не изменило seed');

// кадр рендерится
if (globalThis.__loop) globalThis.__loop(performance.now());
check((globalThis.__renderCalls || 0) > 0, 'кадр не отрендерен');

console.log(`\nсцен: ${KEYS.length} · мешей всего: ${totalMeshes} · UV проверено: ${uvChecked} (вне [0,1]: ${uvBad}) · NaN-матриц: ${nanMatrices} · кадров: ${globalThis.__renderCalls || 0}`);
if (errors.length) { console.log('ОШИБКИ:\n  ' + errors.join('\n  ')); }
if (fails.length || errors.length) {
  console.log(`FAIL: ${fails.length} нарушений`);
  fails.forEach((f) => console.log('  ' + f));
  process.exit(2);
}
console.log('OK: диорама квадранта жива, все 8 сцен собираются, UV корректны, свечение/повороты/перемешивание работают');
process.exit(0);
