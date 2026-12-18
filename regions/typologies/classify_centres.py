"""Prototype business-centre typology: function x position (owner's choice, 2026-12-18).

Reads out/centre_features.csv (centre_features.py). Function from LODES 2024 jobs by sector:
  groups: Office (NAICS 51-56 less 55; information, finance, real estate, professional, admin), Corporate (55 management
  of companies), Government (92), Medical (62), University (61), Visitor (71, 72), Retail (44-45),
  Industrial (22, 23, 31-33, 42, 48-49).
  1. flags for jobs that LODES places at a reporting address, not where the work is done: home-care agencies (health 40%+,
     under 40% of jobs paying $3,333+ a month, under 2.5 jobs per resident, no hospital land), payroll and staffing
     firms (NAICS 56 admin 30%+ of jobs), a transit agency or airline office (transportation 25%+ without airport land).
     A flagged sector is set aside before typing.
  2. specialized when one group holds its threshold share: Airport (airport land 30%+ or transportation 50%+),
     Corporate campus (management 40%+), Medical 45%, University 40% (25% with campus land 30%+), Government 30%,
     Visitor 35%, Industrial 35%, Retail 25%.
     Office 45%. A home-care centre is Neighbourhood services.
  3. otherwise two pairs: Eds & meds (medical and university 15%+ each, 45%+ together) and Office & government
     (government 15%+, office 25%+, 50%+ together); otherwise Diversified.
Position: CBD; core (under 5 km from the CBD's centre), urban (5-15 km), suburban (15-35 km), satellite (35 km+), the
  distances scaled by the square root of metro residents / 2.5M (0.6 to 2.5x). Review pass: school-district offices
  (education 30%+ without campus or hospital land) are a reporting flag; University with hospital land is Eds & meds;
  six metros' CBD anchors moved to their downtowns (centre_features.py).
Writes out/centre_types.csv.
"""
import csv, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
r = list(csv.DictReader(open(os.path.join(HERE, 'out', 'centre_features.csv'))))
GR = {'Office': [9, 10, 11, 12, 14], 'Corporate': [13], 'Government': [20], 'Medical': [16], 'University': [15], 'Visitor': [17, 18],
      'Retail': [7], 'Industrial': [3, 4, 5, 6, 8]}
TH = {'Corporate': .40, 'Medical': .45, 'University': .40, 'Government': .30, 'Visitor': .35, 'Industrial': .35, 'Retail': .25, 'Office': .45}
LABEL = {'Office': 'Office', 'Corporate': 'Corporate campus', 'Government': 'Government', 'Medical': 'Medical', 'University': 'University',
         'Visitor': 'Visitor & entertainment', 'Retail': 'Retail', 'Industrial': 'Industrial & logistics'}
PAIR = {'Office': 'office', 'Corporate': 'corporate', 'Government': 'government', 'Medical': 'medical', 'University': 'university',
        'Visitor': 'visitor', 'Retail': 'retail', 'Industrial': 'industrial'}
f = lambda x, k: float(x[k] or 0)
cns = lambda x: {n: f(x, 'cns%02d' % n) for n in range(1, 21)}
def flags(x, s):
    fl = []
    if s[16] >= .40 and f(x, 'hi_pay') < .40 and f(x, 'jobs_per_res') < 2.5 and f(x, 'lu_hospital') < .02: fl.append(('home care', 16))
    if s[14] >= .30: fl.append(('payroll or staffing firm', 14))
    if s[15] >= .30 and f(x, 'lu_campus') < .05 and f(x, 'lu_hospital') < .02 and s[16] < .40: fl.append(('school district office', 15))
    if s[8] >= .25 and s[8] < .5 and f(x, 'lu_airport') < .1: fl.append(('transit agency or airline office', 8))
    return fl
J = lambda x: int(x['wac_jobs'])
base = collections.Counter()
for x in r:
    s = cns(x)
    for g, ns in GR.items(): base[g] += sum(s[n] for n in ns) * J(x)
T = sum(J(x) for x in r); base = {g: v / T for g, v in base.items()}
for x in r:
    s = cns(x); fl = flags(x, s)
    for _, n in fl: s[n] = 0
    tot = sum(s.values()) or 1
    sh = {g: sum(s[n] for n in ns) / tot for g, ns in GR.items()}
    if f(x, 'lu_airport') >= .3 or cns(x)[8] >= .5: fn = 'Airport'
    else:
        spec = [g for g in TH if sh[g] >= TH[g]]
        if any(n == 16 for _, n in fl): fn = 'Neighbourhood services'
        elif spec: fn = LABEL[max(spec, key=lambda g: sh[g] / TH[g])]
        elif sh['Medical'] >= .15 and sh['University'] >= .15 and sh['Medical'] + sh['University'] >= .45: fn = 'Eds & meds'
        elif sh['Government'] >= .15 and sh['Office'] >= .25 and sh['Government'] + sh['Office'] >= .5: fn = 'Office & government'
        else: fn = 'Diversified'
        if fn == 'University' and f(x, 'lu_hospital') >= .05: fn = 'Eds & meds'   # an academic medical centre (review pass)
    k = f(x, 'km_cbd') / min(2.5, max(.6, (f(x, 'metro_pop') / 2.5e6) ** .5))   # bands scale with metro size (review pass)
    pos = 'CBD' if x['kind'] == 'cbd' else 'core' if k < 5 else 'urban' if k < 15 else 'suburban' if k < 35 else 'satellite'
    x.update({'function': fn, 'position': pos, 'flags': '; '.join(a for a, _ in fl)}, **{'sh_' + g.lower(): round(v, 3) for g, v in sh.items()})
w = csv.DictWriter(open(os.path.join(HERE, 'out', 'centre_types.csv'), 'w'), fieldnames=list(r[0])); w.writeheader(); w.writerows(r)
c = collections.Counter(x['function'] for x in r)
print({k: v for k, v in c.most_common()})
print(collections.Counter(x['position'] for x in r)); print('flagged', collections.Counter(x['flags'] for x in r if x['flags']))
for k, _ in c.most_common():
    xs = sorted([x for x in r if x['function'] == k], key=lambda x: -J(x))[:6]
    print(f"{k}: " + '; '.join(f"{x['name']} ({x['position']}, {J(x)//1000}k)" for x in xs))
