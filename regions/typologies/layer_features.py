"""Business centres and employment districts for the Metro Viewer's map layers (regions/atlas/build_map_layers.py;
docs/specs/typologies-integration.md, release A).

features(cache) -> {cbsa: {"centres": FeatureCollection, "points": [...], "districts": FeatureCollection}}
  centres    the dense centres (regions/metros/build_job_centres.py, kinds cbd, major, centre) and the local centres
             (add_centres.py, kind local), outlines with properties
             {id, k: kind, n: name, j: jobs, f: function, p: position, g: size grade, fl: flag, pr: payroll jobs removed}
  points     [lon, lat, id, kind, name, jobs, function, size grade] at their job-weighted centres
  districts  employment districts (employment_districts.py), outlines with properties
             {id, n: name, t: type, fa: family, j: jobs, g: size grade, km: land km2, po: port, s: {sector: share},
              pr: payroll jobs removed, c: [lon, lat] a point inside it for its marker}
  job change (centre_change.py): centres' and districts' properties carry j0 and j1, LODES all jobs as reported in 2019
  and the latest year, and ey, that year when it is not 2024; points append [j0, j1, ey]
Function and position come from classify_centres.py (out/centre_types.csv, with the review's type corrections in
names.csv); names from metros/job_centres.csv (dense) and names.csv (local centres, districts).
"""
import collections, csv, json, os, pickle, sys
from shapely.geometry import mapping
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..'); O = os.path.join(HERE, 'out')
sys.path.insert(0, os.path.join(R, 'pieces'))
import build_crosswalk as bx  # noqa: E402

FUNCS = ['Office & government', 'Office', 'Diversified', 'Government', 'Medical', 'Eds & meds', 'University', 'Corporate campus',
         'Visitor & entertainment', 'Retail', 'Industrial & logistics', 'Airport', 'Neighbourhood services']
POS = ['CBD', 'core', 'urban', 'suburban', 'satellite']
ETYPES = {'air': ['Airport'], 'ind': ['Port', 'Utilities & energy', 'Logistics', 'Manufacturing', 'Mixed industrial'],
          'work': ['Corporate campus', 'Business park', 'Medical campus', 'Institutional', 'Retail & services', 'Mixed employment']}
ALL_E = [t for f in ('air', 'ind', 'work') for t in ETYPES[f]]


def csize(j): return 'Regional hub' if j >= 100_000 else 'Major' if j >= 50_000 else 'Large' if j >= 25_000 else 'Medium' if j >= 10_000 else 'Small'
def esize(j): return 'Major hub' if j >= 40_000 else 'Large' if j >= 15_000 else 'Medium' if j >= 8_000 else 'Small'


def rnd(g, simp):
    g = g.simplify(simp)
    def r(c):
        return [r(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 4), round(c[1], 4)]
    m = mapping(g); return {'type': m['type'], 'coordinates': r(m['coordinates'])}


