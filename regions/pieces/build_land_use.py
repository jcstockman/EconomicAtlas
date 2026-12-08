"""Parks and institutional land per 2020 tract in the covered metros (docs/specs/community-areas.md, Land use; release 2.2).

Government sources only (public domain):
  TIGER/Line 2020 AREALM (area landmarks, by state): parks of every tier, golf courses and zoos; universities and schools;
      hospitals and nursing homes; airports; cemeteries; jails and prisons; government and convention centres
  TIGER/Line 2020 MIL (military installations, national)
  PAD-US 4.0 (USGS; the flattened GAP analysis file, as regions/pillars/build_environment.py reads it): every public or
      protected area (GAP status 1-4) held in fee or designated, without the private fill, proclamation boundaries and
      easements (agricultural and conservation easements are private land, not parks: around Lancaster, PA they cover
      1,260 km2 against 376 km2 of land held in fee)
Classes, in priority order where they overlap (a base's golf course counts as military; a park inside a campus as campus):
  military, airport, prison, campus, hospital, cemetery, civic (government, convention and cultural centres), park
  (parks, open space, golf, zoos and PAD-US lands)
Each tract's land is its 2020 cartographic boundary polygon (clipped to the shoreline); areas are measured in CONUS Albers
(EPSG:5070; Hawaii in its own Albers, ESRI:102007). A class's area in a tract is its features' union inside the tract, less
the higher classes.

Writes next to this script:
  tract_land_use.csv   tract_geoid, land_m2, <class>_m2 for each class, nonres_m2 (all classes), top_class, top_name
                       (the feature with the largest share of the tract)
and, in the cache directory, land_use_features.pkl: the features of 5 ha or more touching a covered tract, simplified
(15 m), in degrees, as [(class, name, wkb)], for the Metro Viewer's land-use layer (build_map_layers.py).
usage: python3 build_land_use.py --cache DIR --padus PADUS_GDB
"""
import argparse, collections, csv, io, os, pickle, sys, zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyproj
import shapely
from shapely.geometry import shape
from shapely.strtree import STRtree

import build_crosswalk as bx

HERE = os.path.dirname(os.path.abspath(__file__))
AREALM = "https://www2.census.gov/geo/tiger/TIGER2020/AREALM/tl_2020_{s}_arealm.zip"
MIL = "https://www2.census.gov/geo/tiger/TIGER2020/MIL/tl_2020_us_mil.zip"
CLASSES = ["military", "airport", "prison", "campus", "hospital", "cemetery", "civic", "park"]
MTFCC = {"K2180": "park", "K2181": "park", "K2182": "park", "K2183": "park", "K2184": "park", "K2185": "park", "K2186": "park",
         "K2187": "park", "K2188": "park", "K2189": "park", "K2190": "park", "K2561": "park", "K2586": "park",
         "K2540": "campus", "K2543": "campus", "K1231": "hospital", "K1233": "hospital", "K2457": "airport", "K2451": "airport",
         "K2582": "cemetery", "K1236": "prison", "K1237": "prison", "K1238": "prison",
         "K2165": "civic", "K2167": "civic", "K2545": "civic", "K1239": "civic"}
FEATURE_MIN_M2, SIMPLIFY_M = 50_000, 15.0
ABBR = {"Arprt": "Airport", "Natl": "National", "Mem": "Memorial", "Univ": "University", "Hosp": "Hospital", "Cmtry": "Cemetery",
        "Pk": "Park", "Cp": "Camp", "Ctr": "Center", "Fld": "Field", "Mt": "Mount", "St": "St.", "Hts": "Heights", "Is": "Island",
        "Corr": "Correctional", "Faclty": "Facility", "Comm": "Community", "Coll": "College", "Sch": "School", "Rec": "Recreation",
        "Res": "Reservation", "Mil": "Military", "Ft": "Fort", "Intl": "International", "Muni": "Municipal", "Rgnl": "Regional",
        "Cnty": "County", "Hwy": "Highway", "Frst": "Forest", "Wldlf": "Wildlife", "Mgmt": "Management", "Pres": "Preserve"}


def tidy(n):
    return " ".join(ABBR.get(w, w) for w in (n or "").split())


