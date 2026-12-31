"""Metro review diagnostics (2026-12-21; first used for Los Angeles): diagnostics for today's geography (release 3.5).
Lenses: geographic (size, compactness, parts, county/city splits), economic (income, jobs per resident),
cultural/political (2024 margin, education, tenure spreads). Race, birthplace and religion are not used.
usage (from regions/): python3 pilot/chi_review/diag.py [CBSA]
"""
import csv, json, math, re, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape
from shapely.ops import unary_union, transform
import pyproj
import sys
CB = sys.argv[1] if len(sys.argv) > 1 else '16980'
T = pyproj.Transformer.from_crs(4326, 5070, always_xy=True).transform
rows = lambda p: list(csv.DictReader(open(p, encoding='utf-8')))
CM = {r['community_id']: r for r in rows('metros/crosswalk_community_metro.csv') if r['cbsa'] == CB}
SDX = {r['subdistrict_id']: r for r in rows('metros/crosswalk_subdistrict_metro.csv') if r['cbsa'] == CB}
DX = {r['district_id']: r for r in rows('metros/districts.csv') if r['cbsa'] == CB}
SX = {r['subregion_id']: r for r in rows('metros/subregions.csv') if r['cbsa'] == CB}
CF = json.load(open(f'atlas/communities/{CB}.json')); IX = {f: i for i, f in enumerate(CF['fields'])}
G = {f['properties']['community_id']: shape(f['geometry']).buffer(0) for f in json.load(open('pieces/community_areas.geojson'))['features'] if f['properties']['community_id'] in CM}
NAME = {c: CF['areas'][c]['n'] for c in CM}
POP = {c: float(CM[c]['pop2025']) for c in CM}
val = lambda c, f: CF['areas'][c]['v'][IX[f]]
SPECIAL = {c for c in CM if CF['areas'][c]['k'] == 'special'}
def wm(cs, f):
    xs = [(POP[c], val(c, f)) for c in cs if c not in SPECIAL and val(c, f) is not None and POP[c] > 0]
    W = sum(w for w, _ in xs); return sum(w * v for w, v in xs) / W if W else None
def spread(cs, f, log=False):
    xs = [(POP[c], val(c, f)) for c in cs if c not in SPECIAL and POP[c] > 0 and val(c, f) is not None]
    W = sum(w for w, _ in xs)
    if len(xs) < 2 or not W: return None
    t = (lambda v: math.log(max(v, 1))) if log else (lambda v: v)
    m = sum(w * t(v) for w, v in xs) / W
    return math.sqrt(sum(w * (t(v) - m) ** 2 for w, v in xs) / W)
def pp(g):
    h = transform(T, g); return 4 * math.pi * h.area / h.length ** 2 if h.length else 0
def ug(cs): return unary_union([G[c].buffer(0.0003) for c in cs]).buffer(-0.0003)
sd_cs = collections.defaultdict(list)
for c in CM: sd_cs[CM[c]['parent_id']].append(c)
d_cs = collections.defaultdict(list)
for s, cs in sd_cs.items(): d_cs[SDX[s]['district_id']] += cs
s_cs = collections.defaultdict(list)
for d, cs in d_cs.items(): s_cs[DX[d]['subregion_id']] += cs
def line(lv, k, name, cs, ind=''):
    g = ug(cs); parts = len(getattr(g, 'geoms', [g]))
    jobs = sum((val(c, 'qcew_jobs') or 0) for c in cs); P = sum(POP[c] for c in cs)
    vs, ins = spread(cs, 'pres_margin_2024'), spread(cs, 'median_hh_income', True)
    print(f"{ind}{k:16s} {name[:44]:44s} {P/1e3:6.0f}k pp {pp(g):.2f} pt {parts} | D{wm(cs,'pres_margin_2024'):+5.0f} sd {vs or 0:4.1f} | inc ${wm(cs,'median_hh_income')/1e3:4.0f}k sd {ins or 0:.2f} | BA {wm(cs,'share_bachelors'):3.0f}% own {wm(cs,'share_owner_occupied'):3.0f}% | jobs/res {jobs/P if P else 0:.2f}")
SXN = lambda s: SX[s]['name'] if s in SX else 'Whole metro (no sub-metros)'   # metros under 2.5M have none
for s in sorted(s_cs, key=SXN):
    line('s', s or CB, SXN(s), s_cs[s])
    for d in sorted([d for d in d_cs if DX[d]['subregion_id'] == s], key=lambda d: DX[d]['name']):
        line('d', d, DX[d]['name'], d_cs[d], '  ')
        for sd in sorted([x for x in sd_cs if SDX[x]['district_id'] == d], key=lambda x: SDX[x]['name']):
            line('sd', sd, SDX[sd]['name'], sd_cs[sd], '    ')
# naming flags
comp = [c for c in CM if re.search(r'\((North|South|East|West|Central|[NSEW][a-z]*west|[NSEW][a-z]*east)', NAME[c])]
print('\ncommunity areas', len(CM), 'compass-suffix names', len(comp), 'special', len(SPECIAL))
print('sizes: sd', sorted(round(sum(POP[c] for c in v)/1e3) for v in sd_cs.values())[:8], '...', sorted(round(sum(POP[c] for c in v)/1e3) for v in sd_cs.values())[-5:])
