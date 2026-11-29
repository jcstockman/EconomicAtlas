"""Public Sector & Institutions on atlas units (docs/specs/layers.md, Pillars on atlas units).

The eighth pillar rebuilt on atlas units (Functions: Government & Defense in the adopted map), with its v1 components:
the adopted map's changes (state universities and university grants to Universities & Research, state hospitals out of
state government, SBIR and lab-operator contracts out of contracts) wait for Universities & Research and Health Care.
Whole-county units keep the county's published row (data/pillars/public/counties.json). The pieces of split counties,
and the subareas of every county piece, take each county value x their share from the component's source:
  federal civilian (25%)   p_fed, fedjobs, postal     QCEW 2025 federal jobs (ownership 1), allocated by the government keys
                                                      as for Base (federal civilian: ACS-calibrated places, then LODES)
  military (20%)           p_mil, mil                 ACS 2020-2024 B23025_006, armed forces, summed from tracts (exact)
  state government (15%)   p_state, statejobs, fill   QCEW 2025 state jobs (ownership 2), allocated as for Base
  local government         localjobs                  QCEW 2025 local jobs (ownership 3), allocated as for Base
  federal contracts (20%)  p_con, contracts           USAspending FY2025 contract obligations (types A-D, NAICS 524114 out)
                                                      by place of performance, for the county by 119th congressional district;
                                                      each county-district part spread over its tracts by professional-
                                                      services jobs (LODES 8 WAC 2024, NAICS 54)
  federal grants (10%)     p_gra, grants              USAspending FY2025 project grants and cooperative agreements (types 04,
                                                      05) to higher-education and nonprofit recipients, the same way, by
                                                      education jobs (NAICS 61)
  federal labs (10%)       p_lab, labrd               the county file's FFRDCs at their sites (public_labs.csv); sqrt per lab
  pop, jobs, alloc                                    2025 sub-county population; QCEW 2025 total jobs
  pts                                                 the sum of the component points
Tracts go to districts by their 2020 centre of population (TIGERweb 119th Congressional Districts); obligations with no
district, or with one that holds none of the county's tract centres, are spread over the whole county the same way. Connecticut's
Capitol region takes the Hartford and Tolland County figures, which USAspending still reports, restricted to its tracts.
Where a source has nothing in a county's pieces, the sector's allocation key is used, then population. Pieces add up
exactly to their county in every field. The government employment mix stays keyed.
Writes public_units.json next to this script (published as data/pillars/public/units.json).
usage: python3 build_public_units.py --cache DIR --pillars DIR [--geo DIR]   (geo: the atlas's data/geo, default DIR/../geo)
needs shapely.
"""
import argparse, collections, csv, gzip, json, math, os, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402

USA = "https://api.usaspending.gov/api/v2/search/spending_by_geography/"
FY = {"start_date": "2024-10-01", "end_date": "2025-09-30"}
CD = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Legislative/MapServer/4"
CENPOP = "https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt"
USA_COUNTIES = {"09110": ["09003", "09013"]}   # Connecticut planning region -> the old counties USAspending reports


def usaspending(kind, cty):
    """{district GEOID: obligations $} for one county (state FIPS + county FIPS), FY2025, by place of performance."""
    flt = {"time_period": [FY], "place_of_performance_locations": [{"country": "USA", "state": STUSPS[cty[:2]], "county": cty[2:]}]}
    if kind == "contracts":
        flt.update({"award_type_codes": ["A", "B", "C", "D"], "naics_codes": {"exclude": ["524114"]}})
    else:
        flt.update({"award_type_codes": ["04", "05"], "recipient_type_names": ["higher_education", "nonprofit"]})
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
    return bx.cached(f"usaspending {kind} {cty} FY2025 district", run, f"USAspending spending_by_geography {kind} {cty}")["results"]


