"""Briefs for the Dallas-Fort Worth community-area naming pass (2026-12-21): every area whose name carries a compass
suffix in brackets, a compass prefix or a colon qualifier. usage (from regions/): python3 pilot/dfw_review/naming_briefs.py"""
import csv, json, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape
CB = '19100'; OUT = 'pilot/dfw_review/naming'
rows = lambda p: list(csv.DictReader(open(p, encoding='utf-8')))
CM = {r['community_id']: r for r in rows('metros/crosswalk_community_metro.csv') if r['cbsa'] == CB}
SDX = {r['subdistrict_id']: r for r in rows('metros/crosswalk_subdistrict_metro.csv') if r['cbsa'] == CB}
SUM = {r['community_id']: r for r in rows('pieces/community_areas_summary.csv') if r['community_id'] in CM}
CF = json.load(open(f'atlas/communities/{CB}.json'))
NAME = {c: CF['areas'][c]['n'] for c in CM}
G = {f['properties']['community_id']: shape(f['geometry']).buffer(0) for f in json.load(open('pieces/community_areas.geojson'))['features'] if f['properties']['community_id'] in CM}
import collections as _c
CTY = _c.defaultdict(lambda: 'county', {'48113': 'Dallas County, TX', '48439': 'Tarrant County, TX', '48085': 'Collin County, TX', '48121': 'Denton County, TX', '48139': 'Ellis County, TX', '48257': 'Kaufman County, TX', '48397': 'Rockwall County, TX', '48231': 'Hunt County, TX', '48251': 'Johnson County, TX', '48367': 'Parker County, TX', '48497': 'Wise County, TX'})
import re
PAT = re.compile(r'^(Far |North|South|East|West|Central|Northeast|Northwest|Southeast|Southwest)\b|\(|: ')
todo = [c for c in CM if PAT.search(NAME[c])]
def group(c):
    k = CM[c]['unit_id'][:5]
    return {'48113': 'dallas', '48439': 'tarrant', '48085': 'collin_denton', '48121': 'collin_denton'}.get(k, 'outer')
from shapely.strtree import STRtree
ids = list(G); tree = STRtree([G[i] for i in ids])
def touching(c):
    g = G[c].buffer(0.001)
    return [NAME[ids[j]] for j in tree.query(g) if ids[j] != c and g.intersects(G[ids[j]])]
B = collections.defaultdict(list)
for c in sorted(todo, key=lambda c: (CM[c]['parent_id'], c)):
    g = G[c]; p = g.representative_point(); x0, y0, x1, y1 = g.bounds; s = SUM.get(c, {})
    B[group(c)].append(f"{c} | {NAME[c]} | {CTY[CM[c]['unit_id'][:5]]} | sub-district: {SDX[CM[c]['parent_id']]['name']} | pop {round(float(CM[c]['pop2025']))} | kind {CF['areas'][c]['k']} | point {p.y:.4f},{p.x:.4f} | bbox {y0:.4f},{x0:.4f} to {y1:.4f},{x1:.4f} | places {s.get('places','')} | official {s.get('official_units','')} | touching: {'; '.join(touching(c))}")
# split LA county (non-city) and LA city into halves for agent load
out = {}
for k, L in B.items():
    if len(L) > 130:
        h = len(L) // 2; out[k + '1'] = L[:h]; out[k + '2'] = L[h:]
    else: out[k] = L
for k, L in out.items():
    open(f'{OUT}/brief_{k}.txt', 'w').write('\n'.join(L) + '\n'); print(k, len(L))
print('total', len(todo), 'all names (for uniqueness):', len(CM))
open(f'{OUT}/all_names.txt', 'w').write('\n'.join(sorted(f"{c} | {NAME[c]}" for c in CM)) + '\n')
