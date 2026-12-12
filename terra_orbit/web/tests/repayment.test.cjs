// Capacité de remboursement : revenu de chaque année simulée, échéance après la récolte.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { load, engine, cropData, climate, openPage, html } = require('./helpers.cjs');
const { assessRepayment } = load('lib/repayment', { '@/data/togoData': cropData, '@/lib/simulationEngine': engine });

const yearly = revenues => revenues.map((revenuFcfa, i) => ({ annee: 2006 + i, revenuFcfa }));
const CYCLE = { saison: 'Cycle 1', culture: 'Maïs', cycleJours: 120, sowingMonth: 7,
  revenusParAnnee: yearly([100, 200, 300, 400, 500, 600, 700, 800, 900, 1000].map(k => k * 1000)) };
const TERMS = { amountFcfa: 100000, annualRatePct: 12, repaymentSharePct: 50 };

test('le remboursement est comparé au revenu de chaque année, pas à la moyenne', () => {
  const [cycle] = assessRepayment([CYCLE], TERMS);
  // Semis en juillet, récolte en octobre, échéance en novembre : 4 mois d'intérêts à 12 %.
  assert.deepEqual([cycle.harvestMonth, cycle.dueMonth, cycle.durationMonths], [10, 11, 4]);
  assert.equal(cycle.dueFcfa, 104000);
  // Il faut 208 000 FCFA de revenu pour y consacrer 50 % : 2006 et 2007 n'y suffisent pas.
  assert.deepEqual(cycle.shortfallYears, [2006, 2007]);
  assert.equal(cycle.years, 10);
  // Montant remboursable 8 années sur 10 : 300 000 × 50 % / 1,04, arrondi par défaut à 5 000.
  assert.equal(cycle.safeAmountFcfa, 140000);
});
test('l’échéance passe d’une année sur l’autre ; des conditions absurdes sont refusées', () => {
  const [late] = assessRepayment([{ ...CYCLE, sowingMonth: 10 }], TERMS);
  assert.deepEqual([late.harvestMonth, late.dueMonth], [1, 2]);
  for (const bad of [{ amountFcfa: 0 }, { annualRatePct: -1 }, { annualRatePct: 101 }, { repaymentSharePct: 0 }, { repaymentSharePct: NaN }]) {
    assert.throws(() => assessRepayment([CYCLE], { ...TERMS, ...bad }));
  }
});
test('sans historique de pluie année par année, la capacité n’est pas évaluée', () => {
  assert.equal(assessRepayment([{ ...CYCLE, revenusParAnnee: undefined }], TERMS), null);
});

// 20 ans : pluie régulière, sauf des saisons sèches en 2009, 2014 et 2019.
const firstYear = 2006, origin = Date.UTC(firstYear, 0, 1);
const dailyMm = Array.from({ length: 7305 }, (_, day) => {
  const date = new Date(origin + day * 864e5);
  return [2009, 2014, 2019].includes(date.getUTCFullYear()) ? (day % 9 === 0 ? 6 : 0) : (day % 3 === 0 ? 14 : 0);
});
const run = sequence => engine.simulateWithContext(sequence, { regionName: 'Savanes', pawPercent: 50, rainfallMmPerDay: 3,
  slopeDeg: 1, rainHistory: { firstYear, dailyMm }, currentMonth: 12 });

test('le moteur garde le revenu de chaque année, cohérent avec le revenu moyen affiché', () => {
  const [maize] = run(['Maïs']).detailsCycles;
  const revenues = maize.revenusParAnnee.map(y => y.revenuFcfa);
  assert.ok(revenues.length >= 19, `${revenues.length}`);
  const mean = revenues.reduce((a, b) => a + b, 0) / revenues.length;
  assert.ok(Math.abs(mean - maize.revenuEstimeFcfa) <= 1, `${mean} contre ${maize.revenuEstimeFcfa}`);
  const byYear = Object.fromEntries(maize.revenusParAnnee.map(y => [y.annee, y.revenuFcfa]));
  assert.ok(byYear[2014] < byYear[2013] / 2, 'une saison sèche donne une mauvaise année');
  const [cycle] = assessRepayment([maize], TERMS);
  assert.ok(cycle.shortfallYears.includes(2014));
  // Sans historique, aucune série annuelle n'est inventée.
  const uniform = engine.simulateWithContext(['Maïs'], { regionName: 'Savanes', pawPercent: 50, rainfallMmPerDay: 3, slopeDeg: 1 });
  assert.equal(uniform.detailsCycles[0].revenusParAnnee, undefined);
});

const WET = climate('2026-07-20', () => 8);
test('l’onglet crédit montre l’échéance et les années difficiles, sans feu vert ni taux de défaut inventé', async () => {
  const page = await openPage({ weather: WET, moisture: .3, history: { provider: 'NASA', firstYear, lastYear: 2025, dailyMm } });
  const { simResult } = page.props('RotationSimulator');
  page.openTab('assurance');
  const props = page.props('InstitutionalTab');
  assert.equal(props.pawPercent, undefined, 'l’eau du sol du jour ne décide pas d’un prêt pour la saison suivante');
  assert.deepEqual(props.rotation, simResult);
  const markup = html('InstitutionalTab', props);
  for (const expected of [/échéance/i, /4 années sur 5/, /2014/, /taux d’intérêt/i]) assert.match(markup, expected);
  for (const removed of [/Défaut simulé/, /22,5/, /GREEN_LIGHT|feu vert/i, /9,5 %/]) assert.doesNotMatch(markup, removed);
});
