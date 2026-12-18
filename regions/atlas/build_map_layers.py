"""Map detail for the Metro Viewer (docs/specs/layers.md, Interface; release 2.2): one file per covered metro area,
layers/<cbsa>.json, published as data/places/layers/<cbsa>.json and loaded when a detail layer is on.

  urban    Census 2020 urban areas (cartographic boundary file cb_2020_us_ua20_500k), clipped to the metro
  water    inland water: TIGER/Line 2020 AREAWATER of the metro's counties, bodies of WATER_MIN+ (lakes, reservoirs, wide
           rivers, bays), merged and clipped to the metro's land and water outline
  land     parks and institutional land (regions/pieces/build_land_use.py: TIGER AREALM, TIGER MIL, PAD-US 4.0) of
           LAND_MIN+ (20 ha), as {c: class, n: name}, simplified at LAND_SIMPLIFY; features of one class touching each
           other are not merged, so a park's name stays with it. In bundles of metros, layers/land-<nn>.json (the largest
           layer), loaded only when the viewer turns it on
  inst     the institutional part of land (every class but park), in the main file
  roads    TIGER/Line 2020 primary roads (S1100), merged per class: k i (interstate) or f (other freeway)
  rail     NTAD North American Rail Network main lines (NET M): k r (freight) or p (intercity or commuter service);
           NTAD National Transit Map routes: k s (subway, metro, monorail) or l (light rail, streetcar)
           (roads and rail are bundled in layers/lines-<nn>.json, loaded when either layer is on)
  airports [lon, lat, code, name, enplanements, cargo lb]: FAA CY2025 airports of the Infrastructure county file with
           AIR_MIN+ boardings or CARGO_MIN+ lb, at their FAA points
  ports    [name, tons, TEU, [[lon, lat], ...]]: USACE port areas of PORT_MIN+ short tons at their terminal points
           (infrastructure_ports.csv) or a point in the NTAD principal-port area
  centres  business centres: the dense ones (regions/metros/build_job_centres.py) and the local ones
           (regions/typologies/add_centres.py), typed by function and position (regions/typologies/layer_features.py):
           outlines {id, k: kind (cbd, major, centre, local), n, j: jobs, f: function, p: position, g: size grade,
           fl: flag, pr: payroll jobs removed} and points [lon, lat, id, kind, name, jobs, function, size grade]
  districts employment districts (regions/typologies/employment_districts.py): outlines {id, n, t: type, fa: family,
           j: jobs, g: size grade, km: land km2, po: port, s: {sector: share}, pr: payroll jobs removed, c: marker point}
Coordinates are rounded to 4 decimals (about 10 m) after simplifying (SIMPLIFY degrees, topology kept per feature).
usage: python3 build_map_layers.py --cache DIR [--out DIR] [--transport-only | --typologies-only]   (default out: layers/ next to this script)
"""
import argparse, collections, csv, io, json, os, pickle, re, sys, urllib.parse, zipfile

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


PRIMARYROADS = "https://www2.census.gov/geo/tiger/TIGER2020/PRIMARYROADS/tl_2020_us_primaryroads.zip"
NTAD = "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/"
NARN = NTAD + "NTAD_North_American_Rail_Network_Lines/FeatureServer/0"
NTM = NTAD + "NTAD_National_Transit_Map_Routes/FeatureServer/0"
PPORTS = NTAD + "NTAD_Hazard_Exposure_Principal_Ports/FeatureServer/0"
FAA = "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/US_Airport/FeatureServer/0"
AIR_MIN, CARGO_MIN, PORT_MIN = 10_000, 50_000_000, 1_000_000   # enplanements, all-cargo landed lbs, short tons
LINE_SIMPLIFY = 0.0003
TRANSIT = {"0": "l", "5": "l", "1": "s", "12": "s"}   # GTFS route types: tram/light rail, cable tram; subway/metro, monorail


