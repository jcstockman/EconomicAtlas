"""Prototype neighbourhood types of community areas (owner's choice, 2026-12-18): residential character from ACS 2020-24
tract counts summed to community areas, with no race, ethnicity, birthplace, vote or religion field read.
Inputs: B25127 (occupied homes by tenure, year built and units in structure), B11001 (households: family, living
alone), B01001 (age: under 18, 18-24, 65+), B25004 and B25001 (seasonal homes); the area's residents per square mile and
jobs per employed resident from indicators_communities.csv.
Types, first match:
  Workplace district   jobs per employed resident 3+ (and not a special land-use area)
  Student quarter      18-24 year-olds 30%+ of residents
  Seasonal & resort    seasonal homes 25%+ of all homes
  Retirement           65+ 35%+ of residents
  High-rise urban      homes in buildings of 20+ units 40%+, 10,000+ residents per square mile
  Suburban towers      the same at lower density (condominium and apartment towers)
  Apartment neighbourhood  homes in buildings of 5+ units 50%+
  Rural and small-town  residents mostly in exurban, small-town or rural tracts (settlement type), under 1,500 per sq mi
  then by the median year its occupied homes were built (round 3, owner's note: outer suburbs that grew over several
  decades had read as mixed-era):
  Pre-war neighbourhood    built before 1940 35%+ or median before 1940, under 75% single-unit; Pre-war town or
                           suburb  the same, 75%+ single-unit
  Postwar suburb       median 1940-1969
  Late-century suburb  median 1970-1989
  Turn-of-century suburb  median 1990-2004
  New-growth suburb    median 2005 or later
Writes out/neighbourhood_types.csv.
usage: python3 neighbourhood_types.py --cache DIR
"""
import argparse, collections, csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(R, 'pieces')); sys.path.insert(0, os.path.join(R, 'keys'))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402
YB = ['2020+', '2000-19', '1980-99', '1960-79', '1940-59', 'pre-1940']; UN = ['1', '2-4', '5-19', '20-49', '50+', 'mobile']
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args(); bx.CACHE = a.cache
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv'))) if not r['tract_geoid'].startswith('72')}
    T = set(tc)
    b27, b11, b01, b04, b25 = (bk.acs_table(t, T) for t in ('B25127', 'B11001', 'B01001', 'B25004', 'B25001'))
    v = lambda d, k: (d or {}).get(k) or 0
    C = collections.defaultdict(collections.Counter)
    for t, r in tc.items():
        c = C[r['community_id']]; d = b27.get(t)
        for ten, base in (('o', 2), ('r', 45)):
            for i, y in enumerate(YB):
                blk = base + 1 + 7 * i
                for j, u in enumerate(UN): c[f'yb_{y}'] += v(d, 'B25127_%03d' % (blk + 1 + j)); c[f'un_{u}'] += v(d, 'B25127_%03d' % (blk + 1 + j))
        c['homes'] += v(d, 'B25127_001')
        c['hh'] += v(b11.get(t), 'B11001_001'); c['alone'] += v(b11.get(t), 'B11001_008')
        p = b01.get(t); c['pop'] += v(p, 'B01001_001')
        c['u18'] += sum(v(p, 'B01001_%03d' % k) for k in list(range(3, 7)) + list(range(27, 31)))
        c['a1824'] += sum(v(p, 'B01001_%03d' % k) for k in list(range(7, 11)) + list(range(31, 35)))
        c['a65'] += sum(v(p, 'B01001_%03d' % k) for k in list(range(20, 26)) + list(range(44, 50)))
        c['seasonal'] += v(b04.get(t), 'B25004_006'); c['all_homes'] += v(b25.get(t), 'B25001_001')
    ind = {r['community_id']: r for r in csv.DictReader(open(os.path.join(R, 'atlas', 'indicators_communities.csv')))}
    f = lambda x, k: float(x.get(k) or 0)
    rows = []
    for cid, c in C.items():
        x = ind.get(cid)
        if not x: continue
        H = c['homes'] or 1; P = c['pop'] or 1
        s = {'pre40': c['yb_pre-1940'] / H, 'w4079': (c['yb_1940-59'] + c['yb_1960-79']) / H, 'b8099': c['yb_1980-99'] / H,
             'n2000': (c['yb_2000-19'] + c['yb_2020+']) / H, 'single': c['un_1'] / H, 'u5': (c['un_5-19'] + c['un_20-49'] + c['un_50+']) / H,
             'u20': (c['un_20-49'] + c['un_50+']) / H, 'mobile': c['un_mobile'] / H, 'u18': c['u18'] / P, 'a1824': c['a1824'] / P, 'a65': c['a65'] / P,
             'alone': c['alone'] / (c['hh'] or 1), 'seasonal': c['seasonal'] / (c['all_homes'] or 1)}
        dens = f(x, 'density_2025'); jpr = f(x, 'jobs_per_employed_resident')
        rur = (f(x, 'share_settle_exurb') + f(x, 'share_settle_small_town') + f(x, 'share_settle_rural')) / 100   # the file stores percentages
        # median year built (occupied homes), interpolated within the ACS bins
        bins = [('pre-1940', 1920, 1940), ('1940-59', 1940, 1960), ('1960-79', 1960, 1980), ('1980-99', 1980, 2000), ('2000-19', 2000, 2020), ('2020+', 2020, 2025)]
        cnt = {'pre-1940': c['yb_pre-1940'], '1940-59': c['yb_1940-59'], '1960-79': c['yb_1960-79'], '1980-99': c['yb_1980-99'], '2000-19': c['yb_2000-19'], '2020+': c['yb_2020+']}
        half, acc, my = sum(cnt.values()) / 2, 0, None
        for k, lo, hi in bins:
            if cnt[k] and acc + cnt[k] >= half: my = lo + (hi - lo) * (half - acc) / cnt[k]; break
            acc += cnt[k]
        s['median_year'] = my or 0
        if x['kind'] == 'special': t = 'Special land use'
        elif jpr >= 3: t = 'Workplace district'
        elif s['a1824'] >= .30: t = 'Student quarter'
        elif s['seasonal'] >= .25: t = 'Seasonal & resort'
        elif s['a65'] >= .35: t = 'Retirement'
        elif s['u20'] >= .40: t = 'High-rise urban' if dens >= 10000 else 'Suburban towers'
        elif s['u5'] >= .50: t = 'Apartment neighbourhood'
        elif rur >= .5 and dens < 1500: t = 'Rural and small-town'
        elif s['pre40'] >= .35 or s['median_year'] < 1940: t = 'Pre-war neighbourhood' if s['single'] < .75 else 'Pre-war town or suburb'
        elif s['median_year'] < 1970: t = 'Postwar suburb'
        elif s['median_year'] < 1990: t = 'Late-century suburb'
        elif s['median_year'] < 2005: t = 'Turn-of-century suburb'
        else: t = 'New-growth suburb'
        rows.append({'community_id': cid, 'name': x['name'], 'metro': x['metro'], 'kind': x['kind'], 'pop2025': x['pop2025'], 'density': round(dens),
                     'jobs_per_res': round(jpr, 2), 'type': t, **{k: round(val, 3) for k, val in s.items()}})
    w = csv.DictWriter(open(os.path.join(HERE, 'out', 'neighbourhood_types.csv'), 'w'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    cnt = collections.Counter(r['type'] for r in rows); pop = collections.Counter()
    for r in rows: pop[r['type']] += float(r['pop2025'] or 0)
    for k, n in cnt.most_common(): print(f"{k:26s} {n:6,d} areas {pop[k]/1e6:6.1f}M residents")
    for k, _ in cnt.most_common():
        xs = sorted([r for r in rows if r['type'] == k], key=lambda r: -float(r['pop2025'] or 0))[:6]
        print(k, '|', '; '.join(f"{r['name']} ({r['metro']})" for r in xs))
if __name__ == '__main__':
    main()
