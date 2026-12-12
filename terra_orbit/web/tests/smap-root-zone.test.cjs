// Humidité de la zone racinaire NASA SMAP L4, lue au point avec le jeton Earthdata du serveur.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { NextRequest } = require('next/server');
const { load, climate, openPage } = require('./helpers.cjs');

const LAT = 10.9068, LON = 0.2874, TOKEN = 'jeton-de-test';
const center = new Date(Math.floor(Date.now() / 864e5 - 3) * 864e5 + 22.5 * 36e5);
const stamp = center.toISOString().replace(/[-:]/g, '').slice(0, 15);
const GRANULE = `SMAP_L4_SM_gph_${stamp}_Vv8013_001.h5_u9loH5HD`;
// Format réel d’OPeNDAP : une ligne par rangée du carré 3 × 3 ; seul le centre compte.
const csv = rows => `Dataset: x.h5\n${Object.entries(rows).map(([name, value]) =>
  `${name}[0], -9999, -9999, -9999\n${name}[1], 0.5, ${value}, 0.5\n${name}[2], -9999, -9999, -9999`).join('\n')}\n`;

async function smap({ token = TOKEN, granule = GRANULE, data = { '/Geophysical_Data/sm_rootzone': 0.164856, '/Geophysical_Data/sm_surface': 0.0821635 },
  constants = { '/Land-Model-Constants_Data/clsm_wp': 0.1176 }, down = '' } = {}) {
  const original = global.fetch, saved = process.env.EARTHDATA_TOKEN, calls = [];
  if (token === null) delete process.env.EARTHDATA_TOKEN; else process.env.EARTHDATA_TOKEN = token;
  global.fetch = async (raw, options = {}) => {
    const url = new URL(raw);
    const auth = new Headers(options.headers).get('authorization');
    calls.push({ url, auth });
    if (down && url.hostname.includes(down)) throw new Error('hors ligne');
    if (url.hostname === 'cmr.earthdata.nasa.gov') return { ok: true, json: async () => ({ feed: { entry: granule ? [{ title: granule }] : [] } }) };
    if (auth !== `Bearer ${TOKEN}`) return { ok: false, status: 401, text: async () => 'login' };
    return { ok: true, text: async () => csv(url.pathname.includes('_lmc_') ? constants : data) };
  };
  try {
    const { GET } = load('app/api/smap-root-zone/route.ts');
    const response = await GET(new NextRequest(`http://localhost/api/x?lat=${LAT}&lon=${LON}`));
    return { status: response.status, body: await response.json(), calls };
  } finally {
    global.fetch = original;
    if (saved === undefined) delete process.env.EARTHDATA_TOKEN; else process.env.EARTHDATA_TOKEN = saved;
  }
}

test('la route lit SMAP au bon pixel de 9 km et calcule l’eau utile du premier mètre', async () => {
  const { status, body, calls } = await smap();
  assert.equal(status, 200);
  assert.deepEqual(body, { provider: 'NASA SMAP L4', dateIso: center.toISOString(), rootZoneM3M3: 0.165,
    surfaceM3M3: 0.082, wiltingPointM3M3: 0.118, availableMm: 47 });
  const opendap = calls.filter(c => c.url.hostname === 'opendap.earthdata.nasa.gov');
  assert.equal(opendap.length, 2);
  // Pixel EASE-Grid 2.0 de Dapaong, vérifié sur les latitudes et longitudes du fichier NASA.
  for (const call of opendap) assert.match(decodeURIComponent(call.url.search), /\[657:1:659\]\[1930:1:1932\]/);
  assert.ok(calls.filter(c => c.url.hostname === 'cmr.earthdata.nasa.gov').every(c => c.auth === null), 'le jeton ne part qu’à OPeNDAP');
});
test('sans jeton : aucun appel et une erreur claire ; le jeton n’apparaît jamais dans la réponse', async () => {
  const missing = await smap({ token: null });
  assert.equal(missing.status, 503);
  assert.match(missing.body.error, /jeton/i);
  assert.equal(missing.calls.length, 0);
  const refused = await smap({ token: 'perime' });
  assert.equal(refused.status, 502);
  assert.doesNotMatch(JSON.stringify(refused.body), /perime/);
});
test('valeurs manquantes, absurdes ou trop vieilles : refusées', async () => {
  assert.equal((await smap({ data: { '/Geophysical_Data/sm_rootzone': -9999, '/Geophysical_Data/sm_surface': 0.1 } })).status, 502);
  assert.equal((await smap({ constants: { '/Land-Model-Constants_Data/clsm_wp': 0.9 } })).status, 502);
  assert.equal((await smap({ granule: 'SMAP_L4_SM_gph_20260101T223000_Vv8013_001.h5_x' })).status, 502);
  assert.equal((await smap({ granule: null })).status, 502);
  assert.equal((await smap({ down: 'opendap' })).status, 502);
  // Sol plus sec que le point de flétrissement : aucune eau utile, pas une valeur négative.
  assert.equal((await smap({ data: { '/Geophysical_Data/sm_rootzone': 0.1, '/Geophysical_Data/sm_surface': 0.05 } })).body.availableMm, 0);
});

