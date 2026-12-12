// Végétation (MODIS), relief (SRTM) et réserve du sol (SoilGrids) du lieu ; prévision de pluie.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { NextRequest } = require('next/server');
const { load, engine, cropData, climate, openPage } = require('./helpers.cjs');

const LAT = 10.9068, LON = 0.2874;
const iso = daysAgo => new Date(Date.now() - daysAgo * 864e5).toISOString().slice(0, 10);

/** Terrain plan incliné vers l'est. */
const plane = degrees => url => ({ status: 'OK', results: url.searchParams.get('locations').split('|').map(point => {
  const lon = Number(point.split(',')[1]);
  return { elevation: 200 + (lon - LON) * 111320 * Math.cos(LAT * Math.PI / 180) * Math.tan(degrees * Math.PI / 180) };
}) });
const soil = (fc, pwp, stones) => ({ properties: { layers: Object.entries({ wv0033: fc, wv1500: pwp, cfvo: stones })
  .map(([name, mean]) => ({ name, depths: ['0-5cm', '5-15cm', '15-30cm', '30-60cm', '60-100cm']
    .map(label => ({ label, values: { mean } })) })) } });
/** dates : [{ daysAgo, ndvi: [...], reliability: [...] }] */
const modis = dates => url => ({ subset: dates.map(d => ({ calendar_date: iso(d.daysAgo),
  data: url.searchParams.get('band').includes('NDVI') ? d.ndvi : d.reliability })) });
const GOOD = [{ daysAgo: 40, ndvi: [5000, 5200, -3000], reliability: [0, 1, 3] }];

async function site({ ground = plane(5), isric = () => soil(250, 150, 200), vegetation = modis(GOOD) } = {}) {
  const original = global.fetch;
  global.fetch = async raw => {
    const url = new URL(raw);
    const source = url.hostname.includes('opentopodata') ? ground : url.hostname.includes('isric') ? isric : vegetation;
    if (source === 'down') throw new Error('hors ligne');
    return { ok: true, json: async () => source(url) };
  };
  try {
    const { GET } = load('app/api/site-properties/route.ts');
    const response = await GET(new NextRequest(`http://localhost/api/x?lat=${LAT}&lon=${LON}`));
    return { status: response.status, body: await response.json() };
  } finally { global.fetch = original; }
}

test('la route lit relief, sol et végétation du lieu', async () => {
  const { status, body } = await site();
  assert.equal(status, 200);
  assert.ok(Math.abs(body.slopeDeg - 5) < 0.1, `${body.slopeDeg}`);
  // (250 - 150) ‰ sur un mètre = 100 mm, moins 20 % de cailloux.
  assert.equal(body.soilReserveMm, 80);
  // Le pixel nuageux (fiabilité 3) est écarté.
  assert.deepEqual(body.ndvi, { value: 0.51, dateIso: iso(40) });
});
test('en ville, SoilGrids est vide : la réserve est cherchée tout près', async () => {
  const { body } = await site({ isric: url => Number(url.searchParams.get('lat')) === LAT ? soil(null, null, null) : soil(300, 180, 0) });
  assert.equal(body.soilReserveMm, 120);
});
test('une image trop nuageuse est ignorée au profit de la précédente ; une image trop vieille n’est pas utilisée', async () => {
  const cloudy = await site({ vegetation: modis([{ daysAgo: 60, ndvi: [6000], reliability: [0] }, { daysAgo: 40, ndvi: [1000], reliability: [3] }]) });
  assert.deepEqual(cloudy.body.ndvi, { value: 0.6, dateIso: iso(60) });
  const old = await site({ vegetation: modis([{ daysAgo: 200, ndvi: [6000], reliability: [0] }]) });
  assert.equal(old.body.ndvi, null);
});
test('une source en panne ne bloque pas les autres ; toutes en panne : erreur', async () => {
  const partial = await site({ isric: 'down', vegetation: () => ({ subset: 'illisible' }) });
  assert.equal(partial.status, 200);
  assert.equal(partial.body.soilReserveMm, null);
  assert.equal(partial.body.ndvi, null);
  assert.ok(partial.body.slopeDeg > 4);
  assert.equal((await site({ ground: 'down', isric: 'down', vegetation: 'down' })).status, 502);
});

const DRY_DAYS = { firstYear: 2006, dailyMm: Array.from({ length: 7305 }, (_, i) => (i % 14 < 7 ? 0 : 14)) };
const run = extra => engine.simulateWithContext(['Maïs'], { regionName: 'Savanes', pawPercent: 55, rainfallMmPerDay: 3,
  slopeDeg: 2, rainHistory: DRY_DAYS, currentMonth: 12, ...extra });
test('un sol qui retient moins d’eau donne plus de stress', () => {
  assert.ok(run({ soilReserveMm: 40 }).risqueStressMoyenPct > run({ soilReserveMm: 150 }).risqueStressMoyenPct + 3);
  assert.deepEqual(run({}), run({ soilReserveMm: cropData.TOGO_REGIONS.Savanes.reserveUtileSolMm }));
  assert.throws(() => run({ soilReserveMm: NaN }), /réserve/i);
});

