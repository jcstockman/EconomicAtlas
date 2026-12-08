"""Map detail for the Metro Viewer (docs/specs/layers.md, Interface; release 2.2): one file per covered metro area,
layers/<cbsa>.json, published as data/places/layers/<cbsa>.json and loaded when the metro is opened.

  urban    Census 2020 urban areas (cartographic boundary file cb_2020_us_ua20_500k), clipped to the metro
  water    inland water: TIGER/Line 2020 AREAWATER of the metro's counties, bodies of WATER_MIN+ (lakes, reservoirs, wide
           rivers, bays), merged and clipped to the metro's land and water outline
  land     parks and institutional land (regions/pieces/build_land_use.py: TIGER AREALM, TIGER MIL, PAD-US 4.0) of
           LAND_MIN+ (20 ha), as {c: class, n: name}, simplified at LAND_SIMPLIFY; features of one class touching each
           other are not merged, so a park's name stays with it. In bundles of metros, layers/land-<nn>.json (the largest
           layer), loaded only when the viewer turns it on
  centres  business centres (regions/metros/build_job_centres.py): outlines {id, k: kind, n: name, j: jobs} and points
           [lon, lat, id, kind, name, jobs] at their job-weighted centres
Coordinates are rounded to 4 decimals (about 10 m) after simplifying (SIMPLIFY degrees, topology kept per feature).
usage: python3 build_map_layers.py --cache DIR [--out DIR] [--bundle-only]   (default out: layers/ next to this script)
"""
import argparse, collections, csv, io, json, os, pickle, sys, zipfile

import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

UA = "https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_ua20_500k.zip"
AREAWATER = "https://www2.census.gov/geo/tiger/TIGER2020/AREAWATER/tl_2020_{c}_areawater.zip"
WATER_MIN, LAND_MIN, SIMPLIFY, LAND_SIMPLIFY = 250_000, 200_000, 0.0003, 0.0004   # m2, m2, degrees, degrees


def m2(g):   # rough area in m2 of a lon/lat geometry
    import math
    c = g.centroid
    return g.area * (111_320 ** 2) * math.cos(math.radians(c.y)) if not g.is_empty else 0.0


def shp(path, keep=None):
    import shapefile
    z = zipfile.ZipFile(path); n = [x for x in z.namelist() if x.endswith(".shp")][0][:-4]
    r = shapefile.Reader(shp=io.BytesIO(z.read(n + ".shp")), dbf=io.BytesIO(z.read(n + ".dbf")))
    f = [x[0] for x in r.fields[1:]]
    for sr in r.iterShapeRecords():
        if sr.shape.points:
            yield dict(zip(f, sr.record)), shapely.make_valid(shape(sr.shape.__geo_interface__))


def rnd(geom):
    return json.loads(json.dumps(mapping(geom)), parse_float=lambda x: round(float(x), 4))


def polys(g):
    """only the polygonal parts (clipping can leave lines and points)"""
    if g.is_empty:
        return g
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    parts = [p for p in getattr(g, "geoms", []) if p.geom_type in ("Polygon", "MultiPolygon")]
    return unary_union(parts) if parts else shapely.Polygon()


LAND_BUNDLE = 2_500_000   # land documents are packed into layers/land-<nn>.json bundles of about this many bytes, in CBSA order,
                          # to keep the app's file count down; each metro's main file names its bundle (land_file)


