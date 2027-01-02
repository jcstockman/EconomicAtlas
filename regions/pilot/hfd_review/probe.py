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
sd = lambda k: [NAME[c] for c in sd_cs['25540-'+k]]
SW=['South Windsor']
print('districts A')
grp('Hartford, West Hartford & Windsor', sd('SD013')+sd('SD011')+sd('SD012'))
grp('New Britain, Wethersfield & Southington', sd('SD015')+sd('SD016')+sd('SD014'))
grp('East Hartford, Manchester & Glastonbury', sd('SD017')+sd('SD019')+sd('SD018')+SW)
grp('Farmington Valley & Enfield', sd('SD021')+sd('SD020')+sd('SD022'))
grp('Vernon, Tolland & Storrs', [n for n in sd('SD023') if n not in SW]+sd('SD024'))
grp('Lower Connecticut River Valley', sd('SD025')+sd('SD026'))
print('districts B (Hartford with East Hartford)')
grp('Hartford & East Hartford', sd('SD013')+sd('SD017'))
grp('West Hartford & Farmington Valley', sd('SD011')+sd('SD021')+sd('SD020'))
grp('Windsor, Bloomfield & Enfield', sd('SD012')+sd('SD022'))
grp('Manchester, Glastonbury & South Windsor', sd('SD019')+sd('SD018')+SW)
print('sub-districts')
HN=['Blue Hills','Northeast Hartford','Hartford North Meadows','Downtown Hartford & Asylum Hill']
grp('Hartford north', HN); grp('Hartford south', [n for n in sd('SD013') if n not in HN])
grp('Manchester & South Windsor', sd('SD019')+SW)
grp('Vernon, Tolland & Ellington', [n for n in sd('SD023') if n not in SW])
SH=['Clinton','Killingworth & Westbrook','Old Saybrook','Old Lyme & Essex','Deep River & Chester']
grp('Shoreline', SH); grp('Haddam, East Hampton & Durham', [n for n in sd('SD026') if n not in SH])
print('parts')
for lab,ns in (('SD017',sd('SD017')),('SD018',sd('SD018')),('FVE',sd('SD021')+sd('SD020')+sd('SD022')),('HN',HN),('Haddam',[n for n in sd('SD026') if n not in SH]),('Shore',SH)):
    g=ug([by[n] for n in ns]); print(lab, [(round(p.area*1e4,3), [n for n in ns if G[by[n]].intersects(p)][:3]) for p in getattr(g,'geoms',[g])])
