"""Briefs for the round-7 naming pass: the employment districts that still carry an automatic name after carry_names.py,
per metro, with their family, type, jobs, sector mix, centre point and the places and community areas they cover; plus
the names already used in the metro (to keep names unique). Writes out/naming/r7/brief_<k>.txt for five groups."""
import collections, csv, os
from shapely.geometry import shape
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..'); O = os.path.join(HERE, 'out', 'naming', 'r7')
rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, 'out', f))))
tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv')))}
cn = {r['community_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
title = {r['cbsa']: r['cbsa_title'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv')))}
NM = {r['id']: r for r in rd('naming/names_all.csv')}
cov = collections.defaultdict(lambda: (collections.Counter(), collections.Counter()))
for r in rd('employment_district_tracts.csv'):
    t = r['tract_geoid']; j = int(r['jobs'])
    if t in tc:
        cov[r['district_id']][0][cn.get(tc[t]['community_id'], '')] += j
        if tc[t]['place']: cov[r['district_id']][1][tc[t]['place']] += j
import json
pts = {}
for m in json.load(open(os.path.join(HERE, 'review', 'geo.json'))).values():
    for f in m.get('e', []):
        c = shape(f["geometry"]).buffer(0).representative_point()
        if not c.is_empty: pts[f['properties']['id']] = f"{c.y:.4f},{c.x:.4f}"
per, used = collections.defaultdict(list), collections.defaultdict(set)
for i, r in NM.items():
    if r['note'] != 'automatic name (round 7)': used[r['cbsa']].add(r['name'])
n = 0
for e in rd('employment_districts.csv'):
    i = e['district_id']
    if NM.get(i, {}).get('note') != 'automatic name (round 7)': continue
    c = cov[i]; f = lambda k: f"{float(e[k]):.0%}"; n += 1
    per[e['cbsa']].append(f"E {i} | auto name: {e['name']} | {int(e['jobs']):,} jobs, {e['km2']} km2 | family: {e['family']} | type: {e['type']}{' (' + e['port'] + ')' if e['port'] else ''} | "
                          f"mfg {f('mfg')}, wholesale {f('whsl')}, transport {f('transp')}, construction {f('constr')}, utilities {f('util')}, office {f('office')}, health {f('health')}, education+public admin {f('inst')}, retail+arts+food {f('retail_visitor')}, airport land {f('airport_land')}"
                          f"{' | at ' + pts[i] if i in pts else ''} | community areas: {'; '.join(k for k, _ in c[0].most_common(4))} | places: {'; '.join(k for k, _ in c[1].most_common(4))}")
ms = sorted(per, key=lambda m: -len(per[m])); groups = [[] for _ in range(5)]; size = [0] * 5
for m in ms:
    k = size.index(min(size)); groups[k].append(m); size[k] += len(per[m])
os.makedirs(O, exist_ok=True)
for k, g in enumerate(groups):
    with open(os.path.join(O, f'brief_{k + 1}.txt'), 'w') as fh:
        for m in sorted(g, key=lambda m: title.get(m, m)):
            fh.write(f"\n=== {m} {title.get(m, '')} ===\nNames already used in this metro: {'; '.join(sorted(used[m]))}\n" + '\n'.join(sorted(per[m])) + '\n')
print(n, 'districts to name; groups', size, [len(g) for g in groups], 'points', len(pts))
