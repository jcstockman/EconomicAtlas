"""Merge and check the naming and review pass (out/naming/names_<k>.csv): every local centre (L) and employment district
(E) named once, names unique within their metro and at most 40 characters, no bracketed compass suffixes. Writes
out/naming/names_all.csv (id, cbsa, kind, auto_name, name, type_ok, suggested_type, note) and prints the problems."""
import csv, glob, os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(HERE, 'out')
auto = {r['centre_id']: ('L', r['cbsa'], r['name']) for r in csv.DictReader(open(os.path.join(O, 'centres_added.csv')))}
auto |= {r['district_id']: ('E', r['cbsa'], r['name']) for r in csv.DictReader(open(os.path.join(O, 'employment_districts.csv')))}
cur = {r['centre_id']: ('C', r['cbsa'], r['name']) for r in csv.DictReader(open(os.path.join(HERE, '..', '..', 'metros', 'job_centres.csv')))}
rows, seen, prob = [], collections.Counter(), []
for f in sorted(glob.glob(os.path.join(O, 'naming', 'names_*.csv'))):
    if f.endswith('names_all.csv'): continue
    for r in csv.DictReader(open(f)):
        i = (r.get('id') or '').strip(); seen[i] += 1
        k = auto.get(i) or cur.get(i) or (('S', i.split(':')[1] if i.count(':') >= 2 else '', i.split(':', 2)[-1]) if i.startswith('S:') else None)
        if not k: prob.append(f'unknown id {i} in {os.path.basename(f)}'); continue
        nm = (r.get('name') or '').strip()
        if k[0] in 'LE':
            if not nm: prob.append(f'{i}: no name')
            if len(nm) > 40: prob.append(f'{i}: name over 40 characters: {nm}')
            cw = r'(?:north|south|east|west|central|northeast|northwest|southeast|southwest)'
            if re.search(r'\(' + cw + r'(?:,\s*' + cw + r')*\)', nm, re.I): prob.append(f'{i}: compass suffix: {nm}')
        rows.append({'id': i, 'cbsa': k[1], 'kind': k[0], 'auto_name': k[2], 'name': nm or k[2], 'type_ok': (r.get('type_ok') or 'yes').strip().lower(),
                     'suggested_type': (r.get('suggested_type') or '').strip(), 'note': (r.get('note') or '').strip()})
prob += [f'{i}: not named' for i in auto if not seen[i]] + [f'{i}: {n} rows' for i, n in seen.items() if n > 1]
dup = collections.Counter((r['cbsa'], r['name'].lower()) for r in rows if r['kind'] in 'LE')
cn = collections.Counter((v[1], v[2].lower()) for v in cur.values())
prob += [f'duplicate name in {m}: {n}' for (m, n), c in dup.items() if c > 1 or cn[(m, n)]]
w = csv.DictWriter(open(os.path.join(O, 'naming', 'names_all.csv'), 'w'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f"{len(rows)} rows; named L {sum(1 for r in rows if r['kind'] == 'L')}/{sum(1 for v in auto.values() if v[0] == 'L')}, E {sum(1 for r in rows if r['kind'] == 'E')}/{sum(1 for v in auto.values() if v[0] == 'E')}; "
      f"types flagged {sum(1 for r in rows if r['type_ok'] == 'no')}; problems {len(prob)}")
for p in prob[:60]: print(' ', p)
