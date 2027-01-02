// Metro Viewer: one metro area at a time, drilled down from the metro to its subregions, districts, sub-districts
// (geography release 3.0: whole towns and city parts of about 100-150k, within districts; the "subarea" level in this code)
// and community areas (official neighbourhoods, towns or like tracts grouped, mostly 10,000-35,000 residents, inside
// sub-districts and atlas units; loaded per metro from
// data/places/communities/<cbsa>.json, regions/atlas/build_community_files.py). Every area has a profile: the 82 Context and Outcomes indicators
// (data/places/indicators.json, from regions/atlas/measures.yaml) and every pillar's points, summed from atlas units
// (js/atlas-geo.js), each ranked among all areas of its kind in the atlas and marked with its tier.
// Called by js/atlas.js: window.MetroView.show(hash); hash "metro", "metro-<CBSA>" or "metro-<CBSA>-<level>[-<area id>]".
(() => {
  const D = 'data/places/';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const css = () => getComputedStyle(document.documentElement), tok = n => css().getPropertyValue(n).trim();
  const getJSON = p => fetch(p).then(r => { if (!r.ok) throw new Error(p + ': ' + r.status); return r.json(); });
  let fmt, fmtM, pct, f2;
  const LEVELS = [['metro', 'Metros'], ['subregion', 'Sub-Metros'], ['district', 'Districts'], ['unit', 'Atlas units'], ['subarea', 'Sub-districts'], ['community', 'Community areas']];
  const LNAMES = { metro: 'Metro areas', subregion: 'Sub-metros', district: 'Districts', unit: 'Atlas units', subarea: 'Sub-districts', community: 'Community areas' };
  const LNAME = { metro: 'Metro area', subregion: 'Sub-Metro', district: 'District', unit: 'Atlas unit', subarea: 'Sub-district', community: 'Community area' };
  const IND_LEVEL = { metro: 'metros', subregion: 'subregions', district: 'districts', unit: 'units', subarea: 'subareas', community: 'communities' };
  const PEERS = { csas: 'combined statistical areas (CSAs) holding a metro area the viewer covers (76)', metros: 'metro areas', subregions: 'sub-metros', districts: 'districts', units: 'atlas units', subareas: 'sub-districts (whole towns and city parts within districts, 2,173 in the 111 metro areas outside Puerto Rico)', communities: 'community areas (13,681 in the 111 metro areas outside Puerto Rico)' };
  const NO_COMM = new Set(['41980', '72999']);   // Puerto Rico: no community areas
  // point pillars in the profile (registry ids), with the field holding their points
  const PILLARS = [['cpi', 'Corporate Power', 'cp'], ['labor', 'Talent', 'pts'], ['tech', 'Technology & Information', 'pts'], ['infrastructure', 'Infrastructure & Logistics', 'pts'],
    ['tourism', 'Tourism, Culture & Recreation', 'pts'], ['industrial', 'Manufacturing', 'pts'], ['energy', 'Energy & Resources', 'pts'], ['professional', 'Professional Services', 'pts'], ['public', 'Government & Defense', 'pts'], ['finance', 'Finance & Capital', 'pts'], ['health', 'Health Care', 'pts'], ['research', 'Universities & Research', 'pts']];

  let IND = null, PIL = null, pilLoading = null, WP = {};
  const IDX = new Map(), RANKS = new Map();
  const M = { byId: new Map(), order: [], subs: new Map(), dists: new Map(), units: new Map(), subareas: new Map(), subByPiece: new Map(), subprops: new Map(), subByDist: new Map(), subByMetro: new Map() };
  // community areas, per metro: file, features, areas by id (with .cbsa and .file), children by parent, peers files
  const COMM = { loading: new Map(), files: new Map(), feats: new Map(), byId: new Map(), byParent: new Map(), peers: new Map(), peerLoading: new Map(),
    all: null, allLoading: null, metroOf: new Map(), idsByMetro: new Map() };   // all: every area's values (communities/all.json), for scales over all metros
  let indLoading = null;
  const state = { cbsa: null, level: 'district', sel: null, shade: 'group', catSel: null, ctrSel: null, empSel: null, wview: 'type', polyHl: null, race: true, sort: null, lines: false, norm: { ind: 'none', pil: 'pop' }, oramp: 'dir', scale: 'national', tab: 'profile', ls: { a: 'metros', t: 'hood', s: 'pop' }, cmp: [], wsort: { k: 'j', dir: -1 }, wOpen: false, ptHl: null };
  // map detail (release 2.2; transport layers and classed institutions 2026-12-11): one main file per metro (data/places/layers/<cbsa>.json,
  // regions/atlas/build_map_layers.py) loaded when any layer is on; parks and the highway and rail lines come in bundles of
  // metros (land-<nn>.json, lines-<nn>.json) loaded when their layer is turned on
  const DETAIL_GROUPS = [['Land and water', [['water', 'Water'], ['urban', 'Urban areas'], ['parks', 'Parks'], ['inst', 'Institutions']]],
    ['Transport', [['roads', 'Highways'], ['rail', 'Rail lines'], ['airports', 'Airports'], ['ports', 'Seaports']]],
    ['Economy', [['centres', 'Business centres'], ['districts', 'Employment districts']]]];
  const DETAIL = DETAIL_GROUPS.flatMap(g => g[1]);
  const detail = (() => {
    const d = { water: true, centres: true };
    try { const v = JSON.parse(localStorage.getItem('mv-detail') || '{}'); if ('land' in v && !('parks' in v)) v.parks = v.inst = v.land; delete v.land; Object.assign(d, v); } catch (e) { /* storage off */ }
    for (const [k] of DETAIL) d[k] = !!d[k];
    return d;
  })();
  const LAYERS = new Map();   // cbsa -> {data, wait} or {p: promise}
  const BUNDLES = new Map();  // bundle file -> promise of {cbsa: document}
  const EMPTY = { land: { features: [] }, lines: { roads: { features: [] }, rail: { features: [] } } };
  const INST = { campus: 'Campus', hospital: 'Hospital', military: 'Military', airport: 'Airport grounds', prison: 'Prison', civic: 'Civic centre', cemetery: 'Cemetery' };
  const ROAD = { i: 'Interstate', f: 'Other freeway' };
  const RAIL = { r: 'Freight rail', p: 'Intercity and commuter rail', s: 'Subway or metro', l: 'Light rail or streetcar' };
  const PLANE = 'M0,-5.2L.9,-1.7L5,.6L5,1.6L.9,.6L.6,3.6L1.8,4.5L1.8,5.2L0,4.7L-1.8,5.2L-1.8,4.5L-.6,3.6L-.9,.6L-5,1.6L-5,.6L-.9,-1.7Z';
  const LU_LABEL = { park: 'park or open space', airport: 'airport', military: 'military base', campus: 'campus', prison: 'prison', cemetery: 'cemetery', hospital: 'hospital campus', civic: 'civic centre', other: 'industrial, port or rail land' };
  const CTR_KIND = { cbd: 'Central business district', major: 'Major business centre', centre: 'Business centre', local: 'Local business centre' };
  // typologies release A (regions/typologies; docs/specs/typologies-integration.md): centres typed by function and position,
  // employment districts by type in three families; the colours follow the typology review page
  const FCOL = { 'Office': '#1f6fb2', 'Office & government': '#5a8fd6', 'Diversified': '#7d8a91', 'Government': '#7b4fc9', 'Medical': '#d6127e', 'Eds & meds': '#e0699f',
    'University': '#c0392b', 'Corporate campus': '#0f9ab0', 'Visitor & entertainment': '#e08a00', 'Retail': '#d4b000', 'Industrial & logistics': '#8a6d1d', 'Airport': '#335c2c', 'Neighbourhood services': '#a3a3a3' };
  const ECOL = { 'Airport': '#335c2c', 'Port': '#0f9ab0', 'Utilities & energy': '#c23b22', 'Logistics': '#e08a00', 'Manufacturing': '#8a6d1d', 'Mixed industrial': '#b09a6a',
    'Corporate campus': '#1d3a7a', 'Business park': '#3d5fc4', 'Medical campus': '#c2408a', 'Institutional': '#7a4fb0', 'Retail & services': '#d4a017', 'Mixed employment': '#7d8fa8' };
  const EFAM = { air: 'airport', ind: 'industrial', work: 'workplace' };
  const ESECT = { mgmt: 'Management of companies', office: 'Office (NAICS 51–56)', health: 'Health care', inst: 'Education & public administration', retail_visitor: 'Retail, arts & food',
    mfg: 'Manufacturing', whsl: 'Wholesale', transp: 'Transport & warehousing', constr: 'Construction', util: 'Utilities' };
  const POSL = { CBD: 'the central business district', core: 'core (near the CBD)', urban: 'urban', suburban: 'suburban', satellite: 'satellite (far from the CBD)' };
  let tipPinned = false;
  // jobs 2019 to the latest LODES year at a centre's or district's tracts, as reported (task-based review 2026-12-19, H2)
  const chgPct = q => q && q.j0 > 0 && q.j1 != null ? (q.j1 / q.j0 - 1) * 100 : null;
  const sgn = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + '%';
  const chgTip = q => { const c = chgPct(q); return c == null ? '' : `<div>Change 2019–${q.ey ? String(q.ey).slice(2) : '24'} <span class="v">${sgn(c)} (${q.j1 - q.j0 >= 0 ? '+' : '−'}${fmt(Math.abs(q.j1 - q.j0))})</span></div>`; };
  const payNote = pr => pr > 0 ? `<div class="m">${fmt(pr)} jobs reported here at payroll addresses (school-district offices, home-care agencies, staffing firms) are counted where they are worked</div>` : '';
  const ctrTip = q => `<b>${esc(q.n)}</b><div class="m">${CTR_KIND[q.k] || ''}${q.f ? ' · ' + esc(q.f) : ''}${q.p && q.k !== 'cbd' ? ', ' + POSL[q.p] : ''}</div>`
    + `<div>Jobs (LODES 2024) <span class="v">${fmt(q.j)}</span></div>${q.g ? `<div>Size <span class="v">${esc(q.g)}</span></div>` : ''}`
    + chgTip(q) + (q.fl ? `<div class="m">Flag: ${esc(q.fl)} (those jobs set aside when typing)</div>` : '') + payNote(q.pr);
  const empTip = q => `<b>${esc(q.n)}</b><div class="m">Employment district · ${esc(q.t)} (${EFAM[q.fa] || q.fa})${q.po ? ' · ' + esc(q.po) : ''}</div>`
    + `<div>Jobs (LODES 2024) <span class="v">${fmt(q.j)}</span></div><div>Size <span class="v">${esc(q.g)}</span></div><div>Land <span class="v">${q.km} km²</span></div>${chgTip(q)}`
    + Object.entries(q.s || {}).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, v]) => `<div>${ESECT[k] || k} <span class="v">${Math.round(v * 100)}%</span></div>`).join('') + payNote(q.pr);
  const isSpecial = id => (COMM.byId.get(id) || {}).k === 'special';
  let els = null, zoom = null, zoomT = null, W = 640, H = 560, ready = false, pending = null, lastPlace = null, subLoading = null;
  const $ = id => document.getElementById(id);

  // ---------- formatting, ranks, tiers ----------
  const fmtInd = (c, v) => {
    if (v == null) return '—';
    const u = c.unit;
    if (u === '%') return (c.kind === 'change' && v > 0 ? '+' : '') + v.toFixed(1) + '%';
    if (u === 'points') return v > 0.05 ? 'D+' + v.toFixed(1) : v < -0.05 ? 'R+' + (-v).toFixed(1) : 'even';   // presidential margins
    if (u === '$ thousands') { const d = v * 1000; return d >= 1e12 ? '$' + (d / 1e12).toFixed(2) + 'T' : d >= 1e9 ? '$' + (d / 1e9).toFixed(1) + 'B' : '$' + (d / 1e6).toFixed(0) + 'M'; }
    if (u.startsWith('$')) return '$' + fmt(Math.round(v));
    if (c.id === 'gini_income') return v.toFixed(3);
    if (u === 'ratio') return v.toFixed(2);
    if (u === 'years' || /^rank/.test(u)) return v.toFixed(1);   // life expectancy, upward mobility: one decimal
    if (u === 'minutes') return v.toFixed(1) + ' min';
    return fmt(Math.round(v));
  };
  const catOf = iid => IND.catalogue[IDX.get(iid)];
  const indVal = (lvl, id, iid) => { const r = IND && IND.levels[lvl] && IND.levels[lvl][id]; return r ? r[IDX.get(iid)] : null; };
  function rankIn(key, vals, v) {   // vals: all peer values; rank 1 = highest
    if (v == null) return null;
    if (!RANKS.has(key)) RANKS.set(key, vals.filter(x => x != null).map(x => -x).sort((a, b) => a - b));
    const vs = RANKS.get(key), lo = d3.bisectLeft(vs, -v), hi = d3.bisectRight(vs, -v);
    if (hi - lo > vs.length / 2) return null;   // a value most areas share (no small-town tracts: 0%) is not ranked
    return { r: 1 + lo, n: vs.length, tie: hi - lo > 1 };
  }
  // race and ethnicity shares (ACS B03002: Hispanic of any race, then seven groups not Hispanic; together every resident once):
  // compared like every other indicator (ranks, the four colour scales, Overall and People and housing peers) while
  // "Compare by race and ethnicity" is on (the default, remembered per browser); off, they are shown with no rank, mapped on
  // fixed bands the same for every area, and left out of the peer sets. Never used in indices or pillar scores; typologies may use them (2026-12-19).
  const RACE = ['share_hispanic', 'share_nh_white', 'share_nh_black', 'share_nh_asian', 'share_nh_aian', 'share_nh_nhpi', 'share_nh_other', 'share_nh_two'];
  const NORANK = new Set(RACE);
  const RACE_SHORT = { share_hispanic: 'Hispanic or Latino', share_nh_white: 'White', share_nh_black: 'Black', share_nh_asian: 'Asian', share_nh_aian: 'American Indian and Alaska Native', share_nh_nhpi: 'Native Hawaiian and Pacific Islander', share_nh_other: 'Some other race', share_nh_two: 'Two or more races' };
  const RACE_BANDS = [1, 5, 10, 25, 50, 75];
  const VOTE_BANDS = [-30, -15, -5, 5, 15, 30];
  const voteShade = () => state.shade.startsWith('i:') && IND && IDX.has(state.shade.slice(2)) && catOf(state.shade.slice(2)).unit === 'points';   // presidential margin, points: R+30 or more ... D+30 or more   // %: seven fixed classes, 0-1, 1-5, 5-10, 10-25, 25-50, 50-75, 75-100
  const isRaceShade = () => state.shade.startsWith('i:') && NORANK.has(state.shade.slice(2));
  const fixedShade = () => !state.race && isRaceShade();
  try { if (localStorage.getItem('atlas.raceCompare') === '0') state.race = false; } catch (e) { }
  const raceSwitch = () => `<label class="pl-racesw"><input type="checkbox" class="mv-race"${state.race ? ' checked' : ''}> Compare by race and ethnicity</label>`;
  // QCEW and BEA figures for sub-districts are their atlas units' shared by allocation keys:
  // shown greyed, not ranked, not used for peers
  const KEYED = c => /QCEW|BEA/.test(c.source || '');
  // community areas (release 1.9): the job counts and shares are LODES-shared (shown, shaded, ranked); the rest is modelled
  const COMM_JOBS = id => id === 'qcew_jobs' || id === 'jobs_per_employed_resident' || id.startsWith('share_jobs_');
  const KEYED_C = c => KEYED(c) && !COMM_JOBS(c.id);
  const rankTxt = rk => rk ? `${rk.tie ? '=' : ''}${ord(rk.r)}<span class="pl-of">/${fmt(rk.n)}</span>` : '—';
  const indRank = (lvl, iid, v) => rankIn('i|' + lvl + '|' + iid, Object.keys(IND.levels[lvl]).map(k => indVal(lvl, k, iid)), v);
  // community areas: ranks among all 13,681, computed by the build (one metro's file cannot give them)
  function commRank(id, iid) {
    const a = COMM.byId.get(id); if (!a) return null;
    const j = a.file.fields.indexOf(iid); if (j < 0 || a.r[j] == null) return null;
    return { r: a.r[j], n: a.file.n[j], tie: false };
  }
  // reliability of a community area's ACS value: '0' reliable, '1' use with care (CV 0.15-0.30), '2' unreliable (CV over 0.30)
  const commFlag = (id, iid) => { const a = COMM.byId.get(id); if (!a) return '0'; const j = a.file.flagged.indexOf(iid); return j < 0 ? '0' : a.f[j]; };
  // QCEW and BEA indicators of community areas (release 1.9): 'jobs' (LODES-shared) or 'model' (experimental); smoothed rates
  const commModel = (id, iid) => { const a = COMM.byId.get(id); return a && a.file.modelled ? a.file.modelled[iid] || null : null; };
  const commSmooth = (id, iid) => { const a = COMM.byId.get(id); if (!a || !a.sm) return null; const j = a.file.flagged.indexOf(iid); return j < 0 ? null : a.sm[j]; };
  const FLAG_T = { 1: 'Use with care: the ACS margin of error is large for an area this size (coefficient of variation 0.15–0.30)', 2: 'Unreliable: the ACS margin of error is very large for an area this size (coefficient of variation over 0.30)' };
  const flagMark = f => f === '1' ? `<span class="pl-flag" title="${FLAG_T[1]}" aria-label="use with care">*</span>` : f === '2' ? `<span class="pl-flag" title="${FLAG_T[2]}" aria-label="unreliable">†</span>` : '';
  const ord = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
  const TORD = { official: 0, derived: 1, estimated: 2 };
  function tierOf(c, lvl, id) {
    if (!c.tier) return null;
    if (lvl === 'subareas' || lvl === 'communities') return TORD[c.tier.piece] < 1 ? 'derived' : c.tier.piece;   // tract sums, or a piece's figure keyed down
    if (lvl === 'units') return id.includes('-') ? c.tier.piece : c.tier.county;
    const t = WP[lvl] && WP[lvl].has(id) && TORD[c.tier.piece] > TORD[c.tier.county] ? c.tier.piece : c.tier.county;
    return TORD[t] < 1 ? 'derived' : t;
  }
  // medians in the open top ACS bracket ($200,000+ household income, $2,000,000+ home value) are estimated with a Pareto
  // tail (regions/atlas/build_indicators.py median_from), not interpolated: shown as estimated, with a note
  const OPEN_TOP = { median_hh_income: [200000, '$200,000'], median_home_value: [2000000, '$2,000,000'] };
  const openTop = (c, x) => x != null && OPEN_TOP[c.id] && x > OPEN_TOP[c.id][0] ? `above the top ACS bracket (${OPEN_TOP[c.id][1]} or more), so estimated from a Pareto tail fitted to the brackets and the aggregate (typically within 3% of the Census Bureau’s own medians)` : '';
  const LAYER = { context: 'Context', outcomes: 'Outcomes' };
  const groupLabel = c => c.layer === 'outcomes' ? c.group : `${LAYER[c.layer] || c.layer}: ${c.group}`;
  const groupsOf = cat => d3.groups(cat, groupLabel);

  // ---------- pillars on the atlas geography ----------
  function loadPillars() {
    if (PIL || pilLoading) return pilLoading;
    const reg = window.Atlas.reg.pillars;
    pilLoading = Promise.all([window.AtlasGeo.load(), getJSON('data/geo/subareas.json').catch(() => null), ...PILLARS.map(([pid]) => { const p = reg.find(x => x.id === pid); return p && p.status === 'live' && p.files && p.files.counties ? getJSON(p.files.counties).catch(() => null) : Promise.resolve(null); })])
      .then(async ([G, SA, ...files]) => {
        const GE = window.AtlasGeo;
        // pillars rebuilt on atlas units: their own unit files (registry files.units) replace the keyed rows
        await Promise.all(PILLARS.map(([pid]) => { const p = reg.find(x => x.id === pid); return p && p.files && p.files.units && !GE.native[pid] ? getJSON(p.files.units).then(u => { if (!GE.native[pid]) GE.setNative(pid, u); }).catch(() => { }) : null; }));   // in parallel
        const units = GE.units(), byLv = { unit: new Map(), district: new Map(), subregion: new Map(), metro: new Map() };
        PIL = { list: [], val: {}, pop: { unit: new Map(), district: new Map(), subregion: new Map(), metro: new Map(), subarea: new Map() }, pieces: { district: new Set(), subregion: new Set(), metro: new Set() } };
        // subareas: a piece's values shared by the same keys one level down (data/geo/subareas.json)
        const share = (key, p, j) => { const k = SA && (SA.skeys[key] || SA.skeys.u_pop); const s = k && k[p]; return s ? s[j] : 0; };
        if (SA) for (const [p, ss] of Object.entries(SA.subareas)) { const u = units.get(p); if (u) ss.forEach((sa, j) => PIL.pop.subarea.set(sa, (PIL.pop.subarea.get(sa) || 0) + u.pop * share('u_pop', p, j))); }   // a sub-district spanning units adds its parts
        for (const u of units.values()) {
          if (u.st === 'PR') continue;
          PIL.pop.unit.set(u.id, u.pop);
          const P = G.parts && G.parts[u.id];   // a unit split between districts (release 1.8) adds to each by its part
          for (const lv of ['district', 'subregion', 'metro']) {
            if (P && lv !== 'metro') { P.forEach(([d, s, , sh]) => { const k = lv === 'district' ? d : s; if (k) { PIL.pop[lv].set(k, (PIL.pop[lv].get(k) || 0) + u.pop * sh.u_pop); PIL.pieces[lv].add(k); } }); continue; }
            const k = GE.keyOf(u.id, lv); if (!k) continue; PIL.pop[lv].set(k, (PIL.pop[lv].get(k) || 0) + u.pop); if (GE.isKeyed(u.id)) PIL.pieces[lv].add(k);
          }
        }
        PILLARS.forEach(([pid, name, field], i) => {
          const cf = files[i]; if (!cf) return;
          const ur = GE.unitRows(pid, cf), fi = ur.fields.indexOf(field); if (fi < 0) return;
          const val = { unit: new Map(), district: new Map(), subregion: new Map(), metro: new Map(), subarea: new Map() };
          const spec = G.fields[pid] || {}, pf = ur.fields.map((f, i) => [f, i]).filter(([f]) => f.startsWith('p_'));
          const NS = GE.native[pid] && GE.native[pid].subareas;   // the pillar's own subarea values
          if (SA && NS) for (const ss of Object.values(SA.subareas)) ss.forEach(sa => val.subarea.set(sa, NS[sa] ? (NS[sa][fi] || 0) : 0));
          else if (SA) for (const [p, ss] of Object.entries(SA.subareas)) {
            const row = ur.rows[p]; if (!row) continue;
            ss.forEach((sa, j) => {
              const v = spec[field] && spec[field][0] === 'sum' ? pf.reduce((t, [f, i]) => t + (row[i] || 0) * share((spec[f] || [])[1] || 'u_pop', p, j), 0)
                : (row[fi] || 0) * share((spec[field] || [])[1] || 'u_pop', p, j);
              val.subarea.set(sa, (val.subarea.get(sa) || 0) + v);
            });
          }
          let tot = 0;
          for (const u of units.values()) {
            if (u.st === 'PR') continue;
            const r = ur.rows[u.id], v = r ? (r[fi] || 0) : 0; tot += v;
            val.unit.set(u.id, v);
            const P = G.parts && G.parts[u.id];
            for (const lv of ['district', 'subregion', 'metro']) {
              // a part made of subareas sums their values; one with community areas (a subarea split between districts,
              // release 1.9) takes the unit's value by the part's key share
              if (P && lv !== 'metro') { P.forEach(([d, s, sas, sh]) => { const k = lv === 'district' ? d : s; if (!k) return; const kk = spec[field] && spec[field][0] === 'key' ? spec[field][1] : 'u_pop'; const pv = val.subarea.size && sas.every(a => val.subarea.has(a)) ? sas.reduce((t, a) => t + (val.subarea.get(a) || 0), 0) : v * (sh[kk] ?? sh.u_pop); val[lv].set(k, (val[lv].get(k) || 0) + pv); }); continue; }
              const k = GE.keyOf(u.id, lv); if (k) val[lv].set(k, (val[lv].get(k) || 0) + v);
            }
          }
          PIL.val[pid] = val; PIL.list.push({ pid, name, tot });
        });
        // CSAs (2026-12-27): sums over their atlas units, outer member areas included
        const cu = [...M.byId.values()].filter(m => m.csa).map(m => [m.id, m.unitIds]);
        PIL.pop.csa = new Map(cu.map(([c, us]) => [c, d3.sum(us, u => PIL.pop.unit.get(u) || 0)]));
        for (const v of Object.values(PIL.val)) v.csa = new Map(cu.map(([c, us]) => [c, d3.sum(us, u => v.unit.get(u) || 0)]));
        PIL.usPop = d3.sum([...PIL.pop.unit.values()]);
        return PIL;
      });
    return pilLoading;
  }
  const pilLv = (lv, id) => lv === 'metro' && isC(id) ? 'csa' : lv;   // CSAs: their atlas units' points summed (2026-12-27)
  const pilVal = (pid, lv0, id) => { const lv = pilLv(lv0, id); return PIL && PIL.val[pid] && PIL.val[pid][lv] ? (PIL.val[pid][lv].get(id) ?? null) : null; };   // none for community areas
  const pilRank = (pid, lv, v) => PIL.val[pid][lv] ? rankIn('p|' + pid + '|' + lv, [...PIL.val[pid][lv].values()], v) : null;
  const pilInt = (pid, lv, id) => { const v = pilVal(pid, lv, id), p = PIL.pop[pilLv(lv, id)] && PIL.pop[pilLv(lv, id)].get(id), t = PIL.list.find(x => x.pid === pid).tot; return v == null || !p || !t ? null : (v / t) / (p / PIL.usPop); };

  // ---------- DOM ----------
  function build() {
    const host = document.createElement('div');
    host.className = 'plv'; host.id = 'plv';
    host.innerHTML = `
      <div class="toolbar" role="toolbar" aria-label="Metro Viewer controls">
        <div class="ctl"><span id="mv-metro-l">Metro area</span><select id="mv-metro" aria-labelledby="mv-metro-l"></select></div>
        <div class="ctl tb-keep mv-find"><label for="mv-find-i" id="mv-find-l">Find</label><div class="mv-find-w"><input id="mv-find-i" type="search" placeholder="Any area, centre or district" autocomplete="off" spellcheck="false" role="combobox" aria-expanded="false" aria-controls="mv-find-r" aria-autocomplete="list"><ul id="mv-find-r" class="mv-find-r" role="listbox" aria-labelledby="mv-find-l" hidden></ul></div></div>
        <div class="ctl"><span>Level</span><div class="seg" id="mv-level" role="group" aria-label="Level">${LEVELS.map(l => `<button type="button" data-v="${l[0]}" aria-pressed="false">${l[1]}</button>`).join('')}</div></div>
        <div class="ctl"><span id="mv-shade-l">Color by</span><select id="mv-shade" aria-labelledby="mv-shade-l"></select></div>
        <div class="ctl" id="mv-norm-f"><span id="mv-norm-l">Normalize</span><select id="mv-norm" aria-labelledby="mv-norm-l"><option value="none">As published</option><option value="pop">Per resident</option><option value="land">Per square mile</option><option value="metro">Share of metro</option></select></div>
        <div class="ctl" id="mv-scale-f"><span id="mv-scale-l">Scale</span><div class="seg" id="mv-scale" role="group" aria-labelledby="mv-scale-l"><button type="button" data-v="national" aria-pressed="true" title="National classes: one value gets one colour in every metro (rural areas included)">National</button><button type="button" data-v="metros" aria-pressed="false" title="Relative to areas of the same kind in all 113 metro areas: urban areas only, no rural counties">All metros</button><button type="button" data-v="size" aria-pressed="false" title="Relative to areas of the same kind in metro areas of this one's size class (0.5–1M, 1–2.5M, 2.5–5M, 5M+)">Similar size</button><button type="button" data-v="metro" aria-pressed="false" title="Rescaled to the areas drawn: shows differences inside this metro">This metro</button></div></div>
        <label class="tog" id="mv-lines-f"><input type="checkbox" id="mv-lines"> <span id="mv-lines-t">Sub-districts</span></label>
        <div class="ctl" id="mv-detail-f"><span id="mv-detail-l">Map detail</span><div class="mv-dd">
          <button type="button" id="mv-detail-b" class="mv-dd-b" aria-haspopup="true" aria-expanded="false" aria-controls="mv-detail-p" aria-labelledby="mv-detail-l mv-detail-b"><span id="mv-detail-s"></span><span class="mv-dd-c" aria-hidden="true">▾</span></button>
          <div class="mv-dd-p" id="mv-detail-p" hidden>${DETAIL_GROUPS.map(([g, ks], i) => `<fieldset><legend>${g}</legend>${ks.map(([k, t]) => `<label class="tog"><input type="checkbox" data-k="${k}"${detail[k] ? ' checked' : ''}> <span>${t}</span></label>`).join('')}</fieldset>`).join('')}
            <div class="mv-dd-a"><button type="button" data-a="all">All</button><button type="button" data-a="none">None</button><button type="button" data-a="close">Done</button></div></div></div></div>
      </div>
      <div class="app">
        <div class="mapwrap" id="pl-mapwrap">
          <div class="loading" id="pl-loading" role="status">Loading the metro areas…</div>
          <svg id="pl-map" role="img" aria-label="Map of the selected metro area"></svg>
          <div class="zoombox"><button type="button" id="pl-zin" aria-label="Zoom in">+</button><button type="button" id="pl-zout" aria-label="Zoom out">−</button><button type="button" id="pl-zreset" aria-label="Reset zoom" title="Reset zoom">⟲</button></div>
          <div class="legend" id="pl-legend"></div>
          <div class="tip" id="pl-tip" role="status"></div>
        </div>
        <aside class="panel" id="pl-panel" aria-label="Area profile">
          <div id="pl-head"></div>
          <div class="pl-tabs" role="tablist" aria-label="Panel view"><button type="button" role="tab" id="pl-tab-profile" data-tab="profile" aria-selected="true" aria-controls="pl-profile">Profile</button><button type="button" role="tab" id="pl-tab-areas" data-tab="areas" aria-selected="false" aria-controls="pl-areas">Areas</button><button type="button" role="tab" id="pl-tab-lists" data-tab="lists" aria-selected="false" aria-controls="pl-lists">Lists</button></div>
          <div class="pl-citebox" id="mv-cite-box" hidden><label>Copy this link and citation:<textarea rows="4" readonly></textarea></label><button type="button" class="pvbtn" data-citeclose="1">Close</button></div>
          <div id="pl-profile" role="tabpanel" aria-labelledby="pl-tab-profile"></div>
          <div id="pl-lists" role="tabpanel" aria-labelledby="pl-tab-lists" hidden></div>
          <section class="pl-areas" id="pl-areas" role="tabpanel" aria-labelledby="pl-tab-areas" hidden><div id="pl-areas-h"></div>
          <div class="pl-tw"><table class="pl-t" id="pl-table"><thead id="pl-thead"></thead><tbody id="pl-rows"></tbody><tfoot id="pl-foot"></tfoot></table></div>
          <p class="note" id="pl-key"></p></section>
          <p class="note" id="pl-src"></p>
        </aside>
      </div>`;
    const after = $('pv') || $('view');
    after.parentNode.insertBefore(host, after.nextSibling);
    els = { map: d3.select('#pl-map'), rows: d3.select('#pl-rows'), foot: d3.select('#pl-foot'), head: d3.select('#pl-thead'), legend: d3.select('#pl-legend'), tip: $('pl-tip'), panel: $('pl-panel') };
    fmt = d3.format(','); fmtM = v => (v / 1e6).toFixed(2) + 'M'; pct = d3.format('.1%'); f2 = d3.format(',.2f');
    zoom = d3.zoom().filter((ev) => (!ev.ctrlKey || ev.type === 'wheel') && !ev.button && !(ev.type === 'touchstart' && ev.touches.length < 2 && matchMedia('(max-width: 860px)').matches)).scaleExtent([1, 24]).clickDistance(5).tapDistance(10);   // a click that drifts a few pixels still selects (pans need more)
    els.map.call(zoom).on('dblclick.zoom', null);
    d3.select('#pl-zin').on('click', () => els.map.transition().duration(250).call(zoom.scaleBy, 2));
    d3.select('#pl-zout').on('click', () => els.map.transition().duration(250).call(zoom.scaleBy, 0.5));
    d3.select('#pl-zreset').on('click', () => els.map.transition().duration(250).call(zoom.transform, d3.zoomIdentity));
    document.querySelectorAll('#pl-panel .pl-tabs [data-tab]').forEach(b => b.addEventListener('click', () => tabSet(b.dataset.tab)));
    $('pl-areas-h').addEventListener('click', ev => { const b = ev.target.closest('.mv-csv'); if (!b) return; const [n, t] = csvFor(b.dataset.csv); saveFile(n, t, $('mv-tbl-msg')); });
    d3.selectAll('#mv-level button').on('click', function () { setLevel(this.dataset.v); });
    d3.select('#mv-metro').on('change', function () { go(this.value); });
    d3.select('#mv-shade').on('change', function () { state.shade = this.value; state.catSel = null; if (state.shade.startsWith('p:')) loadPillars().then(redraw); controls(); redraw(); });
    d3.select('#mv-norm').on('change', function () { state.norm[normKey()] = this.value; controls(); redraw(); });
    d3.selectAll('#mv-scale button').on('click', function () { state.scale = this.dataset.v; controls(); redraw(); });
    d3.select('#mv-lines').on('change', function () { state.lines = this.checked; if (state.lines) loadSubareas(); redraw(); });
    const ddB = $('mv-detail-b'), ddP = $('mv-detail-p');
    const saveDetail = () => { try { localStorage.setItem('mv-detail', JSON.stringify(detail)); } catch (e) { /* storage off */ } detailSummary(); redraw(); };
    const ddOpen = open => {
      ddP.hidden = !open; ddB.setAttribute('aria-expanded', String(open));
      if (!open) return;
      ddP.style.left = '0'; ddP.style.right = 'auto';   // opens rightwards unless that would run off the page
      if (ddP.getBoundingClientRect().right > document.documentElement.clientWidth - 8) { ddP.style.left = 'auto'; ddP.style.right = '0'; }
      (ddP.querySelector('input') || ddP).focus();
    };
    ddB.addEventListener('click', () => ddOpen(ddP.hidden));
    ddP.addEventListener('keydown', ev => { if (ev.key === 'Escape') { ddOpen(false); ddB.focus(); } });
    document.addEventListener('pointerdown', ev => { if (!ddP.hidden && !$('mv-detail-f').contains(ev.target)) ddOpen(false); });
    d3.selectAll('#mv-detail-p input').on('change', function () { detail[this.dataset.k] = this.checked; saveDetail(); });
    d3.selectAll('#mv-detail-p .mv-dd-a button').on('click', function () {
      const a = this.dataset.a;
      if (a === 'close') { ddOpen(false); ddB.focus(); return; }
      for (const [k] of DETAIL) detail[k] = a === 'all';
      d3.selectAll('#mv-detail-p input').property('checked', function () { return detail[this.dataset.k]; });
      saveDetail();
    });
    detailSummary(); initFind();
    let rt = null;
    window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (visible()) redraw(); }, 150); });
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => setTimeout(() => visible() && redraw(), 0));
    new MutationObserver(() => visible() && redraw()).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  }
  const visible = () => ready && document.body.dataset.view === 'metro';
  // the map is fitted to the free space beside or above the legend, whichever draws the metro larger (UX review
  // 2026-12-19, H1: the legend covered 19-46% of the metro); the legend is rendered before the frame for this
  function fitProj(fc) {
    const lg = $('pl-legend'), shown = lg && lg.offsetParent && lg.childElementCount;
    const lw = shown ? lg.offsetWidth : 0, lh = shown ? lg.offsetHeight : 0;
    const ext = [[[16, 16], [W - 56, H - 16]]];
    if (shown) ext.splice(0, 1, [[16, 16], [W - 56, Math.max(H * 0.4, H - lh - 24)]], [[Math.min(W * 0.5, lw + 28), 16], [W - 56, H - 16]]);
    return ext.map(e => d3.geoMercator().fitExtent(e, fc)).reduce((a, b) => (b.scale() > a.scale() ? b : a));
  }

  // GeoJSON rings are planar (RFC 7946); d3-geo wants spherical winding: exterior clockwise, holes counter-clockwise.
  function area(r) { let a = 0; for (let i = 0, n = r.length - 1; i < n; i++) a += r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1]; return a / 2; }
  function fixRing(r, outer) { const ccw = area(r) > 0; return (outer ? ccw : !ccw) ? r.slice().reverse() : r; }
  function rewind(g) { const poly = p => p.map((r, i) => fixRing(r, i === 0)); if (g.type === 'Polygon') g.coordinates = poly(g.coordinates); else if (g.type === 'MultiPolygon') g.coordinates = g.coordinates.map(poly); return g; }
  // Frame on polygon parts that touch another feature; far islands (Catalina, San Clemente) would shrink everything else.
  function mainland(ps) {
    const parts = [];
    ps.forEach((f, i) => { const g = f.geometry; const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
      polys.forEach(c => { const xs = c[0].map(p => p[0]), ys = c[0].map(p => p[1]); parts.push({ i, c, b: [d3.min(xs), d3.min(ys), d3.max(xs), d3.max(ys)] }); }); });
    if (ps.length < 2) return { collection: { type: 'FeatureCollection', features: ps }, dropped: false };
    const m = 0.01, hit = (a, b) => a[0] - m <= b[2] && b[0] - m <= a[2] && a[1] - m <= b[3] && b[1] - m <= a[3];
    const keep = parts.filter(p => parts.some(q => q.i !== p.i && hit(p.b, q.b))), use = keep.length ? keep : parts;
    return { collection: { type: 'MultiPolygon', coordinates: use.map(p => p.c) }, dropped: use.length < parts.length };
  }
  const seq = () => d3.interpolateRgbBasis(['--pl-seq-0', '--pl-seq-1', '--pl-seq-2', '--pl-seq-3', '--pl-seq-4', '--pl-seq-5'].map(tok));
  // badge and map-number text: whichever of near-black and white has the higher WCAG contrast on the fill (HSL
  // lightness put white on yellow at 1.6:1: UX review 2026-12-19, M1)
  const lum = c => { const r = d3.rgb(c); return [r.r, r.g, r.b].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }).reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0); };
  const ink = fill => { const c = d3.color(fill); if (!c) return '#ffffff'; const L = lum(c); return (L + 0.05) / (lum('#0b0b0b') + 0.05) >= 1.05 / (L + 0.05) ? '#0b0b0b' : '#ffffff'; };
  const num = id => +((/(\d+)$/.exec(id) || [0, 0])[1]);   // last number of the ID (D100 and up too)
  const shortTitle = t => t.split(',')[0];

  // ---------- areas of the current metro ----------
  const metro = () => M.byId.get(state.cbsa);
  // CSA level (owner, 2026-12-27): a combined statistical area is opened like a metro area, id 'C' + its OMB code
  // (data/places/csas.json, regions/metros/build_csas.py); its covered member metros drill down as usual, its outer
  // member areas are drawn and listed as their atlas units (counties)
  const isC = id => typeof id === 'string' && id[0] === 'C';
  const OUTER = new Map(), CSA_OF = new Map();   // outer unit id -> {cbsa, name, csa}; covered metro -> its CSA
  const IL = (l, id) => l === 'metro' && isC(id) ? 'csas' : IND_LEVEL[l];   // the indicator level of an area
  const inCur = c => c === state.cbsa || !!(metro() && metro().csa && metro().members.includes(c));
  const commHas = c => isC(c) ? M.byId.get(c).members.filter(x => !NO_COMM.has(x)).every(x => COMM.files.has(x)) : COMM.files.has(c);
  const commFile = c => isC(c) ? M.byId.get(c).members.map(x => COMM.files.get(x)).find(Boolean) : COMM.files.get(c);
  const subsOf = m => m.csa ? m.members.flatMap(c => M.subByMetro.get(c) || []) : M.subByMetro.get(m.id) || [];
  const unitName = id => { const u = window.AtlasGeo && window.AtlasGeo.unit(id); return u ? (u.piece ? u.name : `${u.name}, ${u.st}`) : id; };
  // metro size classes for the "Similar size" scale
  const sizeClass = pop => pop >= 5e6 ? 'l' : pop >= 2.5e6 ? 'm' : pop >= 1e6 ? 's' : 'xs';
  const SIZE_LABEL = { xs: '0.5–1M residents', s: '1–2.5M residents', m: '2.5–5M residents', l: '5M+ residents' };
  const KINDS = { subregion: 'sub-metros', district: 'districts', unit: 'atlas units', subarea: 'sub-districts', community: 'community areas' };
  function areasOf(m, lv) {   // the areas of any metro at a level (as areasAt does for the current one)
    if (m.csa) {   // a CSA: its covered members' areas, then its outer member areas as atlas units
      if (lv === 'metro') return m.memberFeats.concat(m.outerFeats);
      return m.members.flatMap(c => areasOf(M.byId.get(c), lv === 'subregion' ? 'district' : lv)).concat(m.outerFeats);
    }
    if (lv === 'community') return COMM.feats.get(m.id) || [];
    if (lv === 'subarea') return M.subByMetro.get(m.id) || m.units;
    return lv === 'subregion' ? m.subregions : lv === 'district' ? m.districts : m.units;
  }
  function areasAt(lv) {      // features drawn at a level; at the subarea level, whole-county units (no subareas) as themselves
    return areasOf(metro(), lv);   // sub-districts (release 3.0); units where a metro has none
  }
  const fid = (lv, f) => f.properties.outer ? f.properties.unit_id : lv === 'metro' ? f.properties.cbsa : lv === 'community' ? f.properties.id : lv === 'subregion' ? f.properties.subregion_id : lv === 'district' ? f.properties.district_id : lv === 'subarea' ? (f.properties.subarea_id || f.properties.unit_id) : f.properties.unit_id;
  const lvOf = (lv, id) => OUTER.has(id) ? 'unit' : lv === 'subarea' && !M.subprops.has(id) ? 'unit' : lv;   // the level of an area drawn at lv
  const commParent = id => { const a = COMM.byId.get(id); return a ? [a.p.length === 5 ? 'unit' : 'subarea', a.p] : null; };   // a whole county, or a subarea
  const nameOf = (lv, id) => lv === 'community' ? (COMM.byId.has(id) ? COMM.byId.get(id).n : id) : lv === 'metro' ? M.byId.get(id).title : lv === 'subregion' ? M.subs.get(id).name : lv === 'district' ? M.dists.get(id).name : lv === 'subarea' && M.subprops.has(id) ? M.subprops.get(id).name : unitName(id);
  const parentOf = (lv, id) => {     // [level, id] one step up
    if (lv === 'community') return commParent(id);
    if (lv === 'subarea' && M.subprops.has(id)) return M.subprops.get(id).district_id ? ['district', M.subprops.get(id).district_id] : ['unit', M.subprops.get(id).piece_id];
    if (lv === 'unit') { const u = M.units.get(id); return u && u.district ? ['district', u.district] : ['metro', state.cbsa]; }
    if (lv === 'district') { const d = M.dists.get(id); return d && d.subregion_id ? ['subregion', d.subregion_id] : ['metro', d ? d.cbsa : state.cbsa]; }
    if (lv === 'subregion') return ['metro', M.subs.get(id).cbsa];
    if (lv === 'metro' && id !== state.cbsa && metro() && metro().csa && metro().members.includes(id)) return ['metro', state.cbsa];   // a member metro in its CSA
    return null;
  };
  function childrenOf(lv, id) {   // [level, [ids]] one step down
    const m = metro();
    if (lv === 'metro') { const mm = M.byId.get(id) || m; if (mm.csa) return ['metro', mm.members]; return mm.big ? ['subregion', mm.subregions.map(f => fid('subregion', f))] : ['district', mm.districts.map(f => fid('district', f))]; }
    if (lv === 'subregion') return ['district', m.districts.filter(f => f.properties.subregion_id === id).map(f => fid('district', f))];
    if (lv === 'district' && M.subByDist.has(id)) return ['subarea', M.subByDist.get(id).map(f => f.properties.subarea_id)];   // sub-districts (release 3.0)
    if (lv === 'district') return ['unit', m.units.filter(f => (M.units.get(fid('unit', f)) || {}).district === id).map(f => fid('unit', f))];
    if ((lv === 'subarea' || lv === 'unit') && COMM.byParent.has(id)) return ['community', COMM.byParent.get(id)];
    return null;
  }

  // ---------- controls ----------
  function setPressed(sel, attr, val) { d3.selectAll(sel + ' button').attr('aria-pressed', function () { return String(this.dataset[attr] === val); }); }
  function controls() {
    const m = metro();
    const mo = $('mv-metro');
    if (!mo.querySelector('optgroup')) mo.innerHTML = `<optgroup label="Metro areas">${M.order.map(o => `<option value="${o.id}">${esc(o.label)}</option>`).join('')}</optgroup>`
      + (M.corder.length ? `<optgroup label="Combined statistical areas (CSAs)">${M.corder.map(o => `<option value="${o.id}">${esc(o.label)}</option>`).join('')}</optgroup>` : '');
    d3.select('#mv-metro').property('value', state.cbsa);
    setPressed('#mv-level', 'v', state.level);
    d3.select('#mv-level button[data-v="metro"]').style('display', m.csa ? null : 'none');
    d3.selectAll('#mv-level button').property('disabled', function () { return (this.dataset.v === 'subregion' && !m.big) || (this.dataset.v === 'community' && NO_COMM.has(m.id)); })
      .attr('title', function () { return this.dataset.v === 'subregion' && m.csa ? 'Open a member metro for its sub-metros' : this.dataset.v === 'subregion' && !m.big ? 'Sub-metros: metro areas of 2.5M+, and those of 1.5–2.5M that divide naturally (added as each is reviewed)' : this.dataset.v === 'community' && NO_COMM.has(m.id) ? 'Puerto Rico has no community areas' : null; });
    const sel = d3.select('#mv-shade');
    if (sel.selectAll('optgroup').empty() || (IND && sel.selectAll('optgroup[data-k="ind"]').empty())) {
      const groups = [{ label: 'Geography', k: 'geo', opts: [['group', 'Sub-Metro or district colours'], ['g:work_inside', 'Work inside (commuting)'], ['g:settle', 'Settlement type (urban to rural)'], ['g:pop2025', 'Residents, 2025']] },
        { label: 'Types', k: 'typ', opts: Object.entries(TYK).map(([k, t]) => ['g:' + k, t.menu]) },
        { label: 'Bands', k: 'bands', opts: Object.entries(GK).map(([k, t]) => ['g:' + k, t.menu]) },
        { label: 'Pillar intensity (points per resident, US = 1×)', k: 'pil', opts: PILLARS.map(p => ['p:' + p[0], p[1]]) }]
        .concat(IND ? groupsOf(IND.catalogue.filter(c => !NORANK.has(c.id))).map(([g, cs]) => ({ label: g, k: 'ind', opts: cs.map(c => ['i:' + c.id, c.label]) })) : [])
        .concat(IND ? [{ label: 'Race and ethnicity', k: 'race', opts: RACE.filter(r => IDX.has(r)).map(r => ['i:' + r, catOf(r).label]) }] : []);
      sel.selectAll('optgroup').data(groups).join('optgroup').attr('label', d => d.label).attr('data-k', d => d.k)
        .selectAll('option').data(d => d.opts).join('option').attr('value', d => d[0]).text(d => d[1]);
    }
    sel.property('value', state.shade);
    sel.select('optgroup[data-k="race"]').attr('label', state.race ? 'Race and ethnicity' : 'Race and ethnicity (fixed bands, not compared)');
    const isCount = shadeIsCount(), isPop = shadeIsPop();
    $('mv-norm-f').style.display = state.shade === 'group' || catShade() ? 'none' : '';
    $('mv-scale-f').style.display = state.shade === 'group' || catShade() || fixedShade() || voteShade() ? 'none' : '';   // race and ethnicity with comparisons off: fixed bands only
    d3.select('#mv-norm option[value="pop"]').property('disabled', isPop).attr('title', isPop ? 'Population per resident is always 1' : null);
    d3.select('#mv-norm').property('value', isCount ? normNow() : 'none').property('disabled', !isCount)
      .attr('title', isCount ? null : 'Rates, ratios, medians and changes are already normalized');
    // work inside is measured for districts and subregions only (commuting by district)
    const wiOff = state.level === 'unit' || state.level === 'subarea' || state.level === 'community';
    d3.select('#mv-shade option[value="g:work_inside"]').property('disabled', wiOff).text(wiOff ? 'Work inside (districts and sub-metros only)' : 'Work inside (commuting)');
    // typologies (release B): each at the levels it is built for
    d3.selectAll('#mv-shade optgroup[data-k="typ"] option').each(function () { const t = TYK[this.value.slice(2)], off = !t.lv.includes(state.level);
      d3.select(this).property('disabled', off).text(off ? `${t.menu} (${t.where})` : t.menu); });
    // community areas: no pillar points, no modelled QCEW or BEA figures; colour scales over all metros need every metro's file
    const cm = state.level === 'community';
    d3.selectAll('#mv-shade optgroup[data-k="pil"] option').property('disabled', cm);
    d3.selectAll('#mv-shade optgroup[data-k="ind"] option').property('disabled', function () { return cm && IND && KEYED_C(catOf(this.value.slice(2))); });
    setPressed('#mv-scale', 'v', state.scale);
    $('mv-lines-f').style.display = state.level === 'unit' ? '' : 'none';
    $('mv-lines').checked = state.lines;
  }
  // a shade that has no value at the community level (pillar points, modelled QCEW and BEA) falls back to settlement type there
  function shadeFit() {
    const s0 = state.shade; try { shadeFit0(); } finally { if (state.shade !== s0) state.catSel = null; }
  }
  function shadeFit0() {
    const tk = TYK[state.shade.slice(2)]; if (state.shade.startsWith('g:') && tk && !tk.lv.includes(state.level)) state.shade = 'g:settle';
    if (state.level !== 'community') return;
    if (state.shade.startsWith('p:') || state.shade === 'g:work_inside' || (state.shade.startsWith('i:') && IND && KEYED_C(catOf(state.shade.slice(2))))) state.shade = 'g:settle';
  }
  // community areas: All metros and Similar size need every area's values (communities/all.json, about 0.9 MB compressed),
  // loaded on first use; until it arrives they show national classes
  const scaleNow = () => state.level === 'community' && (state.scale === 'metros' || state.scale === 'size') && !COMM.all ? (loadCommAll(), 'national') : state.scale;
  function go(cbsa, level, sel) {
    const m = M.byId.get(cbsa); if (!m) return;
    const wasC = isC(state.cbsa);
    state.cbsa = cbsa;
    state.level = level && (level !== 'subregion' || m.big) ? level : state.level === 'subregion' && !m.big ? 'district' : state.level;
    if (m.csa && !level && !wasC) state.level = 'metro';   // a CSA opens on its member metros
    if (state.level === 'metro' && !m.csa) state.level = 'district';
    if (state.level === 'community' && NO_COMM.has(cbsa)) state.level = 'subarea';
    state.sel = sel && sel.lv ? sel : { lv: 'metro', id: cbsa };
    if (state.level === 'subarea' || state.sel.lv === 'subarea') loadSubareas();
    if (['community', 'subarea', 'unit'].includes(state.level) || ['community', 'subarea', 'unit'].includes(state.sel.lv)) loadComm(cbsa);
    shadeFit();
    zoomT = null; controls(); redraw();
    // a deep link to an area: bring its profile into view (it sat thousands of pixels down the panel, 2026-12-01)
    if (sel && sel.lv && sel.lv !== 'metro') { const t0 = Date.now(), tryScroll = () => { const p = $('pl-profile'); if (p && p.offsetTop > 0) toProfile(false); else if (Date.now() - t0 < 8000) setTimeout(tryScroll, 250); }; setTimeout(tryScroll, 50); }
  }
  function setLevel(lv) {
    if (lv === 'subregion' && !metro().big) return;
    if (lv === 'metro' && !metro().csa) return;
    if (lv === 'community' && NO_COMM.has(state.cbsa)) return;
    if (lv === 'subarea') loadSubareas();
    if (lv === 'community') loadComm(state.cbsa);
    state.level = lv; shadeFit(); controls(); redraw();
  }
  function pickArea(lv, id, opts) {   // select an area; from the profile's breadcrumb or child list, also move the map to its level
    state.sel = { lv, id }; if (!(opts && opts.keepTab)) tabSet('profile', true);
    if (opts && opts.level && lv !== 'metro' && state.level !== lv) { state.level = lv; controls(); redraw(); return; }
    hashNow(); renderTable(); renderProfile(); highlight();
    if (!(opts && opts.quiet)) pickScroll();
    announce(opts && opts.kbd);
  }
  function announce(focus) {   // the selected area in the tab title and the status line; keyboard picks move focus to it
    const nm = state.sel && state.sel.lv !== 'metro' ? nameOf(state.sel.lv, state.sel.id) : metro().title;
    document.title = nm + ' · Metro Viewer · Metro Economic Atlas';
    const st = $('srstatus'); if (st) st.textContent = nm + ' selected';
    if (focus) {   // the profile may re-render once its data arrive: keep trying for a second
      const t0 = Date.now(), go = () => {
        const h = document.querySelector('#pl-profile h2.pl-pt') || document.querySelector('#pl-head h2');
        if (h && document.activeElement !== h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); }
        if (Date.now() - t0 < 1200) setTimeout(go, 150);
      };
      setTimeout(go, 0);
    }
  }
  function hashNow() {
    if (document.body.dataset.view !== 'metro') return;
    const s = state.sel && state.sel.lv !== 'metro' ? '-' + state.sel.lv + '-' + state.sel.id : '';
    // view options after '!' (review 2026-12-05: Shade, Scale, Normalize and the similarity set were lost from links)
    const o = [];
    if (state.shade !== 'group') o.push('s=' + encodeURIComponent(state.shade));
    if (state.scale !== 'national') o.push('sc=' + state.scale);
    if (state.norm.ind !== 'none') o.push('ni=' + state.norm.ind);
    if (state.norm.pil !== 'pop') o.push('np=' + state.norm.pil);
    if (state.peerSet && state.peerSet !== 'overall') o.push('ps=' + state.peerSet);
    if (state.oramp === 'mid') o.push('or=mid');
    const dOn = DETAIL.filter(([k]) => detail[k]).map(([k]) => k);   // map detail layers in links (typologies release A), when not the default
    if (dOn.join(':') !== 'water:centres') o.push('d=' + (dOn.join(':') || 'none'));
    if (state.catSel != null && catShade()) o.push('c=' + state.catSel);   // a category picked in a categorical legend
    if (state.ctrSel && detail.centres) o.push('cf=' + encodeURIComponent(state.ctrSel));
    if (state.empSel && detail.districts) o.push('et=' + encodeURIComponent(state.empSel));
    if (state.wview !== 'type' && (detail.centres || detail.districts)) o.push('wv=' + state.wview);
    if (state.cmp.length) o.push('k=' + state.cmp.map(a => LV1[a.lv] + '.' + a.id).join('~'));   // areas in the comparison
    if (state.tab === 'lists') o.push('ls=' + [state.ls.a, state.ls.t, state.ls.s].join('.'));   // the Lists tab and its choices
    else if (state.tab === 'areas') o.push('tb=areas');   // the list of areas at the map's level
    window.Atlas.setHash('metro-' + state.cbsa + '-' + state.level + s + (o.length ? '!' + o.join('&') : ''), { replace: canon });
  }
  // bring the profile into view: the panel scrolls on desktop, the page on phones (scrollIntoView also scrolled the
  // window on desktop, hiding the toolbar after every click: UX review 2026-12-19, H2)
  const phone = () => matchMedia('(max-width: 860px)').matches;
  function toProfile(smooth) {
    const p = document.querySelector('#pl-panel .pl-tabs') || $('pl-profile'); if (!p) return;   // the tabs stay in view above the profile
    const behavior = smooth ? 'smooth' : 'auto';
    if (phone()) { window.scrollTo({ top: p.getBoundingClientRect().top + window.scrollY - 8, behavior }); return; }
    els.panel.scrollTo({ top: p.getBoundingClientRect().top - els.panel.getBoundingClientRect().top + els.panel.scrollTop - 8, behavior });
  }
  function pickScroll() {
    const p = $('pl-profile'); if (!p) return;
    const top = p.getBoundingClientRect().top - (phone() ? 0 : els.panel.getBoundingClientRect().top);
    if (top > 240) toProfile(true);
  }

  function detailSummary() {   // the dropdown button's text: the layers that are on
    const on = DETAIL.filter(([k]) => detail[k]).map(([, t]) => t);
    $('mv-detail-s').textContent = !on.length ? 'None' : on.length <= 2 ? on.join(', ') : on.length === DETAIL.length ? 'All layers' : `${on.length} layers`;
    $('mv-detail-b').title = on.join(', ') || 'No map detail';
  }

  // ---------- map ----------
  function declutter(labels, t) {   // point labels by priority (CBD, big airports, major centres, big ports); one that would overlap a placed label is hidden
    const placed = [];
    labels.selectAll('text.pl-lab').sort((a, b) => b.properties.pr - a.properties.pr).each(function (d) {
      const c = t.apply(this._c), w = 6.5 * this.textContent.length + 8, h = 16, x0 = c[0] - w / 2, y0 = c[1] - 13 - h;
      const hit = c[0] < 0 || c[1] < 0 || c[0] > W || c[1] > H || placed.some(b => x0 < b[2] && x0 + w > b[0] && y0 < b[3] && y0 + h > b[1]);
      this.style.display = hit ? 'none' : null; if (!hit) placed.push([x0, y0, x0 + w, y0 + h]);
    });
  }
  function frame(feats) {
    const box = $('pl-mapwrap').getBoundingClientRect();
    W = Math.max(320, Math.round(box.width)); H = Math.max(320, Math.round(box.height));
    els.map.attr('viewBox', `0 0 ${W} ${H}`);
    zoom.extent([[0, 0], [W, H]]).translateExtent([[0, 0], [W, H]]);
    els.map.selectAll('g').remove(); els.map.selectAll('defs').remove();
    const defs = els.map.append('defs');
    defs.append('clipPath').attr('id', 'pl-frame').append('rect').attr('width', W).attr('height', H);
    const hp = defs.append('pattern').attr('id', 'pl-special').attr('patternUnits', 'userSpaceOnUse').attr('width', 6).attr('height', 6).attr('patternTransform', 'rotate(45)');
    hp.append('rect').attr('width', 6).attr('height', 6).attr('fill', tok('--nodata'));
    hp.append('line').attr('x1', 0).attr('y1', 0).attr('x2', 0).attr('y2', 6).attr('stroke', tok('--surface')).attr('stroke-width', 2.2);
    els.tip.style.display = 'none';
    const fitTo = mainland(feats);
    const proj = fitProj(fitTo.collection);
    const root = els.map.append('g').attr('clip-path', 'url(#pl-frame)');
    const geo = root.append('g'), labels = root.append('g');
    const key = state.cbsa + W + 'x' + H;
    const apply = t => { geo.attr('transform', t); labels.selectAll('text, .pl-pt').attr('transform', function () { const c = t.apply(this._c); return `translate(${c[0]},${c[1]})`; }); declutter(labels, t); zoomT = { key, t }; };
    zoom.on('zoom', ev => apply(ev.transform));
    const t0 = zoomT && zoomT.key === key ? zoomT.t : d3.zoomIdentity;
    els.map.call(zoom.transform, t0);
    FRP = d3.geoPath(proj);
    return { path: d3.geoPath(proj), root: geo, labels, dropped: fitTo.dropped, place: sel => { sel.each(function (d) { this._c = d3.geoPath(proj).centroid(d); }); apply(zoomT && zoomT.key === key ? zoomT.t : t0); } };
  }
  // Colours. Scales "all metros" and "similar size": sevenths of the areas of the kind drawn in all 113 metro areas, or in the
  // metro areas of this one's size class (1-2.5M, 2.5-5M, 5M+), so rural counties do not set the scale. Scale "national": seven classes holding equal numbers of a national reference set, so one value gets one
  // colour in every metro (rates, ratios, medians and changes: all 3,431 atlas units; counts and pillar points: every area
  // in the atlas of the kind drawn). Scale "this metro": sevenths of the areas drawn (seven equal steps between the lowest
  // and highest when fewer than seven are drawn), to show the differences inside one metro.
  // Normalize (counts only: population, households, jobs, establishments, GDP, income, pillar points): as published, per
  // resident (per 1,000 residents, or dollars per resident; pillars: intensity, the area's share of US points over its share
  // of US residents), per square mile (pillars: per 1,000 square miles), or as a share of its metro's total.
  const CLASSES = 7;
  // indicator colour ramps (owner's request, 2026-12-25): the colour says what an indicator means (mock-up docs/mockups/indicator-ramps.html;
  // docs/mockups/ramp_a11y.py checks every ramp, light and dark, under simulated protanopia, deuteranopia and tritanopia). Counts, pillar
  // points and anything not listed keep the blue; the presidential margin keeps its red-blue bands.
  const RF = { good: ['#dcf1ea', '#00564c'], hard: ['#fde6d2', '#8a1c14'], ineq: ['#ebe4f4', '#46267a'], housing: ['#fbefcc', '#8a5800'], people: ['#f6e2ee', '#6c1d59'],
    parks: ['#e3f1d8', '#2b5d1c'], inst: ['#e5e9ee', '#2e3c4c'], commute: ['#e2e6f6', '#24317a'], industry: ['#e1eef0', '#174a52'], relig: ['#f6e3d8', '#783216'] };
  const GOOD = new Set(['median_hh_income', 'pc_personal_income', 'acs_income_per_resident', 'share_hh_inc_200k', 'share_bachelors', 'lf_participation', 'prime_age_employment', 'life_expectancy', 'upward_mobility']);
  const HARD = new Set(['poverty_rate', 'child_poverty_rate', 'share_income_transfers', 'share_hh_inc_under25k', 'unemployment_rate', 'share_uninsured', 'share_rent_burdened',
    'places_obesity', 'places_diabetes', 'places_smoking', 'places_mental_distress', 'places_depression', 'places_poor_health']);
  const RACE_HUE = { share_hispanic: '#d9822b', share_nh_white: '#8aa4b8', share_nh_black: '#6b4c9a', share_nh_asian: '#3a9e8f', share_nh_aian: '#c9b26b', share_nh_nhpi: '#c9b26b', share_nh_other: '#c9b26b', share_nh_two: '#c9b26b' };
  const SETTLE_ST = { share_settle_urban: 1, share_settle_dense_suburb: 3, share_settle_suburb: 5, share_settle_exurb: 7, share_settle_small_town: 8, share_settle_rural: 9 };
  const famOf = id => GOOD.has(id) || id === 'qcew_avg_weekly_wage' || id === 'gdp_per_job' ? 'good' : HARD.has(id) ? 'hard' : id === 'gini_income' || id === 'turnout_2024' ? 'ineq'
    : id === 'median_home_value' || id === 'share_owner_occupied' ? 'housing' : ['share_under18', 'share_65plus', 'share_foreign_born'].includes(id) ? 'people'
    : id === 'share_land_parks' ? 'parks' : id === 'share_land_institutional' ? 'inst' : ['share_no_vehicle', 'share_work_home', 'mean_commute_min'].includes(id) ? 'commute'
    : id.startsWith('share_jobs_') ? 'industry' : id.startsWith('rel_') ? 'relig' : null;
  // outcomes, option B: purple below the national middle, neutral in the middle seventh, green above (better off), whichever way the measure runs
  const DIV7 = ['#6a2c7a', '#9a6aae', '#d2bfdc', '#ecebe6', '#9dce95', '#4d9a4f', '#1c5e2b'];
  // fixed bands where a value has a natural middle: population change at zero (purple loss, green growth), jobs per employed resident at
  // one, in the jobs-housing role colours (bedroom to employment centre)
  const FIXED = {
    pop_change_2020_25: { e: [-5, -2, 0, 2, 5, 10], c: ['#6a2c7a', '#9a6aae', '#d2bfdc', '#e3ecd9', '#9dce95', '#4d9a4f', '#1c5e2b'], l: ['below −5%', '−5 to −2%', '−2 to 0%', '0 to 2%', '2 to 5%', '5 to 10%', '10% or more'],
      note: 'Fixed bands at zero, the same for every area and metro: purple for a loss of residents, green for a gain.' },
    jobs_per_employed_resident: { e: [0.35, 0.5, 0.8, 1.25, 2, 4], c: ['#5a1f0a', '#7b2d10', '#c46a2a', '#e9d9a8', '#7fb3c9', '#1f5f86', '#123e5c'], l: ['under 0.35', '0.35–0.5', '0.5–0.8', '0.8–1.25', '1.25–2', '2–4', '4 or more'],
      note: 'Fixed bands centred on one job per employed resident, the same for every area and metro, in the jobs-housing role colours: brown where residents far outnumber jobs (bedroom areas), blue where jobs do (employment centres).' } };
  const darkUI = () => { const t = document.documentElement.dataset.theme; return t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; };
  const seq7 = (a, b) => darkUI() ? d3.quantize(d3.interpolateLab(d3.interpolateLab(b, tok('--page') || '#0f0f0e')(0.45), a), CLASSES) : d3.quantize(d3.interpolateLab(a, b), CLASSES);
  const hue7 = c => { const L = d3.lab(c); if (L.l > 45) L.l = 45; return seq7(d3.interpolateLab(c, '#fff')(0.85), L.formatHex()); };
  const oFam = () => { const s = state.shade, id = s.slice(2); return s.startsWith('i:') && (GOOD.has(id) || HARD.has(id)) ? (GOOD.has(id) ? 'good' : 'hard') : null; };
  function shadeRamp() {
    const s = state.shade; if (!s.startsWith('i:') || !IND || shadeIsCount()) return null;
    const id = s.slice(2), o = oFam();
    if (o && state.oramp === 'mid') return o === 'good' ? DIV7 : [...DIV7].reverse();
    if (RACE_HUE[id]) return hue7(RACE_HUE[id]);
    if (SETTLE_ST[id] != null) return hue7(tok(ST_COL[SETTLE_ST[id]]));
    const f = RF[famOf(id)]; return f ? seq7(f[0], f[1]) : null;
  }
  // the viewer's own choice (owner's request, 2026-12-25): the key's ⇄ button reverses a one-way ramp (dark = high in the dark theme,
  // or pale = high in the light one); kept in this browser only, not in links. Diverging, fixed-band and vote colours never reverse.
  try { state.rev = localStorage.getItem('mv-ramp-rev') === '1'; } catch (e) { state.rev = false; }
  const revOk = () => !(oFam() && state.oramp === 'mid');
  const ramp = () => { const r = shadeRamp(), ip = seq(), out = r || d3.range(CLASSES).map(i => ip(0.1 + 0.9 * i / (CLASSES - 1))); return state.rev && revOk() ? out.slice().reverse() : out; };
  function classScale(refVals) {
    const q = d3.scaleQuantile().domain(refVals).range(ramp());
    return { q, refVals, th: [d3.min(refVals), ...q.quantiles(), d3.max(refVals)], c: v => v == null || !isFinite(v) ? tok('--nodata') : q(v) };
  }
  function stepScale(vals) {
    const lo = d3.min(vals), hi = d3.max(vals), q = d3.scaleQuantize().domain([lo, hi === lo ? lo + 1 : hi]).range(ramp());
    return { q, refVals: vals, th: [lo, ...q.thresholds(), hi], c: v => v == null || !isFinite(v) ? tok('--nodata') : q(v) };
  }
  const REF = { subareas: 'all 2,233 sub-districts', subarea: 'all 2,233 sub-districts', units: 'all 3,666 atlas units', districts: 'all 730 districts', subregions: 'all 188 sub-metros', metros: 'all 113 metro areas', unit: 'all 3,588 atlas units outside Puerto Rico', district: 'all 723 districts outside Puerto Rico', subregion: 'all 188 sub-metros', metro: 'the 111 metro areas outside Puerto Rico' };
  const VLV = { units: 'unit', districts: 'district', subregions: 'subregion', metros: 'metro', subareas: 'subarea', communities: 'community' };
  REF.communities = REF.community = 'the community areas loaded so far';   // all 13,681 once communities/all.json is in (injectAll)
  const popOf = (l, id) => IND ? indVal(IL(l, id), id, 'pop2025') : null;
  const landOf = (l, id) => { const t = IND && IND.land_sqmi && IND.land_sqmi[IL(l, id)]; return t ? t[id] : null; };
  const metroOf = (l, id) => l === 'community' ? ((COMM.byId.get(id) || {}).cbsa || COMM.metroOf.get(id)) : l === 'metro' ? id : l === 'district' ? (M.dists.get(id) || {}).cbsa : l === 'subregion' ? (M.subs.get(id) || {}).cbsa
    : l === 'unit' ? (window.AtlasGeo.unit(id) || {}).metro : l === 'subarea' && M.subprops.has(id) ? (window.AtlasGeo.unit(M.subprops.get(id).piece_id) || {}).metro : null;
  const normKey = () => state.shade.startsWith('p:') ? 'pil' : 'ind';
  const shadeIsPop = () => state.shade === 'g:pop2025' || state.shade === 'i:pop2025';
  const normNow = () => { const n = state.norm[normKey()]; return n === 'pop' && shadeIsPop() ? 'none' : n; };   // population per resident is always 1 (×1,000)
  const shadeIsCount = () => state.shade.startsWith('p:') || state.shade === 'g:pop2025' || (state.shade.startsWith('i:') && IND && catOf(state.shade.slice(2)).kind === 'count');
  const money = v => { const a = Math.abs(v); return (v < 0 ? '−' : '') + '$' + (a >= 1e9 ? (a / 1e9).toFixed(1) + 'B' : a >= 1e6 ? (a / 1e6).toFixed(1) + 'M' : a >= 1e4 ? fmt(Math.round(a)) : a.toFixed(0)); };
  function measure() {      // the measure shaded, before normalizing: {raw(l, id), count, label, f, col, pil, pid, dollars}
    const s = state.shade, lv = state.level;
    if ((s.startsWith('i:') || s === 'g:pop2025') && IND) {
      const iid = s === 'g:pop2025' ? 'pop2025' : s.slice(2), c = catOf(iid);
      return { raw: (l, id) => indVal(IL(l, id), id, iid), count: c.kind === 'count', label: c.label, f: v => fmtInd(c, v), col: s === 'g:pop2025' ? 'Residents' : c.label, dollars: c.unit === '$ thousands' ? 1000 : 0, refLv: c.kind === 'count' ? null : 'units' };
    }
    if (s.startsWith('p:') && PIL && PIL.val[s.slice(2)]) {
      const pid = s.slice(2), p = PILLARS.find(x => x[0] === pid);
      return { raw: (l, id) => pilVal(pid, l, id), count: true, label: p[1] + ' points', f: v => v == null ? '—' : f2(v), col: p[1].split(/[ ,&]/)[0] + ' pts', pil: true, pid, name: p[1] };
    }
    if (s === 'g:work_inside' && lv !== 'unit' && lv !== 'subarea') {   // work inside: districts and subregions only (commuting by district)
      return { raw: (l, id) => l === 'district' ? (M.dists.get(id) || {}).work_inside : l === 'subregion' ? (M.subs.get(id) || {}).work_inside : null, count: false, label: 'Work inside', f: v => v == null ? '—' : pct(v), col: 'Work inside',
        refIds: () => [...M.byId.values()].filter(m => !m.csa).flatMap(m => (lv === 'subregion' ? m.subregions : m.districts).map(f => fid(lv, f))) };
    }
    return null;
  }
  // settlement type (regions/atlas/tract_sources.py): the type of tract holding the most residents, a category
  // (typologies release B, 2026-12-18) ten classes since 2026-12-21 (dense urban), regions/typologies/settlement_v2.py: an ordered ramp (viridis, densest darkest)
  const ST_COL = ['--st-0', '--st-1', '--st-2', '--st-3', '--st-4', '--st-5', '--st-6', '--st-7', '--st-8', '--st-9'];
  // typologies release B (2026-12-18): data/places/types.json (regions/typologies/build_types_json.py), loaded on first use
  let TY = null, tyLoading = null;
  function loadTypes() {
    if (!tyLoading) tyLoading = getJSON(D + 'types.json').then(j => { TY = j; if (visible()) { redraw(); } return j; }).catch(() => null);
    return tyLoading;
  }
  const HOOD_C = ['#6b2c14', '#a8551b', '#e08a00', '#7fb3c9', '#2f7fb0', '#1f4f86', '#3f7a4a', '#d6127e', '#e0699f', '#7b4fc9', '#c0392b', '#e6c200', '#0f9ab0', '#5b6b73', '#b0b0b0'];
  const JH_C = ['#7b2d10', '#c46a2a', '#e9d9a8', '#7fb3c9', '#1f5f86'], SELF_C = ['#1d5f3a', '#6fae7c', '#d8c38a', '#b05a2a'];
  const MOM_C = ['#0b5d3b', '#2f9a5e', '#9ed3a3', '#d9d6c8', '#f0c060', '#e0743a', '#a3201c', '#ece9df'];
  const TYK = {
    hood: { menu: 'Neighbourhood type', where: 'community areas only', lv: ['community'], blk: 'hood', i: null, labels: () => TY.hood.labels, col: i => HOOD_C[i],
      title: 'Neighbourhood type', note: () => 'Residential character from ACS 2020–2024 tract counts summed to the community area: first special uses (workplace districts with 3+ jobs per employed resident, student quarters, seasonal and resort areas, retirement areas), then building form (high-rise, towers, apartments), rural and small-town areas, and otherwise the era its homes were built in (pre-war; postwar 1940–69; late-century 1970–89; turn-of-century 1990–2004; new growth 2005 on, by median year built). No race, ethnicity, birthplace, vote or religion field is read.' },
    jh: { menu: 'Jobs-housing role', where: 'community areas, sub-districts and districts', lv: ['community', 'subarea', 'district'], blk: 'jh', i: 0, labels: () => TY.jh.roles, col: i => JH_C[i],
      title: 'Jobs-housing role', note: () => 'Jobs per resident worker (LODES 8 origin–destination 2024, all jobs, with jobs moved off payroll addresses): employment centre 2+, job-rich 1.25–2, balanced 0.8–1.25, residential 0.5–0.8, bedroom under 0.5. Small areas lean to the ends: most residents of a community area work elsewhere.' },
    jhself: { menu: 'Work inside the area', where: 'community areas, sub-districts and districts', lv: ['community', 'subarea', 'district'], blk: 'jh', i: 1, labels: () => TY.jh.grades, col: i => SELF_C[i],
      title: 'Work inside the area (self-containment)', note: () => 'The share of resident workers who work in their own area (LODES 2024), graded within each level because the share falls as areas get smaller: high from 40% (districts), 22% (sub-districts) or 8% (community areas); moderate from 32%, 15% or 4%; low from 24%, 10% or 3%; very low below.' },
    mom: { menu: 'Local job momentum 2019–24 (LODES)', where: 'every level', lv: ['community', 'subarea', 'district', 'subregion', 'metro', 'unit'], blk: 'mom', i: 0, labels: () => TY.mom.grades, col: i => MOM_C[i],
      title: 'Local job momentum 2019–24', note: () => `All jobs at the workplace, LODES 8 2019 and 2024, against the covered metros’ ${TY.mom.ref > 0 ? '+' : ''}${TY.mom.ref.toFixed(1)}% (Michigan, whose latest file is 2021: its 2019–21 change carried to 2024 by the covered metros’ 2021–24 change before grading): surging +20 points or more, strong growth +8 to +20, growth +3 to +8, in step within 3, lagging below with jobs still up, declining (jobs down, up to 10%), steep decline (down more than 10%). Under 1,000 jobs in 2019: not graded. Jobs at their reported addresses; where one tract holds most of an area’s change the profile flags a likely reporting move. Every level sums the same tract jobs (districts, sub-metros, metros and atlas units since 2026-12-25); areas whose tracts end in different years carry each to 2024 first. Alaska has no LODES 2019 file, and Puerto Rico none at all.` },
  };
  // graduated bands of an indicator, as categories (owner's request, 2026-12-25: the make-up's 2024 vote and income)
  const GK = {
    vote7: { field: 'pres_margin_2024', edges: [-30, -15, -5, 5, 15, 30], title: '2024 presidential margin, in bands', menu: '2024 presidential margin (bands)',
      labels: ['R+30 or more', 'R+15 to 30', 'R+5 to 15', 'Within 5', 'D+5 to 15', 'D+15 to 30', 'D+30 or more'], cols: ['#8f1d1d', '#c8483e', '#eaa199', '#ddd7ca', '#9cbfe0', '#4f8ac2', '#1d4f8f'],
      note: 'Each area by its own 2024 presidential margin (two-party, from precinct results).' },
    inc6: { field: 'median_hh_income', edges: [50e3, 75e3, 100e3, 150e3, 200e3], title: 'Median household income, in bands', menu: 'Median household income (bands)',
      labels: ['Under $50k', '$50–75k', '$75–100k', '$100–150k', '$150–200k', '$200k or more'], cols: ['#f1e3b5', '#e3c46d', '#b9b56a', '#6fa38a', '#2e7a66', '#0d4f43'],
      note: 'Each area by its own median household income (ACS 2020–24).' } };
  const gkOf = (k, l, id) => {
    const g = GK[k], L = IND && IND.levels[IL(l, id)], r = L && L[id], v = r ? r[IDX.get(g.field)] : null;
    if (v == null || !isFinite(v) || (l === 'community' && isSpecial(id))) return null;
    let i = 0; while (i < g.edges.length && v >= g.edges[i]) i++; return i;
  };
  const catShade = () => state.shade === 'g:settle' || (state.shade.startsWith('g:') && (!!TYK[state.shade.slice(2)] || !!GK[state.shade.slice(2)]));
  const tyRow = (k, l, id) => { const t = TYK[k], L = TY && TY[t.blk].levels[IND_LEVEL[l]]; return L && L[id] != null ? L[id] : null; };
  const tyOf = (k, l, id) => { const r = tyRow(k, l, id), t = TYK[k]; return r == null ? null : t.i == null ? r : r[t.i]; };
  const stOf = (l, id) => { const t = IND && IND.settlement && IND.settlement.levels[IL(l, id)]; return t && t[id] != null ? t[id] : null; };
  const stLabel = v => v == null || !IND || !IND.settlement ? '—' : IND.settlement.labels[v];
  // owner's choices (2026-12-21): make-up as one stacked bar per typology; centre and district outlines drawn only on hover
  // business centres and employment districts coloured by type (default), job change or the share of jobs in a sector
  const WV = { type: 'Type', chg: 'Job change 2019–24', of: 'Office & professional jobs', he: 'Health jobs', ed: 'Education & government jobs', rv: 'Retail & visitor jobs', in: 'Industrial & logistics jobs', hp: 'High-pay jobs (centres)' };
  const WV_CHG = { th: [-10, -3, 3, 10, 25], col: ['#a3201c', '#e0743a', '#d9d6c8', '#9ed3a3', '#2f9a5e', '#0b5d3b'], lab: ['under −10%', '−10 to −3%', '−3 to +3%', '+3 to +10%', '+10 to +25%', '+25% or more'] };
  const WV_SH = { th: [0.1, 0.2, 0.35, 0.5, 0.7], col: ['#eef3f8', '#c6dbef', '#9ecae1', '#6baed6', '#3182bd', '#08519c'], lab: ['under 10%', '10–20%', '20–35%', '35–50%', '50–70%', '70% or more'] };
  const wvVal = q => { const v = state.wview; if (!q) return null; if (v === 'chg') return q.j0 ? 100 * (q.j1 / q.j0 - 1) : null; return q.sx && q.sx[v] != null ? q.sx[v] : null; };
  const wvCol = (q, typeCol) => { if (state.wview === 'type') return typeCol; const x = wvVal(q); if (x == null) return 'var(--nodata)'; const S = state.wview === 'chg' ? WV_CHG : WV_SH; let i = 0; while (i < S.th.length && x >= S.th[i]) i++; return S.col[i]; };
  const wvLine = q => { if (state.wview === 'type' || state.wview === 'chg') return ''; const x = wvVal(q); return `<div>${esc(WV[state.wview])} <span class="v">${x == null ? '—' : state.wview === 'chg' ? (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(1) + '%' : Math.round(100 * x) + '% of jobs'}</span></div>`; };
  const polyHl = id => { state.polyHl = id; d3.selectAll('path.pl-ctr, path.pl-emp').classed('pl-on', d => !!id && d && d.properties && d.properties.id === id).filter('.pl-on').raise(); };
  // the make-up of an area: its community areas' types, weighted by residents (jobs for momentum)
  const ANC = new Map();
  function commAnc(c) {
    if (ANC.has(c)) return ANC.get(c);
    const set = new Set(); let x = commParent(c);
    while (x) { set.add(x[0] + '|' + x[1]); if (x[0] === 'subarea' && M.subprops.has(x[1]) && M.subprops.get(x[1]).piece_id) set.add('unit|' + M.subprops.get(x[1]).piece_id); x = parentOf(x[0], x[1]); }
    ANC.set(c, set); return set;
  }
  const MK = [
    ['hood', 'Neighbourhood type', 'residents', c => tyRow('hood', 'community', c), () => TY.hood.labels, i => HOOD_C[i]],
    ['settle', 'Settlement type', 'residents', c => stOf('community', c), () => IND.settlement.labels, i => tok(ST_COL[i])],
    ['jh', 'Jobs-housing role', 'residents', c => { const r = tyRow('jh', 'community', c); return r ? r[0] : null; }, () => TY.jh.roles, i => JH_C[i]],
    ['mom', 'Local job momentum 2019–24', 'jobs', c => { const r = tyRow('mom', 'community', c); return r ? r[0] : null; }, () => TY.mom.grades, i => MOM_C[i]],
    // owner's request (2026-12-25): the 2024 vote and median household income graduated by community area; race and
    // ethnicity as one composite of the residents (a value only: race never enters points, scores, indices or groupings)
    ['vote7', '2024 presidential vote', 'residents', c => gkOf('vote7', 'community', c), () => GK.vote7.labels, i => GK.vote7.cols[i]],
    ['race', 'Race and ethnicity', 'residents', null, () => RACE_MK.map(r => r[0]), i => RACE_MK[i][2], c => {
      const r = (IND.levels.communities || {})[c]; if (!r) return null;
      const v = RACE_MK.slice(0, 4).map(x => { const q = r[IDX.get(x[1])]; return q == null ? null : q / 100; });
      if (v.some(q => q == null)) return null;
      return v.concat([Math.max(0, 1 - v.reduce((a, b) => a + b, 0))]);
    }],
    ['inc6', 'Community areas by median household income', 'residents', c => gkOf('inc6', 'community', c), () => GK.inc6.labels, i => GK.inc6.cols[i]]];
  const RACE_MK = [['Hispanic', 'share_hispanic', '#d9822b'], ['White', 'share_nh_white', '#8aa4b8'], ['Black', 'share_nh_black', '#6b4c9a'], ['Asian', 'share_nh_asian', '#3a9e8f'], ['Other & two or more', null, '#c9b26b']];
  function makeupOf(lv, id) {
    const pi = IDX.get('pop2025'), rows = IND.levels.communities || {};
    const cs = [...COMM.byId.entries()].filter(([c, a]) => inCur(a.cbsa) && (lv === 'metro' ? id === state.cbsa || a.cbsa === id : commAnc(c).has(lv + '|' + id))).map(([c]) => c);
    return MK.map(([k, title, by, cat, labels, col, comp]) => {
      const w = labels().map(() => 0); let tot = 0;
      for (const c of cs) {
        if (comp) { if (isSpecial(c)) continue; const q = comp(c); if (!q) continue; const x = (rows[c] || [])[pi] || 0; q.forEach((y, j) => { w[j] += x * y; }); tot += x; continue; }
        const v = cat(c); if (v == null) continue;
        const x = by === 'jobs' ? ((tyRow('mom', 'community', c) || [])[6] || 0) : ((rows[c] || [])[pi] || 0);
        w[v] += x; tot += x;
      }
      return { k, title, by, comp: !!comp, labels: labels(), col, sh: w.map(x => tot ? x / tot : 0), n: cs.length };
    });
  }
  function makeupHtml(lv, id) {
    if (lv === 'community' || NO_COMM.has(state.cbsa)) return '';
    const wait = [];
    if (!TY) wait.push(loadTypes());
    if (!commHas(state.cbsa)) wait.push(loadComm(state.cbsa));
    if (wait.length) { Promise.all(wait).then(() => { if (visible() && state.sel && state.sel.id === id) renderProfile(); else if (visible() && !state.sel && lv === 'metro') renderProfile(); }); return '<details class="pl-mk" open><summary>Make-up of this area</summary><p class="note">Loading the community areas…</p></details>'; }
    const mk = makeupOf(lv, id), ref = lv === 'metro' ? null : makeupOf('metro', state.cbsa);
    if (!mk[0].n) return '';   // an outer member area of a CSA: no community areas
    const pc = x => x >= 0.995 ? '100%' : x < 0.005 && x > 0 ? '<1%' : Math.round(100 * x) + '%';
    const blocks = mk.map((b, bi) => {
      const sk = 'g:' + b.k, idx = b.labels.map((_, i) => i).filter(i => b.sh[i] > 0 || (ref && ref[bi].sh[i] > 0));
      if (!idx.length) return '';
      const own = b.k === 'vote7' ? (() => { const L = IND.levels[IL(lv, id)], r = L && L[lv === 'metro' ? id : id], m = r ? r[IDX.get('pres_margin_2024')] : null; return m == null ? '' : ` · the area as a whole <b>${m >= 0 ? 'D' : 'R'}+${Math.abs(m).toFixed(0)}</b>`; })() : '';
      const head = `<div class="pl-mkh">${esc(b.title)} <span class="pl-of">share of ${b.by}${own}</span></div>`;
        return head + `<div class="pl-mkbar" role="img" aria-label="${esc(b.title + ': ' + idx.filter(i => b.sh[i] > 0).map(i => b.labels[i] + ' ' + pc(b.sh[i])).join(', '))}">${idx.filter(i => b.sh[i] > 0).map(i => `<span style="width:${(100 * b.sh[i]).toFixed(2)}%;background:${b.col(i)}" title="${esc(b.labels[i])}: ${pc(b.sh[i])}"></span>`).join('')}</div>`
          + `<div class="pl-mkl">${(b.comp || GK[b.k] ? idx.filter(i => b.sh[i] >= 0.01) : idx.filter(i => b.sh[i] >= 0.01).sort((x, y) => b.sh[y] - b.sh[x])).map(i => {
            const lab = `<span class="pl-sw" style="background:${b.col(i)}"></span>${esc(b.labels[i])} <span class="pl-of">${pc(b.sh[i])}${ref ? ' · metro ' + pc(ref[bi].sh[i]) : ''}</span>`;
            if (b.comp) { const f = RACE_MK[i][1]; if (!f) return `<span class="sw">${lab}</span>`; const on = state.shade === 'i:' + f;
              return `<button type="button" class="sw pl-swb${on ? ' on' : ''}" aria-pressed="${on}" data-mk="i:${f}|-1" title="${on ? 'Click again to clear' : 'Shade community areas by their share ' + esc(b.labels[i])}">${lab}</button>`; }
            const on = state.shade === sk && state.catSel === i;
            return `<button type="button" class="sw pl-swb${on ? ' on' : ''}" aria-pressed="${on}" data-mk="${sk}|${i}" title="${on ? 'Click again to clear the filter' : 'Shade community areas by ' + esc(b.title.toLowerCase()) + ', showing ' + esc(b.labels[i]) + ' only'}">${lab}</button>`; }).join('')}</div>`;
    }).join('');
    return `<details class="pl-mk" open><summary>Make-up of this area <span class="pl-of">from its ${fmt(mk[0].n)} community areas</span></summary>${blocks}<p class="note">Each community area counts once, with its own type, weighted by its 2025 residents (2024 jobs for job momentum); race and ethnicity sums its residents by group (ACS 2020–24, a value only). Click a type or band to shade the community areas by it and show only it; click it again to clear.</p></details>`;
  }
  // the area's types (typologies release B): neighbourhood type, jobs-housing role and work inside, job momentum
  function typesHtml(lv, id) {
    if (!TY) { loadTypes(); return ''; }
    const out = [], pc0 = v => v == null ? '—' : Math.round(100 * v) + '%', sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1);
    const h = tyRow('hood', lv, id);
    if (h != null) out.push(`<li>Neighbourhood type: <b>${esc(TY.hood.labels[h])}</b> <span class="small">(${esc(TY.hood.defs[h])})</span></li>`);
    const j = tyRow('jh', lv, id);
    if (j) out.push(`<li>Jobs-housing role: <b>${esc(TY.jh.roles[j[0]])}</b> <span class="small">(${j[2] == null ? '—' : j[2].toFixed(2)} jobs per resident worker; ${pc0(j[3])} of resident workers work here${j[1] == null ? '' : ', ' + esc(TY.jh.grades[j[1]].toLowerCase()) + ' for its level'})</span></li>`);
    const mo = tyRow('mom', lv, id);
    if (mo) out.push(`<li>Job momentum 2019–24: <b>${esc(TY.mom.grades[mo[0]])}</b> <span class="small">(${fmt(mo[5])} to ${fmt(mo[6])} jobs${mo[7] ? `, 2019–${String(mo[7]).slice(2)}` : ''}${mo[1] == null ? '' : ', ' + sg(mo[1]) + '%, ' + sg(mo[2]) + ' points against the covered metros'}${mo[3] ? '; ' + esc(mo[3]) : ''})</span>${mo[4] ? ' <span class="pl-flag" title="One tract holds most of the change: more likely an employer reporting its jobs at a new address than jobs moving">reporting move?</span>' : ''}</li>`);
    return out.length ? `<ul class="note pl-types">${out.join('')}</ul>` : '';
  }
  function shading() {      // {val(lv, id), sc, label, f, col, ref, note}
    if (state.shade === 'g:settle' && IND && IND.settlement) {
      const sc = { cat: true, c: v => v == null ? tok('--nodata') : tok(ST_COL[v]) };
      return { val: stOf, sc, label: 'Settlement type', f: stLabel, col: 'Settlement', note: '',
        cat: { title: 'Settlement type', labels: IND.settlement.labels, col: i => tok(ST_COL[i]), note: 'The type of census tract holding the most residents. Each tract is typed by the residents per square mile of land within 3 km of it: dense urban 15,000+, urban 5,500+ (or a downtown of 10,000+ jobs per square mile), dense suburb 4,000+, mid-density suburb 2,500+, suburb 750+, exurb 100+ in metropolitan counties; small town 750+ outside them; rural below. Two classes refine these: compact single-family (urban density with 75%+ of homes single-unit, under 10,000 jobs per square mile) and satellite town (a built-up tract in a Census urban area other than the metro’s main one, under 250,000 residents and 20% of the metro). The profile gives each area’s shares of residents by the six base types.' } };
    }
    const gk = state.shade.startsWith('g:') && GK[state.shade.slice(2)];
    if (gk) {
      const k = state.shade.slice(2), col = i => gk.cols[i];
      return { val: (l, id) => gkOf(k, l, id), sc: { cat: true, c: v => v == null ? tok('--nodata') : col(v) }, label: gk.title, f: v => v == null ? '—' : gk.labels[v], col: gk.menu, note: '',
        cat: { title: gk.title, labels: gk.labels, col, note: gk.note } };
    }
    const tk = state.shade.startsWith('g:') && TYK[state.shade.slice(2)];
    if (tk) {
      const k = state.shade.slice(2);
      if (!TY) { loadTypes(); return { val: () => null, sc: { cat: true, c: () => tok('--nodata') }, label: tk.title, f: () => '—', col: tk.menu, note: '', cat: { title: tk.title, labels: [], col: () => '', note: 'Loading…' } }; }
      const sc = { cat: true, c: v => v == null ? tok('--nodata') : tk.col(v) };
      return { val: (l, id) => tyOf(k, l, id), sc, label: tk.title, f: v => v == null ? '—' : tk.labels()[v], col: tk.menu, note: '', cat: { title: tk.title, labels: tk.labels(), col: tk.col, note: tk.note() } };
    }
    const B = measure(); if (!B) return null;
    const lv = state.level, norm = B.count ? normNow() : 'none';
    let val = B.raw, f = B.f, label = B.label, col = B.col, note = '';
    if (lv === 'community' && !B.count) { const v0 = val; val = (l, id) => l === 'community' && isSpecial(id) ? null : v0(l, id); }   // special land-use areas: not classed with the residential ones
    const ok = v => v != null && isFinite(v);
    if (norm === 'pop' && B.pil) {
      val = (l, id) => pilInt(B.pid, l, id); f = v => ok(v) ? f2(v) + '×' : '—'; label = B.name + ' intensity (US = 1×)'; col = B.col.replace(' pts', ' int.');
      note = 'Intensity: the area’s share of the pillar’s points over its share of US residents.';
    } else if (norm === 'pop') {
      val = (l, id) => { const v = B.raw(l, id), p = popOf(l, id); return v == null || !p ? null : B.dollars ? v * B.dollars / p : v * 1000 / p; };
      f = B.dollars ? v => ok(v) ? money(v) : '—' : v => ok(v) ? v.toFixed(1) : '—';
      label = B.label + (B.dollars ? ', $ per resident' : ' per 1,000 residents'); col = B.col + (B.dollars ? ' / res.' : ' / 1k res.');
    } else if (norm === 'land') {
      const k = B.dollars || (B.pil ? 1000 : 1);
      val = (l, id) => { const v = B.raw(l, id), a = landOf(l, id); return v == null || !a ? null : v * k / a; };
      f = B.dollars ? v => ok(v) ? money(v) : '—' : B.pil ? v => ok(v) ? f2(v) : '—' : v => ok(v) ? fmt(Math.round(v)) : '—';
      label = B.label + (B.dollars ? ', $ per square mile' : B.pil ? ' per 1,000 square miles' : ' per square mile'); col = B.col + (B.pil ? ' / 1k mi²' : ' / mi²');
    } else if (norm === 'metro') {
      val = (l, id) => { const v = B.raw(l, id), m = metroOf(l, id), t = m ? B.raw('metro', m) : null; return v == null || !t ? null : v / t; };
      f = v => ok(v) ? (100 * v).toFixed(1) + '%' : '—'; label = B.label + ', share of its metro'; col = B.col + ' share';
    }
    let sc, ref;
    if (isRaceShade()) note = 'ACS 2020–2024 (B03002): Hispanic or Latino of any race; the other groups are not Hispanic.';
    if (state.shade.startsWith('i:') && IND && catOf(state.shade.slice(2)).unit === 'points' && norm === 'none') {
      // presidential margins (2026-12-07): fixed bands centred on an even result, red for a Republican lead and blue for a
      // Democratic one, the same in every metro, so a colour always means the same margin
      const q = d3.scaleThreshold().domain(VOTE_BANDS).range(['#a32b2b', '#d65050', '#f0b2aa', '#e6e1d8', '#9ec5f4', '#3987e5', '#184f95']);
      sc = { q, th: [-100, ...VOTE_BANDS, 100], vote: true, c: v => v == null || !isFinite(v) ? tok('--nodata') : q(v) };
      return { val, sc, ref: 'fixed bands', label, f, col, note, norm };
    }
    const fx = state.shade.startsWith('i:') && norm === 'none' && FIXED[state.shade.slice(2)];
    if (fx) {
      const q = d3.scaleThreshold().domain(fx.e).range(fx.c);
      sc = { q, th: [null, ...fx.e, null], lab: fx.l, span: `${fx.l[0]} to ${fx.l[CLASSES - 1]}`, fixedNote: fx.note, c: v => v == null || !isFinite(v) ? tok('--nodata') : q(v) };
      return { val, sc, ref: 'fixed bands', label, f, col, note, norm };
    }
    if (fixedShade()) {   // comparisons off: fixed bands, the same for every area and metro, no quantiles
      const q = d3.scaleThreshold().domain(RACE_BANDS).range(ramp());
      sc = { q, th: [0, ...RACE_BANDS, 100], fixed: true, c: v => v == null || !isFinite(v) ? tok('--nodata') : q(v) };
      return { val, sc, ref: 'fixed bands', label, f, col, note, norm };
    }
    const scale = scaleNow();
    // community areas are classed among all community areas for every indicator (review 2026-12-05: rates were classed on
    // atlas units, which put 60-73% of a big city's areas in one class)
    const cq = lv === 'community' && scale === 'national' && norm === 'none' && !B.pil && (s => s && s.q)(commFile(state.cbsa));
    if (cq) {   // national septiles of all 13,681 community areas, from the build
      const d = commFile(state.cbsa), j = d.fields.indexOf(state.shade === 'g:pop2025' ? 'pop2025' : state.shade.slice(2)), th = j >= 0 ? d.q[j] : null;
      if (th) { const q = d3.scaleThreshold().domain(th.slice(1, -1)).range(ramp()); sc = { q, th, c: v => v == null || !isFinite(v) ? tok('--nodata') : q(v) }; ref = 'all 13,681 community areas'; }
    }
    if (sc) { /* set above */ }
    else if (scale === 'metros' || scale === 'size') {
      // urban reference: areas of the kind drawn in all 113 metro areas, or in those of this metro's size class
      const cls = sizeClass(metro().pop), ms = [...M.byId.values()].filter(m => !m.csa && (state.scale === 'metros' || sizeClass(m.pop) === cls));
      const idsOf = m => lv === 'community' ? (COMM.idsByMetro.get(m.id) || []) : areasOf(m, lv).map(fe => fid(lv, fe));
      const vals = ms.flatMap(m => idsOf(m).map(id => val(lvOf(lv, id), id))).filter(ok);
      sc = vals.length >= CLASSES ? classScale(vals) : stepScale(vals.length ? vals : [0]); sc.metroQ = vals.length >= CLASSES;
      ref = `the ${fmt(vals.length)} ${KINDS[lv]} in ${state.scale === 'metros' ? (lv === 'community' ? 'all 111 metro areas outside Puerto Rico' : 'all 113 metro areas') : `the ${ms.filter(m => idsOf(m).length).length} metro areas of ${SIZE_LABEL[cls]}`}`;
    } else if (scale === 'metro') {
      const vals = areasAt(lv).map(fe => { const id = fid(lv, fe); return val(lvOf(lv, id), id); }).filter(ok);
      // sevenths of the areas drawn (robust to one dominant area); equal steps when there are too few areas for sevenths
      sc = vals.length >= CLASSES ? classScale(vals) : stepScale(vals.length ? vals : [0]); sc.metroQ = vals.length >= CLASSES; ref = `the ${vals.length} areas drawn in this metro`;
    } else {
      let ids, l;
      if (B.refIds) { ids = B.refIds(); l = lv; }
      else if (B.pil) { l = lv; ids = [...PIL.val[B.pid][lv].keys()]; }
      else { const il = B.refLv && norm === 'none' ? B.refLv : IND_LEVEL[lv]; l = VLV[il]; ids = Object.keys(IND.levels[il] || {}); if (il === 'communities' && !COMM.all) loadCommAll(); }
      const vals = ids.map(id => val(l, id)).filter(ok);
      sc = classScale(vals); ref = REF[B.pil ? lv : (B.refLv && norm === 'none' ? B.refLv : IND_LEVEL[lv])] || REF[lv];
    }
    return { val, sc, ref, label, f, col, note, pil: B.pil, pid: B.pid, norm };
  }
  // subregions take categorical slots in ID order; districts the slot of their subregion (or their own in mid-size metros)
  function groupColors() {   // subareas take their piece's colour, community areas their parent's
    const m = metro(), slots = d3.range(1, 10).map(i => tok('--pl-c' + i)), out = new Map();
    if (m.csa) {
      const oc = new Map(m.members.map((c, i) => [c, slots[i % slots.length]])), GE = window.AtlasGeo;
      return id => { if (OUTER.has(id)) return tok('--nodata'); const c = M.byId.has(id) ? id : COMM.byId.has(id) ? COMM.byId.get(id).cbsa : M.dists.has(id) ? M.dists.get(id).cbsa : M.subprops.has(id) ? (GE.unit(M.subprops.get(id).piece_id) || {}).metro : (GE.unit(id) || {}).metro; return oc.get(c) || tok('--nodata'); };
    }
    const groups = m.big ? m.subregions.map(f => fid('subregion', f)) : m.districts.map(f => fid('district', f));
    // nine distinct slots (New York has nine subregions); beyond that, evenly spaced hues so no two groups share a colour
    const extra = groups.length > slots.length ? d3.quantize(t => d3.hsl(360 * t + 20, 0.55, 0.5).formatHex(), groups.length - slots.length) : [];
    groups.forEach((g, i) => out.set(g, i < slots.length ? slots[i] : extra[i - slots.length]));
    return id => { if (COMM.byId.has(id)) id = COMM.byId.get(id).p; if (M.subprops.has(id)) id = M.subprops.get(id).district_id || M.subprops.get(id).piece_id; if (out.has(id)) return out.get(id); const d = M.dists.get(id); if (d) return out.get(d.subregion_id) || out.get(id); const u = M.units.get(id); if (u) { const dd = M.dists.get(u.district); return out.get(dd && dd.subregion_id) || out.get(u.district); } return tok('--nodata'); };
  }
  function redraw() {
    if (!ready || !state.cbsa) return;
    const m = metro(), lv = state.level, feats = areasAt(lv);
    if (lastPlace !== state.cbsa) { lastPlace = state.cbsa; els.panel.scrollTop = 0; }
    hashNow(); src();
    const sh = shading(), gc = groupColors();
    const pick = sh && sh.cat && state.catSel != null ? state.catSel : null;   // a picked category: the other areas greyed
    const fill = id => lv === 'community' && isSpecial(id) && (!sh || sh.val(lvOf(lv, id), id) == null) ? 'url(#pl-special)' : sh ? (pick != null && sh.val(lvOf(lv, id), id) !== pick ? tok('--nodata') : sh.sc.c(sh.val(lvOf(lv, id), id))) : gc(id);
    state.fill = fill; state.sh = sh;
    legend(sh, mainland(m.districts).dropped);   // before the frame, which fits the map beside it
    const fr = frame(m.districts), { path, root } = fr;
    root.append('g').attr('class', 'pl-shapes' + (state.wview !== 'type' && (detail.centres || detail.districts) ? ' pl-muted' : '')).selectAll('path').data(feats).join('path').attr('class', 'pl-shape').attr('d', path).attr('fill', f => fill(fid(lv, f)))
      .on('pointerenter pointermove', (ev, f) => { highlight(fid(lv, f)); place(ev, tipHtml(lvOf(lv, fid(lv, f)), fid(lv, f))); })
      .on('pointerleave', () => { highlight(); els.tip.style.display = 'none'; })
      .on('click', (ev, f) => pickArea(lvOf(lv, fid(lv, f)), fid(lv, f)));
    const L = detailNow();
    if (L) {
      const dg = root.append('g').attr('class', 'pl-detail');
      if (detail.parks && L.land) dg.selectAll('path.pl-lu-park').data(L.land.features).join('path').attr('class', 'pl-lu pl-lu-park').attr('d', path);
      if (detail.inst && L.inst) dg.selectAll('path.pl-lu-i').data(L.inst.features).join('path').attr('class', f => 'pl-lu pl-lu-i pl-lu-' + f.properties.c).attr('d', path);
      if (detail.water) dg.selectAll('path.pl-water').data(L.water.features).join('path').attr('class', 'pl-water').attr('d', path);
      if (detail.urban) dg.selectAll('path.pl-urban').data(L.urban.features).join('path').attr('class', 'pl-urban').attr('d', path);
      if (L.lines) {   // a halo in the surface colour under each line keeps it legible on any shading
        for (const [on, kind, fc] of [[detail.roads, 'road', L.lines.roads], [detail.rail, 'rail', L.lines.rail]]) {
          if (!on) continue;
          dg.selectAll(`path.pl-${kind}-case`).data(fc.features).join('path').attr('class', f => `pl-case pl-${kind}-case pl-${kind}-case-${f.properties.k}`).attr('d', path);
          dg.selectAll(`path.pl-${kind}`).data(fc.features).join('path').attr('class', f => `pl-${kind} pl-${kind}-${f.properties.k}`).attr('d', path);
        }
      }
      if (detail.districts && L.districts) dg.selectAll('path.pl-emp').data(L.districts.features.filter(f => !state.empSel || state.wview !== 'type' || f.properties.t === state.empSel)).join('path').attr('class', 'pl-emp').attr('d', path)
        .style('fill', f => wvCol(f.properties, ECOL[f.properties.t] || 'var(--ctr)')).style('stroke', f => wvCol(f.properties, ECOL[f.properties.t] || 'var(--ctr)'));
      if (detail.centres) dg.selectAll('path.pl-ctr').data(L.centres.features.filter(f => !state.ctrSel || state.wview !== 'type' || f.properties.f === state.ctrSel)).join('path').attr('class', f => 'pl-ctr pl-ctr-' + f.properties.k).attr('d', path)
        .style('stroke', f => wvCol(f.properties, FCOL[f.properties.f] || 'var(--ctr)')).style('fill', f => wvCol(f.properties, FCOL[f.properties.f] || 'var(--ctr)'));
    }
    const ge = root.append('g');
    if (lv === 'subarea' || lv === 'community') ge.selectAll('path.pl-unit-edge').data(m.districts).join('path').attr('class', 'pl-dist-edge').attr('d', path);
    if (lv === 'community') {   // sub-district lines for context
      const subs = subsOf(m);
      ge.selectAll('path.pl-sub3').data(subs).join('path').attr('class', 'pl-sub').attr('d', path);
    }
    if (lv === 'unit') ge.selectAll('path.pl-sub-halo').data(m.districts).join('path').attr('class', 'pl-dist-edge').attr('d', path);
    if (lv !== 'subregion' && m.big) {
      ge.selectAll('path.pl-sr-halo').data(m.subregions).join('path').attr('class', 'pl-sr-halo').attr('d', path);
      ge.selectAll('path.pl-sr-edge').data(m.subregions).join('path').attr('class', 'pl-sr-edge').attr('d', path);
    }
    if (lv === 'unit' && state.lines) {
      const subs = subsOf(m);
      ge.selectAll('path.pl-sub-halo2').data(subs).join('path').attr('class', 'pl-sub-halo').attr('d', path);
      ge.selectAll('path.pl-sub2').data(subs).join('path').attr('class', 'pl-sub').attr('d', path);
    }
    ge.append('g').attr('class', 'pl-selg');
    if (lv === 'community' && !commHas(state.cbsa)) root.append('text').attr('x', W / 2).attr('y', H / 3).attr('text-anchor', 'middle').attr('class', 'pl-loadnote').text(COMM.loading.has(state.cbsa) ? 'Loading the community areas…' : 'No community areas');
    if (lv !== 'unit' && lv !== 'subarea' && lv !== 'community' && lv !== 'metro') fr.place(fr.labels.selectAll('text').data(feats.filter(f => !f.properties.outer)).join('text').attr('class', 'pl-num')
      .attr('fill', f => ink(fill(fid(lv, f)))).text(f => lv === 'subregion' ? 'SM' + num(fid(lv, f)) : num(fid(lv, f))));
    const ptf = (xy, props) => ({ type: 'Feature', properties: props, geometry: { type: 'Point', coordinates: xy } });
    const hideTip = () => { els.tip.style.display = 'none'; };
    if (L && detail.ports && L.ports) {   // seaports: a diamond at each terminal point, sized by tonnage; the port's name at its first point
      const pts = L.ports.flatMap(p => p[3].map((xy, j) => ptf(xy, { n: p[0], t: p[1], e: p[2], first: !j, pr: 5e8 + p[1] / 1e3 })));
      const sz = t => Math.max(36, Math.min(170, 16 * Math.sqrt(t / 1e6)));
      fr.place(fr.labels.selectAll('path.pl-port').data(pts).join('path').attr('class', 'pl-pt pl-port').attr('d', f => d3.symbol(d3.symbolDiamond, sz(f.properties.t))())
        .on('pointerenter pointermove', (ev, f) => place(ev, `<b>${esc(f.properties.n)}</b><div class="m">Seaport (USACE port area)</div><div>Cargo, 2024 <span class="v">${fmt(f.properties.t)} short tons</span></div>${f.properties.e ? `<div>Containers, 2023 <span class="v">${fmt(f.properties.e)} TEU</span></div>` : ''}`))
        .on('pointerleave', hideTip));
      fr.place(fr.labels.selectAll('text.pl-port-lab').data(pts.filter(f => f.properties.first && f.properties.t >= 10e6)).join('text').attr('class', 'pl-lab pl-port-lab').attr('dy', -10).text(f => f.properties.n.split(',')[0].replace(/^Port of /, '')));
    }
    if (L && detail.airports && L.airports) {   // airports: a plane in a disc sized by passengers; the code labelled at 1M+ boardings
      const pts = L.airports.map(a => ptf([a[0], a[1]], { id: a[2], n: a[3], p: a[4], c: a[5], pr: 2e9 + a[4] }));
      const r = f => Math.max(5.5, Math.min(11, 3.2 + 1.3 * Math.sqrt(f.properties.p / 1e6)));
      const g = fr.labels.selectAll('g.pl-air').data(pts).join('g').attr('class', 'pl-pt pl-air')
        .on('pointerenter pointermove', (ev, f) => place(ev, `<b>${esc(f.properties.n)}</b> (${esc(f.properties.id)})<div class="m">Airport</div><div>Passengers boarded, 2025 <span class="v">${fmt(f.properties.p)}</span></div>${f.properties.c ? `<div>All-cargo landed weight <span class="v">${fmt(Math.round(f.properties.c / 2000))} tons</span></div>` : ''}`))
        .on('pointerleave', hideTip);
      g.append('circle').attr('r', r); g.append('path').attr('d', PLANE).attr('transform', f => `scale(${r(f) / 6.5})`);
      fr.place(g);
      fr.place(fr.labels.selectAll('text.pl-air-lab').data(pts.filter(f => f.properties.p >= 1e6)).join('text').attr('class', 'pl-lab pl-air-lab').attr('dy', -13).text(f => f.properties.id));
    }
    // hover shows a card; a click or tap pins it until the next click on the map (touch has no hover)
    const tipOn = html => [(ev, f) => { if (!tipPinned) { place(ev, html(f)); polyHl(f.properties.id); } }, () => { if (!tipPinned) { els.tip.style.display = 'none'; polyHl(state.ptHl); } },
      (ev, f) => { ev.stopPropagation(); tipPinned = false; place(ev, html(f)); polyHl(f.properties.id); tipPinned = true; workPick(f.properties.id); }];
    root.on('click.tip', () => { if (tipPinned) { tipPinned = false; els.tip.style.display = 'none'; polyHl(state.ptHl); } });
    if (L && detail.districts && L.districts) {   // employment districts: a square at a point inside each, sized by jobs, coloured by type
      const pts = L.districts.features.filter(d => !state.empSel || state.wview !== 'type' || d.properties.t === state.empSel).map(d => ptf(d.properties.c, Object.assign({}, d.properties, { pr0: d.properties.pr, pr: 3e8 + d.properties.j })));
      const [mv, lv2, ck] = tipOn(f => empTip(Object.assign({}, f.properties, { pr: f.properties.pr0 })) + wvLine(f.properties));
      fr.place(fr.labels.selectAll('rect.pl-emp-pt').data(pts).join('rect').attr('class', f => 'pl-pt pl-emp-pt' + (f.properties.id === state.ptHl ? ' pl-hl' : ''))
        .attr('width', f => 2 * Math.max(3, Math.min(8, Math.sqrt(f.properties.j / 1000) * 0.8))).attr('height', f => 2 * Math.max(3, Math.min(8, Math.sqrt(f.properties.j / 1000) * 0.8)))
        .attr('x', f => -Math.max(3, Math.min(8, Math.sqrt(f.properties.j / 1000) * 0.8))).attr('y', f => -Math.max(3, Math.min(8, Math.sqrt(f.properties.j / 1000) * 0.8)))
        .style('fill', f => wvCol(f.properties, ECOL[f.properties.t] || 'var(--ctr)')).attr('role', 'button').attr('aria-label', f => f.properties.n + ', employment district')
        .on('pointerenter pointermove', mv).on('pointerleave', lv2).on('click', ck));
    }
    if (L && detail.centres) {   // centre points over everything, sized by jobs, coloured by function, labelled when CBD or major (unscaled by zoom)
      const pts = L.points.filter(p => !state.ctrSel || state.wview !== 'type' || p[6] === state.ctrSel).map(p => ({ type: 'Feature', properties: { id: p[2], k: p[3], n: p[4], j: p[5], f: p[6], g: p[7], pr: (p[3] === 'cbd' ? 4e9 : 1e9) + p[5] }, geometry: { type: 'Point', coordinates: [p[0], p[1]] } }));
      const byId = new Map(L.centres.features.map(c => [c.properties.id, c.properties]));
      const big = pts.filter(p => p.properties.k === 'cbd' || p.properties.k === 'major');
      const [mv, lv2, ck] = tipOn(f => ctrTip(byId.get(f.properties.id) || f.properties) + wvLine(byId.get(f.properties.id)));
      fr.place(fr.labels.selectAll('circle.pl-ctr-pt').data(pts).join('circle').attr('class', f => 'pl-pt pl-ctr-pt pl-ctr-pt-' + f.properties.k + (f.properties.id === state.ptHl ? ' pl-hl' : ''))
        .attr('r', f => Math.max(3, Math.min(11, Math.sqrt(f.properties.j / 1000) * 0.9))).style('fill', f => wvCol(byId.get(f.properties.id), FCOL[f.properties.f] || 'var(--ctr)'))
        .attr('role', 'button').attr('aria-label', f => f.properties.n + ', ' + (CTR_KIND[f.properties.k] || 'business centre'))
        .on('pointerenter pointermove', mv).on('pointerleave', lv2).on('click', ck));
      fr.place(fr.labels.selectAll('text.pl-ctr-lab').data(big).join('text').attr('class', 'pl-lab pl-ctr-lab').attr('dy', -12).text(f => f.properties.n));
    }
    state.path = path;
    polyHl(state.ptHl);
    renderTable(); renderProfile(); renderLists(); highlight();
  }
  function legend(sh, dropped) {
    const m = metro(), lv = state.level;
    if (sh && sh.cat) {
      const C = sh.cat, ids = areasAt(lv).map(f => fid(lv, f)), cnt = C.labels.map(() => 0);
      ids.forEach(id => { const v = sh.val(lvOf(lv, id), id); if (v != null) cnt[v]++; });
      const pk = state.catSel != null && cnt[state.catSel] ? state.catSel : null;
      els.legend.html(`<div class="lt">${esc(C.title)} <span class="small">· ${pk == null ? 'click a type to show only it' : `showing ${esc(C.labels[pk])} only · <button type="button" class="lnk" data-catall="1">show all</button>`}</span></div><div class="row">${C.labels.map((t, i) => cnt[i] ? `<button type="button" class="sw pl-swb${pk === i ? ' on' : ''}${pk != null && pk !== i ? ' off' : ''}" data-ci="${i}" aria-pressed="${pk === i}"><span class="pl-sw" style="background:${C.col(i)}"></span>${esc(t)} <span class="pl-of">${cnt[i]}</span></button>` : '').join('')}</div>
        <div class="small">${esc(C.note)}${dropped ? ' Inhabited offshore islands lie outside this frame.' : ''}</div>`);
    } else if (sh) {
      const th = sh.sc.th;
      const of = oFam();
      els.legend.html(`<div class="lt">${esc(sh.label)}</div>${of ? `<div class="small pl-oramp">Colours: <button type="button" class="lnk${state.oramp !== 'mid' ? ' on' : ''}" data-oramp="dir" aria-pressed="${state.oramp !== 'mid'}">by direction</button> · <button type="button" class="lnk${state.oramp === 'mid' ? ' on' : ''}" data-oramp="mid" aria-pressed="${state.oramp === 'mid'}">above or below the middle</button></div>` : ''}
        <div class="row pl-ramp">${sh.sc.q.range().map((col, i) => `<span class="pl-sw" style="background:${col}" title="${esc(sh.sc.lab ? sh.sc.lab[i] : sh.f(th[i]) + ' to ' + sh.f(th[i + 1]))}"></span>`).join('')}${!sh.sc.vote && !sh.sc.fixedNote && revOk() ? `<button type="button" class="pl-rev" data-rev aria-pressed="${!!state.rev}" title="Reverse the colour order" aria-label="Reverse the colour order">⇄</button>` : ''}
          <span class="pl-v">${sh.sc.vote ? 'R+30 or more to D+30 or more' : sh.sc.span ? esc(sh.sc.span) : `${esc(sh.f(th[0]))} to ${esc(sh.f(th[CLASSES]))}`}</span><span><span class="pl-sw" style="background:var(--nodata)"></span> no value</span></div>
        <div class="small">${of ? (state.oramp === 'mid' ? 'Green: better off than the middle seventh, purple: worse off, neutral: the middle seventh. ' : of === 'good' ? 'Deeper teal: better off. ' : 'Deeper red: more hardship. ') : ''}${sh.sc.fixedNote ? esc(sh.sc.fixedNote) + ' ' : ''}${sh.sc.fixedNote ? '' : sh.sc.vote ? `Fixed bands centred on an even result, the same for every area and metro: R+30 or more, R+15–30, R+5–15, within 5 points, D+5–15, D+15–30, D+30 or more (red: Republican lead; blue: Democratic lead). Margins are shares of all presidential votes; precinct results placed in census tracts.` : sh.sc.fixed ? `Fixed bands, the same for every area and every metro: ${RACE_BANDS.concat(100).map((b, i) => (i ? RACE_BANDS[i - 1] : 0) + '–' + b + '%').join(', ')} of residents. Compare by race and ethnicity is off (in the profile), so the shares are not ranked or placed against other areas.` : scaleNow() === 'metro' ? (sh.sc.metroQ ? `Rescaled to this metro: sevenths of ${sh.ref}.` : `Rescaled to this metro: seven equal steps from the lowest to the highest of ${sh.ref}.`) : scaleNow() === 'metros' || scaleNow() === 'size' ? `${scaleNow() === 'metros' ? 'All metros' : 'Similar size'}: sevenths of ${sh.ref} (no rural areas).` : `National classes: sevenths of ${sh.ref}.`} Hover a swatch for its range.${sh.note ? ' ' + sh.note : ''}${sh.pil ? (window.AtlasGeo.native[sh.pid] ? ' Built on atlas units: points placed in pieces and subareas from the pillar\u2019s own sites.' : ' Points in county pieces are keyed (estimated).') : ''}${dropped ? ' Inhabited offshore islands lie outside this frame.' : ''}</div>`);
    } else {
      els.legend.html(`<div class="lt">${m.csa ? 'Member areas' : m.big ? 'Sub-Metros' : 'Districts'}</div><div class="row">${m.big ? `<span class="sw"><i class="ln" style="background:var(--ink)"></i>Sub-Metro boundary</span>` : ''}${lv === 'unit' ? `<span class="sw"><i class="ln" style="background:var(--ink-2);height:1.5px"></i>District boundary</span>` : ''}</div>
        <div class="small">${m.csa ? 'Colour: member metro; grey: outer member areas (atlas units).' : `Colour: ${m.big ? 'sub-metro' : 'district'}, matching the table.${lv !== 'unit' ? ' Numbers are the last digits of the area ID.' : ''}`}${dropped ? ' Inhabited offshore islands lie outside this frame.' : ''}</div>
        ${state.shade === 'g:work_inside' && (lv === 'unit' || lv === 'subarea') ? `<div class="small"><b>Work inside</b> is measured for districts and sub-metros only (commuting by district), so ${lv === 'unit' ? 'atlas units' : 'sub-districts'} show ${m.big ? 'sub-metro' : 'district'} colours. Switch the level to Districts${m.big ? ' or Sub-Metros' : ''} to shade by it.</div>` : ''}`);
    }
    const L = detailNow(), on = DETAIL.filter(([k]) => detail[k]);
    if (on.length) {   // compact rows by group, one swatch per layer that is on; institutions, highways and rail by the classes this metro has
      const sw = (cls, t, n) => `<span class="sw"><span class="pl-sw ${cls}"></span>${t}${n != null ? ` <span class="pl-of">${n}</span>` : ''}</span>`;
      const ln = (kind, k, t) => `<span class="sw"><svg class="pl-lsw" width="20" height="10" aria-hidden="true"><path class="pl-case pl-${kind}-case pl-${kind}-case-${k}" d="M1,5H19"/><path class="pl-${kind} pl-${kind}-${k}" d="M1,5H19"/></svg>${t}</span>`;
      const has = (fc, cls) => Object.keys(cls).filter(k => fc && fc.features.some(f => (f.properties.k || f.properties.c) === k));
      const SHORT = { r: 'Freight', p: 'Intercity & commuter', s: 'Subway', l: 'Light rail', i: 'Interstate', f: 'Freeway' };
      const part = ([k, t]) => {
        if (k === 'parks') return sw('pl-lu-park', 'Parks');
        if (k === 'roads' || k === 'rail') { const kind = k === 'roads' ? 'road' : 'rail'; return !L.lines ? `<span class="sw">${t} <span class="pl-of">loading…</span></span>` : has(L.lines[k], k === 'roads' ? ROAD : RAIL).map(c => ln(kind, c, SHORT[c])).join('') || `<span class="sw">${t} <span class="pl-of">none</span></span>`; }
        if (k === 'airports') return `<span class="sw"><svg class="pl-lsw" width="12" height="12" aria-hidden="true"><g class="pl-air" transform="translate(6,6)"><circle r="5.5"/><path d="${PLANE}" transform="scale(.8)"/></g></svg>Airports <span class="pl-of">${(L.airports || []).length}</span></span>`;
        if (k === 'ports') return `<span class="sw"><svg class="pl-lsw" width="12" height="12" aria-hidden="true"><path class="pl-port" d="${d3.symbol(d3.symbolDiamond, 60)()}" transform="translate(6,6)"/></svg>Seaports <span class="pl-of">${(L.ports || []).length}</span></span>`;
        if (k === 'centres' && state.wview !== 'type') return `<span class="sw">${t} <span class="pl-of">${L.points.length}</span></span>`;
        if (k === 'districts' && state.wview !== 'type') return `<span class="sw">${t} <span class="pl-of">${(L.districts || { features: [] }).features.length}</span></span>`;
        if (k === 'centres') {   // functions present, then the kinds by outline
          const fs = Object.keys(FCOL).filter(c => L.points.some(p => p[6] === c));
          return `<span class="sw">${t} <span class="pl-of">${L.points.length}</span></span>` + fs.map(c => `<button type="button" class="sw pl-swb${state.ctrSel === c ? ' on' : ''}${state.ctrSel && state.ctrSel !== c ? ' off' : ''}" data-cf="${esc(c)}" aria-pressed="${state.ctrSel === c}" title="${state.ctrSel === c ? 'Show every business centre' : 'Show only ' + esc(c.toLowerCase()) + ' centres'}"><span class="pl-sw" style="background:${FCOL[c]};border-radius:50%;width:9px"></span>${esc(c)} <span class="pl-of">${L.points.filter(p => p[6] === c).length}</span></button>`).join('')
            + `<span class="sw"><svg class="pl-lsw" width="18" height="10" aria-hidden="true"><rect x="1" y="1" width="16" height="8" class="pl-ctr pl-ctr-major"/></svg>dense</span><span class="sw"><svg class="pl-lsw" width="18" height="10" aria-hidden="true"><rect x="1" y="1" width="16" height="8" class="pl-ctr pl-ctr-local"/></svg>local</span>`;
        }
        if (k === 'districts') {
          const ts = Object.keys(ECOL).filter(c => (L.districts || { features: [] }).features.some(d => d.properties.t === c));
          return `<span class="sw">${t} <span class="pl-of">${(L.districts || { features: [] }).features.length}</span></span>` + ts.map(c => `<button type="button" class="sw pl-swb${state.empSel === c ? ' on' : ''}${state.empSel && state.empSel !== c ? ' off' : ''}" data-et="${esc(c)}" aria-pressed="${state.empSel === c}" title="${state.empSel === c ? 'Show every employment district' : 'Show only ' + esc(c.toLowerCase()) + ' districts'}"><span class="pl-sw" style="background:${ECOL[c]}"></span>${esc(c)} <span class="pl-of">${L.districts.features.filter(d => d.properties.t === c).length}</span></button>`).join('');
        }
        return sw('pl-dk-' + k, t, null);
      };
      const rows = !L ? ['<span class="pl-of">Map detail loading…</span>'] : DETAIL_GROUPS.flatMap(([g, ks]) => {
        const out = [], items = ks.filter(([k]) => detail[k] && k !== 'inst').map(part).join('');
        const econ = g === 'Economy' && (detail.centres || detail.districts);
        const wsel = econ ? `<label class="pl-wv">Colour by <select class="pl-wvs" aria-label="Colour business centres and employment districts by">${Object.entries(WV).filter(([v]) => v !== 'hp' || detail.centres).map(([v, t]) => `<option value="${v}"${state.wview === v ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select></label>` : '';
        if (items) out.push(`<div class="pl-dk-row"><span class="pl-dk-g">${g === 'Land and water' ? 'Land' : g}</span>${wsel}${items}</div>`);
        if (econ && state.wview !== 'type') { const S = state.wview === 'chg' ? WV_CHG : WV_SH; out.push(`<div class="pl-dk-row"><span class="pl-dk-g"></span>${S.col.map((c, i) => `<span class="sw"><span class="pl-sw" style="background:${c}"></span>${S.lab[i]}</span>`).join('')}<span class="sw"><span class="pl-sw" style="background:var(--nodata)"></span>no value</span></div>`); }
        if (g === 'Land and water' && detail.inst) out.push(`<div class="pl-dk-row"><span class="pl-dk-g">Institutions</span>${has(L.inst, INST).map(c => sw('pl-lu-' + c, INST[c].replace(' grounds', '').replace(' centre', ''))).join('') || '<span class="pl-of">none</span>'}</div>`);
        return out;
      });
      els.legend.append('div').attr('class', 'pl-dkey').html(rows.join(''));
    }
    if (lv === 'community' && commHas(state.cbsa) && [...COMM.byId.values()].some(a => inCur(a.cbsa) && a.k === 'special')) els.legend.append('div').attr('class', 'small').html('<span class="sw"><span class="pl-sw pl-dk-special"></span>Special land-use area (park, airport, base, campus…): not classed with residential areas</span>');
    if (lv === 'unit' && state.lines) els.legend.append('div').attr('class', 'small').html(`<span class="sw"><i class="ln" style="background:none;border-top:1.5px dashed var(--ink)"></i>Sub-districts</span>`);
    // click to filter (typologies): a type in a categorical shade, a centre function, an employment-district type; again to clear
    els.legend.selectAll('[data-ci]').on('click', function () { const i = +this.dataset.ci; state.catSel = state.catSel === i ? null : i; redraw(); });
    els.legend.selectAll('[data-catall]').on('click', () => { state.catSel = null; redraw(); });
    els.legend.selectAll('[data-rev]').on('click', () => { state.rev = !state.rev; try { localStorage.setItem('mv-ramp-rev', state.rev ? '1' : '0'); } catch (e) { /* storage off */ } redraw(); });
    els.legend.selectAll('[data-oramp]').on('click', function () { state.oramp = this.dataset.oramp === 'mid' ? 'mid' : 'dir'; redraw(); hashNow(); });
    els.legend.selectAll('[data-cf]').on('click', function () { state.ctrSel = state.ctrSel === this.dataset.cf ? null : this.dataset.cf; redraw(); });
    els.legend.selectAll('[data-et]').on('click', function () { state.empSel = state.empSel === this.dataset.et ? null : this.dataset.et; redraw(); });
    els.legend.selectAll('select.pl-wvs').on('change', function () { state.wview = WV[this.value] ? this.value : 'type'; redraw(); });
    const lgEl = els.legend.node();
    for (const d of [...lgEl.children]) {   // method notes longer than a line or two go behind "About this map"
      if (d.matches('div.small') && d.textContent.length > 150) {
        const det = document.createElement('details'); det.className = 'pl-lnote';
        det.innerHTML = '<summary>About this map</summary>'; d.replaceWith(det); det.append(d);
      }
    }
    const lt = lgEl.querySelector('.lt');
    if (lt) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'pl-lgx';
      const filtered = state.catSel != null || !!state.ctrSel || !!state.empSel;   // a filter in force keeps the key open, so its "show all" stays in reach
      const set = () => { lgEl.classList.toggle('min', legendMin() && !filtered); const mn = legendMin() && !filtered; b.setAttribute('aria-expanded', String(!mn)); b.textContent = mn ? 'Show key' : 'Hide'; b.setAttribute('aria-label', mn ? 'Show the map key' : 'Hide the map key'); };
      b.addEventListener('click', () => { try { localStorage.setItem('mv-legend-min', legendMin() ? '0' : '1'); } catch (e) { /* storage off */ } legendMinNow = !legendMin(); set(); redraw(); });
      lt.append(b); set();
    }
  }
  let legendMinNow = null;   // open by default (on phones it is capped at 92 px and scrolls); a choice is remembered
  function legendMin() {
    if (legendMinNow == null) { let v = null; try { v = localStorage.getItem('mv-legend-min'); } catch (e) { /* storage off */ } legendMinNow = v === '1'; }
    return legendMinNow;
  }
  function place(ev, html) {
    const box = $('pl-mapwrap').getBoundingClientRect();
    els.tip.innerHTML = html; els.tip.style.display = 'block';
    const x = ev.clientX - box.left + 14, y = ev.clientY - box.top + 14, w = els.tip.offsetWidth, h = els.tip.offsetHeight;
    els.tip.style.left = Math.max(4, Math.min(x, box.width - w - 8)) + 'px';
    els.tip.style.top = Math.max(4, Math.min(y, box.height - h - 8)) + 'px';
  }
  function highlight(hid) {
    const lv = state.level, s = state.sel;
    els.map.selectAll('path.pl-shape').classed('on', f => fid(lv, f) === hid).classed('sel', f => s && s.lv === lv && fid(lv, f) === s.id);
    // bring the selected, then the hovered, shape to the top, moving nodes only when the order is wrong: re-inserting the
    // node under the pointer on every pointermove (two raised nodes always swap) made Chrome drop the click on it
    const tail = [...new Set([...els.map.selectAll('path.pl-shape.sel').nodes(), ...els.map.selectAll('path.pl-shape.on').nodes()])];
    if (tail.length) {
      const par = tail[0].parentNode, kids = par.children, k0 = kids.length - tail.length;
      if (!tail.every((t, i) => t.parentNode === par && kids[k0 + i] === t)) tail.forEach(t => par.appendChild(t));
    }
    els.rows.selectAll('tr').classed('on', function () { return this.dataset.id === hid; }).classed('cur', function () { return s && this.dataset.id === s.id; });
    // outline of a selected area above or below the level drawn
    const g = els.map.select('g.pl-selg'); g.selectAll('*').remove();
    if (s && s.lv !== lv && s.lv !== 'metro' && state.path) {
      const f = s.lv === 'subregion' ? metro().subregions.find(x => fid('subregion', x) === s.id) : s.lv === 'district' ? metro().districts.find(x => fid('district', x) === s.id) : metro().units.find(x => fid('unit', x) === s.id);
      if (f) g.append('path').attr('class', 'pl-sel-out').attr('d', state.path(f));
    }
  }
  // race and ethnicity in a profile: a composition bar (every resident once) and the shares, with no rank column value
  function raceRows(lv, id, il, row, comp, ncol, cur) {
    const cs = RACE.filter(r => IDX.has(r)).map(r => ({ ...catOf(r), i: IDX.get(r) }));
    if (!cs.length) return [];
    const vals = cs.map(c => row ? row[c.i] : null), tot = d3.sum(vals.filter(v => v != null));
    const out = [`<tr class="theme"><td colspan="${ncol}">Race and ethnicity ${raceSwitch()}</td></tr>`];
    if (row && tot > 0) {
      const segs = cs.map((c, k) => ({ c, v: vals[k] || 0, col: `var(--pl-c${k + 1})` }));
      const lab = segs.map(g => `${RACE_SHORT[g.c.id]} ${g.v.toFixed(1)}%`).join(', ');
      out.push(`<tr class="pl-race"><td colspan="${ncol}"><div class="pl-comp" role="img" aria-label="${esc('Residents by race and ethnicity: ' + lab)}">${segs.filter(g => g.v > 0).map(g => `<span style="width:${(100 * g.v / tot).toFixed(3)}%;background:${g.col}" title="${esc(RACE_SHORT[g.c.id] + ': ' + g.v.toFixed(1) + '%')}"></span>`).join('')}</div>
        <div class="pl-compk">${segs.map(g => `<span><i style="background:${g.col}"></i>${esc(RACE_SHORT[g.c.id])} <b>${g.v.toFixed(1)}%</b></span>`).join('')}</div></td></tr>`);
    }
    cs.forEach((c, k) => {
      const x = vals[k], t = x == null ? null : tierOf(c, il, id), fl = lv === 'community' && x != null ? commFlag(id, c.id) : '0';
      const rk = !state.race ? null : lv === 'community' ? commRank(id, c.id) : indRank(il, c.id, x);
      out.push(`<tr data-shade="i:${c.id}" class="${cur === 'i:' + c.id ? 'cur' : ''}" title="${esc(c.source + ', ' + c.year)}${state.race ? '' : ' · not ranked (Compare by race and ethnicity is off)'}">
          <td><i class="pl-ckey" style="background:var(--pl-c${k + 1})"></i>${esc(c.label)}</td><td class="n${fl === '2' ? ' pl-unrel' : ''}"><span class="pl-tier ${t || ''}">${fmtInd(c, x)}</span>${flagMark(fl)}</td>${comp ? `<td class="n s">${fmtInd(c, indVal(comp[0], comp[1], c.id))}</td>` : ''}
          <td class="n s">${fmtInd(c, IND.us[c.i])}</td><td class="n s">${state.race ? rankTxt(rk) : '<span class="pl-of">not ranked</span>'}</td></tr>`);
    });
    return out;
  }
  function tipHtml(lv, id) {
    const sh = state.sh, pop = IND ? indVal(IL(lv, id), id, 'pop2025') : null, par = parentOf(lv, id);   // lv: the area's own level
    return `<b>${esc(nameOf(lv, id))}</b><div class="m">${LNAME[lv]} ${esc(id)}${par && par[0] !== 'metro' ? ` · in ${esc(nameOf(par[0], par[1]))}` : ''}</div>
      ${pop != null ? `<div>Residents 2025 <span class="v">${lv === 'community' ? fmt(Math.round(pop)) : fmtM(pop)}</span></div>` : ''}
      ${sh ? `<div>${esc(sh.label)}: <span class="v">${esc(sh.f(sh.val(lv, id)))}</span></div>` : ''}`;
  }

  // ---------- table: the areas drawn, grouped by their parent ----------
  function renderTable() {
    const m = metro(), lv = state.level, sh = state.sh, fill = state.fill;
    const pick = sh && sh.cat && state.catSel != null ? state.catSel : null;   // a type picked in the legend: only its areas listed
    const ids = [...new Set(areasAt(lv).map(f => fid(lv, f)))].filter(id => pick == null || sh.val(lvOf(lv, id), id) === pick);
    const pop = id => IND ? indVal(IL(lvOf(lv, id), id), id, 'pop2025') : null;
    const popTxt = (l, v) => l === 'community' ? (v / 1e3).toFixed(1) + 'k' : fmtM(v);   // community areas: thousands
    const nUnits = (l, id) => lv === 'community' ? (l === 'community' ? '' : (COMM.byParent.get(id) || []).length) : l === 'subarea' ? '' : l === 'unit' ? 1 : l === 'district' ? (M.dists.get(id) || {}).units : (M.subs.get(id) || {}).units;
    // sorting (column headings): name A-Z, residents or the shaded measure highest first; a second click reverses, a third
    // goes back to the areas grouped by their parent. Race and ethnicity with comparisons off are not sorted (no ranking).
    const valSortOff = sh && sh.sc && sh.sc.fixed;
    const srt = state.sort && !(state.sort.k === 'val' && valSortOff) ? state.sort : null;
    const vlab = sh ? sh.col : lv === 'community' ? 'Areas' : 'Units';
    const th = (k, label, cls, title) => { const on = srt && srt.k === k, off = k === 'val' && valSortOff;
      return `<th class="${cls}"${on ? ` aria-sort="${srt.dir > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pl-sortb${on ? ' on' : ''}" data-sort="${k}"${off ? ' disabled' : ''} title="${esc(off ? 'Not sorted: Compare by race and ethnicity is off (in the profile)' : title)}">${esc(label)}${on ? (srt.dir > 0 ? ' ▲' : ' ▼') : ''}</button></th>`; };
    els.head.html(`<tr><th>#</th>${th('name', srt ? LNAME[lv] : lv === 'community' ? 'Subarea or county / community area' : lv === 'subarea' ? 'District / sub-district' : lv === 'unit' ? 'District / atlas unit' : lv === 'district' && m.big ? 'Sub-Metro / district' : LNAME[lv], '', 'Sort by name')}${th('pop', '2025', 'n', 'Sort by residents, 2025')}${th('val', vlab.length > 18 ? vlab.slice(0, 16) + '…' : vlab, 'n', 'Sort by ' + (sh ? sh.label : 'number of ' + vlab.toLowerCase()) + ' (pick the measure in Color by)')}</tr>`);
    els.head.selectAll('button[data-sort]').on('click', function () {
      const k = this.dataset.sort, cur = state.sort && state.sort.k === k ? state.sort : null, first = k === 'name' ? 1 : -1;
      state.sort = !cur ? { k, dir: first } : cur.dir === first ? { k, dir: -first } : null;
      renderTable(); highlight();
    });
    const rows = [];
    const grpOf = id => lv === 'community' ? (COMM.byId.get(id) || {}).p : lv === 'subarea' ? (M.subprops.has(id) ? M.subprops.get(id).district_id || M.subprops.get(id).piece_id : null) : lv === 'unit' ? (M.units.get(id) || {}).district : lv === 'district' && m.big ? M.dists.get(id).subregion_id : null;
    const groups = d3.groups(ids, grpOf);
    if (srt) {   // one flat list of the areas drawn; areas without a value last
      const key = srt.k === 'name' ? id => nameOf(lvOf(lv, id), id) : srt.k === 'pop' ? id => pop(id) : sh ? id => sh.val(lvOf(lv, id), id) : id => nUnits(lvOf(lv, id), id);
      const kv = new Map(ids.map(id => { const v = key(id); return [id, v == null || v === '' || (typeof v === 'number' && !isFinite(v)) ? null : v]; }));
      const sorted = ids.slice().sort((a, b) => { const x = kv.get(a), y = kv.get(b); if (x == null || y == null) return x == null && y == null ? 0 : x == null ? 1 : -1;
        return srt.dir * (typeof x === 'string' ? x.localeCompare(y) : x - y); });
      sorted.forEach(id => rows.push({ kind: 'd', id, lv: lvOf(lv, id) }));
    }
    else for (const [g, gs] of groups) {
      if (g) rows.push({ kind: 'sr', id: g, lv: lv === 'community' ? (g.length === 5 ? 'unit' : 'subarea') : lv === 'subarea' ? (M.dists.has(g) ? 'district' : 'unit') : lv === 'unit' ? 'district' : 'subregion' });
      gs.forEach(id => rows.push({ kind: g ? 'dd' : 'd', id, lv: lvOf(lv, id) }));
    }
    els.rows.selectAll('tr').remove();
    els.rows.selectAll('tr').data(rows).join('tr').attr('class', r => r.kind).attr('data-id', r => r.id)
      .on('pointerenter', (ev, r) => highlight(r.kind !== 'sr' ? r.id : null)).on('pointerleave', () => highlight())
      .on('click', (ev, r) => pickArea(r.lv, r.id))
      .attr('tabindex', 0).attr('aria-label', r => 'Open ' + nameOf(r.lv, r.id))
      .on('keydown', (ev, r) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); pickArea(r.lv, r.id, { kbd: true }); } })
      .html(r => {
        const c = r.kind !== 'sr' ? fill(r.id) : groupColors()(r.id), badge = r.lv === 'subregion' ? 'SM' + num(r.id) : r.lv === 'district' ? num(r.id) : '';
        const v = sh ? `<td class="n">${esc(sh.f(sh.val(r.lv, r.id)))}</td>` : `<td class="n">${nUnits(r.lv, r.id) || ''}</td>`;
        return `<td>${badge || r.kind !== 'sr' ? `<span class="pl-badge" style="background:${c};color:${ink(c)}">${badge || '•'}</span>` : ''}</td>
          <td>${esc(nameOf(r.lv, r.id))}<span class="pl-id">${esc(r.id)}${r.lv === 'unit' && window.AtlasGeo.isKeyed(r.id) ? ' · county piece' : ''}${r.lv === 'community' && COMM.byId.has(r.id) && COMM.byId.get(r.id).k.startsWith('official') ? ' · ' + esc(COMM.byId.get(r.id).o ? COMM.byId.get(r.id).o[0] + ' official' : 'official') : ''}</span></td><td class="n">${pop(r.id) != null || r.lv !== lv ? popTxt(r.lv, IND ? indVal(IND_LEVEL[r.lv], r.id, 'pop2025') : 0) : '—'}</td>${v}`;
      });
    state.tbl = { rows: rows.filter(r => r.kind !== 'sr'), sh, pop };
    els.foot.html(`<tr class="tot"><td></td><td>${state.cbsa === '72999' ? 'Region' : m.csa ? 'CSA' : 'Metro'} total</td><td class="n">${fmtM(m.pop)}</td>${sh ? `<td class="n">${esc(sh.f(sh.val('metro', state.cbsa)))}</td>` : `<td class="n">${lv === 'community' ? (COMM.feats.get(state.cbsa) || []).length : m.units.length}</td>`}</tr>`);
    els.foot.select('tr').attr('tabindex', 0).on('click', () => pickArea('metro', state.cbsa))
      .on('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); pickArea('metro', state.cbsa, { kbd: true }); } });
    const nPieces = m.units.filter(f => fid('unit', f).includes('-')).length;
    $('pl-head').innerHTML = m.csa ? `<h2>${esc(m.title)} <span class="pl-of">CSA</span></h2><div class="chips"><span class="chip k">${fmtM(m.pop)} residents</span><span class="chip">${m.members.length} covered metro${m.members.length > 1 ? 's' : ''}</span><span class="chip">${m.outerN} outer member area${m.outerN === 1 ? '' : 's'} (${m.outerFeats.length} atlas units)</span></div>`
      : `<h2>${esc(m.title)}</h2><div class="chips"><span class="chip k">${fmtM(m.pop)} residents</span>${m.big ? `<span class="chip">${m.subregions.length} sub-metros</span>` : ''}<span class="chip">${m.districts.length} district${m.districts.length > 1 ? 's' : ''}</span><span class="chip">${m.units.length} atlas units${nPieces ? `, ${nPieces} county pieces` : ''}</span></div>`;
    const tb = $('pl-tab-areas'); if (tb) tb.innerHTML = `${esc(LNAMES[lv] || 'Areas')} <span class="pl-of">${state.tbl.rows.length}</span>`;
    $('pl-areas-h').innerHTML = `<div class="pl-areas-t"><h3>${esc(LNAMES[lv] || 'Areas')} in this ${m.csa ? 'CSA' : 'metro'} <span class="pl-of">${state.tbl.rows.length} listed</span></h3><button type="button" class="pvbtn mv-csv" data-csv="table" title="The areas listed below, with residents and the measure picked in Color by">Download table (CSV)</button><span class="pl-msg" id="mv-tbl-msg" role="status"></span></div>
      <p class="note">Drill down: sub-metros${m.big ? '' : ' (metro areas of 2.5M+, and those of 1.5–2.5M that divide naturally)'} → districts → sub-districts → community areas (atlas units, the county parts figures are shared to, are a level of their own). Click an area, a row or the total for its profile; Normalize and Scale change how counts are shown and how colours are spread. Click a column heading to sort the areas by name, residents or the measure picked in Color by (again to reverse, a third time to group them by parent).</p>`;
    $('pl-key').textContent = lv === 'community' ? 'Community areas (geography releases 3.0–3.1): groups of whole census tracts inside sub-districts, most of 10,000–35,000 residents: whole towns up to 35,000, parts of larger towns that follow the 2.2 areas (themselves grouped by housing, income, age and work patterns), and official neighbourhoods. Where a city publishes official neighbourhoods (61 sets, among them Chicago’s community areas, New York City’s neighbourhood tabulation areas, Los Angeles County’s statistical areas, Houston’s super neighborhoods and Jacksonville’s neighbourhoods), its units are kept, small ones joined with their most similar neighbour and large ones split. Fort Worth publishes neighbourhood names but no full boundaries, and Jacksonville’s neighbourhoods leave out much of outer Duval County; there, areas take the names of the neighbourhoods they hold. Elsewhere, tracts are grouped by likeness within towns and city lines, and rivers and bays are not crossed. Values are sums of their tracts; jobs, wages, GDP and pillar points are not shown at this level. In the profile, * marks an ACS value to use with care and † one that is unreliable at this size.'
      : lv === 'unit' ? 'Atlas units: whole counties, and the district parts of counties a district line cuts (county pieces, geography release 3.56): the areas county data such as QCEW and BEA is shared to. Toggle Sub-districts to see their lines on the map.'
      : lv === 'subarea' ? 'Sub-districts (geography release 3.1): whole towns and parts of cities inside districts, built up from community areas for local coherence: towns kept whole, shared PUMAs as a weak signal, no rings round a city. Sizes vary: 50,000–300,000 residents plus a third of jobs in metro areas of 2.5M+, 35,000–210,000 in smaller ones. Small counties are grouped, and a sub-district can span atlas units. They replaced the PUMA subareas in release 3.0.'
      : 'Greyed rows are areas outside the district view. Colours are national classes, the same in every metro area. Scroll, pinch or use + and − to zoom; drag to pan.';
  }

  // ---------- peers: the areas most like this one ----------
  // Areas of the same level anywhere in the 113 metro areas, ranked by distance across a set of indicators: each indicator
  // is standardized over all areas of the level (z-scores; incomes, wages, home values, GDP per job, density and jobs per resident on a log scale), and the
  // distance is the root mean squared difference over the indicators both areas have (at least 80% of this area's).
  // Race and ethnicity: Overall and People and housing add the four largest groups' shares while "Compare by race and
  // ethnicity" is on (PEER_RACE; the smaller groups are too uncertain in small areas); the community build has them as overall_r, people_r.
  const PEER_SETS = {
    overall: ['Overall', ['density_2025', 'pop_change_2020_25', 'median_hh_income', 'poverty_rate', 'share_bachelors', 'share_65plus', 'share_under18', 'share_foreign_born', 'share_owner_occupied', 'unemployment_rate', 'jobs_per_employed_resident', 'life_expectancy', 'gini_income', 'share_settle_urban', 'share_settle_rural']],
    economy: ['Economy', ['acs_income_per_resident', 'lf_participation', 'share_work_home', 'mean_commute_min', 'jobs_per_employed_resident', 'qcew_avg_weekly_wage', 'gdp_per_job', 'unemployment_rate', 'prime_age_employment', 'share_jobs_government', 'share_jobs_1011', 'share_jobs_1012', 'share_jobs_1013', 'share_jobs_1021', 'share_jobs_1022', 'share_jobs_1023', 'share_jobs_1024', 'share_jobs_1025', 'share_jobs_1026', 'share_jobs_1027']],
    people: ['People and housing', ['density_2025', 'share_under18', 'share_65plus', 'share_foreign_born', 'share_bachelors', 'share_owner_occupied', 'median_home_value', 'share_rent_burdened', 'share_no_vehicle', 'share_work_home', 'mean_commute_min', 'share_settle_urban', 'share_settle_dense_suburb', 'share_settle_suburb', 'share_settle_exurb', 'share_settle_rural']],
    outcomes: ['Outcomes and health', ['median_hh_income', 'poverty_rate', 'child_poverty_rate', 'gini_income', 'prime_age_employment', 'share_uninsured', 'life_expectancy', 'upward_mobility', 'places_obesity', 'places_diabetes', 'places_smoking', 'places_mental_distress', 'places_poor_health']],
    politics: ['Politics and religion', ['pres_margin_2024', 'pres_margin_2020', 'turnout_2024', 'rel_adherents', 'rel_evangelical', 'rel_catholic', 'rel_mainline', 'rel_lds', 'rel_jewish', 'rel_muslim', 'rel_congregations']],   // 2026-12-07; religion is county rates, Black Protestant stays out
  };
  const PEER_RACE = ['share_hispanic', 'share_nh_white', 'share_nh_black', 'share_nh_asian'];
  const raceSet = set => state.race && (set === 'overall' || set === 'people');
  const peerKs = set => PEER_SETS[set][1].concat(raceSet(set) ? PEER_RACE : []);
  const raceNote = set => set === 'overall' || set === 'people' ? (state.race ? ' Race and ethnicity: the Hispanic, White, Black and Asian shares are included (the smaller groups are too uncertain in small areas).' : ' Race and ethnicity are left out (Compare by race and ethnicity is off).') : ' Race and ethnicity are not part of this set.';
  // "differs most in ...": the label in lower case, except group names (Hispanic, White, Black, Asian)
  const diffLab = k => { const c = catOf(k), l = (c ? c.label : k).split(' (')[0]; return NORANK.has(k) || /^rel_(?!adherents|congregations)/.test(k) ? l : l.charAt(0).toLowerCase() + l.slice(1); };   // traditions keep their capitals
  const LOGV = new Set(['density_2025', 'median_hh_income', 'acs_income_per_resident', 'median_home_value', 'qcew_avg_weekly_wage', 'gdp_per_job', 'jobs_per_employed_resident']);
  const PEERZ = new Map();
  function peerZ(il, set) {     // {ids, z: Map(area -> z-scores)} for every area of the level, cached
    const key = il + '|' + set + '|' + (raceSet(set) ? 'r' : ''); if (PEERZ.has(key)) return PEERZ.get(key);
    const L = IND.levels[il], ks = peerKs(set).filter(k => IDX.has(k) && !(il === 'subareas' && KEYED(catOf(k)))), areas = Object.keys(L);
    const tr = (k, v) => v == null || !isFinite(v) ? null : LOGV.has(k) ? (v > 0 ? Math.log(v) : null) : v;
    const st = ks.map(k => { const xs = areas.map(a => tr(k, L[a][IDX.get(k)])).filter(x => x != null); return [d3.mean(xs), d3.deviation(xs) || 1]; });
    const z = new Map(areas.map(a => [a, ks.map((k, j) => { const v = tr(k, L[a][IDX.get(k)]); return v == null ? null : (v - st[j][0]) / st[j][1]; })]));
    const out = { ks, z }; PEERZ.set(key, out); return out;
  }
  function peersOf(lv, id, set, n = 6) {
    const il = IL(lv, id), P = peerZ(il, set), z0 = P.z.get(id); if (!z0) return [];
    const have = z0.filter(x => x != null).length, need = Math.max(1, Math.ceil(0.8 * have));
    const out = [];
    for (const [a, za] of P.z) {
      if (a === id || !metroOf(lv, a)) continue;   // only areas the viewer can open
      let s = 0, m = 0, big = [];
      za.forEach((x, j) => { if (x != null && z0[j] != null) { s += (x - z0[j]) ** 2; m++; } });
      if (m >= need) out.push({ id: a, d: Math.sqrt(s / m), za });
    }
    out.sort((a, b) => a.d - b.d);
    return out.slice(0, n).map(p => ({ ...p, diff: P.ks.map((k, j) => [k, p.za[j] != null && z0[j] != null ? p.za[j] - z0[j] : 0]).sort((x, y) => Math.abs(y[1]) - Math.abs(x[1]))[0] }));
  }
  function commPeersHtml(id) {   // precomputed by the build over all 13,681 community areas (data/places/communities/peers-<nn>.json, bundles of metros)
    const a = COMM.byId.get(id); if (!a || a.k === 'special') return '';   // special land-use areas have no peers
    const P = COMM.peers.get(a.cbsa);
    if (!P) { loadCommPeers(a.cbsa).then(() => { if (state.sel && state.sel.id === id) renderProfile(); }); return '<div class="pl-peers"><span class="pl-of">Most similar:</span> <span class="note">loading…</span></div>'; }
    const set = state.peerSet || 'overall', lst = (P.peers[raceSet(set) ? set + '_r' : set] || {})[id] || [], ps = [];
    for (let i = 0; i < lst.length; i += 3) ps.push({ id: lst[i], d: lst[i + 1], j: lst[i + 2] });
    const opts = Object.entries(PEER_SETS).map(([k, [t]]) => `<option value="${k}"${k === set ? ' selected' : ''}>${esc(t)}</option>`).join('');
    const lab = k => { const c = catOf(k); return c ? c.label : k; };
    const nm = p => COMM.byId.has(p) ? [COMM.byId.get(p).n, COMM.byId.get(p).cbsa] : P.pn[p] || [p, a.cbsa];
    return `<div class="pl-peers"><span class="pl-of">Most similar community areas on</span> <select id="mv-peerset" aria-label="Similarity measures">${opts}</select>
      ${ps.length ? `<ol class="pl-peerlist">${ps.map(p => { const [n, mc] = nm(p.id); const df = p.j >= 0 ? a.file.fields[p.j] : null; return `<li><button type="button" class="lnk" data-peer="${esc(p.id)}" data-pm="${esc(mc)}">${esc(n)}</button> <span class="pl-of">${esc(shortTitle(M.byId.get(mc).title))}</span> <span class="pl-of" title="Root mean squared difference of standardized indicators; 0 = identical">· distance ${p.d.toFixed(2)}${df ? ` · differs most in ${esc(diffLab(df))}` : ''}</span></li>`; }).join('')}</ol>` : '<p class="note">No comparable areas (too few indicators with values).</p>'}
      <p class="note">${esc(PEER_SETS[set][0])}: ${esc(peerKs(set).filter(k => IDX.has(k) && !KEYED(catOf(k))).map(lab).join('; '))}. Jobs, wages and GDP (shared from the parent area at this level) drop out. Standardized over all 13,681 community areas; incomes, home values and density on a log scale.${esc(raceNote(set))} ${raceSwitch()}</p></div>`;
  }
  function peersHtml(lv, id) {
    if (lv === 'community') return commPeersHtml(id);
    if (lv === 'subarea' && M.subprops.size === 0) { loadSubareas().then(() => renderProfile()); return '<div class="pl-peers"><span class="pl-of">Most similar:</span> <span class="note">loading…</span></div>'; }
    const set = state.peerSet || 'overall', ps = peersOf(lv, id, set);
    const opts = Object.entries(PEER_SETS).map(([k, [t]]) => `<option value="${k}"${k === set ? ' selected' : ''}>${esc(t)}</option>`).join('');
    const lab = k => { const c = catOf(k); return c ? c.label : k; };
    return `<div class="pl-peers"><span class="pl-of">Most similar ${esc(lv === 'metro' ? (isC(id) ? 'CSAs' : 'metro areas') : KINDS[lv] ? KINDS[lv].replace(' and whole-county units', '') : LNAME[lv].toLowerCase() + 's')} on</span> <select id="mv-peerset" aria-label="Similarity measures">${opts}</select>
      ${ps.length ? `<ol class="pl-peerlist">${ps.map(p => { const mc = metroOf(lv, p.id); return `<li><button type="button" class="lnk" data-peer="${esc(p.id)}" data-pm="${esc(mc)}">${esc(nameOf(lv, p.id))}</button>${lv !== 'metro' ? ` <span class="pl-of">${esc(shortTitle(M.byId.get(mc).title))}</span>` : ''} <span class="pl-of" title="Root mean squared difference of standardized indicators; 0 = identical">· distance ${p.d.toFixed(2)}${p.diff && Math.abs(p.diff[1]) > 0.5 ? ` · differs most in ${esc(diffLab(p.diff[0]))}` : ''}</span></li>`; }).join('')}</ol>` : '<p class="note">No comparable areas (too few indicators with values).</p>'}
      <p class="note">${esc(PEER_SETS[set][0])}: ${esc(peerKs(set).filter(k => IDX.has(k) && !(lv === 'subarea' && KEYED(catOf(k)))).map(lab).join('; '))}.${lv === 'subarea' ? ' Sub-districts: QCEW and BEA figures (their units’, shared by keys) are left out.' : ''} Standardized over all ${esc(PEERS[IND_LEVEL[lv]].split(' (')[0])}; incomes, wages, home values, GDP per job, density and jobs per resident on a log scale.${esc(raceNote(set))} ${raceSwitch()}</p></div>`;
  }

  // ---------- profile ----------
  function renderProfile() {
    const box = $('pl-profile');
    if (!IND) { box.innerHTML = '<p class="note">Loading the atlas indicators…</p>'; return; }
    const s = state.sel || { lv: 'metro', id: state.cbsa }, lv = s.lv, id = s.id, il = IL(lv, id), row = (IND.levels[il] || {})[id];
    if (lv === 'community' && !COMM.byId.has(id)) { box.innerHTML = '<p class="note">Loading the community areas…</p>'; loadComm(state.cbsa); return; }
    // breadcrumb: metro > subregion > district > unit
    const crumbs = []; let c = [lv, id];
    while (c) { crumbs.unshift(c); c = parentOf(c[0], c[1]); }
    for (let i = crumbs.length - 2; i >= 0; i--) if (nameOf(crumbs[i][0], crumbs[i][1]) === nameOf(crumbs[i + 1][0], crumbs[i + 1][1])) crumbs.splice(i, 1);   // a district of one unit
    const crumb = crumbs.map(([l, k], i) => i === crumbs.length - 1 ? `<span>${esc(l === 'metro' ? shortTitle(nameOf(l, k)) : nameOf(l, k))}</span>` : `<button type="button" class="lnk" data-lv="${l}" data-id="${esc(k)}">${esc(l === 'metro' ? shortTitle(nameOf(l, k)) : nameOf(l, k))}</button>`).join(' <span class="pl-of">›</span> ');
    const kids = childrenOf(lv, id);
    const kidHtml = kids && kids[1].length ? `<div class="pl-kids"><span class="pl-of">${kids[0] === 'metro' ? 'Member metros' : kids[0] === 'community' ? 'Community areas' : kids[0] === 'subarea' ? 'Sub-districts' : kids[0] === 'unit' ? 'Atlas units' : kids[0] === 'district' ? 'Districts' : 'Sub-Metros'}:</span> ${kids[1].map(k => `<button type="button" class="pvbtn" data-lv="${kids[0]}" data-id="${esc(k)}">${esc(nameOf(kids[0], k))}</button>`).join(' ')}</div>`
      : lv === 'unit' && id.includes('-') ? (() => {
        if (!subLoading) loadSubareas().then(() => { if (state.sel && state.sel.id === id) renderProfile(); });
        const n = [...M.subprops.values()].filter(p => p.piece_id === id).length;
        return `<div class="pl-kids"><span class="pl-of">Sub-districts:</span> <span class="note">${subLoading && M.subprops.size ? `${n || 'no'} sub-district${n === 1 ? '' : 's'} mostly in this piece` : 'loading…'}. Switch the level to Sub-districts for their statistics, or toggle Sub-districts on the map to see them.</span></div>`; })() : '';
    const sub = lv === 'metro' && isC(id) ? `Combined statistical area ${id.slice(1)} (OMB, July 2023)` : lv === 'metro' ? (id === '72999' ? 'Region: Puerto Rico’s municipios outside San Juan-Bayamón-Caguas' : `Metro area, CBSA ${id}`)
      : lv === 'unit' ? (id.includes('-') ? `County piece ${id}` : `County ${id} (a whole-county atlas unit)`)
      : lv === 'community' ? (a => `Community area ${id}${a.k === 'official' ? ' · official neighbourhood' : a.k === 'official merged' ? ' · official neighbourhoods joined' : a.k === 'official part' ? ' · part of an official neighbourhood over 60,000 residents' : a.k === 'whole parent' ? ' · its whole parent' : a.k === 'cut off by water' ? ' · cut off by water from the rest of its parent' : a.k === 'special' ? ` · special land-use area: ${LU_LABEL[a.u] || 'parks or institutional land'}` : ''}${a.o ? ` (${a.o[0]}: ${a.o[1]})` : ''}`)(COMM.byId.get(id)) : `${LNAME[lv]} ${id}`;
    const comp = lv === 'metro' && id === state.cbsa ? null : [IL('metro', state.cbsa), state.cbsa];
    const cur = state.shade;
    const TT = { official: 'Official: published for this area by the source agency, or reproduced exactly', derived: 'Derived: exact sums of official figures for smaller areas', estimated: 'Estimated: involves a model or allocation' };
    const rows = [], ncol = comp ? 5 : 4;
    // pillars first: points summed from atlas units
    if (lv === 'community') rows.push(`<tr class="theme"><td colspan="${ncol}">Pillar points: not at the community-area level yet (see its subarea or county)</td></tr>`);
    else if (PIL) {
      const pl = pilLv(lv, id);
      rows.push(`<tr class="theme"><td colspan="${ncol}">Pillar points (of 1,000 each)</td></tr>`);
      for (const p of PIL.list) {
        const v = pilVal(p.pid, pl, id), rk = pilRank(p.pid, pl, v), it = pilInt(p.pid, pl, id), nat = window.AtlasGeo.native[p.pid], pc = pl === 'subarea' || (pl === 'unit' ? window.AtlasGeo.isKeyed(id) : PIL.pieces[pl] && PIL.pieces[pl].has(id)),
          keyed = !nat && pc, own = nat && pc && (pl !== 'subarea' || nat.subareas);
        const mv = comp ? pilVal(p.pid, 'metro', state.cbsa) : null;
        rows.push(`<tr data-shade="p:${p.pid}" class="${cur === 'p:' + p.pid ? 'cur' : ''}" title="Intensity: points per resident against the US">
          <td>${esc(p.name)}<span class="pl-id">intensity ${it == null ? '—' : f2(it) + '×'} US</span></td><td class="n"><span class="pl-tier ${keyed || own ? 'estimated' : ''}" title="${keyed ? esc(TT.estimated + ' (county figures shared among pieces by allocation keys)') : own ? esc(TT.estimated + ' (built on atlas units: the pillar\u2019s own sources placed in this area, by coordinates, ZIPs, tracts or allocated jobs)') : 'Counties’ own values'}">${v == null ? '—' : f2(v)}</span></td>
          ${comp ? `<td class="n s">${mv == null ? '—' : f2(mv)}</td>` : ''}<td class="n s">1,000</td><td class="n s">${rankTxt(rk)}</td></tr>`);
      }
    } else rows.push(`<tr class="theme"><td colspan="${ncol}">Pillar points: loading…</td></tr>`);
    for (const [grp, cs] of groupsOf(IND.catalogue.map((c, i) => ({ ...c, i })).filter(c => !NORANK.has(c.id)))) {
      rows.push(`<tr class="theme"><td colspan="${ncol}">${esc(grp)}</td></tr>`);
      for (const c of cs) {
        // community areas (release 1.9): QCEW jobs are the parent's shared by LODES jobs at the area's workplaces; pay, output
        // and income are modelled (the parent's shared by keys: experimental), shown greyed and not ranked
        const cm = lv === 'community' && KEYED(c) ? commModel(id, c.id) : null;
        const keyed = (lv === 'subarea' && KEYED(c)) || cm === 'model', nr = keyed;
        const x = row ? row[c.i] : null, rk = nr ? null : lv === 'community' ? commRank(id, c.id) : indRank(il, c.id, x), ot = openTop(c, x), t = x == null ? null : ot ? 'estimated' : cm ? 'estimated' : tierOf(c, il, id);
        const fl = lv === 'community' && x != null ? commFlag(id, c.id) : '0', sm = fl !== '0' ? commSmooth(id, c.id) : null;
        const tip = keyed && cm ? ' · modelled (experimental): the parent area’s figure shared by allocation keys, not a measurement of the community area' : keyed ? ' · for a subarea, the parent’s figure shared by allocation keys, not a measurement of the subarea' : cm ? ' · the parent area’s QCEW jobs shared by the LODES jobs counted at this area’s workplaces' : '';
        rows.push(`<tr data-shade="i:${c.id}" class="${cur === 'i:' + c.id ? 'cur' : ''}${keyed ? ' keyed' : ''}" title="${esc(c.source + ', ' + c.year)}${tip}${ot ? ' · ' + ot : ''}">
          <td>${esc(c.label)}${cm === 'model' ? ' <span class="pl-of">(modelled)</span>' : cm ? ' <span class="pl-of">(LODES-shared)</span>' : keyed ? ' <span class="pl-of">(keyed)</span>' : ''}</td><td class="n${fl === '2' ? ' pl-unrel' : ''}"><span class="pl-tier ${t || ''}" title="${t ? esc(TT[t]) : ''}">${fmtInd(c, x)}</span>${flagMark(fl)}${sm != null ? `<span class="pl-sm" title="Smoothed (experimental): shrunk towards the parent area’s rate by empirical Bayes, in proportion to the margin of error">smoothed ${fmtInd(c, sm)}</span>` : ''}</td>${comp ? `<td class="n s">${fmtInd(c, indVal(comp[0], comp[1], c.id))}</td>` : ''}
          <td class="n s">${fmtInd(c, IND.us[c.i])}</td><td class="n s">${rankTxt(rk)}</td></tr>`);
      }
    }
    rows.push(...raceRows(lv, id, il, row, comp, ncol, cur));
    const plv = isC(id) ? null : { metro: 'metro', subregion: 'subregion', district: 'district', unit: 'unit' }[lv];   // pillar views stop at atlas units
    const flagNote = lv === 'community' ? ' <span class="pl-flag">*</span> use with care, <span class="pl-flag">†</span> unreliable: the ACS 2020–2024 margin of error is large for an area this size (coefficient of variation over 0.15, over 0.30; medians, the Gini index, CDC PLACES, life expectancy and mobility are not flagged).' : '';
    const spHtml = lv === 'community' && isSpecial(id) ? `<p class="note pl-spnote">Mostly ${esc(LU_LABEL[COMM.byId.get(id).u] || 'parks or institutional land')}, carved out of the neighbourhoods around it (geography release 2.2) so its few residents and many jobs do not blur theirs. Its residents’ rates are shown but not ranked or coloured with the residential areas; counts (jobs, establishments) are.</p>` : '';
    const stv = stOf(lv, id), stHtml = (stv != null ? `<p class="note">Settlement type: <b>${esc(stLabel(stv))}</b> (the type of tract holding the most residents; shares under Settlement type below).</p>` : '') + typesHtml(lv, id);
    box.innerHTML = `<h3>Profile</h3><div class="pl-crumb">${crumb}</div><h2 class="pl-pt">${esc(nameOf(lv, id))}</h2><p class="full">${esc(sub)}</p>${csaHtml(lv, id)}${toolsHtml(lv, id)}${cmpHtml()}${lv === 'community' ? '' : workHtml(lv === 'metro' && !isC(id) ? id : state.cbsa, lv === 'metro' && !isC(id) ? 'metro' : lv, id)}${spHtml}${stHtml}${makeupHtml(lv, id)}${kidHtml}${peersHtml(lv, id)}
      <p class="note">Click an indicator or pillar to shade the map by it. Rank: highest first, among all ${PEERS[il]} in the atlas.${flagNote} Tier: <span class="pl-tier derived">dotted</span> values are derived, <span class="pl-tier estimated">dashed</span> ones estimated (pillar points in county pieces come from each pillar\u2019s own sources placed in pieces and subareas: all are built on atlas units). ${plv ? `Open this ${LNAME[lv].toLowerCase()} in a pillar: <select id="mv-open" aria-label="Open in a pillar"><option value="">choose…</option>${PILLARS.map(p => `<option value="${p[0]}">${esc(p[1])}</option>`).join('')}</select>` : isC(id) ? 'CSAs: indicators are summed over all the CSA’s atlas units (its covered metros and its outer member areas), and pillar points summed from them; the pillar views have no CSA level. Make-up bars cover the covered metros’ community areas only: outer member areas have none.' : lv === 'community' ? `Community areas: population, ACS, life expectancy, mobility, CDC PLACES and settlement figures are sums of their 2020 tracts (the 2025 estimate from the sub-county method, rounded within the parent). Jobs are the parent area’s QCEW jobs shared by the LODES jobs counted at the area’s workplaces; pay, GDP and income are <b>modelled</b> (the parent’s figures shared by allocation keys; experimental, greyed and not ranked). <b>Smoothed</b> values (experimental) beside flagged rates shrink them towards the parent area’s rate by empirical Bayes. Pillar points are not shown at this level: open its parent (above) for those.` : `Sub-districts: population and ACS figures are exact sums of their tracts; jobs, wages, GDP and income are their atlas units\u2019 figures shared by the same allocation keys one level down (estimated); pillar points are moved from the pillars\u2019 own placement in 2.2 subareas and units by jobs or residents (modelled, geography release 3.0). Open its district (above) to see it in a pillar.`}</p>
      <div class="pl-tw"><table class="pl-t pl-prof"><thead><tr><th>Measure</th><th class="n">This area</th>${comp ? `<th class="n">${state.cbsa === '72999' ? 'Region' : isC(state.cbsa) ? 'CSA' : 'Metro'}</th>` : ''}<th class="n">US</th><th class="n">Rank</th></tr></thead>
      <tbody>${rows.join('')}</tbody></table></div>`;
    d3.selectAll('#pl-profile tbody tr[data-shade]').on('click', function () { state.shade = this.dataset.shade; controls(); redraw(); });
    d3.selectAll('#pl-profile [data-lv]').on('click', function () { pickArea(this.dataset.lv, this.dataset.id, { level: true }); });
    d3.selectAll('#pl-profile [data-go]').on('click', function () { go(this.dataset.go); });
    d3.selectAll('#pl-profile [data-mk]').on('click', function () {   // a second click on the active chip clears it (owner's request, 2026-12-25)
      const [k, i] = this.dataset.mk.split('|');
      if (+i < 0) { if (state.shade === k) { state.shade = state.mkPrev || 'g:settle'; state.mkPrev = null; } else { if (!state.shade.startsWith('i:share_')) state.mkPrev = state.shade; state.shade = k; } state.catSel = null; }
      else if (state.shade === k && state.catSel === +i) state.catSel = null;
      else { state.shade = k; state.catSel = +i; }
      if (state.level !== 'community') setLevel('community'); else { controls(); redraw(); }
      renderProfile(); hashNow();
    });
    bindExtras(lv, id);
    const op = $('mv-open'); if (op) op.onchange = () => { if (op.value) location.hash = `${op.value}-${op.value === 'cpi' && plv === 'metro' ? 'metros' : plv}-${id}`; };
    const ps = $('mv-peerset'); if (ps) ps.onchange = () => { state.peerSet = ps.value; renderProfile(); hashNow(); };
    d3.selectAll('#pl-profile input.mv-race').on('change', function () {
      state.race = this.checked; try { localStorage.setItem('atlas.raceCompare', state.race ? '1' : '0'); } catch (e) { }
      controls(); redraw();
    });
    d3.selectAll('#pl-profile [data-peer]').on('click', function () {
      const a = this.dataset.peer, mc = this.dataset.pm;
      if (lv === 'metro') { go(a); return; }
      if (inCur(mc)) { pickArea(lv, a, { level: true }); return; }
      go(mc, lv, { lv, id: a });
    });
  }
  // a CSA's member areas; a covered metro's CSA (2026-12-27)
  function csaHtml(lv, id) {
    if (lv !== 'metro') return '';
    const m = M.byId.get(id);
    if (m && m.csa) {
      const rows = m.memberList.map(x => x.covered
        ? `<tr><td><button type="button" class="lnk" data-lv="metro" data-id="${esc(x.cbsa)}">${esc(shortTitle(x.name))}</button></td><td class="n">${fmtM(x.pop)}</td><td>covered: ${(b => b.big ? b.subregions.length + ' sub-metros, ' : '')(M.byId.get(x.cbsa))}${M.byId.get(x.cbsa).districts.length} districts <button type="button" class="pvbtn" data-go="${esc(x.cbsa)}">Open</button></td></tr>`
        : `<tr><td>${esc(shortTitle(x.name))}</td><td class="n">${fmtM(x.pop)}</td><td>outer, as atlas units: ${x.units.map(u => `<button type="button" class="lnk" data-lv="unit" data-id="${esc(u)}">${esc(unitName(u))}</button>`).join(', ')}</td></tr>`).join('');
      return `<details class="pl-csa" open><summary>Member areas <span class="pl-of">${m.memberList.length}</span></summary><div class="pl-tw"><table class="pl-t"><thead><tr><th>Area</th><th class="n">Residents</th><th>In the atlas</th></tr></thead><tbody>${rows}</tbody></table></div>
        <p class="note">OMB’s combined statistical area (July 2023 delineation): metro and micro areas tied by commuting. Its covered metros drill down to sub-metros, districts, sub-districts and community areas; its other member areas are shown as their atlas units (whole counties).</p></details>`;
    }
    const c = isC(state.cbsa) ? state.cbsa : CSA_OF.get(id);
    if (!c || !M.byId.has(c)) return '';
    return isC(state.cbsa) ? `<p class="note">One of the ${M.byId.get(c).members.length} covered metros of the ${esc(shortTitle(M.byId.get(c).title))} CSA. <button type="button" class="pvbtn" data-go="${esc(id)}">Open this metro on its own</button></p>`
      : `<p class="note">Part of the <b>${esc(shortTitle(M.byId.get(c).title))}</b> combined statistical area (${fmtM(M.byId.get(c).pop)} residents). <button type="button" class="pvbtn" data-go="${esc(c)}">Open the CSA</button></p>`;
  }
  function src() {
    $('pl-src').innerHTML = 'Indicators: 82 per area from additive atlas-unit counts (rates are summed numerators over summed denominators; medians and the Gini index from summed brackets), by layer: Context (Housing, Base, Politics & Religion) and Outcomes. Sources: Census 2020 and Vintage 2025 (sub-county estimates for pieces); ACS 2020–2024, summed from tracts; BLS QCEW 2025; BEA 2025 (no Puerto Rico); life expectancy from County Health Rankings 2026 (NCHS 2021–23) with CDC’s tract pattern; upward mobility from the Opportunity Atlas; adult health from CDC PLACES 2025 (model-based tract estimates; Pennsylvania and Kentucky from the 2024 release); settlement type from residents within 3 km of each tract, downtown jobs and metropolitan status; presidential votes from precinct results (VEST 2020, New York Times 2024) placed in tracts, turnout per citizen 18+ (CVAP 2020–24); religion from the U.S. Religion Census 2020 (ASARB, via ARDA), county rates shared by population. '
      + 'Pillar points: every pillar is built on atlas units, so points in county pieces and subareas are placed from each pillar’s own sources (facility and campus locations, ZIP codes, tracts, jobs at the workplace) and whole counties keep their county values; every level adds up from units. Puerto Rico has none. Metro areas: the 112 CBSAs of 500k+ (OMB July 2023, Vintage 2025; before 2026-11-30 the viewer covered only metros of 1M+) and the rest of Puerto Rico. Geography release 3.1 (the coherence run, redrawn in all 111 metro areas outside Puerto Rico; 3.2 settled the local review’s flags by hand edits; 3.3 regrouped the Los Angeles metro’s districts and sub-metros after a review there; 3.4 fixed the local review’s findings: core cities re-cut into sector districts (Denver, Indianapolis, Austin), whole cores for Lexington, Madison and Little Rock, rings round small cores redrawn, and split towns and stray tracts put back together): sub-districts and districts are built up from community areas, merging the touching pair that fits best: town and county lines, shared PUMAs as a weak signal, settlement type and shape; areas are sized by residents plus a third of their jobs, towns are kept whole where they fit, no area rings or wraps round a city, and outlying towns join the nearest district they touch; a local review named the areas and moved community areas that did not belong. Districts run from max(120k, 0.4 × target) to 1.6 × target, the target 300k, 400k, 500k or 650k of residents plus a third of jobs by metro size (626 outside Puerto Rico; every atlas unit lies in one); sub-metros in the 26 metro areas of 2.5M+ are natural subdivisions, such as boroughs, counties and valleys (geography release 2.1; release 3.5 makes a part across a state line or on an island its own sub-metro when it has 450k+ residents, and splits 11 more where both parts have 450k+, for 110; release 3.6 adds the Los Angeles review, for 112, and release 3.7 the Chicago review (nine sub-metros), for 114, and release 3.8 the Dallas-Fort Worth review (nine), for 118, and release 3.9 the Houston review (eight), for 121 in all; release 3.10, the Washington review, kept the six; release 3.11 the Philadelphia review (five); release 3.12 the Atlanta review (six, with North Fulton & Forsyth), for 123, and release 3.13 the Miami review (four, with Miami-Dade in two), for 124 in all; release 3.14, the Phoenix review, and 3.15, the Boston review, kept theirs; release 3.16, the Riverside review, has six sub-metros by valley in place of the two counties, for 128, release 3.17, the San Francisco review, the Peninsula apart from San Francisco & Marin, for 129, release 3.18, the Detroit review, Detroit & the Grosse Pointes apart from the rest of Wayne County, for 130, release 3.19, the Seattle review, sub-metros by county and city (the Eastside apart from Snohomish County, the whole city of Seattle in one), for 131, release 3.20, the Minneapolis-St. Paul review, five sub-metros in place of two, for 134, release 3.21, the San Diego review, five sub-metros in place of two, for 137, release 3.22, the Tampa review, four sub-metros in place of two, for 139, release 3.23, the Denver review, five sub-metros in place of two, for 142, release 3.24, the Baltimore review, five sub-metros in place of three, for 144, release 3.25, the Orlando review, five sub-metros in place of three, for 146, release 3.26, the St. Louis review, five sub-metros in place of four, for 147, and release 3.27, the Charlotte review, four sub-metros in place of three, for 148, release 3.28, the San Antonio review, three sub-metros in place of two, for 149, and release 3.29, the Portland review, four sub-metros by county in place of three, for 150, and release 3.30, the Sacramento review, three sub-metros in a metro that had none (the first of 1.5–2.5M, where mid-size metros that divide naturally now get them), for 153, and release 3.31, the Pittsburgh review, three by county in a metro that had none, for 156, and release 3.32, the Austin review, four sub-metros by sector in place of two, for 158, and release 3.34, the Cincinnati review, three in a metro that had none, for 161, release 3.35, the Kansas City review, three in a metro that had none, for 164, release 3.36, the Columbus review, three in a metro that had none, for 167, release 3.37, the Indianapolis review, three in a metro that had none, for 170, release 3.38, the Nashville review, three in a metro that had none, for 173, release 3.39, the Cleveland review, three in a metro that had none, for 176, release 3.41, the Virginia Beach review, two in a metro that had none, for 178, release 3.42, the Jacksonville review, two in a metro that had none, for 180, release 3.43, the Providence review, two in a metro that had none, for 182, release 3.44, the Milwaukee review, two in a metro that had none, for 184, release 3.45, the Oklahoma City review, two in a metro that had none, for 186, and release 3.48, the Memphis review, two in a metro that had none, for 188 in all). Sub-districts (2,220; new in 3.0, replacing the PUMA subareas) are whole towns and parts of cities of 50–300k in metros of 2.5M+ and 35–210k in smaller ones. Community areas (13,681): groups of whole tracts by density (about 15,000 urban, 20,000 suburban, 10,000 rural), whole towns of up to 35,000, and official neighbourhoods in 61 cities; names from the 2.2 areas they come from, towns and a local review. Special land-use areas (geography release 2.2): community areas carved out where the Census Bureau’s special land-use tracts or large parks, airports, bases, campuses, prisons and cemeteries (TIGER landmarks, TIGER military installations, PAD-US) hold most of the land and few residents; their rates are shown but not ranked or classed with residential areas. Map detail (release 2.2): Census 2020 urban areas, inland water (TIGER), parks and institutional land, and business centres: dense LODES 2024 job clusters (4,000+ jobs per km2, 10,000+ jobs; the downtown marked as the CBD), named after a local review.'
      + ' Types (shade menu; typologies release B, 2026-12-18): the settlement type has ten classes (six base types by neighbourhood density, refined into dense urban (15,000+ residents per square mile, added 2026-12-21), compact single-family, mid-density suburb and satellite town); neighbourhood type (community areas) from ACS housing age, building type, ages and seasonal homes, reading no race, ethnicity, birthplace, vote or religion field; jobs-housing role and work inside the area from LODES 2024 commuting; job momentum 2019\u201324 from LODES workplace jobs. Each legend gives its rules.'
      + ' Combined statistical areas (2026-12-27): the picker also opens the 76 CSAs (OMB, July 2023) that hold a covered metro area, with a Metros level; their covered metros drill down as usual and their outer member areas are shown as atlas units (whole counties); a CSA’s indicators are summed over all its atlas units and its pillar points from them, ranked among the 76.'
      + ' Find, compare and export (2026-12-20): one search box finds any metro area, sub-metro, district, atlas unit, sub-district, community area, business centre or employment district (data/search.json); the comparison holds up to five areas of any level and metro, kept in the link; the table, the comparison and a metro’s centres and districts download as CSV; Copy link & citation gives this view’s link and a citation. Job change at centres and districts: LODES 8 jobs at the same tracts in 2019 and 2024 (Michigan 2021), as reported.'
      + ' Panel (2026-12-21): three tabs: Profile (the selected area), the areas at the map’s level (named after it, such as Districts, with the count; click a row for its profile) and Lists. Lists sets the make-up bars of many areas side by side (all metro areas, a size class, the sub-metros or districts of this metro or of all metros, or the areas in the comparison), one typology at a time (neighbourhood, settlement, jobs-housing, job momentum and, since 2026-12-27, the 2024 vote, race and ethnicity, and community areas by median household income), sorted by residents, jobs, name or the share of any type; the make-up comes from data/places/makeup.json, the same sums as the profile. A business centre or employment district clicked on the map is picked in the profile’s list: the selected area’s when it lies inside it, else the metro’s. Below the metro, a profile lists the centres and districts whose point is inside the area.'
      + ' Business centres and employment districts (map detail, Economy): LODES 8 workplace jobs 2024 by tract, on Census Gazetteer land (rivers and lakes left out). Dense centres have 4,000+ jobs per km² and 10,000+ jobs; local centres 2,000–2,500 per km² and 5,000–7,500 jobs by metro size. Each is typed by its jobs’ function (office, government, medical, university…) and its position (CBD, core, urban, suburban, satellite). Employment districts are lower-density job areas: airports, industrial areas (port, utilities and energy, logistics, manufacturing, mixed) and workplace areas with 1.5 times more jobs than residents (corporate campus, business park, medical campus, institutional, retail and services, mixed). Jobs that school districts, college systems, home-care agencies and staffing firms report at one office (NCES Common Core of Data 2023, IPEDS 2024) are counted where they are worked: at the district’s schools by teachers, the college’s campuses, or across the county; the job counts in the area panels use the same move.';
      + ' Views and make-up (2026-12-21): the map key’s Colour by menu colours business centres and employment districts by type, job change 2019–24 (LODES 8) or the share of their jobs in office & professional, health, education & government, retail & visitor or industrial & logistics work (LODES 8 2024 workplace jobs by NAICS sector), or, for centres, jobs paying over $3,333 a month; an area’s outline is drawn when you hover over or tap it. The profile’s make-up bars split an area’s residents by its community areas’ neighbourhood, settlement and jobs-housing types, and its jobs by their local job momentum; each community area counts once with its own type.'
  }

  // ---------- find, compare, workplaces, export (task-based review 2026-12-19, batch 7) ----------
  const LV1 = { metro: 'm', subregion: 's', district: 'd', unit: 'u', subarea: 'b', community: 'c' };
  const LV_OF1 = Object.fromEntries(Object.entries(LV1).map(([k, v]) => [v, k]));
  const FIND_LV = { m: 'Metro area', s: 'Sub-Metro', d: 'District', u: 'Atlas unit', b: 'Sub-district', c: 'Community area', j: 'Business centre', e: 'Employment district' };
  const CMP_MAX = 5;
  // the published atlas: links copied from inside the page point here (the page itself runs in a frame with another address)
  const ATLAS_URL = 'https://claude.ai/artifact/2dG4oEWsCRYNXv4BZvmQF3';
  let FIX = null, DL = null, FRP = null;
  try { if (window.claude && window.claude.use) window.claude.use('downloads').then(d => { DL = d; }).catch(() => { }); } catch (e) { /* no runtime */ }
  const loadFind = () => FIX || (FIX = getJSON('data/search.json').then(d => {
    const fold = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, ' ').trim();
    d.r.forEach(x => { x.k = fold(x[0]); x.w = x.k.split(' '); });
    d.fold = fold; d.byKey = new Map(d.r.map(x => [x[1] + '|' + x[2], x]));
    return d;
  }));
  function editLe1(a, b) {   // edit distance at most 1 (one typo)
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0, j = 0, e = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { i++; j++; continue; }
      if (++e > 1) return false;
      if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; }
    }
    return e + (a.length - i) + (b.length - j) <= 1;
  }
  function findMatches(d, q) {   // every word typed must start a word of the name (or be one typo away from one); whole-phrase and first-word matches first, then size
    const t = d.fold(q); if (!t) return [];
    const qw = t.split(' '), out = [];
    for (const x of d.r) {
      let sc = 0, ok = true;
      for (const w of qw) {
        if (x.w.some(v => v.startsWith(w))) sc += 2;
        else if (w.length >= 4 && x.w.some(v => editLe1(w, v) || editLe1(w, v.slice(0, w.length)))) sc += 1;
        else if (w.length >= 3 && x.k.includes(w)) sc += 1;
        else { ok = false; break; }
      }
      if (!ok) continue;
      if (x.k.startsWith(t)) sc += 3;
      if (x.k === t) sc += 3;
      out.push([sc, x]);
      if (out.length > 4000) break;
    }
    return out.sort((a, b) => b[0] - a[0] || b[1][4] - a[1][4]).slice(0, 12).map(a => a[1]);
  }
  function initFind() {
    const inp = $('mv-find-i'), ul = $('mv-find-r'); if (!inp) return;
    let hits = [], cur = -1, tk = 0;
    const close = () => { ul.hidden = true; inp.setAttribute('aria-expanded', 'false'); inp.removeAttribute('aria-activedescendant'); cur = -1; };
    const show = () => {
      ul.innerHTML = hits.length ? hits.map((x, i) => `<li role="option" id="mv-find-o${i}" data-i="${i}"${i === cur ? ' aria-selected="true" class="on"' : ''}><b>${esc(x[0])}</b><span>${esc(FIND_LV[x[1]])}${x[1] !== 'm' && M.byId.has(x[3]) ? ' · ' + esc(shortTitle(M.byId.get(x[3]).title)) : ''}</span></li>`).join('')
        : `<li class="none" role="option" aria-disabled="true">No area, centre or district matches “${esc(inp.value.trim())}”</li>`;
      ul.hidden = false; inp.setAttribute('aria-expanded', 'true');
      if (cur >= 0) inp.setAttribute('aria-activedescendant', 'mv-find-o' + cur); else inp.removeAttribute('aria-activedescendant');
    };
    const run = () => {
      const q = inp.value, my = ++tk;
      if (q.trim().length < 2) { hits = []; close(); return; }
      loadFind().then(d => { if (my !== tk) return; hits = findMatches(d, q); cur = hits.length ? 0 : -1; show(); }).catch(() => { ul.innerHTML = '<li class="none">The search index could not be loaded</li>'; ul.hidden = false; });
    };
    inp.addEventListener('focus', () => { loadFind(); if (inp.value.trim().length >= 2) run(); });
    inp.addEventListener('input', run);
    inp.addEventListener('keydown', ev => {
      if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { if (!hits.length) return; ev.preventDefault(); cur = (cur + (ev.key === 'ArrowDown' ? 1 : hits.length - 1)) % hits.length; show(); }
      else if (ev.key === 'Enter') { ev.preventDefault(); if (hits.length) { pickFind(hits[Math.max(0, cur)]); close(); inp.blur(); } else run(); }
      else if (ev.key === 'Escape') { close(); }
    });
    ul.addEventListener('pointerdown', ev => { const li = ev.target.closest('li[data-i]'); if (!li) return; ev.preventDefault(); pickFind(hits[+li.dataset.i]); close(); inp.blur(); });
    document.addEventListener('pointerdown', ev => { if (!ul.hidden && !ev.target.closest('.mv-find')) close(); });
    const cb = document.querySelector('[data-citeclose]'); if (cb) cb.addEventListener('click', () => { $('mv-cite-box').hidden = true; });
  }
  function pickFind(x) {
    const [, l, id, c] = x;
    if (!M.byId.has(c)) return;
    if (l === 'j' || l === 'e') {   // a centre or district: its metro, the layer on, the point marked and its row in the list
      const k = l === 'j' ? 'centres' : 'districts';
      detail[k] = true; try { localStorage.setItem('mv-detail', JSON.stringify(detail)); } catch (e) { /* storage off */ }
      d3.selectAll('#mv-detail-p input').property('checked', function () { return detail[this.dataset.k]; }); detailSummary();
      state.ptHl = id; state.wOpen = true; state.ctrSel = null; state.empSel = null;
      if (state.cbsa !== c) go(c); else { state.sel = { lv: 'metro', id: c }; redraw(); hashNow(); pickScroll(); }
      setTimeout(() => { const r = document.querySelector(`#pl-profile tr[data-wid="${CSS.escape(id)}"]`); if (r) { r.classList.add('hl'); r.scrollIntoView({ block: 'nearest' }); } }, 400);
      return;
    }
    const lv = LV_OF1[l];
    if (lv === 'metro') { go(c); return; }
    if (inCur(c)) { if (state.level !== lv) { state.level = lv; controls(); } state.sel = { lv, id }; if (lv === 'subarea') loadSubareas(); if (lv === 'community' || lv === 'subarea' || lv === 'unit') loadComm(state.cbsa); redraw(); hashNow(); pickScroll(); announce(false); }
    else go(c, lv, { lv, id });
  }
  // comparison: up to five areas of any level and metro, side by side on every indicator (and pillar points)
  function cmpFromHash(k) {
    if (!k) return [];
    const out = [];
    for (const t of String(k).split('~').slice(0, CMP_MAX)) {
      const m = /^([msdubc])\.([A-Za-z0-9-]+)$/.exec(t); if (!m) continue;
      const lv = LV_OF1[m[1]], id = m[2];
      out.push({ lv, id, n: null, c: null });
    }
    if (out.length) loadFind().then(d => { let ch = false; for (const a of state.cmp) { const x = d.byKey.get(LV1[a.lv] + '|' + a.id); if (x && !a.n) { a.n = x[0]; a.c = x[3]; ch = true; } } if (ch && visible()) renderProfile(); }).catch(() => { });
    return out;
  }
  const cmpHas = (lv, id) => state.cmp.findIndex(a => a.lv === lv && a.id === id);
  const cmpName = a => { if (a.n) return a.n; try { const n = nameOf(a.lv, a.id); return n && n !== a.id ? n : a.id; } catch (e) { return a.id; } };
  const cmpMetro = a => a.c || (() => { try { return metroOf(a.lv, a.id); } catch (e) { return null; } })();
  function cmpAdd(lv, id) {
    if (cmpHas(lv, id) >= 0 || state.cmp.length >= CMP_MAX) return;
    let n = null; try { n = nameOf(lv, id); } catch (e) { /* not loaded */ }
    let c = null; try { c = metroOf(lv, id); } catch (e) { /* not loaded */ }
    state.cmp.push({ lv, id, n: n && n !== id ? n : null, c });
    if (lv === 'community' && !(IND.levels.communities || {})[id]) loadCommAll();
  }
  function toolsHtml(lv, id) {
    const i = cmpHas(lv, id), full = state.cmp.length >= CMP_MAX;
    return `<div class="pl-tools">${i >= 0 ? `<button type="button" class="pvbtn on" data-cmp="rm" aria-pressed="true" title="Remove this area from the comparison">✓ In comparison</button>`
      : `<button type="button" class="pvbtn" data-cmp="add"${full ? ' disabled title="The comparison holds five areas: remove one first"' : ' title="Add this area to a side-by-side comparison of up to five areas"'}>+ Compare</button>`}
      ${lv !== 'community' ? `<button type="button" class="pvbtn" data-cmp="peers" title="Compare this area with its four most similar areas (the similarity measures below)">Compare with most similar</button>` : ''}
      <button type="button" class="pvbtn" data-cite="1" title="Copy a link to this view and a citation">Copy link &amp; citation</button><span class="pl-of" id="mv-tool-msg" role="status"></span></div>`;
  }
  function cmpRows() {   // [label, unit hint, [values], greyed flags] for the comparison table and its CSV
    const out = [];
    if (PIL && state.cmp.some(a => a.lv !== 'community')) {
      out.push(['Pillar points (of 1,000 each)']);
      for (const p of PIL.list) out.push([p.name, 'pts', state.cmp.map(a => a.lv === 'community' ? null : pilVal(p.pid, a.lv, a.id)), state.cmp.map(() => false), v => v == null ? '—' : f2(v)]);
    }
    for (const [grp, cs] of groupsOf(IND.catalogue.map((c, i) => ({ ...c, i })).filter(c => !NORANK.has(c.id)))) {
      out.push([grp]);
      for (const c of cs) {
        const vals = state.cmp.map(a => { const r = (IND.levels[IL(a.lv, a.id)] || {})[a.id]; return r ? r[c.i] : null; });
        const grey = state.cmp.map(a => (a.lv === 'subarea' && KEYED(c)) || (a.lv === 'community' && KEYED_C(c)));
        out.push([c.label, c.id, vals, grey, v => fmtInd(c, v), c]);
      }
    }
    return out;
  }
  function cmpHtml() {
    if (!state.cmp.length) return '';
    const A = state.cmp, rows = cmpRows();
    const head = A.map((a, i) => { const mc = cmpMetro(a); return `<th class="n"><button type="button" class="lnk" data-cmpgo="${i}">${esc(cmpName(a))}</button><span class="pl-id">${esc(LNAME[a.lv])}${mc && M.byId.has(mc) && a.lv !== 'metro' ? ' · ' + esc(shortTitle(M.byId.get(mc).title)) : ''}</span><button type="button" class="pl-x" data-cmprm="${i}" aria-label="Remove ${esc(cmpName(a))} from the comparison">×</button></th>`; }).join('');
    const body = rows.map(r => r.length === 1 ? `<tr class="theme"><td colspan="${A.length + 1}">${esc(r[0])}</td></tr>`
      : `<tr><td>${esc(r[0])}</td>${r[2].map((v, i) => `<td class="n${r[3][i] ? ' keyed' : ''}">${esc(r[4](v))}</td>`).join('')}</tr>`).join('');
    return `<section class="pl-cmp" aria-label="Comparison"><div class="pl-cmp-h"><h3>Comparison <span class="pl-of">${A.length} of ${CMP_MAX} areas</span></h3>
      <button type="button" class="pvbtn mv-csv" data-csv="cmp">Download comparison (CSV)</button><button type="button" class="pvbtn" data-cmp="clear">Clear</button></div>
      <p class="note">Any level and any metro area. Greyed values are county figures shared by allocation keys (QCEW, BEA), not measured for the area. Pick an area's name to open it.</p>
      <div class="pl-tw pl-cmp-tw"><table class="pl-t pl-cmp-t"><thead><tr><th>Measure</th>${head}</tr></thead><tbody>${body}</tbody></table></div></section>`;
  }
  // a metro's business centres and employment districts with their jobs and change since 2019
  function featOf(lv, id) {   // the drawn feature of an area of this metro, at any level
    const m = metro(); if (!m) return null;
    const arr = lv === 'community' ? areasOf(m, 'community') : lv === 'subarea' ? subsOf(m) : lv === 'subregion' ? m.subregions : lv === 'district' ? m.districts : lv === 'unit' ? m.units : lv === 'metro' && m.csa ? m.memberFeats : [];
    return arr.find(f => fid(lv, f) === id) || null;
  }
  function workItems(c, lv, id) {   // a metro's centres and districts; with an area below the metro, those whose point is inside it
    const L = mainData(c); if (!L) return null;
    const it = [];
    const ft = lv && lv !== 'metro' ? featOf(lv, id) : null;
    if (lv && lv !== 'metro' && !ft) return [];
    const at = new Map((L.points || []).map(p => [p[2], [p[0], p[1]]]));
    const inside = q => !ft || (() => { const xy = q.c || at.get(q.id); return xy ? d3.geoContains(ft, xy) : false; })();
    for (const f of (L.centres || { features: [] }).features) { const q = f.properties; if (inside(q)) it.push({ id: q.id, n: q.n, k: 'j', f: q.f, sx: q.sx, t: (CTR_KIND[q.k] || 'Business centre') + (q.f ? ' · ' + q.f : ''), j: q.j, j0: q.j0, j1: q.j1, ey: q.ey, c: chgPct(q) }); }
    for (const f of (L.districts || { features: [] }).features) { const q = f.properties; if (inside(q)) it.push({ id: q.id, n: q.n, k: 'e', f: q.t, sx: q.sx, t: 'Employment district · ' + q.t, j: q.j, j0: q.j0, j1: q.j1, ey: q.ey, c: chgPct(q) }); }
    const sv = WV_SEC() ? state.wview : null;
    const s = state.wsort, key = s.k === 'n' ? x => x.n : s.k === 't' ? x => x.t : s.k === 'c' ? x => x.c : s.k === 'd' ? (sv ? x => (x.sx && x.sx[sv] != null ? x.sx[sv] : null) : x => (x.j1 != null && x.j0 != null ? x.j1 - x.j0 : null)) : x => x.j;
    return it.sort((a, b) => { const x = key(a), z = key(b); if (x == null || z == null) return x == null && z == null ? 0 : x == null ? 1 : -1; return s.dir * (typeof x === 'string' ? x.localeCompare(z) : x - z); });
  }
  // the list (owner's choices, 2026-12-25): a bar of jobs by type whose chips filter the list and the map (click again to
  // clear), the last column following the map's colouring, rows that outline on hover and frame on the map, the largest
  // ten first, and the share of the area's jobs in its centres and districts
  const WV_SEC = () => state.wview !== 'type' && state.wview !== 'chg';
  function workHtml(c, lv, id) {
    if (c.startsWith('72')) return '';
    const all = workItems(c, lv, id);
    if (!all) return `<details class="pl-work"><summary>Business centres and employment districts <span class="pl-of">loading…</span></summary></details>`;
    if (!all.length) return '';
    const here = lv && lv !== 'metro';
    const ey = all.find(x => x.ey) ? all.find(x => x.ey).ey : 2024, s = state.wsort, sv = WV_SEC() ? state.wview : null;
    const th = (k, t, cls) => `<th class="${cls || ''}"${s.k === k ? ` aria-sort="${s.dir > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pl-sortb${s.k === k ? ' on' : ''}" data-ws="${k}">${t}</button></th>`;
    const grow = all.filter(x => x.c != null && x.c > 0).length, withC = all.filter(x => x.c != null).length;
    // jobs by type, centres first then districts
    const by = new Map(); for (const x of all) { const key = x.k + '|' + x.f; by.set(key, (by.get(key) || 0) + (x.j || 0)); }
    const tot = [...by.values()].reduce((a, b) => a + b, 0) || 1;
    const types = [...by.entries()].sort((a, b) => (a[0][0] === b[0][0] ? b[1] - a[1] : a[0][0] === 'j' ? -1 : 1));
    const tcol = k => { const [kk, f] = k.split('|'); return (kk === 'j' ? FCOL[f] : ECOL[f]) || '#999'; };
    const pc = x => x >= 0.995 ? '100%' : x < 0.005 && x > 0 ? '<1%' : Math.round(100 * x) + '%';
    const selK = state.ctrSel ? 'j|' + state.ctrSel : state.empSel ? 'e|' + state.empSel : null;
    const bar = `<div class="pl-mkh">Jobs by type <span class="pl-of">${fmt(tot)} jobs in ${all.length} centres and districts</span></div>
      <div class="pl-mkbar" role="img" aria-label="${esc(types.map(([k, j]) => k.split('|')[1] + ' ' + pc(j / tot)).join(', '))}">${types.map(([k, j]) => `<span style="width:${(100 * j / tot).toFixed(2)}%;background:${tcol(k)}" title="${esc(k.split('|')[1])}: ${pc(j / tot)}"></span>`).join('')}</div>
      <div class="pl-mkl">${types.filter(([, j]) => j / tot >= 0.01).map(([k, j]) => { const on = selK === k, [kk, f] = k.split('|');
        return `<button type="button" class="sw pl-swb${on ? ' on' : ''}" aria-pressed="${on}" data-wt="${esc(k)}" title="${on ? 'Click again to clear' : 'List and map only ' + esc(f) + (kk === 'j' ? ' centres' : ' districts')}"><span class="pl-sw" style="background:${tcol(k)}"></span>${esc(f)}${kk === 'e' ? ' <span class="pl-of">district</span>' : ''} <span class="pl-of">${pc(j / tot)}</span></button>`; }).join('')}</div>`;
    // share of the area's jobs (LODES 2024 at the workplace, summed over its community areas)
    let shareLine = '';
    if (TY && COMM.files.has(c)) {
      const cs = [...COMM.byId.entries()].filter(([, a]) => a.cbsa === c).map(([k]) => k).filter(k => !here || commAnc(k).has(lv + '|' + id));
      const aj = cs.reduce((a, k) => a + (((tyRow('mom', 'community', k) || [])[6]) || 0), 0);
      const cj = all.filter(x => x.k === 'j').reduce((a, x) => a + (x.j || 0), 0), ej = all.filter(x => x.k === 'e').reduce((a, x) => a + (x.j || 0), 0);
      if (aj > 0) shareLine = `<p class="note">The centres listed hold about ${pc(Math.min(1, cj / aj))} of the area’s ${fmt(aj)} jobs (LODES 2024), the employment districts about ${pc(Math.min(1, ej / aj))}${here ? '; one that reaches past the area’s edge counts whole' : ''}.</p>`;
    }
    const it = all.filter(x => !selK || x.k + '|' + x.f === selK);
    const shown = state.wAll || it.length <= 10 ? it : it.slice(0, 10);
    const lastH = sv ? WV[sv].replace(' (centres)', '') : 'Jobs added';
    const lastV = x => { if (sv) { const v = x.sx && x.sx[sv] != null ? x.sx[sv] : null; return v == null ? '—' : Math.round(100 * v) + '%'; } return x.j1 == null || x.j0 == null ? '—' : (x.j1 - x.j0 >= 0 ? '+' : '−') + fmt(Math.abs(x.j1 - x.j0)); };
    return `<details class="pl-work"${state.wOpen ? ' open' : ''}><summary>Business centres and employment districts${here ? ' in this area' : ''} <span class="pl-of">${all.length} · ${grow} of ${withC} gained jobs 2019–${String(ey).slice(2)}</span></summary>
      ${bar}${shareLine}
      <p class="note">Jobs: LODES 8 workplace jobs, 2024, with payroll-address jobs counted where they are worked. Change: jobs at the same census tracts in 2019 and ${ey}, as reported (Michigan’s LODES stops at 2021). Click a type to list and map only those; click it again to clear. Pick a name to mark it on the map (hovering a row outlines it; ⤢ frames it), or click a centre or district on the map to find it here${here ? ' (one outside this area opens the metro’s list)' : ''}. The last column follows the map’s “Colour by”. <button type="button" class="pvbtn mv-csv" data-csv="work">Download list (CSV)</button></p>
      <div class="pl-tw pl-work-tw"><table class="pl-t pl-work-t"><thead><tr>${th('n', 'Name')}${th('t', 'Type')}${th('j', 'Jobs 2024', 'n')}${th('c', 'Change', 'n')}${th('d', esc(lastH), 'n')}</tr></thead>
      <tbody>${shown.map(x => `<tr data-wid="${esc(x.id)}" class="${x.id === state.ptHl ? 'hl' : ''}"><td><button type="button" class="lnk" data-wp="${esc(x.id)}" data-wk="${x.k}">${esc(x.n)}</button> <button type="button" class="pl-wz" data-wz="${esc(x.id)}" aria-label="Frame ${esc(x.n)} on the map" title="Frame it on the map">⤢</button></td><td class="small">${esc(x.t)}</td><td class="n">${fmt(x.j)}</td><td class="n ${x.c == null ? '' : x.c >= 0 ? 'up' : 'down'}">${x.c == null ? '—' : sgn(x.c)}</td><td class="n">${lastV(x)}</td></tr>`).join('')}</tbody></table></div>
      ${it.length > 10 ? `<p><button type="button" class="pvbtn" data-wall="1">${state.wAll ? 'Show the first 10' : 'Show all ' + it.length}</button></p>` : ''}</details>`;
  }
  // frame a centre or district on the map
  function zoomWork(wid) {
    const L = mainData(state.cbsa); if (!L || !FRP) return;
    const f = [...((L.centres || {}).features || []), ...((L.districts || {}).features || [])].find(q => q.properties && q.properties.id === wid);
    if (!f) return;
    const [[x0, y0], [x1, y1]] = FRP.bounds(f), k = Math.max(1, Math.min(12, 0.5 / Math.max((x1 - x0) / W, (y1 - y0) / H, 1e-6)));
    els.map.transition().duration(450).call(zoom.transform, d3.zoomIdentity.translate(W / 2 - k * (x0 + x1) / 2, H / 2 - k * (y0 + y1) / 2).scale(k));
  }

  // a centre or district clicked on the map: marked, and picked in the profile's list (the selected area's when it is
  // inside it, else the metro's); the list opens and scrolls to its row (owner's request, 2026-12-21)
  function workPick(wid) {
    state.ptHl = wid; state.wOpen = true;
    const s = state.sel || { lv: 'metro', id: state.cbsa };
    if (s.lv === 'community' || (s.lv !== 'metro' && !(workItems(state.cbsa, s.lv, s.id) || []).some(x => x.id === wid))) state.sel = { lv: 'metro', id: state.cbsa };
    tabSet('profile', true);
    d3.selectAll('circle.pl-ctr-pt, rect.pl-emp-pt').classed('pl-hl', d => d && d.properties && d.properties.id === wid);
    renderProfile(); highlight(); hashNow();
    const r = document.querySelector(`#pl-profile tr[data-wid="${CSS.escape(wid)}"]`);
    if (r) { r.classList.add('hl'); const P = els.panel; if (phone()) window.scrollTo({ top: r.getBoundingClientRect().top + window.scrollY - 120, behavior: 'smooth' }); else P.scrollTo({ top: r.getBoundingClientRect().top - P.getBoundingClientRect().top + P.scrollTop - P.clientHeight / 3, behavior: 'smooth' }); }
  }
  // the panel's two tabs: Profile (the selected area) and Lists (many areas' make-up side by side)
  function tabSet(t, quiet) {
    state.tab = t;
    for (const b of document.querySelectorAll('#pl-panel .pl-tabs [data-tab]')) b.setAttribute('aria-selected', String(b.dataset.tab === t));
    $('pl-profile').hidden = t !== 'profile'; $('pl-areas').hidden = t !== 'areas'; $('pl-lists').hidden = t !== 'lists';
    if (t === 'lists') renderLists();
    if (!quiet) hashNow();
  }
  // Lists (owner's request, 2026-12-21): the make-up bars of many areas at once, one typology at a time, from
  // data/places/makeup.json (regions/typologies/build_makeup_json.py: the same sums as the profile's bars)
  let MKD = null, mkdLoading = null;
  const loadMakeup = () => mkdLoading || (mkdLoading = getJSON(D + 'makeup.json').then(d => { MKD = d; if (visible() && state.tab === 'lists') renderLists(); return d; }).catch(() => { mkdLoading = null; return null; }));
  const LS_A = [['metros', 'All metro areas'], ['big', 'Metro areas of 2.5M+'], ['mid', 'Metro areas of 1–2.5M'], ['small', 'Metro areas under 1M'],
    ['subs_here', 'Sub-metros of this metro'], ['dists_here', 'Districts of this metro'], ['subs', 'All sub-metros'], ['dists', 'All districts'], ['cmp', 'Areas in the comparison']];
  // (2026-12-27, owner's request) the profile's three later make-up bars in Lists too: the 2024 vote, race and ethnicity, income
  const LS_T = { hood: ['Neighbourhood type', i => HOOD_C[i]], settle: ['Settlement type', i => tok(ST_COL[i])], jh: ['Jobs-housing role', i => JH_C[i]], mom: ['Local job momentum 2019–24', i => MOM_C[i]],
    vote7: ['2024 presidential vote', i => GK.vote7.cols[i]], race: ['Race and ethnicity', i => RACE_MK[i][2]], inc6: ['Community areas by median household income', i => GK.inc6.cols[i]] };
  const LS_TI = { hood: 3, settle: 4, jh: 5, mom: 6, vote7: 7, race: 8, inc6: 9 };
  const LS_NOTE = { race: 'the residents split by their community areas’ Hispanic, White, Black, Asian and other shares (ACS 2020–24), special land-use areas left out; a value only, never in points, scores, indices or groupings',
    vote7: 'each community area counts once by its own 2024 presidential margin, weighted by its 2025 residents, special land-use areas left out',
    inc6: 'each community area counts once by its own median household income (ACS 2020–24), weighted by its 2025 residents, special land-use areas left out' };
  function lsRows() {
    const a = state.ls.a, L = MKD.levels, out = [], m0 = metro();
    const mrow = (id, r) => ({ lv: 'metro', id, c: id, n: shortTitle(M.byId.get(id).title), w: '', r });
    if (['metros', 'big', 'mid', 'small'].includes(a)) {
      for (const [id, r] of Object.entries(L.metros)) {
        if (!M.byId.has(id)) continue; const p = r[1];
        if ((a === 'big' && p < 2.5e6) || (a === 'mid' && (p < 1e6 || p >= 2.5e6)) || (a === 'small' && p >= 1e6)) continue;
        out.push(mrow(id, r));
      }
    } else if (a === 'subs' || a === 'subs_here' || a === 'dists' || a === 'dists_here') {
      const sub = a.startsWith('subs'), here = a.endsWith('_here'), B = sub ? L.subregions : L.districts, P = sub ? M.subs : M.dists;
      for (const [id, r] of Object.entries(B)) {
        const q = P.get(id); if (!q) continue;
        const c = q.cbsa || id.split('-')[0]; if (here && !inCur(c)) continue; if (!M.byId.has(c)) continue;
        out.push({ lv: sub ? 'subregion' : 'district', id, c, n: q.name, w: here ? '' : shortTitle(M.byId.get(c).title), r });
      }
    } else if (a === 'cmp') {
      for (const x of state.cmp) {
        const B = x.lv === 'metro' ? L.metros : x.lv === 'subregion' ? L.subregions : x.lv === 'district' ? L.districts : null, r = B && B[x.id];
        if (!r) continue;
        const c = x.lv === 'metro' ? x.id : (x.lv === 'subregion' ? M.subs : M.dists).get(x.id)?.cbsa || x.id.split('-')[0];
        out.push({ lv: x.lv, id: x.id, c, n: x.lv === 'metro' ? shortTitle(M.byId.get(x.id).title) : nameOf(x.lv, x.id), w: x.lv === 'metro' ? '' : shortTitle((M.byId.get(c) || { title: '' }).title), r });
      }
    }
    const t = LS_TI[state.ls.t], so = state.ls.s;
    const key = so === 'name' ? x => x.n : so === 'pop' ? x => -x.r[1] : so === 'jobs' ? x => -x.r[2] : x => -(x.r[t][+so.slice(1)] || 0);
    out.sort((x, y) => { const p = key(x), q = key(y); return typeof p === 'string' ? p.localeCompare(q) : p - q || x.n.localeCompare(y.n); });
    const ref = a.endsWith('_here') && m0 && L.metros[m0.id] ? mrow(m0.id, L.metros[m0.id]) : null;
    return { rows: out, ref };
  }
  function renderLists() {
    const box = $('pl-lists'); if (!box || state.tab !== 'lists') return;
    if (!MKD) { box.innerHTML = '<p class="note">Loading the make-up of every area…</p>'; loadMakeup().then(d => { if (!d) box.innerHTML = '<p class="note">Could not load the make-up file.</p>'; }); return; }
    if (!MKD.labels[state.ls.t]) state.ls.t = 'hood';   // a makeup.json from before 2026-12-27 lacks the three later typologies
    const ls = state.ls, T = LS_T[ls.t], ti = LS_TI[ls.t], labels = MKD.labels[ls.t], by = MKD.by[ls.t];
    if (ls.a === 'subs_here' && !metro().big) ls.a = 'dists_here';
    const { rows, ref } = lsRows(), all = ref ? [ref].concat(rows) : rows;
    const pc = x => x >= 0.995 ? '100%' : x < 0.005 && x > 0 ? '<1%' : Math.round(100 * x) + '%';
    const used = labels.map((_, i) => i).filter(i => all.some(x => x.r[ti][i] > 0));
    const si = /^i\d+$/.test(ls.s) ? +ls.s.slice(1) : null;
    const bar = x => `<div class="pl-mkbar" role="img" aria-label="${esc(x.n + ', ' + T[0] + ': ' + used.filter(i => x.r[ti][i] > 0).map(i => labels[i] + ' ' + pc(x.r[ti][i])).join(', '))}">${used.filter(i => x.r[ti][i] > 0).map(i => `<span style="width:${(100 * x.r[ti][i]).toFixed(2)}%;background:${T[1](i)}" title="${esc(labels[i])}: ${pc(x.r[ti][i])}"></span>`).join('')}</div>`;
    const row = (x, isRef) => {
      const cur = x.lv === 'metro' ? state.cbsa === x.id && !isRef && !(state.sel && state.sel.lv !== 'metro') : state.sel && state.sel.lv === x.lv && state.sel.id === x.id;
      return `<li class="pl-lrow${cur ? ' cur' : ''}${isRef ? ' ref' : ''}"><div class="pl-lrh"><button type="button" class="lnk" data-lgo="${x.lv}|${esc(x.id)}|${x.c}">${esc(x.n)}</button>${x.w ? `<span class="pl-of">${esc(x.w)}</span>` : ''}${isRef ? '<span class="pl-of">the whole metro</span>' : ''}
        <span class="pl-lv">${si != null ? pc(x.r[ti][si]) : ls.s === 'jobs' ? fmtM(x.r[2]) + ' jobs' : fmtM(x.r[1])}</span></div>${bar(x)}</li>`;
    };
    const opt = (v, t, cur) => `<option value="${v}"${v === cur ? ' selected' : ''}>${esc(t)}</option>`;
    const aOpts = LS_A.filter(([v]) => v !== 'subs_here' || metro().big).filter(([v]) => v !== 'cmp' || state.cmp.some(x => ['metro', 'subregion', 'district'].includes(x.lv))).map(([v, t]) => opt(v, t.replace('this metro', shortTitle(metro().title)), ls.a)).join('');
    const sOpts = [opt('pop', 'Residents', ls.s), opt('jobs', 'Jobs', ls.s), opt('name', 'Name', ls.s)].concat(used.map(i => opt('i' + i, 'Share: ' + labels[i], ls.s))).join('');
    const tOpts = Object.entries(LS_T).filter(([k]) => MKD.labels[k]).map(([k, v]) => opt(k, v[0], ls.t)).join('');
    box.innerHTML = `<h3>Lists <span class="pl-of">${rows.length} area${rows.length === 1 ? '' : 's'}</span></h3>
      <p class="note">The make-up of many areas side by side: each bar splits an area’s ${by} by ${ls.t === 'race' ? 'race and ethnicity' : 'the type of its community areas'}. Pick the areas, the typology and the order; click a type below to sort by its share, or a name to open it on the map.</p>
      <div class="pl-lsctl"><label><span>Areas</span><select id="mv-ls-a">${aOpts}</select></label><label><span>Typology</span><select id="mv-ls-t">${tOpts}</select></label><label><span>Sort by</span><select id="mv-ls-s">${sOpts}</select></label></div>
      <div class="pl-mkl pl-lsleg">${used.map(i => `<button type="button" class="sw pl-swb${si === i ? ' on' : ''}" data-lsort="i${i}" aria-pressed="${si === i}" title="Sort by the share of ${esc(labels[i])}"><span class="pl-sw" style="background:${T[1](i)}"></span>${esc(labels[i])}</button>`).join('')}</div>
      ${rows.length ? `<ol class="pl-list">${ref ? row(ref, true) : ''}${rows.map(x => row(x, false)).join('')}</ol>` : '<p class="note">No areas to list: add metro areas, sub-metros or districts to the comparison from their profiles.</p>'}
      <p class="note">${esc(T[0])}: ${LS_NOTE[ls.t] || 'each community area counts once with its own type, weighted by its 2025 residents (2024 jobs for job momentum)'}, the same sums as the profile’s make-up bars. Puerto Rico has no community areas. <button type="button" class="pvbtn mv-csv" data-csv="lists">Download list (CSV)</button><span class="pl-msg" id="mv-ls-msg" role="status"></span></p>`;
    const set = (k, v) => { state.ls[k] = v; if (k === 't' && /^i\d+$/.test(state.ls.s)) state.ls.s = 'pop'; renderLists(); hashNow(); };
    $('mv-ls-a').onchange = e => set('a', e.target.value); $('mv-ls-t').onchange = e => set('t', e.target.value); $('mv-ls-s').onchange = e => set('s', e.target.value);
    box.querySelectorAll('[data-lsort]').forEach(b => b.addEventListener('click', () => set('s', state.ls.s === b.dataset.lsort ? 'pop' : b.dataset.lsort)));
    box.querySelectorAll('[data-lgo]').forEach(b => b.addEventListener('click', () => {
      const [lv, id, c] = b.dataset.lgo.split('|');
      if (lv === 'metro') { if (c !== state.cbsa) go(c); else { state.sel = { lv: 'metro', id: c }; redraw(); hashNow(); } return; }
      if (inCur(c)) { state.sel = { lv, id }; if (state.level !== lv) { state.level = lv; controls(); } redraw(); hashNow(); }
      else go(c, lv, { lv, id });
    }));
    box.querySelectorAll('.mv-csv').forEach(b => b.addEventListener('click', () => { const [n, t] = csvFor(b.dataset.csv); saveFile(n, t, $('mv-ls-msg')); }));
  }
  function listsCsv(src) {
    const ls = state.ls, ti = LS_TI[ls.t], labels = MKD.labels[ls.t], { rows, ref } = lsRows(), all = ref ? [ref].concat(rows) : rows;
    const out = [['Area', 'Level', 'Area ID', 'Metro', 'Community areas', 'Residents 2025', 'Jobs 2024'].concat(labels.map(l => LS_T[ls.t][0] + ': ' + l + ' (share of ' + MKD.by[ls.t] + ')'))];
    for (const x of all) out.push([x.n, LNAME[x.lv], x.id, shortTitle((M.byId.get(x.c) || { title: '' }).title), x.r[0], x.r[1], x.r[2]].concat(x.r[ti]));
    out.push([]); out.push(['Source: ' + MKD.note + ' ' + src]);
    return [`atlas-list-${slug(LS_A.find(a => a[0] === ls.a)[1])}-${ls.t}.csv`, csvOf(out)];
  }
  // CSV files and the link with a citation
  const csvCell = v => { if (v == null) return ''; const t = String(v); return /[",\n\r]/.test(t) ? '"' + t.replace(/"/g, '""') + '"' : t; };
  const csvOf = rows => '\ufeff' + rows.map(r => r.map(csvCell).join(',')).join('\r\n') + '\r\n';
  const slug = t => (t || 'atlas').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);
  function saveFile(name, text, msgEl) {
    const say = t => { if (msgEl) { msgEl.textContent = t; setTimeout(() => { if (msgEl.textContent === t) msgEl.textContent = ''; }, 6000); } };
    if (DL) { DL.save({ filename: name, data: text }).then(() => say('Saved ' + name)).catch(e => say(e && e.code === 'declined' ? 'Not saved' : 'This view cannot save files; open the atlas in a browser')); return; }
    try {
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' })); a.download = name;
      document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000); say('Downloading ' + name);
    } catch (e) { say('This view cannot save files'); }
  }
  const stamp = () => { const r = window.Atlas && window.Atlas.reg && window.Atlas.reg.atlas; return { v: r ? r.version : '', b: r ? r.built : '' }; };
  function csvFor(what) {
    const m = metro(), st = stamp(), src = `Metro Economic Atlas ${st.v}, built ${st.b}; ${ATLAS_URL}`;
    if (what === 'lists') return listsCsv(src);
    if (what === 'table') {
      const T = state.tbl || { rows: [] }, sh = T.sh;
      const rows = [['Area', 'ID', 'Level', 'Residents 2025'].concat(sh ? [sh.col || sh.label] : [])];
      for (const r of T.rows) { const v = sh ? sh.val(r.lv, r.id) : null; rows.push([nameOf(r.lv, r.id), r.id, LNAME[r.lv], IND ? indVal(IL(r.lv, r.id), r.id, 'pop2025') : '', ...(sh ? [v == null ? '' : typeof v === 'number' ? +v.toPrecision(8) : v] : [])]); }
      rows.push([]); rows.push(['Source: ' + src + (sh ? '; values as shown in Color by (' + (sh.label || '') + ')' : '')]);
      return [`${slug(m.title)}-${state.level}.csv`, csvOf(rows)];
    }
    if (what === 'cmp') {
      const A = state.cmp, rows = [['Measure', 'Measure ID'].concat(A.map(cmpName))];
      rows.push(['Level', ''].concat(A.map(a => LNAME[a.lv]))); rows.push(['Area ID', ''].concat(A.map(a => a.id)));
      for (const r of cmpRows()) if (r.length > 1) rows.push([r[0], r[1]].concat(r[2].map(v => v == null ? '' : +(+v).toPrecision(8))));
      rows.push([]); rows.push(['Source: ' + src + '; rates as fractions, money in dollars']);
      return ['atlas-comparison.csv', csvOf(rows)];
    }
    const ws = state.sel && state.sel.lv !== 'community' ? state.sel : { lv: 'metro', id: state.cbsa }, it = workItems(state.cbsa, ws.lv, ws.id) || [];
    const rows = [['Name', 'ID', 'Type', 'Jobs 2024', 'Jobs 2019 (tracts, as reported)', 'Jobs latest year (tracts, as reported)', 'Latest year', 'Change %']];
    for (const x of it) rows.push([x.n, x.id, x.t, x.j, x.j0, x.j1, x.ey || 2024, x.c == null ? '' : +x.c.toFixed(2)]);
    rows.push([]); rows.push(['Source: LODES 8 (Census LEHD); ' + src]);
    return [`${slug(ws.lv === 'metro' ? m.title : nameOf(ws.lv, ws.id))}-centres-and-districts.csv`, csvOf(rows)];
  }
  function citeText(lv, id) {
    hashNow();
    let h = ''; try { h = location.hash || ''; } catch (e) { /* none */ }
    const st = stamp(), nm = nameOf(lv, id), today = new Date().toISOString().slice(0, 10);
    const where = lv === 'metro' ? 'metro area' : LNAME[lv].toLowerCase() + ' in ' + shortTitle(metro().title);
    return { url: ATLAS_URL + h, text: `${nm} (${where}). Metro Economic Atlas, Metro Viewer, ${st.v}, built ${st.b}. ${ATLAS_URL + h} (accessed ${today}).` };
  }
  function copyText(t, msgEl) {
    const say = s => { if (msgEl) { msgEl.textContent = s; setTimeout(() => { if (msgEl.textContent === s) msgEl.textContent = ''; }, 6000); } };
    const fallback = () => { const ta = document.createElement('textarea'); ta.value = t; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select();
      let ok = false; try { ok = document.execCommand('copy'); } catch (e) { ok = false; } ta.remove();
      if (ok) say('Copied'); else { say(''); const box = document.getElementById('mv-cite-box'); if (box) { box.hidden = false; box.querySelector('textarea').value = t; box.querySelector('textarea').select(); } } };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(() => say('Copied'), fallback); else fallback();
  }
  function bindExtras(lv, id) {
    const box = $('pl-profile'), msg = () => $('mv-tool-msg');
    box.querySelectorAll('[data-cmp]').forEach(b => b.addEventListener('click', () => {
      const a = b.dataset.cmp;
      if (a === 'add') cmpAdd(lv, id);
      else if (a === 'rm') { const i = cmpHas(lv, id); if (i >= 0) state.cmp.splice(i, 1); }
      else if (a === 'clear') state.cmp = [];
      else if (a === 'peers') { if (cmpHas(lv, id) < 0) { if (state.cmp.length >= CMP_MAX) state.cmp.pop(); cmpAdd(lv, id); } for (const p of peersOf(lv, id, state.peerSet || 'overall', 8)) { if (state.cmp.length >= CMP_MAX) break; cmpAdd(lv, p.id); } }
      renderProfile(); hashNow();
      const s = box.querySelector('.pl-cmp'); if (s && a !== 'clear' && a !== 'rm') s.scrollIntoView({ block: 'nearest' });
    }));
    box.querySelectorAll('[data-cmprm]').forEach(b => b.addEventListener('click', () => { state.cmp.splice(+b.dataset.cmprm, 1); renderProfile(); hashNow(); }));
    box.querySelectorAll('[data-cmpgo]').forEach(b => b.addEventListener('click', () => {
      const a = state.cmp[+b.dataset.cmpgo], mc = cmpMetro(a);
      if (a.lv === 'metro') go(a.id); else if (!mc || inCur(mc)) pickArea(a.lv, a.id, { level: true }); else go(mc, a.lv, { lv: a.lv, id: a.id });
    }));
    box.querySelectorAll('.mv-csv').forEach(b => b.addEventListener('click', () => { const [n, t] = csvFor(b.dataset.csv); saveFile(n, t, msg()); }));
    const ct = box.querySelector('[data-cite]'); if (ct) ct.addEventListener('click', () => { const c = citeText(lv, id); copyText(c.text, msg()); });
    const wd = box.querySelector('details.pl-work'); if (wd) wd.addEventListener('toggle', () => { state.wOpen = wd.open; });
    box.querySelectorAll('[data-wt]').forEach(b => b.addEventListener('click', () => {   // a type chip: list and map only it; again to clear
      const [kk, f] = b.dataset.wt.split('|'), cur = kk === 'j' ? state.ctrSel : state.empSel;
      state.ctrSel = null; state.empSel = null; state.wAll = false;
      if (cur !== f) { if (kk === 'j') state.ctrSel = f; else state.empSel = f; state.wview = 'type';
        const k = kk === 'j' ? 'centres' : 'districts'; if (!detail[k]) { detail[k] = true; try { localStorage.setItem('mv-detail', JSON.stringify(detail)); } catch (e) { /* storage off */ } d3.selectAll('#mv-detail-p input').property('checked', function () { return detail[this.dataset.k]; }); detailSummary(); } }
      redraw(); renderProfile(); hashNow();
    }));
    box.querySelectorAll('[data-wall]').forEach(b => b.addEventListener('click', () => { state.wAll = !state.wAll; renderProfile(); }));
    box.querySelectorAll('[data-wz]').forEach(b => b.addEventListener('click', () => zoomWork(b.dataset.wz)));
    box.querySelectorAll('.pl-work-t tbody tr[data-wid]').forEach(r => { r.addEventListener('mouseenter', () => polyHl(r.dataset.wid)); r.addEventListener('mouseleave', () => polyHl(null)); });
    box.querySelectorAll('[data-ws]').forEach(b => b.addEventListener('click', () => { const k = b.dataset.ws, cur = state.wsort; state.wsort = cur.k === k ? { k, dir: -cur.dir } : { k, dir: k === 'n' || k === 't' ? 1 : -1 }; renderProfile(); }));
    box.querySelectorAll('[data-wp]').forEach(b => b.addEventListener('click', () => {
      const k = b.dataset.wk === 'j' ? 'centres' : 'districts', wid = b.dataset.wp;
      state.ptHl = state.ptHl === wid ? null : wid; state.ctrSel = null; state.empSel = null;
      if (!detail[k]) { detail[k] = true; try { localStorage.setItem('mv-detail', JSON.stringify(detail)); } catch (e) { /* storage off */ } d3.selectAll('#mv-detail-p input').property('checked', function () { return detail[this.dataset.k]; }); detailSummary(); }
      redraw(); hashNow();
    }));
  }

  // ---------- loading and entry ----------
  function loadSubareas() {
    if (subLoading) return subLoading;
    subLoading = getJSON(D + 'subareas.geojson').then(sj => {
      for (const f of sj.features) {
        rewind(f.geometry); const c = f.properties.county_fips, pc = f.properties.piece_id, dd = f.properties.district_id, mm = f.properties.subarea_id.slice(0, 5);
        if (!M.subareas.has(c)) M.subareas.set(c, []); M.subareas.get(c).push(f);
        if (!M.subByPiece.has(pc)) M.subByPiece.set(pc, []); M.subByPiece.get(pc).push(f); M.subprops.set(f.properties.subarea_id, f.properties);
        if (dd) { if (!M.subByDist.has(dd)) M.subByDist.set(dd, []); M.subByDist.get(dd).push(f); if (!M.subByMetro.has(mm)) M.subByMetro.set(mm, []); M.subByMetro.get(mm).push(f); }
      }
      if (visible()) redraw();
    }).catch(() => { });
    return subLoading;
  }
  function loadComm(cbsa) {
    if (!cbsa || NO_COMM.has(cbsa)) return Promise.resolve(null);
    if (isC(cbsa)) return Promise.all(M.byId.get(cbsa).members.map(loadComm)).then(() => true);   // a CSA: its covered members'
    if (COMM.loading.has(cbsa)) return COMM.loading.get(cbsa);
    loadSubareas();
    const p = getJSON(D + 'communities/' + cbsa + '.json').then(d => {
      d.geo.features.forEach(f => rewind(f.geometry));
      COMM.files.set(cbsa, d); COMM.feats.set(cbsa, d.geo.features);
      for (const [id, a] of Object.entries(d.areas)) {
        a.cbsa = cbsa; a.file = d; COMM.byId.set(id, a);
        if (!COMM.byParent.has(a.p)) COMM.byParent.set(a.p, []); COMM.byParent.get(a.p).push(id);
      }
      injectComm(d);
      if (visible()) redraw();
      return d;
    }).catch(() => { COMM.loading.delete(cbsa); if (visible()) redraw(); return null; });
    COMM.loading.set(cbsa, p);
    return p;
  }
  function detailNow() {   // this metro's map detail when any layer is on (starts loading it if needed); parks and lines come in bundles of metros
    if (!DETAIL.some(([k]) => detail[k]) || !state.cbsa || state.cbsa.startsWith('72')) return null;
    const c = state.cbsa;
    if (isC(c)) return csaLayers(c, true);
    const y = layerMain(c);
    if (y.data) {
      if (detail.parks) bundled(y, c, 'land', b => { for (const fc of Object.values(b)) fc.features.forEach(f => rewind(f.geometry)); });
      if (detail.roads || detail.rail) bundled(y, c, 'lines');
    }
    return y.data || null;
  }
  const mainData = c => isC(c) ? csaLayers(c, false) : layerMain(c).data;
  const CSA_L = new Map();
  function csaLayers(c, bundles) {   // a CSA's map detail: its covered members' files merged, once all are in
    const ms = M.byId.get(c).members.filter(x => !x.startsWith('72')), ys = ms.map(layerMain);
    if (!ys.every(y => y.data)) return null;
    if (bundles) ms.forEach((x, i) => {
      if (detail.parks) bundled(ys[i], x, 'land', b => { for (const fc of Object.values(b)) fc.features.forEach(f => rewind(f.geometry)); });
      if (detail.roads || detail.rail) bundled(ys[i], x, 'lines');
    });
    const key = ys.map(y => (y.data.land ? 'l' : '') + (y.data.lines ? 'r' : '')).join(',');
    const C = CSA_L.get(c); if (C && C.key === key) return C.data;
    const out = {}, cat = (a, b) => a ? a.concat(b) : b.slice();
    for (const d of ys.map(y => y.data)) for (const [k, v] of Object.entries(d)) {
      if (v == null || typeof v !== 'object') continue;
      if (Array.isArray(v)) out[k] = cat(out[k], v);
      else if (v.features) out[k] = { type: 'FeatureCollection', features: cat(out[k] && out[k].features, v.features) };
      else if (k === 'lines') out.lines = { roads: { features: cat(out.lines && out.lines.roads.features, (v.roads || { features: [] }).features) }, rail: { features: cat(out.lines && out.lines.rail.features, (v.rail || { features: [] }).features) } };
    }
    CSA_L.set(c, { key, data: out }); return out;
  }
  function layerMain(c) {   // a metro's main layer file (centres, districts, water, institutions), fetched once
    if (!LAYERS.has(c)) {
      LAYERS.set(c, { p: getJSON(D + 'layers/' + c + '.json').then(d => {
        for (const k of ['urban', 'water', 'centres', 'inst', 'districts']) if (d[k]) d[k].features.forEach(f => rewind(f.geometry));
        d.land = d.lines = null; LAYERS.set(c, { data: d, wait: {} }); if (visible()) redraw();
      }).catch(() => LAYERS.set(c, { data: null })) });
    }
    return LAYERS.get(c);
  }
  function bundled(y, c, key, prep) {   // y.data[key] from the bundle its main file names (<key>_file), fetched once for all its metros
    if (y.data[key] || y.wait[key]) return;
    const fn = y.data[key + '_file'];
    if (!fn) { y.data[key] = EMPTY[key]; return; }
    if (!BUNDLES.has(fn)) BUNDLES.set(fn, getJSON(D + 'layers/' + fn).then(b => { if (prep) prep(b); return b; }));
    y.wait[key] = BUNDLES.get(fn).then(b => { y.data[key] = b[c] || EMPTY[key]; if (visible()) redraw(); })
      .catch(() => { y.data[key] = EMPTY[key]; });
  }
  function loadCommPeers(cbsa) {
    if (COMM.peerLoading.has(cbsa)) return COMM.peerLoading.get(cbsa);
    // peers come in bundles of metros (communities/peers-<nn>.json; communities/index.json names each metro's): one fetch fills several
    COMM.index = COMM.index || getJSON(D + 'communities/index.json');
    const p = COMM.index.then(ix => {
      const fn = ((ix.metros || {})[cbsa] || [])[3];
      if (!fn) throw new Error('no peers bundle');
      COMM.bundles = COMM.bundles || new Map();
      if (!COMM.bundles.has(fn)) COMM.bundles.set(fn, getJSON(D + 'communities/' + fn));
      return COMM.bundles.get(fn);
    }).then(b => { for (const [m, d] of Object.entries(b)) COMM.peers.set(m, d); return b[cbsa]; }).catch(() => { COMM.peers.set(cbsa, { peers: {}, pn: {} }); });
    COMM.peerLoading.set(cbsa, p); return p;
  }
  function loadCommAll() {
    if (COMM.allLoading) return COMM.allLoading;
    COMM.allLoading = getJSON(D + 'communities/all.json').then(d => { COMM.all = d; injectAll(); if (visible()) redraw(); return d; }).catch(() => null);
    return COMM.allLoading;
  }
  function injectAll() {   // every community area's values, land and settlement type into the indicator tables
    const d = COMM.all; if (!d || !IND || d.injected) return; d.injected = true;
    const L = IND.levels.communities || (IND.levels.communities = {});
    const land = IND.land_sqmi.communities || (IND.land_sqmi.communities = {});
    const st = IND.settlement.levels.communities || (IND.settlement.levels.communities = {});
    const jx = d.fields.map(f => IDX.get(f));
    d.ids.forEach((id, i) => {
      COMM.metroOf.set(id, d.m[i]);
      if (!COMM.idsByMetro.has(d.m[i])) COMM.idsByMetro.set(d.m[i], []); COMM.idsByMetro.get(d.m[i]).push(id);
      if (!L[id]) { const r = new Array(IND.catalogue.length).fill(null); jx.forEach((j, k) => { if (j != null) r[j] = d.v[i][k]; }); L[id] = r; }
      land[id] = d.l[i]; if (d.s[i] != null) st[id] = d.s[i];
    });
    REF.communities = REF.community = 'all 13,681 community areas';
  }
  function injectComm(d) {   // a metro's community areas into the indicator tables, in catalogue order
    if (!IND || d.injected) return; d.injected = true;
    const L = IND.levels.communities || (IND.levels.communities = {});
    const land = IND.land_sqmi.communities || (IND.land_sqmi.communities = {});
    const st = IND.settlement.levels.communities || (IND.settlement.levels.communities = {});
    const jx = d.fields.map(f => IDX.get(f));
    for (const [id, a] of Object.entries(d.areas)) {
      const r = new Array(IND.catalogue.length).fill(null);
      jx.forEach((j, k) => { if (j != null) r[j] = a.v[k]; });
      L[id] = r; land[id] = a.l; if (a.s != null) st[id] = a.s;
    }
  }
  function parse(h) {
    const p = (h || '').split('-');
    if ((p[0] !== 'metro' && p[0] !== 'places') || !p[1]) return null;
    const cbsa = p[1].replace(/^m/, ''), lv = p[2];
    const rest = p.slice(3).join('-'), m = /^(metro|subregion|district|unit|subarea|community)-(.+)$/.exec(rest);
    return { cbsa, level: ['metro', 'subregion', 'district', 'unit', 'subarea', 'community'].includes(lv) ? lv : null, sel: m ? { lv: m[1], id: m[2] } : null };
  }
  let canon = false, pendingPush = false;   // true while a link is being opened: its canonical form replaces it in the history
  function apply(h, push) {
    canon = !push; try { apply0(h); } finally { canon = false; }
  }
  function apply0(h) {
    const [hb, opt] = (h || '').split('!');
    if (opt) {
      const o = Object.fromEntries(opt.split('&').map(x => x.split('=').map(decodeURIComponent))), ok = v => /^[a-z]:?[a-z0-9_:]*$/i.test(v || '');
      if (ok(o.s)) state.shade = o.s;
      state.catSel = /^\d{1,2}$/.test(o.c || '') ? +o.c : null;
      state.ctrSel = o.cf && FCOL[o.cf] ? o.cf : null; state.empSel = o.et && ECOL[o.et] ? o.et : null;
      state.wview = o.wv && WV[o.wv] ? o.wv : 'type';
      if (['national', 'metros', 'size', 'metro'].includes(o.sc)) state.scale = o.sc;
      if (ok(o.ni)) state.norm.ind = o.ni;
      if (ok(o.np)) state.norm.pil = o.np;
      if (ok(o.ps)) state.peerSet = o.ps;
      state.oramp = o.or === 'mid' ? 'mid' : 'dir';
      state.cmp = cmpFromHash(o.k);
      const lp = /^([a-z_]+)\.([a-z0-9]+)\.(pop|jobs|name|i\d{1,2})$/.exec(o.ls || '');   // typology keys carry digits since 2026-12-27 (vote7, inc6)
      if (lp && LS_A.some(a => a[0] === lp[1]) && LS_T[lp[2]]) { state.ls = { a: lp[1], t: lp[2], s: lp[3] }; state.tab = 'lists'; } else state.tab = o.tb === 'areas' ? 'areas' : 'profile';
      if (ok(o.d)) { const on = new Set(o.d.split(':')); for (const [k] of DETAIL) detail[k] = on.has(k); try { detailSummary(); d3.selectAll('#mv-detail-p input').property('checked', function () { return detail[this.dataset.k]; }); } catch (e) { /* controls not built yet */ } }
      if (state.shade.startsWith('p:')) loadPillars().then(() => { if (visible()) redraw(); }).catch(() => { });
    }
    const q = parse(hb);
    if (!opt) state.tab = 'profile';
    tabSet(state.tab, true);
    if (q && M.byId.has(q.cbsa)) go(q.cbsa, q.level, q.sel);
    else if (q && q.cbsa) {   // (review 2026-12-01) a CBSA the Metro Viewer does not cover: say so instead of silently opening another
      go(state.cbsa || M.order[0].id);
      els.panel.insertAdjacentHTML('afterbegin', `<p class="note">CBSA ${esc(q.cbsa)} is not one of the 113 metro areas of 500,000+ residents the Metro Viewer covers; showing ${esc(M.byId.get(state.cbsa).title)}. Every CBSA is in the pillar views.</p>`);
    }
    else if (!state.cbsa) go(M.order[0].id);
    else { controls(); redraw(); }
  }
  function load() {
    Promise.all([getJSON(D + 'districts.geojson'), getJSON(D + 'subregions.geojson'), getJSON(D + 'metro_units.geojson'), window.AtlasGeo.load(), getJSON(D + 'csas.json').catch(() => null)]).then(([dj, sj, uj, , cj]) => {
      const GE = window.AtlasGeo;
      for (const f of dj.features) {
        rewind(f.geometry); const p = f.properties, c = p.cbsa;
        if (!M.byId.has(c)) M.byId.set(c, { id: c, title: p.cbsa_title, districts: [], subregions: [], units: [], pop: 0, counties: [] });
        const m = M.byId.get(c); m.districts.push(f); m.pop += p.pop2025; M.dists.set(p.district_id, p);
      }
      for (const f of sj.features) { rewind(f.geometry); M.byId.get(f.properties.cbsa).subregions.push(f); M.subs.set(f.properties.subregion_id, f.properties); }
      for (const f of uj.features) {
        rewind(f.geometry); const id = f.properties.unit_id, u = GE.unit(id), m = M.byId.get(f.properties.cbsa); if (!m || !u) continue;
        m.units.push(f); M.units.set(id, { district: u.dist, subregion: u.sub }); if (u.piece && !m.counties.includes(u.county)) m.counties.push(u.county);
      }
      for (const m of M.byId.values()) {
        m.big = m.subregions.length > 0;
        m.districts.sort((a, b) => a.properties.district_id.localeCompare(b.properties.district_id));
        m.subregions.sort((a, b) => a.properties.subregion_id.localeCompare(b.properties.subregion_id));
        m.units.sort((a, b) => (M.units.get(fid('unit', a)).district || '').localeCompare(M.units.get(fid('unit', b)).district || '') || fid('unit', a).localeCompare(fid('unit', b)));
      }
      M.corder = [];
      if (cj) {   // CSAs holding a covered metro (2026-12-27): pseudo-metros 'C' + code
        const of = new Map();
        for (const c of cj.csas) {
          const cov = c.members.filter(x => x.covered && M.byId.has(x.cbsa)); if (!cov.length) continue;
          const id = 'C' + c.csa, mems = cov.map(x => M.byId.get(x.cbsa));
          const q = { id, csa: true, title: c.name, pop: c.pop, members: cov.map(x => x.cbsa), memberList: c.members, outerN: c.members.length - cov.length, outerFeats: [], subregions: [], big: false, counties: [] };
          q.memberFeats = mems.map(mm => ({ type: 'Feature', properties: { cbsa: mm.id }, geometry: { type: 'MultiPolygon', coordinates: mm.districts.flatMap(f => f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates) } }));
          for (const x of c.members) if (!x.covered) for (const u of x.units) { OUTER.set(u, { cbsa: x.cbsa, name: x.name, csa: id }); of.set(u, q); }
          q.districts = mems.flatMap(mm => mm.districts); q.units = mems.flatMap(mm => mm.units);
          q.unitIds = q.units.map(f => fid('unit', f)).concat(c.members.filter(x => !x.covered).flatMap(x => x.units));
          cov.forEach(x => CSA_OF.set(x.cbsa, id));
          M.byId.set(id, q);
        }
        for (const f of cj.outer.features) {
          const uid = f.properties.unit_id, q = of.get(uid); if (!q) continue;
          rewind(f.geometry); const o = OUTER.get(uid);
          const g = { type: 'Feature', properties: { unit_id: uid, cbsa: o.cbsa, outer: true }, geometry: f.geometry };
          q.outerFeats.push(g);
        }
        for (const q of M.byId.values()) if (q.csa) { q.districts = q.districts.concat(q.outerFeats); q.units = q.units.concat(q.outerFeats); }
        M.corder = [...M.byId.values()].filter(q => q.csa).sort((a, b) => b.pop - a.pop).map(q => ({ id: q.id, label: `${shortTitle(q.title)} CSA · ${fmtM(q.pop)} · ${q.members.length} covered metro${q.members.length > 1 ? 's' : ''}${q.outerN ? ', ' + q.outerN + ' outer area' + (q.outerN > 1 ? 's' : '') : ''}` }));
      }
      M.order = [...M.byId.values()].filter(m => !m.csa).sort((a, b) => b.pop - a.pop).map(m => ({ id: m.id, label: `${shortTitle(m.title)} · ${fmtM(m.pop)} · ${m.big ? m.subregions.length + ' sub-metros, ' : ''}${m.districts.length} district${m.districts.length > 1 ? 's' : ''}` }));
      ready = true; $('pl-loading').remove();
      apply(pending, pendingPush); pending = null;
      indLoading = getJSON(D + 'indicators.json').then(j => {
        const rk = o => { if (o && o.csas) o.csas = Object.fromEntries(Object.entries(o.csas).map(([k, v]) => ['C' + k, v])); };
        rk(j.levels); rk(j.land_sqmi); if (j.settlement) rk(j.settlement.levels); if (j.with_pieces && j.with_pieces.csas) j.with_pieces.csas = j.with_pieces.csas.map(k => 'C' + k);
        IND = j; j.catalogue.forEach((c, i) => IDX.set(c.id, i));
        COMM.files.forEach(injectComm); injectAll(); shadeFit();
        WP = Object.fromEntries(Object.entries(j.with_pieces || {}).map(([k, v]) => [k, new Set(v)]));
        controls(); if (visible()) redraw(); else renderProfile();
      }).catch(err => { $('pl-profile').innerHTML = `<p class="note">Could not load the atlas indicators (${esc(err.message)}).</p>`; });
      loadPillars().then(() => { if (visible()) redraw(); }).catch(() => { });
    }).catch(err => { const l = $('pl-loading'); if (l) l.textContent = 'The metro data could not be loaded: ' + err.message; });
  }
  window.MetroView = {
    show(hash, push) {
      if (!els) { build(); pending = hash; pendingPush = push; load(); return; }
      if (!ready) { pending = hash; pendingPush = push; return; }
      apply(hash, push);
    },
  };
})();
