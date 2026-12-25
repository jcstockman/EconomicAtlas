"""Minneapolis-St. Paul metro review (2026-12-24): today's geography (release 3.19) and the draft, with metrics.

Owner's answer to the first pass (2026-12-24): "Draft all six": (1) five sub-metros in place of two; (2) west
Hennepin regrouped (Edina, Bloomington & St. Louis Park; Minnetonka, Plymouth & Eden Prairie; Scott & Carver); (3) the northwest suburbs regrouped, St.
Michael, Albertville & Otsego with Wright County; (4) Fridley & Columbia Heights with suburban Ramsey; (5) Minneapolis's
sub-districts redrawn (five); (6) the naming pass."""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '33460'
OUT = sys.argv[1]
T = pyproj.Transformer.from_crs(4326, 5070, always_xy=True).transform
rows = lambda p: list(csv.DictReader(open(p, encoding='utf-8')))
CM = {r['community_id']: r for r in rows('metros/crosswalk_community_metro.csv') if r['cbsa'] == CB}
SDX = {r['subdistrict_id']: r for r in rows('metros/crosswalk_subdistrict_metro.csv') if r['cbsa'] == CB}
DX = {r['district_id']: r for r in rows('metros/districts.csv') if r['cbsa'] == CB}
SX = {r['subregion_id']: r for r in rows('metros/subregions.csv') if r['cbsa'] == CB}
CF = json.load(open(f'atlas/communities/{CB}.json')); IX = {f: i for i, f in enumerate(CF['fields'])}
G = {f['properties']['community_id']: shape(f['geometry']).buffer(0) for f in json.load(open('pieces/community_areas.geojson'))['features'] if f['properties']['community_id'] in CM}
cty = lambda c: CM[c]['unit_id'][:5]
NAME = {c: CF['areas'][c]['n'] for c in CM}
POP = {c: float(CM[c]['pop2025']) for c in CM}
val = lambda c, f: CF['areas'][c]['v'][IX[f]]
SPECIAL = {c for c in CM if CF['areas'][c]['k'] == 'special'}

def today():
    return {'c2sd': {c: CM[c]['parent_id'] for c in CM}, 'sdn': {s: SDX[s]['name'] for s in SDX},
            'sd2d': {s: SDX[s]['district_id'] for s in SDX}, 'dn': {d: DX[d]['name'] for d in DX},
            'd2s': {d: DX[d]['subregion_id'] for d in DX}, 'sn': {s: SX[s]['name'] for s in SX}}

def sd_by_name(n):
    m = [s for s in SDX if SDX[s]['name'] == n]
    assert len(m) == 1, n
    return m[0]

def comms(sd, sc=None):
    c2 = (sc or BASE)['c2sd']
    return [c for c in CM if c2[c] == sd]

def pick(sd, *pats, sc=None):   # community areas of a sub-district whose name matches any pattern
    out = [c for c in comms(sd, sc) if any(re.search(p, NAME[c]) for p in pats)]
    assert out, (sd, pats)
    return out

BASE = today()

def move(sc, cs, sd):
    for c in cs: sc['c2sd'][c] = sd

def new_sd(sc, key, name, d, cs):
    sc['sdn'][key] = name; sc['sd2d'][key] = d; move(sc, cs, key)

def new_d(sc, key, name, s, sds):
    sc['dn'][key] = name; sc['d2s'][key] = s
    for x in sds: sc['sd2d'][x] = key

def cleanup(sc):
    used = set(sc['c2sd'].values())
    for s in list(sc['sdn']):
        if s not in used: del sc['sdn'][s]; sc['sd2d'].pop(s, None)
    usedd = set(sc['sd2d'].values())
    for d in list(sc['dn']):
        if d not in usedd: del sc['dn'][d]; sc['d2s'].pop(d, None)
    useds = set(sc['d2s'].values())
    for s in list(sc['sn']):
        if s not in useds: del sc['sn'][s]

# ---------- geometry and metrics ----------
def pp(g):
    h = transform(T, g); return 4 * math.pi * h.area / h.length ** 2 if h.length else 0

