"""San Juan metro review (2026-12-31): today's districts (release 3.46) and the draft, as municipio groups.

Owner's answers (2026-12-31): districts and names only (no sub-districts or community areas: LODES, vote and pillars do
not cover Puerto Rico); "Draft the proposal": five districts in place of three (San Juan, Guaynabo & Cataño; Carolina &
the Northeast; Bayamón & the Toas; North Coast & Central Mountains; Caguas, Cayey & Humacao with Aguas Buenas).
usage (from regions/): python3 pilot/sju_review/build.py OUTDIR   -> OUTDIR/sju_review.json
"""
import csv, json, math, os, sys
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
CB = '41980'
U = [r for r in csv.DictReader(open('metros/crosswalk_unit_metro.csv')) if r['cbsa'] == CB]
DN = {r['district_id']: r['name'] for r in csv.DictReader(open('metros/districts.csv')) if r['cbsa'] == CB}
G = {f['properties']['unit_id']: f for f in json.load(open('units/atlas_units.geojson'))['features']}
NAME = {r['unit_id']: G[r['unit_id']]['properties']['unit_name'].replace(' Municipio', '') for r in U}
BYN = {v: k for k, v in NAME.items()}
POP = {r['unit_id']: int(float(r['pop2025'])) for r in U}
TODAY = {r['unit_id']: r['district_id'] for r in U}
DRAFT_GROUPS = [
    ('41980-D01', 'San Juan, Guaynabo & Cataño', ['San Juan', 'Guaynabo', 'Cataño']),
    ('41980-D02', 'Bayamón & the Toas', ['Bayamón', 'Toa Baja', 'Toa Alta', 'Dorado', 'Naranjito']),
    ('41980-D03', 'Caguas, Cayey & Humacao', ['Caguas', 'Humacao', 'Cayey', 'Gurabo', 'Cidra', 'San Lorenzo', 'Juncos', 'Las Piedras',
                                             'Yabucoa', 'Aibonito', 'Naguabo', 'Maunabo', 'Aguas Buenas']),
    ('NEW-CN', 'Carolina & the Northeast', ['Carolina', 'Trujillo Alto', 'Río Grande', 'Canóvanas', 'Fajardo', 'Loíza', 'Luquillo', 'Ceiba']),
    ('NEW-NC', 'North Coast & Central Mountains', ['Vega Baja', 'Manatí', 'Corozal', 'Vega Alta', 'Barranquitas', 'Morovis', 'Barceloneta',
                                                   'Orocovis', 'Comerío', 'Ciales', 'Florida']),
]
DRAFT = {BYN[n]: d for d, _, ns in DRAFT_GROUPS for n in ns}
assert set(DRAFT) == set(TODAY), set(TODAY) ^ set(DRAFT)
DRAFT_N = {d: n for d, n, _ in DRAFT_GROUPS}

def metrics(assign, names):
    out = {}
    for d in sorted(set(assign.values())):
        ks = [k for k in assign if assign[k] == d]
        g = unary_union([shape(G[k]['geometry']).buffer(0.0005) for k in ks]).buffer(-0.0005)
        out[d] = {'name': names[d], 'pop': sum(POP[k] for k in ks), 'n': len(ks),
                  'parts': len(getattr(g, 'geoms', [g])), 'pp': round(4 * math.pi * g.area / g.length ** 2, 3),
                  'members': [NAME[k] for k in sorted(ks, key=lambda k: -POP[k])]}
    return out

def main():
    out = sys.argv[1]
    feats = [{'type': 'Feature', 'properties': {'id': k, 'n': NAME[k], 'pop': POP[k], 't': TODAY[k], 'd': DRAFT[k]},
              'geometry': mapping(shape(G[k]['geometry']).simplify(0.002, preserve_topology=True))} for k in TODAY]
    J = {'cbsa': CB, 'title': 'San Juan-Bayamón-Caguas, PR', 'features': feats,
         'today': metrics(TODAY, DN), 'draft': metrics(DRAFT, DRAFT_N)}
    os.makedirs(out, exist_ok=True)
    json.dump(J, open(os.path.join(out, 'sju_review.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    for k in ('today', 'draft'):
        for d, m in J[k].items(): print(k, d, m['name'], m['pop'], 'parts', m['parts'], 'pp', m['pp'])

if __name__ == '__main__':
    main()
