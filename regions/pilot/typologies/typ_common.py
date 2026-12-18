"""Shared helpers for the typology prototypes."""
import csv, io, os, zipfile
def gaz_land_km2(cache):
    """{2020 tract: land km2} from the 2020 Census Gazetteer (ALAND: land only, inland rivers and lakes excluded; the
    cartographic boundary polygons count inland water as land, which understated job density along rivers)."""
    z = zipfile.ZipFile(os.path.join(cache, '2020_Gaz_tracts_national.zip'))
    rows = csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding='latin-1'), delimiter='\t')
    h = [x.strip() for x in next(rows)]; gi, al = h.index('GEOID'), h.index('ALAND')
    return {r[gi]: int(r[al]) / 1e6 for r in rows}
