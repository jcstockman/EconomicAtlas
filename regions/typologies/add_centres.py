"""Prototype: more business centres at lower thresholds (owner's note, 2026-12-18: "consider lowering the threshold,
especially in smaller metros or urban/suburban, to add more satellite job centres").

Keeps the 490 centres of regions/metros/job_centres.csv and adds local centres from the tracts in none of them and in no
employment district (out/employment_district_tracts.csv), with thresholds by metro size (residents 2025):
  under 1M: 2,000 jobs per km2 of land, 5,000 jobs;  1-2.5M: 2,500 and 6,000;  2.5M+: 2,500 and 7,500
(the 490 used 4,000 and 10,000 everywhere); land is the 2020 Gazetteer's, inland water excluded; tracts of 200+ jobs, connected on land (50 m+ of shared boundary) in one metro.
A local centre of over 60,000 jobs would be split at its peaks; none is.
Writes out/centres_added.csv (as job_centres.csv: centre_id <CBSA>-L<nn>, kind 'local') and out/centres_added_tracts.csv.
usage: python3 add_centres.py --cache DIR
"""
import argparse, collections, csv, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(R, 'pieces')); sys.path.insert(0, os.path.join(R, 'metros'))
import build_crosswalk as bx  # noqa: E402
import tract_land  # noqa: E402
TIERS = [(1e6, 2000, 5000), (2.5e6, 2500, 6000), (9e9, 2500, 7500)]; MIN_TRACT = 200; RIVER = 0.6
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args(); bx.CACHE = a.cache
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv'))) if not r['tract_geoid'].startswith('72')}
    import typ_common; W = typ_common.adjusted(pickle.load(open(os.path.join(a.cache, 'typ_tract_wac.pkl'), 'rb')), a.cache, removed_only=True)   # payroll addresses moved
    lu = typ_common.gaz_land_km2(a.cache)   # Gazetteer land: inland water excluded (round 3)
    used = {r['tract_geoid'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centre_tracts.csv')))}
    used |= {r['tract_geoid'] for r in csv.DictReader(open(os.path.join(HERE, 'out', 'employment_district_tracts.csv')))}
    mpop = collections.Counter(); [mpop.update({r['cbsa']: int(float(r['pop2025']))}) for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv')))]
    thr = {m: next((d, j) for top, d, j in TIERS if p < top) for m, p in mpop.items()}
    cname = {r['community_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
    land = bx.land_tracts(sorted({bx.cty(t) for t in tc}))
    J = lambda t: W[t][0] if t in W else 0
    hot = {t for t, r in tc.items() if t not in used and lu.get(t, 0) > 0 and r['metro'] in thr and J(t) >= MIN_TRACT and J(t) / max(lu[t], .02) >= thr[r['metro']][0]}
    adj = collections.defaultdict(set)
    for (x, y), (kl, _) in tract_land.pairs().items():
        if x in hot and y in hot and kl >= 0.05 and tc[x]['metro'] == tc[y]['metro']: adj[x].add(y); adj[y].add(x)
    for (x, y), km in tract_land.gaps().items():   # across a river up to RIVER km wide (owner's note on waterways, round 3)
        if x in hot and y in hot and km <= RIVER and tc[x]['metro'] == tc[y]['metro']: adj[x].add(y); adj[y].add(x)
    seen, rows, mem = set(), [], []
    comps = []
    for s in sorted(hot):
        if s in seen: continue
        c = {s}; st = [s]; seen.add(s)
        while st:
            x = st.pop()
            for y in adj[x]:
                if y not in seen: seen.add(y); c.add(y); st.append(y)
        m = tc[s]['metro']; j = sum(J(t) for t in c)
        if j >= thr[m][1]: comps.append((m, -j, sorted(c)))
    for m, nj, c in sorted(comps):
        j = -nj; area = sum(lu[t] for t in c); top = max(c, key=J)
        cj = collections.Counter(); [cj.update({tc[t]['community_id']: J(t)}) for t in c]
        lon = sum(land[t].centroid.x * J(t) for t in c if t in land) / j; lat = sum(land[t].centroid.y * J(t) for t in c if t in land) / j
        rid = f"{m}-L{sum(1 for r in rows if r['cbsa'] == m) + 1:02d}"
        rows.append({'centre_id': rid, 'cbsa': m, 'kind': 'local', 'name': cname.get(cj.most_common(1)[0][0], '') or tc[top]['place'], 'name_source': 'automatic',
                     'jobs': j, 'km2': round(area, 2), 'density': round(j / area), 'tracts': len(c), 'top_tract': top, 'lon': round(lon, 5), 'lat': round(lat, 5), 'flag': ''})
        mem += [{'centre_id': rid, 'tract_geoid': t, 'jobs': J(t)} for t in c]
    for fn, rs in (('centres_added.csv', rows), ('centres_added_tracts.csv', mem)):
        w = csv.DictWriter(open(os.path.join(HERE, 'out', fn), 'w'), fieldnames=list(rs[0])); w.writeheader(); w.writerows(rs)
    by = collections.Counter(); bm = collections.Counter()
    for r in rows:
        k = next(f'{lo}' for lo, (top, _, _) in zip(['under 1M', '1-2.5M', '2.5M+'], TIERS) if mpop[r['cbsa']] < top); by[k] += 1; bm[r['cbsa']] += 1
    print(f"{len(rows)} local centres, {sum(r['jobs'] for r in rows)/1e6:.1f}M jobs, in {len(bm)} metros; by metro size {dict(by)}; largest {max(r['jobs'] for r in rows):,}")
    print('most:', bm.most_common(6))
    print('; '.join(f"{r['name']} ({r['cbsa']}, {r['jobs']//1000}k)" for r in sorted(rows, key=lambda r: -r['jobs'])[:14]))
if __name__ == '__main__':
    main()
