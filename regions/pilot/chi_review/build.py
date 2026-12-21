"""Chicago metro review (2026-12-21): today's geography (release 3.6) and the owner's draft, with metrics.

Owner's answers (2026-12-21): (1) Chicago neighbourhoods in suburban units move to the city unless their character
matches the adjacent suburbs better than the adjacent city neighbourhoods (tested on margin, income, degrees, tenure,
density and age: Rogers Park and West Ridge move; Mount Greenwood stays with Oak Lawn); (2) split the oversized
districts; (3) split the Southland sub-metro and see where North and West stand after the district changes; (4) the
naming pass. Variants: five inner sub-metros (owner's choice, layout D) or draft 2's three.

usage (from regions/): python3 pilot/chi_review/build.py OUTDIR   -> OUTDIR/chi_review.json
"""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '16980'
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



def draft(west='five'):
    sc = json.loads(json.dumps(BASE)); S = sd_by_name
    # --- sub-district fixes
    gary, mh = S('Gary, Griffith & Lake Station'), S('Merrillville & Hobart')
    move(sc, pick(gary, r'^Griffith', r'^Lake Station'), mh); sc['sdn'][gary] = 'Gary'; sc['sdn'][mh] = 'Merrillville, Hobart & Griffith'
    wk = S('Waukegan, Gurnee & Zion')
    new_sd(sc, 'P-SD-GZ', 'Antioch, Fox Lake & Lake Villa', BASE['sd2d'][wk], pick(wk, r'^Lakemoor', r'^Round Lake Heights', r'^Fox Lake', r'^Antioch', r'^Lake Villa', r'^Lindenhurst'))
    sc['sdn'][wk] = 'Waukegan, Gurnee & Zion'   # Zion & Beach Park and Gurnee & Gages Lake only touch Waukegan's areas
    # University Park stays in Will: its area (with Monee, 188 km2) would cut a deep notch in the Will district
    ag = S('Auburn Gresham, Beverly & Evergreen Park'); ol = S('Oak Lawn, Chicago Ridge & Worth')
    move(sc, pick(ag, r'^Evergreen Park'), ol); sc['sdn'][ag] = 'Chicago: Auburn Gresham & Beverly'; sc['sdn'][ol] = 'Oak Lawn, Evergreen Park & Chicago Ridge'
    # --- owner 2026-12-21 ("check sub-districts and districts and adjust"): split the mixed or oversized city sub-districts
    def split_sd(sd, keep_name, parts):
        d = BASE['sd2d'][sd]
        for key, nm, pats in parts: new_sd(sc, key, nm, d, pick(sd, *pats))
        sc['sdn'][sd] = keep_name
    split_sd(S('Chicago: Portage Park, Albany Park & Dunning'), 'Chicago: Norwood Park, Dunning & O\'Hare', [
        ('P-SD-AP', 'Chicago: Albany Park & North Park', (r'^Albany Park', r'^North Park', r'^Forest Glen')),
        ('P-SD-PP', 'Chicago: Portage Park & Jefferson Park', (r'^Portage Park', r'^Jefferson Park'))])
    split_sd(S('Chicago: Rogers Park & West Ridge'), 'Chicago: West Ridge', [('P-SD-RP', 'Chicago: Rogers Park', (r'^Rogers Park',))])
    split_sd(S('Chicago: Midway, Chicago Lawn & Ashburn'), 'Chicago: Chicago Lawn, West Lawn & Ashburn', [
        ('P-SD-GR', 'Chicago: Garfield Ridge & Clearing', (r'^Garfield Ridge', r'^Clearing', r'^West Elsdon', r'^Archer Heights', r'^Midway Airport'))])
    split_sd(S('Chicago: Little Village & Brighton Park'), 'Chicago: Brighton Park & Gage Park', [
        ('P-SD-LV', 'Chicago: Pilsen & Little Village', (r'^South Lawndale', r'^Lower West Side')),
        ('P-SD-BB', 'Chicago: Bridgeport & Back of the Yards', (r'^New City', r'^Bridgeport', r'^Armour Square'))])
    split_sd(S('Chicago: South Shore, Chatham & Roseland'), 'Chicago: South Shore, Chatham & Roseland', [
        ('P-SD-SE', 'Chicago: Southeast Side', (r'^East Side & Hegewisch', r'^South Deering', r'^South Chicago \(Southeast\)'))])
    # --- Chicago North: Rogers Park & West Ridge join Uptown/Edgewater as a Far North Side district
    up = S('Chicago: Uptown, Edgewater & Lincoln Square')
    for x in (S('Chicago: Rogers Park & West Ridge'), 'P-SD-RP', up): sc['sd2d'][x] = 'P-D-FN'; sc['dn']['P-D-FN'] = 'Chicago: Far North Side'; sc['d2s']['P-D-FN'] = '16980-S17'
    sc['dn']['16980-D62'] = 'Chicago: Downtown & West Town'
    # owner 2026-12-21: two North/West sub-metros, more compact: Lake View & Lincoln Park with Logan Square (north),
    # Downtown and the West Side with the near west suburbs (west); Belmont Cragin & Hermosa with the West Side
    for x in ('Chicago: Lake View & Lincoln Park', 'Chicago: Logan Square & Irving Park'): sc['sd2d'][S(x)] = 'P-D-LL'
    sc['dn']['P-D-LL'] = 'Chicago: Lake View & Logan Square'; sc['d2s']['P-D-LL'] = '16980-S17'
    # --- Northwest & West Sides in two
    sc['dn']['16980-D56'] = 'Chicago: Northwest Side'
    for x in ('Chicago: Austin, Humboldt & Garfield Parks', 'Chicago: Belmont Cragin, Hermosa & Montclare'): sc['sd2d'][S(x)] = 'P-D-WS'
    sc['dn']['P-D-WS'] = 'Chicago: West Side'; sc['d2s']['P-D-WS'] = '16980-S17'
    # --- South Side in two (three tested: vote spread 18.6 against 16.5 for two)
    sc['dn']['16980-D58'] = 'Chicago: South Side, South Shore & Beverly'
    for x in (S('Chicago: South Shore, Chatham & Roseland'), 'P-SD-SE', ag): sc['sd2d'][x] = '16980-D58'
    for x in (S('Chicago: Midway, Chicago Lawn & Ashburn'), S('Chicago: Little Village & Brighton Park'), 'P-SD-GR', 'P-SD-LV', 'P-SD-BB'): sc['sd2d'][x] = '16980-D66'
    sc['dn']['16980-D66'] = 'Chicago: Southwest Side'
    # --- North Shore apart from the Northwest Suburbs
    for x in ('Evanston & Skokie', 'Glenview & Northbrook', 'Wilmette, Winnetka & Glencoe', 'Park Ridge, Niles & Morton Grove'): sc['sd2d'][S(x)] = 'P-D-NS'
    sc['dn']['P-D-NS'] = 'Evanston, Skokie, Niles & the North Shore'; sc['d2s']['P-D-NS'] = '16980-S22'
    sc['dn']['16980-D57'] = 'Arlington Heights, Des Plaines & Wheeling'
    # Will County as one district; Kendall, DeKalb & Grundy as another (the crescent from DeKalb to Bolingbrook goes)
    for x in ('Bolingbrook', 'Romeoville, Plainfield & Crest Hill'): sc['sd2d'][S(x)] = '16980-D64'
    sc['dn']['16980-D64'] = 'Joliet, Bolingbrook & New Lenox'; sc['dn']['16980-D61'] = 'Kendall, DeKalb & Grundy'
    # --- Southland apart from the Southwest Suburbs; and a sub-metro of their own
    for x in ('Calumet City, Lansing & Harvey', 'Chicago Heights, Park Forest & Homewood'): sc['sd2d'][S(x)] = 'P-D-SL'
    sc['dn']['P-D-SL'] = 'Harvey, Chicago Heights & Calumet City'; sc['dn']['16980-D32'] = 'Orland Park, Oak Lawn & Tinley Park'
    sc['sn']['P-S-SC'] = 'South & Southwest Cook'
    for d in ('16980-D32', 'P-D-SL'): sc['d2s'][d] = 'P-S-SC'
    sc['sn']['16980-S23'] = 'Will, Kendall & DeKalb'
    if west == 'five':   # owner 2026-12-21: five inner sub-metros (layout D)
        for k, nm, ds in (('16980-S17', 'Downtown & Near North Side', ('16980-D62', 'P-D-LL')),
                          ('P-S-FN', 'Far North & Northwest Sides', ('P-D-FN', '16980-D56')),
                          ('P-S-WS', 'West & Southwest Sides', ('P-D-WS', '16980-D66')),
                          ('16980-S16', 'South Side', ('16980-D58',)),
                          ('P-S-WB', 'Near West Suburbs', ('16980-D54', '16980-D55'))):
            sc['sn'][k] = nm
            for d in ds: sc['d2s'][d] = k
    elif west == 'nine':   # owner 2026-12-21 (after draft 3): nine sub-metros following county lines and the city line;
        # the Southland goes with Will & Southwest Cook (layout A)
        for k, nm, ds in (('16980-S20', 'Northern Suburbs', ('16980-D67', '16980-D69', '16980-D71')),
                          ('P-S-WE', 'Western Suburbs', ('16980-D59', '16980-D61')),
                          ('16980-S18', 'Inner West Suburbs', ('16980-D60', '16980-D63')),
                          ('16980-S22', 'Inner North Suburbs', ('16980-D57', '16980-D68', 'P-D-NS')),
                          ('16980-S17', 'Chicago: Loop & North Side', ('16980-D62', 'P-D-LL', 'P-D-FN', '16980-D56')),
                          ('P-S-WS', 'Chicago: West Side, Cicero & Oak Park', ('P-D-WS', '16980-D54', '16980-D55')),
                          ('16980-S16', 'Chicago: South & Southwest Sides', ('16980-D58', '16980-D66')),
                          ('16980-S23', 'South & Southwest Suburbs', ('16980-D64', '16980-D32', 'P-D-SL')),
                          ('16980-S21', 'Northwest Indiana', ('16980-D65', '16980-D70'))):
            sc['sn'][k] = nm
            for d in ds: sc['d2s'][d] = k
        assert all(sc['d2s'][d] in ('16980-S20', 'P-S-WE', '16980-S18', '16980-S22', '16980-S17', 'P-S-WS', '16980-S16', '16980-S23', '16980-S21') for d in set(sc['sd2d'].values())), 'district left out'
    elif west == 'three':   # draft 2
        sc['sn']['16980-S17'] = 'Chicago North Side'
        sc['sn']['P-S-WS'] = 'Downtown, West Side & Near West Suburbs'
        for d in ('16980-D62', 'P-D-WS', '16980-D54'): sc['d2s'][d] = 'P-S-WS'
    cleanup(sc)
    return sc

def main():
    SC = {'today': BASE, 'draft:five': draft('five'), 'draft:three': draft('three')}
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
        oc = lambda lv: {k: v for k, v in info[lv].items() if all(cty(c) == '17031' for c in L[lv][k]['cs'])}
        out['metrics'][key] = {'metro': summary(info, lambda u: True), 'oc': summary({'sd': oc('sd'), 'd': oc('d')}, lambda u: True)}
        out['metrics'][key]['metro']['s'] = {'n': len(info['s']), 'pop_min': min(u['pop'] for u in info['s'].values()), 'pop_max': max(u['pop'] for u in info['s'].values())}
    json.dump(out, open(f'{OUT}/chi_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items(): print(k, m['metro'])
    for key in ('draft:five', 'draft:three'):
        for lv in ('s', 'd', 'sd'):
            for k, u in sorted(out['scen'][key][lv].items(), key=lambda x: x[1]['name']):
                if not u['same']: print(key, lv, k, u['name'], u['pop'], 'pp', u['pp'], 'parts', u['parts'], 'vote_sd', u['vote_sd'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
