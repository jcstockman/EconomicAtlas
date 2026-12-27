"""Data for the CSA-level and flow-regions mock-up (2026-12-27). usage (from regions/): python3 pilot/csa_regions/build_mockup_data.py OUTDIR"""
import json, csv, collections, sys, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
OUT = sys.argv[1]
I = json.load(open('pilot/csa_regions/inputs.json')); R = json.load(open('pilot/csa_regions/regions.json')); C = json.load(open('pilot/csa_regions/contiguity.json'))
FIN = json.load(open('pilot/csa_regions/final.json'))
for r in R['regions']:
    us = [u for u, x in FIN['unit_region'].items() if x == r['id']]; r['units'] = len(us); r['pop'] = round(sum(R['unit'][u]['pop'] for u in us))
R['regions'] = [r for r in R['regions'] if r['units']]   # regions merged away (owner decisions) drop out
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
import math, os
BASE = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
CFG = json.load(open('pilot/csa_regions/config.json'))
rname = {r['id']: r['name'] for r in R['regions']}
rname0 = {r['id']: r['name'] for r in json.load(open('pilot/csa_regions/regions.json'))['regions']}
remote = []
for r in R['regions']:
    if r['kind'] not in ('csa-extra', 'metro-extra'): continue
    key = r['id'][3:] if r['id'].startswith('csa') else r['id'][4:]
    mems = members[key] if r['id'].startswith('csa') else [key]
    if not any(m in CFG.get('extra_cbsa', []) for m in mems): continue
    ex = [m for m in mems if m in CFG['extra_cbsa']][0]; inv = {v: k for k, v in CFG.get('reanchor', {}).items()}; names = {I['cbsa_name'][ex]}
    while ex in inv: ex = inv[ex]; names.add(I['cbsa_name'][ex])
    rnd = next((i + 1 for i, x in enumerate(CFG.get('rounds', [])) if names & set(x['added'])), None)
    lead = max(mems, key=lambda m: sum(pop[f] for f in county_of[m]))
    bu = BASE['unit'].get(lead) if BASE else None
    remote.append({'id': r['id'], 'name': r['name'], 'pop': r['pop'], 'units': r['units'], 'lead': I['cbsa_name'][lead], 'was': (BASE and {x['id']: x['name'] for x in BASE['regions']}.get(bu['r'])) or '',
                   'km': bu['km'] if bu else None, 'link': round(math.exp(-bu['d']) * 100, 2) if bu else None, 'round': rnd})
remote.sort(key=lambda x: -x['pop'])
extra14 = [{'id': r['id'], 'name': r['name'], 'pop': r['pop'], 'units': r['units']} for r in R['regions'] if r['kind'] == 'csa-extra' and r['id'][3:] in CFG.get('extra_csa', [])]
left = []
for code, u in sorted(R['unit'].items(), key=lambda x: -x[1]['pop']):
    if u['how'] == 'anchor' or code.startswith('c') or u['pop'] < 80000: continue
    if math.exp(-u['d']) < 0.01 or u['km'] > 300: left.append({'name': u['name'], 'pop': u['pop'], 'to': rname[u['r']], 'km': u['km'], 'link': round(math.exp(-u['d']) * 100, 2)})
WATER = {'51001', '51131', '25007', '25019', '53055', '24011', '24035', '24029', '24019', '24045', '24039', '24041', '24047', '51073', '51700', '51650', '51735', '51095', '51830', '51199', '51115', '51119', '26003', '26033', '26097', '26153', '26041', '26103', '26109', '26043', '26071', '26095'}
unit_of = lambda c: I['county_cbsa'].get(c) or 'c' + c
det = []
for d in C['detached']:
    us = {unit_of(c) for c in d['counties']}; main = max(us, key=lambda u: R['unit'][u]['pop']); U = R['unit'][main]
    touch = collections.Counter(C['county_region'][n] for c in d['counties'] for n in C['adj'].get(c, []) if C['county_region'].get(n) != d['region'])
    water = any(c in WATER for c in d['counties'])
    det.append({**d, 'main': U['name'], 'water': water, 'touch': [rname0[t] for t, _ in touch.most_common(3)], 'top': [[rname0[a], round(math.exp(-v) * 100, 2)] for a, v in U['top'][:3]]})
json.dump({'regions': R['regions'], 'county': FIN['county_region'], 'close': close, 'ties': R['ties'], 'big': big, 'detached': det, 'moves': FIN['moves'], 'water_kept': FIN['water_kept'], 'remote': remote, 'extra14': extra14, 'left': left,
           'merged': [['San Diego-Chula Vista-Carlsbad, CA', 'Los Angeles-Long Beach, CA'], ['Palm Bay-Melbourne-Titusville, FL', 'Orlando-Lakeland-Deltona, FL']], 'reanchor': [[I['cbsa_name'][a], I['cbsa_name'][b]] for a, b in CFG.get('reanchor', {}).items()],
           'merged_into': [[rname0.get(a, a), rname0.get(b, b)] for a, b in FIN.get('merged_into', {}).items()], 'far': {'base': sum(u['pop'] for u in BASE['unit'].values() if u.get('km', 0) > 300) if BASE else None, 'now': sum(u['pop'] for u in R['unit'].values() if u['km'] > 300)}},
          open(f'{OUT}/regions_mock.json', 'w'), separators=(',', ':'))
print('csas', len(csas), 'close', len(close), 'big', len(big), 'detached', len(C['detached']))
