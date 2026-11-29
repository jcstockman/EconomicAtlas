"""Climate & Environment on atlas units (docs/specs/layers.md, Pillars on atlas units).

The third pillar rebuilt on atlas units (Context layer: the hazards, climate and emissions of each place, shown, not
ranked). Whole-county units keep the county's published row (data/pillars/climate/counties.json). The pieces of the 55
split counties take each county value x the piece's share of the county, from the source that measures the field below
the county:
  hazards (FEMA National Risk Index, December 2025, census tracts; the county figures are the sums of the same tracts)
    eal, eal_<hazard>          expected annual loss, total and by hazard (EAL_VALT, <H>_EALT)
    bval                       building and agriculture value (BUILDVALUE + AGRIVALUE)
    risk_w, sovi_w, resl_w     by tract population: the scores are national percentiles of counties, so a piece takes its
                               county's (tract percentiles are on another scale and could not add back to the county's)
    nri_p                      tract population
  flood insurance (no sub-county source; labelled proxies)
    sfha_str, nfip_sfha, nfip  NRI expected annual loss from inland and coastal flooding (IFLD_EALT + CFLD_EALT; the
                               NRI flood exposure fields cover almost every building, so they cannot mark the floodplain)
    res_str                    housing units, ACS tract sums (Housing on atlas units, hu)
  climate (NOAA nClimGrid-monthly, 5 km grid, sampled at the 2020 tract centres of population)
    jul_w, jan_w, warm_w       the county's value plus the piece's difference from the county on the grid (additive):
                               July mean maximum and January mean minimum 1991-2020; 2016-25 mean less 1991-2020
    pcp_w, cdd_w, hdd_w        the county's value x the piece's ratio to the county on the grid: annual precipitation
                               1991-2020; degree days from the monthly normals with daily means spread normally (sd 6 F)
    cl_p, dd_p, warm_p         tract population (NRI)
    Hawaii is not on the grid: Honolulu's pieces keep the county's climate.
  air quality (EPA reports the AQI by county): aq_p, aqi_w, usg_w, aq_n by tract population, so pieces carry the county's AQI
  facilities, placed by their coordinates in the piece polygons (a facility just outside them goes to the nearest piece of
  the county it reports):
    ghg, ghg_pwr, ghg_n        EPA GHGRP 2023 direct point emitters: total direct emissions, power plants, facilities
    gen, gen_ren, gen_cf       EIA-923 2025 net generation by plant (EIA-860 2025 coordinates), in three parts each
                               placed by its own plants: renewable (solar, wind, hydro, geothermal, wood, waste, other
                               renewables), nuclear (carbon-free = renewable + nuclear) and the rest (all = the three)
    A county whose placed facilities add to nothing while its value is positive shares it by population (recorded).
Pieces add up exactly to their county in every field. Puerto Rico is left out, as in the county file.
Disaster declarations (data/pillars/climate/declarations.json) are made for whole counties: a piece takes its county's.
Writes climate_units.json next to this script (published as data/pillars/climate/units.json).
usage: python3 build_climate_units.py --cache DIR --pillars DIR
needs numpy, shapely and openpyxl; h5py, fsspec and aiohttp read the grid the first time (it is then cached).
"""
import argparse, collections, csv, hashlib, io, json, math, os, re, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

NRI = "https://services.arcgis.com/XG15cJAlne2vxtgt/arcgis/rest/services/National_Risk_Index_Census_Tracts/FeatureServer/0"
HZ = ["avln", "cfld", "cwav", "drgt", "erqk", "hail", "hwav", "hrcn", "istm", "lnds", "ltng", "ifld", "swnd", "trnd", "tsun",
      "vlcn", "wfir", "wntw"]
NRI_F = ["TRACTFIPS", "STCOFIPS", "STATEABBRV", "POPULATION", "BUILDVALUE", "AGRIVALUE", "RISK_SCORE", "SOVI_SCORE",
         "RESL_SCORE", "EAL_VALT", "IFLD_EXPB", "CFLD_EXPB", "NRI_VER"] + [h.upper() + "_EALT" for h in HZ]
