// Corporate Power pillar: the v19.2 Metro Power Map code, started by js/atlas.js with its data files.
window.CPIMap = (D, G) => {
const M = D.metros, DV = D.divs, CS = D.csas;
const ALLN = [...M, ...DV, ...CS];
const MC = new Map(ALLN.map(m => [m.c, m]));
const DIVIDED = new Set(DV.map(d => d.p));
const DN = [...DV, ...M.filter(m => !DIVIDED.has(m.c))];
const CN = [...CS, ...M.filter(m => !m.csa)];
const kidsOf = cb => DV.filter(d => d.p === cb).sort((a, b) => b.cp - a.cp);
const nodes = () => S.lv === 'dv' ? DN : S.lv === 'cs' ? CN : M;
const LVN = { cb: 'metro areas', dv: 'metros and divisions', cs: 'CSAs and stand-alone metros' };
const C = new Map(D.companies.map(c => [c.id, c]));
const CR = new Map(D.companies.map((c, i) => [c.id, i + 1]));
// locs: [company, role, points, share, city, state, cbsa, lat, lon, site_type, source, url]
const L = D.locs.map(a => ({ k: a[0], r: a[1], p: a[2], sh: a[3], city: a[4], st: a[5], cb: a[6], lat: a[7], lon: a[8], ty: a[9], src: a[10], url: a[11], nd: a[12] || a[6], nc: a[13] || a[6] }));
const nk = l => S.lv === 'dv' ? l.nd : S.lv === 'cs' ? l.nc : l.cb;
const byCo = d3.group(L, l => l.k);
const isForeign = new Map([...byCo].map(([k, ls]) => [k, ls.some(l => l.r === 'F')]));
for (const [k, ls] of byCo) {
  const h = {}, hc = {}; let t = 0;
  ls.filter(l => 'HCF'.includes(l.r)).forEach(l => { h[l.nd] = (h[l.nd] || 0) + l.sh; hc[l.nc] = (hc[l.nc] || 0) + l.sh; t += l.sh; });
  for (const x in h) h[x] /= t; for (const x in hc) hc[x] /= t;
  C.get(k).hqd = h; C.get(k).hqc = hc;
}
const hqOf = c => S.lv === 'dv' ? c.hqd : S.lv === 'cs' ? c.hqc : c.hq;
// leading sector per node and level, from all companies (static: the sector filter does not change it)
const LS = {};
for (const lv of ['cb', 'dv', 'cs']) {
  const key = lv === 'dv' ? 'nd' : lv === 'cs' ? 'nc' : 'cb', acc = new Map();
  for (const l of L) { let m = acc.get(l[key]); if (!m) acc.set(l[key], m = new Map()); const s = C.get(l.k).s; m.set(s, (m.get(s) || 0) + l.p); }
  LS[lv] = new Map([...acc].map(([nd, m]) => { const o = [...m].sort((a, b) => b[1] - a[1]); const tot = d3.sum(o, x => x[1]); return [nd, { lead: o[0][0], leadSh: o[0][1] / tot, second: o[1] ? o[1][0] : null, secondSh: o[1] ? o[1][1] / tot : 0 }]; }));
}
const lsOf = m => LS[S.lv].get(m.c);
// regions (lower 48): node = CSA or stand-alone CBSA; other levels map to their CSA
const RG = D.regions || null;
const rgIsTypes = () => S.rgLens === 'types';
// any level is computed here from the territory-level merge sequence (or precomputed Louvain labels)
const RX = RG ? RG.x : null;
const RTN = RX ? RX.typed.length : 0, RTYPED = new Set(RX ? RX.typed : []);
const RNADJ = RX ? RX.nodes.map(() => []) : [];
if (RX) for (const [a, b] of RX.adj) { RNADJ[a].push(b); RNADJ[b].push(a); }
const rgVarId = (lens = S.rgLens, meth = S.rgMethod) => lens + (lens !== 'types' && meth !== 'soft' ? '_' + meth : '');
const rgVar = (vid = rgVarId()) => RX.variants[vid];
const rgKFor = (vid, want) => { const ks = RX.variants[vid].ks; return ks.includes(want) ? want : ks.reduce((a, b) => Math.abs(b - want) < Math.abs(a - want) ? b : a); };
const rgKAct = () => rgKFor(rgVarId(), S.rgK[S.rgLens]);
const rgKey = () => rgVarId() + '_' + rgKAct();
const RSPECIAL = { '488': 'San Francisco', '548': 'Washington' };
const RSEC = { 'Information Technology': 'IT', 'Consumer Discretionary': 'Cons. discretionary', 'Consumer Staples': 'Cons. staples', 'Communication Services': 'Comm. services' };
const rgShortLab = code => RSPECIAL[code] || (MC.get(code)?.sn || code).replace(' CSA', '').split(/[-–\/,]/)[0].trim();
const CUTS = new Map();
function rgTerrLabels(v, k) {
  if (v.kind === 'labels') return v.labels[k];
  const par = [...Array(RTN).keys()], f = x => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x]; } return x; };
  let cnt = RTN;
  const ms = v.kswitch && k > v.kswitch && v.merges_fine ? v.merges_fine : v.merges;
  for (const [a, b] of ms) { if (cnt <= k) break; par[f(b)] = f(a); cnt--; }
  return par.map((_, i) => f(i));
}
function buildCut(vid, k) {
  const key = vid + '_' + k; if (CUTS.has(key)) return CUTS.get(key);
  const v = RX.variants[vid], pk = v.perk[k], tl = rgTerrLabels(v, k), ty = vid === 'types';
  const raw = RX.nodes.map((c, i) => ty && !RTYPED.has(c) ? null : tl[RX.terr[i]]);
  const tot = new Map(); raw.forEach((r, i) => { if (r != null) tot.set(r, (tot.get(r) || 0) + RX.pts[i]); });
  const order = [...tot].sort((a, b) => b[1] - a[1]), rid = new Map(order.map(([r], j) => [r, j + 1]));
  const a = {}, st = {}, pull = {};
  RX.nodes.forEach((c, i) => {
    if (raw[i] == null) return; a[c] = rid.get(raw[i]);
    const s = pk.st ? pk.st[RX.terr[i]] : null; if (s != null) st[c] = s;
    const pl = pk.pull ? pk.pull[RX.terr[i]] : null; if (pl && rid.has(pl[0])) pull[c] = [rid.get(pl[0]), pl[1]];
  });
  const natv = RX.sectors.map((_, j) => d3.sum(RX.mix, row => row[j])), natT = d3.sum(natv);
  const allPts = d3.sum(RX.pts);
  const regs = order.map(([r, p]) => {
    const mem = RX.nodes.map((c, i) => i).filter(i => raw[i] === r).sort((x, y) => RX.pts[y] - RX.pts[x]);
    const mix = RX.sectors.map((_, j) => d3.sum(mem, i => RX.mix[i][j])), mt = d3.sum(mix) || 1;
    const sh = mix.map(x => x / mt), lq = sh.map((x, j) => x / (natv[j] / natT));
    const lead = RX.sectors[d3.maxIndex(sh)], specI = d3.maxIndex(sh.map((x, j) => x >= 0.05 ? lq[j] : 0)), spec = RX.sectors[specI];
    const anchor = RX.nodes[mem[0]], m0 = MC.get(anchor);
    const sv = mem.filter(i => st[RX.nodes[i]] != null);
    const stab = sv.length ? d3.sum(sv, i => st[RX.nodes[i]] * RX.pts[i]) / d3.sum(sv, i => RX.pts[i]) : null;
    let label = rgShortLab(anchor);
    if (ty) label = (lq[specI] >= 1.5 ? (RSEC[spec] || spec) : 'Broad mix') + ` (${label})`;
    return { r: rid.get(r), label, pts: p, sh: p / allPts, n: mem.length, stab: mem.length > 1 ? stab : null, lead, spec, top: mem.slice(0, 4).map(i => (MC.get(RX.nodes[i])?.sn || RX.nodes[i]).replace(' CSA', '')),
             lat: m0 ? m0.lat : 0, lon: m0 ? m0.lon : 0, anchor };
  });
  // colours: three hues, then hatched, greedy by points so that neighbours differ
  const radj = new Map(); RX.adj.forEach(([x, y]) => { const rx = a[RX.nodes[x]], ry = a[RX.nodes[y]]; if (rx && ry && rx !== ry) { (radj.get(rx) || radj.set(rx, new Set()).get(rx)).add(ry); (radj.get(ry) || radj.set(ry, new Set()).get(ry)).add(rx); } });
  const sty = new Map();
  for (const g of regs) { const used = new Set([...(radj.get(g.r) || [])].map(x => sty.get(x)).filter(x => x != null)); let i = 0; while (used.has(i)) i++; sty.set(g.r, i); g.sty = i % 6; }
  const base = vid.split('_')[0];
  const OWNL = { footprint: 'Co-presence modularity', control: 'Inter-node control kept inside regions', types: 'Sector-mix variance between types (R²)' };
  const lift = [[OWNL[base], pk.own, pk.own_geo, true]]; if (base === 'footprint') lift.push(['Inter-node control kept inside regions', pk.cap, pk.cap_geo, false]);
  let meth = null;
  if (!ty) {
    const MN = { soft: 'soft contiguity (λ=0.5), agglomerative', hard: 'hard contiguity (λ=1), agglomerative', louvain: 'contiguity-constrained Louvain' };
    meth = { current: MN[vid.split('_')[1] || 'soft'], all: ['hard', 'soft', 'louvain'].map(mm => { const vv = RX.variants[rgVarId(base, mm)], p2 = vv.perk[k];
      if (!p2) return [MN[mm] + ' (not available at this count)', null, null, null];
      return [MN[mm], mm === 'soft' ? 1 : p2.ari_soft[0], mm === 'soft' ? 1 : p2.ari_soft[1], p2.pieces]; }) };
  }
  const cut = { a, st, pull, regs, bench: pk.bench || [], lift, meth, k, chosen: v.chosen, gamma: pk.gamma };
  CUTS.set(key, cut); return cut;
}
const rgCut = () => RG ? buildCut(rgVarId(), rgKAct()) : null;
const rgTypeSel = () => S.rgSel != null ? S.rgSel : [...rgCut().regs].sort((a, b) => b.pts - a.pts)[0].r;
const rgNode = m => { if (!m) return null; if (m.t === 'Division') m = MC.get(m.p) || m; return m.t === 'CSA' ? m.c : (m.csa || m.c); };
const rgOf = (m, cut = rgCut()) => { const n = rgNode(m); return cut && n != null ? cut.a[n] : undefined; };
const rgInfo = (r, cut = rgCut()) => cut ? cut.regs.find(g => g.r === r) : null;
const rgAtt = m => { const n = rgNode(m); return RG && n != null && RG.att[n] ? RG.att[n] : null; };
const rgLensName = id => (RG.lenses.find(l => l.id === id) || {}).name || id;
const ORI = ['Command center', 'Balanced', 'Host economy', 'Branch economy'];
function orientOf(m) {
  const loc = A.located.get(m.c) || 0; if (!(loc > 0)) return null;
  const ratio = (A.directed.get(m.c) || 0) / loc, br = (A.inward.get(m.c) || 0) / loc;
  return br >= 0.5 ? 'Branch economy' : ratio >= 1.10 ? 'Command center' : ratio >= 0.90 ? 'Balanced' : 'Host economy';
}
const ROLE = { H: 'Headquarters', C: 'Co-headquarters', F: 'US headquarters (foreign parent)', D: 'Divisional HQ', R: 'Regional office / major site' };
const TYPE = { dc: 'distribution center', ops: 'operations site' };
const fmt = (v, d = 2) => v == null || !isFinite(v) ? '–' : v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = v => v == null || !isFinite(v) ? '–' : (v * 100).toFixed(v < 0.1 ? 1 : 0) + '%';
const esc = s => String(s ?? '').replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
const shortName = cb => cb === 'NONMETRO' ? 'Outside metro areas' : (MC.get(cb)?.sn ?? cb);