STUSPS = {}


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

    pc = json.load(open(v1_counties(a.pillars, "public")))
    det = json.load(open(os.path.join(a.pillars, "public", "detail.json")))
    fields = pc["fields"]; FI = {f: i for i, f in enumerate(fields)}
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
    for ss, ab in ((k, v.upper()) for k, v in bk.ST.items()):
        STUSPS[ss] = ab
    raw = collections.defaultdict(lambda: collections.defaultdict(float))

    def add(cells, src, v):
        for p, s, w in cells or []:
            raw[p][src] += v * w
            if s:
                raw[s][src] += v * w

    # 1. military: ACS B23025_006, tract sums
    ptracts = {t for t, p in t_unit.items() if p in pcounty}
    for t, v in bk.acs_table("B23025", ptracts).items():
        add([(t_unit[t], t_sa.get(t), 1.0)], "mil", v.get("B23025_006") or 0.0)

    # 2. contracts and grants: USAspending by county x district, spread over tracts by LODES jobs
    usa_cty = {c: USA_COUNTIES.get(c, [c]) for c in pieces}
    pool = collections.defaultdict(list)                      # USAspending county -> its 2020 tracts
    for r in xw:
        pool[r["county_fips_2020"]].append(r["tract_geoid"])
    want_t = {t for c in usa_cty.values() for k in c for t in pool[k]}
    TJ = collections.defaultdict(lambda: [0.0, 0.0])           # tract -> [NAICS 54, NAICS 61] jobs
    for ss in sorted({t[:2] for t in want_t}):
        st = bk.ST[ss]
        with gzip.open(bx.fetch(bk.LODES.format(st=st, jt="JT00", yr=bk.LODES_YEAR.get(st, "2024"))), "rt") as fh:
            r = csv.reader(fh); h = next(r); i54, i61 = h.index("CNS12"), h.index("CNS15")
            for row in r:
                t = bx.tract_2020(row[0][:11])
                if t in want_t:
                    v = TJ[t]; v[0] += int(row[i54]); v[1] += int(row[i61])
    tll = {}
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

    def cd_of(t):
        if t not in tll:
            return None
        pt = Point(tll[t][1], tll[t][0])
        hit = [cds[k][0] for k in cdt.query(pt) if cds[k][1].covers(pt)]
        return hit[0] if hit else (cds[min(cdt.query(pt.buffer(0.2)), key=lambda k: cds[k][1].distance(pt))][0] if len(cdt.query(pt.buffer(0.2))) else None)
    tcd = {t: cd_of(t) for t in want_t}
    gap = collections.Counter()
    for c, ks in usa_cty.items():
        for kind, k_ in (("contracts", 0), ("grants", 1)):
            for uc in ks:
                byd = usaspending(kind, uc)
                for d, amt in byd.items():
                    if amt <= 0:
                        continue
                    ts = [t for t in pool[uc] if tcd.get(t) == d]
                    if not ts:     # no district (blank), or one that holds none of the county's tract centres: the county
                        ts = list(pool[uc]); gap[kind + " spread over the county"] += amt
                    w = [(t, TJ[t][k_]) for t in ts]
                    if sum(x for _, x in w) <= 0:
                        w = [(t, TJ[t][0] + TJ[t][1] + 1e-9) for t in ts]
                    tot = sum(x for _, x in w)
                    if not ts or tot <= 0:
                        gap[kind] += amt; continue
                    cells = [(t_unit[t], t_sa.get(t), x / tot) for t, x in w if t_unit.get(t) in pcounty and pcounty[t_unit[t]] == c]
                    add(cells, kind, amt / 1e6)

    # 3. federal labs at their sites (sqrt per lab, by the county file's county shares)
    P, SA = [], collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            P.append((f["properties"]["unit_id"], f["properties"]["county_fips"], shape(f["geometry"])))
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))
    sites = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(HERE, "public_labs.csv"))):
        sites[(r["lab"], r["county_fips"])].append((float(r["lat"]), float(r["lon"])))
    nlab, unplaced = 0, []
    for name, rd, shares_ in det["labs"]:
        for c, s in shares_.items():
            if c not in pieces:
                continue
            pts = sites.get((name, c))
            if not pts:
                unplaced.append(name); cells = [(p, None, 1.0 / len(pieces[c])) for p in pieces[c]]
            else:
                lat, lon = pts[0]; pt = Point(lon, lat)
                cand = [(p, g) for p, cc, g in P if cc == c]
                hit = [p for p, g in cand if g.covers(pt)]
                p = hit[0] if hit else min(cand, key=lambda t: t[1].distance(pt))[0]
                sh = [x for x, g in SA.get(p, []) if g.covers(pt)]
                cells = [(p, sh[0] if sh else (min(SA[p], key=lambda t: t[1].distance(pt))[0] if SA.get(p) else None), 1.0)]
            add(cells, "lab", rd * s); add(cells, "lab_sqrt", math.sqrt(rd) * s); nlab += 1

    # 4. QCEW 2025 jobs by ownership (allocated as for Base, with the government keys)
    own = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv"))):
        if r["unit_id"] in pcounty and r["emplvl"] not in ("", None):
            if r["level"] == "ownership" and r["own_code"] in ("1", "2", "3"):
                own[r["unit_id"]][r["own_code"]] = float(r["emplvl"])
            elif r["level"] == "total":
                own[r["unit_id"]]["all"] = float(r["emplvl"])
    SUBKEY = {"q1": "jobs_federal", "q2": "jobs_state", "q3": "jobs_state_local", "qall": "u_jobs", "pop": "u_pop"}
    for p in pcounty:
        vals = {"q1": own[p].get("1", 0.0), "q2": own[p].get("2", 0.0), "q3": own[p].get("3", 0.0), "qall": own[p].get("all", 0.0),
                "pop": pop25[p]}
        for k, v in vals.items():
            raw[p][k] = v
            for j, s in enumerate(sub_of_piece.get(p, [])):
                ks = (sk.get(SUBKEY[k]) or sk["u_pop"]).get(p)
                raw[s][k] = v * (ks[j] if ks else 0.0)

    keys = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys.csv"))):
        if r["key_id"] in ("jobs_federal", "jobs_state", "jobs_state_local", "jobs_54", "jobs_61", "res_armed_forces", "jobs_total"):
            keys[r["key_id"]][r["piece_id"]] = float(r["share"])
    FBK = {"q1": "jobs_federal", "q2": "jobs_state", "q3": "jobs_state_local", "mil": "res_armed_forces", "contracts": "jobs_54",
           "grants": "jobs_61", "lab": "jobs_54", "lab_sqrt": "jobs_54", "qall": "jobs_total"}
    SRC = {"p_fed": "q1", "fedjobs": "q1", "postal": "q1", "p_mil": "mil", "mil": "mil", "p_state": "q2", "statejobs": "q2",
           "fill": "q2", "localjobs": "q3", "p_con": "contracts", "contracts": "contracts", "p_gra": "grants", "grants": "grants",
           "p_lab": "lab_sqrt", "labrd": "lab", "pop": "pop", "jobs": "qall", "alloc": "qall"}
    assert set(fields) == set(SRC) | {"pts"}, set(fields) ^ (set(SRC) | {"pts"})
    PTS = [f for f in fields if f.startswith("p_")]
    rows, srows, fb = {}, {}, collections.Counter()
    for u in units:
        c = u["county_fips"]
        if c in pc["rows"] and c not in split:
            rows[u["unit_id"]] = pc["rows"][c]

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
        if c in pc["rows"]:
            for p, o in build(pc["rows"][c], ps, [pop25[p] for p in ps], c).items():
                rows[p] = rnd(o)
    for p, ss in sub_of_piece.items():
        if p in rows and ss:
            for s, o in build(rows[p], ss, [raw[s]["pop"] for s in ss], None).items():
                srows[s] = rnd(o)
    worst = max(abs(sum(rows[p][i] for p in ps) - pc["rows"][c][i]) / abs(pc["rows"][c][i])
                for c, ps in split.items() if c in pc["rows"] for i in range(len(fields)) if pc["rows"][c][i])
    # check: the county x district totals against the county file
    chk = sorted(((round(sum(raw[p]["contracts"] for p in ps)), round(pc["rows"][c][FI["contracts"]]), c) for c, ps in split.items()
                  if c in pc["rows"]), key=lambda t: -t[1])[:6]
    res = {"pillar": "public", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; pieces of the "
           "split counties and their subareas from QCEW ownership, ACS tracts, USAspending by district and placed labs",
           "fields": fields, "field_labels": pc.get("field_labels", {}), "weights": pc.get("weights"),
           "method": {f: SRC.get(f, "sum of the component points") for f in fields}, "rows": rows, "subareas": srows}
    if "totals" in pc:
        res["totals"] = pc["totals"]
    p = os.path.join(HERE, "public_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"public_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); largest piece-sum "
          f"gap {worst:.1e}; labs placed {nlab} (no site: {unplaced or 'none'}); USAspending $ without a matching district {({k: round(v / 1e6) for k, v in gap.items()}) or 'none'} (M); "
          f"contracts placed vs county file ($M, largest): {chk}; fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
