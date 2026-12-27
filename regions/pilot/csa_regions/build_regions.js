// CSA-anchored flow regions (2026-12-27, owner: "flow regions anchored on CSAs; flag any that are close calls").
// Network: the Regions tool's CBSA-level flow network (CBSAs plus counties outside any CBSA; commuting, migration,
// Medicare patient travel; default weights 1:1:1, lambda 150 km, links up to 450 km; lower 48 and DC).
// Anchors: every CSA holding a covered metro (all its CBSAs pinned), and every covered metro in no CSA.
// Other CSAs join an anchor whole (lowest residents-weighted flow distance); other CBSAs and rural counties join the
// anchor at the lowest flow distance (-ln of the strongest chain of link shares, from the nearest anchor member).
// Close calls: second-best anchor within ln(1.25) of the best (linkage within 25%).
// usage (from regions/): node pilot/csa_regions/build_regions.js
const fs = require('fs'), path = require('path');
const RE = require('../../../atlas_app/js/regions-engine.js');
const net = JSON.parse(fs.readFileSync(path.join(__dirname, '../../../atlas_app/frozen/data/regions/network_cbsa.json')));
const I = JSON.parse(fs.readFileSync(path.join(__dirname, 'inputs.json')));
const E = RE.Engine(net).configure({});
const code = net.units.map(u => u[0]), idx = new Map(code.map((c, i) => [c, i])), pop = E.pop;
const cov = new Set(I.covered), csaMembers = {};
for (const [cb, c] of Object.entries(I.cbsa_csa)) if (idx.has(cb)) (csaMembers[c] = csaMembers[c] || []).push(cb);
const anchors = [];   // {id, name, kind, members:[codes], covered:[codes]}
for (const [c, m] of Object.entries(csaMembers)) { const cv = m.filter(x => cov.has(x)); if (cv.length) anchors.push({ id: 'csa' + c, name: I.csa_name[c], kind: 'csa', members: m, covered: cv }); }
for (const cb of cov) if (!I.cbsa_csa[cb] && idx.has(cb)) anchors.push({ id: 'cbsa' + cb, name: I.cbsa_name[cb], kind: 'metro', members: [cb], covered: [cb] });
// owner decisions (config.json): merges into a CSA anchor, extra CSA and CBSA anchors
const CFG = fs.existsSync(path.join(__dirname, 'config.json')) ? JSON.parse(fs.readFileSync(path.join(__dirname, 'config.json'))) : { merge: {}, extra_csa: [], extra_cbsa: [] };
for (const [cb, c] of Object.entries(CFG.merge || {})) { const k = anchors.findIndex(a => a.id === 'cbsa' + cb), t = anchors.find(a => a.id === 'csa' + c);
  if (k >= 0 && t) { t.members.push(cb); t.covered.push(cb); anchors.splice(k, 1); } }
for (const c of CFG.extra_csa || []) if (csaMembers[c] && !anchors.some(a => a.id === 'csa' + c)) anchors.push({ id: 'csa' + c, name: I.csa_name[c], kind: 'csa-extra', members: csaMembers[c], covered: [] });
for (const cb of CFG.extra_cbsa || []) if (idx.has(cb) && !anchors.some(a => a.members.includes(cb))) { const c = I.cbsa_csa[cb];
  if (c && csaMembers[c]) anchors.push({ id: 'csa' + c, name: I.csa_name[c], kind: 'csa-extra', members: csaMembers[c], covered: [] });
  else anchors.push({ id: 'cbsa' + cb, name: I.cbsa_name[cb], kind: 'metro-extra', members: [cb], covered: [] }); }
