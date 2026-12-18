"""Fetch the NCES Common Core of Data school and school-district directories (2023) for the covered states from the
Urban Institute Education Data Portal API (educationdata.urban.org; NCES CCD, public domain) into the cache:
ccd_schools_2023_<fips>.json (ncessch, leaid, lat/lon, county, teachers_fte, enrollment) and
ccd_leas_2023_<fips>.json (leaid, name, office lat/lon, county, staff and teachers).
usage: python3 fetch_ccd.py --cache DIR"""
import argparse, csv, json, os, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
API = 'https://educationdata.urban.org/api/v1/{}/ccd/directory/2023/?fips={}'
KEEP = {'schools': ('ncessch', 'school_name', 'leaid', 'latitude', 'longitude', 'county_code', 'teachers_fte', 'enrollment', 'school_status', 'virtual'),
        'school-districts': ('leaid', 'lea_name', 'latitude', 'longitude', 'county_code', 'agency_type', 'teachers_total_fte', 'staff_total_fte', 'enrollment')}
def get(url):
    for k in range(5):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'EconomicAtlas-build/1.0'})
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception as e:
            print('retry', url, e); time.sleep(5 * (k + 1))
    raise SystemExit('failed ' + url)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); C = ap.parse_args().cache
    states = sorted({r['tract_geoid'][:2] for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv'))) if not r['tract_geoid'].startswith('72')})
    for kind, tag in (('schools', 'schools'), ('school-districts', 'leas')):
        for st in states:
            fn = os.path.join(C, f'ccd_{tag}_2023_{st}.json')
            if os.path.exists(fn): continue
            rows, url = [], API.format(kind, int(st))
            while url:
                d = get(url); rows += [{k: r.get(k) for k in KEEP[kind]} for r in d['results']]; url = d.get('next')
            json.dump(rows, open(fn, 'w')); print(kind, st, len(rows))
if __name__ == '__main__':
    main()
