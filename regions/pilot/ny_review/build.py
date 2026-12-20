"""New York metro review (2026-12-20): today's geography and draft scenarios, with comparison metrics.

Owner's choices (2026-12-20): compare a "mix" (Brooklyn sub-districts stay on community-board lines except where one
spans extremes) with a full "redraw" (sub-districts and districts regrouped for cultural and political coherence);
compare Staten Island kept with Brooklyn, as its own sub-metro, and joined to New Jersey (Essex & Union, across the
Goethals Bridge); split the oversized districts (Queens, the Bronx, Nassau, Middlesex); and the small fixes (the
Hamptons, Rockland, Irvington, Hillsborough naming, Forest Hills).

usage (from regions/): python3 pilot/ny_review/build.py OUTDIR
Writes OUTDIR/ny_review.json for pilot/ny_review/index.html.
"""
import csv, json, math, re, sys, collections, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
import pyproj

CB = '35620'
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

def common(sc):
    """Changes shared by both drafts: small fixes and the district splits outside Brooklyn."""
    S = sd_by_name
    # 1 the Hamptons and the North Fork; Moriches and Manorville to Shirley & Mastic (Brookhaven)
    rv, eh, sh = S('Riverhead, Moriches & North Fork'), S('East Hampton, Southampton & Sag Harbor'), S('Shirley, Mastic & Bellport')
    move(sc, pick(rv, r'Hampton Bays', r'Westhampton', r'Quogue'), eh); sc['sdn'][eh] = 'The Hamptons'
    move(sc, pick(rv, r'^Manorville', r'^Center Moriches'), sh); sc['sdn'][sh] = 'Shirley, Mastic & the Moriches'
    sc['sdn'][rv] = 'Riverhead & the North Fork'
    # 2 Rockland: Haverstraw and Stony Point to the Clarkstown/Orangetown sub-district
    rp, cl = S('Spring Valley, Monsey & Stony Point'), S('New City, Nanuet & Pearl River')
    move(sc, pick(rp, r'Haverstraw', r'Stony Point'), cl)
    sc['sdn'][rp] = 'Ramapo: Spring Valley, Monsey & Suffern'; sc['sdn'][cl] = 'Clarkstown, Orangetown & Haverstraw'
    # 3 Hillsborough named once
    sc['sdn'][S('Somerville, Raritan & Hillsborough')] = 'Somerville, Raritan & Branchburg'
    # 4 Irvington joins Newark's district
    sc['sd2d'][S('Irvington')] = '35620-D144'; sc['dn']['35620-D144'] = 'Newark & Irvington'
    sc['dn']['35620-D128'] = 'The Oranges, Montclair & Livingston'
    # 5 Queens: Forest Hills & Rego Park apart from Elmhurst & Corona; Queens Village to Southeast Queens
    ec = S('Queens: Elmhurst, Corona & Forest Hills'); sc['sdn'][ec] = 'Queens: Elmhurst & Corona'
    new_sd(sc, 'P-SD-FH', 'Queens: Forest Hills & Rego Park', None, pick(ec, r'Forest Hills', r'Rego Park'))
    bq, sg = S('Queens: Bayside & Queens Village'), S('Queens: Springfield Gardens & Laurelton')
    move(sc, pick(bq, r'Queens Village'), sg)
    sc['sdn'][bq] = 'Queens: Bayside, Bellerose & Little Neck'; sc['sdn'][sg] = 'Queens: Queens Village, Cambria Heights & Laurelton'
    Q = '35620-S32'
    new_d(sc, 'P-D-Q1', 'Astoria & Long Island City', Q, [S('Queens: Sunnyside, Woodside & Hunters Point'), S('Queens: Astoria & Ditmars-Steinway')])
    new_d(sc, 'P-D-Q2', 'Jackson Heights, Elmhurst & Corona', Q, [S('Queens: Jackson Heights & East Elmhurst'), ec])
    new_d(sc, 'P-D-Q3', 'Forest Hills, Ridgewood & Middle Village', Q, [S('Queens: Ridgewood, Maspeth & Middle Village'), 'P-SD-FH'])
    new_d(sc, 'P-D-Q4', 'Jamaica & Southeast Queens', Q, [S('Queens: Jamaica, Hollis & St. Albans'), sg])
    new_d(sc, 'P-D-Q5', 'South Queens & the Rockaways', Q, [S('Queens: Ozone Park & Richmond Hill'), S('Queens: The Rockaways')])
    new_d(sc, 'P-D-Q6', 'Flushing, Bayside & Fresh Meadows', Q, [S('Queens: Flushing, Whitestone & College Point'), S('Queens: Fresh Meadows & Kew Gardens Hills'), bq])
    # 6 the Bronx in three
    X = '35620-S25'
    new_d(sc, 'P-D-B1', 'West Bronx: Fordham, Kingsbridge & Riverdale', X, [S('The Bronx: Riverdale & Kingsbridge'), S('The Bronx: Bedford Park, Norwood & Belmont'), S('The Bronx: Morris Heights & Mount Hope')])
    new_d(sc, 'P-D-B2', 'South Bronx', X, [S('The Bronx: Concourse, Morrisania & Tremont'), S('The Bronx: Mott Haven, Melrose & Hunts Point')])
    new_d(sc, 'P-D-B3', 'East Bronx', X, [S('The Bronx: Soundview & Parkchester'), S('The Bronx: Wakefield & Co-op City'), S('The Bronx: Throgs Neck & Pelham Bay')])
    # 7 Nassau in four
    N = '35620-S36'
    new_d(sc, 'P-D-N1', 'North Shore', N, [S('Great Neck, Port Washington & Manhasset'), S('Glen Cove, Oyster Bay & Jericho'), S('Hicksville, Plainview & Syosset')])
    new_d(sc, 'P-D-N2', 'Central Nassau: Hempstead, Garden City & Levittown', N, [S('Hempstead & Uniondale'), S('Levittown, East Meadow & Westbury'), S('Garden City, Mineola & New Hyde Park'), S('Elmont, Franklin Square & Floral Park')])
    new_d(sc, 'P-D-N3', 'Southwest Nassau: Valley Stream, the Five Towns & Freeport', N, [S('Valley Stream, Lynbrook & West Hempstead'), S('Long Beach & the Five Towns'), S('Rockville Centre, Baldwin & Oceanside'), S('Freeport & Roosevelt')])
    new_d(sc, 'P-D-N4', 'Massapequa, Merrick & Wantagh', N, [S('Merrick, Bellmore & Wantagh'), S('Massapequa & South Farmingdale')])
    # 8 Middlesex in two
    M = DX['35620-D120']['subregion_id']
    new_d(sc, 'P-D-M1', 'North Middlesex: Edison, Woodbridge & Piscataway', M, [S('Woodbridge & Carteret'), S('Edison & Metuchen'), S('Piscataway & South Plainfield'), S('Perth Amboy')])
    new_d(sc, 'P-D-M2', 'South Middlesex: New Brunswick & the Brunswicks', M, [S('New Brunswick & Highland Park'), S('East Brunswick & North Brunswick'), S('South Brunswick & Plainsboro'), S('Monroe Township & Jamesburg'), S('Old Bridge & Spotswood'), S('Sayreville & South Amboy')])

