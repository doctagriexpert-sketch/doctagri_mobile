// L'historique journalier de pluie satellite NASA IMERG (via NASA POWER) alimente toutes les rotations.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { NextRequest } = require('next/server');
const { load, cropData, engine, SEQUENCE, climate, openPage } = require('./helpers.cjs');

const FIRST_YEAR = 2006, YEARS = 20;
const DAYS = [];
for (let d = new Date(Date.UTC(FIRST_YEAR, 0, 1)); d.getUTCFullYear() < FIRST_YEAR + YEARS; d = new Date(+d + 864e5)) DAYS.push(d);
/** Historique dont la pluie du jour (mm) vaut rain(mois 1-12, rang de l'année, jour du mois). */
const history = rain => ({ provider: 'test', firstYear: FIRST_YEAR, lastYear: FIRST_YEAR + YEARS - 1,
  dailyMm: DAYS.map(d => rain(d.getUTCMonth() + 1, d.getUTCFullYear() - FIRST_YEAR, d.getUTCDate())) });
const NORTH_RAIN = [0, 0, 0.5, 1.7, 3.6, 5, 7, 8.7, 7.4, 2.8, 0.1, 0];
const NORTH = history(m => NORTH_RAIN[m - 1]);
const run = (extra = {}, sequence = SEQUENCE) => engine.simulateWithContext(sequence, {
  regionName: 'Savanes', pawPercent: 55, rainfallMmPerDay: 2.88, slopeDeg: 2.1,
  rainHistory: NORTH, currentMonth: 12, ...extra });
const months = result => result.detailsCycles.map(c => c.sowingMonth);

async function callRoute(values) {
  const original = global.fetch; let requested;
  global.fetch = async url => { requested = new URL(url); return { ok: true, json: async () => values(requested) }; };
  try {
    const { GET } = load('app/api/nasa-rain-history/route.ts');
    const response = await GET(new NextRequest('http://localhost/api/x?lat=10.9068&lon=0.2874'));
    return { status: response.status, body: await response.json(), url: requested };
  } finally { global.fetch = original; }
}
/** Réponse NASA : une clé AAAAMMJJ par jour. */
const nasa = value => url => ({ properties: { parameter: { IMERG_PRECTOT: Object.fromEntries(DAYS
  .map(d => d.toISOString().slice(0, 10).replaceAll('-', ''))
  .filter(key => key >= url.searchParams.get('start') && key <= url.searchParams.get('end'))
  .map(key => [key, value(Number(key.slice(0, 4)), Number(key.slice(4, 6)), Number(key.slice(6)))])) } } });

test('la route lit la pluie NASA jour par jour et garde les trous', async () => {
  const { status, body, url } = await callRoute(nasa((y, m, d) => (y === 2010 && m === 3 && d === 5 ? -999 : d)));
  assert.equal(status, 200);
  assert.equal(url.hostname, 'power.larc.nasa.gov');
  assert.match(url.pathname, /temporal\/daily\/point/);
  assert.equal(url.searchParams.get('parameters'), 'IMERG_PRECTOT');
  // Sans UTC, NASA POWER ne renvoie que des valeurs absentes pour IMERG.
  assert.equal(url.searchParams.get('time-standard'), 'UTC');
  assert.equal(body.dailyMm.length, (Date.UTC(body.lastYear + 1, 0, 1) - Date.UTC(body.firstYear, 0, 1)) / 864e5);
  const at = (y, m, d) => body.dailyMm[(Date.UTC(y, m - 1, d) - Date.UTC(body.firstYear, 0, 1)) / 864e5];
  assert.equal(at(2008, 2, 29), 29);
  assert.equal(at(2009, 12, 31), 31);
  assert.equal(at(2010, 3, 5), null);
  assert.ok(body.lastYear < new Date().getUTCFullYear(), 'aucune année incomplète');
});
test('un historique NASA trop court ou vide est déclaré indisponible', async () => {
  assert.equal((await callRoute(() => ({}))).status, 502);
  assert.equal((await callRoute(nasa(y => (y > 2022 ? 5 : -999)))).status, 502);
});

