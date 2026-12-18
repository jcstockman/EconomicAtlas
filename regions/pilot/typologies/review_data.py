"""Data for the typology review page: OUT/data.json (centres, employment districts, jobs-housing, momentum, settlement
cases, neighbourhood summary) and OUT/hoods.json (one row per community area: [id, name, metro, type, residents])."""
import collections, csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..'); O = sys.argv[1]
rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, 'out', f))))
title = {r['cbsa']: r['cbsa_title'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv')))}
num = lambda x, k, n=3: round(float(x[k] or 0), n)
NM = {r['id']: r for r in csv.DictReader(open(os.path.join(HERE, 'out', 'naming', 'names_all.csv')))} if os.path.exists(os.path.join(HERE, 'out', 'naming', 'names_all.csv')) else {}
nm = lambda i, d: NM[i]['name'] if i in NM and NM[i]['kind'] in 'LE' and NM[i]['name'] else d
rv = lambda i: (f"{NM[i]['suggested_type']}: {NM[i]['note']}" if NM[i]['type_ok'] == 'no' else NM[i]['note']) if i in NM else ''
rvf = lambda i: 1 if i in NM and NM[i]['type_ok'] == 'no' else 0
C = [[x['centre_id'], x['cbsa'], nm(x['centre_id'], x['name']), x['kind'], x['function'], x['position'], int(x['wac_jobs']), num(x, 'km_cbd', 1), x['flags'],
      {k: num(x, 'sh_' + k) for k in ('office', 'corporate', 'government', 'medical', 'university', 'visitor', 'retail', 'industrial')},
      num(x, 'hi_pay'), num(x, 'jobs_per_res', 1), rv(x['centre_id']), rvf(x['centre_id'])] for x in rd('centre_types.csv')]
FNS = ['Office & government', 'Office', 'Diversified', 'Government', 'Medical', 'Eds & meds', 'University', 'Corporate campus', 'Visitor & entertainment', 'Retail', 'Industrial & logistics', 'Airport', 'Neighbourhood services']
POSS = ['CBD', 'core', 'urban', 'suburban', 'satellite']; ETS = ['Airport', 'Port', 'Utilities & energy', 'Logistics', 'Manufacturing', 'Mixed industrial', 'Corporate campus', 'Business park', 'Medical campus', 'Institutional', 'Retail & services', 'Mixed employment']
def override(row, i, kind):   # the review pass's suggested type, where it names a valid class (marked 2 in the flag slot)
    if i not in NM or NM[i]['type_ok'] != 'no': return
    st = NM[i]['suggested_type']; low = st.lower()
    if kind == 'C':
        f = next((k for k in FNS if low.startswith(k.lower())), None)
        p = next((k for k in POSS if ',' in st and k.lower() == st.split(',')[-1].strip().lower()), None)
        if f: row[4] = f
        if p: row[5] = p
        if f or p: row[13] = 2
    else:
        ok = {'air': ETS[:1], 'ind': ETS[1:], 'work': ETS[6:]}[EFAM[i]]   # industrial-family districts may take workplace types (round 7 rules)
        t = next((k for k in ok if low.startswith(k.lower())), None)
        if t: row[3] = t; row[9] = 2
for c in C: override(c, c[0], 'C')
E = [[x['district_id'], x['cbsa'], nm(x['district_id'], x['name']), x['type'], int(x['jobs']), num(x, 'km2', 1), x['port'].split(',')[0],
      {k: num(x, k) for k in ('mfg', 'whsl', 'transp', 'constr', 'util', 'airport_land', 'office', 'health', 'inst', 'retail_visitor')}, rv(x['district_id']), rvf(x['district_id'])] for x in rd('employment_districts.csv')]
EFAM = {x['district_id']: x['family'] for x in rd('employment_districts.csv')}
for e in E: override(e, e[0], 'E')
JH = {lv: [[x['id'], x['cbsa'], x['name'], x['role'], int(x['jobs']), int(x['resident_workers']), num(x, 'jobs_per_worker', 2), num(x, 'self_containment')]
           for x in rd(f)] for lv, f in (('d', 'jobs_housing_districts.csv'), ('sd', 'jobs_housing_subdistricts.csv'))}
M = [[x['cbsa'], x['title'], x['kind'][:5], x['grade'], int(x['jobs19']), num(x, 'change', 1), num(x, 'vs_nation', 1), x['top_gain'], x['top_loss'], x['driver']] for x in rd('momentum_types_cbsas.csv')]
MC = collections.Counter(x['grade'] for x in rd('momentum_types_counties.csv'))
SR = [[x['case'][0], x['id'], x['name'], x['metro'], int(x['residents']), x['detail']] for x in rd('settlement_review.csv')]
tcm = {r['tract_geoid']: r['community_id'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv')))}
sv = collections.defaultdict(collections.Counter)
for x in rd('settlement_v2_tracts.csv'):
    c = tcm.get(x['tract'])
    if c: sv[c][('o', x['old'])] += float(x['pop']) + 1e-6; sv[c][('n', x['new'])] += float(x['pop']) + 1e-6
maj = lambda c, k: max((t for t in sv[c] if t[0] == k), key=lambda t: sv[c][t])[1] if sv.get(c) else ''
jc = {x['id']: x for x in rd('jobs_housing_communities.csv')} if os.path.exists(os.path.join(HERE, 'out', 'jobs_housing_communities.csv')) else {}
LMC = {x['id']: x for x in rd('local_momentum_communities.csv')} if os.path.exists(os.path.join(HERE, 'out', 'local_momentum_communities.csv')) else {}
lmf = lambda i: [LMC[i]['grade'], num(LMC[i], 'change', 1) if LMC[i].get('change') else None, num(LMC[i], 'vs_covered', 1) if LMC[i].get('vs_covered') else None, LMC[i].get('flag', ''), int(LMC[i]['jobs19']), LMC[i].get('driver', '')] if i in LMC else ['', None, None, '', 0, '']
H = [[x['community_id'], x['name'], x['metro'], x['type'], round(float(x['pop2025'] or 0)), maj(x['community_id'], 'o'), maj(x['community_id'], 'n'),
      jc.get(x['community_id'], {}).get('role', ''), num(jc[x['community_id']], 'jobs_per_worker', 2) if x['community_id'] in jc else None,
      num(jc[x['community_id']], 'self_containment') if x['community_id'] in jc and jc[x['community_id']]['self_containment'] else None] + lmf(x['community_id'])
     for x in rd('neighbourhood_types.csv')]
SV = collections.Counter(); SP = collections.Counter()
for x in rd('settlement_v2_tracts.csv'):
    if x['old'] != x['new']: SV[x['old'] + '>' + x['new']] += 1; SP[x['old'] + '>' + x['new']] += round(float(x['pop']))
ST2 = collections.defaultdict(lambda: [0.0, 0])
for x in rd('settlement_v2_tracts.csv'):
    if x['town']: k = (x['metro'], x['town']); ST2[k][0] += float(x['pop']); ST2[k][1] += 1
sat_towns = sorted([[m, t, round(v[0]), v[1]] for (m, t), v in ST2.items()], key=lambda r: -r[2])
sdm = {r['subdistrict_id']: r['cbsa'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'crosswalk_subdistrict_metro.csv')))}
LMS = [[x['id'], sdm.get(x['id'], ''), x['name'], x['grade'], int(x['jobs19']), num(x, 'change', 1) if x.get('change') else None, num(x, 'vs_covered', 1) if x.get('vs_covered') else None, x.get('flag', ''), x.get('driver', '')]
       for x in rd('local_momentum_subdistricts.csv')] if os.path.exists(os.path.join(HERE, 'out', 'local_momentum_subdistricts.csv')) else []
os.makedirs(O, exist_ok=True)
# grades (review round 6, owner: expand grades): centre and district size by jobs; self-containment by quartiles within
# each level (the share of resident workers who work in their own area falls as areas get smaller)
csize = lambda j: 'Regional hub' if j >= 100000 else 'Major' if j >= 50000 else 'Large' if j >= 25000 else 'Medium' if j >= 10000 else 'Small'
esize = lambda j: 'Major hub' if j >= 40000 else 'Large' if j >= 15000 else 'Medium' if j >= 8000 else 'Small'
for c in C: c.append(csize(c[6]))
for e in E: e.append(esize(e[4])); e.append(EFAM[e[0]])
import statistics
SCL = ['High self-containment', 'Moderate', 'Low', 'Very low']
def sc_grade(vals):
    q = statistics.quantiles([v for v in vals if v is not None], n=4)
    return q, (lambda v: None if v is None else SCL[0] if v >= q[2] else SCL[1] if v >= q[1] else SCL[2] if v >= q[0] else SCL[3])
cuts = {}
for lv in ('d', 'sd'):
    q, g = sc_grade([x[7] for x in JH[lv]]); cuts[lv] = q
    for x in JH[lv]: x.append(g(x[7]))
q, g = sc_grade([h[9] for h in H]); cuts['c'] = q
for h in H: h.append(g(h[9]))
PAY = [[x['metro'], x['community'], x['kind'], int(x['jobs_sector']), int(x['moved']), x['to']] for x in rd('payroll_sources.csv')]
json.dump({'payroll': PAY, 'metros': title, 'centres': C, 'emp': E, 'jh': JH, 'mom': M, 'mom_counties': MC, 'settle': SR, 'sv_tracts': SV, 'sv_pop': SP, 'sat_towns': sat_towns, 'lm_sd': LMS, 'sc_cuts': cuts}, open(os.path.join(O, 'data.json'), 'w'), separators=(',', ':'))
json.dump(H, open(os.path.join(O, 'hoods.json'), 'w'), separators=(',', ':'))
for f in ('data.json', 'hoods.json', 'geo.json'): print(f, round(os.path.getsize(os.path.join(O, f)) / 1e6, 2), 'MB')
