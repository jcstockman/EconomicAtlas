"""San Diego metro review (2026-12-25): today's geography (release 3.20) and the draft, with metrics.

Owner's answer to the first pass (2026-12-25): "Draft all six": (1) five sub-metros in place of two; (2) the city of
San Diego's districts regrouped (Coast & Clairemont; Northern San Diego with Rancho Bernardo, Scripps Ranch and Black
Mountain Ranch); (3) North County coastal and inland; (4) East County and South Bay in two districts each; (5) mixed
sub-districts fixed; (6) the naming pass."""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '41740'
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
    sc = json.loads(json.dumps(BASE)); S = sd_by_name; P = '41740-'
    # (5) sub-districts
    cv = S('Chula Vista')
    new_sd(sc, 'P-SD-CVE', 'Chula Vista: Eastlake & Otay Ranch', sc['sd2d'][cv],
           byname(cv, sc, 'East Chula Vista (Northeast)', 'Far East Chula Vista: Eastlake Greens', 'East Chula Vista (West)', 'East Chula Vista (South)',
                  'East Chula Vista: Sunnyside', 'Far East Chula Vista (Northwest)', 'Far East Chula Vista (Southeast)',
                  'East Chula Vista: Lynwood Hills (Northwest)', 'East Chula Vista: Lynwood Hills (South)', 'East Chula Vista: Lynwood Hills (East)'))
    sc['sdn'][cv] = 'Chula Vista: Downtown, Castle Park & Otay'
    dt = S('San Diego: Downtown, Uptown & North Park')
    new_sd(sc, 'P-SD-NP', 'San Diego: North Park & Logan Heights', sc['sd2d'][dt],
           byname(dt, sc, 'North Park (South)', 'Greater Golden Hill', 'North Park (South, Northwest)', 'North Park (North)',
                  'Logan Heights & Barrio Logan (Northwest)', 'Logan Heights & Barrio Logan (South)', 'Logan Heights & Barrio Logan (Northeast)',
                  'Mountain View (Northwest)', 'Mountain View (South)', 'Mountain View (North)'))
    sc['sdn'][dt] = 'San Diego: Downtown & Uptown'
    sv = S('Spring Valley, Lemon Grove & La Presa'); bc = S('Ramona, Julian, Alpine & Campo')
    move(sc, byname(sv, sc, 'Jamul', 'West Rancho San Diego & Far East El Cajon'), bc)
    sc['sdn'][bc] = 'Ramona, Alpine, Jamul & the Backcountry'
    move(sc, byname(S('San Diego: University City & Pacific Beach'), sc, 'Clairemont Mesa (West)', 'Clairemont Mesa (East)', 'Clairemont Mesa (Northwest)'),
         S('San Diego: Linda Vista & Clairemont'))
    sc['sdn'][S('San Diego: University City & Pacific Beach')] = 'San Diego: La Jolla & Pacific Beach'
    en = S('Encinitas, Solana Beach & Black Mountain Ranch'); rb = P + 'SD020'   # San Diego: Rancho Bernardo, Scripps Ranch & ...
    move(sc, byname(en, sc, 'Black Mountain Ranch & Far North San Diego'), rb)
    sc['sdn'][en] = 'Encinitas & Solana Beach'; sc['sdn'][rb] = 'San Diego: Rancho Bernardo & Scripps Ranch'
    # (2) the city of San Diego
    sc['dn'][P + 'D22'] = 'San Diego: Coast & Clairemont'
    new_d(sc, 'P-D-NSD', 'San Diego: Mira Mesa & Rancho Bernardo', P + 'S05', [S('San Diego: Mira Mesa & Carmel Valley'), S('San Diego: Navajo & Tierrasanta'), rb])
    # (3) North County coastal and inland
    sc['sd2d'][en] = P + 'D23'; sc['sd2d'][S('Fallbrook, Camp Pendleton & Valley Center')] = P + 'D24'
    sc['dn'][P + 'D23'] = 'North County Coastal'; sc['dn'][P + 'D24'] = 'North County Inland'
    # (4) East County and South Bay in two districts each
    new_d(sc, 'P-D-EC', 'Santee, Lakeside & the Backcountry', P + 'S05', [S('Santee'), S('Lakeside, Winter Gardens & Crest'), bc])
    sc['dn'][P + 'D25'] = 'La Mesa, El Cajon & Spring Valley'
    # National City joins Chula Vista: it does not touch Otay Mesa, San Ysidro & Imperial Beach (the 3.21 install's repair
    # moved it there; made explicit)
    new_d(sc, 'P-D-SB', 'Otay Mesa, San Ysidro & Imperial Beach', P + 'S05', [S('Otay Mesa, San Ysidro & Imperial Beach')])
    sc['dn'][P + 'D27'] = 'Chula Vista & National City'
    # (1) five sub-metros
    sc['sn'][P + 'S05'] = 'Central San Diego'
    sc['sn']['P-S-NSD'] = 'Northern San Diego'
    for d in (P + 'D22', 'P-D-NSD'): sc['d2s'][d] = 'P-S-NSD'
    sc['sn']['P-S-SB'] = 'South Bay'
    for d in (P + 'D27', 'P-D-SB'): sc['d2s'][d] = 'P-S-SB'
    sc['sn']['P-S-EC'] = 'East County'
    for d in (P + 'D25', 'P-D-EC'): sc['d2s'][d] = 'P-S-EC'
    sc['sn'][P + 'S06'] = 'North County'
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
        oc = lambda lv: {k: v for k, v in info[lv].items() if all(BASE['d2s'][BASE['sd2d'][BASE['c2sd'][c]]] == '41740-S05' for c in L[lv][k]['cs'])}
        out['metrics'][key] = {'metro': summary(info, lambda u: True), 'oc': summary({'sd': oc('sd'), 'd': oc('d')}, lambda u: True)}
        out['metrics'][key]['metro']['s'] = {'n': len(info['s']), 'pop_min': min(u['pop'] for u in info['s'].values()), 'pop_max': max(u['pop'] for u in info['s'].values())}
    json.dump(out, open(f'{OUT}/sdg_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items(): print(k, m['metro'])
    for key in ['draft:' + v for v in VARIANTS]:
        for lv in ('s', 'd', 'sd'):
            for k, u in sorted(out['scen'][key][lv].items(), key=lambda x: x[1]['name']):
                if not u['same']: print(key, lv, k, u['name'], u['pop'], 'pp', u['pp'], 'parts', u['parts'], 'vote_sd', u['vote_sd'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