test('la pluie NASA change le résultat ; la moyenne régionale fixe n’intervient plus', () => {
  const base = run();
  assert.deepEqual(run({ rainfallMmPerDay: 0 }), base);
  const dry = run({ rainHistory: history(m => NORTH_RAIN[m - 1] * 0.5) });
  assert.ok(dry.resilienceScore < base.resilienceScore);
  assert.ok(dry.revenuCumuleEstimeFcfa < base.revenuCumuleEstimeFcfa);
});

const FLAT = history(() => 9); // pluie abondante toute l'année : le premier mois suffit
test('chaque culture est semée pendant une saison des pluies, après la récolte précédente', () => {
  assert.deepEqual(months(run({ rainHistory: FLAT })), [5, 5, 5]);
  // Deux saisons des pluies par an sur le littoral.
  assert.deepEqual(months(run({ rainHistory: FLAT, regionName: 'Maritime' })), [4, 9, 4]);
  // Une culture longue repousse la suivante.
  assert.deepEqual(months(run({ rainHistory: FLAT, regionName: 'Maritime' }, ['Manioc', 'Maïs'])), [4, 4]);
  // Saison en cours : jamais de semis dans un mois déjà passé.
  for (const currentMonth of [7, 8, 9, 10]) assert.ok(months(run({ currentMonth }))[0] >= currentMonth);
});
test('le semis est placé au mois le plus favorable, pas au premier mois du calendrier', () => {
  // Plateaux : mars encore sec, vraies pluies à partir de mai.
  const late = history(m => [0, 0, 0.5, 0.5, 9, 9, 9, 9, 9, 9, 9, 0][m - 1]);
  assert.equal(months(run({ rainHistory: late, regionName: 'Plateaux' }, ['Maïs']))[0], 5);
  assert.ok(run({ rainHistory: late, regionName: 'Plateaux' }, ['Maïs']).risqueStressMoyenPct < 10);
});
test('une sécheresse observée ne pénalise pas un semis prévu plus tard', () => {
  const late = history(m => (m >= 8 && m <= 12 ? 9 : 0));
  const weatherObservation = { maxDrySpellDays: 20, validRainDaysCount: 30, periodDays: 30 };
  assert.equal(months(run({ rainHistory: late, currentMonth: 6 }, ['Niébé (Haricot)']))[0], 8);
  assert.deepEqual(run({ rainHistory: late, currentMonth: 6, weatherObservation }, ['Niébé (Haricot)']),
    run({ rainHistory: late, currentMonth: 6 }, ['Niébé (Haricot)']));
});

test('hors saison, l’humidité du jour ne compte plus ; en saison elle reste la réserve de départ', () => {
  assert.deepEqual(run({ pawPercent: 0 }), run({ pawPercent: 100 }));
  assert.equal(run().detailsCycles[0].initialWaterMm, 0);
  assert.ok(run({ currentMonth: 7, pawPercent: 100 }).detailsCycles[0].initialWaterMm > 0);
});

test('chaque année est simulée : une sécheresse une année sur deux n’est pas effacée par la moyenne', () => {
  const alternating = run({ rainHistory: history((m, y) => NORTH_RAIN[m - 1] * (y % 2 ? 1.9 : 0.1)) });
  const average = run();
  assert.ok(alternating.risqueStressMoyenPct > average.risqueStressMoyenPct + 10);
});

test('une pluie tombée en une fois ne nourrit pas toute la culture', () => {
  const burst = run({ rainHistory: history(m => (m === 5 ? 25 : 0)) }, ['Maïs']);
  assert.ok(burst.detailsCycles[0].rainMm > cropData.CROP_DATABASE['Maïs'].besoinEauCycleMm);
  assert.ok(burst.detailsCycles[0].risqueStressPct > 30);
});