const S = { lv: 'cb', measure: 'cp', sector: '', industry: '', mode: 'bubbles', flows: true, topN: 120, sites: false, metro: null, comp: null, lsSel: null, rgLens: 'footprint', rgK: { footprint: 15, control: 13, types: 12 }, rgMethod: 'hard', rgSel: null };

// ---------- controls ----------
const sectors = [...new Set(D.companies.map(c => c.s))].sort();
const secSel = document.getElementById('sector'), indSel = document.getElementById('industry');
sectors.forEach(s => secSel.add(new Option(s, s)));
function fillIndustries() {
  const inds = [...new Set(D.companies.filter(c => !S.sector || c.s === S.sector).map(c => c.i))].sort();
  indSel.innerHTML = '<option value="">All industries</option>';
  inds.forEach(i => indSel.add(new Option(i, i)));
  indSel.value = inds.includes(S.industry) ? S.industry : '';
  S.industry = indSel.value;
}
fillIndustries();
const ql = document.getElementById('qlist');
const qLabel = m => m.t === 'Division' ? m.n.replace(' Metro Division', '') + ' (division)' : m.t === 'CSA' ? m.sn : m.sn + ' (metro)';
ALLN.forEach(m => { const o = document.createElement('option'); o.value = qLabel(m); ql.append(o); });
D.companies.forEach(c => { const o = document.createElement('option'); o.value = c.n; ql.append(o); });

// ---------- computation ----------
function passes(l) {
  if (S.comp != null) return l.k === S.comp;
  const c = C.get(l.k);
  if (S.sector && c.s !== S.sector) return false;
  if (S.industry && c.i !== S.industry) return false;
  return true;
}
let A; // aggregates
function compute() {
  const located = new Map(), directed = new Map(), inward = new Map(), foreign = new Map(), hqp = new Map(), sites = new Map();
  const flows = new Map();
  const add = (m, k, v) => m.set(k, (m.get(k) || 0) + v);
  for (const l of L) {
    if (!passes(l)) continue;
    const c = C.get(l.k);
    const nd = nk(l);
    add(located, nd, l.p);
    if (isForeign.get(l.k)) add(foreign, nd, l.p);
    if ('HCF'.includes(l.r)) add(hqp, nd, l.p); else add(sites, nd, 1);
    for (const [o, w] of Object.entries(hqOf(c))) {
      const pw = l.p * w;
      add(directed, o, pw);
      if (o !== nd) {
        add(inward, nd, pw);
        const dk = l.cb === 'NONMETRO' ? 'NM|' + l.city + '|' + l.st : nd;
        const key = o + '>' + dk;
        let f = flows.get(key);
        if (!f) { f = { o, d: dk, nm: l.cb === 'NONMETRO', lat: l.lat, lon: l.lon, label: l.cb === 'NONMETRO' ? l.city + ', ' + l.st : null, p: 0, cos: new Map() }; flows.set(key, f); }
        f.p += pw; f.cos.set(l.k, (f.cos.get(l.k) || 0) + pw);
      }
    }
  }
  A = { located, directed, inward, foreign, hqp, sites, flows: [...flows.values()].sort((a, b) => b.p - a.p) };
}
const filtered = () => S.comp != null || S.sector || S.industry;
function value(m, key = S.measure) {
  const loc = A.located.get(m.c) || 0, dir = A.directed.get(m.c) || 0;
  switch (key) {
    case 'cp': return loc;
    case 'nc': return dir - loc;
    case 'cra': return loc > 0 ? dir / loc : null;
    case 'bs': return loc > 0 ? (A.inward.get(m.c) || 0) / loc : null;
    case 'fs': return loc > 0 ? (A.foreign.get(m.c) || 0) / loc : null;
    case 'es': return filtered() ? null : m.es;
    case 'ls': { const x = lsOf(m); return x ? x.lead : null; }
    case 'or': return orientOf(m);
    case 'rg': { const r = rgOf(m); return r == null ? null : r; }
  }
}
const MEAS = {
  cp: { t: 'Command points', d: 'Points located in the metro: 60% of a company\'s points at its HQ, 25% split across divisional HQs, 15% across major sites.', f: v => fmt(v) + ' pts' },
  nc: { t: 'Net control', d: 'Points directed from HQs in the metro minus points located there. Positive: runs more than it hosts.', f: v => (v > 0 ? '+' : '') + fmt(v) + ' pts' },
  cra: { t: 'Control ratio', d: 'Directed ÷ located points. Above 1: a command center; below 1: a host economy. Indicative under 1 located point.', f: v => fmt(v) + '×' },
  bs: { t: 'Branch share', d: 'Share of located points that belong to sites run from another metro.', f: pct },
  fs: { t: 'Foreign-company share', d: 'Share of located points held by foreign companies\' US operations.', f: pct },
  es: { t: 'Breadth', d: 'Effective number of GICS sectors (1 ÷ HHI of sector shares, by points; maximum 11). All industries only.', f: v => fmt(v, 2) + ' sectors' },
  ls: { t: 'Leading sector', d: 'The GICS sector with the largest share of the points located in the area. Pick a sector to see where it leads and where it comes second. All companies, whatever the filter.', f: v => esc(v) },
  rg: { t: 'Regions', d: 'Experimental regional schemes for the lower 48, built from the index.', f: v => esc(v) },
  or: { t: 'Orientation', d: 'Branch economy if half or more of located points are run from elsewhere; otherwise command center (directed ÷ located ≥ 1.10), balanced (0.90–1.10) or host economy (under 0.90). Follows the sector and industry filter. Under 1 located point: indicative.', f: v => esc(v) },
};
const CAT = {
  light: { lead: '#2a78d6', second: '#86b6ef', 'Command center': '#256abf', 'Balanced': '#b4b3ab', 'Host economy': '#d65050', 'Branch economy': '#7a1f1f' },
  dark: { lead: '#3987e5', second: '#184f95', 'Command center': '#5598e7', 'Balanced': '#a3a29a', 'Host economy': '#b83232', 'Branch economy': '#e86d62' },
};
const catCol = k => CAT[dark() ? 'dark' : 'light'][k];
const RGC = { light: ['#2a78d6', '#eda100', '#1baf7a'], dark: ['#3987e5', '#c98500', '#199e70'] };
const rgCol = sty => RGC[dark() ? 'dark' : 'light'][sty % 3];
const rgFill = g => !g ? null : g.sty < 3 ? rgCol(g.sty) : `url(#rgh${g.sty % 3})`;
const rgSwatch = g => g.sty < 3 ? rgCol(g.sty) : `repeating-linear-gradient(45deg, ${rgCol(g.sty)} 0 3px, color-mix(in srgb, ${rgCol(g.sty)} 45%, var(--surface)) 3px 5px)`;
function lsCounts() {
  const n = new Map();
  for (const m of nodes()) { const x = lsOf(m); if (x && (A.located.get(m.c) || 0) >= 1) n.set(x.lead, (n.get(x.lead) || 0) + 1); }
  return [...n].sort((a, b) => b[1] - a[1]);
}

// ---------- color ----------
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const dark = () => css('--page') && d3.hsl(css('--page')).l < 0.5;
const BLUE = ['#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#184f95', '#0d366b'];
const BLUE_D = ['#0d366b', '#184f95', '#1c5cab', '#2a78d6', '#3987e5', '#6da7ec', '#b7d3f6'];
const RED = ['#7a1f1f', '#b13232', '#d65050', '#eb8f86', '#f6cdc7'];
const RED_D = ['#f6cdc7', '#eb8f86', '#d65050', '#b13232', '#6b1d1d'];
function scale(key) {
  if (key === 'ls') {
    if (!S.lsSel) S.lsSel = (lsCounts()[0] || ['Industrials'])[0];
    return { kind: 'ls', fn: v => v };
  }
  if (key === 'or') return { kind: 'or', fn: v => v };
  if (key === 'rg') return { kind: 'rg', fn: v => v };
  const seq = dark() ? BLUE_D : BLUE, mid = css('--mid');
  const blueArm = dark() ? [mid, '#1c5cab', '#3987e5', '#9ec5f4'] : [mid, '#9ec5f4', '#3987e5', '#184f95'];
  const redArm = dark() ? ['#f0a49b', '#d65050', '#8f2a2a', mid] : ['#a32b2b', '#d65050', '#f0b2aa', mid];
  const div = t => t < 0.5 ? d3.interpolateRgbBasis(redArm)(t * 2) : d3.interpolateRgbBasis(blueArm)((t - 0.5) * 2);
  const vals = nodes().map(m => value(m, key)).filter(v => v != null && isFinite(v));
  if (key === 'cp') {
    const mx = d3.max(vals) || 1, mn = Math.max(0.01, mx / 2000);
    return { kind: 'log', domain: [mn, mx], fn: d3.scaleSequentialLog([mn, mx], d3.interpolateRgbBasis(seq)).clamp(true) };
  }
  if (key === 'nc') {
    const lim = Math.max(0.05, d3.quantile(vals.map(Math.abs).sort(d3.ascending), 0.98) || 1);
    return { kind: 'div', domain: [-lim, 0, lim], fn: d3.scaleDiverging([-lim, 0, lim], div).clamp(true) };
  }
  if (key === 'cra') {
    const s = d3.scaleDiverging([-1, 0, 1], div).clamp(true);
    return { kind: 'ratio', domain: [0.5, 1, 2], fn: v => s(Math.log2(v)) };
  }
  if (key === 'es') return { kind: 'lin', domain: [1, 9], fn: d3.scaleSequential([1, 9], d3.interpolateRgbBasis(seq)).clamp(true) };
  const hi = Math.max(0.05, d3.quantile(vals.sort(d3.ascending), 0.97) || 1);
  return { kind: 'pct', domain: [0, hi], fn: d3.scaleSequential([0, hi], d3.interpolateRgbBasis(seq)).clamp(true) };
}

