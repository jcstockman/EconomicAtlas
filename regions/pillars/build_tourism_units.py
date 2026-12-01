"""Tourism, Culture & Recreation on atlas units (docs/specs/layers.md, Pillars on atlas units).

The sixth pillar rebuilt on atlas units (Functions; adopted pillar map: as v1). Whole-county units keep the county's
published row (data/pillars/tourism/counties.json). The pieces of split counties, and their subareas, take each county
value x their share of the county from the component's source below the county:
  lodging (17.5%)          p_lodge, lodge, food, fill    QCEW 2025 NAICS 72 jobs, allocated as for Base (no 721 below counties)
  visitor-serving excess   p_exc, exc                    the piece's NAICS 71 + 72 jobs above the county's benchmark rate
  (17.5%)                                                (jobs per daytime resident for its daytime population class and
                                                         income, counties v1.1) x the piece's daytime population (residents
                                                         + QCEW jobs - k x ACS employed residents, from Outcomes' unit file)
  second homes (12.5%)     p_home, home                  ACS 2020-2024 B25004_006 (seasonal, recreational or occasional),
                                                         summed from tracts (exact)
  destinations (17.5%)     p_dest, visits, parkatt       national parks: each park's county part shared by the area of its
                                                         NPS boundary in each piece (NPS Land Resources Division boundaries);
                                                         small sites and resort complexes at their coordinates
                                                         (tourism_places.csv); p_dest by sqrt per destination, as the points are
  outdoor economy (10%)    p_out, outva, alloc           QCEW 2025 NAICS 71 jobs (the county figure is shared by the outdoor
                                                         industries since counties v1.1: 712, 713910-30, 721211, 721214, 487)
  culture and sports       p_cult, musrev, seats         museums, zoos, aquariums and botanical gardens (IRS Exempt
  (12.5%)                                                Organizations Business Master File, NTEE A50-A57, D50, C41) by ZIP,
                                                         sqrt per institution; major-league venues at their coordinates,
                                                         capacity x home games (tourism_places.csv, checked against the county
                                                         seats); the county's culture points are split into the two halves
  creative (12.5%)         p_crea, crea, film, bcast,    QCEW 2025 NAICS 51 jobs (512, 516, 5131) and 71 jobs (7115 artists)
                           pub, artists
  arts, j711, j712, j713                                 QCEW 2025 NAICS 71 jobs
  pop, jobs                                              2025 sub-county population; QCEW 2025 total jobs
  pts                                                    the sum of the component points
A ZIP is spread over its 2020 ZCTA's tracts by population x the share of each tract's land inside the ZCTA. Subareas
take their piece's QCEW-based values by the subarea keys (data/geo/subareas.json), the rest from the same tracts, park
boundaries and points (also in the counties kept whole as one piece). Pieces add up exactly to their county in every field. The activity mix stays keyed.
Writes tourism_units.json next to this script (published as data/pillars/tourism/units.json).
Needs outcomes_units.json next to this script (make outcomes).
usage: python3 build_tourism_units.py --cache DIR --pillars DIR [--geo DIR]   (geo: the atlas's data/geo, default DIR/../geo)
needs shapely.
"""
import argparse, collections, csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402

