"""Environment & Nature: county, atlas-unit and subarea files (docs/specs/context-expansion.md, stage 2; 2026-12-07).

A context view (described, never scored). Every field is a sum over 2020 census tracts (whole-county units equal their
county; pieces and subareas sum their tracts), except the air-quality and emissions fields, which are copied from the
Climate & Hazards files (data/pillars/climate) as built there:
  air and emissions (from climate)   aq_p, aqi_w, usg_w, aq_n, pm_w, pm_p, ghg, ghg_pwr, ghg_n, gen, gen_ren, gen_cf
  toxic releases                      tri_lb, tri_n: EPA Toxics Release Inventory 2024, on-site releases in pounds (forms
                                      reported in grams, dioxins, left out) and reporting facilities, by facility coordinates
  Superfund                           npl_n: EPA SEMS sites on the National Priorities List (final or proposed), by coordinates
  drinking water                      cws_pop, hbv_pop: residents served by active community water systems, and by systems
                                      with a health-based violation whose compliance period began in 2025 (EPA SDWIS). A
                                      system serving several counties counts its population equally in each; within a
                                      county, tracts take the county's figures by population (ACS 2020-24), so pieces carry
                                      their county's rate
  protected and public land           pad_km2, pad12_km2: PAD-US 4.0 (USGS, combined and flattened by GAP status, clipped to
                                      census boundaries): area in any GAP status 1-4, and in GAP 1-2 (managed for biodiversity);
                                      fee, easement, designation and agency-reported lands, without the file's private-land
                                      filler or Proclamation boundaries (outer boundaries that take in private inholdings)
  land cover (lower 48)               lc_km2 (land), lc_dev, lc_for, lc_wet, lc_ag, lc_open: Annual NLCD 2025 land cover,
                                      developed (21-24), forest (41-43), wetlands (90, 95), cropland and pasture (81, 82),
                                      shrub, grassland and barren (31, 52, 71); water (11) left out of land
  tree canopy (lower 48)              tcc_km2, tcc_base: USFS tree canopy cover 2025 (v2025-6): canopy area (cover x cell
                                      area) and the area measured
  area and residents                  area_km2 (raster cells inside the tract), pop (ACS 2020-24 tract population)
Rasters are read at a coarsened grid (land cover and PAD-US at 120 m, canopy at about 0.001 degree), and the tract
polygons (Census 2020 cartographic boundaries, clipped to the shoreline) are rasterized onto the same grid. Alaska and
Hawaii: PAD-US by polygon overlay in an equal-area projection; no land cover or canopy (the CONUS rasters).
Writes environment_counties.json and environment_units.json next to this script (published as data/pillars/environment/).
usage: python3 build_environment.py --cache DIR --pillars DIR --raw DIR
       (pillars: the published data/pillars, for the climate files; raw: the downloaded rasters and PAD-US file)
"""
import argparse, collections, csv, io, json, math, os, re, sys, time, urllib.request, zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
import build_crosswalk as bx  # noqa: E402

VERSION = "1.0"
UA = "EconomicAtlas-build/1.0"
EF = "https://data.epa.gov/efservice/"
TRI = EF + "downloads/tri/mv_tri_basic_download/2024_US/csv"
CB = "https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_tract_500k.zip"
COPY = ["aq_p", "aqi_w", "usg_w", "aq_n", "pm_w", "pm_p", "ghg", "ghg_pwr", "ghg_n", "gen", "gen_ren", "gen_cf"]
NEW = ["tri_lb", "tri_n", "npl_n", "cws_pop", "hbv_pop", "pad_km2", "pad12_km2", "lc_km2", "lc_dev", "lc_for", "lc_wet", "lc_ag",
       "lc_open", "tcc_km2", "tcc_base", "area_km2", "pop"]
