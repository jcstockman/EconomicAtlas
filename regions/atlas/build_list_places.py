"""Where the facilities the pillar views list by name lie inside their county (geography release 1.8).

The area panels list named facilities (largest hospitals, banking headquarters, advisers, nonprofits, national labs,
refineries, power plants, parks, theme park complexes, airports, ports) from each pillar's detail file, which places
each in a county. At the atlas levels a county with pieces or subareas is more than one unit, and a unit split between
districts is in more than one district, so the county alone cannot say which area holds a facility. This script gives
each listed facility in such a county its block (the subarea of a unit that has them, else the unit; the community area
where a subarea or a unit without subareas is split between districts, release 1.9), or several blocks
with shares for facilities that cover ground or have several sites, from the same sources the pillar builders place
their points with:
  hospitals          CMS Provider of Services ZIP (name matched within the county, as build_health_units.py) -> the
                     ZIP's tract in the county with the most health care jobs (LODES WAC CNS16)
  holding companies  FDIC headquarters city (holding companies summed and matched to the list by assets) -> the place's
                     tract in the county with the most finance jobs (CNS10)
  advisers           SEC Form ADV main-office ZIP (matched by name, then regulatory AUM) -> tract with most finance jobs
  nonprofits         USAspending recipient address ZIP (as build_research.py) -> tract with most jobs
  labs, ports, complexes   their hand-placed sites (public_labs.csv, infrastructure_ports.csv, tourism_places.csv);
                     a lab or port with several sites in a county is shared evenly among them
  refineries         the site town (or a hand point) as build_industrial_units.py
  plants, clean plants  EIA-860 2025 plant coordinates (matched by name within the state)
  parks              NPS unit boundaries, shared by area (a hand point for sites), as build_tourism_units.py
  airports           FAA AIS airport points, as build_infrastructure_units.py
A facility with no location found keeps its county only (listed where the county is one whole unit, as before).
Writes list_places.json next to this script: {"<pillar>.<list>": {"<name or code>|<county>": [[block, share], ...]}}.
usage: python3 build_list_places.py --cache DIR --pillars <atlas data/pillars>
"""
import argparse, collections, csv, gzip, io, json, math, os, re, sys, unicodedata, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
for d in ("pieces", "keys", "pillars"):
    sys.path.insert(0, os.path.join(R, d))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    det = lambda p: json.load(open(os.path.join(a.pillars, p, "detail.json")))

    # blocks: subareas of the units that have them, whole units otherwise, by county (only counties of 2+ blocks matter)
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"}
    SA = json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]
    sub_of = collections.defaultdict(list)
    for f in SA:
        sub_of[f["properties"]["piece_id"]].append(f)
    ugeo = {f["properties"]["unit_id"]: f["geometry"] for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]}
    # (release 1.9) a subarea split between districts, and a split unit without subareas, by their community areas
    M = os.path.join(R, "metros")
    xs_ = list(csv.DictReader(open(os.path.join(M, "crosswalk_subarea_metro.csv"))))
    split_s = {r["subarea_id"] for r in xs_ if r.get("split") == "True"}
    split_u = {r["unit_id"] for r in csv.DictReader(open(os.path.join(M, "crosswalk_unit_metro.csv"))) if r.get("split") == "True"}
    com_of = collections.defaultdict(list)   # parent (subarea or unit) -> its community areas, where they are blocks
    cpar = {r["community_id"]: r["parent_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "community_areas_summary.csv")))}
    for f in json.load(open(os.path.join(R, "pieces", "community_areas.geojson")))["features"]:
        com_of[cpar[f["properties"]["community_id"]]].append(f)
    cblocks = collections.defaultdict(list)   # county -> [(block, geometry)]
    cb = lambda fs: [(f["properties"]["community_id"], shape(f["geometry"])) for f in fs]
    for k, u in units.items():
        if sub_of.get(k):
            for f in sub_of[k]:
                sa = f["properties"]["subarea_id"]
                cblocks[u["county_fips"]] += cb(com_of[sa]) if sa in split_s else [(sa, shape(f["geometry"]))]
        elif k in split_u:
            cblocks[u["county_fips"]] += cb(com_of[k])
        else:
            cblocks[u["county_fips"]].append((k, shape(ugeo[k])))
    blockset = {b for bs in cblocks.values() for b, _ in bs}
    NEED = {c for c, bs in cblocks.items() if len(bs) > 1}
    ct_blocks = [x for c, bs in cblocks.items() if c.startswith("09") for x in bs]

    def at_point(c, lat, lon):
        """the block of county c holding a point (the nearest block of the county when none does)"""
        if lat in (None, "") or lon in (None, ""):
            return None
        pt = Point(float(lon), float(lat)); cand = cblocks.get(c) or []
        hit = [b for b, g in cand if g.covers(pt)]
        return hit[0] if hit else (min(cand, key=lambda t: t[1].distance(pt))[0] if cand else None)

    def in_area(c, geom):
        out = {b: g.intersection(geom).area for b, g in cblocks.get(c, []) if g.intersects(geom)}
        out = {b: v for b, v in out.items() if v > 0}; t = sum(out.values())
        return {b: v / t for b, v in out.items()} if t else None

    # tracts: block, county, jobs (all, finance, health care) from LODES WAC
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv"))) if r["subarea_id"]}
    t_com = {r["tract_geoid"]: r["community_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_community.csv")))}
    t_blk, t_cty = {}, {}
    for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))):
        if r["unit_id"] in units and units[r["unit_id"]]["county_fips"] in NEED:
            t = r["tract_geoid"]; k = t_com.get(t)
            t_blk[t] = k if k in blockset else t_sa.get(t) or r["unit_id"]; t_cty[t] = units[r["unit_id"]]["county_fips"]
    jobs = collections.defaultdict(lambda: [0, 0, 0])
    for s2 in sorted({c[:2] for c in NEED}):
        st = bk.ST[s2]
        with gzip.open(bx.fetch(bk.LODES.format(st=st, jt="JT00", yr=bk.LODES_YEAR.get(st, "2024"))), "rt") as fh:
            rd = csv.DictReader(fh)
            for r in rd:
                t = r["w_geocode"][:11]
                if t in t_blk:
                    j = jobs[t]; j[0] += int(r["C000"]); j[1] += int(r["CNS10"]); j[2] += int(r["CNS16"])
    SECT = {"all": 0, "finance": 1, "health": 2}

    def best_tract(ts, c, sector):
        """the tract (of [(tract, weight)]) in county c with the most jobs of a sector x weight, then of all jobs"""
        ts = [(t, w) for t, w in ts if t_cty.get(t) == c or (c.startswith("09") and t_cty.get(t, "").startswith("09"))]
        for i in (SECT[sector], 0):
            sc = [(jobs[t][i] * w, t) for t, w in ts]
            if sc and max(sc)[0] > 0:
                return max(sc)[1]
        return max(ts, key=lambda x: x[1])[0] if ts else None

    zt = collections.defaultdict(list)
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            if r["GEOID_ZCTA5_20"] and r["GEOID_TRACT_20"] in t_blk and float(r["AREALAND_TRACT_20"] or 0) > 0:
                zt[r["GEOID_ZCTA5_20"]].append((r["GEOID_TRACT_20"], float(r["AREALAND_PART"]) / float(r["AREALAND_TRACT_20"])))
    import build_health_units as bh

    def zip_block(z, c, sector):
        z = bh.ZIP_FIX.get((z or "")[:5], (z or "")[:5]); t = best_tract(zt.get(z, []), c, sector)
        return t_blk[t] if t else None

    out = collections.defaultdict(dict); stats = collections.Counter()

    def put(lst, key, blocks):
        if blocks:
            if isinstance(blocks, str):
                blocks = {blocks: 1.0}
            out[lst][key] = [[b, round(s, 4)] for b, s in sorted(blocks.items(), key=lambda x: -x[1])]
            stats[lst + " placed"] += 1
        else:
            stats[lst + " not placed"] += 1

    # hospitals
    pos = collections.defaultdict(list)
    with open(bx.fetch(bh.POS), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            if r["PRVDR_CTGRY_CD"] == "01" and r["PGM_TRMNTN_CD"] == "00":
                pos[r["FIPS_STATE_CD"].zfill(2) + r["FIPS_CNTY_CD"].zfill(3)].append((bh.words(r["FAC_NAME"]), r["ZIP_CD"]))
    for name, c, *_ in det("health")["hospitals"]:
        if c not in NEED:
            continue
        cand = [x for k, v in pos.items() if (k == c or (c.startswith("09") and k.startswith("09"))) for x in v]
        w = bh.words(name); best = max(cand, key=lambda x: len(w & x[0]) / max(1, len(w | x[0])), default=None)
        z = bh.NAME_ZIP.get(name) or (best[1] if best and w & best[0] else None)
        put("health.hospitals", f"{name}|{c}", zip_block(z, c, "health") if z else None)

    # places (Gazetteer) and their tracts (block assignment files), for headquarters cities
    gaz, gpt = collections.defaultdict(list), {}
    norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower().replace("saint", "st").replace(" city", "").replace(" town", "").replace(" village", ""))
    with zipfile.ZipFile(bx.fetch("https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_place_national.zip")) as z, z.open(z.namelist()[0]) as fh:
        rd = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(rd)]
        for row in rd:
            d = dict(zip(h, [x.strip() for x in row])); nm = re.sub(r" (city|town|village|CDP|borough|municipality)$", "", d["NAME"])
            gaz[(d["USPS"], norm(nm))].append(d["GEOID"]); gpt[d["GEOID"]] = (d["INTPTLAT"], d["INTPTLONG"])
    import build_finance_units as bf
    # IAPD_FEED (2026-12-22): the compilation feeds are posted daily and taken down after some weeks; a rebuild after the
    # pinned feed is gone may read a later one (it only locates the listed advisers by name, then by AUM)
    bf.IAPD = os.environ.get("IAPD_FEED", bf.IAPD)
    inst = bf.fdic("institutions", "ACTIVE:1", "CERT,ASSET,RSSDHCR,CITYHCR,STALPHCR,CITY,STALP,STCNTY")
    hc = collections.defaultdict(lambda: [0.0, None, None])
    for i in inst:
        k = i["RSSDHCR"] if i.get("RSSDHCR") and str(i["RSSDHCR"]) != "0" else "cert" + str(i["CERT"])
        v = hc[k]; v[0] += (i.get("ASSET") or 0) / 1000.0
        if v[1] is None:
            v[1], v[2] = (i["CITYHCR"], i.get("STALPHCR")) if k[:4] != "cert" and i.get("CITYHCR") else (i.get("CITY"), i.get("STALP"))
    place_t = {}

    def place_tracts(st2, geoid):
        if st2 not in place_t:
            m = collections.defaultdict(collections.Counter); up = bk.ST[st2].upper()
            try:
                with zipfile.ZipFile(bx.fetch(bk.BAF.format(ss=st2, ST=up))).open(f"BlockAssign_ST{st2}_{up}_INCPLACE_CDP.txt") as fh:
                    for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"):
                        if r["PLACEFP"]:
                            m[st2 + r["PLACEFP"]][r["BLOCKID"][:11]] += 1
            except Exception:
                pass
            place_t[st2] = m
        return list(place_t[st2].get(geoid, {}).items())
    st_fips = {v.upper(): k for k, v in bk.ST.items()}
    for name, c, assets in det("finance")["holding_companies"]:
        if c not in NEED:
            continue
        cand = [v for v in hc.values() if abs(v[0] - assets) <= max(1.0, 0.002 * assets)]
        blk = None
        for _, city, st in cand:
            for g in gaz.get((st, norm(city)), []):
                t = best_tract(place_tracts(st_fips.get(st, ""), g), c, "finance")
                blk = t_blk[t] if t else None
                if blk:
                    break
            if blk:
                break
        put("finance.holding_companies", f"{name}|{c}", blk)

    # advisers: Form ADV feed (name, then AUM) -> ZIP
    import xml.etree.ElementTree as ET
    want = {(r[0], r[1]): r[2] for r in det("finance")["advisers"] if r[1] in NEED}
    nk = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    by_name, by_aum = {}, collections.defaultdict(list)
    with gzip.open(bx.fetch(bf.IAPD), "rb") as fh:
        for _, el in ET.iterparse(fh):
            if el.tag != "Firm":
                continue
            info, ad, f5 = el.find("Info"), el.find("MainAddr"), el.find("FormInfo/Part1A/Item5F")
            if info is not None and ad is not None and f5 is not None and f5.get("Q5F2C"):
                z = ad.get("PostlCd"); aum = float(f5.get("Q5F2C")) / 1e6
                for n in (info.get("BusNm"), info.get("LegalNm")):
                    by_name.setdefault(nk(n), (z, aum))
                by_aum[round(aum)].append(z)
            el.clear()
    for (name, c), aum in want.items():
        z = by_name.get(nk(name), (None,))[0] or next(iter(by_aum.get(round(aum), [])), None)
        put("finance.advisers", f"{name}|{c}", zip_block(z, c, "finance") if z else None)

    # nonprofits: USAspending recipient addresses (the cached answers build_research.py read)
    import build_research as brs
    zip_of = {}
    for sname, ex in [("NIH nonprofits", brs.NIH_EX)] + list(brs.SETS.items()):
        try:
            for rid, uei, nm, amt in brs.recipients(sname, ex):
                if nm not in zip_of:
                    loc = brs.profile(rid).get("loc") or {}
                    zip_of[nm] = (loc.get("zip") or "")[:5]
        except Exception as e:   # a program set not in the cache: its recipients stay at county level
            stats["nonprofit sets unreadable"] += 1
    for name, c, _ in det("research").get("nonprofits", []):
        if c in NEED:
            z = zip_of.get(name)
            put("research.nonprofits", f"{name}|{c}", zip_block(z, c, "all") if z else None)

    # sites placed by hand: labs, ports, complexes
    sites = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(R, "pillars", "public_labs.csv"))):
        sites[("lab", r["lab"], r["county_fips"])].append((r["lat"], r["lon"]))
    for r in csv.DictReader(open(os.path.join(R, "pillars", "infrastructure_ports.csv"))):
        sites[("port", r["port"], r["county_fips"])].append((r["lat"], r["lon"]))
    tplaces = list(csv.DictReader(open(os.path.join(R, "pillars", "tourism_places.csv"))))
    for r in tplaces:
        if r["kind"] in ("complex", "site"):
            sites[(r["kind"], r["name"], r["county_fips"])].append((r["lat"], r["lon"]))

    def even(kind, name, c):
        pts = sites.get((kind, name, c)) or []
        bs = collections.Counter()
        for lat, lon in pts:
            b = at_point(c, lat, lon)
            if b:
                bs[b] += 1.0 / len(pts)
        return dict(bs) or None
    for name, rd_, shares in det("public").get("labs", []):
        for c in shares:
            if c in NEED:
                put("public.labs", f"{name}|{c}", even("lab", name, c))
    for name, cs, *_ in det("infrastructure").get("ports", []):
        for c in cs:
            if c in NEED:
                put("infrastructure.ports", f"{name}|{c}", even("port", name, c))
    for x in det("tourism").get("complexes", []):
        for c in x[2]:
            if c in NEED:
                put("tourism.complexes", f"{x[0]}|{c}", even("complex", x[0], c))

    # refineries: hand points, else the site town
    import build_industrial_units as bi
    ust = {k: v.upper() for k, v in bk.ST.items()}
    edet = det("energy")
    for name, c, _ in edet.get("refineries", []):
        if c not in NEED:
            continue
        m = re.search(r"\(([^)]*)\)\s*$", name); town = re.sub(r"\b(refinery|asphalt plant)\b", "", m.group(1) if m else "", flags=re.I).strip()
        pt = bi.REF_PT.get(name) or next((gpt[g] for g in gaz.get((ust[c[:2]], norm(town)), [])), None)
        put("energy.refineries", f"{name}|{c}", at_point(c, *pt) if pt else None)

    # power plants: EIA-860 coordinates, matched by name within the state
    eia = collections.defaultdict(list)
    for r in bi.xlsx_rows(bi.zmember(bx.fetch(bi.EIA860), r"2___Plant_Y2025\.xlsx$"), "Plant", "Plant Code"):
        if r.get("Plant Name") and r.get("Latitude") not in (None, ""):
            eia[(str(r.get("State") or ""), nk(r["Plant Name"]))].append((r["Latitude"], r["Longitude"]))
    for lst in ("plants", "clean_plants"):
        for row in edet.get(lst, []):
            name, c = row[0], row[1]
            if c not in NEED:
                continue
            pts = eia.get((ust[c[:2]], nk(name))) or eia.get((ust[c[:2]], nk(re.sub(r"\s*\(.*\)$", "", name)))) or []
            put("energy." + lst, f"{name}|{c}", at_point(c, *pts[0]) if pts else None)

    # parks: NPS boundaries by area (hand points for sites)
    tdet = det("tourism")
    wantp = [p for p in tdet.get("parks", []) if set(p[2]) & NEED]
    nps = collections.defaultdict(list)
    if wantp:
        import build_tourism_units as bt
        for f in bx.arcgis(bt.NPS, fields="UNIT_CODE,UNIT_NAME,PARKNAME"):
            if f.get("geometry"):
                nps[nk2((f["properties"].get("UNIT_NAME") or ""))].append(shape(f["geometry"]))
    from shapely.ops import unary_union
    for name, v, sh, how, grp in wantp:
        gs = nps.get(nk2(alias(name))) or nps.get(nk2(name)); geom = unary_union(gs) if gs else None
        for c in sh:
            if c not in NEED:
                continue
            blocks = even("site", name, c) if sites.get(("site", name, c)) else (in_area(c, geom) if geom is not None else None)
            put("tourism.parks", f"{name}|{c}", blocks)

    # airports: FAA AIS points (the cached query build_infrastructure_units.py made, same identifiers in the same order)
    import build_infrastructure_units as bif
    import subarea_parents as sp
    pieces = {u["county_fips"] for u in units.values() if u["unit_type"] == "piece"} | set(sp.parents())
    xdet = det("infrastructure")
    need = sorted({x[0] for x in xdet["airports"] if x[2] in pieces})
    faa = {}
    for i in range(0, len(need), 100):
        where = "IDENT IN (" + ",".join("'" + x.replace("'", "''") + "'" for x in need[i:i + 100]) + ")"
        try:
            for f in bx.arcgis(bif.FAA, where=where, fields="IDENT,STATE"):
                if f.get("geometry"):
                    faa.setdefault(f["properties"]["IDENT"], f["geometry"]["coordinates"])
        except Exception:
            stats["airport queries unreadable"] += 1
    for code, name, c, *_ in xdet["airports"]:
        if c in NEED:
            put("infrastructure.airports", f"{code}|{c}", at_point(c, faa[code][1], faa[code][0]) if code in faa else None)

    p = os.path.join(HERE, "list_places.json")
    json.dump({k: dict(sorted(v.items())) for k, v in sorted(out.items())}, open(p, "w"), separators=(",", ":"), ensure_ascii=False)
    print(f"list_places.json: {sum(len(v) for v in out.values()):,} facilities in {len(NEED)} counties with 2+ blocks; "
          f"{os.path.getsize(p) / 1e3:.0f} KB")
    for k in sorted(stats):
        print(f"  {k}: {stats[k]}")


SUF = [(" NPRES", " National Preserve"), (" NHP", " National Historical Park"), (" NRA", " National Recreation Area"),
       (" NP for the Performing Arts", " National Park for the Performing Arts"), (" NBP", " National Battlefield Park"),
       (" NMEM", " National Memorial"), (" NHS", " National Historic Site"), (" NRRA", " National River and Recreation Area"),
       (" EHP", " Ecological and Historic Preserve"), (" MEM PKWY", " Memorial Parkway"), (" PKWY", " Parkway"),
       (" NM", " National Monument"), (" NS", " National Seashore"), (" NP", " National Park")]   # as build_tourism_units.py


def alias(n):
    for x, y in SUF:
        if n.endswith(x) or x + " " in n:
            return n.replace(x, y, 1)
    return n


def nk2(t):
    return "".join(ch for ch in unicodedata.normalize("NFKD", t.lower().replace("&", "and")) if ch.isalnum())


if __name__ == "__main__":
    main()