const LN = Math.log(1.25), CAP = RE.CAP;
const D = anchors.map(a => { const d = new Float64Array(E.n).fill(Infinity); for (const m of a.members) { const x = E.dist(idx.get(m)); for (let i = 0; i < E.n; i++) if (x[i] < d[i]) d[i] = x[i]; } return d; });
const lab = new Int32Array(E.n).fill(-1), margin = new Float64Array(E.n).fill(NaN), second = new Int32Array(E.n).fill(-1), how = Array(E.n).fill('');
anchors.forEach((a, k) => a.members.forEach(m => { lab[idx.get(m)] = k; how[idx.get(m)] = 'anchor'; }));
function best(score) { let b = -1, bv = Infinity, s = -1, sv = Infinity; score.forEach((v, k) => { if (v < bv) { s = b; sv = bv; b = k; bv = v; } else if (v < sv) { s = k; sv = v; } }); return [b, bv, s, sv]; }
const geo = (i, k) => { const a = anchors[k]; let g = Infinity; for (const m of a.members) { const j = idx.get(m); const r = Math.PI / 180, h = Math.sin((E.lat[j] - E.lat[i]) * r / 2) ** 2 + Math.cos(E.lat[i] * r) * Math.cos(E.lat[j] * r) * Math.sin((E.lon[j] - E.lon[i]) * r / 2) ** 2; g = Math.min(g, 12742 * Math.asin(Math.sqrt(h))); } return g; };
const blocks = [];   // non-anchor CSAs, joined whole
for (const [c, m] of Object.entries(csaMembers)) {
  if (anchors.some(a => a.id === 'csa' + c)) continue;
  const ii = m.map(x => idx.get(x)), P = ii.reduce((s, i) => s + pop[i], 0);
  const score = D.map(d => ii.reduce((s, i) => s + pop[i] * Math.min(d[i], CAP), 0) / P);
  let [b, bv, s, sv] = best(score); let h = 'flow';
  if (bv > CAP - 0.6) { const g = anchors.map((_, k) => Math.min(...ii.map(i => geo(i, k)))); [b, , s] = best(g); h = 'map'; }
  ii.forEach(i => { lab[i] = b; margin[i] = sv - bv; second[i] = s; how[i] = 'csa-block ' + h; });
  blocks.push({ csa: c, name: I.csa_name[c], pop: P, to: b, second: s, margin: sv - bv, how: h });
}
for (let i = 0; i < E.n; i++) {
  if (lab[i] >= 0) continue;
  const score = D.map(d => d[i]); let [b, bv, s, sv] = best(score); let h = 'flow';
  if (bv > CAP - 0.6) { const g = anchors.map((_, k) => geo(i, k)); [b, , s] = best(g); h = 'map'; }
  lab[i] = b; margin[i] = sv - bv; second[i] = s; how[i] = h;
}
// close calls: non-anchor units (or whole CSAs) within 25% linkage of a second anchor
const close = [];
for (const b of blocks) if (b.how === 'flow' && b.margin < LN) close.push({ kind: 'csa', name: b.name, pop: b.pop, to: anchors[b.to].name, alt: anchors[b.second].name, ratio: Math.exp(b.margin) });
for (let i = 0; i < E.n; i++) if (how[i] === 'flow' && margin[i] < LN) close.push({ kind: code[i].startsWith('c') ? 'county' : (I.cbsa_type[code[i]] || 'cbsa'), name: net.units[i][1], code: code[i], pop: pop[i], to: anchors[lab[i]].name, alt: anchors[second[i]].name, ratio: Math.exp(margin[i]) });
close.sort((a, b) => b.pop - a.pop);
// anchors strongly tied to another anchor (possible merges): an anchor's main member's distance to the other anchor's set
const ties = [];
anchors.forEach((a, k) => { const main = (a.covered.length ? a.covered : a.members).map(x => idx.get(x)).sort((x, y) => pop[y] - pop[x])[0];
  anchors.forEach((b, j) => { if (j === k) return; const d = D[j][main]; if (d < Math.log(4)) ties.push({ from: a.name, to: b.name, linkage: Math.exp(-d) }); }); });
ties.sort((a, b) => b.linkage - a.linkage);
const regions = anchors.map((a, k) => { const m = []; let P = 0, n = 0; for (let i = 0; i < E.n; i++) if (lab[i] === k) { P += pop[i]; n++; } return { id: a.id, name: a.name, kind: a.kind, covered: a.covered, anchor_members: a.members.length, units: n, pop: Math.round(P) }; });
const unit = {}; for (let i = 0; i < E.n; i++) unit[code[i]] = { r: anchors[lab[i]].id, how: how[i], m: isNaN(margin[i]) ? null : +margin[i].toFixed(3), alt: second[i] >= 0 ? anchors[second[i]].id : null, d: +Math.min(D[lab[i]][i], CAP).toFixed(3), top: D.map((d, k) => [k, d[i]]).sort((x, y) => x[1] - y[1]).slice(0, 4).map(([k, v]) => [anchors[k].id, +Math.min(v, CAP).toFixed(2)]), km: Math.round(geo(i, lab[i])), name: net.units[i][1], pop: pop[i] };
fs.writeFileSync(path.join(__dirname, 'regions.json'), JSON.stringify({ built: '2026-12-27', note: 'CSA-anchored flow regions on the CBSA-level flow network (lower 48 and DC).', regions, unit, close, ties, blocks: blocks.map(b => ({ ...b, to: anchors[b.to].id, second: b.second >= 0 ? anchors[b.second].id : null })) }));
console.log('anchors', anchors.length, 'units', E.n, 'blocks', blocks.length, 'close calls', close.length, 'ties', ties.length);
console.log('by how', Object.entries(how.reduce((m, h) => (m[h] = (m[h] || 0) + 1, m), {})));
regions.sort((a, b) => b.pop - a.pop).forEach(r => console.log((r.pop / 1e6).toFixed(2).padStart(6), String(r.units).padStart(4), r.name));
console.log('--- close calls (top 40 by pop)'); close.slice(0, 40).forEach(c => console.log(c.kind.padEnd(6), (c.pop / 1e3).toFixed(0).padStart(6) + 'k', c.name.slice(0, 40).padEnd(40), '->', c.to.slice(0, 32).padEnd(32), '| alt', c.alt.slice(0, 32), c.ratio.toFixed(2)));
console.log('--- ties'); ties.slice(0, 30).forEach(t => console.log(t.linkage.toFixed(2), t.from.slice(0, 40).padEnd(40), '->', t.to.slice(0, 40)));
