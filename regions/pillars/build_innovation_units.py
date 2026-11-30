"""Technology & Innovation on atlas units (docs/specs/layers.md, Pillars on atlas units).

The eleventh pillar rebuilt on atlas units (Capacities: Innovation & Venture in the adopted map), with its v1 components
(as decided for Health on 2026-11-29: the regroup, which moves the tech workforce to Talent, follows later as one step).
Whole-county units keep the county's published row (data/pillars/innovation/counties.json). The pieces of split counties,
and the subareas of every county piece, take each county value x their share from the component's source below the county:
  invention (25%)     p_inv, patents          PatentsView granted utility patents 2021-2025 (USPTO Open Data Portal), each
                                              split equally among its inventors. Inventor locations are city points, so each
                                              goes to the Census place its city names (2020 Gazetteer) and is shared among
                                              the county's pieces and subareas by the place's workers with a bachelor's
                                              degree or higher by home block (LODES 8 RAC 2024, CD04); a city that is not a
                                              Census place is placed by its point. The county is the one
                                              PatentsView codes, as in the county file
  research (25%)      p_res, rd, rd_raw,      80%: HERD FY2024 institutions (the county file's list) at their IPEDS
                      nih_np                  coordinates (HD2024, matched by name within the county; 18 by hand), sqrt per
                                              institution; 20%: USAspending FY2025 NIH project grants and cooperative
                                              agreements to non-university nonprofits, for the county by 119th
                                              congressional district, spread by health care jobs (LODES WAC, NAICS 62)
  tech workforce (20%) p_tech, tech, alloc    OEWS has no areas below metros: information and professional-services jobs
                                              at the workplace (LODES 8 WAC 2024, NAICS 51 and 54)
  formation (15%)     p_form, apps            no source below the county: the establishments allocation key (keyed)
  risk capital (15%)  p_cap, sbir, formd,     half SBIR/STTR awards 2019-2023 (SBIR.gov award file) at the company's ZIP,
                      formd_raw               spread by professional-services jobs; half Form D, which stays keyed
                                              (EDGAR asks automated clients for a contact address)
  jobs, fill                                  QCEW 2025 total jobs, allocated as for Base
  pts                                         the sum of the component points
Where a source has nothing in a county's pieces, the sector's allocation key is used, then population. Pieces add up
exactly to their county in every field. The technology classes stay keyed.
Writes innovation_units.json next to this script (published as data/pillars/innovation/units.json).
usage: python3 build_innovation_units.py --cache DIR --pillars DIR [--geo DIR]   (geo: the atlas's data/geo, default DIR/../geo)
needs shapely.
"""
import argparse, collections, csv, gzip, io, json, math, os, re, sys, time, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402

