"""Industrial & Energy on atlas units (docs/specs/layers.md, Pillars on atlas units).

The seventh pillar rebuilt on atlas units (Functions), with its v1 components: the adopted map's changes to them (pharma
and medical devices to Health Care, clean energy as a build-out measure at 10% or less) wait for Health Care's rebuild
and a choice of weights. Whole-county units keep the county's published row (data/pillars/industrial/counties.json).
The pieces of split counties, and the subareas of every county piece, take each county value x their share from the
component's source below the county:
  manufacturing jobs (22.5%)  p_mjobs, mjobs, alloc, fill   QCEW 2025 NAICS 31-33 jobs, allocated as for Base
  manufacturing output (22.5%) p_mgdp, mgdp                BEA CAGDP2 2024 manufacturing GDP, allocated by industry as for Base
  agriculture (12.5%)          p_ag, ag_rec                 BEA CAGDP2 2024 agriculture GDP (farm receipts have no piece source)
  extraction (12.5%)           p_ext, xgdp, minjobs         BEA mining GDP; QCEW NAICS 21 jobs
  power generation (7.5%)      p_gen, gen_mwh               EIA-923 2025 net generation by plant (negative set to zero) at the
                                                            EIA-860 2025 plant coordinates; p_gen by sqrt per plant
  refining (7.5%)              p_ref, ref_bcd               the county file's refineries (EIA Refinery Capacity Report) at their
                                                            site town (2020 Gazetteer place point; the two Wilmington, CA sites by
                                                            hand); p_ref by sqrt per refinery
  clean-energy capacity (15%)  p_clean, clean_mw, wind_mw,  EIA-860 2025 generators: wind, solar, battery and geothermal
                               solar_mw, batt_mw, build_mw  nameplate MW, operating (OP, SB, OA, OS) or under construction
                                                            (U, V, TS: build_mw), at the plant coordinates; p_clean by sqrt per plant
  pop, jobs                                                 2025 sub-county population; QCEW 2025 total jobs
  pts                                                       the sum of the component points
A plant is placed in the piece containing its coordinates (the nearest piece of the county it reports, if its point
falls just outside). Subareas take QCEW and BEA values by the subarea keys (data/geo/subareas.json) and plants and
refineries by the subarea containing them. Where a source has nothing in a county's pieces, the allocation key of the
sector is used, then population. Pieces add up exactly to their county in every field. The manufacturing structure
(3-digit industries) stays keyed.
Writes industrial_units.json next to this script (published as data/pillars/industrial/units.json).
usage: python3 build_industrial_units.py --cache DIR --pillars DIR [--geo DIR]   (geo: the atlas's data/geo, default DIR/../geo)
needs shapely and openpyxl.
"""
import argparse, collections, csv, io, json, math, os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402

EIA923 = "https://www.eia.gov/electricity/data/eia923/xls/f923_2025.zip"
EIA860 = "https://www.eia.gov/electricity/data/eia860/xls/eia8602025.zip"
GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_place_national.zip"
CLEAN = {"WND": "wind_mw", "SUN": "solar_mw", "MWH": "batt_mw", "GEO": None}
OPERABLE, BUILDING = {"OP", "SB", "OA", "OS"}, {"U", "V", "TS"}
REF_PT = {   # refineries whose site is a neighbourhood, not a Census place (placed by hand)
    "Ultramar Inc (Wilmington Refinery)": (33.7856, -118.2507),
    "Valero Refining Co California (Wilmington Asphalt Plant)": (33.7790, -118.2400),
    # whole counties with subareas (2026-11-29): refineries named for a city outside their county
    "Flint Hills Resources Lp (Saint Paul)": (44.7745, -93.0316),          # Pine Bend, Rosemount
    "St Paul Park Refining Co Llc (Saint Paul)": (44.8406, -93.0150),      # St. Paul Park is in Washington County; the county file lists Dakota: its river bank opposite
    "Pdv Midwest Refining Llc (Lemont)": (41.6447, -88.0333),              # Citgo Lemont, Will County
    "Hf Sinclair Tulsa Refining Llc (Tulsa West)": (36.1406, -96.0167),
    "Hf Sinclair Tulsa Refining Llc (Tulsa East)": (36.1300, -95.9608),
    "Marathon Petroleum Co Lp (Galveston Bay)": (29.3756, -94.9150),       # Texas City (subareas in 500k+ metros, 2026-11-30)
    "Talley Asphalt Products Inc (Kern)": (35.1449, -119.4274)}           # near Taft, western Kern; approximate (industry-atlas listing, not
                                                                          # in EIA's 2021 refinery points; 1,700 b/d, asphalt only)


