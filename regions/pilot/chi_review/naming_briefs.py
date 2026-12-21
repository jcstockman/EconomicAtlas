"""Briefs for the Chicago community-area naming pass (2026-12-21): every area whose name carries a compass
suffix in brackets, a compass prefix or a colon qualifier. usage (from regions/): python3 pilot/chi_review/naming_briefs.py"""
import csv, json, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape
CB = '16980'; OUT = 'pilot/chi_review/naming'
rows = lambda p: list(csv.DictReader(open(p, encoding='utf-8')))
CM = {r['community_id']: r for r in rows('metros/crosswalk_community_metro.csv') if r['cbsa'] == CB}
SDX = {r['subdistrict_id']: r for r in rows('metros/crosswalk_subdistrict_metro.csv') if r['cbsa'] == CB}
SUM = {r['community_id']: r for r in rows('pieces/community_areas_summary.csv') if r['community_id'] in CM}
CF = json.load(open(f'atlas/communities/{CB}.json'))
NAME = {c: CF['areas'][c]['n'] for c in CM}
G = {f['properties']['community_id']: shape(f['geometry']).buffer(0) for f in json.load(open('pieces/community_areas.geojson'))['features'] if f['properties']['community_id'] in CM}
import collections as _c
CTY = _c.defaultdict(lambda: 'county', {'17031': 'Cook County, IL', '17043': 'DuPage County, IL', '17089': 'Kane County, IL', '17097': 'Lake County, IL', '17111': 'McHenry County, IL', '17197': 'Will County, IL', '17093': 'Kendall County, IL', '17037': 'DeKalb County, IL', '17063': 'Grundy County, IL', '18089': 'Lake County, IN', '18127': 'Porter County, IN', '18073': 'Jasper County, IN', '18111': 'Newton County, IN', '55059': 'Kenosha County, WI'})
import re
PAT = re.compile(r'^(Far |North|South|East|West|Central|Northeast|Northwest|Southeast|Southwest)\b|\(|: ')
todo = [c for c in CM if PAT.search(NAME[c])]
def group(c):
    sd = SDX[CM[c]['parent_id']]['name']
    if sd.startswith('Chicago:'): return 'city'
    if CM[c]['unit_id'][:2] == '18': return 'indiana'
    if CM[c]['unit_id'][:5] == '17031': return 'cook'
    return 'collar'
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