CENPOP = "https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt"
GHGRP = "https://www.epa.gov/system/files/other-files/2024-10/2023_data_summary_spreadsheets.zip"
EIA923 = "https://www.eia.gov/electricity/data/eia923/xls/f923_2025.zip"
EIA860 = "https://www.eia.gov/electricity/data/eia860/xls/eia8602025.zip"
NCLIM = "https://www.ncei.noaa.gov/data/nclimgrid-monthly/access/nclimgrid_%s.nc"
REN = {"SUN", "WND", "HYC", "GEO", "WWW", "MLG", "ORW"}   # EIA MER fuel codes counted as renewable
SD_F = 6.0          # spread of daily mean temperatures around the monthly mean, F (for degree days)
DAYS = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def nclimgrid(cache):
    """The grids Climate needs from nClimGrid-monthly, read by range requests (one month per chunk) and cached:
    tavg monthly normals 1991-2020, tmax July and tmin January normals, annual precipitation normal, tavg 2016-25 mean."""
    import numpy as np
    p = os.path.join(cache, "nclimgrid_climate_1991_2020.npz")
    if not os.path.exists(p):
        import fsspec, h5py
        fs = fsspec.filesystem("https", client_kwargs={"trust_env": True})
        idx = lambda y, m: (y - 1895) * 12 + m - 1

        def mean_of(var, months):
            with fs.open(NCLIM % var, block_size=2 ** 21) as f:
                h = h5py.File(f, "r"); d = h[var]; acc = None
                for (y, m) in months:
                    for t in range(6):
                        try:
                            a = d[idx(y, m)]; break
                        except Exception:
                            if t == 5:
                                raise
                            time.sleep(2 ** t)
                    acc = a.astype("f8") if acc is None else acc + a
                return acc / len(months), h["lat"][:], h["lon"][:]
        N = range(1991, 2021); res = {}
        for m in range(1, 13):
            res[f"tavg_n{m:02d}"], lat, lon = mean_of("tavg", [(y, m) for y in N])
        res["tavg_1625"] = mean_of("tavg", [(y, m) for y in range(2016, 2026) for m in range(1, 13)])[0]
        res["tmax_n07"] = mean_of("tmax", [(y, 7) for y in N])[0]
        res["tmin_n01"] = mean_of("tmin", [(y, 1) for y in N])[0]
        res["prcp_ann"] = mean_of("prcp", [(y, m) for y in N for m in range(1, 13)])[0] * 12
        np.savez_compressed(p, lat=lat, lon=lon, **res)
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    bx._use("file", os.path.basename(p), "nClimGrid-monthly (NOAA NCEI) " + NCLIM % "{tavg,tmax,tmin,prcp}", h)
    return dict(np.load(p))


def degree_days(tc):
    """Annual cooling and heating degree days (65 F) from 12 monthly mean temperatures (C), daily means ~ Normal(mean, SD_F)."""
    phi = lambda z: math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
    cdd = hdd = 0.0
    for m, t in enumerate(tc):
        f = t * 1.8 + 32
        z = (f - 65) / SD_F
        cdd += DAYS[m] * (SD_F * phi(z) + (f - 65) * Phi(z))
        hdd += DAYS[m] * (SD_F * phi(-z) + (65 - f) * Phi(-z))
    return cdd, hdd


def norm_county(s):
    s = s.lower().replace("&", "and")
    s = re.sub(r"\b(county|parish|borough|city and borough|census area|municipality|planning region)\b", "", s)
    return re.sub(r"[^a-z]", "", s)


def xlsx_rows(path_or_buf, sheet, key):
    import openpyxl
    ws = openpyxl.load_workbook(path_or_buf, read_only=True)[sheet]
    head = None
    for r in ws.iter_rows(values_only=True):
        if head is None:
            if r and key in r:
                head = [str(x).replace("\n", " ").strip() if x is not None else "" for x in r]
            continue
        yield dict(zip(head, r))


def zmember(zpath, pattern):
    z = zipfile.ZipFile(zpath)
    n = next(n for n in z.namelist() if re.search(pattern, n))
    return io.BytesIO(z.read(n))


