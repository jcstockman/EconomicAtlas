"""Denver metro review (2026-12-25): today's geography (release 3.22) and the draft, with metrics.

Owner's answer to the first pass (2026-12-25): "Draft all six": (1) five sub-metros in place of two; (2) Denver in three
districts (Central, Northeast, South); (3) the suburbs in eight districts; (4) the rural plains (Elbert County, East
Arapahoe, Manila) and the mountains (Evergreen, Conifer, Park, Clear Creek, Gilpin) split out; (5) mixed sub-districts
split (Thornton from Westminster, Brighton from Commerce City, Wheat Ridge and Golden from Lakewood); (6) the naming pass."""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '19740'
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
    sc = json.loads(json.dumps(BASE)); S = sd_by_name; P = '19740-'
    # (4) the rural edges, (5) sub-districts
    sa = S('Southeast Aurora & Elbert County'); cb = S('Commerce City & Brighton')
    new_sd(sc, 'P-SD-PL', 'Elbert County & the Eastern Plains', sc['sd2d'][sa],
           byname(sa, sc, 'Kiowa (Southwest)', 'Kiowa (North)', 'Kiowa (East)', 'Traditions & Tollgate Crossing (East)') + byname(cb, sc, 'Manila'))
    sc['sdn'][sa] = 'Southeast Aurora'
    move(sc, byname(sa, sc, 'Tower Triangle (East)'), S('Aurora: Heather Ridge & Mission Viejo'))   # north of Aurora by the airport: with Tower Triangle (West)
    gm = S('Golden, Evergreen & Park County'); lw = S('Lakewood & Wheat Ridge')
    new_sd(sc, 'P-SD-WR', 'Wheat Ridge, Golden & North Lakewood', sc['sd2d'][lw],
           byname(lw, sc, 'Wheat Ridge', 'North Lakewood (East)', 'Northeast Lakewood (East)', 'East Lakewood: Applewood Glen') + byname(gm, sc, 'Golden', 'North Lakewood & Southeast Golden'))
    move(sc, byname(gm, sc, 'South Table Mountain Park'), 'P-SD-WR')   # next to Golden
    sc['sdn'][gm] = 'Evergreen, Conifer & the Mountains'; sc['sdn'][lw] = 'Lakewood'
    new_sd(sc, 'P-SD-BRI', 'Brighton & Northeast Commerce City', sc['sd2d'][cb],
           byname(cb, sc, 'East Brighton', 'West Brighton (Southwest)', 'West Brighton (Northeast)', 'Northeast Commerce City'))
    sc['sdn'][cb] = 'Commerce City, Welby & Berkley'
    tw = S('Thornton, Westminster & Northglenn')
    new_sd(sc, 'P-SD-TH', 'Thornton', sc['sd2d'][tw],
           byname(tw, sc, 'North Thornton', 'Far North Thornton', 'Northeast Thornton', 'Central Thornton', 'South Thornton: Quimby', 'South Thornton'))
    sc['sdn'][tw] = 'Westminster, Federal Heights & Northglenn'
    # (2) Denver in three districts
    sc['dn'][P + 'D17'] = 'Northeast Denver'; sc['dn'][P + 'D14'] = 'South Denver'
    new_d(sc, 'P-D-CD', 'Central Denver', P + 'S01', [S('Denver: Downtown, Five Points & Highland'), S('Denver: Capitol Hill, Congress Park & Lowry')])
    # (3) the suburbs in eight districts
    sc['dn'][P + 'D15'] = 'Westminster, Broomfield & Northglenn'
    new_d(sc, 'P-D-TCB', 'Thornton, Commerce City & Brighton', 'P-S-NM', ['P-SD-TH', cb, 'P-SD-BRI'])
    sc['dn'][P + 'D13'] = 'Arvada, Wheat Ridge & Golden'
    new_d(sc, 'P-D-LKF', 'Lakewood & the Foothills', 'P-S-WM', [lw, S('Dakota Ridge, Ken Caryl & Columbine'), gm])
    sc['dn'][P + 'D12'] = 'North & Central Aurora'
    new_d(sc, 'P-D-CSA', 'Centennial & Southeast Aurora', 'P-S-AUR', [S('Centennial & Cherry Creek'), sa])
    sc['dn'][P + 'D16'] = 'Littleton, Highlands Ranch & Lone Tree'
    new_d(sc, 'P-D-PCR', 'Parker, Castle Rock & Elbert County', P + 'S02', [S('Parker, Stonegate & Dove Valley'), S('Castle Rock & Castle Pines'), 'P-SD-PL'])
    # (1) five sub-metros
    sc['sn'][P + 'S01'] = 'Denver'; sc['sn'][P + 'S02'] = 'South Suburbs & Plains'   # owner's verdict: rename South Metro
    sc['sn']['P-S-NM'] = 'North Metro'; sc['d2s'][P + 'D15'] = 'P-S-NM'
    sc['sn']['P-S-WM'] = 'West Metro'; sc['d2s'][P + 'D13'] = 'P-S-WM'
    sc['sn']['P-S-AUR'] = 'Aurora & Southeast Metro'; sc['d2s'][P + 'D12'] = 'P-S-AUR'
    cleanup(sc)
    return sc

VARIANTS = {'one': None}

def variant(v):
    return draft()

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
        oc = lambda lv: {k: v for k, v in info[lv].items() if all(BASE['d2s'][BASE['sd2d'][BASE['c2sd'][c]]] == '19740-S01' for c in L[lv][k]['cs'])}
        out['metrics'][key] = {'metro': summary(info, lambda u: True), 'oc': summary({'sd': oc('sd'), 'd': oc('d')}, lambda u: True)}
        out['metrics'][key]['metro']['s'] = {'n': len(info['s']), 'pop_min': min(u['pop'] for u in info['s'].values()), 'pop_max': max(u['pop'] for u in info['s'].values())}
    json.dump(out, open(f'{OUT}/den_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items(): print(k, m['metro'])
    for key in ['draft:' + v for v in VARIANTS]:
        for lv in ('s', 'd', 'sd'):
            for k, u in sorted(out['scen'][key][lv].items(), key=lambda x: x[1]['name']):
                if not u['same']: print(key, lv, k, u['name'], u['pop'], 'pp', u['pp'], 'parts', u['parts'], 'vote_sd', u['vote_sd'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
