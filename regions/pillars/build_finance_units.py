"""Finance & Capital on atlas units (docs/specs/layers.md, Pillars on atlas units).

The fifth pillar rebuilt on atlas units (Functions; adopted pillar map: as v1). Whole-county units keep the county's
published row (data/pillars/finance/counties.json). The pieces of split counties take each county value x the piece's
share of the county from the source of the component, placed below the county:
  finance jobs (30%)      p_jobs, finjobs, alloc, fill   QCEW 2025 private NAICS 52, allocated as for Base
                                                         (regions/data/qcew_2025_pieces_detail.csv)
  deposits (25%)          p_dep, dep_capped, dep_booked  FDIC Summary of Deposits, June 2025: each branch at its coordinates
                                                         (in its county's pieces), each capped at $2B for dep_capped and p_dep
                          cu_dep (in dep_capped too)     NCUA, June 2026: each credit union's shares and deposits spread
                                                         equally over its offices, each office capped at $2B, placed by ZIP
  adviser assets (25%)    p_aum, aum                     SEC-registered investment advisers (IAPD compilation feed, November
                                                         2026): regulatory assets under management (Item 5F2c) at the main
                                                         office ZIP; p_aum by sqrt per adviser, as the pillar's points are
  bank headquarters (20%) p_hq, hq_assets                FDIC active institutions: assets summed by holding company and placed
                                                         at its headquarters city (an independent bank at its own city), the
                                                         Census place of that name; p_hq by sqrt per holding company
  pop, jobs                                              2025 sub-county population; QCEW 2025 total jobs (as for Base)
  pts                                                    the sum of the four component points
A ZIP is spread over its 2020 ZCTA's tracts by the tracts' finance jobs (LODES 8 WAC 2024, NAICS 52) x the share of the
tract's land inside the ZCTA (all jobs, then population, where a ZCTA has none). A headquarters city's place is spread
over the county with most of its finance jobs, and among that county's pieces by the place's finance jobs in each
(LODES blocks, 2020 block assignment). Subareas take their piece's values the same way, from the same placed items
(jobs, population: the subarea keys one level down). Pieces add up exactly to their county in every field.
Writes finance_units.json next to this script (published as data/pillars/finance/units.json).
usage: python3 build_finance_units.py --cache DIR --pillars DIR [--geo DIR]   (geo: the atlas's data/geo, default DIR/../geo)
needs shapely and openpyxl.
"""
import argparse, collections, csv, gzip, io, json, math, os, re, sys, time, urllib.parse, urllib.request, zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402

FDIC = "https://api.fdic.gov/banks/{ep}?{q}"
NCUA = "https://www.ncua.gov/files/publications/analysis/call-report-data-2026-06.zip"
IAPD = "https://reports.adviserinfo.sec.gov/reports/CompilationReports/IA_FIRM_SEC_Feed_11_29_2026.xml.gz"
GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_place_national.zip"
CENPOP = "https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt"
CAP = 2000.0        # $ million: each office capped at $2B
SUFFIX = r"\s+(city|town|village|borough|cdp|municipality|city and borough|urban county|consolidated government|" \
         r"metropolitan government|unified government|metro government)\b.*$"


def norm(s):
    s = re.sub(r"\bst\.?\s", "saint ", (s or "").lower()); s = re.sub(r"\bft\.?\s", "fort ", s).replace("-", " ")
    s = re.sub(r"\(balance\)", "", s); s = re.sub(SUFFIX, "", s.strip())
    return re.sub(r"[^a-z ]", "", s).strip()


