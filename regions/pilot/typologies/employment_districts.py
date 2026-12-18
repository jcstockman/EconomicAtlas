"""Prototype employment districts: lower-density industrial, logistics, port and airport job areas outside the business
centres (owner's choice, 2026-12-18).

From LODES 8 WAC 2024 by 2020 tract in the covered metros outside Puerto Rico:
  1. a tract qualifies when it is in no business centre, has MIN_TRACT+ jobs and DENSITY+ jobs per km2 of land, and
     (land: 2020 Gazetteer, inland water excluded) either IND_SHARE+ of its jobs are industrial (NAICS 22, 23, 31-33, 42, 48-49) or 30%+ of its land is airport
  2. qualifying tracts connected on land (50 m+ of shared land boundary) or across a river up to 0.6 km wide in one metro form a district of 4,000+ jobs in metros under 1M residents, 6,000+ in 1-2.5M and 8,000+ in larger ones
  3. type: Airport (airport land 20%+ of the district),
     Port (a USACE port terminal point inside and transportation and warehousing 15%+), Logistics (wholesale and
     transportation 55%+ of the industrial jobs), Manufacturing (manufacturing 55%+), else Mixed industrial
Writes out/employment_districts.csv and out/employment_district_tracts.csv; caches tract sectors in the scratchpad.
usage: python3 employment_districts.py --cache DIR
"""
import argparse, collections, csv, gzip, json, math, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(R, 'pieces')); sys.path.insert(0, os.path.join(R, 'metros'))
import build_crosswalk as bx  # noqa: E402
import build_metros as bm  # noqa: E402
import tract_land  # noqa: E402
from shapely.geometry import Point  # noqa: E402
MIN_TRACT, DENSITY, IND_SHARE, RIVER = 500, 150, 0.5, 0.6
TIERS = [(1e6, 4_000), (2.5e6, 6_000), (9e9, 8_000)]   # district jobs by metro residents (round 3; 8,000 everywhere before)
IND = (3, 4, 5, 6, 8)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args(); bx.CACHE = a.cache
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv'))) if not r['tract_geoid'].startswith('72')}
    lu = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'tract_land_use.csv')))}
    inc = {r['tract_geoid'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centre_tracts.csv')))}
    cp = os.path.join(a.cache, 'typ_tract_wac.pkl')
    if os.path.exists(cp): W = pickle.load(open(cp, 'rb'))
    else:
        W = collections.defaultdict(lambda: [0] * 21)
        for st in sorted({t[:2] for t in tc}):
            ab = bm.ABBR[st]
            fn = next((f'{a.cache}/{ab}_wac_S000_JT00_{y}.csv.gz' for y in (2024, 2023, 2022, 2021) if os.path.exists(f'{a.cache}/{ab}_wac_S000_JT00_{y}.csv.gz')), None)
            if not fn: continue
            with gzip.open(fn, 'rt') as f:
                rd = csv.reader(f); h = next(rd); ix = [h.index('C000')] + [h.index('CNS%02d' % n) for n in range(1, 21)]
                for row in rd:
                    t = row[0][:11]
                    if t in tc:
                        v = W[t]
                        for k, i in enumerate(ix): v[k] += int(row[i])
        W = dict(W); pickle.dump(W, open(cp, 'wb'))
    land = bx.land_tracts(sorted({bx.cty(t) for t in tc}))
    import typ_common; gz = typ_common.gaz_land_km2(a.cache)
    km2 = {t: gz.get(t, 0) for t in tc}   # Gazetteer land: inland water excluded (owner's note, round 3)
    def ok(t):
        if t in inc or t not in W or km2.get(t, 0) <= 0: return False
        v = W[t]; j = v[0]
        if j < MIN_TRACT or j / km2[t] < DENSITY: return False
        return sum(v[n] for n in IND) / j >= IND_SHARE or float(lu[t]['airport_m2']) / 1e6 / km2[t] >= .3
    Q = {t for t in tc if ok(t)}
    mpop = collections.Counter(); [mpop.update({r['cbsa']: int(float(r['pop2025']))}) for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv')))]
    minj = {m: next(j for top, j in TIERS if p < top) for m, p in mpop.items()}
    adj = collections.defaultdict(set)
    for (x, y), (kl, _) in tract_land.pairs().items():
        if x in Q and y in Q and kl >= 0.05 and tc[x]['metro'] == tc[y]['metro']: adj[x].add(y); adj[y].add(x)
    for (x, y), km in tract_land.gaps().items():   # across a river up to RIVER km wide (owner's note on waterways, round 3)
        if x in Q and y in Q and km <= RIVER and tc[x]['metro'] == tc[y]['metro']: adj[x].add(y); adj[y].add(x)
    seen, comps = set(), []
    for s0 in sorted(Q):
        if s0 in seen: continue
        c = {s0}; stk = [s0]; seen.add(s0)
        while stk:
            x = stk.pop()
            for y in adj[x]:
                if y not in seen: seen.add(y); c.add(y); stk.append(y)
        if sum(W[t][0] for t in c) >= minj[tc[s0]['metro']]: comps.append(sorted(c))
    ports = [(r['port'], Point(float(r['lon']), float(r['lat']))) for r in csv.DictReader(open(os.path.join(R, 'pillars', 'infrastructure_ports.csv')))]
    cname = {r['community_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
    rows, mem = [], []
    for c in sorted(comps, key=lambda c: (tc[c[0]]['metro'], -sum(W[t][0] for t in c))):
        J = sum(W[t][0] for t in c); s = [sum(W[t][n] for t in c) for n in range(21)]
        ind = sum(s[n] for n in IND); lk = sum(km2[t] for t in c); air = sum(float(lu[t]['airport_m2']) for t in c if t in lu) / 1e6
        port = next((p for p, pt in ports if any(t in land and land[t].contains(pt) for t in c)), '')
        if air / lk >= .2: typ = 'Airport'
        elif port and s[8] / J >= .15: typ = 'Port'
        elif (s[6] + s[8]) / ind >= .55: typ = 'Logistics'
        elif s[5] / ind >= .55: typ = 'Manufacturing'
        else: typ = 'Mixed industrial'
        top = max(c, key=lambda t: W[t][0]); cm = collections.Counter(); [cm.update({tc[t]['community_id']: W[t][0]}) for t in c]
        m = tc[c[0]]['metro']; did = f"{m}-E{sum(1 for r in rows if r['cbsa'] == m) + 1:02d}"
        rows.append({'district_id': did, 'cbsa': m, 'type': typ, 'name': cname.get(cm.most_common(1)[0][0], ''), 'port': port, 'jobs': J, 'km2': round(lk, 1),
                     'density': round(J / lk), 'tracts': len(c), 'ind_share': round(ind / J, 3), 'mfg': round(s[5] / J, 3), 'whsl': round(s[6] / J, 3),
                     'transp': round(s[8] / J, 3), 'constr': round(s[4] / J, 3), 'util': round(s[3] / J, 3), 'airport_land': round(air / lk, 3), 'top_tract': top})
        mem += [{'district_id': did, 'tract_geoid': t, 'jobs': W[t][0]} for t in c]
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    for fn, rs in (('employment_districts.csv', rows), ('employment_district_tracts.csv', mem)):
        w = csv.DictWriter(open(os.path.join(HERE, 'out', fn), 'w'), fieldnames=list(rs[0])); w.writeheader(); w.writerows(rs)
    T = sum(v[0] for v in W.values()); TI = sum(sum(v[n] for n in IND) for v in W.values())
    print(f"{len(Q):,} qualifying tracts; {len(rows)} districts in {len({r['cbsa'] for r in rows})} metros, {sum(r['jobs'] for r in rows)/1e6:.1f}M jobs "
          f"({sum(r['jobs']*r['ind_share'] for r in rows)/TI:.0%} of industrial jobs; centres hold 9%)")
    print(collections.Counter(r['type'] for r in rows))
    for t in ('Airport', 'Port', 'Logistics', 'Manufacturing', 'Mixed industrial'):
        xs = sorted([r for r in rows if r['type'] == t], key=lambda r: -r['jobs'])[:8]
        print(t, '|', '; '.join(f"{r['name']} ({r['cbsa']}, {r['jobs']//1000}k{', ' + r['port'].split(',')[0] if r['port'] else ''})" for r in xs))

if __name__ == '__main__':
    main()
