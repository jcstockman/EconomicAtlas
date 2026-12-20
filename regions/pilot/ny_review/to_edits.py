"""Turn the owner's New York verdict (2026-12-20: Brooklyn redraw, all proposed community names; Staten Island by the
separation rule in a_separation.csv) into fix36.py edits: pilot/out36/edits/b_newyork.csv.

usage (from regions/): python3 pilot/ny_review/to_edits.py
"""
import csv, glob, os, sys
sys.argv = [sys.argv[0], '/tmp']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'out36', 'edits', 'b_newyork.csv')

def main():
    sc = B.redraw()
    base = B.BASE
    rows = []
    E = lambda op, a, b='', name='', note='': rows.append({'flag': 'NY', 'op': op, 'a': a, 'b': b, 'name': name, 'note': note})
    newsd = {}; c2 = dict(base['c2sd'])
    # 1 sub-districts: new ones (placeholders NEWSDn in creation order), then community moves into kept ones
    for s in sorted(set(sc['c2sd'].values())):
        cs = sorted(c for c in sc['c2sd'] if sc['c2sd'][c] == s)
        if s.startswith('P-'):
            newsd[s] = f'NEWSD{len(newsd) + 1}'
            E('new_sd', ';'.join(cs), base['sd2d'][base['c2sd'][cs[0]]], sc['sdn'][s], 'New York review: ' + s)
            for c in cs: c2[c] = s
    for c, s in sorted(sc['c2sd'].items()):
        if not s.startswith('P-') and c2[c] != s:
            E('move_c', c, s, note='New York review'); c2[c] = s
    for s, n in sorted(sc['sdn'].items()):
        if not s.startswith('P-') and base['sdn'].get(s) != n:
            E('rename', 'subdistrict', s, n, 'New York review')
    sid = lambda s: newsd.get(s, s)
    # 2 districts: new ones from their sub-districts; kept ones take theirs
    newd = {}
    for d in sorted(set(sc['sd2d'].values())):
        ss = sorted(s for s in sc['sd2d'] if sc['sd2d'][s] == d and s in set(sc['c2sd'].values()))
        if d.startswith('P-'):
            newd[d] = f'NEWD{len(newd) + 1}'
            E('new_d', ';'.join(sid(s) for s in ss), '', sc['dn'][d], 'New York review: ' + d)
        else:
            for s in ss:
                if s.startswith('P-') or base['sd2d'].get(s) != d:
                    E('move_sd', sid(s), d, note='New York review')
    for d, n in sorted(sc['dn'].items()):
        if not d.startswith('P-') and base['dn'].get(d) != n and d in set(sc['sd2d'].values()):
            E('rename', 'district', d, n, 'New York review')
    # 3 community names: every proposal (owner: take them all)
    for f in sorted(glob.glob(os.path.join(HERE, 'naming', 'names_*.csv'))):
        for r in csv.DictReader(open(f, encoding='utf-8')):
            if r['id'] in B.CM and r['proposed'].strip() and r['proposed'].strip() != B.NAME[r['id']]:
                E('rename', 'community', r['id'], r['proposed'].strip(), 'New York naming pass' + (' (check)' if r['check'].strip().lower() == 'yes' else ''))
    with open(OUT, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, ['flag', 'op', 'a', 'b', 'name', 'note']); w.writeheader(); w.writerows(rows)
    import collections
    print(OUT, len(rows), collections.Counter(r['op'] for r in rows))

if __name__ == '__main__':
    main()
