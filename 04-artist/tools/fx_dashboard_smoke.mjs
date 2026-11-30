// fx_dashboard_smoke.mjs — смоук FX-дашборда без браузера.
//
// Как и блоковый смоук: jsdom + записывающий стаб canvas-контекста. Стаб не
// рисует, но фиксирует каждый вызов, поэтому ловит реальные дефекты — пустой
// canvas, пропавший кадр, неверный размер шита, падение обработчика.
//
// Запуск:
//   node 04-artist/tools/fx_dashboard_smoke.mjs [путь_к_node_modules]
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const here = path.dirname(new URL(import.meta.url).pathname);
const nm = process.argv[2] || '/tmp/vtest/node_modules';
const require = createRequire(path.join(nm, 'package.json'));
const { JSDOM } = require('jsdom');

const html = fs.readFileSync(path.join(here, '..', 'viewer', 'fx.html'), 'utf8');
const PAYLOAD = JSON.parse(html.match(/<script id="payload"[^>]*>([\s\S]*?)<\/script>/)[1]);

let calls = [];
function ctxStub() {
  const rec = (n) => (...a) => { calls.push([n, a]); };
  return new Proxy({
    canvas: { width: 0, height: 0 },
    imageSmoothingEnabled: false, imageSmoothingQuality: 'low',
    fillStyle: '', strokeStyle: '', lineWidth: 1, globalAlpha: 1,
    save: rec('save'), restore: rec('restore'), translate: rec('translate'),
    beginPath: rec('beginPath'), moveTo: rec('moveTo'), lineTo: rec('lineTo'),
    stroke: rec('stroke'), fill: rec('fill'), fillRect: rec('fillRect'),
    clearRect: rec('clearRect'), drawImage: rec('drawImage'),
    createPattern: rec('createPattern'),
  }, { get: (t, k) => (k in t ? t[k] : rec(String(k))), set: (t, k, v) => (t[k] = v, true) });
}

const errs = [];
const dom = new JSDOM(html, {
  runScripts: 'dangerously', pretendToBeVisual: true,
  beforeParse(window) {
    Object.defineProperty(window.HTMLCanvasElement.prototype, 'getContext', {
      value: function () { return ctxStub(); }, writable: true, configurable: true,
    });
    Object.defineProperty(window.HTMLImageElement.prototype, 'complete',
      { get: () => true, configurable: true });
    Object.defineProperty(window.HTMLImageElement.prototype, 'naturalWidth',
      { get: () => 16, configurable: true });
    window.addEventListener('error', (e) => errs.push(String(e.error || e.message)));
  },
});
const { window } = dom;
const doc = window.document;
await new Promise((r) => setTimeout(r, 120));

let pass = 0; const fails = [];
function check(name, cond, extra = '') {
  if (cond) pass++; else fails.push(`${name}${extra ? ' — ' + extra : ''}`);
}
const nav = [...doc.querySelectorAll('#nav button')];
check('навигация: 6 категорий + сцена + сводка = 8', nav.length === 8, `${nav.length}`);
check('фон Улья вшит data:URI', typeof PAYLOAD.hive === 'string'
  && PAYLOAD.hive.startsWith('data:image/png;base64,'));
check('категорий в payload 6', PAYLOAD.cats.length === 6, `${PAYLOAD.cats.length}`);

// полнота реестра ТЗ
const want = {
  spore_drift: [['spore_drift', 8, 1], ['spore_drift_fade', 8, 4]],
  acid: [['acid_bubble', 16, 6], ['caustic_pop', 16, 6]],
  synapse_spark: [[0, 8, 1], [1, 8, 1], [2, 8, 1], [3, 8, 1]],
  bio_splatter: [['bio_splatter', 8, 4]],
  psychic_shockwave: [['psychic_shockwave', 16, 4]],
  miasma_cloud: [['miasma_cloud', 16, 8]],
};
for (const c of PAYLOAD.cats) {
  const w = want[c.id];
  check(`реестр ${c.id}: число шитов`, c.sets.length === w.length,
    `${c.sets.length} vs ${w.length}`);
  c.sets.forEach((s, i) => {
    check(`реестр ${c.id}: кадр ${w[i][1]}×${w[i][1]}`, s.n === w[i][1], `${s.n}`);
    check(`реестр ${c.id}: кадров ${w[i][2]}`, s.frames === w[i][2], `${s.frames}`);
    check(`реестр ${c.id}: шит вшит`, typeof s.sheet === 'string');
    check(`реестр ${c.id}: данные кадров`, s.data.length === s.frames);
  });
  check(`JSON-дескриптор ${c.id} существует`, !!c.json && Array.isArray(c.json.textures));
  check(`JSON ${c.id}: все ссылки carnis:`,
    c.json.textures.every((t) => t.startsWith('carnis:')));
}