def num(x):
    try:
        v = float(x)
        return 0.0 if math.isnan(v) else v
    except (TypeError, ValueError):
        return 0.0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    import numpy as np

    cl = json.load(open(os.path.join(a.pillars, "climate", "counties.json")))
    fields = cl["fields"]; FI = {f: i for i, f in enumerate(fields)}
    units = [u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"]
    pieces = collections.defaultdict(list)
    for u in units:
        if u["unit_type"] == "piece":
            pieces[u["county_fips"]].append(u["unit_id"])
    split = {c: sorted(ps) for c, ps in pieces.items() if len(ps) > 1}
    cname = {u["county_fips"]: u["county"] for u in units}
    pop25 = {u["unit_id"]: float(u["pop2025_est"]) for u in units}

    # tracts -> pieces (2020 tracts; NRI codes Connecticut's tracts by planning region, the crosswalk by old county)
    xw = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))
          if r["county_fips"] in split}
    ct = collections.defaultdict(list)
    for t in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))):
        if t["tract_geoid"].startswith("09"):
            ct[t["tract_geoid"][5:]].append(t["tract_geoid"])
    piece_of = lambda g: xw.get(g) or (xw.get(ct[g[5:]][0]) if g.startswith("09") and len(ct.get(g[5:], [])) == 1 else None)

    # 1. NRI tracts
    nri = [f["properties"] for f in bx.arcgis(NRI, fields=",".join(NRI_F), geometry=False)]
    vers = {r["NRI_VER"] for r in nri}
    st_abbr = {r["TRACTFIPS"][:2]: r["STATEABBRV"] for r in nri}
    src = collections.defaultdict(lambda: collections.defaultdict(float))   # source -> piece -> value
    miss = collections.Counter()
    for r in nri:
        c = r["STCOFIPS"]
        if c not in split:
            continue
        p = piece_of(r["TRACTFIPS"])
        if p is None:
            miss[c] += 1; continue
        pop = num(r["POPULATION"])
        src["eal"][p] += num(r["EAL_VALT"]); src["bval"][p] += num(r["BUILDVALUE"]) + num(r["AGRIVALUE"])
        src["pop"][p] += pop
        src["fldx"][p] += num(r["IFLD_EALT"]) + num(r["CFLD_EALT"])
        for h in HZ:
            src["eal_" + h][p] += num(r[h.upper() + "_EALT"])
    # housing units (Housing on atlas units)
    ho = json.load(open(os.path.join(HERE, "housing_units.json")))
    ihu = ho["fields"].index("hu")
    for c, ps in split.items():
        for p in ps:
            src["hu"][p] = ho["rows"][p][ihu] or 0.0

    # 2. climate grids at the tract centres of population
    G = nclimgrid(a.cache)
    lat, lon = G["lat"], G["lon"]; dlat, dlon = float(lat[1] - lat[0]), float(lon[1] - lon[0])
    ok = ~np.isnan(G["tavg_n07"])

    def cell(y, x):
        i, j = int(round((y - lat[0]) / dlat)), int(round((x - lon[0]) / dlon))
        for rad in range(0, 4):
            best = None
            for di in range(-rad, rad + 1):
                for dj in range(-rad, rad + 1):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < len(lat) and 0 <= jj < len(lon) and ok[ii, jj]:
                        d = di * di + dj * dj
                        if best is None or d < best[0]:
                            best = (d, ii, jj)
            if best:
                return best[1], best[2]
        return None
    gsum = collections.defaultdict(lambda: collections.defaultdict(float))   # piece -> grid measure -> pop-weighted sum
    with open(bx.fetch(CENPOP), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            g = r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]
            p = xw.get(g)
            if p is None:
                continue
            w = float(r["POPULATION"]); ij = cell(float(r["LATITUDE"]), float(r["LONGITUDE"])) if w > 0 else None
            if ij is None:
                continue
            tc = [float(G[f"tavg_n{m:02d}"][ij]) for m in range(1, 13)]
            cdd, hdd = degree_days(tc)
            s = gsum[p]; s["w"] += w
            s["jul"] += w * (float(G["tmax_n07"][ij]) * 1.8 + 32); s["jan"] += w * (float(G["tmin_n01"][ij]) * 1.8 + 32)
            s["pcp"] += w * float(G["prcp_ann"][ij]) / 25.4; s["cdd"] += w * cdd; s["hdd"] += w * hdd
            s["warm"] += w * (float(G["tavg_1625"][ij]) - sum(tc) / 12) * 1.8

    # 3. facilities placed in the piece polygons
    gj = json.load(open(os.path.join(R, "units", "atlas_units.geojson")))
    polys = [(f["properties"]["unit_id"], shape(f["geometry"])) for f in gj["features"] if f["properties"]["county_fips"] in split]
    tree = STRtree([g for _, g in polys])
    by_name = {(st_abbr.get(c[:2]), norm_county(cname[c])): c for c in split}

    def place(y, x, st, county):
        if y is None or x is None:
            return None
        pt = Point(float(x), float(y))
        for k in tree.query(pt):
            if polys[k][1].covers(pt):
                return polys[k][0]
        c = by_name.get((st, norm_county(county or "")))
        if c:
            return min(((p, g.distance(pt)) for p, g in polys if p in split[c]), key=lambda t: t[1])[0]
        return None
    nfac = collections.Counter()
    for r in xlsx_rows(zmember(bx.fetch(GHGRP), r"ghgp_data_2023\.xlsx$"), "Direct Point Emitters", "Facility Id"):
        if r.get("Facility Id") is None:
            continue
        p = place(r.get("Latitude"), r.get("Longitude"), r.get("State"), r.get("County"))
        if p is None:
            continue
        e = num(r.get("Total reported direct emissions")); nfac["ghg"] += 1
        src["ghg"][p] += e; src["ghg_n"][p] += 1
        if "Power Plants" in str(r.get("Industry Type (sectors)") or ""):
            src["ghg_pwr"][p] += e
    plant = {}
    for r in xlsx_rows(zmember(bx.fetch(EIA860), r"2___Plant_Y2025\.xlsx$"), "Plant", "Plant Code"):
        if r.get("Plant Code") is not None:
            plant[int(r["Plant Code"])] = (r.get("Latitude"), r.get("Longitude"), r.get("State"), r.get("County"))
    where = {}
    for r in xlsx_rows(zmember(bx.fetch(EIA923), r"Schedules_2_3_4_5.*\.xlsx$"), "Page 1 Generation and Fuel Data", "Plant Id"):
        pid = r.get("Plant Id")
        if pid in (None, "") or pid == 99999:
            continue
        pid = int(pid)
        if pid not in where:
            q = plant.get(pid); where[pid] = place(*q) if q else None
        p = where[pid]
        if p is None:
            continue
        g = num(r.get("Net Generation (Megawatthours)")); fuel = str(r.get("MER Fuel Type Code") or "").strip()
        src["gen_ren" if fuel in REN else "gen_nuc" if fuel == "NUC" else "gen_oth"][p] += g
    nfac["plants"] = sum(1 for v in where.values() if v)

    # 4. pieces: county value x share (or the county value moved by the grid difference)
    FIELD_SRC = {"eal": "eal", "bval": "bval", "risk_w": "pop", "sovi_w": "pop", "resl_w": "pop", "nri_p": "pop",
                 "nfip": "fldx", "res_str": "hu", "sfha_str": "fldx", "nfip_sfha": "fldx",
                 "cl_p": "pop", "dd_p": "pop", "warm_p": "pop", "aq_p": "pop", "aqi_w": "pop", "usg_w": "pop", "aq_n": "pop",
                 "ghg": "ghg", "ghg_pwr": "ghg_pwr", "ghg_n": "ghg_n",
                 **{"eal_" + h: "eal_" + h for h in HZ}}
    GRID = {"jul_w": ("jul", "cl_p", "add"), "jan_w": ("jan", "cl_p", "add"), "pcp_w": ("pcp", "cl_p", "ratio"),
            "cdd_w": ("cdd", "dd_p", "ratio"), "hdd_w": ("hdd", "dd_p", "ratio"), "warm_w": ("warm", "warm_p", "add")}
    GEN = ("gen", "gen_ren", "gen_cf")   # generation by parts: renewable, nuclear, other, each placed by its own plants
    assert set(fields) == set(FIELD_SRC) | set(GRID) | set(GEN), set(fields) ^ (set(FIELD_SRC) | set(GRID) | set(GEN))
    rows, used, nogrid = {}, collections.Counter(), set()
    for u in units:
        c = u["county_fips"]
        if c in cl["rows"] and c not in split:
            rows[u["unit_id"]] = cl["rows"][c]

    def shares(ps, s):
        vs = [src[s].get(p, 0.0) for p in ps]; t = sum(vs)
        if t > 0:
            return [v / t for v in vs], s
        vs = [pop25[p] for p in ps]; t = sum(vs)
        return [v / t for v in vs], "pop2025"
    for c, ps in split.items():
        row = cl["rows"][c]; out = [[None] * len(fields) for _ in ps]
        for f, s in FIELD_SRC.items():
            v = row[FI[f]]
            if v is None:
                continue
            sh, n = shares(ps, s) if v else ([0.0] * len(ps), s)
            used[(f, n)] += 1
            for j in range(len(ps)):
                out[j][FI[f]] = v * sh[j]
        g0, r0, c0 = (row[FI[f]] for f in GEN)
        if None not in (g0, r0, c0):
            parts = [(r0, "gen_ren"), (c0 - r0, "gen_nuc"), (g0 - c0, "gen_oth")]
            alloc = []
            for v, s in parts:
                sh, n = shares(ps, s) if v else ([0.0] * len(ps), s)
                used[(s, n)] += 1; alloc.append([v * x for x in sh])
            for j in range(len(ps)):
                ren, nuc, oth = alloc[0][j], alloc[1][j], alloc[2][j]
                out[j][FI["gen_ren"]], out[j][FI["gen_cf"]], out[j][FI["gen"]] = ren, ren + nuc, ren + nuc + oth
        for f, (g, wf, how) in GRID.items():
            v, wv = row[FI[f]], row[FI[wf]]
            if v is None or not wv:
                continue
            ws = [out[j][FI[wf]] for j in range(len(ps))]
            cv = v / wv                                   # the county's population-weighted value
            gm = [gsum[p][g] / gsum[p]["w"] if gsum[p]["w"] > 0 else None for p in ps]
            if any(x is None for x in gm):
                nogrid.add(c); vals = [cv] * len(ps)
            else:
                gc = sum(w * x for w, x in zip(ws, gm)) / sum(ws)   # the county on the grid, by the same weights
                vals = [cv + (x - gc) for x in gm] if how == "add" else [cv * x / gc for x in gm]
            tot = sum(w * x for w, x in zip(ws, vals))
            k = v / tot if tot else 1.0                   # identity for additive fields; closes the ratio fields exactly
            for j in range(len(ps)):
                out[j][FI[f]] = ws[j] * vals[j] * k
        for j, p in enumerate(ps):
            rows[p] = [None if x is None else round(x, 4 if abs(x) >= 1000 else 8) for x in out[j]]

    worst = 0.0
    for c, ps in split.items():
        for i in range(len(fields)):
            cv = cl["rows"][c][i]
            if cv:
                worst = max(worst, abs(sum(rows[p][i] for p in ps) - cv) / abs(cv))
    fb = sorted({f"{f}<-{n}:{used[(f, n)]}" for (f, n) in used if n == "pop2025" and FIELD_SRC.get(f) != "pop"})
    res = {"pillar": "climate", "version": "2.0 (atlas units)", "kind": cl.get("kind", "context"),
           "unit": "atlas unit: whole counties as published; pieces of the 55 split counties from tracts, grids and facilities",
           "fields": fields, "field_labels": cl.get("field_labels", {}),
           "method": {**{f: FIELD_SRC[f] for f in FIELD_SRC}, **{f: "grid " + GRID[f][2] for f in GRID},
                      "gen": "gen_ren + gen_nuc + gen_oth", "gen_ren": "gen_ren", "gen_cf": "gen_ren + gen_nuc"},
           "sources": {"nri": "FEMA National Risk Index " + "/".join(sorted(vers)) + ", census tracts",
                       "grid": "NOAA nClimGrid-monthly at 2020 tract centres of population", "ghg": "EPA GHGRP 2023",
                       "gen": "EIA-923 2025, EIA-860 2025"},
           "rows": rows}
    p = os.path.join(HERE, "climate_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"climate_units.json: {len(rows):,} units ({sum(len(v) for v in split.values())} pieces of {len(split)} split "
          f"counties), {len(fields)} fields; {os.path.getsize(p) / 1e3:.0f} KB; largest piece-sum gap {worst:.1e}; "
          f"NRI {sorted(vers)}, tracts unmatched {dict(miss) or 0}; GHGRP facilities in split counties {nfac['ghg']}, "
          f"plants {nfac['plants']}; counties off the grid {sorted(nogrid) or 'none'}; population fallbacks {fb or 'none'}")


if __name__ == "__main__":
    main()
