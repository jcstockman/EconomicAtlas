// Region engine for the Regions pillar: builds a weighted flow network from data/regions/network_<level>.json and
// assigns units to anchors by flow distance (−ln of the strongest chain of step shares), as in the hand-built districts.
// Pure computation, no DOM: works in the page (window.RegionEngine) and in node (module.exports) for testing.
(function (root) {
  'use strict';
  const CAP = 27.6;                       // flow distance cap = −ln(1e-12): no path
  // binary heap of [cost, node]
  function Heap() { this.a = []; }
  Heap.prototype.push = function (c, v) { const a = this.a; a.push([c, v]); let i = a.length - 1; while (i > 0) { const p = (i - 1) >> 1; if (a[p][0] <= a[i][0]) break; [a[p], a[i]] = [a[i], a[p]]; i = p; } };
  Heap.prototype.pop = function () { const a = this.a, top = a[0], last = a.pop(); if (a.length) { a[0] = last; let i = 0; for (;;) { const l = 2 * i + 1, r = l + 1; let m = i; if (l < a.length && a[l][0] < a[m][0]) m = l; if (r < a.length && a[r][0] < a[m][0]) m = r; if (m === i) break; [a[m], a[i]] = [a[i], a[m]]; i = m; } } return top; };
  Heap.prototype.size = function () { return this.a.length; };
  function geo(la1, lo1, la2, lo2) { const r = Math.PI / 180, h = Math.sin((la2 - la1) * r / 2) ** 2 + Math.cos(la1 * r) * Math.cos(la2 * r) * Math.sin((lo2 - lo1) * r / 2) ** 2; return 12742 * Math.asin(Math.sqrt(h)); }

  function Engine(net) {
    const U = net.units, n = U.length, F = net.flows, nf = F.length;
    const E = net.edges;
    const pop = new Float64Array(n), lat = new Float64Array(n), lon = new Float64Array(n), T = U.map(u => u.slice(5, 5 + nf));
    U.forEach((u, i) => { pop[i] = u[2]; lat[i] = u[3]; lon[i] = u[4]; });
    const idx = new Map(U.map((u, i) => [u[0], i])), lw = Float64Array.from(U, u => u[5 + nf] || 0);
    let nb = null, P = null, cache = new Map(), cfg = null;
    // network weights: each flow's strength (flow ÷ √(totals)) scaled to an average of 1 over that flow's links (review B,
    // 2026-12-05; before, to a sum of 1, so each of contracts' 725 links weighed about 50 times a commuting link), weighted, × exp(−km/λ)
    function configure(c) {
      cfg = Object.assign({ w: { comm: 1, mig: 1, pat: 1 }, lambda: 150, maxd: 450 }, c || {});
      const wk = F.map(f => +(cfg.w[f] || 0)), ws = wk.reduce((a, b) => a + b, 0) || 1;
      const tot = new Float64Array(nf), cnt = new Float64Array(nf), s = new Float64Array(E.length * nf);
      E.forEach((e, q) => { for (let k = 0; k < nf; k++) { const v = e[3 + k]; if (!v || !wk[k]) continue; const t = Math.sqrt(Math.max(T[e[0]][k], 1) * Math.max(T[e[1]][k], 1)), x = v / t; s[q * nf + k] = x; tot[k] += x; cnt[k]++; } });
      nb = Array.from({ length: n }, () => []);
      E.forEach((e, q) => {
        if (e[2] > cfg.maxd) return;
        let w = 0; for (let k = 0; k < nf; k++) if (tot[k] > 0) w += wk[k] * s[q * nf + k] * cnt[k] / tot[k];
        if (!(w > 0)) return; w = w / ws * Math.exp(-e[2] / cfg.lambda);
        nb[e[0]].push([e[1], w]); nb[e[1]].push([e[0], w]);
      });
      // P[u] maps neighbour v -> share of u's links that go to v
      P = nb.map(l => { const t = l.reduce((a, x) => a + x[1], 0), m = new Map(); l.forEach(([v, w]) => m.set(v, w / t)); return m; });
      cache = new Map();
      return api;
    }
    // flow distance from anchor a to every unit (stepping from v to its neighbour u costs −ln P[u][v])
    function dist(a) {
      if (cache.has(a)) return cache.get(a);
      const d = new Float64Array(n).fill(Infinity), done = new Uint8Array(n), h = new Heap(); d[a] = 0; h.push(0, a);
      while (h.size()) { const [c, v] = h.pop(); if (done[v]) continue; done[v] = 1;
        for (const [u] of nb[v]) { const p = P[u].get(v); if (!p) continue; const nc = c - Math.log(p); if (nc < d[u] - 1e-12) { d[u] = nc; h.push(nc, u); } } }
      for (let i = 0; i < n; i++) if (d[i] > CAP) d[i] = CAP;
      if (cache.size > 4000) cache.delete(cache.keys().next().value);
      cache.set(a, d); return d;
    }
    // every unit joins its nearest anchor; no flow path -> nearest anchor on the map; pins override
    function assign(anchors, opt) {
      opt = opt || {}; const lab = new Int32Array(n).fill(-1); if (!anchors.length) return lab;
      const D = anchors.map(dist), G = opt.grp || null;      // grp: parent region of each unit; units only join anchors in their parent
      const byG = new Map(); if (G) anchors.forEach((a, i) => { const g = G[a]; if (!byG.has(g)) byG.set(g, []); byG.get(g).push(i); });
      const all = anchors.map((a, i) => i);
      for (let u = 0; u < n; u++) {
        const cand = G && G[u] >= 0 && byG.has(G[u]) ? byG.get(G[u]) : all;
        let bi = cand[0], bv = Infinity; for (const i of cand) if (D[i][u] < bv) { bv = D[i][u]; bi = i; }
        if (bv > CAP - 0.6) { let gd = Infinity; cand.forEach(i => { const a = anchors[i], g = geo(lat[u], lon[u], lat[a], lon[a]); if (g < gd) { gd = g; bi = i; } }); }
        lab[u] = bi;
      }
      anchors.forEach((a, i) => { lab[a] = i; });
      if (opt.pins) for (const [u, a] of Object.entries(opt.pins)) { const i = anchors.indexOf(+a); if (i >= 0 && (!G || G[+u] === G[a])) lab[+u] = i; }
      if (opt.adj && opt.strand !== false) strand(lab, anchors, opt.adj, opt.pins, G);
      return lab;
    }
    // pieces cut off on land from the rest of their region move to the bordering region they are most tied to,
    // unless their ties to their own region are over 4× stronger (pieces joined across water)
    function strand(lab, anchors, adj, pins, G) {
      for (let pass = 0; pass < 4; pass++) {
        let moved = false; const seen = new Uint8Array(n);
        const order = Array.from({ length: n }, (_, i) => i).sort((a, b) => (anchors.indexOf(b) >= 0) - (anchors.indexOf(a) >= 0) || pop[b] - pop[a]);
        const main = new Int32Array(anchors.length).fill(0);
        for (const s0 of order) {
          if (seen[s0] || lab[s0] < 0) continue;
          const r = lab[s0], comp = [s0]; seen[s0] = 1;
          for (let q = 0; q < comp.length; q++) for (const v of adj[comp[q]] || []) if (!seen[v] && lab[v] === r) { seen[v] = 1; comp.push(v); }
          if (!main[r]) { main[r] = 1; continue; }            // first (anchor's or largest) piece stays
          if (pins && comp.some(u => pins[u] != null)) continue;
          const inC = new Set(comp), border = new Set(), tie = new Map();
          comp.forEach(u => (adj[u] || []).forEach(v => { if (!inC.has(v) && lab[v] !== r && lab[v] >= 0 && (!G || G[anchors[lab[v]]] === G[s0])) border.add(lab[v]); }));
          if (!border.size) continue;
          comp.forEach(u => nb[u].forEach(([v, w]) => { if (!inC.has(v)) tie.set(lab[v], (tie.get(lab[v]) || 0) + w); }));
          let bj = -1, bt = -1; border.forEach(j => { const t = tie.get(j) || 0; if (t > bt) { bt = t; bj = j; } });
          if ((tie.get(r) || 0) > 4 * bt) continue;
          comp.forEach(u => { lab[u] = bj; }); moved = true;
        }
        if (!moved) break;
      }
    }
    function cost(lab, anchors) { let c = 0; for (let u = 0; u < n; u++) if (lab[u] >= 0) c += pop[u] * dist(anchors[lab[u]])[u]; return c; }
    // share of each flow between units that stays inside a region
    function kept(lab) {
      const ins = new Float64Array(nf), all = new Float64Array(nf);
      for (const e of E) { const same = lab[e[0]] >= 0 && lab[e[0]] === lab[e[1]]; for (let k = 0; k < nf; k++) { const v = e[3 + k]; if (!v) continue; all[k] += v; if (same) ins[k] += v; } }
      const r = {}; F.forEach((f, k) => { r[f] = all[k] ? ins[k] / all[k] : null; }); return r;
    }
    function regions(lab, anchors) {
      const R = anchors.map((a, i) => ({ i, anchor: a, pop: 0, n: 0, top: a }));
      for (let u = 0; u < n; u++) { const r = R[lab[u]]; if (!r) continue; r.pop += pop[u]; r.n++; if (pop[u] > pop[r.top]) r.top = u; }
      return R;
    }
    // candidate anchors ranked by how much they cut residents × flow distance; `within` limits to one region
    function options(anchors, lab, o) {
      o = o || {}; const minPop = o.minPop || 50000, as = new Set(anchors), cur = new Float64Array(n);
      if (!anchors.length) return [];
      for (let u = 0; u < n; u++) cur[u] = lab[u] >= 0 ? dist(anchors[lab[u]])[u] : CAP;
      let T0 = 0; for (let u = 0; u < n; u++) T0 += pop[u] * cur[u];
      const out = [];
      for (let c = 0; c < n; c++) {
        if (as.has(c) || pop[c] < minPop || (o.within != null && lab[c] !== o.within)) continue;
        const dc = dist(c); let red = 0, gp = 0; const fromP = new Map();
        const G = o.grp; for (let u = 0; u < n; u++) if (dc[u] < cur[u] && (!G || G[u] === G[c])) { red += pop[u] * (cur[u] - dc[u]); gp += pop[u]; fromP.set(lab[u], (fromP.get(lab[u]) || 0) + pop[u]); }
        if (red <= 0) continue;
        let fr = -1, fp = -1; fromP.forEach((p, r) => { if (p > fp) { fp = p; fr = r; } });
        out.push({ unit: c, cut: red / T0, gain: gp, from: fr });
      }
      return out.sort((a, b) => b.cut - a.cut).slice(0, o.top || 15);
    }
    // split one region in two: best pair of anchors inside it (from its largest units), the old anchor may move
    function splitPair(anchors, lab, r, o) {
      o = o || {}; const mem = []; for (let u = 0; u < n; u++) if (lab[u] === r) mem.push(u);
      const cand = mem.slice().sort((a, b) => pop[b] - pop[a]).slice(0, o.cand || 25);
      if (cand.length < 2) return null;
      const D = cand.map(dist); let best = null;
      for (let i = 0; i < cand.length; i++) for (let j = i + 1; j < cand.length; j++) {
        let c = 0; for (const u of mem) c += pop[u] * Math.min(D[i][u], D[j][u]);
        if (!best || c < best.c) best = { c, a: cand[i], b: cand[j] };
      }
      return best;
    }
    // weakest link: the member farthest (in flow distance) from its anchor, weighted by residents
    function splitWeak(anchors, lab, r) {
      const d = dist(anchors[r]); let best = -1, bv = -1;
      for (let u = 0; u < n; u++) if (lab[u] === r && u !== anchors[r] && pop[u] >= 10000) { const v = pop[u] * d[u]; if (v > bv) { bv = v; best = u; } }
      return best;
    }
    // Louvain communities (modularity with resolution gamma) on the weighted network; returns community per unit
    function louvain(gamma) {
      let G = nb.map(l => l.map(([v, w]) => [v, w])), memb = Int32Array.from({ length: n }, (_, i) => i);
      const order0 = Array.from({ length: n }, (_, i) => i).sort((a, b) => pop[b] - pop[a]);
      for (let level = 0; level < 30; level++) {
        const N = G.length, k = new Float64Array(N); let m2 = 0;
        for (let i = 0; i < N; i++) { for (const [, w] of G[i]) k[i] += w; m2 += k[i]; }
        if (!(m2 > 0)) break;
        const c = Int32Array.from({ length: N }, (_, i) => i), tot = Float64Array.from(k);
        const order = level === 0 ? order0 : Array.from({ length: N }, (_, i) => i);
        let moved = true, passes = 0, any = false;
        while (moved && passes++ < 25) {
          moved = false;
          for (const i of order) {
            const ci = c[i], wc = new Map();
            for (const [v, w] of G[i]) if (v !== i) wc.set(c[v], (wc.get(c[v]) || 0) + w);
            tot[ci] -= k[i];
            let best = ci, bg = (wc.get(ci) || 0) - gamma * tot[ci] * k[i] / m2;
            wc.forEach((w, cc) => { const g = w - gamma * tot[cc] * k[i] / m2; if (g > bg + 1e-12) { bg = g; best = cc; } });
            tot[best] += k[i];
            if (best !== ci) { c[i] = best; moved = true; any = true; }
          }
        }
        const ren = new Map(); for (let i = 0; i < N; i++) if (!ren.has(c[i])) ren.set(c[i], ren.size);
        memb = memb.map(x => ren.get(c[x]));
        if (!any || ren.size === N) break;
        const H = Array.from({ length: ren.size }, () => new Map());
        for (let i = 0; i < N; i++) { const a = ren.get(c[i]); for (const [v, w] of G[i]) { const b = ren.get(c[v]); H[a].set(b, (H[a].get(b) || 0) + w); } }
        G = H.map(m => [...m.entries()]);
      }
      return memb;
    }
    // communities as regions: those under minPop are dissolved and their units join the nearest kept region by flow distance
    function communities(gamma, minPop) {
      const memb = louvain(gamma), P = new Map();
      for (let u = 0; u < n; u++) P.set(memb[u], (P.get(memb[u]) || 0) + pop[u]);
      const keep = [...P.entries()].filter(([, p]) => p >= minPop).sort((a, b) => b[1] - a[1]).map(([c]) => c), ki = new Map(keep.map((c, i) => [c, i]));
      const anchors = keep.map(() => -1);
      for (let u = 0; u < n; u++) { const i = ki.get(memb[u]); if (i != null && (anchors[i] < 0 || pop[u] > pop[anchors[i]])) anchors[i] = u; }
      const lab = new Int32Array(n).fill(-1), loose = [];
      for (let u = 0; u < n; u++) { const i = ki.get(memb[u]); if (i != null) lab[u] = i; else loose.push(u); }
      if (loose.length && anchors.length) { const D = anchors.map(dist); for (const u of loose) { let bi = 0, bv = Infinity; D.forEach((d, i) => { if (d[u] < bv) { bv = d[u]; bi = i; } }); if (bv > CAP - 0.6) { let gd = Infinity; anchors.forEach((a, i) => { const g = geo(lat[u], lon[u], lat[a], lon[a]); if (g < gd) { gd = g; bi = i; } }); } lab[u] = bi; } }
      return { lab, anchors, gamma };
    }
    // resolution that gives about `target` communities of minPop+ residents (bisection on log gamma)
    function communitiesN(target, minPop) {
      let lo = Math.log(0.02), hi = Math.log(60), best = null;
      for (let it = 0; it < 18; it++) {
        const g = Math.exp((lo + hi) / 2), r = communities(g, minPop), k = r.anchors.length;
        if (!best || Math.abs(k - target) < Math.abs(best.anchors.length - target)) best = r;
        if (k === target) break; if (k < target) lo = Math.log(g); else hi = Math.log(g);
      }
      return best;
    }
    // hub pull: jobs ÷ resident workers and inpatient stays treated ÷ stays by residents (geometric mean of the two)
    const jobs = Float64Array.from(U, u => u[6 + nf] || 0), trt = Float64Array.from(U, u => u[7 + nf] || 0), pi_ = F.indexOf('pat');
    function pull(u) { const a = T[u][F.indexOf('comm')] > 0 ? jobs[u] / T[u][F.indexOf('comm')] : NaN, b = T[u][pi_] > 0 ? trt[u] / T[u][pi_] : NaN; return { jobs: a, care: b, hub: isFinite(a) && isFinite(b) ? Math.sqrt(a * b) : isFinite(a) ? a : b }; }
    // reach (nodal hierarchy): each unit looks to the larger unit it is most strongly linked to; reach = residents of all units
    // that look to it, directly or through others
    function hierarchy() {
      const par = new Int32Array(n).fill(-1), reach = new Float64Array(n);
      for (let u = 0; u < n; u++) { let bw = 0; for (const [v, w] of nb[u]) if (pop[v] > pop[u] && w > bw) { bw = w; par[u] = v; } }
      const order = Array.from({ length: n }, (_, i) => i).sort((a, b) => pop[a] - pop[b]);
      for (const u of order) if (par[u] >= 0) reach[par[u]] += pop[u] + reach[u];
      return { par, reach };
    }
    // integration: share of each unit's link weight that stays in its own region (NaN with no links)
    function integration(lab) {
      const out = new Float64Array(n).fill(NaN);
      for (let u = 0; u < n; u++) { let a = 0, s = 0; for (const [v, w] of nb[u]) { a += w; if (lab[v] === lab[u]) s += w; } if (a > 0 && lab[u] >= 0) out[u] = s / a; }
      return out;
    }
    // commuting self-containment: residents working in their own unit, or region, ÷ resident workers
    const ci = F.indexOf('comm');
    const unitSelf = u => T[u][ci] > 0 ? Math.min(1, lw[u] / T[u][ci]) : NaN;
    function regionStats(lab, k) {
      const rw = new Float64Array(k), lwr = new Float64Array(k), M = Array.from({ length: k }, () => new Map());
      for (let u = 0; u < n; u++) { const g = lab[u]; if (g < 0) continue; rw[g] += T[u][ci]; lwr[g] += lw[u]; }
      for (const e of E) { const a = lab[e[0]], b = lab[e[1]]; if (a < 0 || b < 0) continue; const v = e[3 + ci] || 0;
        if (a === b) lwr[a] += v; else { let w = 0; for (const [x, y] of nb[e[0]]) if (x === e[1]) { w = y; break; } M[a].set(b, (M[a].get(b) || 0) + w); M[b].set(a, (M[b].get(a) || 0) + w); } }
      return { self: Array.from(rw, (x, g) => x > 0 ? Math.min(1, lwr[g] / x) : null), partners: M.map(m => [...m.entries()].sort((x, y) => y[1] - x[1])) };
    }
    // a network whose units are the regions of `lab` (k regions): flows summed, totals rolled up, centroids by population
    function aggregate(lab, k, names) {
      const la = new Float64Array(k), lo = new Float64Array(k), pp = new Float64Array(k), Tt = Array.from({ length: k }, () => new Float64Array(nf)), lwk = new Float64Array(k), jb = new Float64Array(k), tr = new Float64Array(k), top = new Int32Array(k).fill(-1);
      for (let u = 0; u < n; u++) { const g = lab[u]; if (g < 0) continue; pp[g] += pop[u]; la[g] += pop[u] * lat[u]; lo[g] += pop[u] * lon[u]; for (let q = 0; q < nf; q++) Tt[g][q] += T[u][q]; lwk[g] += lw[u]; jb[g] += U[u][6 + nf] || 0; tr[g] += U[u][7 + nf] || 0; if (top[g] < 0 || pop[u] > pop[top[g]]) top[g] = u; }
      const M = new Map(), inner = new Float64Array(k * nf);
      for (const e of E) { const a = lab[e[0]], b = lab[e[1]]; if (a < 0 || b < 0) continue;
        if (a === b) { for (let q = 0; q < nf; q++) inner[a * nf + q] += e[3 + q] || 0; continue; }
        const key = a < b ? a * k + b : b * k + a; let row = M.get(key); if (!row) { row = new Float64Array(nf); M.set(key, row); } for (let q = 0; q < nf; q++) row[q] += e[3 + q] || 0; }
      const mi = F.indexOf('mig'), ci = F.indexOf('comm');
      for (let g = 0; g < k; g++) { la[g] /= pp[g] || 1; lo[g] /= pp[g] || 1; if (mi >= 0) Tt[g][mi] = Math.max(0, Tt[g][mi] - 2 * inner[g * nf + mi]); lwk[g] += inner[g * nf + ci]; for (let q = 3; q < nf; q++) Tt[g][q] = 0; }
      const edges = [];
      M.forEach((row, key) => { const a = Math.floor(key / k), b = key % k; for (let q = 3; q < nf; q++) { Tt[a][q] += row[q]; Tt[b][q] += row[q]; } edges.push([a, b, Math.round(geo(la[a], lo[a], la[b], lo[b]))].concat(Array.from(row))); });
      const units = Array.from({ length: k }, (_, g) => ['g' + g, names ? names[g] : (top[g] >= 0 ? U[top[g]][1] : 'Region ' + (g + 1)), pp[g], la[g], lo[g]].concat(Array.from(Tt[g]), [lwk[g], jb[g], tr[g]]));
      return { flows: F, units, edges, top };
    }
    const api = { n, units: U, edges: E, flows: F, pop, lat, lon, idx, configure, dist, assign, cost, kept, regions, options, splitPair, splitWeak, louvain, communities, communitiesN, strand, pull, hierarchy, integration, unitSelf, regionStats, aggregate, get cfg() { return cfg; }, get nb() { return nb; } };
    return api;
  }
  const RE = { Engine, CAP };
  if (typeof module !== 'undefined' && module.exports) module.exports = RE; else root.RegionEngine = RE;
})(typeof self !== 'undefined' ? self : this);
