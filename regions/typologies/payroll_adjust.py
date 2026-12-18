"""Payroll addresses (owner's note, 2026-12-18: "where possible and/or high-impact attempt to distribute jobs from payroll
addresses"). LODES places a worker at the establishment address the employer reports; some employers report everyone at
one office. Three kinds are detected per 2020 tract from LODES 8 WAC 2024 and moved within the county:

  education (NAICS 61) at a school-district or college-system office: 1,500+ education jobs, 10x or more what the tract's
    share of the county's residents would give, campus land under 10%, no research (Carnegie R1/R2) or medical IPEDS
    institution within 3 km, and more than 1.5 jobs per student at the IPEDS institutions within 1.5 km (12-month headcount).
    Moved to where the jobs are worked (round 7c, owner: "proceed with 2 and 3"): a school district's to its own schools by
    teachers (NCES Common Core of Data 2023, fetch_ccd.py; the district whose office is within 3 km, or that teaches mostly in
    the county with staff 0.4-2.5x the jobs; never more than 1.25x its staff), a college system's office (IPEDS
    administrative unit within 1 km) to its campuses within 60 km by enrolment, an office within 15 km of a 10,000+ student
    institution in the county to that campus, else the county's public schools by teachers.
  health (NAICS 62) at a home-care or agency office: 1,500+ health jobs, half or more of the tract's jobs, under 35% of the
    tract's jobs paying $3,333+ a month, hospital land under 2%. Moved by residents (care is delivered at home).
  staffing (NAICS 56) at a payroll or staffing firm: 1,500+ administrative and support jobs, half or more of the tract's
    jobs, under 35% paying $3,333+ a month. Moved by the county's other jobs (placed workers work where the jobs are).

The source keeps what its share of the county's residents (or jobs) would give; the rest moves. Totals are unchanged
(education can cross a county line where a district's schools do).
Headquarters (NAICS 55) and public administration stay where reported: most of those jobs are worked at the address.
Writes out/payroll_sources.csv and the cache files typ_payroll_delta.pkl ({tract: [C000, CNS01..CNS20] deltas}) and
typ_payroll_removed.pkl (the removals alone), and typ_payroll_bands.pkl (earnings bands moved with the jobs, in the
source tract's mix). Job counts (community areas, jobs-housing) take the deltas; the cluster
builds (business centres, local centres, employment districts) take only the removals, because the moved jobs are worked
across homes and schools, not in a cluster (spread by residents, home care had made dense Brooklyn blocks into centres).
usage: python3 payroll_adjust.py --cache DIR
"""
import argparse, collections, csv, gzip, io, math, os, pickle, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..')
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
    HD = [r for r in ipeds('HD2024.zip') if r['LATITUDE'] not in ('', '.')]
    inst = [(float(r['LATITUDE']), float(r['LONGITUD']), enr.get(r['UNITID'], 0), r['HOSPITAL'] == '1' or r['MEDICAL'] == '1' or r['C21BASIC'] in ('15', '16'), r['INSTNM'])
            for r in HD if enr.get(r['UNITID'], 0) >= 500]
    sysoff = [(float(r['LATITUDE']), float(r['LONGITUD']), r['F1SYSCOD'].strip(), r['INSTNM']) for r in HD if r['SECTOR'] == '0' and r['F1SYSCOD'].strip() not in ('', '-2')]
    members = collections.defaultdict(list)
    for r in HD:
        if r['SECTOR'] != '0' and enr.get(r['UNITID'], 0) > 0: members[r['F1SYSCOD'].strip()].append((float(r['LATITUDE']), float(r['LONGITUD']), enr[r['UNITID']], r['INSTNM']))
    big_inst = [(la, lo, e, nm) for la, lo, e, rm, nm in inst if e >= 10000]
    # NCES Common Core of Data 2023 (fetch_ccd.py): public schools with teachers, and school-district offices
    import glob, json
    schools = [x for f in glob.glob(os.path.join(C, 'ccd_schools_2023_*.json')) for x in json.load(open(f))
               if x['latitude'] and x['teachers_fte'] and x['teachers_fte'] > 0 and x['virtual'] != 1]
    leas = [x for f in glob.glob(os.path.join(C, 'ccd_leas_2023_*.json')) for x in json.load(open(f)) if x['latitude']]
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
    from shapely.strtree import STRtree
    tl = [t for t in pts]; tree = STRtree([land[t] for t in tl])
    def tract_of(lat, lon):
        p = Point(lon, lat)
        for i in tree.query(p):
            if land[tl[i]].contains(p): return tl[i]
        return None
    km = lambda a, b, c, d: math.hypot((d - b) * 111 * math.cos(math.radians(a)), (c - a) * 111)
    sch_t = collections.defaultdict(float); lea_sch = collections.defaultdict(lambda: collections.defaultdict(float)); cty_sch = collections.defaultdict(lambda: collections.defaultdict(float))
    for x in schools:
        t = tract_of(x['latitude'], x['longitude'])
        if t: lea_sch[x['leaid']][t] += x['teachers_fte']; cty_sch[t[:5]][t] += x['teachers_fte']
    lea_cty = {}   # a district's county is where most of its teachers are (some CCD office geocodes are wrong: Metro Nashville's sits in Coffee County)
    for l, ts in lea_sch.items():
        cc = collections.Counter(); [cc.update({x[:5]: w}) for x, w in ts.items()]; lea_cty[l] = cc.most_common(1)[0][0]
    def education_targets(t):
        """where a payroll address's education jobs are worked: (label, {tract: weight}, cap)"""
        lat0, lon0 = pts[t]
        # the school district: nearest office within 3 km, or teaching mostly in the county with staff 0.4-2.5x the jobs (never jobs over 2.5x its staff)
        j = W[t][15]; cand = []
        for x in leas:
            if not lea_sch.get(x['leaid']) or not x['staff_total_fte']: continue
            d = km(lat0, lon0, x['latitude'], x['longitude'])
            r = j / x['staff_total_fte']
            if r <= 2.5 and (d <= 3 or (lea_cty.get(x['leaid']) == t[:5] and r >= .4)): cand.append((d, x))
        if cand:
            d, x = min(cand, key=lambda c: c[0])
            return 'school district: ' + x['lea_name'], dict(lea_sch[x['leaid']]), 1.25 * x['staff_total_fte']
        so = [x for x in sysoff if abs(x[0] - lat0) < .05 and abs(x[1] - lon0) < .06 and (tract_of(x[0], x[1]) == t or km(lat0, lon0, x[0], x[1]) <= 1)]
        if so:
            la, lo, code, nm = so[0]; wt = collections.defaultdict(float)
            for a, b, e, _ in members[code]:
                tt = tract_of(a, b) if km(la, lo, a, b) <= 60 else None
                if tt: wt[tt] += e
            if wt: return 'college system: ' + nm, dict(wt), None
        bi = [(km(lat0, lon0, a, b), e, a, b, nm) for a, b, e, nm in big_inst if abs(a - lat0) < .2 and abs(b - lon0) < .25]
        bi = [x for x in bi if x[0] <= 15 and (tract_of(x[2], x[3]) or '')[:5] == t[:5]]
        if bi:
            d, e, a, b, nm = min(bi); return 'university: ' + nm, {tract_of(a, b): 1.0}, None
        return 'county public schools', dict(cty_sch.get(t[:5], {})), None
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
    bands = collections.defaultdict(lambda: [0.0, 0.0, 0.0])   # earnings bands moved with the jobs: the source tract's mix
    rows = []
    for t, n, kind, j, keep in sorted(src, key=lambda s: -s[3]):
        mv = j - keep; c = t[:5]; how = 'county residents' if n == 16 else 'county jobs'
        if n == 15:
            how, wt, cap = education_targets(t)
            if cap: mv = int(min(mv, cap))
            wt = {x: w for x, w in wt.items() if x != t and w > 0}
        else:
            wt = {x: (W[x][0] if n == 14 else pop[x]) for x in cty[c] if x != t}
        tg = list(wt); tw = sum(wt.values())
        if not tw or mv <= 0: continue
        delta[t][n] -= mv; delta[t][0] -= mv
        mix = [W[t][21 + b] / max(W[t][0], 1) for b in range(3)]
        for b in range(3): bands[t][b] -= mv * mix[b]
        given = 0
        for x in tg:   # whole jobs, remainder to the largest weight
            g = int(mv * wt[x] / tw); delta[x][n] += g; delta[x][0] += g; given += g
            for b in range(3): bands[x][b] += g * mix[b]
        big = max(tg, key=lambda x: wt[x]); delta[big][n] += mv - given; delta[big][0] += mv - given
        for b in range(3): bands[big][b] += (mv - given) * mix[b]
        rows.append({'tract_geoid': t, 'county': c, 'metro': tc[t]['metro'], 'community': cn.get(tc[t]['community_id'], ''), 'sector': 'CNS%02d' % n, 'kind': kind,
                     'jobs_tract': W[t][0], 'jobs_sector': j, 'kept': j - mv, 'moved': mv, 'to': how, 'to_tracts': len(tg),
                     'out_of_county': sum(1 for x in tg if x[:5] != c)})
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    w = csv.DictWriter(open(os.path.join(HERE, 'out', 'payroll_sources.csv'), 'w'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    pickle.dump(dict(delta), open(os.path.join(C, 'typ_payroll_delta.pkl'), 'wb'))
    pickle.dump(dict(bands), open(os.path.join(C, 'typ_payroll_bands.pkl'), 'wb'))
    rem = collections.defaultdict(lambda: [0] * 21)   # the removals alone: where clusters are found, moved-in jobs (homes, schools) are not a cluster
    for r in rows:
        k = int(r['sector'][3:]); rem[r['tract_geoid']][k] -= r['moved']; rem[r['tract_geoid']][0] -= r['moved']
    pickle.dump(dict(rem), open(os.path.join(C, 'typ_payroll_removed.pkl'), 'wb'))
    assert sum(d[0] for d in delta.values()) == 0 and all(sum(d[1:]) == d[0] for d in delta.values())
    by = collections.Counter(); jb = collections.Counter()
    for r in rows: by[r['kind']] += 1; jb[r['kind']] += r['moved']
    print(f"{len(rows)} payroll addresses, {sum(jb.values()):,} jobs moved:", {k: f"{by[k]} / {jb[k]:,}" for k in by})
    for k in KINDS.values():
        xs = [r for r in rows if r['kind'] == k][:12]
        print(k, '|', '; '.join(f"{r['community']} ({r['county']}, {r['moved']:,})" for r in xs))

if __name__ == '__main__':
    main()
