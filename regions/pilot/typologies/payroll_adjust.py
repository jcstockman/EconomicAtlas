"""Payroll addresses (owner's note, 2026-12-18: "where possible and/or high-impact attempt to distribute jobs from payroll
addresses"). LODES places a worker at the establishment address the employer reports; some employers report everyone at
one office. Three kinds are detected per 2020 tract from LODES 8 WAC 2024 and moved within the county:

  education (NAICS 61) at a school-district or college-system office: 1,500+ education jobs, 10x or more what the tract's
    share of the county's residents would give, campus land under 10%, no research (Carnegie R1/R2) or medical IPEDS
    institution within 3 km, and more than 1.5 jobs per student at the IPEDS institutions within 1.5 km (12-month headcount). Moved to the county's tracts by residents (school staff work near pupils).
  health (NAICS 62) at a home-care or agency office: 1,500+ health jobs, half or more of the tract's jobs, under 35% of the
    tract's jobs paying $3,333+ a month, hospital land under 2%. Moved by residents (care is delivered at home).
  staffing (NAICS 56) at a payroll or staffing firm: 1,500+ administrative and support jobs, half or more of the tract's
    jobs, under 35% paying $3,333+ a month. Moved by the county's other jobs (placed workers work where the jobs are).

The source keeps what its share of the county's residents (or jobs) would give; the rest moves. County totals are unchanged.
Headquarters (NAICS 55) and public administration stay where reported: most of those jobs are worked at the address.
Writes out/payroll_sources.csv and the cache file typ_payroll_delta.pkl ({tract: [C000, CNS01..CNS20] deltas}).
usage: python3 payroll_adjust.py --cache DIR
"""
import argparse, collections, csv, gzip, io, math, os, pickle, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(R, 'metros')); import build_metros as bm  # noqa: E402
KINDS = {15: 'school district or college office', 16: 'home care or agency', 14: 'payroll or staffing firm'}
MIN = 1500

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); C = ap.parse_args().cache
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv'))) if not r['tract_geoid'].startswith('72')}
    lu = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'tract_land_use.csv')))}
    cn = {r['community_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
    cp = os.path.join(C, 'typ_tract_wac_ce.pkl')   # [C000, CNS01..20, CE01, CE02, CE03]
    if os.path.exists(cp): W = pickle.load(open(cp, 'rb'))
    else:
        W = collections.defaultdict(lambda: [0] * 24)
        for st in sorted({t[:2] for t in tc}):
            ab = bm.ABBR[st]
            fn = next((f'{C}/{ab}_wac_S000_JT00_{y}.csv.gz' for y in (2024, 2023, 2022, 2021) if os.path.exists(f'{C}/{ab}_wac_S000_JT00_{y}.csv.gz')), None)
            if not fn: continue
            with gzip.open(fn, 'rt') as f:
                rd = csv.reader(f); h = next(rd); ix = [h.index('C000')] + [h.index('CNS%02d' % n) for n in range(1, 21)] + [h.index(k) for k in ('CE01', 'CE02', 'CE03')]
                for row in rd:
                    t = row[0][:11]
                    if t in tc:
                        v = W[t]
                        for k, i in enumerate(ix): v[k] += int(row[i])
        W = dict(W); pickle.dump(W, open(cp, 'wb'))
    # IPEDS institutions (HD2024 and EFFY2024 12-month headcount, in the cache from the Global connections build)
    def ipeds(fn):
        z = zipfile.ZipFile(os.path.join(C, fn)); n = next(x for x in z.namelist() if x.lower().endswith('.csv'))
        return csv.DictReader(io.TextIOWrapper(z.open(n), encoding='utf-8-sig', errors='replace'))
    enr = {r['UNITID']: int(r['EFYTOTLT'] or 0) for r in ipeds('EFFY2024.zip') if r['EFFYALEV'] == '1'}
    inst = [(float(r['LATITUDE']), float(r['LONGITUD']), enr.get(r['UNITID'], 0), r['HOSPITAL'] == '1' or r['MEDICAL'] == '1' or r['C21BASIC'] in ('15', '16'), r['INSTNM'])
            for r in ipeds('HD2024.zip') if r['LATITUDE'] not in ('', '.') and enr.get(r['UNITID'], 0) >= 500]
    import typ_common  # noqa: F401
    from shapely.geometry import Point
    sys.path.insert(0, os.path.join(R, 'pieces')); import build_crosswalk as bx; bx.CACHE = C
    land = bx.land_tracts(sorted({bx.cty(t) for t in tc}))
    pts = {t: (g.representative_point().y, g.representative_point().x) for t, g in land.items() if t in tc}
    def campus(t):
        """students at institutions in the tract or within 1.5 km, and the name of any research or medical one within 3 km"""
        g = land.get(t)
        if g is None: return 0, ''
        lat0, lon0 = pts[t]; stu, big = 0, ''
        for la, lo, e, rm, nm in inst:
            if abs(la - lat0) > .1 or abs(lo - lon0) > .12: continue
            d = 0 if g.contains(Point(lo, la)) else math.hypot((lo - lon0) * 111 * math.cos(math.radians(la)), (la - lat0) * 111)
            if d <= 1.5: stu += e
            if rm and d <= 3: big = big or nm   # university offices just off campus (UCLA's on Wilshire) stay
        return stu, big
    pop = {t: int(tc[t]['pop2020'] or 0) for t in tc}
    cty = collections.defaultdict(list); [cty[t[:5]].append(t) for t in W]
    cpop = {c: sum(pop[t] for t in ts) for c, ts in cty.items()}
    lf = lambda t, k: float(lu[t][k + '_m2']) / max(float(lu[t]['land_m2']), 1) if t in lu else 0
    src = []
    for t, v in W.items():
        J = v[0] or 1; c = t[:5]
        for n, kind in KINDS.items():
            j = v[n]
            if j < MIN: continue
            if n == 15:
                exp = sum(W[x][15] for x in cty[c]) * pop[t] / max(cpop[c], 1)
                if j < 10 * max(exp, 1) or lf(t, 'campus') >= .1: continue
                stu, big = campus(t)
                if big or j <= 1.5 * stu: continue   # a research or medical university, or colleges that can employ these staff
            elif n == 16:
                if j / J < .5 or v[23] / J >= .35 or lf(t, 'hospital') >= .02: continue
                exp = sum(W[x][16] for x in cty[c]) * pop[t] / max(cpop[c], 1)
            else:
                if j / J < .5 or v[23] / J >= .35: continue
                cj = sum(W[x][0] for x in cty[c])
                exp = sum(W[x][14] for x in cty[c]) * W[t][0] / max(cj, 1)
            src.append((t, n, kind, j, int(min(j, exp))))
    delta = collections.defaultdict(lambda: [0] * 21)
    rows = []
    for t, n, kind, j, keep in sorted(src, key=lambda s: -s[3]):
        mv = j - keep; c = t[:5]
        tg = [x for x in cty[c] if x != t]
        wt = {x: (W[x][0] if n == 14 else pop[x]) for x in tg}; tw = sum(wt.values())
        if not tw: continue
        delta[t][n] -= mv; delta[t][0] -= mv
        given = 0
        for x in tg:   # whole jobs, remainder to the largest weight
            g = int(mv * wt[x] / tw); delta[x][n] += g; delta[x][0] += g; given += g
        big = max(tg, key=lambda x: wt[x]); delta[big][n] += mv - given; delta[big][0] += mv - given
        rows.append({'tract_geoid': t, 'county': c, 'metro': tc[t]['metro'], 'community': cn.get(tc[t]['community_id'], ''), 'sector': 'CNS%02d' % n, 'kind': kind,
                     'jobs_tract': W[t][0], 'jobs_sector': j, 'kept': keep, 'moved': mv, 'to_tracts': len(tg)})
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    w = csv.DictWriter(open(os.path.join(HERE, 'out', 'payroll_sources.csv'), 'w'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    pickle.dump(dict(delta), open(os.path.join(C, 'typ_payroll_delta.pkl'), 'wb'))
    assert all(abs(sum(d[0] for x, d in delta.items() if x[:5] == c)) == 0 for c in {r['county'] for r in rows})
    by = collections.Counter(); jb = collections.Counter()
    for r in rows: by[r['kind']] += 1; jb[r['kind']] += r['moved']
    print(f"{len(rows)} payroll addresses, {sum(jb.values()):,} jobs moved within their counties:", {k: f"{by[k]} / {jb[k]:,}" for k in by})
    for k in KINDS.values():
        xs = [r for r in rows if r['kind'] == k][:12]
        print(k, '|', '; '.join(f"{r['community']} ({r['county']}, {r['moved']:,})" for r in xs))

if __name__ == '__main__':
    main()