def shp_records(path):
    import shapefile
    z = zipfile.ZipFile(path); n = [x for x in z.namelist() if x.endswith(".shp")][0][:-4]
    r = shapefile.Reader(shp=io.BytesIO(z.read(n + ".shp")), dbf=io.BytesIO(z.read(n + ".dbf")))
    f = [x[0] for x in r.fields[1:]]
    for sr in r.iterShapeRecords():
        if sr.shape.points:
            yield dict(zip(f, sr.record)), shape(sr.shape.__geo_interface__)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--padus", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    tc = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(HERE, "crosswalk_tract_community.csv")))}
    counties = sorted({bx.cty(t) for t in tc})
    land = bx.land_tracts(counties)   # {tract: shapely polygon, degrees}
    tracts = sorted(t for t in tc if t in land)
    print(f"tracts {len(tc):,}, with land polygons {len(tracts):,}", flush=True)
    to5070 = pyproj.Transformer.from_crs("EPSG:4269", "EPSG:5070", always_xy=True)
    to_hi = pyproj.Transformer.from_crs("EPSG:4269", "ESRI:102007", always_xy=True)
    def proj(g, hi=False):
        tr = to_hi if hi else to5070
        return shapely.transform(g, lambda xy: np.column_stack(tr.transform(xy[:, 0], xy[:, 1])))
    back = pyproj.Transformer.from_crs("EPSG:5070", "EPSG:4269", always_xy=True)
    back_hi = pyproj.Transformer.from_crs("ESRI:102007", "EPSG:4269", always_xy=True)
    def unproj(g, hi=False):
        tr = back_hi if hi else back
        return shapely.transform(g, lambda xy: np.column_stack(tr.transform(xy[:, 0], xy[:, 1])))

    states = sorted({t[:2] for t in tracts})
    with ThreadPoolExecutor(6) as ex:
        lm_paths = dict(zip(states, ex.map(lambda s: bx.fetch(AREALM.format(s=s)), states)))
    mil = [(tidy(d.get("FULLNAME")), g) for d, g in shp_records(bx.fetch(MIL))]
    import pyogrio
    from shapely import from_wkb
    lay = pyogrio.list_layers(a.padus)[0][0]
    pad_crs = pyproj.CRS(pyogrio.read_info(a.padus, layer=lay)["crs"])
    to_pad = pyproj.Transformer.from_crs("EPSG:4269", pad_crs, always_xy=True)
    pad_to5070 = pyproj.Transformer.from_crs(pad_crs, "EPSG:5070", always_xy=True)
    pad_to_hi = pyproj.Transformer.from_crs(pad_crs, "ESRI:102007", always_xy=True)

    rows, feats = [], []
    for s in states:
        hi = s == "15"
        ts = [t for t in tracts if t[:2] == s]
        tg = {t: proj(land[t], hi) for t in ts}
        x0, y0, x1, y1 = shapely.total_bounds(shapely.GeometryCollection([land[t] for t in ts]).geoms)
        box = shapely.box(x0, y0, x1, y1)
        fs = []   # (class, name, geometry in metres)
        for d, g in shp_records(lm_paths[s]):
            c = MTFCC.get(d["MTFCC"])
            if c and g.intersects(box):
                fs.append((c, tidy(d.get("FULLNAME")), proj(shapely.make_valid(g), hi)))
        for n, g in mil:
            if g.intersects(box):
                fs.append(("military", n, proj(shapely.make_valid(g), hi)))
        bx_ = to_pad.transform_bounds(x0, y0, x1, y1)
        meta, _, geoms, fields = pyogrio.raw.read(a.padus, layer=lay, columns=["GAP_Sts", "Category", "Mang_Type", "Unit_Nm"], bbox=bx_, return_fids=True)
        col = dict(zip(list(meta["fields"]), fields))
        tr = pad_to_hi if hi else pad_to5070
        for gap, cat, mt, un, wkb in zip(col["GAP_Sts"], col["Category"], col["Mang_Type"], col["Unit_Nm"], geoms):
            if str(gap)[:1] in "1234" and cat not in ("Proclamation", "Easement", "Marine") and not (cat == "Other" and mt == "PVT") and un != "Private Private Land":
                g = shapely.make_valid(from_wkb(wkb))
                g = shapely.transform(g, lambda xy: np.column_stack(tr.transform(xy[:, 0], xy[:, 1])))
                fs.append(("military" if mt == "FED" and "Department of Defense" in str(un) else "park", str(un or ""), g))
        fs = [f for f in fs if not f[2].is_empty and f[2].area > 0]
        tree = STRtree([f[2] for f in fs])
        n_keep = 0
        for t in ts:
            g = tg[t]; la = g.area
            hits = [fs[i] for i in tree.query(g, predicate="intersects")]
            done = None; area = {}; top = (0.0, "", "")
            for c in CLASSES:
                parts = [shapely.intersection(f[2], g) for f in hits if f[0] == c]
                parts = [p for p in parts if not p.is_empty]
                if not parts:
                    area[c] = 0.0; continue
                u = shapely.union_all(parts)
                if done is not None:
                    u = u.difference(done)
                area[c] = u.area; done = u if done is None else shapely.union(done, u)
                for f in hits:
                    if f[0] == c and f[1]:
                        sh = shapely.intersection(f[2], g).area
                        if sh > top[0]:
                            top = (sh, c, f[1])
            tot = done.area if done is not None else 0.0
            rows.append({"tract_geoid": t, "land_m2": round(la), **{f"{c}_m2": round(area[c]) for c in CLASSES}, "nonres_m2": round(min(tot, la)),
                         "top_class": top[1], "top_name": top[2]})
        for c, n, g in fs:
            if g.area >= FEATURE_MIN_M2:
                feats.append((c, n, shapely.to_wkb(unproj(g.simplify(SIMPLIFY_M), hi)))); n_keep += 1
        print(f"  {s}: {len(ts):,} tracts, {len(fs):,} features ({n_keep:,} of 5 ha+ kept for the map)", flush=True)
    rows.sort(key=lambda r: r["tract_geoid"])
    with open(os.path.join(HERE, "tract_land_use.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    pickle.dump(feats, open(os.path.join(bx.CACHE, "land_use_features.pkl"), "wb"))
    L = sum(r["land_m2"] for r in rows)
    print(f"tract_land_use.csv: {len(rows):,} tracts; share of land: " + ", ".join(f"{c} {sum(r[c + '_m2'] for r in rows) / L:.1%}" for c in CLASSES)
          + f"; features for the map {len(feats):,}")


if __name__ == "__main__":
    main()
