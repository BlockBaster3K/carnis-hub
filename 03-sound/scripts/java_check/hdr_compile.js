// Компиляция списка файлов настоящим javac (teavm-javac → WebAssembly) в Node.
//   node hdr_compile.js --files files.txt --out out.json [--jar in.jar] [--save-jar out.jar] [--label ИМЯ]
// В files.txt — абсолютные пути .java; в компилятор файл подаётся под своим простым именем,
// поэтому простые имена должны быть уникальны (за этим следит hdr_tool.py).
const fs = require('fs');
const path = require('path');
const D = '/tmp/npmjava/package/dist/teavm/';
const KEYS = ['type', 'severity', 'fileName', 'lineNumber', 'columnNumber', 'position', 'startPosition', 'endPosition', 'code', 'message'];
function field(o, k) {
  try {
    const v = o[k];
    if (v == null) return null;
    return typeof v === 'string' || typeof v === 'number' ? v : String(v);
  } catch (e) { return null; }
}
const args = process.argv.slice(2);
let outFile = null, listFile = null, jarIn = null, jarOut = null, label = 'compile', shuffle = 0, dropFile = null;
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--files') listFile = args[++i];
  else if (args[i] === '--out') outFile = args[++i];
  else if (args[i] === '--jar') jarIn = args[++i];
  else if (args[i] === '--save-jar') jarOut = args[++i];
  else if (args[i] === '--label') label = args[++i];
  else if (args[i] === '--shuffle') shuffle = parseInt(args[++i], 10) || 0;
  else if (args[i] === '--drop') dropFile = args[++i];
}
function lcg(seed) { let x = (seed * 2654435761) >>> 0 || 1; return () => { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; return x; }; }

if (!outFile || !listFile) { console.error('usage: --files FILE --out FILE [--jar in.jar] [--save-jar out.jar]'); process.exit(2); }
(async () => {
  let files = fs.readFileSync(listFile, 'utf8').split('\n').map((x) => x.trim()).filter(Boolean);
  if (dropFile) {
    const drop = new Set(fs.readFileSync(dropFile, 'utf8').split('\n').map((x) => x.trim()).filter(Boolean));
    files = files.filter((f) => !drop.has(f) && !drop.has(path.basename(f)));
  }
  if (shuffle) {
    const rnd = lcg(shuffle);
    for (let i = files.length - 1; i > 0; i--) {
      const j = rnd() % (i + 1);
      const t = files[i]; files[i] = files[j]; files[j] = t;
    }
  }
  const byName = new Map();
  for (const f of files) {
    const b = path.basename(f);
    if (!byName.has(b)) byName.set(b, []);
    byName.get(b).push(f);
  }
  const dups = [...byName.entries()].filter(([, v]) => v.length > 1);
  const rt = await import(D + 'compiler.wasm-runtime.js');
  const load = rt.load || rt.defaults;
  const mod = await load(D + 'compiler.wasm');
  const c = mod.exports.createCompiler();
  c.setSdk(new Int8Array(fs.readFileSync(D + 'compile-classlib-teavm.bin')));
  c.setTeaVMClasslib(new Int8Array(fs.readFileSync(D + 'runtime-classlib-teavm.bin')));
  const diags = [];
  c.onDiagnostic((d) => { const o = {}; for (const k of KEYS) o[k] = field(d, k); diags.push(o); });
  const t0 = Date.now();
  if (jarIn) c.addJarFile(new Int8Array(fs.readFileSync(jarIn)));
  let bytes = 0;
  for (const f of files) {
    const src = fs.readFileSync(f, 'utf8');
    bytes += src.length;
    c.addSourceFile(path.basename(f), src);
  }
  const tAdd = Date.now() - t0;
  let ok = false, fatal = null;
  const t1 = Date.now();
  try { ok = !!c.compile(); } catch (e) { fatal = String((e && e.stack) || e); }
  const tCompile = Date.now() - t1;
  let jarLen = null, outputs = null;
  try { outputs = c.listOutputFiles().length; } catch (e) { outputs = null; }
  if (jarOut) {
    try {
      const jar = c.getOutputJar();
      const buf = Buffer.from(jar.buffer ? jar.buffer.slice(jar.byteOffset, jar.byteOffset + jar.byteLength) : jar);
      fs.writeFileSync(jarOut, buf);
      jarLen = buf.length;
    } catch (e) { jarLen = 'ERR ' + String(e).slice(0, 200); }
  }
  const out = diags.map((d) => ({ ...d, file: (byName.get(d.fileName) || [])[0] || null }));
  const res = { label, files: files.length, bytes, dupNames: dups.map(([n, v]) => [n, v.length]), ok, fatal, addMs: tAdd, ms: tCompile, outputs, jarLen, diags: out };
  fs.writeFileSync(outFile, JSON.stringify(res));
  const errs = out.filter((d) => d.severity === 'error');
  const warns = out.filter((d) => d.severity === 'warning' || d.severity === 'mandatory warning');
  const notes = out.filter((d) => d.severity !== 'error' && d.severity !== 'warning' && d.severity !== 'mandatory warning');
  console.log(`[${label}] файлов ${files.length} (${(bytes / 1e6).toFixed(1)} МБ), дублей имён ${dups.length}, ok=${ok}, ошибок ${errs.length}, предупреждений ${warns.length}, примечаний ${notes.length}, классов ${outputs}, jar ${jarLen}, добавление ${tAdd} мс, компиляция ${tCompile} мс, heap ${(process.memoryUsage().rss / 1e6).toFixed(0)} МБ` + (fatal ? ', СБОЙ: ' + fatal.slice(0, 400) : ''));
  if (dups.length) console.log('  дубли:', dups.slice(0, 20).map(([n, v]) => n + '×' + v).join(', '));
  const seen = new Set();
  let shown = 0;
  for (const d of errs) {
    const key = d.file + ':' + d.lineNumber + ':' + (d.message || '').split('\n')[0];
    if (seen.has(key)) continue;
    seen.add(key);
    if (shown++ >= 40) break;
    console.log('  ERR ' + path.basename(d.file || '?') + ':' + d.lineNumber + ': ' + (d.message || '').split('\n').slice(0, 3).join(' | ').slice(0, 300));
  }
})().catch((e) => { console.error('FATAL', (e && e.stack) || e); process.exit(2); });
