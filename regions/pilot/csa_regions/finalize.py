"""Final county map of the CSA-anchored flow regions (owner, 2026-12-27): detached parts linked only by bridge, tunnel or
ferry stay (water.json); a part cut off over land joins the touching region with the strongest flows (lowest flow distance
from that region's anchor to the part's largest unit; failing that, the region it touches most), repeated until none is
left. usage (from regions/): python3 pilot/csa_regions/finalize.py  (after build_regions.js and contiguity.py)"""
import json, collections
I = json.load(open('pilot/csa_regions/inputs.json')); R = json.load(open('pilot/csa_regions/regions.json'))
C = json.load(open('pilot/csa_regions/contiguity.json')); W = json.load(open('pilot/csa_regions/water.json'))
water = {c for v in W['links'].values() for c in v}
adj = {c: set(v) for c, v in C['adj'].items()}
unit_of = lambda c: I['county_cbsa'].get(c) or 'c' + c
uc = collections.defaultdict(list)
for c in C['county_region']: uc[unit_of(c)].append(c)
reg = {u: R['unit'][u]['r'] for u in uc}
pop = {u: R['unit'][u]['pop'] for u in uc}
name = {r['id']: r['name'] for r in R['regions']}
moves = []
for it in range(10):
    cr = {c: reg[unit_of(c)] for c in C['county_region']}
    parts = []
    for r in set(cr.values()):
        cs = [c for c in cr if cr[c] == r]; seen = set(); ps = []
        for s in cs:
            if s in seen: continue
            st = [s]; seen.add(s); p = []
            while st:
                x = st.pop(); p.append(x)
                for y in adj.get(x, ()):
                    if y not in seen and cr.get(y) == r: seen.add(y); st.append(y)
            ps.append(p)
        ps.sort(key=lambda p: -sum(pop[unit_of(c)] for c in p) / len(uc[unit_of(p[0])]))
        parts += [(r, p) for p in ps[1:]]
    land = [(r, p) for r, p in parts if not all(c in water for c in p)]
    if not land: break
    for r, p in land:
        us = sorted({unit_of(c) for c in p}, key=lambda u: -pop[u]); main = R['unit'][us[0]]
        touch = collections.Counter(cr[n] for c in p for n in adj.get(c, ()) if cr.get(n) != r)
        if not touch: continue
        d = {a: v for a, v in main['top']}
        to = min(touch, key=lambda t: (d.get(t, 99), -touch[t]))
        for u in us:
            if all(cr.get(c) == r for c in uc[u]): reg[u] = to
        moves.append({'counties': p, 'from': name[r], 'to': name[to], 'main': main['name'], 'how': 'flow' if to in d else 'touch'})
cr = {c: reg[unit_of(c)] for c in C['county_region']}
kept = [{'link': k, 'counties': [c for c in v if c in cr]} for k, v in W['links'].items()]
json.dump({'county_region': cr, 'unit_region': reg, 'moves': moves, 'water_kept': kept}, open('pilot/csa_regions/final.json', 'w'))
print('land moves', len(moves)); [print('  ', m['main'], '|', m['from'].split(',')[0], '->', m['to'].split(',')[0], m['how'], len(m['counties'])) for m in moves]
