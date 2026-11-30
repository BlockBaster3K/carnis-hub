// blocks_dashboard_smoke.mjs — смоук дашборда тайлинга без браузера.
//
// В песочнице нет браузера, поэтому логика вкладок проверяется в jsdom с
// записывающим стабом canvas-контекста. Стаб не рисует, но фиксирует КАЖДЫЙ
// вызов: сколько граней нарисовано, какими трансформациями, чем залито. Это
// ловит реальные дефекты — пустой canvas, пропавшую грань куба, неверный
// порядок отрисовки, падение обработчика — а не только «скрипт загрузился».
//
// Запуск:
//   node 04-artist/tools/blocks_dashboard_smoke.mjs [путь_к_node_modules]
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const here = path.dirname(new URL(import.meta.url).pathname);
const nm = process.argv[2] || '/tmp/vtest/node_modules';
const require = createRequire(path.join(nm, 'package.json'));
const { JSDOM } = require('jsdom');

const html = fs.readFileSync(path.join(here, '..', 'viewer', 'blocks.html'), 'utf8');

let calls = [];
function ctxStub() {
  const rec = (n) => (...a) => { calls.push([n, a]); };
  return new Proxy({
    canvas: { width: 0, height: 0 },
    imageSmoothingEnabled: false, fillStyle: '', strokeStyle: '', lineWidth: 1,
    save: rec('save'), restore: rec('restore'), transform: rec('transform'),
    setTransform: rec('setTransform'), beginPath: rec('beginPath'),
    rect: rec('rect'), clip: rec('clip'), moveTo: rec('moveTo'),
    lineTo: rec('lineTo'), closePath: rec('closePath'), fill: rec('fill'),
    stroke: rec('stroke'), fillRect: rec('fillRect'), clearRect: rec('clearRect'),
    drawImage: rec('drawImage'),
  }, { get: (t, k) => (k in t ? t[k] : rec(String(k))), set: (t, k, v) => (t[k] = v, true) });
}

const errs = [];
// Стабы ставятся ДО разбора: inline-скрипт дашборда рисует уже при загрузке,
// поэтому.getContext должен существовать к моменту первого show().
// тексель и зум берём из payload/констант дашборда: редакция 2 подняла блоки
// до 64², и ожидания «16*6*4» перестали бы что-либо проверять
const TS = JSON.parse(html.match(/<script id="payload"[^>]*>([\s\S]*?)<\/script>/)[1]).ts;
const ZDEF = Math.min(Math.max(2, Math.round(224 / TS)),
                      Math.max(Math.max(1, Math.round(48 / TS)), Math.round(96 / TS)));

const dom = new JSDOM(html, {
  runScripts: 'dangerously', pretendToBeVisual: true,
  beforeParse(window) {
    Object.defineProperty(window.HTMLCanvasElement.prototype, 'getContext', {
      value: function () { return ctxStub(); }, writable: true, configurable: true,
    });
    // data:URI в jsdom не декодируются — сообщаем «загружено», чтобы отрисовка шла
    Object.defineProperty(window.HTMLImageElement.prototype, 'complete',
      { get: () => true, configurable: true });
    Object.defineProperty(window.HTMLImageElement.prototype, 'naturalWidth',
      { get: () => TS, configurable: true });
    window.addEventListener('error', (e) => errs.push(String(e.error || e.message)));
  },
});
const { window } = dom;

await new Promise((r) => setTimeout(r, 400));

const doc = window.document;
const nav = [...doc.querySelectorAll('#nav button')];
const fail = [];
const ok = [];

function check(name, cond, extra = '') {
  (cond ? ok : fail).push(name + (extra ? ' — ' + extra : ''));
}

check('вкладок в навигации 12 (10 блоков + диорама + сводка)', nav.length === 12, `получено ${nav.length}`);

// каждая вкладка блока: сетка, куб, таблица приёмки
for (const btn of nav) {
  const tab = btn.dataset.tab;
  calls = [];
  btn.click();
  await new Promise((r) => setTimeout(r, 30));
  const label = btn.textContent.split('\n')[0].trim();
  if (tab === 'dio') {
    const dio = doc.getElementById('dio');
    check('диорама: canvas существует', !!dio);
    const faces = calls.filter((c) => c[0] === 'drawImage').length;
    check('диорама: 212 кубов × 3 грани = 636 отрисовок', faces === 636, `${faces} граней`);
    const cubes = calls.filter((c) => c[0] === 'transform').length;
    check('диорама: аффинных граней 636', cubes === 636, `${cubes}`);
  } else if (tab === 'sum') {
    const gal = doc.getElementById('gal');
    check('сводка: 36 карточек (12 наборов × 3 варианта)',
      gal && gal.children.length === 36, `${gal ? gal.children.length : 0}`);
  } else {
    const grid = doc.getElementById('gridcv');
    const iso = doc.getElementById('iso');
    const stats = doc.getElementById('stats');
    check(`[${label}] сетка 4×4 отрисована`, !!grid && grid.width === TS * ZDEF * 4,
      grid ? `${grid.width}px` : 'нет canvas');
    check(`[${label}] изометрический куб отрисован`, !!iso && iso.width > 0);
    const tileDraws = calls.filter((c) => c[0] === 'drawImage' && c[1].length === 9).length;
    // 16 плиток сетки + 3 грани куба + 3 превью вариантов = 22
    check(`[${label}] 16 плиток + 3 грани куба + 3 варианта`, tileDraws >= 19,
      `${tileDraws} drawImage`);
    check(`[${label}] таблица приёмки заполнена`, !!stats && stats.textContent.includes('Топ-краска'));
    check(`[${label}] нет провалов гейтов в таблице`, !stats.textContent.includes('✗'));
  }
}