def simp(g, tol):
    m = mapping(g.simplify(tol, preserve_topology=True))
    def q(c):
        if isinstance(c[0], (int, float)): return [round(c[0], 4), round(c[1], 4)]
        return [q(x) for x in c]
    return {'type': m['type'], 'coordinates': q(m['coordinates'])}

def spread(cs, f, log=False):
    xs = [(POP[c], val(c, f)) for c in cs if c not in SPECIAL and POP[c] > 0 and val(c, f) is not None]
    W = sum(w for w, _ in xs)
    if len(xs) < 2 or not W: return None
    t = (lambda v: math.log(max(v, 1))) if log else (lambda v: v)
    m = sum(w * t(v) for w, v in xs) / W
    return math.sqrt(sum(w * (t(v) - m) ** 2 for w, v in xs) / W)

GEOM = {}
def ugeom(cs):
    k = tuple(sorted(cs))
    if k not in GEOM: GEOM[k] = unary_union([G[c].buffer(0.0003) for c in cs]).buffer(-0.0003)   # close slivers between areas
    return GEOM[k]

def levels(sc):
    """{level: {id: {'name', 'cs': [community ids], 'parent'}}} for sd, d, s."""
    sd = collections.defaultdict(list)
    for c, s in sc['c2sd'].items(): sd[s].append(c)
    d = collections.defaultdict(list)
    for s, cs in sd.items(): d[sc['sd2d'][s]] += cs
    sm = collections.defaultdict(list)
    for x, cs in d.items(): sm[sc['d2s'][x]] += cs
    return {'sd': {k: {'name': sc['sdn'][k], 'cs': v, 'parent': sc['sd2d'][k]} for k, v in sd.items()},
            'd': {k: {'name': sc['dn'][k], 'cs': v, 'parent': sc['d2s'][k]} for k, v in d.items()},
            's': {k: {'name': sc['sn'][k], 'cs': v, 'parent': None} for k, v in sm.items()}}

def unit_info(u, base_members):
    cs = u['cs']; g = ugeom(cs)
    return {'name': u['name'], 'parent': u['parent'], 'pop': round(sum(POP[c] for c in cs)), 'n': len(cs),
            'pp': round(pp(g), 3), 'parts': len(getattr(g, 'geoms', [g])),
            'vote_sd': None if spread(cs, 'pres_margin_2024') is None else round(spread(cs, 'pres_margin_2024'), 1),
            'inc_sd': None if spread(cs, 'median_hh_income', True) is None else round(spread(cs, 'median_hh_income', True), 3),
            'same': tuple(sorted(cs)) in base_members}

def summary(L, filt):
    out = {}
    for lv in ('sd', 'd'):
        us = [u for u in L[lv].values() if filt(u)]
        P = sum(u['pop'] for u in us) or 1
        out[lv] = {'n': len(us), 'pop_min': min(u['pop'] for u in us), 'pop_max': max(u['pop'] for u in us),
                   'vote_sd': round(sum(u['pop'] * (u['vote_sd'] or 0) for u in us) / P, 1),
                   'inc_sd': round(sum(u['pop'] * (u['inc_sd'] or 0) for u in us) / P, 3),
                   'pp': round(sum(u['pop'] * u['pp'] for u in us) / P, 3)}
    return out



def split_sd(sc, sd, key, name, cs, rest_name=None):
    new_sd(sc, key, name, sc['sd2d'][sd], cs)
    if rest_name: sc['sdn'][sd] = rest_name

def byname(sd, sc, *names):
    out = [c for c in comms(sd, sc) if NAME[c] in names]
    assert len(out) == len(names), (sd, names, [NAME[c] for c in comms(sd, sc)])
    return out

