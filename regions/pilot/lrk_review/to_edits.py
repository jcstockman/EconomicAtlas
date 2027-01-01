"""Turn the owner's Little Rock verdict (2027-01-01: keep today's boundaries, all proposed community names; asked and
confirmed, so Little Rock keeps no sub-metros) into fix80.py edits: pilot/out80/edits/a_littlerock.csv. Names only: the
boundary code below runs on today's geography and writes no boundary edits.

usage (from regions/): python3 pilot/lrk_review/to_edits.py
"""
import csv, glob, os, sys, collections
sys.argv = [sys.argv[0], '/tmp']
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build as B
OUT = os.path.join(HERE, '..', 'out80', 'edits', 'a_littlerock.csv')
NEW_S = {}   # names only

def main():
    base = B.BASE; sc = B.json.loads(B.json.dumps(base))   # today's boundaries (owner's verdict)
    rows = []; tag = 'Little Rock review'
    E = lambda op, a, b='', name='', note=tag: rows.append({'flag': 'ORL', 'op': op, 'a': a, 'b': b, 'name': name, 'note': note})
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
            sm_of = lambda x: base['d2s'][base['sd2d'][x]] if x in base['sd2d'] else base['d2s'][base['sd2d'][base['c2sd'][min(c for c in sc['c2sd'] if sc['c2sd'][c] == x)]]]
            home = base['sd2d'][ss[0]] if ss[0] in base['sd2d'] else None
            if home and len({sm_of(x) for x in ss}) > 1:
                for x in ss:
                    if sm_of(x) != base['d2s'][home]: E('move_sd', sid(x), home, note=f'{tag}: into {d} (same sub-metro first)')
            newd[d] = f'NEWD{len(newd) + 1}'
            E('new_d', ';'.join(sid(s) for s in ss), '', sc['dn'][d], f'{tag}: {d}')
        else:
            for s in ss:
                if s.startswith('P-') or base['sd2d'].get(s) != d: E('move_sd', sid(s), d)
    for d, n in sorted(sc['dn'].items()):
        if not d.startswith('P-') and d in used_d and base['dn'].get(d) != n: E('rename', 'district', d, n)
    named = set()
    # a new district is created in the sub-metro of its sub-districts (after the same-sub-metro moves above)
    home_s = {d: base['d2s'][base['sd2d'][sorted(x for x in used_sd if sc['sd2d'][x] == d and x in base['sd2d'])[0]]]
              if any(sc['sd2d'][x] == d and x in base['sd2d'] for x in used_sd) else None for d in used_d if d.startswith('P-')}
    for d in sorted(used_d):
        s = sc['d2s'][d]; tgt = NEW_S.get(s, s)
        if s.startswith('P-') or base['d2s'].get(d, home_s.get(d)) != s:
            nm = sc['sn'][s] if s.startswith('P-') and s not in named else ''
            named.add(s); E('move_d', newd.get(d, d), tgt, nm)
    used_s = set(sc['d2s'][d] for d in used_d)
    for s, n in sorted(sc['sn'].items()):
        if not s.startswith('P-') and s in used_s and base['sn'].get(s) != n: E('rename', 'submetro', s, n)
    for f in sorted(glob.glob(os.path.join(HERE, 'naming', 'names_*.csv'))):
        for r in csv.DictReader(open(f, encoding='utf-8')):
            if r['id'] in B.CM and r['proposed'].strip() and r['proposed'].strip() != B.NAME[r['id']]:
                E('rename', 'community', r['id'], r['proposed'].strip(), 'Little Rock naming pass' + (' (check)' if r['check'].strip().lower() == 'yes' else ''))
    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, ['flag', 'op', 'a', 'b', 'name', 'note']); w.writeheader(); w.writerows(rows)
    print(OUT, len(rows), collections.Counter(r['op'] for r in rows))
    for r in rows:
        if r['op'] != 'rename' or r['a'] != 'community': print(' ', r['op'], r['a'][:60], r['b'], r['name'])

if __name__ == '__main__':
    main()
