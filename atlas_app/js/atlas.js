// Metro Economic Atlas shell: pillar registry, grouped pillar bar, Home, About, pillar cards, rollup engine.
// Every pillar, layer and the Composite and Regions views use js/pillar-view.js; Corporate Power's company ledger map (js/cpi-map.js)
// opens from its pillar view (#cpi-ledger) and loads its data only then;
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

  const A = { rollup, reg: null, data: {}, view: 'home' };
  window.Atlas = A;
  // every view writes its state to the hash through here: a new view, level or area adds a history entry, so Back
  // returns to it; a change of options only (after '!') replaces it, and so does a view putting a link it was opened
  // with into its canonical form ({ replace: true }). (Review 2026-12-05: the old rule also replaced when the new hash
  // only extended the old one, so choosing an area or a level, or drilling down in the Metro Viewer, left no entry.)
  A.setHash = function (h, opt) {
    const cur = location.hash.slice(1); if (cur === h) return;
    const base = x => x.split('!')[0], cb = base(cur), nb = base(h);
    const push = cb !== nb && !(opt && opt.replace) && !/^places(-|$)/.test(cb);
    try { history[push ? 'pushState' : 'replaceState'](null, '', h ? '#' + h : location.pathname + location.search); } catch (e) { }
  };

  function pillarIds() { return A.reg.pillars.filter(p => p.status !== 'retired').map(p => p.id); }
  // the live pillars by layer, named as in the registry (so the header and About page never fall behind the bar)
  function liveText(html) {
    const e = html ? esc : s => s, live = A.reg.pillars.filter(p => p.status === 'live');
    const list = xs => { const sep = xs.some(x => x.includes(',')) ? '; ' : ', '; return xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(sep) + (sep === '; ' ? '; and ' : ' and ') + xs[xs.length - 1]; };
    const ctxOf = p => p.role === 'context' || p.kind === 'context';
    const pts = live.filter(p => !p.role && !p.kind).map(p => e(p.name)), ctx = live.filter(ctxOf).map(p => e(p.name)),
      out = live.filter(p => p.kind === 'outcomes').map(p => e(p.name)), views = live.filter(p => p.role === 'view').map(p => e(p.name));
    return `${pts.length} point pillars are live (${list(pts)}), with ${list(ctx)} as context layers${out.length ? `, ${list(out)} as outcomes views` : ''} and ${list(views)} as views`;
  }

  // ---- the bar: Home, Metro Viewer, Pillars (menu), Context (menu), Outcomes (menu), Composite, Regions, About ----
  const ctxOf = p => p.role === 'context' || p.kind === 'context';
  function groups() {
    const P = A.reg.pillars, live = p => p.status === 'live';
    return [
      { k: 'home', t: 'Home' },
      ...P.filter(p => p.id === 'metro').map(p => ({ k: p.id, t: p.name })),
      { k: 'g:pillars', t: 'Pillars', ids: P.filter(p => !p.role && !p.kind && live(p)).map(p => p.id) },
      { k: 'g:context', t: 'Context', ids: P.filter(p => ctxOf(p) && live(p)).map(p => p.id) },
      { k: 'g:outcomes', t: 'Outcomes', ids: P.filter(p => p.kind === 'outcomes' && live(p)).map(p => p.id) },
      ...P.filter(p => p.role === 'view' && p.id !== 'metro').map(p => ({ k: p.id, t: p.name })),
    ];
  }
  const nameOf = id => (A.reg.pillars.find(p => p.id === id) || {}).name || id;
  function renderBar() {
    const nav = $('#pillars');
    nav.innerHTML = groups().map(g => g.ids
      ? `<button type="button" class="grp" data-g="${g.k}" aria-haspopup="true" aria-expanded="false">${esc(g.t)}<span class="cur"></span><span class="car" aria-hidden="true">▾</span></button>`
      : `<button type="button" data-p="${g.k}">${esc(g.t)}</button>`).join('') + '<span class="sp"></span><button type="button" data-p="about">About</button>';
    nav.querySelectorAll('button[data-p]').forEach(b => b.onclick = () => { closeMenu(); go(b.dataset.p, true); });
    nav.querySelectorAll('button[data-g]').forEach(b => b.onclick = e => { e.stopPropagation(); b.getAttribute('aria-expanded') === 'true' ? closeMenu() : openMenu(b); });
  }
  function openMenu(btn) {
    closeMenu();
    const g = groups().find(x => x.k === btn.dataset.g), r = btn.getBoundingClientRect(), m = document.createElement('div');
    m.id = 'navmenu'; m.setAttribute('role', 'menu'); m.setAttribute('aria-label', g.t);
    m.innerHTML = g.ids.map(id => `<button type="button" role="menuitem" data-p="${id}" aria-current="${A.view === id || (A.view === 'cpimap' && id === 'cpi') ? 'page' : 'false'}">${esc(nameOf(id))}</button>`).join('');
    m.style.left = Math.max(8, Math.min(r.left, innerWidth - 280)) + 'px'; m.style.top = (r.bottom + 2) + 'px';
    document.body.appendChild(m); btn.setAttribute('aria-expanded', 'true');
    const items = [...m.querySelectorAll('button')];
    items.forEach((b, i) => { b.onclick = () => { closeMenu(); go(b.dataset.p, true); btn.focus(); };
      b.onkeydown = e => { if (e.key === 'ArrowDown') { e.preventDefault(); items[(i + 1) % items.length].focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); } else if (e.key === 'Escape') { closeMenu(); btn.focus(); } }; });
    (items.find(b => b.getAttribute('aria-current') === 'page') || items[0]).focus();
  }
  function closeMenu() {
    const m = document.getElementById('navmenu'); if (m) m.remove();
    document.querySelectorAll('#pillars button[data-g]').forEach(b => b.setAttribute('aria-expanded', 'false'));
  }
  document.addEventListener('click', e => { if (!e.target.closest('#navmenu')) closeMenu(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMenu(); });
  window.addEventListener('resize', closeMenu);

  function mark(id) {
    const cur = id === 'cpimap' ? 'cpi' : id;
    document.querySelectorAll('#pillars button[data-p]').forEach(b => b.setAttribute('aria-current', b.dataset.p === cur ? 'page' : 'false'));
    groups().filter(g => g.ids).forEach(g => {
      const b = document.querySelector(`#pillars button[data-g="${g.k}"]`); if (!b) return; const on = g.ids.includes(cur);
      b.setAttribute('aria-current', on ? 'page' : 'false'); b.querySelector('.cur').textContent = on ? ': ' + ((A.reg.pillars.find(p => p.id === cur) || {}).short || nameOf(cur)) : '';   // the short name, as the profile strip and Composite use
    });
    // (review 2026-12-01) on a narrow screen the bar scrolls: bring the current entry into view
    const now = document.querySelector('#pillars [aria-current="page"]'), bar = document.getElementById('pillars');
    if (now && bar && bar.scrollWidth > bar.clientWidth) bar.scrollLeft = Math.max(0, now.offsetLeft - (bar.clientWidth - now.offsetWidth) / 2);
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
      <p class="note">This pillar has no data in the atlas yet. When it is built it will share 1,000 points across the 3,144 counties (2023 boundaries) and add up to the same metro, division, CSA and region levels as Corporate Power. <a href="${esc(A.reg.atlas.plan)}" target="_blank" rel="noopener">Read the plan</a>.</p>
    </div>`;
  }

  // ---- Home: the landing page (light: the registry only) ----
  function homeCard() {
    const P = A.reg.pillars.filter(p => p.status === 'live'), at = A.reg.atlas;
    const card = p => `<li class="hc"><button type="button" class="lnk" data-p="${p.id}"><b>${esc(p.name)}</b></button><span>${esc(p.question || '')}</span></li>`;
    const sec = (t, note, ps) => ps.length ? `<h3>${t}</h3><p class="note">${note}</p><ul class="hcards">${ps.map(card).join('')}</ul>` : '';
    return `<div class="inner home">
      <div class="kicker"><span class="chip">${esc(at.version)}</span> <span class="chip">Built ${esc(at.built)}</span></div>
      <h2>Metro Economic Atlas</h2>
      <p class="lead">What each US metro economy does, how strong it is at it, and how its residents are doing, from counties up to metro areas and down to neighbourhood-sized community areas.</p>
      <div class="hstart">
        <button type="button" class="hbig" data-p="metro"><b>Explore one metro area</b><span>The Metro Viewer: 113 metro areas of 500k+, drilled down to sub-metros, districts, sub-districts and community areas, with every pillar and 82 indicators.</span></button>
        <button type="button" class="hbig" data-p="composite"><b>Compare metros across all pillars</b><span>The Composite: your weighting of the scored pillars, with metro profiles (command centres, research hubs, resorts and more).</span></button>
      </div>
      ${sec('Pillars', 'Each shares 1,000 points across the 3,144 counties: what a place does for the national economy, and how much of it.', P.filter(p => !p.role && !p.kind))}
      ${sec('Context', 'Described, never scored: the size of each economy, its housing, who lives there and how they get to work, what local governments raise and spend, the hazards and climate it faces, its air, water, land and nature, and how it votes and worships.', P.filter(ctxOf))}
      ${sec('Outcomes', 'How residents are doing, in three views (prosperity, opportunity, health and resilience): rates and medians, not points.', P.filter(p => p.kind === 'outcomes'))}
      ${sec('Tools', 'Views built from the pillars and the flows between places.', P.filter(p => p.role === 'view' && p.id !== 'metro'))}
      <h3>How to read the numbers</h3>
      <dl class="facts">
        <dt>Points</dt><dd>Every pillar shares 1,000 points nationally, so a metro's points are its share of the US total (10 points = 1%). Points add up: a metro's points are the sum of its counties' or atlas units'.</dd>
        <dt>Intensity</dt><dd>Share of points ÷ share of residents (or of jobs, where the pillar says so). 1.0 is the national rate; 2.0 means twice the points its size would give.</dd>
        <dt>Size-adjusted</dt><dd>Points against what areas of the same population usually have (1× = as expected). Used as the headline where a pillar mostly follows population.</dd>
        <dt>Geography</dt><dd>OMB areas (counties, metro and micro areas, divisions, combined areas) and the atlas geography: metro areas of 500k+, sub-metros, districts, atlas units (large counties cut into pieces), subareas inside them, and community areas (official neighbourhoods or like tracts grouped, mostly 12,000–50,000 residents) inside those.</dd>
        <dt>Estimated values</dt><dd>Some county-only sources (BEA, QCEW) are shared to pieces, sub-districts and community areas by allocation keys; they are marked estimated or keyed, and keyed values are not ranked.</dd>
      </dl>
      <p class="note">Race and ethnicity never enter pillar points, scores or groupings; typologies may use them. The Metro Viewer shows them and, unless you switch it off, compares them like its other indicators. <button type="button" class="lnk" data-p="about">About the atlas, sources and method changes</button></p>
    </div>`;
  }

  // ---- About: for readers first; the method log, rollup check and files folded below ----
  async function aboutCard() {
    const r = A.reg, at = r.atlas, host = $('#view');
    const files = Object.entries(r.files).map(([k, v]) => `<tr><td><code>${esc(k)}</code></td><td class="num">${fmtKB(v)}</td></tr>`).join('');
    const dec = at.decisions.map(d => `<li>${esc(d)}</li>`).join('');
    const later = r.later.map(l => `<li><b>${esc(l.name)}</b> (phase ${l.phase}): ${esc(l.sources)}</li>`).join('');
    const live = r.pillars.filter(p => p.status === 'live' && (p.components || []).length);
    const srcs = live.map(p => { const u = [...new Set(p.components.map(c => c.source).filter(Boolean))]; return `<tr><td><button type="button" class="lnk" data-p="${p.id}">${esc(p.name)}</button></td><td>${esc(u.join('; '))}</td></tr>`; }).join('');
    host.innerHTML = `<div class="inner">
      <div class="kicker"><span class="chip">${esc(at.version)}</span> <span class="chip">Built ${esc(at.built)}</span></div>
      <h2>About the atlas</h2>
      <p class="lead">The Metro Economic Atlas measures what US metro economies do (the pillars), the setting they work in (context layers) and how their residents fare (outcomes), on one shared geography. ${liveText(true)}.</p>
      <h3>How a pillar is built</h3><p>${esc(at.contract)}</p>
      <p>Every pillar is built on counties and on atlas units at once. Counties that a district line cuts are cut into their district parts (pieces) along tract lines; districts hold sub-districts (whole towns and city parts of about 100,000–150,000), and community areas (official city neighbourhoods where a city publishes them, whole towns, elsewhere tracts grouped by likeness, mostly 10,000–35,000 residents) sit inside them (Context and Outcomes indicators only), so a metro area's figures can be read from its neighbourhoods up. Values measured at the site (airports, hospitals, plants, campuses, headquarters) are placed where they are; county-only figures are shared down by allocation keys and marked estimated.</p>
      <h3>Rules</h3><ul>
        <li>Each data series counts once, in one pillar.</li>
        <li>Context layers and outcomes are described, never turned into points.</li>
        <li>Race and ethnicity never enter pillar points, scores, indices or groupings. Typologies may use them (the owner’s rule, 2026-12-19; none does yet). The Metro Viewer shows the census groups’ shares and, while “Compare by race and ethnicity” is on (the default), ranks, maps and matches similar areas on them like its other indicators; switched off, they are shown on fixed bands with no rank and left out of similar areas.</li>
        <li>The Composite and Regions are views you control, not official rankings.</li></ul>
      <h3>Sources by pillar</h3><table class="spec"><tbody>${srcs}</tbody></table>
      <details class="more"><summary>Method decisions and changes (${at.decisions.length})</summary><p class="note">In the order adopted; a later decision can supersede an earlier one, as marked.</p><ul>${dec}</ul></details>
      ${later ? `<details class="more"><summary>Later pillars</summary><ul>${later}</ul></details>` : ''}
      <details class="more" id="rolldet"><summary>Rollup check: Corporate Power's county file against its company ledger</summary><div id="rollcheck"><p class="note">Running…</p></div></details>
      <details class="more"><summary>Files</summary><table class="spec narrow"><tbody>${files}</tbody></table></details>
      <p class="note">County crosswalk: OMB July 2023 delineation (List 1). <a href="${esc(at.plan)}" target="_blank" rel="noopener">Read the plan</a>.</p>
    </div>`;
    const det = document.getElementById('rolldet');
    det.addEventListener('toggle', async () => { if (det.open && !det.dataset.done) { det.dataset.done = '1'; document.getElementById('rollcheck').innerHTML = await rollCheck(); } });
  }
  async function rollCheck() {
    try {
      const cpi = A.reg.pillars.find(p => p.id === 'cpi').files;
      const [cty, xw, par, core] = await Promise.all([getJSON(cpi.counties), getJSON('data/geo/crosswalk.json'), getJSON(cpi.parity), A.data.cpi ? Promise.resolve(A.data.cpi) : getJSON(cpi.core)]);
      const D = core;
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
      return `<p>The browser adds up the county values with the 2023 crosswalk and compares them with the Command points the ledger map computes.</p>
        <table class="spec"><thead><tr><th>Level</th><th class="num">Areas</th><th class="num">Within rounding (0.01)</th><th class="num">Largest gap</th><th>Areas off by more than 0.01</th></tr></thead><tbody>${lines}</tbody></table>
        <p class="note">Every gap traces to a CPI coding issue, kept as coded so the atlas matches the map: ${esc(iss.retired_cbsa_codes.note)} ${esc(iss.missing_division.note)} Also: ${esc(iss.reused_cbsa_codes.rows.join('; '))}. ${esc(iss.orlando_coordinates.note)}</p>`;
    } catch (e) { return `<p class="note">Rollup check could not run: ${esc(e.message)}</p>`; }
  }

  const SUBS = {
    home: 'Economic indices of US metro areas: what each metro economy does, how strong it is at it, and how its residents are doing.',
    cpi: 'Corporate Power: where America\u2019s largest companies are run from, and where they operate. <b>1,000</b> points from <b>3,071</b> companies (\u221arevenue), placed at headquarters, divisions and major sites, summed to counties, metros and the atlas geography. The company ledger, with sectors and control flows, is one link away.',
    about: 'About the atlas: how pillars are built, the rules they follow, their sources and the record of method changes.',
    metro: 'Metro Viewer: one metro area at a time, from the metro to its sub-metros, districts, sub-districts and community areas, with <b>82</b> Context and Outcomes indicators (adult health, income inequality, presidential votes and religion among them), settlement types, the most similar areas anywhere in the atlas, and every pillar\u2019s points. <b>113</b> metro areas of 500k+, <b>658</b> districts, <b>2,202</b> sub-districts (whole towns and city parts, geography release 3.22) and <b>13,681</b> neighbourhood-sized community areas.',
    base: 'Economic Base: the size of each economy (GDP, income, population, jobs). A context layer for every other pillar; shown, not ranked.',
    labor: 'Talent: where the skills are (degree holders and skilled occupations) and how fast young firms hire. Its headline is size-adjusted, since talent follows population closely. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    tech: 'Technology & Information: where software, data and telecommunications are made and run, and where computing and electronics are invented: tech jobs, their pay and technology patents. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    composite: 'Composite: your weighting of the scored pillars (equal by default), with metro profiles and cross-pillar contrasts. A view, not an official ranking.',
    research: 'Universities & Research: where research is done and higher education is a large employer: university R&D, nonprofit research institutes and colleges. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    health: 'Health Care: regional care centres, where patients come from elsewhere, and where drugs and devices are made. Its headline is size-adjusted. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    housing: 'Housing: what housing costs and how much is being built: prices, rents, rent burden, tenure, vacancy, permits and mortgage lending. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked.',
    mobility: 'Mobility & Land Use: how people get to work and how long it takes, households without a car, transit use, density and settlement, and commuting flows. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked.',
    fiscal: 'Public Finance: what local governments raise and from whom (property, sales and income taxes, charges, state and federal aid), what they spend it on and what they owe, from the 2022 Census of Governments. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked.',
    people: 'People & Migration: who lives where and how fast places are growing: births, deaths and migration, age and origin, migration flows, and settlement and USDA county types. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked.',
    climate: 'Climate & Hazards: natural hazard risk and expected losses, disasters, floodplains and flood insurance, climate normals and recent warming. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked.',
    politics: 'Politics: presidential votes 2016, 2020 and 2024 from precinct results, margins, swings, third-party votes and turnout. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked, never in points.',
    religion: 'Religion: religious adherents and congregations by tradition (U.S. Religion Census 2020; county rates). A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked, never in points.',
    global: 'Global connections: international air passengers at airports (BTS T-100 2025) and international students at colleges (IPEDS 2023–24), placed at their points. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked, never in points.',
    environment: 'Environment & Nature: air quality and fine particles, large-facility emissions and the power mix, toxic releases, Superfund sites and drinking-water violations, protected land, land cover and tree canopy. A context layer across <b>3,144</b> counties and the atlas geography; described, not ranked.',
    indices: 'Prosperity: how residents are doing for money (real income, poverty and child poverty, inequality, transfers, pay against rent) across <b>3,144</b> counties and the atlas geography. An outcomes view: rates and medians, described, not ranked.',
    opportunity: 'Opportunity: whether residents can work, learn and get ahead (prime-age employment, unemployment, degrees, upward mobility, talent attraction) across <b>3,144</b> counties and the atlas geography. An outcomes view: rates and medians, described, not ranked.',
    wellbeing: 'Health & Resilience: life expectancy, health insurance, adult health (CDC PLACES) and the resilience, growth-pattern and concentration-risk indices across <b>3,144</b> counties and the atlas geography. An outcomes view, described, not ranked.',
    finance: 'Finance & Capital: where money is managed, banked and insured. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    public: 'Government & Defense: federal, military and state government weight, federal contracts and labs. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    industrial: 'Manufacturing: where goods are made, by manufacturing jobs and output (pharmaceuticals and medical devices are Health Care\u2019s). <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    energy: 'Energy & Resources: where food, fuel, minerals and power are produced: farming, mining and oil and gas, power generation, refining and the clean-energy build-out. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    professional: 'Professional Services: where services are sold to firms elsewhere (law, accounting, engineering, design, consulting, research and advertising), by professional jobs above the level the population predicts and their pay. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    tourism: 'Tourism, Culture & Recreation: how much of a place\u2019s economy is paid for by visitors, plus the film, media and arts it produces. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
    regions: 'Regions: build regions from how places are tied together by commuting, migration, patient travel and other flows. Set anchors, split and merge regions, weight the flows. A tool, not a ranking.',
    infrastructure: 'Infrastructure & Logistics: the capacity and use of the networks that move people and goods (airports, ports, freight, logistics and transit) and the broadband that carries data. Power is counted once, in Energy & Resources. <b>1,000</b> points across <b>3,144</b> counties, summed to metros, divisions and CSAs, and to the atlas geography (metro areas, sub-metros, districts, atlas units).',
  };
  const liveMap = p => p && p.status === 'live';
  const LEDGER = /^(cpi-ledger|cpi-metro-\d|cpi-company-|company-)/;   // the company ledger map's own links
  function go(id, push, hash) {
    if (!pillarIds().includes(id) && !['about', 'home', 'cpimap'].includes(id)) id = 'home';
    A.view = id; mark(id); closeMenu();
    const p = A.reg.pillars.find(x => x.id === id);
    document.body.dataset.view = id === 'cpimap' ? 'map' : id === 'metro' ? 'metro' : liveMap(p) ? 'pillar' : 'card';
    const sub = document.querySelector('header.top .sub');
    if (sub) { if (!A.cpiSub) A.cpiSub = sub.innerHTML; sub.innerHTML = id === 'cpimap' ? A.cpiSub : SUBS[id] || esc('Economic indices of US metro areas: each point pillar shares 1,000 points across the same 3,144 counties (2023 boundaries) and the atlas geography. ' + liveText(false) + '.'); }
    landmark(id, p, push);
    if (id === 'cpimap') {
      if (push && !LEDGER.test(location.hash.slice(1))) A.setHash('cpi-ledger');
      bootLedger(); return;
    }
    if (id === 'metro') { window.MetroView.show(push ? id : (hash || id), push); return; }
    if (liveMap(p)) { window.PillarView.show(id, push ? id : (hash || id), push); return; }
    const want = id === 'home' ? '' : id;
    if (push) A.setHash(want);
    const host = $('#view'); host.scrollTop = 0;
    if (id === 'about') aboutCard(); else host.innerHTML = id === 'home' ? homeCard() : specCard(p);
    host.querySelectorAll('[data-p]').forEach(b => b.onclick = () => go(b.dataset.p, true));
  }
  A.go = go;
  // (review 2026-12-01) the shown view is the page's main landmark; the title names it; a view opened from the bar or a
  // card takes the focus, and a short status line (not the whole page) is announced
  function landmark(id, p, push) {
    const el = id === 'cpimap' ? document.querySelector('body > .app') : id === 'metro' ? document.getElementById('plv') : p && liveMap(p) ? document.getElementById('pv') : $('#view');
    const name = id === 'home' ? 'Home' : id === 'about' ? 'About' : id === 'cpimap' ? 'Corporate Power company ledger' : p ? p.name : id;
    document.title = (id === 'home' ? '' : name + ' · ') + 'Metro Economic Atlas';
    const st = document.getElementById('srstatus'); if (st) st.textContent = name;
    const set = e => { document.querySelectorAll('[role="main"]').forEach(x => { if (x !== e) { x.removeAttribute('role'); x.removeAttribute('tabindex'); } }); if (e) { e.setAttribute('role', 'main'); e.setAttribute('tabindex', '-1'); } return e; };
    const now = set(el);
    if (!now) setTimeout(() => { const e2 = set(id === 'metro' ? document.getElementById('plv') : document.getElementById('pv')); if (e2 && push) e2.focus({ preventScroll: true }); }, 0);
    else if (push) setTimeout(() => now.focus({ preventScroll: true }), 0);
  }
  document.addEventListener('click', e => { if (e.target && e.target.id === 'skip') { const m = document.querySelector('[role="main"]'); if (m) m.focus(); } });

  function route() {
    let h = location.hash.slice(1); if (/^places(-|$)/.test(h)) h = h.replace(/^places/, 'metro');   // the view was called Places
    if (LEDGER.test(h)) return go('cpimap', false, h);
    // a retired pillar's links open its successor (Innovation & Venture -> Technology & Information, 2026-12-05); a measure the
    // successor does not have falls back to its default
    { const id0 = h.split(/[-!]/)[0], rp = A.reg.pillars.find(p => p.id === id0 && p.status === 'retired' && p.successor);
      if (rp) { h = rp.successor + h.slice(id0.length); try { history.replaceState(null, '', '#' + h); } catch (e) { } } }
    // commuting moved from Talent to Mobility & Land Use (2026-12-05)
    if (/^climate[^!]*!(.*&)?m=(aqi|usg|pm25|ghgpc|renw|cfree)(&|$)/.test(h)) { h = 'environment' + h.slice(7); try { history.replaceState(null, '', '#' + h); } catch (e) { } }   // split 2026-12-07
    if (/^politics[^!]*!(.*&)?m=(adh|evan|cath|mprt|bprt|lds|jew|mus|cngpc)(&|$)/.test(h)) { h = 'religion' + h.slice(8); try { history.replaceState(null, '', '#' + h); } catch (e) { } }   // split 2026-12-12
    if (/^labor[^!]*!(.*&)?m=(jfr|rwh|frc|creg)(&|$)/.test(h)) { h = 'mobility' + h.slice(5); try { history.replaceState(null, '', '#' + h); } catch (e) { } }
    // Housing & Demographics split (2026-12-05): its links keep opening Housing, except those showing a People & Migration measure;
    // Outcomes links showing a settlement or USDA type open People & Migration
    if (/^housing[^!]*!(.*&)?m=(pch|pch1|dmig|imig|nat|pop25|medage|u18|a2544|a65|fbs|creg|typ)(&|$)/.test(h)) { h = 'people' + h.slice(7); try { history.replaceState(null, '', '#' + h); } catch (e) { } }
    if (/^indices[^!]*!(.*&)?m=(settle|ers|rucc|e_pov|e_loss|e_lowemp|e_retire)(&|$)/.test(h)) { h = 'people' + h.slice(7); try { history.replaceState(null, '', '#' + h); } catch (e) { } }
    // Outcomes split (2026-12-05): Outcomes & Opportunity links keep opening Prosperity (ID indices), except those showing an
    // Opportunity or a Health & Resilience measure
    if (/^indices[^!]*!(.*&)?m=(pemp|lfp|unemp|bach|mob|talent|nm)(&|$)/.test(h)) { h = 'opportunity' + h.slice(7); try { history.replaceState(null, '', '#' + h); } catch (e) { } }
    if (/^indices[^!]*!(.*&)?m=(le|unins|obes|diab|smok|mhlth|dep|ghlth|resil|gq|conc)(&|$)/.test(h)) { h = 'wellbeing' + h.slice(7); try { history.replaceState(null, '', '#' + h); } catch (e) { } }
    // Industrial & Energy split (2026-12-05): its links keep opening Manufacturing, except those showing an energy measure
    if (/^industrial[^!]*!(.*&)?m=(p_ag|p_ext|p_gen|p_ref|p_clean|cmw|cbs|creg)(&|$)/.test(h)) { h = 'energy' + h.slice(10); try { history.replaceState(null, '', '#' + h); } catch (e) { } }
    const id = h.split(/[-!]/)[0];
    go(!h ? 'home' : (pillarIds().includes(id) || h === 'about') ? id : 'home', false, h);
  }

  // Corporate Power's company ledger map: its code and data (2.3 MB of company sites) load only when it is opened
  let ledger = null;
  function bootLedger() {
    if (ledger) return ledger;
    const l = document.getElementById('loading'); if (l) l.textContent = 'Loading the Corporate Power company ledger…';
    const cpi = A.reg.pillars.find(p => p.id === 'cpi').files;
    ledger = Promise.all([getJSON(cpi.core), getJSON(cpi.regions), getJSON('data/geo/areas.json')]).then(([core, regions, geo]) => {
      core.regions = regions; A.data.cpi = core;
      const ld = document.getElementById('loading'); if (ld) ld.remove();
      window.CPIMap(core, geo);
    }).catch(e => { const ld = document.getElementById('loading'); if (ld) ld.textContent = 'The company ledger could not be loaded: ' + e.message; ledger = null; });
    return ledger;
  }

  async function boot() {
    try {
      A.reg = await getJSON('data/registry.json');
      renderBar(); route();
      window.addEventListener('hashchange', route);
      // phones (UX review 2026-12-19, H3): toolbars fold behind "Map options" keeping their first control, and the
      // header description shows two lines until tapped
      const fold = () => document.querySelectorAll('.toolbar').forEach(tb => {
        if (tb.classList.contains('tb-fold') || tb.children.length < 3) return;
        tb.classList.add('tb-fold');
        const b = document.createElement('button'); b.type = 'button'; b.className = 'pvbtn tb-more'; b.setAttribute('aria-expanded', 'false'); b.textContent = 'Map options ▾';
        b.addEventListener('click', () => { const o = tb.classList.toggle('open'); b.setAttribute('aria-expanded', String(o)); b.textContent = o ? 'Fewer options ▴' : 'Map options ▾'; });
        tb.children[0].after(b);
      });
      fold(); new MutationObserver(fold).observe(document.body, { childList: true, subtree: true });
      const sub = document.querySelector('header.top .sub');
      if (sub) sub.addEventListener('click', () => sub.classList.toggle('open'));
    } catch (e) {
      $('#view').innerHTML = '<div class="inner"><p class="note">The atlas registry could not be loaded: ' + esc(e.message) + '</p></div>';
    }
  }
  boot();
})();
