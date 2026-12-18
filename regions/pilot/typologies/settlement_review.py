"""Settlement-type review cases (owner's choice, 2026-12-18), from the tracts of the covered metros
(pilot_tracts.csv: settlement type, residents, jobs, land, internal point; neighbourhood_types.csv by community area).
Cases:
  A  detached towns typed suburb or dense suburb: 10+ km from any urban or dense-suburb tract of their metro (a town in
     a metropolitan county, which the rule cannot call a small town)
  B  community areas typed urban whose homes are 75%+ single-unit (urban by the 3 km density of a neighbour, or by jobs)
  C  community areas typed suburb or exurb whose homes are 50%+ in buildings of 5+ units or built before 1940 at
     5,000+ residents per square mile (old town centres and apartment districts the 3 km window dilutes)
Writes out/settlement_review.csv (case, id, name, metro, residents, settlement, detail).
usage: python3 settlement_review.py --cache DIR
"""
import argparse, collections, csv, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..')
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); a = ap.parse_args()
    tr = [r for r in csv.DictReader(open(os.path.join(a.cache, 'pilot_tracts.csv'))) if r['x']]
    core = collections.defaultdict(list)
    for r in tr:
        if r['st'] in ('urban', 'dense_suburb'): core[r['metro']].append((float(r['x']), float(r['y'])))
    def near(r):
        x, y = float(r['x']), float(r['y']); c = math.cos(math.radians(y))
        return min((math.hypot((x - u) * c * 111.32, (y - v) * 110.57) for u, v in core[r['metro']]), default=999)
    out = []
    cm = {r['tract_geoid']: r for r in csv.DictReader(open(os.path.join(R, 'pieces', 'crosswalk_tract_community.csv')))}
    town = collections.defaultdict(lambda: collections.Counter())
    for r in tr:
        if r['st'] in ('suburb', 'dense_suburb') and float(r['pop']) > 0:
            d = near(r) if r['st'] == 'suburb' else 0
            if d >= 10:
                k = (r['metro'], cm[r['t']]['community_id'] if r['t'] in cm else r['comm']); town[k]['pop'] += float(r['pop']); town[k]['tracts'] += 1; town[k]['km'] = max(town[k]['km'], round(d))
    nt = {r['community_id']: r for r in csv.DictReader(open(os.path.join(HERE, 'out', 'neighbourhood_types.csv')))}
    ind = {r['community_id']: r for r in csv.DictReader(open(os.path.join(R, 'atlas', 'indicators_communities.csv')))}
    for (m, c), v in town.items():
        x = ind.get(c, {})
        out.append({'case': 'A detached town typed suburb', 'id': c, 'name': x.get('name', ''), 'metro': m, 'residents': round(v['pop']), 'settlement': 'suburb',
                    'detail': f"{v['tracts']} suburb tracts {v['km']} km from the metro's urban and dense-suburb tracts"})
    for c, n in nt.items():
        x = ind.get(c)
        if not x or n['kind'] == 'special': continue
        st = x['settlement_type']; dens = float(n['density'] or 0)
        if st == 'urban' and float(n['single']) >= .75:
            out.append({'case': 'B urban but single-family', 'id': c, 'name': n['name'], 'metro': n['metro'], 'residents': round(float(n['pop2025'] or 0)), 'settlement': st,
                        'detail': f"{float(n['single']):.0%} single-unit homes, {dens:,.0f} residents per sq mi"})
        if st in ('suburb', 'exurb') and dens >= 5000 and (float(n['u5']) >= .5 or float(n['pre40']) >= .5):
            out.append({'case': 'C suburb but apartment or pre-war', 'id': c, 'name': n['name'], 'metro': n['metro'], 'residents': round(float(n['pop2025'] or 0)), 'settlement': st,
                        'detail': f"{float(n['u5']):.0%} in 5+ unit buildings, {float(n['pre40']):.0%} built before 1940, {dens:,.0f} residents per sq mi"})
    w = csv.DictWriter(open(os.path.join(HERE, 'out', 'settlement_review.csv'), 'w'), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    for k in sorted({r['case'] for r in out}):
        rs = sorted([r for r in out if r['case'] == k], key=lambda r: -r['residents'])
        print(f"{k}: {len(rs)} areas, {sum(r['residents'] for r in rs)/1e6:.2f}M residents | " + '; '.join(f"{r['name']} ({r['metro']}): {r['detail']}" for r in rs[:6]))
if __name__ == '__main__':
    main()