def draft():
    sc = json.loads(json.dumps(BASE)); S = sd_by_name; P = '33460-'
    # (5) Minneapolis's sub-districts
    ne = S('Minneapolis: North, Northeast & University'); sw = S('Minneapolis: South & Southwest'); D = sc['sd2d'][ne]
    new_sd(sc, 'P-SD-MN', 'Minneapolis: North', D,
           byname(ne, sc, 'Camden (Southwest)', 'Camden (North)', 'Camden (Southeast)', 'Willard - Hay & Jordan', 'Near - North & Harrison'))
    new_sd(sc, 'P-SD-DT', 'Minneapolis: Downtown, Phillips & Powderhorn', D,
           byname(ne, sc, 'Downtown West & North Loop', 'Cedar Riverside & Elliot Park')
           + byname(sw, sc, 'Whittier', 'Central Minneapolis & Lyndale', 'Ventura Village & Phillips West', 'Midtown Phillips & East Phillips', 'Corcoran & Powderhorn Park'))
    new_sd(sc, 'P-SD-LN', 'Minneapolis: Longfellow & Nokomis', D,
           byname(ne, sc, 'Longfellow (Southeast)', 'Longfellow (Northwest)')
           + byname(sw, sc, 'Keewaydin, Minnehaha & Northrop (Northwest)', 'Keewaydin, Minnehaha & Northrop (Southeast)'))
    sc['sdn'][ne] = 'Minneapolis: Northeast & University'; sc['sdn'][sw] = 'Minneapolis: Southwest'
    # (2) west Hennepin
    new_d(sc, 'P-D-SW', 'Edina, Bloomington & St. Louis Park', P + 'S07', [S(x) for x in ('Edina & Richfield', 'Bloomington', 'St. Louis Park & Hopkins')])
    sc['sd2d'][S('Lake Minnetonka, Medina & Corcoran')] = P + 'D26'   # with Eden Prairie, Minnetonka & Plymouth
    sc['dn'][P + 'D26'] = 'Minnetonka, Plymouth & Eden Prairie'; sc['dn'][P + 'D25'] = 'Scott & Carver'
    # (3) the northwest suburbs
    sc['sd2d'][S('St. Michael, Albertville & Otsego')] = P + 'D28'
    sc['dn'][P + 'D23'] = 'Brooklyn Park, Maple Grove & Golden Valley'
    sc['dn'][P + 'D28'] = 'Wright, Sherburne, Isanti & Chisago'
    # (4) Fridley & Columbia Heights with suburban Ramsey
    sc['sd2d'][S('Fridley & Columbia Heights')] = P + 'D29'
    sc['dn'][P + 'D29'] = 'Roseville, Fridley & White Bear Lake'
    # (1) five sub-metros
    sc['sn'][P + 'S07'] = 'Minneapolis & North Hennepin'
    sc['sn']['P-S-SW'] = 'Southwest Metro'
    for d in ('P-D-SW', P + 'D26', P + 'D25'): sc['d2s'][d] = 'P-S-SW'
    sc['sn']['P-S-NO'] = 'Anoka & the Northern Exurbs'
    for d in ('D24', 'D28'): sc['d2s'][P + d] = 'P-S-NO'
    sc['sn'][P + 'S08'] = 'St. Paul & Ramsey County'
    sc['sn']['P-S-SE'] = 'Dakota, Washington & St. Croix'
    for d in ('D15', 'D18'): sc['d2s'][P + d] = 'P-S-SE'
    cleanup(sc)
    return sc

VARIANTS = {   # the owner's question (2026-12-24): does North Hennepin belong with Minneapolis? Same districts, other sub-metros
    'one': None,
    'inner': {'S07': ('Minneapolis & Inner Southwest', ['D22', 'P-D-SW']), 'P-S-SW': ('West Metro', ['D23', 'D26', 'D25'])},
    'alone': {'S07': ('Minneapolis', ['D22']), 'P-S-SW': ('Hennepin Suburbs', ['D23', 'D26', 'P-D-SW']),
              'P-S-SE': ('Dakota, Scott & Carver', ['D15', 'D25']), 'S08': ('St. Paul & East Metro', ['D27', 'D29', 'D18'])},
    'north': {'S07': ('Minneapolis & Inner Southwest', ['D22', 'P-D-SW']), 'P-S-NO': ('North Metro', ['D23', 'D24', 'D28']),
              'P-S-SW': ('West Metro', ['D26', 'D25'])},
    # owner's follow-up (2026-12-24): Golden Valley and Brooklyn Center look more like St. Louis Park than Maple Grove;
    # new inner-ring districts, Minneapolis with them
    'ring': {'S07': ('Minneapolis & Inner Ring', ['D22', 'D23', 'P-D-SW']), 'P-S-SW': ('West Metro', ['D26', 'D25'])},
    # owner's last proposal (2026-12-24): Minnetonka, Eden Prairie and Bloomington out of the inner ring
    'outer': {'S07': ('Minneapolis & Inner Ring', ['D22', 'D23']), 'P-S-SW': ('West Metro', ['D26', 'P-D-SW', 'D25'])},
    # owner's follow-up (2026-12-24): F with Brooklyn Park in the inner ring
    'outerbp': {'S07': ('Minneapolis & Inner Ring', ['D22', 'D23']), 'P-S-SW': ('West Metro', ['D26', 'P-D-SW', 'D25'])},
    # owner's follow-up (2026-12-25): G without a district under the floor
    'outerbp2': {'S07': ('Minneapolis & Inner Ring', ['D22', 'D23']), 'P-S-SW': ('West Metro', ['D26', 'P-D-SW', 'D25'])},
}

