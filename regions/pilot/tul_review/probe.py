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
by = {NAME[c]: c for c in CM}
assert len(by) == len(CM)
def grp(label, names):
    cs = [by[n] for n in names]
    g = ug(cs); parts = len(getattr(g,'geoms',[g]))
    print(f"{label:44s} {sum(POP[c] for c in cs)/1e3:5.0f}k pp {pp(g):.2f} pt {parts} D{wm(cs,'pres_margin_2024'):+4.0f} sd {spread(cs,'pres_margin_2024') or 0:4.1f} inc sd {spread(cs,'median_hh_income',True) or 0:.2f}")
    return cs
sd = lambda k: [NAME[c] for c in sd_cs['46140-'+k]]
print('districts A (six)')
grp('North Tulsa, Downtown & Midtown', sd('SD014')+sd('SD015'))
grp('East & South Tulsa', sd('SD017')+sd('SD016'))
grp('Sand Springs, Sapulpa & Creek County', sd('SD013')+sd('SD012'))
grp('Broken Arrow, Bixby & Jenks', sd('SD008')+sd('SD019'))
grp('Coweta, Wagoner & Okmulgee', sd('SD010')+sd('SD018'))
grp('Owasso, Claremore & Skiatook', sd('SD007')+sd('SD009')+sd('SD011'))
print('alt B: West Tulsa with Sand Springs')
grp('North & West Tulsa & Sand Springs', sd('SD014')+sd('SD015')+sd('SD013'))
grp('Sapulpa & Creek County', sd('SD012'))
print('sub-districts')
EN=['Longview & Metcalfe-Magic Circle','Mayo, Turner Park & Fair','Eastland & Cooper & East Woods','Stone Ridge']
grp('East Tulsa north', EN); grp('East Tulsa south', [n for n in sd('SD017') if n not in EN])
print('parts')
for lab,ns in (('SD015',sd('SD015')),('SD008',sd('SD008')),('NTDM',sd('SD014')+sd('SD015')),('EST',sd('SD017')+sd('SD016')),('SSC',sd('SD013')+sd('SD012')),('CWO',sd('SD010')+sd('SD018')),('BBJ',sd('SD008')+sd('SD019')),('EN',EN),('ES',[n for n in sd('SD017') if n not in EN])):
    g=ug([by[n] for n in ns]); print(lab, [(round(p.area*1e4,3), [n for n in ns if G[by[n]].intersects(p)][:3]) for p in getattr(g,'geoms',[g])])