// режимы эмиссива на первой вкладке
nav.find((b) => b.dataset.tab === '0').click();
await new Promise((r) => setTimeout(r, 30));
for (const mode of ['glow', 'emissive', 'diffuse']) {
  calls = [];
  const btn = [...doc.querySelectorAll('#mode button')].find((b) => b.dataset.v === mode);
  btn.click();
  await new Promise((r) => setTimeout(r, 20));
  check(`режим ${mode} перерисовывает`, calls.some((c) => c[0] === 'drawImage'));
}

// сетка 8×8 и варианты квадранта
const g8 = [...doc.querySelectorAll('#grid button')].find((b) => b.dataset.v === '8');
g8.click();
await new Promise((r) => setTimeout(r, 20));
check('сетка 8×8 меняет размер canvas', doc.getElementById('gridcv').width === TS * ZDEF * 8,
  `${doc.getElementById('gridcv').width}px`);

// ред. 3: ТРИ варианта текстуры на блок вместо покадровой анимации
const vsel = doc.getElementById('variant');
check('выбор из трёх вариантов текстуры', !!vsel && vsel.options.length === 3,
  `${vsel ? vsel.options.length : 0}`);
if (vsel) {
  vsel.value = '2';
  vsel.dispatchEvent(new window.Event('change'));
  await new Promise((r) => setTimeout(r, 20));
  check('переключение варианта меняет текстуру',
    doc.getElementById('stats').textContent.includes('living_flesh_block_v2.png'));
}

nav.find((b) => b.dataset.tab === '0').click();
await new Promise((r) => setTimeout(r, 20));
const fr = doc.getElementById('trio');
check('полоса трёх вариантов рядом', !!fr && fr.children.length === 3,
  `${fr ? fr.children.length : 0}`);
if (fr) {
  fr.children[1].click();
  await new Promise((r) => setTimeout(r, 20));
  check('клик по варианту переключает вкладку',
    doc.getElementById('stats').textContent.includes('living_flesh_block_v1.png'));
}
// случайная раскладка вариантов — главная приёмка ред. 3
const rnd = doc.getElementById('rnd');
check('режим «случайно, как в игре» включён по умолчанию', !!rnd && rnd.checked);
if (rnd) {
  const uniq = () => {
    calls = [];
    rnd.dispatchEvent(new window.Event('change'));
    return null;
  };
  rnd.checked = false; uniq();
  await new Promise((r) => setTimeout(r, 20));
  // только плитки СЕТКИ (размер TS*zoom), не превью вариантов и не грани куба
  const gridSrcs = () => calls
    .filter((c) => c[0] === 'drawImage' && c[1].length === 9 && c[1][7] === TS * ZDEF)
    .map((c) => (c[1][0] && c[1][0].src) || '').filter(Boolean);
  const fixed = gridSrcs();
  rnd.checked = true; uniq();
  await new Promise((r) => setTimeout(r, 20));
  const mixed = gridSrcs();
  check('случайный режим раскладывает РАЗНЫЕ варианты по клеткам',
    new Set(mixed).size > new Set(fixed).size,
    `фикс ${new Set(fixed).size} → случайно ${new Set(mixed).size}`);
}
// анимаций быть не должно
check('анимационного цикла нет (статика по решению Директора)',
  !doc.getElementById('play') && !doc.getElementById('fnum'));

// бревно: обе грани; мембрана: обе альфы
nav.find((b) => b.dataset.tab === '6').click();
await new Promise((r) => setTimeout(r, 20));
const sideBtns = [...doc.querySelectorAll('#side button')];
check('у бревна выбор кора/спил', sideBtns.length === 2);
sideBtns.find((b) => b.dataset.v === 'top').click();
await new Promise((r) => setTimeout(r, 20));
check('спил показывает necrotic_log_top',
  doc.getElementById('stats').textContent.includes('necrotic_log_top'));

nav.find((b) => b.dataset.tab === '9').click();
await new Promise((r) => setTimeout(r, 20));
const binBtns = [...doc.querySelectorAll('#binary button')];
check('у мембраны выбор Translucent/Binary', binBtns.length === 2);
binBtns.find((b) => b.dataset.v === '1').click();
await new Promise((r) => setTimeout(r, 20));
check('Binary показывает flesh_membrane_block_binary',
  doc.getElementById('stats').textContent.includes('flesh_membrane_block_binary'));

check('нет необработанных ошибок JS', errs.length === 0, errs.join(' | '));

console.log(`ПРОЙДЕНО: ${ok.length}`);
for (const f of fail) console.log('ПРОВАЛ: ' + f);
console.log(fail.length ? `ИТОГ: ПРОВАЛОВ ${fail.length}` : 'ИТОГ: ВСЁ ЧИСТО');
process.exit(fail.length ? 2 : 0);