DISTRICTS = {
    'ring': {'D23': ('Golden Valley, St. Louis Park & Brooklyn Park', ('Brooklyn Center, Crystal & Golden Valley', 'St. Louis Park & Hopkins', 'Brooklyn Park')),
             'P-D-SW': ('Edina, Bloomington & Minnetonka', ('Edina & Richfield', 'Bloomington', 'Eden Prairie', 'Minnetonka')),
             'D26': ('Maple Grove, Plymouth & Lake Minnetonka', ('Maple Grove', 'Plymouth', 'Lake Minnetonka, Medina & Corcoran'))},
    'outer': {'D23': ('Golden Valley, St. Louis Park & Edina', ('Brooklyn Center, Crystal & Golden Valley', 'St. Louis Park & Hopkins', 'Edina & Richfield')),
              'P-D-SW': ('Bloomington, Eden Prairie & Minnetonka', ('Bloomington', 'Eden Prairie', 'Minnetonka', 'Lake Minnetonka, Medina & Corcoran')),
              'D26': ('Brooklyn Park, Maple Grove & Plymouth', ('Brooklyn Park', 'Maple Grove', 'Plymouth'))},
    'outerbp': {'D23': ('Brooklyn Park, St. Louis Park & Edina', ('Brooklyn Center, Crystal & Golden Valley', 'St. Louis Park & Hopkins', 'Edina & Richfield', 'Brooklyn Park')),
                'P-D-SW': ('Bloomington, Eden Prairie & Minnetonka', ('Bloomington', 'Eden Prairie', 'Minnetonka')),
                'D26': ('Maple Grove, Plymouth & Lake Minnetonka', ('Maple Grove', 'Plymouth', 'Lake Minnetonka, Medina & Corcoran'))},
    'outerbp2': {'D23': ('Brooklyn Park, St. Louis Park & Edina', ('Brooklyn Center, Crystal & Golden Valley', 'St. Louis Park & Hopkins', 'Edina & Richfield', 'Brooklyn Park')),
                 'P-D-SW': ('Bloomington, Eden Prairie & Plymouth', ('Bloomington', 'Eden Prairie', 'Minnetonka', 'Plymouth')),
                 'D26': ('Maple Grove, Otsego & Lake Minnetonka', ('Maple Grove', 'Lake Minnetonka, Medina & Corcoran', 'St. Michael, Albertville & Otsego'))},
}

def variant(v):
    sc = draft(); P = '33460-'
    if v == 'outerbp2':   # Northwest Plymouth with Maple Grove, so both new districts clear the floor
        move(sc, [c for c in comms(sd_by_name('Plymouth'), sc) if NAME[c] == 'Northwest Plymouth'], sd_by_name('Maple Grove'))
        sc['sdn'][sd_by_name('Maple Grove')] = 'Maple Grove & Northwest Plymouth'
    if v in DISTRICTS:
        for d, (name, sds) in DISTRICTS[v].items():
            dk = d if d.startswith('P-') else P + d
            sc['dn'][dk] = name
            for x in sds: sc['sd2d'][sd_by_name(x)] = dk
    for s, (name, ds) in (VARIANTS[v] or {}).items():
        sk = s if s.startswith('P-') else P + s
        sc['sn'][sk] = name
        for d in ds: sc['d2s'][d if d.startswith('P-') else P + d] = sk
    cleanup(sc)
    return sc

