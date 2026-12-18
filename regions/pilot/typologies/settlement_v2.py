"""Prototype settlement type v2 (owner's notes, 2026-12-18: "add satellite town; consider 'dense suburb' or similar for
case B"). Starts from today's tract types (regions/atlas/tract_sources.py, via pilot_tracts.csv) in the covered metros:
  1. compact single-family: an urban tract by residential density (not by jobs) with 75%+ of its occupied homes
     single-unit (ACS B25127); round 4 splits the rest of dense suburb at 4,000 residents per square mile: dense suburb
     4,000-5,500, mid-density suburb 2,500-4,000
  2. satellite town: the metro's built-up area is the tracts typed urban, dense suburb or suburb, connected on land (50 m+
     of shared boundary); the part holding the CBD tract (regions/metros/job_centres.csv) and any part of 250,000+
     residents stay as typed; the tracts of every other part 8+ km (tract internal points) from those main parts (a
     detached town, not a suburb cut off by a river or one rural tract) become satellite town
Writes out/settlement_v2_tracts.csv (tract, metro, old, new) and out/settlement_v2_changes.csv (community areas whose
majority type changes).
usage: python3 settlement_v2.py --cache DIR
"""
import argparse, collections, csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(R, 'pieces')); sys.path.insert(0, os.path.join(R, 'metros')); sys.path.insert(0, os.path.join(R, 'keys'))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402
import tract_land  # noqa: E402
BIG = 250_000; GAP = 8.0
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args(); bx.CACHE = a.cache
    tr = {r['t']: r for r in csv.DictReader(open(os.path.join(a.cache, 'pilot_tracts.csv')))}
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv')))}
    b = bk.acs_table('B25127', set(tr))
    single = {t: sum((d.get('B25127_%03d' % (blk + 1)) or 0) for blk in [2 + 1 + 7 * i for i in range(6)] + [45 + 1 + 7 * i for i in range(6)]) / d['B25127_001']
              for t, d in b.items() if d and d.get('B25127_001')}
    wjobs = {}
    import pickle; W = pickle.load(open(os.path.join(a.cache, 'typ_tract_wac.pkl'), 'rb'))
    lu = {r['tract_geoid']: float(r['land_m2']) / 2.59e6 for r in csv.DictReader(open(os.path.join(R, 'pieces', 'tract_land_use.csv')))}
    new = {t: r['st'] for t, r in tr.items()}
    for t, r in tr.items():   # 1. dense single-family (urban by residents, not by jobs: under 10,000 jobs per sq mi)
        jd = (W[t][0] if t in W else 0) / max(lu.get(t, 0), 1e-3)
        if r['st'] == 'urban' and single.get(t, 0) >= .75 and jd < 10000: new[t] = 'compact_single_family'
    # round 4 (owner: dense suburb overrepresented, consider splits): the 2,500-5,500 band splits at 4,000 residents per
    # square mile (the 3 km neighbourhood density of regions/atlas/tract_sources.py, on 2020 Gazetteer land)
    import pickle
    dp = os.path.join(a.cache, 'typ_area_density.pkl')
    if os.path.exists(dp): dens = pickle.load(open(dp, 'rb'))
    else:
        sys.path.insert(0, os.path.join(R, 'atlas')); import tract_sources as ts; import zipfile, io
        z = zipfile.ZipFile(os.path.join(a.cache, '2020_Gaz_tracts_national.zip')); rr = csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding='latin-1'), delimiter='\t')
        h = [x.strip() for x in next(rr)]; gi, ls, la, lo = h.index('GEOID'), h.index('ALAND_SQMI'), h.index('INTPTLAT'), h.index('INTPTLONG')
        land, pts = {}, {}
        for q in rr: land[q[gi]] = float(q[ls]); pts[q[gi]] = (float(q[lo]), float(q[la]))
        dens = ts.area_density(list(tr), {t: float(r['pop']) for t, r in tr.items()}, land, pts); pickle.dump(dens, open(dp, 'wb'))
    for t, r in tr.items():
        if new[t] == 'dense_suburb' and dens.get(t, 0) < 4000: new[t] = 'mid_density_suburb'
    BU = {t for t, r in tr.items() if r['st'] in ('urban', 'dense_suburb', 'suburb')}   # built-up by today's types
    adj = collections.defaultdict(set)
    for (x, y), (kl, _) in tract_land.pairs().items():
        if x in BU and y in BU and kl >= 0.05 and tr[x]['metro'] == tr[y]['metro']: adj[x].add(y); adj[y].add(x)
    cbd = {r['top_tract'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centres.csv'))) if r['kind'] == 'cbd'}
    seen = set(); parts = 0; sat = collections.Counter(); cand = []; main = collections.defaultdict(list)
    for s in sorted(BU):
        if s in seen: continue
        c = {s}; st = [s]; seen.add(s)
        while st:
            x = st.pop()
            for y in adj[x]:
                if y not in seen: seen.add(y); c.add(y); st.append(y)
        pop = sum(float(tr[t]['pop']) for t in c)
        if c & cbd or pop >= BIG: main[tr[s]['metro']] += [(float(tr[t]['x']), float(tr[t]['y'])) for t in c]; continue
        cand.append(c)
    import math
    def gap(c):   # km from the part's nearest tract to the nearest tract of its metro's main built-up parts
        best = 1e9
        for t in c:
            x, y = float(tr[t]['x']), float(tr[t]['y']); k = math.cos(math.radians(y))
            for u, v in main[tr[t]['metro']]:
                d = math.hypot((x - u) * k * 111.32, (y - v) * 110.57)
                if d < best: best = d
        return best
    for c in cand:
        if gap(c) < GAP: continue
        parts += 1; sat['pop'] += sum(float(tr[t]['pop']) for t in c)
        for t in c: new[t] = 'satellite_town'
    rows = [{'tract': t, 'metro': r['metro'], 'pop': r['pop'], 'old': r['st'], 'new': new[t]} for t, r in tr.items()]
    w = csv.DictWriter(open(os.path.join(HERE, 'out', 'settlement_v2_tracts.csv'), 'w'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    mv = collections.Counter(); mp = collections.Counter()
    for r in rows:
        if r['old'] != r['new']: mv[(r['old'], r['new'])] += 1; mp[(r['old'], r['new'])] += float(r['pop'])
    print(f"{parts} satellite towns, {sat['pop']/1e6:.2f}M residents")
    for k, n in mv.most_common(): print(f"  {k[0]:>13s} -> {k[1]:15s} {n:6,d} tracts {mp[k]/1e6:5.2f}M residents")
    cp = collections.defaultdict(collections.Counter)
    for r in rows:
        c = tc.get(r['tract'])
        if c: cp[c['community_id']][('o', r['old'])] += float(r['pop']); cp[c['community_id']][('n', r['new'])] += float(r['pop'])
    ind = {r['community_id']: r for r in csv.DictReader(open(os.path.join(R, 'atlas', 'indicators_communities.csv')))}
    ch = []
    for c, v in cp.items():
        o = max((k for k in v if k[0] == 'o'), key=lambda k: v[k])[1]; n = max((k for k in v if k[0] == 'n'), key=lambda k: v[k])[1]
        if o != n and c in ind: ch.append({'community_id': c, 'name': ind[c]['name'], 'metro': ind[c]['metro'], 'pop2025': ind[c]['pop2025'], 'old': o, 'new': n})
    w = csv.DictWriter(open(os.path.join(HERE, 'out', 'settlement_v2_changes.csv'), 'w'), fieldnames=list(ch[0])); w.writeheader(); w.writerows(ch)
    cc = collections.Counter((x['old'], x['new']) for x in ch); print('community areas changing majority type:', dict(cc))
    for k in cc:
        xs = sorted([x for x in ch if (x['old'], x['new']) == k], key=lambda x: -float(x['pop2025'] or 0))[:8]
        print(' ', k, '; '.join(f"{x['name']} ({x['metro']})" for x in xs))
if __name__ == '__main__':
    main()
