// Metro Economic Atlas: map view for every pillar except Corporate Power (point pillars, context and outcomes layers; names in data/registry.json), the user-weighted Composite and Regions.
// Every value is summed from county rows with the 2023 crosswalk, so counties, CBSAs, divisions and CSAs always add up.
// Atlas levels (atlas units, districts, subregions, metro areas; js/atlas-geo.js): the county rows are swapped for unit rows
// (each pillar's own unit file, registry files.units; keyed county values only for a pillar without one), and the county shapes for unit shapes.
window.PillarView = (() => {
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const getJSON = p => fetch(p).then(r => { if (!r.ok) throw new Error(p + ': ' + r.status); return r.json(); }).then(j => window.AtlasGeo ? window.AtlasGeo.padFlows(j) : j);
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const dark = () => d3.hsl(css('--page') || '#fff').l < 0.5;
  const BLUE = ['#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#184f95', '#0d366b'];
  const BLUE_D = ['#0d366b', '#184f95', '#1c5cab', '#2a78d6', '#3987e5', '#6da7ec', '#b7d3f6'];
  const vote0 = v => v > 0.0005 ? 'D+' + Math.round(100 * v) : v < -0.0005 ? 'R+' + Math.round(-100 * v) : 'even', vote1 = v => Math.abs(v) < 0.0005 ? '0' : (v > 0 ? 'D+' : 'R+') + (Math.abs(100 * v)).toFixed(1);
  const f0 = d3.format(',.0f'), f1 = d3.format(',.1f'), f2 = d3.format(',.2f'), pc = d3.format('.0%'), pc1 = d3.format('.1%');
  const money = v => v >= 1e12 ? '$' + f2(v / 1e12) + ' trillion' : v >= 1e9 ? '$' + f1(v / 1e9) + ' billion' : v >= 1e6 ? '$' + f1(v / 1e6) + ' million' : '$' + f0(v);
  const big = v => v >= 1e6 ? f2(v / 1e6) + ' million' : f0(v);
  const pcs = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(100 * v).toFixed(1) + '%';
  // colours checked pairwise under deuteranopia and protanopia (CIEDE2000 of 9 or more, with the no-value grey; review 2026-12-05)
  const GQ = [['Balanced growth', '#1c5cab', '#6da7ec'], ['Job-led growth', '#009e73', '#2fb38a'], ['Bedroom growth', '#ddcc77', '#e8d36a'], ['Overheating prices', '#d55e00', '#f07a45'], ['Steady or slow', '#8a979b', '#b9c1c4'], ['Declining', '#882255', '#c2558f']];
  const gqCats = () => GQ.map(([t, l, d]) => ({ t, c: dark() ? d : l }));
  // (typologies release B, 2026-12-18) Economic Base momentum: the ten scored pillars' own industries, QCEW 2019 vs 2025
  // (data/pillars/momentum), graded against the nation as regions/typologies/momentum_types.py and typ_common.grade do
  const MG = [['Surging', '#0b5d3b', '#9af5c4'], ['Strong growth', '#2f9a5e', '#3fae72'], ['Growth', '#9ed3a3', '#9ed3a3'], ['In step', '#b9b4a0', '#8a8676'], ['Lagging', '#f0c060', '#f0c060'], ['Declining', '#e0743a', '#f08a52'], ['Steep decline', '#a3201c', '#e0605a']];
  const mgCats = () => MG.map(([t, l, d]) => ({ t, c: dark() ? d : l }));
  const MGP = ['industrial', 'energy', 'professional', 'tech', 'finance', 'health', 'research', 'tourism', 'infrastructure', 'public'];
  const MGN = { industrial: 'Manufacturing', energy: 'Energy & Resources', professional: 'Professional Services', tech: 'Technology & Information', finance: 'Finance', health: 'Health Care', research: 'Universities & Research', tourism: 'Tourism', infrastructure: 'Infrastructure', public: 'Government & Defense' };
  const mgGrade = (g, ref) => { const G = g - ref; return g < -10 ? 6 : g < 0 ? 5 : G >= 20 ? 0 : G >= 8 ? 1 : G >= 3 ? 2 : G > -3 ? 3 : 4; };
  function mgOf(v, NG) {   // v: {pillar: [j19, j25, f19, f25]} summed over the area; null where too small or mostly filled
    let j19 = 0, j25 = 0, f19 = 0, f25 = 0;
    for (const p of MGP) { const x = v[p]; j19 += x[0]; j25 += x[1]; f19 += x[2]; f25 += x[3]; }
    if (j19 < 2000 || f19 > j19 / 2 || f25 > j25 / 2) return null;
    const g = j25 / j19 - 1, net = j25 - j19, ok = MGP.filter(p => v[p][2] <= v[p][0] / 2 && v[p][3] <= v[p][1] / 2), ps = ok.length ? ok : MGP;
    const ch = p => v[p][1] - v[p][0], k = net > 0 ? ps.reduce((a, p) => ch(p) > ch(a) ? p : a) : ps.reduce((a, p) => ch(p) < ch(a) ? p : a);
    const drv = !net ? '' : Math.abs(ch(k)) >= Math.abs(net) / 2 ? (net > 0 ? 'led by ' : 'losses in ') + MGN[k] : net > 0 ? 'broad gains' : 'broad losses';
    return { i: mgGrade(100 * g, 100 * NG), g, G: g - NG, drv, j19, j25 };
  }
  // settlement type (regions/atlas/tract_sources.py): the type of tract holding the most residents
  const STL = [['Urban', '#440154', '#b98ee6'], ['Dense suburb', '#414487', '#7f93e8'], ['Suburb', '#2a788e', '#4fb6cc'], ['Exurb', '#22a884', '#4fd3a6'], ['Small town', '#7ad151', '#a6e070'], ['Rural', '#e3cf1b', '#fde725']];   // an ordered ramp (viridis), readable with colour-vision deficiencies
  const ST_K = ['urban', 'dense_suburb', 'suburb', 'exurb', 'small_town', 'rural'];
  const stCats = () => STL.map(([t, l, d]) => ({ t, c: dark() ? d : l }));
  // USDA ERS county types (2026-12-01): economic dependence (2025 edition) and the rural-urban continuum (2023)
  const ERS_K = ['farm', 'mine', 'manu', 'gov', 'rec', 'nonsp'];
  const ERSL = [['Farming', '#999933', '#aaaa00'], ['Mining', '#882255', '#ee8866'], ['Manufacturing', '#332288', '#77aadd'], ['Government', '#cc6677', '#ffaabb'], ['Recreation', '#117733', '#44bb99'], ['Nonspecialized', '#c9ccc9', '#5b6260'], ['Two or more types', '#aa4499', '#cc88c2']];
  const ersCats = () => ERSL.map(([t, l, d]) => ({ t, c: dark() ? d : l }));
  const RUCL = ['Metro 1M+', 'Metro 250k–1M', 'Metro under 250k', 'Nonmetro 20k+, adjacent to a metro', 'Nonmetro 20k+, not adjacent', 'Nonmetro 5k–20k, adjacent', 'Nonmetro 5k–20k, not adjacent', 'Nonmetro under 5k, adjacent', 'Nonmetro under 5k, not adjacent'];
  const RUCC_C = [['#440154', '#b98ee6'], ['#46327e', '#9d8de8'], ['#365c8d', '#6f9fe0'], ['#277f8e', '#4fb6cc'], ['#1fa187', '#4fd3a6'], ['#4ac16d', '#7ad97f'], ['#a0da39', '#b6e65a'], ['#d4d22a', '#e3e04a'], ['#fde725', '#fde725']];
  const ruccCats = () => RUCL.map((t, i) => ({ t, c: RUCC_C[i][dark() ? 1 : 0] }));
  // Gini index of household income from the 16 B19001 brackets and aggregate income (B19025), as in
  // regions/atlas/build_indicators.py (gini_from): even spread in closed brackets, a Pareto tail in the top one
  const INC_E = [0, 10e3, 15e3, 20e3, 25e3, 30e3, 35e3, 40e3, 45e3, 50e3, 60e3, 75e3, 100e3, 125e3, 150e3, 200e3, null];
  function giniOf(n) {
    const cs = d3.range(16).map(i => n['ib' + String(i).padStart(2, '0')] || 0), tot = d3.sum(cs); if (!(tot > 0)) return null;
    const top = INC_E[15], mean = cs.map((c, i) => INC_E[i + 1] != null ? (INC_E[i] + INC_E[i + 1]) / 2 : null);
    const gw = cs.map((c, i) => INC_E[i + 1] != null ? (INC_E[i + 1] - INC_E[i]) / (3 * (INC_E[i + 1] + INC_E[i])) : null);
    const low = d3.sum(cs.slice(0, 15), (c, i) => c * mean[i]), nt = cs[15], agg = n.inc_agg;
    const m = agg && nt && agg > low + nt * top * 1.1 ? (agg - low) / nt : top * 2.2 / 1.2, al = m / (m - top);
    mean[15] = m; gw[15] = 1 / (2 * al - 1);
    const inc = d3.sum(cs, (c, i) => c * mean[i]); if (!(inc > 0)) return null;
    let area = 0, cp = 0, ci = 0;
    cs.forEach((c, i) => { const p2 = cp + c / tot, i2 = ci + c * mean[i] / inc; area += (p2 - cp) * (ci + i2) / 2; cp = p2; ci = i2; });
    return 1 - 2 * area + d3.sum(cs, (c, i) => (c / tot) * (c * mean[i] / inc) * gw[i]);
  }
  const CTX = new Set(['base', 'housing', 'people', 'mobility', 'fiscal', 'climate', 'environment', 'politics', 'religion', 'global', 'indices', 'opportunity', 'wellbeing']), isCtx = pid => CTX.has(pid);
  const OCV = new Set(['indices', 'opportunity', 'wellbeing']);   // the three outcomes views (Prosperity keeps the ID indices), one data file (2026-12-05)
  const LV = { county: 'Counties', cbsa: 'CBSAs', div: 'Divisions', csa: 'CSAs', unit: 'Atlas units', district: 'Districts', subregion: 'Sub-Metros', metro: 'Metro areas' };
  const OMB = ['county', 'cbsa', 'div', 'csa'], ATLV = ['metro', 'subregion', 'district', 'unit'], ATL = lv => ATLV.includes(lv);
  const NOATL = new Set(['creg', 'freg', 'mega', 'rgx']);   // measures built on county flows or county regions
  const LVL = { county: 'counties', cbsa: 'CBSAs', div: 'divisions and undivided CBSAs', csa: 'CSAs and CBSAs outside them', unit: 'atlas units', district: 'districts', subregion: 'sub-metros', metro: 'metro areas of 500k+' };

  // ---- measures ----
  const LAB_COMP = [['p_ba25', "Bachelor's degree holders", "Adults 25+ with a bachelor's or higher (ACS 2020–24)"],
    ['p_skilled', 'Skilled occupations', 'Employed residents in management, business and financial; computer, engineering and science; and health care practitioner occupations, counted where they live (ACS 2020–24 C24010, tract sums)'], ['p_dyn', 'Dynamism', 'Hires and job gains at firms aged 0–5 (QWI, latest four quarters)'],
    ['p_form', 'Business formation', 'High-propensity business applications 2025: county applications × the state’s high-propensity share (Census BFS; from Innovation & Venture, 2026-12-05)']];
  const INFRA_COMP = [['p_air', 'Air passengers', 'Enplanements CY2025, √ per airport and rescaled (FAA)'], ['p_cargo', 'Air cargo', 'All-cargo landed weight CY2025, √ per airport and rescaled (FAA)'],
    ['p_frt', 'Freight', 'Tons and value originating plus terminating 2024 by FAF zone, shared to counties by wholesale and transportation jobs (FAF5.7.1; modelled)'], ['p_port', 'Ports', 'Tonnage 2024 (USACE, 283 port areas) and container TEUs 2023 (BTS), plus the 101 land ports of entry with truck traffic (inbound trucks Nov 2025–Oct 2026 × 2 TEU, BTS); √ per port complex (ports sharing a harbour or operator, such as San Pedro Bay or the Lower Mississippi, count as one) and rescaled'],
    ['p_log', 'Logistics workforce', 'Jobs in truck transport, transport support, couriers and warehousing (QCEW 2025, NAICS 484, 488, 492, 493)'], ['p_transit', 'Transit', 'Transit trips and passenger miles, report year 2025 (NTD), allocated within urbanized areas by resident transit commuters (modelled); √ per metro or micropolitan system, shared to its counties by their trips'], ['p_bb', 'Broadband', 'Residential units with 1,000/100 Mbps fixed broadband, any technology (FCC BDC June 2026)']];
  const TOUR_COMP = [['p_lodge', 'Lodging', 'Accommodation jobs 2025 (QCEW NAICS 721)'], ['p_exc', 'Visitor-serving excess', 'Arts, recreation and food-service jobs above what the daytime population (residents plus in-commuters) and income predict (QCEW 2025, ACS 2020–24)'],
    ['p_home', 'Second homes', 'Housing units for seasonal, recreational or occasional use (ACS 2020–2024)'], ['p_dest', 'Destinations', 'National park visits (NPS) and resort and theme-park attendance (TEA top 20 lists), 2025, √ per park or resort complex'],
    ['p_out', 'Outdoor economy', 'Outdoor recreation value added 2024, state totals shared by jobs in nature parks and historical sites, golf, skiing, marinas, campgrounds and scenic transport (BEA ORSA, QCEW 2025)'], ['p_cult', 'Culture and sports', 'Museum, zoo, aquarium and garden revenue (IRS Business Master File, latest filings, √ per organization) and major-league seats offered per season (NFL, MLB, NBA, NHL, MLS), half each'], ['p_crea', 'Creative industries', 'Film and sound, broadcasting and streaming content, print publishing and independent artists, NAICS 512, 516, 5131, 7115 (QCEW 2025)']];
  const IND_COMP = [['p_mjobs', 'Manufacturing jobs', 'Private manufacturing jobs, NAICS 31–33, less pharmaceuticals and medical devices (3254, 3391: Health Care) (QCEW 2025)'], ['p_mgdp', 'Manufacturing output', 'Manufacturing GDP 2025 (BEA), less the pharmaceutical and device share of manufacturing jobs and less refining (its state’s petroleum and coal GDP by distillation capacity, keeping other manufacturing at least at the state’s value added per job)'], ['p_inv', 'Invention', 'Utility patents granted 2021–2025 in machinery, materials and other manufactured goods (primary CPC class), fractional by inventor county (USPTO PatentsView)']];
  const EN_COMP = [['p_ag', 'Agriculture', 'Farm cash receipts from crops and livestock 2022 (BEA CAINC45)'],
    ['p_ext', 'Extraction', 'Mining, quarrying and oil and gas GDP 2025: BEA state totals placed where production is, oil and gas extraction and support activities by county oil and gas output value (state agencies; EPA GHGRP where a state’s county figures were not available), other mining by county mining jobs (QCEW NAICS 212)'], ['p_gen', 'Power generation', 'Net generation 2025, in proportion to megawatt-hours (EIA-923)'], ['p_ref', 'Refining', 'Crude distillation capacity, January 1 2026, √ per refinery and rescaled (EIA)'], ['p_clean', 'Clean-energy build-out', 'Wind, solar, battery and geothermal capacity in service since 2021 or under construction, √ per plant and rescaled (EIA-860 2025)'], ['p_inv', 'Invention', 'Utility patents granted 2021–2025 in energy technologies and agriculture (primary CPC class), fractional by inventor county (USPTO PatentsView)']];
  const TECH_COMP = [['p_jobs', 'Tech jobs', 'Software publishing (5132), telecommunications (517), data processing and hosting (518), web search and other information services (519) and computer systems design (5415) jobs (QCEW 2025)'],
    ['p_pay', 'Tech pay', 'Total wages of those jobs (QCEW 2025)'], ['p_inv', 'Invention', 'Utility patents granted 2021–2025 in computing, communication, electronics, semiconductors, storage, optics, displays and health ICT (primary CPC class), fractional by inventor county (USPTO PatentsView)']];
  const PRO_COMP = [['p_reg', 'Regional professional jobs', 'Professional services jobs above the rate per resident expected for the population of the area’s metro (CBSA; a smooth curve through the median county, held flat above 500,000 residents), shared among its counties by their professional jobs: NAICS 54 less computer systems design (5415), biotechnology R&D (541714, Health Care) and the estimated staff of privately run federal labs (Government & Defense) (QCEW 2025)'],
    ['p_pay', 'Regional professional pay', 'Those regional jobs × the area’s average professional pay (QCEW 2025 total wages)'],
    ['p_con', 'Federal professional-service contracts', 'Federal contract obligations FY2025 by place of performance in professional, scientific and technical services (NAICS 54) less computer systems design and biotechnology R&D, and less the contracts of the operators of federal labs (USAspending). Government & Defense leaves these contracts out, so no dollar counts twice.'],
    ['p_firm', 'Larger professional firms', 'Professional establishments with 20 or more employees, same industries (County Business Patterns 2023): firms big enough to serve clients beyond the local market']];
  const PUB_COMP = [['p_fed', 'Federal civilian jobs', 'Federal civilian jobs, excluding the Postal Service (QCEW 2025)'], ['p_mil', 'Military', 'Armed forces members by county of residence (ACS 2020–24)'],
    ['p_state', 'State government', 'State government jobs less state colleges, universities and hospitals (QCEW 2025)'], ['p_con', 'Federal contracts', 'Contract obligations FY2025 by place of performance, less manufacturing (NAICS 31–33), information (51) and professional services (54), which Manufacturing, Technology & Information and Professional Services score, and less the FFRDC operators (USAspending; health-insurance pass-throughs excluded)'],
    ['p_lab', 'Federal labs', 'FFRDC R&D expenditures FY2025, √ per lab and rescaled (NCSES)']];
  const FIN_COMP = [['p_jobs', 'Finance jobs', 'Finance and insurance jobs, NAICS 52 (QCEW 2025)'], ['p_dep', 'Bank and credit union deposits', 'Bank deposits by branch (FDIC Summary of Deposits, June 2025) and credit union shares spread over their offices (NCUA, June 2026); each office capped at $2B'],
    ['p_aum', 'Investment adviser assets', 'Regulatory assets under management by main office, √ per adviser (SEC Form ADV)'], ['p_cap', 'Risk capital', 'Form D amount sold 2021–2025 (operating companies, √ per issuer) and SBIR/STTR awards 2019–2023, half each (from Innovation & Venture, 2026-12-05)']];
  const HLTH_COMP = [['p_reg', 'Regional health jobs', 'Health care jobs (621 private, 622 all) above the rate per resident expected for the population of the area’s metro (CBSA; a smooth curve through the median county, flat above 500,000 residents), shared among its counties by their health care jobs (QCEW 2025)'],
    ['p_stay', 'Non-resident Medicare stays', 'Medicare fee-for-service inpatient cases at the area’s hospitals by patients living 50 km or more away (CMS Hospital Service Area File 2025)'],
    ['p_phys', 'Physicians', 'Medicare-enrolled physicians (MD and DO) by practice location, each counted once (CMS Doctors and Clinicians file, October 2026)'], ['p_ls', 'Life sciences industry', 'Pharmaceutical manufacturing, medical equipment and biotechnology R&D jobs, NAICS 3254, 3391, 541714 (QCEW 2025)'], ['p_inv', 'Invention', 'Utility patents granted 2021–2025 in drugs, biotechnology and medical devices (primary CPC class), fractional by inventor county (USPTO PatentsView)'],
    ['p_beds', 'Hospital beds', 'Acute-care, children’s and critical-access hospital beds (CMS Provider of Services); restored as a component in version 3.4 (2026-12-12)']];
  const finComp = () => FIN_COMP.filter(([k]) => !D.fin || D.fin.fields.includes(k));
  const RS_COMP = [['p_rd', 'University R&D', 'Higher-education R&D expenditure FY2024 by institution, dollars^0.75 per institution, rescaled (NSF HERD)'],
    ['p_np', 'Nonprofit research', 'Federal research grants FY2025 to non-university nonprofits: NIH, plus NSF, NASA, DOE, DoD, NOAA, NIST, USDA and AHRQ research programs (USAspending)'],
    ['p_he', 'Higher education', 'College and university jobs, NAICS 6112 + 6113, private, state and local (QCEW 2025)']];
  const COMP = { research: RS_COMP, labor: LAB_COMP, tech: TECH_COMP, infrastructure: INFRA_COMP, tourism: TOUR_COMP, industrial: IND_COMP, energy: EN_COMP, professional: PRO_COMP, public: PUB_COMP, finance: FIN_COMP, health: HLTH_COMP };
  const PNAME = { base: 'Economic Base', cpi: 'Corporate Power', research: 'Universities & Research', labor: 'Talent', tech: 'Technology & Information', infrastructure: 'Infrastructure', tourism: 'Tourism', industrial: 'Manufacturing', energy: 'Energy & Resources', professional: 'Professional Services', public: 'Government & Defense', finance: 'Finance', health: 'Health Care', housing: 'Housing', people: 'People & Migration', mobility: 'Mobility & Land Use', fiscal: 'Public Finance', climate: 'Climate & Hazards', environment: 'Environment & Nature', politics: 'Politics', religion: 'Religion', global: 'Global connections', indices: 'Prosperity', opportunity: 'Opportunity', wellbeing: 'Health & Resilience', composite: 'Composite', regions: 'Regions' };
  const PDATA = { cpi: () => D.cpiC, research: () => D.rs, tech: () => D.tech, infrastructure: () => D.infra, tourism: () => D.tour, industrial: () => D.ind, energy: () => D.en, professional: () => D.pro, public: () => D.pub, finance: () => D.fin, health: () => D.hl };
  // Composite: user-weighted sum of pillar points (a view, not a ranking)
  const CPIL = [['cpi', 'Corporate Power', 'p_cpi'], ['labor', 'Talent', 'p_lab'], ['tech', 'Technology & Information', 'p_tech'], ['infrastructure', 'Infrastructure', 'p_inf'], ['tourism', 'Tourism', 'p_tour'], ['industrial', 'Manufacturing', 'p_ind'], ['energy', 'Energy & Resources', 'p_en'], ['professional', 'Professional Services', 'p_pro'], ['public', 'Government & Defense', 'p_pub'], ['finance', 'Finance', 'p_fin'], ['health', 'Health Care', 'p_hl'], ['research', 'Universities & Research', 'p_rs']];
  const PROF = [['Command centers', '#1c5cab', '#4f8fe0'], ['Tech and knowledge hubs', '#56b4e9', '#a8e6ff'], ['Research hubs', '#cc79a7', '#e8a5d0'], ['Energy, resource and port centers', '#e69f00', '#f0a04b'], ['Resort and visitor economies', '#009e73', '#2fb38a'],
    ['Government and military centers', '#882255', '#b5446b'], ['Branch and residential metros', '#ddcc77', '#f3e7a6'], ['Balanced', '#dfe6e8', '#8d9ca1']];   // checked under colour-vision deficiency (review 2026-12-05)
  const profCats = () => PROF.map(([t, l, d]) => ({ t, c: dark() ? d : l }));
  // profile row for an area: CBSAs from the clustering; divisions and CSAs assigned to the nearest profile and subtype centre (undivided CBSAs and CBSAs outside CSAs keep theirs)
  // S.recl: at the division and CSA levels, use types re-clustered at that level instead of the nearest CBSA type
  const reclOn = lv => !!(S.recl && D.cdet && D.cdet.recl && D.cdet.recl[lv]);
  const profMeta = (lv = S.lv) => reclOn(lv) ? D.cdet.recl[lv].profiles : D.cdet.profiles;
  function profRow(lv, k) { const C = D.cdet; if (!C || !k) return null; if (reclOn(lv)) return C.recl[lv].rows[k] || null; if (lv === 'cbsa') return C.cbsa[k] || null; if (lv === 'div') return (C.div && C.div[k]) || C.cbsa[k] || null; if (lv === 'csa') return (C.csa && C.csa[k]) || C.cbsa[k] || null; if (lv === 'county') return (C.county && C.county[k]) || null; return null; }
  const subCats = pi => { const P = D.cdet && profMeta()[pi]; if (!P || !P.subtypes || P.subtypes.length < 2) return []; const n = P.subtypes.length;
    const h = d3.hsl(pi === PROF.length - 1 ? (dark() ? '#86bccb' : '#5f97a6') : profCats()[pi].c);
    // spread subtypes by hue (±40° around the profile colour) and alternate lightness, so neighbours stay apart
    return P.subtypes.map((st, j) => { const t = n > 1 ? j / (n - 1) - 0.5 : 0, c = d3.hsl(h.h + 80 * t, Math.min(1, h.s * 1.05), Math.max(0.22, Math.min(0.78, h.l + (j % 2 ? 0.14 : -0.1) * (dark() ? -1 : 1)))); return { t: st.name, c: c.formatHex() }; }); };
  // categorical colours from Paul Tol's muted (light) and light (dark) schemes, built to stay apart with colour-vision deficiencies (2026-12-01)
  // keyed by pillar (2026-12-05), so a new pillar keeps the others' colours; Energy & Resources takes Tol's vibrant orange
  // (review 2026-12-05) Talent gets a hue (it was grey, read as no value), and the pairs that merged under colour-vision
  // deficiency were moved: every pair now differs by CIEDE2000 9 or more under deuteranopia and protanopia
  const LEADC = { cpi: ['#332288', '#77aadd'], labor: ['#065f74', '#aa705b'], tech: ['#88ccee', '#99ddff'], infrastructure: ['#91555e', '#44bb99'], tourism: ['#117733', '#bbcc33'], industrial: ['#999933', '#1a83db'],
    energy: ['#b13e06', '#b36d2a'], professional: ['#0077bb', '#428ba1'], public: ['#882255', '#ee8866'], finance: ['#ddcc77', '#eedd88'], health: ['#cc6677', '#ffaabb'], research: ['#aa4499', '#a86c7e'] };
  const leadCats = () => CPIL.map(([id, t]) => ({ t, c: (LEADC[id] || ['#888888', '#aaaaaa'])[dark() ? 1 : 0] }));
  // ---- per-pillar typologies (added 2026-11-19). Each area is typed by the group in which it is most specialized relative to the nation:
  // intensity I = (area's value ÷ what its population (or jobs) would predict at the US rate), shrunk toward 1 for small areas; groups are compared on
  // ln I ÷ (its spread across areas of 20,000+ residents at the same level), so concentrated components (ports, labs) do not always win.
  // The lead group must reach I ≥ thr; otherwise the area is "mixed" (or "light" when the pillar as a whole is under half the US rate).
  const TYPC = [['#332288', '#7d7dde'], ['#cc6677', '#f07a45'], ['#117733', '#2fa37f'], ['#88ccee', '#a8e6ff'], ['#aa4499', '#e8a5d0'], ['#1a83db', '#c3d450'], ['#882255', '#b5446b'], ['#999933', '#8c6d1f'], ['#ddcc77', '#f3e7a6']];   // checked under colour-vision deficiency (review 2026-12-05)
  const TYPG = { mixed: ['#7d8a8e', '#8d9699'], light: ['#d6dde0', '#2e3436'] };   // apart from the no-value grey (review 2026-12-05)
  const TYP = {
    // (2026-12-01, review step 8) the sector-mix typology is Economic Base's (it was shown as Talent's type, which said nothing
    // about degrees, skilled jobs or dynamism); Talent has no type
    base: { src: 'sec', K: 1000, thr: 1.3, mixed: 'Diversified', unit: 'share of jobs', basis: 'covered jobs by sector (QCEW 2025)', groups: [
      ['Manufacturing', ['31-33']], ['Government', ['GOV']], ['Health and education', ['61', '62']], ['Professional and corporate', ['51', '52', '54', '55']],
      ['Logistics and wholesale', ['42', '48-49']], ['Resort and hospitality', ['71', '72']], ['Mining and energy', ['21', '22']], ['Farming', ['11']], ['Construction and real estate', ['23', '53']]] },
    tech: { src: 'cls', det: 'tkdet', K: 300, thr: 1.3, noun: 'tech', mixed: 'Diversified tech', light: 'Light tech', unit: 'share of tech jobs', basis: 'tech jobs by industry (QCEW 2025)', groups: [
      ['Software publishing', ['Software publishing']], ['Telecommunications', ['Telecommunications']], ['Data processing and hosting', ['Data processing and hosting']],
      ['Web search and information services', ['Web search and other information services']], ['Computer systems design', ['Computer systems design']]] },
    infrastructure: { src: 'pts', K: 0.5, thr: 1.3, basis: 'Infrastructure component points', groups: [['Air passenger hub', ['p_air']], ['Air cargo hub', ['p_cargo']], ['Freight corridor', ['p_frt']], ['Port and border crossing', ['p_port']], ['Logistics and warehousing', ['p_log']], ['Transit metro', ['p_transit']]] },
    tourism: { src: 'pts', K: 0.5, thr: 1.3, basis: 'Tourism component points', groups: [['Resort and lodging', ['p_lodge']], ['Visitor-serving', ['p_exc']], ['Second-home', ['p_home']], ['Park and resort destination', ['p_dest']], ['Outdoor recreation', ['p_out']], ['Culture and sports', ['p_cult']], ['Creative production', ['p_crea']]] },
    // Manufacturing types by industry mix (2026-12-05): share of manufacturing jobs in each group of 3-digit industries against the US share
    industrial: { src: 'cls', det: 'ddet', noun: 'manufacturing', K: 500, thr: 1.5, mixed: 'Diversified manufacturing', light: 'Light manufacturing', unit: 'share of manufacturing jobs', basis: 'manufacturing jobs by 3-digit industry (QCEW 2025)', groups: [
      ['Food and beverage', ['Food', 'Beverages and tobacco']], ['Wood, paper and printing', ['Wood products', 'Paper', 'Printing']], ['Chemicals and plastics', ['Chemicals', 'Plastics and rubber', 'Petroleum and coal products']],
      ['Metals and materials', ['Primary metals', 'Fabricated metals', 'Nonmetallic minerals']], ['Machinery and electrical', ['Machinery', 'Electrical equipment']], ['Electronics', ['Computers and electronics']],
      ['Transportation equipment', ['Transportation equipment']], ['Textiles, furniture and other goods', ['Textile mills', 'Textile products', 'Apparel', 'Leather', 'Furniture', 'Miscellaneous manufacturing']]] },
    professional: { src: 'cls', det: 'prdet', K: 300, thr: 1.3, noun: 'professional', mixed: 'Diversified professional services', light: 'Light professional services', unit: 'share of professional jobs', basis: 'professional jobs by 4-digit industry (QCEW 2025)', groups: [
      ['Legal', ['Legal services']], ['Accounting and tax', ['Accounting and tax']], ['Architecture and engineering', ['Architecture and engineering']], ['Consulting', ['Management and technical consulting']],
      ['Research and development', ['Scientific research and development (less biotechnology)']], ['Advertising and design', ['Advertising and public relations', 'Specialized design']], ['Other professional services', ['Other professional services']]] },
    energy: { src: 'pts', K: 0.5, thr: 1.3, basis: 'Energy & Resources component points', groups: [['Farm economy', ['p_ag']], ['Oil, gas and mining', ['p_ext']], ['Power generation', ['p_gen']], ['Refining', ['p_ref']], ['Clean-energy build-out', ['p_clean']], ['Energy and farm invention', ['p_inv']]] },
    public: { src: 'pts', K: 0.5, thr: 1.3, basis: 'Government & Defense component points', groups: [['Federal civilian', ['p_fed']], ['Military', ['p_mil']], ['State government', ['p_state']], ['Contractor hub', ['p_con']], ['Federal lab', ['p_lab']]] },
    finance: { src: 'pts', K: 0.5, thr: 1.2, basis: 'Finance component points', groups: [['Finance and insurance workforce', ['p_jobs']], ['Asset management', ['p_aum']], ['Community and regional banking', ['p_dep']], ['Venture and SBIR capital', ['p_cap']]] },
    research: { src: 'pts', K: 0.5, thr: 1.2, basis: 'Universities & Research component points', groups: [['Research university', ['p_rd']], ['Research institutes', ['p_np']], ['College town', ['p_he']]] },
    health: { src: 'pts', K: 0.5, thr: 1.2, basis: 'Health Care component points', groups: [['Regional care centre', ['p_reg']], ['Hospital destination', ['p_stay', 'p_beds']], ['Physician centre', ['p_phys']], ['Life sciences industry', ['p_ls']], ['Medical invention', ['p_inv']]] },
    people: { src: 'share', thr: 1.15, mixed: 'Typical mix', basis: 'population shares (ACS 2020–24)', groups: [['Immigrant gateway', ['fb', 'fb_u'], 1.5], ['Retirement', ['a65p', 'acs_pop'], 1.3], ['Young adult', ['a2544', 'acs_pop'], 1.1], ['Family', ['u18', 'acs_pop'], 1.1]] },
    climate: { src: 'haz', thr: 1.3, mixed: 'Mixed hazards', light: 'Low expected loss', basis: 'expected annual loss per resident by hazard (FEMA NRI)', groups: [
      ['Hurricane coast', ['eal_hrcn']], ['Flood', ['eal_ifld', 'eal_cfld']], ['Wildfire', ['eal_wfir']], ['Heat and drought', ['eal_hwav', 'eal_drgt']], ['Tornado, wind and hail', ['eal_trnd', 'eal_swnd', 'eal_hail']],
      ['Earthquake', ['eal_erqk']], ['Winter and cold', ['eal_wntw', 'eal_cwav', 'eal_istm']], ['Landslide, tsunami and volcano', ['eal_lnds', 'eal_tsun', 'eal_vlcn', 'eal_avln']]] },
  };
  const TYPMEAS = pid => ({ k: 'typ', t: `${PNAME[pid]} type`, d: `Each area is typed by what it is most specialized in, relative to the nation (${TYP[pid].basis}). See the panel for the method.`, kind: 'cat', cats: () => typCats(pid), f: v => typCats(pid)[v] ? typCats(pid)[v].t : '—', typ: true });
  function typCats(pid) {
    const T = TYP[pid], dk = dark() ? 1 : 0;
    return T.groups.map(([t], i) => ({ t, c: TYPC[i % TYPC.length][dk] })).concat([{ t: T.mixed || 'No clear specialization', c: TYPG.mixed[dk] }], T.src === 'pts' || T.src === 'haz' || T.src === 'cls' ? [{ t: T.light || 'Light activity', c: TYPG.light[dk] }] : []);
  }
  const TYPN = {}, TYPP = 0.7;   // the lead group must also be in the top 30% of areas for that group
  function typNat(pid) {        // national totals for each group's fields
    if (TYPN[pid]) return TYPN[pid];
    const T = TYP[pid], src = pid === 'base' ? D.lab : pid === 'housing' || pid === 'people' ? D.ho : pid === 'climate' ? D.cl : PDATA[pid] && PDATA[pid](); if (!src) return null;
    const USPOP = D.base._pop || (D.base._pop = Object.values(D.base.rows).reduce((s, v) => s + v[2], 0));
    const sum = f => { const i = src.fields.indexOf(f); return i < 0 ? 0 : Object.values(src.rows).reduce((s, v) => s + (v[i] || 0), 0); };
    const N = { USPOP };
    if (T.src === 'sec') { const sec = D.sec.sectors, US = new Array(sec.length).fill(0); Object.values(D.sec.rows).forEach(v => v.forEach((x, i) => { US[i] += x; })); const ut = d3.sum(US);
      N.sh = T.groups.map(([, cs]) => d3.sum(cs, c => US[sec.indexOf(c)]) / ut); N.ix = T.groups.map(([, cs]) => cs.map(c => sec.indexOf(c))); }
    else if (T.src === 'share') N.sh = T.groups.map(([, [x, y]]) => sum(x) / sum(y));
    else if (T.src === 'cls') { const det = D[T.det] && D[T.det].classes; if (!det) return null; const US = {}; Object.values(det).forEach(cv => { for (const [c, n] of Object.entries(cv)) US[c] = (US[c] || 0) + n; });
      const ut = d3.sum(Object.values(US)); N.sh = T.groups.map(([, cs]) => d3.sum(cs, c => US[c] || 0) / ut); N.all = sum('pts'); }
    else { N.tot = T.groups.map(([, cs]) => d3.sum(cs, sum)); if (T.src === 'haz') N.all = sum('eal'); else N.all = sum('pts'); }
    return (TYPN[pid] = N);
  }
  // intensities of each group for one aggregated area
  function typI(pid, a, lv) {
    const T = TYP[pid], N = typNat(pid), m = a.m, b = a.b; if (!N || !(b.pop > 0)) return null;
    const ps = b.pop / N.USPOP;
    if (T.src === 'sec') { if (!a.s) return null; const J = d3.sum(a.s); if (!(J > 0)) return null;
      return { I: T.groups.map((g, i) => { const x = d3.sum(N.ix[i], j => a.s[j]), E = J * N.sh[i]; return (x + T.K * N.sh[i]) / (E + T.K * N.sh[i]); }), all: 1 }; }
    if (T.src === 'cls') { if (!a.c || m.pts == null) return null; const J = d3.sum(Object.values(a.c)); if (!(J > 0)) return null;
      return { I: T.groups.map(([, cs], i) => { const x = d3.sum(cs, c => a.c[c] || 0), E = J * N.sh[i]; return (x + T.K * N.sh[i]) / (E + T.K * N.sh[i]); }), all: (m.pts + 0.5) / (1000 * ps + 0.5), raw: m.pts / (1000 * ps) }; }
    if (T.src === 'share') { const n = a.ho; if (!n) return null;
      return { I: T.groups.map(([, [x, y]], i) => n[y] > 0 ? (n[x] / n[y]) / N.sh[i] : null), all: 1 }; }
    if (T.src === 'haz') { const n = a.cl; if (!n) return null;
      return { I: T.groups.map(([, cs], i) => N.tot[i] > 0 ? d3.sum(cs, c => n[c]) / (N.tot[i] * ps) : null), all: N.all > 0 ? n.eal / (N.all * ps) : null }; }
    if (m.pts == null) return null;
    const K = lv === 'county' ? T.K / 2 : T.K;
    return { I: T.groups.map(([, cs], i) => { const x = d3.sum(cs, c => m[c] || 0), w = N.tot[i] / 1000; return (x + K * w) / (N.tot[i] * ps + K * w); }),
      all: (m.pts + K) / (1000 * ps + K), raw: m.pts / (1000 * ps) };
  }
  function typify(pid, lv, list) {
    const T = TYP[pid]; if (!T || !typNat(pid)) return;
    const G = T.groups.length, rows = list.map(a => [a, typI(pid, a, lv)]);
    // score = percentile of the group's intensity among areas of 20,000+ residents at this level (window.TYPZ = 1: ln I ÷ its spread instead)
    const ref = T.groups.map((g, i) => rows.filter(([a, r]) => r && r.I[i] != null && a.b.pop >= 20000).map(([, r]) => r.I[i]).sort(d3.ascending));
    const sd = ref.map(v => d3.deviation(v.filter(x => x > 0).map(Math.log)) || 1);
    const sco = (i, I) => window.TYPZ ? (I > 0 ? Math.log(I) / sd[i] : -Infinity) : d3.bisectRight(ref[i], I) / Math.max(1, ref[i].length) + (I > 0 ? Math.log(I) * 1e-6 : 0);
    for (const [a, r] of rows) {
      const m = a.m; m.typ = null; m.typI = null; m.typ2 = null; m.typI2 = null; if (!r) continue;
      const cand = r.I.map((I, i) => [i, I, sco(i, I)]).filter(([i, I, z]) => I != null && I >= (T.src === 'share' ? T.groups[i][2] : T.thr) && (window.TYPZ || T.src === 'share' || z >= TYPP)).sort((x, y) => y[2] - x[2]);
      if (cand[1] && cand[0][2] - cand[1][2] < 0.02 && cand[1][1] > cand[0][1]) cand.splice(0, 2, cand[1], cand[0]);   // near-tie on percentile: the stronger intensity leads
      // light activity first, on the area's own rate (review 2026-12-05: tested on the shrunk rate, which pulls small areas to
      // the national level, it almost never fired: 311 of 2,676 counties under half the US rate in Universities & Research)
      const raw = r.raw != null ? r.raw : r.all, hasLight = T.src === 'pts' || T.src === 'cls' || T.src === 'haz';
      if (hasLight && raw != null && raw < 0.5) m.typ = G + 1;
      else if (cand.length) { m.typ = cand[0][0]; m.typI = cand[0][1]; if (cand[1]) { m.typ2 = cand[1][0]; m.typI2 = cand[1][1]; } }
      else m.typ = G;
      m.typV = r.I;
    }
  }
  // one area's type in words (area panels)
  function typNote(pid, a) {
    const T = TYP[pid]; if (!T || !a || a.m.typ == null) return '';
    const C = typCats(pid), m = a.m, x = v => `${v >= 10 ? f0(v) : f1(v)}×`;
    const what = m.typI != null ? `${x(m.typI)} the US ${T.src === 'sec' ? 'share of jobs' : T.src === 'cls' ? `share of ${T.noun} jobs` : 'rate'}${T.src === 'share' || T.src === 'sec' || T.src === 'cls' ? '' : T.src === 'haz' ? ' per resident' : ' for its size'}${m.typ2 != null ? `; also ${esc(C[m.typ2].t.toLowerCase())} (${x(m.typI2)})` : ''}.` : m.typ === T.groups.length + 1 ? (T.src === 'haz' ? `all hazards together are under half the US loss per resident.` : `the pillar as a whole is under half the US rate for its size.`) : (T.src === 'share' ? 'no group reaches its threshold.' : `no group reaches ${x(T.thr)} the US rate.`);
    return `<p class="note"><b>${esc(PNAME[pid])} type:</b> <i class="dot" style="background:${C[m.typ].c}"></i>${esc(C[m.typ].t)}, ${what} <button type="button" class="lnk" data-m="typ">Map types</button></p>`;
  }
  function typPanel(mz) {
    const pid = S.pid, T = TYP[pid], A = agg(pid, S.lv), C = typCats(pid), G = T.groups.length;
    const L = A.list.filter(a => a.k && a.m.typ != null && passA(a)), cnt = C.map(() => 0), pop = C.map(() => 0), ex = C.map(() => []);
    const big = x => x.m.pts != null ? x.m.pts : x.b.pop;
    L.slice().sort((x, y) => big(y) - big(x)).forEach(a => { cnt[a.m.typ]++; pop[a.m.typ] += a.b.pop; if (ex[a.m.typ].length < 3) ex[a.m.typ].push(a); });
    const P = d3.sum(pop) || 1, lk = a => `<button type="button" class="lnk" data-k="${esc(a.k)}">${esc(nameOf(S.lv, a.k, true))}</button>`;
    const rows = C.map((c, i) => cnt[i] ? `<tr><td><button type="button" class="lnk" data-cat="${i}" data-catk="typ"><i class="dot" style="background:${c.c}"></i>${esc(c.t)}</button><div class="small">${ex[i].map(lk).join(', ')}</div></td><td class="n">${f0(cnt[i])}</td><td class="n">${pc(pop[i] / P)}</td></tr>` : '').join('');
    const on = S.cat && S.cat.k === 'typ' ? S.cat.v : null;
    const mem = on != null ? (() => { const M = L.filter(a => a.m.typ === on).sort((x, y) => (on < G ? (y.m.typI || 0) - (x.m.typI || 0) : big(y) - big(x))).slice(0, 30);
      return `<h3><i class="dot" style="background:${C[on].c}"></i>${esc(C[on].t)} <span class="small">· ${f0(cnt[on])} ${esc(LVL[S.lv])}${on < G ? ', most specialized first' : ', largest first'}</span> <button type="button" class="lnk" data-catclear="1">Show all</button></h3>
        <table class="l"><tbody>${M.map((a, i) => `<tr><td class="n s">${i + 1}</td><td>${lk(a)}</td><td class="n">${a.m.typI != null ? (a.m.typI >= 10 ? f0(a.m.typI) : f1(a.m.typI)) + '×' : ''}</td><td class="small">${a.m.typ2 != null ? 'also ' + esc(C[a.m.typ2].t.toLowerCase()) : ''}</td></tr>`).join('')}</tbody></table>`; })() : '';
    const how = T.src === 'sec' ? `its share of jobs in each sector group, compared with the US share (covered jobs, QCEW 2025)` : T.src === 'cls' ? `its share of ${T.noun} jobs in each group of industries, compared with the US share (${T.basis}, suppressed cells filled)` : T.src === 'share' ? `its population shares (foreign-born, 65 and over, 25–44, under 18; ACS 2020–24), compared with the US shares` : T.src === 'haz' ? `its expected annual loss per resident from each hazard group, compared with the US (FEMA National Risk Index)` : `its points in each component, compared with what its population would predict at the US rate`;
    const shr = T.src === 'sec' ? ' Small areas are pulled toward the US mix (as if they had 1,000 more jobs at the US mix).' : T.src === 'cls' ? ` Small areas are pulled toward the US mix (as if they had ${f0(T.K)} more ${T.noun} jobs at the US mix).` : T.src === 'pts' ? ` Small areas are pulled toward the US mix (½ point at CBSA level, ¼ point for counties).` : '';
    const rest = T.src === 'sec' || T.src === 'share' ? `${esc(C[G].t)}: no group reaches its threshold.` : `${esc(C[G].t)}: no group reaches ${f1(T.thr)}×${C[G + 1] && T.src !== 'share' ? `; ${esc(C[G + 1].t.toLowerCase())}: the same, with ${T.src === 'haz' ? 'all hazards together under half the US loss per resident' : 'the pillar as a whole under half the US rate for the area’s size'}` : ''}.`;
    return `<div class="chips"><span class="chip k">Typology</span><span class="chip">${esc(PNAME[pid])}</span></div>
      <h2>${esc(PNAME[pid])} types</h2>
      <p class="full">Each ${esc(LVU[S.lv])} is typed by what it is most specialized in: ${how}. The type is the group with the strongest specialization, measured against how much that group varies across areas, so that very concentrated groups do not always win. It must be at least ${T.src === 'share' ? 'the threshold shown below' : f1(T.thr) + '× the US rate'}. ${rest}${shr}</p>
      <table class="l"><tbody><tr><td class="s">Type <span class="small">(largest members)</span></td><td class="n s">${esc(LV[S.lv])}</td><td class="n s">Share of population</td></tr>${rows}</tbody></table>
      ${T.src === 'share' ? `<p class="small">Thresholds: ${T.groups.map(([t, , h]) => `${esc(t.toLowerCase())} ${f1(h)}× the US share`).join(', ')}.</p>` : ''}
      ${mem}
      <p class="note">Types describe the mix, not the size: a small area can be a clear type with few points. Click a type to list its members; the second-strongest group is shown when it also passes the threshold.${tierText() ? ` Size filter: ${esc(tierText())}.` : ''}</p>`;
  }
  // default Composite weights: equal (2026-12-05, docs/specs/pillar-expansion.md); they replace the tiered defaults (Corporate Power 2; Talent,
  // Innovation, Infrastructure, Industrial and Finance 1.5; the rest 1)
  const CW0 = Object.fromEntries(CPIL.map(([id]) => [id, 1]));
  // Composite links name weights in pillar order; links made before a pillar was added are read in their own order (unnamed pillars take 1)
  const CW_ORDERS = [['cpi', 'labor', 'innovation', 'infrastructure', 'tourism', 'industrial', 'public', 'finance', 'health', 'research'],
    ['cpi', 'labor', 'innovation', 'infrastructure', 'tourism', 'industrial', 'energy', 'public', 'finance', 'health', 'research'],
    ['cpi', 'labor', 'innovation', 'infrastructure', 'tourism', 'industrial', 'energy', 'professional', 'public', 'finance', 'health', 'research']];
  const cwSum = () => d3.sum(CPIL, ([id]) => S.cw[id]);
  function setCat(k, v) {
    if (S.m[S.pid] !== k) { S.m[S.pid] = k; const sel = $('#pvm'); if (sel) sel.value = k; }
    S.cat = S.cat && S.cat.k === k && S.cat.v === v ? null : { k, v, sub: null }; render(); panel();
  }
  function setSub(j) { if (!S.cat) return; S.cat.sub = S.cat.sub === j ? null : j; render(); panel(); }
  const MEAS = {
    labor: [
      { k: 'sa', t: 'Size-adjusted (× expected for population)', d: 'Points relative to what the area’s population predicts: (points + 0.1) ÷ (expected points + 0.1), with expected points from a fit of log(points) on log population within its size class: the CBSAs of 100,000 to 1 million residents, or the 56 of 1 million+ (an area of 1 million+ residents is compared with them). 1.0 = as expected for its size, so large and small metros compare fairly; the adopted headline for Talent and Health Care. Very small areas can reach high values; use the size filter to compare like with like.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'pts', t: 'Talent points', d: 'Share of the 1,000 national points: bachelor’s degree holders 30%, skilled occupations 30% (both counted where people live), dynamism 20% and business formation 20%.', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per resident 16–64)', d: 'Talent points share ÷ share of the population aged 16–64. 1.0 = national average (the median CBSA is about 0.8, because large metros are above average); above 1 draws more labor-market weight than its working-age residents.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (effective sectors)', d: 'Effective number of NAICS sectors by jobs (inverse Herfindahl over 20 private sectors plus government). Higher = more diversified.', kind: 'lin', dom: [5, 13], f: v => f1(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from values measured in the county itself rather than filled for suppression (QWI young-firm hires).', kind: 'lin', dom: [0.4, 1], f: v => pc(v), ratio: true },
      ...LAB_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'pay', t: 'Average annual pay', d: 'Total covered wages ÷ covered jobs, 2025 (QCEW; Economic Base). Context, not scored.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'ba', t: "Bachelor's or higher, adults 25+", d: 'Share of adults 25+ with a bachelor’s or higher (ACS 2020–24). Context, not scored.', kind: 'lin', q: true, f: v => pc(v), ratio: true },
    ],
    tech: [
      { k: 'pts', t: 'Technology & Information points', d: 'Share of the 1,000 national points: tech jobs, tech pay and technology invention, a third each.', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per job)', d: 'Technology & Information points share ÷ share of covered jobs. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (effective tech industries)', d: 'Effective number of the five tech industries by jobs (inverse Herfindahl). Higher = a broader mix.', kind: 'lin', f: v => f1(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from jobs and pay in published QCEW cells (invention is always measured).', kind: 'lin', dom: [0.5, 1], f: v => pc(v), ratio: true },
      ...TECH_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v), needs: k === 'p_inv' ? 'patents' : undefined })),
      { k: 'tsh', t: 'Tech share of jobs', d: 'Tech jobs ÷ covered jobs (QCEW 2025). Context, not scored.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'tpj', t: 'Pay per tech job', d: 'QCEW 2025 tech wages ÷ jobs. Context, not scored.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'ppj', t: 'Technology patents per 10,000 jobs', d: 'Utility patents granted 2021–2025 in the technology classes (fractional, inventor county) per 10,000 covered jobs. Context.', kind: 'lin', q: true, f: v => f1(v), ratio: true, needs: 'patents' },
      { k: 'rbs', t: 'R&D branch share (patent flows)', d: 'Share of the area’s assigned patents (2021–2025, US inventors, all technologies) invented for organizations headquartered elsewhere or abroad. High = an R&D branch economy; low = invention run from here.', kind: 'lin', dom: [0.1, 0.9], f: v => pc(v), ratio: true },
      { k: 'icr', t: 'Invention control ratio (patent flows)', d: 'Patents (all technologies) directed by organizations headquartered here ÷ patents invented here. Above 1 = the area directs more invention than it hosts.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
    ],
    infrastructure: [
      { k: 'pts', t: 'Infrastructure points', d: 'Share of the 1,000 national points: weighted sum of the components (18.9/10.8/18.9/16.2/16.2/10.8/8.1).', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per resident)', d: 'Infrastructure points share ÷ population share. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (effective freight modes)', d: 'Effective number of freight modes (truck, rail, water, air, multiple, pipeline …) in the area’s FAF tonnage, inverse Herfindahl. Higher = more balanced modes.', kind: 'lin', f: v => f2(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from values measured at the area’s own facilities and counties rather than modelled (FAF freight shared within zones; transit trips shared within urbanized areas by transit commuters) or filled (suppressed QCEW cells).', kind: 'lin', dom: [0.4, 1], f: v => pc(v), ratio: true },
      ...INFRA_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'frf', t: 'Freight regions (FAF zones)', d: 'Regions built from freight tonnage between the 132 FAF zones (2024): neighbouring zones merge by flow strength. Choose the number of regions in the panel.', kind: 'freg', src: 'freight', f: v => v },
      { k: 'epr', t: 'Enplanements per resident', d: 'FAA CY2025 enplanements at the area’s airports ÷ population. Context, not scored.', kind: 'lin', q: true, f: v => f2(v), ratio: true },
      { k: 'lsh', t: 'Logistics share of jobs', d: 'NAICS 484, 488, 492, 493 jobs ÷ covered jobs (QCEW 2025). Context, not scored.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'tpc', t: 'Freight tons per resident', d: 'FAF 2024 tons originating plus terminating, as allocated to counties, ÷ population. Modelled; context, not scored.', kind: 'lin', q: true, f: v => f0(v), ratio: true },
      { k: 'bbr', t: 'Gigabit broadband (share of homes)', d: 'Share of residential units with 1,000/100 Mbps fixed service, any technology (FCC BDC June 2026). Mostly fiber: most cable does not yet reach 100 Mbps upload. Scored as Broadband.', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'm5g', t: 'Mobile 5G coverage (share of land)', d: 'Share of land area with mobile 5G at 35/3 Mbps, stationary (FCC BDC June 2026). Context, not scored.', kind: 'lin', q: true, f: v => pc(v), ratio: true },
    ],
    tourism: [
      { k: 'pts', t: 'Tourism points', d: 'Share of the 1,000 national points: weighted sum of the components (see the weights chip).', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per resident)', d: 'Tourism points share ÷ population share. 1.0 = national average; resort economies run far above 1.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (activity mix)', d: 'Effective number of visitor activities by jobs: lodging, amusement and recreation, heritage and nature sites, performing arts and sports, film, media and publishing (inverse Herfindahl). Higher = more varied visitor economy.', kind: 'lin', f: v => f2(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from values measured in the county rather than allocated (outdoor economy shared from state totals) or filled (suppressed QCEW cells).', kind: 'lin', dom: [0.4, 1], f: v => pc(v), ratio: true },
      ...TOUR_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'lpk', t: 'Lodging jobs per 1,000 residents', d: 'Accommodation jobs ÷ population × 1,000. Context, not scored.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'shp', t: 'Second homes per 100 residents', d: 'Seasonal and recreational housing units ÷ population × 100. Context, not scored.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'tpr', t: 'Theme and water park visits per resident', d: 'TEA 2025 attendance at the area’s top-20 theme and water parks ÷ population. Context, not scored.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'crs', t: 'Creative industries share of jobs', d: 'Film and sound, broadcasting and streaming, print publishing and independent artists ÷ covered jobs (QCEW 2025). Context.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'vpr', t: 'National park visits per resident', d: 'NPS recreation visits 2025 (shared by park area) ÷ population. Context, not scored.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
    ],
    composite: [
      { k: 'pts', t: 'Composite points', d: 'Weighted sum of pillar points with your weights (by default every pillar counts the same; see the panel), rescaled so the nation totals 1,000. A view, not an official ranking.', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per resident)', d: 'Composite points share ÷ population share. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'prof', t: 'Metro profile', d: 'Eight profiles from clustering the 397 CBSAs of 100,000+ residents on their intensity in each scored pillar, standardized so every pillar counts alike (since review B, 2026-12-05); smaller CBSAs take the nearest profile, and very small areas are pulled toward the typical metro (κ = 0.25 point), so a small town with a real base keeps its signal. Subtypes where a split is stable when the data are resampled. Divisions, CSAs and counties take the nearest profile and subtype on the same measure, or, for divisions and CSAs, with the toggle, types re-clustered at that level.', kind: 'cat', cats: profCats, f: v => PROF[v][0] },
      { k: 'lead', t: 'Leading pillar', d: 'The weighted pillar in which the area stands out most: each pillar’s intensity per resident (shrunk by 1 point toward the national mix, on a log scale) is standardized among the areas at this level, and the area leads in the pillar with the highest score, so pillars that vary a lot across places no longer win by default (2026-12-01). The panel also names the runner-up.', kind: 'cat', cats: leadCats, f: v => CPIL[v][1] },
      ...CPIL.map(([, t, k]) => ({ k, t: t + ' points', d: t + ' points (shares of 1,000), unweighted.', kind: 'log', f: v => f2(v) })),
    ],
    industrial: [
      { k: 'pts', t: 'Manufacturing points', d: 'Share of the 1,000 national points: manufacturing jobs and manufacturing output, half each (see the weights chip).', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per job)', d: 'Manufacturing points share ÷ share of covered jobs. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (effective manufacturing industries)', d: 'Effective number of 3-digit manufacturing industries by jobs (inverse Herfindahl over 21). Higher = more diversified manufacturing.', kind: 'lin', f: v => f1(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from values reported for the county rather than filled for suppression (QCEW).', kind: 'lin', dom: [0.5, 1], f: v => pc(v), ratio: true },
      ...IND_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'msh', t: 'Manufacturing share of jobs', d: 'Manufacturing jobs, less pharmaceuticals and medical devices, ÷ covered jobs (QCEW 2025). Context, not scored.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'mgj', t: 'Manufacturing GDP per manufacturing job', d: 'BEA 2025 manufacturing GDP ÷ QCEW 2025 manufacturing jobs: matching years; context, not scored.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
    ],
    energy: [
      { k: 'pts', t: 'Energy & Resources points', d: 'Share of the 1,000 national points: weighted sum of the five components (see the weights chip).', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per job)', d: 'Energy & Resources points share ÷ share of covered jobs. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      ...EN_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'ogv', t: 'Oil and gas output per resident', d: 'Oil and gas output value 2025 (county production × EIA 2025 prices: crude $63.41/bbl, Henry Hub gas) ÷ population. State agencies’ county figures; EPA GHGRP 2023 for New Mexico, Oklahoma, Louisiana, West Virginia, Ohio and smaller producers. Context.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'xsh', t: 'Mining, oil and gas jobs share', d: 'Mining, quarrying and oil and gas extraction jobs (NAICS 21) ÷ covered jobs (QCEW 2025). Context, not scored.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'cmw', t: 'Clean-energy build-out per 1,000 jobs', d: 'Wind, solar, battery and geothermal MW in service since 2021 or under construction (EIA-860 2025) per 1,000 covered jobs. Context.', kind: 'lin', q: true, f: v => f1(v) + ' MW', ratio: true },
      { k: 'cbs', t: 'Build-out under construction', d: 'Share of the area’s clean-energy build-out that is still under construction (EIA-860 2025). Context.', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'plmw', t: 'Planned generating capacity', d: 'Nameplate MW of planned generators in the area (EIA-860M, October 2026: every planned status, from planned without approvals to built and not yet operating), at their plants’ coordinates. The power pipeline, including what data centres will draw on; context, not scored.', kind: 'log', f: v => f0(v) + ' MW' },
      { k: 'plcl', t: 'Solar, wind and storage share of planned capacity', d: 'Planned solar, wind and battery MW ÷ all planned MW (EIA-860M, October 2026). Context.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'plgas', t: 'Planned natural gas capacity', d: 'Nameplate MW of planned gas-fired generators (EIA-860M, October 2026). Context.', kind: 'log', f: v => f0(v) + ' MW' },
      { k: 'plbs', t: 'Planned capacity under construction', d: 'Share of planned MW under construction or built and not yet operating (EIA-860M statuses U, V, TS). Context.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'rtmw', t: 'Planned retirements', d: 'Nameplate MW of operating generators with a planned retirement date (EIA-860M, October 2026). Context.', kind: 'log', f: v => f0(v) + ' MW' },
      { k: 'creg', t: 'Power control regions (top operator base)', d: 'Each unit joins the larger operator centre whose operators run the most of its generating capacity, when that share reaches the threshold; chains resolve to the final hub. Shade = share of capacity run from the top centre.', kind: 'creg', f: v => pc(v), ratio: true, rg: true },
    ],
    professional: [
      { k: 'pts', t: 'Professional Services points', d: 'Share of the 1,000 national points: regional professional jobs 35%, their pay 35%, federal professional-service contracts 15%, larger firms 15% (version 1.2, 2026-12-12).', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per job)', d: 'Professional Services points share ÷ share of covered jobs. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (effective professional industries)', d: 'Effective number of the eight professional industries by jobs (inverse Herfindahl). Higher = a broader mix.', kind: 'lin', f: v => f1(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from professional jobs in published QCEW cells rather than cells filled for suppression.', kind: 'lin', dom: [0.5, 1], f: v => pc(v), ratio: true },
      ...PRO_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'psh', t: 'Professional share of jobs', d: 'Professional services jobs (NAICS 54 less 5415 and 541714) ÷ covered jobs (QCEW 2025). Context, not scored.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'ppj', t: 'Pay per professional job', d: 'QCEW 2025 professional services wages ÷ jobs. Context, not scored.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'rpk', t: 'Regional professional jobs per 1,000 residents', d: 'Professional jobs above the expected rate, per 1,000 residents (2025). Context.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
    ],
    housing: [
      { k: 'val', t: 'Median home value', d: 'Owner-occupied homes, ACS 2020–24 median as published for each area.', kind: 'lin', f: v => '$' + f0(v), ratio: true },
      { k: 'rentm', t: 'Median gross rent', d: 'Monthly rent plus utilities, ACS 2020–24 median as published for each area.', kind: 'lin', f: v => '$' + f0(v), ratio: true },
      { k: 'vti', t: 'Home value ÷ household income', d: 'Median home value ÷ median household income (ACS 2020–24). A simple affordability ratio; higher = less affordable.', kind: 'lin', f: v => f1(v) + '×', ratio: true },
      { k: 'burd', t: 'Rent-burdened renters', d: 'Share of renter households paying 30% or more of income on rent (ACS 2020–24).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'ownr', t: 'Homeownership rate', d: 'Owner-occupied ÷ occupied homes (ACS 2020–24).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'vac', t: 'Vacancy rate', d: 'Vacant ÷ all housing units, including seasonal homes (ACS 2020–24).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'prm', t: 'Building permits per 1,000 residents', d: 'Housing units authorized by building permits in 2025 per 1,000 residents (Census Building Permits Survey; counties without permit-issuing places count as zero).', kind: 'lin', f: v => f1(v), ratio: true },
      { k: 'prm5', t: 'Apartment share of permits', d: 'Units in buildings with 5+ units ÷ all units permitted, 2025.', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'hpi5', t: 'Home price change 2020–25', d: 'FHFA all-transactions house price index (annual, county), weighted by owner-occupied homes for larger areas; counties without an index are left out.', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'hpi1', t: 'Home price change 2024–25', d: 'FHFA all-transactions house price index (annual, county), weighted by owner-occupied homes.', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'hmo', t: 'Home-purchase mortgages per 1,000 households', d: 'Home-purchase mortgages originated in 2024 (HMDA, by census tract) per 1,000 households (ACS 2020–24). How active the purchase market is.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'hmden', t: 'Mortgage denial rate (home purchase)', d: 'Home-purchase applications denied ÷ applications decided (originated, approved but not accepted, denied), 2024 (HMDA, by census tract). All liens, occupancies and property types are counted, manufactured homes included: chattel loans on manufactured homes are denied far more often, which raises the rate where they are common (rural Texas, Louisiana, the Carolinas).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'hmavg', t: 'Average home-purchase loan', d: 'Amount of home-purchase mortgages originated ÷ number originated, 2024 (HMDA).', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'inc', t: 'Median household income', d: 'ACS 2020–24 median, 2024 dollars, as published for each area.', kind: 'lin', f: v => '$' + f0(v), ratio: true },
    ],
    people: [
      { k: 'pch', t: 'Population change 2020–25', d: 'Change from the April 2020 estimates base to July 2025 (Census Vintage 2025).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'pch1', t: 'Population change 2024–25', d: 'Change from July 2024 to July 2025 (Census Vintage 2025).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'dmig', t: 'Net domestic migration 2020–25', d: 'Net moves from elsewhere in the US, April 2020 to June 2025, as a share of the 2020 population (Census Vintage 2025).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'imig', t: 'Net international migration 2020–25', d: 'Net moves from abroad, April 2020 to June 2025, as a share of the 2020 population (Census Vintage 2025).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'nat', t: 'Natural change 2020–25', d: 'Births minus deaths, April 2020 to June 2025, as a share of the 2020 population (Census Vintage 2025).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'pop25', t: 'Population (2025)', d: 'Resident population, July 1 2025 (Census Vintage 2025).', kind: 'log', f: v => big(v) },
      { k: 'medage', t: 'Median age', d: 'ACS 2020–24 median age, as published for each area.', kind: 'lin', f: v => f1(v), ratio: true },
      { k: 'u18', t: 'Share under 18', d: 'ACS 2020–24.', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'a2544', t: 'Share aged 25–44', d: 'ACS 2020–24: prime early-career ages.', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'a65', t: 'Share aged 65 and over', d: 'ACS 2020–24.', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'fbs', t: 'Foreign-born share', d: 'ACS 2020–24.', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'settle', t: 'Settlement type', d: 'Urban, dense suburb, suburb, exurb, small town or rural: the type of census tract holding the most residents. Each tract is typed by the residents per square mile of land within 3 km of it (urban 5,500+, or a downtown of 10,000+ jobs per square mile; dense suburb 2,500+; suburb 750+; exurb 100+ in metropolitan counties; small town 750+ outside them; rural below). Density, not position: a dense suburb can lie at a metro’s edge.', kind: 'cat', cats: stCats, f: v => STL[v] ? STL[v][0] : '—' },
      { k: 'ers', t: 'ERS economic type', d: 'USDA ERS County Typology Codes, 2025 edition: the dependence type (farming, mining, manufacturing, government or recreation) of more than half the residents, “Two or more types” when more than one qualifies (a county can carry several: 219 do), and nonspecialized otherwise. Connecticut’s planning regions, which ERS does not code, take the types of their old counties, weighted by census tracts. County types: pieces and subareas take their county’s.', kind: 'cat', cats: ersCats, f: v => ERSL[v] ? ERSL[v][0] : '—' },
      { k: 'rucc', t: 'Rural-urban continuum', d: 'USDA ERS Rural-Urban Continuum Codes 2023 (1 = counties of metros of 1M+ … 9 = nonmetro, under 5,000 urban residents, not adjacent to a metro): the code holding the most residents.', kind: 'cat', cats: ruccCats, f: v => RUCL[v] || '—' },
      { k: 'e_pov', t: 'Residents in persistent-poverty counties', d: 'Share of residents living in counties where 20%+ of residents were poor in each of 1990, 2000, 2007–11 and 2017–21 (USDA ERS policy type). County-level: pieces take their county’s.', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'e_loss', t: 'Residents in population-loss counties', d: 'Share of residents in counties whose population fell 1990–2000 and 2000–10 and 2010–20 (USDA ERS policy type, 2025 edition).', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'e_lowemp', t: 'Residents in low-employment counties', d: 'Share of residents in counties where under 65% of residents 25–64 were employed, 2017–21 (USDA ERS policy type).', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'e_retire', t: 'Residents in retirement-destination counties', d: 'Share of residents in counties whose population 60+ grew 15%+ from in-migration, 2010–20 (USDA ERS policy type).', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'creg', t: 'Migration sheds (top destination)', d: 'Each unit joins the larger migration centre that receives the most of its domestic out-movers, when that share reaches the threshold; chains resolve to the final hub. Shade = share of out-movers going to the top destination.', kind: 'creg', f: v => pc(v), ratio: true, rg: true },
    ],
    mobility: [
      { k: 'wfh', t: 'Worked from home', d: 'Workers 16+ who worked from home ÷ all workers (ACS 2020–24 B08301).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'drv', t: 'Drove alone to work', d: 'Workers who drove alone ÷ all workers (ACS 2020–24 B08301).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'carp', t: 'Carpooled', d: 'Workers who carpooled ÷ all workers (ACS 2020–24 B08301).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'trn', t: 'Took public transportation', d: 'Workers who took public transportation (bus, subway, rail, ferry) ÷ all workers (ACS 2020–24 B08301).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'wlk', t: 'Walked or cycled', d: 'Workers who walked or rode a bicycle to work ÷ all workers (ACS 2020–24 B08301).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'mins', t: 'Mean commute (minutes)', d: 'Aggregate travel time to work ÷ workers not working from home, in tracts reporting travel time (ACS 2020–24 B08013, B08301).', kind: 'lin', f: v => f1(v), ratio: true },
      { k: 'l60', t: 'Commutes of an hour or more', d: 'Workers whose commute takes 60 minutes or more ÷ workers not working from home (ACS 2020–24 B08303).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'nov', t: 'Households with no vehicle', d: 'Households with no vehicle available ÷ households (ACS 2020–24 B08201).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'tpc', t: 'Transit trips per resident', d: 'Unlinked passenger trips on the transit systems serving the area, 2024 (NTD, placed as in Infrastructure, where transit is scored) ÷ residents 2025.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'dens', t: 'Residents per square mile', d: 'Population 2025 (sub-county estimates) ÷ land area (2020 tracts).', kind: 'log', f: v => big(v), ratio: true },
      { k: 'jpr', t: 'Jobs per resident', d: 'Covered jobs 2025 (QCEW) ÷ residents 2025: above 1 the area draws workers in, below 1 it sends them out.', kind: 'lin', q: true, f: v => f2(v), ratio: true },
      { k: 'urb', t: 'Residents in urban and dense suburban tracts', d: 'Residents of tracts typed urban or dense suburb ÷ residents (settlement types, as in People & Migration).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'settle', t: 'Settlement type', d: 'Urban, dense suburb, suburb, exurb, small town or rural: the type of census tract holding the most residents. Each tract is typed by the residents per square mile of land within 3 km of it (urban 5,500+, or a downtown of 10,000+ jobs per square mile; dense suburb 2,500+; suburb 750+; exurb 100+ in metropolitan counties; small town 750+ outside them; rural below). Density, not position: a dense suburb can lie at a metro’s edge.', kind: 'cat', cats: stCats, f: v => STL[v] ? STL[v][0] : '—' },
      { k: 'jfr', t: 'Jobs filled by residents', d: 'Share of the area’s jobs held by people who also live there (LODES 2024 main jobs; Alaska 2016, Michigan 2021). Lower means more in-commuting. Context, not scored.', kind: 'lin', f: v => pc(v), ratio: true, flows: true },
      { k: 'rwh', t: 'Resident workers who work here', d: 'Share of employed residents whose main job is in the area (LODES). Lower means more out-commuting. Context, not scored.', kind: 'lin', f: v => pc(v), ratio: true, flows: true },
      { k: 'frc', t: 'Commuting regions (clustered)', d: 'Regions built from county-to-county commuting (LODES 2024): neighbouring counties merge by flow strength, as in the USDA commuting-zone method. Choose the number of regions in the panel.', kind: 'freg', src: 'commute', f: v => v },
      { k: 'creg', t: 'Commute regions (top destination)', d: 'Each unit joins the larger job centre that draws the most of its resident workers, when that share reaches the threshold; chains resolve to the final hub. Shade = share of resident workers commuting to the top destination.', kind: 'creg', f: v => pc(v), ratio: true, flows: true },
    ],
    fiscal: [
      { k: 'fx_tpc', t: 'Local taxes per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Property, sales, income and other taxes.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_ppc', t: 'Property tax per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_psh', t: 'Property tax share of local taxes', d: 'Property taxes ÷ all local taxes (Census of Governments 2022).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'fx_ssh', t: 'Sales tax share of local taxes', d: 'General and selective sales taxes (fuel, utilities, hotels, tobacco...) ÷ all local taxes (Census of Governments 2022).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'fx_ish', t: 'Income tax share of local taxes', d: 'Local individual and corporate income taxes ÷ all local taxes (Census of Governments 2022); most places levy none.', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'fx_rpc', t: 'General revenue per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Taxes, charges, miscellaneous revenue and aid from the state and federal governments; utilities left out. Hospitals, airports and other special districts count where Census places them.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_aid', t: 'State and federal aid share of revenue', d: 'Aid from the state and federal governments ÷ general revenue (Census of Governments 2022).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'fx_epc', t: 'Local spending per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Direct general expenditure (operations, construction, assistance, interest); utilities left out.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_k12', t: 'School spending per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Elementary and secondary education, all governments (school districts and city or county school systems).', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_k12s', t: 'Schools share of local spending', d: 'Elementary and secondary education ÷ direct general expenditure (Census of Governments 2022).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'fx_safe', t: 'Public safety spending per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Police, fire protection and corrections.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_hwy', t: 'Highway spending per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Regular and toll highways, operations and construction.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_hh', t: 'Hospital and health spending per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Public hospitals (including hospital authorities) and health.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_soc', t: 'Welfare and housing spending per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Public welfare, and housing and community development.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_cap', t: 'Construction share of local spending', d: 'Construction ÷ direct general expenditure (Census of Governments 2022).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'fx_dpc', t: 'Local debt per resident', d: 'Long-term debt outstanding at the end of fiscal 2022, all the area\u2019s local governments (Census of Governments 2022) ÷ residents 2022.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_dch', t: 'Change in local debt over the year', d: 'Long-term debt at the end of fiscal 2022 ÷ at its start, less 1 (Census of Governments 2022).', kind: 'lin', f: v => pcs(v), ratio: true },
      { k: 'fx_int', t: 'Interest share of revenue', d: 'Interest on general debt ÷ general revenue (Census of Governments 2022).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'fx_upc', t: 'Utility revenue per resident', d: 'Census of Governments 2022 (finance): the area\u2019s local governments summed (counties, municipalities, townships, special districts, school districts), fiscal years ending by June 2022, ÷ residents 2022. Public water, electric, gas and transit systems.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'fx_gov', t: 'Local governments per 10,000 residents', d: 'County, municipal, township, special district and independent school district governments based in the area (2022 Census of Governments; each counted where most of its residents are) per 10,000 residents 2022.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
    ],
    climate: [
      { k: 'ealpc', t: 'Expected annual loss per resident', d: 'FEMA NRI expected annual loss to buildings, people and agriculture from 18 natural hazards ÷ residents.', kind: 'lin', f: v => '$' + f0(v), ratio: true },
      { k: 'ealr', t: 'Expected annual loss per $1,000 exposed', d: 'NRI expected annual loss ÷ building and agriculture value × 1,000.', kind: 'lin', f: v => '$' + f2(v), ratio: true },
      { k: 'e_hrcn', t: 'Hurricane loss per resident', d: 'NRI expected annual loss from hurricanes ÷ residents.', kind: 'lin', f: v => '$' + f0(v), ratio: true },
      { k: 'e_fld', t: 'Flood loss per resident', d: 'NRI expected annual loss from inland and coastal flooding ÷ residents.', kind: 'lin', f: v => '$' + f0(v), ratio: true },
      { k: 'e_wfir', t: 'Wildfire loss per resident', d: 'NRI expected annual loss from wildfire ÷ residents.', kind: 'lin', f: v => '$' + f1(v), ratio: true },
      { k: 'e_hwav', t: 'Heat wave loss per resident', d: 'NRI expected annual loss from heat waves ÷ residents (mostly the statistical value of lives lost).', kind: 'lin', f: v => '$' + f1(v), ratio: true },
      { k: 'e_trnd', t: 'Tornado, wind and hail loss per resident', d: 'NRI expected annual loss from tornadoes, strong wind and hail ÷ residents.', kind: 'lin', f: v => '$' + f0(v), ratio: true },
      { k: 'e_erqk', t: 'Earthquake loss per resident', d: 'NRI expected annual loss from earthquakes ÷ residents.', kind: 'lin', f: v => '$' + f0(v), ratio: true },
      { k: 'resl', t: 'Community resilience score', d: 'NRI community resilience (0–100 national percentile, higher = more resilient). Population-weighted for larger areas.', kind: 'lin', dom: [0, 100], f: v => f1(v), ratio: true },
      { k: 'decl', t: 'Federal disaster declarations since 2000', d: 'Distinct FEMA declarations (major disasters, emergencies, fire management) covering any part of the area, 2000–2026; COVID-19 excluded; statewide declarations count for every county.', kind: 'lin', f: v => f0(v), ratio: true },
      { k: 'sfha', t: 'Homes in the floodplain', d: 'Share of residential structures in FEMA’s 1%-annual-chance floodplain (Special Flood Hazard Area; OpenFEMA NFIP policy penetration file, 2026). Not shown where FEMA records no floodplain structures or fewer than its own floodplain policies (593 counties, all of New York City among them). Below the county, shared by NRI flood loss (estimated).', kind: 'lin', f: v => pc1(v), ratio: true },
      { k: 'nfipr', t: 'Flood insurance take-up in the floodplain', d: 'NFIP residential policies on floodplain structures ÷ floodplain structures (OpenFEMA, 2026). Not shown where the floodplain count is missing or below the policies. Below the county, shared by NRI flood loss (estimated).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'jul', t: 'July average high', d: 'NOAA nClimDiv county series, 1991–2020 average of July maximum temperature (°F). Population-weighted for larger areas.', kind: 'lin', f: v => f1(v) + '°F', ratio: true },
      { k: 'jan', t: 'January average low', d: 'NOAA nClimDiv, 1991–2020 average of January minimum temperature (°F).', kind: 'lin', f: v => f1(v) + '°F', ratio: true },
      { k: 'pcp', t: 'Annual precipitation', d: 'NOAA nClimDiv, 1991–2020 average annual precipitation (inches).', kind: 'lin', f: v => f1(v) + ' in', ratio: true },
      { k: 'cdd', t: 'Cooling degree days', d: 'NOAA nClimDiv, 1991–2020 average annual cooling degree days (base 65°F): air-conditioning demand.', kind: 'lin', f: v => f0(v), ratio: true },
      { k: 'hdd', t: 'Heating degree days', d: 'NOAA nClimDiv, 1991–2020 average annual heating degree days (base 65°F): heating demand.', kind: 'lin', f: v => f0(v), ratio: true },
      { k: 'warm', t: 'Recent warming', d: 'Average temperature 2016–2025 minus the 1991–2020 average (°F), NOAA nClimDiv.', kind: 'chg', f: v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + '°F', ratio: true },
      { k: 'nfc', t: 'Flood insurance claims per 1,000 homes, 2000–25', d: 'NFIP claims with a loss in 2000–2025 (OpenFEMA, by census tract) per 1,000 housing units (ACS). Insured losses only: a measure of flooding that reached insured buildings, not of all flood damage.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'nfp', t: 'Flood insurance paid per home, 2000–25', d: 'Amount paid on NFIP claims with a loss in 2000–2025 (building, contents, increased cost of compliance; current dollars) ÷ housing units.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'pop', t: 'Population (2025)', d: 'Resident population, July 1 2025 (Census Vintage 2025).', kind: 'log', f: v => big(v) },

    ],
    environment: [
      { k: 'aqi', t: 'Median air quality index', d: 'EPA AirData 2025: median daily AQI, counties with a monitor reporting 180+ days (about 920 counties); population-weighted over monitored counties. Lower is cleaner.', kind: 'lin', f: v => f0(v), ratio: true },
      { k: 'usg', t: 'Unhealthy air days', d: 'EPA AirData 2025: days rated unhealthy for sensitive groups or worse, annualized; monitored counties only.', kind: 'lin', f: v => f1(v), ratio: true },
      { k: 'pm25', t: 'Fine particles (PM2.5), modelled', d: 'Mean daily PM2.5, µg/m³, 2021–2022, from the CDC/EPA downscaler (monitors and air-quality model) by census tract, weighted by residents: covers every area of the contiguous states, monitored or not. The EPA annual standard is 9.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'ghgpc', t: 'Large-facility emissions per resident', d: 'EPA Greenhouse Gas Reporting Program 2023: direct emissions of facilities over 25,000 t CO2e (power plants, refineries, chemicals, cement…) placed at the facility ÷ residents. Not a consumption footprint.', kind: 'lin', f: v => f1(v) + ' t', ratio: true },
      { k: 'renw', t: 'Renewable share of generation', d: 'EIA-923 2025: wind, solar, hydro, geothermal and biomass ÷ net generation at power plants in the area.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'cfree', t: 'Carbon-free share of generation', d: 'EIA-923 2025: renewables plus nuclear ÷ net generation at power plants in the area.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'tri', t: 'Toxic releases per resident', d: 'EPA Toxics Release Inventory 2024: on-site releases to air, water and land (pounds) at reporting facilities, placed by their coordinates, ÷ residents. Large mines and smelters dominate; releases are reported amounts, not exposure.', kind: 'lin', q: true, f: v => f1(v) + ' lb', ratio: true },
      { k: 'nplpc', t: 'Superfund sites per 100,000 residents', d: 'EPA SEMS: sites on the National Priorities List (final and proposed, December 2026), placed by their coordinates, per 100,000 residents.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'hbv', t: 'Residents on water systems with a health-based violation', d: 'EPA SDWIS: residents served by community water systems with a health-based violation (a contaminant over its limit or a required treatment missed) that began in 2025 ÷ residents served by community water systems. Systems are placed in the counties they serve and their residents shared to pieces by population.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'pad', t: 'Protected and public land', d: 'USGS PAD-US 4.0: land in parks, wilderness, refuges, forests, public lands and conservation easements (fee and easement, overlaps counted once; proclamation boundaries left out) ÷ area.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'pad12', t: 'Land protected for nature (GAP 1–2)', d: 'USGS PAD-US 4.0: land managed for biodiversity (GAP status 1–2: wilderness, nature reserves, most national parks and refuges) ÷ area.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'tcc', t: 'Tree canopy', d: 'USFS tree canopy cover 2025 (v2025-6), read at 120 m: canopy area ÷ area measured. Lower 48 states only.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'lfor', t: 'Forest', d: 'Annual NLCD 2025: deciduous, evergreen and mixed forest (classes 41–43) ÷ land area (water left out), read at 120 m. Lower 48 states only.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'lwet', t: 'Wetlands', d: 'Annual NLCD 2025: woody and herbaceous wetlands (classes 90, 95) ÷ land area. Lower 48 states only.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'lag', t: 'Cropland and pasture', d: 'Annual NLCD 2025: cultivated crops and pasture/hay (classes 81, 82) ÷ land area. Lower 48 states only.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'ldev', t: 'Developed land', d: 'Annual NLCD 2025: developed land of any intensity, open space to high (classes 21–24) ÷ land area. Lower 48 states only.', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'lopen', t: 'Shrub, grassland and barren', d: 'Annual NLCD 2025: shrub/scrub, grassland and barren land (classes 31, 52, 71) ÷ land area. Lower 48 states only.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'pop', t: 'Population (2025)', d: 'Resident population, July 1 2025 (Census Vintage 2025).', kind: 'log', f: v => big(v) },    ],
    politics: [
      { k: 'mg24', t: 'Presidential margin 2024', d: 'Harris vs Trump: Democratic minus Republican votes as a share of all presidential votes, from certified precinct results placed in census tracts (New York Times precinct map, scaled to county totals). Blue: Democratic lead; red: Republican lead.', kind: 'vote', dom: [-0.6, 0.6], f: vote0, ratio: true },
      { k: 'mg20', t: 'Presidential margin 2020', d: 'Biden vs Trump: Democratic minus Republican votes as a share of all presidential votes, from certified precinct results placed in census tracts (VEST). Blue: Democratic lead; red: Republican lead.', kind: 'vote', dom: [-0.6, 0.6], f: vote0, ratio: true },
      { k: 'mg16', t: 'Presidential margin 2016', d: 'Clinton vs Trump: Democratic minus Republican votes as a share of all presidential votes, from certified precinct results placed in census tracts (VEST). Blue: Democratic lead; red: Republican lead.', kind: 'vote', dom: [-0.6, 0.6], f: vote0, ratio: true },
      { k: 'sw24', t: 'Swing 2020–24', d: 'Change in the presidential margin from 2020 to 2024, in points. Blue: toward the Democrat; red: toward the Republican.', kind: 'vote', f: vote1, ratio: true },
      { k: 'sw20', t: 'Swing 2016–20', d: 'Change in the presidential margin from 2016 to 2020, in points.', kind: 'vote', f: vote1, ratio: true },
      { k: 'oth24', t: 'Third-party and write-in share, 2024', d: 'Presidential votes for anyone but the two major candidates ÷ all presidential votes, 2024.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'to24', t: 'Turnout 2024', d: 'All presidential votes ÷ citizens 18 and over (Census CVAP special tabulation, ACS 2020–24). Small areas can exceed 100% where precincts and tracts do not line up.', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'to20', t: 'Turnout 2020', d: 'All presidential votes in 2020 ÷ citizens 18 and over (CVAP, ACS 2020–24).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'pop', t: 'Population (2025)', d: 'Resident population, July 1 2025 (Census Vintage 2025).', kind: 'log', f: v => big(v) },
    ],
    global: [
      { k: 'ipaxpc', t: 'International air passengers per resident', d: 'BTS T-100 2025: passengers on international flights departing or arriving at airports in the area (U.S. and foreign airlines, both directions) ÷ residents. Airports are placed at their FAA coordinates, so a hub counts where it is, not where its travellers live.', kind: 'lin', q: true, f: v => f2(v), ratio: true },
      { k: 'ipax', t: 'International air passengers', d: 'BTS T-100 2025: outbound plus inbound passengers on international flights at airports in the area.', kind: 'log', f: v => big(v) },
      { k: 'istus', t: 'International students, share of students', d: 'IPEDS 12-month enrollment 2023–24 (all levels): U.S. nonresident students ÷ all students at colleges and universities in the area, placed at their campus coordinates. Counts students where they study.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'istupc', t: 'International students per 1,000 residents', d: 'IPEDS 12-month enrollment 2023–24: U.S. nonresident students at colleges and universities in the area per 1,000 residents.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'istu', t: 'International students', d: 'IPEDS 12-month unduplicated headcount 2023–24, U.S. nonresident students, all levels.', kind: 'log', f: v => big(v) },
      { k: 'pop', t: 'Population (2025)', d: 'Resident population, July 1 2025 (Census Vintage 2025).', kind: 'log', f: v => big(v) },
    ],
    religion: [
      { k: 'adh', t: 'Religious adherents per resident', d: 'U.S. Religion Census 2020 (ASARB): adherents of all reporting congregations ÷ residents. Counts members, their children and regular attenders as each group reports them; groups that did not take part are missing. Pieces and subareas carry their county’s rate.', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'evan', t: 'Evangelical Protestant', d: 'U.S. Religion Census 2020: Evangelical Protestant adherents ÷ residents (county rate).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'cath', t: 'Catholic', d: 'U.S. Religion Census 2020: Catholic adherents ÷ residents (county rate).', kind: 'lin', f: v => pc(v), ratio: true },
      { k: 'mprt', t: 'Mainline Protestant', d: 'U.S. Religion Census 2020: Mainline Protestant adherents ÷ residents (county rate).', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'bprt', t: 'Black Protestant', d: 'U.S. Religion Census 2020: adherents of the historically Black Protestant denominations ÷ residents (county rate). A religious tradition as ASARB classifies denominations.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'lds', t: 'Latter-day Saints', d: 'U.S. Religion Census 2020: Church of Jesus Christ of Latter-day Saints adherents ÷ residents (county rate).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'jew', t: 'Jewish', d: 'U.S. Religion Census 2020: Jewish adherents (congregation members and their households, as ASARB estimates them) ÷ residents (county rate).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'mus', t: 'Muslim', d: 'U.S. Religion Census 2020: Muslim adherents (ASARB estimate from mosque attendance) ÷ residents (county rate).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'cngpc', t: 'Congregations per 10,000 residents', d: 'U.S. Religion Census 2020: congregations of all reporting groups per 10,000 residents (county rate).', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'pop', t: 'Population (2025)', d: 'Resident population, July 1 2025 (Census Vintage 2025).', kind: 'log', f: v => big(v) },
    ],
    regions: [
      { k: 'rgx', t: 'Regions', d: 'Regions built from the flow network: set anchors, split and merge regions, and weight the flows.', kind: 'rgx', f: v => v },
    ],
    indices: [
      { k: 'rinc', t: 'Real median household income', d: 'Median household income (ACS 2020–24, from Housing) ÷ local price level (BEA regional price parity 2024, from Economic Base): what the typical household’s income buys at national prices.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'inc', t: 'Median household income', d: 'ACS 2020–24 median, 2024 dollars, as published for each area (atlas areas: from summed income brackets).', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'rpc', t: 'Real income per resident', d: 'Personal income per resident 2025 ÷ regional price parity (BEA, all items, 2024; 2025 parities not yet published): what income buys at national prices.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'pov', t: 'Poverty rate', d: 'Residents below the poverty line ÷ residents whose poverty status is determined (ACS 2020–24 B17001).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'kpov', t: 'Child poverty rate', d: 'Children under 18 below the poverty line ÷ children whose poverty status is determined (ACS 2020–24 B17001).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'trsh', t: 'Transfer share of income', d: 'Personal current transfer receipts (Social Security, Medicare, Medicaid, income support, veterans’ and unemployment benefits) ÷ personal income (BEA 2025).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'gini', t: 'Income inequality (Gini index)', d: 'Gini index of household income, 0 (all equal) to 1, from the 16 ACS 2020–24 income brackets (B19001) and aggregate household income (B19025): households spread evenly within each bracket and a Pareto tail in the open top bracket, so any area’s index is recomputed from its added brackets. Within 0.004 of the published county Gini (B19083) at the median.', kind: 'lin', q: true, f: v => v.toFixed(3), ratio: true },
      { k: 'lt25', t: 'Households under $25,000', d: 'Households with income under $25,000 a year ÷ all households (ACS 2020–24 B19001).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'ge200', t: 'Households at $200,000+', d: 'Households with income of $200,000 or more a year ÷ all households (ACS 2020–24 B19001).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'rburd', t: 'Rent-burdened renters', d: 'Renter households paying 30% or more of income on rent (ACS 2020–24 B25070).', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'oburd', t: 'Cost-burdened homeowners', d: 'Owner households paying 30% or more of income on housing costs (mortgage, taxes, insurance, utilities, fees), with or without a mortgage, ÷ owner households with the share computed (ACS 2020–24 B25091).', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'rpay', t: 'Real average pay', d: 'Average annual pay per covered job (QCEW 2025) ÷ local price level (BEA regional price parity 2024): what a typical job pays at national prices.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'payrent', t: 'Pay ÷ annual rent', d: 'Average annual pay per job ÷ 12 × median gross rent (ACS 2020–24). Higher = wages go further against housing.', kind: 'lin', q: true, f: v => f1(v) + '×', ratio: true },
      { k: 'rentsh', t: 'Rent as a share of household income', d: '12 × median gross rent ÷ median household income (ACS 2020–24).', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'pop', t: 'Population (2025)', d: 'Resident population, July 1 2025 (Census Vintage 2025).', kind: 'log', f: v => big(v) },
      { k: 'mega', t: 'Megaregions', d: 'Groups of metros tied together by commuting, migration and patient flows at once (Louvain communities on the combined flows, damped by distance). Choose broad, standard or fine in the panel.', kind: 'mega', f: v => v },
    ],
    opportunity: [
      { k: 'pemp', t: 'Prime-age employment rate', d: 'Employed residents aged 25–54, armed forces included, ÷ residents aged 25–54 (ACS 2020–24 B23001). Less sensitive to retirement and schooling than the unemployment rate.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'lfp', t: 'Labour force participation (16+)', d: 'Residents 16+ in the labour force ÷ residents 16+ (ACS 2020–24 B23025).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'unemp', t: 'Unemployment rate', d: 'Unemployed ÷ civilian labour force (ACS 2020–24 B23025; five-year average, not the current rate).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'idle', t: 'Teens not in school or work (16–19)', d: 'Residents aged 16–19 neither enrolled in school nor employed (unemployed or out of the labour force, with or without a diploma) ÷ residents 16–19 (ACS 2020–24 B14005). The ACS publishes this only for ages 16–19 at tract level.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'bach', t: 'Bachelor’s degree or higher (25+)', d: 'Adults 25+ with a bachelor’s degree or higher ÷ adults 25+ (ACS 2020–24 B15003).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'mob', t: 'Upward mobility', d: 'Children whose parents were at the 25th income percentile: their mean household income rank (0–100) at age 31–37, by where they grew up (Opportunity Atlas, 1978–83 birth cohorts; tracts shifted to the county estimate). 50 = the national middle.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'ec', t: 'Economic connectedness', d: 'Friendships across income: 2 × the share of above-median-income friends among people of below-median socioeconomic status, from Facebook friendships in 2022 (Social Capital Atlas, Chetty et al. 2022; data from Data for Good at Meta, used under Meta’s dataset licence). 1.0 = as many such friends as if friendships ignored income; higher predicts more upward mobility. ZIP-code estimates spread to tracts by residents and shifted to each county’s own estimate; ZIP codes with too few users are withheld and take the county figure.', kind: 'lin', q: true, f: v => f2(v), ratio: true },
      { k: 'talent', t: 'Talent attraction score', d: 'Mean percentile (0–100) among areas at this level of: net domestic migration per resident (IRS 2022–23), share aged 25–44 (ACS) and bachelor’s share of adults 25+ (ACS). Who is gaining and holding skilled young adults.', kind: 'lin', dom: [0, 100], f: v => f0(v), ratio: true },
      { k: 'nm', t: 'Net domestic migration per resident (IRS)', d: 'IRS county-to-county migration 2022–23: people moving in from elsewhere in the US minus people moving out, per resident.', kind: 'chg', f: v => pcs(v), ratio: true },
    ],
    wellbeing: [
      { k: 'le', t: 'Life expectancy at birth', d: 'Years, deaths 2021–2023 (NCHS, as published by County Health Rankings & Roadmaps, March 2026). Inside counties, the pattern of CDC’s 2010–2015 tract estimates (USALEEP), shifted so each county keeps its own figure; larger areas weighted by residents.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'unins', t: 'Without health insurance', d: 'Civilian non-institutionalized residents without health insurance (ACS 2020–24 B27010).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'ypll', t: 'Premature death (years of life lost)', d: 'Years of potential life lost before age 75 per 100,000 residents, age-adjusted (NCHS deaths 2021–2023, as published by County Health Rankings & Roadmaps, March 2026). A county figure: pieces, subareas and community areas carry their county’s rate; larger areas are weighted by residents. Counties with fewer than 20 such deaths are suppressed.', kind: 'lin', q: true, f: v => f0(v), ratio: true },
      { k: 'od', t: 'Drug overdose deaths per 100,000', d: 'Drug overdose deaths per 100,000 residents (NCHS 2021–2023, County Health Rankings & Roadmaps, March 2026). County figure, shared by residents; small counties suppressed.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'sui', t: 'Suicides per 100,000', d: 'Suicides per 100,000 residents, age-adjusted (NCHS 2019–2023, County Health Rankings & Roadmaps, March 2026). County figure, shared by residents; small counties suppressed. Alcohol-induced deaths, the third “death of despair”, are not in this source.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'lfa', t: 'Low food access', d: 'Residents more than 1 mile (urban tracts) or 10 miles (rural tracts) from the nearest SNAP-authorized food store, straight-line distance ÷ residents (USDA ERS Food Access Research Atlas, SNAP-authorized Retailer Access Map, July 2026; 2020 census tracts and population).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'hpsa', t: 'Residents in a primary-care shortage area', d: 'Residents of census tracts inside a geographic primary-care Health Professional Shortage Area (HRSA, designated or proposed for withdrawal, December 2026: whole counties, county subdivisions and tracts) ÷ residents. Population and facility HPSAs, which cover only some residents of an area, are left out. A tract counts by its internal point.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'svi1', t: 'Social vulnerability: socioeconomic status', d: 'CDC/ATSDR Social Vulnerability Index 2022, theme 1 (poverty, unemployment, housing cost burden, no high school diploma, no health insurance): the national percentile of residents’ tracts, averaged by residents (0 = least vulnerable, 100 = most). The index’s racial and ethnic minority theme, and its overall rank, are not shown.', kind: 'lin', dom: [0, 1], f: v => f0(100 * v), ratio: true },
      { k: 'svi2', t: 'Social vulnerability: household characteristics', d: 'CDC/ATSDR SVI 2022, theme 2 (aged 65 and over, aged 17 and under, disability, single-parent households, limited English): national tract percentile averaged by residents (0–100).', kind: 'lin', dom: [0, 1], f: v => f0(100 * v), ratio: true },
      { k: 'svi4', t: 'Social vulnerability: housing type and transportation', d: 'CDC/ATSDR SVI 2022, theme 4 (multi-unit structures, mobile homes, crowding, no vehicle, group quarters): national tract percentile averaged by residents (0–100).', kind: 'lin', dom: [0, 1], f: v => f0(100 * v), ratio: true },
      { k: 'obes', t: 'Adults with obesity', d: 'CDC PLACES 2025 (BRFSS 2023; Pennsylvania and Kentucky: 2024 release, BRFSS 2022): model-based crude prevalence among adults 18+, by census tract, weighted by adults. Model estimates, not counts; PLACES’ own county estimates are modelled separately and differ slightly.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'diab', t: 'Adults with diagnosed diabetes', d: 'CDC PLACES 2025 tract estimates, weighted by adults 18+ (see Adults with obesity).', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'smok', t: 'Adults who currently smoke', d: 'CDC PLACES 2025 tract estimates, weighted by adults 18+.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'mhlth', t: 'Frequent mental distress', d: 'Adults reporting 14 or more days of poor mental health in the past month: CDC PLACES 2025 tract estimates, weighted by adults 18+.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'dep', t: 'Adults with depression', d: 'Adults ever told by a health professional that they have a depressive disorder: CDC PLACES 2025 tract estimates, weighted by adults 18+.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'ghlth', t: 'Fair or poor health', d: 'Adults rating their own health fair or poor: CDC PLACES 2025 tract estimates, weighted by adults 18+.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'resil', t: 'Resilience score', d: 'Mean percentile (0–100) of: economic diversity (effective sectors, Economic Base), low hazard loss per resident (FEMA NRI), a low poverty rate (ACS) and high community resilience (NRI). Since 2026-12-01 the poverty rate replaces FEMA’s social vulnerability score, which includes a racial and ethnic minority theme. High = diversified, lightly exposed and well equipped.', kind: 'lin', dom: [0, 100], f: v => f0(v), ratio: true },
      { k: 'gq', t: 'Growth pattern', d: 'Population change 2020–25, job change 2019–25 and home price change 2020–25 compared with the nation: balanced (both above the national rate), job-led (jobs 3+ points above national and ahead of population), bedroom (population 3+ points ahead of jobs), overheating prices (price growth in the top quarter with jobs below national), declining (population and jobs both falling), or steady.', kind: 'cat', cats: gqCats, f: v => GQ[v] ? GQ[v][0] : '—' },
      { k: 'conc', t: 'Concentration risk score', d: 'Mean percentile (0–100) of: sector concentration (low effective sectors), the largest company’s share of Corporate Power points, and the share of corporate activity run from elsewhere (CPI; metros with 1+ point). High = dependent on few sectors, one firm or outside headquarters.', kind: 'lin', dom: [0, 100], f: v => f0(v), ratio: true },
    ],
    health: [
      { k: 'sa', t: 'Size-adjusted (× expected for population)', d: 'Points relative to what the area’s population predicts: (points + 0.1) ÷ (expected points + 0.1), with expected points from a fit of log(points) on log population within its size class: the CBSAs of 100,000 to 1 million residents, or the 56 of 1 million+ (an area of 1 million+ residents is compared with them). 1.0 = as expected for its size, so large and small metros compare fairly; the adopted headline for Talent and Health Care. Very small areas can reach high values; use the size filter to compare like with like.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'pts', t: 'Health Care points', d: 'Share of the 1,000 national points: regional health jobs 24.3%, non-resident Medicare stays 24.3%, physicians 12.15%, life sciences 20.25%, hospital beds 10%, invention 9% (version 3.4, 2026-12-12).', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per resident)', d: 'Health Care points share ÷ share of population. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (health mix)', d: 'Effective number of health subsectors by jobs: ambulatory care, hospitals, pharmaceuticals, medical devices, biotech R&D (inverse Herfindahl).', kind: 'lin', f: v => f2(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from values reported for the county rather than filled for suppression (QCEW).', kind: 'lin', dom: [0.8, 1], f: v => pc(v), ratio: true },
      ...HLTH_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'hsh', t: 'Health care share of jobs', d: 'Health care jobs (NAICS 621–622) ÷ covered jobs (QCEW 2025). Context.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'ppk', t: 'Physicians per 1,000 residents', d: 'Medicare-enrolled MDs and DOs by practice location (CMS, October 2026) per 1,000 residents. Context.', kind: 'lin', q: true, f: v => f2(v), ratio: true },
      { k: 'bpk', t: 'Hospital beds per 1,000 residents', d: 'Acute-care, children’s and critical access beds ÷ population (CMS POS). Context, not scored.', kind: 'lin', q: true, f: v => f2(v), ratio: true },
      { k: 'mtc', t: 'Major teaching hospitals', d: 'Hospitals with a major medical-school affiliation (CMS Provider of Services, Q3 2026). Context.', kind: 'lin', dom: [0, 8], f: v => f0(v), ratio: true },
      { k: 'lss', t: 'Life sciences share of jobs', d: 'Pharmaceutical, medical device and biotech R&D jobs ÷ covered jobs (QCEW 2025). Context.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'nrs', t: 'Non-resident share of Medicare stays', d: 'Share of Medicare inpatient cases at the area’s hospitals by patients living 50 km or more away (CMS HSAF 2025). Context.', kind: 'lin', q: true, f: v => pc(v), ratio: true },
      { k: 'rjk', t: 'Regional health jobs per 1,000 residents', d: 'Health care jobs above the rate expected for the metro’s population (a curve through the median county, flat above 500,000 residents), shared by health care jobs, ÷ population × 1,000 (QCEW 2025). Context.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'creg', t: 'Hospital markets (top hospital centre)', d: 'Each unit joins the larger hospital centre that treats the most of its residents’ Medicare inpatient cases, when that share reaches the threshold; chains resolve to the final hub. Shade = share of cases at the top centre.', kind: 'creg', f: v => pc(v), ratio: true, rg: true },
    ],
    finance: [
      { k: 'pts', t: 'Finance points', d: 'Share of the 1,000 national points: weighted sum of the components (see the weights chip).', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per job)', d: 'Finance points share ÷ share of covered jobs. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (finance mix)', d: 'Effective number of finance subsectors by jobs: banking and credit, securities and investments, insurance, funds and trusts (inverse Herfindahl).', kind: 'lin', f: v => f2(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from values reported for the county rather than filled for suppression (QCEW).', kind: 'lin', dom: [0.8, 1], f: v => pc(v), ratio: true },
      ...FIN_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'fsh', t: 'Finance share of jobs', d: 'Finance and insurance jobs ÷ covered jobs (QCEW 2025). Context.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'hqj', t: 'Bank assets headquartered per job', d: 'Bank assets by holding-company headquarters (FDIC, June 2026) ÷ covered jobs. Context, not scored.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'dpc', t: 'Bank deposits per resident (as booked)', d: 'FDIC deposits as booked at branches ÷ population. National booking offices (card and online banks) push some places far above their local market. Context, not scored.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'sbapc', t: 'SBA lending per resident', d: 'SBA 7(a) and 504 gross approvals in fiscal years 2024–2026 (SBA FOIA loan files, as of September 2026) ÷ residents. Loans are placed by the borrower’s ZIP code. Context, not scored.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'sbak', t: 'SBA loans per 10,000 residents', d: 'SBA 7(a) and 504 loans approved in fiscal years 2024–2026 per 10,000 residents, by the borrower’s ZIP code. Context.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'sbsm', t: 'Small SBA 7(a) loans', d: 'Share of 7(a) loans approved in fiscal years 2024–2026 that were $150,000 or less. Context.', kind: 'lin', dom: [0, 1], f: v => pc(v), ratio: true },
      { k: 'creg', t: 'Banking regions (top outside headquarters)', d: 'Each unit joins the larger banking centre whose banks hold the most of its deposits, when that share reaches the threshold; chains resolve to the final hub. Shade = share of deposits held by banks from the top centre.', kind: 'creg', f: v => pc(v), ratio: true, rg: true },
    ],
    public: [
      { k: 'pts', t: 'Government & Defense points', d: 'Share of the 1,000 national points: weighted sum of the five components (27.8/22.2/16.7/22.2/11.1).', kind: 'log', f: v => f2(v), rank: true },
      { k: 'int', t: 'Intensity (per resident)', d: 'Government & Defense points share ÷ population share. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
      { k: 'es', t: 'Structure (government employment mix)', d: 'Effective number of public employers by jobs: federal civilian, military, state and local government (inverse Herfindahl, at most 4).', kind: 'lin', f: v => f2(v), ratio: true },
      { k: 'rel', t: 'Reliability (measured share)', d: 'Share of points from values reported for the county rather than filled for suppression (QCEW state government).', kind: 'lin', dom: [0.8, 1], f: v => pc(v), ratio: true },
      ...PUB_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
      { k: 'gsh', t: 'Government share of jobs', d: 'Federal civilian (with postal), state and local government jobs ÷ covered jobs (QCEW 2025). Context, not scored.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
      { k: 'fpk', t: 'Federal civilian jobs per 1,000 residents', d: 'Federal civilian jobs excluding the Postal Service (QCEW 2025) per 1,000 residents. Context.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'mpk', t: 'Armed forces per 1,000 residents', d: 'Active-duty armed forces members by county of residence (ACS 2020–24) per 1,000 residents. Context.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'cpc', t: 'Federal contracts per resident', d: 'FY2025 contract obligations by place of performance, less NAICS 31–33, 51 and 54 and less the FFRDC operators, ÷ population. Context.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'creg', t: 'Contracting regions (top contractor base)', d: 'Each unit joins the larger contracting centre whose contractors do the most of its federal contract work, when that share reaches the threshold; chains resolve to the final hub. Shade = share of work done by contractors from the top centre.', kind: 'creg', f: v => pc(v), ratio: true, rg: true },
    ],
    base: [
      { k: 'gdp', t: 'GDP (2025)', d: 'Current-dollar GDP, BEA county GDP 2025 (released 2026-12-02).', kind: 'log', f: v => money(v * 1e6) },
      { k: 'pi', t: 'Personal income (2025)', d: 'Total personal income, BEA 2025.', kind: 'log', f: v => money(v * 1e6) },
      { k: 'pop', t: 'Population (2025)', d: 'Resident population, July 1 2025 (Census Vintage 2025).', kind: 'log', f: v => big(v) },
      { k: 'jobs', t: 'Covered jobs (2025)', d: 'QCEW annual average employment, 2025.', kind: 'log', f: v => big(v) },
      { k: 'gpj', t: 'GDP per job', d: 'GDP 2025 ÷ covered jobs 2025 (BEA, QCEW): matching years.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'pic', t: 'Personal income per resident', d: 'Personal income 2025 ÷ population 2025 (BEA, Census): matching years.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'rpc', t: 'Real income per resident (2025)', d: 'Personal income per resident 2025 ÷ regional price parity (BEA, all items, 2024; 2025 parities not yet published): what income buys at national prices. Metro counties use their metro area’s price level; others their state’s nonmetropolitan level.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
      { k: 'rpp', t: 'Price level (RPP, US = 100)', d: 'BEA regional price parity, all items, 2024: local prices relative to the national average. Larger areas: income-weighted.', kind: 'lin', q: true, f: v => f1(v), ratio: true },
      { k: 'jg1', t: 'Job growth 2024–25', d: 'Change in covered jobs, 2024 to 2025 annual averages (QCEW).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'jg6', t: 'Job growth 2019–25', d: 'Change in covered jobs since 2019, before the pandemic (QCEW). Connecticut planning regions use the state’s 2019 level.', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'gg1', t: 'Real GDP growth 2024–25', d: 'Change in real GDP, chained 2017 dollars (BEA county GDP).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'gg5', t: 'Real GDP growth 2019–25', d: 'Change in real GDP since 2019, chained 2017 dollars (BEA).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'ig5', t: 'Personal income growth 2019–25', d: 'Change in total personal income since 2019, current dollars (BEA; the GDP price index rose about 24% over the period).', kind: 'chg', f: v => pcs(v), ratio: true },
      { k: 'mg', t: 'Job momentum 2019–25', d: 'Jobs in the ten scored pillars’ own industries (QCEW 2019 and 2025, as in each pillar’s momentum section), against the nation: surging +20 points or more, strong growth +8 to +20, growth +3 to +8, in step within 3, lagging below with jobs still up, declining (jobs down, up to 10%), steep decline (down more than 10%). The profile names the pillar holding half or more of the change, else broad gains or losses. Not graded: under 2,000 pillar jobs in 2019, or more than half of either year filled for suppression. Shown beside the growth pattern (Prosperity), which compares population, all jobs and home prices.', kind: 'cat', cats: mgCats, f: v => MG[v] ? MG[v][0] : '—' },
      { k: 'wg1', t: 'Average pay growth 2024–25', d: 'Change in average annual pay per covered job, 2024 to 2025 (QCEW, current dollars).', kind: 'chg', f: v => pcs(v), ratio: true },
    ],
  };
  // Stage G (2026-12-12): job momentum of each scored pillar's own industries, QCEW 2019 vs 2025 (data/pillars/momentum)
  const MOMP = { industrial: 'manufacturing (less pharma and devices)', energy: 'agriculture, mining, oil and gas, power and refining', professional: 'professional services (less computer systems design and biotech R&D)', tech: 'information and computer systems design', finance: 'finance and insurance', health: 'health care, pharma, medical devices and biotech R&D', research: 'colleges and universities and scientific R&D', tourism: 'arts, entertainment, recreation and accommodation', infrastructure: 'transportation, warehousing and wholesale', public: 'federal and state government', cpi: 'management of companies (headquarters)' };
  const MOMF = { counties: 'data/pillars/momentum/counties.json', units: 'data/pillars/momentum/units.json' };
  MEAS.research = [
    { k: 'pts', t: 'Universities & Research points', d: 'Share of the 1,000 national points: weighted sum of the components (see the weights chip).', kind: 'log', f: v => f2(v), rank: true },
    { k: 'int', t: 'Intensity (per resident)', d: 'Universities & Research points share ÷ share of population. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
    { k: 'es', t: 'Structure (research institutions)', d: 'Effective number of research institutions by HERD R&D (inverse Herfindahl): 1 where one university does all the research, higher where it is spread across many.', kind: 'lin', f: v => f2(v), ratio: true },
    ...RS_COMP.map(([k, t, d]) => ({ k, t: t + ' points', d, kind: 'log', f: v => f2(v) })),
    { k: 'rdpc', t: 'University R&D per resident', d: 'HERD R&D FY2024 ÷ population (dollars per resident). Context.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
    { k: 'npc', t: 'Nonprofit research per resident', d: 'Federal research grants to non-university nonprofits FY2025 ÷ population (dollars per resident). Context.', kind: 'lin', q: true, f: v => '$' + f0(v), ratio: true },
    { k: 'hesh', t: 'College jobs share of jobs', d: 'College and university jobs (QCEW 6112 + 6113) ÷ covered jobs 2025. Context.', kind: 'lin', q: true, f: v => pc1(v), ratio: true },
    { k: 'spk', t: 'College students per 1,000 residents', d: 'On-campus students at degree-granting institutions (IPEDS 12-month headcount less exclusively online students) per 1,000 residents. Context.', kind: 'lin', q: true, f: v => f0(v), ratio: true },
  ];
  MEAS.cpi = [   // Corporate Power in the standard view (2026-12-01): the county and atlas-unit files of the company ledger
    { k: 'pts', t: 'Command points', d: 'Corporate Power: each of the 3,071 largest companies carries √revenue points (1,000 in all), shared among its headquarters (60%), divisional headquarters (25%) and regional offices and major sites (15%), placed where each site is.', kind: 'log', f: v => f2(v), rank: true },
    { k: 'int', t: 'Intensity (per resident)', d: 'Command points share ÷ share of population. 1.0 = national average.', kind: 'ratio', f: v => f2(v) + '×', ratio: true },
    { k: 'dp', t: 'Directed points', d: 'The points of every site of the companies headquartered here, wherever the sites are: how much corporate activity is run from this area.', kind: 'log', f: v => f2(v) },
    { k: 'nc', t: 'Net control (directed − located)', d: 'Directed points minus command points located here: positive where more is run from here than sits here.', kind: 'chg', f: v => (v > 0 ? '+' : '') + f2(v) },
    { k: 'hp', t: 'Headquarters points (US companies)', d: 'Points of the headquarters and co-headquarters sites here (US companies; the headquarters share of each company’s points, not its whole value: that is directed points).', kind: 'log', f: v => f2(v) },
    { k: 'co', t: 'Companies present', d: 'Companies with a headquarters, division or major site here. A company counts once per area, by its share of its sites here in a county or atlas unit (at most 1); CBSAs, divisions and CSAs count each company present once.', kind: 'log', f: v => f0(v) },
    { k: 'ss', t: 'Secondary sites', d: 'Divisional headquarters, regional offices and major sites placed here. Foreign companies’ US headquarters (379 sites) are not counted here: they count in directed points.', kind: 'log', f: v => f0(v) },
  ];
  Object.entries(MOMP).forEach(([pid, ind]) => { if (MEAS[pid]) MEAS[pid].push(
    { k: 'mjg', t: 'Job growth in the pillar’s industries, 2019–25', d: `Change in covered jobs in ${ind}, 2019 to 2025 annual averages (BLS QCEW; withheld county cells filled from their state’s remainder by establishments, and left out where filled cells are more than half the area’s jobs in either year; Connecticut’s planning regions take the state’s change). Momentum, not scored; atlas pieces take their county’s rate.`, kind: 'chg', f: v => pcs(v), ratio: true },
    { k: 'mpg', t: 'Pay growth per job in the pillar’s industries, 2019–25', d: `Change in average annual pay per job in ${ind}, 2019 to 2025, current dollars (BLS QCEW; prices rose about 26% over the period). Momentum, not scored.`, kind: 'chg', f: v => pcs(v), ratio: true }); });
  const SAP = new Set(['cpi', 'research', 'labor', 'tech', 'infrastructure', 'tourism', 'industrial', 'energy', 'professional', 'public', 'finance', 'health']);
  ['cpi', 'research', 'tech', 'infrastructure', 'tourism', 'industrial', 'energy', 'professional', 'public', 'finance'].forEach(p => { const i = MEAS[p].findIndex(m => m.k === 'int'); MEAS[p].splice(i + 1, 0, { k: 'sa', t: 'Size-adjusted (× expected for population)', d: 'Points relative to what the area’s population predicts: (points + 0.1) ÷ (expected points + 0.1), with expected points from a fit of log(points) on log population within its size class: the CBSAs of 100,000 to 1 million residents, or the 56 of 1 million+ (an area of 1 million+ residents is compared with them). 1.0 = as expected for its size, so large and small metros compare fairly; the adopted headline for Talent and Health Care. Very small areas can reach high values; use the size filter to compare like with like.', kind: 'ratio', f: v => f2(v) + '×', ratio: true }); });
  ['base', 'research', 'tech', 'infrastructure', 'tourism', 'industrial', 'energy', 'professional', 'public', 'finance', 'health', 'people', 'climate'].forEach(p => MEAS[p].push(TYPMEAS(p)));

  const REGC = { light: ['#4f86c6', '#e8a33d', '#5aa469', '#b8608e', '#8d7cc4', '#c9b458'], dark: ['#3f72ad', '#c98a2b', '#4b8d59', '#9d4f78', '#7566ad', '#a8963f'] };
  const FRSRC = { commute: 'Commuting regions', freight: 'Freight regions' };

  // ---- megaregions (added 2026-11-19): CBSAs grouped by commuting, migration and patient flows together (data/regions/megaregions.json)
  const MEGC = { light: ['#1c5cab', '#e69f00', '#009e73', '#cc79a7', '#56b4e9', '#d55e00', '#ddcc77', '#882255'], dark: ['#4f8fe0', '#f0a04b', '#2fb38a', '#e8a5d0', '#a8e6ff', '#c75a1d', '#f3e7a6', '#b5446b'] };   // neighbours apart under colour-vision deficiency (review 2026-12-05)
  const MSC = [['broad', 'Broad'], ['standard', 'Standard'], ['fine', 'Fine']];
  async function ensureMega() {
    if (D.mega) return;
    const M = await getJSON('data/regions/megaregions.json');
    // colour each scale so that nearby megaregions differ: largest first, each takes the colour whose nearest same-coloured
    // megaregion (by distance between member-city centroids) is farthest away
    for (const [sc] of MSC) {
      const L = M.scales[sc], pts = L.regions.map(() => []);
      Object.entries(L.cbsa).forEach(([k, v]) => { const n = D.nm.cbsa[k]; if (n) pts[v[0]].push([n[3], n[4]]); });
      const cen = pts.map(a => [d3.mean(a, x => x[0]), d3.mean(a, x => x[1])]);
      const dist = (a, b) => { const r = Math.PI / 180, x = (b[1] - a[1]) * r * Math.cos((a[0] + b[0]) / 2 * r), y = (b[0] - a[0]) * r; return Math.hypot(x, y); };
      L.regions.forEach((g, i) => {
        let best = 0, bd = -1;
        for (let c = 0; c < 8; c++) { let md = Infinity; for (let j = 0; j < i; j++) if (L.regions[j].c === c) md = Math.min(md, dist(cen[i], cen[j])); if (md > bd) { bd = md; best = c; } }
        g.c = best;
      });
    }
    try {
      const Q = await getJSON('data/regions/megaseeded.json'), USP = d3.sum(Object.values(D.base.rows), v => v[2]);
      Q.pg = new Map(); Object.entries(D.base.rows).forEach(([f, v]) => { const x = D.xw[f], c = x && x[2]; if (!c) return; const t = Q.pg.get(c) || [0, 0]; t[0] += v[2]; t[1] += v[0]; Q.pg.set(c, t); });
      Q.pgd = new Map(); Object.entries(D.base.rows).forEach(([f, v]) => { const x = D.xw[f], c = x && x[2] && ((Q.cpiece && Q.cpiece[f]) || x[3] || x[2]); if (!c) return; const t = Q.pgd.get(c) || [0, 0]; t[0] += v[2]; t[1] += v[0]; Q.pgd.set(c, t); });
      Q.usp = USP; Q.cache = new Map(); Q.col = {};
      const dist = (a, b) => { const r = Math.PI / 180, x = (b[1] - a[1]) * r * Math.cos((a[0] + b[0]) / 2 * r), y = (b[0] - a[0]) * r; return Math.hypot(x, y); };
      for (const [v, steps] of Object.entries(Q.variants)) {
        const col = Q.col[v] = {};
        const KU = steps[0] && steps[0].level === 'div' ? Q.nodes_div : Q.cbsa;
        for (const st of steps) {
          const pts = st.seeds.map(() => []); st.lab.forEach((i, j) => { const n = (Q.pnm && Q.pnm[KU[j]]) || nmK(KU[j]); if (n && n[3] != null) pts[i].push([n[3], n[4]]); });
          const cen = pts.map(a => [d3.mean(a, x => x[0]), d3.mean(a, x => x[1])]);
          st.seeds.forEach((sd, i) => {
            if (col[sd] != null) return;
            const ban = st.into && st.into[1] === sd && st.into[0] != null ? col[st.into[0]] : null;   // never the colour of the district it splits from
            let best = 0, bd = -1;
            for (let c = 0; c < 8; c++) { if (c === ban) continue; let md = Infinity; st.seeds.forEach((o, j) => { if (j !== i && col[o] === c) md = Math.min(md, dist(cen[i], cen[j])); }); if (md > bd) { bd = md; best = c; } }
            col[sd] = best;
          });
        }
      }
      D.mseed = Q;
    } catch (e) { }
    try { D.mrur = (await getJSON('data/regions/megarural.json')).counties; } catch (e) { D.mrur = null; }
    D.mega = M;
  }
  const seedOn = () => !!(S.mmode === 'seed' && D.mseed);
  const nmK = k => (D.mseed && D.mseed.pnm && D.mseed.pnm[k]) || D.nm.div[k] || D.nm.cbsa[k] || [k, k];   // district units: metropolitan divisions or CBSAs
  const mkRange = () => { const st = D.mseed.variants[S.mvar] || D.mseed.variants.ph; return [st[0].k, st[st.length - 1].k]; };
  const mkClamp = () => { const [a, b] = mkRange(); S.mk = Math.max(a, Math.min(b, S.mk)); };
  const megaL = () => addRural(seedOn() ? (mkClamp(), seedL(S.mvar, S.mk)) : (D.mega.scales[S.msc] || D.mega.scales.standard));
  function seedL(v, k) {      // one step of the seeded build, in the same shape as a communities scale
    const Q = D.mseed, ck = v + ':' + k; if (Q.cache.has(ck)) return Q.cache.get(ck);
    const st = Q.variants[v].slice().reverse().find(x => x.k === k) || Q.variants[v][0], mem = st.seeds.map(() => []);
    const DV = st.level === 'div', KU = DV ? Q.nodes_div : Q.cbsa, PGM = DV ? Q.pgd : Q.pg;
    st.lab.forEach((i, j) => mem[i].push(KU[j]));
    const pg = c => PGM.get(c) || [0, 0], cbsa = {}, node = {};
    const regions = st.seeds.map((sd, i) => {
      const m = mem[i].sort((a, b) => pg(b)[0] - pg(a)[0]); m.forEach(c => { if (DV) node[c] = [i, null]; else cbsa[c] = [i, null]; });
      const top = m[0] || sd, ins = st.inside[i];
      return { name: nmK(top)[1], seed: sd, hub: top, pop: d3.sum(m, c => pg(c)[0]), gdp: d3.sum(m, c => pg(c)[1]), n: m.length, top: m.slice(0, 8), c: Q.col[v][sd], inside: { commuting: ins[0], migration: ins[1], patients: ins[2] } };
    });
    if (DV) {   // CBSA lookups (rural ties, CBSA-level areas): a divided CBSA goes with the district holding most of its residents
      const best = {}; Object.entries(node).forEach(([u, v]) => { const par = (Q.parent_div && Q.parent_div[u]) || u, pp = pg(u)[0]; if (!best[par] || pp > best[par][1]) best[par] = [v[0], pp]; });
      Object.entries(best).forEach(([c, v]) => { cbsa[c] = [v[0], null]; });
    }
    if (st.cfix) Object.entries(st.cfix).forEach(([f, j]) => {   // counties placed by hand: move their residents and GDP
      const v = D.base.rows[f], x = D.xw[f], o = x && node[(Q.cpiece && Q.cpiece[f]) || x[3] || x[2]]; if (!v || !o || o[0] === j) return;
      regions[o[0]].pop -= v[2]; regions[o[0]].gdp -= v[0]; regions[j].pop += v[2]; regions[j].gdp += v[0];
    });
    const L = { regions, cbsa, node: DV ? node : null, div: DV, kept: st.kept, step: st, pop_share: d3.sum(regions, g => g.pop) / Q.usp };
    Q.cache.set(ck, L); return L;
  }
  const mTag = () => seedOn() && S.mvar === 'man' ? `districts, ${S.mk}` : seedOn() ? `seeded, ${S.mk} regions${S.mvar === 'man' ? ', districts' : S.mvar === 'md20' ? ', 5 → 10 → 20 → 30' : S.mvar === 'md10' ? ', 5 → 10 → 20, each split once per round' : S.mvar === 'md5' ? ', five regions split once' : S.mvar === 'md' ? ', mass-distance' : S.mvar === 'g6m' ? ', six hubs, heaviest breaks' : S.mvar === 'g6i' ? ', six hubs, widest-spread breaks' : S.mvar === 'ph' ? ', phased splits from four hubs' : S.mvar === 'rc' ? ', weakest link re-centred' : ', weakest link'}` : `${MSC.find(x => x[0] === S.msc)[1].toLowerCase()} scale`;
  const megaOfC = c => { const r = c && megaL().cbsa[c]; return r ? r[0] : null; };
  // rural counties (outside any CBSA) join the region they are most tied to by flows; no ties -> the region of the nearest CBSA
  function ruralOf(f, cb) {
    const t = D.mrur && D.mrur[f]; if (!t) return null;
    const w = new Map(); t.t.forEach(([c, v]) => { const r = cb[c]; if (r) w.set(r[0], (w.get(r[0]) || 0) + v); });
    if (w.size) { let best = null, bv = -1; w.forEach((v, r) => { if (v > bv) { bv = v; best = r; } }); return best; }
    const r = cb[t.n]; return r ? r[0] : null;
  }
  function addRural(L) {
    if (L._rur || !D.mrur) return L;
    L._rur = { n: 0, pop: 0 }; L.rural = {};
    L.regions.forEach(g => { g.rn = 0; g.rpop = 0; });
    for (const f of Object.keys(D.mrur)) {
      const rf = L.step && L.step.rfix, r = rf && rf[f] != null ? rf[f] : ruralOf(f, L.cbsa); if (r == null) continue;
      const pp = D.base.rows[f] ? D.base.rows[f][2] : 0, g = L.regions[r];
      L.rural[f] = r; g.rn++; g.rpop += pp; g.pop += pp; L._rur.n++; L._rur.pop += pp;
      if (g.gdp != null && D.base.rows[f]) g.gdp += D.base.rows[f][0];
    }
    const USP = D.base._pop || (D.base._pop = Object.values(D.base.rows).reduce((a, v) => a + v[2], 0));
    L.pop_share = d3.sum(L.regions, g => g.pop) / USP;
    return L;
  }
  const megaOfF = f => { const x = D.xw[f]; if (x && x[2]) { const L0 = megaL(); if (L0.div) { const cf = L0.step && L0.step.cfix; if (cf && cf[f] != null) return cf[f]; const r = L0.node[(D.mseed.cpiece && D.mseed.cpiece[f]) || x[3] || x[2]]; return r ? r[0] : null; } return megaOfC(x[2]); } const L = megaL(); return L.rural && L.rural[f] != null ? L.rural[f] : null; };
  function megaOfA(a) {      // an aggregated area: the megaregion holding most of its residents
    if (!a) return null; const t = new Map();
    a.cty.forEach(f => { const r = megaOfF(f); if (r != null) t.set(r, (t.get(r) || 0) + (D.base.rows[f] ? D.base.rows[f][2] : 0)); });
    let best = null, bv = -1; t.forEach((v, r) => { if (v > bv) { bv = v; best = r; } }); return best;
  }
  const megaCol = r => MEGC[dark() ? 'dark' : 'light'][megaL().regions[r].c];
  function megaNote(a) {
    if (!D.mega || !a) return '';
    const r = megaOfA(a), L = megaL(), sc = mTag();
    if (r == null) return `<p class="note"><b>Megaregion</b> (${sc}): outside megaregions. <button type="button" class="lnk" data-m="mega">Map megaregions</button></p>`;
    const g = L.regions[r], c = S.lv === 'cbsa' ? L.cbsa[a.k] : null;
    return `<p class="note"><b>${seedOn() ? (S.mvar === 'man' ? 'District' : 'Region') : 'Megaregion'}</b> (${sc}): <i class="dot" style="background:${megaCol(r)}"></i>${esc(g.name)}, ${f0(g.n)} CBSAs, ${big(g.pop)} residents${c && c[1] != null ? `; on average grouped with its fellow members in ${pc(c[1])} of runs` : ''}${seedOn() && g.seed !== g.hub ? `; seed ${esc(nmK(g.seed)[1])}` : ''}. <button type="button" class="lnk" data-m="mega">Map megaregions</button></p>`;
  }
  const RURM = 'Rural counties (outside any CBSA) join the region they are most tied to: their commuting, migration and Medicare patient flows to each CBSA, scored as in the network and damped by distance (pairs over 450 km dropped), summed over the region’s CBSAs; the few with no recorded flows take the region of the nearest CBSA. Lower 48 only. Residents and GDP include them; the flow shares count flows between CBSAs only.';
  function megaPanel() {
    if (!D.mega) return '<p class="note">Loading megaregions…</p>';
    const L = megaL(), M = D.mega, on = S.mreg != null && L.regions[S.mreg] ? S.mreg : null, GD = d3.sum(Object.values(D.base.rows), v => v[0]);
    const LV0 = L.div ? 'div' : 'cbsa', cn = k => esc(L.div ? nmK(k)[1] : nameOf('cbsa', k, true)), lk = k => D.mseed && D.mseed.pnm && D.mseed.pnm[k] ? cn(k) : `<button type="button" class="lnk" data-lv="${LV0}" data-k="${esc(k)}">${cn(k)}</button>`;
    const sb = MSC.map(([k, t]) => `<button type="button" data-msc="${k}" aria-pressed="${k === S.msc}">${t} (${M.scales[k].regions.length})</button>`).join('');
    const SD = seedOn(), Q = D.mseed;
    const mb = `<div class="seg" role="group" aria-label="Method"><button type="button" data-mmode="comm" aria-pressed="${!SD}">Flow communities</button><button type="button" data-mmode="seed" aria-pressed="${SD}"${Q ? '' : ' disabled'}>Seeded from hubs</button></div>`;
    const ctl = SD ? `<h3>Number of ${S.mvar === 'man' ? 'districts' : 'regions'}: ${S.mk}</h3><div class="cmpbar"><button type="button" class="pvbtn" data-mk="${S.mk - 1}"${S.mk <= mkRange()[0] ? ' disabled' : ''} aria-label="One fewer">−</button> <input type="range" id="pvmk" min="${mkRange()[0]}" max="${mkRange()[1]}" step="1" value="${S.mk}" aria-label="Number of regions" style="width:55%;accent-color:var(--ink)"> <button type="button" class="pvbtn" data-mk="${S.mk + 1}"${S.mk >= mkRange()[1] ? ' disabled' : ''} aria-label="One more">+</button></div>
      <div class="lchips" role="group" aria-label="Procedure"><button type="button" data-mvar="md20" aria-pressed="${S.mvar === 'md20'}">5 → 10 → 20 → 30</button><button type="button" data-mvar="md10" aria-pressed="${S.mvar === 'md10'}">5 → 10 → 20</button><button type="button" data-mvar="md5" aria-pressed="${S.mvar === 'md5'}">5 regions, each split once</button><button type="button" data-mvar="md" aria-pressed="${S.mvar === 'md'}">Mass-distance 1→30</button><button type="button" data-mvar="g6m" aria-pressed="${S.mvar === 'g6m'}">6 hubs→24, mass</button><button type="button" data-mvar="g6i" aria-pressed="${S.mvar === 'g6i'}">6 hubs→24, moment</button><button type="button" data-mvar="ph" aria-pressed="${S.mvar === 'ph'}">4 hubs, phased</button><button type="button" data-mvar="lit" aria-pressed="${S.mvar === 'lit'}">Weakest link</button><button type="button" data-mvar="rc" aria-pressed="${S.mvar === 'rc'}">Weakest link, re-centred</button></div>`
      : `<h3>Scale</h3><div class="lchips" role="group" aria-label="Scale">${sb}</div>`;
    const plog = SD && S.mvar === 'man' ? (() => { const st = Q.variants.man.filter(x => x.k <= S.mk);
      return `<h3>Districts, in the order added</h3><table class="l"><tbody><tr><td class="n s">Districts</td><td class="s">Anchor added</td><td class="n s">Cost cut</td></tr>${st.map(x => `<tr><td class="n s">${x.k}</td><td>${cn(x.into ? x.into[1] : x.seeds['0'])}${x.into && x.into[0] ? ` <span class="small">from the region anchored at ${cn(x.into[0])}</span>` : ' <span class="small">(one national region)</span>'}</td><td class="n">${x.link == null ? '—' : pc(x.link)}</td></tr>`).join('')}</tbody></table>
        ${S.mk === mkRange()[1] && Q.rec_man ? `<h3>Options for the next split</h3><p class="small">Units of 50,000+ ranked by how much they would cut residents × flow distance; the region they would take most from, and cross-metro commuting kept inside afterwards.</p><table class="l"><tbody><tr><td class="s">Anchor</td><td class="n s">Cost cut</td><td class="n s">Takes</td><td class="s">From</td><td class="n s">Commuting kept</td></tr>${Q.rec_man.map(r => `<tr><td>${cn(r[0])}</td><td class="n">${pc(r[1])}</td><td class="n">${big(r[2])}</td><td>${cn(r[3])}</td><td class="n">${pc(r[4])}</td></tr>`).join('')}</tbody></table>` : ''}`; })()
      : SD && (S.mvar === 'md' || S.mvar === 'md5' || S.mvar === 'md10' || S.mvar === 'md20') ? (() => { const st = Q.variants[S.mvar].filter(x => x.k <= S.mk && x.into);
      return `<h3>Steps</h3><p class="small">${S.mvar === 'md20' ? 'Steps 2–5 grow the mass-distance model to five regions. Steps 6–10: each of the five splits once, weakest first. Steps 11–20: each of the ten splits once, most populous first. Steps 21–30: the weakest region not yet split this round splits (residents farthest on average from their anchor). Every split is at the metro that most lowers residents × flow distance, followed by a recentre.' : S.mvar === 'md10' ? 'Steps 2–5 grow the mass-distance model to five regions. Steps 6–10: each of the five splits once, the weakest first (residents farthest on average from their anchor). Steps 11–20: each of the ten splits once, the most populous first. Every split is at the metro that most lowers residents × flow distance, followed by a recentre of every region on its most central metro.' : S.mvar === 'md5' ? 'Steps 2–5 grow the mass-distance model to five regions. Steps 6–10: the weakest of the five original regions not yet split (residents farthest on average from their anchor) splits at the metro that most lowers residents × flow distance; then every region re-centres on its most central metro and every CBSA re-joins its nearest anchor, until each of the five has split once.' : 'Each step adds the anchor that most lowers the total of residents × flow distance to their anchor, then every region re-centres on its most central metro.'}</p>
        <table class="l"><tbody><tr><td class="n s">Regions</td><td class="s">New region (anchor) split from</td><td class="n s">Cost cut</td></tr>${st.map(x => `<tr><td class="n s">${x.k}</td><td>${cn(x.into[1])} <span class="small">from the ${cn(x.broke)} region</span></td><td class="n">${pc(x.link)}</td></tr>`).join('')}</tbody></table>`; })()
      : SD && (S.mvar.startsWith('ph') || S.mvar.startsWith('g6')) ? (() => { const st = Q.variants[S.mvar].filter(x => x.k <= S.mk && x.into);
      return `<h3>Splits</h3><p class="small">${S.mvar.startsWith('g6') ? `Round 1 (phase 2), 6 → 12: every region breaks once, cleanest split first. Round 2 (phase 3), 12 → 18: one more division per original region. Then the 18 are reclustered on their centres of gravity, and (phase 5) the region with the greatest ${S.mvar === 'g6m' ? 'mass (residents)' : 'moment (residents × flow distance from its centre)'} breaks, round by round, reclustering each time, until 24.` : S.mvar === 'ph6' ? 'Round 1 (phase 2), 6 → 12: every region breaks once, the most breakable (weakest tie between its two halves) first. Round 2 (phase 3), 12 → 18: one more division for each of the six original regions, made in whichever of its regions splits most cleanly.' : 'Phases 4 → 8 → 16 → 32 → 50: every region breaks once per phase, the most breakable (weakest tie between its two halves) first.'} Each half is named for its largest metro.</p>
        <table class="l"><tbody><tr><td class="n s">Regions</td><td class="n s">Phase</td><td class="s">Region that broke → halves</td><td class="n s">Tie</td></tr>${st.map((x, j) => `${x.phase === 5 && (!st[j - 1] || st[j - 1].phase !== 5) ? '<tr><td class="n s">18</td><td class="n s">4</td><td colspan="2" class="small">Reclustered: every region re-anchored on its centre of gravity</td></tr>' : ''}<tr><td class="n s">${x.k}</td><td class="n s">${x.phase}</td><td>${cn(x.broke)} <span class="small">→ ${cn(x.into[0])} + ${cn(x.into[1])}</span></td><td class="n">${x.link.toFixed(3)}</td></tr>`).join('')}</tbody></table>`; })()
      : SD ? (() => { const st = Q.variants[S.mvar].filter(x => x.k <= S.mk && x.added);
      const lkv = v => v >= 0.01 ? pc1(v) : v.toExponential(1).replace('e', '×10^').replace('^-', '^−');
      return `<h3>Passes</h3><p class="small">Each pass adds the metro of 250,000+ residents with the weakest linkage to its seed (the strongest chain of flow links, as a product of step shares).${S.mvar === 'rc' ? ' Re-centring then moves each region’s anchor to its largest metro.' : ''}</p>
        <table class="l"><tbody><tr><td class="n s">Pass</td><td class="s">Seed added</td><td class="n s">Its linkage before</td></tr>${st.slice().reverse().slice(0, 20).map(x => `<tr><td class="n s">${x.k}</td><td>${cn(x.added)}</td><td class="n">${lkv(x.link)}</td></tr>`).join('')}</tbody></table>${st.length > 20 ? `<p class="note">Latest 20 of ${st.length} passes.</p>` : ''}`; })() : '';
    const rows = L.regions.map((g, i) => [g, i]).sort((x, y) => y[0].pop - x[0].pop).map(([g, i]) => `<tr${on === i ? ' class="on"' : ''}><td><button type="button" class="lnk" data-mreg="${i}"><i class="dot" style="background:${megaCol(i)}"></i>${esc(g.name)}</button><div class="small">${g.top.slice(0, 4).map(cn).join(' · ')}${SD && g.seed !== g.hub ? ` · seed ${cn(g.seed)}` : ''}</div></td><td class="n">${big(g.pop)}</td><td class="n">${pc1(g.gdp / GD)}</td><td class="n s">${f0(g.n)}</td></tr>`).join('');
    const sel = on != null ? (() => {
      const g = L.regions[on], mem = Object.entries(L.div ? L.node : L.cbsa).filter(([, v]) => v[0] === on).map(([k, v]) => [k, v[1], L.div ? (D.mseed.pgd.get(k) || [0])[0] : (agg('indices', 'cbsa').map.get(k) || { b: { pop: 0 } }).b.pop]).sort((x, y) => y[2] - x[2]);
      const shaky = SD ? [] : mem.filter(x => x[1] < 0.5 && x[2] >= 250000).map(x => x[0]);
      return `<h3><i class="dot" style="background:${megaCol(on)}"></i>${esc(g.name)} <span class="small">· ${f0(g.n)} CBSAs${g.rn ? ` + ${f0(g.rn)} rural counties (${big(g.rpop)} residents)` : ''}</span> <button type="button" class="lnk" data-mreg="">Show all</button></h3>
        <table class="l"><tbody><tr><td class="s">Flows that stay inside</td><td class="n s">Commuting</td><td class="n s">Migration</td><td class="n s">Patients</td></tr><tr><td class="small">share of members’ flows to and from other CBSAs</td>${['commuting', 'migration', 'patients'].map(f => `<td class="n">${g.inside[f] == null ? '—' : pc(g.inside[f])}</td>`).join('')}</tr></tbody></table>
        <table class="l"><tbody><tr><td></td><td class="s">${L.div ? 'Member CBSA or division' : 'Member CBSA'}</td><td class="n s">Residents</td>${SD ? '' : '<td class="n s">Together in</td>'}</tr>${mem.slice(0, 30).map(([k, c, pp], i) => `<tr><td class="n s">${i + 1}</td><td>${lk(k)}</td><td class="n">${big(pp)}</td>${SD ? '' : `<td class="n">${pc(c)}</td>`}</tr>`).join('')}</tbody></table>
        ${mem.length > 30 ? `<p class="note">Largest 30 of ${mem.length}.</p>` : ''}${shaky.length ? `<p class="note">Less certain members (with the group in under half of the runs): ${shaky.map(cn).join(', ')}. They sit between two megaregions.</p>` : ''}`;
    })() : '';
    return `<div class="chips"><span class="chip k">Megaregions</span><span class="chip">Commuting · migration · patients</span></div>
      <h2>Megaregions</h2>
      <p class="full">Groups of metros tied together by people’s everyday and life moves at once: where they commute, where they move house and where they go to hospital. Each CBSA belongs to at most one megaregion; counties take their CBSA’s.</p>
      ${mb}${ctl}
      <p class="note">${SD ? `With ${S.mk} ${S.mvar === 'man' ? 'districts' : 'regions'}${S.mvar === 'md5' || S.mvar === 'md10' || S.mvar === 'md20' ? (S.mk === 1 ? ' (one national region)' : S.mk < 5 ? '' : S.mk === 5 ? ' (the five mass-distance regions)' : S.mk <= 10 ? ` (round 1: ${S.mk - 5} of the 5 split)` : S.mk <= 20 ? ` (round 2: ${S.mk - 10} of the 10 split, most populous first)` : ` (round 3: ${S.mk - 20} of 10 splits, weakest first)`) : S.mvar === 'md' ? (S.mk === 1 ? ' (one national region)' : '') : S.mvar.startsWith('ph') || S.mvar.startsWith('g6') ? ` (phase ${L.step.phase}: ${(() => { const ph = L.step.phase; if (S.mvar.startsWith('g6') && ph >= 4) return ph === 4 ? 'the 18 regions reclustered on their centres of gravity' : `${S.mk - 18} of 6 gravity splits`; const P = S.mvar.startsWith('g6') ? [0, 6, 12, 18] : [0, 4, 8, 16, 32, 50]; return ph === 1 ? (S.mvar.startsWith('g6') ? 'the six starting hubs' : 'the four starting hubs') : `${S.mk - P[ph - 1]} of ${Math.min(P[ph] - P[ph - 1], 50 - P[ph - 1])} splits in this phase`; })()})` : ''}; ${L._rur ? `every lower-48 county assigned (${f0(L._rur.n)} rural counties joined by their flows), ${pc(L.pop_share)} of the population` : `every lower-48 CBSA assigned, ${pc(L.pop_share)} of the population`}` : `At this scale: ${L.regions.length} megaregions with ${pc(L.pop_share)} of the population${L._rur ? `, including ${f0(L._rur.n)} rural counties joined by their flows` : ''}`}. Of all flows between CBSAs, they keep inside ${pc(L.kept.commuting)} of commuting, ${pc(L.kept.patients)} of patient travel and ${pc(L.kept.migration)} of migration (most long-distance moves cross megaregions).</p>
      ${sel}
      <h3>${SD ? (S.mvar === 'man' ? 'Districts' : 'Regions') : 'Megaregions'} by population</h3><table class="l"><tbody><tr><td class="s">${SD ? (S.mvar === 'man' ? 'District' : 'Region') : 'Megaregion'} <span class="small">(largest metros)</span></td><td class="n s">Residents</td><td class="n s">Share of US GDP</td><td class="n s">${L.div ? 'Units' : 'CBSAs'}</td></tr>${rows}</tbody></table>
      ${plog}<h3>Method</h3><p class="note">${SD ? esc(Q['method_' + S.mvar] || Q.method) + ' Regions are named for their largest metro; the seed is shown when it differs.' + (D.mrur ? ' ' + esc(RURM) : ' White counties are outside any CBSA.') : esc(M.method) + ' Names are the two largest metros. Grey CBSAs belong to smaller groups.' + (D.mrur ? ' ' + esc(RURM) : ' White counties are outside any CBSA.') + ''}</p>`;
  }
  const S = { msc: 'standard', mreg: null, mmode: 'comm', mk: 9999, mvar: 'md20', frk: { commute: 16, freight: 16 }, pid: null, lv: 'cbsa', m: {}, sel: null, cmp: null, picking: false, pickNote: '', mode: 'areas', flows: false, topN: 150, thp: {}, tiers: new Set(['xl', 'l', 'ml', 'm', 's']), cw: { ...CW0 } };
  const TIERS = [{ id: 'xl', t: '1M+', lo: 1e6, hi: Infinity }, { id: 'l', t: '500k–1M', lo: 5e5, hi: 1e6 }, { id: 'ml', t: '250k–500k', lo: 2.5e5, hi: 5e5 }, { id: 'm', t: '50k–250k', lo: 5e4, hi: 2.5e5 }, { id: 's', t: 'Under 50k', lo: 0, hi: 5e4 }];
  const tierOf = pop => (TIERS.find(t => pop >= t.lo && pop < t.hi) || TIERS[TIERS.length - 1]).id;
  const allTiers = () => S.tiers.size === TIERS.length;
  const passA = a => allTiers() || (a && S.tiers.has(tierOf(a.b.pop)));
  function passNode(u) {
    if (allTiers()) return true;
    if (!u) return false;
    if (u.startsWith('c') && u.length === 6) { const r = D.base.rows[u.slice(1)]; return !!r && S.tiers.has(tierOf(r[2])); }
    return passA(agg(S.pid, S.lv).map.get(u));
  }
  const tierText = () => allTiers() ? '' : TIERS.filter(t => S.tiers.has(t.id)).map(t => t.t).join(', ');
  const HUB = { light: '#d99200', dark: '#c98500' }, HUB2 = { light: '#f1cf86', dark: '#7a5a17' };  // hubs of 4+ units / 2–3 units
  const LVU = { county: 'county', cbsa: 'CBSA', div: 'area', csa: 'area' };

  // Shared regionalization: each unit joins the larger hub that takes the biggest share of its flow, when the share reaches the threshold;
  // chains resolve to the final hub (hub size rises at every step). fwd: unit = flow origin (home), hub = destination; rev: unit = destination
  // (branch, plant, work site), hub = origin (headquarters, operator, contractor). tot = the unit's flow total; size = hub size test.
  const RG = {
    labor: { leg: 'Share of resident workers commuting to the top destination', data: () => D.flo, dir: 'fwd', tot: s => s[1], size: s => s[0], ths: [0.05, 0.10, 0.15, 0.20], th0: 0.10, top: 0.5, fmt: v => big(v),
      one: 'commute region', many: 'Commute regions', unit: 'resident workers', topL: 'Top destination', hubT: 'job centre', chips: ['Commuting', 'LODES 2024'],
      how: 'joins the larger job centre that draws the most of its resident workers, when that share is at least the threshold. Chains resolve to the final hub, since jobs rise at every step.',
      note: 'Top destinations come from the flows file (each unit’s ten largest outbound flows of at least 100 workers; counties eight of at least 50). Workers counted at their main job. Alaska 2016 and Michigan 2021 data.' },
    people: { leg: 'Share of domestic out-movers going to the top destination', data: () => D.mflo, load: () => ensureMFlows(), dir: 'fwd', tot: s => s[1], size: s => s[0] + s[1], ths: [0.10, 0.15, 0.20, 0.25], th0: 0.15, top: 0.5, fmt: v => big(v),
      one: 'migration shed', many: 'Migration sheds', unit: 'domestic out-movers', topL: 'Top destination', hubT: 'migration centre', chips: ['Migration', 'IRS 2022–23'],
      how: 'joins the larger migration centre (more movers in and out) that receives the most of its domestic out-movers, when that share is at least the threshold. Chains resolve to the final hub.',
      note: 'IRS county-to-county flows, filing years 2022 to 2023: people are exemptions on returns that changed county. Moves abroad and from abroad are left out. Sheds show where an area’s movers mostly go; they are not housing markets.' },
    health: { leg: 'Share of residents’ inpatient cases treated at the top hospital centre', data: () => D.gfl && D.gfl.health, load: () => ensureGFlows('health'), dir: 'fwd', tot: s => s[1] + s[2], size: s => s[0] + s[2], ths: [0.20, 0.30, 0.40, 0.50], th0: 0.30, top: 0.8, fmt: v => f0(v),
      one: 'hospital market', many: 'Hospital markets', unit: 'resident inpatient cases', topL: 'Top hospital centre', hubT: 'hospital centre', chips: ['Patient flows', 'CMS 2025'],
      how: 'joins the larger hospital centre (more inpatient cases treated) that treats the most of its residents’ inpatient cases, when that share is at least the threshold. Chains resolve to the final hub.',
      note: 'Medicare fee-for-service inpatient cases, 2025 (CMS Hospital Service Area File). Medicare Advantage stays and patients under 65 without Medicare are not in the file, and small ZIP–hospital cells are suppressed.' },
    finance: { leg: 'Share of deposits held by banks from the top outside centre', data: () => D.gfl && D.gfl.finance, load: () => ensureGFlows('finance'), dir: 'rev', tot: s => s[0] + s[2], size: s => s[1] + s[2], ths: [0.20, 0.30, 0.40, 0.50], th0: 0.30, top: 1, fmt: v => money(v * 1e6),
      one: 'banking region', many: 'Banking regions', unit: 'deposits held here', topL: 'Top outside headquarters', hubT: 'banking centre', chips: ['Deposit control', 'FDIC 2025'],
      how: 'joins the larger banking centre (more deposits controlled) whose banks hold the most of its deposits, when that share is at least the threshold. Local banks count against the pull. Chains resolve to the final hub.',
      note: 'FDIC Summary of Deposits, June 2025, each branch capped at $2B, linked to the headquarters of the bank’s holding company. National banks make New York and Charlotte draw very wide regions; a higher threshold keeps the regional banking centres.' },
    energy: { leg: 'Share of capacity run by operators from the top outside centre', data: () => D.gfl && D.gfl.energy, load: () => ensureGFlows('energy'), dir: 'rev', tot: s => s[0] + s[2], size: s => s[1] + s[2], ths: [0.30, 0.40, 0.50, 0.60], th0: 0.50, top: 1, fmt: v => f0(v) + ' MW',
      one: 'power control region', many: 'Power control regions', unit: 'generating capacity', topL: 'Top outside operator base', hubT: 'operator centre', chips: ['Power plant control', 'EIA-860 2025'],
      how: 'joins the larger operator centre (more capacity controlled) whose operators run the most of its generating capacity, when that share is at least the threshold. Chains resolve to the final hub.',
      note: 'EIA-860 2025 nameplate capacity, linked from each plant to its operator’s address. Many areas have one or two plants, so shares are often 100%; areas without plants are left out.' },
    public: { leg: 'Share of contract work done by contractors from the top outside centre', data: () => D.gfl && D.gfl.public, load: () => ensureGFlows('public'), dir: 'rev', tot: s => s[0] + s[2], size: s => s[1] + s[2], ths: [0.20, 0.30, 0.40, 0.50], th0: 0.30, top: 1, fmt: v => money(v * 1e6),
      one: 'contracting region', many: 'Contracting regions', unit: 'federal contract work done here', topL: 'Top outside contractor base', hubT: 'contracting centre', chips: ['Contract flows', 'USAspending FY2025'],
      how: 'joins the larger contracting centre (more contract work held) whose contractors do the most of the federal contract work performed there, when that share is at least the threshold. Chains resolve to the final hub.',
      note: 'USAspending.gov contract obligations, FY2025, contractor location × place of performance, for the 400 largest recipient counties (97% of contract dollars). Most places have too few outside links to join a region.' },
  };
  RG.mobility = Object.assign({}, RG.labor);   // commute regions (Talent's until 2026-12-05)
  const thOf = pid => (S.thp && S.thp[pid] != null ? S.thp[pid] : RG[pid] ? RG[pid].th0 : 0.10);
  const rgData = pid => RG[pid] && RG[pid].data();
  async function ensureRg(pid) { const G = RG[pid]; if (!G || G.data()) return; await (G.load ? G.load() : ensureFlows()); cache.clear(); }
  const D = {};       // loaded data
  let built = false;

  // ---- data ----
  // Data load on demand (2026-12-01): a pillar view waits only for the shared files and its own pillar (county file and detail);
  // the other pillars' county files, needed for the profile strip, follow in the background. The Composite and Outcomes,
  // which combine pillars, wait for what they combine.
  const SPEC = { tech: ['tech', 'counties', 'tkdet', 'detail'], infrastructure: ['infra', 'counties', 'xdet', 'detail'], tourism: ['tour', 'counties', 'tdet', 'detail'],
    industrial: ['ind', 'counties', 'ddet', 'detail'], energy: ['en', 'counties', 'edet', 'detail'], professional: ['pro', 'counties', 'prdet', 'detail'], public: ['pub', 'counties', 'pdet', 'detail'], finance: ['fin', 'counties', 'fdet', 'detail'],
    health: ['hl', 'counties', 'hdet', 'detail'], research: ['rs', 'counties', 'rsdet', 'detail'], housing: ['ho', 'counties', 'hol', 'levels'], people: ['ho', 'counties', 'hol', 'levels'], mobility: ['mob', 'counties', null, null], fiscal: ['fis', 'counties', 'fsdet', 'detail'],
    climate: ['cl', 'counties', 'cdec', 'declarations'], environment: ['env', 'counties', null, null], politics: ['pol', 'counties', null, null], religion: ['pol', 'counties', null, null], global: ['glb', 'counties', null, null], indices: ['oc', 'counties', null, null], opportunity: ['oc', 'counties', null, null], wellbeing: ['oc', 'counties', null, null] };
  const regP = id => window.Atlas.reg.pillars.find(p => p.id === id);
  const inflight = new Map();
  function once(key, fn) { if (!inflight.has(key)) inflight.set(key, fn().catch(e => { inflight.delete(key); throw e; })); return inflight.get(key); }
  async function loadP(id, withDet) {
    if (id === 'religion') id = 'politics';   // Religion shares the Politics files (split 2026-12-12), loaded once under one ID
    const sp = SPEC[id], p = regP(id); if (!sp || !p || p.status !== 'live' || !p.files) return;
    if (!D[sp[0]] && !(geoOn && D0[sp[0]])) await once(id + ':c', async () => { const x = await getJSON(p.files[sp[1]]); D[sp[0]] = x; if (geoOn) await swapIn(id, sp[0], null); });
    if (withDet && sp[2] && !D[sp[2]] && !(geoOn && D0[sp[2]])) await once(id + ':d', async () => { const x = await getJSON(p.files[sp[3]]); D[sp[2]] = sp[2] === 'cdec' ? x.counties : x; if (geoOn) await swapIn(id, null, sp[2]); });
  }
  async function ensure(pid) {
    if (!D.ct) {
      const [ct, nm, xw, base, cpiC] = await Promise.all([getJSON('data/geo/counties-2023.json'), getJSON('data/geo/names.json'), getJSON('data/geo/crosswalk.json'), getJSON('data/pillars/base/counties.json'), getJSON('data/pillars/cpi/counties.json')]);
      Object.assign(D, { ct, nm, xw: xw.counties, base, cpiC });
      D.feat = topojson.feature(ct, ct.objects.counties).features;
    }
    if (!D.lab) {  // Labor (Talent) carries the sector structure Base and the strip use
      const [lab, sec] = await Promise.all([getJSON('data/pillars/labor/counties.json'), getJSON('data/pillars/labor/sectors.json')]);
      D.lab = lab; D.sec = sec;
      if (lab.weights && lab.weights.hied) { try { D.hed = await getJSON('data/pillars/labor/higher_ed.json'); } catch (e) { D.hed = null; } }
    }
    const cpl = regP('composite'), profiles = () => once('profiles', async () => { if (!D.cdet && cpl && cpl.status === 'live' && cpl.files) { try { D.cdet = await getJSON(cpl.files.profiles); } catch (e) { } } });
    const need = pid === 'composite' ? CPIL.map(([id]) => id) : [];
    await Promise.all([SPEC[pid] ? loadP(pid, true) : null, ...need.map(id => loadP(id, false)), ...(OCV.has(pid) ? ['housing', 'climate'].map(id => loadP(id, true)) : []), ...(pid === 'people' ? [loadP('indices', false)] : []), pid === 'composite' ? profiles() : null]);
    // (review 2026-12-01) the indices' ledger and migration inputs come from one 270 KB file, not the 2.3 MB ledger and 2.3 MB flows
    if ((MOMP[pid] || pid === 'base') && !D.mom && !(geoOn && D0.mom)) await once('momentum', async () => { const x = await getJSON(MOMF.counties); D.mom = x;
      if (geoOn) { const GE = window.AtlasGeo; if (!GE.native.momentum) { try { GE.setNative('momentum', await getJSON(MOMF.units)); } catch (e) { } } D0.mom = x; D.mom = GE.unitRows('momentum', x); } }).catch(() => { });
    if (OCV.has(pid) && !D.ixin) { const f = (regP('indices').files || {}).inputs; try { D.ixin = await getJSON(f); } catch (e) { D.ixin = { core: { metros: [], divs: [], csas: [] }, mstats: {} }; } }
    cache.clear();   // drop any aggregate built before a pillar's data had arrived (deep links raced this)
    prefetch();
  }
  // the rest in the background: the other pillars' county files (profile strip, comparisons) and the metro profiles
  let pre = null;
  function prefetch() {
    if (pre) return; const cpl = regP('composite');
    pre = (async () => {
      await new Promise(r => setTimeout(r, 300));
      const ids = CPIL.map(([id]) => id).filter(id => SPEC[id]);
      await Promise.all([...ids.map(id => loadP(id, false).catch(() => { })), once('profiles', async () => { if (!D.cdet && cpl && cpl.status === 'live' && cpl.files) { try { D.cdet = await getJSON(cpl.files.profiles); } catch (e) { } } })]);
      cache.clear();
      if (S.pid && S.pid !== 'regions' && document.body.dataset.view === 'pillar') { if (S.sel) panel(); if (S.pid === 'composite') render(); }
    })();
  }
  async function ensureFReg() { if (!D.freg) { D.freg = await getJSON('data/regions/flowregions.json'); D.fregIdx = new Map(D.freg.counties.map((f, i) => [f, i])); } }
  function fregCut(src) {
    const R = D.freg[src], want = S.frk[src], k = R.ks.includes(want) ? want : R.chosen[0];
    const lab = R.labels[k], regs = R.regions[k];
    return { k, regs, of: f => { const i = D.fregIdx.get(f); return i == null ? null : lab[i]; }, perk: R.perk[k] };
  }
  async function ensureIFlows() { if (!D.iflo) { const ip = window.Atlas.reg.pillars.find(p => p.id === 'tech'); D.iflo = await getJSON(ip.files.flows); cache.clear(); } }
  async function ensureXFlows() { if (!D.xflo) { const xp = window.Atlas.reg.pillars.find(p => p.id === 'infrastructure'); D.xflo = await getJSON(xp.files.flows); } }
  async function ensureMFlows() { if (!D.mflo) { const hp = window.Atlas.reg.pillars.find(p => p.id === 'people'); D.mflo = await getJSON(hp.files.flows); } }
  async function ensureFlows() { if (!D.flo) { D.flo = await getJSON('data/pillars/labor/flows.json'); cache.clear(); } }
  // commute regions at a level: top out-commute destination per node, attach to it when it is a larger job centre
  // and draws at least the threshold share of the node's flow; chains resolve to the final hub (jobs rise along a chain)
  function regions(lv, pid = S.pid) {
    const G = RG[pid]; if (!G) pid = 'labor';
    const C = RG[pid], th = thOf(pid);
    D.reg = D.reg || {}; const ck = pid + ':' + lv + ':' + th; if (D.reg[ck]) return D.reg[ck];
    const L = C.data().levels[lv], st = L.stats, top = new Map(), rev = C.dir === 'rev';
    for (const p of L.pairs) { const u = rev ? p[1] : p[0], h = rev ? p[0] : p[1], n = p[2]; const t = top.get(u); if (!t || n > t[1]) top.set(u, [h, n]); }
    const par = new Map(), share = new Map();
    for (const [u, [d, n]] of top) {
      const T = st[u] ? C.tot(st[u]) : 0, s = T ? Math.min(1, n / T) : 0; share.set(u, s);
      if (s >= th && st[d] && C.size(st[d]) > C.size(st[u])) par.set(u, d);
    }
    const root = new Map();
    const rootOf = u => { if (root.has(u)) return root.get(u); let r = u, g = 0; while (par.has(r) && g++ < 60) r = par.get(r); root.set(u, r); return r; };
    const members = new Map();
    for (const u of Object.keys(st)) { if (!(C.tot(st[u]) > 0) && !top.has(u)) continue; const r = rootOf(u); if (!members.has(r)) members.set(r, []); members.get(r).push(u); }
    const tot = u => st[u] ? C.tot(st[u]) : 0;
    const workers = new Map([...members].map(([r, m]) => [r, m.reduce((x, u) => x + tot(u), 0)]));
    return (D.reg[ck] = { top, par, share, rootOf, members, workers, st, tot, C, th, pid });
  }
  // one area's region in words (area panels)
  function rgNote(pid, lv, k) {
    if (!RG[pid] || !rgData(pid)) return '';
    const R = regions(lv, pid), C = R.C, r = R.rootOf(k), m = R.members.get(r) || [], tp = R.top.get(k);
    if (!R.st[k]) return '';
    const lk = u => isArea(u) || lv === 'county' ? `<button type="button" class="lnk" data-k="${esc(u.replace(/^c(?=\d{5}$)/, ''))}"${u.startsWith('c') ? ' data-lv="county"' : ''}>${esc(nameOf(lv, u, true))}</button>` : esc(nameOf(lv, u, true));
    const what = r === k && m.length > 1 ? `Hub of a ${C.one} of ${m.length} ${esc(LVL[lv])} (${C.fmt(R.workers.get(r))} ${esc(C.unit)}).`
      : r !== k ? `Part of the ${C.one} around ${lk(r)} (${m.length} ${esc(LVL[lv])}).` : `Independent: no larger ${C.hubT} takes ${pc(R.th)} of its ${esc(C.unit)}.`;
    const mem = r === k && m.length > 1 ? `<p class="note">Largest members: ${m.filter(u => u !== r).sort((x, y) => R.tot(y) - R.tot(x)).slice(0, 8).map(lk).join(', ')}${m.length > 9 ? '…' : ''}</p>` : '';
    const cap = C.one[0].toUpperCase() + C.one.slice(1);
    return `<p class="note"><b>${cap}</b> (threshold ${pc(R.th)}): ${what}${tp ? ` ${C.topL}: ${lk(tp[0])}, ${pc(R.share.get(k))} of ${esc(C.unit)}.` : ''} <button type="button" class="lnk" data-m="creg">Map ${esc(C.many.toLowerCase())}</button></p>${mem}`;
  }
  async function ensureOD(states) {
    D.od = D.od || {};
    await Promise.all(states.filter(s => !D.od[s]).map(s => getJSON(`data/pillars/labor/od/${s}.json`).then(j => { D.od[s] = j; })));
  }
  // map position of a node: principal-city coordinates for areas (names.json), county centre for counties
  function lonlat(lv, k) {
    if (!k) return null;
    if (ATL(lv)) {      // a unit's centre; an area's population-weighted centre of its units
      if (lv === 'unit') { const x = D.xw[k]; return x ? [x[8], x[7]] : null; }
      D.atlLL = D.atlLL || {};
      if (!D.atlLL[lv]) { D.atlLL[lv] = new Map(); for (const [a, us] of window.AtlasGeo.members(lv)) { let w = 0, x = 0, y = 0; us.forEach(u => { const c = D.xw[u], p = (window.AtlasGeo.unit(u) || {}).pop || 0; if (c && p) { w += p; x += p * c[8]; y += p * c[7]; } }); if (w) D.atlLL[lv].set(a, [x / w, y / w]); } }
      return D.atlLL[lv].get(k) || null;
    }
    if (k.startsWith('c') && k.length === 6) { const x = D.xw[k.slice(1)]; return x ? [x[8], x[7]] : null; }
    if (lv === 'county') { const x = D.xw[k]; return x ? [x[8], x[7]] : null; }
    const n = (lv === 'csa' && D.nm.csa[k]) || (lv === 'div' && D.nm.div[k]) || D.nm.cbsa[k];
    return n && n.length >= 5 ? [n[4], n[3]] : null;
  }

  function keyOf(f, lv) {
    if (ATL(lv)) return window.AtlasGeo.keyOf(f, lv);
    const x = D.xw[f]; if (!x) return '';
    if (lv === 'county') return f;
    if (lv === 'cbsa') return x[2];
    if (lv === 'div') return x[3] || x[2];
    return x[4] || x[2];
  }
  function nodeOf(f, lv) { const k = keyOf(f, lv); return k || 'c' + f; }
  const isArea = k => k && !k.startsWith('c');
  function nameOf(lv, k, short) {
    if (ATL(lv)) return k ? window.AtlasGeo.nameOf(lv, k) : 'Outside the 113 metro areas';
    if (!k) return 'Outside CBSAs';
    if (k.startsWith('c') && k.length === 6) k = k.slice(1), lv = 'county';
    if (lv === 'county') { const x = D.xw[k]; return x ? `${x[0]}, ${D.nm.st[x[1]] || x[1]}` : k; }
    const n = (lv === 'csa' && D.nm.csa[k]) || (lv === 'div' && D.nm.div[k]) || D.nm.cbsa[k];
    return n ? (short ? n[1] : n[0]) : k;
  }
  function kindOf(lv, k) {
    if (ATL(lv)) return window.AtlasGeo.kindOf(lv, k);
    if (lv === 'county') return 'County';
    if (lv === 'csa' && D.nm.csa[k]) return 'Combined statistical area';
    if (lv === 'div' && D.nm.div[k]) return 'Metropolitan division';
    const n = D.nm.cbsa[k]; return n ? (n[2] === 'Metro' ? 'Metropolitan area' : 'Micropolitan area') : '';
  }

  // a pillar file's rows as [id, row, area, class share] at a level: a unit split between districts (geography release
  // 1.8) gives one entry per district it lies in, its values shared by each field's key (AtlasGeo.entries)
  function ents(R, lv, p) {
    if (!R || !R.rows) return [];
    if (ATL(lv)) return window.AtlasGeo.entries(R, lv, p);
    const out = [];
    for (const [f, v] of Object.entries(R.rows)) { const k = keyOf(f, lv); if (k) out.push([f, v, k, 1]); }
    return out;
  }

  // listed facilities (geography release 1.8). At the atlas levels a facility in a county of two or more blocks (pieces,
  // subareas) lies in the block or blocks data/geo/list_places.json gives it, so it is listed in the one area holding it
  // (a unit split between districts no longer lists it in each, and a county piece lists its own); elsewhere, and for a
  // facility with no location found, it belongs to its county as before. Returns its share (0-1) in area a.
  function blockArea(b, lv) {
    const AG = window.AtlasGeo; let u = b;
    while (!AG.unit(u) && u.includes('-')) u = u.slice(0, u.lastIndexOf('-'));   // a subarea's or community area's unit
    if (lv === 'unit') return u;
    const P = (lv === 'district' || lv === 'subregion') && AG.data && AG.data.parts && AG.data.parts[u];
    if (P) { const pt = P.find(p => p[2].includes(b)); if (pt) return lv === 'district' ? pt[0] : pt[1]; }
    return AG.keyOf(u, lv);
  }
  function inA(a, cset, key, name, c) {
    const P = ATL(S.lv) && D.lp && D.lp[key] && D.lp[key][name + '|' + c];
    if (!P) return cset.has(c) ? 1 : 0;
    let s = 0; for (const [b, w] of P) if (blockArea(b, S.lv) === a.k) s += w;
    return s;
  }

  // per-level aggregates, cached
  const cache = new Map();
  function agg(pid, lv) {
    const ck = pid + ':' + lv + (pid === 'composite' ? ':' + (S.recl ? 'r' : 'm') + ':' + CPIL.map(([id]) => S.cw[id]).join(',') : ''); if (cache.has(ck)) return cache.get(ck);
    const out = new Map(), bf = D.base.fields;
    const byKey = (R, p) => { const m = new Map(); for (const [f, v, k] of ents(R, lv, p)) m.set(f + '|' + k, v); return m; };
    const cpE = D.cpiC ? byKey(D.cpiC, 'cpi') : new Map(), secE = (pid === 'labor' || pid === 'base') && D.sec ? byKey(D.sec, 'sectors') : new Map();
    const add = (k, f) => {
      let a = out.get(k);
      if (!a) { a = { k, n: 0, b: Object.fromEntries(bf.map(x => [x, 0])), cp: 0, l: null, s: null, i: null, c: null, x: null, t: null, y: null, g: null, cty: [] }; out.set(k, a); }
      return a;
    };
    for (const [f, v, k, cs] of ents(D.base, lv, 'base')) {
      const a = add(k); a.n++; a.cty.push(f); bf.forEach((x, i) => { a.b[x] += v[i]; });
      const c = cpE.get(f + '|' + k); if (c) a.cp += c[0];
    }
    if (pid === 'labor' || pid === 'base') {
      const lf = D.lab.fields, ns = D.sec.sectors.length;
      for (const [f, v, k, cs] of ents(D.lab, lv, 'labor')) {
        const a = out.get(k);
        if (!a.l) { a.l = Object.fromEntries(lf.map(x => [x, 0])); a.s = new Array(ns).fill(0); }
        lf.forEach((x, i) => { a.l[x] += v[i]; });
        const sv = secE.get(f + '|' + k); if (sv) sv.forEach((x, i) => { a.s[i] += x; });
      }
    }
    if (pid === 'tech' && D.tech) {
      const nf = D.tech.fields, cls = (D.tkdet && D.tkdet.classes) || {}, pcl = (D.tkdet && !ATL(lv) && D.tkdet.patent_classes) || {};
      for (const [f, v, k, cs] of ents(D.tech, lv, 'tech')) {
        const a = out.get(k);
        if (!a.i) { a.i = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; a.pc = {}; }
        nf.forEach((x, i) => { a.i[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
        const pv = pcl[f]; if (pv) for (const [c, n] of Object.entries(pv)) a.pc[c] = (a.pc[c] || 0) + n * cs;
      }
    }
    const T = D.base.rows, US1664 = Object.values(T).reduce((s, v) => s + v[3], 0);
    if (pid === 'infrastructure' && D.infra) {
      const nf = D.infra.fields, cls = (D.xdet && D.xdet.classes) || {};
      for (const [f, v, k, cs] of ents(D.infra, lv, 'infrastructure')) {
        const a = out.get(k);
        if (!a.x) { a.x = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; }
        nf.forEach((x, i) => { a.x[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
      }
    }
    if (pid === 'composite') {
      const src = { cpi: D.cpiC, labor: D.lab, tech: D.tech, infrastructure: D.infra, tourism: D.tour, industrial: D.ind, energy: D.en, professional: D.pro, public: D.pub, finance: D.fin, health: D.hl, research: D.rs };
      const srcE = Object.fromEntries(CPIL.map(([id]) => [id, src[id] ? byKey(src[id], id) : new Map()]));
      for (const [f, , k] of ents(D.base, lv, 'base')) {
        const a = out.get(k); if (!a.q) a.q = Object.fromEntries(CPIL.map(([id]) => [id, 0]));
        for (const [id] of CPIL) { const r = srcE[id].get(f + '|' + k); if (r) a.q[id] += r[0]; }
      }
    }
    if (pid === 'finance' && D.fin) {
      const nf = D.fin.fields, cls = (D.fdet && D.fdet.classes) || {};
      for (const [f, v, k, cs] of ents(D.fin, lv, 'finance')) {
        const a = out.get(k);
        if (!a.fi) { a.fi = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; }
        nf.forEach((x, i) => { a.fi[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
      }
    }
    if ((pid === 'housing' || pid === 'people') && D.ho) {
      const nf = D.ho.fields, ad = new Set(D.ho.additive), mi = D.ho.fields.indexOf('med_age');
      for (const [f, v, k, cs] of ents(D.ho, lv, 'housing')) {
        const a = out.get(k);
        if (!a.ho) { a.ho = Object.fromEntries(nf.filter(x => ad.has(x)).map(x => [x, 0])); }
        nf.forEach((x, i) => { if (ad.has(x)) a.ho[x] += v[i]; });
        if ((lv === 'county' || lv === 'unit') && D.hol) D.hol.fields.forEach((x, j) => { a.ho[x] = v[mi + j]; });   // keyed pieces carry no medians
      }
      if (ATL(lv)) {      // atlas areas: medians from Housing's own unit file where it is built on atlas units, else none
        const NH = window.AtlasGeo.native.housing || window.AtlasGeo.native.people, NL = NH && NH.levels;
        for (const a of out.values()) if (a.ho) D.hol.fields.forEach((x, j) => { const r = NL && NL[lv] && NL[lv][a.k]; if (r) a.ho[x] = r[j]; else if (a.ho[x] === undefined) a.ho[x] = null; });
      }
      else if (lv !== 'county') for (const a of out.values()) if (a.ho) {
        const L = D.hol, r = (L[lv] && L[lv][a.k]) || L.cbsa[a.k];
        L.fields.forEach((x, j) => { a.ho[x] = r ? r[j] : null; });
      }
    }
    if (pid === 'mobility' && D.mob) {
      const nf = D.mob.fields;
      for (const [f, v, k, cs] of ents(D.mob, lv, 'mobility')) {
        const a = out.get(k);
        if (!a.mo) a.mo = Object.fromEntries(nf.map(x => [x, 0]));
        nf.forEach((x, i) => { a.mo[x] += v[i] || 0; });
      }
    }
    if (pid === 'fiscal' && D.fis) {
      const nf = D.fis.fields;
      for (const [f, v, k, cs] of ents(D.fis, lv, 'fiscal')) {
        const a = out.get(k);
        if (!a.fs) a.fs = Object.fromEntries(nf.map(x => [x, 0]));
        nf.forEach((x, i) => { a.fs[x] += v[i] || 0; });
      }
    }
    if (pid === 'environment' && D.env) {   // Environment & Nature (2026-12-07): its own county and unit files; monitored counties counted once
      const nf = D.env.fields, iaq = nf.indexOf('aq_n');
      for (const [f, v, k, cs] of ents(D.env, lv, 'environment')) {
        const a = out.get(k);
        if (!a.ev) { a.ev = Object.fromEntries(nf.map(x => [x, 0])); a.aqc = new Set(); }
        nf.forEach((x, i) => { a.ev[x] += v[i] || 0; });
        const uc = geoOn && window.AtlasGeo.unit(f) ? window.AtlasGeo.unit(f).county : f;
        if (v[iaq] > 0) a.aqc.add(uc); a.ev.aq_n = a.aqc.size;
      }
    }
    if ((pid === 'politics' || pid === 'religion') && D.pol) {   // Politics and Religion (2026-12-07; two views from 2026-12-12, one file): votes, citizens and adherents, all added
      const nf = D.pol.fields, T = D.pol.totals || {};
      if (!D.pol._pruned) {   // a file built without 2024 precincts or the Religion Census: those measures are left out of the list
        D.pol._pruned = true; const drop = new Set([...(T.t24 > 0 ? [] : ['mg24', 'sw24', 'oth24', 'to24']), ...(T.rel_adh > 0 ? [] : ['adh', 'evan', 'cath', 'mprt', 'bprt', 'lds', 'jew', 'mus', 'cngpc'])]);
        MEAS.politics = MEAS.politics.filter(x => !drop.has(x.k)); MEAS.religion = MEAS.religion.filter(x => !drop.has(x.k));
      }
      for (const [f, v, k, cs] of ents(D.pol, lv, 'politics')) {
        const a = out.get(k);
        if (!a.po) a.po = Object.fromEntries(nf.map(x => [x, 0]));
        nf.forEach((x, i) => { a.po[x] += v[i] || 0; });
      }
    }
    if (pid === 'base' && D.mom) {   // release B: the ten pillars' jobs, 2019 and 2025, and the jobs filled for suppression
      const nf = D.mom.fields, ix = MGP.map(p => ['j19', 'j25', 'f19', 'f25'].map(x => nf.indexOf(p + '_' + x)));
      for (const [f, v, k] of ents(D.mom, lv, 'momentum')) {
        const a = out.get(k); if (!a) continue;
        if (!a.mgv) a.mgv = Object.fromEntries(MGP.map(p => [p, [0, 0, 0, 0]]));
        MGP.forEach((p, j) => ix[j].forEach((i, q) => { a.mgv[p][q] += v[i] || 0; }));
      }
    }
    if (MOMP[pid] && D.mom) {   // Stage G: the pillar's own industries in 2019 and 2025
      const nf = D.mom.fields, ix = ['j19', 'j25', 'w19', 'w25', 'f19', 'f25'].map(x => nf.indexOf(pid + '_' + x));
      for (const [f, v, k] of ents(D.mom, lv, 'momentum')) {
        const a = out.get(k); if (!a) continue;
        if (!a.mmt) a.mmt = [0, 0, 0, 0, 0, 0];
        ix.forEach((i, j) => { a.mmt[j] += v[i] || 0; });
      }
    }
    if (pid === 'global' && D.glb) {   // Global connections (Stage D, 2026-12-12): airports and campuses placed at their points, all added
      const nf = D.glb.fields;
      for (const [f, v, k, cs] of ents(D.glb, lv, 'global')) {
        const a = out.get(k);
        if (!a.gl) a.gl = Object.fromEntries(nf.map(x => [x, 0]));
        nf.forEach((x, i) => { a.gl[x] += v[i] || 0; });
      }
    }
    if (pid === 'climate' && D.cl) {
      const nf = D.cl.fields, iaq = nf.indexOf('aq_n');
      for (const [f, v, k, cs] of ents(D.cl, lv, 'climate')) {
        const a = out.get(k);
        if (!a.cl) { a.cl = Object.fromEntries(nf.map(x => [x, 0])); a.dset = new Set(); a.aqc = new Set(); }
        nf.forEach((x, i) => { a.cl[x] += v[i]; });
        const uc = geoOn && window.AtlasGeo.unit(f) ? window.AtlasGeo.unit(f).county : f;   // the county of an atlas unit
        if (v[iaq] > 0) { a.aqc.add(uc); a.cl.aq_n = a.aqc.size; }   // monitored counties: distinct counties, not piece shares
        // declarations are made for whole counties: a piece of a split county takes its county's
        ((D.cdec && (D.cdec[f] || D.cdec[uc])) || []).forEach(d => a.dset.add(d));
      }
    }
    if ((OCV.has(pid) || pid === 'people') && D.oc) {     // Outcomes & Opportunity (People & Migration: its settlement and USDA types): numerators and denominators, added
      const nf = D.oc.fields;
      for (const [f, v, k, cs] of ents(D.oc, lv, 'outcomes')) {
        const a = out.get(k);
        if (!a.oc) a.oc = Object.fromEntries(nf.map(x => [x, 0]));
        nf.forEach((x, i) => { a.oc[x] += v[i]; });
      }
    }
    if (pid === 'cpi' && D.cpiC) {
      const nf = D.cpiC.fields;
      for (const [f, v, k, cs] of ents(D.cpiC, lv, 'cpi')) {
        const a = out.get(k); if (!a) continue;
        if (!a.cx) a.cx = Object.fromEntries(nf.map(x => [x, 0]));
        nf.forEach((x, i) => { a.cx[x] += v[i]; });
      }
    }
    if (pid === 'research' && D.rs) {
      const nf = D.rs.fields, cls = (D.rsdet && D.rsdet.classes) || {};
      for (const [f, v, k, cs] of ents(D.rs, lv, 'research')) {
        const a = out.get(k);
        if (!a.ur) { a.ur = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; }
        nf.forEach((x, i) => { a.ur[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
      }
    }
    if (pid === 'health' && D.hl) {
      const nf = D.hl.fields, cls = (D.hdet && D.hdet.classes) || {};
      for (const [f, v, k, cs] of ents(D.hl, lv, 'health')) {
        const a = out.get(k);
        if (!a.he) { a.he = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; }
        nf.forEach((x, i) => { a.he[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
      }
    }
    if (pid === 'public' && D.pub) {
      const nf = D.pub.fields, cls = (D.pdet && D.pdet.classes) || {};
      for (const [f, v, k, cs] of ents(D.pub, lv, 'public')) {
        const a = out.get(k);
        if (!a.g) { a.g = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; }
        nf.forEach((x, i) => { a.g[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
      }
    }
    if (pid === 'industrial' && D.ind) {
      const nf = D.ind.fields, cls = (D.ddet && D.ddet.classes) || {};
      for (const [f, v, k, cs] of ents(D.ind, lv, 'industrial')) {
        const a = out.get(k);
        if (!a.y) { a.y = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; }
        nf.forEach((x, i) => { a.y[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
      }
    }
    if (pid === 'professional' && D.pro) {
      const nf = D.pro.fields, cls = (D.prdet && D.prdet.classes) || {};
      for (const [f, v, k, cs] of ents(D.pro, lv, 'professional')) {
        const a = out.get(k);
        if (!a.pr) { a.pr = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; }
        nf.forEach((x, i) => { a.pr[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
      }
    }
    if (pid === 'energy' && D.en) {
      const nf = D.en.fields;
      for (const [f, v, k, cs] of ents(D.en, lv, 'energy')) {
        const a = out.get(k);
        if (!a.en) a.en = Object.fromEntries(nf.map(x => [x, 0]));
        nf.forEach((x, i) => { a.en[x] += v[i]; });
      }
    }
    if (pid === 'tourism' && D.tour) {
      const nf = D.tour.fields, cls = (D.tdet && D.tdet.classes) || {};
      for (const [f, v, k, cs] of ents(D.tour, lv, 'tourism')) {
        const a = out.get(k);
        if (!a.t) { a.t = Object.fromEntries(nf.map(x => [x, 0])); a.c = {}; }
        nf.forEach((x, i) => { a.t[x] += v[i]; });
        const cv = cls[f]; if (cv) for (const [c, n] of Object.entries(cv)) a.c[c] = (a.c[c] || 0) + n * cs;
      }
    }
    const USJ = D.tech ? D.tech.totals.jobs : 1, USP = D.infra ? D.infra.totals.pop : D.tour ? D.tour.totals.pop : 1;
    const mx = d3.max([...out.values()], a => pid === 'tech' ? (a.i ? a.i.pts : 0) : pid === 'infrastructure' ? (a.x ? a.x.pts : 0) : pid === 'tourism' ? (a.t ? a.t.pts : 0) : pid === 'industrial' ? (a.y ? a.y.pts : 0) : pid === 'energy' ? (a.en ? a.en.pts : 0) : pid === 'professional' ? (a.pr ? a.pr.pts : 0) : pid === 'public' ? (a.g ? a.g.pts : 0) : pid === 'finance' ? (a.fi ? a.fi.pts : 0) : pid === 'health' ? (a.he ? a.he.pts : 0) : pid === 'research' ? (a.ur ? a.ur.pts : 0) : pid === 'cpi' ? (a.cx ? a.cx.cp : 0) : pid === 'composite' ? (a.q ? d3.sum(CPIL, ([id]) => S.cw[id] * a.q[id]) / (cwSum() || 1) : 0) : a.l ? a.l.pts : 0) || 1;
    const IXM = OCV.has(pid) ? indexMap(lv) : null;
    for (const a of out.values()) {
      const b = a.b, m = {};
      m.gdp = b.gdp; m.pi = b.pi; m.pop = b.pop; m.jobs = b.jobs;
      m.gpj = b.jobs25 > 0 ? b.gdp * 1e6 / b.jobs25 : b.jobs > 0 ? b.gdp * 1e6 / b.jobs : null; m.pic = b.pop2025 > 0 ? b.pi * 1e6 / b.pop2025 : b.pop > 0 ? b.pi * 1e6 / b.pop : null;   // matching years (BEA 2025, 2026-12-02)
      if (b.jobs24 != null) { const g = (x, y) => y > 0 && x > 0 ? x / y - 1 : null;
        m.jg1 = g(b.jobs25, b.jobs24); m.jg6 = g(b.jobs25, b.jobs19); m.gg1 = g(b.rgdp2025, b.rgdp2024); m.gg5 = g(b.rgdp2025, b.rgdp2019); m.ig5 = g(b.pi2025, b.pi2019);   // gg5, ig5: 2019-25 (keys kept for links)
        m.wg1 = b.jobs24 > 0 && b.jobs25 > 0 ? g(b.wages25 / b.jobs25, b.wages24 / b.jobs24) : null;
        m.rpc = b.pop2025 > 0 ? b.rpi2025 * 1e3 / b.pop2025 : null; m.rpp = b.rpi2025 > 0 ? 100 * b.pi2025 / b.rpi2025 : null; }
      if (pid === 'base' && a.mgv && D.mom) {
        const T = D.mom.totals; let n19 = 0, n25 = 0; for (const p of MGP) { n19 += T[p + '_j19']; n25 += T[p + '_j25']; }
        a.mgx = mgOf(a.mgv, n25 / n19 - 1); m.mg = a.mgx ? a.mgx.i : null;
      }
      if (a.l) {
        const l = a.l; m.pts = l.pts; LAB_COMP.forEach(([k]) => { m[k] = l[k]; });
        m.int = b.pop1664 > 0 ? (l.pts / 1000) / (b.pop1664 / US1664) : null;
        const s = d3.sum(a.s); m.es = s > 0 ? s * s / d3.sum(a.s, x => x * x) : null;
        m.rel = l.pts > 0 ? 1 - (l.alloc + l.fill) / l.pts : null;
        m.pay = b.jobs25 > 0 ? b.wages25 / b.jobs25 : null; m.ba = b.ad25 > 0 ? l.ba25 / b.ad25 : null;   // pay from Economic Base (regroup)
        m.ix = 100 * Math.log1p(l.pts) / Math.log1p(mx);
      }
      if (a.q) {
        const q = a.q, W = cwSum() || 1, USPOP = D.base._pop || (D.base._pop = Object.values(D.base.rows).reduce((s, v) => s + v[2], 0));
        CPIL.forEach(([id, , k]) => { m[k] = q[id]; });
        m.pts = d3.sum(CPIL, ([id]) => S.cw[id] * q[id]) / W;
        m.int = b.pop > 0 ? (m.pts / 1000) / (b.pop / USPOP) : null;
        const e = 1000 * b.pop / USPOP; let best = -1, bv = -Infinity;
        CPIL.forEach(([id], i) => { if (S.cw[id] > 0) { const v = (q[id] + 1) / (e + 1); if (v > bv) { bv = v; best = i; } } });
        m.lead = best >= 0 ? best : null;
        const pr_ = profRow(lv, a.k); m.prof = pr_ ? pr_[0] : null;
        m.sub = pr_ && D.cdet.profiles[0].subtypes ? pr_[pr_.length - 1] : null;
        m.ix = 100 * Math.log1p(m.pts) / Math.log1p(mx || 1);
      }
      if (a.fi) { const _r = (x, y) => y > 0 ? x / y : null; m.hqj = _r(a.fi.hq_assets * 1e6, a.fi.jobs);
        if (a.fi.s7_n != null) { m.sbapc = _r(a.fi.s7_amt + a.fi.s5_amt, a.fi.pop); m.sbak = a.fi.pop > 0 ? 1e4 * (a.fi.s7_n + a.fi.s5_n) / a.fi.pop : null; m.sbsm = a.fi.s7_n >= 5 ? a.fi.s7_sm / a.fi.s7_n : null; }
        const n = a.fi, USJ3 = D.fin.totals.jobs; m.pts = n.pts; FIN_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.jobs > 0 ? (n.pts / 1000) / (n.jobs / USJ3) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rel = n.pts > 0 ? 1 - (n.alloc + n.fill) / n.pts : null;
        m.fsh = n.jobs > 0 ? n.finjobs / n.jobs : null; m.dpc = n.pop > 0 ? n.dep_booked * 1e6 / n.pop : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.ho) {
        const n = a.ho, r = (x, y) => y > 0 ? x / y : null;
        m.pop25 = n.pop25; m.pch = r(n.pop25 - n.pop20, n.pop20); m.pch1 = r(n.pop25 - n.pop24, n.pop24);
        m.nat = r(n.births - n.deaths, n.pop20); m.dmig = r(n.dommig, n.pop20); m.imig = r(n.intmig, n.pop20);
        m.medage = n.med_age; m.u18 = r(n.u18, n.acs_pop); m.a2544 = r(n.a2544, n.acs_pop); m.a65 = r(n.a65p, n.acs_pop);
        m.fbs = r(n.fb, n.fb_u); const gs = [n.hisp, n.wnh, n.bnh, n.anh, n.onh], gt = d3.sum(gs); m.divx = gt > 0 ? 1 - d3.sum(gs, x => (x / gt) ** 2) : null;
        m.inc = n.med_inc; m.pov = r(n.pov, n.pov_u); m.val = n.med_val; m.rentm = n.med_rent; m.vti = n.med_val && n.med_inc ? n.med_val / n.med_inc : null;
        m.burd = r(n.burd, n.burd_u); m.ownr = r(n.own, n.own + n.rent); m.vac = r(n.vac, n.hu);
        m.prm = n.pop25 > 0 ? 1000 * n.permits / n.pop25 : null; m.prm5 = r(n.permits5, n.permits);
        m.hpi5 = r(n.hpi_w5, n.hpi_n); m.hpi1 = r(n.hpi_w1, n.hpi_n);
        if (n.hm_app != null) { m.hmo = n.hh > 0 ? 1000 * n.hm_orig / n.hh : null; m.hmden = r(n.hm_den, n.hm_app); m.hmavg = n.hm_orig > 0 ? n.hm_amt / n.hm_orig : null; }
      }
      if (a.cl) {
        const n = a.cl, r = (x, y) => y > 0 ? x / y : null, P = b.pop;
        m.risk = r(n.risk_w, n.nri_p); m.sovi = r(n.sovi_w, n.nri_p); m.resl = r(n.resl_w, n.nri_p);
        m.ealpc = r(n.eal, P); m.ealr = n.bval > 0 ? 1000 * n.eal / n.bval : null;
        m.e_hrcn = r(n.eal_hrcn, P); m.e_fld = r(n.eal_ifld + n.eal_cfld, P); m.e_wfir = r(n.eal_wfir, P); m.e_hwav = r(n.eal_hwav, P); m.e_trnd = r(n.eal_trnd + n.eal_swnd + n.eal_hail, P); m.e_erqk = r(n.eal_erqk, P);
        m.decl = a.dset ? a.dset.size : null; const fpOk = n.sfha_str > 0 && n.nfip_sfha <= n.sfha_str;   // FEMA's floodplain counts are missing for some counties (all of New York City) and below their own floodplain policies in others
        m.sfha = fpOk ? r(n.sfha_str, n.res_str) : null; m.nfipr = fpOk ? r(n.nfip_sfha, n.sfha_str) : null;
        m.jul = r(n.jul_w, n.cl_p); m.jan = r(n.jan_w, n.cl_p); m.pcp = r(n.pcp_w, n.cl_p); m.cdd = r(n.cdd_w, n.dd_p); m.hdd = r(n.hdd_w, n.dd_p); m.warm = r(n.warm_w, n.warm_p);
        m.aqi = r(n.aqi_w, n.aq_p); m.usg = r(n.usg_w, n.aq_p);
        if (n.pm_p != null) { m.pm25 = r(n.pm_w, n.pm_p); m.nfc = n.hu > 0 ? 1000 * n.nfc_n / n.hu : null; m.nfp = n.hu > 0 ? n.nfc_paid / n.hu : null; }
        m.ghgpc = r(n.ghg, P); m.renw = r(n.gen_ren, n.gen); m.cfree = r(n.gen_cf, n.gen); m.pop = P;
      }
      if (a.ev) {
        const n = a.ev, r = (x, y) => y > 0 ? x / y : null, P = b.pop;
        m.aqi = r(n.aqi_w, n.aq_p); m.usg = r(n.usg_w, n.aq_p); m.pm25 = r(n.pm_w, n.pm_p);
        m.ghgpc = r(n.ghg, P); m.renw = r(n.gen_ren, n.gen); m.cfree = r(n.gen_cf, n.gen); m.pop = P;
        m.tri = r(n.tri_lb, n.pop); m.npl = n.npl_n; m.nplpc = n.pop > 0 ? 1e5 * n.npl_n / n.pop : null; m.hbv = r(n.hbv_pop, n.cws_pop);
        m.pad = n.area_km2 > 0 ? Math.min(1, n.pad_km2 / n.area_km2) : null; m.pad12 = n.area_km2 > 0 ? Math.min(1, n.pad12_km2 / n.area_km2) : null;
        m.tcc = r(n.tcc_km2, n.tcc_base); m.lfor = r(n.lc_for, n.lc_km2); m.lwet = r(n.lc_wet, n.lc_km2); m.lag = r(n.lc_ag, n.lc_km2); m.ldev = r(n.lc_dev, n.lc_km2); m.lopen = r(n.lc_open, n.lc_km2);
      }
      if (a.mmt) { const [j19, j25, w19, w25, f19, f25] = a.mmt, ok = j19 >= 200 && j25 >= 200 && f19 <= 0.5 * j19 && f25 <= 0.5 * j25;   // growth resting mostly on filled cells is left out
        m.mjg = ok ? j25 / j19 - 1 : null; m.mpg = ok && w19 > 0 ? (w25 / j25) / (w19 / j19) - 1 : null; }
      if (a.gl) {
        const n = a.gl, r = (x, y) => y > 0 ? x / y : null;
        m.ipax = n.ipax; m.ipaxpc = r(n.ipax, n.pop); m.istu = n.istu; m.istus = r(n.istu, n.stu); m.istupc = n.pop > 0 ? 1000 * n.istu / n.pop : null; m.pop = n.pop;
      }
      if (a.po) {
        const n = a.po, r = (x, y) => y > 0 ? x / y : null;
        m.mg24 = r(n.d24 - n.r24, n.t24); m.mg20 = r(n.d20 - n.r20, n.t20); m.mg16 = r(n.d16 - n.r16, n.t16);
        m.sw24 = m.mg24 != null && m.mg20 != null ? m.mg24 - m.mg20 : null; m.sw20 = m.mg20 != null && m.mg16 != null ? m.mg20 - m.mg16 : null;
        m.oth24 = r(n.t24 - n.d24 - n.r24, n.t24); m.to24 = n.t24 > 0 ? r(n.t24, n.cvap) : null; m.to20 = n.t20 > 0 ? r(n.t20, n.cvap) : null;
        m.adh = r(n.rel_adh, n.pop); m.evan = r(n.rel_evan, n.pop); m.cath = r(n.rel_cath, n.pop); m.mprt = r(n.rel_mprt, n.pop); m.bprt = r(n.rel_bprt, n.pop);
        m.lds = r(n.rel_lds, n.pop); m.jew = r(n.rel_jew, n.pop); m.mus = r(n.rel_mus, n.pop); m.cngpc = n.pop > 0 ? 1e4 * n.rel_cng / n.pop : null;
        if (!(n.rel_adh > 0)) ['adh', 'evan', 'cath', 'mprt', 'bprt', 'lds', 'jew', 'mus', 'cngpc'].forEach(x => { m[x] = null; });
        if (m.pop == null) m.pop = b.pop;
      }
      if (a.fs) {
        const n = a.fs, r = (x, y) => y > 0 ? x / y : null, pr = x => n.pop22 > 0 ? x * 1000 / n.pop22 : null;
        m.fx_tpc = pr(n.tax); m.fx_ppc = pr(n.tax_prop); m.fx_psh = r(n.tax_prop, n.tax); m.fx_ssh = r(n.tax_gsales + n.tax_ssales, n.tax); m.fx_ish = r(n.tax_inc, n.tax);
        m.fx_rpc = pr(n.rev_gen); m.fx_aid = r(n.aid_state + n.aid_fed, n.rev_gen); m.fx_epc = pr(n.exp_gen); m.fx_k12 = pr(n.x_k12); m.fx_k12s = r(n.x_k12, n.exp_gen);
        m.fx_safe = pr(n.x_police + n.x_fire + n.x_correction); m.fx_hwy = pr(n.x_highway); m.fx_hh = pr(n.x_hospital + n.x_health); m.fx_soc = pr(n.x_welfare + n.x_housing);
        m.fx_cap = r(n.cap_gen, n.exp_gen); m.fx_dpc = pr(n.debt_lt); m.fx_dch = n.debt_lt_beg > 0 ? n.debt_lt / n.debt_lt_beg - 1 : null; m.fx_int = r(n.x_interest, n.rev_gen);
        m.fx_upc = pr(n.rev_util); m.fx_gov = n.pop22 > 0 ? (n.n_county + n.n_muni + n.n_town + n.n_special + n.n_school) * 1e4 / n.pop22 : null;
      }
      if (a.mo) {
        const n = a.mo, r = (x, y) => y > 0 ? x / y : null;
        m.wfh = r(n.wfh, n.workers); m.drv = r(n.drove, n.workers); m.carp = r(n.carpool, n.workers); m.trn = r(n.transit, n.workers); m.wlk = r(n.walk + n.bike, n.workers);
        m.mins = r(n.travel_min, n.commuters); m.l60 = r(n.long60, n.c_base); m.nov = r(n.hh_noveh, n.hh_veh); m.tpc = r(n.upt, n.pop); m.dens = r(n.pop, n.land); m.jpr = r(n.jobs, n.pop);
        const sts = ST_K.map(k => n['st_' + k] || 0), stt = d3.sum(sts); m.settle = stt > 0 ? sts.indexOf(d3.max(sts)) : null; m._st = stt > 0 ? sts.map(x => x / stt) : null;
        m.urb = stt > 0 ? (n.st_urban + n.st_dense_suburb) / stt : null;
      }
      if (a.oc) {
        const n = a.oc, r = (x, y) => y > 0 ? x / y : null;
        m.pov = r(n.pov, n.pov_u); m.kpov = r(n.kpov, n.kpov_u); m.trsh = r(n.trans, n.pi); m.pemp = r(n.pa_emp, n.pa_pop);
        m.lfp = r(n.lf, n.p16); m.unemp = r(n.unemp, n.clf); m.bach = r(n.ba, n.p25); m.le = r(n.le_s, n.le_w); m.mob = r(n.mob_s, n.mob_w);
        m.unins = r(n.unins, n.ins_u); m.rburd = r(n.burd, n.rent_u); m.oburd = r(n.oburd, n.own_u); m.idle = r(n.y_idle, n.y_pop); m.ec = r(n.ec_s, n.ec_w);
        m.ypll = r(n.pd_s, n.pd_w); m.od = r(n.od_s, n.od_w); m.sui = r(n.su_s, n.su_w); m.lfa = r(n.fa_la, n.fa_pop);
        m.hpsa = n.hp_pop != null ? r(n.hp_in, n.hp_pop) : null; m.svi1 = r(n.svi1_s, n.svi_w); m.svi2 = r(n.svi2_s, n.svi_w); m.svi4 = r(n.svi4_s, n.svi_w);
        m.gini = giniOf(n); m.lt25 = r(n.lt25, n.hh_u); m.ge200 = r(n.ge200, n.hh_u);
        m.obes = r(n.pl_obes, n.pl_ad); m.diab = r(n.pl_diab, n.pl_ad); m.smok = r(n.pl_smok, n.pl_ad); m.mhlth = r(n.pl_mhlth, n.pl_ad); m.dep = r(n.pl_dep, n.pl_ad); m.ghlth = r(n.pl_ghlth, n.pl_ad);
        const sts = ST_K.map(k => n['st_' + k] || 0), stt = d3.sum(sts); m.settle = stt > 0 ? sts.indexOf(d3.max(sts)) : null; m._st = stt > 0 ? sts.map(x => x / stt) : null;
        if ('et_nonsp' in n) {   // ERS types (residents of counties of each type)
          const P = n.pop || 0, es = ERS_K.map(k => n['et_' + k] || 0), dep = es.slice(0, 5), md = d3.max(dep);
          const over = d3.range(5).filter(i => dep[i] > 0.5 * P); m.ers = P > 0 ? (over.length > 1 ? 6 : over.length ? over[0] : 5) : null;
          const rs = d3.range(1, 10).map(k => n['ru' + k] || 0), rt = d3.sum(rs); m.rucc = rt > 0 ? rs.indexOf(d3.max(rs)) : null;
          m.e_pov = P > 0 ? n.ep_pov / P : null; m.e_loss = P > 0 ? n.ep_poploss / P : null; m.e_lowemp = P > 0 ? n.ep_lowemp / P : null; m.e_retire = P > 0 ? n.ep_retire / P : null;
        }
      }
      if (pid === 'cpi') {
        const n = a.cx || { cp: 0, hp: 0, dp: 0, ss: 0, co: 0 }, USPC = D.base._pop || (D.base._pop = Object.values(D.base.rows).reduce((s, v) => s + v[2], 0));
        m.pts = n.cp; m.dp = n.dp; m.hp = n.hp; m.co = n.co; m.ss = n.ss; m.nc = n.dp - n.cp;
        const CL = D.cpiC && D.cpiC.co_levels;   // companies are counted once per CBSA, division or CSA (not the sum of their counties)
        if (CL && (lv === 'cbsa' || lv === 'div' || lv === 'csa')) { const t = (CL[lv] || {})[a.k] ?? (lv === 'csa' ? (CL.cbsa || {})[a.k] : undefined); if (t != null) m.co = t; }
        m.int = b.pop > 0 ? (n.cp / 1000) / (b.pop / USPC) : null;
        m.ix = 100 * Math.log1p(n.cp) / Math.log1p(mx);
      }
      if (a.ur) {
        const n = a.ur, USP5 = D.rs.totals.pop; m.pts = n.pts; RS_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.pop > 0 ? (n.pts / 1000) / (n.pop / USP5) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rdpc = n.pop > 0 ? n.rd_raw / n.pop : null; m.npc = n.pop > 0 ? n.np / n.pop : null;
        m.hesh = n.jobs > 0 ? n.hejobs / n.jobs : null; m.spk = n.pop > 0 ? 1000 * n.enr / n.pop : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.he) { const _r = (x, y) => y > 0 ? x / y : null; m.mtc = a.he.majteach; m.lss = _r(a.he.lsjobs, a.he.jobs);
        const n = a.he, USP4 = D.hl.totals.pop; m.pts = n.pts; HLTH_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.pop > 0 ? (n.pts / 1000) / (n.pop / USP4) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rel = n.pts > 0 ? 1 - (n.alloc + n.fill) / n.pts : null;
        m.hsh = n.jobs > 0 ? n.carejobs / n.jobs : null; m.ppk = n.phys != null && n.pop > 0 ? 1000 * n.phys / n.pop : null; m.bpk = n.pop > 0 ? n.beds * 1000 / n.pop : null; m.nrs = n.stays > 0 ? n.stays_nr / n.stays : null; m.rjk = n.pop > 0 ? 1000 * n.regjobs / n.pop : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.g) { const _r = (x, y) => y > 0 ? x / y : null; m.fpk = _r(1000 * a.g.fedjobs, a.g.pop); m.mpk = _r(1000 * a.g.mil, a.g.pop);
        const n = a.g, USP3 = D.pub.totals.pop; m.pts = n.pts; PUB_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.pop > 0 ? (n.pts / 1000) / (n.pop / USP3) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rel = n.pts > 0 ? 1 - (n.alloc + n.fill) / n.pts : null;
        m.gsh = n.jobs > 0 ? (n.fedjobs + (n.fed_hosp || 0) + n.postal + n.statejobs + (n.state_ex || 0) + n.localjobs) / n.jobs : null; m.cpc = n.pop > 0 ? n.contracts * 1e6 / n.pop : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.pr) { const n = a.pr; m.pts = n.pts; PRO_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.jobs > 0 ? (n.pts / 1000) / (n.jobs / D.pro.totals.jobs) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rel = n.pts > 0 ? 1 - (n.alloc + n.fill) / n.pts : null;
        m.psh = n.jobs > 0 ? n.profjobs / n.jobs : null; m.ppj = n.profjobs >= 100 ? n.profpay / n.profjobs : null; m.rpk = n.pop > 0 ? 1000 * n.regjobs / n.pop : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.en) { const _r = (x, y) => y > 0 ? x / y : null, n = a.en; m.cmw = n.bo_mw != null ? _r(1000 * n.bo_mw, n.jobs) : null; m.cbs = n.bo_mw ? _r(n.build_mw, n.bo_mw) : null;
        m.pts = n.pts; EN_COMP.forEach(([k]) => { m[k] = n[k]; }); m.int = n.jobs > 0 ? (n.pts / 1000) / (n.jobs / D.en.totals.jobs) : null;
        m.xsh = n.jobs > 0 && n.minjobs != null ? n.minjobs / n.jobs : null; m.ogv = n.pop > 0 && n.og_val != null ? n.og_val * 1e6 / n.pop : null;
        if (n.pl_mw != null) { m.plmw = n.pl_mw; m.plgas = n.pl_gas; m.rtmw = n.rt_mw; m.plcl = _r(n.pl_sun + n.pl_wnd + n.pl_bat, n.pl_mw); m.plbs = _r(n.pl_bld, n.pl_mw); }
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.y) {
        const n = a.y, USJ2 = D.ind.totals.jobs; m.pts = n.pts; IND_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.jobs > 0 ? (n.pts / 1000) / (n.jobs / USJ2) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rel = n.pts > 0 ? 1 - (n.alloc + n.fill) / n.pts : null;
        m.msh = n.jobs > 0 ? n.mjobs / n.jobs : null; m.mgj = n.mjobs >= 100 ? n.mgdp * 1e6 / n.mjobs : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.t) { const _r = (x, y) => y > 0 ? x / y : null; m.crs = a.t.crea != null ? _r(a.t.crea, a.t.jobs) : null;
        const n = a.t; m.pts = n.pts; TOUR_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.pop > 0 ? (n.pts / 1000) / (n.pop / USP) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rel = n.pts > 0 ? 1 - (n.alloc + n.fill) / n.pts : null;
        m.lpk = n.pop > 0 ? 1e3 * n.lodge / n.pop : null; m.shp = n.pop > 0 ? 100 * n.home / n.pop : null; m.vpr = n.pop > 0 ? n.visits / n.pop : null; m.tpr = n.pop > 0 ? n.parkatt / n.pop : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.x) {
        const n = a.x; m.pts = n.pts; INFRA_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.pop > 0 ? (n.pts / 1000) / (n.pop / USP) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rel = n.pts > 0 ? 1 - (n.alloc + n.fill) / n.pts : null;
        m.epr = n.pop > 0 ? n.enpl / n.pop : null; m.lsh = n.jobs > 0 ? n.logjobs / n.jobs : null;
        m.tpc = n.pop > 0 ? 1e3 * n.frt_ktons / n.pop : null; m.bbr = n.hh > 0 ? n.bbhh / n.hh : null; m.m5g = n.area > 0 ? n.m5g / n.area : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (a.i) {
        const n = a.i; m.pts = n.pts; TECH_COMP.forEach(([k]) => { m[k] = n[k]; });
        m.int = n.jobs > 0 ? (n.pts / 1000) / (n.jobs / USJ) : null;
        const cs = Object.values(a.c || {}), s = d3.sum(cs); m.es = s > 0 ? s * s / d3.sum(cs, x => x * x) : null;
        m.rel = n.pts > 0 ? 1 - (n.alloc + n.fill) / n.pts : null;
        m.tsh = n.jobs > 0 ? n.techjobs / n.jobs : null; m.tpj = n.techjobs >= 100 ? n.techpay / n.techjobs : null;
        m.ppj = n.jobs > 0 && D.tech.totals.patents > 0 ? 1e4 * n.patents / n.jobs : null;
        const ist = D.iflo && D.iflo.levels[lv] && D.iflo.levels[lv].stats[a.k];
        m.rbs = ist && ist[0] >= 50 ? ist[2] / ist[0] : null; m.icr = ist && ist[0] >= 50 ? ist[3] / ist[0] : null;
        m.ix = 100 * Math.log1p(n.pts) / Math.log1p(mx);
      }
      if (D.flo) {
        const st = D.flo.levels[lv].stats[a.k];
        if (st) { m.jfr = st[0] ? st[2] / st[0] : null; m.rwh = st[1] ? st[2] / st[1] : null; }
        if (pid === 'labor') { const R = regions(lv, 'labor'); m.creg = R.share.has(a.k) ? R.share.get(a.k) : null; }
      }
      if (pid !== 'labor' && RG[pid] && rgData(pid)) { const R = regions(lv, pid); m.creg = R.share.has(a.k) ? R.share.get(a.k) : null; }
      if (IXM) Object.assign(m, IXM.get(a.k) || {});
      a.m = m;
    }
    // leading pillar, standardized (2026-12-01, pillar review): the raw largest (points + 1) / (expected + 1) mostly picked the
    // pillars whose intensities are most spread out (Industrial led 351 CBSAs, Talent 11); each pillar's log shrunk intensity is
    // now a z-score among the areas at this level, and the area leads in the pillar with the highest z (runner-up kept)
    if (pid === 'composite') {
      const USPOP = D.base._pop || (D.base._pop = Object.values(D.base.rows).reduce((s, v) => s + v[2], 0));
      const L = [...out.values()].filter(a => a.k && a.q && a.b.pop > 0);
      const lv_ = a => CPIL.map(([id]) => Math.log((a.q[id] + 1) / (1000 * a.b.pop / USPOP + 1)));
      const vals = L.map(lv_), st = CPIL.map((_, i) => { const xs = vals.map(v => v[i]); return [d3.mean(xs), d3.deviation(xs) || 1]; });
      L.forEach((a, j) => {
        const z = CPIL.map(([id], i) => S.cw[id] > 0 ? (vals[j][i] - st[i][0]) / st[i][1] : -Infinity);
        const o = d3.range(z.length).sort((x, y) => z[y] - z[x]);
        a.m.lead = isFinite(z[o[0]]) ? o[0] : null; a.m.lead2 = isFinite(z[o[1]]) ? o[1] : null; a.m.leadz = isFinite(z[o[0]]) ? z[o[0]] : null;
      });
    }
    // size-adjusted measure (adopted 2026-11-29): (points + 0.1) / (expected + 0.1). Since 2026-12-01 the expected points come from a
    // fit of log(points) on log population within the area's size class (CBSAs of 100k–1M, or 1M+; see saFit): fitting log(points + 0.1) on every
    // CBSA let the many tiny ones flatten the slope (Talent 0.85 against a true 1.11), so large metros still scored above 1
    let fit = null;
    if (SAP.has(pid)) {
      fit = lv === 'cbsa' ? saFit([...out.values()]) : agg(pid, 'cbsa').fit;
      const ex = n => { const f = n >= SA_BIG && fit.hi ? fit.hi : fit.lo; return Math.exp(f[0] + f[1] * Math.log(n)); };
      for (const a of out.values()) { const p = a.m.pts, n = a.b.pop; a.m.sa = fit && fit.lo && p != null && n > 0 ? (p + SA_K) / (ex(n) + SA_K) : null; }
    }
    // ranks among real areas (CBSA-level keys exclude counties outside CBSAs automatically: they have no key)
    const list = [...out.values()];
    if (TYP[pid]) typify(pid, lv, list);
    const rk = (field) => { const r = new Map(); list.filter(a => a.m[field] != null).sort((x, y) => y.m[field] - x.m[field]).forEach((a, i) => r.set(a.k, i + 1)); return r; };
    const ranks = { pts: pid === 'labor' || pid === 'tech' || pid === 'infrastructure' || pid === 'tourism' || pid === 'industrial' || pid === 'energy' || pid === 'professional' || pid === 'public' || pid === 'finance' || pid === 'health' || pid === 'research' || pid === 'cpi' || pid === 'composite' ? rk('pts') : null, cp: (() => { const r = new Map(); list.filter(a => a.cp > 0).sort((x, y) => y.cp - x.cp).forEach((a, i) => r.set(a.k, i + 1)); return r; })(), pop: rk('pop'), gdp: rk('gdp') };
    const res = { map: out, list, ranks, US1664, fit };
    if (!(IXM && IXM._empty)) cache.set(ck, res); return res;
  }

  const SA_K = 0.1;   // the size-adjusted measure's constant: most CBSAs have under 1 point, so +1 would leave most of the size effect in
  const SA_MIN = 100000;   // CBSAs the fit uses: 100k+ residents with points
  // (2026-12-01, review step 8) two size classes, each with its own fit: CBSAs of 100k–1M, and of 1M+ (56 metros). One fit
  // across both left the largest metros below expected wherever a pillar's slope is above 1 (Corporate Power: New York 0.46×);
  // by class, the measure's rank correlation with population is near zero within each class in every pillar
  const SA_BIG = 1e6;
  function saFit(areas) {
    const line = sel => { const xy = areas.filter(a => a.k && a.m && a.m.pts > 0 && sel(a.b.pop)).map(a => [Math.log(a.b.pop), Math.log(a.m.pts)]);
      if (xy.length < 10) return null;
      const mx = d3.mean(xy, d => d[0]), my = d3.mean(xy, d => d[1]), b = d3.sum(xy, d => (d[0] - mx) * (d[1] - my)) / d3.sum(xy, d => (d[0] - mx) ** 2);
      return [my - b * mx, b]; };
    const lo = line(n => n >= SA_MIN && n < SA_BIG) || line(n => n >= SA_MIN); if (!lo) return null;
    return { lo, hi: line(n => n >= SA_BIG) };
  }
  // ---- DOM ----
  function build() {
    if (built) return; built = true;
    const host = document.createElement('section');
    host.className = 'pv'; host.id = 'pv';
    host.innerHTML = `
      <div class="toolbar" role="toolbar" aria-label="Pillar map controls">
        <div class="ctl"><span>Color by</span><select id="pvm" aria-label="Color by"></select></div>
        <div class="ctl"><span>Level</span><div class="seg" id="pvlv" role="group" aria-label="Geography level (OMB areas)">${OMB.map(k => `<button type="button" data-v="${k}" aria-pressed="false">${LV[k]}</button>`).join('')}</div><span>Atlas</span><div class="seg" id="pvlva" role="group" aria-label="Geography level (atlas geography)" title="The atlas geography: metro areas of 500k+, their sub-metros and districts, and atlas units (counties, with the largest split into pieces)">${ATLV.map(k => `<button type="button" data-v="${k}" aria-pressed="false">${LV[k]}</button>`).join('')}</div></div>
        <div class="ctl"><span>Size</span><div class="seg" id="pvtier" role="group" aria-label="Size tiers by population">${TIERS.map(t => `<button type="button" data-v="${t.id}" aria-pressed="true">${t.t}</button>`).join('')}</div></div>
        <div class="ctl"><span>Display</span><div class="seg" id="pvmode" role="group" aria-label="Display"><button type="button" data-v="areas" aria-pressed="true">Areas</button><button type="button" data-v="bubbles" aria-pressed="false">Bubbles</button></div></div>
        <div class="ctl" id="pvflowctl"><span>Layers</span><label class="tog"><input type="checkbox" id="pvflows"> <span id="pvflowlab">Commuting flows</span></label>
          <select id="pvxmode" aria-label="Flow type" style="display:none"></select>
          <select id="pvtop" aria-label="Number of flows shown"><option value="80">Top 80</option><option value="150" selected>Top 150</option><option value="300">Top 300</option></select></div>
        <div class="ctl pvsearch"><input id="pvq" list="pvqlist" placeholder="Find an area or county" autocomplete="off" aria-label="Find an area or county"><datalist id="pvqlist"></datalist></div>
        <button type="button" id="pvreset" class="lnk">Reset view</button>
      </div>
      <div class="app">
        <div class="mapwrap" id="pvwrap">
          <div class="loading" id="pvloading" role="status">Loading…</div>
          <svg id="pvmap" role="img" aria-label="Map of US counties and metro areas"></svg>
          <div class="zoombox"><button type="button" id="pvzin" aria-label="Zoom in">+</button><button type="button" id="pvzout" aria-label="Zoom out">−</button></div>
          <div class="legend" id="pvleg"></div>
          <div class="tip" id="pvtip" role="status"></div>
        </div>
        <aside class="panel" id="pvpanel" aria-label="Area details"></aside>
      </div>`;
    document.getElementById('view').before(host);
    $('#pvm').onchange = e => { S.m[S.pid] = e.target.value; applyMeasure(); };
    $('#pvtier').querySelectorAll('button').forEach(b => b.onclick = () => {
      const id = b.dataset.v;
      if (S.tiers.has(id)) S.tiers.delete(id); else S.tiers.add(id);
      if (!S.tiers.size) TIERS.forEach(t => S.tiers.add(t.id));
      render(); drawFlows(); panel(); pushHash();
    });
    document.querySelectorAll('#pvlv button, #pvlva button').forEach(b => b.onclick = () => setLevel(b.dataset.v));
    $('#pvmode').querySelectorAll('button').forEach(b => b.onclick = () => { S.mode = b.dataset.v; S.modeUser = true; markMode(); render(); drawFlows(); pushHash(); });
    $('#pvflows').onchange = async e => { S.flows = e.target.checked; if (S.flows) { if (S.pid === 'infrastructure') await ensureXFlows(); else if (S.pid === 'tech') await ensureIFlows(); else if (S.pid === 'people') await ensureMFlows(); else if (GFL[S.pid]) await ensureGFlows(S.pid); else await ensureFlows(); } drawFlows(); if ((S.pid === 'people' || GFL[S.pid]) && S.sel) panel(); };
    $('#pvxmode').onchange = e => { if (S.pid === 'tech') S.imode = e.target.value; else S.xmode = e.target.value; drawFlows(); };
    $('#pvtop').onchange = e => { S.topN = +e.target.value; drawFlows(); };
    $('#pvreset').onclick = () => { S.sel = null; S.cmp = null; S.picking = false; svg.transition().duration(300).call(zoom.transform, d3.zoomIdentity); sync(); };
    $('#pvq').onchange = async e => {
      const v = e.target.value.trim(); let hit = D.search && D.search.get(v.toLowerCase());
      if (!hit && D.search && v.length >= 3) {   // partial names (task-based review 2026-12-19, M8): a name starting with the text, then one with a word starting with it, then any containing it; shortest first
        const q = v.toLowerCase(), rank = k => k.startsWith(q) ? 0 : (' ' + k).includes(' ' + q) ? 1 : k.includes(q) ? 2 : 3;
        const cost = (k, h) => k.length + (h.lv === 'cbsa' ? (/ micro area$/.test(k) ? 20 : 0) : 60);   // metro areas before counties and parts
        let best = null, bs = Infinity;
        for (const [k, h] of D.search) { const r = rank(k); if (r === 3) continue; const sc = r * 1000 + cost(k, h); if (sc < bs) { best = h; bs = sc; } }
        if (best) hit = best;
      }
      // no match: say so beside the box (UX review 2026-12-19, L4: Enter on "Zzyzx" did nothing)
      e.target.setCustomValidity(!hit && v ? 'No area matches "' + v + '". Pick a name from the list.' : ''); if (!hit && v) e.target.reportValidity();
      const st = document.getElementById('srstatus'); if (st && !hit && v) st.textContent = 'No area matches ' + v;
      if (!hit) return;
      e.target.value = '';
      if (S.picking) {
        if (hit.lv !== S.lv) { S.pickNote = `${nameOf(hit.lv, hit.k, true)} is not one of the ${LVL[S.lv]} shown now: pick one at this level, or end the comparison and change the level.`; panel(); return; }
        if (hit.k !== S.sel) setCmp(hit.k); return;
      }
      if (hit.lv !== S.lv) await setLevel(hit.lv, true); select(hit.k);
    };
    $('#pvq').oninput = e => e.target.setCustomValidity('');
    $('#pvzin').onclick = () => svg.transition().duration(250).call(zoom.scaleBy, 1.8);
    $('#pvzout').onclick = () => svg.transition().duration(250).call(zoom.scaleBy, 1 / 1.8);
    svg = d3.select('#pvmap'); root = svg.append('g');
    gC = root.append('g'); gMesh = root.append('g'); gBub = root.append('g'); gSel = root.append('g'); gFl = root.append('g'); gLab = root.append('g');
    zoom = d3.zoom().filter((ev) => (!ev.ctrlKey || ev.type === 'wheel') && !ev.button && !(ev.type === 'touchstart' && ev.touches.length < 2 && matchMedia('(max-width: 860px)').matches)).scaleExtent([1, 32]).on('zoom', e => { root.attr('transform', e.transform); K = e.transform.k; gSel.selectAll('circle.rxa').attr('r', 3.6 / K).attr('stroke-width', 1.2 / K); gFl.selectAll('path.flow').attr('stroke-width', d => d.w / Math.sqrt(K)); sizeBubbles(); gLab.selectAll('text').attr('font-size', 11 / K).attr('stroke-width', 3 / K); });
    svg.call(zoom).on('dblclick.zoom', null);
    svg.on('click', e => { if (S.pid === 'regions' && e.target === svg.node()) { if (RX.sel != null) { RX.sel = null; rxRefresh(false); } return; } if (e.target === svg.node() && !S.picking) { S.sel = null; S.cmp = null; sync(); } });
    new ResizeObserver(() => { if (document.body.dataset.view === 'pillar') layout(); }).observe($('#pvwrap'));
    $('#pvpanel').addEventListener('click', async e => { if (e.target && e.target.id === 'pvloadflows') { await ensureFlows(); panel(); drawFlows(); } if (e.target && e.target.id === 'pvloadmig') { await ensureMFlows(); panel(); drawFlows(); } if (e.target && e.target.dataset && e.target.dataset.loadg) { await ensureGFlows(e.target.dataset.loadg); panel(); drawFlows(); } });
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { if (document.body.dataset.view === 'pillar') { render(); drawFlows(); } });
  }
  let svg, root, gC, gMesh, gBub, gSel, gFl, gLab, zoom, K = 1, W = 0, H = 0, rScale = d3.scaleSqrt(), sizeK = 'pts';
  async function applyMeasure() {
    if (meas().flows && !D.flo) { $('#pvleg').innerHTML = '<div class="lt">Loading commuting data…</div>'; await ensureFlows(); }
    if (meas().kind === 'freg' && !D.freg) { $('#pvleg').innerHTML = '<div class="lt">Loading regions…</div>'; await ensureFReg(); }
    if (meas().kind === 'mega' && !D.mega) { $('#pvleg').innerHTML = '<div class="lt">Loading megaregions…</div>'; await ensureMega(); }
    if (meas().kind === 'creg' && !rgData(S.pid)) { $('#pvleg').innerHTML = '<div class="lt">Loading flow data…</div>'; await ensureRg(S.pid); }
    autoMode(); render(); drawFlows(); panel(); pushHash();
  }
  // until the user picks a display, totals are drawn as bubbles and rates as areas, so big counties don't dominate by land area
  function autoMode() { if (S.modeUser) return; const k = meas().kind; S.mode = k === 'log' ? 'bubbles' : 'areas'; markMode(); }
  function markMode() { $('#pvmode').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === S.mode))); }
  const proj = d3.geoAlbersUsa(), path = d3.geoPath(proj);
  let laidOut = '';

  function layout() {
    const wrap = $('#pvwrap'); W = wrap.clientWidth; H = wrap.clientHeight;
    if (!W || !H || !D.feat) return;
    const sig = W + 'x' + H; if (sig === laidOut) return; laidOut = sig;
    svg.attr('viewBox', [0, 0, W, H]);
    proj.fitExtent([[16, 16], [W - 16, H - (W < 700 ? 16 : 70)]], { type: 'FeatureCollection', features: D.feat });
    gC.selectAll('path').data(D.feat, d => d.id).join('path').attr('class', 'cty').attr('d', path)
      .on('mousemove', (e, d) => tip(e, keyOf(d.id, S.lv), d.id)).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (e, d) => { e.stopPropagation(); if (S.pid === 'regions') { rxClick(d.id); return; } pick(keyOf(d.id, S.lv), e); });
    D.cent = null; render(); drawFlows();
  }

  // ---- color ----
  function meas() { return MEAS[S.pid].find(m => m.k === S.m[S.pid]) || MEAS[S.pid][0]; }
  function scale(mz, A) {
    const seq = dark() ? BLUE_D : BLUE, mid = css('--mid');
    const vals = A.list.filter(a => a.k && a.m[mz.k] != null && isFinite(a.m[mz.k]) && (!mz.ratio || a.b.pop1664 >= 2000)).map(a => a.m[mz.k]).sort(d3.ascending);
    if (mz.kind === 'log') {
      const mx = vals[vals.length - 1] || 1, pos = vals.filter(v => v > 0), mn = Math.max(vals[Math.floor(vals.length * 0.02)] || mx / 1e4, mx / 1e5);
      return { kind: 'log', domain: [mn, mx], clipped: pos.length && pos[0] < mn * 0.999 && mz.f(pos[0]) !== mz.f(mn), fn: d3.scaleSequentialLog([mn, mx], d3.interpolateRgbBasis(seq)).clamp(true) };
    }
    if (mz.kind === 'freg') return { kind: 'freg', domain: [0, 1], fn: () => css('--nodata') };
    if (mz.kind === 'rgx') return { kind: 'rgx', domain: [0, 1], fn: () => css('--nodata') };
    if (mz.kind === 'mega') return { kind: 'mega', domain: [0, 1], fn: () => css('--nodata') };
    if (mz.kind === 'cat') { const cats = mz.cats(); return { kind: 'cat', cats, domain: [0, cats.length - 1], fn: v => (cats[v] || {}).c || css('--nodata') }; }
    if (mz.kind === 'creg') { const th = thOf(S.pid), dom = [th, Math.max(th + 0.1, RG[S.pid] ? RG[S.pid].top : 0.5)]; return { kind: 'lin', domain: dom, fn: d3.scaleSequential(dom, d3.interpolateRgbBasis(seq)).clamp(true) }; }
    if (mz.kind === 'ratio') {
      const blueArm = dark() ? [mid, '#1c5cab', '#3987e5', '#9ec5f4'] : [mid, '#9ec5f4', '#3987e5', '#184f95'];
      const redArm = dark() ? ['#f0a49b', '#d65050', '#8f2a2a', mid] : ['#a32b2b', '#d65050', '#f0b2aa', mid];
      const div = t => t < 0.5 ? d3.interpolateRgbBasis(redArm)(t * 2) : d3.interpolateRgbBasis(blueArm)((t - 0.5) * 2);
      const s = d3.scaleDiverging([-1, 0, 1], div).clamp(true);
      return { kind: 'ratio', domain: [0.5, 1, 2], fn: v => s(Math.log2(v)) };
    }
    if (mz.kind === 'vote') {   // vote margins and swings: blue for Democratic, red for Republican, always centred on even
      const blueArm = dark() ? [mid, '#1c5cab', '#3987e5', '#9ec5f4'] : [mid, '#9ec5f4', '#3987e5', '#184f95'];
      const redArm = dark() ? ['#f0a49b', '#d65050', '#8f2a2a', mid] : ['#a32b2b', '#d65050', '#f0b2aa', mid];
      const div = t => t < 0.5 ? d3.interpolateRgbBasis(redArm)(t * 2) : d3.interpolateRgbBasis(blueArm)((t - 0.5) * 2);
      const mxa = mz.dom ? mz.dom[1] : d3.quantile(vals.map(Math.abs).sort(d3.ascending), 0.95) || 0.01;
      return { kind: 'chg', domain: [-mxa, mxa], fn: d3.scaleDiverging([-mxa, 0, mxa], div).clamp(true) };
    }
    if (mz.kind === 'chg') {
      const blueArm = dark() ? [mid, '#1c5cab', '#3987e5', '#9ec5f4'] : [mid, '#9ec5f4', '#3987e5', '#184f95'];
      const redArm = dark() ? ['#f0a49b', '#d65050', '#8f2a2a', mid] : ['#a32b2b', '#d65050', '#f0b2aa', mid];
      const div = t => t < 0.5 ? d3.interpolateRgbBasis(redArm)(t * 2) : d3.interpolateRgbBasis(blueArm)((t - 0.5) * 2);
      // nearly all one sign (home prices, income growth, warming): a sequential scale over the spread, not one centred on 0,
      // which coloured every area the same blue (2026-12-01)
      const q05 = d3.quantile(vals, 0.05), q95 = d3.quantile(vals, 0.95);
      if (vals.length && (q05 > 0 || q95 < 0)) {
        const dom = [d3.quantile(vals, 0.03), d3.quantile(vals, 0.97)], ramp = q05 > 0 ? seq : (dark() ? ['#f0a49b', '#d65050', '#8f2a2a', mid] : ['#a32b2b', '#d65050', '#f0b2aa', mid]);
        return { kind: 'seqchg', domain: dom, fn: d3.scaleSequential(dom, d3.interpolateRgbBasis(ramp)).clamp(true) };
      }
      const mxa = d3.quantile(vals.map(Math.abs).sort(d3.ascending), 0.95) || 0.01;
      return { kind: 'chg', domain: [-mxa, mxa], fn: d3.scaleDiverging([-mxa, 0, mxa], div).clamp(true) };
    }
    // skewed measures (per-resident rates of rare things: park visits, R&D, enplanements...): seven classes of equal
    // counts, zeros apart when they are common, where a linear ramp put 80-99% of areas in its first fifth. The q flag
    // marks the measures expected to be skewed; any other measure whose median sits in the outer 15% of its spread
    // is classed the same way (review 2026-12-05)
    const q03 = d3.quantile(vals, 0.03), q97 = d3.quantile(vals, 0.97), med = d3.quantile(vals, 0.5);
    const at = q97 > q03 ? (med - q03) / (q97 - q03) : 0.5;
    if (!mz.dom && vals.length >= 20 && (mz.q || at < 0.15 || at > 0.85)) return qScale(vals, seq);
    const dom = mz.dom || [q03, q97];
    return { kind: 'lin', domain: dom, fn: d3.scaleSequential(dom, d3.interpolateRgbBasis(seq)).clamp(true) };
  }
  function qScale(vals, seq) {
    const zeros = vals.filter(v => v === 0).length, zero = vals[0] === 0 && zeros > vals.length / 7;
    const rest = zero ? vals.filter(v => v !== 0) : vals;
    const br = rest.length ? [...new Set(d3.range(1, 7).map(i => d3.quantile(rest, i / 7)))].filter(b => b > rest[0] || rest.length < 7) : [];
    const n = br.length + 1 + (zero ? 1 : 0), cols = n > 1 ? d3.quantize(d3.interpolateRgbBasis(seq), n) : [seq[3]];
    const fn = v => zero && v === 0 ? cols[0] : cols[Math.min(cols.length - 1, (zero ? 1 : 0) + d3.bisectRight(br, v))];
    return { kind: 'q', zero, breaks: br, cols, lo: rest[0], hi: rest[rest.length - 1], fn, domain: [vals[0], vals[vals.length - 1]] };
  }

  function render() {
    if (!D.feat || !W) return;
    const A = agg(S.pid, S.lv), mz = meas(), sc = scale(mz, A), ctx = css('--land-metro'), nod = css('--nodata');
    const catOn = mz.kind === 'cat' && S.cat && S.cat.k === mz.k, fade = css('--land');
    const SC = catOn && S.cat.k === 'prof' ? subCats(S.cat.v) : [];
    const colorOf = a => { const v = a && a.m[mz.k]; if (catOn && v !== S.cat.v) return fade;
      if (SC.length && a.m.sub != null) return S.cat.sub != null && a.m.sub !== S.cat.sub ? fade : SC[a.m.sub].c;
      return v == null || !isFinite(v) || (mz.kind === 'log' && v <= 0) ? nod : sc.fn(v); };
    const R = mz.kind === 'creg' && rgData(S.pid) ? regions(S.lv) : null;
    const bub = S.mode === 'bubbles' && !R && mz.kind !== 'freg' && mz.kind !== 'mega' && mz.kind !== 'rgx', land = css('--land'), hub = HUB[dark() ? 'dark' : 'light'];
    // tier counts on the buttons
    const cnt = {}; A.list.forEach(a => { if (a.k) { const t = tierOf(a.b.pop); cnt[t] = (cnt[t] || 0) + 1; } });
    $('#pvtier').querySelectorAll('button').forEach(b => { b.setAttribute('aria-pressed', String(S.tiers.has(b.dataset.v))); b.title = `${cnt[b.dataset.v] || 0} ${LVL[S.lv]} with ${TIERS.find(t => t.id === b.dataset.v).t} residents (2025)`; });
    const FG = mz.kind === 'freg' && D.freg ? fregCut(mz.src) : null, fpal = REGC[dark() ? 'dark' : 'light'], MG = mz.kind === 'mega' && D.mega;
    if (S.pid === 'regions' || gLA) rxLA();
    gC.selectAll('path.cty').attr('fill', d => {
      if (mz.kind === 'rgx') return rxFill(d.id);
      if (FG) { const r = FG.of(d.id); return r == null ? land : fpal[FG.regs[r].c]; }
      if (MG) { const x = D.xw[d.id], r = megaOfF(d.id); if (r == null) return x && x[2] ? ctx : land; return S.mreg != null && r !== S.mreg ? ctx : megaCol(r); }
      const k = keyOf(d.id, S.lv);
      if (R) {
        const u = nodeOf(d.id, S.lv); if (!passNode(u)) return land;
        const m = R.members.get(u); if (m && m.length > 1) return m.length >= 4 ? hub : HUB2[dark() ? 'dark' : 'light'];
        return R.par.has(u) ? sc.fn(R.share.get(u)) : ctx;
      }
      if (bub) return k && S.lv !== 'county' ? ctx : land;
      if (!k) return ctx;
      const a = A.map.get(k);
      return passA(a) ? colorOf(a) : land;
    });
    // bubbles: area = the selected measure when it is a size, else the pillar's own size (Labor points; population)
    sizeK = mz.kind === 'log' ? mz.k : isCtx(S.pid) ? 'pop25' in (A.list[0] || { m: {} }).m ? 'pop25' : 'pop' : 'pts';
    let items = [];
    if (bub) {
      const C = centroids(S.lv);
      items = A.list.filter(a => a.k && a.m[sizeK] > 0 && passA(a)).map(a => ({ a, p: C.get(a.k) })).filter(d => d.p).sort((x, y) => y.a.m[sizeK] - x.a.m[sizeK]);
      const mx = d3.max(items, d => d.a.m[sizeK]) || 1;
      rScale = d3.scaleSqrt([0, mx], [0, Math.min(W, 1000) * (S.lv === 'county' ? 0.03 : 0.034)]);
    }
    gBub.selectAll('circle').data(items, d => d.a.k).join('circle')
      .attr('class', d => 'bubble' + (d.a.k === S.sel ? ' selected' : '') + (d.a.k === S.cmp ? ' cmp' : ''))
      .attr('cx', d => d.p[0]).attr('cy', d => d.p[1]).attr('fill', d => colorOf(d.a))
      .on('mousemove', (e, d) => tip(e, d.a.k)).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (e, d) => { e.stopPropagation(); pick(d.a.k, e); });
    sizeBubbles(); gBub.selectAll('circle.selected, circle.cmp').raise();
    // boundaries: area outlines for the level, state lines on top
    const obj = D.ct.objects.counties;
    gMesh.selectAll('*').remove();
    if (S.lv !== 'county') gMesh.append('path').attr('class', 'pv-cty').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && keyOf(a.id, S.lv) === keyOf(b.id, S.lv))));
    gMesh.append('path').attr('class', S.lv === 'county' ? 'pv-cty' : 'pv-area').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && (S.lv === 'county' || keyOf(a.id, S.lv) !== keyOf(b.id, S.lv)))));
    gMesh.append('path').attr('class', 'states').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && a.id.slice(0, 2) !== b.id.slice(0, 2))));
    gLab.selectAll('*').remove();
    if (FG) gMesh.append('path').attr('class', 'pv-reg').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && FG.of(a.id) != null && FG.of(b.id) != null && FG.of(a.id) !== FG.of(b.id))));
    if (R) {
      gMesh.append('path').attr('class', 'pv-reg').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && R.rootOf(nodeOf(a.id, S.lv)) !== R.rootOf(nodeOf(b.id, S.lv)))));
      // labels for the largest hubs, placed without overlap at the current size
      const C = centroids(S.lv), placed = [], labs = [];
      const hubs = [...R.members].filter(([r, m]) => m.length > 1 && passNode(r)).sort((x, y) => R.workers.get(y[0]) - R.workers.get(x[0]));
      for (const [r] of hubs) {
        if (labs.length >= 45) break;
        const p = C.get(r); if (!p) continue;
        const t = nameOf(S.lv, r, true).replace(/,.*$/, ''), w = t.length * 6.2 + 6, h = 14, box = [p[0] - w / 2, p[1] - h / 2, p[0] + w / 2, p[1] + h / 2];
        if (placed.some(b => !(box[2] < b[0] || box[0] > b[2] || box[3] < b[1] || box[1] > b[3]))) continue;
        placed.push(box); labs.push({ t, p });
      }
      gLab.selectAll('text').data(labs).join('text').attr('class', 'rg-lab').attr('x', d => d.p[0]).attr('y', d => d.p[1]).attr('text-anchor', 'middle').attr('dominant-baseline', 'middle')
        .attr('font-size', 11 / K).attr('stroke-width', 3 / K).text(d => d.t);
    }
    drawSel(); legend(mz, sc);
  }
  function sizeBubbles() {
    if (!gBub) return;
    const f = Math.pow(K, -0.75);
    gBub.selectAll('circle').attr('r', d => Math.max(1.3, rScale(Math.max(0, d.a.m[sizeK] || 0)) * f));
  }
  function drawSel() {
    gSel.selectAll('*').remove();
    if (S.pid === 'regions') { rxDraw(); return; }
    gBub && gBub.selectAll('circle').classed('selected', d => d.a.k === S.sel).classed('cmp', d => d.a.k === S.cmp);
    svg && svg.classed('picking', S.picking);
    if (!S.sel) return;
    const obj = D.ct.objects.counties;
    const outline = (k, cls) => gSel.append('path').attr('class', 'pv-sel' + cls).attr('d', path(topojson.mesh(D.ct, obj, (a, b) => (keyOf(a.id, S.lv) === k) !== (keyOf(b.id, S.lv) === k) || (a === b && keyOf(a.id, S.lv) === k))));
    outline(S.sel, S.cmp ? ' a' : '');
    if (!S.cmp && meas().kind === 'creg' && rgData(S.pid)) {      // the selected unit's whole commute region
      const R = regions(S.lv), r = R.rootOf(S.lv === 'county' ? S.sel : S.sel), inR = f => R.rootOf(nodeOf(f, S.lv)) === r;
      if ((R.members.get(r) || []).length > 1) gSel.append('path').attr('class', 'pv-sel reg').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => inR(a.id) !== inR(b.id) || (a === b && inR(a.id)))));
    }
    if (S.cmp) outline(S.cmp, ' b');
  }
  function legend(mz, sc) {
    const el = $('#pvleg'), w = 220, n = 40; let qLeg = '';
    if (sc.kind === 'rgx') { el.innerHTML = rxLegend(); return; }
    if (sc.kind === 'mega' && D.mega) {
      const L = megaL();
      el.innerHTML = `<div class="lt">${seedOn() && S.mvar === 'man' ? 'Districts' : 'Megaregions'} <span class="small">(${seedOn() ? mTag() : mTag() + ', ' + L.regions.length})</span></div><div class="small">Colours only separate neighbouring megaregions; names are in the panel.</div><div class="row">${seedOn() ? '' : '<span class="sw"><i class="sq" style="background:var(--land-metro)"></i>CBSA outside megaregions</span>'}${D.mrur ? '' : '<span class="sw"><i class="sq" style="background:var(--land)"></i>Outside any CBSA</span>'}</div>${D.mrur ? '<div class="small">Rural counties join the region they are most tied to by flows.</div>' : ''}`;
      return;
    }
    if (sc.kind === 'freg' && D.freg) {
      const G = fregCut(mz.src);
      el.innerHTML = `<div class="lt">${esc(FRSRC[mz.src])} <span class="small">(${G.k === D.freg.k_cz ? G.k + ', commuting-zone scale' : G.k + ' regions'})</span></div><div class="small">Colours only separate neighbouring regions; names are in the panel. Lower 48.</div><div class="row"><span class="sw"><i class="ln" style="background:var(--ink-2)"></i>Region boundary</span></div>`;
      return;
    }
    if (sc.kind === 'cat') {
      const A = agg(S.pid, S.lv), cnt = {}; A.list.forEach(a => { const v = a.m[mz.k]; if (v != null) cnt[v] = (cnt[v] || 0) + 1; });
      const on = S.cat && S.cat.k === mz.k ? S.cat.v : null;
      el.innerHTML = `<div class="lt">${esc(mz.t)} <span class="small">· click a category to show only it</span></div><div class="row">${sc.cats.map((c, i) => `<button type="button" class="sw catbtn" data-cat="${i}" data-catk="${mz.k}" aria-pressed="${on === i}" style="${on != null && on !== i ? 'opacity:.45;' : ''}"><i class="sq" style="background:${c.c}"></i>${esc(c.t)} <span class="small">${f0(cnt[i] || 0)}</span></button>`).join('')}${on != null ? '<button type="button" class="sw catbtn" data-catclear="1">Show all</button>' : ''}</div>${on != null && mz.k === 'prof' && subCats(on).length ? `<div class="small" style="margin-top:4px">Subtypes of ${esc(sc.cats[on].t)}:</div><div class="row">${subCats(on).map((c, j) => `<button type="button" class="sw catbtn" data-sub="${j}" aria-pressed="${S.cat.sub === j}" style="${S.cat.sub != null && S.cat.sub !== j ? 'opacity:.45;' : ''}"><i class="sq" style="background:${c.c}"></i>${esc(c.t)} <span class="small">${f0(A.list.filter(a => a.k && a.m.prof === on && a.m.sub === j).length)}</span></button>`).join('')}</div>` : ''}${mz.k === 'prof' && S.lv !== 'cbsa' ? `<div class="row" style="margin-top:4px"><span class="small">Types:</span> <button type="button" class="sw catbtn" data-recl="0" aria-pressed="${!S.recl}">Matched to CBSA types</button><button type="button" class="sw catbtn" data-recl="1" aria-pressed="${!!S.recl}">Re-clustered at this level</button></div><div class="small">${S.recl ? `k-means run afresh on the ${f0(D.cdet.recl[S.lv].units)} ${esc(LVL[S.lv])} (silhouette ${f2(D.cdet.recl[S.lv].silhouette)}); subtypes are re-clustered within each type too, except where they match the CBSA subtypes, which are then kept.` : S.lv === 'county' ? 'Each county takes the nearest CBSA profile and subtype on the same measure; the small-area adjustment (κ = 1 point) pulls most rural counties toward Balanced.' : 'Each area takes the nearest CBSA profile and subtype on the same measure.'}</div>` : ''}${S.lv === 'county' && mz.k === 'prof' ? '' : '<div class="row"><span class="sw"><i class="sq" style="background:var(--land-metro)"></i>Outside CBSAs</span></div>'}`;
      el.querySelectorAll('[data-cat]').forEach(b => b.onclick = () => setCat(b.dataset.catk, +b.dataset.cat));
      el.querySelectorAll('[data-sub]').forEach(b => b.onclick = () => setSub(+b.dataset.sub));
      el.querySelectorAll('[data-recl]').forEach(b => b.onclick = () => { S.recl = b.dataset.recl === '1'; render(); panel(); });
      el.querySelectorAll('[data-catclear]').forEach(b => b.onclick = () => { S.cat = null; render(); panel(); });
      return;
    }
    const stops = d3.range(n + 1).map(i => {
      const t = i / n; let v;
      if (sc.kind === 'log') v = sc.domain[0] * Math.pow(sc.domain[1] / sc.domain[0], t);
      else if (sc.kind === 'ratio') v = Math.pow(2, -1 + 2 * t);
      else v = sc.domain[0] + (sc.domain[1] - sc.domain[0]) * t;
      return `<stop offset="${t}" stop-color="${sc.fn(v)}"/>`;
    }).join('');
    if (mz.kind === 'creg') {
      el.innerHTML = `<div class="lt">${esc(RG[S.pid].many)} <span class="small">(threshold ${pc(thOf(S.pid))})</span></div>
        <div class="small">${esc(RG[S.pid].leg)}</div>
        <svg width="${w}" height="30" aria-hidden="true"><defs><linearGradient id="pvgrad">${stops}</linearGradient></defs><rect x="0" y="0" width="${w}" height="10" rx="2" fill="url(#pvgrad)"/>
        <text x="0" y="24" font-size="11">${pc(thOf(S.pid))}</text><text x="${w}" y="24" font-size="11" text-anchor="end">${RG[S.pid].top >= 1 ? '100%' : pc(RG[S.pid].top) + '+'}</text></svg>
        <div class="row"><span class="sw"><i class="sq" style="background:${HUB[dark() ? 'dark' : 'light']}"></i>Hub, 4+ units</span><span class="sw"><i class="sq" style="background:${HUB2[dark() ? 'dark' : 'light']}"></i>Hub, 2–3 units</span><span class="sw"><i class="sq" style="background:var(--land-metro)"></i>Independent (under ${pc(thOf(S.pid))} to any larger ${esc(RG[S.pid].hubT)})</span><span class="sw"><i class="ln" style="background:var(--ink-2)"></i>Region boundary</span></div>${tierText() ? `<div class="small">Size filter: ${esc(tierText())}</div>` : ''}`;
      return;
    }
    if (sc.kind === 'q') {
      const n = sc.cols.length, bw = w / n, labs = [];
      // boundaries: after the zero class "0", then each break; the ends show the lowest and highest values
      const bnd = (sc.zero ? [0] : []).concat(sc.breaks);
      bnd.forEach((b, i) => { const l = mz.f(b); if (!labs.length || labs[labs.length - 1][1] !== l) labs.push([(i + 1) * bw, l]); });
      const sw = sc.cols.map((c, i) => `<rect x="${i * bw}" y="0" width="${bw - 1}" height="10" fill="${c}"/>`).join('');
      const tx = labs.map(([x, l], i) => `<text x="${x}" y="${i % 2 ? 34 : 23}" font-size="9.5" fill="currentColor" text-anchor="middle">${esc(l)}</text>`).join('');
      qLeg = `<svg width="${w + 20}" height="38" aria-hidden="true" style="overflow:visible">${sw}${tx}</svg><div class="small">${n - (sc.zero ? 1 : 0)} classes with equal numbers of areas${sc.zero ? ', and a first class for areas with none' : ''}: lowest ${esc(mz.f(sc.lo))}, highest ${esc(mz.f(sc.hi))}</div>`;
    }
    let ticks;
    if (sc.kind === 'ratio') ticks = [[0, '½×'], [0.5, mz.k === 'sa' ? '1× (expected)' : '1× (US)'], [1, '2×+']];
    else if (sc.kind === 'chg') ticks = mz.kind === 'vote' ? [[0, mz.f(sc.domain[0]) + ' or more'], [0.5, mz.f(0)], [1, mz.f(sc.domain[1]) + ' or more']] : [[0, mz.f(sc.domain[0]) + ' or less'], [0.5, '0'], [1, mz.f(sc.domain[1]) + '+']];
    else if (sc.kind === 'log') ticks = [[0, mz.f(sc.domain[0]) + (sc.clipped ? ' or less' : '')], [1, mz.f(sc.domain[1])]];
    else if (sc.kind === 'seqchg') ticks = [[0, mz.f(sc.domain[0]) + ' or less'], [1, mz.f(sc.domain[1]) + '+']];
    else ticks = [[0, mz.f(sc.domain[0]) + (mz.dom ? '' : ' or less')], [1, mz.f(sc.domain[1]) + '+']];
    if (sc.kind === 'ratio') ticks[0][1] = '½× or less';
    const noVal = `<span class="sw"><i class="sq" style="background:var(--nodata)"></i>No value</span>`;
    const ctx = noVal + (S.lv === 'county' ? '' : `<span class="sw"><i class="sq" style="background:var(--land-metro)"></i>${S.mode === 'bubbles' ? (ATL(S.lv) ? 'Inside the 113 metro areas' : 'Inside CBSAs') : (ATL(S.lv) ? 'Outside the 113 metro areas' : 'Outside CBSAs')}</span>`);
    let bubKey = '';
    if (S.mode === 'bubbles') {
      // the key is drawn in screen pixels: a bubble's map radius (r·K^-0.75) shows at r·K^0.25 on screen (the key had
      // used K^-0.75 and drew 5× too small when the view opened zoomed in: UX review 2026-12-19, M4)
      const f = Math.pow(K, 0.25), mx = rScale.domain()[1], smz = MEAS[S.pid].find(m => m.k === sizeK);
      const vals = [...new Set([mx / 50, mx / 10, mx / 2].map(v => +v.toPrecision(1)))].filter(v => v > 0);
      const lab = v => sizeK === 'pts' || sizeK.startsWith('p_') ? d3.format('~g')(v) : smz ? smz.f(v) : d3.format(',.3~s')(v);
      const big = Math.max(1.3, rScale(vals[vals.length - 1]) * f);
      let x = 0; const cs = vals.map(v => { const r = Math.max(1.3, rScale(v) * f); x += r + 2; const c = `<circle cx="${x}" cy="${2 * big + 1 - r}" r="${r}" fill="none" stroke="currentColor"/><text x="${x}" y="${2 * big + 14}" text-anchor="middle" font-size="10">${esc(lab(v))}</text>`; x += r + 26; return c; }).join('');
      bubKey = `<div><div>Bubble area: ${esc(smz ? smz.t.replace(/ \(.*\)$/, '').toLowerCase() : 'population')}</div><svg width="${x}" height="${2 * big + 18}" aria-hidden="true">${cs}</svg></div>`;
    }
    const cmpKey = S.cmp && S.sel ? `<span class="sw"><i class="ln" style="background:var(--flow-in)"></i>${esc(nameOf(S.lv, S.sel, true))} residents → ${esc(nameOf(S.lv, S.cmp, true))}</span><span class="sw"><i class="ln" style="background:var(--flow-out)"></i>${esc(nameOf(S.lv, S.cmp, true))} residents → ${esc(nameOf(S.lv, S.sel, true))}</span>` : '';
    el.innerHTML = `<div class="lt">${esc(mz.t)}${sc.kind === 'log' ? ' <span class="small">(log scale)</span>' : ''}</div>
      ${qLeg || `<svg width="${w}" height="30" aria-hidden="true"><defs><linearGradient id="pvgrad">${stops}</linearGradient></defs><rect x="0" y="0" width="${w}" height="10" rx="2" fill="url(#pvgrad)"/>
      ${ticks.map(([t, l]) => `<text x="${t * w}" y="24" font-size="11" fill="currentColor" text-anchor="${t === 0 ? 'start' : t === 1 ? 'end' : 'middle'}">${esc(l)}</text>`).join('')}</svg>`}
      ${bubKey}${tierText() ? `<div class="small">Size filter: ${esc(tierText())} residents; other areas in grey</div>` : ''}<div class="row">${ctx}${cmpKey}${S.flows && !cmpKey && S.pid === 'tech' ? ((S.imode || 'asg') === 'co' ? `<span class="sw"><i class="ln" style="background:var(--flow-in)"></i>Co-invented patents between areas</span>` : `<span class="sw"><i class="ln" style="background:var(--flow-in)"></i>${S.sel ? 'Invented here for organizations headquartered elsewhere' : 'Patents: HQ → inventors (curves bend right of travel)'}</span>${S.sel ? '<span class="sw"><i class="ln" style="background:var(--flow-out)"></i>Invented elsewhere for organizations headquartered here</span>' : ''}`) : S.flows && !cmpKey && S.pid === 'infrastructure' ? `<span class="sw"><i class="ln" style="background:var(${(S.xmode || 'air') === 'freight' ? '--flow-out' : '--flow-in'})"></i>${(S.xmode || 'air') === 'freight' ? 'Freight tons between FAF zones (2024)' + (S.sel ? ', zone of the selected area' : '') : 'Air passengers on direct flights (2025)'}</span>` : S.flows && !cmpKey && GFL[S.pid] ? `<span class="sw"><i class="ln" style="background:var(--flow-in)"></i>${esc(S.sel ? GFL[S.pid].inL : GFL[S.pid].allL)}</span>${S.sel ? `<span class="sw"><i class="ln" style="background:var(--flow-out)"></i>${esc(GFL[S.pid].outL)}</span>` : ''}` : S.flows && !cmpKey && S.pid === 'people' ? `<span class="sw"><i class="ln" style="background:var(--flow-in)"></i>${S.sel ? 'Moved in (IRS 2022–23)' : 'People moving between areas (IRS 2022–23; curves bend right of travel)'}</span>${S.sel ? '<span class="sw"><i class="ln" style="background:var(--flow-out)"></i>Moved out</span>' : ''}` : S.flows && !cmpKey ? `<span class="sw"><i class="ln" style="background:var(--flow-in)"></i>Commuters, home → work${S.sel ? '' : ' (curves bend right of travel)'}</span>${S.sel ? '<span class="sw"><i class="ln" style="background:var(--flow-out)"></i>Residents working elsewhere</span>' : ''}` : ''}</div>`;
  }
  function tip(e, k, cid) {
    if (S.pid === 'regions') { if (cid) tipAt(e, rxTip(cid)); return; }
    const t = $('#pvtip'), A = agg(S.pid, S.lv), mz = meas();
    const a = k && A.map.get(k);
    let h = k ? `<b>${esc(nameOf(S.lv, k, true))}</b>` : `<b>${esc(nameOf('county', cid))}</b><div class="m">Outside any CBSA</div>`;
    if (k && S.picking && k !== S.sel) h += `<div class="m">Click to compare with ${esc(nameOf(S.lv, S.sel, true))}</div>`;
    if (mz.kind === 'mega' && D.mega) {
      const r = cid ? megaOfF(cid) : megaOfA(a);
      h += r != null ? `<div><span class="m">Megaregion:</span> <span class="v">${esc(megaL().regions[r].name)}</span> <span class="m">(${megaL().regions[r].n} CBSAs, ${big(megaL().regions[r].pop)} residents)</span></div>` : `<div class="m">Outside megaregions</div>`;
    }
    if (mz.kind === 'freg' && D.freg) {
      const G = fregCut(mz.src), f = cid || (k && S.lv === 'county' ? k : null) || (a && a.cty[0]), r = f != null ? G.of(f) : null;
      if (r != null) h += `<div><span class="m">${esc(FRSRC[mz.src].replace(/s$/, ''))}:</span> <span class="v">${esc(G.regs[r].name)}</span> <span class="m">(${G.regs[r].n} ${mz.src === 'commute' ? 'counties' : 'counties'}, ${big(G.regs[r].pop)} residents)</span></div>`;
    }
    if (mz.kind === 'creg' && rgData(S.pid)) {
      const R = regions(S.lv), C = R.C, u = k || (cid ? 'c' + cid : null), tp = u && R.top.get(u), r = u && R.rootOf(u), m = r && R.members.get(r);
      if (tp) h += `<div><span class="m">${esc(C.topL)}:</span> ${esc(nameOf(S.lv, tp[0], true))} <span class="v">${pc(R.share.get(u))}</span> <span class="m">of ${esc(C.unit)}</span></div>`;
      if (m && r === u && m.length > 1) h += `<div class="m">Hub of a ${C.one} of ${m.length} ${esc(LVL[S.lv])}, ${esc(C.fmt(R.workers.get(r)))} ${esc(C.unit)}</div>`;
      else if (r && r !== u) h += `<div class="m">${C.one[0].toUpperCase() + C.one.slice(1)} of ${esc(nameOf(S.lv, r, true))}</div>`;
      else if (u && R.st[u]) h += `<div class="m">Independent at a ${pc(R.th)} threshold</div>`;
      else if (u) h += `<div class="m">No flows recorded</div>`;
    } else if (a) {
      const v = a.m[mz.k];
      if (mz.kind !== 'freg') h += `<div><span class="m">${esc(mz.t)}:</span> <span class="v">${v == null ? '—' : esc(mz.f(v))}</span></div>`;
      if (!isCtx(S.pid) && mz.k !== 'pts') h += `<div><span class="m">${PNAME[S.pid]} points:</span> <span class="v">${f2(a.m.pts)}</span> <span class="m">· rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size}</span></div>`;
      else if (!isCtx(S.pid)) h += `<div class="m">Rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[S.lv])}</div>`;
      if (S.lv !== 'county' && cid) h += `<div class="m">${esc(nameOf('county', cid))}</div>`;
      if (!S.picking && S.sel && k !== S.sel) h += `<div class="m">Shift-click to compare with ${esc(nameOf(S.lv, S.sel, true))}</div>`;
    }
    t.innerHTML = h; t.style.display = 'block';
    const r = $('#pvwrap').getBoundingClientRect();
    let x = e.clientX - r.left + 14, y = e.clientY - r.top + 14;
    if (x + 290 > r.width) x = e.clientX - r.left - 290;
    t.style.left = x + 'px'; t.style.top = Math.min(y, r.height - 90) + 'px';
  }

  // ---- flows ----
  function centroids(lv) {
    D.cent = D.cent || {};
    if (D.cent[lv]) return D.cent[lv];
    const m = new Map();
    D.cent[lv] = { get: k => { if (!m.has(k)) { const ll = lonlat(lv, k); m.set(k, ll ? proj(ll) : null); } return m.get(k); } };
    return D.cent[lv];
  }
  const arc = (a, b, bend = 0.18) => { const dx = b[0] - a[0], dy = b[1] - a[1]; return `M${a[0]},${a[1]}Q${(a[0] + b[0]) / 2 - dy * bend},${(a[1] + b[1]) / 2 + dx * bend} ${b[0]},${b[1]}`; };
  function tipAt(e, html) {
    const t = $('#pvtip'); t.innerHTML = html; t.style.display = 'block';
    const r = $('#pvwrap').getBoundingClientRect(); t.style.left = Math.min(e.clientX - r.left + 14, r.width - 290) + 'px'; t.style.top = (e.clientY - r.top + 14) + 'px';
  }
  // ---- two-unit comparison ----
  function pairStates() { const A = agg(S.pid, S.lv), a = A.map.get(S.sel), b = A.map.get(S.cmp); return a && b ? [...new Set([...a.cty, ...b.cty].map(f => f.slice(0, 2)))] : []; }
  function pairReady() { return S.sel && S.cmp && D.flo && D.od && pairStates().every(s => D.od[s]); }
  let pairLoading = null;
  async function loadPair() {
    const key = S.lv + S.sel + S.cmp; if (pairLoading === key) return; pairLoading = key;
    try { await ensureFlows(); await ensureOD(pairStates()); } catch (e) { pairLoading = null; $('#pvpanel').insertAdjacentHTML('afterbegin', `<p class="note">Commuting data could not be loaded: ${esc(e.message)}</p>`); return; }
    pairLoading = null;
    if (pairReady()) { panel(); drawFlows(); }
  }
  function pairCalc() {
    const A = agg(S.pid, S.lv), a = A.map.get(S.sel), b = A.map.get(S.cmp);
    const dir = (from, to) => {        // home in `from`, work in `to`
      let n = 0, hi = 0; const pairs = [];
      for (const w of to.cty) {
        const o = D.od[w.slice(0, 2)], r = o && o.rows[w]; if (!r) continue;
        for (const h of from.cty) { const v = r[h]; if (v) { n += v[0]; hi += v[1]; pairs.push([h, w, v[0], v[1]]); } }
      }
      pairs.sort((x, y) => y[2] - x[2]); return { n, hi, pairs };
    };
    return { a, b, ab: dir(a, b), ba: dir(b, a) };
  }
  function drawPair() {
    const P = pairCalc(), C = centroids(S.lv), cc = centroids('county');
    const pa = C.get(S.sel), pb = C.get(S.cmp);
    const mx = Math.max(P.ab.n, P.ba.n, 1), ws = d3.scaleSqrt([0, mx], [0, 10]);
    const dat = [];
    const add = (pairs, cls) => pairs.slice(0, 15).forEach(q => { const x = cc.get(q[0]), y = cc.get(q[1]); if (x && y && (x[0] !== y[0] || x[1] !== y[1])) dat.push({ q, cls: cls + ' sub', d: arc(x, y, 0.22), w: Math.max(0.5, ws(q[2])) }); });
    add(P.ab.pairs, 'ab'); add(P.ba.pairs, 'ba');
    if (pa && pb) {
      if (P.ab.n) dat.push({ tot: 'ab', n: P.ab.n, cls: 'ab', d: arc(pa, pb, 0.25), w: Math.max(1.2, ws(P.ab.n)) });
      if (P.ba.n) dat.push({ tot: 'ba', n: P.ba.n, cls: 'ba', d: arc(pb, pa, 0.25), w: Math.max(1.2, ws(P.ba.n)) });
    }
    gFl.selectAll('path').data(dat).join('path').attr('class', d => 'flow pair ' + d.cls).attr('d', d => d.d)
      .attr('stroke', d => d.cls.startsWith('ab') ? css('--flow-in') : css('--flow-out')).attr('stroke-width', d => d.w / Math.sqrt(K))
      .on('mousemove', (e, d) => {
        if (d.tot) { const [x, y] = d.tot === 'ab' ? [S.sel, S.cmp] : [S.cmp, S.sel]; tipAt(e, `<b>${esc(nameOf(S.lv, x, true))} → ${esc(nameOf(S.lv, y, true))}</b><div><span class="v">${f0(d.n)}</span> <span class="m">workers live in the first and work in the second</span></div>`); }
        else tipAt(e, `<b>${esc(nameOf('county', d.q[0]))} → ${esc(nameOf('county', d.q[1]))}</b><div><span class="v">${f0(d.q[2])}</span> <span class="m">workers (county pair)</span></div>`);
      }).on('mouseleave', () => { $('#pvtip').style.display = 'none'; });
  }
  function drawFlows() {
    gFl.selectAll('*').remove();
    if (S.sel && S.cmp && W) {
      if (pairReady()) drawPair(); else loadPair();
      legend(meas(), scale(meas(), agg(S.pid, S.lv))); return;
    }
    if (S.pid === 'infrastructure') { if (S.flows && D.xflo && W) drawXFlows(); legend(meas(), scale(meas(), agg(S.pid, S.lv))); return; }
    if (S.pid === 'tech') { if (S.flows && D.iflo && W) drawIFlows(); legend(meas(), scale(meas(), agg(S.pid, S.lv))); return; }
    if (S.pid === 'people') { if (S.flows && D.mflo && W) drawMFlows(); legend(meas(), scale(meas(), agg(S.pid, S.lv))); return; }
    if (GFL[S.pid]) { if (S.flows && D.gfl && D.gfl[S.pid] && W) drawGFlows(S.pid); legend(meas(), scale(meas(), agg(S.pid, S.lv))); return; }
    if (!S.flows || !D.flo || S.pid !== 'mobility' || !W) { if (D.feat) legend(meas(), scale(meas(), agg(S.pid, S.lv))); return; }
    const L = D.flo.levels[S.lv], C = centroids(S.lv);  // positions: principal cities (areas), county centres
    let pairs;
    if (S.sel) {
      const k = S.sel;
      pairs = [...L.pairs.filter(p => p[1] === k).slice(0, 15).map(p => [...p, 'in']), ...L.pairs.filter(p => p[0] === k).slice(0, 15).map(p => [...p, 'out'])];
    } else pairs = (allTiers() ? L.pairs : L.pairs.filter(p => passNode(p[0]) && passNode(p[1]))).slice(0, S.topN).map(p => [...p, 'in']);
    const mx = d3.max(pairs, p => p[2]) || 1, ws = d3.scaleSqrt([0, mx], [0, S.sel ? 7 : 6]);
    const dat = pairs.map(p => {
      const a = C.get(p[0]), b = C.get(p[1]); if (!a || !b) return null;
      return { p, d: arc(a, b), w: Math.max(0.6, ws(p[2])) };
    }).filter(Boolean);
    gFl.selectAll('path').data(dat).join('path').attr('class', 'flow').attr('d', d => d.d)
      .attr('stroke', d => d.p[4] === 'out' ? css('--flow-out') : css('--flow-in')).attr('stroke-width', d => d.w / Math.sqrt(K))
      .on('mousemove', (e, d) => {
        const t = $('#pvtip'); t.innerHTML = `<b>${esc(nameOf(S.lv, d.p[0], true))} → ${esc(nameOf(S.lv, d.p[1], true))}</b><div><span class="v">${f0(d.p[2])}</span> <span class="m">workers live in the first and work in the second (LODES ${esc(String(D.flo.years.default))})</span></div>`;
        t.style.display = 'block'; const r = $('#pvwrap').getBoundingClientRect(); t.style.left = Math.min(e.clientX - r.left + 14, r.width - 290) + 'px'; t.style.top = (e.clientY - r.top + 14) + 'px';
      }).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (e, d) => { e.stopPropagation(); const k = d.p[4] === 'out' ? d.p[1] : d.p[0]; if (isArea(k)) select(k); });
    legend(meas(), scale(meas(), agg(S.pid, S.lv)));
  }

  // Infrastructure flows: air passengers between areas at the current level; freight between FAF zones (zone centres)
  function selZone() {
    if (!S.sel || !D.xflo) return null;
    const F = D.xflo.modes.freight, a = agg(S.pid, S.lv).map.get(S.sel); if (!a) return null;
    const c = a.cty.slice().sort((x, y) => (D.base.rows[y] || [0, 0, 0])[2] - (D.base.rows[x] || [0, 0, 0])[2])[0];
    return F.county_zone[c] || null;
  }
  function xPairs(mode, n) {
    if (mode === 'freight') {
      const F = D.xflo.modes.freight, z = selZone();
      const ps = z ? F.pairs.filter(p => p[0] === z || p[1] === z) : F.pairs;
      return { ps: ps.slice(0, z ? 15 : n), z };
    }
    const L = D.xflo.modes.air.levels[S.lv], k = S.sel;
    const ps = k ? L.pairs.filter(p => p[0] === k || p[1] === k) : (allTiers() ? L.pairs : L.pairs.filter(p => passNode(p[0]) && passNode(p[1])));
    return { ps: ps.slice(0, k ? 15 : n), z: null };
  }
  function drawXFlows() {
    const mode = S.xmode || 'air', F = D.xflo.modes.freight, C = centroids(S.lv);
    const { ps, z } = xPairs(mode, S.topN);
    const val = p => mode === 'freight' ? p[2] + p[3] : p[2];
    const pos = k => mode === 'freight' ? (F.zones[k] ? proj([F.zones[k][1], F.zones[k][2]]) : null) : C.get(k);
    const mx = d3.max(ps, val) || 1, ws = d3.scaleSqrt([0, mx], [0, S.sel ? 7 : 6]);
    const dat = ps.map(p => { const a = pos(p[0]), b = pos(p[1]); if (!a || !b || val(p) <= 0) return null; return { p, d: arc(a, b, 0.12), w: Math.max(0.6, ws(val(p))) }; }).filter(Boolean);
    const col = mode === 'freight' ? css('--flow-out') : css('--flow-in');
    gFl.selectAll('path').data(dat).join('path').attr('class', 'flow').attr('d', d => d.d).attr('stroke', col).attr('stroke-width', d => d.w / Math.sqrt(K))
      .on('mousemove', (e, d) => {
        const p = d.p, t = $('#pvtip');
        t.innerHTML = mode === 'freight'
          ? `<b>${esc(F.zones[p[0]][0])} ↔ ${esc(F.zones[p[1]][0])}</b><div><span class="v">${f1((p[2] + p[3]) / 1e3)}M</span> <span class="m">tons (${f1(p[2] / 1e3)}M → , ${f1(p[3] / 1e3)}M ←), ${money(p[4] * 1e6)}; FAF 2024</span></div>`
          : `<b>${esc(nameOf(S.lv, p[0], true))} ↔ ${esc(nameOf(S.lv, p[1], true))}</b><div><span class="v">${big(p[2])}</span> <span class="m">passengers on direct flights, both directions${p[3] ? '; ' + big(p[3]) + ' lbs freight' : ''} (T-100 2025)</span></div>`;
        t.style.display = 'block'; const r = $('#pvwrap').getBoundingClientRect(); t.style.left = Math.min(e.clientX - r.left + 14, r.width - 290) + 'px'; t.style.top = (e.clientY - r.top + 14) + 'px';
      }).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (e, d) => { if (mode === 'freight') return; e.stopPropagation(); const k = d.p[0] === S.sel ? d.p[1] : d.p[0]; if (isArea(k)) select(k); });
    if (mode === 'freight') {
      const zs = [...new Set(dat.flatMap(d => [d.p[0], d.p[1]]))];
      gFl.selectAll('circle').data(zs).join('circle').attr('class', 'flow-end').attr('cx', k => pos(k)[0]).attr('cy', k => pos(k)[1]).attr('r', k => (k === z ? 4.5 : 2.5) / Math.sqrt(K)).attr('fill', col);
    }
  }
  function drawIFlows() {
    const L = D.iflo.levels[S.lv], C = centroids(S.lv), co = (S.imode || 'asg') === 'co', k = S.sel;
    let ps;
    if (co) ps = (k ? L.co_pairs.filter(p => p[0] === k || p[1] === k).slice(0, 15) : (allTiers() ? L.co_pairs : L.co_pairs.filter(p => passNode(p[0]) && passNode(p[1]))).slice(0, S.topN)).map(p => [...p, 'co']);
    else if (k) ps = [...L.pairs.filter(p => p[1] === k).slice(0, 15).map(p => [...p, 'in']), ...L.pairs.filter(p => p[0] === k).slice(0, 15).map(p => [...p, 'out'])];
    else ps = (allTiers() ? L.pairs : L.pairs.filter(p => passNode(p[0]) && passNode(p[1]))).slice(0, S.topN).map(p => [...p, 'in']);
    const mx = d3.max(ps, p => p[2]) || 1, ws = d3.scaleSqrt([0, mx], [0, k ? 7 : 6]);
    const dat = ps.map(p => { const a = C.get(p[0]), b = C.get(p[1]); if (!a || !b) return null; return { p, d: arc(a, b, co ? 0.1 : 0.18), w: Math.max(0.6, ws(p[2])) }; }).filter(Boolean);
    const col = p => p[p.length - 1] === 'out' ? css('--flow-out') : css('--flow-in');
    gFl.selectAll('path').data(dat).join('path').attr('class', 'flow').attr('d', d => d.d).attr('stroke', d => col(d.p)).attr('stroke-width', d => d.w / Math.sqrt(K))
      .on('mousemove', (e, d) => {
        const p = d.p, t = $('#pvtip');
        t.innerHTML = co ? `<b>${esc(nameOf(S.lv, p[0], true))} ↔ ${esc(nameOf(S.lv, p[1], true))}</b><div><span class="v">${f0(p[2])}</span> <span class="m">patents co-invented by inventors in both (fractional, 2021–2025)</span></div>`
          : `<b>${esc(nameOf(S.lv, p[0], true))} → ${esc(nameOf(S.lv, p[1], true))}</b><div><span class="v">${f0(p[2])}</span> <span class="m">patents by organizations headquartered in the first, invented in the second (2021–2025)${p[3] ? `; ${f0(p[3])} by CPI companies` : ''}</span></div>`;
        t.style.display = 'block'; const r = $('#pvwrap').getBoundingClientRect(); t.style.left = Math.min(e.clientX - r.left + 14, r.width - 290) + 'px'; t.style.top = (e.clientY - r.top + 14) + 'px';
      }).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (e, d) => { e.stopPropagation(); const o = d.p[0] === k ? d.p[1] : d.p[0]; if (isArea(o)) select(o); });
  }
  function lodesYear(a) {
    const sts = new Set(a.cty.map(f => f.slice(0, 2)));
    if (sts.has('02')) return sts.size > 1 ? '2024; Alaska counties 2016' : '2016';
    if (sts.has('26')) return sts.size > 1 ? '2024; Michigan counties 2021' : '2021';
    return String(D.flo.years.default);
  }
  // ---- panel ----
  const reg = () => window.Atlas.reg.pillars.find(p => p.id === S.pid);
  function rowsTable(A, mz, n) {
    // (review 2026-12-01) a county's ERS policy type is a flag: at county and atlas-unit level its share is 0% or 100%, so no ranked list
    if (/^e_/.test(mz.k) && (S.lv === 'county' || S.lv === 'unit')) return { html: '', note: 'Each county is in or out of this USDA type, so counties and atlas units are 0% or 100% and are not listed; switch to metros, divisions, CSAs or the larger atlas levels for shares.' };
    const big = S.lv === 'county' ? 100000 : 250000;
    let list = A.list.filter(a => a.k && a.m[mz.k] != null && isFinite(a.m[mz.k]) && passA(a));
    if (mz.ratio && allTiers()) list = list.filter(a => a.b.pop >= big);   // total residents (a 16–64 floor dropped retiree resorts such as Naples and Atlantic City)
    const full = list.sort((x, y) => y.m[mz.k] - x.m[mz.k]), asc = !!S.asc && mz.kind !== 'cat';
    list = asc ? full.slice(-n).reverse() : full.slice(0, n);
    const mx = d3.max(full, a => Math.abs(a.m[mz.k])) || 1;
    const showRank = !isCtx(S.pid), rankOf = i => asc ? full.length - i : i + 1;
    const ord = `<div class="seg ord" role="group" aria-label="Order"><button type="button" data-asc="0" aria-pressed="${!asc}">Highest first</button><button type="button" data-asc="1" aria-pressed="${asc}">Lowest first</button></div>`;
    const body = list.map((a, i) => `<tr><td class="n s">${showRank ? rankOf(i) : ''}</td><td class="barcell"><button type="button" class="lnk" data-k="${esc(a.k)}">${esc(nameOf(S.lv, a.k, true))}</button><span class="bar" style="width:${Math.max(2, 100 * Math.abs(a.m[mz.k]) / mx)}%"></span></td><td class="n">${esc(mz.f(a.m[mz.k]))}</td></tr>`).join('');
    return { html: `${ord}<table class="l"><tbody>${body}</tbody></table>`, note: (tierText() ? `Size filter: ${tierText()} residents. ` : mz.ratio ? `Areas with at least ${f0(big)} residents. ` : '') };
  }
  function wire(host) {
    host.querySelectorAll('[data-k]').forEach(b => b.onclick = () => { const lv = b.dataset.lv; if (lv && lv !== S.lv) setLevel(lv, true); select(b.dataset.k); });
    host.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { S.m[S.pid] = b.dataset.m; $('#pvm').value = b.dataset.m; applyMeasure(); });   // updates the link and the display mode too (review 2026-12-05)
    host.querySelectorAll('[data-asc]').forEach(b => b.onclick = () => { S.asc = b.dataset.asc === '1'; panel(); pushHash(); });
    const back = host.querySelector('.back button'); if (back) back.onclick = () => (S.cmp ? endCmp() : select(null));
    host.querySelectorAll('[data-th]').forEach(b => b.onclick = () => { S.thp[S.pid] = +b.dataset.th; cache.clear(); render(); panel(); });
    host.querySelectorAll('[data-mmode]').forEach(b => b.onclick = () => { S.mmode = b.dataset.mmode; S.mreg = null; render(); panel(); });
    host.querySelectorAll('[data-mvar]').forEach(b => b.onclick = () => { S.mvar = b.dataset.mvar; S.mreg = null; if (S.mvar.startsWith('g6')) S.mk = 24; if (S.mvar === 'md') S.mk = 30; if (S.mvar === 'md5') S.mk = 10; if (S.mvar === 'md10') S.mk = 20; if (S.mvar === 'md20') S.mk = 30; if (S.mvar === 'man') S.mk = mkRange()[1]; mkClamp(); render(); panel(); });
    host.querySelectorAll('[data-mk]').forEach(b => b.onclick = () => { S.mk = +b.dataset.mk; mkClamp(); S.mreg = null; render(); panel(); });
    { const r = host.querySelector('#pvmk'); if (r) { r.oninput = () => { S.mk = +r.value; S.mreg = null; render(); }; r.onchange = () => { S.mk = +r.value; panel(); }; } }
    host.querySelectorAll('[data-msc]').forEach(b => b.onclick = () => { S.msc = b.dataset.msc; S.mreg = null; render(); panel(); });
    host.querySelectorAll('[data-mreg]').forEach(b => b.onclick = () => { S.mreg = b.dataset.mreg === '' ? null : +b.dataset.mreg; render(); panel(); });
    host.querySelectorAll('[data-frk]').forEach(b => b.onclick = () => { S.frk[meas().src] = +b.dataset.frk; render(); panel(); });
    // (review 2026-12-01) the panel is redrawn on every change: focus and scroll come back to the same control, so the
    // arrow keys keep moving a slider and typed shares are kept in the link
    const keep = (sel, fn) => { const sc = [host, host.parentElement].map(e => e ? e.scrollTop : 0); fn(); const el = host.querySelector(sel); if (el) el.focus({ preventScroll: true }); [host, host.parentElement].forEach((e, i) => { if (e) e.scrollTop = sc[i]; }); };
    host.querySelectorAll('[data-cw]').forEach(r => r.onchange = () => keep(`[data-cw="${r.dataset.cw}"]`, () => { S.cw[r.dataset.cw] = Math.round(+r.value * 10) / 10; if (!cwSum()) S.cw[r.dataset.cw] = 1; render(); panel(); pushHash(); }));
    host.querySelectorAll('[data-cwp]').forEach(r => r.onchange = () => keep(`[data-cwp="${r.dataset.cwp}"]`, () => { setShare(r.dataset.cwp, +r.value); render(); panel(); pushHash(); }));
    host.querySelectorAll('[data-cat]').forEach(b => b.onclick = () => { setCat(b.dataset.catk, +b.dataset.cat); });
    host.querySelectorAll('[data-sub]').forEach(b => b.onclick = () => setSub(+b.dataset.sub));
    host.querySelectorAll('[data-catclear]').forEach(b => b.onclick = () => { S.cat = null; render(); panel(); });
    host.querySelectorAll('[data-cwreset]').forEach(b => b.onclick = () => { CPIL.forEach(([id]) => { S.cw[id] = CW0[id]; }); render(); panel(); pushHash(); });
    host.querySelectorAll('[data-act]').forEach(b => b.onclick = () => {
      const act = b.dataset.act;
      if (act === 'pick') { S.picking = true; S.pickNote = ''; drawSel(); panel(); }
      if (act === 'cancelpick') { S.picking = false; S.pickNote = ''; drawSel(); panel(); }
      if (act === 'swap') { [S.sel, S.cmp] = [S.cmp, S.sel]; sync(); }
      if (act === 'endcmp') endCmp();
    });
  }
  // ---- Regions pillar: build regions interactively from flow networks (engine in js/regions-engine.js) ----
  const RX = { unit: 'cbsa', anchors: [], pins: {}, col: {}, par: {}, w: { comm: 1, mig: 1, pat: 1, dep: 0, con: 0, ptn: 0, air: 0 }, lambda: 150, maxd: 450, strand: true,
    click: 'select', sel: null, su: null, hist: [], minPop: 50000, opts: null, optGen: 0, busy: '', grow: 20, gm: 'best', sm: 'pair', eng: {}, res: null, hash: null, fixed: null, cN: 30, cMin: 100000, bover: null, B: null, cmp: null, color: 'reg', IX: null, nest: [], show: 0, nM: 8, nm: 'comm', nestNote: '', split: false, nets: {}, t: 2, T: [0, 1, 2, 3].map(() => ({ anchors: [], pins: {}, col: {}, par: {}, fixed: null })), TN: ['Sub-national', 'State', 'Metropolitan', 'District'], rel: ['down', 'down', 'down', 'down'], TC: null, grp: null, ptier: -1 };
  const RXF = { comm: 'Commuting', mig: 'Migration', pat: 'Patient travel', dep: 'Deposit control', con: 'Federal contracts', ptn: 'Patents', air: 'Air trips' };
  const RXU = { cbsa: 'CBSAs', div: 'Divisions', county: 'Counties' };
  const rxUnitOf = (f, unit) => { const x = D.xw[f]; if (!x) return null; return unit === 'county' ? f : unit === 'div' ? (x[3] || x[2] || 'c' + f) : (x[2] || 'c' + f); };
  const rxCfg = () => ({ w: RX.w, lambda: RX.lambda, maxd: RX.maxd });
  const rxKey = unit => (unit || RX.unit) + (RX.split ? '' : '-whole');
  const rxE = () => RX.eng[rxKey()];
  async function rxEnsure(unit) {
    unit = unit || RX.unit; const key = rxKey(unit); if (RX.eng[key]) return RX.eng[key];
    const rp = window.Atlas.reg.pillars.find(p => p.id === 'regions');
    if (!RX.nets[unit]) RX.nets[unit] = await getJSON(rp.files['network_' + unit]);
    const net = RX.split ? RX.nets[unit] : rxWhole(RX.nets[unit], unit);
    const e = window.RegionEngine.Engine(net); e.configure(rxCfg());
    e.cu = new Map(); e.cty = Array.from({ length: e.n }, () => []);
    const hasLA = e.idx.has('LA0');
    for (const f of Object.keys(D.xw)) { if (hasLA && f === '06037') continue; const c = rxUnitOf(f, unit), i = e.idx.get(c); if (i != null) { e.cu.set(f, i); e.cty[i].push(f); } }
    const G = D.ct.objects.counties.geometries, nbC = topojson.neighbors(G), adj = Array.from({ length: e.n }, () => new Set()), gid = g => String(g.id).padStart(5, '0');
    nbC.forEach((l, i) => { const u = e.cu.get(gid(G[i])); if (u == null) return; l.forEach(j => { const v = e.cu.get(gid(G[j])); if (v != null && v !== u) adj[u].add(v); }); });
    // Los Angeles County pieces: drawn from their own outlines, adjacency from the pieces file
    if (!RX.LA) { try { RX.LA = await getJSON(rp.files.la_pieces); } catch (er) { RX.LA = null; } }
    if (RX.LA) Object.entries(RX.LA.adj).forEach(([pc, l]) => { const u = e.idx.get(pc); if (u == null) return; e.cu.set(pc, u); l.forEach(x => { const v = x.startsWith('LA') ? e.idx.get(x) : e.cu.get(x); if (v != null && v !== u) { adj[u].add(v); adj[v].add(u); } }); });
    e.adj = adj.map(s => [...s]);
    RX.eng[key] = e;
    if (!RX.B) { try { RX.B = (await getJSON(rp.files.benchmarks)).sets; } catch (er) { RX.B = null; } }
    return e;
  }
  const rxName = (e, i) => e.units[i][1];
  // Los Angeles County whole again: the four pieces merge into the county (county level), its division (division level)
  // or, with Orange County, the Los Angeles metro (CBSA level); flows between merged units become internal
  function rxWhole(net, unit) {
    const tgt = unit === 'county' ? ['06037', 'Los Angeles, CA'] : unit === 'div' ? ['31084', 'Los Angeles, CA'] : ['31080', 'Los Angeles, CA'];
    const isM = c => /^LA\d$/.test(c) || (unit === 'cbsa' && c === '31080');
    const nf = net.flows.length, U = [], map = new Map(), mi = net.flows.indexOf('mig'), ci = net.flows.indexOf('comm');
    let m = null;
    net.units.forEach((u, i) => {
      if (!isM(u[0])) { map.set(i, U.length); U.push(u.slice()); return; }
      if (!m) { m = [tgt[0], tgt[1], 0, 0, 0].concat(new Array(nf + 3).fill(0)); map.set('m', U.length); U.push(m); }
      map.set(i, map.get('m')); m[2] += u[2]; m[3] += u[2] * u[3]; m[4] += u[2] * u[4]; for (let q = 5; q < u.length; q++) m[q] += u[q] || 0;
    });
    if (!m) return net;
    m[3] /= m[2]; m[4] /= m[2];
    const M = new Map(), gk = (a, b) => a < b ? a + ',' + b : b + ',' + a;
    for (const e of net.edges) {
      const a = map.get(e[0]), b = map.get(e[1]);
      if (a === b) { for (let q = 0; q < nf; q++) { const v = e[3 + q] || 0; if (!v) continue; if (q === ci) m[5 + nf] += v; if (q === mi || q >= 3) m[5 + q] -= 2 * v; } continue; }
      const k = gk(a, b); let row = M.get(k); if (!row) { row = [Math.min(a, b), Math.max(a, b), 0].concat(new Array(nf).fill(0)); M.set(k, row); } for (let q = 0; q < nf; q++) row[3 + q] += e[3 + q] || 0;
    }
    const r = Math.PI / 180, km = (a, b) => 12742 * Math.asin(Math.sqrt(Math.sin((b[3] - a[3]) * r / 2) ** 2 + Math.cos(a[3] * r) * Math.cos(b[3] * r) * Math.sin((b[4] - a[4]) * r / 2) ** 2));
    const edges = [...M.values()].map(row => { row[2] = Math.round(km(U[row[0]], U[row[1]])); return row; });
    for (let q = 5; q < 5 + nf; q++) m[q] = Math.max(0, m[q]);
    return { ...net, units: U, edges };
  }
  // the switch: pieces <-> whole county, anchors carried across
  function rxSetSplit(on) {
    if (on === RX.split) return; RX.su = null;
    const whole = RX.unit === 'county' ? '06037' : RX.unit === 'div' ? '31084' : '31080';
    rxPush(); const na = [], seen = new Set(), col = {};
    const cv = c => on ? (c === whole ? 'LA0' : c) : (/^LA\d$/.test(c) ? whole : c);
    RX.anchors.forEach(c => { const n = cv(c); if (!seen.has(n)) { seen.add(n); na.push(n); if (RX.col[c] != null && col[n] == null) col[n] = RX.col[c]; } });
    RX.T.forEach((T, k) => { if (k === RX.t) return; const s2 = new Set(); T.anchors = T.anchors.map(cv).filter(x => !s2.has(x) && s2.add(x)); T.pins = {}; T.col = {}; T.par = {}; T.fixed = null; });
    RX.split = on; RX.anchors = na; RX.col = col; RX.pins = {}; RX.par = {}; RX.su = null; RX.fixed = null; RX.res = null; RX.opts = null; RX.IX = null; RX.cmp = null; RX.sel = null;
    RX.busy = 'Rebuilding the network…'; panel();
    rxEnsure().then(() => { RX.busy = ''; rxRefresh(true); });
  }
  // assignment, region totals, colours
  // ---- tiers: four nested region sets; the active one is edited, each stays inside the nearest non-empty tier above ----
  function rxSave() { RX.T[RX.t] = { anchors: RX.anchors, pins: RX.pins, col: RX.col, par: RX.par, fixed: RX.fixed }; }
  function rxLoad(t) { const T = RX.T[t]; RX.t = t; RX.su = null; RX.anchors = T.anchors; RX.pins = T.pins; RX.col = T.col; RX.par = T.par; RX.fixed = T.fixed; RX.sel = null; RX.opts = null; RX.IX = null; RX.cmp = null; RX.hist = []; }
  const rxParentOf = (t, skip) => { for (let k = t - 1; k >= 0; k--) if (k !== skip && RX.T[k].anchors.length) return k; return -1; };
  // rel[k]: how tier k and the nearest non-empty tier below relate: 'down' = the lower tier fits inside k; 'up' = k is built from whole lower regions
  const rxCP = (t, skip) => { const p = rxParentOf(t, skip); return p >= 0 && RX.rel[p] !== 'up' ? p : -1; };
  const rxChildOf = t => { for (let k = t + 1; k < RX.TN.length; k++) if (RX.T[k].anchors.length) return k; return -1; };
  function rxTierRes(t, skip) {
    if (t === RX.t) rxSave();
    const key = t + ':' + (skip == null ? '' : skip); RX.TC = RX.TC || {}; if (RX.TC[key] !== undefined) return RX.TC[key];
    const e = rxE(), T = RX.T[t]; T.anchors = T.anchors.filter(c => e.idx.has(c));
    if (!T.anchors.length) return (RX.TC[key] = null);
    const p = rxCP(t, skip), P = p >= 0 ? rxTierRes(p, skip) : null;
    if (P) { const have = new Set(T.anchors.map(c => P.lab[e.idx.get(c)])); P.an.forEach((a, i) => { if (!have.has(i)) T.anchors.push(e.units[a][0]); }); }   // every parent region keeps a region below it
    let an = T.anchors.map(c => e.idx.get(c)); const pins = {}, grp = P ? P.lab : null, psig = P ? P.an.join('.') : '';
    Object.entries(T.pins).forEach(([u, a]) => { const ui = e.idx.get(u), ai = e.idx.get(a); if (ui != null && ai != null && an.includes(ai)) pins[ui] = ai; });
    const FX = T.fixed && T.fixed.unit === RX.unit && T.fixed.n === an.length && (T.fixed.psig || '') === psig ? T.fixed : null; if (T.fixed && !FX) T.fixed = null;
    let lab;
    if (FX) { lab = Int32Array.from(FX.lab); if (RX.strand && FX.kind === 'comm') e.strand(lab, an, e.adj, pins, grp); }
    else lab = e.assign(an, { pins, adj: e.adj, strand: RX.strand, grp });
    // bottom-up: this tier is built from whole regions of the nearest tier below; each of them joins the region of this
    // tier that holds most of its residents (or the one whose anchor it contains), so nothing is split
    if (RX.rel[t] === 'up') { const c = rxChildOf(t), C = c >= 0 ? rxTierRes(c) : null;
      if (C) {
        const k = C.an.length, w = Array.from({ length: k }, () => new Map()), map = new Int32Array(k).fill(-1);
        for (let u = 0; u < e.n; u++) { const a = C.lab[u], b = lab[u]; if (a >= 0 && b >= 0) w[a].set(b, (w[a].get(b) || 0) + e.pop[u] + 1e-9); }
        an.forEach((a, i) => { const cr = C.lab[a]; if (cr >= 0 && (map[cr] < 0 || e.pop[a] > e.pop[an[map[cr]]])) map[cr] = i; });
        for (let a = 0; a < k; a++) if (map[a] < 0) { let bb = -1, bv = -1; w[a].forEach((v, b) => { if (v > bv) { bv = v; bb = b; } }); map[a] = bb; }
        lab = lab.map((x, u) => C.lab[u] >= 0 ? map[C.lab[u]] : x);
        const used = new Set(map); if (used.size < an.length) { const keep = an.map((a, i) => i).filter(i => used.has(i)), re = new Map(keep.map((i, j) => [i, j])); T.anchors = keep.map(i => T.anchors[i]); an = keep.map(i => an[i]); lab = lab.map(x => x >= 0 ? re.get(x) : x); T.fixed = null; }
      } }
    return (RX.TC[key] = { lab, an, grp, p, psig, t });
  }
  function rxTierR(TR) { if (!TR.R) TR.R = rxE().regions(TR.lab, TR.an); return TR.R; }
  // regions from labels (communities, a benchmark, groups) kept inside the parent tier: a label spanning several parent
  // regions becomes one region in each; pieces under minPop join the nearest region in the same parent
  function rxInParent(lab0, minPop) {
    const e = rxE(), p = rxCP(RX.t), P = p >= 0 ? rxTierRes(p) : null, key = u => P ? lab0[u] + '|' + P.lab[u] : String(lab0[u]);
    const pp = new Map(), top = new Map();
    for (let u = 0; u < e.n; u++) { if (lab0[u] < 0) continue; const k = key(u); pp.set(k, (pp.get(k) || 0) + e.pop[u]); if (!top.has(k) || e.pop[u] > e.pop[top.get(k)]) top.set(k, u); }
    const keepK = [...pp.keys()].filter(k => pp.get(k) >= minPop), hasP = new Set(P ? keepK.map(k => P.lab[top.get(k)]) : []);
    if (P) [...pp.keys()].forEach(k => { const g = P.lab[top.get(k)]; if (!hasP.has(g)) { const best = [...pp.keys()].filter(x => P.lab[top.get(x)] === g).sort((a, b) => pp.get(b) - pp.get(a))[0]; keepK.push(best); hasP.add(g); } });
    keepK.sort((a, b) => pp.get(b) - pp.get(a));
    const ki = new Map(keepK.map((k, i) => [k, i])), anchors = keepK.map(k => top.get(k)), lab = new Int32Array(e.n).fill(-1);
    const loose = []; for (let u = 0; u < e.n; u++) { const i = lab0[u] >= 0 ? ki.get(key(u)) : undefined; if (i != null) lab[u] = i; else loose.push(u); }
    if (loose.length) { const L = e.assign(anchors, { grp: P ? P.lab : null }); for (const u of loose) lab[u] = L[u]; }
    return { lab, anchors, psig: P ? P.an.join('.') : '' };
  }
  async function rxFillFromBelow(M, method) {
    const c = rxChildOf(RX.t); if (c < 0) return; const e = rxE();
    RX.busy = 'Grouping the ' + RX.TN[c] + ' regions…'; panel(); await rxTick(); RX.TC = null;
    const CR = rxTierRes(c, RX.t), k = CR.an.length, ag = e.aggregate(CR.lab, k), eng = window.RegionEngine.Engine(ag).configure({ w: RX.w, lambda: RX.lambda * 3, maxd: 3000 });
    const adjS = Array.from({ length: k }, () => new Set());
    for (let u = 0; u < e.n; u++) { const a = CR.lab[u]; if (a < 0) continue; for (const v of e.adj[u]) { const b = CR.lab[v]; if (b >= 0 && b !== a) adjS[a].add(b); } }
    const adj = adjS.map(x => [...x]); M = Math.max(1, Math.min(k, M | 0)); let lab2;
    if (method === 'comm') { const r = eng.communitiesN(M, 0); lab2 = Int32Array.from(r.lab); eng.strand(lab2, r.anchors, adj); }
    else { const an = [Array.from({ length: k }, (_, i) => i).sort((a, b) => eng.pop[b] - eng.pop[a])[0]]; lab2 = eng.assign(an, { adj });
      while (an.length < M) { const op = eng.options(an, lab2, { minPop: 0, top: 1 })[0]; if (!op) break; an.push(op.unit); lab2 = eng.assign(an, { adj }); if (an.length % 5 === 0) await rxTick(); } }
    const lab0 = new Int32Array(e.n).fill(-1); for (let u = 0; u < e.n; u++) if (CR.lab[u] >= 0) lab0[u] = lab2[CR.lab[u]];
    const r = rxInParent(lab0, 0); rxPush();
    RX.anchors = r.anchors.map(u => e.units[u][0]); RX.pins = {}; RX.par = {};
    RX.fixed = { unit: RX.unit, kind: 'group', lab: Array.from(r.lab), n: r.anchors.length, psig: r.psig, from: RX.TN[c] };
    RX.busy = ''; RX.sel = null; rxRefresh(true);
  }
  // live statistics per tier: regions, and mean and standard deviation of units and residents per region
  function rxStatsTable() {
    const e = rxE(); if (!e) return ''; const rows = [];
    RX.TN.forEach((tn, k) => { const T = k === RX.t ? RX.anchors : RX.T[k].anchors; if (!T.length) return; const TR = rxTierRes(k); if (!TR) return;
      const R = rxTierR(TR).filter(g => g.n > 0), m = d3.mean(R, g => g.n), sd = d3.deviation(R, g => g.n) || 0, mp = d3.mean(R, g => g.pop), sp = d3.deviation(R, g => g.pop) || 0;
      rows.push(`<tr${k === RX.t ? ' class="on"' : ''}><td>${esc(tn)}${k < RX.T.length - 1 && RX.rel[k] === 'up' ? ' <span class="small" title="Built bottom-up from the tier below">↑</span>' : ''}</td><td class="n">${f0(R.length)}</td><td class="n">${f1(m)} <span class="small">± ${f1(sd)}</span></td><td class="n">${big(mp)} <span class="small">± ${big(sp)}</span></td><td class="n">${mp ? pc(sp / mp) : ''}</td></tr>`); });
    return rows.length ? `<table class="l"><thead><tr><td class="s">Tier</td><td class="n s">Regions</td><td class="n s">Units per region</td><td class="n s">Residents per region</td><td class="n s" title="Coefficient of variation of residents per region">CV</td></tr></thead><tbody>${rows.join('')}</tbody></table><p class="small">Mean ± standard deviation across the tier's regions; CV = standard deviation ÷ mean of residents. ↑ = built bottom-up from the tier below.</p>` : '';
  }
  function rxTierAdd(where) { rxSave(); const at = where === 'above' ? RX.t : RX.t + 1; RX.T.splice(at, 0, { anchors: [], pins: {}, col: {}, par: {}, fixed: null }); RX.TN.splice(at, 0, 'New tier'); RX.rel.splice(at, 0, 'down'); rxLoad(at); rxRefresh(true); }
  function rxTierRemove() { if (RX.T.length < 2) return; RX.T.splice(RX.t, 1); RX.TN.splice(RX.t, 1); RX.rel.splice(RX.t, 1); rxLoad(Math.min(RX.t, RX.T.length - 1)); rxRefresh(true); }
  function rxFillFromAbove() { const p = rxParentOf(RX.t); if (p < 0) return; RX.TC = null; const P = rxTierRes(p), e = rxE(); rxPush(); RX.anchors = P.an.map(u => e.units[u][0]); RX.pins = {}; RX.par = {}; RX.col = { ...RX.T[p].col }; RX.sel = null; rxRefresh(true); }
  function rxRun() {
    const e = rxE(); if (!e) return null;
    RX.TC = null; const TR = rxTierRes(RX.t); RX.anchors = RX.T[RX.t].anchors; RX.fixed = RX.T[RX.t].fixed;
    RX.ptier = rxParentOf(RX.t); RX.grp = TR ? TR.grp : null;
    const an = TR ? TR.an : [], lab = TR ? TR.lab : new Int32Array(e.n).fill(-1);
    const R = e.regions(lab, an);
    const gi = D.base.fields.indexOf('gdp');
    R.forEach(r => { r.gdp = 0; r.cin = 0; r.cout = 0; r.la = 0; r.lo = 0; });
    for (let u = 0; u < e.n; u++) { const r = R[lab[u]]; if (!r) continue; r.la += e.pop[u] * e.lat[u]; r.lo += e.pop[u] * e.lon[u]; e.cty[u].forEach(f => { const v = D.base.rows[f]; if (v) r.gdp += v[gi]; }); }
    R.forEach(r => { r.la /= r.pop || 1; r.lo /= r.pop || 1; });
    // commuting kept inside each region (self-containment of its between-unit commuting)
    const ci = e.flows.indexOf('comm');
    for (const ed of e.edges) { const v = ed[3 + ci]; if (!v) continue; const a = lab[ed[0]], b = lab[ed[1]]; if (a < 0 || b < 0) continue; if (a === b) R[a].cin += v; else { R[a].cout += v; R[b].cout += v; } }
    const kept = an.length ? e.kept(lab) : null, cost = an.length ? e.cost(lab, an) : null;
    rxColour(e, R, lab);
    RX.res = { e, an, lab, R, kept, cost }; RX.cmp = null; return RX.res;
  }
  // colours: neighbouring regions (sharing a border) never share a colour; a region keeps its colour while it can
  function rxColour(e, R, lab) {
    const dist = (a, b) => Math.hypot((a.lo - b.lo) * Math.cos((a.la + b.la) / 2 * Math.PI / 180), a.la - b.la);
    const nbr = R.map(() => new Set());
    for (let u = 0; u < e.n; u++) { const a = lab[u]; if (a < 0) continue; for (const v of e.adj[u]) { const b = lab[v]; if (b >= 0 && b !== a) { nbr[a].add(b); nbr[b].add(a); } } }
    const col = new Array(R.length).fill(-1), order = R.map((r, i) => i).sort((a, b) => nbr[b].size - nbr[a].size || R[b].pop - R[a].pop);
    for (const i of order) {
      const used = new Set([...nbr[i]].map(j => col[j]).filter(c => c >= 0)), code = RX.anchors[i], prev = RX.col[code];
      const ban = RX.par[code] != null && nbr[i].size ? RX.col[RX.par[code]] : null;
      if (prev != null && !used.has(prev)) { col[i] = prev; continue; }
      let best = -1, bd = -1;
      for (let c = 0; c < 8; c++) { if (used.has(c) || c === ban) continue; let md = Infinity; R.forEach((o, j) => { if (j !== i && col[j] === c) md = Math.min(md, dist(R[i], o)); }); if (md > bd) { bd = md; best = c; } }
      if (best < 0) for (let c = 0; c < 8; c++) if (!used.has(c)) { best = c; break; }
      col[i] = best < 0 ? 0 : best;
    }
    R.forEach((r, i) => { RX.col[RX.anchors[i]] = col[i]; });
  }
  // centrality and integration indices: hub pull, reach (nodal hierarchy), integration within regions, self-containment
  const RXD = { hub: 'Jobs ÷ resident workers and hospital stays treated ÷ stays by residents (geometric mean); above 1 draws people in.', reach: 'Residents of the places that look to it first: each place looks to the larger place it is most strongly linked to, and so on up.', int: 'Share of each place\u2019s flow links that stay inside its region.', self: 'Resident workers who work in the same place (LODES 2024).' };
  const RXI = { reg: 'Regions', hub: 'Hub pull', reach: 'Reach', int: 'Integration', self: 'Self-containment' };
  function rxIdx() {
    const e = rxE(); if (!e) return null; const r = RX.res;
    if (!RX.IX || RX.IX.e !== e || RX.IX.cfg !== e.cfg) { const h = e.hierarchy(); RX.IX = { e, cfg: e.cfg, pull: Array.from({ length: e.n }, (_, u) => e.pull(u)), par: h.par, reach: h.reach, us: Float64Array.from({ length: e.n }, (_, u) => e.unitSelf(u)), lab: null }; }
    const X = RX.IX;
    if (r && r.an.length && X.lab !== r.lab) { X.lab = r.lab; X.int = e.integration(r.lab); X.rs = e.regionStats(r.lab, r.an.length); }
    if (!r || !r.an.length) { X.lab = null; X.int = null; X.rs = null; }
    return X;
  }
  function rxVal(u) {
    const X = rxIdx(); if (!X) return NaN;
    return RX.color === 'hub' ? X.pull[u].hub : RX.color === 'reach' ? X.reach[u] : RX.color === 'int' ? (X.int ? X.int[u] : NaN) : RX.color === 'self' ? X.us[u] : NaN;
  }
  function rxScale() {
    const dk = dark(), lo = '#d0704f', mid = dk ? '#3a3a3a' : '#f1f0ec', hi = dk ? '#5d8fd0' : '#2f64a8';
    if (RX.color === 'hub') { const f = d3.scaleDiverging([Math.log(0.5), 0, Math.log(2)], t => t < 0.5 ? d3.interpolateRgb(lo, mid)(t * 2) : d3.interpolateRgb(mid, hi)((t - 0.5) * 2)).clamp(true); return { fn: v => f(Math.log(v)), labs: ['0.5×', '1×', '2×+'] }; }
    if (RX.color === 'reach') { const f = d3.scaleSequentialLog([1e4, 3e7], d3.interpolateRgb(mid, hi)).clamp(true); return { fn: v => v > 0 ? f(Math.max(v, 1e4)) : mid, labs: ['none', '1 million', '30 million'] }; }
    const dom = RX.color === 'self' ? [0.4, 1] : [0.3, 1], f = d3.scaleSequential(dom, t => t < 0.5 ? d3.interpolateRgb(lo, mid)(t * 2) : d3.interpolateRgb(mid, hi)((t - 0.5) * 2)).clamp(true);
    return { fn: f, labs: [pc(dom[0]) + ' or less', pc((dom[0] + dom[1]) / 2), pc(dom[1])] };
  }
  const rxCol = i => MEGC[dark() ? 'dark' : 'light'][RX.col[RX.anchors[i]] || 0];
  const rxRegOfF = f => { const r = RX.res; if (!r || !r.an.length) return null; const u = r.e.cu.get(f); return u == null ? null : r.lab[u] >= 0 ? r.lab[u] : null; };
  function rxFill(f) {
    if (RX.color !== 'reg') { const e = rxE(), u = e && e.cu.get(f); if (u == null) return css('--land'); const v = rxVal(u); if (!isFinite(v)) return css('--nodata'); const sc = RX._sc || (RX._sc = rxScale()); return sc.fn(v); }
    if (RX.show > 0 && RX.nest[RX.show - 1]) { const e = rxE(), u = e && e.cu.get(f); if (u == null) return css('--land'); const g = rxGroupOf(u, RX.show); return g < 0 ? css('--land') : MEGC[dark() ? 'dark' : 'light'][RX.nest[RX.show - 1].col[g] || 0]; }
    const r = rxRegOfF(f); if (r == null) return css('--land'); return RX.sel != null && r !== RX.sel ? css('--land-metro') : rxCol(r); }
  let gLA = null;
  function rxLA() {
    if (!gLA) gLA = root.insert('g', () => gMesh.node());
    const e = rxE(), on = S.pid === 'regions' && RX.LA && e && e.idx.has('LA0');
    if (!on) { gLA.selectAll('*').remove(); return; }
    gLA.selectAll('path.rxla').data(RX.LA.geo.features, d => d.id).join('path').attr('class', 'rxla').attr('d', path)
      .attr('fill', d => rxFill(d.id))
      .on('mousemove', (ev, d) => tipAt(ev, rxTip(d.id))).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (ev, d) => { ev.stopPropagation(); rxClick(d.id); });
  }
  function rxDraw() {
    const r = RX.res; if (!r || !r.an.length) { if (RX.bover && RX.B && RX.B[RX.bover]) { const bc = RX.B[RX.bover].county, gid = g => String(g.id).padStart(5, '0'); gSel.append('path').attr('class', 'pv-rxbm').attr('d', path(topojson.mesh(D.ct, D.ct.objects.counties, (a, b) => a !== b && bc[gid(a)] !== bc[gid(b)]))); } return; }
    const obj = D.ct.objects.counties, gid = g => String(g.id).padStart(5, '0');
    if (RX.bover && RX.B && RX.B[RX.bover]) { const bc = RX.B[RX.bover].county; gSel.append('path').attr('class', 'pv-rxbm').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && bc[gid(a)] !== bc[gid(b)]))); }
    const noLA = (a, b) => !(RX.LA && rxE().idx.has('LA0') && (gid(a) === '06037' || gid(b) === '06037'));
    gSel.append('path').attr('class', 'pv-rxb').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && noLA(a, b) && rxRegOfF(gid(a)) !== rxRegOfF(gid(b)))));
    if (RX.ptier >= 0) { const P = rxTierRes(RX.ptier), pof = id => { const u = r.e.cu.get(id); return u == null ? -1 : P.lab[u]; }; gSel.append('path').attr('class', 'pv-rxb2').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && noLA(a, b) && pof(gid(a)) !== pof(gid(b))))); }
    if (RX.show > 0 && RX.nest[RX.show - 1]) { const e = r.e, gof = id => { const u = e.cu.get(id); return u == null ? -1 : rxGroupOf(u, RX.show); }; gSel.append('path').attr('class', 'pv-rxb2').attr('d', path(topojson.mesh(D.ct, obj, (a, b) => a !== b && noLA(a, b) && gof(gid(a)) !== gof(gid(b))))); return; }
    if (RX.su != null && r.e.cty[RX.su]) { const fs = new Set(r.e.cty[RX.su]); const la = RX.LA && r.e.units[RX.su][0].startsWith('LA') ? RX.LA.geo.features.filter(f => f.id === r.e.units[RX.su][0]) : [];
      gSel.append('path').attr('class', 'pv-rxu').attr('d', path({ type: 'FeatureCollection', features: la.length ? la : D.feat.filter(f => fs.has(f.id)) })); }
    gSel.selectAll('circle.rxa').data(r.an.map((u, i) => ({ u, i, p: proj([r.e.lon[u], r.e.lat[u]]) })).filter(d => d.p)).join('circle').attr('class', 'rxa')
      .attr('cx', d => d.p[0]).attr('cy', d => d.p[1]).attr('r', 3.6 / K).attr('stroke-width', 1.2 / K)
      .on('mousemove', (ev, d) => tipAt(ev, `<b>${esc(rxName(r.e, d.u))}</b><div class="m">Anchor of region ${d.i + 1}</div>`)).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (ev, d) => { ev.stopPropagation(); RX.sel = RX.sel === d.i ? null : d.i; rxRefresh(false); });
  }
  function rxTip(f) {
    const r = RX.res, e = rxE(); if (!e) return '';
    const u = e.cu.get(f), cn = f.startsWith('LA') ? (RX.LA.geo.features.find(x => x.id === f) || { properties: {} }).properties.name + ' (part of Los Angeles County)' : nameOf('county', f);
    if (u == null) return `<b>${esc(cn)}</b><div class="m">Not in the regions network (Alaska, Hawaii and territories)</div>`;
    let h = `<b>${esc(RX.unit === 'county' ? cn : rxName(e, u))}</b>` + (RX.unit !== 'county' && (e.cty[u].length > 1 || f.startsWith('LA')) ? `<div class="m">${esc(cn)}</div>` : '');
    h += `<div><span class="m">Residents:</span> <span class="v">${big(e.pop[u])}</span></div>`;
    if (r && r.an.length && r.lab[u] >= 0) { const g = r.R[r.lab[u]]; h += `<div><span class="m">${esc(RX.TN[RX.t])}:</span> <span class="v">${esc(rxName(e, g.top))}</span> <span class="m">(${big(g.pop)} residents)</span></div>`; if (r.an.includes(u)) h += '<div class="m">Anchor</div>'; RX.TN.forEach((tn, k) => { if (k === RX.t || !RX.T[k].anchors.length) return; const TR = rxTierRes(k); if (!TR || TR.lab[u] < 0) return; const g = rxTierR(TR)[TR.lab[u]]; h += `<div><span class="m">${esc(tn)}:</span> <span class="v">${esc(rxName(e, g.top))}</span></div>`; }); for (let j = 1; j <= RX.nest.length; j++) { const L = RX.nest[j - 1], g = rxGroupOf(u, j); if (g >= 0) h += `<div><span class="m">Level ${j + 1}:</span> <span class="v">${esc(L.names[g])}</span> <span class="m">(${big(L.R[g].pop)})</span></div>`; } if (RX.pins[e.units[u][0]]) h += '<div class="m">Pinned</div>'; }
    { const X = rxIdx(); if (X) { const pl = X.pull[u]; h += `<div><span class="m">Hub pull:</span> <span class="v">${isFinite(pl.hub) ? f2(pl.hub) + '×' : '–'}</span> <span class="m">(jobs ${isFinite(pl.jobs) ? f2(pl.jobs) : '–'}, care ${isFinite(pl.care) ? f2(pl.care) : '–'})</span></div><div><span class="m">Reach:</span> <span class="v">${big(X.reach[u])}</span>${X.par[u] >= 0 ? ` <span class="m">· looks to ${esc(rxName(e, X.par[u]))}</span>` : ''}</div><div><span class="m">Self-containment:</span> <span class="v">${isFinite(X.us[u]) ? pc(X.us[u]) : '–'}</span>${X.int && isFinite(X.int[u]) ? ` <span class="m">· integration</span> <span class="v">${pc(X.int[u])}</span>` : ''}</div>`; } }
    h += `<div class="m">${RX.click === 'add' ? 'Click to add it as an anchor' : RX.click === 'move' ? 'Click to move it to a neighbouring region' : RX.click === 'pin' ? (RX.sel != null ? 'Click to pin it to the selected region' : 'Select a region first, then click to pin') : 'Click to select its region'}</div>`;
    return h;
  }
  function rxClick(f) {
    const e = rxE(); if (!e) return; const u = e.cu.get(f); if (u == null) return;
    const code = e.units[u][0];
    if (RX.click === 'add') { rxAdd(code); return; }
    if (RX.click === 'pin') { if (RX.sel == null) return; rxPush(); RX.pins[code] = RX.anchors[RX.sel]; rxRefresh(true); return; }
    const r = RX.res; if (!r || !r.an.length) { RX.click = 'add'; rxAdd(code); return; }
    if (RX.click === 'move') { RX.su = RX.su === u ? null : u; if (RX.su != null && r.lab[u] >= 0) RX.sel = r.lab[u]; rxRefresh(false); return; }
    const g = r.lab[u]; RX.sel = RX.sel === g ? null : g; rxRefresh(false);
  }
  const rxPush = (keep) => { RX.hist.push({ a: RX.anchors.slice(), p: { ...RX.pins }, f: RX.fixed }); if (!keep) RX.fixed = null; if (RX.hist.length > 100) RX.hist.shift(); };
  function rxAdd(code, par) {
    const e = rxE(); if (!e || RX.anchors.includes(code) || !e.idx.has(code)) return;
    rxPush(); const r = RX.res, u = e.idx.get(code);
    if (par === undefined && r && r.an.length && r.lab[u] >= 0) par = RX.anchors[r.lab[u]];
    if (par) RX.par[code] = par;
    RX.anchors.push(code); RX.sel = RX.anchors.length - 1; rxRefresh(true);
  }
  // assign a unit to a neighbouring region (2026-12-05): a pin to that region's anchor, kept in the link
  function rxMove(u, i) {
    const e = rxE(), r = RX.res; if (!e || !r || i == null || !r.R[i]) return;
    const code = e.units[u][0], a = RX.anchors[i]; if (!a) return;
    if (r.an.includes(u) || r.lab[u] === i) return;
    rxPush(); RX.pins[code] = a; RX.su = u; RX.sel = i; rxRefresh(true);
  }
  // the regions a unit borders (its own excluded), with the share of its link weight going to each; regions it may not join
  // (another region of the tier above, in a top-down tier) are flagged
  function rxNeighbours(u) {
    const e = rxE(), r = RX.res; if (!e || !r) return [];
    const own = r.lab[u], tie = new Map(); let tot = 0;
    for (const [v, w] of (e.nb && e.nb[u]) || []) { tot += w; const g = r.lab[v]; if (g >= 0) tie.set(g, (tie.get(g) || 0) + w); }
    const near = new Set(); (e.adj[u] || []).forEach(v => { const g = r.lab[v]; if (g >= 0 && g !== own) near.add(g); });
    const G = RX.grp;
    return [...near].map(g => ({ g, tie: tot > 0 ? (tie.get(g) || 0) / tot : 0, ok: !G || G[r.an[g]] === G[u] })).sort((a, b) => (b.ok - a.ok) || (b.tie - a.tie) || (r.R[b.g].pop - r.R[a.g].pop))
      .concat([{ g: own, tie: tot > 0 ? (tie.get(own) || 0) / tot : 0, own: true }]);
  }
  function rxUnitCard() {
    const e = rxE(), r = RX.res, u = RX.su; if (!e || !r || u == null || u >= e.n) return '';
    const code = e.units[u][0], own = r.lab[u], pin = RX.pins[code], isA = r.an.includes(u);
    const L = rxNeighbours(u), mine = L.find(x => x.own), nbrs = L.filter(x => !x.own);
    const up = RX.rel[RX.t] === 'up' && rxChildOf(RX.t) >= 0, P = RX.ptier >= 0 ? RX.TN[RX.ptier] : '';
    const rows = nbrs.map(x => `<tr><td><i class="dot" style="background:${rxCol(x.g)}"></i>${esc(rxName(e, r.R[x.g].top))}${x.ok ? '' : ` <span class="small">(another ${esc(P)} region)</span>`}</td><td class="n">${pc(x.tie)}</td><td>${x.ok && !isA && !up ? `<button type="button" class="pvbtn" data-rxmove="${x.g}">Move here</button>` : ''}</td></tr>`).join('');
    return `<div class="card"><h3>${esc(rxName(e, u))} <button type="button" class="lnk" data-rxact="unsu">Close</button></h3>
      <p class="small">${big(e.pop[u])} residents · in <button type="button" class="lnk" data-rxsel="${own}"><i class="dot" style="background:${rxCol(own)}"></i>${esc(rxName(e, r.R[own].top))}</button>${mine ? ` (${pc(mine.tie)} of its link weight)` : ''}${pin ? ` · <b>moved by hand</b> <button type="button" class="lnk" data-rxunpin="${esc(code)}">return it to automatic</button>` : ''}</p>
      ${isA ? '<p class="note">This unit anchors its region; remove the anchor (✕ in the list) or make another unit the anchor before moving it.</p>' : up ? `<p class="note">This tier is built from whole ${esc(RX.TN[rxChildOf(RX.t)])} regions: move units in that tier.</p>` : ''}
      ${nbrs.length ? `<table class="l"><thead><tr><td class="s">Neighbouring region</td><td class="n s" title="Share of the unit's link weight (commuting, migration, patients and the other flows switched on) going to the region">Ties</td><td></td></tr></thead><tbody>${rows}</tbody></table>
      <p class="small">Regions the unit borders, with the share of its weighted flow links that go to each. A moved unit is pinned: it stays in its new region while anchors and settings change (stranded pieces are left alone), until you return it to automatic; Undo reverses the move.</p>` : '<p class="note">It borders no other region.</p>'}</div>`;
  }
  function rxRemove(i) { rxPush(); const c = RX.anchors[i]; RX.anchors.splice(i, 1); Object.keys(RX.pins).forEach(k => { if (RX.pins[k] === c) delete RX.pins[k]; }); RX.sel = null; rxRefresh(true); }
  function rxUndo() { const h = RX.hist.pop(); if (!h) return; RX.anchors = h.a; RX.pins = h.p; RX.fixed = h.f || null; RX.sel = null; rxRefresh(true); }
  function rxRefresh(changed) {
    RX._sc = null;
    if (changed && RX.nest.length) { RX.nest = []; RX.show = 0; RX.nestNote = 'Higher levels were cleared because the regions changed.'; }
    if (changed) { rxRun(); RX.opts = null; rxOptionsSoon(); }
    render(); drawSel(); panel();
    window.Atlas.setHash(hashOf());
  }
  const rxTick = () => new Promise(res => setTimeout(res, 0));
  // warm the distance cache for candidates in small batches, then rank them
  async function rxWarm(cands, gen) { const e = rxE(); for (let i = 0; i < cands.length; i++) { if (gen !== RX.optGen) return false; e.dist(cands[i]); if (i % 20 === 19) await rxTick(); } return true; }
  function rxCands(within) { const e = rxE(), r = RX.res, as = new Set(r ? r.an : []), out = []; for (let u = 0; u < e.n; u++) if (!as.has(u) && e.pop[u] >= RX.minPop && (within == null || (r && r.lab[u] === within))) out.push(u); return out; }
  let rxOptT = null;
  function rxOptionsSoon() { clearTimeout(rxOptT); const gen = ++RX.optGen; rxOptT = setTimeout(() => rxOptions(gen), 60); }
  async function rxOptions(gen) {
    const r = RX.res, e = rxE(); if (!r || !r.an.length) return;
    if (!await rxWarm(rxCands(), gen)) return;
    if (gen !== RX.optGen) return;
    RX.opts = e.options(r.an, r.lab, { minPop: RX.minPop, top: 12, grp: RX.grp });
    if (S.pid === 'regions') panel();
  }
  // first anchor: the large unit that minimises residents × flow distance on its own
  async function rxFirst() {
    const e = rxE(), c = []; for (let u = 0; u < e.n; u++) if (e.pop[u] >= (RX.unit === 'county' ? 800000 : 1500000)) c.push(u);
    let best = c[0], bv = Infinity;
    for (let i = 0; i < c.length; i++) { const d = e.dist(c[i]); let s = 0; for (let u = 0; u < e.n; u++) s += e.pop[u] * d[u]; if (s < bv) { bv = s; best = c[i]; } if (i % 10 === 9) await rxTick(); }
    return best;
  }
  async function rxSplit(i, method, quiet) {
    const r = RX.res, e = rxE(); if (!r || i == null || !r.an[i] && r.an[i] !== 0) return false;
    if (method === 'pair') {
      const sp = e.splitPair(r.an, r.lab, i); if (!sp) return false;
      const old = RX.anchors[i], A = e.units[sp.a][0], Bc = e.units[sp.b][0];
      if (!quiet) rxPush();
      const keep = A === old || Bc === old ? (A === old ? Bc : A) : null;
      if (keep) { RX.par[keep] = old; RX.anchors.push(keep); }
      else { RX.anchors[i] = A; RX.col[A] = RX.col[old]; RX.par[Bc] = A; RX.anchors.push(Bc); Object.keys(RX.pins).forEach(k => { if (RX.pins[k] === old) RX.pins[k] = A; }); }
    } else if (method === 'weak') {
      const w = e.splitWeak(r.an, r.lab, i); if (w < 0) return false;
      if (!quiet) rxPush(); RX.par[e.units[w][0]] = RX.anchors[i]; RX.anchors.push(e.units[w][0]);
    } else {
      const gen = ++RX.optGen; await rxWarm(rxCands(i), gen);
      const op = e.options(r.an, r.lab, { minPop: Math.min(RX.minPop, 10000), within: i, top: 1 })[0]; if (!op) return false;
      if (!quiet) rxPush(); RX.par[e.units[op.unit][0]] = RX.anchors[i]; RX.anchors.push(e.units[op.unit][0]);
    }
    if (!quiet) { RX.sel = null; rxRefresh(true); } return true;
  }
  async function rxGrow(target, method) {
    const e = rxE(); if (!e) return; target = Math.max(1, Math.min(600, target | 0));
    rxPush(); const gen0 = ++RX.optGen;
    if (!RX.anchors.length && RX.ptier >= 0) { RX.TC = null; const P = rxTierRes(RX.ptier); RX.anchors.push(...P.an.map(u => e.units[u][0])); rxRun(); }
    if (!RX.anchors.length) { RX.busy = 'Finding the first anchor…'; panel(); RX.anchors.push(e.units[await rxFirst()][0]); rxRun(); }
    while (RX.anchors.length < target) {
      if (RX.busy === 'stop') break;
      RX.busy = `Building: ${RX.anchors.length} of ${target} regions…`; panel(); await rxTick();
      const r = RX.res || rxRun(); let ok = false;
      if (method === 'best') {
        const gen = ++RX.optGen; await rxWarm(rxCands(), gen);
        const op = e.options(r.an, r.lab, { minPop: RX.minPop, top: 1, grp: RX.grp })[0];
        if (op) { RX.par[e.units[op.unit][0]] = RX.anchors[r.lab[op.unit]]; RX.anchors.push(e.units[op.unit][0]); ok = true; }
      } else {
        // split the most populous region, or the one with the highest residents × flow distance
        let bi = -1, bv = -1;
        if (method === 'largest') r.R.forEach((g, i) => { if (g.n > 1 && g.pop > bv) { bv = g.pop; bi = i; } });
        else { const c = new Float64Array(r.an.length); for (let u = 0; u < e.n; u++) if (r.lab[u] >= 0) c[r.lab[u]] += e.pop[u] * e.dist(r.an[r.lab[u]])[u]; c.forEach((v, i) => { if (r.R[i].n > 1 && v > bv) { bv = v; bi = i; } }); }
        if (bi >= 0) ok = await rxSplit(bi, 'pair', true);
      }
      if (!ok) break;
      rxRun(); render(); drawSel();
    }
    RX.busy = ''; RX.sel = null; rxRefresh(true);
  }
  function rxSetUnit(unit) {
    if (unit === RX.unit) return;
    // an anchor moves to the new level through its most populous county
    const from = RX.unit, ok = RX.anchors.slice(), conv = c => {
      let best = null, bp = -1;
      if (from === 'cbsa' && unit === 'div' && D.nm.cbsa[c] && !(RX.split && c === '31080')) {           // a divided metro maps to its title division (Washington, not Arlington)
        const ds = new Set(Object.values(D.xw).filter(x => x[2] === c && x[3]).map(x => x[3]));
        if (ds.size) { const t = [...ds].find(d => D.nm.div[d] && D.nm.div[d][1] === D.nm.cbsa[c][1]); if (t) return t; }
      }
      if (c.startsWith('LA')) return c;
      if (from === 'county') best = c; else Object.keys(D.xw).forEach(f => { const v = D.base.rows[f]; if (v && (f !== '06037' || !RX.split) && rxUnitOf(f, from) === c && v[2] > bp) { bp = v[2]; best = f; } });
      const r0 = c.startsWith('LA') ? c : best ? rxUnitOf(best, unit) : null; if (!RX.split) return r0 === '06037' && unit !== 'county' ? (unit === 'div' ? '31084' : '31080') : r0; return r0 === '06037' || r0 === '31084' ? 'LA0' : r0; };
    rxPush(); const col = {}, seen = new Set(), na = [];
    ok.forEach(c => { const n = conv(c); if (n && !seen.has(n)) { seen.add(n); na.push(n); if (RX.col[c] != null) col[n] = RX.col[c]; } });
    RX.T.forEach((T, k) => { if (k === RX.t) return; const s2 = new Set(); T.anchors = T.anchors.map(conv).filter(x => x && !s2.has(x) && s2.add(x)); T.pins = {}; T.col = {}; T.par = {}; T.fixed = null; });
    RX.fixed = null; RX.res = null; RX.opts = null; RX.IX = null; RX.cmp = null; RX.unit = unit; RX.anchors = na; RX.col = col; RX.pins = {}; RX.par = {}; RX.sel = null; RX.hist = []; void from;
    RX.busy = 'Loading the ' + (unit === 'county' ? 'county' : unit === 'div' ? 'division' : 'CBSA') + ' network…'; panel();
    rxEnsure(unit).then(e => { e.configure(rxCfg()); RX.busy = ''; rxRefresh(true); });
  }
  // flow communities as regions (anchors = each community's largest unit); edits switch back to anchor assignment
  async function rxComm(target, keepHist) {
    const e = rxE(); if (!e) return; if (!keepHist) rxPush();
    RX.busy = 'Finding flow communities…'; panel(); await rxTick();
    RX.TC = null; const r0 = e.communitiesN(Math.max(1, target | 0), RX.cMin), r = rxInParent(r0.lab, RX.cMin);
    RX.anchors = r.anchors.map(u => e.units[u][0]); RX.pins = {}; RX.par = {};
    RX.fixed = { unit: RX.unit, kind: 'comm', lab: Array.from(r.lab), n: r.anchors.length, gamma: r0.gamma, psig: r.psig };
    RX.busy = ''; RX.sel = null; rxRefresh(true);
  }
  // a benchmark set's regions on the current units (a CBSA takes the benchmark region holding most of its residents)
  function rxBenchLab(key) {
    const e = rxE(), B = RX.B && RX.B[key]; if (!e || !B) return null;
    const ids = new Map(), lab = new Int32Array(e.n).fill(-1), top = [];
    for (let u = 0; u < e.n; u++) {
      const w = new Map(); e.cty[u].forEach(f => { const b = B.county[f], v = D.base.rows[f]; if (b != null) w.set(b, (w.get(b) || 0) + (v ? v[2] : 0) + 1e-9); });
      let bb = null, bv = -1; w.forEach((v, b) => { if (v > bv) { bv = v; bb = b; } }); if (bb == null) continue;
      if (!ids.has(bb)) { ids.set(bb, ids.size); top.push(u); }
      const i = ids.get(bb); lab[u] = i; if (e.pop[u] > e.pop[top[i]]) top[i] = u;
    }
    if (top.length) { const D2 = top.map(a => e.dist(a)); for (let u = 0; u < e.n; u++) if (lab[u] < 0) { let bi = 0, bv = Infinity; D2.forEach((d, i) => { if (d[u] < bv) { bv = d[u]; bi = i; } }); lab[u] = bi; } }
    return { lab, top };
  }
  function rxBenchStart(key) {
    const e = rxE(), r0 = rxBenchLab(key); if (!r0) return; rxPush(); RX.TC = null; const r = rxInParent(r0.lab, 0);
    RX.anchors = r.anchors.map(u => e.units[u][0]); RX.pins = {}; RX.par = {};
    RX.fixed = { unit: RX.unit, kind: 'bench', key, lab: Array.from(r.lab), n: r.anchors.length, psig: r.psig }; RX.sel = null; rxRefresh(true);
  }
  // agreement with each benchmark, over lower-48 counties: adjusted Rand index, and the share of residents in the best-matching region both ways
  function rxCompare() {
    if (RX.cmp) return RX.cmp; const r = RX.res, e = rxE(); if (!r || !r.an.length || !RX.B) return null;
    const out = {}, C2 = x => x * (x - 1) / 2;
    for (const [key, B] of Object.entries(RX.B)) {
      const nij = new Map(), pij = new Map(), a = new Map(), b = new Map(), pa = new Map(), pb = new Map(); let n = 0, P = 0;
      for (const [f, bid] of Object.entries(B.county)) {
        const u = e.cu.get(f); if (u == null || r.lab[u] < 0) continue; const g = r.lab[u], v = D.base.rows[f], pp = v ? v[2] : 0, k = g + '|' + bid;
        nij.set(k, (nij.get(k) || 0) + 1); a.set(g, (a.get(g) || 0) + 1); b.set(bid, (b.get(bid) || 0) + 1); n++;
        pij.set(k, (pij.get(k) || 0) + pp); pa.set(g, (pa.get(g) || 0) + pp); pb.set(bid, (pb.get(bid) || 0) + pp); P += pp;
      }
      let idx = 0, sa = 0, sb = 0; nij.forEach(v => { idx += C2(v); }); a.forEach(v => { sa += C2(v); }); b.forEach(v => { sb += C2(v); });
      const ex = sa * sb / C2(n), mx = (sa + sb) / 2, ari = mx > ex ? (idx - ex) / (mx - ex) : null;
      const bestA = new Map(), bestB = new Map();
      pij.forEach((v, k) => { const [g, bid] = k.split('|'); if (v > (bestA.get(g) || 0)) bestA.set(g, v); if (v > (bestB.get(bid) || 0)) bestB.set(bid, v); });
      let mA = 0, mB = 0; bestA.forEach(v => { mA += v; }); bestB.forEach(v => { mB += v; });
      out[key] = { ari, mA: P ? mA / P : null, mB: P ? mB / P : null, k: b.size, cov: n };
    }
    return (RX.cmp = out);
  }
  // nesting: group the regions of the top level into larger regions on a network of the regions themselves
  function rxNestBase() { const n = RX.nest.length; if (!n) { const r = RX.res, e = rxE(); return r && r.an.length ? { eng: e, lab: r.lab, k: r.an.length, adj: e.adj } : null; } const L = RX.nest[n - 1]; return { eng: L.eng, lab: L.lab, k: L.k, adj: L.adj }; }
  function rxGroupCols(adj, R) {
    const nbr = R.map(() => new Set()); adj.forEach((l, a) => l.forEach(b => { if (a !== b) { nbr[a].add(b); nbr[b].add(a); } }));
    const col = new Array(R.length).fill(-1), order = R.map((r, i) => i).sort((a, b) => nbr[b].size - nbr[a].size || R[b].pop - R[a].pop);
    for (const i of order) { const used = new Set([...nbr[i]].map(j => col[j])); let c = 0; while (used.has(c) && c < 7) c++; col[i] = c; }
    return col;
  }
  async function rxNestAdd(M, method) {
    const B = rxNestBase(); if (!B) return;
    RX.busy = 'Grouping regions…'; panel(); await rxTick();
    const ag = B.eng.aggregate(B.lab, B.k), eng = window.RegionEngine.Engine(ag).configure({ w: RX.w, lambda: RX.lambda * 3, maxd: 3000 });
    const adjS = Array.from({ length: B.k }, () => new Set());
    for (let u = 0; u < B.lab.length; u++) { const a = B.lab[u]; if (a < 0) continue; for (const v of B.adj[u]) { const b = B.lab[v]; if (b >= 0 && b !== a) adjS[a].add(b); } }
    const adj = adjS.map(x => [...x]); M = Math.max(1, Math.min(B.k, M | 0));
    let anchors, lab;
    if (method === 'comm') { const r = eng.communitiesN(M, 0); anchors = r.anchors; lab = Int32Array.from(r.lab); eng.strand(lab, anchors, adj); }
    else {
      anchors = [Array.from({ length: B.k }, (_, i) => i).sort((a, b) => eng.pop[b] - eng.pop[a])[0]]; lab = eng.assign(anchors, { adj });
      while (anchors.length < M) { const op = eng.options(anchors, lab, { minPop: 0, top: 1 })[0]; if (!op) break; anchors.push(op.unit); lab = eng.assign(anchors, { adj }); if (anchors.length % 5 === 0) await rxTick(); }
    }
    const R = eng.regions(lab, anchors), st = eng.regionStats(lab, anchors.length);
    RX.nest.push({ k: anchors.length, lab, eng, adj, anchors, method, R, self: st.self, col: rxGroupCols((() => { const g = anchors.map(() => new Set()); adj.forEach((l, a) => l.forEach(b => { if (lab[a] !== lab[b]) g[lab[a]].add(lab[b]); })); return g.map(x => [...x]); })(), R), names: R.map(r => ag.units[r.top][1]) });
    RX.show = RX.nest.length; RX.busy = ''; RX.nestNote = ''; rxRefresh(false);
  }
  // group of a base unit at nesting level j (0 = the regions themselves)
  function rxGroupOf(u, j) { const r = RX.res; if (!r || !r.an.length) return -1; let g = r.lab[u]; for (let i = 0; i < j && g >= 0; i++) g = RX.nest[i].lab[g]; return g; }
  function rxCSV() {
    const r = RX.res, e = rxE(); if (!r || !r.an.length) return;
    rxSave(); RX.TC = null; const TRS = RX.TN.map((tn, k) => RX.T[k].anchors.length ? rxTierRes(k) : null), tcols = RX.TN.flatMap((tn, k) => TRS[k] ? [tn.toLowerCase().replace(/[^a-z]+/g, '_') + '_region'] : []);
    const tv = u => TRS.flatMap(TR => TR ? [TR.lab[u] >= 0 ? rxName(e, rxTierR(TR)[TR.lab[u]].top) : ''] : []);
    const rows = [['county_fips', 'county', 'unit', 'unit_name', 'region', 'region_name', 'anchor'].concat(tcols)];
    Object.keys(D.xw).sort().forEach(f => { const u = e.cu.get(f); if (u == null) return; const g = r.lab[u]; rows.push([f, nameOf('county', f), e.units[u][0], e.units[u][1], g + 1, rxName(e, r.R[g].top), rxName(e, r.an[g])].concat(tv(u))); });
    if (RX.LA) RX.LA.geo.features.forEach(ft => { const u = e.cu.get(ft.id); if (u == null) return; const g = r.lab[u]; rows.push(['06037', ft.properties.name + ' (part of Los Angeles County)', e.units[u][0], e.units[u][1], g + 1, rxName(e, r.R[g].top), rxName(e, r.an[g])].concat(tv(u))); });
    const csv = rows.map(x => x.map(v => /[",]/.test(String(v)) ? '"' + String(v).replace(/"/g, '""') + '"' : v).join(',')).join('\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = `regions-${RX.unit}-${RX.TN[RX.t].toLowerCase().replace(/[^a-z]+/g, '-')}-${r.an.length}.csv`; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }
  const rxHash = () => { rxSave(); const any = RX.T.some(T => T.anchors.length); return 'regions' + (any || RX.unit !== 'cbsa' || RX.split || RX.t !== 2 ? `-a-${RX.unit}-${RX.T.map(T => T.anchors.join('.')).join('_')}-t${RX.t}${RX.split ? '-s' : '-w'}-r${RX.rel.map(x => x === 'up' ? 'u' : 'd').join('')}-n${RX.TN.map(x => encodeURIComponent(x).replace(/-/g, '%2D').replace(/~/g, '%7E')).join('~')}${RX.T.some(T => Object.keys(T.pins).length) ? '-p' + RX.T.map(T => Object.entries(T.pins).map(([u, a]) => u + ':' + a).join('.')).join('_') : ''}` : ''); };
  function rxFromHash(h) { const p = (h || '').split('-'); if (p[1] === 'a' && RXU[p[2]]) { RX.unit = p[2]; const ts = (p[3] || '').split('_'), nmP = p.slice(4).find(x => /^n./.test(x)), names = nmP ? nmP.slice(1).split('~').map(x => { try { return decodeURIComponent(x); } catch (er) { return x; } }) : null, nt = Math.max(ts.length > 1 ? ts.length : 4, names ? names.length : 0);
      RX.T = Array.from({ length: nt }, (_, k) => ({ anchors: ts.length > 1 ? (ts[k] || '').split('.').filter(Boolean) : k === 2 ? ts[0].split('.').filter(Boolean) : [], pins: {}, col: {}, par: {}, fixed: null }));
      RX.TN = Array.from({ length: nt }, (_, k) => (names && names[k]) || ['Sub-national', 'State', 'Metropolitan', 'District'][k] || 'Tier ' + (k + 1)); const rlP = p.slice(4).find(x => /^r[du]+$/.test(x)), allUp = p.slice(4).includes('u'); RX.rel = Array.from({ length: nt }, (_, k) => rlP ? (rlP[k + 1] === 'u' ? 'up' : 'down') : allUp ? 'up' : 'down'); const tt = p.slice(4).find(x => /^t\d+$/.test(x)); RX.split = !p.slice(4).includes('w'); /* links: -w whole, -s split; older links without either were split (the old default) */
      const pnP = p.slice(4).find(x => /^p.*:/.test(x)); if (pnP) pnP.slice(1).split('_').forEach((tp, k) => { if (RX.T[k]) tp.split('.').filter(Boolean).forEach(x => { const [u, a] = x.split(':'); if (u && a) RX.T[k].pins[u] = a; }); });   // moved units (2026-12-05)
      rxLoad(Math.min(nt - 1, tt ? +tt.slice(1) : 2)); RX.col = {}; RX.par = {}; } }
  function rxLegend() {
    const r = RX.res, n = r ? r.an.length : 0;
    if (RX.color !== 'reg') { const sc = rxScale(), st = d3.range(0, 1.0001, 0.1); const g = RX.color === 'reach' ? st.map(t => sc.fn(1e4 * Math.pow(3000, t))) : RX.color === 'hub' ? st.map(t => sc.fn(Math.exp(Math.log(0.5) + t * Math.log(4)))) : st.map(t => sc.fn((RX.color === 'self' ? 0.4 : 0.3) + t * (RX.color === 'self' ? 0.6 : 0.7)));
      return `<div class="lt">${RXI[RX.color]} <span class="small">(${RXU[RX.unit]})</span></div><div style="height:10px;border-radius:2px;background:linear-gradient(90deg,${g.join(',')})"></div><div class="small" style="display:flex;justify-content:space-between">${sc.labs.map(l => `<span>${esc(l)}</span>`).join('')}</div><div class="small">${esc(RXD[RX.color])}</div>`; }
    if (RX.show > 0 && RX.nest[RX.show - 1]) return `<div class="lt">Level ${RX.show + 1} <span class="small">(${RX.nest[RX.show - 1].k} groups of ${n} regions)</span></div><div class="small">Thick lines: groups; thin lines: the regions inside them.</div>`;
    return `<div class="lt">${esc(RX.TN[RX.t])} regions <span class="small">(${n} · ${RXU[RX.unit]})</span></div>${RX.ptier >= 0 ? `<div class="small">Thick lines: ${esc(RX.TN[RX.ptier])} regions.</div>` : ''}<div class="small">${n ? 'Colours only separate neighbouring regions; dots mark anchors.' : 'Add anchors in the panel, or click the map, to start.'}</div>`;
  }
  function rxPanel() {
    const e = rxE(), r = RX.res, n = r ? r.an.length : 0;
    if (!e) return `<p class="note">${esc(RX.busy || 'Loading the regions network…')}</p>`;
    const opt = (v, cur, t) => `<option value="${v}"${v === cur ? ' selected' : ''}>${esc(t)}</option>`;
    const seg = (k, items, cur) => `<div class="seg" role="group">${items.map(([v, t]) => `<button type="button" data-rx${k}="${v}" aria-pressed="${v === cur}">${esc(t)}</button>`).join('')}</div>`;
    const busy = RX.busy ? `<p class="note"><b>${esc(RX.busy)}</b>${RX.busy.startsWith('Building') ? ' <button type="button" class="lnk" data-rxact="stop">Stop</button>' : ''}</p>` : '';
    const units = `<h3>Units</h3>${seg('unit', [['cbsa', 'CBSAs'], ['div', 'Divisions'], ['county', 'Counties']], RX.unit)}<p class="small">${RX.unit === 'cbsa' ? 'Metro and micro areas, plus each county outside them.' : RX.unit === 'div' ? 'As CBSAs, but the 13 metros the Census divides count as their 37 metropolitan divisions.' : 'Every county in the lower 48 states.'} ${f0(e.n)} units.</p><label class="tog"><input type="checkbox" id="rxsplit"${RX.split ? ' checked' : ''}> Split Los Angeles County into four pieces</label>`;
    const colm = `<h3>Color by</h3><div class="lchips" role="group" aria-label="Color by">${Object.entries(RXI).map(([k, t]) => `<button type="button" data-rxcol="${k}" aria-pressed="${RX.color === k}"${k === 'int' && !n ? ' disabled' : ''}>${esc(t)}</button>`).join('')}</div>`;
    const clickm = `<h3>Clicking the map</h3>${seg('click', [['select', 'Selects a region'], ['move', 'Moves a unit'], ['add', 'Adds an anchor'], ['pin', 'Pins to selected']], RX.click)}${RX.click === 'move' ? '<p class="small">Click a unit, then choose one of the regions it borders.</p>' : ''}`;
    const addBox = `<div class="cmpbar"><input id="rxq" list="rxqlist" placeholder="Add an anchor by name" autocomplete="off" aria-label="Add an anchor by name" style="flex:1"><datalist id="rxqlist">${e.units.filter(u => u[2] >= (RX.unit === 'county' ? 20000 : 0)).map(u => `<option value="${esc(u[1])}">`).join('')}</datalist></div>`;
    const grow = `<h3>Build automatically</h3><div class="cmpbar">Grow to <input type="number" id="rxgrow" min="1" max="600" value="${RX.grow}" style="width:4.5em" aria-label="Number of regions"> regions by <select id="rxgm" aria-label="Method">${opt('best', RX.gm, 'adding the best next anchor')}${opt('largest', RX.gm, 'splitting the largest region')}${opt('weak', RX.gm, 'splitting the loosest region')}</select> <button type="button" class="pvbtn" data-rxact="grow">Go</button></div>
      <div class="cmpbar">Flow communities: about <input type="number" id="rxcn" min="1" max="600" value="${RX.cN}" style="width:4.5em" aria-label="Number of communities"> regions of <select id="rxcmin" aria-label="Smallest community">${[25000, 50000, 100000, 250000, 500000].map(v => opt(String(v), String(RX.cMin), f0(v) + '+')).join('')}</select> <button type="button" class="pvbtn" data-rxact="comm">Go</button></div>
      <p class="small">Best next anchor: the unit that most cuts residents × flow distance. Splits divide one region into the best pair of anchors inside it (the old anchor may move). Loosest = highest residents × flow distance to its anchor. Flow communities: Louvain modularity on the same weighted network, the resolution found for the number asked; smaller communities join the nearest region by flow distance; regions can be split in pieces.</p>`;
    const fxn = RX.fixed && r && r.an.length ? `<p class="note">${RX.fixed.kind === 'group' ? `Showing the ${esc(RX.fixed.from)} regions grouped.` : RX.fixed.kind === 'comm' ? `Showing flow communities (Louvain, resolution ${f2(RX.fixed.gamma)}).` : `Showing a benchmark: ${esc(RX.B[RX.fixed.key].label)}.`} Any edit switches to anchors, with each region's largest place as its anchor.</p>` : '';
    const kp = r && r.kept ? `<p class="note">${n} regions. Inside regions stays ${Object.entries(r.kept).filter(([k, v]) => v != null && (RX.w[k] > 0 || ['comm', 'mig', 'pat'].includes(k))).map(([k, v]) => `${pc(v)} of ${RXF[k].toLowerCase()}`).join(', ')} between units.</p>` : '';
    const sel = RX.sel != null && r && r.R[RX.sel] ? (() => {
      const g = r.R[RX.sel], mem = []; for (let u = 0; u < e.n; u++) if (r.lab[u] === RX.sel) mem.push(u); mem.sort((a, b) => e.pop[b] - e.pop[a]);
      const X = rxIdx(), ins = X && X.rs ? X.rs.self[RX.sel] : null, prt = X && X.rs ? X.rs.partners[RX.sel].slice(0, 3) : [];
      let hubU = g.top; for (const u of mem) if (X && X.reach[u] > X.reach[hubU]) hubU = u;
      return `<div class="card"><h3><i class="dot" style="background:${rxCol(RX.sel)}"></i>${esc(rxName(e, g.top))} <button type="button" class="lnk" data-rxact="unsel">Show all</button></h3>
        <p class="small">Anchor ${esc(rxName(e, g.anchor))} · ${big(g.pop)} residents · ${f0(g.n)} units${ins != null ? ` · ${pc(ins)} of resident workers work inside it` : ''}</p>${prt.length ? `<p class="small">Most tied to: ${prt.map(([b]) => `<button type="button" class="lnk" data-rxsel="${b}">${esc(rxName(e, r.R[b].top))}</button>`).join(', ')}. Widest reach inside: ${esc(rxName(e, hubU))}.</p>` : ''}
        <div class="cmpbar">Split it by <select id="rxsm" aria-label="Split method">${opt('pair', RX.sm, 'best pair of anchors')}${opt('best', RX.sm, 'best new anchor inside')}${opt('weak', RX.sm, 'weakest link')}</select> <button type="button" class="pvbtn" data-rxact="split">Split</button></div>
        <div class="cmpbar"><button type="button" class="lnk" data-rxact="merge">Merge it into its neighbours</button> · <button type="button" class="lnk" data-rxact="recentre">Make ${esc(rxName(e, g.top))} its anchor</button></div>
        <table class="l"><tbody>${mem.slice(0, 12).map(u => `<tr${RX.su === u ? ' class="on"' : ''}><td>${esc(rxName(e, u))}${RX.pins[e.units[u][0]] ? ' <span class="small">(pinned <button type="button" class="lnk" data-rxunpin="${esc(e.units[u][0])}">unpin</button>)</span>' : ''}</td><td class="n">${big(e.pop[u])}</td><td>${r.an.includes(u) ? '<span class="small">anchor</span>' : `<button type="button" class="lnk" data-rxsu="${u}" title="Move it to a neighbouring region">move</button>`}</td></tr>`).join('')}</tbody></table>${mem.length > 12 ? `<p class="small">Largest 12 of ${f0(mem.length)} units.</p>` : ''}</div>`;
    })() : '';
    const IX = n ? rxIdx() : null;
    const list = n ? `<h3>Regions by population</h3><table class="l"><thead><tr><td class="s">Region</td><td class="n s">Residents</td><td class="n s">Units</td><td class="n s" title="Resident workers who work inside the region">Self-contained</td><td></td></tr></thead><tbody>${r.R.map((g, i) => [g, i]).sort((a, b) => b[0].pop - a[0].pop).map(([g, i]) => {
      const ins = IX && IX.rs ? IX.rs.self[i] : null;
      return `<tr${RX.sel === i ? ' class="on"' : ''}><td><button type="button" class="lnk" data-rxsel="${i}"><i class="dot" style="background:${rxCol(i)}"></i>${esc(rxName(e, g.top))}</button>${g.anchor !== g.top ? `<div class="small">anchor ${esc(rxName(e, g.anchor))}</div>` : ''}</td><td class="n">${big(g.pop)}</td><td class="n">${f0(g.n)}</td><td class="n">${ins != null ? pc(ins) : ''}</td><td><button type="button" class="lnk" data-rxrm="${i}" aria-label="Remove this anchor" title="Remove this anchor">✕</button></td></tr>`; }).join('')}</tbody></table>` : '';
    const opts = n ? `<h3>Next anchors</h3>${RX.opts ? `<table class="l"><thead><tr><td class="s">Unit</td><td class="n s">Cost cut</td><td class="s">Takes from</td><td></td></tr></thead><tbody>${RX.opts.slice(0, 10).map(o => `<tr><td>${esc(rxName(e, o.unit))}</td><td class="n">${pc1(o.cut)}</td><td class="small">${esc(rxName(e, r.R[o.from] ? r.R[o.from].top : o.unit))} · ${big(o.gain)}</td><td><button type="button" class="pvbtn" data-rxadd="${esc(e.units[o.unit][0])}">Add</button></td></tr>`).join('')}</tbody></table>
      <p class="small">Units of ${f0(RX.minPop)}+ residents ranked by how much they would cut residents × flow distance to their anchor. <select id="rxmin" aria-label="Smallest unit">${[10000, 25000, 50000, 100000, 250000].map(v => opt(String(v), String(RX.minPop), f0(v) + '+')).join('')}</select></p>` : '<p class="note">Ranking the next anchors…</p>'}` : '';
    const sl = (id, lab, v, mn, mx, st, fmt) => `<label class="rxsl"><span>${esc(lab)}</span><input type="range" id="${id}" min="${mn}" max="${mx}" step="${st}" value="${v}" aria-label="${esc(lab)}"><b>${fmt(v)}</b></label>`;
    const flows = `<details${RX.open ? ' open' : ''} id="rxflows"><summary><b>Flows and distance</b></summary>
      <p class="small">Each flow is scored as flows in both directions ÷ √(the two units' totals), scaled to sum to 1, then weighted and damped by distance: × e<sup>−km/λ</sup>; links beyond the cut-off are dropped.</p>
      ${e.flows.map(k => sl('rxw-' + k, RXF[k], RX.w[k] || 0, 0, 3, 0.25, v => (+v).toFixed(2))).join('')}
      ${sl('rxlam', 'Distance damping λ (km)', RX.lambda, 50, 600, 25, v => f0(v))}${sl('rxmaxd', 'Cut-off (km)', RX.maxd, 150, 600, 50, v => f0(v))}
      <label class="tog"><input type="checkbox" id="rxstrand"${RX.strand ? ' checked' : ''}> Move stranded pieces to the region they border</label></details>`;
    const tiers = (() => { const p = rxParentOf(RX.t), c = rxChildOf(RX.t);
      return `<h3>Tiers</h3><div class="lchips" role="group" aria-label="Tier">${RX.TN.map((tn, k) => `<button type="button" data-rxtier="${k}" aria-pressed="${k === RX.t}">${esc(tn)} <span class="small">${(k === RX.t ? RX.anchors : RX.T[k].anchors).length || '–'}</span></button>`).join('')}</div>
        <div class="cmpbar"><label class="small">Name <input id="rxtname" value="${esc(RX.TN[RX.t])}" maxlength="40" style="width:12em" aria-label="Tier name"></label> <button type="button" class="lnk" data-rxtadd="above">Add tier above</button> · <button type="button" class="lnk" data-rxtadd="below">Add tier below</button>${RX.T.length > 1 ? ' · <button type="button" class="lnk" data-rxact="trm">Remove this tier</button>' : ''}</div>
        ${RX.t < RX.T.length - 1 ? `<div class="cmpbar small">With the ${esc(RX.TN[c >= 0 ? c : RX.t + 1])} tier below: <div class="seg" role="group" aria-label="Nesting with the tier below">${[['down', 'Top-down'], ['up', 'Bottom-up']].map(([v, t]) => `<button type="button" data-rxdir="${v}" aria-pressed="${RX.rel[RX.t] === v}">${t}</button>`).join('')}</div></div>` : ''}
        <p class="small">Editing the <b>${esc(RX.TN[RX.t])}</b> tier.${p >= 0 ? (RX.rel[p] === 'up' ? ` The ${esc(RX.TN[p])} tier above is built from whole regions of this one (thick lines).` : ` Its regions fit inside the ${esc(RX.TN[p])} regions above (thick lines).`) : ''}${c >= 0 ? (RX.rel[RX.t] === 'up' ? ` Its regions are built from whole ${esc(RX.TN[c])} regions, so none is split.` : ` The ${esc(RX.TN[c])} regions below fit inside it, which can split them.`) : ''}</p>
        ${rxStatsTable()}
        ${p >= 0 ? `<div class="cmpbar"><button type="button" class="lnk" data-rxact="fillup">One region per ${esc(RX.TN[p])} region</button></div>` : ''}
        ${c >= 0 ? `<div class="cmpbar">Group the ${esc(RX.TN[c])} regions into about <input type="number" id="rxnm" min="1" value="${RX.nM}" style="width:4em" aria-label="Number of regions"> by <select id="rxnmeth" aria-label="Grouping method">${opt('comm', RX.nm, 'flow communities')}${opt('best', RX.nm, 'best next anchor')}</select> <button type="button" class="pvbtn" data-rxact="fillgroup">Go</button></div>` : ''}`; })();
    const nestH = n > 1 ? (() => {
      const B = rxNestBase(), lv = RX.nest.length, segs = [['0', 'Regions']].concat(RX.nest.map((L, i) => [String(i + 1), `Level ${i + 2} (${L.k})`]));
      const L = RX.show > 0 ? RX.nest[RX.show - 1] : null;
      const tab = L ? `<table class="l"><thead><tr><td class="s">Group</td><td class="n s">Residents</td><td class="n s">${RX.show === 1 ? 'Regions' : 'Groups'}</td><td class="n s">Self-contained</td></tr></thead><tbody>${L.R.map((g, i) => [g, i]).sort((a, b) => b[0].pop - a[0].pop).map(([g, i]) => { const prevNames = RX.show === 1 ? r.R.map(x => rxName(e, x.top)) : RX.nest[RX.show - 2].names, mem = []; L.lab.forEach((x, j) => { if (x === i) mem.push(j); }); const prevPop = RX.show === 1 ? r.R.map(x => x.pop) : RX.nest[RX.show - 2].R.map(x => x.pop); mem.sort((a, b) => prevPop[b] - prevPop[a]);
        return `<tr><td><i class="dot" style="background:${MEGC[dark() ? 'dark' : 'light'][L.col[i] || 0]}"></i>${esc(L.names[i])}<div class="small">${mem.slice(0, 5).map(j => esc(prevNames[j])).join(' · ')}${mem.length > 5 ? ` +${mem.length - 5}` : ''}</div></td><td class="n">${big(g.pop)}</td><td class="n">${mem.length}</td><td class="n">${L.self[i] != null ? pc(L.self[i]) : ''}</td></tr>`; }).join('')}</tbody></table>` : '';
      return `<h3>Higher levels</h3>${RX.nestNote ? `<p class="note">${esc(RX.nestNote)}</p>` : ''}${lv ? `<div class="lchips" role="group" aria-label="Level shown">${segs.map(([v, t]) => `<button type="button" data-rxshow="${v}" aria-pressed="${String(RX.show) === v}">${esc(t)}</button>`).join('')}</div>` : ''}
        ${B && B.k > 1 ? `<div class="cmpbar">Group the ${f0(B.k)} ${lv ? `level-${lv + 1} groups` : 'regions'} into about <input type="number" id="rxnm" min="1" max="${B.k}" value="${Math.min(RX.nM, B.k - 1)}" style="width:4em" aria-label="Number of groups"> by <select id="rxnmeth" aria-label="Grouping method">${opt('comm', RX.nm, 'flow communities')}${opt('best', RX.nm, 'best next anchor')}</select> <button type="button" class="pvbtn" data-rxact="nest">Go</button>${lv ? ` <button type="button" class="lnk" data-rxact="unnest">Remove level ${lv + 1}</button>` : ''}</div>` : ''}
        ${tab}<p class="small">Each level groups whole regions of the level below, on a network of those regions: flows between them summed, totals rolled up, distance damping 3× wider (λ = ${f0(RX.lambda * 3)} km). Regions sharing a border can be grouped across water only through flows. Editing the regions clears the higher levels.</p>`; })() : '';
    const cent = (() => { const X = rxIdx(); if (!X) return '';
      const big2 = [...Array(e.n).keys()].sort((a, b) => X.reach[b] - X.reach[a]).slice(0, 10);
      return `<h3>Centrality</h3><table class="l"><thead><tr><td class="s">Place</td><td class="n s">Reach</td><td class="n s">Hub pull</td><td class="s">Looks to</td></tr></thead><tbody>${big2.map(u => `<tr><td>${esc(rxName(e, u))}</td><td class="n">${big(X.reach[u])}</td><td class="n">${isFinite(X.pull[u].hub) ? f2(X.pull[u].hub) + '×' : ''}</td><td class="small">${X.par[u] >= 0 ? esc(rxName(e, X.par[u])) : '–'}</td></tr>`).join('')}</tbody></table>
      <p class="small">Reach: residents of places that look to it first, directly or through others (each place looks to the larger place it is most strongly linked to on the weighted network). Hub pull: jobs ÷ resident workers and Medicare inpatient stays treated ÷ stays by residents, geometric mean. Integration (map): share of each place’s link weight inside its region. Self-containment: resident workers working in the same place or region (commuting links within 600 km, about 96% of commuting between units).</p>`; })();
    const bench = RX.B ? (() => { const C = n ? rxCompare() : null;
      return `<h3>Benchmarks</h3><table class="l"><thead><tr><td class="s">Set</td><td class="n s">Regions</td>${C ? '<td class="n s">ARI</td><td class="n s">Fit</td>' : ''}<td></td></tr></thead><tbody>${Object.entries(RX.B).map(([k, B]) => { const c = C && C[k];
        return `<tr><td>${esc(B.label)}</td><td class="n">${f0(new Set(Object.values(B.county)).size)}</td>${C ? `<td class="n">${c && c.ari != null ? f2(c.ari) : ''}</td><td class="n" title="Residents in the best-matching region: your regions → benchmark, benchmark → your regions">${c ? pc(c.mA) + ' · ' + pc(c.mB) : ''}</td>` : ''}<td class="small"><button type="button" class="lnk" data-rxbo="${k}">${RX.bover === k ? 'Hide outline' : 'Outline'}</button> · <button type="button" class="lnk" data-rxbs="${k}">Start from it</button></td></tr>`; }).join('')}</tbody></table>
      <p class="small">${C ? 'ARI: adjusted Rand index over counties (1 = same grouping, 0 = no better than chance). Fit: share of residents in the best-matching region, your regions → benchmark · benchmark → your regions. ' : ''}Commuting zones: USDA ERS 2020. Combined areas: OMB 2023 CSAs, and CBSAs in no CSA (counties outside any CBSA not compared). Start from it loads the set as regions on the current units; a CBSA takes the region holding most of its residents.</p>`; })() : '';
    const anchorsTxt = n ? `<p class="small">Anchors in the order added: ${RX.anchors.map(c => esc(rxName(e, e.idx.get(c)))).join(', ')}.</p>` : '';
    return `<h2>Regions</h2><p class="full">Build regions from how places are tied together: where people commute, move house and go to hospital, and optionally where banks, contractors, inventors and air travellers link them. Set anchors and every unit joins the anchor it is most strongly linked to on the flow network.</p>
      ${busy}${units}${tiers}${colm}<h3>Anchors</h3>${addBox}<div class="cmpbar"><button type="button" class="lnk" data-rxact="undo"${RX.hist.length ? '' : ' disabled'}>Undo</button> · <button type="button" class="lnk" data-rxact="clear"${n ? '' : ' disabled'}>Clear this tier</button>${n ? ` · <button type="button" class="lnk" data-rxact="csv">Download CSV</button> · <button type="button" class="lnk" data-rxact="link">Copy link</button>` : ''}</div>
      ${clickm}${fxn}${kp}${rxUnitCard()}${sel}${grow}${list}${opts}${cent}${bench}${flows}${anchorsTxt}
      <h3>Method</h3><p class="note">Flow distance = −ln of the strongest chain of step shares from the anchor (each step: the share of a unit's links that go to the next unit). Units with no flow path join the nearest anchor on the map. Commuting: LODES8 2024, every county pair; migration: IRS 2022–23; patient travel: Medicare fee-for-service inpatient stays 2025; deposits: FDIC 2025; contracts: USAspending FY2025; patents: PatentsView 2021–25; air trips: DB1B 2024–25. Each unit keeps its 12 strongest links per flow (20 for counties) within 600 km, so long-range flows only shape links within that range: 53–77% of deposit, patent and co-authorship volume lies beyond it, and most air trips. Each flow’s link strengths are scaled to an average of 1 over its own links, so a flow with few links (contracts, air) does not weigh more per link than commuting (since review B, 2026-12-05). Lower 48 states and DC.</p>`;
  }
  function rxWire(host) {
    const on = (sel, ev, fn) => host.querySelectorAll(sel).forEach(b => b.addEventListener(ev, fn));
    on('[data-rxunit]', 'click', ev => rxSetUnit(ev.currentTarget.dataset.rxunit));
    on('[data-rxtadd]', 'click', ev => rxTierAdd(ev.currentTarget.dataset.rxtadd));
    on('[data-rxdir]', 'click', ev => { const d = ev.currentTarget.dataset.rxdir; if (d === RX.rel[RX.t]) return; rxSave(); RX.rel[RX.t] = d; rxRefresh(true); });
    { const tn = host.querySelector('#rxtname'); if (tn) tn.onchange = () => { RX.TN[RX.t] = tn.value.trim() || RX.TN[RX.t]; render(); panel(); window.Atlas.setHash(hashOf()); }; }
    on('[data-rxtier]', 'click', ev => { const t = +ev.currentTarget.dataset.rxtier; if (t === RX.t) return; rxSave(); rxLoad(t); RX.color = 'reg'; rxRefresh(true); });
    on('[data-rxshow]', 'click', ev => { RX.show = +ev.currentTarget.dataset.rxshow; RX.color = 'reg'; rxRefresh(false); });
    on('[data-rxcol]', 'click', ev => { RX.color = ev.currentTarget.dataset.rxcol; RX._sc = null; render(); panel(); });
    on('[data-rxclick]', 'click', ev => { RX.click = ev.currentTarget.dataset.rxclick; panel(); });
    on('[data-rxsel]', 'click', ev => { const i = +ev.currentTarget.dataset.rxsel; RX.sel = RX.sel === i ? null : i; rxRefresh(false); if (RX.sel != null) rxZoom(RX.sel); });
    on('[data-rxrm]', 'click', ev => rxRemove(+ev.currentTarget.dataset.rxrm));
    on('[data-rxadd]', 'click', ev => rxAdd(ev.currentTarget.dataset.rxadd));
    on('[data-rxbo]', 'click', ev => { const k = ev.currentTarget.dataset.rxbo; RX.bover = RX.bover === k ? null : k; drawSel(); panel(); });
    on('[data-rxbs]', 'click', ev => rxBenchStart(ev.currentTarget.dataset.rxbs));
    on('[data-rxsu]', 'click', ev => { const u = +ev.currentTarget.dataset.rxsu; RX.su = RX.su === u ? null : u; rxRefresh(false); });
    on('[data-rxmove]', 'click', ev => { if (RX.su != null) rxMove(RX.su, +ev.currentTarget.dataset.rxmove); });
    on('[data-rxunpin]', 'click', ev => { rxPush(); delete RX.pins[ev.currentTarget.dataset.rxunpin]; rxRefresh(true); });
    on('[data-rxact]', 'click', async ev => {
      const a = ev.currentTarget.dataset.rxact;
      if (a === 'undo') rxUndo();
      else if (a === 'clear') { rxPush(); RX.fixed = null; RX.anchors = []; RX.pins = {}; RX.col = {}; RX.par = {}; RX.sel = null; RX.su = null; RX.opts = null; rxRefresh(true); }
      else if (a === 'stop') RX.busy = 'stop';
      else if (a === 'grow') { RX.grow = +$('#rxgrow').value || RX.grow; RX.gm = $('#rxgm').value; await rxGrow(RX.grow, RX.gm); }
      else if (a === 'split') { RX.sm = $('#rxsm').value; await rxSplit(RX.sel, RX.sm); }
      else if (a === 'merge') rxRemove(RX.sel);
      else if (a === 'unsel') { RX.sel = null; rxRefresh(false); }
      else if (a === 'unsu') { RX.su = null; rxRefresh(false); }
      else if (a === 'recentre') { const g = RX.res.R[RX.sel], e = rxE(), old = RX.anchors[RX.sel], nw = e.units[g.top][0]; if (nw !== old && !RX.anchors.includes(nw)) { rxPush(); RX.anchors[RX.sel] = nw; RX.col[nw] = RX.col[old]; rxRefresh(true); } }
      else if (a === 'fillgroup') { RX.nM = +$('#rxnm').value || RX.nM; RX.nm = $('#rxnmeth').value; await rxFillFromBelow(RX.nM, RX.nm); }
      else if (a === 'fillup') rxFillFromAbove();
      else if (a === 'trm') rxTierRemove();
      else if (a === 'nest') { RX.nM = +$('#rxnm').value || RX.nM; RX.nm = $('#rxnmeth').value; await rxNestAdd(RX.nM, RX.nm); }
      else if (a === 'unnest') { RX.nest.pop(); RX.show = Math.min(RX.show, RX.nest.length); rxRefresh(false); }
      else if (a === 'comm') { RX.cN = +$('#rxcn').value || RX.cN; RX.cMin = +$('#rxcmin').value; await rxComm(RX.cN); }
      else if (a === 'csv') rxCSV();
      else if (a === 'link') { try { await navigator.clipboard.writeText(location.href); ev.currentTarget.textContent = 'Link copied'; } catch (er) { ev.currentTarget.textContent = 'Copy the address bar'; } }
    });
    const q = host.querySelector('#rxq');
    if (q) q.onchange = () => { const e = rxE(), v = q.value.trim().toLowerCase(), i = e.units.findIndex(u => u[1].toLowerCase() === v); if (i >= 0) rxAdd(e.units[i][0]); else q.value = ''; };
    const mn = host.querySelector('#rxmin'); if (mn) mn.onchange = () => { RX.minPop = +mn.value; RX.opts = null; panel(); rxOptionsSoon(); };
    const sp = host.querySelector('#rxsplit'); if (sp) sp.onchange = () => rxSetSplit(sp.checked);
    const det = host.querySelector('#rxflows'); if (det) det.ontoggle = () => { RX.open = det.open; };
    let rt = null;
    const recfg = () => { clearTimeout(rt); rt = setTimeout(() => { Object.values(RX.eng).forEach(e => e.configure(rxCfg())); if (RX.fixed && RX.fixed.kind === 'comm') { RX.fixed = null; rxComm(RX.cN, true); return; } rxRefresh(true); }, 250); };
    host.querySelectorAll('input[type=range][id^=rxw-]').forEach(inp => inp.oninput = () => { RX.w[inp.id.slice(4)] = +inp.value; inp.nextElementSibling.textContent = (+inp.value).toFixed(2); if (Object.values(RX.w).some(v => v > 0)) recfg(); });
    const lam = host.querySelector('#rxlam'); if (lam) lam.oninput = () => { RX.lambda = +lam.value; lam.nextElementSibling.textContent = f0(lam.value); recfg(); };
    const md = host.querySelector('#rxmaxd'); if (md) md.oninput = () => { RX.maxd = +md.value; md.nextElementSibling.textContent = f0(md.value); recfg(); };
    const st = host.querySelector('#rxstrand'); if (st) st.onchange = () => { RX.strand = st.checked; rxRefresh(true); };
  }
  function rxZoom(i) {
    if (!W || !RX.res) return; const fs = D.feat.filter(f => rxRegOfF(f.id) === i).concat(RX.LA ? RX.LA.geo.features.filter(f => rxRegOfF(f.id) === i) : []); if (!fs.length) return;
    const [[x0, y0], [x1, y1]] = path.bounds({ type: 'FeatureCollection', features: fs });
    const s = Math.max(1, Math.min(10, 0.45 / Math.max((x1 - x0) / W, (y1 - y0) / H)));
    svg.transition().duration(500).call(zoom.transform, d3.zoomIdentity.translate(W / 2 - s * (x0 + x1) / 2, H / 2 - s * (y0 + y1) / 2).scale(s));
  }
  // atlas levels: where the values come from
  function atlNote() {
    const lv = S.lv, k = S.sel, G = window.AtlasGeo, ids = k ? (G.members(lv).get(k) || []) : [], np = ids.filter(u => G.isKeyed(u)).length;
    const some = np === ids.length ? (ids.length === 1 ? 'This county piece takes' : `All ${ids.length} of its atlas units are county pieces, which take`) : `${np} of its ${ids.length} atlas units are county pieces, which take`;
    const what = !k ? 'Atlas geography: the 113 metro areas of 500k+ (111 outside Puerto Rico, which the pillars do not cover), their 118 sub-metros and 633 districts (630 outside Puerto Rico), and 3,506 atlas units outside Puerto Rico (2,979 counties whole; 165 counties as 527 pieces). Since geography release 3.0, a county a district line cuts is cut into its district parts, so every unit lies in one district; pillar values of the re-cut units and of the sub-districts are moved from the pillars\u2019 own placement by jobs or residents (modelled; 2.2 to 3.0, then from each release to the next, most recently 3.3.1 to 3.4).'
      : np ? `${some} the county\u2019s figures shared by allocation keys (jobs or wages by sector at the workplace, residents, adults with degrees, land): estimated.`
      : 'Made of whole counties: its figures are the counties\u2019 own.';
    const nat = G.native && G.native[S.pid];
    if (nat) {     // rebuilt on atlas units: allocated field by field, no longer interim
      const w2 = !k ? 'Atlas geography: the 113 metro areas of 500k+ (111 outside Puerto Rico, which the pillars do not cover), their 118 sub-metros and 633 districts (630 outside Puerto Rico), and 3,506 atlas units outside Puerto Rico.' : np ? `${np === ids.length && ids.length === 1 ? 'This is a county piece, which takes its' : `${np} of its ${ids.length} atlas units are county pieces, which take their`} own values from the pillar\u2019s sources, as below; a source published only for the whole county is shared by a key (estimated).` : 'Made of whole counties: its figures are the counties\u2019 own.';
      const how = { base: 'pieces take QCEW jobs and wages allocated sector by sector and BEA GDP and income by industry and component, each for its own year, population from the sub-county estimates and ages from ACS tracts',
        fiscal: 'pieces and subareas take their local governments\u2019 finances by where those governments\u2019 residents live (cities, towns and matched school districts by their 2020 blocks; county governments and special districts by residents)',
        mobility: 'pieces and subareas sum their tracts\u2019 ACS commuting and vehicle counts, land area and settlement types; jobs and transit trips as in Infrastructure',
        people: 'pieces take ACS counts summed from tracts, population from the sub-county estimates, and births, deaths and migration estimated so each piece\u2019s accounts close; settlement types from their tracts and USDA types their county\u2019s',
        housing: 'pieces take ACS counts summed from tracts, population from the sub-county estimates, births, deaths and migration estimated so each piece\u2019s accounts close, permits by homes built since 2020, house prices from FHFA\u2019s ZIP-level index, and medians from summed brackets',
        climate: 'pieces take hazard losses and scores from FEMA\u2019s tract-level National Risk Index, climate normals and warming from NOAA\u2019s 5 km grid at the tracts\u2019 population centres, and emissions and generation from EPA and EIA facilities placed by their coordinates; PM2.5, flood claims (NFIP) and housing units summed from tracts, the floodplain share and flood policies shared by flood losses and homes (estimated), and the AQI and disaster declarations the county\u2019s',
        politics: 'pieces and subareas sum their census tracts, which take precinct votes by overlap and citizens of voting age',
        religion: 'religion figures are their county\u2019s, shared to census tracts by population',
        global: 'pieces and subareas take airports at their FAA coordinates and colleges at their IPEDS campus coordinates',
        environment: 'pieces take PM2.5 from the CDC/EPA tract model weighted by residents, air quality from their county\u2019s monitors, emissions, generation, toxic releases and Superfund sites from facilities and sites placed by their coordinates, land cover, canopy and protected land from their tracts, and drinking-water violations from their county shared by population',
        finance: 'pieces take finance jobs allocated as for Base, deposits from FDIC branches at their coordinates and credit union offices by ZIP, investment adviser assets by main-office ZIP, and bank holding companies at their headquarters city, shared by the city\u2019s finance jobs',
        tourism: 'pieces take lodging, visitor-serving, outdoor and creative jobs allocated as for Base, second homes summed from ACS tracts, national parks by their boundaries, resorts, theme parks and major-league venues at their coordinates, and museums by ZIP',
        industrial: 'pieces take manufacturing jobs (less pharma and devices) and manufacturing GDP allocated as for Base',
        professional: 'pieces take professional jobs and pay by their share of the county\u2019s NAICS 54 jobs (QCEW piece file), and regional jobs by their own jobs and residents against the rate expected for the county\u2019s population',
        energy: 'pieces take mining jobs and GDP allocated as for Base, farm receipts by farm GDP, power plants and the clean-energy build-out at their EIA coordinates, and refineries at their site town',
        public: 'pieces take federal and state jobs allocated as for Base (state colleges and hospitals taken out where the colleges and hospitals are), armed forces summed from ACS tracts, federal contracts by congressional district within the county (USAspending) spread by professional jobs, lab operators\u2019 contracts at their labs, and federal labs at their sites',
        health: 'pieces take health care jobs above the rate expected for their county\u2019s population from their own jobs and residents, Medicare stays at their hospitals\u2019 ZIP codes, life sciences jobs allocated as for Base, and physicians by their practice ZIP codes',
        labor: 'pieces take adults with degrees summed from ACS tracts, skilled occupations summed from ACS tracts and dynamism by jobs at young firms where they work (LODES)',
        tech: 'pieces take the information industries by their NAICS 51 jobs and computer systems design by their NAICS 54 jobs (QCEW piece file), and patents by inventors\u2019 cities shared by degree-holding residents',
        indices: 'pieces and subareas take ACS rates summed from tracts, life expectancy and upward mobility from 2010 tracts moved onto 2020 tracts and shifted so each county keeps its published figure, transfers from BEA as Base allocates them, and median income and prices from Housing and Base; the five indices are recomputed from those pillars at each level',
        opportunity: 'pieces and subareas take ACS rates summed from tracts, life expectancy and upward mobility from 2010 tracts moved onto 2020 tracts and shifted so each county keeps its published figure, transfers from BEA as Base allocates them, and median income and prices from Housing and Base; the five indices are recomputed from those pillars at each level',
        wellbeing: 'pieces and subareas take ACS rates summed from tracts, life expectancy and upward mobility from 2010 tracts moved onto 2020 tracts and shifted so each county keeps its published figure, transfers from BEA as Base allocates them, and median income and prices from Housing and Base; the five indices are recomputed from those pillars at each level',
        research: 'pieces take university R&D at its IPEDS campuses, NIH grants to nonprofits by congressional district as Innovation places them, other nonprofit research at the recipients\u2019 addresses, and college jobs as Labor places them (IPEDS campuses)',
        infrastructure: 'pieces take airports at their own coordinates, port terminals placed by hand, freight by wholesale and transportation jobs and logistics by transportation jobs, transit by resident transit commuters, and housing units for broadband (the served share stays the county\u2019s)' }[S.pid] || 'pieces take their own figures';
      return `<p class="note atlnote">${w2} ${esc(reg().name)} is built on atlas units (v${esc(String(nat.version || '').replace(/^v/, '').split(' ')[0])}): ${how}. Geography releases 3.0 to 3.2 re-cut the metro units at their new district lines: re-cut units and sub-districts take these values moved from the previous release's units and sub-districts (subareas in 2.2) by jobs at the workplace (pillars) or residents (context views), modelled. <button type="button" class="lnk" data-atlomb="1">Back to OMB areas</button></p>`;
    }
    const scored = window.Atlas.reg.pillars.filter(p => !OCV.has(p.id) && !['regions', 'composite'].includes(p.id));
    if ((S.pid === 'composite' || OCV.has(S.pid)) && scored.every(p => p.files && p.files.units)) {
      const w3 = !k ? what : np ? `${np === ids.length && ids.length === 1 ? 'This is a county piece: its' : `${np} of its ${ids.length} atlas units are county pieces: their`} values come from each pillar\u2019s own sources placed in them (estimated where a source is countywide).` : what;
      return `<p class="note atlnote">${w3} Every pillar it combines is rebuilt on atlas units. <button type="button" class="lnk" data-atlomb="1">Back to OMB areas</button></p>`;
    }
    return `<p class="note atlnote">${what} Keyed piece values are interim, until this pillar is rebuilt on atlas units. <button type="button" class="lnk" data-atlomb="1">Back to OMB areas</button></p>`;
  }
  function panel() {
    const host = $('#pvpanel'); if (!D.base) return;
    if (S.pid === 'regions') { const st = host.scrollTop; host.innerHTML = rxPanel(); rxWire(host); host.scrollTop = st; return; }
    const ln = S.linkNote ? `<p class="note atlnote">${esc(S.linkNote)}</p>` : '';
    host.innerHTML = ln + (ATL(S.lv) ? atlNote() : '') + (S.sel && S.cmp ? comparePanel() : S.sel ? areaPanel() : natPanel()); host.scrollTop = 0; wire(host);
    const ob = host.querySelector('[data-atlomb]'); if (ob) ob.onclick = () => setLevel('cbsa');
  }
  function thButtons() { const th = thOf(S.pid); return `<div class="seg" role="group" aria-label="Threshold">${(RG[S.pid] || RG.labor).ths.map(t => `<button type="button" data-th="${t}" aria-pressed="${t === th}">${pc(t)}</button>`).join('')}</div>`; }
  function regionPanel() {
    const R = regions(S.lv), C = R.C, lv = S.lv;
    const hubs = [...R.members].filter(([r, m]) => m.length > 1 && passNode(r)).sort((x, y) => R.workers.get(y[0]) - R.workers.get(x[0]));
    const nInd = [...R.members].filter(([r, m]) => m.length === 1).length;
    const rows = hubs.slice(0, 25).map(([r, m], i) => `<tr><td class="n s">${i + 1}</td><td>${isArea(r) || lv === 'county' ? `<button type="button" class="lnk" data-k="${esc(r.replace(/^c(?=\d{5}$)/, ''))}"${r.startsWith('c') ? ' data-lv="county"' : ''}>${esc(nameOf(lv, r, true))}</button>` : esc(nameOf(lv, r, true))}</td><td class="n">${m.length}</td><td class="n">${esc(C.fmt(R.workers.get(r)))}</td></tr>`).join('');
    const cap = C.unit[0].toUpperCase() + C.unit.slice(1);
    return `<div class="chips"><span class="chip k">${esc(C.chips[0])}</span><span class="chip">${esc(C.chips[1])}</span></div>
      <h2>${esc(C.many)}</h2>
      <p class="full">Each ${esc(LVU[lv])} ${esc(C.how)} Shade shows how strong the pull to the top ${esc(C.hubT)} is.</p>
      <div class="cmpbar"><span class="small">Threshold</span> ${thButtons()}</div>
      <p class="note">At ${pc(R.th)}: ${f0(hubs.length)} regions with more than one unit; ${f0(nInd)} units are independent.${tierText() ? ` Size filter: ${esc(tierText())}.` : ''}</p>
      <h3>Largest regions by ${esc(C.unit)}</h3>
      <table class="l"><tbody><tr><td></td><td class="s">Hub</td><td class="n s">Units</td><td class="n s">${esc(cap)}</td></tr>${rows}</tbody></table>
      <p class="note">${esc(C.note)}</p>`;
  }
  // set one pillar's share of the Composite (percent); the other weights keep their proportions
  function setShare(id, pct) {
    if (!isFinite(pct)) return;
    const p = Math.max(0, Math.min(100, pct)) / 100, others = CPIL.filter(([o]) => o !== id), O = d3.sum(others, ([o]) => S.cw[o]);
    if (p >= 1) { others.forEach(([o]) => { S.cw[o] = 0; }); S.cw[id] = 1; }
    else if (O === 0) { others.forEach(([o]) => { S.cw[o] = (1 - p) / others.length; }); S.cw[id] = p; }
    else S.cw[id] = p * O / (1 - p);
    const mx = d3.max(CPIL, ([o]) => S.cw[o]); if (mx > 4) CPIL.forEach(([o]) => { S.cw[o] *= 4 / mx; });   // keep weights on the slider's 0–4 scale; shares unchanged
    CPIL.forEach(([o]) => { S.cw[o] = Math.round(S.cw[o] * 1000) / 1000; });
    if (!cwSum()) S.cw[id] = 1;
  }
  const fw = w => (Math.round(w * 100) / 100).toString();
  function weightsUI() {
    const W = cwSum() || 1;
    return `<h3>Your weights</h3><table class="l"><tbody><tr><td></td><td class="s">Weight (0–4, steps of 0.1)</td><td class="n s">Share</td></tr>${CPIL.map(([id, t]) => `<tr><td>${esc(t)}</td><td style="width:42%"><input type="range" min="0" max="4" step="0.1" value="${S.cw[id]}" data-cw="${id}" aria-label="${esc(t)} weight" style="width:100%;accent-color:var(--ink)"><span class="small">${fw(S.cw[id])}</span></td><td class="n"><input type="number" min="0" max="100" step="0.1" value="${Math.round(1000 * S.cw[id] / W) / 10}" data-cwp="${id}" aria-label="${esc(t)} share of the Composite, percent" style="width:4.6em;text-align:right;font:inherit;color:inherit;background:transparent;border:1px solid var(--axis);border-radius:4px;padding:1px 4px">%</td></tr>`).join('')}</tbody></table>
      <p class="small">Drag a slider, or type a share: the other pillars keep their proportions and fill the rest.</p>
      <div class="cmpbar"><button type="button" class="pvbtn" data-cwreset="1">Default weights</button> <span class="small">Default: every pillar weight 1 (equal weights since 2026-12-05). Points stay additive across counties, metros and CSAs for any weights.</span></div>`;
  }
  function compNat(p, A, mz) {
    const C = D.cdet, nm = k => nameOf('cbsa', k, true), nmL = k => reclOn(S.lv) ? nameOf(S.lv, k, true) : nm(k);
    const SH = { cpi: 'CPI', labor: 'Lab', tech: 'Tech', infrastructure: 'Inf', tourism: 'Tour', industrial: 'Mfg', energy: 'Enr', professional: 'Pro', public: 'Pub', finance: 'Fin', health: 'Hlth', research: 'U&R', population: 'Pop' };
    const t = mz.kind === 'cat' ? null : rowsTable(A, mz, 25);
    const CXH = C && C.context_fields ? `<td class="n s" title="${esc(C.context_fields.growth)}" style="border-left:1px solid var(--hair)">Grow</td><td class="n s" title="${esc(C.context_fields.vti)}">V/I</td>${C.context_fields.ealpc ? `<td class="n s" title="${esc(C.context_fields.ealpc)}">Loss</td>` : ''}` : '', CXC = x => C && C.context_fields ? `<td class="n s" style="border-left:1px solid var(--hair)">${x && x.growth != null ? pcs(x.growth) : '–'}</td><td class="n s">${x && x.vti != null ? f1(x.vti) + '×' : '–'}</td>${C.context_fields.ealpc ? `<td class="n s">${x && x.ealpc != null ? '$' + f0(x.ealpc) : '–'}</td>` : ''}` : '', NX = C && C.context_fields ? (C.context_fields.ealpc ? 3 : 2) : 0, PDESC = (C && C.pillars_desc) || [], PCOL = CPIL.filter(([id]) => C && (C.pillars.includes(id) || PDESC.includes(id))), dsc = id => PDESC.includes(id) ? ' style="font-style:italic"' : '';
    const profT = C ? `<h3>Metro profiles</h3><table class="l"><tbody><tr><td></td>${PCOL.map(([id, t]) => `<td class="n s" title="${esc(t)}${PDESC.includes(id) ? ' (descriptive, not clustered)' : ''}"${dsc(id)}>${SH[id]}</td>`).join('')}${CXH}<td class="n s">n</td></tr>${profMeta().map((r, i) => `<tr><td colspan="${PCOL.length + 2 + NX}" style="border-bottom:0;padding-bottom:0"><button type="button" class="lnk" data-cat="${i}" data-catk="prof" aria-pressed="${!!(S.cat && S.cat.k === 'prof' && S.cat.v === i)}" title="Show only this profile on the map"><i class="dot" style="background:${profCats()[i].c}"></i><b>${esc(r.name)}</b></button> <span class="small">${r.examples.slice(0, 3).map(nmL).map(esc).join(', ')}</span></td></tr><tr><td></td>${PCOL.map(([id]) => `<td class="n${r.centroid[id] >= 1.3 ? '' : ' s'}" style="${r.centroid[id] >= 1.3 ? 'font-weight:700;' : ''}${PDESC.includes(id) ? 'font-style:italic' : ''}">${r.centroid[id] == null ? '–' : f2(r.centroid[id])}</td>`).join('')}${CXC(r.context)}<td class="n">${f0(r.n)}</td></tr>`).join('')}</tbody></table>
      <p class="note">Typical intensity in each pillar (cluster centre; 1.00 = national rate; bold 1.3 or more). ${CPIL.map(([id, t]) => esc(SH[id] + ' = ' + t)).join(', ')}${PDESC.length ? '; <i>Fin = Finance and Hlth = Health</i> (italic) describe each profile but are not used to form it: ' + esc(C.pillars_desc_note) : '.'}${C.context_fields ? ' <b>Grow</b> = population change 2020–25 of the members combined; <b>V/I</b> = median home value ÷ median household income; <b>Loss</b> = expected annual natural-hazard loss per resident (People & Migration, Housing and Climate & Environment context, not used to form the profiles).' : ''} ${esc(C.method)} ${C.fit_note ? esc(C.fit_note) : ''} The profiles explain ${pc(C.r2_profiles)} of the variance in pillar intensities, against ${pc(C.r2_population_groups)} for six population-size groups (silhouette ${f2(C.silhouette)}).${reclOn(S.lv) ? ` <b>Shown: types re-clustered at the ${S.lv === 'csa' ? 'CSA' : 'division'} level</b> (${f0(D.cdet.recl[S.lv].units)} areas, silhouette ${f2(D.cdet.recl[S.lv].silhouette)}); centres, counts and examples are for that level.` : ''}</p>` : '';
    const mat = (M, title, note) => `<h3>${title}</h3><table class="l"><tbody><tr><td></td>${M.cols.map(c => `<td class="n s" title="${esc(LABS[c] || c)}">${SH[c] || c}</td>`).join('')}</tr>${M.m.map((r, i) => i >= CPIL.length && M.cols.length > CPIL.length + 1 ? '' : `<tr><td class="s" title="${esc(LABS[M.cols[i]] || M.cols[i])}">${SH[M.cols[i]] || M.cols[i]}</td>${r.map((v, j) => `<td class="n${i !== j && v >= 0.9 ? '' : ' s'}"${i !== j && v >= 0.9 ? ' style="font-weight:700"' : ''}>${i === j ? '—' : f2(v)}</td>`).join('')}</tr>`).join('')}</tbody></table><p class="note">${note}</p>`;
    const LABS = Object.assign(Object.fromEntries(CPIL.map(([id, t]) => [id, t])), { population: 'Population' });
    const corr = C ? mat(C.corr_points, 'Pillar correlations · points', 'Spearman ρ across 925 CBSAs. Pairs at 0.9 or more (bold) move together, mostly because both track population: ' + (() => { const M = C.corr_points.m, n = CPIL.length, o = []; for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) if (M[i] && M[i][j] >= 0.9) o.push(`${esc(LABS[C.corr_points.cols[i]] || '')} and ${esc(LABS[C.corr_points.cols[j]] || '')} (${f2(M[i][j])})`); return o.length ? o.join('; ') + '.' : 'none.'; })())
      + mat(C.corr_intensity, 'Pillar correlations · intensity', 'Spearman ρ of shrunk intensities (last column: population). ' + (() => { const M = C.corr_intensity.m, n = CPIL.length; let b = [0, 0, 0]; for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) if (M[i] && M[i][j] > b[0]) b = [M[i][j], i, j]; return `Once size is removed the closest pair is ${esc(LABS[C.corr_intensity.cols[b[1]]] || '')} and ${esc(LABS[C.corr_intensity.cols[b[2]]] || '')} (${f2(b[0])}), so each pillar adds its own information.`; })()) : '';
    const fmtC = (c, r, key) => key === 'branch' || key === 'rbs' ? pc(r[key]) : f2(r[key]) + '×';
    const contr = C ? `<h3>Contrasts</h3>${C.contrasts.map(c => `<p><b>${esc(c.title)}</b></p><table class="l"><tbody><tr><td></td><td class="n s">${esc(c.xl.split(' (')[0])}</td><td class="n s">${esc(c.yl.split(' (')[0])}</td></tr>${c.rows.slice(0, 8).map(r => `<tr><td><button type="button" class="lnk" data-k="${esc(r.k)}" data-lv="cbsa">${esc(nm(r.k))}</button></td><td class="n">${fmtC(c, r, c.x)}</td><td class="n">${fmtC(c, r, c.y)}</td></tr>`).join('')}</tbody></table><p class="note">${esc(c.note)} Intensities shrunk by 1 point toward the national rate.</p>`).join('')}` : '';
    const lead = mz.k === 'lead' ? (() => { const cnt = CPIL.map(() => 0); A.list.forEach(a => { if (a.m.lead != null && a.k) cnt[a.m.lead]++; }); return `<h3>Leading pillar</h3><table class="l"><tbody>${CPIL.map(([, t], i) => `<tr><td><button type="button" class="lnk" data-cat="${i}" data-catk="lead" title="Show only this pillar's areas on the map"><i class="dot" style="background:${leadCats()[i].c}"></i>${esc(t)}</button></td><td class="n">${f0(cnt[i])} ${esc(LVL[S.lv])}</td></tr>`).join('')}</tbody></table>`; })() : '';
    const cm = S.cat && MEAS.composite.find(m => m.k === S.cat.k), catL = cm ? (() => {
      const cats = cm.cats(), c = cats[S.cat.v], isP = S.cat.k === 'prof' && C, SCs = isP ? subCats(S.cat.v) : [], P = isP ? profMeta()[S.cat.v] : null;
      const mem = A.list.filter(a => a.k && a.m[S.cat.k] === S.cat.v && (S.cat.sub == null || a.m.sub === S.cat.sub)).sort((x, y) => (y.m.pts || 0) - (x.m.pts || 0));
      const desc = isP ? P.desc : '';
      const subT = isP && !SCs.length ? `<p class="small">No subtypes${S.lv === 'cbsa' || !reclOn(S.lv) ? '' : ' at this level'}: splits of this type are not stable when the data are resampled, so read its members as a gradation.</p>` : SCs.length ? `<p class="small">${P.sub_silhouette == null ? 'Types re-clustered at this level; here the subtypes match the CBSA ones, so each area takes the nearest CBSA subtype.' : `Subtypes: k-means within ${reclOn(S.lv) ? 'this re-clustered type, at this level,' : 'the profile'} on the same ten intensities (silhouette ${f2(P.sub_silhouette)}${P.sub_silhouette < 0.25 ? ', a weak split: read them as gradations' : ''}).`} Click one to show only it.</p><table class="l"><tbody><tr><td></td>${PCOL.map(([id]) => `<td class="n s"${dsc(id)}>${SH[id]}</td>`).join('')}${CXH}<td class="n s">n</td></tr>${P.subtypes.map((st, j) => `<tr><td colspan="${PCOL.length + 2 + NX}" style="border-bottom:0;padding-bottom:0"><button type="button" class="lnk" data-sub="${j}" aria-pressed="${S.cat.sub === j}"><i class="dot" style="background:${SCs[j].c}"></i><b>${esc(st.name)}</b></button> <span class="small">${st.examples.slice(0, 3).map(nmL).map(esc).join(', ')}</span><div class="small">${esc(st.desc)}</div></td></tr><tr><td></td>${PCOL.map(([id]) => `<td class="n" style="${st.centroid[id] >= 1.3 ? 'font-weight:700;' : ''}${PDESC.includes(id) ? 'font-style:italic' : ''}">${st.centroid[id] == null ? '–' : f2(st.centroid[id])}</td>`).join('')}${CXC(st.context)}<td class="n">${f0(A.list.filter(a => a.k && a.m.prof === S.cat.v && a.m.sub === j).length)}</td></tr>`).join('')}</tbody></table>` : '';
      const subName = a => SCs.length && a.m.sub != null ? `<span class="small"> · ${esc(P.subtypes[a.m.sub].name)}</span>` : '';
      return `<h3><i class="dot" style="background:${c.c}"></i>${esc(c.t)}${S.cat.sub != null && P ? ` › ${esc(P.subtypes[S.cat.sub].name)}` : ''} <span class="small">· ${f0(mem.length)} ${esc(LVL[S.lv])}</span></h3>${desc ? `<p class="note">${esc(desc)}</p>` : ''}${subT}
        <table class="l"><tbody><tr><td></td><td></td><td class="n s">Composite pts</td><td class="n s">Intensity</td></tr>${mem.slice(0, 30).map((a, i) => `<tr><td class="n s">${i + 1}</td><td><button type="button" class="lnk" data-k="${esc(a.k)}">${esc(nameOf(S.lv, a.k, true))}</button>${subName(a)}</td><td class="n">${f2(a.m.pts)}</td><td class="n">${a.m.int != null ? f2(a.m.int) + '×' : '–'}</td></tr>`).join('')}</tbody></table>
        <p class="note">${mem.length > 30 ? `Largest 30 of ${f0(mem.length)} by Composite points. ` : ''}<button type="button" class="lnk" data-catclear="1">Show all categories</button></p>`;
    })() : '';
    return `<div class="chips"><span class="chip k">User view</span><span class="chip">Not an official ranking</span></div>
      <h2>Composite</h2><p class="full">${esc(p.question)}</p>
      ${catL}
      ${weightsUI()}
      ${t ? `<h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.toLowerCase())}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>` : lead}
      ${profT}${corr}${contr}
      <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>
      ${p.sheet ? `<h3>Data</h3><p class="note">All pillars side by side for every CBSA, with correlations for the ten point pillars, profiles and contrasts: <a href="${esc(p.sheet)}" target="_blank" rel="noopener">Atlas Analysis Sheet</a>.</p>` : ''}`;
  }
  function fregPanel(mz) {
    if (!D.freg) return '<p class="note">Loading regions…</p>';
    const R = D.freg[mz.src], G = fregCut(mz.src), pk = G.perk, czk = D.freg.k_cz, fpal = REGC[dark() ? 'dark' : 'light'];
    const kb = R.ks.map(k => `<button type="button" data-frk="${k}" aria-pressed="${k === G.k}">${k === czk ? k + ' (CZ scale)' : k}</button>`).join('');
    const list = G.regs.slice(0, 40).map((r, i) => `<tr><td class="n s">${i + 1}</td><td><i class="dot" style="background:${fpal[r.c]}"></i>${esc(r.name)}</td><td class="n">${big(r.pop)}</td><td class="n s">${f0(r.n)}</td></tr>`).join('');
    const pair = v => v ? `${f2(v[0])} <span class="small">· ${f2(v[1])}</span>` : '—';
    const unitW = mz.src === 'commute' ? 'cross-county commuting' : 'tons moving between FAF zones';
    const rows = [[`Share of ${unitW} kept inside regions`, pc1(pk.own), pc1(pk.own_geo)]];
    if (pk.ari_fp) rows.push(['Agreement with Corporate Power footprint regions (ARI)', pair(pk.ari_fp), pair(pk.ari_fp_geo)]);
    if (pk.ari_cz) rows.push(['Agreement with USDA 2020 commuting zones (ARI)', pair(pk.ari_cz), pair(pk.ari_cz_geo)]);
    if (pk.ari_commute) rows.push(['Agreement with commuting regions at the same level (ARI)', pair(pk.ari_commute), '']);
    if (pk.ari_div != null) rows.push(['Agreement with Census divisions (ARI)', f2(pk.ari_div), '']);
    const tbl = `<table class="l"><tbody><tr><td></td><td class="n s">Flow regions</td><td class="n s">Location only</td></tr>${rows.map(r => `<tr><td>${r[0]}</td><td class="n">${r[1]}</td><td class="n">${r[2]}</td></tr>`).join('')}</tbody></table>`;
    const finding = mz.src === 'commute'
      ? `At the commuting-zone scale (${czk} regions, the number of USDA 2020 zones in the lower 48) the method reproduces the official zones far better than location alone. At the 16–25 regions the footprint scheme uses, commuting regions keep only a few points more commuting inside than location-only regions, and agree with the Corporate Power footprint no better than location does: long-distance commuting is thin, so megaregions drawn from it are mostly geography.`
      : 'Freight regions keep only a few points more tonnage inside than location-only regions: most domestic tons move between neighbouring zones whatever the grouping, and the rest crosses the country. They agree better with the commuting regions than with the Corporate Power footprint.';
    return `<div class="chips"><span class="chip k">Regions</span><span class="chip">${esc(mz.src === 'commute' ? 'LODES 2024' : 'FAF 2024')}</span><span class="chip">Lower 48</span></div>
      <h2>${esc(FRSRC[mz.src])}</h2><p class="full">${esc(mz.d)}</p>
      <h3>Number of regions</h3><div class="lchips" role="group" aria-label="Number of regions">${kb}</div>
      <h3>How well they work</h3>${tbl}
      <p class="note">ARI (adjusted Rand index; 1 = identical, 0 = chance) over lower-48 counties, equal weight · population-weighted. Location-only regions use the same contiguity and size rules but merge by distance alone, so the difference is what the flows add.</p>
      <p class="note">${esc(finding)}</p>
      <h3>Regions by population</h3><table class="l"><tbody><tr><td></td><td class="s">Named for its largest ${mz.src === 'commute' ? 'metro' : 'FAF zone'}</td><td class="n s">Residents</td><td class="n s">Counties</td></tr>${list}</tbody></table>${G.regs.length > 40 ? `<p class="note">Largest 40 of ${G.regs.length}.</p>` : ''}
      <h3>Method</h3><p class="note">${esc(D.freg.method)} Data: ${esc(R.source)}; units: ${esc(R.unit)}.</p>`;
  }
  function natPanel() {
    const p = reg(), A = agg(S.pid, S.lv), mz = meas(), V = p.validation;
    if (S.pid === 'composite') return compNat(p, A, mz);
    if (mz.flows && !D.flo) return '<p class="note">Loading commuting data…</p>';
    if (mz.kind === 'creg' && !rgData(S.pid)) return '<p class="note">Loading flow data…</p>';
    if (mz.kind === 'creg') return regionPanel();
    if (mz.typ) return typPanel(mz);
    if (mz.kind === 'freg') return fregPanel(mz);
    if (mz.kind === 'mega') return megaPanel();
    const t = rowsTable(A, mz, 25);
    if (S.pid === 'base') {
      const T = D.base.rows, sum = i => Object.values(T).reduce((s, v) => s + v[i], 0);
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span></div>
        <h2>Economic Base</h2><p class="full">${esc(p.question)}</p>
        <div class="grid"><div><div class="k">GDP 2025</div><div class="v">${money(sum(0) * 1e6)}</div></div><div><div class="k">Personal income 2025</div><div class="v">${money(sum(1) * 1e6)}</div></div>
          <div><div class="k">Population 2025</div><div class="v">${big(sum(2))}</div></div><div><div class="k">Covered jobs 2025</div><div class="v">${big(sum(4))}</div></div></div>
        ${mz.kind === 'cat' ? (() => { const cnt = MG.map(() => 0); A.list.forEach(a => { if (a.k && a.m.mg != null) cnt[a.m.mg]++; }); const T = D.mom ? D.mom.totals : null; let n19 = 0, n25 = 0; if (T) for (const q of MGP) { n19 += T[q + '_j19']; n25 += T[q + '_j25']; }
          return `<h3>Job momentum 2019–25</h3><table class="l"><tbody>${MG.map(([g], i) => `<tr><td><button type="button" class="lnk" data-cat="${i}" data-catk="mg"><i class="dot" style="background:${mgCats()[i].c}"></i>${esc(g)}</button></td><td class="n">${f0(cnt[i])} ${esc(LVL[S.lv])}</td></tr>`).join('')}</tbody></table><p class="note">The nation’s ten-pillar jobs ${n19 ? pcs(n25 / n19 - 1) : '—'} (2019–25). ${esc(mz.d)}</p>`; })()
          : `<h3>Largest ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.toLowerCase())}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>`}
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>${p.sheet ? `<h3>Data</h3><p class="note">Every CBSA and county: <a href="${esc(p.sheet)}" target="_blank" rel="noopener">Economic Base Sheet</a>.</p>` : ''}`;
    }
    if (OCV.has(S.pid)) {
      const IX = indexMap(S.lv), NN = IX._nat, cnt = GQ.map(() => 0); A.list.forEach(a => { if (a.k && a.m.gq != null) cnt[a.m.gq]++; });
      const T = D.oc ? D.oc.totals : null, ur = (x, y) => T && T[y] > 0 ? T[x] / T[y] : null, uc = (k, v) => `<div><div class="k">${k}</div><div class="v">${v}</div></div>`;
      const usg = !T ? '' : `<h3>United States</h3><div class="grid">${S.pid === 'opportunity'
        ? uc('Prime-age employment', pc1(ur('pa_emp', 'pa_pop'))) + uc('Labour force participation', pc1(ur('lf', 'p16'))) + uc('Unemployment', pc1(ur('unemp', 'clf'))) + uc('Bachelor’s or higher (25+)', pc1(ur('ba', 'p25'))) + uc('Upward mobility', f1(ur('mob_s', 'mob_w')) + ' <span class="small">rank of 100</span>')
        : S.pid === 'wellbeing'
        ? uc('Life expectancy', f1(ur('le_s', 'le_w')) + ' years') + uc('Without health insurance', pc1(ur('unins', 'ins_u'))) + uc('Adults with obesity', pc1(ur('pl_obes', 'pl_ad'))) + uc('Frequent mental distress', pc1(ur('pl_mhlth', 'pl_ad'))) + uc('Fair or poor health', pc1(ur('pl_ghlth', 'pl_ad')))
        : uc('Median household income', D.hol ? '$' + f0(D.hol.us.med_inc) : '—') + uc('Poverty · children', pc1(ur('pov', 'pov_u')) + ' · ' + pc1(ur('kpov', 'kpov_u'))) + uc('Transfer share of income', pc1(ur('trans', 'pi'))) + uc('Rent-burdened renters', pc(ur('burd', 'rent_u'))) + uc('Households under $25k · $200k+', pc1(ur('lt25', 'hh_u')) + ' · ' + pc1(ur('ge200', 'hh_u')))}</div>`;
      return `<div class="chips"><span class="chip k">Outcomes layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>${usg}
        ${mz.k === 'settle' ? (() => { const sc = STL.map(() => 0); A.list.forEach(a => { if (a.k && a.m.settle != null) sc[a.m.settle]++; }); return `<h3>Settlement types</h3><table class="l"><tbody>${STL.map(([t], i) => `<tr><td><button type="button" class="lnk" data-cat="${i}" data-catk="settle"><i class="dot" style="background:${stCats()[i].c}"></i>${esc(t)}</button></td><td class="n">${f0(sc[i])} ${esc(LVL[S.lv])}</td></tr>`).join('')}</tbody></table><p class="note">${esc(mz.d)} US residents: urban ${pc1(T && T.acs_pop ? T.st_urban / T.acs_pop : null)}, dense suburb ${pc1(T && T.acs_pop ? T.st_dense_suburb / T.acs_pop : null)}, suburb ${pc1(T && T.acs_pop ? T.st_suburb / T.acs_pop : null)}, exurb ${pc1(T && T.acs_pop ? T.st_exurb / T.acs_pop : null)}, small town ${pc1(T && T.acs_pop ? T.st_small_town / T.acs_pop : null)}, rural ${pc1(T && T.acs_pop ? T.st_rural / T.acs_pop : null)}.</p>`; })()
          : mz.kind === 'cat' ? `<h3>Growth patterns</h3><table class="l"><tbody>${GQ.map(([t], i) => `<tr><td><button type="button" class="lnk" data-cat="${i}" data-catk="gq"><i class="dot" style="background:${gqCats()[i].c}"></i>${esc(t)}</button></td><td class="n">${f0(cnt[i])} ${esc(LVL[S.lv])}</td></tr>`).join('')}</tbody></table><p class="note">National benchmarks: population ${pcs(NN.NP)} (2020–25), jobs ${pcs(NN.NJ)} (2019–25).</p>`
          : `<h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>`}
        <h3>What it shows</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.measure)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>${p.sheet ? `<h3>Data</h3><p class="note">Every CBSA and county with all scores, components and percentiles: <a href="${esc(p.sheet)}" target="_blank" rel="noopener">Outcomes sheet</a> (all three outcomes views).</p>` : ''}`;
    }
    if (S.pid === 'fiscal') {
      const T = D.fis.totals, r = (x, y) => y > 0 ? x / y : 0, pr = x => '$' + f0(x * 1000 / T.pop22);
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
        <div class="grid"><div><div class="k">Local general revenue</div><div class="v">${money(T.rev_gen * 1e3)} <span class="small">${pr(T.rev_gen)} per resident</span></div></div>
          <div><div class="k">Local taxes</div><div class="v">${pr(T.tax)} <span class="small">per resident · property ${pc(r(T.tax_prop, T.tax))}</span></div></div>
          <div><div class="k">State and federal aid</div><div class="v">${pc(r(T.aid_state + T.aid_fed, T.rev_gen))} <span class="small">of general revenue</span></div></div>
          <div><div class="k">Local spending</div><div class="v">${pr(T.exp_gen)} <span class="small">per resident · schools ${pc(r(T.x_k12, T.exp_gen))}</span></div></div>
          <div><div class="k">Local debt</div><div class="v">${money(T.debt_lt * 1e3)} <span class="small">${pr(T.debt_lt)} per resident</span></div></div>
          <div><div class="k">Local governments</div><div class="v">${f0(T.n_county + T.n_muni + T.n_town + T.n_special + T.n_school)}</div></div></div>
        <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
        <h3>Sources</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>`;
    }
    if (S.pid === 'mobility') {
      const T = D.mob.totals, r = (x, y) => y > 0 ? x / y : 0;
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
        <div class="grid"><div><div class="k">Drove alone</div><div class="v">${pc1(r(T.drove, T.workers))}</div></div><div><div class="k">Worked from home</div><div class="v">${pc1(r(T.wfh, T.workers))}</div></div>
          <div><div class="k">Public transportation</div><div class="v">${pc1(r(T.transit, T.workers))}</div></div><div><div class="k">Mean commute</div><div class="v">${f1(r(T.travel_min, T.commuters))} min <span class="small">${pc1(r(T.long60, T.c_base))} an hour or more</span></div></div>
          <div><div class="k">Households with no vehicle</div><div class="v">${pc1(r(T.hh_noveh, T.hh_veh))}</div></div></div>
        <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
        <h3>Sources</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>`;
    }
    if (S.pid === 'environment') {
      const T = D.env.totals, sh = (x, y) => y > 0 ? pc(x / y) : '—';
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
        <div class="grid"><div><div class="k">Fine particles (PM2.5)</div><div class="v">${T.pm_p ? f1(T.pm_w / T.pm_p) + ' µg/m³' : '—'} <span class="small">2021–22, resident-weighted</span></div></div>
          <div><div class="k">Large-facility emissions</div><div class="v">${f0(T.ghg / 1e6)} Mt CO₂e</div></div>
          <div><div class="k">Renewable share of generation</div><div class="v">${pc(T.gen_ren / T.gen)} <span class="small">${pc(T.gen_cf / T.gen)} carbon-free</span></div></div>
          <div><div class="k">Toxic releases</div><div class="v">${f1(T.tri_lb / 1e9)} bn lb <span class="small">${f0(T.tri_n)} facilities, 2024</span></div></div>
          <div><div class="k">Superfund (NPL) sites</div><div class="v">${f0(T.npl_n)}</div></div>
          <div><div class="k">On water systems with a health-based violation</div><div class="v">${pc1(T.hbv_pop / T.cws_pop)} <span class="small">${f1(T.hbv_pop / 1e6)}M residents, 2025</span></div></div>
          <div><div class="k">Protected and public land</div><div class="v">${sh(T.pad_km2, T.area_km2)} <span class="small">${sh(T.pad12_km2, T.area_km2)} for nature (GAP 1–2)</span></div></div>
          <div><div class="k">Tree canopy</div><div class="v">${sh(T.tcc_km2, T.tcc_base)} <span class="small">lower 48</span></div></div>
          <div><div class="k">Forest · cropland · developed</div><div class="v">${sh(T.lc_for, T.lc_km2)} · ${sh(T.lc_ag, T.lc_km2)} · ${sh(T.lc_dev, T.lc_km2)} <span class="small">of land, lower 48</span></div></div></div>
        <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
        <h3>Sources</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>`;
    }
    if (S.pid === 'global') {   // Stage D (2026-12-12)
      const T = D.glb.totals;
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
        <div class="grid"><div><div class="k">International air passengers</div><div class="v">${f1(T.ipax / 1e6)}M <span class="small">2025, at ${f0(T.n_iair)} airports</span></div></div>
          <div><div class="k">Outbound · inbound</div><div class="v">${f1(T.ipax_out / 1e6)}M · ${f1(T.ipax_in / 1e6)}M</div></div>
          <div><div class="k">International students</div><div class="v">${f0(T.istu / 1e3)}k <span class="small">${pc1(T.istu / T.stu)} of ${f1(T.stu / 1e6)}M students, 2023–24</span></div></div></div>
        <p class="note">Airports and campuses count where they are, not where their travellers and students live. Foreign-born residents and recent arrivals are in <a href="#people">People &amp; Migration</a>. Context only: described, never scored, and no part of points, typologies or the Composite.</p>
        <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
        <h3>Sources</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>`;
    }
    if (S.pid === 'religion') {   // split from Politics & Religion, 2026-12-12: the same file, its own view
      const T = D.pol.totals, rel = T.rel_adh > 0, tr = REL_TR.map(([nm, f]) => [nm, T[f] || 0]).filter(x => x[1] > 0).sort((x, y) => y[1] - x[1]);
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
        ${rel ? `<div class="grid"><div><div class="k">Religious adherents</div><div class="v">${pc(T.rel_adh / T.pop)} <span class="small">of residents, 2020</span></div></div>
          <div><div class="k">Congregations</div><div class="v">${f0(T.rel_cng)} <span class="small">${f1(1e4 * T.rel_cng / T.pop)} per 10,000 residents</span></div></div></div>
        <h3>Traditions</h3><table class="l"><tbody><tr><td class="s">Tradition</td><td class="n s">Adherents</td><td class="n s">Share of residents</td></tr>${tr.map(([nm, v]) => `<tr><td>${esc(nm)}</td><td class="n">${f1(v / 1e6)}M</td><td class="n s">${pc1(v / T.pop)}</td></tr>`).join('')}</tbody></table>` : '<p class="note">U.S. Religion Census 2020 figures are not in this build.</p>'}
        <p class="note">Adherents as congregations report them (U.S. Religion Census 2020); groups that did not take part are missing. County figures: pieces and subareas carry their county\u2019s rates. Context only: described, never scored, and no part of points, typologies or the Composite. Presidential votes are in <a href="#politics">Politics</a>.</p>
        <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
        <h3>Sources</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>`;
    }
    if (S.pid === 'politics') {
      const T = D.pol.totals, r = (x, y) => y > 0 ? x / y : null, mg = y => r(T['d' + y] - T['r' + y], T['t' + y]), has24 = T.t24 > 0, rel = T.rel_adh > 0;
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
        <div class="grid">${has24 ? `<div><div class="k">Presidential margin 2024</div><div class="v">${vote1(mg('24'))} <span class="small">${pc1(T.d24 / T.t24)} Harris · ${pc1(T.r24 / T.t24)} Trump</span></div></div>` : ''}
          <div><div class="k">Presidential margin 2020</div><div class="v">${vote1(mg('20'))} <span class="small">${pc1(T.d20 / T.t20)} Biden · ${pc1(T.r20 / T.t20)} Trump</span></div></div>
          <div><div class="k">Presidential margin 2016</div><div class="v">${vote1(mg('16'))} <span class="small">${pc1(T.d16 / T.t16)} Clinton · ${pc1(T.r16 / T.t16)} Trump</span></div></div>
          <div><div class="k">Turnout ${has24 ? '2024' : '2020'}</div><div class="v">${pc(r(has24 ? T.t24 : T.t20, T.cvap))} <span class="small">of ${f1(T.cvap / 1e6)}M citizens 18+</span></div></div></div>
        <p class="note">Shares of all presidential votes; margins in points (D+ Democratic lead, R+ Republican lead). Context only: votes are described, never scored, and take no part in points, typologies or the Composite.${rel ? ' Religious traditions are in <a href="#religion">Religion</a>.' : ''}</p>
        <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
        <h3>Sources</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>`;
    }
    if (S.pid === 'climate') {
      const T = D.cl.totals, H = D.cl.hazards, US = D.base._pop || (D.base._pop = Object.values(D.base.rows).reduce((s, v) => s + v[2], 0));
      const hz = Object.keys(H).map(h => [H[h], T['eal_' + h]]).sort((x, y) => y[1] - x[1]).slice(0, 6);
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
        <div class="grid"><div><div class="k">Expected annual loss</div><div class="v">${money(T.eal)} <span class="small">$${f0(T.eal / US)} per resident</span></div></div><div><div class="k">Homes in the floodplain</div><div class="v">${pc1(T.sfha_str / T.res_str)}</div></div>
          <div><div class="k">Recent warming</div><div class="v">+${(T.warm_w / T.warm_p).toFixed(1)}°F <span class="small">2016–25 vs 1991–2020</span></div></div><div><div class="k">Renewable share of generation</div><div class="v">${pc(T.gen_ren / T.gen)} <span class="small">${pc(T.gen_cf / T.gen)} carbon-free</span></div></div></div>
        <h3>Largest hazards by expected annual loss</h3><table class="l"><tbody>${hz.map(([n, v]) => `<tr><td>${esc(n)}</td><td class="n">${money(v)}</td><td class="n s">${pc(v / T.eal)}</td></tr>`).join('')}</tbody></table>
        <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
        <h3>Sources</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>${p.sheet ? `<h3>Data</h3><p class="note">Every CBSA and county with all measures: <a href="${esc(p.sheet)}" target="_blank" rel="noopener">Climate & Environment Sheet</a>.</p>` : ''}`;
    }
    if (S.pid === 'housing' || S.pid === 'people') {
      const N = hoNat(), U = D.hol.us;
      return `<div class="chips"><span class="chip k">Context layer</span><span class="chip">Not ranked</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span></div>
        <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
        <div class="grid"><div><div class="k">Population 2025</div><div class="v">${big(N.pop25)}</div></div><div><div class="k">Change since 2020</div><div class="v">${pcs(N.pop25 / N.pop20 - 1)}</div></div>
          <div><div class="k">Median age</div><div class="v">${f1(U.med_age)}</div></div><div><div class="k">Median household income</div><div class="v">$${f0(U.med_inc)}</div></div>
          <div><div class="k">Median home value</div><div class="v">$${f0(U.med_val)} <span class="small">${f1(U.med_val / U.med_inc)}× income</span></div></div><div><div class="k">Units permitted 2025</div><div class="v">${big(N.permits)}</div></div></div>
        <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.charAt(0).toLowerCase() + mz.t.slice(1))}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
        <h3>Sources</h3><table class="l"><tbody>${(p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('')}</tbody></table>
        <h3>Notes</h3><p class="note">${esc(p.notes || '')}</p>${p.sheet ? `<h3>Data</h3><p class="note">Every CBSA and county with all measures: <a href="${esc(p.sheet)}" target="_blank" rel="noopener">${esc(p.name)} Sheet</a>.</p>` : ''}`;
    }
    const comps = (p.components || []).map(c => `<tr><td>${esc(c.label)}</td><td class="n">${c.weight != null ? Math.round(c.weight * 100) + '%' : ''}</td><td class="s">${esc(c.source)}, ${esc(c.vintage)}</td></tr>`).join('');
    return `<div class="chips"><span class="chip k">Live</span><span class="chip">v${esc(String(p.version).replace(/^v/, ''))}</span><span class="chip">${S.pid === 'labor' ? 'Weights ' + Object.values(D.lab.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'tech' ? 'Weights ' + Object.values(D.tech.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'infrastructure' ? 'Weights ' + Object.values(D.infra.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'tourism' ? 'Weights ' + Object.values(D.tour.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'industrial' ? 'Weights ' + Object.values(D.ind.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'energy' ? 'Weights ' + Object.values(D.en.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'professional' ? 'Weights ' + Object.values(D.pro.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'public' ? 'Weights ' + Object.values(D.pub.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'finance' ? 'Weights ' + Object.values(D.fin.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'health' ? 'Weights ' + Object.values(D.hl.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'research' ? 'Weights ' + Object.values(D.rs.weights).map(w => Math.round(w * 1000) / 10).join('/') : S.pid === 'cpi' ? '√revenue per company; sites 60/25/15' : 'Equal weights'}</span></div>
      <h2>${esc(p.name)}</h2><p class="full">${esc(p.question)}</p>
      ${S.pid === 'cpi' ? '<p class="note">Company names, sectors, control flows between metros and every site are in the company ledger: <a href="#cpi-ledger">open the Corporate Power ledger →</a></p>' : ''}
      ${(S.pid === 'infrastructure' || S.pid === 'tourism' || S.pid === 'finance') && String(p.version).includes('provisional') ? `<p class="note"><b>Provisional:</b> ${esc(p.provisional || '')}</p>` : ''}
      <div class="hero"><span class="num">1,000</span><span class="u">points shared across ${f0(Object.keys((PDATA[S.pid] ? PDATA[S.pid]() : D.lab).rows).length)} ${ATL(S.lv) ? 'atlas units' : 'counties'}; ${f0(A.ranks.pts.size)} ${esc(LVL[S.lv])} at this level</span></div>
      <h3>${S.asc && mz.kind !== 'cat' ? 'Lowest' : 'Top'} ${esc(LV[S.lv].replace('Divisions', 'areas').replace('CSAs', 'areas'))} by ${esc(mz.t.toLowerCase())}</h3>${t.html}<p class="note">${esc(t.note)} ${esc(mz.d)}</p>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      ${V ? `<h3>Checks</h3><p class="note">Across ${f0(V.n_cbsa)} CBSAs, ${PNAME[S.pid]} points rank-correlate with population at ρ = ${f2(V.spearman_pop)} and with Corporate Power at ρ = ${f2(V.spearman_cpi)}. Population explains ${pc(V.r2_logpop)} of the variance in log points; the rest is what the pillar adds. ${esc(V.gate)} Moving any one weight by ±50% moves top-25 metros by at most ${V.sens_max_shift} places${V.sens_median_shift != null ? ` (median ${V.sens_median_shift})` : ''}; ${esc(V.sens_top10_note.charAt(0).toLowerCase() + V.sens_top10_note.slice(1))} County values add to the published national totals: ${esc(V.totals)}.</p>` : ''}
      <h3>Data notes</h3><p class="note">${esc(p.notes || '')}</p>
      ${p.sheet ? `<h3>Data</h3><p class="note">Every CBSA and county, with component points and inputs: <a href="${esc(p.sheet)}" target="_blank" rel="noopener">${esc(p.name)} Sheet</a> (Index, Components, County values, About).</p>` : ''}`;
  }
  function areaPanel() {
    const A = agg(S.pid, S.lv), a = A.map.get(S.sel), p = reg();
    if (!a) return '<p class="note">No data for this area.</p>';
    const m = a.m, b = a.b, lv = S.lv, k = a.k;
    const nm = nameOf(lv, k), kind = kindOf(lv, k);
    const N = A.list.length;
    const head = `<div class="back"><button type="button" class="lnk">← All ${esc(LV[lv].toLowerCase().replace('cbsas', 'CBSAs').replace('csas', 'CSAs'))}</button></div>
      <h2>${esc(nameOf(lv, k, true))}</h2><div class="full">${esc(nm)}${lv === 'district' || lv === 'subregion' ? ` <span class="small">· ${esc(metroIn(lv, k))} metro area</span>` : ''}</div>
      <div class="chips"><span class="chip">${esc(kind)}</span>${a.n > 1 ? `<span class="chip">${a.n} ${ATL(S.lv) ? 'atlas units' : 'counties'}</span>` : ''}</div>${TYP[S.pid] ? typNote(S.pid, a) : ''}${S.pid === 'indices' ? megaNote(a) : ''}
      <div class="cmpbar">${S.picking
        ? `<p class="note"><b>Pick a second ${esc(LVU[lv])}</b> on the map or in the search box to compare with ${esc(nameOf(lv, k, true))}. <button type="button" class="lnk" data-act="cancelpick">Cancel</button></p>${S.pickNote ? `<p class="note">${esc(S.pickNote)}</p>` : ''}`
        : `<button type="button" class="pvbtn" data-act="pick">Compare with another ${esc(LVU[lv])}…</button> <span class="small">or shift-click one on the map</span>`}</div>`;
    // profile strip: ranks across pillars at this level
    const SRC = { labor: D.lab, tech: D.tech, infrastructure: D.infra, tourism: D.tour, industrial: D.ind, energy: D.en, professional: D.pro, public: D.pub, finance: D.fin, health: D.hl, research: D.rs };
    const momHtml = (MOMP[S.pid] && a.mmt && a.mmt[0] > 0) ? (() => { const [j19, j25, w19, w25] = a.mmt, T = D.mom.totals, P = S.pid, us = (T[P + '_j25'] / T[P + '_j19']) - 1;
      if (a.m.mjg == null) return `<h3>Momentum 2019–25</h3><p class="note">Not shown: ${j19 < 200 || j25 < 200 ? 'fewer than 200 jobs in ' + esc(MOMP[P]) : 'most jobs in ' + esc(MOMP[P]) + ' here are in county cells BLS withholds, so the change would rest on estimates'}.</p>`;
      return `<h3>Momentum 2019–25</h3><div class="grid"><div><div class="k">Jobs in ${esc(MOMP[P])}</div><div class="v">${f0(j19)} → ${f0(j25)} <span class="small">${pcs(j25 / j19 - 1)} · US ${pcs(us)}</span></div></div>
        <div><div class="k">Pay per job</div><div class="v">$${f0(w19 / j19)} → $${f0(w25 / Math.max(1, j25))} <span class="small">${pcs((w25 / j25) / (w19 / j19) - 1)} · US ${pcs((T[P + '_w25'] / T[P + '_j25']) / (T[P + '_w19'] / T[P + '_j19']) - 1)}</span></div></div></div>
        <p class="note">BLS QCEW annual averages, 2019 and 2025, in the pillar’s own industries; withheld county cells are filled from their state’s remainder by establishments (an area where filled cells are more than half its jobs in either year shows no change), Connecticut’s planning regions take the state’s change, and county pieces their county’s rate. Momentum is context: points are 2025 values only.</p>`; })() : '';
    const strip = momHtml + `<h3>Profile across the atlas</h3><div class="grid g4">
        ${CPIL.filter(([id]) => id !== 'cpi' && SRC[id]).map(([id, t]) => { const R = agg(id, lv).ranks.pts; return `<div><div class="k">${esc(t)} rank</div><div class="v">${R && R.get(k) ? R.get(k) + ' <span class="small">of ' + R.size + '</span>' : '—'}</div></div>`; }).join('')}
        <div><div class="k">Corporate Power rank</div><div class="v">${A.ranks.cp.get(k) ? A.ranks.cp.get(k) + ' <span class="small">(' + f2(a.cp) + ' pts)</span>' : '<span class="small">no points</span>'}</div></div>
        ${(() => { const r = profRow(lv, k); return r ? `<div><div class="k">Metro profile</div><div class="v"><i class="dot" style="background:${profCats()[r[0]].c}"></i>${esc(PROF[r[0]][0])}${profMeta(lv)[r[0]].subtypes && profMeta(lv)[r[0]].subtypes.length > 1 ? `<div class="small">${esc(profMeta(lv)[r[0]].subtypes[r[r.length - 1]].name)}</div>` : ''}${reclOn(lv) ? '<div class="small">re-clustered at this level</div>' : ''}</div></div>` : ''; })()}
        <div><div class="k">Population rank</div><div class="v">${A.ranks.pop.get(k)}</div></div>
        <div><div class="k">GDP rank</div><div class="v">${A.ranks.gdp.get(k)}</div></div></div>
      ${lv === 'cbsa' && A.ranks.cp.get(k) ? `<p class="note"><a href="#cpi-metro-${esc(k)}">Its companies in the Corporate Power ledger →</a></p>` : ''}`;
    const baseGrid = `<div class="grid">
        <div><div class="k">GDP 2025</div><div class="v">${money(b.gdp * 1e6)}</div></div><div><div class="k">Personal income 2025</div><div class="v">${money(b.pi * 1e6)}</div></div>
        <div><div class="k">Population 2025</div><div class="v">${big(b.pop)}</div></div><div><div class="k">Covered jobs 2025</div><div class="v">${big(b.jobs)}</div></div>
        <div><div class="k">GDP per job</div><div class="v">${m.gpj ? '$' + f0(m.gpj) : '—'}</div></div><div><div class="k">Income per resident</div><div class="v">${m.pic ? '$' + f0(m.pic) : '—'}</div></div>
        ${m.rpc != null ? `<div><div class="k">Real income per resident</div><div class="v">$${f0(m.rpc)} <span class="small">prices ${f1(m.rpp)} (US 100)</span></div></div>
        <div><div class="k">Jobs 2024–25 · since 2019</div><div class="v">${m.jg1 == null ? '—' : pcs(m.jg1)} <span class="small">${m.jg6 == null ? '' : pcs(m.jg6) + ' since 2019'}</span></div></div>
        <div><div class="k">Real GDP 2024–25 · since 2019</div><div class="v">${m.gg1 == null ? '—' : pcs(m.gg1)} <span class="small">${m.gg5 == null ? '' : pcs(m.gg5) + ' since 2019'}</span></div></div>
        <div><div class="k">Average pay 2024–25</div><div class="v">${m.wg1 == null ? '—' : pcs(m.wg1)}</div></div>` : ''}
        ${S.pid === 'base' && a.mgx ? `<div><div class="k">Job momentum 2019–25</div><div class="v">${esc(MG[a.mgx.i][0])} <span class="small">${pcs(a.mgx.g)} in the ten pillars’ industries (${a.mgx.G >= 0 ? '+' : '−'}${Math.abs(100 * a.mgx.G).toFixed(1)} points against the nation)${a.mgx.drv ? '; ' + esc(a.mgx.drv) : ''}</span></div></div>` : ''}</div>`;
    const ctys = a.n > 1 ? (() => {
      const rows = a.cty.map(f => [f, S.pid === 'housing' || S.pid === 'people' || S.pid === 'mobility' || S.pid === 'fiscal' || S.pid === 'climate' || S.pid === 'environment' || S.pid === 'politics' || S.pid === 'religion' || S.pid === 'global' || OCV.has(S.pid) ? D.base.rows[f][2] : S.pid === 'labor' ? D.lab.rows[f][0] : S.pid === 'tech' ? (D.tech.rows[f] || [0])[0] : S.pid === 'infrastructure' ? (D.infra.rows[f] || [0])[0] : S.pid === 'tourism' ? (D.tour.rows[f] || [0])[0] : S.pid === 'industrial' ? (D.ind.rows[f] || [0])[0] : S.pid === 'energy' ? (D.en.rows[f] || [0])[0] : S.pid === 'professional' ? (D.pro.rows[f] || [0])[0] : S.pid === 'public' ? (D.pub.rows[f] || [0])[0] : S.pid === 'finance' ? (D.fin.rows[f] || [0])[0] : S.pid === 'health' ? (D.hl.rows[f] || [0])[0] : S.pid === 'research' ? (D.rs.rows[f] || [0])[0] : S.pid === 'cpi' ? (D.cpiC.rows[f] || [0])[0] : D.base.rows[f][0]]).sort((x, y) => y[1] - x[1]).slice(0, 8);
      const tot = S.pid === 'base' ? b.gdp : S.pid === 'housing' || S.pid === 'people' || S.pid === 'mobility' || S.pid === 'fiscal' || S.pid === 'climate' || S.pid === 'environment' || S.pid === 'politics' || S.pid === 'religion' || S.pid === 'global' || OCV.has(S.pid) ? b.pop : m.pts;
      return `<h3>Counties</h3><table class="l"><tbody>${rows.map(([f, v]) => `<tr><td><button type="button" class="lnk" data-lv="county" data-k="${f}">${esc(nameOf('county', f))}</button></td><td class="n">${S.pid === 'base' ? money(v * 1e6) : S.pid === 'housing' || S.pid === 'people' || S.pid === 'mobility' || S.pid === 'fiscal' || S.pid === 'climate' || S.pid === 'environment' || S.pid === 'politics' || S.pid === 'religion' || S.pid === 'global' || OCV.has(S.pid) ? big(v) + ' residents' : f2(v) + ' pts'}</td><td class="n s">${pc(v / tot)}</td></tr>`).join('')}</tbody></table>${a.n > 8 ? `<p class="note">Top 8 of ${a.n} counties.</p>` : ''}`;
    })() : '';
    if (S.pid === 'base') {
      const T = D.base.rows, sum = i => Object.values(T).reduce((s, v) => s + v[i], 0);
      return head + `<p class="note">Context layer: shown for scale, not scored.</p>` + baseGrid +
        `<h3>Share of the US</h3><table class="l"><tbody>${[['GDP', b.gdp, sum(0)], ['Personal income', b.pi, sum(1)], ['Population', b.pop, sum(2)], ['Population 16–64', b.pop1664, sum(3)], ['Covered jobs', b.jobs, sum(4)]].map(([l, v, t]) => `<tr><td>${l}</td><td class="n">${pc1(v / t)}</td></tr>`).join('')}</tbody></table>` + strip + ctys;
    }
    if (S.pid === 'housing') return head + hoArea(a, A, strip, ctys);
    if (S.pid === 'people') return head + pplArea(a, A, strip, ctys);
    if (S.pid === 'mobility') return head + mobArea(a, A, strip, ctys);
    if (S.pid === 'fiscal') return head + fsArea(a, A, strip, ctys);
    if (S.pid === 'climate') return head + clArea(a, A, strip, ctys);
    if (S.pid === 'environment') return head + envArea(a, A, strip, ctys);
    if (S.pid === 'politics') return head + polArea(a, A, strip, ctys);
    if (S.pid === 'religion') return head + relArea(a, A, strip, ctys);
    if (S.pid === 'global') return head + glbArea(a, A, strip, ctys);
    if (OCV.has(S.pid)) return head + ixArea(a, A, strip, ctys);
    if (S.pid === 'tech') return head + techArea(a, A, strip, ctys);
    if (S.pid === 'infrastructure') return head + infraArea(a, A, strip, ctys);
    if (S.pid === 'tourism') return head + tourArea(a, A, strip, ctys);
    if (S.pid === 'industrial') return head + indArea(a, A, strip, ctys);
    if (S.pid === 'energy') return head + enArea(a, A, strip, ctys);
    if (S.pid === 'professional') return head + proArea(a, A, strip, ctys);
    if (S.pid === 'public') return head + pubArea(a, A, strip, ctys);
    if (S.pid === 'finance') return head + finArea(a, A, strip, ctys);
    if (S.pid === 'health') return head + hlArea(a, A, strip, ctys);
    if (S.pid === 'research') return head + rsArea(a, A, strip, ctys);
    if (S.pid === 'cpi') return head + cpiArea(a, A, strip, ctys);
    if (S.pid === 'composite') return head + compArea(a, A, strip);
    const l = a.l;
    const comps = LAB_COMP.map(([ck, t]) => {
      const w = D.lab.weights[ck.slice(2)], share = l.pts > 0 ? l[ck] / l.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(l[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const ns = D.sec.labels, st = d3.sum(a.s), US = D.sec.us || (D.sec.us = (() => { const u = new Array(ns.length).fill(0); Object.values(D.sec.rows).forEach(v => v.forEach((x, i) => { u[i] += x; })); return u; })()), ut = d3.sum(US);
    const secs = st > 0 ? a.s.map((x, i) => [i, x]).sort((p, q) => q[1] - p[1]).slice(0, 6).map(([i, x]) => `<tr><td>${esc(ns[i])}</td><td class="n">${pc1(x / st)}</td><td class="n s">${f2((x / st) / (US[i] / ut))}× US</td></tr>`).join('')
      : '<tr><td class="s">No jobs by sector: QCEW reports none here, or suppresses every sector.</td></tr>';
    const rel = m.rel, relTxt = `${pc(rel)} of points measured in the area’s own counties${l.alloc > 0 ? `; ${pc(l.alloc / l.pts)} allocated from an OEWS area total` : ''}${l.fill > 0 ? `; ${pc(l.fill / l.pts)} from young-firm hires filled for suppressed QWI cells` : ''}. Jobs, pay and sectors are Economic Base’s (context); college students and jobs are Universities & Research’s.`;
    return head + `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Talent points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Size-adjusted (headline)</div><div class="v">${m.sa == null ? '—' : f2(m.sa) + '×'} <span class="small">expected for its population</span></div></div>
        <div><div class="k">Intensity (per resident 16–64)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Effective sectors</div><div class="v">${m.es == null ? '—' : f1(m.es)}</div></div>
        <div><div class="k">Covered jobs 2025</div><div class="v">${big(b.jobs)}</div></div>
        <div><div class="k">Average annual pay</div><div class="v">${m.pay ? '$' + f0(m.pay) : '—'}</div></div>
        <div><div class="k">Bachelor's or higher (25+)</div><div class="v">${m.ba == null ? '—' : pc(m.ba)}</div></div>
        <div><div class="k">Population 16–64</div><div class="v">${big(b.pop1664)}</div></div></div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${strip}
      <h3>Largest sectors by jobs</h3><table class="l"><tbody>${secs}</tbody></table>
      <p class="note">Commuting (jobs filled by residents, where residents work, commute regions and flows) is in <a href="#mobility-${lv}-${esc(k)}">Mobility & Land Use</a>.</p>${ctys}
      <h3>Reliability</h3><p class="note">${esc(relTxt)}</p>`;
  }

  function sbaPanel(n) {   // Stage F (2026-12-12): SBA small-business lending, context
    if (n.s7_n == null) return '';
    const T = D.fin.totals, f = v => v >= 1e9 ? '$' + f1(v / 1e9) + 'B' : v >= 1e6 ? '$' + f1(v / 1e6) + 'M' : '$' + f0(v), N = n.s7_n + n.s5_n;
    return `<h3>Small-business lending (SBA)</h3><div class="grid">
        <div><div class="k">SBA loans, FY2024–26</div><div class="v">${f0(N)} <span class="small">${n.pop > 0 ? f1(1e4 * N / n.pop) + ' per 10,000 residents · US ' + f1(1e4 * (T.s7_n + T.s5_n) / T.pop) : ''}</span></div></div>
        <div><div class="k">Amount approved</div><div class="v">${f(n.s7_amt + n.s5_amt)} <span class="small">${n.pop > 0 ? '$' + f0((n.s7_amt + n.s5_amt) / n.pop) + ' per resident · US $' + f0((T.s7_amt + T.s5_amt) / T.pop) : ''}</span></div></div>
        <div><div class="k">7(a) loans</div><div class="v">${f0(n.s7_n)} <span class="small">${f(n.s7_amt)}${n.s7_n >= 5 ? ' · ' + pc(n.s7_sm / n.s7_n) + ' at $150k or less' : ''}</span></div></div>
        <div><div class="k">504 loans</div><div class="v">${f0(n.s5_n)} <span class="small">${f(n.s5_amt)}</span></div></div></div>
      <p class="note">SBA 7(a) and 504 loans approved in fiscal years 2024–2026 (SBA FOIA loan files, as of September 30 2026), placed by the borrower’s ZIP code and shared to census tracts by residents; 504 amounts are the development company’s debenture. Context, not scored. Bank small-business lending (CRA) is not included: the FFIEC site refuses automated downloads.</p>`;
  }
  function finArea(a, A, strip, ctys) {
    const m = a.m, n = a.fi, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No finance data for this area.</p>';
    const comps = finComp().map(([ck, t]) => {
      const w = D.fin.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cset = new Set(a.cty);
    const hcs = (D.fdet.holding_companies || []).filter(r => inA(a, cset, 'finance.holding_companies', r[0], r[1]) >= 0.5).slice(0, 8);
    const htab = hcs.length ? `<h3>Largest banking organizations headquartered here</h3><table class="l"><tbody>${hcs.map(r => `<tr><td>${esc(r[0])}</td><td class="n">${money(r[2] * 1e6)}</td></tr>`).join('')}</tbody></table><p class="note">Bank assets (FDIC, June 2026) summed by holding company and placed at its headquarters. The component takes the square root per holding company.</p>` : '';
    const advs = (D.fdet.advisers || []).filter(r => inA(a, cset, 'finance.advisers', r[0], r[1]) >= 0.5).slice(0, 8);
    const atab = advs.length ? `<h3>Largest investment advisers based here</h3><table class="l"><tbody>${advs.map(r => `<tr><td>${esc(r[0])}</td><td class="n">${money(r[2] * 1e6)}</td></tr>`).join('')}</tbody></table><p class="note">Regulatory assets under management by main office (SEC Form ADV). The component takes the square root per adviser.</p>` : '';
    const cls = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]), ct = d3.sum(cls, c => c[1]);
    const mtab = cls.length ? `<h3>Finance mix</h3><table class="l"><tbody>${cls.map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${f0(v)}</td><td class="n s">${pc1(v / ct)}</td></tr>`).join('')}</tbody></table><p class="note">QCEW 2025 private jobs by finance subsector.</p>` : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Finance points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per job)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Finance and insurance jobs</div><div class="v">${f0(n.finjobs)}</div></div>
        <div><div class="k">Finance share of jobs</div><div class="v">${m.fsh == null ? '—' : pc1(m.fsh)}</div></div>
        <div><div class="k">Bank and credit union deposits (capped)</div><div class="v">${money(n.dep_capped * 1e6)}</div></div>
        <div><div class="k">Bank deposits as booked</div><div class="v">${money(n.dep_booked * 1e6)}</div></div>
        ${n.cu_dep != null ? `<div><div class="k">Credit union deposits</div><div class="v">${money(n.cu_dep * 1e6)}</div></div>` : ''}
        ${n.aum > 0 ? `<div><div class="k">Adviser assets under management</div><div class="v">${money(n.aum * 1e6)}</div></div>` : ''}
        <div><div class="k">Bank assets headquartered</div><div class="v">${money(n.hq_assets * 1e6)} <span class="small">context, not scored</span></div></div></div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${sbaPanel(n)}${gSection('finance', a)}${rgNote('finance', S.lv, a.k)}${strip}${mtab}${htab}${atab}${ctys}
      <h3>Reliability</h3><p class="note">${pc(m.rel)} of points from values reported for the area’s counties${n.fill > 0 ? `; ${pc(n.fill / n.pts)} from filled QCEW cells` : ''}. Deposits are capped at $2B per branch because national booking offices (card, online and industrial banks) book deposits gathered nationwide at one office; deposits as booked are shown for context. Bank headquarters are not scored: a holding company books its banks’ assets at its head office wherever the banks operate, and deposits already place the branches.</p>`;
  }
  // Housing: IRS county-to-county migration between areas at the current level (in = arriving at the selection, out = leaving it)
  function drawMFlows() {
    const L = D.mflo.levels[S.lv], C = centroids(S.lv);
    let pairs;
    if (S.sel) {
      const k = S.sel;
      pairs = [...L.pairs.filter(p => p[1] === k).slice(0, 15).map(p => [...p, 'in']), ...L.pairs.filter(p => p[0] === k).slice(0, 15).map(p => [...p, 'out'])];
    } else pairs = (allTiers() ? L.pairs : L.pairs.filter(p => passNode(p[0]) && passNode(p[1]))).slice(0, S.topN).map(p => [...p, 'in']);
    const mx = d3.max(pairs, p => p[2]) || 1, ws = d3.scaleSqrt([0, mx], [0, S.sel ? 7 : 6]);
    const dat = pairs.map(p => { const a = C.get(p[0]), b = C.get(p[1]); if (!a || !b) return null; return { p, d: arc(a, b), w: Math.max(0.6, ws(p[2])) }; }).filter(Boolean);
    gFl.selectAll('path').data(dat).join('path').attr('class', 'flow').attr('d', d => d.d)
      .attr('stroke', d => d.p[4] === 'out' ? css('--flow-out') : css('--flow-in')).attr('stroke-width', d => d.w / Math.sqrt(K))
      .on('mousemove', (e, d) => {
        const back = L.pairs.find(q => q[0] === d.p[1] && q[1] === d.p[0]);
        const t = $('#pvtip'); t.innerHTML = `<b>${esc(nameOf(S.lv, d.p[0], true))} → ${esc(nameOf(S.lv, d.p[1], true))}</b><div><span class="v">${f0(d.p[2])}</span> <span class="m">people moved (IRS, 2022–23)${back ? `; ${f0(back[2])} the other way` : ''}</span></div>`;
        t.style.display = 'block'; const r = $('#pvwrap').getBoundingClientRect(); t.style.left = Math.min(e.clientX - r.left + 14, r.width - 290) + 'px'; t.style.top = (e.clientY - r.top + 14) + 'px';
      }).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (e, d) => { e.stopPropagation(); const k = d.p[4] === 'out' ? d.p[1] : d.p[0]; if (isArea(k)) select(k); });
  }
  function migSection(a) {
    if (ATL(S.lv)) return `<h3>Migration</h3><p class="note">IRS migration flows are county to county: they are shown for counties, CBSAs, metropolitan divisions and CSAs, not for the atlas levels.</p>`;
    if (!D.mflo) return `<h3>Migration</h3><p class="note"><button type="button" class="lnk" id="pvloadmig">Load migration flows (IRS 2022–23)</button></p>`;
    const L = D.mflo.levels[S.lv], k = a.k, st = L.stats[k];
    if (!st) return '';
    const net = st[0] - st[1], nm = q => isArea(q) || S.lv === 'county' ? `<button type="button" class="lnk" data-k="${esc(q.replace(/^c(?=\d{5}$)/, ''))}"${q.startsWith('c') || S.lv === 'county' ? ' data-lv="county"' : ''}>${esc(nameOf(S.lv, q, true))}</button>` : esc(nameOf(S.lv, q, true));
    const ins = L.pairs.filter(p => p[1] === k).slice(0, 6), outs = L.pairs.filter(p => p[0] === k).slice(0, 6);
    const netw = {}; L.pairs.forEach(p => { if (p[1] === k) netw[p[0]] = (netw[p[0]] || 0) + p[2]; if (p[0] === k) netw[p[1]] = (netw[p[1]] || 0) - p[2]; });
    const nets = Object.entries(netw).sort((x, y) => y[1] - x[1]), gain = nets.filter(x => x[1] > 0).slice(0, 5), loss = nets.filter(x => x[1] < 0).slice(-5).reverse();
    const tb = (title, rows, f) => rows.length ? `<table class="l"><tbody><tr><td class="s">${title}</td><td></td></tr>${rows.map(r => `<tr><td>${nm(r[0])}</td><td class="n">${f(r)}</td></tr>`).join('')}</tbody></table>` : '';
    return `<h3>Migration (IRS 2022–23)</h3><div class="grid">
        <div><div class="k">Moved in from elsewhere in the US</div><div class="v">${big(st[0])}</div></div><div><div class="k">Moved out to elsewhere in the US</div><div class="v">${big(st[1])}</div></div>
        <div><div class="k">Net domestic</div><div class="v">${net > 0 ? '+' : net < 0 ? '−' : ''}${big(Math.abs(net))}${a.ho && a.ho.pop25 ? ` <span class="small">${pcs(net / a.ho.pop25)} of residents</span>` : ''}</div></div><div><div class="k">Arrived from abroad</div><div class="v">${big(st[2])} <span class="small">tax filers only</span></div></div></div>
      ${tb('Largest net gains from', gain, r => '+' + f0(r[1]))}${tb('Largest net losses to', loss, r => '−' + f0(-r[1]))}
      ${tb('Largest origins', ins.map(p => [p[0], p[2]]), r => f0(r[1]))}${tb('Largest destinations', outs.map(p => [p[1], p[2]]), r => f0(r[1]))}
      <p class="note">${esc(D.mflo.note)} Turn on <b>Migration flows</b> under Layers to map them.</p>`;
  }
  function clArea(a, A, strip, ctys) {
    const m = a.m, n = a.cl, T = D.cl.totals, H = D.cl.hazards, US = D.base._pop || (D.base._pop = Object.values(D.base.rows).reduce((s, v) => s + v[2], 0));
    if (!n) return '<p class="note">No climate and hazard data for this area.</p>';
    const cell = (k, v, sub) => `<div><div class="k">${k}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const hz = Object.keys(H).map(h => [H[h], n['eal_' + h], T['eal_' + h]]).filter(x => x[1] > 0).sort((x, y) => y[1] - x[1]).slice(0, 6);
    const deg = v => v == null ? null : f1(v) + '°F';
    return `<p class="note">Context layer: described, not scored.</p>
      <h3>Hazard risk</h3><div class="grid">
        ${cell('Risk score', m.risk == null ? null : f1(m.risk), 'national percentile' + (S.lv === 'county' ? '' : ', population-weighted'))}${cell('Expected annual loss', money(n.eal), m.ealpc == null ? '' : '$' + f0(m.ealpc) + ' per resident · US $' + f0(T.eal / US))}
        ${cell('Social vulnerability', m.sovi == null ? null : f1(m.sovi))}${cell('Community resilience', m.resl == null ? null : f1(m.resl))}
        <div style="grid-column:1/-1" class="small">FEMA’s risk score and its social vulnerability score (CDC/ATSDR’s index, which includes a racial and ethnic minority theme) are shown here as FEMA publishes them, but the atlas does not map or rank places by them; the maps use expected loss instead.</div>
        ${cell('Disaster declarations since 2000', m.decl == null ? null : f0(m.decl))}${cell('Homes in the floodplain', m.sfha == null ? null : pc1(m.sfha), m.nfipr == null ? (n.sfha_str > 0 ? '' : 'FEMA count missing') : pc(m.nfipr) + ' insured')}
        ${n.nfc_n != null ? cell('Flood insurance claims, 2000–25', f0(n.nfc_n), m.nfc == null ? '' : f1(m.nfc) + ' per 1,000 homes · ' + money(n.nfc_paid) + ' paid' + (T.hu ? ' · US ' + f1(1000 * T.nfc_n / T.hu) : '')) : ''}</div>
      ${hz.length ? `<table class="l"><tbody><tr><td class="s">Largest hazards (expected annual loss)</td><td></td><td class="n s">Share</td></tr>${hz.map(([nm, v]) => `<tr><td>${esc(nm)}</td><td class="n">${money(v)}</td><td class="n s">${pc(v / n.eal)}</td></tr>`).join('')}</tbody></table>` : ''}
      <h3>Climate</h3><div class="grid">
        ${cell('July average high', deg(m.jul))}${cell('January average low', deg(m.jan))}
        ${cell('Annual precipitation', m.pcp == null ? null : f1(m.pcp) + ' in')}${cell('Cooling · heating degree days', m.cdd == null ? null : f0(m.cdd) + ' · ' + f0(m.hdd))}
        ${cell('Recent warming', m.warm == null ? null : (m.warm >= 0 ? '+' : '−') + Math.abs(m.warm).toFixed(1) + '°F', '2016–25 vs 1991–2020')}</div>
      <p class="note">Sources: FEMA National Risk Index (December 2025) and OpenFEMA (NFIP policies; NFIP claims 2000–2025 by census tract); NOAA nClimDiv county series. Averages for larger areas are population-weighted; losses, claims and counts are summed. Air quality, emissions and the power mix are in <a href="#environment-${S.lv}-${esc(a.k)}">Environment & Nature</a>.</p>
      ${strip}${ctys}`;
  }
  function envArea(a, A, strip, ctys) {
    const m = a.m, n = a.ev, T = D.env.totals;
    if (!n) return '<p class="note">No environment data for this area.</p>';
    const cell = (k, v, sub) => `<div><div class="k">${k}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const us = (x, y, f) => y > 0 ? ' · US ' + f(x / y) : '', km = v => f0(v) + ' km²', l48 = n.lc_km2 > 0;
    return `<p class="note">Context layer: described, not scored.</p>
      <h3>Air and energy</h3><div class="grid">
        ${cell('Fine particles (PM2.5)', m.pm25 == null ? null : f1(m.pm25) + ' µg/m³', m.pm25 == null ? 'not modelled (Alaska, Hawaii)' : '2021–22 daily mean, modelled' + us(T.pm_w, T.pm_p, f1))}
        ${cell('Median air quality index', m.aqi == null ? null : f0(m.aqi), m.aqi == null ? 'no monitor' : (S.lv === 'county' ? '2025' : f0(n.aq_n) + ' monitored ' + (n.aq_n === 1 ? 'county' : 'counties')))}${cell('Unhealthy air days', m.usg == null ? null : f1(m.usg), 'sensitive groups or worse')}
        ${cell('Large-facility emissions', n.ghg > 0 ? f1(n.ghg / 1e6) + ' Mt CO₂e' : '—', m.ghgpc && n.ghg > 0 ? f1(m.ghgpc) + ' t per resident · ' + f0(n.ghg_n) + ' facilities' : '')}${cell('Power generation', n.gen > 0 ? f1(n.gen / 1e6) + ' TWh' : '—', n.gen > 0 ? pc(m.renw) + ' renewable · ' + pc(m.cfree) + ' carbon-free' : '')}</div>
      <h3>Pollution and water</h3><div class="grid">
        ${cell('Toxic releases', n.tri_lb > 0 ? (n.tri_lb >= 1e6 ? f1(n.tri_lb / 1e6) + 'M lb' : f0(n.tri_lb) + ' lb') : '0', f0(n.tri_n) + ' reporting ' + (n.tri_n === 1 ? 'facility' : 'facilities') + (m.tri != null ? ' · ' + f1(m.tri) + ' lb per resident' + us(T.tri_lb, T.pop, f1) : ''))}
        ${cell('Superfund (NPL) sites', f0(n.npl_n), 'final and proposed')}
        ${cell('On water systems with a health-based violation', m.hbv == null ? null : pc1(m.hbv), m.hbv == null ? 'no community water system matched' : '2025 · ' + f0(n.hbv_pop) + ' of ' + f0(n.cws_pop) + ' served' + us(T.hbv_pop, T.cws_pop, pc1) + (geoOn && (a.cty || [a.k]).some(u => window.AtlasGeo.isKeyed(u)) ? ' · county figures shared to pieces by population' : ''))}</div>
      <h3>Land and nature</h3><div class="grid">
        ${cell('Protected and public land', m.pad == null ? null : pc(m.pad), m.pad == null ? '' : km(n.pad_km2) + us(T.pad_km2, T.area_km2, pc))}${cell('Protected for nature (GAP 1–2)', m.pad12 == null ? null : pc1(m.pad12), m.pad12 == null ? '' : km(n.pad12_km2))}
        ${cell('Tree canopy', m.tcc == null ? null : pc(m.tcc), m.tcc == null ? 'lower 48 only' : '2025' + us(T.tcc_km2, T.tcc_base, pc))}
        ${l48 ? cell('Forest · wetland', pc(m.lfor) + ' · ' + pc1(m.lwet), 'of land area') + cell('Cropland and pasture · developed', pc(m.lag) + ' · ' + pc(m.ldev), 'of land area') + cell('Shrub, grassland and barren', pc(m.lopen), km(n.lc_km2) + ' of land measured') : cell('Land cover', null, 'lower 48 only')}</div>
      <p class="note">Sources: CDC/EPA downscaler PM2.5 by tract (2021–22); EPA AirData 2025, GHGRP 2023, TRI 2024, SEMS (NPL) and SDWIS (2025 violations); EIA-923 2025; USGS PAD-US 4.0; Annual NLCD 2025 land cover and USFS tree canopy 2025, read at 120 m. Averages for larger areas are population-weighted; emissions, releases, land and generation are summed. Hazards and climate are in <a href="#climate-${S.lv}-${esc(a.k)}">Climate & Hazards</a>.</p>
      ${strip}${ctys}`;
  }
  function glbArea(a, A, strip, ctys) {
    const m = a.m, n = a.gl, T = D.glb.totals;
    if (!n) return '<p class="note">No global connections data for this area.</p>';
    const cell = (k, v, sub) => `<div><div class="k">${k}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const us = (x, y, f) => y > 0 ? ' · US ' + f(x / y) : '';
    return `<p class="note">Context layer: described, not scored.</p>
      <h3>International air travel</h3><div class="grid">
        ${cell('International air passengers', n.ipax > 0 ? (n.ipax >= 1e6 ? f1(n.ipax / 1e6) + 'M' : f0(n.ipax)) : '0', n.ipax > 0 ? '2025 · ' + f0(n.n_iair) + ' ' + (n.n_iair === 1 ? 'airport' : 'airports') + ' · ' + f2(m.ipaxpc) + ' per resident' + us(T.ipax, T.pop, f2) : 'no airport with international flights in 2025')}
        ${n.ipax > 0 ? cell('Outbound · inbound', (n.ipax_out >= 1e6 ? f1(n.ipax_out / 1e6) + 'M' : f0(n.ipax_out)) + ' · ' + (n.ipax_in >= 1e6 ? f1(n.ipax_in / 1e6) + 'M' : f0(n.ipax_in)), 'passengers leaving · arriving') : ''}</div>
      <h3>International students</h3><div class="grid">
        ${cell('International students', f0(n.istu), n.stu > 0 ? pc1(m.istus) + ' of ' + f0(n.stu) + ' students' + us(T.istu, T.stu, pc1) : 'no college or university')}
        ${cell('Per 1,000 residents', m.istupc == null ? null : f1(m.istupc), 'US ' + f1(1000 * T.istu / T.pop))}</div>
      <p class="note">Sources: BTS T-100 segment summary by origin airport, 2025 (U.S. and foreign airlines, international flights); FAA airport coordinates; IPEDS 12-month enrollment 2023–24 (U.S. nonresident students, all levels) and campus coordinates. Airports and campuses count where they are, not where travellers and students live. Foreign-born residents are in <a href="#people-${S.lv}-${esc(a.k)}">People &amp; Migration</a>.</p>
      ${strip}${ctys}`;
  }
  const REL_TR = [['Evangelical Protestant', 'rel_evan'], ['Catholic', 'rel_cath'], ['Mainline Protestant', 'rel_mprt'], ['Black Protestant', 'rel_bprt'], ['Latter-day Saints', 'rel_lds'], ['Orthodox Christian', 'rel_orth'], ['Jewish', 'rel_jew'], ['Muslim', 'rel_mus'], ['Other groups', 'rel_oth']];
  function polArea(a, A, strip, ctys) {
    const m = a.m, n = a.po, T = D.pol.totals;
    if (!n) return '<p class="note">No election data for this area.</p>';
    const cell = (k, v, sub) => `<div><div class="k">${k}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const r = (x, y) => y > 0 ? x / y : null, usM = y => vote1(r(T['d' + y] - T['r' + y], T['t' + y]));
    const yr = (y, dn, rn) => n['t' + y] > 0 ? cell(`20${y}: ${dn} · ${rn}`, pc1(n['d' + y] / n['t' + y]) + ' · ' + pc1(n['r' + y] / n['t' + y]), vote1(m['mg' + y]) + ' · US ' + usM(y) + ' · ' + f0(n['t' + y]) + ' votes') : cell(`20${y}`, null, 'no precinct results');
    return `<p class="note">Context layer: described, not scored.</p>
      <h3>Presidential vote</h3><div class="grid">
        ${yr('24', 'Harris', 'Trump')}${yr('20', 'Biden', 'Trump')}${yr('16', 'Clinton', 'Trump')}
        ${cell('Swing', m.sw24 == null ? null : vote1(m.sw24) + ' <span class="small">2020–24</span>', m.sw20 == null ? '' : vote1(m.sw20) + ' 2016–20')}
        ${cell('Turnout', m.to24 == null ? (m.to20 == null ? null : pc(m.to20) + ' <span class="small">2020</span>') : pc(m.to24), (m.to24 != null && m.to20 != null ? pc(m.to20) + ' in 2020 · ' : '') + f0(n.cvap) + ' citizens 18+')}</div>
      <p class="note">Sources: Voting and Election Science Team precinct results 2016 and 2020 (Harvard Dataverse); New York Times 2024 precinct results (credit: “2024 Precinct-Level Election Results,” The New York Times); Census CVAP 2020–24. Precinct votes are placed in census tracts by overlap and citizens of voting age, so pieces and subareas add up from their tracts.${n.rel_adh > 0 ? ` Religious traditions here are in <a href="#religion-${S.lv}-${esc(a.k)}">Religion</a>.` : ''}</p>
      ${strip}${ctys}`;
  }
  function relArea(a, A, strip, ctys) {
    const m = a.m, n = a.po, T = D.pol.totals;
    if (!n || !(n.rel_adh > 0)) return '<p class="note">No religion data for this area.</p>';
    const cell = (k, v, sub) => `<div><div class="k">${k}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const keyed = geoOn && (a.cty || [a.k]).some(u => window.AtlasGeo.isKeyed(u));
    const tr = REL_TR.map(([nm, f]) => [nm, n[f], f]).filter(x => x[1] > 0).sort((x, y) => y[1] - x[1]);
    return `<p class="note">Context layer: described, not scored.</p>
      <h3>Religion (2020)</h3><div class="grid">${cell('Religious adherents', pc(m.adh) + ' <span class="small">of residents</span>', 'US ' + pc(T.rel_adh / T.pop) + (keyed ? ' · county rates shared to pieces' : ''))}${cell('Congregations', f0(n.rel_cng), f1(m.cngpc) + ' per 10,000 residents')}</div>
      <table class="l"><tbody><tr><td class="s">Tradition</td><td class="n s">Share of residents</td><td class="n s">US</td></tr>${tr.map(([nm, v, f]) => `<tr><td>${esc(nm)}</td><td class="n">${pc1(v / n.pop)}</td><td class="n s">${pc1(T[f] / T.pop)}</td></tr>`).join('')}</tbody></table>
      <p class="note">Source: U.S. Religion Census 2020 (ASARB), downloaded from the Association of Religion Data Archives. County figures, shared to census tracts by population, so pieces and subareas carry their county’s rates. Presidential votes here are in <a href="#politics-${S.lv}-${esc(a.k)}">Politics</a>.</p>
      ${strip}${ctys}`;
  }
  // Generic flows (Finance deposit control, Public sector contracts, Health patients): one data file per pillar, pairs [from, to, value]
  const GFL = {
    tourism: { lab: 'Visitor flows', what: 'air trips', fmt: v => f0(v), arrow: 'travellers from the first fly to the second (first leg of each domestic itinerary)', noLocal: true,
      inL: 'Air visitors arriving from elsewhere', outL: 'Residents flying elsewhere', allL: 'Air trips: home airport → destination (BTS ticket sample)',
      st: ['Air trips arriving', 'Air trips by residents', 'Net arriving'], inT: 'Where air visitors come from', outT: 'Where residents fly to', title: 'Air visitor flows (BTS, 2024 Q3 – 2025 Q2)' },
    energy: { lab: 'Power plant control', what: 'MW of capacity', fmt: v => f0(v) + ' MW', arrow: 'operators based in the first run power plants in the second',
      inL: 'Capacity here run by operators based elsewhere', outL: 'Capacity elsewhere run by operators based here', allL: 'Generating capacity: operator’s address → plant',
      st: ['Capacity here, operators based elsewhere', 'Capacity elsewhere, operators based here', 'Capacity here, operators based here'], inT: 'Where outside operators are based', outT: 'Where operators based here run plants', title: 'Power plant control (EIA-860, 2025)', bankT: 'Largest outside operators here' },
    finance: { lab: 'Deposit control', what: 'deposits', fmt: v => money(v * 1e6), arrow: 'banks headquartered in the first hold deposits at branches in the second',
      inL: 'Deposits held here by banks headquartered elsewhere', outL: 'Deposits elsewhere held by banks headquartered here', allL: 'Deposits: bank headquarters → branches',
      st: ['Held here by banks based elsewhere', 'Held elsewhere by banks based here', 'Held here by banks based here'], inT: 'Largest headquarters of outside banks', outT: 'Where banks based here hold deposits', title: 'Deposit control (FDIC, June 2025)' },
    public: { lab: 'Contract flows', what: 'contract dollars', fmt: v => money(v * 1e6), arrow: 'contractors based in the first perform federal contract work in the second',
      inL: 'Contract work here by contractors based elsewhere', outL: 'Contract work elsewhere by contractors based here', allL: 'Federal contracts: contractor’s location → place of performance',
      st: ['Work here by contractors based elsewhere', 'Work elsewhere by contractors based here', 'Work here by contractors based here'], inT: 'Where outside contractors are based', outT: 'Where contractors based here work', title: 'Federal contract flows (USAspending, FY2025)' },
    health: { lab: 'Patient flows', what: 'inpatient cases', fmt: v => f0(v), arrow: 'Medicare inpatient cases: patients living in the first treated at hospitals in the second',
      inL: 'Patients coming here from elsewhere', outL: 'Residents treated elsewhere', allL: 'Medicare inpatients: home → hospital',
      st: ['Cases here, patients from elsewhere', 'Cases elsewhere, residents of here', 'Cases here, residents of here'], inT: 'Where patients come from', outT: 'Where residents go for care', title: 'Patient flows (CMS, 2025)' },
    // undirected (2026-12-01): each pair once; an area's partners are the areas on either side
    research: { lab: 'Research collaboration', what: 'co-authorship links', fmt: v => f0(v), arrow: 'works shared by research institutions in the two areas, 2021–2025', sym: true,
      st: ['Links with other areas', '', 'Links inside the area'], inT: 'Largest collaborating areas', title: 'Research collaboration (OpenAlex, 2021–2025)' },
  };
  async function ensureGFlows(pid) { if (!D.gfl) D.gfl = {}; if (!D.gfl[pid]) { const rp = window.Atlas.reg.pillars.find(p => p.id === pid); D.gfl[pid] = await getJSON(rp.files.flows); } }
  function drawGFlows(pid) {
    const G = GFL[pid], F = D.gfl[pid], L = F.levels[S.lv], C = centroids(S.lv);
    let pairs;
    if (S.sel && G.sym) { const k = S.sel; pairs = L.pairs.filter(p => p[0] === k || p[1] === k).slice(0, 25).map(p => (p[0] === k ? [p[1], p[0], p[2]] : [...p]).concat('in')); }
    else if (S.sel) { const k = S.sel; pairs = [...L.pairs.filter(p => p[1] === k).slice(0, 15).map(p => [...p, 'in']), ...L.pairs.filter(p => p[0] === k).slice(0, 15).map(p => [...p, 'out'])]; }
    else pairs = (allTiers() ? L.pairs : L.pairs.filter(p => passNode(p[0]) && passNode(p[1]))).slice(0, S.topN).map(p => [...p, 'in']);
    const mx = d3.max(pairs, p => p[2]) || 1, ws = d3.scaleSqrt([0, mx], [0, S.sel ? 7 : 6]);
    const dat = pairs.map(p => { const a = C.get(p[0]), b = C.get(p[1]); if (!a || !b) return null; return { p, d: arc(a, b), w: Math.max(0.6, ws(p[2])) }; }).filter(Boolean);
    gFl.selectAll('path').data(dat).join('path').attr('class', 'flow').attr('d', d => d.d)
      .attr('stroke', d => d.p[d.p.length - 1] === 'out' ? css('--flow-out') : css('--flow-in')).attr('stroke-width', d => d.w / Math.sqrt(K))
      .on('mousemove', (e, d) => {
        const t = $('#pvtip'); t.innerHTML = `<b>${esc(nameOf(S.lv, d.p[0], true))} ${G.sym ? '↔' : '→'} ${esc(nameOf(S.lv, d.p[1], true))}</b><div><span class="v">${G.fmt(d.p[2])}</span> <span class="m">${esc(G.what)}: ${esc(G.arrow)}</span></div>`;
        t.style.display = 'block'; const r = $('#pvwrap').getBoundingClientRect(); t.style.left = Math.min(e.clientX - r.left + 14, r.width - 290) + 'px'; t.style.top = (e.clientY - r.top + 14) + 'px';
      }).on('mouseleave', () => { $('#pvtip').style.display = 'none'; })
      .on('click', (e, d) => { e.stopPropagation(); const k = d.p[d.p.length - 1] === 'out' ? d.p[1] : d.p[0]; if (isArea(k)) select(k); });
  }
  function gSection(pid, a) {
    const G = GFL[pid]; if (!G) return '';
    const rp = window.Atlas.reg.pillars.find(p => p.id === pid); if (!rp || !rp.files || !rp.files.flows) return '';
    if (ATL(S.lv)) return `<h3>${esc(G.title)}</h3><p class="note">${esc(G.lab)} are built for counties, CBSAs, metropolitan divisions and CSAs, not for the atlas levels: switch the level to see them.</p>`;
    if (!D.gfl || !D.gfl[pid]) return `<h3>${esc(G.title)}</h3><p class="note"><button type="button" class="lnk" data-loadg="${pid}">Load ${esc(G.lab.toLowerCase())}</button></p>`;
    const F = D.gfl[pid], L = F.levels[S.lv], k = a.k, st = L.stats[k];
    if (!st) return `<h3>${esc(G.title)}</h3><p class="note">No flows recorded for this area.</p>`;
    const nm = q => isArea(q) || S.lv === 'county' ? `<button type="button" class="lnk" data-k="${esc(q.replace(/^c(?=\d{5}$)/, ''))}"${q.startsWith('c') || S.lv === 'county' ? ' data-lv="county"' : ''}>${esc(nameOf(S.lv, q, true))}</button>` : esc(nameOf(S.lv, q, true));
    if (G.sym) {   // undirected: one list of partners
      const ps = L.pairs.filter(p => p[0] === k || p[1] === k).slice(0, 8).map(p => [p[0] === k ? p[1] : p[0], p[2]]), tt = st[0] + st[2];
      return `<h3>${esc(G.title)}</h3><div class="grid">
          <div><div class="k">${esc(G.st[0])}</div><div class="v">${G.fmt(st[0])}${tt > 0 ? ` <span class="small">${pc(st[0] / tt)} of the area’s links</span>` : ''}</div></div>
          <div><div class="k">${esc(G.st[2])}</div><div class="v">${G.fmt(st[2])}</div></div></div>
        ${ps.length ? `<table class="l"><tbody><tr><td class="s">${esc(G.inT)}</td><td></td></tr>${ps.map(r => `<tr><td>${nm(r[0])}</td><td class="n">${G.fmt(r[1])}</td></tr>`).join('')}</tbody></table>` : ''}
        <p class="note">${esc(F.note)} Turn on <b>${esc(G.lab)}</b> under Layers to map them.</p>`;
    }
    const ins = L.pairs.filter(p => p[1] === k).slice(0, 6), outs = L.pairs.filter(p => p[0] === k).slice(0, 6), tot = G.noLocal ? 0 : st[0] + st[2];
    const tb = (title, rows) => rows.length ? `<table class="l"><tbody><tr><td class="s">${title}</td><td></td></tr>${rows.map(r => `<tr><td>${nm(r[0])}</td><td class="n">${G.fmt(r[1])}</td></tr>`).join('')}</tbody></table>` : '';
    const banks = L.banks && L.banks[k] ? `<table class="l"><tbody><tr><td class="s">${esc(G.bankT || 'Largest outside banking organizations here')}</td><td></td></tr>${L.banks[k].map(b => `<tr><td>${esc(b[0])}</td><td class="n">${G.fmt(b[1])}</td></tr>`).join('')}</tbody></table>` : '';
    return `<h3>${esc(G.title)}</h3><div class="grid">
        <div><div class="k">${esc(G.st[0])}</div><div class="v">${G.fmt(st[0])}${tot > 0 ? ` <span class="small">${pc(st[0] / tot)} of the area’s total</span>` : ''}</div></div>
        <div><div class="k">${esc(G.st[1])}</div><div class="v">${G.fmt(st[1])}</div></div>
        <div><div class="k">${esc(G.st[2])}</div><div class="v">${G.noLocal && st[2] > 0 ? '+' : ''}${G.noLocal && st[2] < 0 ? '−' + G.fmt(-st[2]) : G.fmt(st[2])}</div></div></div>
      ${banks}${tb(G.inT, ins.map(p => [p[0], p[2]]))}${tb(G.outT, outs.map(p => [p[1], p[2]]))}
      <p class="note">${esc(F.note)} Turn on <b>${esc(G.lab)}</b> under Layers to map them.</p>`;
  }
  // ---- cross-pillar indices: computed from the other pillars' values at the same level; scores are mean percentiles among areas at that level
  function indexMap(lv) {
    if (!D.lab || !D.ho || !D.cl || !D.base) { const e = new Map(); e._nat = { NP: 0, NJ: 0 }; e._empty = true; return e; }
    const L = agg('labor', lv), H = agg('housing', lv), Cl = agg('climate', lv), B = agg('base', lv);
    const CR = D.ixin ? D.ixin.core : D.core;
    const CORE = new Map(); if (CR) { const src = lv === 'div' ? (CR.divs || []).concat(CR.metros || []) : lv === 'csa' ? (CR.csas || []).concat(CR.metros || []) : lv === 'cbsa' ? (CR.metros || []) : []; src.forEach(r => { if (!CORE.has(r.c)) CORE.set(r.c, r); }); }
    const MS = (D.mflo && D.mflo.levels[lv] ? D.mflo.levels[lv].stats : D.ixin && D.ixin.mstats[lv]) || {};
    const rows = new Map();
    for (const a of B.list) {
      if (!a.k) continue;
      const l = (L.map.get(a.k) || { m: {} }).m, h = (H.map.get(a.k) || { m: {} }).m, c = (Cl.map.get(a.k) || { m: {} }).m, b = a.m, co = CORE.get(a.k), st = MS[a.k];
      const pop = a.b.pop;
      rows.set(a.k, { pov: h.pov, pay: l.pay, rpp: b.rpp, rent: h.rentm, inc: h.inc, es: l.es, ba: l.ba, a2544: h.a2544, nm: st && pop > 0 ? (st[0] - st[1]) / pop : null,
        ealpc: c.ealpc, sovi: c.sovi, resl: c.resl, pch: h.pch, jg6: b.jg6, hpi5: h.hpi5, lcs: co && co.cp >= 1 ? co.lcs : null, bs: co && co.cp >= 1 ? co.bs : null, lc: co && co.cp >= 1 ? co.lc : null, big: a.b.pop1664 >= 2000 });
    }
    const pct = (key, sign) => { const v = [...rows.values()].filter(r => r.big && r[key] != null && isFinite(r[key])).map(r => sign * r[key]).sort(d3.ascending), n = v.length;
      return x => x == null || !isFinite(x) || !n ? null : d3.bisectLeft(v, sign * x) / Math.max(1, n - 1); };
    const P = { nm: pct('nm', 1), a2544: pct('a2544', 1), ba: pct('ba', 1), es: pct('es', 1), eal: pct('ealpc', -1), pov: pct('pov', -1), resl: pct('resl', 1), lcs: pct('lcs', 1), esc: pct('es', -1), bs: pct('bs', 1), hpi: pct('hpi5', 1) };
    const mean = xs => { const v = xs.filter(x => x != null); return v.length >= Math.ceil(xs.length / 2) ? 100 * d3.mean(v) : null; };
    const nat = agg('housing', 'county').list.reduce((o, a) => { if (a.ho) { o.p20 += a.ho.pop20; o.p25 += a.ho.pop25; } return o; }, { p20: 0, p25: 0 });
    const NP = nat.p25 / nat.p20 - 1, BB = D.base.rows, bf = D.base.fields, NJ = (() => { let j19 = 0, j25 = 0; for (const v of Object.values(BB)) { j19 += v[bf.indexOf('jobs19')] || 0; j25 += v[bf.indexOf('jobs25')] || 0; } return j25 / j19 - 1; })();
    const out = new Map();
    for (const [k, r] of rows) {
      const m = {};
      m.inc = r.inc; m.rinc = r.inc && r.rpp ? r.inc / (r.rpp / 100) : null;
      m.rpay = r.pay && r.rpp ? r.pay / (r.rpp / 100) : null; m.rentsh = r.rent && r.inc ? 12 * r.rent / r.inc : null; m.payrent = r.pay && r.rent ? r.pay / (12 * r.rent) : null;
      m.nm = r.nm; m.talent = r.nm == null && ATL(lv) ? null : mean([P.nm(r.nm), P.a2544(r.a2544), P.ba(r.ba)]);   // atlas levels: no IRS migration, so no score from 2 of 3 inputs
      m.resil = mean([P.es(r.es), P.eal(r.ealpc), P.pov(r.pov), P.resl(r.resl)]);
      m.conc = mean([P.esc(r.es), P.lcs(r.lcs), P.bs(r.bs)]); m.lcs = r.lcs; m.bs = r.bs; m.lc = r.lc;
      const pg = r.pch, jg = r.jg6, hp = P.hpi(r.hpi5);
      m.gq = pg == null || jg == null ? null : pg < 0 && jg < 0 ? 5 : hp != null && hp >= 0.75 && jg < NJ ? 3 : pg - jg >= 0.03 && pg > NP ? 2 : jg >= NJ + 0.03 && jg >= pg ? 1 : pg > NP && jg > NJ ? 0 : 4;
      m.pg = pg; m.jg = jg; m.hp5 = r.hpi5;
      m._p = { nm: P.nm(r.nm), a2544: P.a2544(r.a2544), ba: P.ba(r.ba), es: P.es(r.es), eal: P.eal(r.ealpc), pov: P.pov(r.pov), resl: P.resl(r.resl), esc: P.esc(r.es), lcs: P.lcs(r.lcs), bs: P.bs(r.bs) };
      m._r = r;
      out.set(k, m);
    }
    out._nat = { NP, NJ };
    return out;
  }
  function ixArea(a, A, strip, ctys) {
    const m = a.m, P = m._p || {}, r = m._r || {};
    const cell = (k, v, sub) => `<div><div class="k">${k}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const pr = x => x == null ? '—' : f0(100 * x);
    const comp = (rows) => `<table class="l"><tbody><tr><td class="s">Component</td><td class="n s">Value</td><td class="n s">Percentile</td></tr>${rows.map(([n, v, q]) => `<tr><td>${esc(n)}</td><td class="n">${v}</td><td class="n">${pr(q)}</td></tr>`).join('')}</tbody></table>`;
    const fv = (x, f) => x == null || !isFinite(x) ? '—' : f(x);
    const T = D.oc ? D.oc.totals : {}, us = (x, y) => T[y] > 0 ? T[x] / T[y] : null, usv = (x, f) => x == null ? '' : 'US ' + f(x);
    const OV = { indices: 'Prosperity', opportunity: 'Opportunity', wellbeing: 'Health & Resilience' };
    const others = `<p class="note">${Object.entries(OV).filter(([id]) => id !== S.pid).map(([id, t]) => `<a href="#${id}-${S.lv}-${esc(a.k)}">${t}</a>`).join(' · ')} · settlement and USDA county types in <a href="#people-${S.lv}-${esc(a.k)}">People & Migration</a></p>`;
    const head0 = `<p class="note">Outcomes layer: rates and medians for residents, described, not scored.</p>`;
    const xnote = `<p class="note">Cross-pillar indices: built from the other pillars. Percentiles are among ${esc(LVL[S.lv])} at this level with 2,000+ residents aged 16–64.</p>`;
    const srcN = `<p class="note">ACS 2020–24 rates summed from tracts; adult health: CDC PLACES 2025 model-based tract estimates (Pennsylvania and Kentucky: 2024 release), weighted by adults; life expectancy: deaths 2021–23 (NCHS via County Health Rankings), the tract pattern from CDC USALEEP 2010–15; upward mobility: Opportunity Atlas, children born 1978–83 whose parents were at the 25th percentile, their income rank at 31–37.</p>`;
    if (S.pid === 'opportunity') return `${head0}
      <h3>Work and education</h3><div class="grid">${cell('Prime-age employment (25–54)', fv(m.pemp, pc1), usv(us('pa_emp', 'pa_pop'), pc1))}${cell('Labour force participation', fv(m.lfp, pc1), usv(us('lf', 'p16'), pc1))}
        ${cell('Unemployment rate', fv(m.unemp, pc1), usv(us('unemp', 'clf'), pc1))}${cell('Teens not in school or work (16–19)', fv(m.idle, pc1), usv(us('y_idle', 'y_pop'), pc1))}${cell('Bachelor’s or higher (25+)', fv(m.bach, pc1), usv(us('ba', 'p25'), pc1))}</div>
      <h3>Upward mobility</h3><div class="grid">${cell('Upward mobility', fv(m.mob, f1), usv(us('mob_s', 'mob_w'), f1) + (m.mob != null ? ' · rank of 100' : ''))}${cell('Economic connectedness', fv(m.ec, f2), usv(us('ec_s', 'ec_w'), f2))}</div>
      ${xnote}
      <h3>Talent attraction · ${m.talent == null ? '—' : f0(m.talent)}</h3>${ATL(S.lv) ? '<p class="note">Not scored at atlas levels: its migration input (IRS county-to-county flows) has no figures for county pieces, districts or sub-metros, and a score from the other two inputs alone would not mean the same thing.</p>' : ''}${comp([['Net domestic migration per resident (IRS 2022–23)', fv(r.nm, pcs), P.nm], ['Share aged 25–44', fv(r.a2544, pc1), P.a2544], ["Bachelor's or higher, adults 25+", fv(r.ba, pc), P.ba]])}
      ${srcN}${others}${strip}${ctys}`;
    if (S.pid === 'wellbeing') return `${head0}
      <h3>Life expectancy and insurance</h3><div class="grid">${cell('Life expectancy at birth', fv(m.le, x => f1(x) + ' years'), usv(us('le_s', 'le_w'), f1))}${cell('Without health insurance', fv(m.unins, pc1), usv(us('unins', 'ins_u'), pc1))}</div>
      <h3>Premature and preventable deaths <span class="small">county figures</span></h3><div class="grid">${cell('Years of life lost before 75 (per 100k)', fv(m.ypll, f0), usv(us('pd_s', 'pd_w'), f0))}${cell('Drug overdose deaths (per 100k)', fv(m.od, f1), usv(us('od_s', 'od_w'), f1))}${cell('Suicides (per 100k)', fv(m.sui, f1), usv(us('su_s', 'su_w'), f1))}</div>
      <h3>Food access</h3><div class="grid">${cell('Low food access', fv(m.lfa, pc1), usv(us('fa_la', 'fa_pop'), pc1))}${m.hpsa != null ? cell('In a primary-care shortage area', fv(m.hpsa, pc), usv(us('hp_in', 'hp_pop'), pc)) : ''}</div>
      ${m.svi1 != null ? `<h3>Social vulnerability (CDC/ATSDR SVI 2022)</h3><div class="grid">${cell('Socioeconomic status', fv(m.svi1, v => f0(100 * v)), usv(us('svi1_s', 'svi_w'), v => f0(100 * v)))}${cell('Household characteristics', fv(m.svi2, v => f0(100 * v)), usv(us('svi2_s', 'svi_w'), v => f0(100 * v)))}${cell('Housing type and transportation', fv(m.svi4, v => f0(100 * v)), usv(us('svi4_s', 'svi_w'), v => f0(100 * v)))}</div>
      <p class="note">National tract percentiles (0 = least vulnerable, 100 = most), averaged by residents. The index’s racial and ethnic minority theme and its overall rank are not shown.</p>` : ''}
      <h3>Adult health (CDC PLACES)</h3><div class="grid">${cell('Obesity', fv(m.obes, pc1), usv(us('pl_obes', 'pl_ad'), pc1))}${cell('Diabetes', fv(m.diab, pc1), usv(us('pl_diab', 'pl_ad'), pc1))}${cell('Current smoking', fv(m.smok, pc1), usv(us('pl_smok', 'pl_ad'), pc1))}${cell('Frequent mental distress', fv(m.mhlth, pc1), usv(us('pl_mhlth', 'pl_ad'), pc1))}${cell('Depression', fv(m.dep, pc1), usv(us('pl_dep', 'pl_ad'), pc1))}${cell('Fair or poor health', fv(m.ghlth, pc1), usv(us('pl_ghlth', 'pl_ad'), pc1))}</div>
      ${xnote}
      <h3>Resilience · ${m.resil == null ? '—' : f0(m.resil)}</h3>${comp([['Economic diversity (effective sectors)', fv(r.es, f1), P.es], ['Hazard loss per resident (lower is better)', fv(r.ealpc, x => '$' + f0(x)), P.eal], ['Poverty rate (lower is better)', fv(r.pov, pc1), P.pov], ['Community resilience', fv(r.resl, f1), P.resl]])}
      <h3>Growth pattern · ${m.gq == null ? '—' : esc(GQ[m.gq][0])}</h3><div class="grid">${cell('Population 2020–25', fv(m.pg, pcs))}${cell('Jobs 2019–25', fv(m.jg, pcs))}${cell('Home prices 2020–25', fv(m.hp5, pcs))}</div>
      <h3>Concentration risk · ${m.conc == null ? '—' : f0(m.conc)}</h3>${comp([['Sector concentration (fewer effective sectors)', fv(r.es, f1), P.esc], ['Largest company’s share of Corporate Power' + (m.lc ? ' (' + m.lc + ')' : ''), fv(r.lcs, pc), P.lcs], ['Corporate activity run from elsewhere', fv(r.bs, pc), P.bs]])}
      ${srcN}${others}${strip}${ctys}`;
    return `${head0}
      <h3>Income and poverty</h3><div class="grid">${cell('Real median household income', fv(m.rinc, x => '$' + f0(x)), m.inc ? '$' + f0(m.inc) + ' nominal' : '')}${cell('Real income per resident', fv(m.rpc, x => '$' + f0(x)))}
        ${cell('Poverty rate', fv(m.pov, pc1), usv(us('pov', 'pov_u'), pc1))}${cell('Child poverty rate', fv(m.kpov, pc1), usv(us('kpov', 'kpov_u'), pc1))}${cell('Transfer share of income', fv(m.trsh, pc1), usv(us('trans', 'pi'), pc1))}${cell('Rent-burdened renters', fv(m.rburd, pc), usv(us('burd', 'rent_u'), pc))}${cell('Cost-burdened homeowners', fv(m.oburd, pc), usv(us('oburd', 'own_u'), pc))}
        ${cell('Income inequality (Gini)', fv(m.gini, x => x.toFixed(3)))}${cell('Households under $25k', fv(m.lt25, pc1), usv(us('lt25', 'hh_u'), pc1))}${cell('Households at $200k+', fv(m.ge200, pc1), usv(us('ge200', 'hh_u'), pc1))}</div>
      <h3>Affordability-adjusted pay</h3><div class="grid">${cell('Real average pay', fv(m.rpay, x => '$' + f0(x)), r.pay ? '$' + f0(r.pay) + ' nominal · prices ' + fv(r.rpp, f1) : '')}${cell('Pay ÷ annual rent', fv(m.payrent, x => f1(x) + '×'))}${cell('Rent share of income', fv(m.rentsh, pc))}</div>
      ${srcN}${others}${strip}${ctys}`;
  }
  function hoNat() {
    if (D.hoN) return D.hoN;
    const o = {}; for (const v of Object.values(D.ho.rows)) D.ho.fields.forEach((x, i) => { if (D.ho.additive.includes(x)) o[x] = (o[x] || 0) + v[i]; });
    return (D.hoN = o);
  }
  function hoArea(a, A, strip, ctys) {
    const m = a.m, n = a.ho, U = D.hol.us, N = hoNat();
    if (!n) return '<p class="note">No housing data for this area.</p>';
    const cell = (k, v, sub) => `<div><div class="k">${k}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const P = v => v == null ? null : pcs(v);
    const lab = S.lv === 'county' ? 'the county’s own published medians' : 'ACS medians published for this area';
    return `<p class="note">Context layer: described, not scored. Growth, age, origin and migration are in <a href="#people-${S.lv}-${esc(a.k)}">People & Migration</a>.</p>
      <h3>Cost</h3><div class="grid">
        ${cell('Median home value', m.val == null ? null : '$' + f0(m.val), m.vti == null ? '' : f1(m.vti) + '× income')}${cell('Median gross rent', m.rentm == null ? null : '$' + f0(m.rentm), 'US $' + f0(U.med_rent))}
        ${cell('Rent-burdened renters', m.burd == null ? null : pc(m.burd), 'US ' + pc(N.burd / N.burd_u))}${cell('Median household income', m.inc == null ? null : '$' + f0(m.inc), 'US $' + f0(U.med_inc))}</div>
      <h3>Tenure and supply</h3><div class="grid">
        ${cell('Homeownership', m.ownr == null ? null : pc(m.ownr), 'US ' + pc(N.own / (N.own + N.rent)))}${cell('Vacancy', m.vac == null ? null : pc1(m.vac))}
        ${cell('Units permitted 2025', big(n.permits), m.prm == null ? '' : f1(m.prm) + ' per 1,000 residents')}${cell('Apartment share of permits', m.prm5 == null ? null : pc(m.prm5))}
        ${cell('Home prices since 2020', P(m.hpi5), m.hpi1 == null ? '' : pcs(m.hpi1) + ' in 2024–25')}</div>
      ${n.hm_app != null ? `<h3>Home-purchase lending, 2024 (HMDA)</h3><div class="grid">${cell('Purchase loans', big(Math.round(n.hm_orig)), m.hmo == null ? '' : f1(m.hmo) + ' per 1,000 households' + (N.hh ? ' · US ' + f1(1000 * N.hm_orig / N.hh) : ''))}
        ${cell('Denial rate', m.hmden == null ? null : pc1(m.hmden), N.hm_app ? 'US ' + pc1(N.hm_den / N.hm_app) : '')}${cell('Average loan', m.hmavg == null ? null : '$' + f0(m.hmavg), N.hm_orig ? 'US $' + f0(N.hm_amt / N.hm_orig) : '')}</div>
        <p class="note">Home-purchase applications decided in 2024 and loans originated, by census tract (HMDA, all lenders; all liens, occupancies and property types, manufactured homes included; race and ethnicity fields not read).</p>` : ''}
      <p class="note">Medians are ${lab} (ACS 2020–24). Home prices: FHFA county index, weighted by owner-occupied homes. Permits: Census Building Permits Survey 2025.</p>
      ${strip}${ctys}`;
  }
  function mobArea(a, A, strip, ctys) {
    const m = a.m, n = a.mo, k = a.k, lv = S.lv, T = D.mob.totals;
    if (!n) return '<p class="note">No mobility data for this area.</p>';
    const cell = (kk, v, sub) => `<div><div class="k">${kk}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const us = (x, y) => y > 0 ? x / y : null, fv = (x, f) => x == null || !isFinite(x) ? null : f(x);
    let comm = '';
    if (D.flo) {
      const L = D.flo.levels[lv], s = L.stats[k];
      if (s) {
        const ins = L.pairs.filter(q => q[1] === k).slice(0, 5), outs = L.pairs.filter(q => q[0] === k).slice(0, 5);
        const li = (q, o) => `<tr><td>${isArea(q[o]) || lv === 'county' ? `<button type="button" class="lnk" data-k="${esc(q[o].replace(/^c(?=\d{5}$)/, ''))}"${q[o].startsWith('c') ? ' data-lv="county"' : ''}>${esc(nameOf(lv, q[o], true))}</button>` : esc(nameOf(lv, q[o], true))}</td><td class="n">${f0(q[2])}</td></tr>`;
        comm = `<h3>Commuting (LODES ${esc(lodesYear(a))})</h3>
          <div class="grid"><div><div class="k">Jobs filled by residents</div><div class="v">${pc(s[2] / s[0])}</div></div><div><div class="k">Resident workers who work here</div><div class="v">${pc(s[2] / s[1])}</div></div></div>
          ${ins.length ? `<table class="l"><tbody><tr><td class="s">Largest home areas of in-commuters</td><td></td></tr>${ins.map(q => li(q, 0)).join('')}</tbody></table>` : ''}
          ${outs.length ? `<table class="l"><tbody><tr><td class="s">Where residents commute to</td><td></td></tr>${outs.map(q => li(q, 1)).join('')}</tbody></table>` : ''}
          ${rgNote('mobility', lv, k)}`;
      }
    } else comm = `<h3>Commuting</h3><p class="note"><button type="button" class="lnk" id="pvloadflows">Load commuting flows (LODES)</button></p>`;
    return `<p class="note">Context layer: described, not scored. Transit is scored in Infrastructure; here it is described.</p>
      <h3>Getting to work</h3><div class="grid">
        ${cell('Drove alone', fv(m.drv, pc1), 'US ' + pc1(us(T.drove, T.workers)))}${cell('Carpooled', fv(m.carp, pc1), 'US ' + pc1(us(T.carpool, T.workers)))}
        ${cell('Public transportation', fv(m.trn, pc1), 'US ' + pc1(us(T.transit, T.workers)))}${cell('Walked or cycled', fv(m.wlk, pc1), 'US ' + pc1(us(T.walk + T.bike, T.workers)))}
        ${cell('Worked from home', fv(m.wfh, pc1), 'US ' + pc1(us(T.wfh, T.workers)))}${cell('Workers 16+', big(n.workers))}</div>
      <h3>Time and vehicles</h3><div class="grid">
        ${cell('Mean commute', fv(m.mins, x => f1(x) + ' min'), 'US ' + f1(us(T.travel_min, T.commuters)))}${cell('An hour or more', fv(m.l60, pc1), 'US ' + pc1(us(T.long60, T.c_base)))}
        ${cell('Households with no vehicle', fv(m.nov, pc1), 'US ' + pc1(us(T.hh_noveh, T.hh_veh)))}${cell('Transit trips per resident', fv(m.tpc, f1), 'US ' + f1(us(T.upt, T.pop)))}</div>
      <h3>Land use · ${m.settle == null ? '—' : esc(STL[m.settle][0])}</h3><div class="grid">
        ${cell('Residents per square mile', fv(m.dens, big), 'US ' + big(Math.round(us(T.pop, T.land))))}${cell('Jobs per resident', fv(m.jpr, f2))}
        ${m._st ? STL.map(([t], i) => cell(t, pc(m._st[i]))).join('') : ''}</div>
      <p class="note">Commuting: ACS 2020–24 summed from tracts; settlement type: residents by the type of their tract (as in People & Migration).</p>
      ${comm}${strip}${ctys}`;
  }
  function fsArea(a, A, strip, ctys) {
    const m = a.m, n = a.fs, T = D.fis.totals;
    if (!n || !(n.pop22 > 0)) return '<p class="note">No local government finance data for this area.</p>';
    const cell = (kk, v, sub) => `<div><div class="k">${kk}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const usd = x => x == null || !isFinite(x) ? null : '$' + f0(x), pr = x => x * 1000 / n.pop22, upr = x => x * 1000 / T.pop22;
    const sh = (x, y) => y > 0 ? x / y : null, ush = (x, y) => 'US ' + pc(sh(x, y));
    const FN = [['Elementary and secondary education', ['x_k12']], ['Higher education', ['x_higher']], ['Other education and libraries', ['x_oth_edu', 'x_library']],
      ['Public welfare', ['x_welfare']], ['Hospitals', ['x_hospital']], ['Health', ['x_health']], ['Highways', ['x_highway']],
      ['Airports, ports, parking and transit subsidies', ['x_air', 'x_port', 'x_parking', 'x_transit_sub']], ['Police', ['x_police']], ['Fire protection', ['x_fire']],
      ['Corrections', ['x_correction']], ['Inspection and regulation', ['x_inspect']], ['Parks and recreation', ['x_parks']], ['Natural resources', ['x_natres']],
      ['Housing and community development', ['x_housing']], ['Sewerage', ['x_sewer']], ['Solid waste', ['x_solid']],
      ['Government administration', ['x_finadmin', 'x_judicial', 'x_buildings', 'x_oth_admin']], ['Interest on general debt', ['x_interest']], ['Other and unallocable', ['x_other']]];
    const sum = (o, ks) => ks.reduce((t, x) => t + (o[x] || 0), 0);
    const fn = FN.map(([t, ks]) => [t, sum(n, ks), sum(T, ks)]).filter(r => r[1] > 0 || r[2] > 0);
    const ngov = n.n_county + n.n_muni + n.n_town + n.n_special + n.n_school;
    const det = D.fsdet && D.fsdet.counties ? (() => {
      const byN = new Map();
      for (const c of new Set(a.cty.map(x => String(x).slice(0, 5)))) for (const r of (D.fsdet.counties[c] || [])) { const k = r[0] + '|' + r[1], o = byN.get(k) || [r[0], r[1], 0, 0, 0]; o[2] += r[2]; o[3] += r[3]; o[4] += r[4]; byN.set(k, o); }
      const rows = [...byN.values()].sort((x, y) => Math.max(y[2], y[3]) - Math.max(x[2], x[3])).slice(0, 10);
      const part = ATL(S.lv) && a.cty.some(x => String(x).length > 5);
      return rows.length ? `<h3>Largest local governments${part ? ' in its count' + (new Set(a.cty.map(x => String(x).slice(0, 5))).size > 1 ? 'ies' : 'y') : ''}</h3><table class="l"><tbody><tr><td class="s">Government</td><td class="s">Type</td><td class="n s">General revenue</td><td class="n s">Long-term debt</td></tr>${rows.map(r => `<tr><td>${esc(r[0].toLowerCase().replace(/(^|[\s(\-\/])([a-z])/g, (q, p1, c) => p1 + c.toUpperCase()))}</td><td class="small">${esc(D.fsdet.types[r[1]] || '')}</td><td class="n">${money(r[2] * 1e3)}</td><td class="n">${r[4] ? money(r[4] * 1e3) : '—'}</td></tr>`).join('')}</tbody></table>${part ? '<p class="note">Whole-county figures for each government (a government in several counties by its residents in each); the totals above are this area\u2019s share.</p>' : ''}` : '';
    })() : '';
    return `<p class="note">Context layer: described, not scored. All the area\u2019s local governments summed (counties, cities, towns and townships, special districts, school districts); state governments are left out. Fiscal years ending by June 2022.</p>
      <h3>Revenue</h3><div class="grid">
        ${cell('General revenue per resident', usd(m.fx_rpc), 'US ' + usd(upr(T.rev_gen)))}${cell('Local taxes per resident', usd(m.fx_tpc), 'US ' + usd(upr(T.tax)))}
        ${cell('Property tax', usd(m.fx_ppc), pc(m.fx_psh || 0) + ' of taxes · ' + ush(T.tax_prop, T.tax))}${cell('Sales taxes', usd(pr(n.tax_gsales + n.tax_ssales)), pc(m.fx_ssh || 0) + ' of taxes · ' + ush(T.tax_gsales + T.tax_ssales, T.tax))}
        ${cell('Income taxes', usd(pr(n.tax_inc)), pc(m.fx_ish || 0) + ' of taxes · ' + ush(T.tax_inc, T.tax))}${cell('Charges and other own revenue', usd(pr(n.charges + n.misc)), 'US ' + usd(upr(T.charges + T.misc)))}
        ${cell('Aid from the state', usd(pr(n.aid_state)), pc(sh(n.aid_state, n.rev_gen) || 0) + ' of revenue · ' + ush(T.aid_state, T.rev_gen))}${cell('Aid from the federal government', usd(pr(n.aid_fed)), pc(sh(n.aid_fed, n.rev_gen) || 0) + ' of revenue · ' + ush(T.aid_fed, T.rev_gen))}
        ${cell('Total general revenue', money(n.rev_gen * 1e3))}${cell('Utility revenue per resident', usd(m.fx_upc), 'US ' + usd(upr(T.rev_util)))}</div>
      <h3>Spending by function · ${usd(m.fx_epc)} per resident <span class="small">US ${usd(upr(T.exp_gen))}</span></h3>
      <table class="l"><tbody><tr><td class="s">Function</td><td class="n s">Per resident</td><td class="n s">Share</td><td class="n s">US per resident</td></tr>
        ${fn.map(([t, v, u]) => `<tr><td>${esc(t)}</td><td class="n">${usd(pr(v))}</td><td class="n">${pc(sh(v, n.exp_gen) || 0)}</td><td class="n">${usd(upr(u))}</td></tr>`).join('')}</tbody></table>
      <p class="note">Direct general expenditure: operations, construction (${pc(m.fx_cap || 0)} of it here, US ${pc(sh(T.cap_gen, T.exp_gen))}), assistance and interest; utilities (${usd(pr(n.x_utility))} per resident) are left out.</p>
      <h3>Debt</h3><div class="grid">
        ${cell('Long-term debt per resident', usd(m.fx_dpc), 'US ' + usd(upr(T.debt_lt)))}${cell('Long-term debt', money(n.debt_lt * 1e3))}
        ${cell('Change over the year', m.fx_dch == null ? null : pcs(m.fx_dch), 'issued ' + money(n.debt_issued * 1e3) + ', retired ' + money(n.debt_retired * 1e3))}${cell('Interest on general debt', m.fx_int == null ? null : pc1(m.fx_int), 'of general revenue · US ' + pc1(sh(T.x_interest, T.rev_gen)))}</div>
      <h3>Governments</h3><div class="grid">
        ${cell('Local governments', f0(ngov), m.fx_gov == null ? '' : f1(m.fx_gov) + ' per 10,000 residents · US ' + f1((T.n_county + T.n_muni + T.n_town + T.n_special + T.n_school) * 1e4 / T.pop22))}
        ${cell('Counties · municipalities', f0(n.n_county) + ' · ' + f0(n.n_muni))}${cell('Towns and townships', f0(n.n_town))}${cell('Special districts', f0(n.n_special))}${cell('School districts', f0(n.n_school))}</div>
      ${det}
      <p class="note">Census of Governments 2022 (finance). Money passed between local governments is counted once (by the government that spends it). A government serving several counties is shared by its residents in each (cities by county part; school districts by their boundaries where matched); special districts that serve a wider region (airports, hospital authorities, health plans) count in the county Census places them in. Pieces and subareas: cities, towns and matched school districts by their 2020 block residents, county governments and special districts by residents.</p>
      ${strip}${ctys}`;
  }
  function pplArea(a, A, strip, ctys) {
    const m = a.m, n = a.ho, U = D.hol.us, N = hoNat();
    if (!n) return '<p class="note">No population data for this area.</p>';
    const cell = (k, v, sub) => `<div><div class="k">${k}</div><div class="v">${v == null ? '—' : v}${sub ? ` <span class="small">${sub}</span>` : ''}</div></div>`;
    const P = v => v == null ? null : pcs(v), fv = (x, f) => x == null || !isFinite(x) ? '—' : f(x);
    const typ = m.settle != null || m.ers != null ? `<h3>Settlement type · ${m.settle == null ? '—' : esc(STL[m.settle][0])}</h3>${m._st ? `<div class="grid">${STL.map(([t], i) => cell(t, pc(m._st[i]))).join('')}</div>` : ''}
      ${m.ers != null ? `<h3>USDA county types</h3><div class="grid">${cell('Economic type', esc(ERSL[m.ers][0]))}${cell('Rural-urban continuum', m.rucc == null ? null : esc((m.rucc + 1) + ': ' + RUCL[m.rucc]))}
        ${cell('In persistent-poverty counties', fv(m.e_pov, pc))}${cell('In population-loss counties', fv(m.e_loss, pc))}${cell('In low-employment counties', fv(m.e_lowemp, pc))}${cell('In retirement-destination counties', fv(m.e_retire, pc))}</div>
        <p class="note">USDA ERS County Typology Codes (2025 edition) and Rural-Urban Continuum Codes (2023), shares of residents by their county’s type${S.lv === 'county' ? '' : '; pieces and subareas take their county’s'}. Settlement type: residents by the type of their tract.</p>` : ''}` : '';
    return `<p class="note">Context layer: described, not scored. Housing cost, supply and lending are in <a href="#housing-${S.lv}-${esc(a.k)}">Housing</a>.</p>
      <h3>Growth</h3><div class="grid">
        ${cell('Population 2025', big(n.pop25))}${cell('Change since 2020', P(m.pch), 'US ' + pcs(N.pop25 / N.pop20 - 1))}
        ${cell('Net domestic migration', P(m.dmig), big(Math.round(n.dommig)) + ' people')}${cell('Net international migration', P(m.imig), big(Math.round(n.intmig)) + ' people')}
        ${cell('Natural change', P(m.nat), 'births minus deaths')}${cell('Change 2024–25', P(m.pch1))}</div>
      <h3>Age and origin</h3><div class="grid">
        ${cell('Median age', m.medage == null ? null : f1(m.medage), 'US ' + f1(U.med_age))}${cell('Under 18 · 65 and over', m.u18 == null ? null : pc(m.u18) + ' · ' + pc(m.a65))}
        ${cell('Aged 25–44', m.a2544 == null ? null : pc1(m.a2544))}${cell('Foreign-born', m.fbs == null ? null : pc1(m.fbs), 'US ' + pc1(N.fb / N.fb_u) + ` · <a href="#global-${S.lv}-${esc(a.k)}">Global connections</a>`)}${cell('Diversity index', m.divx == null ? null : pc(m.divx))}</div>
      ${typ}
      <p class="note">Population change and migration: Census Vintage 2025 estimates; age and origin: ACS 2020–24.</p>
      ${migSection(a)}${rgNote('people', S.lv, a.k)}${strip}${ctys}`;
  }
  function cpiArea(a, A, strip, ctys) {
    const m = a.m, k = a.k, lv = S.lv;
    const led = lv === 'cbsa' ? `#cpi-metro-${esc(k)}` : '#cpi-ledger';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Command points · rank ${A.ranks.pts.get(k) || '—'} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per resident)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Size-adjusted</div><div class="v">${m.sa == null ? '—' : f2(m.sa) + '×'}</div></div>
        <div><div class="k">Directed points</div><div class="v">${f2(m.dp)} <span class="small">net ${(m.nc > 0 ? '+' : '') + f2(m.nc)}</span></div></div>
        <div><div class="k">Headquarters points (US companies)</div><div class="v">${f2(m.hp)}</div></div>
        <div><div class="k">Companies present</div><div class="v">${f0(m.co)}</div></div>
        <div><div class="k">Secondary sites</div><div class="v">${f0(m.ss)}</div></div></div>
      <p class="note">Command points are located where each site is; directed points are counted at the headquarters. Company names, sectors, control flows and the ledger of sites: <a href="${led}">open the Corporate Power ledger →</a></p>
      ${strip}${ctys}`;
  }
  function rsArea(a, A, strip, ctys) {
    const m = a.m, n = a.ur, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No universities and research data for this area.</p>';
    const comps = RS_COMP.map(([ck, t]) => {
      const w = D.rs.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cls = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]), ct = d3.sum(cls, c => c[1]);
    const itab = cls.length ? `<h3>Research institutions</h3><table class="l"><tbody>${cls.slice(0, 12).map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${money(v * 1e3)}</td><td class="n s">${pc1(v / ct)}</td></tr>`).join('')}</tbody></table><p class="note">HERD FY2024 R&D by institution${cls.length > 12 ? ` (largest 12 of ${cls.length})` : ''}. The structure measure is the effective number of these institutions.</p>` : '';
    const cset = new Set(a.cty);
    const nps = (D.rsdet.nonprofits || []).filter(r => inA(a, cset, 'research.nonprofits', r[0], r[1]) >= 0.5).slice(0, 8);
    const ntab = nps.length && (lv !== 'unit' || !geoOn) ? `<h3>Largest nonprofit research recipients</h3><table class="l"><tbody>${nps.map(r => `<tr><td>${esc(r[0])}</td><td class="n">${money(r[2])}</td></tr>`).join('')}</tbody></table><p class="note">Federal research grants FY2025 other than NIH, by county (NIH grants to nonprofits are counted in the component but not listed). Recipients of $5M+ by place of performance, others at their address.</p>` : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Universities & Research points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per resident)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">University R&D FY2024</div><div class="v">${money(n.rd_raw)}${n.inst > 0 ? ` <span class="small">${f0(n.inst)} institution${n.inst >= 1.5 ? 's' : ''}</span>` : ''}</div></div>
        <div><div class="k">Nonprofit research FY2025</div><div class="v">${money(n.np)} <span class="small">NIH ${money(n.nih)}</span></div></div>
        <div><div class="k">College and university jobs</div><div class="v">${f0(n.hejobs)} <span class="small">${m.hesh == null ? '' : pc1(m.hesh) + ' of jobs'}</span></div></div>
        <div><div class="k">College students on campus</div><div class="v">${f0(n.enr)} <span class="small">${m.spk == null ? '' : f0(m.spk) + ' per 1,000 residents'}</span></div></div>
        <div><div class="k">Effective number of research institutions</div><div class="v">${m.es == null ? '—' : f2(m.es)}</div></div></div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${gSection('research', a)}${strip}${itab}${ntab}${ctys}
      <p class="note">Since the regroup (2026-11-29), university R&D, NIH grants and college jobs are counted only here.</p>`;
  }
  function hlArea(a, A, strip, ctys) {
    const m = a.m, n = a.he, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No health data for this area.</p>';
    const comps = HLTH_COMP.map(([ck, t]) => {
      const w = D.hl.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cset = new Set(a.cty);
    const hs = (D.hdet.hospitals || []).filter(r => inA(a, cset, 'health.hospitals', r[0], r[1]) >= 0.5).slice(0, 10);
    const htab = hs.length ? `<h3>Largest hospitals</h3><table class="l"><tbody>${hs.map(r => `<tr><td>${esc(r[0])}${r[3] ? ' <span class="small">major teaching</span>' : ''}</td><td class="n">${f0(r[2])} beds</td></tr>`).join('')}</tbody></table><p class="note">Hospitals with 200 or more beds or a major teaching role (CMS Provider of Services, Q3 2026). Beds are context since the regroup; stays measure the draw.</p>` : '';
    const cls = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]), ct = d3.sum(cls, c => c[1]);
    const mtab = cls.length ? `<h3>Health mix</h3><table class="l"><tbody>${cls.map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${f0(v)}</td><td class="n s">${pc1(v / ct)}</td></tr>`).join('')}</tbody></table><p class="note">QCEW 2025 jobs by subsector.</p>` : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Health Care points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Size-adjusted (headline)</div><div class="v">${m.sa == null ? '—' : f2(m.sa) + '×'} <span class="small">expected for its population</span></div></div>
        <div><div class="k">Intensity (per resident)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Health care jobs</div><div class="v">${f0(n.carejobs)} <span class="small">${f0(n.regjobs)} above the rate expected for its metro’s population</span></div></div>
        <div><div class="k">Medicare inpatient stays</div><div class="v">${f0(n.stays)} <span class="small">${m.nrs == null ? '' : pc(m.nrs) + ' from 50 km or more'}</span></div></div>
        <div><div class="k">Health care share of jobs</div><div class="v">${m.hsh == null ? '—' : pc1(m.hsh)}</div></div>
        <div><div class="k">Hospital beds</div><div class="v">${f0(n.beds)}${n.majteach > 0 ? ` <span class="small">${f0(n.majteach)} major teaching hospital${n.majteach > 1 ? 's' : ''}</span>` : ''}</div></div>
        <div><div class="k">Life sciences jobs</div><div class="v">${f0(n.lsjobs)}</div></div>
        ${n.phys != null ? `<div><div class="k">Physicians</div><div class="v">${f0(n.phys)} <span class="small">${m.ppk == null ? '' : f2(m.ppk) + ' per 1,000 residents'}</span></div></div>` : ''}</div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${gSection('health', a)}${rgNote('health', S.lv, a.k)}${strip}${mtab}${htab}${ctys}
      <h3>Reliability</h3><p class="note">${pc(m.rel)} of points from values reported for the area’s counties${n.fill > 0 ? `; ${pc(n.fill / n.pts)} from filled QCEW life-sciences cells` : ''}. Medicare stays: cells of 1–10 cases are suppressed in the CMS file and counted as 3. A stay counts as regional when the patient lives 50 km or more from the hospital, and beyond 500 km only at a hospital with a major medical school affiliation (far stays elsewhere are mostly seasonal residents). NIH grants are counted in Universities & Research.</p>`;
  }
  function pubArea(a, A, strip, ctys) {
    const m = a.m, n = a.g, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No public sector data for this area.</p>';
    const comps = PUB_COMP.map(([ck, t]) => {
      const w = D.pub.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cset = new Set(a.cty);
    const labs = (D.pdet.labs || []).map(r => [r[0], d3.sum(Object.entries(r[2]), ([f, w]) => w * inA(a, cset, 'public.labs', r[0], f)) * r[1]]).filter(r => r[1] > 0);
    const ltab = labs.length ? `<h3>Federal labs (FFRDCs)</h3><table class="l"><tbody>${labs.map(r => `<tr><td>${esc(r[0])}</td><td class="n">${money(r[1] * 1e6)}</td></tr>`).join('')}</tbody></table><p class="note">NCSES R&D expenditures FY2025 (Idaho National Laboratory and Green Bank: FY2024). The component takes the square root per lab.</p>` : '';
    const cls = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]), ct = d3.sum(cls, c => c[1]);
    const mtab = cls.length ? `<h3>Government employment mix</h3><table class="l"><tbody>${cls.map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${f0(v)}</td><td class="n s">${pc1(v / ct)}</td></tr>`).join('')}</tbody></table><p class="note">QCEW 2025 jobs (federal excluding the Postal Service); military: ACS 2020–24 armed forces members by residence.</p>` : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Government & Defense points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per resident)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Federal civilian jobs</div><div class="v">${f0(n.fedjobs)}</div></div>
        <div><div class="k">Armed forces members</div><div class="v">${f0(n.mil)}</div></div>
        <div><div class="k">State government jobs</div><div class="v">${f0(n.statejobs)}${n.state_ex > 0 ? ` <span class="small">+${f0(n.state_ex)} at state colleges and hospitals, not scored</span>` : ''}</div></div>
        <div><div class="k">Federal contracts FY2025</div><div class="v">${money(n.contracts * 1e6)}${n.opr_con > 0 ? ` <span class="small">+${money(n.opr_con * 1e6)} to lab operators, not scored</span>` : ''} <span class="small">less manufacturing, information and professional services</span></div></div></div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${gSection('public', a)}${rgNote('public', S.lv, a.k)}${strip}${mtab}${ltab}${ctys}
      <h3>Reliability</h3><p class="note">${pc(m.rel)} of points from values reported for the area’s counties${n.fill > 0 ? `; ${pc(n.fill / n.pts)} from filled QCEW state-government cells` : ''}. Contracts are booked where work is performed as reported by agencies; some large contracts are reported at a contracting office. Lab operators’ contracts are left out because the labs count by their R&D; contracts for manufactured goods, information and professional services are left out because Manufacturing, Technology & Information and Professional Services count those industries’ jobs; grants are counted in Universities & Research.</p>`;
  }
  function indArea(a, A, strip, ctys) {
    const m = a.m, n = a.y, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No manufacturing data for this area.</p>';
    const comps = IND_COMP.map(([ck, t]) => {
      const w = D.ind.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cls = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]).slice(0, 8), ct = d3.sum(Object.values(a.c || {}));
    const mtab = cls.length ? `<h3>Largest manufacturing industries</h3><table class="l"><tbody>${cls.map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${f0(v)} jobs</td><td class="n s">${pc1(v / ct)}</td></tr>`).join('')}</tbody></table><p class="note">QCEW 2025, 3-digit NAICS; suppressed cells filled. Pharmaceuticals and medical devices are counted in Health Care.</p>` : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Manufacturing points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per job)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Manufacturing jobs 2025</div><div class="v">${f0(n.mjobs)} <span class="small">${m.msh == null ? '' : pc1(m.msh)}; pharma and devices in Health Care</span></div></div>
        <div><div class="k">Manufacturing GDP 2025</div><div class="v">${money(n.mgdp * 1e6)}</div></div>
        <div><div class="k">GDP per manufacturing job</div><div class="v">${m.mgj == null ? '—' : '$' + f0(m.mgj)}</div></div>
        <div><div class="k">Effective industries</div><div class="v">${m.es == null ? '—' : f1(m.es)} <span class="small">of 21</span></div></div></div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${strip}${mtab}${ctys}
      <h3>Reliability</h3><p class="note">${pc(m.rel)} of points from values reported for the area’s counties${n.fill > 0 ? `; ${pc(n.fill / n.pts)} from cells filled for suppression (QCEW)` : ''}.</p>`;
  }
  function proArea(a, A, strip, ctys) {
    const m = a.m, n = a.pr, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No professional services data for this area.</p>';
    const comps = PRO_COMP.map(([ck, t]) => {
      const w = D.pro.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cls = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]), ct = d3.sum(cls, x => x[1]);
    const mtab = cls.length ? `<h3>Professional industries</h3><table class="l"><tbody>${cls.map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${f0(v)} jobs</td><td class="n s">${pc1(v / ct)}</td></tr>`).join('')}</tbody></table><p class="note">QCEW 2025, 4-digit NAICS; suppressed cells filled from the state remainder. Computer systems design (${f0(n.compsys)} jobs here) is left out for Technology & Information, and biotechnology R&D (${f0(n.biotech)}) counts in Health Care.</p>` : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Professional Services points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per job)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Professional jobs 2025</div><div class="v">${f0(n.profjobs)} <span class="small">${m.psh == null ? '' : pc1(m.psh) + ' of jobs'}</span></div></div>
        <div><div class="k">Above the expected level</div><div class="v">${f0(n.regjobs)} <span class="small">${m.rpk == null ? '' : f1(m.rpk) + ' per 1,000 residents'}</span></div></div>
        <div><div class="k">Pay per professional job</div><div class="v">${m.ppj == null ? '—' : '$' + f0(m.ppj)}</div></div>
        <div><div class="k">Professional pay 2025</div><div class="v">${money(n.profpay)}</div></div></div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix). Regional jobs are the professional jobs above what the population of the area’s metro predicts, shared among its counties by their professional jobs (per 1,000 residents: ${esc(Object.entries(D.pro.benchmark_per_1000 || {}).filter(([p]) => +p <= 5e5).map(([p, v]) => `${f1(v)} at ${f0(+p)}`).join(', '))} and above), a proxy for services sold to firms elsewhere.</p>
      ${strip}${mtab}${ctys}
      <h3>Reliability</h3><p class="note">${pc(m.rel)} of points from professional jobs in published QCEW cells. Federal contractors in engineering and consulting count here by their jobs; their contract dollars (NAICS 54) no longer count in Government & Defense. Staff of the privately run federal labs${n.labjobs > 0 ? ` (an estimated ${f0(n.labjobs)} here)` : ''} are left out: the labs count in Government & Defense.</p>`;
  }
  function enPipe(n) {   // Stage E (2026-12-12): the power pipeline, context
    if (n.pl_mw == null) return '';
    const T = D.en.totals, mw = v => v >= 1000 ? f1(v / 1000) + ' GW' : f0(v) + ' MW';
    if (!(n.pl_mw > 0) && !(n.rt_mw > 0)) return '<h3>Power pipeline</h3><p class="note">No planned generators or planned retirements here (EIA-860M, October 2026).</p>';
    const by = [['Solar', n.pl_sun], ['Battery storage', n.pl_bat], ['Natural gas', n.pl_gas], ['Wind', n.pl_wnd], ['Nuclear', n.pl_nuc], ['Other', n.pl_oth]].filter(x => x[1] > 0).sort((x, y) => y[1] - x[1]);
    return `<h3>Power pipeline</h3><div class="grid">
        <div><div class="k">Planned capacity</div><div class="v">${n.pl_mw > 0 ? mw(n.pl_mw) : '—'}${n.pl_mw > 0 ? ` <span class="small">${pc(n.pl_mw / T.pl_mw)} of the US pipeline</span>` : ''}</div></div>
        <div><div class="k">Under construction or built</div><div class="v">${n.pl_mw > 0 ? mw(n.pl_bld) + ` <span class="small">${pc(n.pl_bld / n.pl_mw)} · US ${pc(T.pl_bld / T.pl_mw)}</span>` : '—'}</div></div>
        <div><div class="k">Due by the end of 2028</div><div class="v">${n.pl_mw > 0 ? mw(n.pl_e28) : '—'}</div></div>
        <div><div class="k">Planned retirements</div><div class="v">${n.rt_mw > 0 ? mw(n.rt_mw) : '—'} <span class="small">operating, with a retirement date</span></div></div></div>
      ${by.length ? `<table class="l"><tbody>${by.map(([t, v]) => `<tr><td>${t}</td><td class="n">${mw(v)}</td><td class="n s">${pc(v / n.pl_mw)}</td></tr>`).join('')}</tbody></table>` : ''}
      <p class="note">EIA-860M, October 2026: planned generators at every status, from planned without approvals to built and not yet operating, at their plants’ coordinates (offshore wind at its landfall). The pipeline data centres and new loads will draw on; data centres themselves have no public source. Context, not scored: the build-out component scores what is in service or under construction.</p>`;
  }
  function enArea(a, A, strip, ctys) {
    const m = a.m, n = a.en, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No energy and resources data for this area.</p>';
    const comps = EN_COMP.map(([ck, t]) => {
      const w = D.en.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cset = new Set(a.cty), X = D.edet || {};
    const rf = (X.refineries || []).filter(r => inA(a, cset, 'energy.refineries', r[0], r[1]) >= 0.5);
    const rtab = rf.length ? `<h3>Refineries</h3><table class="l"><tbody>${rf.map(r => `<tr><td>${esc(r[0])}</td><td class="n">${f0(r[2])} b/cd</td></tr>`).join('')}</tbody></table><p class="note">EIA crude distillation capacity, January 1 2026. The component takes the square root per refinery.</p>` : '';
    const pls = (X.plants || []).filter(r => inA(a, cset, 'energy.plants', r[0], r[1]) >= 0.5).slice(0, 5);
    const cps = (X.clean_plants || []).filter(r => inA(a, cset, 'energy.clean_plants', r[0], r[1]) >= 0.5).slice(0, 6);
    const cptab = cps.length ? `<h3>Largest clean-energy plants</h3><table class="l"><tbody>${cps.map(r => `<tr><td>${esc(r[0])} <span class="small">${esc(Object.keys(r[3]).join(', '))}</span></td><td class="n">${f0(r[2])} MW</td></tr>`).join('')}</tbody></table><p class="note">Wind, solar, battery and geothermal nameplate capacity, operating or under construction (EIA-860 2025). The component takes the square root per plant.</p>` : '';
    const ptab = pls.length ? `<h3>Largest power plants by generation</h3><table class="l"><tbody>${pls.map(r => `<tr><td>${esc(r[0])}</td><td class="n">${f1(r[2] / 1e6)} TWh</td></tr>`).join('')}</tbody></table><p class="note">EIA-923 2025 net generation. The component counts generation in proportion to megawatt-hours.</p>` : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Energy & Resources points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per job)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Farm receipts 2022</div><div class="v">${n.ag_rec > 0 ? money(n.ag_rec * 1e6) : '—'}</div></div>
        <div><div class="k">Extraction GDP 2025</div><div class="v">${n.xgdp > 0 ? money(n.xgdp * 1e6) : '—'}${n.minjobs > 0 ? ` <span class="small">${f0(n.minjobs)} jobs</span>` : ''}</div></div>
        ${n.og_val > 0 ? `<div><div class="k">Oil and gas output 2025</div><div class="v">${money(n.og_val * 1e6)} <span class="small">at 2025 prices</span></div></div>` : ''}
        <div><div class="k">Net generation 2025</div><div class="v">${n.gen_mwh > 0 ? f1(n.gen_mwh / 1e6) + ' TWh' : '—'}</div></div>
        <div><div class="k">Refining capacity</div><div class="v">${n.ref_bcd > 0 ? f0(n.ref_bcd) + ' b/cd' : '—'}</div></div>
        ${n.bo_mw != null ? `<div><div class="k">Clean-energy build-out</div><div class="v">${n.bo_mw > 0 ? f0(n.bo_mw) + ' MW' : '—'}${n.build_mw > 0 ? ` <span class="small">${f0(n.build_mw)} MW building</span>` : ''}</div></div>` : ''}</div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${enPipe(n)}${gSection('energy', a)}${rgNote('energy', S.lv, a.k)}${strip}${rtab}${ptab}${cptab}${ctys}
      <h3>Reliability</h3><p class="note">Extraction GDP and farm receipts are filled for counties where BEA suppresses them; power plants, refineries and the build-out are plant records. Extraction GDP is BEA’s state total placed where production is (since 2026-12-07): oil and gas by each county’s output, from the state agencies (Texas, North Dakota, Colorado, Pennsylvania, Wyoming, Utah, California) or EPA’s 2023 greenhouse gas reports (New Mexico, Oklahoma, Louisiana, West Virginia, Ohio and the rest); other mining by mining jobs. BEA’s county figures booked much of it at company offices (Harris County held as much as Midland). Atlas units within a county keep the county’s keyed split.</p>`;
  }
  function compArea(a, A, strip) {
    const m = a.m, k = a.k, lv = S.lv, USPOP = D.base._pop, e = 1000 * a.b.pop / USPOP, W = cwSum() || 1;
    const rows = CPIL.map(([id, t, pk], i) => { const R = id === 'cpi' ? A.ranks.cp : (agg(id, lv).ranks.pts); const inten = (a.q[id] + 1) / (e + 1);
      return `<tr><td><i class="dot" style="background:${leadCats()[i].c}"></i>${esc(t)}<span class="small"> · weight ${pc(S.cw[id] / W)}</span></td><td class="n">${f2(a.q[id])}</td><td class="n">${f2(inten)}×</td><td class="n s">${R && R.get(k) ? '#' + R.get(k) : '—'}</td></tr>`; }).join('');
    const C = D.cdet, pr = profRow(lv, k);
    const profH = pr ? (() => { const P = profMeta(lv)[pr[0]]; return `<h3>Metro profile</h3><p><i class="dot" style="background:${profCats()[pr[0]].c}"></i><b>${esc(P.name)}</b>${pr[1] > 1 ? ' <span class="small">(with current data, now closer to another profile; the original assignment is kept)</span>' : pr[1] > 0.85 ? ' <span class="small">(borderline: nearly as close to another profile)</span>' : ''}${P.subtypes && P.subtypes.length > 1 ? `<br><span class="small">Subtype:</span> <i class="dot" style="background:${subCats(pr[0])[pr[pr.length - 1]].c}"></i>${esc(P.subtypes[pr[pr.length - 1]].name)} <span class="small">· ${esc(P.subtypes[pr[pr.length - 1]].desc)}</span>` : ''}</p><p class="note">${esc(P.desc)} ${f0(P.n)} ${reclOn(lv) ? esc(LVL[lv]) : 'CBSAs'} share this profile${reclOn(lv) ? ' at this level' : ''}, e.g. ${P.examples.filter(x => x !== k).slice(0, 4).map(x => esc(nameOf(reclOn(lv) ? lv : 'cbsa', x, true))).join(', ')}.</p>`; })()
      : lv !== 'cbsa' ? '<p class="note">Metro profiles are defined for CBSAs.</p>' : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Composite points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · your weights</span></div>
      <div class="grid"><div><div class="k">Intensity (per resident)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div><div><div class="k">Leading pillar</div><div class="v">${m.lead == null ? '—' : esc(CPIL[m.lead][1])}${m.lead2 != null ? ` <span class="small">then ${esc(CPIL[m.lead2][1])}</span>` : ''}</div></div></div>
      ${profH}
      <h3>Pillars</h3><table class="l"><tbody><tr><td></td><td class="n s">Points</td><td class="n s">Intensity</td><td class="n s">Rank</td></tr>${rows}</tbody></table>
      <p class="note">Intensity = points ÷ the area’s population share of 1,000, shrunk by 1 point toward the national rate. Ranks among ${esc(LVL[lv])} in each pillar.</p>
      ${strip}`;
  }
  function tourArea(a, A, strip, ctys) {
    const m = a.m, n = a.t, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No tourism data for this area.</p>';
    const comps = TOUR_COMP.map(([ck, t]) => {
      const w = D.tour.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cset = new Set(a.cty);
    const pk = (D.tdet.parks || []).map(r => [r[0], d3.sum(Object.entries(r[2]), ([f, w]) => w * inA(a, cset, 'tourism.parks', r[0], f)) * r[1], r[4]]).filter(r => r[1] >= 1000).sort((x, y) => y[1] - x[1]).slice(0, 8);
    const ptab = pk.length ? `<h3>National park units</h3><table class="l"><tbody>${pk.map(r => `<tr><td>${esc(r[0])}</td><td class="n">${big(Math.round(r[1]))}</td></tr>`).join('')}</tbody></table><p class="note">NPS recreation visits 2025 in this area (a park spanning several counties is shared by land area). The component takes the square root per park; NPS groups such as the National Mall memorials count as one destination.</p>` : '';
    const cx = (D.tdet.complexes || []).map(r => [r[0], d3.sum(Object.entries(r[2]), ([f, v]) => v * inA(a, cset, 'tourism.complexes', r[0], f)), r[3]]).filter(r => r[1] > 0);
    const ctab = cx.length ? `<h3>Resorts and theme parks</h3><table class="l"><tbody>${cx.map(r => `<tr><td><b>${esc(r[0])}</b>${r[2].length > 1 ? ' <span class="small">' + esc(r[2].map(x => x[0]).join(', ')) + '</span>' : ''}</td><td class="n">${big(r[1])}</td></tr>`).join('')}</tbody></table><p class="note">2025 attendance, TEA Global Experience Index (North America top 20 theme parks and water parks). Each resort counts as one destination under the square-root rule.</p>` : '';
    const cls = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]), ct = d3.sum(cls, c => c[1]);
    const mtab = cls.length ? `<h3>Activity mix</h3><table class="l"><tbody>${cls.map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${f0(v)} jobs</td><td class="n s">${pc1(v / ct)}</td></tr>`).join('')}</tbody></table><p class="note">QCEW 2025 jobs, NAICS 721, 713, 712 and 711, and film, broadcasting and publishing (512, 516, 5131); suppressed cells filled.</p>` : '';
    const prov = D.tour.version.includes('provisional') ? '<p class="note"><b>Provisional:</b> resort and theme-park complexes (half of Destinations) not loaded; weights rescaled over the loaded data.</p>' : '';
    return `${prov}<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Tourism points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per resident)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Lodging jobs 2025</div><div class="v">${f0(n.lodge)}</div></div>
        <div><div class="k">Visitor-serving excess jobs</div><div class="v">${f0(n.exc)}</div></div>
        <div><div class="k">Second homes</div><div class="v">${f0(n.home)}</div></div>
        <div><div class="k">${n.parkatt ? 'Park visits 2025 (NPS · theme parks)' : 'National park visits 2025'}</div><div class="v">${n.visits ? big(n.visits) : '—'}${n.parkatt ? ' · ' + big(n.parkatt) : ''}</div></div>
        <div><div class="k">Outdoor recreation VA 2024</div><div class="v">${money(n.outva * 1e6)} <span class="small">modelled</span></div></div>
        ${n.crea != null ? `<div><div class="k">Creative industries jobs 2025</div><div class="v">${f0(n.crea)}</div></div>` : ''}</div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${gSection('tourism', a)}${strip}${mtab}${ctab}${ptab}${ctys}
      <h3>Reliability</h3><p class="note">${pc(m.rel)} of points measured in the area’s own counties${n.alloc > 0 ? `; ${pc(n.alloc / n.pts)} from outdoor value added shared from state totals` : ''}${n.fill > 0 ? `; ${pc(n.fill / n.pts)} from filled QCEW cells` : ''}.</p>`;
  }
  function xPartners(a) {
    if (!D.xflo) return '';
    const k = a.k, L = D.xflo.modes.air.levels[S.lv], F = D.xflo.modes.freight;
    const ap = L.pairs.filter(p => p[0] === k || p[1] === k).slice(0, 6), st = L.stats[k];
    const air = ap.length ? `<h3>Air connections</h3><table class="l"><tbody>${ap.map(p => { const o = p[0] === k ? p[1] : p[0]; return `<tr><td>${isArea(o) ? `<button type="button" class="lnk" data-lv="${S.lv}" data-k="${o}">${esc(nameOf(S.lv, o, true))}</button>` : esc(nameOf(S.lv, o, true))}</td><td class="n">${big(p[2])}</td></tr>`; }).join('')}</tbody></table><p class="note">Passengers on direct domestic flights to and from each place, both directions (BTS T-100, 2025)${st ? `; ${big(st[0])} in all, to ${f0(st[1])} places` : ''}.</p>` : '';
    const z = (() => { const c = a.cty.slice().sort((x, y) => (D.base.rows[y] || [0, 0, 0])[2] - (D.base.rows[x] || [0, 0, 0])[2])[0]; return F.county_zone[c]; })();
    const zp = z ? F.pairs.filter(p => p[0] === z || p[1] === z).slice(0, 6) : [], zs = z && F.stats[z];
    const frt = zp.length ? `<h3>Freight partners · ${esc(F.zones[z][0])} zone</h3><table class="l"><tbody>${zp.map(p => { const o = p[0] === z ? p[1] : p[0]; return `<tr><td>${esc(F.zones[o][0])}</td><td class="n">${f1((p[2] + p[3]) / 1e3)}M tons</td></tr>`; }).join('')}</tbody></table><p class="note">FAF 2024 tons between this area’s FAF zone and others, both directions${zs ? `; ${f1(zs[0] / 1e3)}M tons to and from other zones${zs[2] != null ? ', ' + f1(zs[2] / 1e3) + 'M within the zone' : ''}` : ''}. Zones are coarser than metros.</p>` : '';
    return air + frt;
  }
  function infraArea(a, A, strip, ctys) {
    const m = a.m, n = a.x, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No infrastructure data for this area.</p>';
    const comps = INFRA_COMP.map(([ck, t]) => {
      const w = D.infra.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const cset = new Set(a.cty), X = D.xdet;
    const apts = (X.airports || []).filter(r => inA(a, cset, 'infrastructure.airports', r[0], r[2]) >= 0.5).slice(0, 8);
    const atab = apts.length ? `<h3>Airports</h3><table class="l"><thead><tr><th></th><th class="n">Enplanements</th><th class="n">Cargo (lbs)</th></tr></thead><tbody>${apts.map(r => `<tr><td><b>${esc(r[0])}</b> ${esc(r[1])}</td><td class="n">${r[3] ? big(r[3]) : '—'}</td><td class="n">${r[4] ? big(r[4]) : '—'}</td></tr>`).join('')}</tbody></table><p class="note">FAA CY2025. The components take the square root per airport.</p>` : '';
    const prts = (X.ports || []).filter(r => r[1].some(f => inA(a, cset, 'infrastructure.ports', r[0], f) > 0));
    const ptab = prts.length ? `<h3>Ports</h3><table class="l"><thead><tr><th></th><th class="n">Short tons</th><th class="n">TEUs</th></tr></thead><tbody>${prts.map(r => `<tr><td>${esc(r[0])}${r[1].length > 1 ? ' <span class="small">(split across ' + r[1].length + ' counties)</span>' : ''}</td><td class="n">${r[2] ? big(r[2]) : '—'}</td><td class="n">${r[3] ? big(r[3]) : '—'}</td></tr>`).join('')}</tbody></table><p class="note">Tonnage: USACE 2024; TEUs: BTS 2023. Land ports of entry: inbound trucks (BTS, Nov 2025–Oct 2026) counted as 2 TEU each, no tonnage. The component takes the square root per port complex.</p>` : '';
    const cls = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]).slice(0, 6), ct = d3.sum(Object.values(a.c || {}));
    const mtab = cls.length ? `<h3>Freight by mode</h3><table class="l"><tbody>${cls.map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${pc1(v / ct)}</td></tr>`).join('')}</tbody></table><p class="note">Share of FAF 2024 tons originating or terminating in the area’s FAF zone(s), as allocated; modelled.</p>` : '';
    // power left this pillar in the regroup (2026-11-29): it is counted once, as net generation, in Energy & Resources
    const ltab = '';
    const prov = D.infra.version.includes('provisional') ? '<p class="note"><b>Provisional:</b> broadband uses ACS fixed-broadband subscriptions as a stand-in for FCC gigabit availability.</p>' : '';
    return `${prov}<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Infrastructure points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per resident)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Enplanements 2025</div><div class="v">${n.enpl ? big(n.enpl) : '—'}</div></div>
        <div><div class="k">Logistics jobs 2025</div><div class="v">${f0(n.logjobs)}</div></div>
        <div><div class="k">Logistics share of jobs</div><div class="v">${m.lsh == null ? '—' : pc1(m.lsh)}</div></div>
        <div><div class="k">Freight 2024 (modelled)</div><div class="v">${big(n.frt_ktons * 1e3)} tons</div></div>
        <div><div class="k">Gigabit broadband (homes)</div><div class="v">${n.hh > 0 ? pc(n.bbhh / n.hh) : '–'}</div></div><div><div class="k">Mobile 5G (land area)</div><div class="v">${n.area > 0 ? pc(n.m5g / n.area) : '–'}</div></div></div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${strip}${atab}${ptab}${mtab}${xPartners(a)}${ltab}${ctys}
      <h3>Reliability</h3><p class="note">${pc(m.rel)} of points measured at the area’s own facilities and counties${n.alloc > 0 ? `; ${pc((n.p_frt || 0) / n.pts)} from freight shared within FAF zones and ${pc((n.p_transit || 0) / n.pts)} from transit shared within urbanized areas (modelled)` : ''}${n.fill > 0 ? `; ${pc(n.fill / n.pts)} from filled QCEW cells` : ''}.</p>`;
  }
  function iflowSec(a) {
    if (!D.iflo) return '';
    const L = D.iflo.levels[S.lv], st = L.stats[a.k], k = a.k;
    if (!st || st[0] < 1) return '';
    const inn = L.pairs.filter(p => p[1] === k).slice(0, 5), out = L.pairs.filter(p => p[0] === k).slice(0, 5);
    const li = (o, v) => `<tr><td>${isArea(o) ? `<button type="button" class="lnk" data-k="${esc(o)}">${esc(nameOf(S.lv, o, true))}</button>` : esc(nameOf(S.lv, o, true))}</td><td class="n">${f0(v)}</td></tr>`;
    const ext = S.lv === 'cbsa' ? (D.iflo.ext_top[k] || []) : [];
    const etab = ext.length ? `<p class="small">Largest organizations inventing here, headquartered elsewhere</p><table class="l"><tbody>${ext.map(([key, v]) => { const o = D.iflo.orgs[key] || ['?', '', '']; return `<tr><td>${esc(o[0])}${o[2] ? ` <span class="small">${esc(nameOf('cbsa', o[2], true))}</span>` : o[1] === 'foreign' ? ' <span class="small">abroad</span>' : ''}</td><td class="n">${f0(v)}</td></tr>`; }).join('')}</tbody></table>` : '';
    return `<h3>Patent flows</h3><div class="grid">
        <div><div class="k">Invented here (assigned)</div><div class="v">${f0(st[0])}</div></div><div><div class="k">R&D branch share</div><div class="v">${pc(st[2] / st[0])}</div></div>
        <div><div class="k">Directed from here</div><div class="v">${f0(st[3])}</div></div><div><div class="k">Invention control ratio</div><div class="v">${f2(st[3] / st[0])}×</div></div></div>
      ${etab}
      ${inn.length ? `<p class="small">HQ areas directing invention here</p><table class="l"><tbody>${inn.map(p => li(p[0], p[2])).join('')}</tbody></table>` : ''}
      ${out.length ? `<p class="small">Where organizations headquartered here invent</p><table class="l"><tbody>${out.map(p => li(p[1], p[2])).join('')}</tbody></table>` : ''}
      <p class="note">Utility patents granted 2021–2025, fractional by US inventor and by assignee. Headquarters: CPI HQ for the ${f0(D.iflo.cpi_companies || 1349)} matched companies (52% of assigned patents), otherwise the assignee’s address (universities, labs, smaller firms). R&D branch share = invented here for organizations headquartered elsewhere or abroad.</p>`;
  }
  function techArea(a, A, strip, ctys) {
    const m = a.m, n = a.i, k = a.k, lv = S.lv;
    if (!n) return '<p class="note">No technology data for this area.</p>';
    const comps = TECH_COMP.map(([ck, t]) => {
      const w = D.tech.weights[ck.slice(2)] || 0, share = n.pts > 0 ? n[ck] / n.pts : 0, tilt = w ? share / w : 0;
      return `<tr><td class="barcell"><button type="button" class="lnk" data-m="${ck}">${esc(t)}</button><span class="bar" style="width:${Math.min(100, 50 * tilt)}%"></span></td><td class="n">${f2(n[ck])}</td><td class="n s">${pc(share)}</td></tr>`;
    }).join('');
    const ind = Object.entries(a.c || {}).sort((x, y) => y[1] - x[1]), it = d3.sum(ind, x => x[1]);
    const itab = ind.length ? `<h3>Tech industries</h3><table class="l"><tbody>${ind.map(([c, v]) => `<tr><td>${esc(c)}</td><td class="n">${f0(v)} jobs</td><td class="n s">${pc1(v / it)}</td></tr>`).join('')}</tbody></table><p class="note">QCEW 2025; suppressed cells filled from the state remainder.</p>` : '';
    const lab = (D.tkdet && D.tkdet.patent_class_labels) || {};
    const pcs_ = Object.entries(a.pc || {}).sort((x, y) => y[1] - x[1]).slice(0, 6), pt = d3.sum(Object.values(a.pc || {}));
    const ctab = pcs_.length ? `<h3>Largest technology classes</h3><table class="l"><tbody>${pcs_.map(([c, v]) => `<tr><td><b>${esc(c)}</b> ${esc(lab[c] || '')}</td><td class="n">${pc1(v / pt)}</td></tr>`).join('')}</tbody></table><p class="note">Share of the area’s technology patents (fractional), primary CPC class.</p>` : '';
    return `<div class="hero"><span class="num">${f2(m.pts)}</span><span class="u">Technology & Information points · rank ${A.ranks.pts.get(k)} of ${A.ranks.pts.size} ${esc(LVL[lv])} · index ${f1(m.ix)}</span></div>
      <div class="grid">
        <div><div class="k">Intensity (per job)</div><div class="v">${m.int == null ? '—' : f2(m.int) + '×'}</div></div>
        <div><div class="k">Tech jobs 2025</div><div class="v">${f0(n.techjobs)} <span class="small">${m.tsh == null ? '' : pc1(m.tsh) + ' of jobs'}</span></div></div>
        <div><div class="k">Pay per tech job</div><div class="v">${m.tpj == null ? '—' : '$' + f0(m.tpj)}</div></div>
        <div><div class="k">Technology patents 2021–25</div><div class="v">${f0(n.patents)} <span class="small">of ${f0(n.patents_all)} in all classes</span></div></div></div>
      <h3>Components</h3><table class="l"><tbody>${comps}</tbody></table>
      <p class="note">Points and share of this area’s points. Bars: share relative to the component weight (half-width = national mix).</p>
      ${strip}${iflowSec(a)}${itab}${ctab}${ctys}
      <h3>Reliability</h3><p class="note">${pc(m.rel)} of points from published QCEW cells or measured patents. Innovation & Venture was dissolved on 2026-12-05: its patents are split by technology among this pillar, Health Care, Manufacturing and Energy & Resources; business formation is in Talent and risk capital in Finance & Capital.</p>`;
  }
  function comparePanel() {
    const A = agg(S.pid, S.lv), lv = S.lv, a = A.map.get(S.sel), b = A.map.get(S.cmp);
    if (!a || !b) return '<p class="note">No data for one of these areas.</p>';
    const na = nameOf(lv, a.k, true), nb = nameOf(lv, b.k, true);
    const head = `<div class="back"><button type="button" class="lnk">← ${esc(na)} only</button></div>
      <h2>${esc(na)} <span class="vs">and</span> ${esc(nb)}</h2>
      <div class="chips"><span class="chip">${esc(LV[lv])}</span><span class="chip a">${esc(na)}</span><span class="chip b">${esc(nb)}</span></div>
      <div class="cmpbar"><button type="button" class="pvbtn" data-act="swap">Swap</button> <button type="button" class="pvbtn" data-act="endcmp">End comparison</button></div>`;
    const LA = agg('labor', lv), LR = LA.ranks.pts, st = D.flo && D.flo.levels[lv].stats, la = (LA.map.get(a.k) || { m: {} }).m, lb = (LA.map.get(b.k) || { m: {} }).m;
    const sa = st && st[a.k], sb = st && st[b.k];
    const row = (label, fa, fb) => `<tr><td>${label}</td><td class="n">${fa}</td><td class="n">${fb}</td></tr>`;
    const v = (x, f) => x == null || !isFinite(x) ? '—' : f(x);
    const metrics = `<h3>Side by side</h3><table class="l cmp"><thead><tr><th></th><th class="n">${esc(na)}</th><th class="n">${esc(nb)}</th></tr></thead><tbody>
      ${row('Talent points', v(la.pts, f2) + (LR.get(a.k) ? ` <span class="small">#${LR.get(a.k)}</span>` : ''), v(lb.pts, f2) + (LR.get(b.k) ? ` <span class="small">#${LR.get(b.k)}</span>` : ''))}
      ${D.cdet ? (() => { const CR = agg('composite', lv); const ca = CR.map.get(a.k), cb = CR.map.get(b.k); return row('Composite points (your weights)', ca ? f2(ca.m.pts) + ` <span class="small">#${CR.ranks.pts.get(a.k)}</span>` : '—', cb ? f2(cb.m.pts) + ` <span class="small">#${CR.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.fin ? (() => { const FR = agg('finance', lv); const fa = FR.map.get(a.k), fb = FR.map.get(b.k); return row('Finance points', fa ? f2(fa.m.pts) + ` <span class="small">#${FR.ranks.pts.get(a.k)}</span>` : '—', fb ? f2(fb.m.pts) + ` <span class="small">#${FR.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.rs ? (() => { const UR2 = agg('research', lv); const fa = UR2.map.get(a.k), fb = UR2.map.get(b.k); return row('Universities & Research points', fa ? f2(fa.m.pts) + ` <span class="small">#${UR2.ranks.pts.get(a.k)}</span>` : '—', fb ? f2(fb.m.pts) + ` <span class="small">#${UR2.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.hl ? (() => { const HR2 = agg('health', lv); const fa = HR2.map.get(a.k), fb = HR2.map.get(b.k); return row('Health Care points', fa ? f2(fa.m.pts) + ` <span class="small">#${HR2.ranks.pts.get(a.k)}</span>` : '—', fb ? f2(fb.m.pts) + ` <span class="small">#${HR2.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.pub ? (() => { const GR = agg('public', lv); const ga = GR.map.get(a.k), gb = GR.map.get(b.k); return row('Government & Defense points', ga ? f2(ga.m.pts) + ` <span class="small">#${GR.ranks.pts.get(a.k)}</span>` : '—', gb ? f2(gb.m.pts) + ` <span class="small">#${GR.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.pro ? (() => { const PR = agg('professional', lv); const pa = PR.map.get(a.k), pb = PR.map.get(b.k); return row('Professional Services points', pa ? f2(pa.m.pts) + ` <span class="small">#${PR.ranks.pts.get(a.k)}</span>` : '—', pb ? f2(pb.m.pts) + ` <span class="small">#${PR.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.en ? (() => { const ER = agg('energy', lv); const ea = ER.map.get(a.k), eb = ER.map.get(b.k); return row('Energy & Resources points', ea ? f2(ea.m.pts) + ` <span class="small">#${ER.ranks.pts.get(a.k)}</span>` : '—', eb ? f2(eb.m.pts) + ` <span class="small">#${ER.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.ind ? (() => { const YR = agg('industrial', lv); const ya = YR.map.get(a.k), yb = YR.map.get(b.k); return row('Manufacturing points', ya ? f2(ya.m.pts) + ` <span class="small">#${YR.ranks.pts.get(a.k)}</span>` : '—', yb ? f2(yb.m.pts) + ` <span class="small">#${YR.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.tour ? (() => { const TR = agg('tourism', lv); const ta = TR.map.get(a.k), tb = TR.map.get(b.k); return row('Tourism points', ta ? f2(ta.m.pts) + ` <span class="small">#${TR.ranks.pts.get(a.k)}</span>` : '—', tb ? f2(tb.m.pts) + ` <span class="small">#${TR.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.infra ? (() => { const XR = agg('infrastructure', lv); const xa = XR.map.get(a.k), xb = XR.map.get(b.k); return row('Infrastructure points', xa ? f2(xa.m.pts) + ` <span class="small">#${XR.ranks.pts.get(a.k)}</span>` : '—', xb ? f2(xb.m.pts) + ` <span class="small">#${XR.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${D.tech ? (() => { const IR = agg('tech', lv); const ia = IR.map.get(a.k), ib = IR.map.get(b.k); return row('Technology & Information points', ia ? f2(ia.m.pts) + ` <span class="small">#${IR.ranks.pts.get(a.k)}</span>` : '—', ib ? f2(ib.m.pts) + ` <span class="small">#${IR.ranks.pts.get(b.k)}</span>` : '—'); })() : ''}
      ${row('Talent intensity (per resident 16–64)', v(la.int, x => f2(x) + '×'), v(lb.int, x => f2(x) + '×'))}
      ${row('Covered jobs 2025', big(a.b.jobs), big(b.b.jobs))}
      ${row('Average annual pay', v(la.pay, x => '$' + f0(x)), v(lb.pay, x => '$' + f0(x)))}
      ${row("Bachelor's or higher (25+)", v(la.ba, pc), v(lb.ba, pc))}
      ${row('Effective sectors', v(la.es, f1), v(lb.es, f1))}
      ${row('Population 2025', big(a.b.pop), big(b.b.pop))}
      ${row('GDP 2025', money(a.b.gdp * 1e6), money(b.b.gdp * 1e6))}
      ${a.m.rpc != null ? row('Real income per resident 2025', v(a.m.rpc, x => '$' + f0(x)), v(b.m.rpc, x => '$' + f0(x))) + row('Price level (US = 100)', v(a.m.rpp, f1), v(b.m.rpp, f1)) + row('Job growth since 2019', v(a.m.jg6, pcs), v(b.m.jg6, pcs)) + row('Real GDP growth since 2019', v(a.m.gg5, pcs), v(b.m.gg5, pcs)) : ''}
      ${D.ho ? (() => { const H = agg('housing', lv), ha = (H.map.get(a.k) || { m: {} }).m, hb = (H.map.get(b.k) || { m: {} }).m; return row('Population change 2020–25', v(ha.pch, pcs), v(hb.pch, pcs)) + row('Median household income', v(ha.inc, x => '$' + f0(x)), v(hb.inc, x => '$' + f0(x))) + row('Home value ÷ income', v(ha.vti, x => f1(x) + '×'), v(hb.vti, x => f1(x) + '×')) + row('Median age', v(ha.medage, f1), v(hb.medage, f1)); })() : ''}
      ${D.cl ? (() => { const Cc = agg('climate', lv), ca = (Cc.map.get(a.k) || { m: {} }).m, cb = (Cc.map.get(b.k) || { m: {} }).m; return row('Hazard loss per resident', v(ca.ealpc, x => '$' + f0(x)), v(cb.ealpc, x => '$' + f0(x))) + row('July average high', v(ca.jul, x => f1(x) + '°F'), v(cb.jul, x => f1(x) + '°F')) + row('Homes in the floodplain', v(ca.sfha, pc1), v(cb.sfha, pc1)); })() : ''}
      ${D.oc ? (() => { const O = agg('indices', lv), oa = (O.map.get(a.k) || { m: {} }).m, ob = (O.map.get(b.k) || { m: {} }).m; return row('Life expectancy at birth', v(oa.le, f1), v(ob.le, f1)) + row('Upward mobility (rank of 100)', v(oa.mob, f1), v(ob.mob, f1)) + row('Prime-age employment', v(oa.pemp, pc1), v(ob.pemp, pc1)) + row('Child poverty rate', v(oa.kpov, pc1), v(ob.kpov, pc1)) + row('Real median household income', v(oa.rinc, x => '$' + f0(x)), v(ob.rinc, x => '$' + f0(x))); })() : ''}
      ${row('Corporate Power points', a.cp > 0 ? f2(a.cp) : '—', b.cp > 0 ? f2(b.cp) : '—')}
      ${sa && sb ? row('Jobs filled by residents', pc(sa[2] / sa[0]), pc(sb[2] / sb[0])) + row('Resident workers who work locally', pc(sa[2] / sa[1]), pc(sb[2] / sb[1])) : ''}
      </tbody></table>`;
    if (ATL(lv)) return head + metrics + '<p class="note">Commuting between atlas areas is not shown yet: the commuting files are county to county.</p>';
    if (!pairReady()) { loadPair(); return head + '<h3>Commuting between them</h3><p class="note">Loading county-to-county commuting data…</p>' + metrics; }
    const P = pairCalc(), ya = lodesYear(a), yb = lodesYear(b);
    const yr = ya === yb ? ya : `${ya} (${na}) / ${yb} (${nb})`;
    const share = (n, d) => d ? pc1(n / d) : '—';
    const dirCell = (from, to, f, sf, stt) => `<div><div class="k">${esc(from)} → ${esc(to)}</div><div class="v">${f0(f.n)}</div>
      <div class="small">${share(f.n, sf && sf[1])} of ${esc(from)}’s resident workers · ${share(f.n, stt && stt[0])} of ${esc(to)}’s jobs${f.n ? ` · ${pc(f.hi / f.n)} earn over $3,333/month` : ''}</div></div>`;
    const net = P.ab.n - P.ba.n, tot = P.ab.n + P.ba.n;
    const netTxt = !tot ? `No commuters between them in LODES ${esc(yr)}.`
      : Math.abs(net) < 0.05 * tot ? `The flows roughly balance: ${f0(tot)} workers cross between them each day.`
      : `${esc(net > 0 ? nb : na)} draws ${f0(Math.abs(net))} more workers from ${esc(net > 0 ? na : nb)} than it sends (${f0(tot)} cross in all).`;
    const pairsAll = [...P.ab.pairs.map(q => [...q, 'ab']), ...P.ba.pairs.map(q => [...q, 'ba'])].sort((x, y) => y[2] - x[2]).slice(0, 10);
    const ptab = pairsAll.length > 1 || lv !== 'county' ? `<h3>Largest county pairs</h3><table class="l"><tbody><tr><td class="s">Home county → work county</td><td class="n s">Workers</td></tr>${pairsAll.map(q => `<tr><td><i class="dot ${q[4]}"></i>${esc(nameOf('county', q[0]))} → ${esc(nameOf('county', q[1]))}</td><td class="n">${f0(q[2])}</td></tr>`).join('')}</tbody></table>` : '';
    return head + `<h3>Commuting between them (LODES ${esc(yr)})</h3>
      <div class="grid">${dirCell(na, nb, P.ab, sa, sb)}${dirCell(nb, na, P.ba, sb, sa)}</div>
      <p class="note">${netTxt}</p>${ptab}${metrics}
      <p class="note">Workers counted at their main job, home → work. LODES adds noise to small cells, so pairs under about 10 workers are approximate.</p>`;
  }
  function endCmp() { S.cmp = null; S.picking = false; S.pickNote = ''; sync(); if (S.sel) zoomTo(S.sel); }
  function pick(k, e) {
    if (!k) return;
    if ((S.picking || (e && e.shiftKey)) && S.sel && k !== S.sel) { setCmp(k); return; }
    if (S.picking) return;
    select(k === S.sel && !S.cmp ? null : k, true);
  }
  function setCmp(k) { S.cmp = k; S.picking = false; S.pickNote = ''; sync(); zoomTo([S.sel, S.cmp]); }

  // ---- state ----
  function sync() {
    S.linkNote = '';
    drawSel(); drawFlows(); panel();
    const h = hashOf();
    window.Atlas.setHash(h);
  }
  // the hash: pid[-level[-code[~code]]][!m=measure&d=a|b&w=weights] (view options after '!', 2026-12-01)
  function optsOf() {
    const o = [], ms = MEAS[S.pid] || [], def = (ms.find(m => m.k === DEFM[S.pid]) || ms[0] || {}).k;
    if (S.m[S.pid] && S.m[S.pid] !== def) o.push('m=' + S.m[S.pid]);
    if (S.modeUser) o.push('d=' + (S.mode === 'bubbles' ? 'b' : 'a'));
    if (S.pid === 'composite' && CPIL.some(([id]) => S.cw[id] !== CW0[id])) o.push('w=' + CPIL.map(([id]) => S.cw[id]).join(','));
    if (!allTiers()) o.push('t=' + TIERS.filter(t => S.tiers.has(t.id)).map(t => t.id).join(','));   // the Size filter and the sort order (review 2026-12-05)
    if (S.asc) o.push('o=asc');
    return o.length ? '!' + o.join('&') : '';
  }
  function optsIn(h) {
    const q = (h || '').split('!')[1]; if (!q) return;
    const o = Object.fromEntries(q.split('&').map(x => x.split('=')));
    if (o.m && (MEAS[S.pid] || []).some(m => m.k === o.m)) S.m[S.pid] = o.m;
    if (o.d) { S.mode = o.d === 'b' ? 'bubbles' : 'areas'; S.modeUser = true; }
    if (o.t) { const t = o.t.split(',').filter(x => TIERS.some(y => y.id === x)); if (t.length) { S.tiers.clear(); t.forEach(x => S.tiers.add(x)); } }
    if (o.o) S.asc = o.o === 'asc';
    if (o.w && S.pid === 'composite') { const w = o.w.split(',').map(Number), ord = w.length === CPIL.length ? CPIL.map(([id]) => id) : CW_ORDERS.find(x => x.length === w.length);
      if (ord && w.every(x => x >= 0 && x <= 4) && d3.sum(w) > 0) { CPIL.forEach(([id]) => { S.cw[id] = 1; }); ord.forEach((id, i) => { const t = id === 'innovation' ? 'tech' : id; if (t in S.cw) S.cw[t] = w[i]; }); } }
  }
  function pushHash() { if (!S.pid || S.pid === 'regions') return; window.Atlas.setHash(hashOf()); }
  // Corporate Power at the metro-area level writes 'metros': #cpi-metro-<cbsa> has always opened the company ledger (review 2026-12-05)
  const lvTok = () => S.pid === 'cpi' && S.lv === 'metro' ? 'metros' : S.lv;
  const hashOf = () => S.pid === 'regions' ? rxHash() : S.pid + (S.sel ? '-' + lvTok() + '-' + S.sel + (S.cmp ? (ATL(S.lv) ? '~' : '-') + S.cmp : '') : S.lv !== 'cbsa' ? '-' + S.lv : '') + optsOf();
  function select(k, fromMap) {
    S.sel = k || null; S.cmp = null; S.picking = false; S.pickNote = ''; sync(); if (S.sel && !fromMap) zoomTo(S.sel);
    // the panel re-renders: keep the keyboard on it, and name the area in the tab title and the status line (UX review
    // 2026-12-19, H5: focus fell to the page and the status still read the view's name)
    const h = document.querySelector('#pvpanel h2'), nm = h ? h.textContent.trim() : '';
    if (S.sel && nm) {
      document.title = nm + ' · ' + document.title.split(' · ').slice(-2).join(' · ');
      const st = document.getElementById('srstatus'); if (st) st.textContent = nm + ' selected';
      if (!fromMap && (document.activeElement === document.body || !document.activeElement)) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); }
    }
  }
  function zoomTo(k) {
    if (!W) return;
    const ks = new Set([].concat(k));
    const fs = D.feat.filter(f => ks.has(keyOf(f.id, S.lv))); if (!fs.length) return;
    const [[x0, y0], [x1, y1]] = path.bounds({ type: 'FeatureCollection', features: fs });
    const s = Math.max(1, Math.min(10, 0.45 / Math.max((x1 - x0) / W, (y1 - y0) / H)));
    const t = d3.zoomIdentity.translate(W / 2 - s * (x0 + x1) / 2, H / 2 - s * (y0 + y1) / 2).scale(s);
    svg.transition().duration(500).call(zoom.transform, t);
  }
  // the Color-by menu for a pillar at a level: measures built on county flows or regions are left out at atlas levels,
  // and so is any measure with no value for any area at this level (e.g. CPI-based scores below CBSAs, patent-flow ratios at atlas levels)
  const LAZY = new Set(['creg', 'freg', 'mega', 'rgx']);   // computed once their data is loaded on demand
  // measure groups in the Color-by list (2026-12-01): headline, components, context, types; Outcomes by theme
  const OC_GRP = { 'Income and poverty': ['rinc', 'inc', 'rpc', 'pov', 'kpov', 'trsh', 'gini', 'lt25', 'ge200'], 'Pay and housing cost': ['rpay', 'rburd', 'oburd', 'payrent', 'rentsh'],
    'Work': ['pemp', 'lfp', 'unemp', 'idle'], 'Skills and mobility': ['bach', 'mob', 'ec'], 'Attraction': ['talent', 'nm'],
    'Health': ['le', 'unins', 'ypll', 'od', 'sui'], 'Food access': ['lfa', 'hpsa'], 'Social vulnerability': ['svi1', 'svi2', 'svi4'], 'Adult health (CDC PLACES)': ['obes', 'diab', 'smok', 'mhlth', 'dep', 'ghlth'], 'Resilience and risk': ['resil', 'conc', 'gq'] };
  const DEFM = { composite: 'pts', base: 'pic' };   // the Composite opens on its points, which follow the weights (review 2026-12-05; was the metro profile)   // opening measures where the first is a plain total
  const TYPEK = new Set(['cat', 'creg', 'freg', 'mega', 'rgx', 'group', 'comm']);
  function measGroup(pid, m) {
    if (OCV.has(pid)) { for (const [g, ks] of Object.entries(OC_GRP)) if (ks.includes(m.k)) return g; return TYPEK.has(m.kind) ? 'Types and regions' : 'Place'; }
    if (TYPEK.has(m.kind) || m.k === 'typ') return 'Types and regions';
    if (isCtx(pid)) return 'Measures';
    if (['pts', 'int', 'sa', 'lead'].includes(m.k)) return 'Headline';
    if (m.k === 'es' || m.k === 'rel') return 'Structure and reliability';
    if (m.k.startsWith('p_')) return pid === 'composite' ? 'Pillar points' : 'Components';
    return 'Context (not scored)';
  }
  function fillMeas(pid, lv) {
    const hasPat = D.tech && D.tech.totals.patents > 0;
    const A = pid === 'regions' ? null : agg(pid, lv);
    const hasVal = m => !A || LAZY.has(m.kind) || m.flows || A.list.some(a => a.k && a.m[m.k] != null && (typeof a.m[m.k] !== 'number' || isFinite(a.m[m.k])));
    const okM = m => (!m.needs || hasPat) && !(ATL(lv) && (NOATL.has(m.kind) || m.flows)) && hasVal(m);
    const ms = MEAS[pid].filter(okM), gs = [];
    ms.forEach(m => { const g = measGroup(pid, m); let e = gs.find(x => x[0] === g); if (!e) gs.push(e = [g, []]); e[1].push(m); });
    const opt = m => `<option value="${m.k}">${esc(m.t)}</option>`;
    const GORD = ['Headline', 'Components', 'Pillar points', 'Structure and reliability', 'Income and poverty', 'Pay and housing cost', 'Work', 'Skills and mobility', 'Attraction', 'Health', 'Adult health (CDC PLACES)', 'Resilience and risk', 'Measures', 'Context (not scored)', 'Place', 'Types and regions'];
    gs.sort((x, y) => GORD.indexOf(x[0]) - GORD.indexOf(y[0]));
    $('#pvm').innerHTML = gs.length > 1 ? gs.map(([g, xs]) => `<optgroup label="${esc(g)}">${xs.map(opt).join('')}</optgroup>`).join('') : ms.map(opt).join('');
    if (S.m[pid] && !MEAS[pid].some(m => m.k === S.m[pid] && okM(m))) S.m[pid] = null;
    if (!S.m[pid]) S.m[pid] = (MEAS[pid].find(m => m.k === DEFM[pid] && okM(m)) || MEAS[pid].find(okM) || MEAS[pid][0]).k;
    $('#pvm').value = S.m[pid];
  }
  function setLevel(lv, keepSel) {
    if (!LV[lv]) return;
    if (ATL(lv) !== ATL(S.lv)) { const sel = keepSel ? S.sel : null; return show(S.pid, S.pid + '-' + lv + (sel ? '-' + sel : '')); }
    S.lv = lv; S.cmp = null; S.picking = false; if (!keepSel) S.sel = null;
    if (S.pid !== 'regions') fillMeas(S.pid, lv);
    document.querySelectorAll('#pvlv button, #pvlva button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === lv)));
    searchList(); render(); sync();
  }
  // the metro area holding a district or subregion, by its short name (two districts are called Essex County: Boston's and New York's)
  function metroIn(lv, k) {
    const G = window.AtlasGeo.data, t = G && (lv === 'district' ? G.districts[k] : G.subregions[k]), c = t && t[1], n = c && D.nm.cbsa[c];
    return n ? n[1] : c && G.metros[c] ? G.metros[c][0] : 'metro area';
  }
  function searchList() {
    const m = new Map(), opts = [];
    for (const lv of ATL(S.lv) ? ATLV : ['cbsa', 'div', 'csa', 'county']) {
      const A = agg(S.pid, lv);
      for (const a of A.list) {
        if (!a.k) continue;
        if (lv === 'div' && !D.nm.div[a.k]) continue;
        if (lv === 'csa' && !D.nm.csa[a.k]) continue;
        const n = nameOf(lv, a.k) + (lv === 'county' ? ' (county)' : lv === 'district' ? ` (district, ${metroIn(lv, a.k)})` : lv === 'subregion' ? ` (sub-metro, ${metroIn(lv, a.k)})` : lv === 'unit' && a.k.includes('-') ? ` (county piece, ${(window.AtlasGeo.unit(a.k) || {}).st || ''})` : lv === 'unit' ? ' (county)' : '');
        if (!m.has(n.toLowerCase())) { m.set(n.toLowerCase(), { lv, k: a.k }); opts.push(n); }
      }
    }
    D.search = m;
    $('#pvqlist').innerHTML = opts.sort().map(n => `<option value="${esc(n)}">`).join('');
  }

  // swap county rows and shapes for atlas-unit rows and shapes (and back); every pillar's rows are swapped together
  const SWAP = [['base', 'base'], ['cpiC', 'cpi'], ['lab', 'labor'], ['tech', 'tech'], ['fin', 'finance'], ['hl', 'health'], ['ho', 'housing'], ['cl', 'climate'], ['env', 'environment'], ['pol', 'politics'], ['glb', 'global'], ['mom', 'momentum'], ['pub', 'public'], ['ind', 'industrial'], ['en', 'energy'], ['pro', 'professional'], ['tour', 'tourism'], ['mob', 'mobility'], ['fis', 'fiscal'], ['infra', 'infrastructure'], ['rs', 'research'], ['oc', 'indices']];
  const DSWAP = [['tkdet', 'tech'], ['xdet', 'infrastructure'], ['tdet', 'tourism'], ['ddet', 'industrial'], ['prdet', 'professional'], ['pdet', 'public'], ['fdet', 'finance'], ['hdet', 'health']];
  let geoOn = false;
  const CLASSK = { professional: 'jobs_private_54', tech: 'jobs_private_51' };   // pillars added after the atlas geography file: their class key
  const D0 = {};
  async function geoUse(on) {
    if (on === geoOn) return;
    const GE = window.AtlasGeo;
    if (on) {
      const G = await GE.load();
      if (!D.lp) D.lp = await getJSON('data/geo/list_places.json').catch(() => ({}));
      ['ct', 'feat', 'xw', 'sec', ...SWAP.map(x => x[0]), ...DSWAP.map(x => x[0])].forEach(n => { D0[n] = D[n]; });
      D.ct = G.topo; D.feat = topojson.feature(G.topo, G.topo.objects.counties).features;
      const byId = new Map(D.feat.map(f => [f.id, f]));
      D.xw = GE.unitXw(D0.xw, u => { const f = byId.get(u); return f ? d3.geoCentroid(f) : null; });
      // pillars rebuilt on atlas units: their own unit files (registry files.units) replace the keyed rows
      const loadedP = new Set(SWAP.filter(([n]) => D0[n]).map(([, pid]) => pid));   // unit files only for the pillars loaded so far
      await Promise.all(window.Atlas.reg.pillars.filter(p => p.files && p.files.units && !GE.native[p.id] && loadedP.has(p.id)).map(p => getJSON(p.files.units).then(u => GE.setNative(p.id, u)).catch(() => { })));
      if (D0.mom && !GE.native.momentum) { try { GE.setNative('momentum', await getJSON(MOMF.units)); } catch (e) { } }
      SWAP.forEach(([n, pid]) => { if (D0[n]) D[n] = GE.unitRows(pid, D0[n]); });
      if (D0.sec) D.sec = Object.assign({}, D0.sec, { rows: GE.native.base && GE.native.base.sectors ? GE.native.base.sectors.rows : GE.unitCols(D0.sec.rows, G.sector_keys) });
      DSWAP.forEach(([n, pid]) => { if (D0[n] && D0[n].classes) D[n] = Object.assign({}, D0[n], { classes: GE.unitMap(D0[n].classes, G.class_keys[pid] || CLASSK[pid]) }); });
      D0.rsdet = D.rsdet; if (D.rsdet && GE.native.research) D.rsdet = Object.assign({}, D.rsdet, { classes: Object.assign({}, D.rsdet.classes, GE.native.research.classes) });   // institutions placed in pieces
    } else {
      Object.keys(D0).forEach(n => { D[n] = D0[n]; });
    }
    geoOn = on; D.cent = null; D.atlLL = null; D.reg = {}; cache.clear(); laidOut = '';
  }
  // a pillar loaded while the atlas geography is on: keep its county rows aside and swap in its atlas-unit rows
  async function swapIn(pid, n, det) {
    const GE = window.AtlasGeo, G = await GE.load(), p = regP(pid);
    if (n) {
      if (p && p.files && p.files.units && !GE.native[pid]) { try { GE.setNative(pid, await getJSON(p.files.units)); } catch (e) { } }
      D0[n] = D[n]; D[n] = GE.unitRows(pid, D0[n]);
    }
    if (det) {
      D0[det] = D[det];
      if (DSWAP.some(([x]) => x === det) && D[det] && D[det].classes) D[det] = Object.assign({}, D[det], { classes: GE.unitMap(D[det].classes, G.class_keys[pid] || CLASSK[pid]) });
      if (det === 'rsdet' && D.rsdet && GE.native.research) D.rsdet = Object.assign({}, D.rsdet, { classes: Object.assign({}, D.rsdet.classes, GE.native.research.classes) });
    }
    cache.clear();
  }
  // pillar names come from the registry (its short names), so every label matches the bar (2026-12-01)
  let named = false;
  function syncNames() {
    if (named) return; named = true;
    const R = window.Atlas.reg.pillars, sh = id => { const p = R.find(x => x.id === id); return p ? p.short || p.name : null; };
    CPIL.forEach(c => { c[1] = sh(c[0]) || c[1]; });
    Object.keys(PNAME).forEach(id => { PNAME[id] = sh(id) || PNAME[id]; });
  }
  async function show(pid, h, push) {
    build(); syncNames();
    const hOpts = (h || '').includes('!') ? h : ''; h = (h || '').split('!')[0].replace(/^([a-z]+)-metros(?=-|$)/, '$1-metro');
    document.body.dataset.view = 'pillar';
    const first = S.pid !== pid; S.pid = pid;
    $('#pvloading').style.display = 'grid'; $('#pvloading').textContent = 'Loading ' + ((window.Atlas.reg.pillars.find(p => p.id === pid) || {}).name || '') + ' data…';
    try { await ensure(pid); } catch (e) { $('#pvloading').textContent = 'The pillar data could not be loaded: ' + e.message; return; }
    // a link or a Back step names its level (none = CBSAs); a menu choice keeps the level in use (review 2026-12-05)
    const lvDef = push ? S.lv || 'cbsa' : 'cbsa';
    const lvH = (() => { const q = (h || '').split('-'); return pid === 'regions' ? 'cbsa' : q[1] && LV[q[1]] ? q[1] : lvDef; })();
    try { await geoUse(ATL(lvH)); } catch (e) { $('#pvloading').textContent = 'The atlas geography could not be loaded: ' + e.message; return; }
    $('#pvloading').style.display = 'none';
    ['#pvm', '#pvlv', '#pvtier', '#pvmode'].forEach(q => { $(q).parentElement.style.display = pid === 'regions' ? 'none' : ''; }); document.querySelector('#pv .pvsearch').style.display = pid === 'regions' ? 'none' : '';
    if (pid === 'regions') { rxFromHash(h); try { await rxEnsure(); rxRun(); if (RX.res && RX.res.an.length) rxOptionsSoon(); } catch (er) { $('#pvloading').style.display = 'grid'; $('#pvloading').textContent = 'The regions network could not be loaded: ' + er.message; return; } }
    const flowsHere = pid === 'mobility' || ((pid === 'infrastructure' || pid === 'tech' || pid === 'people' || GFL[pid]) && reg().files && reg().files.flows);
    $('#pvflowctl').style.display = flowsHere && !ATL(lvH) ? '' : 'none';
    if (ATL(lvH)) { S.flows = false; $('#pvflows').checked = false; }
    const xm = $('#pvxmode');
    xm.style.display = pid === 'infrastructure' || pid === 'tech' ? '' : 'none';
    if (pid === 'infrastructure') { xm.innerHTML = '<option value="air">Air passengers</option><option value="freight">Freight (FAF zones)</option>'; xm.value = S.xmode || 'air'; }
    if (pid === 'tech') { xm.innerHTML = '<option value="asg">Company HQ → inventors</option><option value="co">Co-invention</option>'; xm.value = S.imode || 'asg'; }
    $('#pvflowlab').textContent = pid === 'mobility' ? 'Commuting flows' : pid === 'tech' ? 'Patent flows' : pid === 'people' ? 'Migration flows' : GFL[pid] ? GFL[pid].lab : 'Flows';
    if (pid === 'tech' && reg().files && reg().files.flows) { try { await ensureIFlows(); } catch (e) { } }
    if (first) { S.flows = false; $('#pvflows').checked = false; }
    if (pid === 'infrastructure') { try { await ensureXFlows(); } catch (e) { } }
    if (hOpts) optsIn(hOpts);
    fillMeas(pid, lvH);
    if (meas().flows && !D.flo) { try { await ensureFlows(); } catch (e) { } }
    if (meas().kind === 'freg' && !D.freg) { try { await ensureFReg(); } catch (e) { } }
    if (meas().kind === 'mega' && !D.mega) { try { await ensureMega(); } catch (e) { } }
    if (S.pid === 'indices' && !D.mega) ensureMega().then(() => { if (S.pid === 'indices' && S.sel) panel(); }).catch(() => { });
    if (meas().kind === 'creg' && !rgData(S.pid)) { try { await ensureRg(S.pid); } catch (e) { } }
    // hash: pid[-level[-code]]
    const parts = (h || '').split('-'); let lv = lvDef, sel = first || !push ? null : S.sel, cmp = first || !push ? null : S.cmp;
    if (parts[1] && LV[parts[1]]) { lv = parts[1]; sel = parts[2] || null; cmp = (sel && parts[3]) || null; if (ATL(lv)) { const r = parts.slice(2).join('-').split('~'); sel = r[0] || null; cmp = (sel && r[1]) || null; } }
    if (pid === 'regions' && ATL(lv)) { lv = 'cbsa'; sel = null; cmp = null; }
    S.linkNote = '';
    if (pid !== 'regions' && (sel || cmp)) {     // a link to an area that does not exist at this level: say so instead of failing
      const AM = agg(pid, lv).map, bad = [sel, cmp].filter(x => x && !AM.has(x));
      if (bad.length) S.linkNote = `The link names ${bad.map(x => `“${x}”`).join(' and ')}, which is not one of the ${LVL[lv]} in this view${bad.includes(sel) ? '' : ', so only the first area is shown'}.`;
      if (sel && !AM.has(sel)) { sel = null; cmp = null; } else if (cmp && !AM.has(cmp)) cmp = null;
    }
    S.lv = lv; S.sel = sel; S.cmp = cmp; S.picking = false; autoMode(); markMode();
    document.querySelectorAll('#pvlv button, #pvlva button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === lv)));
    laidOut = ''; layout(); searchList(); panel(); drawSel(); drawFlows();
    if (S.sel) zoomTo(S.cmp ? [S.sel, S.cmp] : S.sel); else svg.call(zoom.transform, d3.zoomIdentity);
    const hh = hashOf();
    window.Atlas.setHash(hh, { replace: !push });   // a link opened as is keeps its history entry; a menu choice adds one
  }
  return { show, agg: (pid, lv) => agg(pid, lv), state: S };
})();
