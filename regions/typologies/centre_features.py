"""Prototype features per business centre: LODES 2024 WAC sectors, pay, education, firm size; residents; land use; distance to CBD."""
import csv, gzip, collections, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
import argparse
ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True)   # usage: python3 centre_features.py --cache DIR
C = ap.parse_args().cache; R = os.path.join(HERE, '..')
cent = {r['centre_id']: r for r in csv.DictReader(open(R + '/metros/job_centres.csv'))}
ct = collections.defaultdict(list)
for r in csv.DictReader(open(R + '/metros/job_centre_tracts.csv')): ct[r['tract_geoid']].append(r['centre_id'])
if os.path.exists(os.path.join(HERE, 'out', 'centres_added.csv')):   # local centres at lower thresholds (add_centres.py)
    cent.update({r['centre_id']: r for r in csv.DictReader(open(os.path.join(HERE, 'out', 'centres_added.csv')))})
    for r in csv.DictReader(open(os.path.join(HERE, 'out', 'centres_added_tracts.csv'))): ct[r['tract_geoid']].append(r['centre_id'])
tr = {r['tract_geoid']: {'pop': r['pop2020']} for r in csv.DictReader(open(R + '/pieces/crosswalk_tract_community.csv'))}   # 2020 residents
lu = {r['tract_geoid']: r for r in csv.DictReader(open(R + '/pieces/tract_land_use.csv'))}
ST = {'01':'al','02':'ak','04':'az','05':'ar','06':'ca','08':'co','09':'ct','10':'de','11':'dc','12':'fl','13':'ga','15':'hi','16':'id','17':'il','18':'in','19':'ia','20':'ks','21':'ky','22':'la','23':'me','24':'md','25':'ma','26':'mi','27':'mn','28':'ms','29':'mo','30':'mt','31':'ne','32':'nv','33':'nh','34':'nj','35':'nm','36':'ny','37':'nc','38':'nd','39':'oh','40':'ok','41':'or','42':'pa','44':'ri','45':'sc','46':'sd','47':'tn','48':'tx','49':'ut','50':'vt','51':'va','53':'wa','54':'wv','55':'wi','56':'wy'}
states = sorted({t[:2] for t in ct})
F = ['C000','CE01','CE02','CE03','CD01','CD02','CD03','CD04','CFS01','CFS02','CFS03','CFS04','CFS05','CFA01','CFA02','CFA03','CFA04','CFA05'] + ['CNS%02d' % i for i in range(1, 21)]
agg = collections.defaultdict(lambda: collections.Counter())
for st in states:
    ab = ST[st]
    fn = None
    for yr in (2024, 2023, 2022, 2021):
        p = f'{C}/{ab}_wac_S000_JT00_{yr}.csv.gz'
        if os.path.exists(p): fn = p; break
    if not fn: print('no wac', ab); continue
    with gzip.open(fn, 'rt') as f:
        rd = csv.DictReader(f)
        for r in rd:
            t = r['w_geocode'][:11]
            if t in ct:
                for c in ct[t]:
                    for k in F: agg[c][k] += int(r[k])
# payroll addresses (payroll_adjust.py): the moved jobs leave and join centres by tract; pay, education and firm fields stay as reported
sys.path.insert(0, HERE); import typ_common
for t, d in typ_common.payroll_delta(C, removed_only=True).items():
    for c in ct.get(t, []):
        agg[c]['C000'] += d[0]
        for n in range(1, 21): agg[c]['CNS%02d' % n] += d[n]
out = []
# CBD anchors the review pass moved to the real downtown (a hospital cluster or the first-named city had been the CBD)
CBD_FIX = {'12940': '22033005100', '22220': '05143011302', '37860': '12033000100', '44180': '29077000700', '19660': '12127081800', '28880': '36027220700'}   # by the centre's largest tract, so re-numbered local centres keep the fix
for m, tr0 in CBD_FIX.items():
    cid = next((c for c in ct.get(tr0, []) if c.split('-')[1].startswith('L')), None)
    if cid in cent:
        for c in cent.values():
            if c['cbsa'] == m and c['kind'] == 'cbd': c['kind'] = 'major' if int(c['jobs']) >= 50000 else 'centre'
        cent[cid]['kind'] = 'cbd'
    else: print('CBD fix: no local centre on tract', tr0)
cbd = {c['cbsa']: c for c in cent.values() if c['kind'] == 'cbd'}
mpop = collections.Counter()
for r in csv.DictReader(open(R + '/metros/districts.csv')): mpop[r['cbsa']] += int(float(r['pop2025']))
def km(a, b):
    x = (float(a['lon']) - float(b['lon'])) * math.cos(math.radians(float(a['lat']))) * 111.32; y = (float(a['lat']) - float(b['lat'])) * 110.57
    return math.hypot(x, y)
for cid, c in cent.items():
    a = agg[cid]; J = a['C000'] or 1
    ts = [t for t, cs in ct.items() if cid in cs]
    pop = sum(float(tr[t]['pop']) for t in ts if t in tr)
    land = sum(float(lu[t]['land_m2']) for t in ts if t in lu) or 1
    l = {k: sum(float(lu[t][k + '_m2']) for t in ts if t in lu) / land for k in ('campus', 'hospital', 'airport', 'military', 'park', 'civic', 'prison')}
    cbdc = cbd.get(c['cbsa'])
    d = {'centre_id': cid, 'cbsa': c['cbsa'], 'kind': c['kind'], 'name': c['name'], 'jobs': int(c['jobs']), 'wac_jobs': a['C000'], 'km2': float(c['km2']), 'density': float(c['density']),
         'residents': round(pop), 'jobs_per_res': round(a['C000'] / max(pop, 1), 2), 'km_cbd': round(km(c, cbdc), 1) if cbdc else '',
         'metro_pop': mpop[c['cbsa']]}
    grp = {'office': [9, 10, 11, 12, 13, 14], 'gov': [20], 'health': [16], 'edu': [15], 'retail': [7], 'visitor': [17, 18], 'industrial': [3, 4, 5, 6, 8], 'other_srv': [19], 'resource': [1, 2]}
    for g, ns in grp.items(): d['s_' + g] = round(sum(a['CNS%02d' % n] for n in ns) / J, 3)
    for n in range(1, 21): d['cns%02d' % n] = round(a['CNS%02d' % n] / J, 3)
    d['hi_pay'] = round(a['CE03'] / J, 3); d['lo_pay'] = round(a['CE01'] / J, 3)
    cd = a['CD01'] + a['CD02'] + a['CD03'] + a['CD04']; d['ba'] = round(a['CD04'] / cd, 3) if cd else ''
    cf = sum(a['CFS0%d' % i] for i in range(1, 6)); d['big_firm'] = round(a['CFS05'] / cf, 3) if cf else ''
    cfa = sum(a['CFA0%d' % i] for i in range(1, 6)); d['young_firm'] = round((a['CFA01'] + a['CFA02']) / cfa, 3) if cfa else ''
    for k, v in l.items(): d['lu_' + k] = round(v, 3)
    out.append(d)
w = csv.DictWriter(open(os.path.join(HERE, 'out', 'centre_features.csv'), 'w'), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), 'centres; CFS filled', sum(1 for d in out if d['big_firm'] != ''), '; CFA filled', sum(1 for d in out if d['young_firm'] != ''))