def bundle_land(out, land):
    """land: {cbsa: land FeatureCollection}. Writes the bundles, adds land_file to each main file, removes old per-metro files."""
    for fn in os.listdir(out):
        if fn.endswith("-land.json") or (fn.startswith("land-") and fn.endswith(".json")):
            os.remove(os.path.join(out, fn))
    bundles, cur, size = [], {}, 0
    for c in sorted(land):
        n = len(json.dumps(land[c], separators=(",", ":"), ensure_ascii=False).encode())
        if cur and size + n > LAND_BUNDLE:
            bundles.append(cur); cur, size = {}, 0
        cur[c] = land[c]; size += n
    if cur:
        bundles.append(cur)
    for i, b in enumerate(bundles, 1):
        fn = f"land-{i:02d}.json"
        json.dump(b, open(os.path.join(out, fn), "w"), separators=(",", ":"), ensure_ascii=False)
        for c in b:
            p = os.path.join(out, f"{c}.json"); d = json.load(open(p)); d["land_file"] = fn
            json.dump(d, open(p, "w"), separators=(",", ":"), ensure_ascii=False)
    print(f"land: {len(land)} metros in {len(bundles)} bundles")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--out", default=os.path.join(HERE, "layers"))
    ap.add_argument("--bundle-only", action="store_true", help="only repack existing per-metro <cbsa>-land.json files into bundles")
    a = ap.parse_args(); bx.CACHE = a.cache
    os.makedirs(a.out, exist_ok=True)
    if a.bundle_only:
        land = {fn[:-10]: json.load(open(os.path.join(a.out, fn)))["land"] for fn in os.listdir(a.out) if fn.endswith("-land.json")}
        bundle_land(a.out, land); return
    mu = json.load(open(os.path.join(R, "metros", "metro_units.geojson")))["features"]
    outline, counties = collections.defaultdict(list), collections.defaultdict(set)
    for f in mu:
        outline[f["properties"]["cbsa"]].append(shapely.make_valid(shape(f["geometry"])))
        counties[f["properties"]["cbsa"]].update(bx.county_codes(f["properties"]["unit_id"][:5]))
    outline = {c: unary_union(gs) for c, gs in outline.items()}
    ua = [(d.get("NAME20", ""), g) for d, g in shp(bx.fetch(UA))]
    ua_tree = STRtree([g for _, g in ua])
    feats = pickle.load(open(os.path.join(bx.CACHE, "land_use_features.pkl"), "rb"))
    lgeo = [shapely.from_wkb(w) for _, _, w in feats]
    l_tree = STRtree(lgeo)
    jc = list(csv.DictReader(open(os.path.join(R, "metros", "job_centres.csv"))))
    jg = {f["properties"]["centre_id"]: f for f in json.load(open(os.path.join(R, "metros", "job_centres.geojson")))["features"]}
    wcache = {}
    sizes, land = {}, {}
    for c in sorted(outline):
        box = outline[c].buffer(0.01)
        out = {"cbsa": c}
        # urban areas
        U = []
        for i in ua_tree.query(box, predicate="intersects"):
            n, g = ua[i]
            g = polys(g.intersection(outline[c])).simplify(SIMPLIFY)
            if not g.is_empty and m2(g) > 1e6:
                U.append({"type": "Feature", "properties": {"n": n}, "geometry": rnd(g)})
        out["urban"] = {"type": "FeatureCollection", "features": U}
        # inland water
        ws = []
        for cf in sorted(counties[c]):
            if cf.startswith("72"):
                continue
            if cf not in wcache:
                try:
                    wcache[cf] = [g for _, g in shp(bx.fetch(AREAWATER.format(c=cf))) if m2(g) >= WATER_MIN]
                except Exception:
                    wcache[cf] = []
            ws += wcache[cf]
        W = []
        if ws:
            g = polys(unary_union(ws).intersection(box)).simplify(SIMPLIFY)
            for p in getattr(g, "geoms", [g]):
                if not p.is_empty and m2(p) >= WATER_MIN:
                    W.append(p)
        out["water"] = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": rnd(unary_union(W))}] if W else []}
        # parks and institutional land
        Lf = []
        for i in sorted(l_tree.query(outline[c], predicate="intersects")):
            cls, n, _ = feats[i]
            g = polys(lgeo[i].intersection(outline[c])).simplify(LAND_SIMPLIFY)
            if not g.is_empty and m2(g) >= LAND_MIN:
                Lf.append({"type": "Feature", "properties": {"c": cls, "n": n}, "geometry": rnd(g)})
        land[c] = {"type": "FeatureCollection", "features": Lf}   # bundled apart: loaded only when the layer is on
        # business centres
        rows = [r for r in jc if r["cbsa"] == c]
        out["centres"] = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"id": r["centre_id"], "k": r["kind"], "n": r["name"], "j": int(r["jobs"])},
                                                                       "geometry": jg[r["centre_id"]]["geometry"]} for r in rows]}
        out["points"] = [[float(r["lon"]), float(r["lat"]), r["centre_id"], r["kind"], r["name"], int(r["jobs"])] for r in rows]
        p = os.path.join(a.out, f"{c}.json")
        json.dump(out, open(p, "w"), separators=(",", ":"), ensure_ascii=False)
        sizes[c] = os.path.getsize(p) + len(json.dumps(land[c], separators=(",", ":"), ensure_ascii=False).encode())
        print(f"  {c}: urban {len(U)}, water {len(W)}, land {len(Lf)}, centres {len(rows)}; {sizes[c] / 1e6:.2f} MB", flush=True)
    bundle_land(a.out, land)
    print(f"layers: {len(sizes)} metros, {sum(sizes.values()) / 1e6:.1f} MB in all, largest {max(sizes.values()) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
