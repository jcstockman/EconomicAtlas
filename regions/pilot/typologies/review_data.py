"""Data for the typology review page: OUT/data.json (centres, employment districts, jobs-housing, momentum, settlement
cases, neighbourhood summary) and OUT/hoods.json (one row per community area: [id, name, metro, type, residents])."""
import collections, csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..'); O = sys.argv[1]
rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, 'out', f))))
title = {r['cbsa']: r['cbsa_title'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv')))}
num = lambda x, k, n=3: round(float(x[k] or 0), n)
C = [[x['centre_id'], x['cbsa'], x['name'], x['kind'], x['function'], x['position'], int(x['wac_jobs']), num(x, 'km_cbd', 1), x['flags'],
      {k: num(x, 'sh_' + k) for k in ('office', 'corporate', 'government', 'medical', 'university', 'visitor', 'retail', 'industrial')},
      num(x, 'hi_pay'), num(x, 'jobs_per_res', 1)] for x in rd('centre_types.csv')]
E = [[x['district_id'], x['cbsa'], x['name'], x['type'], int(x['jobs']), num(x, 'km2', 1), x['port'].split(',')[0],
      {k: num(x, k) for k in ('mfg', 'whsl', 'transp', 'constr', 'util', 'airport_land')}] for x in rd('employment_districts.csv')]
JH = {lv: [[x['id'], x['cbsa'], x['name'], x['role'], int(x['jobs']), int(x['resident_workers']), num(x, 'jobs_per_worker', 2), num(x, 'self_containment')]
           for x in rd(f)] for lv, f in (('d', 'jobs_housing_districts.csv'), ('sd', 'jobs_housing_subdistricts.csv'))}
M = [[x['cbsa'], x['title'], x['kind'][:5], x['type'], int(x['jobs19']), num(x, 'change', 1), num(x, 'vs_nation', 1), x['top_gain'], x['top_loss']] for x in rd('momentum_types_cbsas.csv')]
MC = collections.Counter(x['type'] for x in rd('momentum_types_counties.csv'))
SR = [[x['case'][0], x['id'], x['name'], x['metro'], int(x['residents']), x['detail']] for x in rd('settlement_review.csv')]
H = [[x['community_id'], x['name'], x['metro'], x['type'], round(float(x['pop2025'] or 0))] for x in rd('neighbourhood_types.csv')]
os.makedirs(O, exist_ok=True)
json.dump({'metros': title, 'centres': C, 'emp': E, 'jh': JH, 'mom': M, 'mom_counties': MC, 'settle': SR}, open(os.path.join(O, 'data.json'), 'w'), separators=(',', ':'))
json.dump(H, open(os.path.join(O, 'hoods.json'), 'w'), separators=(',', ':'))
for f in ('data.json', 'hoods.json', 'geo.json'): print(f, round(os.path.getsize(os.path.join(O, f)) / 1e6, 2), 'MB')
