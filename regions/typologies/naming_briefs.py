"""Briefs for a naming pass over the local centres (L) and employment districts (E) that carry_names.py left with an
automatic name: per metro, each item's automatic name, type, jobs, sector mix, job-weighted point (2020 Gazetteer tract
internal points) and the community areas and places it covers, plus the names already used in the metro.
Writes naming/<pass>/brief_<k>.txt; the agents follow naming/INSTRUCTIONS.md and write naming/<pass>/names_<k>.csv,
merged by apply_names.py.
usage: python3 naming_briefs.py --cache DIR --pass NAME [--groups K]"""
import argparse, collections, csv, io, os, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..'); O = os.path.join(HERE, 'out')
rd = lambda f: list(csv.DictReader(open(os.path.join(O, f))))
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); ap.add_argument('--pass', dest='p', required=True); ap.add_argument('--groups', type=int, default=1)
    a = ap.parse_args(); D = os.path.join(HERE, 'naming', a.p); os.makedirs(D, exist_ok=True)
    z = zipfile.ZipFile(os.path.join(a.cache, '2020_Gaz_tracts_national.zip')); rows = csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding='latin-1'), delimiter='\t')
    h = [x.strip() for x in next(rows)]; gi, la, lo = h.index('GEOID'), h.index('INTPTLAT'), h.index('INTPTLONG')
    pt = {r[gi]: (float(r[la]), float(r[lo])) for r in rows}
    tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv')))}
    cn = {r['community_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
    title = {r['cbsa']: r['cbsa_title'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv')))}
    NM = {r['id']: r for r in csv.DictReader(open(os.path.join(HERE, 'names.csv')))}
    used = collections.defaultdict(set)
    for r in NM.values():
        if r['note'] != 'automatic name': used[r['cbsa']].add(r['name'])
    for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centres.csv'))): used[r['cbsa']].add(r['name'])
    def cover(fn, k):
        m = collections.defaultdict(lambda: [collections.Counter(), collections.Counter(), [0, 0, 0]])
        for r in rd(fn):
            t = r['tract_geoid']; j = int(r['jobs']); x = m[r[k]]
            if t in tc:
                x[0][cn.get(tc[t]['community_id'], '')] += j
                if tc[t]['place']: x[1][tc[t]['place']] += j
            if t in pt: x[2][0] += pt[t][0] * j; x[2][1] += pt[t][1] * j; x[2][2] += j
        return m
    ec, lc = cover('employment_district_tracts.csv', 'district_id'), cover('centres_added_tracts.csv', 'centre_id')
    at = lambda x: f" | at {x[2][0] / x[2][2]:.4f},{x[2][1] / x[2][2]:.4f}" if x[2][2] else ''
    per = collections.defaultdict(list)
    for e in rd('employment_districts.csv'):
        i = e['district_id']
        if NM.get(i, {}).get('note') != 'automatic name': continue
        c = ec[i]; f = lambda k: f"{float(e[k]):.0%}"
        per[e['cbsa']].append(f"E {i} | auto name: {e['name']} | {int(e['jobs']):,} jobs, {e['km2']} km2 | family: {e['family']} | type: {e['type']} | "
                              f"mfg {f('mfg')}, wholesale {f('whsl')}, transport {f('transp')}, construction {f('constr')}, utilities {f('util')}, management {f('mgmt')}, office {f('office')}, "
                              f"health {f('health')}, education+public admin {f('inst')}, retail+arts+food {f('retail_visitor')}, airport land {f('airport_land')}{at(c)} | "
                              f"community areas: {'; '.join(k for k, _ in c[0].most_common(4))} | places: {'; '.join(k for k, _ in c[1].most_common(4))}")
    ty = {r['centre_id']: r for r in rd('centre_types.csv')}
    for x in rd('centres_added.csv'):
        i = x['centre_id']
        if NM.get(i, {}).get('note') != 'automatic name': continue
        t = ty[i]; c = lc[i]
        per[x['cbsa']].append(f"L {i} | auto name: {x['name']} | {int(x['jobs']):,} jobs, {x['km2']} km2 | type: {t['function']}, {t['position']}{at(c)} | "
                              f"community areas: {'; '.join(k for k, _ in c[0].most_common(4))} | places: {'; '.join(k for k, _ in c[1].most_common(4))}")
    ms = sorted(per, key=lambda m: -len(per[m])); groups = [[] for _ in range(a.groups)]; size = [0] * a.groups
    for m in ms:
        k = size.index(min(size)); groups[k].append(m); size[k] += len(per[m])
    for k, g in enumerate(groups):
        with open(os.path.join(D, f'brief_{k + 1}.txt'), 'w') as fh:
            for m in sorted(g, key=lambda m: title.get(m, m)):
                fh.write(f"\n=== {m} {title.get(m, '')} ===\nNames already used in this metro: {'; '.join(sorted(used[m]))}\n" + '\n'.join(sorted(per[m])) + '\n')
    print(sum(size), 'items to name in', a.groups, 'group(s):', size)
if __name__ == '__main__':
    main()
