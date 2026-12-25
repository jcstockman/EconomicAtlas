"""Local momentum (owner's note, 2026-12-18: "is it feasible to do momentum at smaller units?"), from LODES 8
workplace jobs (WAC, all jobs) in 2019 and 2024, both on 2020 census blocks, by community area and sub-district in the
covered metros. QCEW, which the pillar momentum uses, is published only by county, so the atlas's pieces and
sub-districts share their county's change; LODES gives each area its own. Where a state has no 2024 file the latest year
is used (Michigan 2021).
  G = the area's job change 2019-24 less the covered metros' change (percentage points); sector groups approximate the
  pillars from LODES's 20 sectors (below).
  Broad-based growth  G +3 or more, no group holding half the net gain;  Led by <group>  one group holding half or more
  In step  G within 3 points;  Lagging  below, jobs still up;  Shrinking (<group>)  jobs down, the group with half the
  loss named, else Shrinking (broad)
  Not typed: under 1,000 jobs in 2019. Flag "reporting move?" where one tract holds 60%+ of the net change and 3,000+
  jobs of it, at least half its own 2019 jobs (an employer changing the address it reports jobs at, not jobs moving).
Grades (review round 5): typ_common.grade, against the covered metros' 2019-24 change; Michigan's 2019-21 change is carried
to 2024 by the covered metros' 2021-24 change before grading (2026-12-19 review); and a driver (typ_common.driver).
Writes out/local_momentum_communities.csv and out/local_momentum_subdistricts.csv, and (owner's request, 2026-12-25:
"carry local job momentum to higher atlas levels") out/local_momentum_{districts,subregions,metros,units}.csv: the same
sums over each district, sub-metro, metro and atlas unit (units from regions/units/crosswalk_tract_unit.csv, every county
and county piece outside Puerto Rico, in covered metros or not), graded against the same covered-metro change. An area whose
tracts end in different years (a metro crossing into Michigan) sums each tract's end-year jobs carried to 2024 by the covered
metros' change since then, and shows 2019-24.
usage: python3 local_momentum.py --cache DIR
"""
import argparse, collections, csv, gzip, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(R, 'pieces')); sys.path.insert(0, os.path.join(R, 'metros'))
import build_crosswalk as bx  # noqa: E402
import build_metros as bm  # noqa: E402
sys.path.insert(0, HERE)
GROUPS = {'Manufacturing': [5], 'Energy & resources': [1, 2, 3], 'Professional services': [12], 'Information': [9], 'Finance & real estate': [10, 11],
          'Health care': [16], 'Education': [15], 'Visitor': [17, 18], 'Logistics & wholesale': [6, 8], 'Government': [20], 'Retail': [7],
          'Construction': [4], 'Business services': [13, 14], 'Other services': [19]}
