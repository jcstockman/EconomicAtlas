"""Mock-up of indicator-specific colour ramps for the Metro Viewer's Context and Outcomes indicators (owner's request,
2026-12-25). Reads a built app's San Diego community-area file and writes docs/mockups/indicator-ramps.html.
usage: python3 docs/mockups/build_ramp_mockup.py APP_DIR"""
import json, os, sys
APP = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(APP, 'data', 'places', 'communities', '41740.json')))
CAT = {c['id']: c for c in json.load(open(os.path.join(APP, 'data', 'places', 'indicators.json')))['catalogue']}
F = C['fields']
# ramp families: light-mode end colours (pale, deep); dark mode runs from a dim version of the deep colour up to the pale one
FAM = {
  'size':     ('Size and density', '#dbe8f8', '#104281', 'How much: counts, density, output. The ramp the viewer uses today.'),
  'good':     ('Better when higher', '#dcf1ea', '#00564c', 'Income, education, work, health and mobility where more is better: deeper teal is better off.'),
  'hard':     ('Hardship', '#fde6d2', '#8a1c14', 'Poverty, low incomes, joblessness, uninsurance, rent burden and poor health: deeper red is more hardship.'),
  'ineq':     ('Inequality', '#ebe4f4', '#46267a', 'The Gini index of household income.'),
  'housing':  ('Housing', '#f5ebcf', '#6a4413', 'Home values and home-ownership.'),
  'people':   ('Ages and origin', '#f6e2ee', '#6c1d59', 'Shares of children, older residents and the foreign-born.'),
  'race':     ('Race and ethnicity', None, None, 'Each group in its own colour, the same as the make-up bar; fixed bands (1, 5, 10, 25, 50, 75%), as today.'),
  'settle':   ('Settlement shares', None, None, 'Each class in its settlement-type colour.'),
  'parks':    ('Parks', '#e3f1d8', '#2b5d1c', 'Share of land in parks and open space.'),
  'inst':     ('Institutions', '#e5e9ee', '#2e3c4c', 'Share of land in campuses, hospitals and other institutions.'),
  'commute':  ('Getting to work', '#e2e6f6', '#24317a', 'No vehicle, working from home and commute minutes.'),
  'industry': ('Industry shares', '#e1eef0', '#174a52', 'Each sector’s share of jobs.'),
  'wage':     ('Pay and productivity', '#dcf1ea', '#00564c', 'Weekly wage and output per job, on the “better when higher” teal.'),
  'turnout':  ('Turnout', '#ebe4f4', '#46267a', 'Turnout in 2024.'),
  'relig':    ('Religion', '#f6e3d8', '#783216', 'Adherents, each tradition and congregations per 10,000 residents.'),
  'change':   ('Change', None, None, 'Diverging at zero, purple for loss and green for growth (chosen over brown–teal after the accessibility check), in fixed bands: below −5%, −5 to −2, −2 to 0, 0 to 2, 2 to 5, 5 to 10, 10% or more.'),
  'jpr':      ('Jobs per employed resident', None, None, 'Diverging at 1, in the jobs-housing role colours: under 0.35, 0.35–0.5, 0.5–0.8, 0.8–1.25, 1.25–2, 2–4, 4 or more.'),
  'vote':     ('Presidential margin', None, None, 'Unchanged: red to blue, fixed bands centred on an even result.'),
}
GOOD = {'median_hh_income', 'pc_personal_income', 'acs_income_per_resident', 'share_hh_inc_200k', 'share_bachelors', 'lf_participation', 'prime_age_employment', 'life_expectancy', 'upward_mobility'}
HARD = {'poverty_rate', 'child_poverty_rate', 'share_income_transfers', 'share_hh_inc_under25k', 'unemployment_rate', 'share_uninsured', 'share_rent_burdened',
        'places_obesity', 'places_diabetes', 'places_smoking', 'places_mental_distress', 'places_depression', 'places_poor_health'}
def fam(i):
    c = CAT[i]
    if i in GOOD: return 'good'
    if i in HARD: return 'hard'
    if i == 'gini_income': return 'ineq'
    if i in ('median_home_value', 'share_owner_occupied'): return 'housing'
    if i in ('share_under18', 'share_65plus', 'share_foreign_born'): return 'people'
    if i.startswith('share_nh_') or i == 'share_hispanic': return 'race'
    if i.startswith('share_settle_'): return 'settle'
    if i == 'share_land_parks': return 'parks'
    if i == 'share_land_institutional': return 'inst'
    if i in ('share_no_vehicle', 'share_work_home', 'mean_commute_min'): return 'commute'
    if i.startswith('share_jobs_'): return 'industry'
    if i in ('qcew_avg_weekly_wage', 'gdp_per_job'): return 'wage'
    if i == 'turnout_2024': return 'turnout'
    if i.startswith('rel_'): return 'relig'
    if i == 'pop_change_2020_25': return 'change'
    if i == 'jobs_per_employed_resident': return 'jpr'
    if i.startswith('pres_margin'): return 'vote'
    return 'size'
groups = {}
for i, c in CAT.items():
    groups.setdefault(fam(i), []).append(c['label'])
# sample maps: San Diego community areas
pick = ['median_hh_income', 'poverty_rate', 'pop_change_2020_25', 'jobs_per_employed_resident', 'share_65plus', 'median_home_value', 'share_land_parks', 'places_diabetes']
geo = []
for fe in C['geo']['features']:
    g = fe['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    geo.append([fe['properties']['id'], [[[round(x, 3), round(y, 3)] for x, y in ring[::2] or ring] for poly in polys for ring in poly[:1]]])
vals = {k: {i: (a['v'][F.index(i)] if F.index(i) < len(a['v']) else None) for i in pick} for k, a in C['areas'].items()}
q = {i: C['q'][F.index(i)] for i in pick}
data = {'geo': geo, 'vals': vals, 'q': q, 'pick': [[i, CAT[i]['label'], fam(i), CAT[i]['unit']] for i in pick],
        'fam': {k: [v[0], v[1], v[2], v[3], groups.get(k, [])] for k, v in FAM.items()}}
html = open(os.path.join(HERE, 'indicator-ramps.tpl.html')).read().replace('/*DATA*/null', json.dumps(data, separators=(',', ':')).replace('<', '\\u003c'))
open(os.path.join(HERE, 'indicator-ramps.html'), 'w').write(html)
print('indicator-ramps.html', round(len(html) / 1e3), 'kB;', {k: len(v) for k, v in groups.items()})
