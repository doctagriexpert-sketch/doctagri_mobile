// Outils communs aux tests de page : chargeur TypeScript et page réelle à sources simulées.
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');
const ts = require('typescript');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');

const NO_HISTORY = null;
const src = path.resolve(__dirname, '..', 'src');
/** Charge un module du projet ; `@/…` est résolu vers src/, sauf remplacement explicite. */
function load(relative, aliases = {}, cache = new Map()) {
  const base = path.join(src, relative);
  const filename = [base, base + '.ts', base + '.tsx'].find(f => fs.existsSync(f) && fs.statSync(f).isFile());
  if (!filename) throw new Error(`Module introuvable : ${relative}`);
  if (cache.has(filename)) return cache.get(filename).exports;
  const m = new Module(filename, module);
  cache.set(filename, m);
  m.filename = filename;
  m.paths = module.paths;
  if (filename.endsWith('.json')) return m.exports = JSON.parse(fs.readFileSync(filename, 'utf8'));
  const original = m.require.bind(m);
  m.require = id => {
    if (Object.hasOwn(aliases, id)) return aliases[id];
    if (id.startsWith('@/')) return load(id.slice(2), aliases, cache);
    if (id.startsWith('.')) return load(path.relative(src, path.resolve(path.dirname(filename), id)), aliases, cache);
    return original(id);
  };
  m._compile(ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020,
      jsx: ts.JsxEmit.ReactJSX, esModuleInterop: true },
  }).outputText, filename);
  return m.exports;
}

const cropData = load('data/togoData');
const engine = load('lib/simulationEngine', { '@/data/togoData': cropData });
const SEQUENCE = ['Maïs', 'Soja Biologique', 'Sorgho'];

/** 30 jours finissant à `end` ; `rain(i)` donne la pluie du jour i (0 à 29). */
function climate(end, rain) {
  const last = Date.parse(`${end}T00:00:00Z`);
  const series = Array.from({ length: 30 }, (_, i) => ({
    dateIso: new Date(last - (29 - i) * 86400000).toISOString().slice(0, 10),
    rainMm: rain(i), tempMean: 30, tempMin: 24, tempMax: 38, solarRadiation: 20,
    hasMissingData: rain(i) === null,
  }));
  let run = 0, longest = 0;
  for (const d of series) { run = d.rainMm !== null && d.rainMm < 2 ? run + 1 : 0; longest = Math.max(longest, run); }
  const known = series.filter(d => d.rainMm !== null);
  return { provider: 'test', periodDays: 30, validDaysCount: known.length, missingDaysCount: 30 - known.length,
    series, summary: { totalRainMm: known.reduce((s, d) => s + d.rainMm, 0), maxDrySpellDays: longest,
      validRainDaysCount: known.length, periodDays: 30 } };
}

/** Rend la vraie page avec des sources simulées et renvoie les éléments reçus par chaque composant. */
async function openPage({ weather, moisture, temperature = 29, history = NO_HISTORY, site = null, forecast, smap = null }) {
  let values = [], effects = [], index = 0, pending = [];
  const react = { ...React,
    useState(initial) { const k = index++; if (!(k in values)) values[k] = typeof initial === 'function' ? initial() : initial;
      return [values[k], next => { values[k] = typeof next === 'function' ? next(values[k]) : next; }]; },
    useEffect(callback, deps) { const k = index++;
      if (!effects[k] || deps.some((d, i) => d !== effects[k].deps[i])) {
        effects[k]?.cleanup?.(); effects[k] = { deps }; pending.push(() => { effects[k].cleanup = callback(); });
      } } };
  const components = {}, aliases = { '@/data/togoData': cropData, '@/lib/simulationEngine': engine };
  for (const name of ['Header', 'VisualMetrics', 'RotationSimulator', 'DownscalingPanel', 'InstitutionalTab',
    'RuralInclusionTab', 'ClimateChart', 'FieldLocationSelector']) {
    components[name] = () => null;
    aliases['@/components/' + name] = { [name]: components[name] };
  }
  const original = global.fetch;
  global.fetch = url => {
    if (url.includes('nasa-rain-history')) return history === 'pending' ? new Promise(() => {}) :
      Promise.resolve({ ok: history !== NO_HISTORY, json: async () => history ?? { error: 'hors ligne' } });
    if (url.includes('nasa-power')) return Promise.resolve({ ok: weather !== null, json: async () => weather ?? { error: 'hors ligne' } });
    if (url.includes('smap-root-zone')) return smap === 'pending' ? new Promise(() => {}) :
      Promise.resolve({ ok: smap !== null, status: smap ? 200 : 503, json: async () => smap ?? { error: 'Jeton Earthdata absent' } });
    if (url.includes('site-properties')) return site === 'pending' ? new Promise(() => {}) :
      Promise.resolve({ ok: site !== null, json: async () => site ?? { error: 'hors ligne' } });
    return Promise.resolve({ ok: true, json: async () => ({ provider: 'Modèle test', asOf: '2026-12-11T17:00:00.000Z',
      depthCm: '0–1', soilMoistureM3M3: moisture, surfaceTempC: temperature, forecast }) });
  };
  try {
    const Page = load('app/page', { ...aliases, react }).default;
    const render = () => { index = 0; const tree = Page(); const work = pending; pending = []; work.forEach(f => f()); return tree; };
    render();
    for (let i = 0; i < 5; i++) await new Promise(resolve => setImmediate(resolve));
    let tree = render();
    const find = predicate => { const visit = node => {
      if (Array.isArray(node)) { for (const c of node) { const f = visit(c); if (f) return f; } return; }
      if (node && typeof node === 'object') return predicate(node) ? node : visit(node.props?.children);
    }; return visit(tree); };
    const text = node => node == null || typeof node === 'boolean' ? '' : Array.isArray(node) ? node.map(text).join('') :
      typeof node === 'object' ? text(node.props?.children) : String(node);
    return {
      props: name => find(n => n.type === components[name])?.props,
      click: label => { find(n => n.type === 'button' && text(n).includes(label)).props.onClick(); tree = render(); },
      openTab: label => { find(n => n.type === 'button' && text(n).includes(label)).props.onClick(); tree = render(); },
      text: () => text(tree),
    };
  } finally { effects.forEach(e => e?.cleanup?.()); global.fetch = original; }
}
const html = (name, props, aliases = {}) => renderToStaticMarkup(React.createElement(
  load('components/' + name, { '@/data/togoData': cropData, '@/lib/simulationEngine': engine, ...aliases })[name], props));


module.exports = { load, cropData, engine, SEQUENCE, climate, openPage, html };