def arcgis_box(url, where, fields, geom):
    """an ArcGIS layer query limited to a lon/lat envelope, cached like build_crosswalk.arcgis"""
    env = ",".join(f"{v:.3f}" for v in geom.bounds)

    def run():
        feats, off = [], 0
        while True:
            q = {"where": where, "outFields": fields, "outSR": 4326, "f": "geojson", "geometry": env, "inSR": 4326,
                 "geometryType": "esriGeometryEnvelope", "spatialRel": "esriSpatialRelIntersects", "resultOffset": off, "resultRecordCount": 1000}
            d = bx._open(url + "/query?" + urllib.parse.urlencode(q))
            fs = d.get("features", []); feats += fs
            if not fs or (len(fs) < 1000 and not d.get("exceededTransferLimit")):
                return feats
            off += len(fs)
    return bx.cached(url + where + fields + env, run, f"{url} where {where} in {env}") or []


def lines(gs, clip):
    """lines merged, clipped and simplified into one (Multi)LineString, or None"""
    if not gs:
        return None
    g = unary_union(gs).intersection(clip)
    parts = [x for x in getattr(g, "geoms", [g]) if x.geom_type in ("LineString", "MultiLineString")]
    if not parts:
        return None
    g = shapely.line_merge(unary_union(parts)).simplify(LINE_SIMPLIFY)
    return None if g.is_empty else g


def pkey(name):
    """a port name reduced to its distinctive words, for matching USACE names across sources"""
    w = re.sub(r"[^a-z ]", " ", name.lower().replace("&", " and ")).split()
    return frozenset(x for x in w if x not in {"port", "of", "the", "authority", "district", "harbor", "and", "regional", "county", "parish", "commission"} and len(x) > 2)


class Transport:
    """highways, rail lines, airports and seaports for one metro at a time (docs/specs/layers.md, Map detail)"""

    def __init__(self):
        self.roads = [(d.get("RTTYP", ""), g) for d, g in shp(bx.fetch(PRIMARYROADS))]
        self.road_tree = STRtree([g for _, g in self.roads])
        det = json.load(open(os.path.join(R, "pillars", "regroup", "infrastructure_detail.json")))
        self.air = [a for a in det["airports"] if (a[3] or 0) >= AIR_MIN or (a[4] or 0) >= CARGO_MIN]
        self.faa = {}
        need = sorted({a[0] for a in self.air})
        for i in range(0, len(need), 100):
            where = "IDENT IN (" + ",".join("'" + x.replace("'", "''") + "'" for x in need[i:i + 100]) + ")"
            for f in bx.arcgis(FAA, where=where, fields="IDENT,STATE"):
                if f.get("geometry"):
                    self.faa.setdefault(f["properties"]["IDENT"], f["geometry"]["coordinates"][:2])
        if len(self.faa) < 0.9 * len(need):   # the FAA layer sometimes answers with nothing under load
            raise SystemExit(f"FAA airport points: {len(self.faa)} of {len(need)} found; try again")
        self.ports = [p for p in det["ports"] if "(land port)" not in p[0] and p[2] >= PORT_MIN]
        self.terminals = collections.defaultdict(list)
        for r in csv.DictReader(open(os.path.join(R, "pillars", "infrastructure_ports.csv"))):
            self.terminals[r["port"]].append((float(r["lon"]), float(r["lat"])))
        self.pareas = [(pkey(f["properties"]["PRINCIPAL_PORT"]), shapely.make_valid(shape(f["geometry"])))
                       for f in bx.arcgis(PPORTS, fields="PRINCIPAL_PORT") if f.get("geometry")]

    def port_points(self, name, near):
        if self.terminals.get(name):
            return self.terminals[name]
        k = pkey(name)
        best = max(((len(k & pk) / max(len(k | pk), 1), g) for pk, g in self.pareas), key=lambda t: t[0], default=(0, None))
        if best[0] < 0.5:
            return []
        g = best[1].intersection(near)
        g = g if not g.is_empty else best[1]
        pt = g.representative_point()
        return [(pt.x, pt.y)]

    def metro(self, outline, counties):
        box = outline.buffer(0.02)
        R_ = collections.defaultdict(list)
        for i in self.road_tree.query(box, predicate="intersects"):
            t, g = self.roads[i]; R_["i" if t == "I" else "f"].append(g)
        roads = [{"type": "Feature", "properties": {"k": k}, "geometry": rnd(g)} for k in ("f", "i") if (g := lines(R_[k], box))]
        L = collections.defaultdict(list)
        for f in arcgis_box(NARN, "NET='M'", "PASSNGR", box):
            if f.get("geometry"):
                L["p" if f["properties"].get("PASSNGR") else "r"].append(shape(f["geometry"]))
        for f in arcgis_box(NTM, "route_type IN ('0','1','5','12')", "route_type", box):
            if f.get("geometry"):
                L[TRANSIT[f["properties"]["route_type"]]].append(shape(f["geometry"]))
        rail = [{"type": "Feature", "properties": {"k": k}, "geometry": rnd(g)} for k in ("r", "p", "l", "s") if (g := lines(L[k], box))]
        air = []
        for code, name, cf, enpl, cargo in self.air:
            ll = self.faa.get(code)
            if ll and (cf in counties or box.covers(shapely.Point(ll))) and outline.buffer(0.05).covers(shapely.Point(ll)):
                air.append([round(ll[0], 4), round(ll[1], 4), code, name, int(enpl or 0), int(cargo or 0)])
        ports = []
        for name, cs, tons, teu in self.ports:
            if not set(cs) & counties:
                continue
            pts = [p for p in self.port_points(name, box) if box.covers(shapely.Point(p))]
            if pts:
                ports.append([name, int(tons), int(teu or 0), [[round(x, 4), round(y, 4)] for x, y in pts]])
        return {"roads": {"type": "FeatureCollection", "features": roads}, "rail": {"type": "FeatureCollection", "features": rail}}, \
            sorted(air, key=lambda a: -a[4]), sorted(ports, key=lambda p: -p[1])


