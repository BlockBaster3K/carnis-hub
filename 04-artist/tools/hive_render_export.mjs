// hive_render_export.mjs — экспорт графа сцены Three.js для software-рендера.
// Поднимает hive.js в jsdom (заглушка WebGL), собирает сцену и выгружает меши
// (positions/uv/indices + world-матрица + имя текстуры) в JSON. Python-растеризатор
// (hive_render_check.py) рисует это с текстурами — видно, что реально рисует вьюер.
// Запуск: node 04-artist/tools/hive_render_export.mjs <scene> <out.json> [node_modules]
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ART = path.resolve(HERE, '..');
const VIEWER = path.join(ART, 'viewer');
const SCENE = process.argv[2] || 'chamber';
const OUT = process.argv[3] || '/tmp/hive_scene.json';
const candidates = [process.argv[4], '/tmp/vtest/node_modules'].filter(Boolean);
let JSDOM = null;
for (const c of candidates) {
  const p = path.join(c, 'jsdom/lib/api.js');
  if (fs.existsSync(p)) { JSDOM = (await import(pathToFileURL(p).href)).JSDOM; break; }
}
if (!JSDOM) { console.log('нет jsdom'); process.exit(1); }

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'carnis-hive-exp-'));
fs.writeFileSync(path.join(tmp, 'three-stub.mjs'),
  `export * from ${JSON.stringify(pathToFileURL(path.join(VIEWER, 'three.module.js')).href)};\n` +
  `export class WebGLRenderer {\n  constructor(){ this.domElement=document.createElement('canvas'); this.outputColorSpace=''; }\n` +
  `  setSize(){} setPixelRatio(){} render(){} setAnimationLoop(){}\n}\n`);
const stubUrl = pathToFileURL(path.join(tmp, 'three-stub.mjs')).href;
fs.writeFileSync(path.join(tmp, 'OrbitControls-run.mjs'),
  fs.readFileSync(path.join(VIEWER, 'OrbitControls.js'), 'utf8').replace("from 'three'", `from ${JSON.stringify(stubUrl)}`));
fs.writeFileSync(path.join(tmp, 'hive-run.mjs'),
  fs.readFileSync(path.join(VIEWER, 'hive.js'), 'utf8')
    .replace("from 'three'", `from ${JSON.stringify(stubUrl)}`)
    .replace("from './OrbitControls.js'", `from ${JSON.stringify(pathToFileURL(path.join(tmp, 'OrbitControls-run.mjs')).href)}`));

const dom = new JSDOM(fs.readFileSync(path.join(VIEWER, 'hive.html'), 'utf8'), { url: 'http://localhost/viewer/hive.html' });
const { window } = dom;
Object.assign(globalThis, { window, document: window.document, innerWidth: 1280, innerHeight: 800,
  devicePixelRatio: 1, HTMLElement: window.HTMLElement, Image: window.Image });
Object.defineProperty(globalThis, 'navigator', { value: window.navigator, configurable: true });
globalThis.addEventListener = window.addEventListener.bind(window);
globalThis.requestAnimationFrame = window.requestAnimationFrame = (cb) => { setTimeout(() => cb(0), 0); return 1; };
globalThis.fetch = async (url) => {
  const p = path.resolve(VIEWER, url);
  return { ok: fs.existsSync(p), status: fs.existsSync(p) ? 200 : 404,
           json: async () => JSON.parse(fs.readFileSync(p, 'utf8')) };
};
await import(pathToFileURL(path.join(tmp, 'hive-run.mjs')).href);
await new Promise((r) => setTimeout(r, 150));
const H = window.__hive;
H.selectScene(SCENE);
await new Promise((r) => setTimeout(r, 50));
const world = H.world();
world.updateMatrixWorld(true);
const meshes = [];
world.traverse((o) => {
  if (!o.isMesh) return;
  const g = o.geometry;
  const pos = g.getAttribute('position');
  const uv = g.getAttribute('uv');
  const idx = g.getIndex();
  // имя текстуры из материала: map?.image?.src или fallback
  let texName = o.userData.texName || null;
  if (!texName) { const src = o.material.map && o.material.map.image && o.material.map.image.src;
    if (src) { const m = src.match(/block\/([a-z_]+)\.png/); if (m) texName = m[1]; } }
  meshes.push({
    struct: !!o.userData.struct,
    texName,
    color: o.material.color ? o.material.color.getHex() : 0xffffff,
    hasMap: !!o.material.map,
    liquid: o.material.transparent === true,
    matrix: o.matrixWorld.toArray(),
    positions: Array.from(pos.array),
    uvs: uv ? Array.from(uv.array) : null,
    indices: idx ? Array.from(idx.array) : null,
  });
});
fs.writeFileSync(OUT, JSON.stringify({ scene: SCENE, meshes }));
console.log(`экспорт ${SCENE}: ${meshes.length} мешей -> ${OUT}`);
process.exit(0);
