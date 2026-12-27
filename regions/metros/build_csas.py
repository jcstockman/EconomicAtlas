"""Combined statistical areas (CSAs) for the Metro Viewer's CSA level (owner, 2026-12-27: "Start with CSAs integrated
within Metro Viewer"; mock-up decisions: outer member areas shown at county level, all CSAs that hold a covered metro).

Inputs: the OMB 2023 delineation (list1_2023.xlsx in the cache: county -> CBSA -> CSA), the covered metros
(crosswalk_unit_metro.csv) and the atlas units (regions/units/atlas_units.csv and .geojson).
Outputs (regions/metros/):
  csa_counties.csv  csa, csa_name, cbsa, cbsa_name, cbsa_kind (metro/micro), covered (True/False), county_fips, unit_ids
  csas.json         for the Metro Viewer: each CSA with its member CBSAs (covered metros drill down as today; outer
                    members are whole counties) and the outer counties' shapes (simplified), keyed by atlas unit
usage: python3 regions/metros/build_csas.py --cache <cache dir>
"""
import argparse, csv, collections, json, os, warnings
warnings.filterwarnings('ignore')
import openpyxl
from shapely.geometry import shape, mapping

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args()
    ws = openpyxl.load_workbook(os.path.join(a.cache, 'list1_2023.xlsx'), read_only=True).active
    rows = list(ws.iter_rows(values_only=True)); hi = [i for i, r in enumerate(rows) if r and 'CBSA Code' in r][0]; H = rows[hi]
    D = [dict(zip(H, r)) for r in rows[hi + 1:] if r and r[0] and r[H.index('FIPS State Code')]]
    covered = {r['cbsa'] for r in csv.DictReader(open(os.path.join(HERE, 'crosswalk_unit_metro.csv')))}
    U = list(csv.DictReader(open(os.path.join(R, 'units', 'atlas_units.csv'))))
    by_county = collections.defaultdict(list); upop = {}
    for u in U:
        by_county[u['county_fips']].append(u['unit_id']); upop[u['unit_id']] = float(u['pop2025_est'] or 0)
    csa = collections.defaultdict(lambda: {'name': '', 'members': collections.OrderedDict()})
    out = []
    for r in D:
        c = r.get('CSA Code')
        if not c:
            continue
        c = str(c); cb = str(r['CBSA Code']); f = str(r['FIPS State Code']).zfill(2) + str(r['FIPS County Code']).zfill(3)
        kind = 'metro' if str(r['Metropolitan/Micropolitan Statistical Area']).startswith('Metro') else 'micro'
        d = csa[c]; d['name'] = r['CSA Title']
        m = d['members'].setdefault(cb, {'cbsa': cb, 'name': r['CBSA Title'], 'kind': kind, 'covered': cb in covered, 'units': []})
        m['units'] += by_county.get(f, [])
        out.append({'csa': c, 'csa_name': r['CSA Title'], 'cbsa': cb, 'cbsa_name': r['CBSA Title'], 'cbsa_kind': kind,
                    'covered': cb in covered, 'county_fips': f, 'unit_ids': ';'.join(by_county.get(f, []))})
    keep = {c for c, d in csa.items() if any(m['covered'] for m in d['members'].values())}
    out = [r for r in out if r['csa'] in keep]
    with open(os.path.join(HERE, 'csa_counties.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
    outer = {u for c in keep for m in csa[c]['members'].values() if not m['covered'] for u in m['units']}
    feats = []
    for f in json.load(open(os.path.join(R, 'units', 'atlas_units.geojson')))['features']:
        p = f['properties']
        if p['unit_id'] not in outer:
            continue
        g = shape(f['geometry']).buffer(0).simplify(0.002, preserve_topology=True)
        gj = json.loads(json.dumps(mapping(g)), parse_float=lambda x: round(float(x), 4))
        feats.append({'type': 'Feature', 'properties': {'unit_id': p['unit_id'], 'name': p.get('unit_name') or p.get('county')}, 'geometry': gj})
    js = {'built': 'OMB 2023 delineation (list1); atlas units of the current geography release',
          'csas': [], 'outer': {'type': 'FeatureCollection', 'features': feats}}
    for c in sorted(keep, key=lambda c: -sum(upop[u] for m in csa[c]['members'].values() for u in m['units'])):
        d = csa[c]; mem = []
        for m in d['members'].values():
            mem.append({**m, 'pop': round(sum(upop[u] for u in m['units']))})
        mem.sort(key=lambda m: (not m['covered'], -m['pop']))
        js['csas'].append({'csa': c, 'name': d['name'], 'pop': sum(m['pop'] for m in mem), 'members': mem})
    json.dump(js, open(os.path.join(HERE, 'csas.json'), 'w'), separators=(',', ':'))
    n2 = sum(1 for x in js['csas'] if sum(m['covered'] for m in x['members']) > 1)
    print(f"{len(js['csas'])} CSAs hold a covered metro ({n2} hold two or more); {len(feats)} outer units; "
          f"csas.json {os.path.getsize(os.path.join(HERE, 'csas.json')) / 1e6:.2f} MB")


if __name__ == '__main__':
    main()
