// Prix de référence : marchés togolais relevés par le PAM (WFP), par région.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { medianPrices } = require('../scripts/update-market-prices.cjs');
const { cropData, engine, openPage, climate, html } = require('./helpers.cjs');
const { referencePrice, CROP_DATABASE } = cropData;

const HEADER = 'date,admin1,admin2,market,market_id,latitude,longitude,category,commodity,commodity_id,unit,priceflag,pricetype,currency,price,usdprice';
const row = (date, region, market, commodity, price, { unit = 'KG', type = 'Retail' } = {}) =>
  `${date},${region},"Pref, Est",${market},1,0,0,cereals,${commodity},1,${unit},actual,${type},XOF,${price},0`;
const CROPS = ['Maïs', 'Soja Biologique', 'Sorgho', 'Niébé (Haricot)'];

test('le prix est la médiane des douze derniers mois, par région', () => {
  const { from, to, prices } = medianPrices([HEADER,
    row('2025-10-15', 'Savanes', 'Dapaong', 'Maize (white)', 999), // plus de douze mois
    row('2025-11-15', 'Savanes', 'Dapaong', 'Maize (white)', 100),
    row('2026-03-15', 'Savanes', 'Mango', 'Maize (white)', 140),
    row('2026-10-15', 'Savanes', 'Dapaong', 'Maize (white)', 300),
    row('2026-10-15', 'Savanes', 'Dapaong', 'Maize (white)', 9000, { unit: '100 KG' }),
    row('2026-10-15', 'Savanes', 'Dapaong', 'Maize (white)', 10, { type: 'Wholesale' }),
    row('2026-10-15', 'Maritime', 'Lomé', 'Maize (white)', 200),
  ].join('\n'), 1);
  assert.deepEqual([from, to], ['2025-11', '2026-10']);
  assert.deepEqual(prices.Savanes['Maïs'], { price: 140, markets: 2, records: 3 });
  assert.equal(prices.Maritime['Maïs'].price, 200);
});
test('une série trop maigre n’est pas utilisée', () => {
  const { prices } = medianPrices([HEADER, row('2026-10-15', 'Savanes', 'Dapaong', 'Maize (white)', 100)].join('\n'), 30);
  assert.equal(prices.Savanes?.['Maïs'], undefined);
});

test('les cinq régions ont un prix PAM pour les quatre cultures suivies', () => {
  for (const region of Object.keys(cropData.TOGO_REGIONS)) for (const crop of CROPS) {
    const ref = referencePrice(region, crop);
    assert.equal(ref.source, 'pam', `${region} ${crop}`);
    assert.ok(ref.price >= 50 && ref.price <= 1500, `${region} ${crop} ${ref.price}`);
    assert.ok(ref.markets >= 5);
  }
});
test('sans relevé du PAM, le prix indicatif est gardé et signalé', () => {
  assert.deepEqual(referencePrice('Savanes', 'Coton'), { price: CROP_DATABASE['Coton'].valeurCommercialeKgFcfa, source: 'indicatif' });
});

const run = (regionName, extra = {}) => engine.simulateWithContext(['Maïs', 'Coton'],
  { regionName, pawPercent: 55, rainfallMmPerDay: 8, slopeDeg: 2, ...extra }).detailsCycles;
test('le revenu utilise le prix de la région ; le prix saisi reste prioritaire', () => {
  for (const region of ['Savanes', 'Maritime']) assert.equal(run(region)[0].prixKgFcfa, referencePrice(region, 'Maïs').price);
  assert.notEqual(run('Savanes')[0].prixKgFcfa, run('Maritime')[0].prixKgFcfa);
  assert.equal(run('Savanes')[0].isCustomPrice, false);
  assert.equal(run('Savanes')[1].prixKgFcfa, CROP_DATABASE['Coton'].valeurCommercialeKgFcfa);
  const custom = run('Savanes', { customPrices: { 'Maïs': 333 } })[0];
  assert.deepEqual([custom.prixKgFcfa, custom.isCustomPrice], [333, true]);
});

test('l’écran montre le prix utilisé et sa source', () => {
  const context = { regionName: 'Savanes', pawPercent: 55, rainfallMmPerDay: 3, slopeDeg: 2 };
  const sequence = ['Maïs', 'Coton', 'Sorgho'];
  const page = html('RotationSimulator', { cropSequence: sequence, simResult: engine.simulateWithContext(sequence, context),
    context, viewMode: 'farmer', customPrices: {}, onChangeCrop() {}, onApplyPreset() {} });
  assert.match(page, new RegExp(`value="${referencePrice('Savanes', 'Maïs').price}"`));
  assert.match(page, /PAM/);
  assert.match(page, /non vérifié/); // coton
  assert.doesNotMatch(page, /ANSAT/); // référence jamais attestée par une source du dépôt
});
test('la page rappelle que ce sont des prix de détail', async () => {
  const page = await openPage({ weather: climate('2026-12-06', () => 0), moisture: .12 });
  assert.match(page.text(), /prix de détail/i);
});
