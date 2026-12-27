"""Data for the CSA-level and flow-regions mock-up (2026-12-27). usage (from regions/): python3 pilot/csa_regions/build_mockup_data.py OUTDIR"""
import json, csv, collections, sys, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
OUT = sys.argv[1]
I = json.load(open('pilot/csa_regions/inputs.json')); R = json.load(open('pilot/csa_regions/regions.json')); C = json.load(open('pilot/csa_regions/contiguity.json'))
pop = collections.Counter()
for u in csv.DictReader(open('units/atlas_units.csv')): pop[u['county_fips']] += float(u['pop2025_est'] or 0)
cov = set(I['covered']); S = list(csv.DictReader(open('metros/subregions.csv'))); D = list(csv.DictReader(open('metros/districts.csv')))
nsub = collections.Counter(r['cbsa'] for r in S); ndis = collections.Counter(r['cbsa'] for r in D)
def r4(g):
    return json.loads(json.dumps(mapping(g), default=float), parse_float=lambda x: round(float(x), 4))
def simp(f, tol): return r4(shape(f['geometry']).buffer(0).simplify(tol, preserve_topology=True))
subg = {f['properties']['subregion_id']: f for f in json.load(open('metros/subregions.geojson'))['features']}
disg = {f['properties']['district_id']: f for f in json.load(open('metros/districts.geojson'))['features']}
county_of = collections.defaultdict(list)
for f, cb in I['county_cbsa'].items(): county_of[cb].append(f)
members = collections.defaultdict(list)
for cb, c in I['cbsa_csa'].items(): members[c].append(cb)
pick = [c for c, m in members.items() if sum(x in cov for x in m) > 1] + ['176', '122', '220', '500', '206']
csas = []
for c in pick:
    m = members[c]; mem = []
    for cb in sorted(m, key=lambda x: -sum(pop[f] for f in county_of[x])):
        P = sum(pop[f] for f in county_of[cb])
        e = {'cbsa': cb, 'name': I['cbsa_name'][cb], 'covered': cb in cov, 'type': I['cbsa_type'][cb], 'pop': round(P), 'counties': county_of[cb]}
        if cb in cov:
            e['sub'] = nsub[cb]; e['dist'] = ndis[cb]
            if nsub[cb]: e['inner'] = [{'n': r['name'], 'g': simp(subg[r['subregion_id']], 0.004)} for r in S if r['cbsa'] == cb and r['subregion_id'] in subg]; e['inner_kind'] = 'sub-metros'
            else: e['inner'] = [{'n': r['name'], 'g': simp(disg[r['district_id']], 0.004)} for r in D if r['cbsa'] == cb and r['district_id'] in disg]; e['inner_kind'] = 'districts'
        mem.append(e)
    csas.append({'csa': c, 'name': I['csa_name'][c], 'pop': round(sum(x['pop'] for x in mem)), 'members': mem})
csas.sort(key=lambda x: -x['pop'])
json.dump({'csas': csas, 'stats': {'csas_with_covered': sum(1 for c, m in members.items() if any(x in cov for x in m)),
           'multi': sum(1 for c, m in members.items() if sum(x in cov for x in m) > 1), 'not_in_csa': sorted(I['cbsa_name'][x] for x in cov if x in I['cbsa_name'] and x not in I['cbsa_csa'])}},
          open(f'{OUT}/csa_mock.json', 'w'), separators=(',', ':'))
# flow regions: county -> region, plus flags
def counties_of_unit(u): return county_of[u] if not u.startswith('c') else [u[1:]]
close = []
for x in R['close']:
    cs = counties_of_unit(x['code']) if 'code' in x else [f for cb in members[[k for k, v in I['csa_name'].items() if v == x['name']][0]] for f in county_of[cb]]
    close.append({**x, 'counties': cs})
blocks = sorted(R['blocks'], key=lambda b: -b['pop'])
big = [{'name': b['name'], 'pop': b['pop'], 'to': b['to'], 'alt': b['second'], 'ratio': round(2.718281828 ** b['margin'], 2),
        'counties': [f for cb in members[b['csa']] for f in county_of[cb]]} for b in blocks if b['pop'] >= 400000]
json.dump({'regions': R['regions'], 'county': C['county_region'], 'close': close, 'ties': R['ties'], 'big': big, 'detached': C['detached']},
          open(f'{OUT}/regions_mock.json', 'w'), separators=(',', ':'))
print('csas', len(csas), 'close', len(close), 'big', len(big), 'detached', len(C['detached']))