F = COPY + NEW
NOT_ADD = {"aq_n"}   # distinct monitored counties: not a sum
LC = {"lc_dev": (21, 22, 23, 24), "lc_for": (41, 42, 43), "lc_wet": (90, 95), "lc_ag": (81, 82), "lc_open": (31, 52, 71)}
LAB = {
    "aq_p": "Residents in counties with an air-quality monitor (AQI weights)", "aqi_w": "Median AQI x residents (monitored counties)",
    "usg_w": "Unhealthy-for-sensitive-groups days x residents", "aq_n": "Counties with a monitor", "pm_w": "PM2.5 x residents (2021-22)",
    "pm_p": "Residents with modelled PM2.5", "ghg": "Large-facility direct emissions 2023, t CO2e (GHGRP)", "ghg_pwr": "of which power plants",
    "ghg_n": "GHGRP facilities", "gen": "Net generation 2025, MWh (EIA-923)", "gen_ren": "of which renewable", "gen_cf": "of which carbon-free",
    "tri_lb": "Toxic releases on site 2024, lb (EPA TRI)", "tri_n": "TRI reporting facilities 2024",
    "npl_n": "Superfund sites on the National Priorities List (final or proposed; EPA SEMS)",
    "cws_pop": "Residents served by community water systems (EPA SDWIS)",
    "hbv_pop": "Residents served by community water systems with a health-based violation beginning in 2025 (EPA SDWIS)",
    "pad_km2": "Protected and public land, km2 (PAD-US 4.0, GAP 1-4)", "pad12_km2": "Land managed for biodiversity, km2 (PAD-US GAP 1-2)",
    "lc_km2": "Land area measured by NLCD 2025, km2 (water left out; lower 48)", "lc_dev": "Developed land, km2 (NLCD 21-24)",
    "lc_for": "Forest, km2 (NLCD 41-43)", "lc_wet": "Wetlands, km2 (NLCD 90, 95)", "lc_ag": "Cropland and pasture, km2 (NLCD 81-82)",
    "lc_open": "Shrub, grassland and barren land, km2 (NLCD 31, 52, 71)", "tcc_km2": "Tree canopy, km2 (USFS TCC 2025)",
    "tcc_base": "Area measured for tree canopy, km2", "area_km2": "Tract area on the raster grid, km2", "pop": "Residents (ACS 2020-24)"}


def get(url, tries=5):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=900) as r:
                return r.read()
        except Exception:
            if t == tries - 1:
                raise
            time.sleep(2 ** t)


def ef_rows(q):
    """every row of an Envirofacts query (it returns at most 9,999 rows per request, whatever range is asked)"""
    out, n = [], 0
    while True:
        d = json.loads(get(f"{EF}{q}/{n}:{n + 4999}/JSON"))
        if not d:
            return out
        out += d; n += len(d)


# ---------------- tracts ----------------
def load_tracts():
    import shapefile
    from shapely.geometry import shape
    from shapely.validation import make_valid
    z = zipfile.ZipFile(bx.fetch(CB))
    r = shapefile.Reader(shp=io.BytesIO(z.read("cb_2020_us_tract_500k.shp")), dbf=io.BytesIO(z.read("cb_2020_us_tract_500k.dbf")))
    i = [f[0] for f in r.fields[1:]].index("GEOID"); out = {}
    for sr in r.iterShapeRecords():
        if sr.shape.points:
            out[sr.record[i]] = make_valid(shape(sr.shape.__geo_interface__))
    return out


def point_tracts(T, pts):
    """{key: tract} for {key: (lon, lat)}"""
    from shapely import points
    from shapely.strtree import STRtree
    ids = list(T); tree = STRtree([T[g] for g in ids]); out = {}
    keys = [k for k, v in pts.items() if v[0] is not None and v[1] is not None]
    P = points([pts[k] for k in keys])
    hit = tree.query(P, predicate="intersects")
    for pi, ti in zip(*hit):
        out.setdefault(keys[pi], ids[ti])
    miss = [k for k in keys if k not in out]
    if miss:   # just off the shoreline-clipped polygons: nearest tract
        nn = tree.nearest(points([pts[k] for k in miss]))
        for k, ti in zip(miss, nn):
            out[k] = ids[ti]
    return out


