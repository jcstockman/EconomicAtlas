// Atlas geography, shared by every pillar and the Metro Viewer (docs/specs/layers.md, Shared geography).
// data/geo/units.json (regions/atlas/build_atlas_geo.py) lists the 3,315 atlas units, their districts, subregions and metro
// areas, and the allocation keys that share county figures among the pieces of the 55 split counties. Every pillar is now
// rebuilt on atlas units and publishes its own unit file (registry files.units), which replaces the keyed rows; the keys
// remain the fallback for a pillar without one (a whole-county unit takes its county's row unchanged; a piece takes county
// value x key share), so pieces add up exactly to their county and every level adds up from units.
// data/geo/units-topo.json holds the unit shapes in the same form as data/geo/counties-2023.json (object "counties",
// id = unit id), so the pillar map draws units with the code it uses for counties.
(function () {
  'use strict';
  const LEVELS = { unit: 'Atlas units', district: 'Districts', subregion: 'Sub-Metros', metro: 'Metro areas' };
  const PLURAL = { unit: 'atlas units', district: 'districts', subregion: 'sub-metros', metro: 'metro areas' };
  const KIND = { district: 'District', subregion: 'Sub-Metro', metro: 'Metro area' };
  const getJSON = p => fetch(p).then(r => { if (!r.ok) throw new Error(p + ': ' + r.status); return r.json(); });
  let G = null, loading = null;
  const U = new Map();          // unit id -> {id, name, county, st, metro, sub, dist, pop, piece}
  const cacheRows = new WeakMap();
  const isAtlas = lv => Object.prototype.hasOwnProperty.call(LEVELS, lv);

  function load() {
    if (G) return Promise.resolve(G);
    if (!loading) loading = Promise.all([getJSON('data/geo/units.json'), getJSON('data/geo/units-topo.json')]).then(([g, topo]) => {
      g.topo = topo;
      for (const r of g.units) U.set(r[0], { id: r[0], name: r[1], county: r[2], st: r[3], metro: r[4], sub: r[5], dist: r[6], pop: r[7], piece: r[0].includes('-') });
      G = g; return g;
    });
    return loading;
  }
  // pillars rebuilt on atlas units publish their own unit file (registry files.units); those rows replace the keyed ones
  const native = {};
  function setNative(pid, nf) { if (nf && nf.rows) native[pid] = nf; }
  // a pillar's county rows -> unit rows (whole counties unchanged, pieces keyed); same object shape as the county file
  function unitRows(pid, cf) {
    if (native[pid]) { const nf = native[pid]; return Object.assign({}, cf, { rows: nf.rows, fields: nf.fields, unit: nf.unit, version: nf.version, subareas: nf.subareas }); }
    if (!G || !cf || !cf.rows) return cf;
    if (cacheRows.has(cf)) return cacheRows.get(cf);
    const F = cf.fields || [], spec = (G.fields && G.fields[pid]) || {}, rows = {};
    const ip = F.indexOf('pts'), pf = F.map((f, i) => f.startsWith('p_') ? i : -1).filter(i => i >= 0);
    for (const [c, v] of Object.entries(cf.rows)) {
      const ps = G.split[c];
      if (!ps) { rows[c] = v; continue; }
      const out = ps.map(() => new Array(F.length).fill(null));
      F.forEach((f, i) => {
        const s = spec[f] || ['key', 'u_pop'];
        if (s[0] !== 'key' || v[i] == null) return;
        const sh = G.keys[s[1]][c] || G.keys.u_pop[c];
        ps.forEach((p, j) => { out[j][i] = v[i] * sh[j]; });
      });
      if (ip >= 0) out.forEach(o => { o[ip] = pf.reduce((t, i) => t + (o[i] || 0), 0); });
      ps.forEach((p, j) => { rows[p] = out[j]; });
    }
    const res = Object.assign({}, cf, { rows, unit: 'atlas unit (whole counties; pieces of split counties by allocation key)' });
    cacheRows.set(cf, res); return res;
  }
  // county -> {class: n} maps (detail files) shared among pieces by one key
  function unitMap(m, key) {
    if (!G || !m) return m;
    if (cacheRows.has(m)) return cacheRows.get(m);
    const out = {};
    for (const [c, v] of Object.entries(m)) {
      const ps = G.split[c];
      if (!ps) { out[c] = v; continue; }
      const sh = (G.keys[key] && G.keys[key][c]) || G.keys.u_pop[c];
      ps.forEach((p, j) => {
        if (Array.isArray(v)) out[p] = v.map(x => typeof x === 'number' ? x * sh[j] : x);
        else if (v && typeof v === 'object') { const o = {}; for (const [k, x] of Object.entries(v)) o[k] = typeof x === 'number' ? x * sh[j] : x; out[p] = o; }
        else out[p] = typeof v === 'number' ? v * sh[j] : v;
      });
    }
    cacheRows.set(m, out); return out;
  }
  // county -> [value per column] maps (Labor's jobs by sector), each column shared by its own key
  function unitCols(m, keys) {
    if (!G || !m) return m;
    if (cacheRows.has(m)) return cacheRows.get(m);
    const out = {};
    for (const [c, v] of Object.entries(m)) {
      const ps = G.split[c];
      if (!ps) { out[c] = v; continue; }
      ps.forEach((p, j) => { out[p] = v.map((x, i) => { const k = keys[i], sh = (G.keys[k] && G.keys[k][c]) || G.keys.u_pop[c]; return x * sh[j]; }); });
    }
    cacheRows.set(m, out); return out;
  }
  // crosswalk entries for every unit: a piece copies its county's [name, state, cbsa, div, csa, kind, central, lat, lon]
  // with its own name and centre (the population centre of its county's pieces is not known here: the shape centroid)
  function unitXw(xw, centroid) {
    const out = Object.assign({}, xw);
    for (const [c, ps] of Object.entries(G.split)) {
      const x = xw[c]; if (!x) continue;
      for (const p of ps) { const y = x.slice(); y[0] = U.get(p).name; const ll = centroid(p); if (ll) { y[7] = ll[1]; y[8] = ll[0]; } out[p] = y; }
    }
    return out;
  }
  // a pillar file's rows as [id, row, area, class share] at an atlas level. A unit split between districts (geography
  // release 1.8; units.json parts) gives one entry per district it lies in: its values times the part's share of the unit
  // by each field's key (sectors by their sector keys; summed subarea rows where the pillar's own unit file has them), and
  // the class share (the pillar's detail-class key) for detail counts. Other units give one entry with share 1.
  const entCache = new WeakMap();
  function entries(R, lv, pid) {
    const rows = R && R.rows; if (!rows) return [];
    let c = entCache.get(R); if (!c) { c = {}; entCache.set(R, c); }
    if (c[lv]) return c[lv];
    const split = (lv === 'district' || lv === 'subregion') && G && G.parts, out = [];
    const F = R.fields || [], spec = (G && G.fields && G.fields[pid]) || {}, sub = R.subareas;
    const CK = (G && G.class_keys) || {}, ck = CK[pid] || (pid === 'tech' ? CK.innovation : null) || 'u_pop';
    const colKey = i => pid === 'sectors' ? ((G.sector_keys || [])[i] || 'u_pop') : (spec[F[i]] && spec[F[i]][0] === 'key' ? spec[F[i]][1] : 'u_pop');
    for (const [f, v] of Object.entries(rows)) {
      const P = split && G.parts[f];
      if (!P) { const k = keyOf(f, lv); if (k) out.push([f, v, k, 1]); continue; }
      for (const [d, s, sas, sh] of P) {
        const k = lv === 'district' ? d : s; if (!k) continue;
        const exact = sub && sas.every(x => sub[x]);
        const share = i => { const x = sh[colKey(i)]; return x == null ? sh.u_pop : x; };
        const pv = Array.isArray(v) ? v.map((x, i) => typeof x !== 'number' ? x : exact ? sas.reduce((t, a) => t + (sub[a][i] || 0), 0) : x * share(i)) : v;
        out.push([f, pv, k, sh[ck] == null ? sh.u_pop : sh[ck]]);
      }
    }
    c[lv] = out; return out;
  }
  const keyOf = (f, lv) => { const u = U.get(f); if (!u) return ''; return lv === 'unit' ? f : lv === 'district' ? u.dist : lv === 'subregion' ? u.sub : lv === 'metro' ? u.metro : ''; };
  function nameOf(lv, k) {
    if (!G || !k) return k;
    if (lv === 'unit') { const u = U.get(k); return u ? (u.piece ? u.name : u.name + ', ' + u.st) : k; }
    const t = lv === 'district' ? G.districts[k] : lv === 'subregion' ? G.subregions[k] : G.metros[k];
    return t ? t[0] : k;
  }
  // keyed: a piece of a county split into several (a county kept whole as one piece takes its own values)
  const isKeyed = id => { const u = U.get(id); return !!(u && u.piece && G && G.split[u.county] && G.split[u.county].length > 1); };
  const kindOf = (lv, k) => lv === 'unit' ? (isKeyed(k) ? 'County piece' : 'County (atlas unit)') : KIND[lv] || '';
  // a level's areas and their member units
  function members(lv) {
    const m = new Map();
    for (const u of U.values()) { const k = keyOf(u.id, lv); if (!k) continue; if (!m.has(k)) m.set(k, []); m.get(k).push(u.id); }
    return m;
  }
  // pad pre-aggregated flow files (levels by county, CBSA, division, CSA) with empty atlas levels
  const EMPTY = () => ({ stats: {}, pairs: [], top: [], flows: [], links: [], list: [] });
  function padFlows(o) {
    if (!o || typeof o !== 'object') return o;
    if (o.levels) for (const lv of Object.keys(LEVELS)) if (!o.levels[lv]) o.levels[lv] = EMPTY();
    if (o.modes) Object.values(o.modes).forEach(padFlows);
    return o;
  }
  window.AtlasGeo = { LEVELS, PLURAL, isAtlas, load, isKeyed, setNative, native, unitRows, unitMap, unitCols, unitXw, keyOf, entries, nameOf, kindOf, members, padFlows,
    unit: id => U.get(id), units: () => U, get data() { return G; } };
})();