B_NAME = lambda c: NAME[c]

def main():
    SC = {'today': BASE, **{'draft:' + v: variant(v) for v in VARIANTS}}
    base_members = {lv: {tuple(sorted(u['cs'])) for u in levels(BASE)[lv].values()} for lv in ('sd', 'd', 's')}
    out = {'cbsa': CB, 'comm': {}, 'scen': {}, 'feats': {}, 'metrics': {}}
    import glob, os
    prop = {}
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'naming', 'names_*.csv'))):
        for r in csv.DictReader(open(f, encoding='utf-8')):
            if r['id'] in CM and r['proposed'].strip(): prop[r['id']] = r
    final = {c: (prop[c]['proposed'].strip() if c in prop else NAME[c]) for c in CM}
    dup = collections.Counter(final.values()); probs = []
    for c, r in prop.items():
        n = final[c]
        if dup[n] > 1: probs.append(f'duplicate: {n}')
        if len(n) > 40: probs.append(f'long: {n}')
        if re.search(r'\((?:Far )?(?:North|South|East|West|Central|Northeast|Northwest|Southeast|Southwest)(?:, )', n): probs.append(f'compass list: {n}')
    out['naming'] = {'proposed': len(prop), 'changed': sum(1 for c in prop if final[c] != NAME[c]), 'check': sum(1 for r in prop.values() if r['check'].strip().lower() == 'yes'), 'problems': sorted(set(probs))}
    for c in CM:
        a = CF['areas'][c]
        out['comm'][c] = {'name': NAME[c], 'pop': round(POP[c]), 'kind': a['k'], 'county': cty(c),
                          'vote': val(c, 'pres_margin_2024'), 'inc': val(c, 'median_hh_income'), 'g': simp(G[c], 0.0004)}
        if c in prop and final[c] != NAME[c]:
            out['comm'][c].update(nn=final[c], check=prop[c]['check'].strip().lower() == 'yes', why=prop[c]['reason'].strip())
    feat_ix = {}
    def fid(lv, cs):
        k = (lv, tuple(sorted(cs)))
        if k not in feat_ix:
            feat_ix[k] = f'{lv}{len(feat_ix)}'; out['feats'][feat_ix[k]] = simp(ugeom(cs), 0.0006 if lv == 'sd' else 0.0009)
        return feat_ix[k]
    for key, sc in SC.items():
        L = levels(sc)
        info = {lv: {k: dict(unit_info(u, base_members[lv]), cs=sorted(u['cs']) if lv == 'sd' else None, f=fid(lv, u['cs'])) for k, u in L[lv].items()} for lv in L}
        for lv in info:
            for k in info[lv]:
                if info[lv][k]['cs'] is None: del info[lv][k]['cs']
        out['scen'][key] = info
        oc = lambda lv: {k: v for k, v in info[lv].items() if all(BASE['d2s'][BASE['sd2d'][BASE['c2sd'][c]]] == '33460-S07' for c in L[lv][k]['cs'])}
        out['metrics'][key] = {'metro': summary(info, lambda u: True), 'oc': summary({'sd': oc('sd'), 'd': oc('d')}, lambda u: True)}
        out['metrics'][key]['metro']['s'] = {'n': len(info['s']), 'pop_min': min(u['pop'] for u in info['s'].values()), 'pop_max': max(u['pop'] for u in info['s'].values())}
    json.dump(out, open(f'{OUT}/msp_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items(): print(k, m['metro'])
    for key in ['draft:' + v for v in VARIANTS]:
        for lv in ('s', 'd', 'sd'):
            for k, u in sorted(out['scen'][key][lv].items(), key=lambda x: x[1]['name']):
                if not u['same']: print(key, lv, k, u['name'], u['pop'], 'pp', u['pp'], 'parts', u['parts'], 'vote_sd', u['vote_sd'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