test('une sécheresse de trois semaines compte, même si le mois reçoit autant d’eau', () => {
  const steady = run({}, ['Maïs']).detailsCycles[0];
  // Même pluie mensuelle, mais tout tombe après le 21 du mois.
  const spell = run({ rainHistory: history((m, y, d) => {
    const length = new Date(Date.UTC(FIRST_YEAR + y, m, 0)).getUTCDate();
    return d <= 21 ? 0 : NORTH_RAIN[m - 1] * length / (length - 21);
  }) }, ['Maïs']).detailsCycles[0];
  assert.ok(spell.risqueStressPct > steady.risqueStressPct + 10, `${spell.risqueStressPct} contre ${steady.risqueStressPct}`);
});
test('la plante souffre avant que le sol soit vide (seuil FAO-56)', () => {
  // Dix jours secs chaque mois, quel que soit le semis : le réservoir de 85 mm suffirait sans ce seuil.
  const dry = run({ currentMonth: 7, rainHistory: history((m, y, d) => (d >= 10 && d <= 19 ? 0 : 25)) }, ['Maïs']).detailsCycles[0];
  const wet = run({ currentMonth: 7, rainHistory: history(() => 25) }, ['Maïs']).detailsCycles[0];
  assert.equal(wet.risqueStressPct, 0);
  assert.ok(dry.risqueStressPct > 1, `${dry.risqueStressPct}`);
});

test('l’eau est conservée dans chaque campagne', () => {
  for (const currentMonth of [7, 12]) for (const c of run({ currentMonth }).detailsCycles)
    assert.ok(Math.abs(c.initialWaterMm + c.rainMm - c.consumedWaterMm - c.drainageMm - c.residualWaterMm) < 0.01);
});

test('aucun résultat sans année exploitable', () => {
  assert.throws(() => run({ rainHistory: history(() => null) }), /historique/i);
});

const DRY_DECEMBER = climate('2026-12-06', () => 0);
test('la page calcule avec l’historique NASA du lieu', async () => {
  const page = await openPage({ weather: DRY_DECEMBER, moisture: .12, history: NORTH });
  const { context, simResult } = page.props('RotationSimulator');
  assert.deepEqual(context.rainHistory.dailyMm, NORTH.dailyMm);
  assert.equal(context.currentMonth, 12);
  assert.deepEqual(simResult, engine.simulateWithContext(SEQUENCE, context));
  assert.match(page.text(), /NASA IMERG 2006–2025/);
  // Savanes : une saison par an, le revenu affiché couvre trois ans.
  assert.match(page.text(), /trois cultures prennent trois ans/);
  assert.match(page.text(), /jour par jour/);
  // Les 30 derniers jours restent sur l'autre produit, IMERG ayant trois mois de retard.
  assert.match(page.text(), /pas toujours au bon jour/);
  assert.match(page.text(), /trop peu de jours secs/);
});
test('les estimations attendent l’historique ; s’il manque, la page le dit', async () => {
  const waiting = await openPage({ weather: DRY_DECEMBER, moisture: .12, history: 'pending' });
  assert.equal(waiting.props('RotationSimulator'), undefined);
  const missing = await openPage({ weather: DRY_DECEMBER, moisture: .12 });
  assert.equal(missing.props('RotationSimulator').context.rainHistory, undefined);
  assert.match(missing.text(), /Historique NASA indisponible/);
});
test('une pluie saisie à la main remplace l’historique, et on peut y revenir', async () => {
  const page = await openPage({ weather: DRY_DECEMBER, moisture: .12, history: NORTH });
  page.click('Saisir une pluie hypothétique');
  assert.equal(page.props('RotationSimulator').context.rainHistory, undefined);
  page.click('Revenir à l’historique NASA');
  assert.ok(page.props('RotationSimulator').context.rainHistory);
});
