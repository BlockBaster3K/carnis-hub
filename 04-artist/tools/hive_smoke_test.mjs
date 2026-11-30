// hive_smoke_test.mjs — смоук-тест живой диорамы «Био-архитектура Улья» без браузера.
//
// jsdom + заглушка WebGLRenderer (вся математика Three.js настоящая). Проверяет:
// экран загрузки скрыт, 5 вкладок сцен созданы, граф сцены содержит меши,
// переключение всех 5 сцен не роняет страницу, UV геометрии в [0,1],
// emissive-свечение и сок toggles работают. Коды: 0 — жива, 2 — дефект, 1 — нет jsdom.
//
// Запуск: node 04-artist/tools/hive_smoke_test.mjs [путь_к_node_modules]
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

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'carnis-hive-'));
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
fs.writeFileSync(path.join(tmp, 'hive-run.mjs'),
  fs.readFileSync(path.join(VIEWER, 'hive.js'), 'utf8')
    .replace("from 'three'", `from ${JSON.stringify(stubUrl)}`)
    .replace("from './OrbitControls.js'", `from ${JSON.stringify(pathToFileURL(path.join(tmp, 'OrbitControls-run.mjs')).href)}`));

const dom = new JSDOM(fs.readFileSync(path.join(VIEWER, 'hive.html'), 'utf8'),
  { url: 'http://localhost/viewer/hive.html' });
const { window } = dom;
Object.assign(globalThis, { window, document: window.document, innerWidth: 1280, innerHeight: 800,
  devicePixelRatio: 1, HTMLElement: window.HTMLElement, Image: window.Image });
Object.defineProperty(globalThis, 'navigator', { value: window.navigator, configurable: true });
globalThis.addEventListener = window.addEventListener.bind(window);
globalThis.requestAnimationFrame = window.requestAnimationFrame = (cb) => { setTimeout(() => cb(performance.now()), 0); return 1; };
globalThis.fetch = async (url) => {
  const p = path.resolve(VIEWER, url);
  if (!fs.existsSync(p)) return { ok: false, status: 404, json: async () => { throw new Error('404 ' + p); } };
  return { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(p, 'utf8')) };
};

const errors = [];
window.addEventListener('error', (e) => errors.push('window: ' + e.message));
process.on('unhandledRejection', (e) => errors.push('rejection: ' + (e && e.message)));

await import(pathToFileURL(path.join(tmp, 'hive-run.mjs')).href);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const $ = (id) => window.document.getElementById(id);
await sleep(120);

const fails = [];
const check = (cond, msg) => { if (!cond) fails.push(msg); };

check($('loading').style.display === 'none', 'экран загрузки не скрыт');
const tabs = window.document.querySelectorAll('#tabs button');
check(tabs.length === 5, `вкладок ${tabs.length} != 5`);
check(!!window.__hive, 'тест-хук __hive отсутствует');

const H = window.__hive;
const data = H.data();
check(data && data.order.length === 5, 'payload сцен не 5');

// прогон всех сцен: граф содержит меши, UV в [0,1], переключение не роняет
let totalMeshes = 0, uvBad = 0, uvChecked = 0, nanMatrices = 0;
for (const key of data.order) {
  H.selectScene(key);
  await sleep(20);
  const world = H.world();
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
check(nanMatrices === 0, `NaN-матрицы: ${nanMatrices} мешей (баг DEG?)`);

// toggles
H.setGlow(false);
check(Object.values(H.matCache).every((m) => m.emissiveIntensity === 0), 'glow off не обнулил emissive');
H.setGlow(true);
check(Object.values(H.matCache).every((m) => m.emissiveIntensity > 0), 'glow on не восстановил emissive');
H.selectScene('crucible'); await sleep(20);
H.setLiquid(false);
H.setLiquid(true);

// кадр рендерится
if (globalThis.__loop) globalThis.__loop(performance.now());
check((globalThis.__renderCalls || 0) > 0, 'кадр не отрендерен');

console.log(`\nсцен: ${data.order.length} · мешей всего: ${totalMeshes} · UV проверено: ${uvChecked} (вне [0,1]: ${uvBad}) · NaN-матриц: ${nanMatrices} · кадров: ${globalThis.__renderCalls || 0}`);
if (errors.length) { console.log('ОШИБКИ:\n  ' + errors.join('\n  ')); }
if (fails.length || errors.length) {
  console.log(`FAIL: ${fails.length} нарушений`);
  fails.forEach((f) => console.log('  ' + f));
  process.exit(2);
}
console.log('OK: диорама жива, все 5 сцен собираются, UV корректны, свечение/сок работают');
process.exit(0);
