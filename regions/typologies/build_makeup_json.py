"""Make-up of every metro, sub-metro and district (owner's request, 2026-12-21: a Lists view in the Metro Viewer that
compares many areas at once with the profile's stacked bars): out/makeup.json, published as data/places/makeup.json.

For each area, the shares of its community areas by
  hood    neighbourhood type (out/types.json), weighted by 2025 residents
  settle  settlement type (regions/atlas/communities/all.json, the nine classes), weighted by 2025 residents
  jh      jobs-housing role (out/types.json), weighted by 2025 residents
  mom     local job momentum 2019-24 grade (out/types.json), weighted by 2024 jobs
the same sums the Metro Viewer's profile makes from a metro's community file (metro-view.js makeupOf), so a metro's row
here and its profile bars agree. Community areas go to their parents by regions/metros/crosswalk_community_metro.csv.

  levels.<metros|subregions|districts>.<id> = [community areas, residents, jobs, [hood shares], [settle], [jh], [mom]]
shares in label order, rounded to 4 places (0 where none).
usage: python3 build_makeup_json.py
"""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'out', 'makeup.json')


def main():
    T = json.load(open(os.path.join(HERE, 'out', 'types.json')))
    A = json.load(open(os.path.join(R, 'atlas', 'communities', 'all.json')))
    I = json.load(open(os.path.join(R, 'atlas', 'indicators.json')))
    pi = A['fields'].index('pop2025')
    pop = {c: (A['v'][i][pi] or 0) for i, c in enumerate(A['ids'])}
    settle = {c: A['s'][i] for i, c in enumerate(A['ids'])}
    hood, jh, mom = (T[k]['levels']['communities'] for k in ('hood', 'jh', 'mom'))
    labels = {'hood': T['hood']['labels'], 'settle': I['settlement']['labels'], 'jh': T['jh']['roles'], 'mom': T['mom']['grades']}
    cat = {'hood': lambda c: hood.get(c), 'settle': lambda c: settle.get(c),
           'jh': lambda c: (jh.get(c) or [None])[0], 'mom': lambda c: (mom.get(c) or [None])[0]}
    jobs = lambda c: (mom.get(c) or [0] * 7)[6] or 0
    keys = ['hood', 'settle', 'jh', 'mom']
    acc = {}

    def add(lvl, i, c):
        if not i:
            return
        a = acc.setdefault(lvl, {}).setdefault(i, {'n': 0, 'p': 0, 'j': 0, **{k: [0.0] * len(labels[k]) for k in keys}, **{k + '_t': 0.0 for k in keys}})
        a['n'] += 1; a['p'] += pop.get(c, 0); a['j'] += jobs(c)
        for k in keys:
            v = cat[k](c)
            if v is None:
                continue
            w = jobs(c) if k == 'mom' else pop.get(c, 0)
            a[k][v] += w; a[k + '_t'] += w
    n = 0
    for r in csv.DictReader(open(os.path.join(R, 'metros', 'crosswalk_community_metro.csv'))):
        c = r['community_id']
        if c not in pop:
            continue
        n += 1
        add('metros', r['cbsa'], c); add('subregions', r['subregion_id'], c); add('districts', r['district_id'], c)
    levels = {lvl: {i: [a['n'], round(a['p']), round(a['j'])] + [[round(x / a[k + '_t'], 4) if a[k + '_t'] else 0 for x in a[k]] for k in keys]
                    for i, a in sorted(d.items())} for lvl, d in acc.items()}
    doc = {'fields': keys, 'labels': labels, 'by': {'hood': 'residents', 'settle': 'residents', 'jh': 'residents', 'mom': 'jobs'}, 'levels': levels,
           'note': 'Shares of each area’s community areas by type, weighted by 2025 residents (2024 jobs for job momentum); regions/typologies/build_makeup_json.py.'}
    json.dump(doc, open(OUT, 'w'), separators=(',', ':'))
    print('makeup.json', round(os.path.getsize(OUT) / 1e3), 'kB;', n, 'community areas;', {k: len(v) for k, v in levels.items()})


if __name__ == '__main__':
    main()