# ---------------- EPA tables ----------------
def tri():
    rows = list(csv.reader(io.StringIO(get(TRI).decode("utf-8", "ignore")))); h = [x.split(". ", 1)[-1] for x in rows[0]]
    I = {k: h.index(k) for k in ("TRIFD", "LATITUDE", "LONGITUDE", "ON-SITE RELEASE TOTAL", "UNIT OF MEASURE")}
    fac = {}
    for r in rows[1:]:
        if len(r) < len(h):
            continue
        f = fac.setdefault(r[I["TRIFD"]], [r[I["LONGITUDE"]], r[I["LATITUDE"]], 0.0])
        if r[I["UNIT OF MEASURE"]].strip().lower().startswith("pound"):
            try:
                f[2] += float(r[I["ON-SITE RELEASE TOTAL"]] or 0)
            except ValueError:
                pass
    return {k: [float(a) if a else None, float(b) if b else None, v] for k, (a, b, v) in fac.items()}


def npl():
    out = {}
    for st in ("F", "P"):
        for r in ef_rows(f"sems.envirofacts_site/npl_status_code/equals/{st}"):
            try:
                out[r["epa_id"]] = [float(r["primary_longitude_decimal_val"]), float(r["primary_latitude_decimal_val"]), r.get("fips_code")]
            except (TypeError, ValueError):
                out[r["epa_id"]] = [None, None, r.get("fips_code")]
    return out


def sdwis():
    sysp = {r["pwsid"]: r.get("population_served_count") or 0 for r in ef_rows("sdwis.water_system/pws_type_code/equals/CWS/and/pws_activity_code/equals/A")}
    cn = collections.defaultdict(set)
    for r in ef_rows("sdwis.geographic_area/pws_type_code/equals/CWS"):   # area types can be combined ("CN,CT"); counties comma-separated
        if r.get("county_served") and r["pwsid"] in sysp:
            st = r.get("state_served") or (r["pwsid"][:2] if r["pwsid"][:2].isalpha() else r.get("primacy_agency_code"))
            for c in r["county_served"].split(","):
                if c.strip():
                    cn[r["pwsid"]].add((st, c.strip()))
    hbv = sorted({r["pwsid"] for r in ef_rows("sdwis.violation/is_health_based_ind/equals/Y/and/pws_type_code/equals/CWS/and/compl_per_begin_date/greaterThan/2024-12-31")
                  if (r.get("compl_per_begin_date") or "") < "2026"})
    return {"pop": sysp, "counties": {k: sorted(v) for k, v in cn.items()}, "hbv": hbv}


# ---------------- rasters ----------------
def extracted(zpath, ext):
    """the first file with this extension in a downloaded zip, extracted next to it once"""
    z = zipfile.ZipFile(zpath); dst = os.path.splitext(zpath)[0]
    names = [n for n in z.namelist() if n.lower().rstrip("/").endswith(ext)]
    top = names[0].rstrip("/")
    if not os.path.exists(os.path.join(dst, top)):
        z.extractall(dst)
    return os.path.join(dst, top)