URL = 'https://lehd.ces.census.gov/data/lodes/LODES8/{st}/wac/{st}_wac_S000_JT00_{yr}.csv.gz'
def load(st, years):
    for yr in years:
        try: p = bx.fetch(URL.format(st=st, yr=yr))
        except Exception: continue
        T = collections.defaultdict(lambda: [0] * 21)
        with gzip.open(p, 'rt') as f:
            rd = csv.reader(f); h = next(rd); ix = [h.index('C000')] + [h.index('CNS%02d' % n) for n in range(1, 21)]
            for row in rd:
                v = T[row[0][:11]]
                for k, i in enumerate(ix): v[k] += int(row[i])
        return yr, T
    return None, {}
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args(); bx.CACHE = a.cache
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv'))) if not r['tract_geoid'].startswith('72')}
    sd = {r['subdistrict_id']: r for r in csv.DictReader(open(os.path.join(R, 'metros', 'crosswalk_subdistrict_metro.csv')))}
    tu = {r['tract_geoid']: r['unit_id'] for r in csv.DictReader(open(os.path.join(R, 'units', 'crosswalk_tract_unit.csv'))) if not r['tract_geoid'].startswith('72')}
    DR = list(csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv'))))
    dn = {r['district_id']: r['name'] for r in DR}; mn = {r['cbsa']: r['cbsa_title'] for r in DR}
    sn = {r['subregion_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'subregions.csv')))}
    un = {r['unit_id']: r['unit_name'] for r in csv.DictReader(open(os.path.join(R, 'units', 'atlas_units.csv')))}
    HI = ('d', 's', 'm', 'u')
    cn = {r['community_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
    new = lambda: [[0] * 21, [0] * 21, collections.Counter(), set(), [0] * 21]   # 2019 jobs, end-year jobs, tract changes, end years, end-year jobs carried to 2024
    A = {lv: collections.defaultdict(new) for lv in ('c', 'sd') + HI}
    TR = []   # for the higher levels: (tract, state, 2019 row, end-year row)
    years = {}; global T19; T19 = {}; AST = {}
    for st in sorted({t[:2] for t in set(tc) | set(tu)}):
        ab = bm.ABBR[st]
        y0, T0 = load(ab, (2019,)); y1, T1 = load(ab, (2024, 2023, 2022, 2021))
        years[ab] = (y0, y1)
        for t in set(T0) | set(T1):
            if t not in tc and t not in tu: continue
            v0, v1 = T0.get(t, [0] * 21), T1.get(t, [0] * 21)
            T19[t] = v0[0]
            if t in tu: TR.append((t, ab, v0, v1))
            if t not in tc: continue
            keys = [('c', tc[t]['community_id'])] + ([('sd', tc[t]['parent_id'])] if tc[t]['parent_id'] in sd else [])
            for lv, k in keys:
                x = A[lv][k]
                for i in range(21): x[0][i] += v0[i]; x[1][i] += v1[i]
                x[2][t] += v1[0] - v0[0]
            T19[t] = v0[0]
            AST[tc[t]['community_id']] = ab; AST[tc[t]['parent_id']] = ab
    tot0 = sum(x[0][0] for x in A['c'].values()); tot1 = sum(x[1][0] for x in A['c'].values()); NG = tot1 / tot0 - 1
    # (2026-12-19 review) a state whose latest file is older (Michigan: 2021) is graded against the covered metros' change
    # over the same years, not their 2019-24 change
    NGY = {2024: NG}
    for y in sorted({y1 for _, y1 in years.values() if y1 and y1 != 2024}):
        a0 = a1 = 0
        for st in sorted({t[:2] for t in tc}):
            ab2 = bm.ABBR[st]; yy, Ty = load(ab2, (y,))
            if not yy: continue
            _, T0 = load(ab2, (2019,))
            for t in tc:
                if t[:2] == st: a0 += T0.get(t, [0])[0]; a1 += Ty.get(t, [0])[0]
        NGY[y] = a1 / a0 - 1 if a0 else NG
    print('reference change by end year:', {y: round(100 * v, 1) for y, v in NGY.items()})
    # higher levels: each tract into its atlas unit, and through its community area's sub-district into its district, sub-metro and metro
    for t, ab, v0, v1 in TR:
        y1 = years[ab][1] or 2024; f = (1 + NG) / (1 + NGY.get(y1, NG))
        keys = [('u', tu[t])]
        if t in tc and tc[t]['parent_id'] in sd:
            r = sd[tc[t]['parent_id']]
            keys += [('d', r['district_id']), ('m', r['cbsa'])] + ([('s', r['subregion_id'])] if r['subregion_id'] else [])
        for lv, k in keys:
            x = A[lv][k]
            for i in range(21): x[0][i] += v0[i]; x[1][i] += v1[i]; x[4][i] += v1[i] * f
            x[2][t] += v1[0] - v0[0]; x[3].add(y1)
    def typ(v0, v1, tch, ref):
        j0, j1 = v0[0], v1[0]
        if j0 < 1000: return None
        # a state whose latest file is older (Michigan: 2021, the pandemic low) is carried to 2024 by the covered metros'
        # change since then, so its grade is comparable; the change shown stays its own
        gr = j1 / j0 * (1 + NG) / (1 + ref) - 1
        G = (gr - NG) * 100; net = j1 - j0
        ch = {g: sum(v1[n] - v0[n] for n in ns) for g, ns in GROUPS.items()}
        top = max(ch, key=ch.get); low = min(ch, key=ch.get)
        if G >= 3: t = f'Led by {top}' if net > 0 and ch[top] >= net / 2 else 'Broad-based growth'
        elif G > -3: t = 'In step'
        elif net > 0: t = 'Lagging'
        else: t = f'Shrinking ({low})' if -ch[low] >= -net / 2 else 'Shrinking (broad)'
        bt, bv = max(tch.items(), key=lambda kv: abs(kv[1])) if tch else ('', 0)
        flag = 'reporting move?' if net and abs(bv) >= 3000 and abs(bv) >= .6 * abs(net) and abs(bv) >= .5 * max(T19.get(bt, 0), 1) else ''
        import typ_common as tcm
        return {'grade': tcm.grade(gr * 100, NG * 100), 'driver': tcm.driver(ch, net), 'jobs19': j0, 'jobs24': j1, 'change': round((j1 / j0 - 1) * 100, 1), 'vs_covered': round(G, 1), 'type': t, 'top_gain': top, 'top_loss': low, 'flag': flag,
                **{'c_' + g.split(' ')[0].lower(): ch[g] for g in GROUPS}}
    NM = {'c': cn, 'sd': {k: r['name'] for k, r in sd.items()}, 'd': dn, 's': sn, 'm': mn, 'u': un}
    for lv, fn in (('c', 'local_momentum_communities.csv'), ('sd', 'local_momentum_subdistricts.csv'), ('d', 'local_momentum_districts.csv'),
                   ('s', 'local_momentum_subregions.csv'), ('m', 'local_momentum_metros.csv'), ('u', 'local_momentum_units.csv')):
        rows = []
        for k, x in sorted(A[lv].items()):
            v0, v1, tch = x[0], x[1], x[2]
            if lv in HI:
                if len(x[3]) > 1: v1 = [round(v) for v in x[4]]; y1 = 2024   # tracts ending in different years: carried to 2024
                else: y1 = next(iter(x[3]), 2024)
            else: y1 = years.get(AST.get(k), (None, 2024))[1] or 2024
            t = typ(v0, v1, tch, NGY.get(y1, NG))
            if t: t['end_year'] = y1
            nm = NM[lv].get(k, '')
            rows.append({'id': k, 'name': nm, **(t or {'jobs19': v0[0], 'jobs24': v1[0], 'type': 'Too few jobs', 'grade': 'Too few jobs'})})
        w = csv.DictWriter(open(os.path.join(HERE, 'out', fn), 'w'), fieldnames=list(max(rows, key=len)), restval='')
        w.writeheader(); w.writerows(rows)
        c = collections.Counter(r['grade'] for r in rows)
        print(lv, len(rows), 'flags', sum(1 for r in rows if r.get('flag')), dict(c.most_common(10)))
    print(f'covered metros 2019-24 {NG*100:+.1f}%; years {dict(collections.Counter(years.values()))}')
if __name__ == '__main__':
    main()
