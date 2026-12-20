"""Job change 2019-24 for the business centres and employment districts (task-based review 2026-12-19, M5: "centres and
districts have no growth, list or export"). LODES 8 workplace jobs (WAC, all jobs, C000) summed over each item's
tracts in 2019 and in the state's latest year (2024; Michigan 2021). These are jobs as employers report them, payroll
addresses included, so the change is like-for-like across the two years even where the item's shown jobs (payroll
moved, typologies release A) differ. Writes out/centre_change.csv: id, j19, j_end, end_year.
usage: python3 centre_change.py --cache DIR
"""
import argparse, collections, csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..'); O = os.path.join(HERE, 'out')
sys.path.insert(0, os.path.join(R, 'pieces')); sys.path.insert(0, os.path.join(R, 'metros')); sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import build_metros as bm  # noqa: E402
from local_momentum import load  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args(); bx.CACHE = a.cache
    items = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centre_tracts.csv'))): items[r['centre_id']].append(r['tract_geoid'])
    for r in csv.DictReader(open(os.path.join(O, 'centres_added_tracts.csv'))): items[r['centre_id']].append(r['tract_geoid'])
    for r in csv.DictReader(open(os.path.join(O, 'employment_district_tracts.csv'))): items[r['district_id']].append(r['tract_geoid'])
    tracts = {t for ts in items.values() for t in ts}
    j0, j1, ey = {}, {}, {}
    for st in sorted({t[:2] for t in tracts}):
        ab = bm.ABBR[st]
        _, T0 = load(ab, (2019,)); y1, T1 = load(ab, (2024, 2023, 2022, 2021))
        for t in tracts:
            if t[:2] == st:
                j0[t] = T0.get(t, [0])[0]; j1[t] = T1.get(t, [0])[0]; ey[t] = y1
    rows = []
    for i, ts in sorted(items.items()):
        rows.append({'id': i, 'j19': sum(j0.get(t, 0) for t in ts), 'j_end': sum(j1.get(t, 0) for t in ts), 'end_year': min(ey.get(t) or 2024 for t in ts)})
    with open(os.path.join(O, 'centre_change.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, ['id', 'j19', 'j_end', 'end_year'], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    up = sum(1 for r in rows if r['j_end'] > r['j19']); t0 = sum(r['j19'] for r in rows); t1 = sum(r['j_end'] for r in rows)
    print(f"centre_change.csv: {len(rows)} items; {up} grew; jobs {t0:,} -> {t1:,} ({100 * (t1 / t0 - 1):+.1f}%)")


if __name__ == '__main__':
    main()
