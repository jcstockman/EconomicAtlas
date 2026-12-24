"""Briefs for the San Francisco-Oakland community-area naming pass (2026-12-24): every area whose name carries a compass
suffix in brackets, a compass prefix or a colon qualifier. usage (from regions/): python3 pilot/sfo_review/naming_briefs.py"""
import csv, json, collections, re, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape
from shapely.strtree import STRtree
CB = '41860'; OUT = 'pilot/sfo_review/naming'
rows = lambda p: list(csv.DictReader(open(p, encoding='utf-8')))
CM = {r['community_id']: r for r in rows('metros/crosswalk_community_metro.csv') if r['cbsa'] == CB}
SDX = {r['subdistrict_id']: r for r in rows('metros/crosswalk_subdistrict_metro.csv') if r['cbsa'] == CB}
SUM = {r['community_id']: r for r in rows('pieces/community_areas_summary.csv') if r['community_id'] in CM}
CF = json.load(open(f'atlas/communities/{CB}.json'))
NAME = {c: CF['areas'][c]['n'] for c in CM}
G = {f['properties']['community_id']: shape(f['geometry']).buffer(0) for f in json.load(open('pieces/community_areas.geojson'))['features'] if f['properties']['community_id'] in CM}
CN = {r['GEOID'] if 'GEOID' in r else '': '' for r in []}
ST = {'06': 'CA'}
PAT = re.compile(r'^(Far |North|South|East|West|Central|Northeast|Northwest|Southeast|Southwest)\b|\(|: ')
todo = [c for c in CM if PAT.search(NAME[c])]
def county(c): return CM[c]['unit_id'][:5]
SUBS = {r['subdistrict_id']: r['subregion_id'] for r in rows('metros/crosswalk_subdistrict_metro.csv') if r['cbsa'] == CB}
def group(c):
    d = SDX[CM[c]['parent_id']]['district_id']
    if d in ('41860-D34', '41860-D32', '41860-D17'): return 'sf_marin'
    if d in ('41860-D39', '41860-D38', '41860-D36'): return 'peninsula'
    return 'oakland_berkeley' if SUBS[CM[c]['parent_id']] == '41860-S07' else 'east_bay_suburbs'
ids = list(G); tree = STRtree([G[i] for i in ids])
def touching(c):
    g = G[c].buffer(0.001)
    return [NAME[ids[j]] for j in tree.query(g) if ids[j] != c and g.intersects(G[ids[j]])]
B = collections.defaultdict(list)
for c in sorted(todo, key=lambda c: (CM[c]['parent_id'], c)):
    g = G[c]; p = g.representative_point(); x0, y0, x1, y1 = g.bounds; s = SUM.get(c, {})
    B[group(c)].append(f"{c} | {NAME[c]} | county {county(c)} ({ST.get(county(c)[:2], '')}) | sub-district: {SDX[CM[c]['parent_id']]['name']} | pop {round(float(CM[c]['pop2025']))} | kind {CF['areas'][c]['k']} | point {p.y:.4f},{p.x:.4f} | bbox {y0:.4f},{x0:.4f} to {y1:.4f},{x1:.4f} | places {s.get('places','')} | official {s.get('official_units','')} | touching: {'; '.join(touching(c))}")
for k, L in B.items():
    open(f'{OUT}/brief_{k}.txt', 'w').write('\n'.join(L) + '\n'); print(k, len(L))
print('total', len(todo), 'all names (for uniqueness):', len(CM))
open(f'{OUT}/all_names.txt', 'w').write('\n'.join(sorted(f"{c} | {NAME[c]}" for c in CM)) + '\n')