BK = '35620-S31'

def mix():
    sc = json.loads(json.dumps(BASE)); common(sc); S = sd_by_name
    fm, cm, wg, bk = S('Brooklyn: Flatbush, Midwood & Ditmas Park'), S('Brooklyn: Canarsie, Flatlands & Marine Park'), S('Brooklyn: Williamsburg & Greenpoint'), S('Brooklyn: Borough Park & Kensington')
    new_sd(sc, 'P-SD-MW', 'Brooklyn: Midwood', None, pick(fm, r'Midwood'))
    move(sc, pick(bk, r'^Kensington'), fm); sc['sdn'][fm] = 'Brooklyn: Flatbush, Ditmas Park & Kensington'; sc['sdn'][bk] = 'Brooklyn: Borough Park'
    new_sd(sc, 'P-SD-MP', 'Brooklyn: Marine Park, Mill Basin & Bergen Beach', None, pick(cm, r'Marine Park', r'Bergen Beach', r'^Flatlands \(West\)$'))
    sc['sdn'][cm] = 'Brooklyn: Canarsie & Flatlands'
    new_sd(sc, 'P-SD-SW', 'Brooklyn: South Williamsburg', None, pick(wg, r'^South Williamsburg', r'^Williamsburg \(Southwest\)'))
    sc['sdn'][wg] = 'Brooklyn: Greenpoint & Williamsburg'
    new_d(sc, 'P-D-K1', 'Bed-Stuy, Williamsburg & Bushwick', BK, [wg, 'P-SD-SW', S('Brooklyn: Bushwick'), S('Brooklyn: Bedford-Stuyvesant')])
    new_d(sc, 'P-D-K2', 'Brownstone Brooklyn', BK, [S('Brooklyn: Park Slope & Carroll Gardens'), S('Brooklyn: Downtown & Fort Greene')])
    new_d(sc, 'P-D-K3', 'Crown Heights, Flatbush & East Flatbush', BK, [S('Brooklyn: Crown Heights & East Flatbush'), fm])
    new_d(sc, 'P-D-K4', 'East New York, Brownsville & Canarsie', BK, [S('Brooklyn: East New York & Brownsville'), cm])
    new_d(sc, 'P-D-K5', 'Southwest Brooklyn: Bay Ridge, Borough Park & Bensonhurst', BK, [S('Brooklyn: Bay Ridge & Sunset Park'), bk, S('Brooklyn: Bensonhurst & Gravesend')])
    new_d(sc, 'P-D-K6', 'South Brooklyn: Midwood, Sheepshead Bay & Coney Island', BK, ['P-SD-MW', 'P-SD-MP', S('Brooklyn: Sheepshead Bay & Coney Island')])
    cleanup(sc); return sc

