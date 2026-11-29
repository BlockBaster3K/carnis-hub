// viewer_smoke_test.mjs — смоук-тест 3D-витрины без браузера.
//
// В песочнице нет headless-браузера, а WebGL в Node недоступен. Тест поднимает
// страницу в jsdom, подменяет только WebGLRenderer заглушкой (вся математика
// Three.js настоящая) и проверяет, что витрина реально загружается: экран
// загрузки скрыт, список моделей заполнен, клипы созданы, кадр рендерится,
// переключение моделей не роняет страницу, one-shot death держит финал.
//
// Математика поз проверяется отдельно и точнее: viewer_pose_check.py.
//
// Зависимость: npm install jsdom   (положить в /tmp/vtest или рядом с репо)
// Запуск: node 04-artist/tools/viewer_smoke_test.mjs [путь_к_node_modules]
// Коды: 0 — витрина жива, 2 — дефект, 1 — нет jsdom.
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ART = path.resolve(HERE, '..');
const VIEWER = path.join(ART, 'viewer');

const candidates = [process.argv[2], '/tmp/vtest/node_modules', path.join(ART, '../node_modules')]
  .filter(Boolean);
let JSDOM = null;
for (const c of candidates) {
  const p = path.join(c, 'jsdom/lib/api.js');
  if (fs.existsSync(p)) { JSDOM = (await import(pathToFileURL(p).href)).JSDOM; break; }
}
if (!JSDOM) {
  console.log('jsdom не найден. Установите: npm install jsdom --prefix /tmp/vtest');
  process.exit(1);
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'carnis-viewer-'));
// заглушка WebGL: всё остальное — настоящий three.module.js
fs.writeFileSync(path.join(tmp, 'three-stub.mjs'),
  `export * from ${JSON.stringify(pathToFileURL(path.join(VIEWER, 'three.module.js')).href)};\n` +
  `export class WebGLRenderer {\n` +
  `  constructor(){ this.domElement = document.createElement('canvas'); this.outputColorSpace=''; }\n` +
  `  setSize(){} setPixelRatio(){} render(){ globalThis.__renderCalls=(globalThis.__renderCalls||0)+1; }\n}\n`);
const stubUrl = pathToFileURL(path.join(tmp, 'three-stub.mjs')).href;
fs.writeFileSync(path.join(tmp, 'OrbitControls-run.mjs'),
  fs.readFileSync(path.join(VIEWER, 'OrbitControls.js'), 'utf8').replace("from 'three'", `from ${JSON.stringify(stubUrl)}`));
fs.writeFileSync(path.join(tmp, 'entity-run.mjs'),
  fs.readFileSync(path.join(VIEWER, 'entity.js'), 'utf8')
    .replace("from 'three'", `from ${JSON.stringify(stubUrl)}`)
    .replace("from './OrbitControls.js'", `from ${JSON.stringify(pathToFileURL(path.join(tmp, 'OrbitControls-run.mjs')).href)}`));

const dom = new JSDOM(fs.readFileSync(path.join(VIEWER, 'entity.html'), 'utf8'),
  { url: 'http://localhost/viewer/entity.html?model=carnis_fleshborn' });
const { window } = dom;
Object.assign(globalThis, { window, document: window.document, history: window.history,
  location: window.location, innerWidth: 1280, innerHeight: 800, devicePixelRatio: 1,
  HTMLElement: window.HTMLElement, Image: window.Image });
Object.defineProperty(globalThis, 'navigator', { value: window.navigator, configurable: true });
globalThis.addEventListener = window.addEventListener.bind(window);
const rafQ = [];
globalThis.requestAnimationFrame = window.requestAnimationFrame = (cb) => { rafQ.push(cb); return rafQ.length; };
globalThis.fetch = async (url) => {
  const p = path.resolve(VIEWER, url);
  if (!fs.existsSync(p)) return { ok: false, status: 404, json: async () => { throw new Error('404 ' + p); } };
  const body = fs.readFileSync(p);
  return { ok: true, status: 200, json: async () => JSON.parse(body.toString('utf8')) };
};

const errors = [];
window.addEventListener('error', (e) => errors.push('window: ' + e.message));
process.on('unhandledRejection', (e) => errors.push('rejection: ' + (e && e.message)));

await import(pathToFileURL(path.join(tmp, 'entity-run.mjs')).href);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const $ = (id) => window.document.getElementById(id);
const frames = (n = 3) => { const q = rafQ.splice(0); for (const cb of q) cb(performance.now()); return n; };
for (let i = 0; i < 40; i++) { await sleep(25); if (rafQ.length) break; }
for (let i = 0; i < 8; i++) { frames(); await sleep(5); }

const issues = [];
const check = (cond, msg) => { if (!cond) issues.push(msg); };
check($('loading').style.display === 'none', 'экран загрузки не скрыт: ' + $('loading').textContent);
check($('model-select').options.length > 0, 'список моделей пуст');
check($('model-select').value === 'carnis_fleshborn', 'по умолчанию выбран не Плоторождённый');
const clips = [...$('clips').querySelectorAll('button')].map((b) => b.textContent);
check(JSON.stringify(clips) === JSON.stringify(['idle', 'walk', 'run', 'attack_slash', 'death']),
  'клипы Плоторождённого: ' + clips.join(','));
check((globalThis.__renderCalls || 0) > 0, 'кадры не рендерятся');
check($('meta').textContent.includes('55'), 'метрики кубов не показаны');
check(window.document.documentElement.style.getPropertyValue('--accent') === '#00FFFF',
  'акцент не подхватил циан Плоторождённого');

async function switchTo(name) {
  const sel = $('model-select');
  sel.value = name;
  sel.dispatchEvent(new window.Event('change'));
  for (let i = 0; i < 60; i++) { await sleep(20); if ($('loading').style.display === 'none') break; }
  frames();
  return $('loading').style.display === 'none';
}
check(await switchTo('infected_zombie'), 'легаси box-UV модель не загрузилась');
check($('meta').textContent.includes('box-UV'), 'box-UV не распознан');
check(await switchTo('nerve_moss'), 'статичная модель не загрузилась');
check($('clips').textContent.includes('анимаций нет'), 'статика не помечена');
check(await switchTo('carnis_fleshborn'), 'возврат к Плоторождённому не удался');

const dth = [...$('clips').querySelectorAll('button')].find((b) => b.textContent === 'death');
dth.click();
for (let i = 0; i < 70; i++) { await sleep(30); frames(); }
check($('clip-time').textContent === '1.20s', 'death не дошёл до финала: ' + $('clip-time').textContent);
check($('btn-play').textContent === 'играть', 'death не удержал финальную позу');
check(errors.length === 0, 'ошибки страницы: ' + errors.join(' | '));

console.log(`моделей в списке: ${$('model-select').options.length} · кадров отрисовано: ${globalThis.__renderCalls}`);
console.log(`клипы: ${clips.join(', ')} · death: ${$('clip-time').textContent} (${$('btn-play').textContent})`);
fs.rmSync(tmp, { recursive: true, force: true });
if (issues.length) { for (const i of issues) console.log('  ДЕФЕКТ:', i); }
console.log('ИТОГ:', issues.length ? `ДЕФЕКТОВ ${issues.length}` : 'ВИТРИНА ЖИВА');
process.exit(issues.length ? 2 : 0);
