"""Merge a naming pass (naming/<pass>/names_<k>.csv, and naming/<pass>/hand_fixes.csv if present) into names.csv.
Checks: every item with an automatic name named once, names up to 40 characters, no compass suffix in brackets, unique
within the metro (with the dense centres' names), suggested types valid (shown as "type?" when not). Rows with problems
keep their automatic name and are printed.
usage: python3 apply_names.py --pass NAME"""
import argparse, collections, csv, glob, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..')
TYPES = {'Airport', 'Port', 'Utilities & energy', 'Logistics', 'Manufacturing', 'Mixed industrial', 'Corporate campus', 'Business park',
         'Medical campus', 'Institutional', 'Retail & services', 'Mixed employment'}
COMPASS = re.compile(r'\((north|south|east|west|central|northeast|northwest|southeast|southwest)(, ?(north|south|east|west|northeast|northwest|southeast|southwest))*\)$', re.I)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--pass', dest='p', required=True); D = os.path.join(HERE, 'naming', ap.parse_args().p)
    rows = list(csv.DictReader(open(os.path.join(HERE, 'names.csv'))))
    want = {r['id'] for r in rows if r['note'] == 'automatic name'}
    new, prob = {}, []
    for f in sorted(glob.glob(os.path.join(D, 'names_*.csv'))):
        for r in csv.DictReader(open(f)):
            i = (r.get('id') or '').strip()
            if i not in want: prob.append(f'{i}: not an item awaiting a name'); continue
            if i in new: prob.append(f'{i}: named twice')
            new[i] = r
    fx = {r['id']: r for r in csv.DictReader(open(os.path.join(D, 'hand_fixes.csv')))} if os.path.exists(os.path.join(D, 'hand_fixes.csv')) else {}
    dense = collections.defaultdict(collections.Counter)
    for r in csv.DictReader(open(os.path.join(R, 'metros', 'job_centres.csv'))): dense[r['cbsa']][r['name'].lower()] += 1
    final = lambda r: (fx[r['id']]['name'] if r['id'] in fx else new[r['id']]['name'].strip() if r['id'] in new else r['name']).lower()
    used = collections.defaultdict(collections.Counter)
    for r in rows: used[r['cbsa']][final(r)] += 1
    cnt = collections.Counter()
    for r in rows:
        i = r['id']
        if i in fx:
            r.update(name=fx[i]['name'], type_ok='yes', suggested_type='', note=fx[i]['note'] + ' [hand fix]'); cnt['hand fix'] += 1; continue
        if i not in want: continue
        if i not in new: prob.append(f'{i}: missing'); continue
        x = new[i]; nm = x['name'].strip(); bad = []
        if not nm or len(nm) > 40: bad.append(f'length {len(nm)}')
        if COMPASS.search(nm): bad.append('compass suffix')
        if used[r['cbsa']][nm.lower()] > 1 or dense[r['cbsa']][nm.lower()]: bad.append('duplicate in metro')
        if bad: prob.append(f'{i} {nm!r}: ' + ', '.join(bad)); continue
        tok = x['type_ok'].strip().lower() if r['kind'] == 'E' else 'yes'; st = x['suggested_type'].strip() if tok == 'no' else ''
        if tok == 'no' and st not in TYPES: prob.append(f'{i}: suggested type {st!r} unknown (kept as a note)')
        r.update(name=nm, type_ok=tok or 'yes', suggested_type=st, note=x['note'].strip()); cnt['named'] += 1; cnt['type flagged'] += tok == 'no'
    w = csv.DictWriter(open(os.path.join(HERE, 'names.csv'), 'w'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(dict(cnt), 'of', len(want), 'awaiting; problems', len(prob))
    for p in prob[:60]: print(' ', p)
if __name__ == '__main__':
    main()
