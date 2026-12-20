"""Turn the owner's Los Angeles verdict (2026-12-20: take the draft with the West LA sub-metro, all proposed community
names) into fix37.py edits: pilot/out37/edits/a_losangeles.csv.

usage (from regions/): python3 pilot/la_review2/to_edits.py
"""
import csv, glob, os, sys, collections
sys.argv = [sys.argv[0], '/tmp']
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build as B
OUT = os.path.join(HERE, '..', 'out37', 'edits', 'a_losangeles.csv')
NEW_S = {'P-S-OC': '31080-S27', 'P-S-TC': '31080-S28'}

def main():
    sc = B.draft('westla'); base = B.BASE
    rows = []; tag = 'Los Angeles review'
    E = lambda op, a, b='', name='', note=tag: rows.append({'flag': 'LA', 'op': op, 'a': a, 'b': b, 'name': name, 'note': note})
    newsd = {}; c2 = dict(base['c2sd'])
    used_sd = set(sc['c2sd'].values())
    for s in sorted(used_sd):
        if s.startswith('P-'):
            cs = sorted(c for c in sc['c2sd'] if sc['c2sd'][c] == s)
            newsd[s] = f'NEWSD{len(newsd) + 1}'
            E('new_sd', ';'.join(cs), base['sd2d'][base['c2sd'][cs[0]]], sc['sdn'][s], f'{tag}: {s}')
            for c in cs: c2[c] = s
    for c, s in sorted(sc['c2sd'].items()):
        if not s.startswith('P-') and c2[c] != s: E('move_c', c, s); c2[c] = s
    for s, n in sorted(sc['sdn'].items()):
        if not s.startswith('P-') and s in used_sd and base['sdn'].get(s) != n: E('rename', 'subdistrict', s, n)
    sid = lambda s: newsd.get(s, s)
    used_d = set(sc['sd2d'][s] for s in used_sd)
    newd = {}
    for d in sorted(used_d):
        ss = sorted(s for s in used_sd if sc['sd2d'][s] == d)
        if d.startswith('P-'):
            newd[d] = f'NEWD{len(newd) + 1}'
            E('new_d', ';'.join(sid(s) for s in ss), '', sc['dn'][d], f'{tag}: {d}')
        else:
            for s in ss:
                if s.startswith('P-') or base['sd2d'].get(s) != d: E('move_sd', sid(s), d)
    for d, n in sorted(sc['dn'].items()):
        if not d.startswith('P-') and d in used_d and base['dn'].get(d) != n: E('rename', 'district', d, n)
    named = set()
    for d in sorted(used_d):
        s = sc['d2s'][d]; tgt = NEW_S.get(s, s)
        if s.startswith('P-') or (not d.startswith('P-') and base['d2s'].get(d) != s):
            nm = sc['sn'][s] if s.startswith('P-') and s not in named else ''
            named.add(s); E('move_d', newd.get(d, d), tgt, nm)
    used_s = set(sc['d2s'][d] for d in used_d)
    for s, n in sorted(sc['sn'].items()):
        if not s.startswith('P-') and s in used_s and base['sn'].get(s) != n: E('rename', 'submetro', s, n)
    for f in sorted(glob.glob(os.path.join(HERE, 'naming', 'names_*.csv'))):
        for r in csv.DictReader(open(f, encoding='utf-8')):
            if r['id'] in B.CM and r['proposed'].strip() and r['proposed'].strip() != B.NAME[r['id']]:
                E('rename', 'community', r['id'], r['proposed'].strip(), 'Los Angeles naming pass' + (' (check)' if r['check'].strip().lower() == 'yes' else ''))
    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, ['flag', 'op', 'a', 'b', 'name', 'note']); w.writeheader(); w.writerows(rows)
    print(OUT, len(rows), collections.Counter(r['op'] for r in rows))
    for r in rows:
        if r['op'] != 'rename' or r['a'] != 'community': print(' ', r['op'], r['a'][:60], r['b'], r['name'])

if __name__ == '__main__':
    main()
