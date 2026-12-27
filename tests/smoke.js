// Browser smoke tests over an assembled atlas (make app OUT=DIR; make test OUT=DIR).
// Opens each route in headless Chromium with the tree served at http://localhost:8765/ (d3 and topojson from
// tests/vendor, so no network is needed) and fails on a page error, a missing file, "NaN" or "undefined" on the page,
// the wrong view, or a link that should redirect and does not. Old links are the atlas's promise ("links keep
// working"), so every retired or split view's link is here.
// usage: node tests/smoke.js DIR [--only substring] ; env W=390 for the phone width
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(process.argv[2] || ''), ONLY = process.argv.includes('--only') ? process.argv[process.argv.indexOf('--only') + 1] : null;
if (!process.argv[2] || !fs.existsSync(path.join(ROOT, 'index.html'))) { console.error('usage: node tests/smoke.js DIR'); process.exit(2); }
const V = path.join(__dirname, 'vendor');
// [hash to open, view expected in body[data-view], regex the final hash must match (redirects), text the page must show]
const ROUTES = [
  ['', 'card', /^$/, /Metro Economic Atlas/],
  ['about', 'card', /^about/, /Files|Sources/],
  ['labor', 'pillar', /^labor/, /Talent/],
  ['labor-county-17031', 'pillar', /^labor-county-17031/, /Cook/],
  ['tech-cbsa-41940', 'pillar', /^tech-cbsa-41940/, /San Jose/],
  ['professional-unit-06037-52', 'pillar', /^professional-unit-06037-52/, /Downtown/],
  ['health-district', 'pillar', /^health-district/, /Health Care/],
  ['energy-csa', 'pillar', /^energy-csa/, /Energy/],
  ['wellbeing-county-48479!m=hpsa', 'pillar', /^wellbeing-county-48479/, /primary-care shortage area/],
  ['wellbeing-district!m=svi1', 'pillar', /^wellbeing-district/, /Social vulnerability/],
  ['tech-county-48453!m=mjg', 'pillar', /^tech-county-48453/, /Momentum 2019/i],
  ['health-district!m=mpg', 'pillar', /^health-district/, /Pay growth per job/],
  ['finance-county-06037!m=sbapc', 'pillar', /^finance-county-06037/, /SBA loans, FY2024/],
  ['finance-district!m=sbak', 'pillar', /^finance-district/, /SBA loans per 10,000 residents/],
  ['energy-county-48065!m=plmw', 'pillar', /^energy-county-48065/, /Power pipeline/i],
  ['energy-unit-51810!m=plcl', 'pillar', /^energy-unit-51810/, /Wind\s+2\.6 GW/],
  ['cpi', 'pillar', /^cpi/, /Corporate Power/],
  ['cpi-metros-35620', 'pillar', /^cpi-metros-35620/, /New York/],
  ['cpi-metro-35620', 'map', /^cpi-metro-35620/, /ledger|Corporate Power/i],   // the company ledger's old link
  ['housing-cbsa-12420', 'pillar', /^housing-cbsa-12420/, /Austin/],
  ['people-county-04013', 'pillar', /^people-county-04013/, /Maricopa/],
  ['mobility-cbsa-35620', 'pillar', /^mobility-cbsa-35620/, /Getting to work/i],
  ['fiscal-cbsa-35620', 'pillar', /^fiscal-cbsa-35620/, /Spending by function/i],
  ['climate', 'pillar', /^climate/, /Climate & Hazards/],
  ['environment-cbsa-31080', 'pillar', /^environment-cbsa-31080/, /Large-facility emissions/],
  ['environment-unit-06037-03!m=tcc', 'pillar', /^environment-unit-06037-03/, /Tree canopy/],
  ['environment-county-49035!m=hbv', 'pillar', /^environment-county-49035/, /health-based violation/],
  ['politics-cbsa-12420', 'pillar', /^politics-cbsa-12420/, /Presidential vote/i],
  ['politics-unit-48201-27!m=sw20', 'pillar', /^politics-unit-48201-27/, /Swing/],
  ['religion-county-49049!m=lds', 'pillar', /^religion-county-49049/, /Latter-day Saints/],
  ['religion-unit-06037-52', 'pillar', /^religion-unit-06037-52/, /Congregations/],
  ['religion', 'pillar', /^religion/, /Traditions/i],
  ['global', 'pillar', /^global/, /Outbound · inbound/],
  ['global-county-36081!m=ipaxpc', 'pillar', /^global-county-36081/, /2 airports · [0-9.]+ per resident/],
  ['global-cbsa-14460!m=istus', 'pillar', /^global-cbsa-14460/, /% of [0-9,]+ students/],
  ['indices-cbsa-35620', 'pillar', /^indices-cbsa-35620/, /Real median household income/],
  ['opportunity-cbsa-35620', 'pillar', /^opportunity-cbsa-35620/, /Prime-age/],
  ['opportunity-county!m=idle', 'pillar', /^opportunity-county!m=idle/, /Teens not in school or work/],
  ['opportunity-county!m=ec', 'pillar', /^opportunity-county!m=ec/, /Economic connectedness/],
  ['wellbeing-county!m=ypll', 'pillar', /^wellbeing-county!m=ypll/, /Premature death/],
  ['wellbeing-county!m=lfa', 'pillar', /^wellbeing-county!m=lfa/, /Low food access/],
  ['professional-county!m=p_firm', 'pillar', /^professional-county!m=p_firm/, /Larger professional firms/],
  ['health-county!m=p_beds', 'pillar', /^health-county!m=p_beds/, /Hospital beds/],
  ['indices-county!m=oburd', 'pillar', /^indices-county!m=oburd/, /Cost-burdened homeowners/],
  ['wellbeing-unit-48201-27', 'pillar', /^wellbeing-unit-48201-27/, /Life expectancy/],
  ['composite', 'pillar', /^composite/, /Composite/],
  ['regions', 'pillar', /^regions/, /Regions/],
  ['metro-35620', 'metro', /^metro-35620/, /New York/],
  ['metro-41620!s=i%3Apres_margin_2024&ps=politics', 'metro', /^metro-41620/, /Politics and religion/],
  ['metro-12420-community', 'metro', /^metro-12420-community/, /Austin/],
  // Lists with the make-up typologies added 2026-12-27 (the 2024 vote, race and ethnicity, income), opened from a link
  ['metro-12420!ls=dists_here.vote7.pop', 'metro', /ls=dists_here\.vote7/, /2024 presidential vote/],
  ['metro-35620!ls=metros.race.i0', 'metro', /ls=metros\.race/, /Race and ethnicity/],
  ['metro-41860!ls=subs.inc6.i5', 'metro', /ls=subs\.inc6/, /median household income/],
  ['metro-31540-district', 'metro', /^metro-31540-district/, /Business centres\s+\d+[\s\S]*Eds & meds/],   // typologies release A: centres typed by function
  ['metro-31540-district!d=water:centres:districts', 'metro', /^metro-31540-district!d=water:centres:districts/, /Employment districts\s+\d+[\s\S]*Business park/],   // employment districts, kept in the link
  ['metro-33340-community!s=g:hood', 'metro', /^metro-33340-community/, /Neighbourhood type[\s\S]*Postwar suburb/],   // typologies release B
  ['metro-31540-subarea!s=g:jh', 'metro', /^metro-31540-subarea/, /Jobs-housing role[\s\S]*(Bedroom|Residential)/],
  ['metro-31540-district!s=g:jhself', 'metro', /^metro-31540-district/, /Work inside the area[\s\S]*(High|Moderate|Low|Very low)\s+\d/],
  ['metro-31540-community!s=g:mom', 'metro', /^metro-31540-community/, /job momentum 2019–24[\s\S]*Steep decline/i],
  ['metro-12060-community!s=g:settle', 'metro', /^metro-12060-community/, /Settlement type[\s\S]*Satellite town[\s\S]*Compact single-family|Settlement type[\s\S]*Compact single-family[\s\S]*Satellite town/],
  ['base-cbsa!m=mg', 'pillar', /^base/, /Job momentum 2019–25[\s\S]*Surging/],
  ['metro-33340-community!s=g:hood&c=2', 'metro', /^metro-33340-community!s=g%3Ahood&c=2/, /showing Postwar suburb only/],   // click to filter a type (kept in the link)
  ['metro-31540-district!d=water:centres:districts&et=Business%20park', 'metro', /&et=Business%20park/, /Employment districts[\s\S]*Business park/],
  ['metro-12420-district!k=d.12420-D17~m.18140', 'metro', /k=d\.12420-D17~m\.18140/, /Comparison[\s\S]*Georgetown, Cedar Park & Leander[\s\S]*Columbus/i],   // comparison kept in the link
  ['metro-18140-district', 'metro', /^metro-18140-district/, /Business centres and employment districts[\s\S]*gained jobs 2019–24/],   // centres list with job change
  ['metro-C408', 'metro', /^metro-C408-metro/, /Member areas[\s\S]*Trenton-Princeton[\s\S]*Mercer County/],   // CSA level (2026-12-27): members, outer areas as units
  ['metro-C176-unit-unit-17091', 'metro', /^metro-C176-unit-unit-17091/, /Chicago-Naperville[\s\S]*Kankakee County/],   // an outer member area of a CSA
  ['metro-16980', 'metro', /^metro-16980/, /Part of the Chicago-Naperville combined statistical area/],
  ['base-county-48113!m=mg', 'pillar', /^base-county-48113/, /Job momentum 2019–25\s*(Surging|Strong growth|Growth|In step|Lagging|Declining|Steep decline)/],
  // old links: retired and split views
  ['innovation-cbsa', 'pillar', /^tech/, /Technology/],
  ['labor-cbsa!m=jfr', 'pillar', /^mobility/, /Mobility/],
  ['housing-cbsa!m=pch', 'pillar', /^people/, /People/],
  ['indices-cbsa!m=settle', 'pillar', /^people/, /People/],
  ['indices-cbsa!m=pemp', 'pillar', /^opportunity/, /Opportunity/],
  ['indices-cbsa!m=le', 'pillar', /^wellbeing/, /Health & Resilience/],
  ['industrial-cbsa!m=p_ag', 'pillar', /^energy/, /Energy/],
  ['climate-cbsa!m=pm25', 'pillar', /^environment/, /Environment & Nature/],
  ['politics-county-49049!m=lds', 'pillar', /^religion-county-49049/, /Latter-day Saints/],   // split 2026-12-12
];

