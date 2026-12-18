"""Prototype momentum-based growth types (owner's choice, 2026-12-18) from the pillar job momentum file
(regions/pillars/momentum_counties.json: QCEW 2019 and 2025 jobs in each scored pillar's own industries).
For counties and CBSAs (OMB July 2023), over the ten pillars with industry definitions other than Corporate Power (whose
headquarters industries overlap Finance and Professional Services): G = the change in the ten pillars' jobs less the
national change (percentage points); each pillar's contribution = its job change / the ten pillars' 2019 jobs.
  Broad-based growth     G +3 or more, no pillar holding half the net gain
  Led by <pillar>        G +3 or more, one pillar holding half or more of the net gain
  In step                G within 3 points of the nation
  Lagging                G -3 or less with jobs still up
  Shrinking (<pillar>)   jobs down, more than 3 points below the nation; the pillar with half or more of the net loss
                         named, else Shrinking (broad). A pillar is named only where half or more of its jobs are reported
                         (not filled for suppression) in both years.
Areas with under 2,000 pillar jobs in 2019, or more than half of either year's jobs filled for suppression, are not typed.
Writes out/momentum_types_counties.csv and out/momentum_types_cbsas.csv.
usage: python3 momentum_types.py --cache DIR
"""
import argparse, collections, csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(R, 'pieces'))
import build_crosswalk as bx  # noqa: E402
sys.path.insert(0, HERE)
P = ['industrial', 'energy', 'professional', 'tech', 'finance', 'health', 'research', 'tourism', 'infrastructure', 'public']
NAME = {'industrial': 'Manufacturing', 'energy': 'Energy & Resources', 'professional': 'Professional Services', 'tech': 'Technology & Information',
        'finance': 'Finance', 'health': 'Health Care', 'research': 'Universities & Research', 'tourism': 'Tourism', 'infrastructure': 'Infrastructure',
        'public': 'Government & Defense'}
DELIN = "https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx"
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args(); bx.CACHE = a.cache
    import openpyxl
    rows = list(openpyxl.load_workbook(bx.fetch(DELIN), read_only=True).active.iter_rows(values_only=True))
    hi = [i for i, r in enumerate(rows) if r and r[0] == "CBSA Code"][0]
    D = [dict(zip(rows[hi], r)) for r in rows[hi + 1:] if r and r[0] and str(r[0]).isdigit()]
    cb = {d["FIPS State Code"] + d["FIPS County Code"]: (d["CBSA Code"], d["CBSA Title"], d["Metropolitan/Micropolitan Statistical Area"]) for d in D}
    m = json.load(open(os.path.join(R, 'pillars', 'momentum_counties.json'))); fi = {f: i for i, f in enumerate(m['fields'])}
    tot = lambda k: sum(m['totals'][f'{p}_{k}'] for p in P)
    NG = tot('j25') / tot('j19') - 1
    def typ(v):
        j19 = sum(v[f'{p}_j19'] for p in P); j25 = sum(v[f'{p}_j25'] for p in P)
        if j19 < 2000 or sum(v[f'{p}_f19'] for p in P) > j19 / 2 or sum(v[f'{p}_f25'] for p in P) > j25 / 2: return None
        g = j25 / j19 - 1; G = (g - NG) * 100; ch = {p: v[f'{p}_j25'] - v[f'{p}_j19'] for p in P}; net = j25 - j19
        ok = [p for p in P if v[f'{p}_f19'] <= v[f'{p}_j19'] / 2 and v[f'{p}_f25'] <= v[f'{p}_j25'] / 2] or P   # pillars named only where mostly reported
        top = max(ok, key=lambda p: ch[p]); low = min(ok, key=lambda p: ch[p])
        if G >= 3: t = f'Led by {NAME[top]}' if net > 0 and ch[top] >= net / 2 else 'Broad-based growth'
        elif G > -3: t = 'In step'
        elif net > 0: t = 'Lagging'
        else: t = f'Shrinking ({NAME[low]})' if -ch[low] >= -net / 2 else 'Shrinking (broad)'
        import typ_common as tcm
        return {'grade': tcm.grade(g * 100, NG * 100), 'driver': tcm.driver({NAME[p]: ch[p] for p in ok}, net), 'jobs19': j19, 'jobs25': j25, 'change': round(g * 100, 1), 'vs_nation': round(G, 1), 'type': t, 'top_gain': NAME[top], 'top_loss': NAME[low],
                **{f'c_{p}': round(ch[p] / j19 * 100, 2) for p in P}}
    out_c, agg = [], collections.defaultdict(collections.Counter)
    for c, r in m['rows'].items():
        v = {f: r[i] for f, i in fi.items()}
        t = typ(v)
        if t: out_c.append({'county': c, 'cbsa': cb.get(c, ('', '', ''))[0], **t})
        if c in cb:
            for f, x in v.items(): agg[cb[c][0]][f] += x
    out_m = []
    title = {k: (t, s) for k, t, s in cb.values()}
    for k, v in agg.items():
        t = typ(v)
        if t: out_m.append({'cbsa': k, 'title': title[k][0], 'kind': title[k][1], **t})
    for fn, rs in (('momentum_types_counties.csv', out_c), ('momentum_types_cbsas.csv', out_m)):
        w = csv.DictWriter(open(os.path.join(HERE, 'out', fn), 'w'), fieldnames=list(rs[0])); w.writeheader(); w.writerows(rs)
    print(f'nation {NG*100:+.1f}%; counties typed {len(out_c)}; CBSAs typed {len(out_m)}')
    for lab, rs in (('counties', out_c), ('CBSAs', out_m)):
        c = collections.Counter(r['grade'] for r in rs); print(lab, dict(c.most_common()))
    big = sorted([r for r in out_m if r['kind'].startswith('Metro')], key=lambda r: -r['jobs19'])[:40]
    for r in big: print(f"{r['title'][:38]:38s} {r['change']:+6.1f}% ({r['vs_nation']:+5.1f})  {r['type']}")
if __name__ == '__main__':
    main()
