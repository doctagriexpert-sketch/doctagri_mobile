// Non-régressions du 11 décembre 2026 : cache sol périmé, verdict de semis contredit
// par la pluie, saison sèche comptée comme sécheresse, cartes calculées à 55 %.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { NextRequest } = require('next/server');
const { load, engine, SEQUENCE, climate, openPage, html } = require('./helpers.cjs');

const DRY_DECEMBER = climate('2026-12-06', () => 0);
const DRY_JULY = climate('2026-07-25', i => (i < 15 ? 10 : 0));
const WET_JULY = climate('2026-07-25', i => (i % 3 === 0 ? 12 : 0));

// 1 -------------------------------------------------------------------------
test('1. la route sol ne peut jamais servir une réponse gardée en cache', async () => {
  const original = global.fetch; let options;
  global.fetch = async (_url, init) => { options = init; return { ok: true, json: async () => ({ hourly: {
    time: [new Date().toISOString().slice(0, 13) + ':00'], soil_moisture_0_to_1cm: [.2], soil_temperature_0cm: [30] } }) }; };
  try {
    const { GET } = load('app/api/satellite-soil-moisture/route.ts');
    const response = await GET(new NextRequest('http://localhost/api/x?lat=10.8631&lon=0.2078'));
    assert.equal(response.status, 200);
    assert.equal(options.cache, 'no-store');
    assert.equal(options.next?.revalidate, undefined);
  } finally { global.fetch = original; }
});

// 2 -------------------------------------------------------------------------
test('2. un sol annoncé humide après 30 jours secs ne valide jamais un semis', async () => {
  for (const weather of [DRY_DECEMBER, DRY_JULY]) {
    const page = await openPage({ weather, moisture: .262 });
    const metrics = html('VisualMetrics', page.props('VisualMetrics'));
    assert.doesNotMatch(metrics, /Seuil hydrique atteint/);
    assert.match(metrics, /jours sans pluie utile/, 'la contradiction entre sources doit être dite');
    page.openTab('Estimation du sol');
    assert.doesNotMatch(html('DownscalingPanel', page.props('DownscalingPanel')), /Seuil hydrique du scénario atteint/);
    page.openTab('Messages');
    assert.doesNotMatch(html('RuralInclusionTab', page.props('RuralInclusionTab')), /seuil hydrique du scénario atteint/i);
  }
});
test('2. sans pluie connue, le semis n’est pas évalué', async () => {
  const page = await openPage({ weather: null, moisture: .262 });
  assert.doesNotMatch(html('VisualMetrics', page.props('VisualMetrics')), /Seuil hydrique atteint/);
});
test('2. en saison, avec un sol humide et des pluies récentes, le seuil peut être atteint', async () => {
  const page = await openPage({ weather: WET_JULY, moisture: .262 });
  assert.match(html('VisualMetrics', page.props('VisualMetrics')), /Seuil hydrique atteint/);
});
test('2. une humidité de surface n’est jamais présentée comme l’eau des racines', async () => {
  const page = await openPage({ weather: WET_JULY, moisture: .262 });
  for (const viewMode of ['farmer', 'expert']) {
    const metrics = html('VisualMetrics', { ...page.props('VisualMetrics'), viewMode });
    assert.doesNotMatch(metrics, /Eau utile aux racines/);
    assert.match(metrics, /non mesurée aux racines/);
  }
});

// 3 -------------------------------------------------------------------------
test('3. la saison sèche normale ne pénalise pas le premier cycle', async () => {
  const page = await openPage({ weather: DRY_DECEMBER, moisture: .12 });
  const { context, simResult } = page.props('RotationSimulator');
  assert.equal(context.weatherObservation, undefined);
  assert.deepEqual(simResult, engine.simulateWithContext(SEQUENCE, { ...context, weatherObservation: undefined }));
  assert.match(page.text(), /saison sèche/i);
});
test('3. une poche de sécheresse en pleine saison des pluies pénalise toujours', async () => {
  const page = await openPage({ weather: DRY_JULY, moisture: .12 });
  const { context, simResult } = page.props('RotationSimulator');
  assert.equal(context.weatherObservation.maxDrySpellDays, 15);
  const without = engine.simulateWithContext(SEQUENCE, { ...context, weatherObservation: undefined });
  assert.ok(simResult.resilienceScore < without.resilienceScore);
});
test('3. au retour des pluies, les jours secs de la saison sèche ne sont pas comptés', async () => {
  // 10 mai : 20 jours d'avril (saison sèche dans les Savanes) puis 10 jours de mai.
  const page = await openPage({ weather: climate('2026-05-10', i => (i < 20 || i % 4 ? 0 : 15)), moisture: .12 });
  const { weatherObservation } = page.props('RotationSimulator').context;
  assert.equal(weatherObservation.periodDays, 10);
  assert.ok(weatherObservation.maxDrySpellDays < 8);
});

// 4 -------------------------------------------------------------------------
test('4. la carte de la rotation en cours donne le résultat principal, quel que soit le sol', async () => {
  for (const moisture of [.05, .12, .262]) {
    const page = await openPage({ weather: WET_JULY, moisture });
    const props = page.props('RotationSimulator');
    const results = [];
    const record = r => { results.push(r); return r; };
    class Spy extends engine.CropRotationEngine {
      static simulateRotation(...args) { return record(engine.CropRotationEngine.simulateRotation(...args)); }
    }
    html('RotationSimulator', props, { '@/lib/simulationEngine': { ...engine, CropRotationEngine: Spy,
      simulateWithContext: (...args) => record(engine.simulateWithContext(...args)) } });
    const card = results.find(r => r.sequence === props.simResult.sequence);
    assert.ok(card, 'la carte de la rotation en cours doit être calculée');
    assert.deepEqual(card, props.simResult, `écart pour une humidité de ${moisture}`);
  }
});