// ---------- map ----------
const svg = d3.select('#map'), wrap = document.getElementById('mapwrap');
const root = svg.append('g');
const gBase = root.append('g'), gAreas = root.append('g'), gRg = root.append('g'), gFlows = root.append('g'), gBub = root.append('g'), gSites = root.append('g'), gRgLab = root.append('g');
const nation = topojson.feature(G, G.objects.nation), states = topojson.mesh(G, G.objects.states, (a, b) => a !== b);
const areaC = topojson.feature(G, G.objects.metros).features;
const areaD = [...topojson.feature(G, G.objects.divs).features, ...areaC.filter(f => !DIVIDED.has(f.id))];
const areaS = [...topojson.feature(G, G.objects.csas).features, ...areaC.filter(f => !MC.get(f.id)?.csa)];
const areaFeat = () => S.lv === 'dv' ? areaD : S.lv === 'cs' ? areaS : areaC;
const defs = svg.append('defs');
function hatchDefs() {
  defs.selectAll('*').remove();
  const p = defs.append('pattern').attr('id', 'hatchBranch').attr('patternUnits', 'userSpaceOnUse').attr('width', 5).attr('height', 5).attr('patternTransform', 'rotate(45)');
  p.append('rect').attr('width', 5).attr('height', 5).attr('fill', catCol('Branch economy'));
  p.append('line').attr('x1', 0).attr('y1', 0).attr('x2', 0).attr('y2', 5).attr('stroke', css('--surface')).attr('stroke-width', 1.6).attr('stroke-opacity', .55);
  for (let i = 0; i < 3; i++) {
    const q = defs.append('pattern').attr('id', 'rgh' + i).attr('patternUnits', 'userSpaceOnUse').attr('width', 6).attr('height', 6).attr('patternTransform', 'rotate(45)');
    q.append('rect').attr('width', 6).attr('height', 6).attr('fill', rgCol(i));
    q.append('line').attr('x1', 0).attr('y1', 0).attr('x2', 0).attr('y2', 6).attr('stroke', css('--surface')).attr('stroke-width', 2.4).attr('stroke-opacity', .7);
  }
}
// region outlines from the CSA-level geometries (shared arcs, so merge works across objects)
const RGEOM = new Map([...G.objects.csas.geometries, ...G.objects.metros.geometries.filter(g => !MC.get(g.id)?.csa)].map(g => [g.id, g]));
const rgShapes = new Map();
function rgShape(key) {
  if (rgShapes.has(key)) return rgShapes.get(key);
  const cut = CUTS.get(key) || rgCut(), by = new Map();
  for (const [n, r] of Object.entries(cut.a)) { const g = RGEOM.get(n); if (g) { if (!by.has(r)) by.set(r, []); by.get(r).push(g); } }
  const out = [...by].map(([r, gs]) => ({ r, geo: topojson.merge(G, gs) }));
  rgShapes.set(key, out); return out;
}
const proj = d3.geoAlbersUsa(), path = d3.geoPath(proj);
let W = 0, H = 0, K = 1;
function layout() {
  W = wrap.clientWidth; H = wrap.clientHeight;
  svg.attr('viewBox', [0, 0, W, H]);
  proj.fitExtent([[16, 16], [W - 16, H - (W < 700 ? 16 : 70)]], nation);
  ALLN.forEach(m => { const p = proj([m.lon, m.lat]); m.x = p ? p[0] : null; m.y = p ? p[1] : null; });
  L.forEach(l => { const p = proj([l.lon, l.lat]); l.x = p ? p[0] : null; l.y = p ? p[1] : null; });
  gBase.selectAll('*').remove();
  gBase.append('path').attr('class', 'nation').attr('d', path(nation));
  gBase.append('path').attr('class', 'states').attr('d', path(states));
  render();
}
const zoom = d3.zoom().filter((ev) => (!ev.ctrlKey || ev.type === 'wheel') && !ev.button && !(ev.type === 'touchstart' && ev.touches.length < 2 && matchMedia('(max-width: 860px)').matches)).scaleExtent([1, 24]).on('zoom', e => { root.attr('transform', e.transform); K = e.transform.k; sizeMarks(); });
svg.call(zoom).on('dblclick.zoom', null);
document.getElementById('zin').onclick = () => svg.transition().duration(250).call(zoom.scaleBy, 1.8);
document.getElementById('zout').onclick = () => svg.transition().duration(250).call(zoom.scaleBy, 1 / 1.8);
svg.on('click', e => { if (e.target === svg.node() || e.target.classList.contains('nation')) { S.metro = null; S.comp = null; update(); } });

let rScale = d3.scaleSqrt();
function sizeMarks() {
  const f = Math.pow(K, -0.75);
  gBub.selectAll('circle').attr('r', m => Math.max(1.3, rScale(Math.max(0, value(m, 'cp'))) * f));
  gSites.selectAll('circle').attr('r', l => (l.r === 'R' ? 2 : l.r === 'D' ? 3.2 : 3.8) * Math.pow(K, -0.6));
  gFlows.selectAll('circle').attr('r', 2.4 / K);
  gRgLab.selectAll('text').attr('font-size', 11.5 / K).attr('stroke-width', 3.2 / K);
}
const tip = document.getElementById('tip');
function showTip(e, html) {
  tip.innerHTML = html; tip.style.display = 'block';
  const r = wrap.getBoundingClientRect(); let x = e.clientX - r.left + 14, y = e.clientY - r.top + 14;
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  if (x + tw > r.width - 8) x = e.clientX - r.left - tw - 14;
  if (y + th > r.height - 8) y = e.clientY - r.top - th - 14;
  tip.style.left = x + 'px'; tip.style.top = y + 'px';
}
const hideTip = () => tip.style.display = 'none';
function rankOf(m) { const v = A.located.get(m.c) || 0; return nodes().filter(x => (A.located.get(x.c) || 0) > v).length + 1; }
function rgTipLine(m) {
  const c = rgCut(), n = rgNode(m), r = rgOf(m); if (r == null) return rgIsTypes() && RG.att[n] ? 'Economy type: not classified (under 0.5 point)' : 'Not in the lower-48 regionalization';
  const g = rgInfo(r), st = c.st[n], pl = c.pull[n];
  const at = rgIsTypes() ? null : RG.att[n];
  return `${esc(rgLensName(S.rgLens))}, ${S.rgK[S.rgLens]} ${rgIsTypes() ? 'types' : 'regions'}${!rgIsTypes() && S.rgMethod !== 'soft' ? ' (' + esc(RG.methods.find(x => x.id === S.rgMethod).name.toLowerCase()) + ')' : ''}: <b>${esc(g.label)}</b>` + (n !== m.c ? ` <span class="m">(via ${esc(MC.get(n)?.sn || n)})</span>` : '') +
    (at ? `<br><span class="m">Under 0.5 point: placed with ${esc(MC.get(at)?.sn || at)}, its nearest clustered area, not by its own data</span>` : '') +
    (st != null ? `<br><span class="m">Stability ${fmt(st)}${pl ? ' · also drawn to ' + esc(rgInfo(pl[0]).label) + ' ' + fmt(pl[1]) : ''}</span>` : '');
}
function metroTip(e, m) {
  const v = value(m), sc = MEAS[S.measure];
  const loc = A.located.get(m.c) || 0;
  const x = lsOf(m), ori = orientOf(m);
  const catLine = S.measure === 'ls' && x ? `Leading sector: <b>${esc(x.lead)}</b> <span class="v">${pct(x.leadSh)}</span>` + (x.second ? `<br>Second: ${esc(x.second)} <span class="v">${pct(x.secondSh)}</span>` : '')
    : S.measure === 'rg' ? rgTipLine(m)
    : S.measure === 'or' ? `Orientation: <b>${ori ? esc(ori) : 'n/a'}</b>` + (loc > 0 ? `<br><span class="m">Control ratio ${fmt((A.directed.get(m.c) || 0) / loc)}× · branch share ${pct((A.inward.get(m.c) || 0) / loc)}</span>` : '') : null;
  showTip(e, `<b>${esc(m.sn)}</b> <span class="m">${m.t}</span><br>` +
    (catLine ?? `${sc.t}: <span class="v">${v == null ? 'n/a' : sc.f(v)}</span>`) +
    (S.measure !== 'cp' ? `<br>Command points: <span class="v">${fmt(loc)}</span>` : '') +
    `<br><span class="m">Rank ${rankOf(m)} of ${nodes().length}${filtered() ? ' in filter' : ' · ' + esc(m.ct || '')}</span>` +
    (loc < 1 && ['cra', 'bs', 'fs', 'or'].includes(S.measure) ? '<br><span class="m">Under 1 point: indicative only</span>' : ''));
}

