"""The Metro Viewer's typology file (typologies release B, 2026-12-18): out/types.json, published as data/places/types.json.

  hood  neighbourhood type per community area (neighbourhood_types.py)
  jh    jobs-housing role and self-containment grade per community area, sub-district and district (jobs_housing.py):
        [role, grade, jobs per resident worker, share of resident workers working in the area, jobs, resident workers]
  mom   local job momentum 2019-24 per community area, sub-district, district, sub-metro, metro and atlas unit (local_momentum.py):
        [grade, change %, points against the covered metros, driver, reporting-move flag (1/0), jobs 2019, jobs 2024]
Indices point into each block's label lists. The settlement type is in indicators.json (build_indicators.py).
usage: python3 build_types_json.py
"""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import typ_common as tc  # noqa: E402
HOOD = ['Pre-war neighbourhood', 'Pre-war town or suburb', 'Postwar suburb', 'Late-century suburb', 'Turn-of-century suburb', 'New-growth suburb',
        'Rural and small-town', 'High-rise urban', 'Suburban towers', 'Apartment neighbourhood', 'Student quarter', 'Retirement', 'Seasonal & resort',
        'Workplace district', 'Special land use']
HOOD_DEF = {
    'Pre-war neighbourhood': 'homes mostly built before 1940 (35%+, or a median year before 1940), under 75% single-unit',
    'Pre-war town or suburb': 'homes mostly built before 1940, 75%+ single-unit',
    'Postwar suburb': 'median year built 1940-69', 'Late-century suburb': 'median year built 1970-89',
    'Turn-of-century suburb': 'median year built 1990-2004', 'New-growth suburb': 'median year built 2005 or later',
    'Rural and small-town': 'residents mostly in exurban, small-town or rural tracts, under 1,500 per square mile',
    'High-rise urban': '40%+ of homes in buildings of 20+ units, 10,000+ residents per square mile',
    'Suburban towers': '40%+ of homes in buildings of 20+ units, under 10,000 residents per square mile',
    'Apartment neighbourhood': '50%+ of homes in buildings of 5+ units', 'Student quarter': '18-24 year-olds 30%+ of residents',
    'Retirement': '65 and over 35%+ of residents', 'Seasonal & resort': 'seasonal homes 25%+ of all homes',
    'Workplace district': '3+ jobs per employed resident', 'Special land use': 'parks, campuses, airports and other areas with few residents'}
ROLES = ['Employment centre', 'Job-rich', 'Balanced', 'Residential', 'Bedroom']
ROLE_DEF = {'Employment centre': '2+ jobs per resident worker', 'Job-rich': '1.25-2', 'Balanced': '0.8-1.25', 'Residential': '0.5-0.8', 'Bedroom': 'under 0.5'}
SELF = ['High', 'Moderate', 'Low', 'Very low']
MOM = tc.GRADES + ['Too few jobs']
rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, 'out', f))))
num = lambda x, n=3: None if x in ('', None) else round(float(x), n)


def main():
    hood = {r['community_id']: HOOD.index(r['type']) for r in rd('neighbourhood_types.csv')}
    jh = {}
    for lvl, f in (('communities', 'jobs_housing_communities.csv'), ('subareas', 'jobs_housing_subdistricts.csv'), ('districts', 'jobs_housing_districts.csv')):
        jh[lvl] = {r['id']: [ROLES.index(r['role']), SELF.index(r['self_grade']) if r['self_grade'] else None, num(r['jobs_per_worker'], 2),
                             num(r['self_containment']), int(r['jobs']), int(r['resident_workers'])] for r in rd(f) if int(r['resident_workers'] or 0) > 0}
    mom, ref = {}, None
    for lvl, f in (('communities', 'local_momentum_communities.csv'), ('subareas', 'local_momentum_subdistricts.csv'), ('districts', 'local_momentum_districts.csv'),
                   ('subregions', 'local_momentum_subregions.csv'), ('metros', 'local_momentum_metros.csv'), ('units', 'local_momentum_units.csv')):
        rows = rd(f)
        if lvl == 'communities':
            j0 = sum(int(r['jobs19']) for r in rows); j1 = sum(int(r['jobs24']) for r in rows); ref = round(100 * (j1 / j0 - 1), 2)
        mom[lvl] = {r['id']: [MOM.index(r['grade']), num(r.get('change'), 1), num(r.get('vs_covered'), 1), r.get('driver') or '', 1 if r.get('flag') else 0,
                              int(r['jobs19']), int(r['jobs24'])] + ([int(r['end_year'])] if r.get('end_year') not in ('', None, '2024') else []) for r in rows}
    # community areas with no jobs in either year (parks, water) have no LODES row: too few jobs to grade
    for r in csv.DictReader(open(os.path.join(HERE, '..', 'pieces', 'community_areas_summary.csv'))):
        if r['community_id'] not in mom['communities'] and r.get('metro'): mom['communities'][r['community_id']] = [MOM.index('Too few jobs'), None, None, '', 0, 0, 0]
    doc = {'hood': {'labels': HOOD, 'defs': [HOOD_DEF[h] for h in HOOD], 'levels': {'communities': hood},
                    'note': 'Residential character from ACS 2020-2024 housing age, building type, ages and seasonal homes; no race, ethnicity, birthplace, vote or religion field is read.'},
           'jh': {'roles': ROLES, 'defs': [ROLE_DEF[r] for r in ROLES], 'grades': SELF, 'levels': jh,
                  'note': 'LODES 8 origin-destination 2024 (all jobs), with jobs moved off payroll addresses. Self-containment: the share of resident workers who work in their own area; grade cut-offs by level (high, moderate, low): districts 40/32/24%, sub-districts 22/15/10%, community areas 8/4/3%.'},
           'mom': {'grades': MOM, 'ref': ref, 'levels': mom,
                   'note': f'LODES 8 workplace jobs 2019 and 2024, against the covered metros\u2019 {ref:+.1f}% (Michigan, whose latest file is 2021: its 2019-21 change carried to 2024 by the covered metros\u2019 2021-24 change before grading): surging +20 points or more, strong growth +8 to +20, growth +3 to +8, in step within 3, lagging below with jobs still up, declining jobs down up to 10%, steep decline jobs down more than 10%. Under 1,000 jobs in 2019: not graded. Jobs at reported addresses (not moved off payroll addresses); a flagged area has one tract holding most of its change, more likely an employer reporting jobs at a new address.'}}
    json.dump(doc, open(os.path.join(HERE, 'out', 'types.json'), 'w'), separators=(',', ':'))
    print('types.json', round(os.path.getsize(os.path.join(HERE, 'out', 'types.json')) / 1e6, 2), 'MB;', {k: {l: len(v) for l, v in doc[k]['levels'].items()} for k in doc})


if __name__ == '__main__':
    main()