// вкладки категорий
for (let i = 0; i < PAYLOAD.cats.length; i++) {
  calls = [];
  nav[i].click();
  await new Promise((r) => setTimeout(r, 60));
  const c = PAYLOAD.cats[i];
  const st = c.sets[0];
  const anim = doc.getElementById('anim');
  const sheet = doc.getElementById('sheet');
  const frames = doc.getElementById('frames');
  const stats = doc.getElementById('stats');
  check(`[${c.id}] canvas проигрывания отрисован`, !!anim && anim.width > 0);
  check(`[${c.id}] размер canvas = кадр × зум`, anim.width === st.n * 12,
    `${anim.width}`);
  check(`[${c.id}] шит целиком: высота = кадр × кадров × зум`,
    sheet.height === st.n * 12 * st.frames, `${sheet.height}`);
  check(`[${c.id}] покадровая раскладка`, frames.children.length === st.frames,
    `${frames.children.length}`);
  check(`[${c.id}] таблица приёмки заполнена`,
    !!stats && stats.textContent.includes('Топ-краска'));
  check(`[${c.id}] нет провалов гейта палитры`, !stats.textContent.includes('✗'));
  check(`[${c.id}] JSON показан`, doc.querySelector('pre').textContent.includes('carnis:'));
  const draws = calls.filter((x) => x[0] === 'drawImage').length;
  check(`[${c.id}] есть отрисовки кадров`, draws >= st.frames, `${draws}`);
}

// стоп-кадр по клику
nav[1].click();
await new Promise((r) => setTimeout(r, 40));
const fr = doc.getElementById('frames');
fr.children[3].click();
await new Promise((r) => setTimeout(r, 40));
check('клик по кадру ставит стоп-кадр',
  doc.getElementById('play').textContent.includes('пуск'));
check('стоп-кадр подсвечен', fr.children[3].classList.contains('on'));

// переключение спрайта внутри категории (кислота: пузырь / брызги)
const setseg = doc.getElementById('set');
check('у кислоты два спрайта на выбор', !!setseg && setseg.children.length === 2);
if (setseg) {
  setseg.children[1].click();
  await new Promise((r) => setTimeout(r, 40));
  check('переключение спрайта меняет шит',
    doc.querySelector('.card h3').textContent.includes('caustic_pop'),
    doc.querySelector('.card h3').textContent);
}

// режимы
for (const mode of ['glow', 'emissive', 'diffuse']) {
  calls = [];
  const b = [...doc.querySelectorAll('#mode button')].find((x) => x.dataset.v === mode);
  b.click();
  await new Promise((r) => setTimeout(r, 40));
  check(`режим ${mode} перерисовывает`, calls.some((x) => x[0] === 'drawImage'));
}
// фон Улья
const hb = [...doc.querySelectorAll('#bg button')].find((x) => x.dataset.v === 'hive');
calls = [];
hb.click();
await new Promise((r) => setTimeout(r, 40));
check('фон Улья создаёт паттерн', calls.some((x) => x[0] === 'createPattern'));

// живая сцена
nav.find((b) => b.dataset.tab === 'scene').click();
await new Promise((r) => setTimeout(r, 150));
const zones = doc.getElementById('zones');
check('сцена: 6 зон', zones && zones.children.length === 6,
  `${zones ? zones.children.length : 0}`);
calls = [];
await new Promise((r) => setTimeout(r, 120));
check('сцена анимируется (частицы рисуются каждый кадр)',
  calls.filter((x) => x[0] === 'drawImage').length > 20,
  `${calls.filter((x) => x[0] === 'drawImage').length}`);

// сводка
nav.find((b) => b.dataset.tab === 'sum').click();
await new Promise((r) => setTimeout(r, 80));
const gal = doc.getElementById('gal');
const nSets = PAYLOAD.cats.reduce((a, c) => a + c.sets.length, 0);
check(`сводка: ${nSets} карточек`, gal && gal.children.length === nSets,
  `${gal ? gal.children.length : 0}`);

check('нет необработанных ошибок JS', errs.length === 0, errs.slice(0, 3).join(' | '));

console.log(`ПРОЙДЕНО: ${pass}`);
for (const f of fails) console.log(`ПРОВАЛ: ${f}`);
console.log(fails.length ? `ИТОГ: ПРОВАЛОВ ${fails.length}` : 'ИТОГ: ВСЁ ЧИСТО');
dom.window.close();
process.exit(fails.length ? 1 : 0);
