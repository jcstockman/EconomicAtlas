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
# owner decisions (decisions_round1.json): whole-region merges into a touching neighbour, chains followed; parts of a
# merged region in a named state go to the listed regions instead, by flow distance
import os
DEC = json.load(open('pilot/csa_regions/decisions_round1.json')) if os.path.exists('pilot/csa_regions/decisions_round1.json') else {'merge_regions': {}, 'split_to': {}}
MR = DEC['merge_regions']
def final_of(r):
    seen = set()
    while r in MR and r not in seen: seen.add(r); r = MR[r]
    return r
merged = []
for u in list(reg):
    r0 = reg[u]
    if r0 in DEC.get('split_to', {}):
        sp = DEC['split_to'][r0]
        if any(c[:2] == sp['state'] for c in uc[u]):
            d = {a: v for a, v in R['unit'][u]['top']}
            reg[u] = min(sp['to'], key=lambda t: d.get(t, 99)); merged.append((u, r0, reg[u], 'split')); continue
    r1 = final_of(r0)
    if r1 != r0: reg[u] = r1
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
json.dump({'county_region': cr, 'unit_region': reg, 'moves': moves, 'water_kept': kept, 'merged_into': {k: final_of(k) for k in MR}, 'split': merged}, open('pilot/csa_regions/final.json', 'w'))
print('regions after merges', len(set(reg.values())), '| split units', [(R['unit'][u]['name'], name[t]) for u, _, t, _ in merged])
print('land moves', len(moves)); [print('  ', m['main'], '|', m['from'].split(',')[0], '->', m['to'].split(',')[0], m['how'], len(m['counties'])) for m in moves]