NPS = "https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/NPS_Land_Resources_Division_Boundary_and_Tract_Data_Service/FeatureServer/2"
IRS = "https://www.irs.gov/pub/irs-soi/eo{n}.csv"
CENPOP = "https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt"
MUSEUM_NTEE = ("A50", "A51", "A52", "A53", "A54", "A55", "A56", "A57", "D50", "C41")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    ap.add_argument("--geo")
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    from shapely.geometry import Point, shape
    from shapely.ops import unary_union

    tc = json.load(open(os.path.join(a.pillars, "tourism", "counties.json")))
    det = json.load(open(os.path.join(a.pillars, "tourism", "detail.json")))
    fields = tc["fields"]; FI = {f: i for i, f in enumerate(fields)}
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
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    SJ = json.load(open(os.path.join(geo, "subareas.json"))); sub_of_piece = SJ["subareas"]; sk = SJ["skeys"]
    raw = collections.defaultdict(lambda: collections.defaultdict(float))   # area (piece or subarea) -> source -> value

    # shapes of the split counties' pieces and subareas
    polys = collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            polys[f["properties"]["county_fips"]].append((f["properties"]["unit_id"], shape(f["geometry"])))
    sap = collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            sap[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))

    def at_point(c, lat, lon):
        pt = Point(lon, lat); cand = polys[c]
        hit = [p for p, g in cand if g.covers(pt)]
        p = hit[0] if hit else min(cand, key=lambda t: t[1].distance(pt))[0]
        sh = [s for s, g in sap.get(p, []) if g.covers(pt)]
        s = sh[0] if sh else (min(sap[p], key=lambda t: t[1].distance(pt))[0] if sap.get(p) else None)
        return [(p, s, 1.0)]

    def in_area(c, geom):
        """A polygon's parts in county c's pieces and subareas, by area (the nearest piece if it misses them)."""
        out, tot = [], 0.0
        for p, g in polys[c]:
            ia = g.intersection(geom).area if g.intersects(geom) else 0.0
            if ia <= 0:
                continue
            ss = [(s, sg.intersection(geom).area) for s, sg in sap.get(p, []) if sg.intersects(geom)]
            st = sum(x for _, x in ss)
            out += [(p, s, ia * x / st) for s, x in ss if x > 0] if st > 0 else [(p, None, ia)]
            tot += ia
        if tot <= 0:
            c0 = geom.representative_point()
            return at_point(c, c0.y, c0.x)
        return [(p, s, w / tot) for p, s, w in out]

    def add(cells, src, v):
        for p, s, w in cells:
            raw[p][src] += v * w
            if s:
                raw[s][src] += v * w

    # ZIP -> piece tracts by population x land share
    tpop = {}
    with open(bx.fetch(CENPOP), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            tpop[r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]] = float(r["POPULATION"])
    zt = collections.defaultdict(list)
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            if r["GEOID_ZCTA5_20"] and float(r["AREALAND_TRACT_20"] or 0) > 0:
                zt[r["GEOID_ZCTA5_20"]].append((r["GEOID_TRACT_20"], float(r["AREALAND_PART"]) / float(r["AREALAND_TRACT_20"])))

    def zip_cells(z):
        """{county: [(piece, subarea, w)]} for a ZIP's split-county part (shares within each county)."""
        ts = zt.get((z or "")[:5]); out = collections.defaultdict(list)
        if not ts:
            return out
        ws = [(t, tpop.get(t, 0.0) * s) for t, s in ts]
        if sum(w for _, w in ws) <= 0:
            ws = list(ts)
        for t, w in ws:
            p = t_unit.get(t)
            if p in pcounty and w > 0:
                out[pcounty[p]].append((p, t_sa.get(t), w))
        return out

    # 1. second homes: ACS B25004_006, tract sums
    tracts = {t for t, p in t_unit.items() if p in pcounty}
    b25004 = bk.acs_table("B25004", tracts)
    for t, v in b25004.items():
        p = t_unit[t]
        add([(p, t_sa.get(t), 1.0)], "home", v.get("B25004_006") or 0.0)

    # 2. destinations: parks by NPS boundary (sqrt per destination, grouped as in the county file), complexes and sites
    places = list(csv.DictReader(open(os.path.join(HERE, "tourism_places.csv"))))
    site_pt = {r["name"]: (r["county_fips"], float(r["lat"]), float(r["lon"])) for r in places if r["kind"] == "site"}
    grp_v = collections.Counter()
    for name, v, sh, how, grp in det["parks"]:
        grp_v[grp or name] += v
    want = [p for p in det["parks"] if set(p[2]) & set(pieces)]
    nps = {}
    if want:
        feats = bx.arcgis(NPS, fields="UNIT_CODE,UNIT_NAME,PARKNAME")
        for f in feats:
            if f.get("geometry"):
                nps.setdefault((f["properties"].get("UNIT_NAME") or "").lower(), []).append(shape(f["geometry"]))
    SUF = [(" NPRES", " National Preserve"), (" NHP", " National Historical Park"), (" NRA", " National Recreation Area"),
           (" NP for the Performing Arts", " National Park for the Performing Arts"), (" NBP", " National Battlefield Park"),
           (" NMEM", " National Memorial"), (" NHS", " National Historic Site"), (" NRRA", " National River and Recreation Area"),
           (" EHP", " Ecological and Historic Preserve"), (" MEM PKWY", " Memorial Parkway"), (" PKWY", " Parkway"),
           (" NM", " National Monument"), (" NS", " National Seashore"), (" NP", " National Park")]

    def alias(n):
        for x, y in SUF:          # longest first: NPRES before NP
            if n.endswith(x) or x + " " in n:
                return n.replace(x, y, 1)
        return n
    import unicodedata
    nk = lambda t: "".join(ch for ch in unicodedata.normalize("NFKD", t.lower().replace("&", "and")) if ch.isalnum())
    nps_n = {}
    for k, gs in nps.items():
        nps_n.setdefault(nk(k), []).extend(gs)
    how_placed = collections.Counter()
    for name, v, sh, how, grp in want:
        g = grp or name; root = math.sqrt(grp_v[g]) * v / grp_v[g]        # this park's part of its destination's sqrt
        gs = nps_n.get(nk(alias(name))) or nps_n.get(nk(name))
        geom = unary_union(gs) if gs else None
        for c, s in sh.items():
            if c not in pieces:
                continue
            if name in site_pt and site_pt[name][0] == c:
                cells = at_point(c, *site_pt[name][1:]); how_placed["point"] += 1
            elif geom is not None:
                cells = in_area(c, geom); how_placed["boundary"] += 1
            else:
                cells = [(p, None, 1.0 / len(pieces[c])) for p in pieces[c]]; how_placed["even (no boundary): " + name] += 1
            add(cells, "visits", v * s); add(cells, "dest_sqrt", root * s)
    for x in det["complexes"]:
        name, att, cs = x[0], x[1], x[2]
        for c, v in cs.items():
            if c in pieces:
                r = next(r for r in places if r["kind"] == "complex" and r["name"] == name)
                cells = at_point(c, float(r["lat"]), float(r["lon"]))
                add(cells, "parkatt", v); add(cells, "dest_sqrt", math.sqrt(att) * v / att)

    # 3. culture: venues (capacity x home games) and museums by ZIP (sqrt per institution)
    for r in places:
        if r["kind"] == "venue" and r["county_fips"] in pieces:
            add(at_point(r["county_fips"], float(r["lat"]), float(r["lon"])), "seats", float(r["capacity"]) * float(r["games"]))
    nmus = 0
    for n in (1, 2, 3, 4):
        with open(bx.fetch(IRS.format(n=n), f"irs_eo{n}.csv"), encoding="latin-1") as fh:
            for r in csv.DictReader(fh):
                if (r["NTEE_CD"] or "")[:3] in MUSEUM_NTEE and float(r["REVENUE_AMT"] or 0) > 0:
                    rev = float(r["REVENUE_AMT"])
                    for c, cells in zip_cells(r["ZIP"]).items():
                        t = sum(w for *_, w in cells)
                        cells = [(p, s, w / t) for p, s, w in cells]
                        add(cells, "musrev", rev); add(cells, "mus_sqrt", math.sqrt(rev)); nmus += 1

    # 4. QCEW 2025 jobs by sector (as for Base), and the excess over the county's benchmark rate
    q = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_pieces_detail.csv"))):
        if r["emplvl"] not in ("", None):
            q[r["piece_id"]][r["naics_sector"]] = float(r["emplvl"])
    sp.fill_qcew(q, a.pillars)
    qall = {r["unit_id"]: float(r["emplvl"]) for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv")))
            if r["level"] == "total" and r["emplvl"] not in ("", None)}
    # the county's benchmark: NAICS 71 + 722 jobs per daytime resident (counties v1.1); a piece's or subarea's daytime
    # population is its residents + its jobs - k x its employed residents (ACS, from Outcomes' unit file)
    eb = tc["excess_benchmark"]; kday = eb["k"]
    ou = json.load(open(os.path.join(HERE, "outcomes_units.json"))); OUF = {f: i for i, f in enumerate(ou["fields"])}
    emp = {x: max(0.0, r[OUF["clf"]] - r[OUF["unemp"]]) for x, r in list(ou["rows"].items()) + list(ou["subareas"].items())}
    daytime = lambda pop, jobs, x: max(0.5 * pop, pop + jobs - kday * emp.get(x, 0.0))
    for c, ps in pieces.items():                # every piece (subareas of counties kept whole as one piece too)
        crow = tc["rows"].get(c)
        if not crow:
            continue
        rate = eb["rate"].get(c, 0.0)
        for p in ps:
            j71, j72, j51 = (q[p].get(s, 0.0) for s in ("71", "72", "51"))
            vals = {"q71": j71, "q72": j72, "q51": j51, "qall": qall.get(p, 0.0), "pop": pop25[p],
                    "exc": max(0.0, j71 + j72 - rate * daytime(pop25[p], qall.get(p, 0.0), p))}
            ss = sub_of_piece.get(p, [])
            for k, v in vals.items():
                raw[p][k] = v
            for j, s in enumerate(ss):
                key = {"q71": "jobs_71", "q72": "jobs_72", "q51": "jobs_51", "qall": "u_jobs", "pop": "u_pop"}
                for k in key:
                    ks = (sk.get(key[k]) or sk["u_pop"]).get(p)
                    raw[s][k] = vals[k] * (ks[j] if ks else 0.0)
            # subareas' excess: their 71 + 72 jobs above the rate, scaled to the piece's
            se = [max(0.0, raw[s]["q71"] + raw[s]["q72"] - rate * daytime(raw[s]["pop"], raw[s]["qall"], s)) for s in ss]
            for s, x in zip(ss, se):
                raw[s]["exc"] = x

    SRC = {"p_lodge": "q72", "lodge": "q72", "food": "q72", "fill": "q72", "p_exc": "exc", "exc": "exc",
           "p_home": "home", "home": "home", "p_dest": "dest_sqrt", "visits": "visits", "parkatt": "parkatt",
           "p_out": "q71", "outva": "q71", "alloc": "q71", "musrev": "musrev", "seats": "seats",
           "arts": "q71", "j711": "q71", "j712": "q71", "j713": "q71", "film": "q51", "bcast": "q51", "pub": "q51", "artists": "q71",
           "pop": "pop", "jobs": "qall"}
    DERIVED = {"pts", "p_cult", "crea", "p_crea"}
    assert set(fields) == set(SRC) | DERIVED, set(fields) ^ (set(SRC) | DERIVED)
    seat_pt = 1000 * tc["weights"]["cult"] * 0.5 / tc["totals"]["seats"]       # culture points per seat (the seats half)
    rows, srows, fb = {}, {}, collections.Counter()
    for u in units:
        c = u["county_fips"]
        if c in tc["rows"] and c not in split:
            rows[u["unit_id"]] = tc["rows"][c]

    keys = collections.defaultdict(dict)                                  # the allocation keys (LODES), for sectors QCEW leaves empty
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys.csv"))):
        if r["key_id"] in ("jobs_51", "jobs_71", "jobs_72", "jobs_total"):
            keys[r["key_id"]][r["piece_id"]] = float(r["share"])
    FBK = {"q51": "jobs_51", "q71": "jobs_71", "q72": "jobs_72", "qall": "jobs_total"}

    def shares(areas, src, wts):
        vs = [raw[x][src] for x in areas]; t = sum(vs)
        if t > 0:
            return [v / t for v in vs], False
        kv = [keys[FBK[src]].get(x) for x in areas] if src in FBK else [None]
        if None not in kv and sum(kv) > 0:
            return [v / sum(kv) for v in kv], False
        t = sum(wts)
        return ([w / t for w in wts] if t else [1.0 / len(areas)] * len(areas)), True

    def build(row, areas, wts, tag):
        out = {x: [0.0] * len(fields) for x in areas}
        for f, src in SRC.items():
            v = row[FI[f]]
            if v:
                sh, used = shares(areas, src, wts)
                if used and tag:
                    fb[f + ":" + tag] += 1
                for x, w in zip(areas, sh):
                    out[x][FI[f]] = v * w
        seats_c = row[FI["seats"]] or 0.0
        cs = min(row[FI["p_cult"]], seats_c * seat_pt); cm = row[FI["p_cult"]] - cs     # the seats and museums halves
        msh, _ = shares(areas, "mus_sqrt", wts)
        ssh = [out[x][FI["seats"]] / seats_c if seats_c else 0.0 for x in areas]
        parts = [sum(out[x][FI[k_]] for k_ in ("film", "bcast", "pub", "artists")) for x in areas]; pt = sum(parts)
        for k, x in enumerate(areas):
            o = out[x]
            o[FI["p_cult"]] = cm * msh[k] + cs * ssh[k]
            share = parts[k] / pt if pt else 1.0 / len(areas)                    # creative jobs: the piece's share of the parts
            o[FI["crea"]] = (row[FI["crea"]] or 0.0) * share; o[FI["p_crea"]] = (row[FI["p_crea"]] or 0.0) * share
            o[FI["pts"]] = sum(o[FI[k_]] for k_ in ("p_lodge", "p_exc", "p_home", "p_dest", "p_out", "p_cult", "p_crea"))
        return out
    for c, ps in split.items():
        crow = tc["rows"].get(c)
        if crow is None:
            continue
        for p, o in build(crow, ps, [pop25[p] for p in ps], c).items():
            rows[p] = [round(x, 6 if abs(x) >= 1 else 10) for x in o]
    for p, ss in sub_of_piece.items():
        if p in rows and ss:   # (keys apply to pieces only: subareas fall back to population)
            for s, o in build(rows[p], ss, [raw[s]["pop"] for s in ss], None).items():
                srows[s] = [round(x, 6 if abs(x) >= 1 else 10) for x in o]
    worst = max(abs(sum(rows[p][i] for p in ps) - tc["rows"][c][i]) / abs(tc["rows"][c][i])
                for c, ps in split.items() if c in tc["rows"] for i in range(len(fields)) if tc["rows"][c][i])
    res = {"pillar": "tourism", "version": "2.1 (atlas units)", "unit": "atlas unit: whole counties as published; pieces of "
           "the split counties and their subareas from QCEW sectors, ACS tracts, park boundaries, venues, resorts and museums",
           "fields": fields, "field_labels": tc.get("field_labels", {}), "weights": tc.get("weights"),
           "method": {f: SRC.get(f, "derived (sum of parts; culture: museums sqrt share and seats share)") for f in fields},
           "rows": rows, "subareas": srows}
    if "totals" in tc:
        res["totals"] = tc["totals"]
    p = os.path.join(HERE, "tourism_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"tourism_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); largest "
          f"piece-sum gap {worst:.1e}; parks in split counties placed {dict(how_placed)}; museums placed {nmus:,}; "
          f"population fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
