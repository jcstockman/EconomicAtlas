"""Philadelphia metro review (2026-12-21): today's geography (release 3.10) and the owner's draft, with metrics.

Owner's answer to the first pass (2026-12-21): "Draft all six": (1) sub-metros along county lines (Philadelphia;
Delaware & Chester; Montgomery; Bucks; South Jersey and Wilmington unchanged), with Philadelphia as one sub-metro or two
(variant phil=one|two); (2) Montgomery's districts regrouped east and west; (3) mixed Philadelphia sub-districts split
(Lower North & River Wards, South & Southwest, Mayfair & Oxford Circle); (4) Delaware County regrouped, inner boroughs
apart from the outer townships; (5) smaller fixes (King of Prussia and Upper Uwchlan under the floor);
(6) the naming pass.

usage (from regions/): python3 pilot/phl_review/build.py OUTDIR   -> OUTDIR/phl_review.json
"""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '37980'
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

def draft(phil='one'):
    sc = json.loads(json.dumps(BASE)); S = sd_by_name; P = '37980-'
    # (3) Philadelphia sub-districts
    ln = S('Philadelphia: Lower North & River Wards')
    new_sd(sc, 'P-SD-NC', 'Philadelphia: North Central & Brewerytown', sc['sd2d'][ln],
           byname(ln, sc, 'Strawberry Mansion & Stanton', 'North Central & Sharswood (North)', 'North Central & Sharswood (South)',
                  'Yorktown & Ludlow', 'Brewerytown', 'West Fairmount Park (South)'))
    sc['sdn'][ln] = 'Philadelphia: Kensington & River Wards'
    ss = S('Philadelphia: South & Southwest')
    new_sd(sc, 'P-SD-UC', 'Philadelphia: University City & Southwest', sc['sd2d'][ss],
           byname(ss, sc, 'Spruce Hill & Cedar Park (North)', 'Spruce Hill & Cedar Park (South)', 'University City & Powelton (East)',
                  'University City & Powelton (West)', 'Kingsessing', 'Southwest Schuylkill', 'Paschall', 'Elmwood',
                  'Eastwick & Penrose', 'Philadelphia Airport & Fort Mifflin'))
    sc['sdn'][ss] = 'Philadelphia: South Philadelphia'
    mo = S('Philadelphia: Mayfair & Oxford Circle')
    new_sd(sc, 'P-SD-FO', 'Philadelphia: Frankford & Oxford Circle', sc['sd2d'][mo],
           byname(mo, sc, 'Lawndale', 'Oxford Circle & Burholme (North)', 'Oxford Circle & Burholme (West)', 'Oxford Circle & Burholme (East)',
                  'Oxford Circle & Burholme (South)', 'Frankford (East)', 'Frankford (West)', 'Mayfair, Summerdale & Northwood'))
    sc['sdn'][mo] = 'Philadelphia: Mayfair, Tacony & Rhawnhurst'
    # (4) Delaware County: inner boroughs together; Haverford and Springfield with Radnor and Marple; Chester apart from
    # Upper Chichester; two districts
    ud = S('Upper Darby, Haverford & Springfield'); rs = S('Ridley, Swarthmore & Darby Township')
    rm = S('Radnor, Marple & Media'); ch = S('Chester, Upper Chichester & Village Green'); cm = S('Concord, Middletown & Aston')
    move(sc, byname(ud, sc, 'Northeast Haverford Township', 'South Haverford Township', 'Springfield Township'), rm)
    move(sc, byname(rs, sc, 'Darby Township & Aldan', 'Collingdale', 'Sharon Hill & Colwyn', 'Glenolden & Folcroft'), ud)
    move(sc, byname(ch, sc, 'Village Green-Green Ridge', 'Upper Chichester Townships (East)'), cm)
    # Nether Providence joins Chester (verdict build, 2026-12-21): without it Chester, Upland & Brookhaven is 49.9k on
    # activity, under the 50k floor; with it the Chester vote spread falls 27.9 -> 25.6 and Ridley's 20.0 -> 16.1
    move(sc, byname(rs, sc, 'Nether Providence Township'), ch)
    sc['sdn'][ud] = 'Upper Darby, Darby & Yeadon'; sc['sdn'][rs] = 'Ridley, Swarthmore & Prospect Park'
    sc['sdn'][rm] = 'Radnor, Haverford, Marple & Media'; sc['sdn'][ch] = 'Chester, Upland & Nether Providence'
    sc['sdn'][cm] = 'Concord, Aston & Upper Chichester'
    # (a split into two districts, Upper Darby, Ridley & Chester and Radnor, Media & Concord, was tested and dropped: the
    # inner half stayed as mixed as the county, vote spread 29.2 against 27.8, and both halves were stretched)
    # (2) Montgomery: eastern townships with Lower Merion; Lansdale with Norristown and Pottstown
    for x in ('Abington, Cheltenham & Jenkintown', 'Upper Dublin, Whitemarsh & Horsham', 'Willow Grove, Hatboro & Huntingdon Valley', 'Lower Merion & Narberth'):
        sc['sd2d'][S(x)] = P + 'D25'
    sc['sd2d'][S('Lansdale, Hatfield & Montgomery Township')] = P + 'D27'
    sc['dn'][P + 'D25'] = 'Abington, Cheltenham & Lower Merion'; sc['dn'][P + 'D27'] = 'Lansdale, Norristown & Pottstown'
    # (5) King of Prussia (42k) with Norristown; Upper Uwchlan & Coventry (43k) with Downingtown and Coatesville
    move(sc, comms(S('King of Prussia & Upper Merion'), sc), S('Norristown, Norriton & Plymouth'))
    sc['sdn'][S('Norristown, Norriton & Plymouth')] = 'Norristown, King of Prussia & Plymouth'
    move(sc, comms(S('Upper Uwchlan, Coventry & West Vincent'), sc), S('Coatesville, Downingtown & Caln'))
    sc['sdn'][S('Coatesville, Downingtown & Caln')] = 'Downingtown, Coatesville & Coventry'
    # (1) sub-metros along county lines
    # owner (2026-12-21): "Keep Philadelphia whole; merge Montgomery and Bucks"
    subs = [(P + 'S08', 'Philadelphia', ('D23', 'D22', 'D26')),
            ('P-S-DC', 'Delaware & Chester Counties', ('D06', 'D08')),
            (P + 'S07', 'Montgomery & Bucks Counties', ('D25', 'D27', 'D05'))]
    for k2, nm, ds in subs:
        sc['sn'][k2] = nm
        for d in ds: sc['d2s'][d if d.startswith('P-') else P + d] = k2
    cleanup(sc)
    return sc

def main():
    SC = {'today': BASE, 'draft:one': draft('one')}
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
        oc = lambda lv: {k: v for k, v in info[lv].items() if all(cty(c) == '42101' for c in L[lv][k]['cs'])}
        out['metrics'][key] = {'metro': summary(info, lambda u: True), 'oc': summary({'sd': oc('sd'), 'd': oc('d')}, lambda u: True)}
        out['metrics'][key]['metro']['s'] = {'n': len(info['s']), 'pop_min': min(u['pop'] for u in info['s'].values()), 'pop_max': max(u['pop'] for u in info['s'].values())}
    json.dump(out, open(f'{OUT}/phl_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items(): print(k, m['metro'])
    for key in ('draft:one',):
        for lv in ('s', 'd', 'sd'):
            for k, u in sorted(out['scen'][key][lv].items(), key=lambda x: x[1]['name']):
                if not u['same']: print(key, lv, k, u['name'], u['pop'], 'pp', u['pp'], 'parts', u['parts'], 'vote_sd', u['vote_sd'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