PV = "https://api.uspto.gov/api/v1/datasets/products/files/PVGPATDIS/{f}.tsv.zip"
RAC = "https://lehd.ces.census.gov/data/lodes/LODES8/{st}/rac/{st}_rac_S000_JT00_{yr}.csv.gz"
GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_place_national.zip"
HD = "https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip"
SBIR = "https://data.www.sbir.gov/awarddatapublic/award_data.csv"
USA = "https://api.usaspending.gov/api/v2/search/spending_by_geography/"
CD = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Legislative/MapServer/4"
CENPOP = "https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt"
USA_COUNTIES = {"09110": ["09003", "09013"]}
HERD_PT = {   # HERD institutions with no IPEDS campus of that name (placed by hand at their sites)
    "Uniformed Services University of the Health Sciences": (38.9997, -77.0855),
    "Cold Spring Harbor Laboratory": (40.8715, -73.4568),   # HERD lists Suffolk; the lab is in Laurel Hollow (Nassau): Cold Spring Harbor hamlet
    "City University of New York, Graduate School of Public Health and Health Policy": (40.8075, -73.9459),
    "Memorial Sloan Kettering Cancer Center, Louis V. Gerstner Jr. Graduate School of Biomedical Sciences": (40.7642, -73.9558),
    # names whose best IPEDS word match within the county is another institution (checked 2026-11-29)
    "University of Maryland": (38.9869, -76.9426),                                    # College Park, not the Global Campus
    "State University of New York, University at Buffalo": (43.0008, -78.7890),       # North Campus, Amherst
    "Scripps Research Institute, The": (32.8983, -117.2420),                          # La Jolla
    "City University of New York, The, The City College": (40.8200, -73.9493),
    "City University of New York, The, Graduate Center, The": (40.7486, -73.9840),
    "City University of New York, The, Hunter College": (40.7685, -73.9646),
    "City University of New York, The, Queens College": (40.7366, -73.8170),
    "City University of New York, The, Advanced Science Research Center": (40.8156, -73.9505),
    "City University of New York, The, Brooklyn College": (40.6310, -73.9524),
    "City University of New York, The, Lehman College": (40.8730, -73.8946),
    "City University of New York, The, Baruch College": (40.7404, -73.9832),
    "University of Missouri, Saint Louis": (38.7092, -90.3087),
    "Marian University, Indianapolis": (39.8160, -86.2028),
    "Trinity College, Hartford": (41.7472, -72.6905),
    "Van Andel Research Institute": (42.9690, -85.6650),                               # whole-county subareas (2026-11-29)
    "Bryn Mawr College": (40.0190, -75.3130),               # HERD lists Delaware County: its side of the campus line
    "Graduate School of the Stowers Institute for Medical Research": (39.0300, -94.5780),
    "Regis University": (39.7935, -105.0310),               # HERD lists Adams County: north edge of the campus
    "State University of New York, University at Albany": (42.6857, -73.8238),      # subareas in 500k+ metros (2026-11-30)
    "United States Army War College": (40.2093, -77.1726),                          # Carlisle Barracks
    "Moravian University": (40.6150, -75.4000)}                                     # HERD lists Lehigh County
SUFFIX = r"\s+(city|town|village|borough|cdp|municipality|city and borough|urban county|consolidated government|" \
         r"metropolitan government|unified government|metro government)\b.*$"
csv.field_size_limit(1 << 30)


def norm(s):
    s = re.sub(r"\bst\.?\s", "saint ", (s or "").lower()); s = re.sub(r"\bft\.?\s", "fort ", s).replace("-", " ")
    s = re.sub(r"\(balance\)", "", s); s = re.sub(SUFFIX, "", s.strip())
    return re.sub(r"[^a-z ]", "", s).strip()


def words(s):
    stop = {"the", "of", "and", "at", "university", "college", "campus", "main", "inc"}
    return {w for w in re.sub(r"[^a-z0-9 ]", " ", (s or "").lower().replace("&", " and ")).split() if w not in stop}


def ztsv(path):
    z = zipfile.ZipFile(path)
    return csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8", errors="replace"), delimiter="\t")


