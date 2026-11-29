// Places: the atlas's geography layer and its Context and Outcomes indicators (docs/specs/layers.md, Interface).
// Three views of the atlas units (3,158 whole counties and county-equivalents and 157 pieces of the largest counties):
// metro areas split into districts and subregions, the split counties' pieces, and the whole United States. Any of the 46
// indicators (data/places/indicators.json, built by regions/atlas/build_indicators.py from measures.yaml) shades the map
// in national colour classes, and every area has a profile ranked among its peers, with each value's tier.
// Called by js/atlas.js: window.PlacesView.show(hash), hash "places", "places-m35620", "places-c06037", "places-uUS" or "places-uCA".
(() => {
  const D = 'data/places/';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const css = () => getComputedStyle(document.documentElement), tok = n => css().getPropertyValue(n).trim();
  let fmt, fmtM, pct, wi;
  const SHADES = {
    c: [['work_inside', 'Work inside'], ['pop2025', 'Residents'], ['jobs_lodes', 'Jobs'], ['ind', 'Indicator']],
    m: [['group', 'Subregion'], ['work_inside', 'Work inside'], ['pop2025', 'Residents'], ['ind', 'Indicator']],
    u: [['ind', 'Indicator']],
  };
  const VIEWS = [['m', 'Metro areas'], ['c', 'County pieces'], ['u', 'United States']];
  let IND = null, WP = {};
  const IDX = new Map(), RANKS = new Map();
  const fmtInd = (c, v) => {
    if (v == null) return '—';
    const u = c.unit;
    if (u === '%') return (c.kind === 'change' && v > 0 ? '+' : '') + v.toFixed(1) + '%';
    if (u === '$ thousands') { const d = v * 1000; return d >= 1e12 ? '$' + (d / 1e12).toFixed(2) + 'T' : d >= 1e9 ? '$' + (d / 1e9).toFixed(1) + 'B' : '$' + (d / 1e6).toFixed(0) + 'M'; }
    if (u.startsWith('$')) return '$' + fmt(Math.round(v));
    if (u === 'ratio') return v.toFixed(2);
    if (u === 'minutes') return v.toFixed(1) + ' min';
    return fmt(Math.round(v));
  };
  const catOf = iid => IND.catalogue[IDX.get(iid)];
  const indVal = (level, id, iid) => { const r = IND && IND.levels[level][id]; return r ? r[IDX.get(iid)] : null; };
  // peers: the areas an area is ranked among (pieces among the 157 pieces, not among every atlas unit)
  const PEERS = { units: 'atlas units', districts: 'districts', subregions: 'subregions', metros: 'metro areas', counties: 'split counties', pieces: 'county pieces' };
  const peerIds = g => g === 'pieces' ? Object.keys(IND.levels.units).filter(k => k.includes('-')) : Object.keys(IND.levels[g]);
  function rankOf(g, iid, v) {
    if (v == null) return null;
    const key = g + '|' + iid;
    if (!RANKS.has(key)) { const lvl = g === 'pieces' ? 'units' : g;
      RANKS.set(key, peerIds(g).map(k => indVal(lvl, k, iid)).filter(x => x != null).map(x => -x).sort((a, b) => a - b)); }
    const vs = RANKS.get(key);  // negated, ascending: rank 1 = highest value
    return { r: 1 + d3.bisectLeft(vs, -v), n: vs.length };
  }
  // tier of a value (measures.yaml): county units take the county tier, pieces the piece tier; an area of several units
  // takes the least certain tier among its members and is at least derived
  const TORD = { official: 0, derived: 1, estimated: 2 };
  function tierOf(c, level, id) {
    if (level === 'us' || !c.tier) return null;
    if (level === 'units' || level === 'pieces') return id.includes('-') ? c.tier.piece : c.tier.county;
    const t = WP[level] && WP[level].has(id) && TORD[c.tier.piece] > TORD[c.tier.county] ? c.tier.piece : c.tier.county;
    return TORD[t] < 1 ? 'derived' : t;
  }
  const ord = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
  const METRIC = {
    work_inside: { label: 'Work inside', f: v => wi(v) },
    pop2025: { label: 'Residents, 2025 est.', f: v => fmtM(v) },
    jobs_lodes: { label: 'Jobs located in piece', f: v => fmt(v) },
  };
  const SOURCE = {
    lacdph_spa_hd_2022: 'LA County DPH Service Planning Areas and Health Districts (2022)',
    lacdph_hd_2022: 'LA County DPH Health Districts (2022)',
    chicago_ca_ccdph_municipalities: 'Chicago community areas and suburban Cook municipalities and townships',
    sandag_sra_2020: 'SANDAG 2020 Subregional Areas',
    phskc_hra_2020: 'Public Health – Seattle & King County Health Reporting Areas (2020)',
    harris_commissioner_precincts_2021: 'Harris County commissioner precincts (2021 plan)',
    chicago_ca_ccdph_districts: 'Chicago community areas and Cook County public health districts',
    sandag_sra_2020_msa: 'SANDAG 2020 Subregional Areas grouped into Major Statistical Areas',
    miamidade_minor_statistical_areas: 'Miami-Dade Minor Statistical Areas',
    nyc_dcp_cdta_2020: 'NYC DCP 2020 Community District Tabulation Areas',
    census_ccd_2020: 'Census 2020 county subdivisions (CCDs)',
    phskc_health_regions_2020: 'Public Health – Seattle & King County health regions (2020)',
    mtc_superdistricts_taz1454: 'MTC travel-model superdistricts',
    sacog_rad_2007: 'SACOG Regional Analysis Districts (2007)',
    census_cousub_2020: 'Census 2020 county subdivisions (towns and cities)',
    census_cousub_2020_mapc_icc: 'Census 2020 towns, grouped by MAPC Inner Core',
    phila_planning_districts: 'Philadelphia City Planning Commission planning districts',
    lodes_2024_louvain: 'Louvain on LODES 2024 commuting (no official division or Census county division fits)',
    whole_county: 'Whole county: no natural two-way split (spec rule 1)',
  };
  const GROUPS = [['hispanic_share', 'Hispanic', '--pl-g1'], ['nh_white_share', 'White', '--pl-g2'], ['nh_black_share', 'Black', '--pl-g3'],
    ['nh_asian_share', 'Asian', '--pl-g4'], ['nh_other_share', 'Other or multiple', '--pl-g5']];
  const mixBar = p => `<span class="pl-mix" role="img" aria-label="${GROUPS.map(g => g[1] + ' ' + pct(p[g[0]] || 0)).join(', ')}">` +
    GROUPS.map(g => `<span style="flex:${p[g[0]] || 0};background:var(${g[2]})"></span>`).join('') + '</span>';
  const STATE_NAMES = { AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado', CT: 'Connecticut',
    DE: 'Delaware', DC: 'District of Columbia', FL: 'Florida', GA: 'Georgia', HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana',
    IA: 'Iowa', KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan',
    MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire',
    NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio', OK: 'Oklahoma',
    OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina', SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas',
    UT: 'Utah', VT: 'Vermont', VA: 'Virginia', WA: 'Washington', WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming', PR: 'Puerto Rico' };

  const state = { view: 'm', shade: { c: 'work_inside', m: 'group', u: 'ind' }, lines: { c: false, m: false, u: true }, current: { c: null, m: null, u: 'US' },
    ind: { c: 'median_hh_income', m: 'median_hh_income', u: 'median_hh_income' }, sel: { c: null, m: null, u: null } };
  const us = { feats: null, byId: new Map(), states: [], loading: null, borders: null };
  const byCounty = new Map(), subByCounty = new Map();
  const metro = { cbsa: new Map(), subs: new Map(), order: [] };
  let lastPlace = null, countyOrder = [], shown = null, els = null, zoom = null, zoomT = null, W = 640, H = 560, ready = false, pending = null;
  const $ = id => document.getElementById(id);

  // ---------- DOM ----------
  function build() {
    const host = document.createElement('div');
    host.className = 'plv'; host.id = 'plv';
    host.innerHTML = `
      <div class="toolbar" role="toolbar" aria-label="Places controls">
        <div class="ctl"><span>View</span><div class="seg" id="pl-views" role="group" aria-label="Places view">${VIEWS.map(v => `<button type="button" data-v="${v[0]}" aria-pressed="false">${v[1]}</button>`).join('')}</div></div>
        <div class="ctl"><span id="pl-place-l">Metro area</span><select id="pl-place" aria-labelledby="pl-place-l"></select></div>
        <div class="ctl"><span id="pl-shade-l">Shade by</span><div class="seg" id="pl-shade" role="group" aria-labelledby="pl-shade-l"></div></div>
        <div class="ctl" id="pl-ind-f" style="display:none"><span id="pl-ind-l">Indicator</span><select id="pl-ind" aria-labelledby="pl-ind-l"></select></div>
        <label class="tog"><input type="checkbox" id="pl-lines"> <span id="pl-lines-t">County and piece lines</span></label>
      </div>
      <div class="app">
        <div class="mapwrap" id="pl-mapwrap">
          <div class="loading" id="pl-loading" role="status">Loading the atlas places…</div>
          <svg id="pl-map" role="img" aria-label="Map of the selected place"></svg>
          <div class="zoombox"><button type="button" id="pl-zin" aria-label="Zoom in">+</button><button type="button" id="pl-zout" aria-label="Zoom out">−</button><button type="button" id="pl-zreset" aria-label="Reset zoom" title="Reset zoom">⟲</button></div>
          <div class="legend" id="pl-legend"></div>
          <div class="tip" id="pl-tip" role="status"></div>
        </div>
        <aside class="panel" id="pl-panel" aria-live="polite">
          <div id="pl-head"></div>
          <div class="pl-tw"><table class="pl-t" id="pl-table"><thead id="pl-thead"></thead><tbody id="pl-rows"></tbody><tfoot id="pl-foot"></tfoot></table></div>
          <p class="note" id="pl-key"></p>
          <div id="pl-profile"></div>
          <p class="note" id="pl-src"></p>
        </aside>
      </div>`;
    const after = $('pv') || $('view');
    after.parentNode.insertBefore(host, after.nextSibling);
    els = { sel: d3.select('#pl-place'), map: d3.select('#pl-map'), rows: d3.select('#pl-rows'), foot: d3.select('#pl-foot'), head: d3.select('#pl-thead'),
      legend: d3.select('#pl-legend'), tip: $('pl-tip'), panel: $('pl-panel') };
    fmt = d3.format(','); fmtM = v => (v / 1e6).toFixed(2) + 'M'; pct = d3.format('.1%'); wi = v => v == null ? '—' : pct(v);
    zoom = d3.zoom().scaleExtent([1, 24]);
    els.map.call(zoom).on('dblclick.zoom', null);
    d3.select('#pl-zin').on('click', () => els.map.transition().duration(250).call(zoom.scaleBy, 2));
    d3.select('#pl-zout').on('click', () => els.map.transition().duration(250).call(zoom.scaleBy, 0.5));
    d3.select('#pl-zreset').on('click', () => els.map.transition().duration(250).call(zoom.transform, d3.zoomIdentity));
    d3.selectAll('#pl-views button').on('click', function () { setView(this.dataset.v); });
    d3.select('#pl-lines').on('change', function () { state.lines[state.view] = this.checked; controls(); redraw(); });
    els.sel.on('change', function () { state.current[state.view] = this.value; controls(); redraw(); });
    let rt = null;
    window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (visible()) redraw(); }, 150); });
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => setTimeout(() => visible() && redraw(), 0));
    new MutationObserver(() => visible() && redraw()).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  }
  const lgH = () => Math.min(H * 0.35, ($('pl-legend').offsetHeight || 110) + 24);
  const visible = () => ready && document.body.dataset.view === 'places';

  // GeoJSON rings are planar (RFC 7946); d3-geo wants spherical winding: exterior clockwise, holes counter-clockwise.
  function area(r) { let a = 0; for (let i = 0, n = r.length - 1; i < n; i++) a += r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1]; return a / 2; }
  function fixRing(r, outer) { const ccw = area(r) > 0; return (outer ? ccw : !ccw) ? r.slice().reverse() : r; }
  function rewind(g) {
    const poly = p => p.map((r, i) => fixRing(r, i === 0));
    if (g.type === 'Polygon') g.coordinates = poly(g.coordinates);
    else if (g.type === 'MultiPolygon') g.coordinates = g.coordinates.map(poly);
    return g;
  }
  // Frame the map on polygon parts that touch another feature; far islands (Catalina, San Clemente) would shrink everything else.
  function mainland(ps) {
    const parts = [];
    ps.forEach((f, i) => { const g = f.geometry; const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
      polys.forEach(c => { const xs = c[0].map(p => p[0]), ys = c[0].map(p => p[1]);
        parts.push({ i, c, b: [d3.min(xs), d3.min(ys), d3.max(xs), d3.max(ys)] }); }); });
    if (ps.length < 2) return { collection: { type: 'FeatureCollection', features: ps }, dropped: false };
    const m = 0.01, hit = (a, b) => a[0] - m <= b[2] && b[0] - m <= a[2] && a[1] - m <= b[3] && b[1] - m <= a[3];
    const keep = parts.filter(p => parts.some(q => q.i !== p.i && hit(p.b, q.b)));
    const use = keep.length ? keep : parts;
    return { collection: { type: 'MultiPolygon', coordinates: use.map(p => p.c) }, dropped: use.length < parts.length };
  }
  const seq = () => d3.interpolateRgbBasis(['--pl-seq-0', '--pl-seq-1', '--pl-seq-2', '--pl-seq-3', '--pl-seq-4', '--pl-seq-5'].map(tok));
  const ink = fill => d3.hsl(fill).l > 0.62 ? '#0b0b0b' : '#ffffff';
  const num = id => +id.slice(-2);
  const shortTitle = t => t.split(',')[0];

  // ---------- controls ----------
  function setPressed(sel, attr, val) { d3.selectAll(sel + ' button').attr('aria-pressed', function () { return String(this.dataset[attr] === val); }); }
  function controls() {
    const v = state.view, isM = v === 'm', isU = v === 'u';
    setPressed('#pl-views', 'v', v);
    $('pl-place-l').textContent = isU ? 'State' : isM ? 'Metro area' : 'County';
    $('pl-lines-t').textContent = isU ? 'State lines' : isM ? 'County and piece lines' : 'Subareas';
    $('pl-lines').checked = !!state.lines[v];
    $('pl-ind-f').style.display = !IND || state.shade[v] !== 'ind' ? 'none' : '';
    if (IND) {
      const isel = d3.select('#pl-ind');
      if (isel.selectAll('optgroup').empty()) {
        isel.selectAll('optgroup').data(groupsOf(IND.catalogue)).join('optgroup').attr('label', d => d[0])
          .selectAll('option').data(d => d[1]).join('option').attr('value', c => c.id).text(c => c.label);
        isel.on('change', function () { state.ind[state.view] = this.value; state.shade[state.view] = 'ind'; controls(); redraw(); });
      }
      isel.property('value', state.ind[v]);
    }
    const sh = d3.select('#pl-shade').selectAll('button').data(SHADES[v].filter(d => d[0] !== 'ind' || IND), d => d[0]).join('button').attr('type', 'button')
      .attr('aria-pressed', d => String(d[0] === state.shade[v])).on('click', (ev, d) => { state.shade[v] = d[0]; controls(); redraw(); });
    sh.text(d => d[0] === 'group' && isM && state.current.m && !metro.cbsa.get(state.current.m).big ? 'District' : d[1]);
    const order = isU ? us.states : isM ? metro.order : countyOrder;
    els.sel.selectAll('option').data(order, d => d.id).join('option').attr('value', d => d.id).text(d => d.label);
    if (state.current[v]) els.sel.property('value', state.current[v]);
  }
  // the catalogue by layer and group (measures.yaml): Context: Housing, Context: Base, Outcomes & Opportunity
  const LAYER = { context: 'Context', outcomes: 'Outcomes' };
  const groupLabel = c => c.layer === 'outcomes' ? c.group : `${LAYER[c.layer] || c.layer}: ${c.group}`;
  const groupsOf = cat => d3.groups(cat, groupLabel);
  function setView(v, id) {
    state.view = v; if (id) state.current[v] = id;
    if (!state.current[v]) state.current[v] = (v === 'm' ? metro.order : countyOrder)[0]?.id || null;
    controls();
    if (v === 'u' && !us.feats) loadUS(); else redraw();
  }
  function redraw() {
    if (!ready) return;
    const id = state.current[state.view]; if (!id) return;
    if (document.body.dataset.view === 'places') { try { history.replaceState(null, '', '#places-' + state.view + id); } catch (e) { } }
    if (lastPlace !== state.view + id) { lastPlace = state.view + id; els.panel.scrollTop = 0; }
    src();
    if (state.view === 'u') { if (us.feats && IND) drawUS(id); return; }
    state.view === 'm' ? drawMetro(id) : drawCounty(id);
  }
  function frame(feats, fitObj) {
    const box = $('pl-mapwrap').getBoundingClientRect();
    W = Math.max(320, Math.round(box.width)); H = Math.max(320, Math.round(box.height));
    els.map.attr('viewBox', `0 0 ${W} ${H}`);
    zoom.extent([[0, 0], [W, H]]).translateExtent([[0, 0], [W, H]]);
    els.map.selectAll('g').remove(); els.map.selectAll('defs').remove();
    els.map.append('defs').append('clipPath').attr('id', 'pl-frame').append('rect').attr('width', W).attr('height', H);
    els.tip.style.display = 'none';
    const fitTo = fitObj ? { collection: fitObj, dropped: false } : mainland(feats);
    // leave the legend's corner free: fit inside the area above it when the map is short, beside it otherwise
    const proj = d3.geoMercator().fitExtent([[16, 16], [W - 56, H - lgH()]], fitTo.collection);
    const root = els.map.append('g').attr('clip-path', 'url(#pl-frame)');
    const geo = root.append('g'), labels = root.append('g');
    const key = state.view + state.current[state.view] + W + 'x' + H;
    const apply = t => {
      geo.attr('transform', t);
      labels.selectAll('text').attr('transform', function () { const c = t.apply(this._c); return `translate(${c[0]},${c[1]})`; });
      zoomT = { key, t };
    };
    zoom.on('zoom', ev => apply(ev.transform));
    const t0 = zoomT && zoomT.key === key ? zoomT.t : d3.zoomIdentity;
    els.map.call(zoom.transform, t0);
    return { proj, path: d3.geoPath(proj), root: geo, labels, dropped: fitTo.dropped,
      place: sel => { sel.each(function (d) { this._c = d3.geoPath(proj).centroid(d); }); apply(zoomT && zoomT.key === key ? zoomT.t : t0); } };
  }
  // National colour classes: seven classes holding equal numbers of a national reference set, so one value gets one colour
  // in every view and area. Reference: all 3,315 atlas units for rates, ratios, medians and changes; for size-dependent
  // counts (and the geography measures), every area of the kind drawn (all districts, or all atlas units or pieces).
  const CLASSES = 7;
  function classScale(refVals) {
    const ip = seq(), cols = d3.range(CLASSES).map(i => ip(0.1 + 0.9 * i / (CLASSES - 1)));
    const q = d3.scaleQuantile().domain(refVals).range(cols);
    return { q, refVals, c: v => v == null ? tok('--nodata') : q(v) };
  }
  const REF_TEXT = { units: 'all 3,315 atlas units', districts: 'all 255 districts', pieces: 'all 157 county pieces' };
  function indScale(iid, level) {  // level drawn: "districts" or "units"
    const ref = catOf(iid).kind === 'count' ? level : 'units';
    return { ...classScale(Object.values(IND.levels[ref]).map(r => r[IDX.get(iid)]).filter(v => v != null)), ref };
  }
  function classLegend(label, sc, f, ref, dropped) {
    const v = sc.refVals, th = [d3.min(v), ...sc.q.quantiles(), d3.max(v)];
    els.legend.html(`<div class="lt">${esc(label)}</div>
      <div class="row pl-ramp">${sc.q.range().map((col, i) => `<span class="pl-sw" style="background:${col}" title="${esc(f(th[i]) + ' to ' + f(th[i + 1]))}"></span>`).join('')}
        <span class="pl-v">${esc(f(th[0]))} to ${esc(f(th[CLASSES]))}</span><span><span class="pl-sw" style="background:var(--nodata)"></span> no value</span></div>
      <div class="small">National classes: sevenths of ${REF_TEXT[ref]}. Hover a swatch for its range.${dropped ? ' Inhabited offshore islands lie outside this frame; their figures are in the table.' : ''}</div>`);
  }
  function place(ev, html) {
    const box = $('pl-mapwrap').getBoundingClientRect();
    els.tip.innerHTML = html; els.tip.style.display = 'block';
    const x = ev.clientX - box.left + 14, y = ev.clientY - box.top + 14, w = els.tip.offsetWidth, h = els.tip.offsetHeight;
    els.tip.style.left = Math.max(4, Math.min(x, box.width - w - 8)) + 'px';
    els.tip.style.top = Math.max(4, Math.min(y, box.height - h - 8)) + 'px';
  }
  function hover(id, key) {
    els.map.selectAll('path.pl-shape').classed('on', d => id != null && d.properties[key] === id).filter(d => id != null && d.properties[key] === id).raise();
    els.rows.selectAll('tr').classed('on', function () { return id != null && this.dataset.id === id; });
  }
  function head(title, chips, lede) {
    $('pl-head').innerHTML = `<h2>${esc(title)}</h2><div class="chips">${chips.join('')}</div>${lede ? `<p class="note">${lede}</p>` : ''}`;
  }
  const chip = (t, cls) => `<span class="chip${cls ? ' ' + cls : ''}">${esc(t)}</span>`;
  const shortLab = l => l.length > 22 ? l.slice(0, 20) + '…' : l;
  function pickScroll() { const p = $('pl-profile'); if (p && els.panel.scrollTop + 40 < p.offsetTop - 200) p.scrollIntoView({ behavior: 'smooth', block: 'start' }); }

  // ---------- metro view ----------
  // Subregions take categorical slots in ID order; past eight, a slot is reused by the subregion farthest from its holders.
  function groupColors(groups) {
    const slots = d3.range(1, 9).map(i => tok('--pl-c' + i)), out = new Map(), cent = new Map(), used = [];
    groups.forEach(g => cent.set(g.id, d3.geoCentroid({ type: 'FeatureCollection', features: g.feats })));
    groups.forEach((g, i) => {
      if (i < 8) { out.set(g.id, slots[i]); used[i] = [g.id]; return; }
      let best = 0, bd = -1;
      used.forEach((ids, s) => { const d = d3.min(ids, x => d3.geoDistance(cent.get(x), cent.get(g.id))); if (d > bd) { bd = d; best = s; } });
      out.set(g.id, slots[best]); used[best].push(g.id);
    });
    return out;
  }
  function drawMetro(cbsa) {
    const m = metro.cbsa.get(cbsa); if (!m) return;
    const ds = m.districts, big = m.big, shade = state.shade.m;
    const groups = big ? m.subregions.map(s => ({ id: s.properties.subregion_id, p: s.properties, feats: ds.filter(d => d.properties.subregion_id === s.properties.subregion_id) }))
                       : ds.map(d => ({ id: d.properties.district_id, p: d.properties, feats: [d] }));
    const gc = groupColors(groups);
    const gkey = big ? 'subregion_id' : 'district_id';
    const isInd = shade === 'ind' && IND, ic = isInd ? catOf(state.ind.m) : null;
    const val = d => isInd ? indVal('districts', d.properties.district_id, state.ind.m) : d.properties[shade];
    const sc = shade === 'group' ? null : isInd ? indScale(state.ind.m, 'districts')
      : { ...classScale([...metro.cbsa.values()].flatMap(x => x.districts.map(d => d.properties[shade])).filter(v => v != null)), ref: 'districts' };
    const fill = d => sc ? sc.c(val(d)) : gc.get(d.properties[gkey]);
    if (!state.sel.m || state.sel.m.cbsa !== cbsa) state.sel.m = { level: 'metros', id: cbsa, cbsa };
    const pick = (level, id) => { state.sel.m = { level, id, cbsa }; renderProfile(); pickScroll(); };

    const nView = ds.filter(d => d.properties.district_view).length;
    head(m.title, [chip(big ? 'Subregions and districts' : ds.length > 1 ? 'Districts' : 'Whole CBSA', 'k'), chip(`${fmtM(m.pop)} residents`),
      big ? chip(`${m.subregions.length} subregions`) : '', chip(`${ds.length} district${ds.length > 1 ? 's' : ''}${big ? `, ${nView} in the district view` : ''}`)],
      big ? 'Greyed districts are not in the district view: their subregion is under 1.5M, so the atlas reports the subregion instead.'
        : ds.length > 1 ? 'Mid-size metro area (1.0–2.5M): no subregions; the district view shows these districts.'
        : 'Mid-size metro area that yields a single district: both levels fall through to the CBSA.');

    const fr = frame(ds), { path, root, dropped } = fr;
    const g = root.append('g'), gu = root.append('g'), ge = root.append('g'), gl = fr.labels;
    g.selectAll('path').data(ds).join('path').attr('class', 'pl-shape').attr('d', path).attr('fill', fill)
      .on('pointerenter pointermove', (ev, d) => { hover(d.properties.district_id, 'district_id'); place(ev, metroTip(d)); })
      .on('pointerleave', () => { hover(null); els.tip.style.display = 'none'; })
      .on('click', (ev, d) => pick('districts', d.properties.district_id));
    if (state.lines.m && m.units.length) {
      gu.selectAll('path.pl-sub-halo').data(m.units).join('path').attr('class', 'pl-sub-halo').attr('d', path);
      gu.selectAll('path.pl-sub').data(m.units).join('path').attr('class', 'pl-sub').attr('d', path);
    }
    if (big) {
      ge.selectAll('path.pl-sr-halo').data(m.subregions).join('path').attr('class', 'pl-sr-halo').attr('d', path);
      ge.selectAll('path.pl-sr-edge').data(m.subregions).join('path').attr('class', 'pl-sr-edge').attr('d', path);
    }
    fr.place(gl.selectAll('text').data(ds).join('text').attr('class', 'pl-num')
      .attr('fill', d => ink(fill(d))).text(d => num(d.properties.district_id)));

    if (sc && isInd) classLegend(ic.label, sc, v => fmtInd(ic, v), sc.ref, dropped);
    else if (sc) classLegend(METRIC[shade].label + (shade === 'work_inside' ? ' district' : ''), sc, METRIC[shade].f, sc.ref, dropped);
    else {
      els.legend.html(`<div class="lt">${big ? 'Subregions and districts' : 'Districts'}</div>${big ? `<div class="row"><span class="sw"><i class="ln" style="background:var(--ink)"></i>Subregion boundary</span><span class="sw"><i class="ln" style="background:var(--surface);outline:1px solid var(--axis)"></i>District boundary</span></div>` : ''}
        <div class="small">Colour: ${big ? 'subregion' : 'district'}, matching the table. Numbers are district numbers (the last two digits of the ID).${dropped ? ' Inhabited offshore islands lie outside this frame; their figures are in the table.' : ''}</div>`);
    }
    if (state.lines.m) els.legend.append('div').attr('class', 'small').html(`<span class="sw"><i class="ln" style="background:none;border-top:1.5px dashed var(--ink)"></i>Counties and county pieces</span>`);

    const icol = (level, id) => isInd ? `<td class="n">${fmtInd(ic, indVal(level, id, state.ind.m))}</td>` : '';
    els.head.html(`<tr><th>#</th><th>${big ? 'Subregion / district' : 'District'}</th><th class="n">2025</th><th class="n">Work inside</th>${isInd ? `<th class="n" title="${esc(ic.label)}">${esc(shortLab(ic.label))}</th>` : '<th class="n">Units</th>'}</tr>`);
    const rows = [];
    if (big) for (const gr of groups) {
      rows.push({ kind: 'sr', p: gr.p, color: gc.get(gr.id), id: gr.id });
      gr.feats.forEach(d => rows.push({ kind: 'dd', p: d.properties, color: fill(d), id: d.properties.district_id, muted: !d.properties.district_view }));
    } else ds.forEach(d => rows.push({ kind: 'd', p: d.properties, color: fill(d), id: d.properties.district_id, muted: !d.properties.district_view }));
    els.rows.selectAll('tr').remove();
    els.rows.selectAll('tr').data(rows).join('tr').attr('class', r => r.kind + (r.muted ? ' muted' : '')).attr('data-id', r => r.id)
      .on('pointerenter', (ev, r) => r.kind === 'sr' ? hover(r.id, 'subregion_id') : hover(r.id, 'district_id'))
      .on('pointerleave', () => hover(null))
      .on('click', (ev, r) => pick(r.kind === 'sr' ? 'subregions' : 'districts', r.id))
      .html(r => {
        const p = r.p;
        if (r.kind === 'sr') {
          const view = p.district_view ? `${p.districts} districts, in the district view` : `${p.districts} district${p.districts > 1 ? 's' : ''}; district view falls through to the subregion`;
          return `<td><span class="pl-badge" style="background:${r.color};color:${ink(r.color)}">S${num(p.subregion_id)}</span></td>
            <td>${esc(p.name)}<span class="pl-id">${p.subregion_id} · ${view}</span></td><td class="n">${fmtM(p.pop2025)}</td><td class="n">${wi(p.work_inside)}</td>${isInd ? icol('subregions', r.id) : `<td class="n">${p.units}</td>`}`;
        }
        return `<td><span class="pl-badge" style="background:${r.color};color:${ink(r.color)}">${num(p.district_id)}</span></td>
          <td>${esc(p.name)}<span class="pl-id">${p.district_id}${p.units > 1 ? ' · ' + esc(p.members.split('; ').join(', ')) : ''}</span></td>
          <td class="n">${fmtM(p.pop2025)}</td><td class="n">${wi(p.work_inside)}</td>${isInd ? icol('districts', r.id) : `<td class="n">${p.units}</td>`}`;
      });
    $('pl-key').textContent = 'Click a district on the map, a subregion or district row, or the total row for its profile. Colours are national classes, the same in every metro area. Shapes are dissolved atlas units; no basemap. Scroll, pinch or use + and − to zoom; drag to pan.';
    els.foot.html(`<tr class="tot"><td></td><td>${cbsa === '72999' ? 'Region' : 'CBSA'} total</td><td class="n">${fmtM(m.pop)}</td><td></td>${isInd ? icol('metros', cbsa) : `<td class="n">${d3.sum(ds, d => d.properties.units)}</td>`}</tr>`);
    els.foot.select('tr').on('click', () => pick('metros', cbsa));
    renderProfile();
  }
  function metroTip(d) {
    const p = d.properties, s = p.subregion_id && metro.subs.get(p.subregion_id);
    return `<b>${num(p.district_id)}. ${esc(p.name)}</b><div class="m">${p.district_id}${s ? ` · subregion S${num(s.subregion_id)}, ${esc(s.name)}` : ''}</div>
      <div>Residents 2025 <span class="v">${fmtM(p.pop2025)}</span> · work inside <span class="v">${wi(p.work_inside)}</span> · ${p.units} unit${p.units > 1 ? 's' : ''}</div>
      ${state.shade.m === 'ind' && IND ? `<div>${esc(catOf(state.ind.m).label)}: <span class="v">${fmtInd(catOf(state.ind.m), indVal('districts', p.district_id, state.ind.m))}</span></div>` : ''}
      ${p.units > 1 ? `<div class="m">${esc(p.members.split('; ').join(', '))}</div>` : ''}
      <div class="m">${p.district_view ? 'In the district view.' : s ? 'Not in the district view: subregion under 1.5M.' : 'Single district: falls through to the CBSA.'}</div>`;
  }

  // ---------- county pieces view ----------
  function drawCounty(fips) {
    const ps = byCounty.get(fips); if (!ps) return;
    const metric = state.shade.c, showSub = state.lines.c;
    const first = ps[0].properties;
    const official = first.method === 'official', whole = first.method === 'whole';
    const sc0 = subByCounty.get(fips);
    head(first.county, [chip(whole ? 'Whole county' : official ? 'Official division' : 'Inferred, Louvain', official || whole ? 'k' : 'est'),
      chip(`${ps.length} piece${ps.length > 1 ? 's' : ''}`), chip(`${fmtM(d3.sum(ps, d => d.properties.pop2025))} residents`), sc0 ? chip(`${sc0.length} subareas`) : ''],
      `Source: ${esc(SOURCE[first.source_id] || first.source_id.replaceAll('_', ' '))}. LODES ${first.lodes_year}.`);

    const fr = frame(ps), { path, root, dropped } = fr;
    const isInd = metric === 'ind' && IND, ic = isInd ? catOf(state.ind.c) : null;
    const val = p => isInd ? indVal('units', p.properties.piece_id, state.ind.c) : p.properties[metric];
    const sc = isInd ? indScale(state.ind.c, 'units')
      : { ...classScale([...byCounty.values()].flat().map(p => p.properties[metric]).filter(v => v != null)), ref: 'pieces' };
    const fill = p => sc.c(val(p));
    if (!state.sel.c || state.sel.c.fips !== fips) state.sel.c = { level: ps.length > 1 ? 'counties' : 'pieces', id: ps.length > 1 ? fips : ps[0].properties.piece_id, fips };
    const pick = (level, id) => { state.sel.c = { level, id, fips }; renderProfile(); pickScroll(); };
    const g = root.append('g'), gs = root.append('g'), gl = fr.labels;
    g.selectAll('path').data(ps, d => d.properties.piece_id).join('path')
      .attr('class', 'pl-shape').attr('d', path).attr('fill', fill)
      .on('pointerenter pointermove', (ev, d) => { hover(d.properties.piece_id, 'piece_id'); place(ev, pieceTip(ev, d)); })
      .on('pointerleave', () => { hover(null); els.tip.style.display = 'none'; })
      .on('click', (ev, d) => pick('pieces', d.properties.piece_id));
    const subs = subByCounty.get(fips) || [];
    shown = { path, geo: root, subs: showSub ? subs : [] };
    if (showSub) {
      gs.selectAll('path.pl-sub-halo').data(subs).join('path').attr('class', 'pl-sub-halo').attr('d', path);
      gs.selectAll('path.pl-sub').data(subs).join('path').attr('class', 'pl-sub').attr('d', path);
    }
    fr.place(gl.selectAll('text').data(ps).join('text').attr('class', 'pl-num')
      .attr('fill', d => ink(fill(d))).text(d => num(d.properties.piece_id)));
    if (isInd) classLegend(ic.label, sc, v => fmtInd(ic, v), sc.ref, dropped);
    else classLegend(metric === 'work_inside' ? 'Work inside piece' : METRIC[metric].label, sc, METRIC[metric].f, sc.ref, dropped);
    if (showSub) els.legend.append('div').attr('class', 'small').html(`<span class="sw"><i class="ln" style="background:none;border-top:1.5px dashed var(--ink)"></i>Subareas, cut along 2020 PUMA lines</span>`);

    const icol = (level, id) => isInd ? `<td class="n">${fmtInd(ic, indVal(level, id, state.ind.c))}</td>` : '';
    els.head.html(`<tr><th>#</th><th>Piece</th><th class="n">2025</th><th class="n">Jobs</th><th class="n">Work inside</th>${isInd ? `<th class="n" title="${esc(ic.label)}">${esc(shortLab(ic.label))}</th>` : '<th>Population mix</th>'}</tr>`);
    els.rows.selectAll('tr').remove();
    els.rows.selectAll('tr').data(ps).join('tr').attr('data-id', d => d.properties.piece_id)
      .on('pointerenter', (ev, d) => hover(d.properties.piece_id, 'piece_id')).on('pointerleave', () => hover(null))
      .on('click', (ev, d) => pick('pieces', d.properties.piece_id))
      .html(d => { const p = d.properties, f = fill(d);
        return `<td><span class="pl-badge" style="background:${f};color:${ink(f)}">${num(p.piece_id)}</span></td>
          <td>${esc(p.name)}<span class="pl-id">${p.piece_id}${p.components ? ' · ' + esc(p.components) : ''}</span></td><td class="n">${fmtM(p.pop2025)}</td>
          <td class="n">${fmt(p.jobs_lodes)}</td><td class="n">${wi(p.work_inside)}</td>${isInd ? icol('units', p.piece_id) : `<td>${mixBar(p)}</td>`}`; });
    $('pl-key').innerHTML = (isInd ? '' : 'Population mix, 2020 census (non-Hispanic groups by race): ' + GROUPS.map(g => `<span class="pl-mk"><i style="background:var(${g[2]})"></i>${g[1]}</span>`).join(' ') + '. ')
      + 'Click a piece on the map or in the table, or the county total, for its profile. Colours are national classes, the same in every county and in the United States view. Boundaries are dissolved 2020 tracts, clipped to the shoreline.';
    const sum = k => d3.sum(ps, d => d.properties[k]);
    els.foot.html(`<tr class="tot"><td></td><td>County total</td><td class="n">${fmtM(sum('pop2025'))}</td><td class="n">${fmt(sum('jobs_lodes'))}</td><td></td>${isInd && ps.length > 1 ? icol('counties', fips) : '<td></td>'}</tr>`);
    if (ps.length > 1) els.foot.select('tr').on('click', () => pick('counties', fips));
    renderProfile();
  }
  function pieceTip(ev, d) {
    const p = d.properties;
    return `<b>${num(p.piece_id)}. ${esc(p.name)}</b>${p.components ? `<div class="m">${esc(p.components)}</div>` : ''}
      <div>Residents 2025 <span class="v">${fmtM(p.pop2025)}</span> (2020: <span class="v">${fmt(p.pop2020)}</span>)</div>
      <div>Jobs <span class="v">${fmt(p.jobs_lodes)}</span> · work inside <span class="v">${wi(p.work_inside)}</span></div>
      ${state.shade.c === 'ind' && IND ? `<div>${esc(catOf(state.ind.c).label)}: <span class="v">${fmtInd(catOf(state.ind.c), indVal('units', p.piece_id, state.ind.c))}</span></div>` : ''}
      <div class="m">${GROUPS.map(g => `${g[1]} ${pct(p[g[0]] || 0)}`).join(' · ')}</div>${subTip(ev)}`;
  }
  function subTip(ev) {  // the subarea under the pointer, when subareas are shown
    if (!shown || !shown.subs.length) return '';
    const [x, y] = d3.pointer(ev, shown.geo.node()), ll = shown.path.projection().invert([x, y]);
    const s = ll && shown.subs.find(f => d3.geoContains(f, ll));
    if (!s) return '';
    const q = s.properties;
    return `<div class="m" style="border-top:1px solid var(--hair);margin-top:6px;padding-top:6px"><b>${esc(q.name)}</b><br>Subarea ${q.subarea_id} · ${fmt(q.pop2020)} residents (2020) · ${q.kind === 'puma' ? 'exact PUMA ' + q.puma_geoid : 'part of PUMA ' + q.puma_geoid}</div>`;
  }

  // ---------- United States view ----------
  // Every atlas unit (us_units.geojson; state borders us_states.geojson). Colours are sevenths of all 3,315 units, so every state view matches the US.
  function loadUS() {
    if (us.loading) return;
    els.rows.html(`<tr><td colspan="4" class="pl-status">Loading the US units…</td></tr>`);
    us.loading = Promise.all([d3.json(D + 'us_units.geojson'), d3.json(D + 'us_states.geojson')]).then(([uj, sj]) => {
      us.feats = uj.features;
      us.feats.forEach(f => rewind(f.geometry));
      us.byId = new Map(us.feats.map(f => [f.properties.id, f]));
      us.borders = sj.type === 'FeatureCollection' ? { type: 'GeometryCollection', geometries: sj.features.map(f => f.geometry) } : sj;
      const n = d3.rollup(us.feats, v => v.length, f => f.properties.state);
      us.states = [{ id: 'US', label: `All of the US · ${fmt(us.feats.length)} units` }].concat([...n.keys()]
        .sort((a, b) => STATE_NAMES[a].localeCompare(STATE_NAMES[b])).map(k => ({ id: k, label: `${STATE_NAMES[k]} · ${n.get(k)} unit${n.get(k) > 1 ? 's' : ''}` })));
      if (state.view === 'u') { controls(); redraw(); }
    }).catch(err => { us.loading = null; els.rows.html(`<tr><td colspan="4" class="pl-status">Could not load the US units (${esc(err.message)}).</td></tr>`); });
  }
  const unitTitle = p => p.piece ? p.name : `${p.name}, ${STATE_NAMES[p.state]}`;
  function drawUS(st) {
    const iid = state.ind.u, c = catOf(iid), all = us.feats;
    const feats = st === 'US' ? all : all.filter(f => f.properties.state === st);
    if (!feats.length) return;
    const val = f => indVal('units', f.properties.id, iid);
    const allVals = all.map(val).filter(v => v != null);
    const sc = indScale(iid, 'units');
    const fill = f => sc.c(val(f));
    if (!state.sel.u || (st !== 'US' && state.sel.u.level === 'units' && us.byId.get(state.sel.u.id)?.properties.state !== st))
      state.sel.u = { level: 'us', id: 'US' };
    const pick = id => { state.sel.u = { level: 'units', id }; renderProfile(); pickScroll(); };
    const nNull = feats.filter(f => val(f) == null).length;
    head(st === 'US' ? 'United States' : STATE_NAMES[st], [chip(`${fmt(feats.length)} atlas units`, 'k'), chip(`${feats.filter(f => f.properties.piece).length} county pieces`),
      nNull ? chip(`${nNull} without a value`, 'est') : ''], st === 'US' ? 'The 3,158 whole counties and county-equivalents (Puerto Rico’s municipios included) and the 157 pieces of the largest counties. Pick a state to zoom in.' : '');

    // projections: Albers USA (Alaska and Hawaii inset) plus a Puerto Rico inset; a single state gets its own fit
    const fr = frame(feats, feats[0].geometry), root = fr.root;
    let path, bpath;
    const fc = fs => ({ type: 'FeatureCollection', features: fs });
    if (st === 'US') {
      const main = feats.filter(f => f.properties.state !== 'PR'), pr = feats.filter(f => f.properties.state === 'PR');
      const pa = d3.geoAlbersUsa().fitExtent([[16, 16], [W - 56, H - 64]], fc(main));
      const pp = d3.geoMercator().fitExtent([[W - 170, H - 62], [W - 56, H - 16]], fc(pr));
      const gA = d3.geoPath(pa), gP = d3.geoPath(pp);
      path = f => f.properties.state === 'PR' ? gP(f) : gA(f); bpath = gA;
    } else {
      const proj = st === 'AK' ? d3.geoConicEqualArea().rotate([154, 0]).center([0, 62]).parallels([55, 65]) : d3.geoMercator();
      proj.fitExtent([[16, 16], [W - 56, H - lgH()]], fc(feats));
      path = bpath = d3.geoPath(proj);
    }
    root.append('g').selectAll('path').data(feats).join('path').attr('class', 'pl-shape us').attr('d', path).attr('fill', fill)
      .on('pointerenter pointermove', (ev, f) => { hover(f.properties.id, 'id'); place(ev, usTip(f, c)); })
      .on('pointerleave', () => { hover(null); els.tip.style.display = 'none'; })
      .on('click', (ev, f) => pick(f.properties.id));
    if (state.lines.u) root.append('path').attr('class', 'pl-st-line').attr('d', bpath(us.borders));
    if (st === 'US') root.append('text').attr('class', 'pl-inset').attr('x', W - 170).attr('y', H - 66).text('Puerto Rico');

    classLegend(c.label, sc, v => fmtInd(c, v), sc.ref, false);

    // table: highest and lowest units in view (all of them for a small state)
    const ranked = feats.map(f => ({ f, v: val(f) })).filter(d => d.v != null).sort((a, b) => b.v - a.v);
    const groups = ranked.length <= 20 ? [['All units, highest first', ranked]] : [['Highest', ranked.slice(0, 10)], ['Lowest', ranked.slice(-10)]];
    els.head.html(`<tr><th>#</th><th>Atlas unit</th><th class="n" title="${esc(c.label)}">${esc(shortLab(c.label))}</th><th class="n">US rank</th></tr>`);
    const rows = [];
    for (const [label, ds] of groups) {
      rows.push({ kind: 'sr', label });
      ds.forEach(d => rows.push({ kind: 'u', d, i: ranked.indexOf(d) + 1 }));
    }
    els.rows.selectAll('tr').remove();
    els.rows.selectAll('tr').data(rows).join('tr').attr('class', r => r.kind === 'sr' ? 'sr' : '').attr('data-id', r => r.d ? r.d.f.properties.id : null)
      .on('pointerenter', (ev, r) => r.d && hover(r.d.f.properties.id, 'id')).on('pointerleave', () => hover(null))
      .on('click', (ev, r) => r.d && pick(r.d.f.properties.id))
      .html(r => {
        if (r.kind === 'sr') return `<td></td><td>${r.label}</td><td></td><td></td>`;
        const p = r.d.f.properties, rk = rankOf('units', iid, r.d.v);
        return `<td class="n s">${fmt(r.i)}</td><td>${esc(unitTitle(p))}<span class="pl-id">${p.id}${p.piece ? ' · county piece' : ''}</span></td>
          <td class="n">${fmtInd(c, r.d.v)}</td><td class="n">${ord(rk.r)} of ${fmt(rk.n)}</td>`;
      });
    els.foot.html(st === 'US' ? `<tr><td></td><td>United States</td><td class="n">${fmtInd(c, IND.us[IDX.get(iid)])}</td><td></td></tr>` : '');
    $('pl-key').textContent = `# counts within ${st === 'US' ? 'the US' : STATE_NAMES[st]}; US rank is among all ${fmt(allVals.length)} atlas units with a value, highest first. Click a row or a unit for its profile. Colours are national classes, the same in every state and in the metro and county views. Alaska and Hawaii are inset, Puerto Rico at bottom right; shapes are simplified for this view.`;
    renderProfile();
  }
  function usTip(f, c) {
    const p = f.properties, v = indVal('units', p.id, c.id), rk = rankOf('units', c.id, v), m = p.cbsa && metro.cbsa.get(p.cbsa);
    return `<b>${esc(unitTitle(p))}</b><div class="m">${p.id}${p.piece ? ' · county piece' : ''}${m ? ' · ' + esc(shortTitle(m.title)) : ''}</div>
      <div>${esc(c.label)}: <span class="v">${fmtInd(c, v)}</span>${rk ? ` · ${ord(rk.r)} of ${fmt(rk.n)}` : ''}</div>
      <div>Residents 2025 <span class="v">${fmtInd(catOf('pop2025'), indVal('units', p.id, 'pop2025'))}</span></div>`;
  }

  // ---------- area profile ----------
  // The selected area's 46 indicators by layer and group, against its metro (or county) and the US, ranked among its peers.
  function renderProfile() {
    if (!IND) { $('pl-profile').innerHTML = '<p class="note">Loading the atlas indicators…</p>'; return; }
    const v = state.view, sel = state.sel[v]; if (!sel) return;
    const lvl = sel.level === 'pieces' ? 'units' : sel.level, row = sel.level === 'us' ? IND.us : IND.levels[lvl][sel.id];
    let title, sub, comp = null; const links = [];
    if (v === 'u') {
      if (sel.level === 'us') { title = 'United States'; sub = 'The 50 states, DC and Puerto Rico (BEA figures without Puerto Rico; QCEW from BLS’s national total)'; }
      else {
        const p = us.byId.get(sel.id).properties, m = p.cbsa && metro.cbsa.get(p.cbsa);
        title = unitTitle(p);
        sub = `${p.piece ? `County piece ${p.id} of ${STATE_NAMES[p.state]}’s county ${p.county}` : `County ${p.id}`} · ${m ? (p.cbsa === '72999' ? 'in ' : 'in metro area ') + m.title : 'outside the 58 metro areas'}`;
        if (m) { comp = [p.cbsa === '72999' ? 'Region' : 'Metro', 'metros', p.cbsa]; links.push(['m', p.cbsa, `Open ${shortTitle(m.title)} in the metro view`]); }
        if (byCounty.has(p.county)) links.push(['c', p.county, 'Open its county in the pieces view']);
      }
    } else if (v === 'm') {
      const m = metro.cbsa.get(sel.cbsa), rest = sel.cbsa === '72999', within = [rest ? 'Region' : 'Metro', 'metros', sel.cbsa];
      if (sel.level === 'districts') {
        const d = m.districts.find(x => x.properties.district_id === sel.id).properties, s = d.subregion_id && metro.subs.get(d.subregion_id);
        title = d.name; sub = `District ${d.district_id}${s ? ` · subregion S${num(s.subregion_id)}, ${s.name}` : ''} · ${m.title}`; comp = within;
      } else if (sel.level === 'subregions') {
        title = metro.subs.get(sel.id).name; sub = `Subregion ${sel.id} · ${m.title}`; comp = within;
      } else {
        title = m.title; sub = rest ? 'Region, not an OMB metro area: Puerto Rico’s municipios outside San Juan-Bayamón-Caguas' : `Metro area, CBSA ${sel.cbsa}`;
      }
    } else {
      const ps = byCounty.get(sel.fips), first = ps[0].properties;
      if (sel.level === 'pieces') {
        const p = ps.find(x => x.properties.piece_id === sel.id).properties;
        title = p.name; sub = `County piece ${p.piece_id} · ${first.county}${ps.length === 1 ? ' (kept whole)' : ''}`;
        if (ps.length > 1) comp = ['County', 'counties', sel.fips];
      } else { title = first.county; sub = `County of ${ps.length} pieces (their sum)`; }
    }
    const cur = state.shade[v] === 'ind' ? state.ind[v] : null;
    const TT = { official: 'Official: published for this area by the source agency, or reproduced exactly', derived: 'Derived: exact sums of official figures for smaller areas', estimated: 'Estimated: involves a model or allocation' };
    const isUS = sel.level === 'us', rows = [], ncol = (comp ? 5 : 4) - (isUS ? 1 : 0);
    for (const [grp, cs] of groupsOf(IND.catalogue.map((c, i) => ({ ...c, i })))) {
      rows.push(`<tr class="theme"><td colspan="${ncol}">${esc(grp)}</td></tr>`);
      for (const c of cs) {
        const i = c.i, x = row ? row[i] : null, rk = sel.level === 'us' ? null : rankOf(sel.level, c.id, x);
        const t = x == null ? null : tierOf(c, sel.level, sel.id);
        rows.push(`<tr data-ind="${c.id}" class="${c.id === cur ? 'cur' : ''}" title="${esc(c.source + ', ' + c.year)}">
          <td>${esc(c.label)}</td><td class="n"><span class="pl-tier ${t || ''}" title="${t ? esc(TT[t]) : ''}">${fmtInd(c, x)}</span></td>${comp ? `<td class="n s">${fmtInd(c, indVal(comp[1], comp[2], c.id))}</td>` : ''}
          ${isUS ? '' : `<td class="n s">${fmtInd(c, IND.us[i])}</td>`}<td class="n s">${rk ? `${ord(rk.r)}<span class="pl-of">/${fmt(rk.n)}</span>` : '—'}</td></tr>`);
      }
    }
    const how = v === 'u' ? 'Click a unit on the map or in the table' : v === 'm' ? 'Click a district, a subregion or district row, or the total row' : 'Click a piece on the map or in the table, or the county total';
    const lk = links.filter(l => l[2]);
    $('pl-profile').innerHTML = `<h3>Profile</h3><h2 class="pl-pt">${esc(title)}</h2><p class="full">${esc(sub)}</p>
      ${lk.length ? `<div class="pl-links">${lk.map(l => `<button type="button" class="pvbtn" data-v="${l[0]}" data-id="${l[1]}">${esc(l[2])}</button>`).join('')}</div>` : ''}
      <p class="note">${how} to see its profile; click an indicator to shade the map by it.${sel.level === 'us' ? '' : ` Rank: highest value first, among all ${PEERS[sel.level]} in the atlas.`}
        Tier: <span class="pl-tier derived">dotted</span> values are derived, <span class="pl-tier estimated">dashed</span> ones estimated; the rest are official.</p>
      <div class="pl-tw"><table class="pl-t pl-prof"><thead><tr><th>Indicator</th><th class="n">This area</th>${comp ? `<th class="n">${comp[0]}</th>` : ''}${isUS ? '' : '<th class="n">US</th>'}<th class="n">Rank</th></tr></thead>
      <tbody>${rows.join('')}</tbody></table></div>`;
    d3.selectAll('#pl-profile tbody tr[data-ind]').on('click', function () { state.ind[v] = this.dataset.ind; state.shade[v] = 'ind'; controls(); redraw(); });
    d3.selectAll('#pl-profile .pl-links button').on('click', function () { setView(this.dataset.v, this.dataset.id); els.panel.scrollTop = 0; });
  }
  function src() {
    const v = state.view;
    $('pl-src').innerHTML = 'Indicators: 46 per area from additive atlas-unit counts (rates are summed numerators over summed denominators; medians are estimated from summed brackets), organised by the atlas’s layers: Context (Base, Housing) and Outcomes. Sources: Census 2020 and Vintage 2025 (sub-county 2025 estimates for pieces); ACS 2020–2024 five-year, summed from tracts; BLS QCEW 2024; BEA 2024 (no Puerto Rico). Blank: withheld at the county by BLS or BEA, or not covered. ' +
      (v === 'm' ? 'Metro areas: the 57 CBSAs of 1.0M+ residents (OMB July 2023) and the rest of Puerto Rico as one region. Districts (0.35–1.5M) are unions of atlas units; subregions (0.6–3.5M) exist only in the 26 CBSAs of 2.5M+. Work inside: employed residents whose job is in the same area (LEHD LODES 2024, Michigan 2021; Puerto Rico: ACS 2016–2020 county-to-county flows).'
        : v === 'c' ? 'County pieces (release 1.4): the 64 counties of 0.92M+ split into pieces of about 0.8M built from 2020 tracts; official pieces follow each county’s planning or statistical division, inferred ones come from Louvain on LODES 2024 commuting (in-state jobs only).'
        : 'United States: the 3,315 atlas units, simplified topology-aware (8% of vertices kept).');
  }

  // ---------- loading and entry ----------
  function parse(h) {
    const m = /^places-(?:([mc])(\d+)|u([A-Z]{2}))$/.exec(h || '');
    if (!m) return null;
    if (m[3]) return ['u', m[3]];
    return (m[1] === 'm' ? metro.cbsa.has(m[2]) : byCounty.has(m[2])) ? [m[1], m[2]] : null;
  }
  function apply(h) {
    const p = parse(h);
    if (p) setView(p[0], p[1]);
    else if (!state.current.m) setView('m');
    else { controls(); redraw(); }
  }
  function load() {
    Promise.all([d3.json(D + 'districts.geojson'), d3.json(D + 'subregions.geojson'), d3.json(D + 'pieces.geojson')]).then(([dj, sj, pj]) => {
      for (const f of dj.features) {
        rewind(f.geometry); const p = f.properties, c = p.cbsa;
        if (!metro.cbsa.has(c)) metro.cbsa.set(c, { title: p.cbsa_title, districts: [], subregions: [], units: [], pop: 0 });
        const m = metro.cbsa.get(c); m.districts.push(f); m.pop += p.pop2025;
      }
      for (const f of sj.features) { rewind(f.geometry); metro.cbsa.get(f.properties.cbsa).subregions.push(f); metro.subs.set(f.properties.subregion_id, f.properties); }
      for (const m of metro.cbsa.values()) {
        m.big = m.subregions.length > 0;
        m.districts.sort((a, b) => a.properties.district_id.localeCompare(b.properties.district_id));
        m.subregions.sort((a, b) => a.properties.subregion_id.localeCompare(b.properties.subregion_id));
      }
      metro.order = [...metro.cbsa.entries()].sort((a, b) => b[1].pop - a[1].pop).map(([id, m]) => ({ id,
        label: `${shortTitle(m.title)} · ${fmtM(m.pop)} · ${m.big ? m.subregions.length + ' subregions, ' : ''}${m.districts.length} district${m.districts.length > 1 ? 's' : ''}` }));
      for (const f of pj.features) { rewind(f.geometry); const c = f.properties.county_fips; if (!byCounty.has(c)) byCounty.set(c, []); byCounty.get(c).push(f); }
      for (const ps of byCounty.values()) ps.sort((a, b) => a.properties.piece_id.localeCompare(b.properties.piece_id));
      countyOrder = [...byCounty.entries()].sort((a, b) => d3.sum(b[1], d => d.properties.pop2025) - d3.sum(a[1], d => d.properties.pop2025))
        .map(([id, ps]) => ({ id, label: `${ps[0].properties.county} · ${(d3.sum(ps, x => x.properties.pop2025) / 1e6).toFixed(2)}M · ${ps.length} piece${ps.length > 1 ? 's' : ''}` }));
      ready = true; $('pl-loading').remove();
      apply(pending); pending = null;
      d3.json(D + 'indicators.json').then(j => {
        IND = j; j.catalogue.forEach((c, i) => IDX.set(c.id, i));
        WP = Object.fromEntries(Object.entries(j.with_pieces || {}).map(([k, v]) => [k, new Set(v)]));
        controls(); if (visible()) redraw(); else renderProfile();
      }).catch(err => { $('pl-profile').innerHTML = `<p class="note">Could not load the atlas indicators (${esc(err.message)}).</p>`; });
      d3.json(D + 'metro_units.geojson').then(uj => {
        for (const f of uj.features) { rewind(f.geometry); const m = metro.cbsa.get(f.properties.cbsa); if (m) m.units.push(f); }
        if (visible() && state.view === 'm' && state.lines.m) redraw();
      }).catch(() => { });
      d3.json(D + 'subareas.geojson').then(sj2 => {
        for (const f of sj2.features) { rewind(f.geometry); const c = f.properties.county_fips; if (!subByCounty.has(c)) subByCounty.set(c, []); subByCounty.get(c).push(f); }
        if (visible() && state.view === 'c') redraw();
      }).catch(() => { });
    }).catch(err => { const l = $('pl-loading'); if (l) l.textContent = 'The places data could not be loaded: ' + err.message; });
  }
  window.PlacesView = {
    show(hash) {
      if (!els) { build(); pending = hash; load(); return; }
      if (!ready) { pending = hash; return; }
      apply(hash);
    },
  };
})();