def fdic(ep, filters, fields):
    """All rows of an FDIC API endpoint, paged and cached (bx.cached logs the answer)."""
    def run():
        out, off = [], 0
        while True:
            q = urllib.parse.urlencode({"filters": filters, "fields": fields, "limit": 10000, "offset": off, "format": "json"})
            for t in range(6):
                try:
                    d = json.load(urllib.request.urlopen(FDIC.format(ep=ep, q=q), timeout=300)); break
                except Exception:
                    if t == 5:
                        raise
                    time.sleep(2 ** t)
            rows = [x["data"] for x in d["data"]]; out += rows; off += len(rows)
            if not rows or off >= d["meta"]["total"]:
                return {"rows": out}
    return bx.cached(f"fdic {ep} {filters} {fields}", run, f"FDIC API {ep} ({filters})")["rows"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    ap.add_argument("--geo", help="the atlas's data/geo (subareas.json; default: DIR/../geo)")
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    from shapely.geometry import Point, shape

    fin = json.load(open(os.path.join(a.pillars, "finance", "counties.json")))
    fields = fin["fields"]; FI = {f: i for i, f in enumerate(fields)}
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
    SJ = json.load(open(os.path.join(geo, "subareas.json")))   # subareas of each piece, in key order
    sub_of_piece = SJ["subareas"]; sk = SJ["skeys"]
    raw = collections.defaultdict(lambda: collections.defaultdict(float))   # area (piece or subarea) -> source -> value

    def add(cells, src, v):
        """cells: [(tract or piece, subarea or None, weight)] of one item, already within the pieces of one county."""
        for p, s, w in cells:
            raw[p][src] += v * w
            if s:
                raw[s][src] += v * w

    # LODES 8 WAC 2024 (blocks), for the states with pieces: finance jobs and all jobs by tract, and by place x tract
    gaz = collections.defaultdict(list)
    with zipfile.ZipFile(bx.fetch(GAZ)) as z, z.open(z.namelist()[0]) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); h = [x.strip() for x in next(r)]
        for row in r:
            d = dict(zip(h, [x.strip() for x in row]))
            gaz[(d["USPS"], norm(d["NAME"]))].append(d["GEOID"])
    gaz[("HI", "honolulu")] = gaz[("HI", "urban honolulu")]
    states = sorted({c[:2] for c in pieces})
    TJ = collections.defaultdict(lambda: [0.0, 0.0])                          # tract -> [all jobs, finance jobs]
    PJ = collections.defaultdict(lambda: collections.defaultdict(float))       # place -> tract -> finance jobs
    for ss in states:
        st = bk.ST[ss]; up = st.upper(); place = {}
        with zipfile.ZipFile(bx.fetch(bk.BAF.format(ss=ss, ST=up))).open(f"BlockAssign_ST{ss}_{up}_INCPLACE_CDP.txt") as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
            for bl, pl in r:
                if pl:
                    place[bl] = ss + pl
        with gzip.open(bx.fetch(bk.LODES.format(st=st, jt="JT00", yr=bk.LODES_YEAR.get(st, "2024"))), "rt") as fh:
            r = csv.reader(fh); h = next(r); ia, ifn = h.index("C000"), h.index("CNS10")
            for row in r:
                t = bx.tract_2020(row[0][:11])
                pl = place.get(row[0])
                if pl:
                    PJ[pl][t] += int(row[ifn])                 # every tract: the county with most of the place's finance jobs
                if t_unit.get(t) in pcounty:
                    v = TJ[t]; v[0] += int(row[ia]); v[1] += int(row[ifn])
    tpop = {}
    with open(bx.fetch(CENPOP), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            tpop[r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]] = float(r["POPULATION"])
    zt = collections.defaultdict(list)                                         # ZCTA -> [(tract, land share of tract)]
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            if r["GEOID_ZCTA5_20"] and t_unit.get(r["GEOID_TRACT_20"]) in pcounty and float(r["AREALAND_TRACT_20"] or 0) > 0:
                zt[r["GEOID_ZCTA5_20"]].append((r["GEOID_TRACT_20"], float(r["AREALAND_PART"]) / float(r["AREALAND_TRACT_20"])))

    def zip_cells(z, kind):
        """A ZIP's share in each piece tract: by finance jobs (or all jobs) x land share, else population x land share."""
        ts = zt.get((z or "")[:5])
        if not ts:
            return None
        for k in ((1, 0) if kind == "fin" else (0,)):
            ws = [(t, TJ[t][k] * s) for t, s in ts]
            if sum(w for _, w in ws) > 0:
                break
        else:
            ws = [(t, tpop.get(t, 0.0) * s) for t, s in ts]
            if sum(w for _, w in ws) <= 0:
                ws = [(t, s) for t, s in ts]
        tot = sum(w for _, w in ws)
        return [(t, w / tot) for t, w in ws if w > 0] if tot > 0 else None

    def by_county(tcells):
        """[(tract, w)] -> {county: [(piece, subarea, w)]}"""
        out = collections.defaultdict(list)
        for t, w in tcells:
            p = t_unit.get(t)
            if p:
                out[pcounty.get(p, p)].append((p, t_sa.get(t), w))   # a whole county's unit id is its FIPS
        return out

    # 1. FDIC branches at their coordinates, in their county's pieces
    polys = collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        c = f["properties"]["county_fips"]
        if c in pieces:
            polys[c].append((f["properties"]["unit_id"], shape(f["geometry"])))
    sap = collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            sap[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))
    ct_pieces = [(p, g) for c, pg in polys.items() if c.startswith("09") for p, g in pg]

    def at_point(c, lat, lon):
        pt = Point(lon, lat)
        cand = ct_pieces if c.startswith("09") else polys.get(c, [])
        hit = [p for p, g in cand if g.covers(pt)]
        if not hit and c.startswith("09"):
            return None
        p = hit[0] if hit else min(cand, key=lambda t: t[1].distance(pt))[0]
        sh = [s for s, g in sap.get(p, []) if g.covers(pt)]
        s = sh[0] if sh else (min(sap[p], key=lambda t: t[1].distance(pt))[0] if sap.get(p) else None)
        return [(p, s, 1.0)]
    sod = fdic("sod", "YEAR:2025", "UNINUMBR,DEPSUMBR,STCNTYBR,SIMS_LATITUDE,SIMS_LONGITUDE,ZIPBR")
    nb = collections.Counter()
    for b in sod:
        c = str(b["STCNTYBR"]).zfill(5); dep = (b["DEPSUMBR"] or 0) / 1000.0           # $ thousand -> $ million
        if not (c in pieces or (c.startswith("09") and any(k.startswith("09") for k in pieces))):
            continue
        cells = None
        if b.get("SIMS_LATITUDE") and b.get("SIMS_LONGITUDE"):
            cells = at_point(c, b["SIMS_LATITUDE"], b["SIMS_LONGITUDE"])
        if cells is None:
            zc = zip_cells(str(b.get("ZIPBR") or ""), "all")
            cells = by_county(zc).get(c) if zc else None
            nb["zip"] += 1
        if not cells:
            nb["unplaced"] += 1; continue
        nb["placed"] += 1
        add(cells, "dep_booked", dep); add(cells, "dep_bank_capped", min(dep, CAP))

    # 2. credit unions: shares and deposits spread equally over their offices, placed by ZIP
    with zipfile.ZipFile(bx.fetch(NCUA)) as z:
        fs = {r["CU_NUMBER"]: float(r["ACCT_018"] or 0) for r in csv.DictReader(io.TextIOWrapper(z.open("FS220.txt"), encoding="latin-1"))}
        offices = collections.defaultdict(list)
        for r in csv.DictReader(io.TextIOWrapper(z.open("Credit Union Branch Information.txt"), encoding="latin-1")):
            offices[r["CU_NUMBER"]].append(r["PhysicalAddressPostalCode"])
    ncu = collections.Counter()
    for cu, zs in offices.items():
        each = min(fs.get(cu, 0.0) / 1e6 / len(zs), CAP)                           # $ -> $ million, capped per office
        for z_ in zs:
            zc = zip_cells(z_, "all")
            if not zc:
                continue
            for c, cells in by_county(zc).items():
                if c in pieces:
                    add(cells, "cu_dep", each); ncu["offices"] += 1

    # 3. SEC-registered investment advisers at their main-office ZIP (regulatory AUM, Item 5F2c; sqrt per adviser)
    nadv = collections.Counter()
    with gzip.open(bx.fetch(IAPD), "rb") as fh:
        for _, el in ET.iterparse(fh):
            if el.tag != "Firm":
                continue
            rg, ad, f5 = el.find("Rgstn"), el.find("MainAddr"), el.find("FormInfo/Part1A/Item5F")
            if rg is not None and rg.get("FirmType") == "Registered" and f5 is not None and f5.get("Q5F2C") and ad is not None:
                aum = float(f5.get("Q5F2C")) / 1e6
                zc = zip_cells(ad.get("PostlCd"), "fin") if aum > 0 else None
                if zc:
                    for c, cells in by_county(zc).items():
                        if c in pieces:
                            add(cells, "aum", aum); add(cells, "aum_sqrt", math.sqrt(aum)); nadv["placed"] += 1
                elif aum > 0:
                    nadv["elsewhere"] += 1                   # outside the split counties (or a ZIP with no ZCTA)
            el.clear()

    # 4. bank holding companies at their headquarters city (sqrt per holding company)
    inst = fdic("institutions", "ACTIVE:1", "CERT,ASSET,RSSDHCR,CITYHCR,STALPHCR,CITY,STALP,STCNTY")
    hc = collections.defaultdict(lambda: [0.0, None, None])
    for i in inst:
        k = i["RSSDHCR"] if i.get("RSSDHCR") and str(i["RSSDHCR"]) != "0" else "cert" + str(i["CERT"])
        v = hc[k]; v[0] += (i.get("ASSET") or 0) / 1000.0
        if v[1] is None:
            v[1], v[2] = (i["CITYHCR"], i.get("STALPHCR")) if k[:4] != "cert" and i.get("CITYHCR") else (i.get("CITY"), i.get("STALP"))
    nhc = collections.Counter()
    for k, (assets, city, st) in hc.items():
        pls = [g for g in gaz.get((st, norm(city)), []) if g in PJ]
        if not pls or assets <= 0:
            continue
        tc = [(t, w) for t, w in PJ[pls[0]].items() if w > 0]
        bc = by_county(tc)
        if not bc:
            continue
        c = max(bc, key=lambda c: sum(w for _, _, w in bc[c]))
        if c not in pieces:
            continue
        t = sum(w for _, _, w in bc[c])
        cells = [(p, s, w / t) for p, s, w in bc[c]]
        add(cells, "hq", assets); add(cells, "hq_sqrt", math.sqrt(assets)); nhc[c] += 1

    # 5. QCEW 2025 jobs (as for Base): finance (private NAICS 52) and all
    q52, qall = {}, {}
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_pieces_detail.csv"))):
        if r["naics_sector"] == "52" and r["emplvl"] not in ("", None):
            q52[r["piece_id"]] = float(r["emplvl"])
    q52.update({c: v["52"] for c, v in sp.fill_qcew({}, a.pillars).items() if "52" in v and c not in q52})
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv"))):
        if r["level"] == "total" and r["emplvl"] not in ("", None):
            qall[r["unit_id"]] = float(r["emplvl"])
    for p in pcounty:
        raw[p]["q52"] = q52.get(p, 0.0); raw[p]["qall"] = qall.get(p, 0.0); raw[p]["pop"] = pop25[p]
        for j, s in enumerate(sub_of_piece.get(p, [])):
            for src, key in (("q52", "jobs_private_52"), ("qall", "u_jobs"), ("pop", "u_pop")):
                ks = (sk.get(key) or sk["u_pop"]).get(p)
                raw[s][src] = raw[p][src] * (ks[j] if ks else 0.0)
    for p in pcounty:                                                     # deposits: banks (capped) and credit unions
        for area in [p] + sub_of_piece.get(p, []):
            raw[area]["dep_capped"] = raw[area]["dep_bank_capped"] + raw[area]["cu_dep"]

    SRC = {"p_jobs": "q52", "finjobs": "q52", "alloc": "q52", "fill": "q52", "p_dep": "dep_capped", "dep_capped": "dep_capped",
           "dep_booked": "dep_booked", "cu_dep": "cu_dep", "p_aum": "aum_sqrt", "aum": "aum", "p_hq": "hq_sqrt", "hq_assets": "hq",
           "pop": "pop", "jobs": "qall"}
    assert set(fields) == set(SRC) | {"pts"}, set(fields) ^ (set(SRC) | {"pts"})
    rows, srows, fb = {}, {}, collections.Counter()
    for u in units:
        c = u["county_fips"]
        if c in fin["rows"] and c not in split:
            rows[u["unit_id"]] = fin["rows"][c]

    def shares(areas, src, wts):
        vs = [raw[x][src] for x in areas]; t = sum(vs)
        if t > 0:
            return [v / t for v in vs], False
        t = sum(wts)
        return ([w / t for w in wts] if t else [1.0 / len(areas)] * len(areas)), True
    for c, ps in split.items():
        crow = fin["rows"].get(c)
        if crow is None:
            continue
        out = {p: [0.0] * len(fields) for p in ps}
        for f, src in SRC.items():
            v = crow[FI[f]]
            if not v:
                continue
            sh, used = shares(ps, src, [pop25[p] for p in ps])
            if used:
                fb[f + ":" + c] += 1
            for p, x in zip(ps, sh):
                out[p][FI[f]] = v * x
        for p in ps:
            out[p][FI["pts"]] = sum(out[p][FI[k]] for k in ("p_jobs", "p_dep", "p_aum", "p_hq"))
            rows[p] = [round(x, 6) for x in out[p]]
    for p, ss in sub_of_piece.items():                                    # subareas: the piece's values by the same sources
        if p not in rows or not ss:
            continue
        sv = {s: [0.0] * len(fields) for s in ss}
        for f, src in SRC.items():
            v = rows[p][FI[f]]
            if v:
                sh, _ = shares(ss, src, [raw[s]["pop"] for s in ss])
                for s, x in zip(ss, sh):
                    sv[s][FI[f]] = v * x
        for s in ss:
            sv[s][FI["pts"]] = sum(sv[s][FI[k]] for k in ("p_jobs", "p_dep", "p_aum", "p_hq"))
            srows[s] = [round(x, 6) for x in sv[s]]
    worst = max(abs(sum(rows[p][i] for p in ps) - fin["rows"][c][i]) / abs(fin["rows"][c][i])
                for c, ps in split.items() if c in fin["rows"] for i in range(len(fields)) if fin["rows"][c][i])
    res = {"pillar": "finance", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; pieces of "
           "the split counties and their subareas from placed branches, offices, advisers and headquarters",
           "fields": fields, "field_labels": fin.get("field_labels", {}), "weights": fin.get("weights"),
           "method": {f: SRC.get(f, "sum of the component points") for f in fields}, "rows": rows, "subareas": srows}
    for k in ("totals", "notes"):
        if k in fin:
            res[k] = fin[k]
    p = os.path.join(HERE, "finance_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"finance_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); largest "
          f"piece-sum gap {worst:.1e}; branches in county pieces {dict(nb)}; credit union offices {ncu['offices']:,}; "
          f"advisers (placed in county pieces, elsewhere) {dict(nadv)}; holding companies in county pieces {sum(nhc.values())}; population fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
