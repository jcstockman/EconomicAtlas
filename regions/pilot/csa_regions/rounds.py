"""Remote-anchor rounds (owner, 2026-12-27): round 1 at 150k+, round 2 at 100k+ (repeated until no new candidates).
A CBSA of the round's size or more, linked under 1% to its anchor or more than 300 km away, anchors a region (its CSA
where it has one). usage (from regions/): python3 pilot/csa_regions/rounds.py"""
import json, math, subprocess
I = json.load(open('pilot/csa_regions/inputs.json')); CF = 'pilot/csa_regions/config.json'
# owner, 2026-12-27 ("Re-anchor both"): a remote anchor smaller than a CSA it took in is replaced by that CSA's main metro
REANCHOR = {'48140': '24580', '46660': '45220'}   # Wausau -> Green Bay; Valdosta -> Tallahassee
def run(): subprocess.run(['node', 'pilot/csa_regions/build_regions.js'], check=True, capture_output=True); return json.load(open('pilot/csa_regions/regions.json'))
def cands(R, minpop):
    out, seen = [], set()
    for code, u in sorted(R['unit'].items(), key=lambda x: -x[1]['pop']):
        if u['how'] == 'anchor' or code.startswith('c') or u['pop'] < minpop: continue
        if not (math.exp(-u['d']) < 0.01 or u['km'] > 300): continue
        code = REANCHOR.get(code, code); key = I['cbsa_csa'].get(code) or code
        if key not in seen and code not in C['extra_cbsa']: seen.add(key); out.append(code)
    return out
C = json.load(open(CF)); C['rounds'] = []; C['extra_cbsa'] = []
for minpop in (150000, 100000, 100000, 100000):
    json.dump(C, open(CF, 'w'), indent=1); R = run(); new = cands(R, minpop)
    if not new: break
    C['extra_cbsa'] += new; C['rounds'].append({'min_pop': minpop, 'added': [I['cbsa_name'][c] for c in new]})
    print(minpop, len(new), [I['cbsa_name'][c].split(',')[0] for c in new])
C['note2'] = 'Remote anchors: round 1 at 150k+, then rounds at 100k+ until none left (owner, 2026-12-27: "Second round at 100k+"); Wausau re-anchored on Green Bay and Valdosta on Tallahassee ("Re-anchor both").'; C['reanchor'] = REANCHOR
json.dump(C, open(CF, 'w'), indent=1); R = run()
# the same rule, generally: a region whose largest member CSA is bigger than its anchor re-anchors on that CSA; repeat
import collections
for it in range(6):
    anc = collections.defaultdict(float)
    for u, x in R['unit'].items():
        if x['how'] == 'anchor': anc[x['r']] += x['pop']
    blk = collections.defaultdict(list)
    for b in R['blocks']: blk[b['to']].append(b)
    swaps = []
    for r, bl in blk.items():
        m = max(bl, key=lambda b: b['pop'])
        if m['pop'] <= anc[r]: continue
        old = [c for c in C['extra_cbsa'] if ('csa' + I['cbsa_csa'][c] if I['cbsa_csa'].get(c) else 'cbsa' + c) == r]
        if not old: continue   # only remote anchors are swapped
        new = max((cb for cb, c in I['cbsa_csa'].items() if c == m['csa']), key=lambda cb: R['unit'].get(cb, {}).get('pop', 0))
        swaps.append((old[0], new))
    if not swaps: break
    for o, n in swaps:
        REANCHOR[o] = n; C['extra_cbsa'] = [n if c == o else c for c in C['extra_cbsa']]
        print('re-anchor', I['cbsa_name'][o], '->', I['cbsa_name'][n])
    C['reanchor'] = REANCHOR; json.dump(C, open(CF, 'w'), indent=1); R = run()
far = sum(u['pop'] for u in R['unit'].values() if u['km'] > 300)
print('regions', len(R['regions']), 'residents >300 km %.2fM' % (far / 1e6))
