"""Make-up of every metro, sub-metro and district (owner's request, 2026-12-21: a Lists view in the Metro Viewer that
compares many areas at once with the profile's stacked bars): out/makeup.json, published as data/places/makeup.json.

For each area, the shares of its community areas by
  hood    neighbourhood type (out/types.json), weighted by 2025 residents
  settle  settlement type (regions/atlas/communities/all.json, the nine classes), weighted by 2025 residents
  jh      jobs-housing role (out/types.json), weighted by 2025 residents
  mom     local job momentum 2019-24 grade (out/types.json), weighted by 2024 jobs
  vote7   2024 presidential margin in seven bands (communities/all.json), weighted by 2025 residents
  race    race and ethnicity: the residents' Hispanic, White, Black, Asian and other shares (all.json), a composite
  inc6    median household income in six bands (all.json), weighted by 2025 residents
(vote7, race, inc6 added 2026-12-27 at the owner's request; special land-use areas are left out of these three, as in
the profile; race is a value only and never enters points, scores, indices or groupings)
the same sums the Metro Viewer's profile makes from a metro's community file (metro-view.js makeupOf), so a metro's row
here and its profile bars agree. Community areas go to their parents by regions/metros/crosswalk_community_metro.csv.

  levels.<metros|subregions|districts>.<id> = [community areas, residents, jobs, [hood shares], [settle], [jh], [mom],
                                                [vote7], [race], [inc6]]
shares in label order, rounded to 4 places (0 where none).
usage: python3 build_makeup_json.py
"""
import csv, glob, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'out', 'makeup.json')
# graduated bands, as the Metro Viewer's GK (metro-view.js): a value goes to the first band whose lower edge it reaches
VOTE7 = ([-30, -15, -5, 5, 15, 30], ['R+30 or more', 'R+15 to 30', 'R+5 to 15', 'Within 5', 'D+5 to 15', 'D+15 to 30', 'D+30 or more'])
INC6 = ([50e3, 75e3, 100e3, 150e3, 200e3], ['Under $50k', '$50–75k', '$75–100k', '$100–150k', '$150–200k', '$200k or more'])
RACE = [('Hispanic', 'share_hispanic'), ('White', 'share_nh_white'), ('Black', 'share_nh_black'), ('Asian', 'share_nh_asian'), ('Other & two or more', None)]


def band(v, edges):
    if v is None:
        return None
    i = 0
    while i < len(edges) and v >= edges[i]:
        i += 1
    return i


def main():
    T = json.load(open(os.path.join(HERE, 'out', 'types.json')))
    A = json.load(open(os.path.join(R, 'atlas', 'communities', 'all.json')))
    I = json.load(open(os.path.join(R, 'atlas', 'indicators.json')))
    pi = A['fields'].index('pop2025')
    pop = {c: (A['v'][i][pi] or 0) for i, c in enumerate(A['ids'])}
    settle = {c: A['s'][i] for i, c in enumerate(A['ids'])}
    F = A['fields']; val = {c: A['v'][i] for i, c in enumerate(A['ids'])}
    special = {c for f in glob.glob(os.path.join(R, 'atlas', 'communities', '[0-9]*.json'))
               for c, a in json.load(open(f))['areas'].items() if a.get('k') == 'special'}
    iv, ii, ir = F.index('pres_margin_2024'), F.index('median_hh_income'), [F.index(f) for _, f in RACE[:4]]

    def race(c):   # five shares summing to 1, or None (any of the four groups missing, or a special area)
        if c in special:
            return None
        q = [val[c][i] for i in ir]
        if any(x is None for x in q):
            return None
        q = [x / 100 for x in q]
        return q + [max(0.0, 1 - sum(q))]
    hood, jh, mom = (T[k]['levels']['communities'] for k in ('hood', 'jh', 'mom'))
    labels = {'hood': T['hood']['labels'], 'settle': I['settlement']['labels'], 'jh': T['jh']['roles'], 'mom': T['mom']['grades'],
              'vote7': VOTE7[1], 'race': [r[0] for r in RACE], 'inc6': INC6[1]}
    cat = {'hood': lambda c: hood.get(c), 'settle': lambda c: settle.get(c),
           'jh': lambda c: (jh.get(c) or [None])[0], 'mom': lambda c: (mom.get(c) or [None])[0],
           'vote7': lambda c: None if c in special else band(val[c][iv], VOTE7[0]),
           'inc6': lambda c: None if c in special else band(val[c][ii], INC6[0])}
    jobs = lambda c: (mom.get(c) or [0] * 7)[6] or 0
    keys = ['hood', 'settle', 'jh', 'mom', 'vote7', 'race', 'inc6']
    acc = {}

    def add(lvl, i, c):
        if not i:
            return
        a = acc.setdefault(lvl, {}).setdefault(i, {'n': 0, 'p': 0, 'j': 0, **{k: [0.0] * len(labels[k]) for k in keys}, **{k + '_t': 0.0 for k in keys}})
        a['n'] += 1; a['p'] += pop.get(c, 0); a['j'] += jobs(c)
        for k in keys:
            if k == 'race':   # a composite: each community area's residents split by its five shares
                q = race(c)
                if q is not None:
                    w = pop.get(c, 0)
                    for j, x in enumerate(q):
                        a[k][j] += w * x
                    a[k + '_t'] += w
                continue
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
    doc = {'fields': keys, 'labels': labels, 'by': {k: 'jobs' if k == 'mom' else 'residents' for k in keys}, 'levels': levels,
           'note': 'Shares of each area’s community areas by type, weighted by 2025 residents (2024 jobs for job momentum); the 2024 vote and median household income by each community area’s own value in bands, and race and ethnicity as the residents’ shares, special land-use areas left out of these three; regions/typologies/build_makeup_json.py.'}
    json.dump(doc, open(OUT, 'w'), separators=(',', ':'))
    print('makeup.json', round(os.path.getsize(OUT) / 1e3), 'kB;', n, 'community areas;', {k: len(v) for k, v in levels.items()})


if __name__ == '__main__':
    main()
