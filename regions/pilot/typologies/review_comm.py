"""Community-area shapes for the typology review page, one file per metro: OUT/comm/<cbsa>.json (from the built atlas's
data/places/communities/<cbsa>.json, simplified). usage: python3 review_comm.py APP_DIR OUT_DIR"""
import json, os, sys
from shapely.geometry import shape, mapping
A, O = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(O, 'comm'), exist_ok=True); tot = 0
def rnd(o):
    if isinstance(o, float): return round(o, 4)
    if isinstance(o, (list, tuple)): return [rnd(x) for x in o]
    return o
src = os.path.join(A, 'data', 'places', 'communities')
for f in sorted(os.listdir(src)):
    if not f[:5].isdigit(): continue
    d = json.load(open(os.path.join(src, f)))
    out = {'type': 'FeatureCollection', 'features': []}
    for x in d['geo']['features']:
        g = shape(x['geometry']).simplify(.0008, preserve_topology=True); m = mapping(g)
        out['features'].append({'type': 'Feature', 'properties': {'id': x['properties']['id']}, 'geometry': {'type': m['type'], 'coordinates': rnd(m['coordinates'])}})
    p = os.path.join(O, 'comm', f); json.dump(out, open(p, 'w'), separators=(',', ':')); tot += os.path.getsize(p)
print(len(os.listdir(os.path.join(O, 'comm'))), 'files', round(tot / 1e6, 1), 'MB')