const DRY_DECEMBER = climate('2026-12-06', () => 0);
const SITE = { slopeDeg: 6.3, soilReserveMm: 64, ndvi: { value: 0.41, dateIso: '2026-11-01' } };
test('la page calcule avec les valeurs du lieu et les affiche', async () => {
  const page = await openPage({ weather: DRY_DECEMBER, moisture: .12, site: SITE });
  const { context } = page.props('RotationSimulator');
  assert.equal(context.slopeDeg, 6.3);
  assert.equal(context.soilReserveMm, 64);
  for (const expected of [/0,41/, /MODIS/, /6,3°/, /SRTM/, /64 mm/, /SoilGrids/]) assert.match(page.text(), expected);
  page.openTab('Estimation du sol');
  const panel = page.props('DownscalingPanel');
  assert.equal(panel.inputs.ndvi, 0.41);
  assert.equal(panel.slopeDeg, 6.3);
});
test('les estimations attendent ces valeurs ; si elles manquent, la page annonce des hypothèses', async () => {
  assert.equal((await openPage({ weather: DRY_DECEMBER, moisture: .12, site: 'pending' })).props('RotationSimulator'), undefined);
  const missing = await openPage({ weather: DRY_DECEMBER, moisture: .12, site: { ...SITE, soilReserveMm: null } });
  assert.equal(missing.props('RotationSimulator').context.soilReserveMm, undefined);
  assert.match(missing.text(), /85 mm, valeur régionale/);
  const none = await openPage({ weather: DRY_DECEMBER, moisture: .12 });
  assert.match(none.text(), /0,52, hypothèse/);
});

// --- Prévision de pluie dans le conseil de semis ---
const { sowingAdvice, assessRain } = load('lib/season', { '@/data/togoData': cropData });
const days = rains => rains.map((rainMm, i) => ({ dateIso: iso(-i), rainMm }));
const wet = assessRain(climate('2026-07-20', () => 8), 'Savanes');
const WET16 = days(Array(16).fill(6));

test('un faux départ prévu retient le semis', () => {
  assert.equal(sowingAdvice(true, wet, WET16).ready, true);
  const falseStart = sowingAdvice(true, wet, days([10, 10, ...Array(9).fill(0), 10, 10, 10, 10, 10]));
  assert.equal(falseStart.ready, false);
  assert.match(falseStart.message, /9 jours.*sans pluie utile.*prévu/i);
  assert.equal(sowingAdvice(true, wet, days([...Array(7).fill(0), ...Array(9).fill(6)])).ready, true);
});
test('la prévision ne suffit jamais à elle seule à conseiller un semis', () => {
  assert.equal(sowingAdvice(false, wet, WET16).ready, false);
  assert.equal(sowingAdvice(true, assessRain(DRY_DECEMBER, 'Savanes'), WET16).ready, false);
  assert.equal(sowingAdvice(true, assessRain(climate('2026-07-20', () => 0), 'Savanes'), WET16).ready, false);
});
test('le cumul prévu est affiché ; une prévision absente ou trouée est dite', () => {
  assert.match(sowingAdvice(true, wet, WET16).message, /96 mm sur 16 jours/);
  assert.match(sowingAdvice(true, wet, undefined).message, /prévision.*indisponible/i);
  assert.match(sowingAdvice(true, wet, days([6, null, ...Array(14).fill(6)])).message, /prévision.*indisponible/i);
});
test('la route du sol fournit aussi la prévision, sans y être suspendue', async () => {
  const original = global.fetch;
  const hour = new Date(Math.floor(Date.now() / 36e5) * 36e5).toISOString().slice(0, 16);
  const call = async daily => {
    let requested;
    global.fetch = async url => { requested = new URL(url); return { ok: true, json: async () => ({ daily,
      hourly: { time: [hour], soil_moisture_0_to_1cm: [.2], soil_temperature_0cm: [30] } }) }; };
    const { GET } = load('app/api/satellite-soil-moisture/route.ts');
    const response = await GET(new NextRequest(`http://localhost/api/x?lat=${LAT}&lon=${LON}`));
    return { status: response.status, body: await response.json(), requested };
  };
  try {
    const { body, requested } = await call({ time: [iso(0), iso(-1)], precipitation_sum: [3.2, null] });
    assert.equal(requested.searchParams.get('daily'), 'precipitation_sum');
    assert.equal(requested.searchParams.get('forecast_days'), '16');
    assert.deepEqual(body.forecast, [{ dateIso: iso(0), rainMm: 3.2 }, { dateIso: iso(-1), rainMm: null }]);
    const without = await call(undefined);
    assert.equal(without.status, 200);
    assert.deepEqual(without.body.forecast, []);
  } finally { global.fetch = original; }
});
test('la page transmet la prévision au conseil de semis', async () => {
  const page = await openPage({ weather: climate('2026-07-20', () => 8), moisture: .22, forecast: days([10, ...Array(15).fill(0)]) });
  const { sowing } = page.props('VisualMetrics');
  assert.equal(sowing.ready, false);
  assert.match(sowing.message, /15 jours/);
});
