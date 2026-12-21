"""Settlement type v2 (typologies release B, 2026-12-18; ten classes since 2026-12-21): classes refining the atlas's six-class tract settlement type
(regions/atlas/tract_sources.py) in the Metro Viewer's covered metros (tracts with a community area). Reviewed on the
typology review page (rounds 2-4); the six-class type stays inside the geography build, Outcomes and Mobility.

  dense urban            (owner, 2026-12-21) a tract urban with 15,000+ residents per square mile in its 3 km
                         neighbourhood (tract_sources.area_density), and not compact single-family
  compact single-family  a tract urban by residential density (not by jobs: under 10,000 jobs per square mile) with 75%
                         or more of its occupied homes single-unit (ACS B25127)
  dense suburb           4,000-5,500 residents per square mile (the 3 km neighbourhood density of tract_sources)
  mid-density suburb     2,500-4,000 (the rest of the six-class dense suburb)
  satellite town         a built-up tract (six-class urban, dense suburb or suburb) whose 2020 Census urban area is
                         neither the metro's largest nor the one holding its CBD tract, and holds under 250,000 and under
                         20% of the metro's residents; special land-use tracts (codes 9800+) are left out
Every other tract keeps its six-class type. Tracts outside the covered metros keep theirs too.

refine() is called by regions/atlas/build_indicators.py; run alone, it rebuilds the six-class type for the covered tracts
and writes out/settlement_v2_tracts.csv (tract, metro, residents, old, new, town) for the checks.
usage: python3 settlement_v2.py --cache DIR
"""
import argparse, collections, csv, io, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(R, 'pieces')); sys.path.insert(0, os.path.join(R, 'keys')); sys.path.insert(0, os.path.join(R, 'atlas'))
SETTLEMENT2 = ['dense_urban', 'urban', 'compact_single_family', 'dense_suburb', 'mid_density_suburb', 'suburb', 'satellite_town', 'exurb', 'small_town', 'rural']
LABEL2 = {'dense_urban': 'Dense urban', 'urban': 'Urban', 'compact_single_family': 'Compact single-family', 'dense_suburb': 'Dense suburb', 'mid_density_suburb': 'Mid-density suburb',
          'suburb': 'Suburb', 'satellite_town': 'Satellite town', 'exurb': 'Exurb', 'small_town': 'Small town', 'rural': 'Rural'}
BIG, SHARE, SINGLE, JOBS_URBAN, DENSE, DENSE_URBAN = 250_000, 0.20, 0.75, 10_000, 4_000, 15_000
UA_ZIP = 'https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_ua20_500k.zip'


def tract_ua(pts):
    """{tract: 2020 Census urban area name} for the given {tract: (lon, lat)} internal points."""
    import build_crosswalk as bx, shapefile
    from shapely.geometry import shape, Point
    from shapely.strtree import STRtree
    z = zipfile.ZipFile(bx.fetch(UA_ZIP)); shp = [n for n in z.namelist() if n.endswith('.shp')][0]
    r = shapefile.Reader(shp=io.BytesIO(z.read(shp)), dbf=io.BytesIO(z.read(shp[:-4] + '.dbf')))
    f = [x[0] for x in r.fields[1:]]; geoms, names = [], []
    for sr in r.iterShapeRecords():
        d = dict(zip(f, sr.record)); geoms.append(shape(sr.shape.__geo_interface__)); names.append(d.get('NAME20') or d.get('NAMELSAD20'))
    tree = STRtree(geoms); out = {}
    for t, (x, y) in pts.items():
        p = Point(x, y)
        for i in tree.query(p):
            if geoms[i].contains(p): out[t] = names[i]; break
    return out


def single_share(tracts):
    """{tract: share of occupied homes single-unit}, ACS 2020-2024 B25127."""
    import build_keys as bk
    b = bk.acs_table('B25127', set(tracts)); out = {}
    for t, d in b.items():
        if d and d.get('B25127_001'):
            out[t] = sum((d.get('B25127_%03d' % (blk + 1)) or 0) for blk in [3 + 7 * i for i in range(6)] + [46 + 7 * i for i in range(6)]) / d['B25127_001']
    return out


