"""Shared helpers for the typology prototypes."""
import csv, io, os, zipfile
def gaz_land_km2(cache):
    """{2020 tract: land km2} from the 2020 Census Gazetteer (ALAND: land only, inland rivers and lakes excluded; the
    cartographic boundary polygons count inland water as land, which understated job density along rivers)."""
    z = zipfile.ZipFile(os.path.join(cache, '2020_Gaz_tracts_national.zip'))
    rows = csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding='latin-1'), delimiter='\t')
    h = [x.strip() for x in next(rows)]; gi, al = h.index('GEOID'), h.index('ALAND')
    return {r[gi]: int(r[al]) / 1e6 for r in rows}

GRADES = ['Surging', 'Strong growth', 'Growth', 'In step', 'Lagging', 'Declining', 'Steep decline']
def grade(change_pct, ref_pct):
    """Momentum grade (owner's note, 2026-12-18: split shrinking into grades): points against the reference growth, and
    for losses the size of the fall."""
    G = change_pct - ref_pct
    if change_pct < -10: return 'Steep decline'
    if change_pct < 0: return 'Declining'
    if G >= 20: return 'Surging'
    if G >= 8: return 'Strong growth'
    if G >= 3: return 'Growth'
    if G > -3: return 'In step'
    return 'Lagging'
def driver(ch, net):
    """The group holding half or more of the net gain (or loss), else 'broad'."""
    if not net: return ''
    k = max(ch, key=ch.get) if net > 0 else min(ch, key=ch.get)
    return (('led by ' if net > 0 else 'losses in ') + k) if abs(ch[k]) >= abs(net) / 2 else ('broad gains' if net > 0 else 'broad losses')

def payroll_delta(cache, removed_only=False):
    """{tract: [C000, CNS01..CNS20] deltas} from payroll_adjust.py: the full move (removals and the jobs placed where they
    are worked), or with removed_only the removals alone (for cluster builds). Empty when TYP_NOPAYROLL is set."""
    import pickle
    p = os.path.join(cache, 'typ_payroll_removed.pkl' if removed_only else 'typ_payroll_delta.pkl')
    if os.environ.get('TYP_NOPAYROLL'): return {}
    if not os.path.exists(p): raise SystemExit(f'{p} missing: run regions/typologies/payroll_adjust.py first')
    return pickle.load(open(p, 'rb'))

def payroll_bands(cache):
    """{tract: [CE01, CE02, CE03] deltas}: the earnings bands moved with the jobs (the source tract's mix)."""
    import pickle
    p = os.path.join(cache, 'typ_payroll_bands.pkl')
    return {} if os.environ.get('TYP_NOPAYROLL') else pickle.load(open(p, 'rb'))

def adjusted(W, cache, removed_only=False):
    """W ({tract: [C000, CNS01..20, ...]}) with the payroll deltas added to its first 21 columns (a new dict)."""
    D = payroll_delta(cache, removed_only); out = {}
    for t in set(W) | set(D):
        v = list(W.get(t, [0] * 21)); d = D.get(t)
        if d:
            for k in range(21): v[k] += d[k]
        out[t] = v
    return out
