"""Contiguity of the CSA-anchored flow regions at county level (2026-12-27). usage (from regions/): python3 pilot/csa_regions/contiguity.py"""
import json, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.strtree import STRtree
I = json.load(open('pilot/csa_regions/inputs.json')); R = json.load(open('pilot/csa_regions/regions.json'))
geo = collections.defaultdict(list); pop = collections.Counter()
for f in json.load(open('units/atlas_units.geojson'))['features']:
    p = f['properties']; c = p['county_fips']
    if c[:2] in ('02', '15', '72'): continue
    geo[c].append(shape(f['geometry']).buffer(0)); pop[c] += p.get('pop2025_est') or p.get('pop2025') or 0
G = {c: unary_union(v) for c, v in geo.items()}
def unit_of(c): return I['county_cbsa'].get(c) or 'c' + c
reg = {}; miss = []
for c in G:
    u = R['unit'].get(unit_of(c))
    if u: reg[c] = u['r']
    else: miss.append(c)
ids = list(G); tree = STRtree([G[c] for c in ids]); adj = collections.defaultdict(set)
for i, c in enumerate(ids):
    g = G[c].buffer(0.002)
    for j in tree.query(g):
        if j != i and g.intersects(G[ids[j]]): adj[c].add(ids[j])
comp = collections.defaultdict(list)
for r in set(reg.values()):
    cs = [c for c in reg if reg[c] == r]; seen = set(); parts = []
    for s in cs:
        if s in seen: continue
        st = [s]; seen.add(s); part = []
        while st:
            x = st.pop(); part.append(x)
            for y in adj[x]:
                if y not in seen and reg.get(y) == r: seen.add(y); st.append(y)
        parts.append(part)
    parts.sort(key=lambda p: -sum(pop[c] for c in p)); comp[r] = parts
name = {x['id']: x['name'] for x in R['regions']}
bad = {r: p for r, p in comp.items() if len(p) > 1}
print('counties', len(G), 'unmapped', len(miss), miss[:5], '| regions with detached parts', len(bad))
out = []
for r, parts in sorted(bad.items(), key=lambda x: -sum(pop[c] for p in x[1][1:] for c in p)):
    for p in parts[1:]:
        out.append({'region': r, 'counties': p, 'pop': sum(pop[c] for c in p)})
        print(f"{name[r][:40]:40s} detached {len(p)} counties {sum(pop[c] for c in p)/1e3:6.0f}k: {', '.join(p[:6])}")
json.dump({'county_region': reg, 'detached': out, 'adj': {c: sorted(v) for c, v in adj.items()}}, open('pilot/csa_regions/contiguity.json', 'w'))
