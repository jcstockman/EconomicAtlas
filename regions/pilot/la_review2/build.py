"""Los Angeles metro review, round 2 (2026-12-20): today's geography (release 3.5) and the owner's draft, with metrics.

Owner's choices (2026-12-20): Orange County into three sub-metros; Costa Mesa & Newport Beach to a Coast district;
split Glendale from Northeast LA; revise as needed; run the name check; consider West LA as a sub-metro.
The draft: North Orange County (Anaheim & Orange; Fullerton, Brea & Yorba Linda), Central Orange County & the Coast
(Santa Ana; Garden Grove, Westminster & Buena Park; Huntington Beach, Costa Mesa & Newport Beach), South Orange County;
Glendale & Burbank with Pasadena & the Foothill Cities as a new sub-metro; Silver Lake, Echo Park & Northeast LA as an
Eastside district; West Hollywood with Hollywood, Beverly Hills with Westwood; Culver City with Venice; Irvine's
Westpark with Irvine South. Variant: the Westside alone (today) or West LA (the Westside with Hollywood & Mid-City).

usage (from regions/): python3 pilot/la_review2/build.py OUTDIR   -> OUTDIR/la_review.json
"""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '31080'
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


def draft(west='westside'):
    sc = json.loads(json.dumps(BASE)); S = sd_by_name
    # --- Orange County in three sub-metros
    N, SO = '31080-S16', '31080-S19'
    sc['sn'][N] = 'North Orange County'; sc['sn'][SO] = 'South Orange County'
    sc['sn']['P-S-OC'] = 'Central Orange County & the Coast'
    sc['dn']['31080-D80'] = 'Anaheim & Orange'
    for x in ('Fullerton & Placentia', 'Yorba Linda & Brea', 'La Habra'): sc['sd2d'][S(x)] = 'P-D-FB'
    sc['dn']['P-D-FB'] = 'Fullerton, Brea & Yorba Linda'; sc['d2s']['P-D-FB'] = N
    sc['dn']['31080-D81'] = 'Garden Grove, Westminster & Buena Park'
    for x in ('Huntington Beach', 'Fountain Valley'): sc['sd2d'][S(x)] = '31080-D96'
    sc['dn']['31080-D96'] = 'Huntington Beach, Costa Mesa & Newport'
    for d in ('31080-D81', '31080-D96', '31080-D94'): sc['d2s'][d] = 'P-S-OC'
    sc['dn']['31080-D94'] = 'Santa Ana'
    irv, irn = S('Irvine: South & East'), S('Irvine: Northeast & Portola Springs')
    move(sc, comms(S('Irvine: Southwest')), irv)
    move(sc, ['06059-05-05924-01', '31080-SD048-04', '31080-SD048-07', '31080-SD049-03'], irn)   # Great Park, Northwood, Woodbury: keeps Irvine South under 300k
    sc['sdn'][irv] = 'Irvine: Woodbridge, UCI & Business Complex'; sc['sdn'][irn] = 'Irvine: Great Park, Woodbury & Portola'
    # --- Glendale & Burbank with Pasadena; an Eastside district for Silver Lake, Echo Park and Northeast LA
    hw, wl = S('Los Angeles: Hollywood & Los Feliz'), S('Los Angeles: Westlake & Silver Lake')
    new_sd(sc, 'P-SD-SL', 'Los Angeles: Silver Lake & Echo Park', None,
           pick(wl, r'Silverlake', r'Echo Park', r'Elysian Park') + pick(hw, r'Los Feliz', r'Atwater', r'Griffith Park'))
    sc['sdn'][wl] = 'Los Angeles: Westlake & Temple-Beaudry'
    sc['dn']['P-D-ES'] = 'Silver Lake, Echo Park & Northeast LA'; sc['d2s']['P-D-ES'] = '31080-S22'
    for x in ('P-SD-SL', S('Los Angeles: Highland Park & Eagle Rock')): sc['sd2d'][x] = 'P-D-ES'
    sc['sd2d'][S('Burbank')] = '31080-D83'; sc['dn']['31080-D83'] = 'Glendale & Burbank'
    sc['dn']['31080-D57'] = 'North Hollywood, Van Nuys & Sherman Oaks'
    sc['sn']['P-S-TC'] = 'Glendale, Burbank & Pasadena'
    for d in ('31080-D83', '31080-D86'): sc['d2s'][d] = 'P-S-TC'
    sc['dn']['31080-D85'] = 'Koreatown, Westlake & South Central'
    # --- West Hollywood with Hollywood; Beverly Hills with Westwood; Culver City with Venice
    wb = S('West Hollywood & Beverly Hills'); ww = S('Los Angeles: Bel Air, Westwood & West Los Angeles')
    move(sc, pick(wb, r'^West Hollywood'), hw); move(sc, pick(wb, r'^Beverly Hills'), ww)
    sc['sdn'][hw] = 'Hollywood & West Hollywood'; sc['sdn'][ww] = 'Beverly Hills, Bel Air & Westwood'
    vm = S('Los Angeles: Venice, Mar Vista & Palms'); move(sc, comms(S('Culver City & Ladera Heights')), vm)
    sc['sdn'][vm] = 'Culver City, Venice & Mar Vista'
    sc['dn']['31080-D34'] = 'Westside'
    if west == 'westla':
        sc['d2s']['31080-D99'] = '31080-S26'; sc['sn']['31080-S26'] = 'West Los Angeles'
    cleanup(sc)
    return sc

def main():
    SC = {'today': BASE, 'draft:westside': draft('westside'), 'draft:westla': draft('westla')}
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
        oc = lambda lv: {k: v for k, v in info[lv].items() if all(cty(c) == '06059' for c in L[lv][k]['cs'])}
        out['metrics'][key] = {'metro': summary(info, lambda u: True), 'oc': summary({'sd': oc('sd'), 'd': oc('d')}, lambda u: True)}
        out['metrics'][key]['metro']['s'] = {'n': len(info['s']), 'pop_min': min(u['pop'] for u in info['s'].values()), 'pop_max': max(u['pop'] for u in info['s'].values())}
    json.dump(out, open(f'{OUT}/la_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items(): print(k, m['metro'])
    for key in ('draft:westside', 'draft:westla'):
        for lv in ('s', 'd', 'sd'):
            for k, u in sorted(out['scen'][key][lv].items(), key=lambda x: x[1]['name']):
                if not u['same']: print(key, lv, k, u['name'], u['pop'], 'pp', u['pp'], 'parts', u['parts'], 'vote_sd', u['vote_sd'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