def nih_np(cty, stusps):
    flt = {"time_period": [{"start_date": "2024-10-01", "end_date": "2025-09-30"}], "award_type_codes": ["04", "05"],
           "agencies": [{"type": "awarding", "tier": "subtier", "name": "National Institutes of Health"}],
           "recipient_type_names": ["nonprofit"], "place_of_performance_locations": [{"country": "USA", "state": stusps, "county": cty[2:]}]}
    body = json.dumps({"scope": "place_of_performance", "geo_layer": "district", "filters": flt}).encode()

    def run():
        for t in range(6):
            try:
                req = urllib.request.Request(USA, data=body, headers={"Content-Type": "application/json"})
                d = json.load(urllib.request.urlopen(req, timeout=300))
                return {"results": {r["shape_code"]: r["aggregated_amount"] or 0.0 for r in d["results"]}}
            except Exception:
                if t == 5:
                    raise
                time.sleep(2 ** t)
    return bx.cached(f"usaspending nih nonprofit {cty} FY2025 district", run, f"USAspending NIH nonprofit {cty}")["results"]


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

    ic = json.load(open(v1_counties(a.pillars, "innovation")))
    det = json.load(open(os.path.join(a.pillars, "innovation", "detail.json")))
    fields = ic["fields"]; FI = {f: i for i, f in enumerate(fields)}; T = ic["totals"]; W = ic["weights"]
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
    pop25 = {u["unit_id"]: float(u["pop2025_est"]) for u in units}
    xw = list(csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))))
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in xw}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    SJ = json.load(open(os.path.join(geo, "subareas.json"))); sub_of_piece = SJ["subareas"]; sk = SJ["skeys"]
    raw = collections.defaultdict(lambda: collections.defaultdict(float))

    def add(cells, src, v):
        for p, s, w in cells or []:
            raw[p][src] += v * w
            if s:
                raw[s][src] += v * w

    # shapes, places and LODES (WAC by tract; RAC bachelor's+ workers by place x tract) for the county pieces' states
    P, SA = [], collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        P.append((f["properties"]["unit_id"], f["properties"]["county_fips"], shape(f["geometry"])))
    tree = STRtree([g for *_, g in P])
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))

    def at_point(lat, lon):
        """(county, [(piece, subarea, 1)]) for a point; the cells only inside a county piece."""
        pt = Point(lon, lat)
        hit = [k for k in tree.query(pt) if P[k][2].covers(pt)]
        if not hit:
            return None, None
        u, c, _ = P[hit[0]]
        if c not in pieces:
            return c, None
        sh = [s for s, g in SA.get(u, []) if g.covers(pt)]
        s = sh[0] if sh else (min(SA[u], key=lambda t: t[1].distance(pt))[0] if SA.get(u) else None)
        return c, [(u, s, 1.0)]
    gaz = collections.defaultdict(list)
    with zipfile.ZipFile(bx.fetch(GAZ)) as z, z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        for row in r:
            d = dict(zip(h, [x.strip() for x in row]))
            gaz[(d["USPS"], norm(d["NAME"]))].append((d["GEOID"], float(d["INTPTLAT"]), float(d["INTPTLONG"])))
    gaz[("HI", "honolulu")] = gaz[("HI", "urban honolulu")]
    TJ = collections.defaultdict(lambda: [0.0, 0.0, 0.0])                     # tract -> WAC [51+54, 54, 62]
    PB = collections.defaultdict(lambda: collections.defaultdict(float))       # place -> tract -> RAC bachelor's+ workers
    for ss in sorted({c[:2] for c in pieces}):
        st = bk.ST[ss]; up = st.upper(); yr = bk.LODES_YEAR.get(st, "2024"); place = {}
        with zipfile.ZipFile(bx.fetch(bk.BAF.format(ss=ss, ST=up))).open(f"BlockAssign_ST{ss}_{up}_INCPLACE_CDP.txt") as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
            for bl, pl in r:
                if pl:
                    place[bl] = ss + pl
        with gzip.open(bx.fetch(bk.LODES.format(st=st, jt="JT00", yr=yr)), "rt") as fh:
            r = csv.reader(fh); h = next(r); i51, i54, i62 = h.index("CNS09"), h.index("CNS12"), h.index("CNS16")
            for row in r:
                t = bx.tract_2020(row[0][:11])
                if t_unit.get(t) in pcounty:
                    v = TJ[t]; v[0] += int(row[i51]) + int(row[i54]); v[1] += int(row[i54]); v[2] += int(row[i62])
        with gzip.open(bx.fetch(RAC.format(st=st, yr=yr)), "rt") as fh:
            r = csv.reader(fh); h = next(r); ib = h.index("CD04")
            for row in r:
                pl = place.get(row[0])
                if pl:
                    t = bx.tract_2020(row[0][:11])
                    if t_unit.get(t) in pcounty:
                        PB[pl][t] += int(row[ib])

    # 1. invention: patents 2021-2025, split among inventors; US inventors' shares placed by place
    pats = {}
    for r in ztsv(bx.fetch(PV.format(f="g_patent"), "g_patent.tsv.zip")):
        if r.get("patent_type") == "utility" and (r.get("patent_date") or "")[:4] in ("2021", "2022", "2023", "2024", "2025") \
                and str(r.get("withdrawn", "0")) in ("0", "", "False", "false"):
            pats[r["patent_id"]] = 0
    loc = {}
    for r in ztsv(bx.fetch(PV.format(f="g_location_disambiguated"), "g_location_disambiguated.tsv.zip")):
        try:
            loc[r["location_id"]] = (r.get("disambig_city"), r.get("disambig_state"), r.get("disambig_country"),
                                     float(r["latitude"]), float(r["longitude"]),
                                     (r.get("state_fips") or "").zfill(2) + (r.get("county_fips") or "").zfill(3))
        except (TypeError, ValueError, KeyError):
            pass
    inv = collections.defaultdict(list)
    for r in ztsv(bx.fetch(PV.format(f="g_inventor_disambiguated"), "g_inventor_disambiguated.tsv.zip")):
        if r["patent_id"] in pats:
            inv[r["patent_id"]].append(r.get("location_id"))
    where, ncity = {}, collections.Counter()
    CT_REGION = {}      # Connecticut's old counties (PatentsView codes) -> planning regions, by the tract crosswalk majority
    ctc = collections.defaultdict(collections.Counter)
    for r in xw:
        if r["county_fips_2020"].startswith("09"):
            ctc[r["county_fips_2020"]][r["county_fips"]] += 1
    CT_REGION.update({k: v.most_common(1)[0][0] for k, v in ctc.items()})

    def loc_cells(lid):
        if lid in where:
            return where[lid]
        L = loc.get(lid); out = None
        if L and L[2] == "US":
            c, pc = at_point(L[3], L[4])
            c = CT_REGION.get(L[5], L[5]) if L[5] and L[5][2:] != "000" else c    # the county PatentsView codes (as the county file)
            if pc and pcounty[pc[0][0]] != c:
                pc = None
            if c in pieces and pc is None:     # a point outside its county's pieces (in the bay, say): the nearest piece
                pt = Point(L[4], L[3]); u = min(((pp, g.distance(pt)) for pp, cc, g in P if cc == c), key=lambda t: t[1])[0]
                pc = [(u, None, 1.0)]
            if c in pieces:
                cand = [g for g, *_ in gaz.get((L[1], norm(L[0])), [])]
                tc = [(t, w) for g in cand for t, w in PB.get(g, {}).items() if pcounty.get(t_unit.get(t)) == c and w > 0]
                if tc:
                    tot = sum(w for _, w in tc); out = [(t_unit[t], t_sa.get(t), w / tot) for t, w in tc]; ncity["place"] += 1
                else:
                    out = pc; ncity["point"] += 1
        where[lid] = out
        return out
    for pid, lids in inv.items():
        n = len(lids)
        for lid in lids:
            add(loc_cells(lid), "patents", 1.0 / n)

    # 2. research: HERD institutions at their IPEDS coordinates; NIH grants to non-university nonprofits by district
    hd = collections.defaultdict(list)
    z = zipfile.ZipFile(bx.fetch(HD))
    for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig", errors="replace")):
        try:
            hd[r["COUNTYCD"].zfill(5)].append((words(r["INSTNM"]), float(r["LATITUDE"]), float(r["LONGITUD"]), r["INSTNM"]))
        except (ValueError, KeyError):
            pass
    nherd, unherd = 0, []
    for name, c, rd in det["institutions"]:
        if c not in pieces or rd <= 0:
            continue
        cand = [x for k in USA_COUNTIES.get(c, [c]) for x in hd.get(k, [])] + (hd.get(c, []) if c in USA_COUNTIES else [])
        w = words(name)
        best = max(cand, key=lambda x: len(w & x[0]) / max(1, len(w | x[0])), default=None)
        if name in HERD_PT:
            cells = at_point(*HERD_PT[name])[1]
        else:
            cells = at_point(best[1], best[2])[1] if best and len(w & best[0]) >= max(1, len(w) // 2) else None
        if not cells or pcounty[cells[0][0]] != c:
            unherd.append(name); continue
        add(cells, "rd_raw", rd); add(cells, "rd_sqrt", math.sqrt(rd)); nherd += 1
    usa_cty = {c: USA_COUNTIES.get(c, [c]) for c in pieces}
    pool = collections.defaultdict(list)
    for r in xw:
        pool[r["county_fips_2020"]].append(r["tract_geoid"])
    tll = {}
    want_t = {t for ks in usa_cty.values() for k in ks for t in pool[k]}
    with open(bx.fetch(CENPOP), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            g = r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]
            if g in want_t:
                tll[g] = (float(r["LATITUDE"]), float(r["LONGITUDE"]))
    cds = []
    for ss in sorted({t[:2] for t in want_t}):
        for f in bx.arcgis(CD, where=f"STATE='{ss}'", fields="GEOID,STATE"):
            if f.get("geometry"):
                cds.append((f["properties"]["GEOID"], shape(f["geometry"])))
    cdt = STRtree([g for _, g in cds])
    tcd = {}
    for t in want_t:
        if t in tll:
            pt = Point(tll[t][1], tll[t][0]); hit = [cds[k][0] for k in cdt.query(pt) if cds[k][1].covers(pt)]
            tcd[t] = hit[0] if hit else None
    for c, ks in usa_cty.items():
        for uc in ks:
            for d, amt in nih_np(uc, bk.ST[uc[:2]].upper()).items():
                if amt <= 0:
                    continue
                ts = [t for t in pool[uc] if tcd.get(t) == d] or list(pool[uc])
                w = [(t, TJ[t][2]) for t in ts]; tot = sum(x for _, x in w)
                if tot > 0:
                    add([(t_unit[t], t_sa.get(t), x / tot) for t, x in w if pcounty.get(t_unit.get(t)) == c], "nih", amt)

    # 3. SBIR/STTR awards 2019-2023 at the company ZIP, spread by professional-services jobs
    zt = collections.defaultdict(list)
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            if r["GEOID_ZCTA5_20"] and t_unit.get(r["GEOID_TRACT_20"]) in pcounty and float(r["AREALAND_TRACT_20"] or 0) > 0:
                zt[r["GEOID_ZCTA5_20"]].append((r["GEOID_TRACT_20"], float(r["AREALAND_PART"]) / float(r["AREALAND_TRACT_20"])))
    nsbir = 0
    with open(bx.fetch(SBIR), encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            if (r.get("Award Year") or "") not in ("2019", "2020", "2021", "2022", "2023"):
                continue
            try:
                amt = float((r.get("Award Amount") or "0").replace(",", "").replace("$", ""))
            except ValueError:
                continue
            ts = zt.get((r.get("Zip") or "")[:5])
            if not ts or amt <= 0:
                continue
            ws = [(t, TJ[t][1] * s) for t, s in ts]
            if sum(w for _, w in ws) <= 0:
                ws = list(ts)
            tot = sum(w for _, w in ws); byc = collections.defaultdict(list)
            for t, w in ws:
                byc[pcounty[t_unit[t]]].append((t_unit[t], t_sa.get(t), w / tot))
            for c, cells in byc.items():
                add(cells, "sbir", amt); nsbir += 1

    # 4. LODES workplace jobs (tech) and QCEW totals
    for t, v in TJ.items():
        add([(t_unit[t], t_sa.get(t), 1.0)], "tech", v[0])
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv"))):
        if r["level"] == "total" and r["unit_id"] in pcounty and r["emplvl"] not in ("", None):
            raw[r["unit_id"]]["qall"] = float(r["emplvl"])
    for p in pcounty:
        raw[p]["pop"] = pop25[p]
        for j, s in enumerate(sub_of_piece.get(p, [])):
            for src, key in (("qall", "u_jobs"), ("pop", "u_pop"), ("est", "est_total"), ("j54", "jobs_54")):
                ks = (sk.get(key) or sk["u_pop"]).get(p)
                raw[s][src] = (raw[p][src] if src in ("qall", "pop") else 1.0) * (ks[j] if ks else 0.0)

    keys = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys.csv"))):
        if r["key_id"] in ("est_total", "jobs_54", "jobs_61", "jobs_62", "jobs_total", "jobs_51"):
            keys[r["key_id"]][r["piece_id"]] = float(r["share"])
    for p in pcounty:                                                     # the keyed components: shares straight from the keys
        raw[p]["est"] = keys["est_total"].get(p, 0.0); raw[p]["j54"] = keys["jobs_54"].get(p, 0.0)
    FBK = {"patents": "jobs_54", "rd_sqrt": "jobs_61", "rd_raw": "jobs_61", "nih": "jobs_62", "tech": "jobs_54", "sbir": "jobs_54",
           "qall": "jobs_total"}
    SRC = {"p_inv": "patents", "patents": "patents", "rd": "rd_sqrt", "rd_raw": "rd_raw", "nih_np": "nih", "p_tech": "tech",
           "tech": "tech", "alloc": "tech", "p_form": "est", "apps": "est", "sbir": "sbir", "formd": "j54", "formd_raw": "j54",
           "jobs": "qall", "fill": "qall"}
    DERIVED = {"pts", "p_res", "p_cap"}
    assert set(fields) == set(SRC) | DERIVED, set(fields) ^ (set(SRC) | DERIVED)
    mix = ic.get("research_mix", {"herd": 0.8, "nih_nonprofit": 0.2})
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
        res_ = [1000 * W["res"] * (mix["herd"] * out[x][FI["rd"]] / T["rd"] + mix["nih_nonprofit"] * out[x][FI["nih_np"]] / T["nih_np"])
                for x in areas]
        cap_ = [1000 * W["cap"] * 0.5 * (out[x][FI["formd"]] / T["formd"] + out[x][FI["sbir"]] / T["sbir"]) for x in areas]
        for comp, vals in (("p_res", res_), ("p_cap", cap_)):
            t = sum(vals); cv = row[FI[comp]] or 0.0
            for x, v in zip(areas, vals):
                out[x][FI[comp]] = cv * v / t if t else cv / len(areas)
        for x in areas:
            out[x][FI["pts"]] = sum(out[x][FI[k]] for k in ("p_inv", "p_res", "p_tech", "p_form", "p_cap"))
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
    chk = sorted(((round(sum(raw[p]["patents"] for p in ps)), round(ic["rows"][c][FI["patents"]]), c) for c, ps in split.items()
                  if c in ic["rows"]), key=lambda t: -t[1])[:6]
    res = {"pillar": "innovation", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; pieces of "
           "the split counties and their subareas from inventors, campuses, NIH by district, SBIR by ZIP and LODES jobs",
           "fields": fields, "field_labels": ic.get("field_labels", {}), "weights": W,
           "method": {f: SRC.get(f, "derived from its parts, closed to the county") for f in fields}, "rows": rows, "subareas": srows}
    for k in ("totals", "research_mix"):
        if k in ic:
            res[k] = ic[k]
    p = os.path.join(HERE, "innovation_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"innovation_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); largest "
          f"piece-sum gap {worst:.1e}; patents {len(inv):,}, inventor locations in county pieces {dict(ncity)}; patents placed vs "
          f"county file (largest): {chk}; HERD institutions placed {nherd} (unmatched: {unherd}); SBIR award placements {nsbir:,}; "
          f"fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
