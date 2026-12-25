"""Checks for the typology build (docs/specs/typologies-integration.md, stage 1). Fails (exit 1) on:
  - payroll moves that do not sum to zero, or whose sector columns do not add up to their totals
  - a local centre or employment district without a curated name (note "automatic name") or with a name used twice in
    its metro (dense centres included)
  - dense centres: not exactly one CBD per metro across dense and local centres (classify_centres.py positions)
  - a centre or district with no type, or a type outside the class lists
  - a tract in two clusters (dense centre, local centre, employment district)
  - any typology script reading a birthplace, vote or religion field (by the field names it opens); race and ethnicity
    may be used in typologies since 2026-12-19 (owner's rule)
With --types (release B, after make atlas): every community area has a neighbourhood type, a jobs-housing role and a
momentum grade in out/types.json, sub-districts and districts their roles, and indicators.json the nine settlement classes
with a type for every community area.
Warns when the counts move more than 5% from the last frozen release (releases/<v>/).
usage: python3 check_typologies.py --cache DIR [--prev releases/<v>] [--types]"""
import argparse, collections, csv, glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..'); O = os.path.join(HERE, 'out')
sys.path.insert(0, HERE)
import typ_common  # noqa: E402
import layer_features as lf  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); ap.add_argument('--prev'); ap.add_argument('--types', action='store_true'); a = ap.parse_args()
    bad, warn = [], []
    rd = lambda f: list(csv.DictReader(open(os.path.join(O, f))))
    D = typ_common.payroll_delta(a.cache)
    if sum(d[0] for d in D.values()) != 0: bad.append('payroll moves do not sum to zero')
    if any(sum(d[1:]) != d[0] for d in D.values()): bad.append('payroll sector moves do not add up to their totals')
    NM = list(csv.DictReader(open(os.path.join(HERE, 'names.csv'))))
    auto = [r['id'] for r in NM if r['note'] == 'automatic name']
    if auto: bad.append(f'{len(auto)} items without a curated name: ' + ', '.join(auto[:10]))
    dense = list(csv.DictReader(open(os.path.join(R, 'metros', 'job_centres.csv'))))
    ids = {r['centre_id'] for r in rd('centres_added.csv')} | {r['district_id'] for r in rd('employment_districts.csv')}
    names = {r['id']: r for r in NM if r['kind'] in ('L', 'E')}
    missing = ids - set(names)
    if missing: bad.append(f'{len(missing)} items missing from names.csv: ' + ', '.join(sorted(missing)[:10]))
    used = collections.Counter((r['cbsa'], r['name'].lower()) for r in dense)
    used.update((names[i]['cbsa'], names[i]['name'].lower()) for i in ids if i in names)
    dup = [k for k, v in used.items() if v > 1]
    if dup: bad.append(f'{len(dup)} names used twice in a metro: ' + '; '.join(f'{c} {n}' for c, n in dup[:8]))
    ty = rd('centre_types.csv')
    cbd = collections.Counter(r['cbsa'] for r in ty if r['position'] == 'CBD')
    if any(v != 1 for v in cbd.values()) or set(cbd) != {r['cbsa'] for r in dense}:
        bad.append('CBDs: ' + ', '.join(f'{c} {v}' for c, v in cbd.items() if v != 1) + ' ' + ', '.join(sorted({r['cbsa'] for r in dense} - set(cbd))))
    for r in ty:
        if r['function'] not in lf.FUNCS or r['position'] not in lf.POS: bad.append(f"centre {r['centre_id']}: type {r['function']}, {r['position']}")
    for r in rd('employment_districts.csv'):
        if r['type'] not in lf.ETYPES.get(r['family'], []) and not (r['family'] == 'ind' and r['type'] in lf.ETYPES['work']) and not (r['type'] == 'Airport'):
            bad.append(f"district {r['district_id']}: type {r['type']} in family {r['family']}")
    seen = collections.Counter()
    for f, k in ((os.path.join(R, 'metros', 'job_centre_tracts.csv'), 'centre_id'), (os.path.join(O, 'centres_added_tracts.csv'), 'centre_id'),
                 (os.path.join(O, 'employment_district_tracts.csv'), 'district_id')):
        seen.update(r['tract_geoid'] for r in csv.DictReader(open(f)))
    two = [t for t, v in seen.items() if v > 1]
    if two: bad.append(f'{len(two)} tracts in two clusters: ' + ', '.join(two[:8]))
    # field names of the ACS birthplace tables and shares, and the politics and religion files (votes, adherents); code lines
    # only (docstrings, comments and notes describe the rule). Race and ethnicity may be used in typologies (2026-12-19).
    banned = re.compile(r"\b(B05002|B05006|share_foreign_born|foreign_born|\w*_votes|votes_\w*|dem_|rep_|rel_\w+|adherents?|politics_\w+)\b", re.I)
    for f in glob.glob(os.path.join(HERE, '*.py')):
        if os.path.basename(f) == 'check_typologies.py': continue
        doc = False
        for i, line in enumerate(open(f), 1):
            q = line.count('"""')
            if doc or q or line.lstrip().startswith('#'):
                doc = doc != (q % 2 == 1); continue
            code = re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", lambda m: m.group(0) if banned.search(m.group(0)[1:-1]) and len(m.group(0)) < 40 else "''", line)
            if banned.search(code):
                bad.append(f'{os.path.basename(f)}:{i} reads a banned field: {line.strip()[:80]}')
    if a.types:
        import json
        T = json.load(open(os.path.join(O, 'types.json')))
        comm = [r['community_id'] for r in csv.DictReader(open(os.path.join(R, 'atlas', 'indicators_communities.csv')))]
        for blk, lvl, need in (('hood', 'communities', comm), ('mom', 'communities', comm)):
            miss = [c for c in need if c not in T[blk]['levels'][lvl]]
            if miss: bad.append(f'{blk}: {len(miss)} community areas without a type: ' + ', '.join(miss[:6]))
        nores = [c for c in comm if c not in T['jh']['levels']['communities']]
        if len(nores) > 5: bad.append(f'jobs-housing: {len(nores)} community areas without resident workers: ' + ', '.join(nores[:6]))
        sds = {r['subdistrict_id'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'crosswalk_subdistrict_metro.csv')))}
        if sds - set(T['jh']['levels']['subareas']): bad.append(f"jobs-housing: {len(sds - set(T['jh']['levels']['subareas']))} sub-districts without a role")
        if sds - set(T['mom']['levels']['subareas']): bad.append(f"momentum: {len(sds - set(T['mom']['levels']['subareas']))} sub-districts without a grade")
        # higher levels (2026-12-25): every district, sub-metro and metro outside Puerto Rico, and every atlas unit outside Puerto Rico and Alaska (no LODES 2019 file)
        for lvl, need in (('districts', {r['district_id'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'districts.csv'))) if not r['cbsa'] in ('41980', '72999')}),
                          ('subregions', {r['subregion_id'] for r in csv.DictReader(open(os.path.join(R, 'metros', 'subregions.csv'))) if not r['cbsa'] in ('41980', '72999')}),
                          ('units', {r['unit_id'] for r in csv.DictReader(open(os.path.join(R, 'units', 'atlas_units.csv'))) if r['state_fips'] not in ('72', '02')})):
            miss = need - set(T['mom']['levels'].get(lvl, {}))
            if miss: bad.append(f"momentum: {len(miss)} {lvl} without a grade: " + ', '.join(sorted(miss)[:6]))
        if len(T['mom']['levels'].get('metros', {})) < 111: bad.append(f"momentum: only {len(T['mom']['levels'].get('metros', {}))} metros graded")
        IJ = json.load(open(os.path.join(R, 'atlas', 'indicators.json')))['settlement']
        if len(IJ['labels']) != 10: bad.append(f"indicators.json settlement: {len(IJ['labels'])} classes, not 10")   # ten since 2026-12-21 (dense urban)
        sc = [(r['settlement_type'], r['settlement2_type']) for r in csv.DictReader(open(os.path.join(R, 'atlas', 'indicators_communities.csv')))]
        n = sum(1 for v1, v2 in sc if v1 and not v2)   # areas without residents have neither type
        if n: bad.append(f"{n} community areas with a six-class settlement type but no nine-class one")
        mt = rd('momentum_types_counties.csv')
        if len(mt) < 1500: bad.append(f'metro momentum: only {len(mt)} counties graded')   # 2,000+ pillar jobs, mostly reported
        print(f"types: hood {len(T['hood']['levels']['communities'])}, jobs-housing {', '.join(f'{k} {len(v)}' for k, v in T['jh']['levels'].items())}, "
              f"momentum {', '.join(f'{k} {len(v)}' for k, v in T['mom']['levels'].items())}, counties graded {len(mt)}")
    if a.prev:
        P = os.path.join(HERE, a.prev)
        for fn in ('centres_added.csv', 'employment_districts.csv'):
            if os.path.exists(os.path.join(P, fn)) and os.path.exists(os.path.join(O, fn)):
                n0, n1 = sum(1 for _ in open(os.path.join(P, fn))) - 1, sum(1 for _ in open(os.path.join(O, fn))) - 1
                if abs(n1 - n0) > .05 * n0: warn.append(f'{fn}: {n0} -> {n1} rows')
    print(f"dense centres {len(dense)}, local centres {len(rd('centres_added.csv'))}, employment districts {len(rd('employment_districts.csv'))}, "
          f"payroll addresses {len(rd('payroll_sources.csv'))} ({sum(int(r['moved']) for r in rd('payroll_sources.csv')):,} jobs moved)")
    for w in warn: print('warning:', w)
    for b in bad: print('FAIL:', b)
    print('ok' if not bad else f'{len(bad)} failures'); sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
