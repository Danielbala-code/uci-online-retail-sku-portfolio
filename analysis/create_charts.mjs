/** Create dependency-free, data-derived SVG charts for the case README. */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '..');
const assets = resolve(root, 'assets');
const esc = (value) => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const money = (value) => `£${Math.round(value / 1000)}k`;

function parseCsv(text) {
  const [header, ...rows] = text.trim().split(/\r?\n/);
  const columns = header.split(',');
  return rows.map((line) => {
    const cells = [];
    let cell = '', quoted = false;
    for (let i = 0; i < line.length; i += 1) {
      const char = line[i];
      if (char === '"' && line[i + 1] === '"') { cell += '"'; i += 1; }
      else if (char === '"') quoted = !quoted;
      else if (char === ',' && !quoted) { cells.push(cell); cell = ''; }
      else cell += char;
    }
    cells.push(cell);
    return Object.fromEntries(columns.map((key, index) => [key, cells[index]]));
  });
}

const sku = parseCsv(readFileSync(resolve(here, 'retail_sku_metrics.csv'), 'utf8')).sort((a, b) => Number(a.rank_by_net_revenue) - Number(b.rank_by_net_revenue));
const adjacency = JSON.parse(readFileSync(resolve(here, 'product_adjacency.json'), 'utf8'));
const chartStart = (title, width, height) => `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(title)}"><style>text{font-family:Arial,sans-serif;fill:#20323d}.t{font-size:24px;font-weight:700}.s{font-size:14px;fill:#52656f}.l{font-size:13px}.v{font-size:12px;fill:#52656f}</style><rect width="100%" height="100%" fill="#ffffff"/><text x="28" y="36" class="t">${esc(title)}</text>`;

// Chart 1: leading SKUs by net revenue, retaining the entire 0 baseline.
const top = sku.slice(0, 12).reverse();
const color = { 'Scale / protect': '#16837A', 'Fix returns': '#DE6B48', 'Investigate decline': '#D7A42A', Monitor: '#8996A3' };
const maxRevenue = Math.max(...top.map((row) => Number(row.net_revenue)));
let svg = chartStart('Top 12 SKUs by net revenue — action is rule-based', 1120, 620);
svg += '<text x="28" y="60" class="s">Net revenue is shown from a zero baseline. Colour denotes the transparent action rule.</text>';
for (let tick = 0; tick <= 4; tick += 1) {
  const x = 330 + tick * 170;
  const value = (maxRevenue / 4) * tick;
  svg += `<line x1="${x}" y1="92" x2="${x}" y2="548" stroke="#e3e9ec"/><text x="${x}" y="574" text-anchor="middle" class="v">${money(value)}</text>`;
}
top.forEach((row, index) => {
  const y = 100 + index * 37;
  const value = Number(row.net_revenue);
  const width = Math.max(2, (value / maxRevenue) * 680);
  svg += `<text x="315" y="${y + 16}" text-anchor="end" class="l">${esc(row.Description)}</text><rect x="330" y="${y}" width="${width}" height="24" rx="3" fill="${color[row.recommended_action] || '#8996A3'}"/><text x="${338 + width}" y="${y + 16}" class="v">${money(value)}</text>`;
});
svg += '<rect x="330" y="595" width="12" height="12" fill="#16837A"/><text x="348" y="606" class="v">Scale / protect</text><rect x="475" y="595" width="12" height="12" fill="#DE6B48"/><text x="493" y="606" class="v">Fix returns</text><rect x="595" y="595" width="12" height="12" fill="#D7A42A"/><text x="613" y="606" class="v">Investigate decline</text></svg>';
writeFileSync(resolve(assets, 'top_sku_action_map.svg'), svg);

// Chart 2: lift, filtered to 25+ invoices to limit the small-sample trap.
const cross = adjacency.top_cross_sell_candidates.filter((row) => row.co_purchase_invoices >= 25).sort((a, b) => a.lift - b.lift);
const maxLift = Math.max(...cross.map((row) => row.lift));
svg = chartStart('Co-purchase candidates for JUMBO BAG RED RETROSPOT', 1120, 390);
svg += '<text x="28" y="60" class="s">Only candidates co-purchased in 25+ invoices. Lift is association, not incremental-sales proof.</text>';
for (let tick = 0; tick <= 4; tick += 1) {
  const x = 350 + tick * 165;
  const value = (maxLift / 4) * tick;
  svg += `<line x1="${x}" y1="92" x2="${x}" y2="315" stroke="#e3e9ec"/><text x="${x}" y="340" text-anchor="middle" class="v">${value.toFixed(1)}×</text>`;
}
cross.forEach((row, index) => {
  const y = 105 + index * 48;
  const width = (row.lift / maxLift) * 660;
  svg += `<text x="335" y="${y + 16}" text-anchor="end" class="l">${esc(row.description)}</text><rect x="350" y="${y}" width="${width}" height="24" rx="3" fill="#4F86C6"/><text x="${358 + width}" y="${y + 16}" class="v">${row.lift.toFixed(2)}× · ${row.co_purchase_invoices} invoices</text>`;
});
svg += '<text x="28" y="375" class="s">Next step: test a carefully selected pairing against a control, using incremental gross profit.</text></svg>';
writeFileSync(resolve(assets, 'cross_sell_evidence.svg'), svg);
