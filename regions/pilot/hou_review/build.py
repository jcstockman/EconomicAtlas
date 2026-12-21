"""Houston metro review (2026-12-21): today's geography (release 3.8) and the owner's draft, with metrics.

Owner's answer to the first pass (2026-12-21): "Draft all five": (1) sub-metros along county lines and the inner city
(Inner Houston, West Houston, North Harris, Montgomery, Fort Bend, West Harris & Waller, East Harris & Bay Area,
Galveston & Brazoria); (2) oversized or mixed districts split (Kingwood from Greenspoint, Alief from Uptown, Montgomery
in two); (3) Liberty County apart from Galena Park and Cloverleaf; (4) mixed sub-districts (Klein & Louetta, Lake
Houston & Huffman); (5) the naming pass. Variant: Liberty County with Conroe & East Montgomery (lib=mont) or with the
east Harris district (lib=east).

usage (from regions/): python3 pilot/hou_review/build.py OUTDIR   -> OUTDIR/hou_review.json
"""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '26420'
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

def draft(lib='mont', inner='ring', ne='C'):
    sc = json.loads(json.dumps(BASE)); S = sd_by_name; P = '26420-'
    # (4) Klein & Louetta: the eastern areas (Bammel, Lincoln Green, Chantilly Woods) apart from Louetta and Champion Forest
    kl = pick(S('Klein & Louetta'), r'^Lincoln Green East$', r'^Chantilly Woods$', r'^Bammel$', r'^Far North Harris \(West\)$')
    new_sd(sc, 'P-SD-BL', 'Bammel & Lincoln Green', P + 'D51', kl)
    # (4) Lake Houston & Huffman: Lake Houston with Atascocita; Huffman (Happy Hideaway) with Crosby and Highlands
    move(sc, pick(S('Lake Houston & Huffman'), r'^Lake Houston$'), S('Atascocita'))
    move(sc, comms(S('Lake Houston & Huffman'), sc), S('Highlands, Barrett & Crosby'))
    sc['sdn'][S('Highlands, Barrett & Crosby')] = 'Crosby, Highlands & Huffman'
    # Greenspoint (44k, under the floor) with Aldine
    move(sc, comms(S('Houston: Greenspoint')), S('Aldine & Oakwilde'))
    sc['sdn'][S('Aldine & Oakwilde')] = 'Aldine & Greenspoint'
    # (2) Kingwood, Humble & Atascocita apart from Greenspoint, Aldine & East Houston
    # Humble & Northeast Harris (Parkway, IAH) stays with Greenspoint; Crosby, Highlands & Huffman joins Kingwood
    new_d(sc, 'P-D-KW', 'Kingwood, Atascocita & Crosby', P + 'S12', (S('Atascocita'), S('Kingwood')))
    sc['sd2d'][S('Highlands, Barrett & Crosby')] = 'P-D-KW'
    sc['dn'][P + 'D51'] = 'Greenspoint, Aldine & East Houston'
    # (2) Alief & Westchase apart from Uptown, Bellaire & Sharpstown
    new_d(sc, 'P-D-AW', 'Alief & Westchase', P + 'S11', (S('Houston: Alief'), S('Houston: Westchase, Briar Forest & Eldridge')))
    sc['dn'][P + 'D50'] = 'Uptown, Bellaire & Sharpstown'
    # (2) Montgomery in two
    new_d(sc, 'P-D-CE', 'Conroe & East Montgomery', P + 'S12', (S('Conroe'), S('East Montgomery County')))
    sc['dn'][P + 'D04'] = 'The Woodlands, Magnolia & Willis'
    # (3) Liberty County apart from Galena Park and Cloverleaf
    sc['dn'][P + 'D39'] = 'Baytown, Channelview & Galena Park'
    if lib == 'mont':
        sc['sd2d'][S('Liberty County')] = 'P-D-CE'; sc['dn']['P-D-CE'] = 'Conroe, East Montgomery & Liberty'
    else:
        sc['dn'][P + 'D39'] = 'Baytown, Liberty & Galena Park'
    if ne == 'C':   # owner 2026-12-21: layout C. Crosby, Highlands & Barrett to east Harris; Huffman with Kingwood;
        # Humble & Northeast Harris with Kingwood (the district would fall under the floor); Klein & Tomball with Cy-Fair
        east = pick(S('Highlands, Barrett & Crosby'), r'^Far East Harris & Highlands$', r'^Barrett$', r'^Highlands$', sc=sc)
        huff = [c for c in comms(S('Highlands, Barrett & Crosby'), sc) if c not in east]
        move(sc, huff, S('Kingwood')); sc['sdn'][S('Kingwood')] = 'Kingwood & Huffman'
        sc['sdn'][S('Highlands, Barrett & Crosby')] = 'Crosby, Highlands & Barrett'
        sc['sd2d'][S('Highlands, Barrett & Crosby')] = P + 'D39'
        sc['sd2d'][S('Humble & Northeast Harris')] = 'P-D-KW'; sc['dn']['P-D-KW'] = 'Kingwood, Humble & Atascocita'
    # (1) sub-metros along county lines and the inner city
    if inner == 'ring':   # owner's note on the verdict (2026-12-21): compactness of the inner sub-metros
        inn = [(P + 'S11', 'Inner Houston', ('D53', 'D50')),
               ('P-S-WH', 'West & Northwest Houston', ('D55', 'D49', 'P-D-AW'))]
    else:
        inn = [(P + 'S11', 'Inner Houston', ('D53', 'D55')),
               ('P-S-WH', 'West Houston', ('D50', 'P-D-AW', 'D49'))]
    subs = inn + [
            (P + 'S12', 'North & Northeast Harris' if ne == 'C' else 'North Harris', ('D51', 'P-D-KW') if ne == 'C' else ('D51', 'P-D-KW', 'D54')),
            ('P-S-MO', 'Montgomery & Liberty' if lib == 'mont' else 'Montgomery County', ('D04', 'P-D-CE')),
            (P + 'S13', 'Fort Bend County', ('D52', 'D58')),
            ('P-S-WX', 'Cy-Fair, Katy, Klein, Tomball & Waller' if ne == 'C' else 'Cy-Fair, Katy & Waller', ('D32', 'D54') if ne == 'C' else ('D32',)),
            (P + 'S02', 'East Harris & Bay Area', ('D39', 'D36')),
            (P + 'S14', 'Galveston & Brazoria', ('D56', 'D57'))]
    for k, nm, ds in subs:
        sc['sn'][k] = nm
        for d in ds: sc['d2s'][d if d.startswith('P-') else P + d] = k
    cleanup(sc)
    assert all(sc['d2s'][d] in {k for k, _, _ in subs} for d in set(sc['sd2d'].values())), 'district left out'
    return sc

def main():
    SC = {'today': BASE, 'draft:c': draft('mont', 'ring', 'C'), 'draft:ring': draft('mont', 'ring', 'first')}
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
        oc = lambda lv: {k: v for k, v in info[lv].items() if all(cty(c) == '48201' for c in L[lv][k]['cs'])}
        out['metrics'][key] = {'metro': summary(info, lambda u: True), 'oc': summary({'sd': oc('sd'), 'd': oc('d')}, lambda u: True)}
        out['metrics'][key]['metro']['s'] = {'n': len(info['s']), 'pop_min': min(u['pop'] for u in info['s'].values()), 'pop_max': max(u['pop'] for u in info['s'].values())}
    json.dump(out, open(f'{OUT}/hou_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items(): print(k, m['metro'])
    for key in ('draft:c', 'draft:ring'):
        for lv in ('s', 'd', 'sd'):
            for k, u in sorted(out['scen'][key][lv].items(), key=lambda x: x[1]['name']):
                if not u['same']: print(key, lv, k, u['name'], u['pop'], 'pp', u['pp'], 'parts', u['parts'], 'vote_sd', u['vote_sd'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
