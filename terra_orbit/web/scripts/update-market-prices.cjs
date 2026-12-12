// Met à jour src/data/marketPrices.json depuis les prix du PAM (WFP) publiés sur HDX.
// Usage, depuis terra_orbit/web : node scripts/update-market-prices.cjs
const fs = require('node:fs');
const path = require('node:path');

const DATASET = 'https://data.humdata.org/dataset/wfp-food-prices-for-togo';
const CSV_URL = 'https://data.humdata.org/dataset/f6b47ff7-48aa-4e13-b2e7-e5e487d43c19/resource/13b52287-f019-49a3-aa56-1480f2aab026/download/wfp_food_prices_tgo.csv';
/** Soja : prix du soja conventionnel, aucun relevé de prix biologique. */
const COMMODITIES = { 'Maize (white)': 'Maïs', 'Soybeans': 'Soja Biologique', 'Sorghum (red)': 'Sorgho', 'Beans (white)': 'Niébé (Haricot)' };

function parseLine(line) {
  return [...line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map(m => m[1] !== undefined ? m[1].replaceAll('""', '"') : m[2]);
}
function median(values) {
  const sorted = [...values].sort((a, b) => a - b), middle = sorted.length >> 1;
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}
/** Médiane des prix de détail au kilo sur les douze derniers mois publiés, par région et culture. */
function medianPrices(csv, minRecords = 30) {
  const [header, ...lines] = csv.trim().split(/\r?\n/);
  const names = parseLine(header);
  const rows = lines.map(line => Object.fromEntries(parseLine(line).map((value, i) => [names[i], value])))
    .filter(r => /^\d{4}-\d{2}-\d{2}$/.test(r.date) && COMMODITIES[r.commodity] && r.unit === 'KG' &&
      r.pricetype === 'Retail' && r.currency === 'XOF' && Number(r.price) > 0);
  if (!rows.length) throw new Error('Aucun prix exploitable dans le fichier du PAM.');
  const to = rows.reduce((max, r) => r.date > max ? r.date : max, '').slice(0, 7);
  const [year, month] = to.split('-').map(Number);
  const from = new Date(Date.UTC(year, month - 12, 1)).toISOString().slice(0, 7);
  const groups = {};
  for (const r of rows) if (r.date.slice(0, 7) >= from) ((groups[r.admin1] ??= {})[COMMODITIES[r.commodity]] ??= []).push(r);
  const prices = {};
  for (const [region, crops] of Object.entries(groups)) for (const [crop, list] of Object.entries(crops)) {
    if (list.length < minRecords) continue;
    (prices[region] ??= {})[crop] = { price: Math.round(median(list.map(r => Number(r.price)))),
      markets: new Set(list.map(r => r.market)).size, records: list.length };
  }
  return { from, to, prices };
}
module.exports = { medianPrices };

if (require.main === module) (async () => {
  const response = await fetch(CSV_URL, { signal: AbortSignal.timeout(60000) });
  if (!response.ok) throw new Error(`HDX : HTTP ${response.status}`);
  const result = medianPrices(await response.text());
  const file = path.join(__dirname, '..', 'src', 'data', 'marketPrices.json');
  fs.writeFileSync(file, JSON.stringify({ source: 'PAM (WFP), prix de détail au Togo, licence CC BY-IGO', url: DATASET, ...result }, null, 2) + '\n');
  console.log(`${file} : ${result.from} à ${result.to}`);
})().catch(error => { console.error(error.message); process.exit(1); });