const WET = climate('2026-07-20', () => 8);
const SITE = { slopeDeg: 1, soilReserveMm: 80, ndvi: { value: 0.5, dateIso: '2026-11-01' } };
const SMAP = { provider: 'NASA SMAP L4', dateIso: '2026-12-08T22:30:00.000Z', rootZoneM3M3: 0.165, surfaceM3M3: 0.082,
  wiltingPointM3M3: 0.118, availableMm: 36 };
test('la réserve de départ des simulations vient de SMAP, rapportée à la réserve du sol', async () => {
  const page = await openPage({ weather: WET, moisture: .3, site: SITE, smap: SMAP });
  assert.equal(page.props('RotationSimulator').context.pawPercent, 45);
  for (const expected of [/SMAP/, /0,165/, /36 mm/, /45 %/, /08\/12\/2026/]) assert.match(page.text(), expected);
  // Le crédit ne dépend plus de l'eau du jour : voir repayment.test.cjs.
  page.openTab('assurance');
  assert.equal(page.props('InstitutionalTab').pawPercent, undefined);
  // Le lit de semence est jugé sur la surface SMAP (0,082), pas sur Open-Meteo (0,3).
  assert.equal(page.props('VisualMetrics').downscaleResult.smapCoarseM3M3, 0.082);
});
test('SMAP en chargement suspend les estimations ; absent, la page le dit et garde l’estimation de surface', async () => {
  assert.equal((await openPage({ weather: WET, moisture: .3, site: SITE, smap: 'pending' })).props('RotationSimulator'), undefined);
  const page = await openPage({ weather: WET, moisture: .3, site: SITE });
  assert.equal(page.props('RotationSimulator').context.pawPercent, page.props('VisualMetrics').downscaleResult.pawPercent);
  assert.match(page.text(), /SMAP indisponible.*hypothèse/);
});

// Dapaong, 11 décembre 2026 : 30 jours sans pluie, Open-Meteo 0,286 m³/m³ (saturé), SMAP 0,082.
const DRY_DECEMBER = climate('2026-12-06', () => 0);
const DAPAONG = { ...SMAP, availableMm: 47 };
test('la surface SMAP lève la contradiction de Dapaong et déconseille le semis', async () => {
  const page = await openPage({ weather: DRY_DECEMBER, moisture: .286, site: SITE, smap: DAPAONG });
  const { sowing, downscaleResult } = page.props('VisualMetrics');
  assert.equal(downscaleResult.smapCoarseM3M3, 0.082);
  assert.ok(downscaleResult.pawPercent < 25, `${downscaleResult.pawPercent}`);
  assert.equal(sowing.ready, false);
  assert.doesNotMatch(sowing.message, /contredisent/);
  assert.match(page.text(), /surface NASA SMAP L4 \(0–5 cm\) du 08\/12\/2026, 0,082 m³\/m³/);
  page.openTab('Estimation du sol');
  assert.match(page.props('DownscalingPanel').moistureSource, /SMAP/);
});
test('sans SMAP, Open-Meteo sert de secours, annoncé, et le contrôle de contradiction reste actif', async () => {
  const page = await openPage({ weather: DRY_DECEMBER, moisture: .286, site: SITE });
  assert.equal(page.props('VisualMetrics').downscaleResult.smapCoarseM3M3, 0.286);
  assert.match(page.props('VisualMetrics').sowing.message, /contredisent/);
  assert.match(page.text(), /SMAP indisponible : humidité de surface du modèle .*saison sèche/);
  page.openTab('Estimation du sol');
  assert.match(page.props('DownscalingPanel').moistureSource, /Open-Meteo/);
});
test('SMAP humide en saison des pluies permet le semis ; SMAP en chargement suspend le conseil', async () => {
  const wet = await openPage({ weather: WET, moisture: .05, site: SITE, smap: { ...SMAP, surfaceM3M3: .2 } });
  assert.equal(wet.props('VisualMetrics').sowing.ready, true);
  assert.equal((await openPage({ weather: WET, moisture: .3, site: SITE, smap: 'pending' })).props('VisualMetrics'), undefined);
});