(async () => {
  const W = +(process.env.W || 1440), phone = W < 600;
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: W, height: phone ? 844 : 900 }, deviceScaleFactor: 1, isMobile: phone, hasTouch: phone });
  let errs = [];
  p.on('pageerror', e => errs.push('page error: ' + e.message));
  await p.route('https://cdnjs.cloudflare.com/**', r => r.fulfill({ status: 200, body: fs.readFileSync(path.join(V, 'd3.min.js')), contentType: 'application/javascript' }));
  await p.route('https://cdn.jsdelivr.net/**', r => r.fulfill({ status: 200, body: fs.readFileSync(path.join(V, 'topojson-client.min.js')), contentType: 'application/javascript' }));
  await p.route('https://fonts.googleapis.com/**', r => r.fulfill({ status: 200, body: '', contentType: 'text/css' }));
  await p.route('https://fonts.gstatic.com/**', r => r.fulfill({ status: 200, body: '' }));
  await p.route('http://localhost:8765/**', r => {
    const rel = decodeURIComponent(new URL(r.request().url()).pathname), f = path.join(ROOT, rel);
    if (!f.startsWith(ROOT) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { errs.push('missing file ' + rel); return r.fulfill({ status: 404, body: 'missing' }); }
    r.fulfill({ status: 200, body: fs.readFileSync(f), contentType: f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'application/javascript' : 'application/json' });
  });
  let bad = 0, n = 0;
  for (const [h, view, hre, text] of ROUTES) {
    if (ONLY && !h.includes(ONLY)) continue;
    n++; errs = [];
    await p.goto('about:blank');
    await p.goto('http://localhost:8765/index.html' + (h ? '#' + h : ''));
    await p.waitForFunction(() => { const l = document.querySelector('#pvloading'); return document.body.dataset.view && (!l || getComputedStyle(l).display === 'none'); }, null, { timeout: 30000 }).catch(() => errs.push('still loading after 30 s'));
    await p.waitForTimeout(1500);
    const r = await p.evaluate(() => ({ view: document.body.dataset.view || '', hash: location.hash.slice(1), text: document.body.innerText, sw: document.documentElement.scrollWidth }));
    const why = [...errs];
    if (r.view !== view) why.push(`view ${r.view}, expected ${view}`);
    if (!hre.test(r.hash)) why.push(`hash #${r.hash}, expected ${hre}`);
    if (!text.test(r.text)) why.push(`text ${text} not shown`);
    const nan = r.text.match(/.{0,40}\b(NaN|undefined)\b.{0,20}/);
    if (nan) why.push(`shows "${nan[0].replace(/\s+/g, ' ')}"`);
    if (r.sw > W + 1) why.push(`page scrolls sideways (${r.sw} px at ${W})`);
    console.log((why.length ? 'FAIL ' : 'ok   ') + '#' + h + (why.length ? '  ' + why.join('; ') : ''));
    if (why.length) bad++;
  }
  await b.close();
  console.log(`\n${n - bad} of ${n} routes passed at ${W} px`);
  process.exit(bad ? 1 : 0);
})();