def redraw():
    sc = json.loads(json.dumps(BASE)); common(sc); S = sd_by_name
    wg, bs, bw = S('Brooklyn: Williamsburg & Greenpoint'), S('Brooklyn: Bedford-Stuyvesant'), S('Brooklyn: Bushwick')
    ps, dt = S('Brooklyn: Park Slope & Carroll Gardens'), S('Brooklyn: Downtown & Fort Greene')
    ch, cn, en = S('Brooklyn: Crown Heights & East Flatbush'), S('Brooklyn: Canarsie, Flatlands & Marine Park'), S('Brooklyn: East New York & Brownsville')
    br, bk, fm = S('Brooklyn: Bay Ridge & Sunset Park'), S('Brooklyn: Borough Park & Kensington'), S('Brooklyn: Flatbush, Midwood & Ditmas Park')
    bg, sb = S('Brooklyn: Bensonhurst & Gravesend'), S('Brooklyn: Sheepshead Bay & Coney Island')
    R = {}
    R['R1'] = ('Brooklyn: Greenpoint & North Williamsburg', pick(wg, r'^Greenpoint', r'^Williamsburg \((North|West|East)\)$', r'^East Williamsburg \((West|East), North\)'))
    R['R2'] = ('Brooklyn: South Williamsburg', pick(wg, r'^South Williamsburg', r'^Williamsburg \(Southwest\)'))
    R['R3'] = ('Brooklyn: Bushwick & East Williamsburg', comms(bw) + pick(wg, r'^East Williamsburg \((West|East), South\)'))
    R['R4'] = ('Brooklyn: Bedford-Stuyvesant', pick(bs, r'^Bedford-Stuyvesant'))
    R['R5'] = ('Brooklyn: Downtown, Fort Greene & Clinton Hill', comms(dt))
    R['R6'] = ('Brooklyn: Park Slope, Carroll Gardens & Prospect Heights', [c for c in comms(ps) if not re.search(r'Windsor Terrace|Green-Wood', NAME[c])] + pick(ch, r'^Prospect Heights'))
    R['R10'] = ('Brooklyn: Kensington & Windsor Terrace', pick(ps, r'Windsor Terrace', r'Green-Wood') + pick(bk, r'^Kensington'))
    R['R7'] = ('Brooklyn: Crown Heights & Prospect Lefferts Gardens', pick(ch, r'^Crown Heights', r'^Prospect Lefferts') + pick(bs, r'^Crown Heights'))
    R['R8'] = ('Brooklyn: East Flatbush', pick(ch, r'^East Flatbush'))
    R['R9'] = ('Brooklyn: Flatbush & Ditmas Park', pick(fm, r'^Flatbush', r'^Ditmas Park'))
    R['R11'] = ('Brooklyn: Sunset Park', pick(br, r'^Sunset Park'))
    R['R12'] = ('Brooklyn: Bay Ridge & Dyker Heights', pick(br, r'^Bay Ridge', r'^Dyker'))
    R['R13'] = ('Brooklyn: Borough Park', pick(bk, r'^Borough Park', r'^Sunset Park & Borough Park'))
    R['R14'] = ('Brooklyn: Bensonhurst, Bath Beach & Gravesend', comms(bg))
    R['R15'] = ('Brooklyn: Midwood, Homecrest & Madison', pick(fm, r'Midwood') + pick(sb, r'Homecrest', r'^Madison'))
    R['R16'] = ('Brooklyn: Sheepshead Bay, Marine Park & Gerritsen Beach', pick(sb, r'^Sheepshead Bay', r'^Manhattan Beach', r'^Gerritsen') + pick(cn, r'Marine Park', r'Bergen Beach'))
    R['R17'] = ('Brooklyn: Coney Island & Brighton Beach', pick(sb, r'^Coney Island', r'^Brighton Beach', r'^Gravesend \((West|East)\)$'))
    R['R18'] = ('Brooklyn: Canarsie & Flatlands', pick(cn, r'^Canarsie', r'^Flatlands', r'Shirley Chisholm', r'Jamaica Bay'))
    R['R19'] = ('Brooklyn: East New York & Cypress Hills', pick(en, r'^Cypress Hills', r'^East New York', r'^Spring Creek'))
    R['R20'] = ('Brooklyn: Brownsville & Ocean Hill', pick(en, r'^Brownsville', r'^Ocean Hill'))
    seen = collections.Counter(c for _, cs in R.values() for c in cs)
    assert all(v == 1 for v in seen.values()), [NAME[c] for c, v in seen.items() if v > 1]
    allbk = {c for c in CM if cty(c) == '36047'}
    assert set(seen) == allbk, sorted(NAME[c] for c in allbk - set(seen))
    for k, (n, cs) in R.items(): new_sd(sc, 'P-SD-' + k, n, None, cs)
    D = {'K1': ('Williamsburg, Greenpoint & Bushwick', ['R1', 'R2', 'R3']), 'K2': ('Bedford-Stuyvesant & Crown Heights', ['R4', 'R7']),
         'K3': ('Brownstone Brooklyn', ['R5', 'R6', 'R10']), 'K4': ('Flatbush, East Flatbush & Canarsie', ['R8', 'R9', 'R18']),
         'K5': ('East New York & Brownsville', ['R19', 'R20']), 'K6': ('Southwest Brooklyn: Sunset Park, Bay Ridge & Bensonhurst', ['R11', 'R12', 'R13', 'R14']),
         'K7': ('South Brooklyn: Midwood, Sheepshead Bay & Coney Island', ['R15', 'R16', 'R17'])}
    for k, (n, rs) in D.items(): new_d(sc, 'P-D-' + k, n, BK, ['P-SD-' + r for r in rs])
    cleanup(sc); return sc

