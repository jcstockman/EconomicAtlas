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
