"""Jobs-housing role of community areas, sub-districts and districts (owner's choice, 2026-12-18), from LODES 8 OD 2024
(main and aux, all jobs; the latest year where a state has none for 2024): for each area, its jobs (by workplace), its
resident workers (by home), and those who live and work in it.
Classes by jobs per resident worker: Employment centre 2.0+, Job-rich 1.25-2.0, Balanced 0.8-1.25, Residential 0.5-0.8,
Bedroom under 0.5. Self-containment: the share of resident workers who work in the area.
Self-containment grade by level (high, moderate, low, very low): districts 40/32/24%, sub-districts 22/15/10%,
community areas 8/4/3% (the share falls as areas get smaller). Jobs include those moved off payroll addresses.
Writes out/jobs_housing_communities.csv, out/jobs_housing_subdistricts.csv and out/jobs_housing_districts.csv.
usage: python3 jobs_housing.py --cache DIR
"""
import argparse, collections, csv, gzip, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(R, 'pieces')); sys.path.insert(0, os.path.join(R, 'metros'))
import build_metros as bm  # noqa: E402
SELF = {'d': (.40, .32, .24), 'sd': (.22, .15, .10), 'c': (.08, .04, .03)}   # high / moderate / low cut-offs by level (review round 6)
def self_grade(lv, x):
    if x == '': return ''
    h, m, l = SELF[lv]; return 'High' if x >= h else 'Moderate' if x >= m else 'Low' if x >= l else 'Very low'
def cls(x): return 'Employment centre' if x >= 2 else 'Job-rich' if x >= 1.25 else 'Balanced' if x >= .8 else 'Residential' if x >= .5 else 'Bedroom'
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args()
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv'))) if not r['tract_geoid'].startswith('72')}
    sd = {r['subdistrict_id']: r for r in csv.DictReader(open(os.path.join(R, 'metros', 'crosswalk_subdistrict_metro.csv')))}
    dname = {r['district_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv')))}
    t2s = {t: r['parent_id'] for t, r in tc.items() if r['parent_id'] in sd}
    t2c = {t: r['community_id'] for t, r in tc.items()}
    S = {lv: collections.defaultdict(collections.Counter) for lv in ('sd', 'd', 'c')}
    for st in sorted({t[:2] for t in tc}):
        ab = bm.ABBR[st]
        for part in ('main', 'aux'):
            fn = next((f'{a.cache}/{ab}_od_{part}_JT00_{y}.csv.gz' for y in (2024, 2023, 2022, 2021) if os.path.exists(f'{a.cache}/{ab}_od_{part}_JT00_{y}.csv.gz')), None)
            if not fn: print('no OD', ab, part); continue
            with gzip.open(fn, 'rt') as f:
                rd = csv.reader(f); next(rd)
                for row in rd:
                    w, h, n = row[0][:11], row[1][:11], int(row[2])
                    ws, hs = t2s.get(w), t2s.get(h)
                    wc, hc = t2c.get(w), t2c.get(h)
                    if wc: S['c'][wc]['jobs'] += n
                    if hc: S['c'][hc]['res'] += n
                    if wc and wc == hc and part == 'main': S['c'][wc]['inside'] += n
                    # aux rows: work in this state, home in another (counted as resident workers of their home area)
                    for lv, f_ in (('sd', lambda s: s), ('d', lambda s: sd[s]['district_id'])):
                        wk, hk = (f_(ws) if ws else None), (f_(hs) if hs else None)
                        if wk: S[lv][wk]['jobs'] += n
                        if hk: S[lv][hk]['res'] += n
                        if wk and hk and wk == hk and part == 'main': S[lv][wk]['inside'] += n
    # jobs moved off payroll addresses (payroll_adjust.py) change the jobs counts; resident workers and live-and-work stay
    sys.path.insert(0, HERE); import typ_common
    for t, d in typ_common.payroll_delta(a.cache).items():
        if t in t2c: S['c'][t2c[t]]['jobs'] += d[0]
        if t in t2s: S['sd'][t2s[t]]['jobs'] += d[0]; S['d'][sd[t2s[t]]['district_id']]['jobs'] += d[0]
    tcm = {r['community_id']: r['metro'] for r in tc.values()}
    cn = {r['community_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
    for lv, fn in (('sd', 'jobs_housing_subdistricts.csv'), ('d', 'jobs_housing_districts.csv'), ('c', 'jobs_housing_communities.csv')):
        rows = []
        for k, c in sorted(S[lv].items()):
            ratio = c['jobs'] / c['res'] if c['res'] else 0
            nm = sd[k]['name'] if lv == 'sd' else dname.get(k, '') if lv == 'd' else cn.get(k, '')
            cb = sd[k]['cbsa'] if lv == 'sd' else k.split('-')[0] if lv == 'd' else tcm.get(k, '')
            rows.append({'id': k, 'cbsa': cb, 'name': nm, 'jobs': c['jobs'], 'resident_workers': c['res'], 'live_and_work': c['inside'],
                         'jobs_per_worker': round(ratio, 2), 'self_containment': round(c['inside'] / c['res'], 3) if c['res'] else '',
                         'filled_locally': round(c['inside'] / c['jobs'], 3) if c['jobs'] else '', 'role': cls(ratio)})
            rows[-1]['self_grade'] = self_grade(lv, rows[-1]['self_containment'])
        w = csv.DictWriter(open(os.path.join(HERE, 'out', fn), 'w'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        print(lv, len(rows), collections.Counter(r['role'] for r in rows))
if __name__ == '__main__':
    main()