function render() {
  compute();
  gAreas.selectAll('path').data(areaFeat(), f => f.id).join('path').attr('d', path);
  const sc = scale(S.measure);
  hatchDefs();
  const colorOf = m => {
    const v = value(m);
    if (S.measure === 'ls') { const x = lsOf(m); return !x ? css('--nodata') : x.lead === S.lsSel ? catCol('lead') : x.second === S.lsSel ? catCol('second') : css('--nodata'); }
    if (S.measure === 'or') return v == null ? css('--nodata') : v === 'Branch economy' ? 'url(#hatchBranch)' : catCol(v);
    if (S.measure === 'rg') return v == null ? css('--nodata') : rgIsTypes() ? (v === rgTypeSel() ? catCol('lead') : catCol('Balanced')) : rgFill(rgInfo(v));
    return v == null || (S.measure === 'cp' && v <= 0) ? css('--nodata') : sc.fn(v);
  };
  const selSet = new Set();
  if (S.comp != null) byCo.get(S.comp).forEach(l => selSet.add(nk(l)));
  const dimOf = m => (S.comp != null && !selSet.has(m.c)) || (S.measure === 'rg' && !rgIsTypes() && S.rgSel != null && rgOf(m) !== S.rgSel) || (filtered() && !(A.located.get(m.c) > 0) && !(A.directed.get(m.c) > 0));
  const rgStab = m => { const c = rgCut(), n = rgNode(m); return c && n != null ? c.st[n] : undefined; };
  const faint = m => (S.measure === 'or' && (A.located.get(m.c) || 0) < 1) || (S.measure === 'rg' && rgStab(m) != null && rgStab(m) < 0.5);
  // areas
  gAreas.selectAll('path').attr('class', f => 'metro-area ' + (S.mode === 'areas' ? 'hit' : 'ctx') + (S.metro === f.id && S.mode === 'areas' ? ' selected' : '') + (S.mode === 'areas' && MC.get(f.id) && dimOf(MC.get(f.id)) ? ' dim' : ''))
    .attr('fill', f => S.mode === 'areas' && MC.get(f.id) ? colorOf(MC.get(f.id)) : null)
    .attr('fill-opacity', f => S.mode === 'areas' && MC.get(f.id) && faint(MC.get(f.id)) ? 0.35 : null)
    .each(function (f) {
      const m = MC.get(f.id), att = S.measure === 'rg' && S.mode === 'areas' && m && rgAtt(m), r = att ? rgOf(m) : null, g = r != null ? rgInfo(r) : null;
      if (att && g) { this.setAttribute('fill', css('--land-metro')); this.removeAttribute('fill-opacity'); this.style.stroke = rgCol(g.sty); this.style.strokeWidth = '1.6px'; }
      else { this.style.stroke = null; this.style.strokeWidth = null; }
    })
    .on('mousemove', S.mode === 'areas' ? (e, f) => MC.get(f.id) && metroTip(e, MC.get(f.id)) : null)
    .on('mouseleave', hideTip)
    .on('click', S.mode === 'areas' ? (e, f) => { e.stopPropagation(); selectMetro(f.id); } : null);
  if (S.mode === 'areas' && S.metro) gAreas.selectAll('path.selected').raise();
  // region outlines and labels
  const rgOn = S.measure === 'rg' && RG;
  const shapes = rgOn ? (rgIsTypes() ? rgShape(rgKey()).filter(d => d.r === rgTypeSel()) : rgShape(rgKey())) : [];
  gRg.selectAll('path').data(shapes, d => rgKey() + d.r).join('path').attr('class', d => 'rg-out' + (S.rgSel === d.r && !rgIsTypes() ? ' sel' : '')).attr('d', d => path(d.geo));
  let labs = [];
  if (rgOn) {
    const placed = [];
    for (const g of [...rgCut().regs].filter(g => !rgIsTypes() || g.r === rgTypeSel()).sort((a, b) => b.pts - a.pts)) {
      const p = proj([g.lon, g.lat]); if (!p) continue;
      const w = g.label.length * 6.4 + 6, h = 14, box = [p[0] - w / 2, p[1] - h / 2, p[0] + w / 2, p[1] + h / 2];
      if (placed.some(b => !(box[2] < b[0] || box[0] > b[2] || box[3] < b[1] || box[1] > b[3]))) continue;
      placed.push(box); labs.push({ g, x: p[0], y: p[1] });
    }
  }
  gRgLab.selectAll('text').data(labs, d => rgKey() + d.g.r).join('text').attr('class', d => 'rg-lab' + (S.rgSel === d.g.r ? ' sel' : ''))
    .attr('x', d => d.x).attr('y', d => d.y).attr('text-anchor', 'middle').attr('dominant-baseline', 'middle').text(d => d.g.label);
  // bubbles
  const mx = d3.max(nodes(), m => value(m, 'cp')) || 1;
  rScale = d3.scaleSqrt([0, mx], [0, Math.min(W, 1000) * 0.034]);
  const bub = S.mode === 'bubbles' ? nodes().filter(m => m.x != null && (value(m, 'cp') > 0)).sort((a, b) => value(b, 'cp') - value(a, 'cp')) : [];
  gBub.selectAll('circle').data(bub, m => m.c).join('circle')
    .attr('class', m => 'bubble' + (S.metro === m.c ? ' selected' : '') + (dimOf(m) ? ' dim' : ''))
    .attr('cx', m => m.x).attr('cy', m => m.y).attr('fill', colorOf).attr('fill-opacity', m => faint(m) ? 0.45 : null)
    .on('mousemove', metroTip).on('mouseleave', hideTip)
    .on('click', (e, m) => { e.stopPropagation(); selectMetro(m.c); });
  gBub.selectAll('circle.selected').raise();
  // flows
  let fl = [];
  if (S.flows) {
    let src = A.flows;
    if (S.metro) src = src.filter(f => f.o === S.metro || f.d === S.metro);
    fl = src.slice(0, S.metro || S.comp != null ? Math.min(src.length, 80) : S.topN);
  }
  const fmax = d3.max(fl, f => f.p) || 1;
  const wScale = d3.scaleSqrt([0, fmax], [0.5, S.metro || S.comp != null ? 5 : 4.5]);
  const pos = f => { const o = MC.get(f.o); const d = f.nm ? proj([f.lon, f.lat]) : (MC.get(f.d) && [MC.get(f.d).x, MC.get(f.d).y]); return o && o.x != null && d && d[0] != null ? [[o.x, o.y], d] : null; };
  const arcD = ([[x0, y0], [x1, y1]]) => { const dx = x1 - x0, dy = y1 - y0; const cx = (x0 + x1) / 2 + dy * 0.22, cy = (y0 + y1) / 2 - dx * 0.22; return `M${x0},${y0}Q${cx},${cy} ${x1},${y1}`; };
  const flData = fl.map(f => ({ f, xy: pos(f) })).filter(o => o.xy).reverse();
  const colF = f => S.metro && f.d === S.metro ? css('--flow-in') : css('--flow-out');
  gFlows.selectAll('path').data(flData, o => o.f.o + '>' + o.f.d).join('path').attr('class', 'flow')
    .attr('d', o => arcD(o.xy)).attr('stroke', o => colF(o.f)).attr('stroke-width', o => wScale(o.f.p))
    .on('mousemove', (e, o) => {
      const cos = [...o.f.cos].sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, p]) => `${esc(C.get(k).n)} <span class="v">${fmt(p)}</span>`).join('<br>');
      showTip(e, `<b>${esc(shortName(o.f.o))} → ${esc(o.f.label || shortName(o.f.d))}</b><br><span class="v">${fmt(o.f.p)}</span> points directed from HQs in ${esc(shortName(o.f.o))}<br><span class="m">${cos}</span>`);
    })
    .on('mouseleave', hideTip)
    .on('click', (e, o) => { e.stopPropagation(); if (o.f.cos.size === 1) selectCompany([...o.f.cos.keys()][0]); else selectMetro(S.metro === o.f.o ? (o.f.nm ? o.f.o : o.f.d) : o.f.o); });
  gFlows.selectAll('circle').data(flData, o => o.f.o + '>' + o.f.d).join('circle').attr('class', 'flow-end')
    .attr('cx', o => o.xy[1][0]).attr('cy', o => o.xy[1][1]).attr('fill', o => colF(o.f));
  // sites
  const showSites = S.sites || S.comp != null;
  const sl = showSites ? L.filter(l => l.x != null && passes(l) && (!S.metro || nk(l) === S.metro || S.comp != null)).sort((a, b) => 'RDCHF'.indexOf(a.r) - 'RDCHF'.indexOf(b.r)) : [];
  const sCol = l => l.r === 'R' ? css('--site-r') : l.r === 'D' ? css('--site-d') : css('--site-h');
  gSites.selectAll('circle').data(sl, l => l.k + l.r + l.city + l.st + l.p).join('circle').attr('class', 'site')
    .attr('cx', l => l.x).attr('cy', l => l.y).attr('fill', sCol)
    .on('mousemove', (e, l) => showTip(e, `<b>${esc(C.get(l.k).n)}</b><br>${ROLE[l.r]}${l.ty ? ' · ' + esc(TYPE[l.ty] || l.ty) : ''}<br>${esc(l.city)}, ${l.st} <span class="m">(${esc(shortName(nk(l)))})</span><br><span class="v">${fmt(l.p, 3)}</span> points${l.src ? '<br><span class="m">Source: ' + esc(l.src) + '</span>' : ''}`))
    .on('mouseleave', hideTip)
    .on('click', (e, l) => { e.stopPropagation(); selectCompany(l.k); });
  gBub.attr('opacity', showSites ? 0.55 : 1);
  sizeMarks();
  renderLegend(sc, fl.length, showSites);
  renderPanel();
}

