// flesh_veins_smoke_test.mjs — смоук витрины «кровавая плоть + вены» без браузера.
// jsdom + заглушка WebGLRenderer (математика Three.js настоящая) + заглушка canvas 2d
// (процедурный грунт и спрайт-подписи). Проверяет: загрузка скрыта, 5 вкладок, граф
// сцен содержит меши, UV в [0,1], нет NaN-матриц, вены-оверлеи присутствуют,
// свечение/варианты/перемешивание работают, кадр рендерится.
// Коды: 0 — жива, 2 — дефект, 1 — нет jsdom.
// Запуск: node 04-artist/tools/flesh_veins_smoke_test.mjs [путь_к_node_modules]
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

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'carnis-fleshveins-'));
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
fs.writeFileSync(path.join(tmp, 'fleshveins-run.mjs'),
  fs.readFileSync(path.join(VIEWER, 'flesh_veins.js'), 'utf8')
    .replace("from 'three'", `from ${JSON.stringify(stubUrl)}`)
    .replace("from './OrbitControls.js'", `from ${JSON.stringify(pathToFileURL(path.join(tmp, 'OrbitControls-run.mjs')).href)}`));

const dom = new JSDOM(fs.readFileSync(path.join(VIEWER, 'flesh_veins.html'), 'utf8'),
  { url: 'http://localhost/viewer/flesh_veins.html' });
const { window } = dom;
Object.assign(globalThis, { window, document: window.document, innerWidth: 1280, innerHeight: 800,
  devicePixelRatio: 1, HTMLElement: window.HTMLElement, Image: window.Image });
Object.defineProperty(globalThis, 'navigator', { value: window.navigator, configurable: true });
globalThis.addEventListener = window.addEventListener.bind(window);
globalThis.requestAnimationFrame = window.requestAnimationFrame = (cb) => { setTimeout(() => cb(performance.now()), 0); return 1; };

// заглушка canvas 2d (jsdom без node-canvas): процедурный грунт + подписи
window.HTMLCanvasElement.prototype.getContext = function (type) {
  if (type !== '2d') return null;
  return {
    createImageData: (w, h) => ({ data: new Uint8ClampedArray(w * h * 4), width: w, height: h }),
    putImageData() {}, fillRect() {}, fillText() {}, measureText: () => ({ width: 10 }),
    font: '', textAlign: '', textBaseline: '', fillStyle: '',
  };
};

const errors = [];
window.addEventListener('error', (e) => errors.push('window: ' + e.message));
process.on('unhandledRejection', (e) => errors.push('rejection: ' + (e && e.message)));

await import(pathToFileURL(path.join(tmp, 'fleshveins-run.mjs')).href);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const $ = (id) => window.document.getElementById(id);
await sleep(150);

const fails = [];
const check = (cond, msg) => { if (!cond) fails.push(msg); };

check($('loading').style.display === 'none', 'экран загрузки не скрыт');
const tabs = window.document.querySelectorAll('#tabs button');
check(tabs.length === 5, `вкладок ${tabs.length} != 5`);
check(!!window.__fleshveins, 'тест-хук __fleshveins отсутствует');

const FV = window.__fleshveins;
const KEYS = ['flesh', 'veins_flesh', 'veins_soil', 'floor', 'diorama'];
let totalMeshes = 0, uvBad = 0, uvChecked = 0, nanMatrices = 0, overlayTotal = 0;
for (const key of KEYS) {
  FV.selectScene(key);
  await sleep(25);
  const world = FV.world();
  let meshes = 0, overlays = 0;
  world.updateMatrixWorld(true);
  world.traverse((o) => {
    if (o.isMesh) {
      meshes++;
      if (o.matrixWorld.elements.some((v) => !Number.isFinite(v))) nanMatrices++;
      const m = o.material;
      if (m && m.alphaTest > 0) overlays++;
      const uv = o.geometry.getAttribute('uv');
      if (uv) for (let i = 0; i < uv.count; i++) {
        const u = uv.getX(i), v = uv.getY(i); uvChecked++;
        if (u < -0.001 || u > 1.001 || v < -0.001 || v > 1.001) uvBad++;
      }
    }
  });
  totalMeshes += meshes; overlayTotal += overlays;
  check(meshes > 0, `сцена ${key}: нет мешей`);
  if (key === 'veins_flesh' || key === 'veins_soil')
    check(overlays === 12, `сцена ${key}: вен-оверлеев ${overlays} != 12`);
  if (key === 'diorama') check(overlays > 12, `диорама: оверлеев ${overlays} <= 12`);
  check($('scene-name').textContent.length > 0, `сцена ${key}: имя не установлено`);
  check($('desc').innerHTML.length > 20, `сцена ${key}: описание пустое`);
  console.log(`  ${key}: мешей=${meshes} вен-оверлеев=${overlays}`);
}
check(uvBad === 0, `UV вне [0,1]: ${uvBad}/${uvChecked}`);
check(nanMatrices === 0, `NaN-матрицы: ${nanMatrices} мешей`);

// свечение плоти
FV.setGlow(false);
check(FV.fleshMat.every((m) => m.emissiveIntensity === 0), 'glow off не обнулил emissive');
FV.setGlow(true);
check(FV.fleshMat.every((m) => m.emissiveIntensity > 0), 'glow on не восстановил emissive');
// варианты/повороты
FV.selectScene('floor'); await sleep(20);
FV.setSpin(false); await sleep(20);
FV.setSpin(true); await sleep(20);
const seedBefore = FV.state.seed;
FV.shuffle(); await sleep(20);
check(FV.state.seed !== seedBefore, 'перемешивание не изменило seed');

if (globalThis.__loop) globalThis.__loop(performance.now());
check((globalThis.__renderCalls || 0) > 0, 'кадр не отрендерен');

console.log(`\nсцен: ${KEYS.length} · мешей: ${totalMeshes} · вен-оверлеев: ${overlayTotal} · UV: ${uvChecked} (вне [0,1]: ${uvBad}) · NaN: ${nanMatrices} · кадров: ${globalThis.__renderCalls || 0}`);
if (errors.length) console.log('ОШИБКИ:\n  ' + errors.join('\n  '));
if (fails.length || errors.length) {
  console.log(`FAIL: ${fails.length} нарушений`); fails.forEach((f) => console.log('  ' + f));
  process.exit(2);
}
console.log('OK: витрина плоть+вены жива, 5 сцен собираются, 12 вен-оверлеев на сетках, UV корректны, свечение/варианты работают');
process.exit(0);