def raster_zonal(path, T, factor, kind):
    """Tract statistics on a coarsened raster grid: kind 'lc' -> {tract: Counter(class: cells)}, 'tcc' -> {tract: [sum, n]};
    with the cell area in km2."""
    import rasterio
    from rasterio.features import rasterize
    from rasterio.enums import Resampling
    from pyproj import Transformer
    from shapely.ops import transform as stransform
    from shapely.strtree import STRtree
    src = rasterio.open(path)
    W, H = src.width // factor, src.height // factor
    tr = src.transform * src.transform.scale(src.width / W, src.height / H)
    geo = src.crs.is_geographic
    if geo:
        G = T
    else:
        tf = Transformer.from_crs("EPSG:4269", src.crs, always_xy=True).transform
        G = {g: stransform(tf, p) for g, p in T.items()}
    ids = list(G); idx = {g: i + 1 for i, g in enumerate(ids)}; tree = STRtree([G[g] for g in ids])
    lat0 = None
    res = collections.defaultdict(collections.Counter) if kind == "lc" else collections.defaultdict(lambda: [0.0, 0])
    step = 512
    for r0 in range(0, H, step):
        h = min(step, H - r0)
        x0, y0 = tr * (0, r0); x1, y1 = tr * (W, r0 + h)
        from shapely.geometry import box
        cand = tree.query(box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        if not len(cand):
            continue
        st = tr * tr.translation(0, r0) if False else rasterio.Affine(tr.a, tr.b, tr.c, tr.d, tr.e, tr.f + tr.e * r0)
        zid = rasterize(((G[ids[i]], idx[ids[i]]) for i in cand), out_shape=(h, W), transform=st, fill=0, dtype="int32")
        if not zid.any():
            continue
        win = rasterio.windows.Window(0, r0 * factor, src.width, min(h * factor, src.height - r0 * factor))
        a = src.read(1, window=win, out_shape=(h, W), resampling=Resampling.nearest)
        m = zid > 0
        if kind == "lc":
            v = a[m].astype(np.int64); z = zid[m].astype(np.int64)
            ok = (v > 0) & (v < 255)
            bc = np.bincount(z[ok] * 256 + v[ok])
            for key in np.nonzero(bc)[0]:
                res[ids[key // 256 - 1]][int(key % 256)] += int(bc[key])
        else:
            v = a[m].astype(np.float64); z = zid[m]
            ok = v <= 100
            s = np.bincount(z[ok], weights=v[ok]); n = np.bincount(z[ok])
            for key in np.nonzero(n)[0]:
                rr = res[ids[key - 1]]; rr[0] += s[key]; rr[1] += int(n[key])
    if geo:   # cell area varies with latitude: km2 per cell at each tract's centroid
        cell = {g: abs(tr.a * tr.e) * (111.32 ** 2) * math.cos(math.radians(T[g].centroid.y)) for g in res}
    else:
        cell = {g: abs(tr.a * tr.e) / 1e6 for g in res}
    return res, cell


def load_padus(gdb):
    """PAD-US 4.0 flattened polygons (shapely, in their Albers CRS) and GAP status codes 1-4"""
    import pyogrio
    from shapely import from_wkb
    lay = pyogrio.list_layers(gdb)[0][0]
    meta, fids, geoms, fields = pyogrio.raw.read(gdb, layer=lay, columns=["GAP_Sts", "Category", "Mang_Type", "Unit_Nm"], return_fids=True)
    col = dict(zip(list(meta["fields"]), fields)); gap, cat, mt, un = col["GAP_Sts"], col["Category"], col["Mang_Type"], col["Unit_Nm"]   # read in file order
    # the flattened file fills the rest of the country with "Private Private Land" (Category Other, PVT), and Proclamation
    # boundaries (national forest and other outer boundaries) take in private inholdings: both are left out
    code = np.array([int(str(g)[0]) if str(g)[:1] in "1234" and c != "Proclamation" and not (c == "Other" and m == "PVT") and u != "Private Private Land" else 0
                     for g, c, m, u in zip(gap, cat, mt, un)], dtype=np.uint8)
    return from_wkb(geoms), code, meta["crs"]


def padus_conus(PAD, T, grid):
    """PAD-US polygons rasterized on the land-cover grid (Albers): {tract: Counter(gap: cells)} and cell km2."""
    import rasterio
    from rasterio.features import rasterize
    from shapely.strtree import STRtree
    from shapely.geometry import box
    from pyproj import Transformer
    from shapely.ops import transform as stransform
    P, code, crs = PAD; tr, W, H, gcrs = grid
    tf = Transformer.from_crs("EPSG:4269", gcrs, always_xy=True).transform
    G = {g: stransform(tf, p) for g, p in T.items()}
    ids = list(G); idx = {g: i + 1 for i, g in enumerate(ids)}; ttree = STRtree([G[g] for g in ids])
    ptree = STRtree(P)   # PAD-US's USGS Albers and the grid's Albers share the projection; datums differ by about a metre
    res = collections.defaultdict(collections.Counter); step = 512
    for r0 in range(0, H, step):
        h = min(step, H - r0)
        x0, y0 = tr * (0, r0); x1, y1 = tr * (W, r0 + h); bb = box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        ct = ttree.query(bb); cp = ptree.query(bb)
        if not len(ct) or not len(cp):
            continue
        st = rasterio.Affine(tr.a, tr.b, tr.c, tr.d, tr.e, tr.f + tr.e * r0)
        zid = rasterize(((G[ids[i]], idx[ids[i]]) for i in ct), out_shape=(h, W), transform=st, fill=0, dtype="int32")
        # GAP 1 drawn last so the strictest status wins where flattened polygons touch on the coarse grid
        pg = rasterize(((P[i], int(code[i])) for i in sorted(cp, key=lambda i: -int(code[i])) if code[i] > 0), out_shape=(h, W), transform=st, fill=0, dtype="uint8")
        m = (zid > 0) & (pg > 0)
        if m.any():
            bc = np.bincount(zid[m].astype(np.int64) * 8 + pg[m])
            for key in np.nonzero(bc)[0]:
                res[ids[key // 8 - 1]][int(key % 8)] += int(bc[key])
    return res, abs(tr.a * tr.e) / 1e6


def padus_overlay(PAD, T, states):
    """Alaska and Hawaii: PAD-US polygons intersected with tract polygons in an equal-area projection (km2 by GAP)."""
    import shapely
    from shapely.strtree import STRtree
    from shapely.geometry import box
    from pyproj import Transformer
    from shapely.ops import transform as stransform
    P, code, crs = PAD; ptree = STRtree(P); res = collections.defaultdict(collections.Counter); area = {}
    for st, epsg in states.items():
        G = {g: p for g, p in T.items() if g[:2] == st}
        if not G:
            continue
        tf = Transformer.from_crs("EPSG:4269", epsg, always_xy=True).transform
        tb = Transformer.from_crs("EPSG:4269", crs, always_xy=True).transform
        tp = Transformer.from_crs(crs, epsg, always_xy=True).transform
        GG = {g: stransform(tf, p) for g, p in G.items()}
        # each tract projected on its own: the Aleutians cross the 180th meridian, so one lon/lat envelope would not cover Alaska
        b = shapely.bounds([stransform(tb, p) for p in G.values()]); bb = box(b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max())
        cand = ptree.query(bb); PP = [shapely.make_valid(stransform(tp, P[i])) for i in cand]; cc = [int(code[i]) for i in cand]
        t2 = STRtree(PP)
        for g, tg in GG.items():
            area[g] = tg.area / 1e6
            for j in t2.query(tg):
                if cc[j] > 0:
                    a = tg.intersection(PP[j]).area / 1e6
                    if a > 0:
                        res[g][cc[j]] += a
    return res, area


# ---------------- main ----------------
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True); ap.add_argument("--raw", required=True)
    ap.add_argument("--skip-rasters", action="store_true")
    a = ap.parse_args(); bx.CACHE = a.cache
    import build_keys as bk
    xw = list(csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))))
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in xw}; t_cty = {r["tract_geoid"]: r["county_fips"] for r in xw}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    print("tracts...", flush=True); T = {g: p for g, p in load_tracts().items() if g in t_unit}
    tv = collections.defaultdict(lambda: collections.defaultdict(float))
    pop = {g: (d.get("B01001_001") or 0.0) for g, d in bk.acs_table("B01001", set(t_unit)).items()}
    for g, p in pop.items():
        tv[g]["pop"] = p
    # TRI
    fac = bx.cached("environment tri 2024 facilities v1", tri, "EPA TRI 2024 basic data file")
    loc = point_tracts(T, {k: (v[0], v[1]) for k, v in fac.items()})
    for k, g in loc.items():
        tv[g]["tri_lb"] += fac[k][2]; tv[g]["tri_n"] += 1
    print(f"TRI: {len(fac):,} facilities, {len(loc):,} placed, {sum(v[2] for v in fac.values()) / 1e9:.2f}B lb", flush=True)
    # Superfund
    sites = bx.cached("environment npl sites v2", npl, "EPA SEMS NPL sites")
    loc = point_tracts(T, {k: (v[0], v[1]) for k, v in sites.items()})
    for k, g in loc.items():
        tv[g]["npl_n"] += 1
    print(f"NPL: {len(sites):,} sites, {len(loc):,} placed", flush=True)
    # drinking water: county figures spread to tracts by population
    w = bx.cached("environment sdwis 2025 v3", sdwis, "EPA SDWIS community water systems and health-based violations")
    gz = json.load(open(os.path.join(a.pillars, "..", "geo", "crosswalk.json")))["counties"]
    norm = lambda s: re.sub(r"[^A-Z]", "", s.upper().replace("SAINT", "ST").replace(" COUNTY", "").replace(" PARISH", "").replace(" BOROUGH", "").replace(" CITY AND", ""))
    ab = {v: k for k, v in __import__("build_extraction").USPS.items()}
    byname = {(ab.get(v[1]), norm(v[0])): c for c, v in gz.items()}
    cty_c, cty_h, unm = collections.Counter(), collections.Counter(), 0
    hb = set(w["hbv"])
    for pws, cs in w["counties"].items():
        fs = [byname.get((st, norm(n))) for st, n in cs]; fs = [f for f in fs if f]
        if not fs:
            unm += 1; continue
        p = w["pop"].get(pws, 0) / len(fs)
        for f in fs:
            cty_c[f] += p
            if pws in hb:
                cty_h[f] += p
    cpop = collections.Counter()
    for g, p in pop.items():
        cpop[t_cty[g]] += p
    for g, p in pop.items():
        c = t_cty[g]
        if cpop[c] > 0:
            tv[g]["cws_pop"] = cty_c[c] * p / cpop[c]; tv[g]["hbv_pop"] = cty_h[c] * p / cpop[c]
    print(f"SDWIS: {len(w['pop']):,} systems, {len(hb):,} with a 2025 health-based violation; {unm:,} without a matched county; "
          f"served {sum(cty_c.values()) / 1e6:.0f}M, in violation {sum(cty_h.values()) / 1e6:.1f}M", flush=True)
    # rasters
    if not a.skip_rasters:
        L48 = {g: p for g, p in T.items() if g[:2] not in ("02", "15", "72")}
        lc_tif = extracted(os.path.join(a.raw, "nlcd_lc_2025.zip"), ".tif")
        print("land cover...", flush=True)
        lc, cell = raster_zonal(lc_tif, L48, 4, "lc")
        for g, cnt in lc.items():
            k = cell[g]; tot = sum(cnt.values()); water = cnt.get(11, 0)
            tv[g]["area_km2"] = tot * k; tv[g]["lc_km2"] = (tot - water) * k
            for f, cls in LC.items():
                tv[g][f] = sum(cnt.get(c, 0) for c in cls) * k
        import rasterio
        src = rasterio.open(lc_tif); Wg, Hg = src.width // 4, src.height // 4
        grid = (src.transform * src.transform.scale(src.width / Wg, src.height / Hg), Wg, Hg, src.crs)
        print("tree canopy...", flush=True)
        tc, tcell = raster_zonal(extracted(os.path.join(a.raw, "tcc_2025.zip"), ".tif"), L48, 4, "tcc")
        for g, (s_, n) in tc.items():
            tv[g]["tcc_km2"] = s_ / 100.0 * tcell[g]; tv[g]["tcc_base"] = n * tcell[g]
        print("PAD-US...", flush=True)
        PAD = load_padus(extracted(os.path.join(a.raw, "padus_gap.zip"), ".gdb"))
        pd_, pcell = padus_conus(PAD, L48, grid)
        for g, cnt in pd_.items():
            tv[g]["pad_km2"] = sum(cnt.values()) * pcell; tv[g]["pad12_km2"] = (cnt.get(1, 0) + cnt.get(2, 0)) * pcell
        ov, oarea = padus_overlay(PAD, T, {"02": "EPSG:3338", "15": "ESRI:102007"})
        for g, ar in oarea.items():
            tv[g]["area_km2"] = ar
        for g, cnt in ov.items():
            tv[g]["pad_km2"] = sum(cnt.values()); tv[g]["pad12_km2"] = cnt.get(1, 0) + cnt.get(2, 0)
    # sums
    C, U, SA = (collections.defaultdict(lambda: collections.defaultdict(float)) for _ in range(3))
    for g, d in tv.items():
        if g not in t_unit:
            continue
        for f, v in d.items():
            C[t_cty[g]][f] += v; U[t_unit[g]][f] += v
            if t_sa.get(g):
                SA[t_sa[g]][f] += v
    cl_c = json.load(open(os.path.join(a.pillars, "climate", "counties.json"))); cl_u = json.load(open(os.path.join(a.pillars, "climate", "units.json")))
    CF = cl_c["fields"]
    rnd = lambda x: None if x is None else round(x, 3 if abs(x) >= 1 else 8)

    def row(new, clrow):
        cr = dict(zip(CF, clrow)) if clrow else {}
        return [rnd(cr.get(f)) if f in COPY else rnd(new.get(f, 0.0)) for f in F]
    crows = {c: row(C.get(c, {}), r) for c, r in cl_c["rows"].items()}
    urows = {}
    for k, r in cl_u["rows"].items():
        urows[k] = crows[k] if k in crows else row(U.get(k, {}), r)
    # subareas: their tracts' sums; the copied air and emissions fields from the parent (whole county or piece) by population
    par = json.load(open(os.path.join(a.pillars, "..", "geo", "subareas.json")))["subareas"]
    srows = {}
    for p_, ss in par.items():
        if p_ not in urows:
            continue
        prow = dict(zip(F, urows[p_])); ps = sum(SA.get(x, {}).get("pop", 0.0) for x in ss)
        for x in ss:
            fr = SA.get(x, {}).get("pop", 0.0) / ps if ps > 0 else 1.0 / len(ss)
            srows[x] = [rnd((prow[f] or 0) * fr) if f in COPY and f != "aq_n" else (prow["aq_n"] if f == "aq_n" else rnd(SA.get(x, {}).get(f, 0.0))) for f in F]
    tot = {f: sum((r[i] or 0) for r in crows.values()) for i, f in enumerate(F) if f not in NOT_ADD}
    add = [f for f in F if f not in NOT_ADD]
    cf = {"view": "environment", "version": VERSION, "unit": "county", "fields": F, "field_labels": LAB, "additive": add, "totals": tot,
          "notes": __doc__.split("\n\n")[0], "rows": crows}
    uf = {"view": "environment", "version": VERSION + " (atlas units)", "unit": "atlas unit: whole counties as their county row; pieces and subareas sum their tracts (air and emissions as Climate & Hazards builds them)",
          "fields": F, "field_labels": LAB, "additive": add, "totals": tot, "rows": urows, "subareas": srows}
    json.dump(cf, open(os.path.join(HERE, "environment_counties.json"), "w"), separators=(",", ":"))
    json.dump(uf, open(os.path.join(HERE, "environment_units.json"), "w"), separators=(",", ":"))
    print(f"environment: {len(crows):,} counties, {len(urows):,} units, {len(srows):,} subareas; totals " +
          ", ".join(f"{f} {tot[f]:,.0f}" for f in ("tri_lb", "tri_n", "npl_n", "cws_pop", "hbv_pop", "pad_km2", "pad12_km2", "lc_km2", "lc_for", "tcc_km2", "pop")))


if __name__ == "__main__":
    main()
