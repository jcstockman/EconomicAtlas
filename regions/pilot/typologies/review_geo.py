"""Shapes for the typology review page: centre outlines, employment-district outlines (tract unions) and district lines,
simplified; written to OUT/geo.json as {cbsa: {c: [...], e: [...], d: [...]}} of GeoJSON features."""
import argparse, collections, csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(R, 'pieces'))
import build_crosswalk as bx  # noqa: E402
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
def rnd(o):
    if isinstance(o, float): return round(o, 4)
    if isinstance(o, (list, tuple)): return [rnd(x) for x in o]
    return o
ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); ap.add_argument('--out', required=True); a = ap.parse_args(); bx.CACHE = a.cache
G = collections.defaultdict(lambda: {'c': [], 'e': [], 'd': []})
feat = lambda g, p, t: {'type': 'Feature', 'properties': p, 'geometry': (lambda m: {'type': m['type'], 'coordinates': rnd(m['coordinates'])})(mapping(g.simplify(t, preserve_topology=True)))}
for f in json.load(open(os.path.join(R, 'metros', 'job_centres.geojson')))['features']:
    G[f['properties']['cbsa']]['c'].append(feat(shape(f['geometry']), {'id': f['properties']['centre_id']}, .0005))
mem = collections.defaultdict(list); cb = {}
for r in csv.DictReader(open(os.path.join(HERE, 'out', 'employment_district_tracts.csv'))): mem[r['district_id']].append(r['tract_geoid'])
lc = collections.defaultdict(list)
for r in csv.DictReader(open(os.path.join(HERE, 'out', 'centres_added_tracts.csv'))): lc[r['centre_id']].append(r['tract_geoid'])
land = bx.land_tracts(sorted({bx.cty(t) for ts in list(mem.values()) + list(lc.values()) for t in ts}))   # bx.cty: Connecticut planning regions map to their 2020 county files
for d, ts in lc.items():
    G[d.split('-')[0]]['c'].append(feat(unary_union([land[t] for t in ts if t in land]).buffer(0.0003).buffer(-0.0003), {'id': d}, .0005))
for d, ts in mem.items():
    G[d.split('-')[0]]['e'].append(feat(unary_union([land[t] for t in ts if t in land]).buffer(0.0003).buffer(-0.0003), {'id': d}, .0008))
for f in json.load(open(os.path.join(R, '..', 'atlas_app', 'frozen', 'data', 'places', 'districts.geojson')))['features']:
    p = f['properties']; k = p.get('cbsa') or p.get('district_id', '').split('-')[0]
    G[k]['d'].append(feat(shape(f['geometry']), {'id': p.get('district_id'), 'name': p.get('name')}, .002))
os.makedirs(a.out, exist_ok=True)
json.dump(G, open(os.path.join(a.out, 'geo.json'), 'w'), separators=(',', ':'))
print(len(G), 'metros', round(os.path.getsize(os.path.join(a.out, 'geo.json')) / 1e6, 2), 'MB')
