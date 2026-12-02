"""Corporate Power on atlas units (docs/specs/layers.md, Pillars on atlas units).

The fourth pillar rebuilt on atlas units, and the first of the Functions (adopted pillar map: as v1). Corporate Power is
built from a ledger of 12,366 company sites with coordinates (data/pillars/cpi/core.json, locs): headquarters, divisional
headquarters, and regional offices and major sites, carrying each company's points (sqrt revenue, scaled to 1,000) by
the 60/25/15 split. Three quarters of the sites are geocoded only to their city: one point per city, shared by every
company there (a coordinate shared by 3+ companies is taken as a city point). The sites are placed:
  located sites      in the atlas unit containing them, and in the subarea of a county piece containing them
                     (regions/units/atlas_units.geojson, regions/pieces/subareas.geojson). A site whose county disagrees
                     with its ledger CBSA or metropolitan division moves to the nearest county inside them; NONMETRO sites
                     to the nearest county outside any CBSA (the county file's rule).
  city-level sites   in the Census place their city names (2020 Gazetteer: that name in the state, nearest to the point;
                     Honolulu is the CDP Urban Honolulu). The site goes to the county with most of the place's jobs inside
                     its CBSA and division, and is shared among that county's pieces and subareas by the place's jobs in
                     each (LODES 8 WAC blocks, 2024, Alaska and Michigan 2021; 2020 block assignment): management-of-
                     companies jobs (NAICS 55) for headquarters roles, all jobs for regional offices and major sites. A
                     city that is not a Census place (a township, a neighbourhood) is placed by its point.
  headquarters       (2026-12-01) a company's headquarters sites (roles H, C) move to its SEC EDGAR business address,
                     geocoded by the Census Bureau (cpi_hq_addresses.csv, from build_cpi_hq_addresses.py), when that lies
                     within 60 km of the ledger's point; such a site is then located, not city-level. cpi_core.json is the
                     ledger with those coordinates (published as data/pillars/cpi/core.json).
The fields:
  cp   command points located here: the points of every site
  hp   HQ points: the points of headquarters and co-headquarters sites (roles H and C)
  dp   directed points: each company's points, credited to its headquarters sites (H, C, or F: a foreign company's US
       headquarters) in proportion to their own points
  ss   secondary sites: divisional headquarters and regional offices and major sites (roles D and R)
  co   companies present: each company counts once, by its share of its sites here (at most 1)
Every unit, subarea and county is computed from its own sites; counties are the sums of their units (co: the companies
of the county). The county file (data/pillars/cpi/counties.json, v19) put each city point in the county containing it,
and many city points lie off their city: Atlanta's in DeKalb, Dallas's in Collin, Denver's in Adams, Minneapolis's in
Anoka, Philadelphia's in Delaware County. This build moves those sites to their city's county, so the county values
change there; the CBSA, division and CSA sums do not (the sites stay inside their CBSA and division).
Writes next to this script: cpi_units.json (atlas units and subareas; published as data/pillars/cpi/units.json) and
cpi_counties.json (the counties, replacing data/pillars/cpi/counties.json).
usage: python3 build_cpi_units.py --cache DIR --pillars DIR   (DIR: the atlas's data/pillars; its ../geo/crosswalk.json is read)
needs shapely.
"""
import argparse, collections, csv, gzip, io, json, os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402
ADD = ("cp", "hp", "dp", "ss")
GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_place_national.zip"
CITY_MIN = 3        # a coordinate shared by this many companies is a city point
HQ_KM = 60          # an EDGAR headquarters address further than this from the ledger's point is not used


def km(a, b):
    import math
    p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))
SUFFIX = r"\s+(city|town|village|borough|cdp|municipality|city and borough|urban county|consolidated government|" \
         r"metropolitan government|unified government|metro government)\b.*$"