def features(cache):
    bx.CACHE = cache
    rd = lambda f: list(csv.DictReader(open(os.path.join(O, f))))
    NM = {r['id']: r for r in csv.DictReader(open(os.path.join(HERE, 'names.csv')))}
    ty = {r['centre_id']: r for r in rd('centre_types.csv')}
    rem = pickle.load(open(os.path.join(cache, 'typ_payroll_removed.pkl'), 'rb'))
    CH = {r['id']: r for r in rd('centre_change.csv')} if os.path.exists(os.path.join(O, 'centre_change.csv')) else {}
    def chg(i):   # {j0, j1[, ey]} for an item's properties
        c = CH.get(i)
        if not c: return {}
        o = {'j0': int(c['j19']), 'j1': int(c['j_end'])}
        if c['end_year'] != '2024': o['ey'] = int(c['end_year'])
        return o
    pch = lambda i: [chg(i).get('j0'), chg(i).get('j1'), chg(i).get('ey')]
    # sector make-up for the Metro Viewer's centre and district views (2026-12-21): office & professional, health,
    # education & government, retail & visitor, industrial & logistics; high-pay share (LODES SE03) for centres only
    CF = {r['centre_id']: r for r in rd('centre_features.csv')}
    f3 = lambda x: round(float(x or 0), 3)
    def csx(i):
        c = CF.get(i)
        if not c: return {}
        return {'of': f3(c['s_office']), 'he': f3(c['s_health']), 'ed': f3(float(c['s_edu'] or 0) + float(c['s_gov'] or 0)),
                'rv': f3(float(c['s_retail'] or 0) + float(c['s_visitor'] or 0)), 'in': f3(c['s_industrial']), 'hp': f3(c['hi_pay'])}
    pr = lambda ts: -sum(rem[t][0] for t in ts if t in rem)
    dense = list(csv.DictReader(open(os.path.join(R, 'metros', 'job_centres.csv'))))
    dg = {f['properties']['centre_id']: f['geometry'] for f in json.load(open(os.path.join(R, 'metros', 'job_centres.geojson')))['features']}
    dt = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centre_tracts.csv'))): dt[r['centre_id']].append(r['tract_geoid'])
    lt, et = collections.defaultdict(list), collections.defaultdict(list)
    for r in rd('centres_added_tracts.csv'): lt[r['centre_id']].append(r['tract_geoid'])
    for r in rd('employment_district_tracts.csv'): et[r['district_id']].append(r['tract_geoid'])
    land = bx.land_tracts(sorted({bx.cty(t) for ts in list(lt.values()) + list(et.values()) for t in ts}))
    union = lambda ts: unary_union([land[t] for t in ts if t in land]).buffer(0.0003).buffer(-0.0003)
    def fp(i):   # function and position, with a review correction where names.csv carries a valid one
        f, p = ty[i]['function'], ty[i]['position']; n = NM.get(i)
        if n and n['type_ok'] == 'no':
            st = n['suggested_type']; f2 = next((k for k in FUNCS if st.lower().startswith(k.lower())), None)
            p2 = next((k for k in POS if ',' in st and k.lower() == st.split(',')[-1].strip().lower()), None)
            f, p = f2 or f, p2 or p
        return f, p
    out = collections.defaultdict(lambda: {'centres': {'type': 'FeatureCollection', 'features': []}, 'points': [],
                                           'districts': {'type': 'FeatureCollection', 'features': []}})
    for r in dense:
        i = r['centre_id']; f, p = fp(i); j = int(r['jobs']); o = out[r['cbsa']]
        o['centres']['features'].append({'type': 'Feature', 'geometry': dg[i], 'properties': {'id': i, 'k': r['kind'], 'n': r['name'], 'j': j, 'f': f, 'p': p,
                                         'g': csize(j), 'fl': ty[i]['flags'], 'pr': pr(dt[i]), 'sx': csx(i), **chg(i)}})
        o['points'].append([float(r['lon']), float(r['lat']), i, r['kind'], r['name'], j, f, csize(j)] + pch(i))
    for r in rd('centres_added.csv'):
        i = r['centre_id']; f, p = fp(i); j = int(r['jobs']); o = out[r['cbsa']]; nm = NM[i]['name'] if i in NM else r['name']
        k = 'cbd' if p == 'CBD' else 'local'
        o['centres']['features'].append({'type': 'Feature', 'geometry': rnd(union(lt[i]), .0005), 'properties': {'id': i, 'k': k, 'n': nm, 'j': j, 'f': f, 'p': p,
                                         'g': csize(j), 'fl': ty[i]['flags'], 'pr': pr(lt[i]), 'sx': csx(i), **chg(i)}})
        o['points'].append([float(r['lon']), float(r['lat']), i, k, nm, j, f, csize(j)] + pch(i))
    for r in rd('employment_districts.csv'):
        i = r['district_id']; j = int(r['jobs']); t = r['type']; n = NM.get(i)
        if n and n['type_ok'] == 'no' and n['suggested_type'] in ALL_E and (r['family'] != 'air' and n['suggested_type'] != 'Airport'):
            t = n['suggested_type']
        s = {k: float(r[k]) for k in ('mfg', 'whsl', 'transp', 'constr', 'util', 'mgmt', 'office', 'health', 'inst', 'retail_visitor') if float(r[k]) >= .05}
        g = union(et[i]); pt = g.representative_point()
        out[r['cbsa']]['districts']['features'].append({'type': 'Feature', 'geometry': rnd(g, .0008), 'properties': {'c': [round(pt.x, 4), round(pt.y, 4)],
            'id': i, 'n': n['name'] if n else r['name'], 't': t, 'fa': r['family'], 'j': j, 'g': esize(j), 'km': float(r['km2']),
            'po': r['port'].split(',')[0], 's': s, 'pr': pr(et[i]), **chg(i),
            'sx': {'of': f3(float(r['office']) + float(r['mgmt'])), 'he': f3(r['health']), 'ed': f3(r['inst']), 'rv': f3(r['retail_visitor']), 'in': f3(r['ind_share'])}}})
    # dense CBDs a local centre replaced (classify_centres.py) become major centres or centres
    for c, o in out.items():
        if any(f['properties']['k'] == 'cbd' and f['properties']['id'].split('-')[1].startswith('L') for f in o['centres']['features']):
            for f in o['centres']['features']:
                pp = f['properties']
                if pp['k'] == 'cbd' and pp['id'].split('-')[1].startswith('J'): pp['k'] = 'major' if pp['j'] >= 50_000 else 'centre'
            for p in o['points']:
                if p[3] == 'cbd' and p[2].split('-')[1].startswith('J'): p[3] = 'major' if p[5] >= 50_000 else 'centre'
    return dict(out)
