"""Where would a lower sub-metro floor (450k, the separation rule's) give better sub-metros? (owner, 2026-12-20)

For every sub-metro in the 26 metros with sub-metros, try every split into two parts that are contiguous unions of
whole districts with 450,000+ residents each, and score before and after:
  vote spread   population-weighted SD of the 2024 presidential margin across community areas inside the unit
  income spread the same for log median household income
  compactness   Polsby-Popper of the unit's shape (population-weighted over the units)
A split is a candidate when it lowers both spreads and does not make the units less compact on average.
usage (from regions/): python3 pilot/floor_review/scan.py  -> pilot/floor_review/candidates.csv
"""
import csv, json, math, collections, itertools, os, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape
from shapely.ops import unary_union, transform
import pyproj
T = pyproj.Transformer.from_crs(4326, 5070, always_xy=True).transform
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8')))
S = {r['subregion_id']: r for r in rd('metros/subregions.csv')}
D = {r['district_id']: r for r in rd('metros/districts.csv') if r['subregion_id']}
DG = {f['properties']['district_id']: shape(f['geometry']).buffer(0) for f in json.load(open('metros/districts.geojson'))['features'] if f['properties']['district_id'] in D}
CX = {r['community_id']: r['district_id'] for r in rd('metros/crosswalk_community_metro.csv')}
vals = collections.defaultdict(list)   # district -> [(pop, vote, income)]
for cb in sorted({S[s]['cbsa'] for s in S}):
    f = json.load(open(f'atlas/communities/{cb}.json')); ix = {k: i for i, k in enumerate(f['fields'])}
    for c, a in f['areas'].items():
        if a['k'] == 'special': continue
        v = a['v']; p = v[ix['pop2025']] or 0
        if p > 0 and c in CX: vals[CX[c]].append((p, v[ix['pres_margin_2024']], v[ix['median_hh_income']]))
def spread(ds, k, log=False):
    xs = [(p, (math.log(max(x[k], 1)) if log else x[k])) for d in ds for x in vals[d] for p in [x[0]] if x[k] is not None]
    W = sum(w for w, _ in xs); m = sum(w * v for w, v in xs) / W
    return math.sqrt(sum(w * (v - m) ** 2 for w, v in xs) / W)
pop = lambda ds: sum(int(D[d]['pop2025']) for d in ds)
def pp(ds):
    g = transform(T, unary_union([DG[d] for d in ds]).buffer(0)); return 4 * math.pi * g.area / g.length ** 2
def score(parts):
    P = sum(pop(x) for x in parts)
    return {k: sum(pop(x) * f(x) for x in parts) / P for k, f in (('vote', lambda x: spread(x, 1)), ('inc', lambda x: spread(x, 2, True)), ('pp', pp))}
def connected(ds):
    ds = list(ds); seen = {ds[0]}; st = [ds[0]]
    while st:
        a = st.pop()
        for b in ds:
            if b not in seen and DG[a].buffer(0.002).intersects(DG[b]): seen.add(b); st.append(b)
    return len(seen) == len(ds)
out = []
for s, r in S.items():
    ds = [d for d in D if D[d]['subregion_id'] == s]
    if len(ds) < 2: continue
    before = score([ds])
    for k in range(1, len(ds)):
        for A in itertools.combinations(ds, k):
            B = [d for d in ds if d not in A]
            if A[0] != min(ds) and k * 2 == len(ds): pass
            if pop(A) < 450_000 or pop(B) < 450_000 or not connected(A) or not connected(B): continue
            if k > len(ds) - k or (k * 2 == len(ds) and min(ds) not in A): continue
            after = score([list(A), B])
            out.append({'cbsa': r['cbsa'], 'metro': r['cbsa_title'].split(',')[0], 'submetro': r['name'], 'pop': int(r['pop2025']),
                        'part_a': '; '.join(D[d]['name'] for d in A), 'pop_a': pop(A), 'part_b': '; '.join(D[d]['name'] for d in B), 'pop_b': pop(B),
                        'vote_before': round(before['vote'], 1), 'vote_after': round(after['vote'], 1),
                        'inc_before': round(before['inc'], 3), 'inc_after': round(after['inc'], 3),
                        'pp_before': round(before['pp'], 3), 'pp_after': round(after['pp'], 3)})
for o in out:
    o['gain'] = round((o['vote_before'] - o['vote_after']) / max(o['vote_before'], 1) + (o['inc_before'] - o['inc_after']) / max(o['inc_before'], 0.01) + (o['pp_after'] - o['pp_before']) / max(o['pp_before'], 0.01), 3)
best = {}
for o in sorted(out, key=lambda o: -o['gain']):
    best.setdefault((o['cbsa'], o['submetro']), o)
rows = sorted(best.values(), key=lambda o: -o['gain'])
w = csv.DictWriter(open('pilot/floor_review/candidates.csv', 'w', newline=''), list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(S), 'sub-metros;', len(out), 'two-way splits tested;', len(rows), 'sub-metros with a feasible split')
for o in rows[:25]:
    print(f"{o['gain']:+.2f} {o['metro'][:14]:14s} {o['submetro'][:34]:34s} {o['pop']/1e6:.2f}M -> {o['pop_a']//1000}k [{o['part_a'][:60]}] + {o['pop_b']//1000}k | vote {o['vote_before']}->{o['vote_after']} inc {o['inc_before']}->{o['inc_after']} pp {o['pp_before']}->{o['pp_after']}")
