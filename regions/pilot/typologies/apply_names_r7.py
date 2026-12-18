"""Merge and check the round-7 naming pass (out/naming/r7/names_<k>.csv) into out/naming/names_all.csv.
Checks: every briefed E id named once, names up to 40 characters, no compass suffix in brackets, unique within the
metro, suggested types valid for the district's family. Prints the problems; rows with problems keep their old name."""
import collections, csv, glob, os, re, sys
TAG = sys.argv[1] if len(sys.argv) > 1 else 'round 7'; SUB = {'round 7': 'r7', 'round 7b': 'r7b', 'round 7c': 'r7c', 'round 7d': 'r7d'}[TAG]
HERE = os.path.dirname(os.path.abspath(__file__)); N = os.path.join(HERE, 'out', 'naming')
FAM = {'air': ['Airport'], 'ind': ['Port', 'Utilities & energy', 'Logistics', 'Manufacturing', 'Mixed industrial'],
       'work': ['Corporate campus', 'Business park', 'Medical campus', 'Institutional', 'Retail & services', 'Mixed employment']}
fam = {r['district_id']: r['family'] for r in csv.DictReader(open(os.path.join(HERE, 'out', 'employment_districts.csv')))}
rows = list(csv.DictReader(open(os.path.join(N, 'names_all.csv'))))
want = {r['id'] for r in rows if r['note'] == f'automatic name ({TAG})' and r['kind'] in ('E', 'L')}
new, prob = {}, []
for f in sorted(glob.glob(os.path.join(N, SUB, 'names_*.csv'))):
    for r in csv.DictReader(open(f)):
        i = (r.get('id') or '').strip()
        if i not in want: prob.append(f'{i}: not in the briefs'); continue
        if i in new: prob.append(f'{i}: named twice')
        new[i] = r
used = collections.defaultdict(collections.Counter)
for r in rows:
    used[r['cbsa']][(new[r['id']]['name'].strip() if r['id'] in new else r['name']).lower()] += 1
cnt = collections.Counter()
for r in rows:
    i = r['id']
    if i not in want: continue
    if i not in new: prob.append(f'{i}: missing'); continue
    x = new[i]; nm = x['name'].strip(); bad = []
    if not nm or len(nm) > 40: bad.append(f'length {len(nm)}')
    if re.search(r'\((north|south|east|west|central|northeast|northwest|southeast|southwest)(, ?(north|south|east|west|northeast|northwest|southeast|southwest))*\)$', nm, re.I): bad.append('compass suffix')
    if used[r['cbsa']][nm.lower()] > 1: bad.append('duplicate in metro')
    tok = x['type_ok'].strip().lower(); st = x['suggested_type'].strip()
    if r['kind'] == 'L': tok, st = 'yes', ''   # local-centre types are rule-set in classify_centres.py
    if tok == 'no' and st not in FAM[fam[i]]: bad.append(f'type "{st}" not valid for the {fam[i]} family')
    if bad and bad != [f'type "{x["suggested_type"].strip()}" not valid for the {fam.get(i)} family']:
        prob.append(f'{i} {nm!r}: ' + ', '.join(bad)); continue
    if bad: prob.append(f'{i} {nm!r}: ' + ', '.join(bad) + ' (name kept; shown as "type?", a family change needs a rule change)')
    r.update(name=nm, type_ok=tok or 'yes', suggested_type=st if tok == 'no' else '', note=(x['note'].strip() + f' [named in {TAG}]').strip())
    cnt['named'] += 1; cnt['type flagged'] += tok == 'no'
# hand fixes: round 7 made airports their own districts, so names carried from round-4 airport districts moved; plus the six unmatched local centres
fx = {r['id']: r for r in csv.DictReader(open(os.path.join(N, SUB, 'hand_fixes.csv')))} if os.path.exists(os.path.join(N, SUB, 'hand_fixes.csv')) else {}
for r in rows:
    if r['id'] in fx: r.update(name=fx[r['id']]['name'], type_ok='yes', suggested_type='', note=fx[r['id']]['note'] + ' [hand fix, round 7]'); cnt['hand fix'] += 1
dup = collections.Counter((r['cbsa'], r['name'].lower()) for r in rows if r['kind'] in ('L', 'E', 'C'))
prob += [f'duplicate after fixes: {k}' for k, v in dup.items() if v > 1]
w = csv.DictWriter(open(os.path.join(N, 'names_all.csv'), 'w'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(dict(cnt), 'of', len(want), '; problems', len(prob))
for p in prob[:80]: print(' ', p)