SI_D = '35620-D25'
def with_si(sc, opt):
    sc = json.loads(json.dumps(sc))
    if opt == 'brooklyn': sc['d2s'][SI_D] = BK; sc['sn'][BK] = 'Brooklyn & Staten Island'
    elif opt == 'own': sc['d2s'][SI_D] = 'P-S-SI'; sc['sn']['P-S-SI'] = 'Staten Island'; sc['sn'][BK] = 'Brooklyn'
    elif opt == 'nj': sc['d2s'][SI_D] = '35620-S23'; sc['sn']['35620-S23'] = 'Essex, Union & Staten Island'; sc['sn'][BK] = 'Brooklyn'
    return sc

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

def main():
    SC = {'today': BASE, 'mix': mix(), 'redraw': redraw()}
    base_members = {lv: {tuple(sorted(u['cs'])) for u in levels(BASE)[lv].values()} for lv in ('sd', 'd', 's')}
    out = {'cbsa': CB, 'comm': {}, 'scen': {}, 'feats': {}, 'metrics': {}, 'si': {}}
    # proposed names from the naming pass (pilot/ny_review/naming/names_*.csv), checked for uniqueness in the metro
    import glob, os
    prop = {}
    for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'naming', 'names_*.csv'))):
        for r in csv.DictReader(open(f, encoding='utf-8')):
            if r['id'] in CM and r['proposed'].strip(): prop[r['id']] = r
    final = {c: (prop[c]['proposed'].strip() if c in prop else NAME[c]) for c in CM}
    dup = collections.Counter(final.values())
    probs = []
    for c, r in prop.items():
        n = final[c]
        if dup[n] > 1: probs.append(f'duplicate: {n}')
        if len(n) > 40: probs.append(f'long: {n}')
        if re.search(r'\((?:Far )?(?:North|South|East|West|Central|Northeast|Northwest|Southeast|Southwest)(?:, |\))', n) and n.count(',') : probs.append(f'compass list: {n}')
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
    for name, sc in SC.items():
        for si in (['brooklyn'] if name == 'today' else ['brooklyn', 'own', 'nj']):
            s2 = with_si(sc, si) if name != 'today' else sc
            L = levels(s2); key = name if name == 'today' else f'{name}:{si}'
            info = {lv: {k: dict(unit_info(u, base_members[lv]), cs=sorted(u['cs']) if lv == 'sd' else None, f=fid(lv, u['cs'])) for k, u in L[lv].items()} for lv in L}
            for lv in info:
                for k in info[lv]:
                    if info[lv][k]['cs'] is None: del info[lv][k]['cs']
            out['scen'][key] = info
            bk = lambda u: all(cty(c) == '36047' for c in L['sd'][u['id']]['cs']) if 'id' in u else False
            def in_bk(lv):
                return lambda u: u['name'].startswith('Brooklyn') if lv == 'sd' else True
            Lb = {lv: {k: v for k, v in info[lv].items() if all(cty(c) == '36047' for c in L[lv][k]['cs'])} for lv in ('sd', 'd')}
            out['metrics'][key] = {'brooklyn': summary(Lb, lambda u: True), 'metro': summary(info, lambda u: True)}
    # Staten Island: commuting ties (LODES 2024 county flows, atlas frozen od files) and the vote
    od = {}
    for st in ('34', '36'):
        od.update(json.load(open(f'../atlas_app/frozen/data/pillars/labor/od/{st}.json'))['rows'])
    NM = {'36061': 'Manhattan', '36047': 'Brooklyn', '36081': 'Queens', '36005': 'The Bronx', '34039': 'Union (NJ)', '34023': 'Middlesex (NJ)', '34017': 'Hudson (NJ)', '34013': 'Essex (NJ)', '34025': 'Monmouth (NJ)', '34003': 'Bergen (NJ)'}
    out['si']['out'] = {NM[k]: od[k].get('36085', [0])[0] for k in NM if k in od}
    out['si']['in'] = {NM[k]: od['36085'].get(k, [0])[0] for k in NM}
    si_cs = [c for c in CM if cty(c) == '36085']
    out['si']['vote'] = round(sum(POP[c] * (val(c, 'pres_margin_2024') or 0) for c in si_cs if c not in SPECIAL) / sum(POP[c] for c in si_cs if c not in SPECIAL), 1)
    out['si']['pop'] = round(sum(POP[c] for c in si_cs))
    json.dump(out, open(f'{OUT}/ny_review.json', 'w'), separators=(',', ':'))
    for k, m in out['metrics'].items():
        print(k, 'Brooklyn sd', m['brooklyn']['sd'], '| d', m['brooklyn']['d'])
    for k in ('today', 'mix:brooklyn', 'redraw:brooklyn'):
        print(k, 'metro districts', out['metrics'][k]['metro']['d']['n'], 'sub-districts', out['metrics'][k]['metro']['sd']['n'])
    print('SI', out['si'])
    print('naming', out['naming'])

if __name__ == '__main__':
    main()
