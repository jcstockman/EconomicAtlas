"""Carry curated names (and review type checks) to re-numbered local centres (L) and employment districts (E).

names.csv (next to this script) is the curated record, keyed by the ids of the outputs in out/. When a rebuild
re-numbers items, run this with --prev pointing at a frozen copy of the previous names.csv and memberships
(releases/<v>/: names.csv, centres_added_tracts.csv, employment_district_tracts.csv, employment_districts.csv).
A new item takes an old item's name when they share 50%+ of the new item's jobs and 50%+ of the old one's, and (for
districts) the same family (airport, industrial or workplace); other rows (curated dense-centre type checks, satellite
towns) are kept as they are. Unmatched new items get their automatic name with the note "automatic name": name them
(an agent pass or by hand) before a release; check_typologies.py fails while any remain.
usage: python3 carry_names.py --prev releases/<v>
"""
import argparse, collections, csv, os
HERE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(HERE, 'out')


def mem(f, k):
    m = collections.defaultdict(dict)
    for r in csv.DictReader(open(f)): m[r[k]][r['tract_geoid']] = int(r['jobs'])
    return m


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--prev', required=True); P = os.path.join(HERE, ap.parse_args().prev)
    old = list(csv.DictReader(open(os.path.join(P, 'names.csv'))))
    byid = {r['id']: r for r in old}
    rows = [r for r in old if r['kind'] not in ('L', 'E')]
    ofam = {r['district_id']: r.get('family', '') for r in csv.DictReader(open(os.path.join(P, 'employment_districts.csv')))}
    for kind, fn, k, auto_fn in (('L', 'centres_added_tracts.csv', 'centre_id', 'centres_added.csv'),
                                ('E', 'employment_district_tracts.csv', 'district_id', 'employment_districts.csv')):
        Om, Nm = mem(os.path.join(P, fn), k), mem(os.path.join(O, fn), k)
        t2o = {t: o for o, ts in Om.items() for t in ts}
        auto = {r[k]: r for r in csv.DictReader(open(os.path.join(O, auto_fn)))}
        carried = 0
        for n, ts in sorted(Nm.items()):
            c = collections.Counter(); [c.update({t2o[t]: j}) for t, j in ts.items() if t in t2o]
            o, sh = c.most_common(1)[0] if c else (None, 0)
            if (o and o in byid and sh >= .5 * sum(ts.values()) and sh >= .5 * sum(Om[o].values())
                    and (kind == 'L' or ofam.get(o) == auto[n].get('family'))):
                r = dict(byid[o]); r['id'] = n; r['auto_name'] = auto[n]['name']; carried += 1
            else:
                r = {'id': n, 'cbsa': auto[n]['cbsa'], 'kind': kind, 'auto_name': auto[n]['name'], 'name': auto[n]['name'],
                     'type_ok': '', 'suggested_type': '', 'note': 'automatic name'}
            rows.append(r)
        print(f"{kind}: {len(Nm)} items, {carried} names carried, {len(Nm) - carried} automatic")
    w = csv.DictWriter(open(os.path.join(HERE, 'names.csv'), 'w'), fieldnames=list(old[0])); w.writeheader(); w.writerows(rows)


if __name__ == '__main__':
    main()