def norm(s):
    s = re.sub(r"\bst\.?\s", "saint ", s.lower()); s = re.sub(r"\bft\.?\s", "fort ", s).replace("-", " ")
    s = re.sub(r"\(balance\)", "", s); s = re.sub(SUFFIX, "", s.strip())
    return re.sub(r"[^a-z ]", "", s).strip()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    core = json.load(open(os.path.join(a.pillars, "cpi", "core.json")))
    cty = json.load(open(os.path.join(a.pillars, "cpi", "counties.json")))
    xw = json.load(open(os.path.join(a.pillars, "..", "geo", "crosswalk.json")))["counties"]
    fields = cty["fields"]
    assert set(fields) == set(ADD) | {"co"}, fields
    units = list(csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))))   # Puerto Rico included, as in the county file
    pieces = collections.defaultdict(list)
    for u in units:
        if u["unit_type"] == "piece":
            pieces[u["county_fips"]].append(u["unit_id"])
    pieces = {c: sorted(ps) for c, ps in pieces.items()}
    for c in sp.parents():   # whole counties with subareas: their own parent, like a county kept whole as one piece
        pieces.setdefault(c, [c])
    split = {c for c, ps in pieces.items() if len(ps) > 1}

    # place every site in an atlas unit: the unit containing it (else the nearest), then the CBSA / division rule
    gj = json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]
    U = [(f["properties"]["unit_id"], f["properties"]["county_fips"], shape(f["geometry"])) for f in gj]
    tree = STRtree([g for _, _, g in U])
    cb = lambda c: (xw.get(c) or [None] * 9)
    in_cbsa = collections.defaultdict(list)
    for j, (u, c, g) in enumerate(U):
        x = cb(c); in_cbsa[(x[2] or "", None)].append(j); in_cbsa[(x[2] or "", x[3])].append(j)
    near = lambda pt, js: min(js, key=lambda j: U[j][2].distance(pt))
    locs = core["locs"]; site_unit, moved = [], 0
    # headquarters at their SEC EDGAR business address (build_cpi_hq_addresses.py), when it lies within HQ_KM of the ledger point
    hq_moved, hqp = 0, os.path.join(HERE, "cpi_hq_addresses.csv")
    if os.path.exists(hqp):
        hq = {int(r["company_id"]): (float(r["lat"]), float(r["lon"])) for r in csv.DictReader(open(hqp)) if r["lat"]}
        for l in locs:
            g = hq.get(l[0])
            if g and l[1] in ("H", "C") and km(g, (l[7], l[8])) <= HQ_KM and (round(l[7], 4), round(l[8], 4)) != (round(g[0], 4), round(g[1], 4)):
                l[7], l[8] = round(g[0], 5), round(g[1], 5); l[10] = "SEC EDGAR business address"; hq_moved += 1
        json.dump(core, open(os.path.join(HERE, "cpi_core.json"), "w"), separators=(",", ":"))
    cbsa_of = lambda l: "" if l[6] == "NONMETRO" else l[6]   # NONMETRO: a site outside any CBSA
    for l in locs:
        cbsa, lat, lon, div = cbsa_of(l), l[7], l[8], l[12]
        pt = Point(lon, lat)
        hit = [j for j in tree.query(pt) if U[j][2].covers(pt)]
        j = hit[0] if hit else near(pt, list(tree.query(pt.buffer(1.0))) or range(len(U)))
        x = cb(U[j][1])
        if (cbsa or l[6]) and ((x[2] or "") != cbsa or (div and x[3] != div)):
            js = in_cbsa.get((cbsa, div or None)) or in_cbsa.get((cbsa, None))
            if js:
                j = near(pt, js); moved += 1
        site_unit.append(U[j][0])

    # subareas of the pieces (for located sites)
    sj = json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]
    SA = collections.defaultdict(list)
    for f in sj:
        SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))

    def sub_of(p, pt):
        if p not in SA:
            return None
        hit = [s for s, g in SA[p] if g.covers(pt)]
        return hit[0] if hit else min(SA[p], key=lambda t: t[1].distance(pt))[0]

    # city points and the Census places they name
    ncos = collections.defaultdict(set)
    for l in locs:
        ncos[(round(l[7], 4), round(l[8], 4))].add(l[0])
    city_pt = lambda l: len(ncos[(round(l[7], 4), round(l[8], 4))]) >= CITY_MIN
    gaz = collections.defaultdict(list)
    with zipfile.ZipFile(bx.fetch(GAZ)) as z:
        with z.open(z.namelist()[0]) as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
            for row in r:
                d = dict(zip(h, [x.strip() for x in row]))
                gaz[(d["USPS"], norm(d["NAME"]))].append((d["GEOID"], float(d["INTPTLAT"]), float(d["INTPTLONG"])))
    gaz[("HI", "honolulu")] = gaz[("HI", "urban honolulu")]   # Honolulu is the CDP "Urban Honolulu"
    by_prefix = collections.defaultdict(list)
    for (st, n), v in gaz.items():
        by_prefix[(st, n.split(" ")[0])].append((n, v))

    def place_of(l):
        st, n = l[5], norm(l[4])
        c = gaz.get((st, n)) or [x for m, v in by_prefix.get((st, n.split(" ")[0] if n else ""), []) if m.startswith(n + " ") for x in v]
        if not c:
            return None
        return min(c, key=lambda t: (t[1] - l[7]) ** 2 + (t[2] - l[8]) ** 2)[0]
    city_place = {i: place_of(l) for i, l in enumerate(locs) if city_pt(l)}
    want = {g for g in city_place.values() if g}
    # the places' jobs by county, unit and subarea (LODES 8 WAC 2024 blocks; 2020 block assignment)
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    PJ = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0, 0.0])); lodes_yr = {}   # place -> (unit, subarea) -> [all, NAICS 55]
    for ss in sorted({g[:2] for g in want} & set(bk.ST)):
        st = bk.ST[ss]; up = st.upper(); blk = {}
        with zipfile.ZipFile(bx.fetch(bk.BAF.format(ss=ss, ST=up))).open(f"BlockAssign_ST{ss}_{up}_INCPLACE_CDP.txt") as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
            for bl, pl in r:
                if pl and ss + pl in want:
                    blk[bl] = ss + pl
        if not blk:
            continue
        for yr in [bk.LODES_YEAR.get(st, "2024"), "2023", "2022", "2021"]:   # the latest year LODES has for the state
            try:
                wac = bx.fetch(bk.LODES.format(st=st, jt="JT00", yr=yr)); break
            except Exception:
                p_ = os.path.join(a.cache, bk.LODES.format(st=st, jt="JT00", yr=yr).rsplit("/", 1)[1])
                if os.path.exists(p_) and not os.path.getsize(p_):
                    os.remove(p_)
        lodes_yr[st] = yr
        with gzip.open(wac, "rt") as fh:
            r = csv.reader(fh); h = next(r); ia, im = h.index("C000"), h.index("CNS13")
            for row in r:
                pl = blk.get(row[0])
                if pl:
                    t = bx.tract_2020(row[0][:11]); u = t_unit.get(t)
                    if u:
                        v = PJ[pl][(u, t_sa.get(t))]; v[0] += int(row[ia]); v[1] += int(row[im])
    ucty = {u: c for u, c, _ in U}

    # where each site goes: [(unit, subarea or None, weight)]
    cells, n_city, n_city_split = [], 0, 0
    for i, l in enumerate(locs):
        pl = city_place.get(i); pj = PJ.get(pl) if pl else None
        cbsa = cbsa_of(l)
        if pj:
            byc = collections.Counter()
            for (u, s), v in pj.items():
                x = cb(ucty[u])
                if (x[2] or "") == cbsa and (not l[12] or x[3] == l[12]):   # a site outside any CBSA stays outside
                    byc[ucty[u]] += v[0]
            if byc:
                n_city += 1
                c = byc.most_common(1)[0][0]
                k = 1 if l[1] in "HCFD" else 0
                cs = [(u, s, v[k]) for (u, s), v in pj.items() if ucty[u] == c]
                if sum(w for *_, w in cs) <= 0:
                    cs = [(u, s, v[0]) for (u, s), v in pj.items() if ucty[u] == c]
                t = sum(w for *_, w in cs)
                if t > 0:
                    n_city_split += c in split
                    cells.append([(u, s, w / t) for u, s, w in cs if w > 0]); continue
        cells.append([(site_unit[i], sub_of(site_unit[i], Point(l[8], l[7])), 1.0)])

    # each site's contribution to the five fields
    cpts, dirp = collections.Counter(), collections.Counter()
    for l in locs:
        cpts[l[0]] += l[2]
        if l[1] in "HCF":
            dirp[l[0]] += l[2]

    def contrib(l):
        return {"cp": l[2], "hp": l[2] if l[1] in "HC" else 0.0,
                "dp": cpts[l[0]] * l[2] / dirp[l[0]] if l[1] in "HCF" and dirp[l[0]] else 0.0,
                "ss": 1.0 if l[1] in "DR" else 0.0}
    raw = collections.defaultdict(lambda: collections.defaultdict(float))     # area -> field -> raw sum
    cos = collections.defaultdict(collections.Counter)                         # area -> company -> site weight
    for i, l in enumerate(locs):
        cv = contrib(l)
        for u, sa, w in cells[i]:
            for area in (u, sa):
                if area is None:
                    continue
                for f, v in cv.items():
                    raw[area][f] += v * w
                cos[area][l[0]] += w

    # rows: every atlas unit, subarea and county from its own sites (counties are the sums of their units)
    rnd = lambda r: [round(x, 6) for x in r]
    present = lambda area: sum(min(1.0, w) for w in cos[area].values())   # a company counts once, by its share of sites here
    row_of = lambda area: [raw[area][f] for f in ADD[:3]] + [raw[area]["ss"], present(area)]
    assert fields == ["cp", "hp", "dp", "ss", "co"], fields
    rows = {u["unit_id"]: rnd(row_of(u["unit_id"])) for u in units if raw.get(u["unit_id"]) and raw[u["unit_id"]]["cp"] > 0}
    srows = {s_: rnd(row_of(s_)) for ss in SA.values() for s_, _ in ss if raw.get(s_) and raw[s_]["cp"] > 0}
    crows = {}
    for i, l in enumerate(locs):
        for u, _, w in cells[i]:
            cos["c" + ucty[u]][l[0]] += w
    # (review 2026-12-01) companies present in CBSAs, metropolitan divisions and CSAs: each company once per area (co is not
    # additive, so the viewer reads these instead of summing counties)
    lv_cos = {lv: collections.defaultdict(collections.Counter) for lv in ("cbsa", "div", "csa")}
    for i, l in enumerate(locs):
        for u, _, w in cells[i]:
            x = cb(ucty[u])
            for lv, key in (("cbsa", x[2]), ("div", x[3] or x[2]), ("csa", x[4])):
                if key:
                    lv_cos[lv][key][l[0]] += w
    levels = {lv: {k: round(sum(min(1.0, w) for w in cs.values()), 3) for k, cs in d.items()} for lv, d in lv_cos.items()}
    for u in units:
        k = u["unit_id"]; c = "c" + u["county_fips"]
        if k in rows:
            r = crows.setdefault(u["county_fips"], [0.0] * 5)
            for j in range(4):
                r[j] += rows[k][j]
    for c, r in crows.items():
        r[4] = present("c" + c)
    crows = {c: rnd(r) for c, r in sorted(crows.items())}

    # checks: the CBSA, division and CSA sums equal the ledger's (core.json), as in the atlas's rollup check
    worst = {}
    for lv, key, lst in (("cbsa", 2, core["metros"]), ("div", 3, core["divs"]), ("csa", 4, core["csas"])):
        tot = collections.Counter()
        for c, r in crows.items():
            k = cb(c)[key]
            if k:
                tot[k] += r[0]
        gaps = sorted(((abs(tot[m["c"]] - m["cp"]), m["sn"]) for m in lst), reverse=True)
        worst[lv] = (round(gaps[0][0], 3), sum(1 for g, _ in gaps if g > 0.011))
    old = cty["rows"]
    moves = sorted(((round(crows.get(c, [0])[0] - old.get(c, [0])[0], 2), c) for c in set(crows) | set(old)), key=lambda t: -abs(t[0]))
    sub_gap = max((abs(sum(srows.get(s_, [0])[0] for s_, _ in ss) - rows.get(p_, [0])[0]) for p_, ss in SA.items() if p_ in rows), default=0)
    meta = {"version": "v19.2 (atlas units)", "fields": fields, "field_labels": cty.get("field_labels", {}), "additive": list(ADD),
            "method": "Ledger sites placed by their coordinates (the county containing them; a site whose county disagrees with its "
                      "ledger CBSA or metropolitan division moves to the nearest county inside them). Sites geocoded only to a city "
                      "point (a coordinate shared by 3+ companies) go to the Census place their city names: to the county with most "
                      "of the place's jobs inside the site's CBSA and division, shared among that county's pieces and subareas by "
                      "the place's jobs there (LODES 8 WAC 2024; management-of-companies jobs for headquarters, all jobs for other "
                      "sites)."}
    res = dict(pillar="cpi", unit="atlas unit (whole counties and the pieces of split counties) and the subareas of pieces",
               rows=rows, subareas=srows, **meta)
    p = os.path.join(HERE, "cpi_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    pc = os.path.join(HERE, "cpi_counties.json")
    json.dump(dict(pillar="cpi", unit="county (2023 FIPS)", rows=crows, co_levels=levels, **meta), open(pc, "w"), separators=(",", ":"))
    print(f"cpi_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); cpi_counties.json: "
          f"{len(crows):,} counties (county file: {len(old):,}); sites {len(locs):,} ({hq_moved} headquarters at EDGAR addresses; {moved} moved by the CBSA rule; "
          f"{n_city:,} city-level sites shared by place jobs; {len(city_place) - n_city:,} city points kept as points); "
          f"rollup gaps (largest, areas over 0.01) {worst}; largest subarea-sum gap {sub_gap:.1e}; "
          f"largest county changes from the county file: {moves[:12]}; LODES years not 2024: "
          f"{ {k: v for k, v in lodes_yr.items() if v != '2024'} }")


if __name__ == "__main__":
    main()