def norm(s):
    s = re.sub(r"\bst\.?\s", "saint ", (s or "").lower()).replace("-", " ")
    s = re.sub(r"\s+(city|town|village|borough|cdp|county|parish|municipality)\b.*$", "", s.strip())
    return re.sub(r"[^a-z ]", "", s).strip()


def xlsx_rows(buf, sheet, key):
    import openpyxl
    ws = openpyxl.load_workbook(buf, read_only=True)[sheet]; head = None
    for r in ws.iter_rows(values_only=True):
        if head is None:
            if r and key in r:
                head = [str(x).replace("\n", " ").strip() if x is not None else "" for x in r]
            continue
        yield dict(zip(head, r))


def zmember(zpath, pattern):
    z = zipfile.ZipFile(zpath)
    return io.BytesIO(z.read(next(n for n in z.namelist() if re.search(pattern, n))))


def num(x):
    try:
        v = float(x)
        return 0.0 if math.isnan(v) else v
    except (TypeError, ValueError):
        return 0.0


def v1_counties(pillars, pid):
    """The v1 county file (counties_v1.json since the regroup replaced counties.json), else counties.json."""
    q = os.path.join(pillars, pid, "counties_v1.json")
    return q if os.path.exists(q) else os.path.join(pillars, pid, "counties.json")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    ap.add_argument("--geo")
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    import bea_sector   # BEA 2025 refresh (2026-12-02): manufacturing and mining GDP for BEA's latest year
    ic = bea_sector.industrial_v1(v1_counties(a.pillars, "industrial"), bx.fetch("https://apps.bea.gov/regional/zip/CAGDP2.zip"))
    det = json.load(open(os.path.join(a.pillars, "industrial", "detail.json")))
    fields = ic["fields"]; FI = {f: i for i, f in enumerate(fields)}
    units = [u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"]
    pieces = collections.defaultdict(list)
    for u in units:
        if u["unit_type"] == "piece":
            pieces[u["county_fips"]].append(u["unit_id"])
    pieces = {c: sorted(ps) for c, ps in pieces.items()}
    for c in sp.parents():   # whole counties with subareas: their own parent, like a county kept whole as one piece
        pieces.setdefault(c, [c])
    split = {c: ps for c, ps in pieces.items() if len(ps) > 1}
    pcounty = {p: c for c, ps in pieces.items() for p in ps}
    cname = {u["county_fips"]: u["county"] for u in units}
    pop25 = {u["unit_id"]: float(u["pop2025_est"]) for u in units}
    SJ = json.load(open(os.path.join(geo, "subareas.json"))); sub_of_piece = SJ["subareas"]; sk = SJ["skeys"]
    raw = collections.defaultdict(lambda: collections.defaultdict(float))

    # shapes of the pieces and their subareas
    P, SA = [], collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            P.append((f["properties"]["unit_id"], f["properties"]["county_fips"], shape(f["geometry"])))
    tree = STRtree([g for *_, g in P])
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))
    st_of = {}
    with zipfile.ZipFile(bx.fetch(GAZ)) as z, z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        gaz = collections.defaultdict(list)
        for row in r:
            d = dict(zip(h, [x.strip() for x in row]))
            gaz[(d["USPS"], norm(d["NAME"]))].append((float(d["INTPTLAT"]), float(d["INTPTLONG"])))
            st_of[d["GEOID"][:2]] = d["USPS"]
    by_name = {(st_of.get(c[:2]), norm(cname[c])): c for c in pieces}

    def place(lat, lon, st=None, county=None):
        """[(piece, subarea, 1)] for a point in a county piece; None outside the county pieces."""
        if lat in (None, "") or lon in (None, ""):
            return None
        pt = Point(float(lon), float(lat))
        hit = [P[k][0] for k in tree.query(pt) if P[k][2].covers(pt)]
        if not hit:
            c = by_name.get((st, norm(county or "")))
            if not c:
                return None
            hit = [min(((p, g.distance(pt)) for p, cc, g in P if cc == c), key=lambda t: t[1])[0]]
        p = hit[0]
        sh = [s for s, g in SA.get(p, []) if g.covers(pt)]
        s = sh[0] if sh else (min(SA[p], key=lambda t: t[1].distance(pt))[0] if SA.get(p) else None)
        return [(p, s, 1.0)]

    def add(cells, src, v):
        for p, s, w in cells or []:
            raw[p][src] += v * w
            if s:
                raw[s][src] += v * w

    # 1. power plants and clean-energy generators (EIA-860 2025 plant coordinates)
    plant = {}
    for r in xlsx_rows(zmember(bx.fetch(EIA860), r"2___Plant_Y2025\.xlsx$"), "Plant", "Plant Code"):
        if r.get("Plant Code") is not None:
            plant[int(r["Plant Code"])] = (r.get("Latitude"), r.get("Longitude"), r.get("State"), r.get("County"))
    where = {}
    cell_of = lambda pid: where.setdefault(pid, place(*plant[pid]) if pid in plant else None)
    gen = collections.Counter()
    for r in xlsx_rows(zmember(bx.fetch(EIA923), r"Schedules_2_3_4_5.*\.xlsx$"), "Page 1 Generation and Fuel Data", "Plant Id"):
        pid = r.get("Plant Id")
        if pid not in (None, "", 99999):
            gen[int(pid)] += num(r.get("Net Generation (Megawatthours)"))
    nplants = 0
    for pid, g in gen.items():
        cells = cell_of(pid)
        if cells and g > 0:
            add(cells, "gen", g); add(cells, "gen_sqrt", math.sqrt(g)); nplants += 1
    cap = collections.defaultdict(collections.Counter)
    z860 = bx.fetch(EIA860)
    for sheet, ok in (("Operable", OPERABLE), ("Proposed", BUILDING)):
        for r in xlsx_rows(zmember(z860, r"3_1_Generator_Y2025\.xlsx$"), sheet, "Plant Code"):
            es = str(r.get("Energy Source 1") or "").strip(); stt = str(r.get("Status") or "").strip()
            if es in CLEAN and stt in ok and r.get("Plant Code") is not None:
                mw = num(r.get("Nameplate Capacity (MW)")); c = cap[int(r["Plant Code"])]
                c["clean"] += mw
                if CLEAN[es]:
                    c[CLEAN[es]] += mw
                if stt in BUILDING:
                    c["build"] += mw
    nclean = 0
    for pid, c in cap.items():
        cells = cell_of(pid)
        if cells and c["clean"] > 0:
            for k, v in c.items():
                add(cells, k, v)
            add(cells, "clean_sqrt", math.sqrt(c["clean"])); nclean += 1

    # 2. refineries at their site town
    nref, unref = 0, []
    for name, c, bcd in det["refineries"]:
        if c not in pieces:
            continue
        m = re.search(r"\(([^)]*)\)\s*$", name); town = m.group(1) if m else ""
        town = re.sub(r"\b(refinery|asphalt plant)\b", "", town, flags=re.I).strip()
        pts = [REF_PT[name]] if name in REF_PT else gaz.get((st_of.get(c[:2]), norm(town))) or []
        cells = None
        for lat, lon in pts:
            cells = place(lat, lon)
            if cells and pcounty[cells[0][0]] == c:
                break
            cells = None
        if cells is None:   # a town outside the county's pieces (or unnamed): the county's piece nearest the town, else evenly
            if pts:
                cells = place(pts[0][0], pts[0][1], st_of.get(c[:2]), cname[c])
                if cells and pcounty[cells[0][0]] != c:
                    cells = None
            if cells is None:
                cells = [(p, None, 1.0 / len(pieces[c])) for p in pieces[c]]; unref.append(name)
        add(cells, "ref", bcd); add(cells, "ref_sqrt", math.sqrt(bcd)); nref += 1

    # 3. QCEW 2025 jobs and BEA 2024 GDP by industry (as for Base)
    q = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_pieces_detail.csv"))):
        if r["emplvl"] not in ("", None):
            q[r["piece_id"]][r["naics_sector"]] = float(r["emplvl"])
    sp.fill_qcew(q, a.pillars)
    qall = {r["unit_id"]: float(r["emplvl"]) for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv")))
            if r["level"] == "total" and r["emplvl"] not in ("", None)}
    bea = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", "bea_pieces_detail.csv"))):
        if r["table"] == "CAGDP2" and r["line"] in ("3", "6", "12") and r["value"] not in ("", None):
            bea[r["unit_id"]][r["line"]] = float(r["value"])
    sp.fill_bea(bea, "CAGDP2", ("3", "6", "12"))
    SUBKEY = {"q3133": "jobs_31-33", "q21": "jobs_21", "b12": "jobs_31-33", "b6": "jobs_21", "b3": "jobs_11",
              "qall": "u_jobs", "pop": "u_pop"}
    for p in pcounty:
        vals = {"q3133": q[p].get("31-33", 0.0), "q21": q[p].get("21", 0.0), "b12": bea[p].get("12", 0.0),
                "b6": bea[p].get("6", 0.0), "b3": bea[p].get("3", 0.0), "qall": qall.get(p, 0.0), "pop": pop25[p]}
        for k, v in vals.items():
            raw[p][k] = v
            for j, s in enumerate(sub_of_piece.get(p, [])):
                ks = (sk.get(SUBKEY[k]) or sk["u_pop"]).get(p)
                raw[s][k] = v * (ks[j] if ks else 0.0)

    keys = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys.csv"))):
        if r["key_id"] in ("jobs_31-33", "jobs_21", "jobs_11", "jobs_22", "jobs_total", "u_land"):
            keys[r["key_id"]][r["piece_id"]] = float(r["share"])
    FBK = {"q3133": "jobs_31-33", "b12": "jobs_31-33", "q21": "jobs_21", "b6": "jobs_21", "b3": "jobs_11", "qall": "jobs_total",
           "gen": "jobs_22", "gen_sqrt": "jobs_22", "clean": "u_land", "clean_sqrt": "u_land", "wind_mw": "u_land",
           "solar_mw": "u_land", "batt_mw": "u_land", "build": "u_land", "ref": "jobs_31-33", "ref_sqrt": "jobs_31-33"}
    SRC = {"p_mjobs": "q3133", "mjobs": "q3133", "alloc": "q3133", "fill": "q3133", "p_mgdp": "b12", "mgdp": "b12",
           "p_ag": "b3", "ag_rec": "b3", "p_ext": "b6", "xgdp": "b6", "minjobs": "q21", "p_gen": "gen_sqrt", "gen_mwh": "gen",
           "p_ref": "ref_sqrt", "ref_bcd": "ref", "p_clean": "clean_sqrt", "clean_mw": "clean", "wind_mw": "wind_mw",
           "solar_mw": "solar_mw", "batt_mw": "batt_mw", "build_mw": "build", "pop": "pop", "jobs": "qall"}
    assert set(fields) == set(SRC) | {"pts"}, set(fields) ^ (set(SRC) | {"pts"})
    PTS = [f for f in fields if f.startswith("p_")]
    rows, srows, fb = {}, {}, collections.Counter()
    for u in units:
        c = u["county_fips"]
        if c in ic["rows"] and c not in split:
            rows[u["unit_id"]] = ic["rows"][c]

    def shares(areas, src, wts, use_keys):
        vs = [raw[x][src] for x in areas]; t = sum(vs)
        if t > 0:
            return [v / t for v in vs], None
        if use_keys and src in FBK:
            kv = [keys[FBK[src]].get(x) for x in areas]
            if None not in kv and sum(kv) > 0:
                return [v / sum(kv) for v in kv], "key"
        t = sum(wts)
        return ([w / t for w in wts] if t else [1.0 / len(areas)] * len(areas)), "pop"

    def build(row, areas, wts, tag):
        out = {x: [0.0] * len(fields) for x in areas}
        for f, src in SRC.items():
            v = row[FI[f]]
            if v:
                sh, how = shares(areas, src, wts, tag is not None)
                if how and tag:
                    fb[f"{f}<-{how}"] += 1
                for x, w in zip(areas, sh):
                    out[x][FI[f]] = v * w
        for x in areas:
            out[x][FI["pts"]] = sum(out[x][FI[k]] for k in PTS)
        return out
    rnd = lambda o: [round(x, 6 if abs(x) >= 1 else 10) for x in o]
    for c, ps in split.items():
        if c in ic["rows"]:
            for p, o in build(ic["rows"][c], ps, [pop25[p] for p in ps], c).items():
                rows[p] = rnd(o)
    for p, ss in sub_of_piece.items():
        if p in rows and ss:
            for s, o in build(rows[p], ss, [raw[s]["pop"] for s in ss], None).items():
                srows[s] = rnd(o)
    worst = max(abs(sum(rows[p][i] for p in ps) - ic["rows"][c][i]) / abs(ic["rows"][c][i])
                for c, ps in split.items() if c in ic["rows"] for i in range(len(fields)) if ic["rows"][c][i])
    res = {"pillar": "industrial", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; pieces "
           "of the split counties and their subareas from QCEW and BEA as for Base, plants, generators and refineries placed",
           "fields": fields, "field_labels": ic.get("field_labels", {}), "weights": ic.get("weights"),
           "method": {f: SRC.get(f, "sum of the component points") for f in fields}, "rows": rows, "subareas": srows}
    if "totals" in ic:
        res["totals"] = ic["totals"]
    p = os.path.join(HERE, "industrial_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"industrial_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); largest "
          f"piece-sum gap {worst:.1e}; power plants in county pieces {nplants:,}, clean-energy plants {nclean:,}, refineries "
          f"{nref} (not placed by town: {unref or 'none'}); fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
