// Metro Economic Atlas shell: pillar registry, pillar bar, pillar cards, About, rollup engine.
// Corporate Power (js/cpi-map.js) keeps its own map; every other pillar, layer and the Composite and Regions views use js/pillar-view.js;
// The Metro Viewer (one metro area drilled down to subregions, districts and atlas units, with indicators and pillar points) uses js/metro-view.js;
// the atlas geography shared by every pillar (atlas units, districts, subregions, metro areas) is js/atlas-geo.js.
(() => {
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const fmtKB = b => b >= 1e6 ? (b / 1e6).toFixed(2) + ' MB' : Math.round(b / 1e3) + ' KB';
  const getJSON = p => fetch(p).then(r => { if (!r.ok) throw new Error(p + ': ' + r.status); return r.json(); });

  // ---- rollup engine: county rows -> any level, by addition (the pillar contract) ----
  // rows: {fips: [values...]}, fields: names of the values, xw: crosswalk counties {fips: [name, st, cbsa, div, csa, ...]}
  // level: 'cbsa' | 'div' | 'csa' | 'node' (CSA if any, else CBSA: the regionalization node set)
  function rollup(rows, fields, xw, level) {
    const out = new Map();
    for (const [f, vals] of Object.entries(rows)) {
      const x = xw[f]; if (!x) continue;
      const k = level === 'cbsa' ? x[2] : level === 'div' ? (x[3] || x[2]) : level === 'csa' ? x[4] : (x[4] || x[2]);
      const key = k || '';
      let a = out.get(key); if (!a) { a = Object.fromEntries(fields.map(n => [n, 0])); out.set(key, a); }
      fields.forEach((n, i) => { a[n] += vals[i]; });
    }
    return out;
  }

  const A = { rollup, reg: null, data: {}, view: 'cpi' };
  window.Atlas = A;

  function pillarIds() { return A.reg.pillars.map(p => p.id); }
  // the live pillars by layer, named as in the registry (so the header and About page never fall behind the bar)
  function liveText(html) {
    const e = html ? esc : s => s, live = A.reg.pillars.filter(p => p.status === 'live');
    const list = xs => { const sep = xs.some(x => x.includes(',')) ? '; ' : ', '; return xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(sep) + (sep === '; ' ? '; and ' : ' and ') + xs[xs.length - 1]; };
    const ctxOf = p => p.role === 'context' || p.kind === 'context';
    const pts = live.filter(p => !p.role && !p.kind).map(p => e(p.name)), ctx = live.filter(ctxOf).map(p => e(p.name)),
      out = live.filter(p => p.kind === 'outcomes').map(p => e(p.name)), views = live.filter(p => p.role === 'view').map(p => e(p.name));
    return `${pts.length} point pillars are live (${list(pts)}), with ${list(ctx)} as context layers${out.length ? `, ${list(out)} as the outcomes layer` : ''} and ${list(views)} as views`;
  }

  function renderBar() {
    const nav = $('#pillars');
    nav.innerHTML = A.reg.pillars.map(p => {
      const tag = p.status === 'live' ? '<span class="live" aria-hidden="true"></span>' : '';
      const ph = p.status === 'live' ? '' : `<span class="ph">Phase ${p.phase}</span>`;
      return `<button type="button" data-p="${p.id}" title="${esc(p.status === 'live' ? 'Live' : 'Planned, phase ' + p.phase)}">${tag}${esc(p.name)}${ph}</button>`;
    }).join('') + '<span class="sp"></span><button type="button" data-p="about">About the atlas</button>';
    nav.querySelectorAll('button').forEach(b => b.onclick = () => go(b.dataset.p, true));
  }

  function mark(id) {
    document.querySelectorAll('#pillars button').forEach(b => b.setAttribute('aria-current', b.dataset.p === id ? 'page' : 'false'));
  }

  function specCard(p) {
    const rows = (p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td>${esc(c.measure)}</td><td>${esc(c.source)}</td><td>${esc(c.vintage)}</td><td class="num">${c.weight != null ? Math.round(c.weight * 100) + '%' : ''}</td></tr>`).join('');
    const hasW = (p.components || []).some(c => c.weight != null);
    const dl = [['Structure measure', p.structure], ['Flows', p.flows], ['Intensity base', p.intensity_base], ['Caveats', p.caveats]]
      .filter(d => d[1]).map(d => `<dt>${esc(d[0])}</dt><dd>${esc(d[1])}</dd>`).join('');
    const status = p.status === 'live' ? '<span class="chip ok">Live</span>' : `<span class="chip">Planned · Phase ${p.phase}</span>`;
    return `<div class="inner">
      <div class="kicker">${status}${p.role === 'context' ? ' <span class="chip">Context layer, not ranked</span>' : ''}${p.role === 'view' ? ' <span class="chip">User view, not an official ranking</span>' : ''}</div>
      <h2>${esc(p.name)}</h2>
      <p class="lead">${esc(p.question)}</p>
      <h3>Components${hasW ? ' and starting weights' : ''}</h3>
      <table class="spec"><thead><tr><th>Component</th><th>Measure</th><th>Source</th><th>Vintage</th><th class="num">${hasW ? 'Weight' : ''}</th></tr></thead><tbody>${rows}</tbody></table>
      <dl class="facts">${dl}</dl>
      <p class="note">This pillar has no data in the atlas yet. When it is built it will share 1,000 points across 2023 counties and add up to the same metro, division, CSA and region levels as Corporate Power. <a href="${esc(A.reg.atlas.plan)}" target="_blank" rel="noopener">Read the plan</a>.</p>
    </div>`;
  }

  async function aboutCard() {
    const r = A.reg, at = r.atlas;
    const files = Object.entries(r.files).map(([k, v]) => `<tr><td><code>${esc(k)}</code></td><td class="num">${fmtKB(v)}</td></tr>`).join('');
    const dec = at.decisions.map(d => `<li>${esc(d)}</li>`).join('');
    const later = r.later.map(l => `<li><b>${esc(l.name)}</b> (phase ${l.phase}): ${esc(l.sources)}</li>`).join('');
    const ctx = r.context_layers.map(l => `<li>${esc(l)}</li>`).join('');
    let check = '<p class="note">Running the rollup check…</p>';
    const host = $('#view');
    host.innerHTML = shell();
    function shell() {
      return `<div class="inner">
      <div class="kicker"><span class="chip">${esc(at.version)}</span> <span class="chip">Built ${esc(at.built)}</span></div>
      <h2>About the atlas</h2>
      <p class="lead">One viewer for several economic indices of US metro areas. Every pillar can be shown on the atlas geography (metro areas of 500k+, subregions, districts and atlas units) as well as on OMB areas, and the Metro Viewer drills into one metro area with indicators and pillar points. ${liveText(true)}; all are in the bar above.</p>
      <h3>Pillar contract</h3><p>${esc(at.contract)}</p>
      <h3>Rollup check: county file to the map's metro values</h3><div id="rollcheck">${check}</div>
      <h3>Adopted decisions</h3><p class="note">In the order adopted; a later decision can supersede an earlier one, as marked.</p><ul>${dec}</ul>
      ${later ? `<h3>Later pillars</h3><ul>${later}</ul>` : ''}
      <h3>Context layers (shown, never scored)</h3><ul>${ctx}</ul>
      <h3>Files</h3><table class="spec narrow"><tbody>${files}</tbody></table>
      <p class="note">County crosswalk: ${esc(A.data.xwSource || 'OMB July 2023 delineation (List 1)')}. <a href="${esc(at.plan)}" target="_blank" rel="noopener">Read the plan</a>.</p>
    </div>`;
    }
    try {
      const [cty, xw, par] = await Promise.all([getJSON('data/pillars/cpi/counties.json'), getJSON('data/geo/crosswalk.json'), getJSON('data/pillars/cpi/parity.json')]);
      A.data.xwSource = xw.source;
      const D = A.data.cpi;
      const levels = [['CBSA', 'cbsa', D.metros], ['Metropolitan division', 'div', D.divs], ['CSA', 'csa', D.csas]];
      const lines = levels.map(([lab, lv, list]) => {
        const s = rollup(cty.rows, cty.fields, xw.counties, lv);
        let worst = 0, within = 0, ex = [];
        for (const m of list) {
          const v = (s.get(m.c) || { cp: 0 }).cp, d = Math.abs(v - m.cp);
          if (d <= 0.011) within++; else ex.push(`${m.sn} (map ${m.cp.toFixed(2)}, county rollup ${v.toFixed(2)})`);
          worst = Math.max(worst, d);
        }
        return `<tr><td>${lab}</td><td class="num">${list.length}</td><td class="num">${within}</td><td class="num">${worst.toFixed(3)}</td><td>${ex.length ? esc(ex.join('; ')) : '—'}</td></tr>`;
      }).join('');
      const iss = par.known_issues;
      check = `<p>The browser adds up the 1,470 county values with the 2023 crosswalk and compares them with the Command points the map computes from the ledger.</p>
        <table class="spec"><thead><tr><th>Level</th><th class="num">Areas</th><th class="num">Within rounding (0.01)</th><th class="num">Largest gap</th><th>Areas off by more than 0.01</th></tr></thead><tbody>${lines}</tbody></table>
        <p class="note">Every gap traces to a CPI coding issue, kept as coded so the atlas matches the map: ${esc(iss.retired_cbsa_codes.note)} ${esc(iss.missing_division.note)} Also: ${esc(iss.reused_cbsa_codes.rows.join('; '))}. ${esc(iss.orlando_coordinates.note)}</p>`;
    } catch (e) { check = `<p class="note">Rollup check could not run: ${esc(e.message)}</p>`; }
    if (A.view === 'about') host.innerHTML = shell();
  }

  const SUBS = {
    metro: 'Metro Viewer: one metro area at a time, from the metro to its subregions, districts, atlas units and subareas, with <b>65</b> Context and Outcomes indicators (adult health and income inequality among them), settlement types, the most similar areas anywhere in the atlas, and every pillar\u2019s points. <b>113</b> metro areas of 500k+, <b>1,621</b> subareas (inside county pieces, and in whole counties with two or more PUMA parts of 30,000+ residents).',
    base: 'Economic Base: the size of each economy (GDP, income, population, jobs). A context layer for every other pillar; shown, not ranked.',
    labor: 'Talent: where the skills are (degree holders and skilled occupations) and how fast young firms hire. Its headline is size-adjusted, since talent follows population closely. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
    innovation: 'Innovation & Venture: where new technology is invented, new businesses start and risk capital goes. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
    composite: 'Composite: your weighting of the ten pillars, with metro profiles and cross-pillar contrasts. A view, not an official ranking.',
    research: 'Universities & Research: where research is done and higher education is a large employer: university R&D, nonprofit research institutes and colleges. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
    health: 'Health Care: regional care centres, where patients come from elsewhere, and where drugs and devices are made. Its headline is size-adjusted. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
    housing: 'Housing & Demographics: who lives where, how fast places are growing, and what housing costs. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked.',
    climate: 'Climate & Environment: natural hazard risk, climate, air quality and the energy mix. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked.',
    indices: 'Outcomes & Opportunity: how residents are doing (real income, poverty, prime-age employment, life expectancy, upward mobility) across <b>3,144</b> counties and the atlas geography, with the cross-pillar indices. Rates and medians; described, not ranked.',
    finance: 'Finance & Capital: where money is managed, banked and insured. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
    public: 'Government & Defense: federal, military and state government weight, federal contracts and labs. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
    industrial: 'Industrial & Energy: where goods and energy are made, including the clean-energy build-out. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
    tourism: 'Tourism, Culture & Recreation: how much of a place\u2019s economy is paid for by visitors, plus the film, media and arts it produces. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
    regions: 'Regions: build regions from how places are tied together by commuting, migration, patient travel and other flows. Set anchors, split and merge regions, weight the flows. A tool, not a ranking.',
    infrastructure: 'Infrastructure & Logistics: the capacity and use of the networks that move people and goods (airports, ports, freight, logistics and transit) and the broadband that carries data. Power is counted once, in Industrial & Energy. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, subregions, districts, atlas units).',
  };
  const liveMap = p => p && p.status === 'live' && p.id !== 'cpi';
  function go(id, push, hash) {
    if (!pillarIds().includes(id) && id !== 'about') id = 'cpi';
    A.view = id; mark(id);
    const p = A.reg.pillars.find(x => x.id === id);
    document.body.dataset.view = id === 'cpi' ? 'map' : id === 'metro' ? 'metro' : liveMap(p) ? 'pillar' : 'card';
    const sub = document.querySelector('header.top .sub');
    if (sub) { if (!A.cpiSub) A.cpiSub = sub.innerHTML; sub.innerHTML = id === 'cpi' ? A.cpiSub : SUBS[id] || esc('Economic indices of US metro areas: each point pillar shares 1,000 points across the same 2023 counties and the atlas geography. ' + liveText(false) + '.'); }
    if (id === 'cpi') {
      if (push && /^(metro|places|base|labor|innovation|infrastructure|tourism|industrial|public|finance|health|research|housing|climate|indices|regions|composite|about)(-|$)/.test(location.hash.slice(1))) {
        try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { }
      }
      return;
    }
    if (id === 'metro') { window.MetroView.show(push ? id : (hash || id)); return; }
    if (liveMap(p)) { window.PillarView.show(id, push ? id : (hash || id)); return; }
    if (push && location.hash.slice(1) !== id) { try { history.replaceState(null, '', '#' + id); } catch (e) { } }
    const host = $('#view'); host.scrollTop = 0;
    if (id === 'about') aboutCard(); else host.innerHTML = specCard(p);
  }

  function route() {
    let h = location.hash.slice(1); if (/^places(-|$)/.test(h)) h = h.replace(/^places/, 'metro');   // the view was called Places
    const id = h.split('-')[0];
    go((pillarIds().includes(id) && id !== 'cpi') || h === 'about' ? id : 'cpi', false, h);
  }

  async function boot() {
    try {
      A.reg = await getJSON('data/registry.json');
      renderBar(); route();
      window.addEventListener('hashchange', route);
      const cpi = A.reg.pillars.find(p => p.id === 'cpi').files;
      const [core, regions, geo] = await Promise.all([getJSON(cpi.core), getJSON(cpi.regions), getJSON('data/geo/areas.json')]);
      core.regions = regions; A.data.cpi = core;
      document.getElementById('loading').remove();
      window.CPIMap(core, geo);
      if (A.view === 'about') aboutCard();
    } catch (e) {
      const l = document.getElementById('loading');
      if (l) l.textContent = 'The atlas data could not be loaded: ' + e.message;
    }
  }
  boot();
})();
