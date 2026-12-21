"""Washington metro review (2026-12-21): today's geography (release 3.9) and the owner's draft, with metrics.

Owner's answer to the first pass (2026-12-21): "Draft all six": (1) the District of Columbia in two districts, with
East of the River apart from Capitol Hill; (2) Fairfax, Arlington & Alexandria in four districts (Arlington & Alexandria
together); (3) Prince William, Fauquier & Culpeper in two; (4) Frederick County with Montgomery or with Loudoun &
Jefferson (variant fr=keep|loudoun); (5) smaller mixes (Charles County, Gainesville); (6) the naming pass.

usage (from regions/): python3 pilot/dc_review/build.py OUTDIR   -> OUTDIR/dc_review.json
"""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '47900'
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

def draft(fr='keep'):
    sc = json.loads(json.dumps(BASE)); S = sd_by_name; P = '47900-'
    # (1) District of Columbia: East of the River (Wards 7 and 8) apart from Capitol Hill and Near Northeast
    ch = S('Washington: Capitol Hill & East of the River')
    eor = pick(ch, r'^Mayfair', r'^Deanwood$', r'^River Terrace$', r'^Capitol View$', r'^Twining', r'^Sheridan',
               r'^Douglas', r'^Congress Heights$', r'^South Washington$')
    new_sd(sc, 'P-SD-ER', 'Washington: East of the River', P + 'D04', eor)
    sc['sdn'][ch] = 'Washington: Capitol Hill & Near Northeast'
    # NoMa & Truxton Circle (today "Shaw (East)", with Union Station) joins it: without it the new district falls just
    # under the 260k district floor on activity (residents plus a third of jobs), 248k
    move(sc, [c for c in comms(S('Washington: Downtown, Shaw & West End'), sc) if NAME[c] == 'Shaw (East)'], ch)
    new_d(sc, 'P-D-DE', 'Washington: Capitol Hill & East of the River', P + 'S08', (ch, 'P-SD-ER'))
    sc['dn'][P + 'D04'] = 'Washington: Northwest & Downtown'
    # (2) Fairfax, Arlington & Alexandria in four districts
    for x in (S('North Arlington'), S('South Arlington'), S('Alexandria')): sc['sd2d'][x] = P + 'D36'
    sc['dn'][P + 'D36'] = 'Arlington & Alexandria'
    for x in (S('McLean & Great Falls'), S('Oakton, Vienna & Merrifield'), S('Reston & Herndon'), S('Tysons, Idylwood & Falls Church')): sc['sd2d'][x] = P + 'D37'
    sc['dn'][P + 'D37'] = 'Tysons, McLean, Reston & Herndon'
    new_d(sc, 'P-D-AS', 'Annandale, Springfield & Mount Vernon', P + 'S06',
          (S('Annandale, West Falls Church & Bailey\'s Crossroads'), S('Mount Vernon, Huntington & Fort Hunt'), S('Springfield, Lorton & Kingstowne')))
    # (3) Prince William, Fauquier & Culpeper in two; Buckhall and Woodbine join Manassas (linking it to Lake Ridge);
    # Quantico stays with Gainesville (with Woodbridge it stretched that sub-district to compactness 0.16)
    gv = S('Gainesville, Linton Hall & Haymarket')
    move(sc, pick(gv, r'^Buckhall$', r'^Woodbine$'), S('Manassas & Manassas Park'))
    new_d(sc, 'P-D-PW', 'Woodbridge, Dale City & Manassas', P + 'S07',
          (S('Dale City, Lake Ridge & Montclair'), S('Woodbridge, Cherry Hill & Dumfries'), S('Manassas & Manassas Park')))
    sc['dn'][P + 'D35'] = 'Gainesville, Fauquier & Culpeper'
    # (5) Charles County: Bensville and Bryans Road with Waldorf; La Plata with southern Charles
    lp = S('La Plata, Bryans Road & Indian Head')
    move(sc, pick(lp, r'^Bryans Road', r'^Bensville$'), S('Waldorf'))
    sc['sdn'][S('Waldorf')] = 'Waldorf, Bensville & Bryans Road'
    sc['sdn'][lp] = 'La Plata & Southern Charles'
    # owner's verdict (2026-12-21): "Clarke County VA to Loudoun Sub-Metro": Clarke (Berryville) joins Purcellville &
    # Western Loudoun, which it borders across the Blue Ridge
    fq = S('Fauquier, Warren & Clarke Counties')
    move(sc, [c for c in comms(fq, sc) if cty(c) == '51043'], S('Purcellville & Western Loudoun'))
    sc['sdn'][S('Purcellville & Western Loudoun')] = 'Purcellville, Western Loudoun & Clarke'
    sc['sdn'][fq] = 'Fauquier & Warren Counties'
    sc['dn'][P + 'D07'] = 'Loudoun, Jefferson & Clarke'; sc['sn'][P + 'S09'] = 'Loudoun, Jefferson & Clarke'
    # (4) Frederick County
    if fr == 'loudoun':
        sc['d2s'][P + 'D44'] = P + 'S09'
        sc['sn'][P + 'S09'] = 'Frederick, Loudoun, Jefferson & Clarke'
        sc['sn'][P + 'S03'] = 'Montgomery County'
    cleanup(sc)
    return sc

def main():
    SC = {'today': BASE, 'draft:keep': draft('keep'), 'draft:loudoun': draft('loudoun')}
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
        oc = lambda lv: {k: v for k, v in info[lv].items() if all(cty(c) in ('11001', '51013', '51510') for c in L[lv][k]['cs'])}
        out['metrics'][key] = {'metro': summary(info, lambda u: True), 'oc': summary({'sd': oc('sd'), 'd': oc('d')}, lambda u: True)}
        out['metrics'][key]['metro']['s'] = {'n': len(info['s']), 'pop_min': min(u['pop'] for u in info['s'].values()), 'pop_max': max(u['pop'] for u in info['s'].values())}
    json.dump(out, open(f'{OUT}/dc_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items(): print(k, m['metro'])
    for key in ('draft:keep', 'draft:loudoun'):
        for lv in ('s', 'd', 'sd'):
            for k, u in sorted(out['scen'][key][lv].items(), key=lambda x: x[1]['name']):
                if not u['same']: print(key, lv, k, u['name'], u['pop'], 'pp', u['pp'], 'parts', u['parts'], 'vote_sd', u['vote_sd'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
