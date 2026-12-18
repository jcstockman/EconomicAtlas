"""Carry curated dense-centre names to centres whose top tract changed (typologies release A: Gazetteer land and the
payroll removals re-shape some centres). Curated names in metros/job_centre_names.csv are keyed by a centre's top tract;
a rebuilt centre with an automatic name takes the curated name and kind of the previous centre it shares 50%+ of jobs
with both ways, as a new row keyed by its own top tract (the old row stays for the record).
usage: python3 carry_centre_names.py --prev releases/review   (job_centres_2_2.csv, job_centre_tracts_2_2.csv there)
then rerun regions/metros/build_job_centres.py."""
import argparse, collections, csv, os
HERE = os.path.dirname(os.path.abspath(__file__)); M = os.path.join(HERE, '..', 'metros')
def mem(f):
    m = collections.defaultdict(dict)
    for r in csv.DictReader(open(f)): m[r['centre_id']][r['tract_geoid']] = int(r['jobs'])
    return m
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--prev', required=True); P = os.path.join(HERE, ap.parse_args().prev)
    old = {r['centre_id']: r for r in csv.DictReader(open(os.path.join(P, 'job_centres_2_2.csv')))}
    Om, Nm = mem(os.path.join(P, 'job_centre_tracts_2_2.csv')), mem(os.path.join(M, 'job_centre_tracts.csv'))
    new = {r['centre_id']: r for r in csv.DictReader(open(os.path.join(M, 'job_centres.csv')))}
    fn = os.path.join(M, 'job_centre_names.csv'); names = list(csv.DictReader(open(fn))); bytop = {r['top_tract']: r for r in names}
    t2o = {t: o for o, ts in Om.items() for t in ts}; add = []
    for n, x in new.items():
        if x['name_source'] == 'curated' or x['top_tract'] in bytop: continue
        c = collections.Counter(); [c.update({t2o[t]: j}) for t, j in Nm[n].items() if t in t2o]
        if not c: continue
        o, sh = c.most_common(1)[0]
        if sh >= .5 * sum(Nm[n].values()) and sh >= .5 * sum(Om[o].values()) and old[o]['top_tract'] in bytop and old[o]['name_source'] == 'curated':
            src = bytop[old[o]['top_tract']]
            add.append({'top_tract': x['top_tract'], 'centre_id_2_2': o, 'name': src['name'], 'kind': src['kind'], 'drop': src['drop'],
                        'note': f"carried from {o} (typologies release A re-shaped it: Gazetteer land, payroll removals)"})
    w = csv.DictWriter(open(fn, 'w'), fieldnames=list(names[0])); w.writeheader(); w.writerows(names + add)
    print(len(add), 'names carried:', '; '.join(f"{a['centre_id_2_2']} {a['name']}" for a in add))
if __name__ == '__main__':
    main()