def refine(st, metro_of, pop, land, pts, dens, jobs, cbd):
    """{tract: nine-class type}, {tract: satellite town name}. st: six-class types; metro_of: {tract: covered metro};
    pop: residents; land: square miles; pts: internal points; dens: neighbourhood density (tract_sources.area_density);
    jobs: workplace jobs; cbd: {metro: CBD tract}."""
    cov = [t for t in st if t in metro_of]
    single = single_share(cov)
    new = dict(st)
    for t in cov:
        jd = jobs.get(t, 0) / max(land.get(t, 0.0), 1e-3)
        if st[t] == 'urban' and single.get(t, 0) >= SINGLE and jd < JOBS_URBAN: new[t] = 'compact_single_family'
        elif st[t] == 'urban' and dens.get(t, 0) >= DENSE_URBAN: new[t] = 'dense_urban'
        elif st[t] == 'dense_suburb' and dens.get(t, 0) < DENSE: new[t] = 'mid_density_suburb'
    ua = tract_ua({t: pts[t] for t in cov if t in pts})
    upop = collections.defaultdict(collections.Counter)
    for t in cov:
        if t in ua: upop[metro_of[t]][ua[t]] += pop.get(t, 0.0)
    town = {}
    for t in cov:
        u, m = ua.get(t), metro_of[t]
        if not u or not upop[m]: continue
        big = upop[m].most_common(1)[0][0]; main = ua.get(cbd.get(m)) or big; mp = sum(upop[m].values())
        if u not in (main, big) and upop[m][u] < BIG and upop[m][u] < SHARE * mp and st[t] in ('urban', 'dense_suburb', 'suburb') and int(t[5:9]) < 9800:
            new[t] = 'satellite_town'; town[t] = u
    return new, town


def cbd_tracts():
    return {r['cbsa']: r['top_tract'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centres.csv'))) if r['kind'] == 'cbd'}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args()
    import build_crosswalk as bx, build_keys as bk, tract_sources as tsrc
    bx.CACHE = a.cache
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv'))) if r['metro']}
    head = {r['community_id']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
    metro_of = {t: head[r['community_id']]['metro'] for t, r in tc.items() if r['community_id'] in head and head[r['community_id']]['metro']}
    z = zipfile.ZipFile(bx.fetch('https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_tracts_national.zip'))
    rr = csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding='latin-1'), delimiter='\t'); h = [x.strip() for x in next(rr)]
    gi, ls, la, lo = h.index('GEOID'), h.index('ALAND_SQMI'), h.index('INTPTLAT'), h.index('INTPTLONG')
    land, pts = {}, {}
    for q in rr:
        if q[gi] in metro_of: land[q[gi]] = float(q[ls]); pts[q[gi]] = (float(q[lo]), float(q[la]))
    T = sorted(metro_of)
    pop = {t: (d or {}).get('B01001_001') or 0.0 for t, d in bk.acs_table('B01001', set(T)).items()}
    ex = {}
    st, _ = tsrc.settlement(T, pop, land, pts, extra=ex)
    new, town = refine(st, metro_of, pop, land, pts, ex['dens'], ex['jobs'], cbd_tracts())
    rows = [{'tract': t, 'metro': metro_of[t], 'pop': round(pop.get(t, 0)), 'old': st[t], 'new': new[t], 'town': town.get(t, '')} for t in T]
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    w = csv.DictWriter(open(os.path.join(HERE, 'out', 'settlement_v2_tracts.csv'), 'w', newline=''), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    P = collections.Counter()
    for r in rows: P[r['new']] += r['pop']
    print(f"{len({(r['metro'], r['town']) for r in rows if r['town']})} satellite towns;", {k: round(P[k] / 1e6, 1) for k in SETTLEMENT2})


if __name__ == '__main__':
    main()
