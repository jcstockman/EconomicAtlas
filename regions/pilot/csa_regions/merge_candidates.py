"""Merge candidates among the CSA-anchored flow regions (owner, 2026-12-27: "identify good candidates for merger into
neighbors (size, population, compactness)"). For each region: residents, area, compactness (Polsby-Popper of its county
union, Albers equal-area), commuting self-containment, and the share of its outside flows (commuting, migration, patient
travel; mean of the three shares) going to each touching region. usage (from regions/): python3 pilot/csa_regions/merge_candidates.py"""
import json, collections, math, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape
from shapely.ops import unary_union, transform
import pyproj
T = pyproj.Transformer.from_crs(4326, 5070, always_xy=True).transform
I = json.load(open('pilot/csa_regions/inputs.json')); R = json.load(open('pilot/csa_regions/regions.json'))
F = json.load(open('pilot/csa_regions/final.json')); C = json.load(open('pilot/csa_regions/contiguity.json'))
net = json.load(open('../atlas_app/frozen/data/regions/network_cbsa.json'))
UR = F['unit_region']; CR = F['county_region']
name = {r['id']: r['name'] for r in R['regions']}; kind = {r['id']: r['kind'] for r in R['regions']}
flows = net['flows']; fi = {f: flows.index(f) for f in ('comm', 'mig', 'pat')}
units = net['units']; uf = net['unit_fields']; lw = uf.index('live_work'); tc = uf.index('T_comm')
code = [u[0] for u in units]; reg = [UR.get(c) for c in code]
tix = [uf.index('T_comm'), uf.index('T_mig'), uf.index('T_pat')]
tot = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
for u, r in zip(units, reg):
    if r:
        for k in range(3): tot[r][k] += (u[tix[k]] if len(u) > tix[k] else 0) or 0
pop = collections.Counter(); live = collections.Counter(); tcomm = collections.Counter()
for u, r in zip(units, reg):
    if r: pop[r] += u[2]; live[r] += (u[lw] if len(u) > lw else 0) or 0; tcomm[r] += (u[tc] if len(u) > tc else 0) or 0
pair = collections.defaultdict(lambda: [0.0, 0.0, 0.0]); inner = collections.Counter()
for e in net['edges']:
    a, b = reg[e[0]], reg[e[1]]
    if not a or not b: continue
    g_ = lambda k: (e[3 + fi[k]] if len(e) > 3 + fi[k] else 0) or 0   # trailing zero flows are left off
    v = [g_('comm'), g_('mig'), g_('pat')]
    if a == b: inner[a] += v[0]; continue
    for x, y in ((a, b), (b, a)):
        p = pair[(x, y)]
        for k in range(3): p[k] += v[k]
ext = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
for (a, b), v in pair.items():
    for k in range(3): ext[a][k] += v[k]
# geometry
geo = collections.defaultdict(list)
for f in json.load(open('units/atlas_units.geojson'))['features']:
    c = f['properties']['county_fips']
    if c in CR: geo[CR[c]].append(shape(f['geometry']).buffer(0))
touch = collections.defaultdict(set)
for c, ns in C['adj'].items():
    for n in ns:
        if CR.get(c) and CR.get(n) and CR[c] != CR[n]: touch[CR[c]].add(CR[n])
rows = []
live_ids = set(UR.values())
for r in [r for r in name if r in live_ids]:
    g = transform(T, unary_union(geo[r])) if geo[r] else None
    area = g.area / 1e6 if g else 0; pp = 4 * math.pi * g.area / g.length ** 2 if g and g.length else 0
    shares = {}
    for b in touch[r]:
        v = pair.get((r, b), [0, 0, 0]); s = [v[k] / ext[r][k] if ext[r][k] else 0 for k in range(3)]
        t = [v[k] / tot[r][k] if tot[r][k] else 0 for k in range(3)]   # tie: share of the region's own totals
        shares[b] = (sum(t) / 3, s, t)
    top = sorted(shares.items(), key=lambda x: -x[1][0])[:3]
    sc = (live[r] + inner[r]) / tcomm[r] if tcomm[r] else None
    rows.append({'id': r, 'name': name[r], 'kind': kind[r], 'pop': round(pop[r]), 'area': round(area), 'pp': round(pp, 3), 'self': round(sc, 3) if sc else None,
                 'top': [{'id': b, 'name': name[b], 'tie': round(v[0], 3), 'share': round(sum(v[1]) / 3, 3), 'comm': round(v[2][0], 3), 'mig': round(v[2][1], 3), 'pat': round(v[2][2], 3), 'pop': round(pop[b])} for b, v in top]})
def grade(x):
    # good: under 1M residents and a tie of 8%+ to one touching region (commuting, migration and patient travel, as shares
    # of the region's own totals); possible: under 1.5M with a tie of 6%+, or under 1M with 4%+ and a loose shape
    t = x['top'][0] if x['top'] else None
    if not t: return 'none'
    if x['pop'] < 1_000_000 and t['tie'] >= 0.08: return 'good'
    if (x['pop'] < 1_500_000 and t['tie'] >= 0.06) or (x['pop'] < 1_000_000 and x['pp'] < 0.15 and t['tie'] >= 0.04): return 'possible'
    return ''
for x in rows: x['grade'] = grade(x)
rows.sort(key=lambda x: ({'good': 0, 'possible': 1}.get(x['grade'], 2), -(x['top'][0]['tie'] if x['top'] else 0)))
json.dump(rows, open('pilot/csa_regions/merge_candidates.json', 'w'), indent=0)
print('good', sum(x['grade'] == 'good' for x in rows), 'possible', sum(x['grade'] == 'possible' for x in rows))
for x in rows:
    if x['grade'] in ('good', 'possible'):
        t = x['top'][0]; print(f"{x['grade']:8s} {x['name'][:32]:32s} {x['pop']/1e3:6.0f}k {x['area']:7d} km2 pp {x['pp']:.2f} self {x['self'] or 0:.2f} -> {t['name'][:28]:28s} tie {t['tie']*100:4.1f}% (c{t['comm']*100:.1f} m{t['mig']*100:.1f} p{t['pat']*100:.1f}) share {t['share']*100:.0f}% [{x['kind']}]")