LAND_BUNDLE = 2_500_000   # land documents are packed into layers/land-<nn>.json bundles of about this many bytes, in CBSA order,
                          # to keep the app's file count down; each metro's main file names its bundle (land_file)


def split_land(feats):
    """(institutions, parks) as FeatureCollections"""
    fc = lambda fs: {"type": "FeatureCollection", "features": fs}  # noqa: E731
    return fc([f for f in feats if f["properties"]["c"] != "park"]), fc([f for f in feats if f["properties"]["c"] == "park"])


def bundle(out, prefix, docs, limit=LAND_BUNDLE):
    """docs: {cbsa: document}. Writes layers/<prefix>-<nn>.json bundles in CBSA order, adds <prefix>_file to each main
    file and removes the old bundles (and per-metro <cbsa>-<prefix>.json files)."""
    for fn in os.listdir(out):
        if fn.endswith(f"-{prefix}.json") or (fn.startswith(f"{prefix}-") and fn.endswith(".json")):
            os.remove(os.path.join(out, fn))
    bundles, cur, size = [], {}, 0
    for c in sorted(docs):
        n = len(json.dumps(docs[c], separators=(",", ":"), ensure_ascii=False).encode())
        if cur and size + n > limit:
            bundles.append(cur); cur, size = {}, 0
        cur[c] = docs[c]; size += n
    if cur:
        bundles.append(cur)
    for i, b in enumerate(bundles, 1):
        fn = f"{prefix}-{i:02d}.json"
        json.dump(b, open(os.path.join(out, fn), "w"), separators=(",", ":"), ensure_ascii=False)
        for c in b:
            p = os.path.join(out, f"{c}.json"); d = json.load(open(p)); d[f"{prefix}_file"] = fn
            json.dump(d, open(p, "w"), separators=(",", ":"), ensure_ascii=False)
    print(f"{prefix}: {len(docs)} metros in {len(bundles)} bundles")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--out", default=os.path.join(HERE, "layers"))
    ap.add_argument("--transport-only", action="store_true",
                    help="keep urban, water, land and centres from the existing files; add the transport layers and split institutions from parks")
    ap.add_argument("--typologies-only", action="store_true", help="keep everything else in the existing files; rewrite the centres and districts")
    a = ap.parse_args(); bx.CACHE = a.cache
    os.makedirs(a.out, exist_ok=True)
    sys.path.insert(0, os.path.join(R, "typologies")); import layer_features
    TY = layer_features.features(a.cache); bx.CACHE = a.cache
    if a.typologies_only:
        for f in sorted(os.listdir(a.out)):
            if not f[:5].isdigit(): continue
            p = os.path.join(a.out, f); out = json.load(open(p)); c = out["cbsa"]
            t = TY.get(c, {"centres": {"type": "FeatureCollection", "features": []}, "points": [], "districts": {"type": "FeatureCollection", "features": []}})
            out["centres"], out["points"], out["districts"] = t["centres"], t["points"], t["districts"]
            json.dump(out, open(p, "w"), separators=(",", ":"), ensure_ascii=False)
        print(f"centres and districts rewritten in {sum(1 for f in os.listdir(a.out) if f[:5].isdigit())} files:", sum(len(t['centres']['features']) for t in TY.values()),
              "centres,", sum(len(t['districts']['features']) for t in TY.values()), "districts")
        return
    mu = json.load(open(os.path.join(R, "metros", "metro_units.geojson")))["features"]
    outline, counties = collections.defaultdict(list), collections.defaultdict(set)
    for f in mu:
        outline[f["properties"]["cbsa"]].append(shapely.make_valid(shape(f["geometry"])))
        counties[f["properties"]["cbsa"]].update(bx.county_codes(f["properties"]["unit_id"][:5]))
    outline = {c: unary_union(gs) for c, gs in outline.items()}
    tr = Transport()
    if a.transport_only:
        land, lines_ = {}, {}
        for c in sorted(outline):
            p = os.path.join(a.out, f"{c}.json"); out = json.load(open(p))
            Lf = list(out.get("inst", {}).get("features", []))
            if out.get("land_file"):
                Lf += json.load(open(os.path.join(a.out, out.pop("land_file"))))[c]["features"]
            out["inst"], land[c] = split_land(Lf)
            lines_[c], out["airports"], out["ports"] = tr.metro(outline[c], counties[c])
            json.dump(out, open(p, "w"), separators=(",", ":"), ensure_ascii=False)
            print(f"  {c}: institutions {len(out['inst']['features'])}, parks {len(land[c]['features'])}, roads {len(lines_[c]['roads']['features'])}, "
                  f"rail {len(lines_[c]['rail']['features'])}, airports {len(out['airports'])}, ports {len(out['ports'])}", flush=True)
        bundle(a.out, "land", land); bundle(a.out, "lines", lines_)
        return
    ua = [(d.get("NAME20", ""), g) for d, g in shp(bx.fetch(UA))]
    ua_tree = STRtree([g for _, g in ua])
    feats = pickle.load(open(os.path.join(bx.CACHE, "land_use_features.pkl"), "rb"))
    lgeo = [shapely.from_wkb(w) for _, _, w in feats]
    l_tree = STRtree(lgeo)
    wcache = {}
    sizes, land, lines_ = {}, {}, {}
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
        out["inst"], land[c] = split_land(Lf)   # parks are bundled apart: loaded only when the layer is on
        lines_[c], out["airports"], out["ports"] = tr.metro(outline[c], counties[c])   # highways and rail bundled apart too
        # business centres and employment districts (regions/typologies/layer_features.py)
        t = TY.get(c, {"centres": {"type": "FeatureCollection", "features": []}, "points": [], "districts": {"type": "FeatureCollection", "features": []}})
        out["centres"], out["points"], out["districts"] = t["centres"], t["points"], t["districts"]; rows = t["points"]
        p = os.path.join(a.out, f"{c}.json")
        json.dump(out, open(p, "w"), separators=(",", ":"), ensure_ascii=False)
        sizes[c] = os.path.getsize(p) + len(json.dumps(land[c], separators=(",", ":"), ensure_ascii=False).encode())
        print(f"  {c}: urban {len(U)}, water {len(W)}, land {len(Lf)}, centres {len(rows)}; {sizes[c] / 1e6:.2f} MB", flush=True)
    bundle(a.out, "land", land); bundle(a.out, "lines", lines_)
    print(f"layers: {len(sizes)} metros, {sum(sizes.values()) / 1e6:.1f} MB in all, largest {max(sizes.values()) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
