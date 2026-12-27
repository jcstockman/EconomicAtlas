"""CSA-level mock-up and CSA-anchored flow regions (2026-12-27): inputs from the OMB 2023 delineation (list1).
usage (from regions/): python3 pilot/csa_regions/make_inputs.py <cache dir>"""
import openpyxl, json, glob, os, sys, csv
wb = openpyxl.load_workbook(os.path.join(sys.argv[1], 'list1_2023.xlsx'), read_only=True); ws = wb.active
rows = list(ws.iter_rows(values_only=True)); hi = [i for i, r in enumerate(rows) if r and 'CBSA Code' in r][0]; H = rows[hi]
R = [dict(zip(H, r)) for r in rows[hi + 1:] if r and r[0] and r[H.index('FIPS State Code')]]
cbsa_csa, csa_name, cbsa_name, county_cbsa, cbsa_type = {}, {}, {}, {}, {}
for r in R:
    f = str(r['FIPS State Code']).zfill(2) + str(r['FIPS County Code']).zfill(3)
    county_cbsa[f] = r['CBSA Code']; cbsa_name[r['CBSA Code']] = r['CBSA Title']
    cbsa_type[r['CBSA Code']] = 'metro' if str(r['Metropolitan/Micropolitan Statistical Area']).startswith('Metro') else 'micro'
    if r.get('CSA Code'): cbsa_csa[r['CBSA Code']] = str(r['CSA Code']); csa_name[str(r['CSA Code'])] = r['CSA Title']
cov = sorted({r['cbsa'] for r in csv.DictReader(open('metros/crosswalk_unit_metro.csv'))})   # the 113 covered metros
json.dump({'cbsa_csa': cbsa_csa, 'csa_name': csa_name, 'cbsa_name': cbsa_name, 'county_cbsa': county_cbsa, 'cbsa_type': cbsa_type, 'covered': cov},
          open('pilot/csa_regions/inputs.json', 'w'))
print(len(cov), 'covered;', len(cbsa_csa), 'CBSAs in', len(csa_name), 'CSAs;', len(county_cbsa), 'counties in CBSAs')