function catLegend(sc) {
  if (sc.kind === 'ls') {
    const cnt = lsCounts();
    return `<div><div class="lt">Leading sector · ${esc(S.lsSel)}</div>
      <div class="row" style="margin-top:4px"><span class="sw"><i class="sq" style="background:${catCol('lead')}"></i>Leads</span><span class="sw"><i class="sq" style="background:${catCol('second')}"></i>Second</span><span class="sw"><i class="sq" style="background:var(--nodata)"></i>Neither</span></div></div>
      <div class="lchips" role="group" aria-label="Sector to show">${cnt.map(([s, n]) => `<button type="button" data-ls="${esc(s)}" aria-pressed="${s === S.lsSel}">${esc(s)}<span class="c">${n}</span></button>`).join('')}</div>
      <div class="small">Number: ${esc(LVN[S.lv])} with 1+ point that each sector leads.</div>`;
  }
  const n = new Map(ORI.map(o => [o, 0]));
  for (const m of nodes()) { const o = orientOf(m); if (o && (A.located.get(m.c) || 0) >= 1) n.set(o, n.get(o) + 1); }
  return `<div><div class="lt">Orientation${filtered() ? ' · filtered' : ''}</div>
    <div class="row" style="margin-top:4px">${ORI.map(o => `<span class="sw"><i class="sq" style="background:${o === 'Branch economy' ? `repeating-linear-gradient(45deg, ${catCol(o)} 0 3px, color-mix(in srgb, ${catCol(o)} 55%, var(--surface)) 3px 4.5px)` : catCol(o)}"></i>${o} <span class="small">${n.get(o)}</span></span>`).join('')}</div></div>
    <div class="small">Counts: ${esc(LVN[S.lv])} with 1+ located point. Faded: under 1 located point, indicative only (most are plant or office towns run from elsewhere).</div>`;
}
let rgSliding = false;
function renderLegend(sc, nflows, showSites) {
  const lg = document.getElementById('legend'), m = MEAS[S.measure];
  if (sc.kind === 'rg') {
    const c = rgCut();
    if (rgSliding && document.getElementById('rgSlider')) {
      document.getElementById('rgKLab').textContent = rgKAct();
      lg.querySelectorAll('[data-rgk]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.rgk === rgKAct()));
      return;
    }
    const L0 = RG.lenses.find(l => l.id === S.rgLens), ty = rgIsTypes();
    const note = ty ? `Highlighted: the type picked in the panel (largest by default); other classified metros grey; metros under 0.5 point are not classified. Types are not regions: members can be anywhere.${' Paler: in this type in under half of 200 bootstrap resamples.'}`
      : `Levels are where the merge sequence breaks. Colours only separate neighbours; names identify regions.${S.rgMethod === 'louvain' ? '' : ' Paler: in this region in under half of 200 bootstrap resamples.'} Outlined only: ${Object.keys(RG.att).length} small areas (${fmt(RG.built.attached_points, 1)} points) placed with their nearest clustered neighbour, not by their own data.`;
    lg.innerHTML = `<div><div class="lt">${ty ? 'Economy types' : 'Regions · ' + esc(L0.name)}</div>
      <div class="lchips" role="group" aria-label="Lens" style="margin-top:4px">${RG.lenses.map(l => `<button type="button" data-rgl="${l.id}" aria-pressed="${l.id === S.rgLens}">${esc(l.name)}</button>`).join('')}</div>
      ${L0.methods ? `<div class="lchips" role="group" aria-label="Method" style="margin-top:4px">${RG.methods.map(x => `<button type="button" data-rgm="${x.id}" aria-pressed="${x.id === S.rgMethod}">${esc(x.name)}</button>`).join('')}</div>` : ''}
      <div class="rgslide" style="margin-top:6px"><label for="rgSlider"><b id="rgKLab">${rgKAct()}</b> ${ty ? 'types' : 'regions'}${rgKAct() !== S.rgK[S.rgLens] ? ` <span class="small">(nearest available to ${S.rgK[S.rgLens]})</span>` : ''}</label>
        <input type="range" id="rgSlider" min="${rgVar().ks[0]}" max="${rgVar().ks[rgVar().ks.length - 1]}" step="1" value="${S.rgK[S.rgLens]}" aria-label="Number of ${ty ? 'types' : 'regions'}">
        <div class="lchips" role="group" aria-label="Levels where the merge sequence breaks"><span class="small" style="align-self:center">Breaks:</span>${rgVar().chosen.map(k => `<button type="button" data-rgk="${k}" aria-pressed="${k === rgKAct()}">${k}</button>`).join('')}</div>${!ty && rgVar().kswitch && rgKAct() > rgVar().kswitch ? `<div class="small" style="margin-top:4px">Fine level: above ${rgVar().kswitch} regions the size floor is 0.3% of points instead of 1%, so small regions remain. These levels do not nest inside the ones at ${rgVar().kswitch} or fewer.</div>` : ''}</div>
      ${ty ? `<div class="row" style="margin-top:6px"><span class="sw"><i class="sq" style="background:${catCol('lead')}"></i>${esc(rgInfo(rgTypeSel()).label)}</span><span class="sw"><i class="sq" style="background:${catCol('Balanced')}"></i>Other types</span><span class="sw"><i class="sq" style="background:var(--nodata)"></i>Not classified</span></div>` : ''}</div>
      <div class="small">${esc(L0.desc)} ${note}</div>` + legendExtras(nflows, showSites);
    lg.querySelectorAll('[data-rgl]').forEach(b => b.onclick = () => { S.rgLens = b.dataset.rgl; S.rgSel = null; render(); });
    lg.querySelectorAll('[data-rgm]').forEach(b => b.onclick = () => { S.rgMethod = b.dataset.rgm; S.rgSel = null; render(); });
    lg.querySelectorAll('[data-rgk]').forEach(b => b.onclick = () => { S.rgK[S.rgLens] = +b.dataset.rgk; S.rgSel = null; render(); });
    const sl = document.getElementById('rgSlider');
    sl.oninput = () => { S.rgK[S.rgLens] = +sl.value; S.rgSel = null; rgSliding = true; render(); };
    sl.onchange = () => { rgSliding = false; render(); };
    return;
  }
  if (sc.kind === 'ls' || sc.kind === 'or') {
    lg.innerHTML = catLegend(sc) + legendExtras(nflows, showSites);
    lg.querySelectorAll('[data-ls]').forEach(b => b.onclick = () => { S.lsSel = b.dataset.ls; render(); });
    return;
  }
  const w = 220, ticks = [];
  let stops = d3.range(0, 1.0001, 0.05);
  let colorAt, tickVals;
  if (sc.kind === 'log') { const s = d3.scaleLog(sc.domain, [0, 1]); colorAt = t => sc.fn(s.invert(t)); tickVals = [0.1, 1, 10, 100].filter(v => s(v) > 0.12 && s(v) < 0.88); ticks.push([0, '<' + fmt(sc.domain[0], sc.domain[0] < 0.1 ? 2 : 1)]); tickVals.forEach(v => ticks.push([s(v), v >= 1 ? fmt(v, 0) : fmt(v, 1)])); ticks.push([1, fmt(sc.domain[1], 0)]); }
  else if (sc.kind === 'div') { const s = d3.scaleLinear([sc.domain[0], sc.domain[2]], [0, 1]); colorAt = t => sc.fn(s.invert(t)); [sc.domain[0], 0, sc.domain[2]].forEach(v => ticks.push([s(v), (v > 0 ? '+' : '') + fmt(v, 1)])); }
  else if (sc.kind === 'ratio') { colorAt = t => sc.fn(Math.pow(2, t * 2 - 1)); [[0, '0.5×'], [0.5, '1×'], [1, '2×']].forEach(t => ticks.push(t)); }
  else if (sc.kind === 'lin') { const s = d3.scaleLinear(sc.domain, [0, 1]); colorAt = t => sc.fn(s.invert(t)); [1, 3, 5, 7, 9].forEach(v => ticks.push([s(v), String(v)])); }
  else { const s = d3.scaleLinear(sc.domain, [0, 1]); colorAt = t => sc.fn(s.invert(t)); [0, sc.domain[1] / 2, sc.domain[1]].forEach(v => ticks.push([s(v), pct(v)])); }
  const id = 'lg' + Math.random().toString(36).slice(2, 7);
  const grad = stops.map(t => `<stop offset="${t * 100}%" stop-color="${colorAt(t)}"/>`).join('');
  const tk = ticks.map(([t, s]) => `<line x1="${t * w}" x2="${t * w}" y1="10" y2="14" stroke="var(--axis)"/><text x="${t * w}" y="26" text-anchor="${t < 0.02 ? 'start' : t > 0.98 ? 'end' : 'middle'}" font-size="11" fill="var(--ink-2)">${s}</text>`).join('');
  const ends = sc.kind === 'div' || sc.kind === 'ratio' ? `<div class="row small"><span>◀ hosts more than it runs</span><span style="margin-left:auto">runs more than it hosts ▶</span></div>` : '';
  const bubKey = S.mode === 'bubbles' ? (() => {
    const f = Math.pow(K, -0.75), dmax = rScale.domain()[1]; let vals = [1, 10, 50].filter(v => v <= dmax); if (!vals.length) vals = [+dmax.toPrecision(1)];
    const big = rScale(vals[vals.length - 1] || 1) * f;
    let x = 0; const cs = vals.map(v => { const r = Math.max(1.3, rScale(v) * f); x += r + 2; const s = `<circle cx="${x}" cy="${2 * big + 1 - r}" r="${r}" fill="none" stroke="var(--ink-2)"/><text x="${x}" y="${2 * big + 14}" text-anchor="middle" font-size="11" fill="var(--ink-2)">${v}</text>`; x += r + 12; return s; }).join('');
    return `<div class="row"><svg width="${x}" height="${2 * big + 18}">${cs}</svg><span>Bubble area: Command points${filtered() ? ' in the current filter' : ''}</span></div>`;
  })() : '';
  const flowKey = nflows ? `<div class="row"><span class="sw"><i class="ln" style="background:var(--flow-out)"></i>${S.metro ? 'Directed from ' + esc(shortName(S.metro)) : 'Control flow: HQ metro → site metro'}</span>${S.metro ? `<span class="sw"><i class="ln" style="background:var(--flow-in)"></i>Directed into it</span>` : ''}<span class="small">Arcs bend clockwise; dot marks the site end. Width: points.</span></div>` : '';
  const siteKey = showSites ? `<div class="row"><span class="sw"><i style="background:var(--site-h)"></i>HQ</span><span class="sw"><i style="background:var(--site-d)"></i>Divisional HQ</span><span class="sw"><i style="background:var(--site-r)"></i>Regional / major site</span></div>` : '';
  lg.innerHTML = `<div><div class="lt">${m.t}${filtered() && S.measure !== 'es' ? ' · filtered' : ''}</div>
    <svg width="${w}" height="30" aria-hidden="true"><defs><linearGradient id="${id}">${grad}</linearGradient></defs><rect width="${w}" height="10" rx="2" fill="url(#${id})"/>${tk}</svg></div>${ends}${legendExtras(nflows, showSites)}`;
}
function legendExtras(nflows, showSites) {
  const bubKey = S.mode === 'bubbles' ? (() => {
    const f = Math.pow(K, -0.75), dmax = rScale.domain()[1]; let vals = [1, 10, 50].filter(v => v <= dmax); if (!vals.length) vals = [+dmax.toPrecision(1)];
    const big = rScale(vals[vals.length - 1] || 1) * f;
    let x = 0; const cs = vals.map(v => { const r = Math.max(1.3, rScale(v) * f); x += r + 2; const s = `<circle cx="${x}" cy="${2 * big + 1 - r}" r="${r}" fill="none" stroke="var(--ink-2)"/><text x="${x}" y="${2 * big + 14}" text-anchor="middle" font-size="11" fill="var(--ink-2)">${v}</text>`; x += r + 12; return s; }).join('');
    return `<div class="row"><svg width="${x}" height="${2 * big + 18}">${cs}</svg><span>Bubble area: Command points${filtered() ? ' in the current filter' : ''}</span></div>`;
  })() : '';
  const flowKey = nflows ? `<div class="row"><span class="sw"><i class="ln" style="background:var(--flow-out)"></i>${S.metro ? 'Directed from ' + esc(shortName(S.metro)) : 'Control flow: HQ metro → site metro'}</span>${S.metro ? `<span class="sw"><i class="ln" style="background:var(--flow-in)"></i>Directed into it</span>` : ''}<span class="small">Arcs bend clockwise; dot marks the site end. Width: points.</span></div>` : '';
  const siteKey = showSites ? `<div class="row"><span class="sw"><i style="background:var(--site-h)"></i>HQ</span><span class="sw"><i style="background:var(--site-d)"></i>Divisional HQ</span><span class="sw"><i style="background:var(--site-r)"></i>Regional / major site</span></div>` : '';
  return bubKey + flowKey + siteKey;
}

// ---------- panel ----------
const panel = document.getElementById('panel');
function filterLabel() {
  if (S.comp != null) return '';
  const parts = [S.industry || S.sector].filter(Boolean);
  return parts.length ? `<div class="filterflag on">Showing <b>${esc(parts[0])}</b> only. Figures marked “in filter” count only those companies.</div>` : '';
}
function sectorBars(rows) {
  const mx = d3.max(rows, r => r[1]) || 1;
  return `<table class="l">${rows.map(([n, v]) => `<tr><td class="barcell">${esc(n)}<span class="bar" style="width:${(v / mx * 100).toFixed(1)}%"></span></td><td class="n">${fmt(v)}</td></tr>`).join('')}</table>`;
}
function renderPanel() {
  if (S.comp != null) return companyPanel(S.comp);
  if (S.metro) return metroPanel(MC.get(S.metro));
  nationalPanel();
}
function classTable() {
  const rows = nodes().filter(m => (A.located.get(m.c) || 0) >= 1);
  const lbl = m => `<button class="lnk" data-m="${m.c}">${esc(m.sn)}</button>`;
  if (S.measure === 'ls') {
    const g = d3.group(rows, m => lsOf(m)?.lead);
    const order = [...g].sort((a, b) => b[1].length - a[1].length);
    return `<h3>${esc(LVN[S.lv][0].toUpperCase() + LVN[S.lv].slice(1))} by leading sector (1+ point)</h3>
      <table class="l">${order.map(([s, ms]) => `<tr><td><button class="lnk" data-ls="${esc(s)}"${s === S.lsSel ? ' style="font-weight:600"' : ''}>${esc(s)}</button><div class="small">${ms.sort((a, b) => (A.located.get(b.c) || 0) - (A.located.get(a.c) || 0)).slice(0, 4).map(lbl).join(', ')}</div></td><td class="n">${ms.length}</td></tr>`).join('')}</table>`;
  }
  const g = d3.group(rows, m => orientOf(m));
  return `<h3>${esc(LVN[S.lv][0].toUpperCase() + LVN[S.lv].slice(1))} by orientation (1+ point${filtered() ? ', in filter' : ''})</h3>
    <table class="l">${ORI.filter(o => g.has(o)).map(o => { const ms = g.get(o).sort((a, b) => (A.located.get(b.c) || 0) - (A.located.get(a.c) || 0)); return `<tr><td><span class="sw"><i class="sq" style="background:${catCol(o)}"></i><b>${o}</b></span><div class="small">${ms.slice(0, 5).map(lbl).join(', ')}</div></td><td class="n">${ms.length}</td></tr>`; }).join('')}</table>`;
}
function nationalPanel() {
  if (S.measure === 'rg' && RG) return regionsPanel();
  const sc = MEAS[S.measure];
  const cat = S.measure === 'ls' || S.measure === 'or';
  const rows = cat ? [] : nodes().map(m => [m, value(m)]).filter(r => r[1] != null && (S.measure === 'cp' || (A.located.get(r[0].c) || 0) >= 1))
    .sort((a, b) => b[1] - a[1]).slice(0, 15);
  const tot = d3.sum([...A.located.values()]);
  const flowTot = d3.sum(A.flows, f => f.p);
  panel.innerHTML = `<h2>${filtered() ? esc(S.industry || S.sector) : 'National view'}</h2>
    <div class="full">${filtered() ? 'Companies in this ' + (S.industry ? 'industry' : 'sector') : 'All ' + C.size.toLocaleString() + ' companies'}: ${fmt(tot, 1)} of 1,000 points; ${fmt(flowTot, 1)} points sit in a different metro from the HQ that directs them.</div>
    ${filterLabel()}
    ${cat ? classTable() : `<h3>Top ${esc(LVN[S.lv])} by ${esc(sc.t.toLowerCase())}${S.measure === 'cp' ? '' : ' (1+ point located)'}</h3>
    <table class="l">${rows.map(([m, v], i) => `<tr><td class="s">${i + 1}</td><td><button class="lnk" data-m="${m.c}">${esc(m.sn)}</button>${m.t === 'Division' ? ' <span class="small">division</span>' : ''}</td><td class="n">${sc.f(v)}</td></tr>`).join('')}</table>`}
    <h3>Largest control flows</h3>
    <table class="l">${A.flows.slice(0, 8).map(f => `<tr><td><button class="lnk" data-m="${f.o}">${esc(shortName(f.o))}</button> → ${f.nm ? esc(f.label) : `<button class="lnk" data-m="${f.d}">${esc(shortName(f.d))}</button>`}<div class="small">${esc([...f.cos].sort((a, b) => b[1] - a[1]).slice(0, 2).map(([k]) => C.get(k).n).join(', '))}</div></td><td class="n">${fmt(f.p)}</td></tr>`).join('')}</table>
    <h3>How to read it</h3>
    <div class="note">Each company gets points in proportion to √(US revenue), 1,000 in total. 60% sit at its headquarters, 25% are split across divisional HQs and 15% across regional offices and major sites (plants, distribution centers, operations centers). When a company has no sites in a tier, that share stays at HQ. Control flows trace site points back to the metro whose HQ directs them; a foreign company is directed from its US headquarters.</div>
    <div class="note">Click a metro or a flow for detail; search for any company to see its footprint. Metro boundaries follow the 2023 OMB delineations; counties without sites in the data are assigned from the 2020 delineation, so a few outer counties may differ. The Divisions level splits the 11 largest metros into their 37 metropolitan divisions; flows between divisions of one metro then show as control flows, and site-less counties are drawn in the nearest division. The CSAs level merges metros into their 2023 Combined Statistical Areas (176 hold points); metros outside any CSA stay as they are, and flows between metros of one CSA become internal.</div>
    <div class="note">Leading sector is the sector with the most points located in an area, from all companies. Orientation classes an area by how much of what is located there is run from elsewhere (branch share) and by directed ÷ located points; it follows the sector filter, so it can show, for example, where health care is directed from.</div>
    <div class="note">Sources: company 10-K filings, company websites and press releases, SEC XBRL and annual reports for foreign companies' US revenue. 604 companies (192 points) use estimated revenue; 577 sites were re-verified on the web in Nov 2026; 75 remain known but not re-verified. Index v19.2 (atlas units), 1 Dec 2026.</div>`;
}
function regionsPanel() {
  const c = rgCut(), L0 = RG.lenses.find(l => l.id === S.rgLens), k = rgKAct(), ty = rgIsTypes();
  const regs = [...c.regs].sort((a, b) => b.pts - a.pts), sel = ty ? rgTypeSel() : S.rgSel;
  const lnkN = name => { const m = CN.find(x => x.sn === name || x.sn === name + ' CSA'); return m ? `<button class="lnk" data-m="${m.c}">${esc(name)}</button>` : esc(name); };
  const sw = g => ty ? (g.r === sel ? catCol('lead') : catCol('Balanced')) : rgSwatch(g);
  const mname = RG.methods.find(x => x.id === S.rgMethod).name;
  const negative = S.rgLens === 'control' ? `<div class="filterflag on">Largely a negative result. Whatever the method, these regions keep only 12–31% of the control exercised between metros inside them, 1.2–1.7 times what a location-only grouping keeps: corporate control is mostly national. Read the footprint lens for regions.</div>` : '';
  const methTable = c.meth ? `<h3>Same network, three methods</h3>
    <table class="l"><tr><td class="s">Agreement with soft contiguity (ARI)</td><td class="n s">Points</td><td class="n s">Equal</td><td class="n s">In pieces</td></tr>${c.meth.all.map(([mn, ap, ae, pc]) => `<tr><td${mn === c.meth.current ? ' style="font-weight:600"' : ''}>${esc(mn)}</td><td class="n">${ap == null ? '' : fmt(ap)}</td><td class="n">${ae == null ? '' : fmt(ae)}</td><td class="n">${pc == null ? '' : pc}</td></tr>`).join('')}</table>
    <div class="small">Hard contiguity bars merges between areas that are not neighbours. Louvain is a different algorithm: it maximizes modularity, moving each unit only into a neighbouring community, with its resolution set to give the same number of regions. “In pieces”: regions that are not one contiguous block.</div>` : '';
  panel.innerHTML = `<h2>${ty ? 'Economy types' : 'Regions: ' + esc(L0.name)}</h2>
    <div class="full">${k} ${ty ? 'types among the 115 metros with 0.5+ point' : 'regions of the lower 48'} · ${esc(L0.desc)}</div>
    <div class="chips"><span class="chip k">Experimental</span>${ty ? '<span class="chip">No contiguity</span><span class="chip">Shares pulled toward the national mix (1 point)</span>' : `<span class="chip">${esc(mname)}</span>`}<span class="chip">${c.chosen.includes(k) ? `${k} is a break in the merge sequence` : `Breaks at ${c.chosen.join(', ')}`}</span></div>
    ${negative}
    <h3>${ty ? 'Types' : 'Regions'} (${k})</h3>
    <table class="l">${regs.map(g => `<tr><td><button class="lnk" data-rg="${g.r}"${sel === g.r ? ' style="font-weight:700"' : ''}><span class="rgsw" style="background:${sw(g)}"></span>${esc(g.label)}</button>
      <div class="small">${g.n} areas · ${esc(g.spec === g.lead ? g.lead : g.lead + '; most specialized ' + g.spec)}${g.stab != null ? ' · stability ' + fmt(g.stab) : ''}</div>
      <div class="small">${g.top.slice(0, ty ? 4 : 3).map(lnkN).join(', ')}</div></td><td class="n">${fmt(g.pts, 1)}<div class="small">${pct(g.sh)}</div></td></tr>`).join('')}</table>
    ${methTable}
    ${c.lift && c.lift.length ? `<h3>Against geography alone</h3>
    <table class="l"><tr><td class="s">Same number of groups</td><td class="n s">This lens</td><td class="n s">Location only</td></tr>${c.lift.map(([lab, a, g, own]) => `<tr><td>${esc(lab)}${own ? ' <span class="small">(its objective)</span>' : ''}</td><td class="n">${fmt(a, 3)}</td><td class="n">${fmt(g, 3)}</td></tr>`).join('')}</table>
    <div class="small">“Location only” groups the same areas by their coordinates, with the same weights, contiguity penalty and size floor, and no company data.</div>` : ''}
    ${c.bench.length ? `<h3>Agreement with official regions</h3>
    <table class="l"><tr><td class="s">Adjusted Rand index</td><td class="n s">This lens</td><td class="n s">Location only</td></tr>${c.bench.map(([b, n, a, ae, g, ge]) => `<tr><td>${esc(b)} <span class="small">(${n})</span><div class="small">equal weights: ${fmt(ae)} vs ${fmt(ge)}</div></td><td class="n">${fmt(a)}</td><td class="n">${fmt(g)}</td></tr>`).join('')}</table>
    <div class="small">1 = identical, 0 = no better than chance; weighted by points unless noted (New York alone is about 40% of that weight). Megaregions are compared only on the areas they cover. Grouping areas by location alone matches the official regions about as well, so this agreement is not evidence for the lens.</div>` : ''}
    <h3>How it works</h3>
    ${ty ? `<div class="note">The 115 metros with 0.5+ point are grouped by the square roots of their GICS sector shares (Ward clustering, √points weights). Each metro's shares are first pulled toward the national mix with the weight of 1 point, so a metro with one or two companies cannot form a type of its own. Labels name the sector with the highest location quotient (1.5+, otherwise “broad mix”) and the largest member.</div>`
      : `<div class="note">Nodes are the 175 CSAs holding points plus metros outside any CSA (412 in the lower 48). The 115 nodes with 0.5+ point are clustered; the other ${Object.keys(RG.att).length} (${fmt(RG.built.attached_points, 1)} points) join the nearest of them along the adjacency graph and are drawn outline-only. The agglomerative methods merge the pair with the most interaction relative to expectation; with soft contiguity a merge between areas that are not neighbours (touching counties, or close with nothing between) has its score halved, with hard contiguity it is barred. Regions under 1% of points are absorbed first.</div>`}
    <div class="note">Stability: how often a metro lands with the rest of its ${ty ? 'type' : 'region'} when the 3,071 companies are resampled 200 times (not computed for Louvain). Metros outside the lower 48 are not included. Full tables: Regions, Region Summary, Region Methods, Region Benchmarks, Region Lift and Region Sensitivity tabs of the Analysis Sheet (v19).</div>`;
}
function topList(map, n) { return [...map].sort((a, b) => b[1] - a[1]).slice(0, n); }
function metroPanel(m) {
  const loc = A.located.get(m.c) || 0, dir = A.directed.get(m.c) || 0;
  const cos = new Map(), roles = new Map(), secs = new Map();
  for (const l of L) if (nk(l) === m.c && passes(l)) {
    cos.set(l.k, (cos.get(l.k) || 0) + l.p);
    if (!roles.has(l.k)) roles.set(l.k, new Set()); roles.get(l.k).add(l.r);
    const s = C.get(l.k).s; secs.set(s, (secs.get(s) || 0) + l.p);
  }
  const outF = new Map(), inF = new Map();
  for (const f of A.flows) {
    if (f.o === m.c) { const k = f.nm ? 'NONMETRO' : f.d; outF.set(k, (outF.get(k) || 0) + f.p); }
    if (f.d === m.c) inF.set(f.o, (inF.get(f.o) || 0) + f.p);
  }
  const rk = rankOf(m);
  const fl = filtered() ? ' <span class="small">in filter</span>' : '';
  const roleTxt = s => [...s].map(r => ({ H: 'HQ', C: 'Co-HQ', F: 'US HQ', D: 'Div. HQ', R: 'Site' }[r])).join(', ');
  const nSites = A.sites.get(m.c) || 0;
  panel.innerHTML = `<div class="back"><button class="lnk" id="toNat">← National view</button></div>
    <h2>${esc(m.sn)}</h2><div class="full">${esc(m.n)}</div>
    <div class="chips">${orientOf(m) ? `<span class="chip k">${esc(orientOf(m))}${filtered() ? ' in filter' : ''}</span>` : ''}<span class="chip">${m.t}</span>${lsOf(m) ? `<span class="chip">Leading sector: ${esc(lsOf(m).lead)} ${pct(lsOf(m).leadSh)}</span>` : ''}</div>
    ${m.t === 'CSA' ? `<div class="note">Combines ${m.k.length} ${m.k.length === 1 ? 'area' : 'areas'}: ${m.k.map(k => `<button class="lnk" data-m="${k}">${esc(MC.get(k).sn)}</button>`).join(', ')}.</div>` : ''}
    ${m.csa && S.lv !== 'cs' && MC.get(m.csa) ? `<div class="note">Part of the <button class="lnk" data-m="${m.csa}">${esc(MC.get(m.csa).sn)}</button>.</div>` : ''}
    ${m.p ? `<div class="note">One of ${kidsOf(m.p).length} divisions of the <button class="lnk" data-m="${m.p}">${esc(MC.get(m.p).sn)} metro area</button>.</div>` : ''}
    ${S.lv === 'cb' && DIVIDED.has(m.c) ? `<div class="note">Divisions: ${kidsOf(m.c).map(d => `<button class="lnk" data-m="${d.c}">${esc(d.n.split(',')[0].replace(/-/g, '–'))}</button>`).join(', ')}.</div>` : ''}
    ${filterLabel()}
    <div class="hero"><span class="num">${fmt(loc)}</span><span class="u">Command points${fl}<br>rank ${rk} of ${nodes().length} ${esc(LVN[S.lv])}${filtered() ? '' : ' · ' + pct(loc / 1000) + ' of the index'}</span></div>
    <div class="grid">
      <div><div class="k">Points at HQs here${fl}</div><div class="v">${fmt(A.hqp.get(m.c) || 0)}</div></div>
      <div><div class="k">Secondary-site rows${fl}</div><div class="v">${nSites.toLocaleString()}</div></div>
      <div><div class="k">Points directed from here${fl}</div><div class="v">${fmt(dir)}</div></div>
      <div><div class="k">Net control${fl}</div><div class="v">${(dir - loc > 0 ? '+' : '') + fmt(dir - loc)}</div></div>
      <div><div class="k">Control ratio${fl}</div><div class="v">${loc > 0 ? fmt(dir / loc) + '×' : '–'}</div></div>
      <div><div class="k">Branch share${fl}</div><div class="v">${loc > 0 ? pct((A.inward.get(m.c) || 0) / loc) : '–'}</div></div>
      <div><div class="k">Foreign-company share${fl}</div><div class="v">${loc > 0 ? pct((A.foreign.get(m.c) || 0) / loc) : '–'}</div></div>
      <div><div class="k">Effective sectors</div><div class="v">${m.es ? fmt(m.es) : '–'}</div></div>
    </div>
    ${loc < 1 ? '<div class="note">Under 1 located point: ratios and shares are indicative only.</div>' : ''}
    ${S.measure === 'rg' && RG && rgNode(m) in rgCut().a ? `<h3>Regions</h3><table class="l">${RG.lenses.map(l => { const vid = rgVarId(l.id), k = rgKFor(vid, S.rgK[l.id]), cut = buildCut(vid, k), n = rgNode(m), g = rgInfo(cut.a[n], cut), st = cut.st[n]; return `<tr><td>${esc(l.name)} <span class="small">${k}${l.methods ? ', ' + esc(RG.methods.find(x => x.id === S.rgMethod).name.split(' (')[0].toLowerCase()) : ''}</span></td><td>${g ? esc(g.label) : 'not classified'}${st != null ? `<div class="small">stability ${fmt(st)}${cut.pull[n] ? ' · also ' + esc(rgInfo(cut.pull[n][0], cut).label) + ' ' + fmt(cut.pull[n][1]) : ''}</div>` : ''}</td></tr>`; }).join('')}</table>` : ''}
    ${secs.size > 1 ? `<h3>Points by sector</h3>${sectorBars(topList(secs, 11))}` : ''}
    <h3>Largest companies here (${cos.size})</h3>
    <table class="l">${topList(cos, 14).map(([k, p]) => `<tr><td><button class="lnk" data-c="${k}">${esc(C.get(k).n)}</button><div class="small">${roleTxt(roles.get(k))}</div></td><td class="n">${fmt(p)}</td></tr>`).join('')}</table>
    ${outF.size ? `<h3>Directs points into</h3><table class="l">${topList(outF, 8).map(([k, p]) => `<tr><td>${k === 'NONMETRO' ? 'Outside metro areas' : `<button class="lnk" data-m="${k}">${esc(shortName(k))}</button>`}</td><td class="n">${fmt(p)}</td></tr>`).join('')}</table><div class="small">${outF.size} destinations</div>` : ''}
    ${inF.size ? `<h3>Directed from</h3><table class="l">${topList(inF, 8).map(([k, p]) => `<tr><td><button class="lnk" data-m="${k}">${esc(shortName(k))}</button></td><td class="n">${fmt(p)}</td></tr>`).join('')}</table><div class="small">${inF.size} controlling metros</div>` : ''}`;
  document.getElementById('toNat').onclick = () => { S.metro = null; update(); };
}
function companyPanel(k) {
  const c = C.get(k), ls = byCo.get(k).slice().sort((a, b) => 'HCFDR'.indexOf(a.r) - 'HCFDR'.indexOf(b.r) || b.p - a.p);
  const grp = d3.group(ls, l => l.r);
  const ext = d3.sum(ls.filter(l => !hqOf(c)[nk(l)]), l => l.p);
  const rev = c.rev >= 1000 ? '$' + fmt(c.rev / 1000, 1) + 'bn' : '$' + fmt(c.rev, 0) + 'm';
  const origin = c.o === 'Fortune 1000' ? 'Fortune 1000' : c.o.startsWith('US ') ? c.o.replace('US ', 'US ') + ' (added)' : 'Foreign: ' + c.o;
  panel.innerHTML = `<div class="back"><button class="lnk" id="toNat">← ${S.metro ? esc(shortName(S.metro)) : 'National view'}</button></div>
    <h2>${esc(c.n)}</h2><div class="full">${esc(c.s)} · ${esc(c.i)}</div>
    <div class="chips"><span class="chip">${esc(origin)}</span>${c.est ? '<span class="chip est">Revenue estimated</span>' : ''}</div>
    <div class="hero"><span class="num">${fmt(c.p)}</span><span class="u">points · rank ${CR.get(k)} of ${C.size}<br>${isForeign.get(k) ? 'US revenue' : 'Revenue'} ${rev}</span></div>
    <div class="note">${fmt(ext)} points (${pct(ext / c.p)}) sit outside its HQ metro, across ${new Set(ls.map(nk)).size} ${esc(LVN[S.lv])}.</div>
    ${[...grp].map(([r, rows]) => `<h3>${ROLE[r]}${rows.length > 1 ? 's' : ''} (${rows.length})</h3><table class="l">${rows.slice(0, 60).map(l => `<tr><td>${esc(l.city)}, ${l.st}<div class="small">${l.cb === 'NONMETRO' ? 'Outside metro areas' : `<button class="lnk" data-m="${nk(l)}">${esc(shortName(nk(l)))}</button>`}${l.ty ? ' · ' + esc(TYPE[l.ty] || l.ty) : ''}${l.src ? ' · ' + (l.url ? `<a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.src)}</a>` : esc(l.src)) : ''}</div></td><td class="n">${fmt(l.p, 3)}</td></tr>`).join('')}</table>${rows.length > 60 ? `<div class="small">and ${rows.length - 60} more</div>` : ''}`).join('')}`;
  document.getElementById('toNat').onclick = () => { S.comp = null; update(); };
}
panel.addEventListener('click', e => {
  const ls = e.target.closest('[data-ls]'); if (ls) { S.lsSel = ls.dataset.ls; render(); return; }
  const rg = e.target.closest('[data-rg]'); if (rg) { const r = +rg.dataset.rg; S.rgSel = S.rgSel === r ? null : r; render(); if (S.rgSel != null && !rgIsTypes()) focusRegion(r); return; }
  const b = e.target.closest('[data-m],[data-c]'); if (!b) return;
  if (b.dataset.m) selectMetro(b.dataset.m); else selectCompany(+b.dataset.c);
});

// ---------- state & routing ----------
function setLv(v) { S.lv = v; document.querySelectorAll('#lv button').forEach(x => x.setAttribute('aria-pressed', x.dataset.v === v)); }
function levelFor(cb) {
  const m = MC.get(cb); if (!m) return;
  if (m.t === 'CSA') { if (S.lv !== 'cs') setLv('cs'); }
  else if (m.t === 'Division') { if (S.lv !== 'dv') setLv('dv'); }
  else if ((S.lv === 'cs' && m.csa) || (S.lv === 'dv' && DIVIDED.has(cb))) setLv('cb');
}
function mapTo(code, lv) {
  let m = MC.get(code); if (!m) return null;
  if (m.t === 'CSA') { if (lv === 'cs') return code; m = MC.get(m.k[0]); }
  if (m.t === 'Division') { if (lv === 'dv') return m.c; m = MC.get(m.p); }
  if (lv === 'cs') return m.csa || m.c;
  if (lv === 'dv' && DIVIDED.has(m.c)) return kidsOf(m.c)[0].c;
  return m.c;
}
function selectMetro(cb, zoomTo = true) { levelFor(cb); S.metro = cb; S.comp = null; update(); if (zoomTo) focusMetro(cb); }
function selectCompany(k) { S.comp = k; update(); focusCompany(k); }
function focusMetro(cb) {
  const m = MC.get(cb); if (!m || m.x == null) return;
  const k = Math.max(K, 2.2);
  svg.transition().duration(500).call(zoom.transform, d3.zoomIdentity.translate(W / 2 - m.x * k, H / 2 - m.y * k).scale(k));
}
function focusRegion(r) {
  const sh = rgShape(rgKey()).find(d => d.r === r); if (!sh) return;
  const [[x0, y0], [x1, y1]] = path.bounds(sh.geo);
  const s = Math.min(8, 0.85 / Math.max((x1 - x0) / W, (y1 - y0) / H, 0.05));
  svg.transition().duration(500).call(zoom.transform, d3.zoomIdentity.translate(W / 2 - (x0 + x1) / 2 * s, H / 2 - (y0 + y1) / 2 * s).scale(Math.max(1, s)));
}
function focusCompany(k) {
  const pts = byCo.get(k).filter(l => l.x != null);
  if (!pts.length) return;
  const [x0, x1] = d3.extent(pts, l => l.x), [y0, y1] = d3.extent(pts, l => l.y);
  const s = Math.min(8, 0.8 / Math.max((x1 - x0) / W, (y1 - y0) / H, 0.05));
  svg.transition().duration(500).call(zoom.transform, d3.zoomIdentity.translate(W / 2 - (x0 + x1) / 2 * s, H / 2 - (y0 + y1) / 2 * s).scale(Math.max(1, s)));
}
function writeHash() {
  // 'cpi-' prefix: a bare 'metro-<code>' hash belongs to the Metro Viewer (js/atlas.js router)
  if (window.Atlas && window.Atlas.view !== 'cpimap') return;   // the ledger map writes the hash only while it is shown
  const h = S.comp != null ? 'cpi-company-' + S.comp : S.metro ? 'cpi-metro-' + S.metro : 'cpi-ledger';
  window.Atlas.setHash(h);
}
function readHash() {
  const h = location.hash.slice(1); let m;
  if ((m = h.match(/^cpi-metro-(\w+)$/)) && MC.has(m[1])) { levelFor(m[1]); S.metro = m[1]; S.comp = null; return 'm'; }
  if ((m = h.match(/^(?:cpi-)?company-(\d+)$/)) && C.has(+m[1])) { S.comp = +m[1]; return 'c'; }
  return null;
}
function update() { writeHash(); render(); }

document.getElementById('measure').onchange = e => {
  S.measure = e.target.value; S.rgSel = null;
  if (S.measure === 'rg') { if (S.lv !== 'cs') { if (S.metro) S.metro = mapTo(S.metro, 'cs'); setLv('cs'); } S.mode = 'areas'; S.flows = false; document.getElementById('showFlows').checked = false; document.querySelectorAll('#mode button').forEach(x => x.setAttribute('aria-pressed', x.dataset.v === 'areas')); }
  update();
};
secSel.onchange = e => { S.sector = e.target.value; fillIndustries(); S.comp = null; update(); };
indSel.onchange = e => { S.industry = e.target.value; S.comp = null; update(); };
document.querySelectorAll('#mode button').forEach(b => b.onclick = () => { S.mode = b.dataset.v; document.querySelectorAll('#mode button').forEach(x => x.setAttribute('aria-pressed', x === b)); render(); });
document.getElementById('showFlows').onchange = e => { S.flows = e.target.checked; render(); };
document.querySelectorAll('#lv button').forEach(b => b.onclick = () => {
  const v = b.dataset.v; if (v === S.lv) return;
  if (S.metro) S.metro = mapTo(S.metro, v);
  setLv(v); update();
});
document.getElementById('topN').onchange = e => { S.topN = +e.target.value; render(); };
document.getElementById('showSites').onchange = e => { S.sites = e.target.checked; render(); };
document.getElementById('reset').onclick = () => { S.metro = null; S.comp = null; S.sector = ''; S.industry = ''; secSel.value = ''; fillIndustries(); update(); svg.transition().duration(400).call(zoom.transform, d3.zoomIdentity); };
const q = document.getElementById('q');
q.addEventListener('change', () => {
  const v = q.value.trim(); if (!v) return;
  const mm = ALLN.find(m => qLabel(m) === v) || nodes().find(m => m.sn.toLowerCase() === v.toLowerCase());
  if (mm) { selectMetro(mm.c); q.value = ''; return; }
  const lc = v.toLowerCase();
  const c = D.companies.find(c => c.n === v) || D.companies.find(c => c.n.toLowerCase() === lc) || D.companies.find(c => c.n.toLowerCase().startsWith(lc)) ||
    D.companies.find(c => c.n.toLowerCase().includes(lc));
  const m2 = !c && [...nodes(), ...ALLN].find(m => m.n.toLowerCase().includes(lc));
  if (c) { selectCompany(c.id); q.value = ''; } else if (m2) { selectMetro(m2.c); q.value = ''; }
});
window.addEventListener('hashchange', () => { if (window.Atlas && window.Atlas.view !== 'cpimap') return; const r = readHash(); if (!r) { S.metro = null; S.comp = null; } render(); if (r === 'm') focusMetro(S.metro); if (r === 'c') focusCompany(S.comp); });
new ResizeObserver(() => { if (wrap.clientWidth && (wrap.clientWidth !== W || wrap.clientHeight !== H)) layout(); }).observe(wrap);
new MutationObserver(() => render()).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
try { matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => render()); } catch (e) { }
const first = readHash();
layout();
if (first === 'm') focusMetro(S.metro); if (first === 'c') focusCompany(S.comp);
};
