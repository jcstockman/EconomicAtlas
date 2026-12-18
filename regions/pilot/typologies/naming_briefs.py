"""Briefs for the naming and review pass (2026-12-18): per metro, the local centres and employment districts with their
automatic names, types, jobs, sector mix, centre point, and the places and community areas they cover; the 490 dense
centres' types; and the satellite towns. Writes out/naming/brief_<k>.txt for five groups of metros (balanced by items)."""
import collections, csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..'); O = os.path.join(HERE, 'out', 'naming'); os.makedirs(O, exist_ok=True)
rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, 'out', f))))
tc = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv')))}
cn = {r['community_id']: r['name'] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'community_areas_summary.csv')))}
title = {r['cbsa']: r['cbsa_title'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv')))}
def cover(rows, key):
    m = collections.defaultdict(lambda: (collections.Counter(), collections.Counter()))
    for r in rows:
        t = r['tract_geoid']; j = int(r['jobs'])
        if t in tc:
            m[r[key]][0][cn.get(tc[t]['community_id'], '')] += j
            if tc[t]['place']: m[r[key]][1][tc[t]['place']] += j
    return m
cc = cover(rd('centres_added_tracts.csv'), 'centre_id'); ec = cover(rd('employment_district_tracts.csv'), 'district_id')
types = {r['centre_id']: r for r in rd('centre_types.csv')}
added = {r['centre_id']: r for r in rd('centres_added.csv')}
cent = {r['centre_id']: r for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centres.csv')))}
emp = rd('employment_districts.csv')
sh = lambda x: ', '.join(f"{k} {float(x['sh_' + k]):.0%}" for k in ('office', 'corporate', 'government', 'medical', 'university', 'visitor', 'retail', 'industrial') if float(x['sh_' + k]) >= .08)
per = collections.defaultdict(list)
for cid, a in added.items():
    t = types[cid]; c = cc[cid]
    per[a['cbsa']].append(f"L {cid} | auto name: {a['name']} | {int(a['jobs']):,} jobs, {a['km2']} km2 | type: {t['function']}, {t['position']} ({t['km_cbd']} km from CBD) | jobs: {sh(t)}{' | flag: ' + t['flags'] if t['flags'] else ''} | at {a['lat']},{a['lon']} | community areas: {'; '.join(k for k, _ in c[0].most_common(4))} | places: {'; '.join(k for k, _ in c[1].most_common(4))}")
for e in emp:
    c = ec[e['district_id']]
    per[e['cbsa']].append(f"E {e['district_id']} | auto name: {e['name']} | {int(e['jobs']):,} jobs, {e['km2']} km2 | type: {e['type']}{' (' + e['port'] + ')' if e['port'] else ''} | mfg {float(e['mfg']):.0%}, wholesale {float(e['whsl']):.0%}, transport {float(e['transp']):.0%}, construction {float(e['constr']):.0%}, airport land {float(e['airport_land']):.0%} | community areas: {'; '.join(k for k, _ in c[0].most_common(4))} | places: {'; '.join(k for k, _ in c[1].most_common(4))}")
for cid, c in cent.items():
    t = types[cid]
    per[c['cbsa']].append(f"C {cid} | name: {c['name']} (curated, keep unless wrong) | {int(c['jobs']):,} jobs | type: {t['function']}, {t['position']} | jobs: {sh(t)}{' | flag: ' + t['flags'] if t['flags'] else ''}")
sat = collections.defaultdict(list)
for x in csv.DictReader(open(os.path.join(HERE, 'out', 'settlement_v2_changes.csv'))):
    if x['new'] == 'satellite_town': sat[x['metro']].append(x['name'])
ms = sorted(per, key=lambda m: -len(per[m])); groups = [[] for _ in range(5)]; size = [0] * 5
for m in ms:
    i = size.index(min(size)); groups[i].append(m); size[i] += len(per[m])
for i, g in enumerate(groups):
    with open(os.path.join(O, f'brief_{i + 1}.txt'), 'w') as fh:
        for m in sorted(g, key=lambda m: title.get(m, m)):
            fh.write(f"\n=== {m} {title.get(m, '')} ===\n" + '\n'.join(sorted(per[m])) + '\n')
            if sat[m]: fh.write('Satellite towns (draft settlement type): ' + '; '.join(sorted(set(sat[m]))) + '\n')
print('groups', size, [len(g) for g in groups])
