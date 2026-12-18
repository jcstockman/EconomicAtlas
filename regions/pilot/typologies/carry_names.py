"""Carry the naming pass (out/naming/names_round4.csv, keyed by the round-4 ids) to re-numbered local centres and
employment districts (round 7: lower employment-district thresholds renumber both).

A new item takes an old item's reviewed name and type check when they share 50%+ of the new item's jobs and 50%+ of
the old one's; unmatched new items keep their automatic name. Old memberships come from out/naming/round4/.
A later round carries the same way from its own snapshot (round 7b, after payroll addresses were moved: from
names_round7.csv and out/naming/round7/), and an employment district keeps a name only within its family.
Writes out/naming/names_all.csv (read by review_data.py) and prints the counts.
usage: python3 carry_names.py [round4|round7]
"""
import collections, csv, os, sys
SRC = sys.argv[1] if len(sys.argv) > 1 else 'round4'; TAG = {'round4': 'round 7', 'round7': 'round 7b', 'round7b': 'round 7c', 'round7c': 'round 7d'}[SRC]
HERE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(HERE, 'out'); N = os.path.join(O, 'naming')
def mem(f, k):
    m = collections.defaultdict(dict)
    for r in csv.DictReader(open(f)): m[r[k]][r['tract_geoid']] = int(r['jobs'])
    return m
old = list(csv.DictReader(open(os.path.join(N, f'names_{SRC}.csv'))))
byid = {r['id']: r for r in old}
rows = [r for r in old if r['kind'] not in ('L', 'E')]
for kind, fn, k, auto_fn in (('L', 'centres_added_tracts.csv', 'centre_id', 'centres_added.csv'),
                            ('E', 'employment_district_tracts.csv', 'district_id', 'employment_districts.csv')):
    Om, Nm = mem(os.path.join(N, SRC, fn), k), mem(os.path.join(O, fn), k)
    ofam = {r['district_id']: r.get('family', '') for r in csv.DictReader(open(os.path.join(N, SRC, 'employment_districts.csv')))} if kind == 'E' and os.path.exists(os.path.join(N, SRC, 'employment_districts.csv')) else {}
    t2o = {t: o for o, ts in Om.items() for t in ts}
    auto = {r[k]: r for r in csv.DictReader(open(os.path.join(O, auto_fn)))}
    carried = 0
    for n, ts in sorted(Nm.items()):
        c = collections.Counter(); [c.update({t2o[t]: j}) for t, j in ts.items() if t in t2o]
        o, sh = c.most_common(1)[0] if c else (None, 0)
        if o and o in byid and sh >= .5 * sum(ts.values()) and sh >= .5 * sum(Om[o].values()) and (not ofam.get(o) or ofam[o] == auto[n].get('family')):
            r = dict(byid[o]); r['id'] = n; r['auto_name'] = auto[n]['name']; r['note'] = (r['note'] + f' [carried from {o}]').strip() if SRC == 'round4' else r['note']; carried += 1
        else:
            r = {'id': n, 'cbsa': auto[n]['cbsa'], 'kind': kind, 'auto_name': auto[n]['name'], 'name': auto[n]['name'], 'type_ok': '', 'suggested_type': '', 'note': f'automatic name ({TAG})'}
        rows.append(r)
    print(f"{kind}: {len(Nm)} items, {carried} names carried, {len(Nm) - carried} automatic")
w = csv.DictWriter(open(os.path.join(N, 'names_all.csv'), 'w'), fieldnames=list(old[0])); w.writeheader(); w.writerows(rows)
