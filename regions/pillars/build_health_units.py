"""Health & Life Sciences on atlas units (docs/specs/layers.md, Pillars on atlas units).

The ninth pillar rebuilt on atlas units (Functions: Health Care in the adopted map), with its v1 components (decided
2026-11-29: the adopted redesign around regional service, and NIH's move to Universities & Research, are made later as
one step with Industrial, Public Sector and Universities & Research). Whole-county units keep the county's published row
(data/pillars/health/counties.json). The pieces of split counties, and the subareas of every county piece, take each
county value x their share from the component's source below the county:
  health care jobs (25%)   p_care, carejobs, hospjobs, fill   QCEW 2025 NAICS 62 jobs, allocated as for Base
  hospital capacity (15%)  p_hosp, beds, tbeds, majteach      the county file's hospitals (CMS Provider of Services, Q3 2026)
                                                              at their ZIP code (CMS Provider of Services file, Q2 2025,
                                                              matched by name within the county; an unmatched hospital
                                                              by the county's health care jobs key)
  medical research (25%)   p_nih, nih                         USAspending FY2025 NIH project grants and cooperative agreements
                                                              by place of performance, for the county by 119th congressional
                                                              district, each county-district part spread over its tracts by
                                                              health care and education jobs (LODES 8 WAC 2024, NAICS 61, 62)
  life sciences (20%)      p_ls, lsjobs, pharma, devices,     QCEW 2025 NAICS 31-33 (3254, 3391) and 54 (541714) jobs,
                           biotech                            allocated as for Base (no 4- or 6-digit detail below counties)
  physicians (15%)         p_phys, phys                       CMS Doctors and Clinicians National Downloadable File (October
                                                              2026): MDs and DOs, each counted once and split equally across
                                                              their practice ZIP codes
  pop, jobs, alloc                                            2025 sub-county population; QCEW 2025 total jobs
  pts                                                         the sum of the component points
A ZIP is spread over its 2020 ZCTA's tracts by health care jobs (LODES, NAICS 62) x the share of each tract's land
inside the ZCTA. Where a source has nothing in a county's pieces, the sector's allocation key is used, then population.
Pieces add up exactly to their county in every field. The health mix (subsectors) stays keyed.
Writes health_units.json next to this script (published as data/pillars/health/units.json).
usage: python3 build_health_units.py --cache DIR --pillars DIR [--geo DIR]   (geo: the atlas's data/geo, default DIR/../geo)
needs shapely.
"""
import argparse, collections, csv, gzip, json, os, re, sys, time, urllib.request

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
POS = "https://data.cms.gov/sites/default/files/2025-08/ab6b6f06-c7e6-49f1-a93d-c4564dfa394f/Hospital_and_Other_data_Q2_2025.csv"
DAC = ("https://data.cms.gov/provider-data/sites/default/files/resources/52c3f098d7e56028a298fd297cb0b38d_1793398546/"
       "DAC_NationalDownloadableFile.csv")
USA_COUNTIES = {"09110": ["09003", "09013"]}
ZIP_FIX = {   # unique (single-address) ZIP codes with no ZCTA -> the ZCTA they sit in (by street address)
    "44195": "44106", "84132": "84112", "06102": "06106", "33677": "33607", "91109": "91105", "28233": "28204", "06050": "06052"}
NAME_ZIP = {"Endeavor Health Clinical Operations": "60201",   # NorthShore's Evanston Hospital (the name matches no CMS record)
            # subareas in 500k+ metros (2026-11-30)
            "North Carolina Baptist Hospital": "27103", "Yale-New Haven Hospital": "06510", "Baylor Scott & White Medical  Center - Temple": "76502",
            "Summa Health System": "44304", "Bridgeport Hospital": "06610", "St Vincent's Medical Center": "06606", "Multicare Deaconess Hospital": "99204",
            "Geisinger Wyoming Valley Medical Center": "18702", "Danbury Hospital": "06810", "Norwalk Hospital": "06850",
            "Umass Memorial Medical Center Inc": "01605", "University Of Toledo Medical Center": "43614", "Stamford Hospital": "06902",
            "Nkc Health": "64116", "Freeman Health System - Springdale": "72762", "Wilkes-Barre General Hospital": "18702",
            "High Point Regional Hospital": "27262", "Prisma Health Baptist": "29201", "Regional Hospital Of Scranton": "18510",
            "Liberty Hospital": "64068", "Greenwich Hospital": "06830",
            "Ucsf Health Hyde Hospital": "94109",     # the former Saint Francis Memorial, 900 Hyde St (UCSF Health since 2024)
            "Valley Children's Hospital": "93730",    # in Madera County (93636), listed in Fresno: Fresno's bank of the San Joaquin opposite
            # names that match no CMS record in their county (whole-county subareas, 2026-11-29): the hospital's ZIP
            "Christianacare": "19713", "The Nebraska Medical Center": "68105", "Ucsf Medical Center": "94122",
            "Howard University Hospital Corp": "20001", "Hca Houston Healthcare Kingwood": "77339",
            "Peacehealth Southwest Medical Cente": "98664", "Nemours Children's Hospital, Delaware": "19803",
            "Montefiore New Rochelle Hospital": "10801", "Trinitas Regional Medical Center": "07202",
            "Torrance Memorial Medical Center": "90505", "Ucsf Health Stanyan Hospital": "94117",
            "Merrimack Health Methuen Hospital": "01844", "Providence Holy Cross Medical Center": "91345",
            "Intermountain Health Lds Hospital": "84103"}
STOP = {"the", "of", "and", "hospital", "medical", "center", "health", "inc", "llc", "campus", "at", "regional", "system"}


def words(s):
    return {w for w in re.sub(r"[^a-z0-9 ]", " ", (s or "").lower().replace("&", " and ").replace("saint", "st")).split() if w not in STOP}


def nih(cty, stusps):
    flt = {"time_period": [FY], "award_type_codes": ["04", "05"],
           "agencies": [{"type": "awarding", "tier": "subtier", "name": "National Institutes of Health"}],
           "place_of_performance_locations": [{"country": "USA", "state": stusps, "county": cty[2:]}]}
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
    return bx.cached(f"usaspending nih {cty} FY2025 district", run, f"USAspending spending_by_geography NIH {cty}")["results"]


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

    hc = json.load(open(v1_counties(a.pillars, "health")))
    det = json.load(open(os.path.join(a.pillars, "health", "detail.json")))
    fields = hc["fields"]; FI = {f: i for i, f in enumerate(fields)}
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

    # LODES 8 WAC 2024 by tract for the county pieces' states: health care (62) and education (61) jobs
    usa_cty = {c: USA_COUNTIES.get(c, [c]) for c in pieces}
    pool = collections.defaultdict(list)
    for r in xw:
        pool[r["county_fips_2020"]].append(r["tract_geoid"])
    want_t = {t for ks in usa_cty.values() for k in ks for t in pool[k]}
    TJ = collections.defaultdict(lambda: [0.0, 0.0])
    for ss in sorted({t[:2] for t in want_t}):
        st = bk.ST[ss]
        with gzip.open(bx.fetch(bk.LODES.format(st=st, jt="JT00", yr=bk.LODES_YEAR.get(st, "2024"))), "rt") as fh:
            r = csv.reader(fh); h = next(r); i62, i61 = h.index("CNS16"), h.index("CNS15")
            for row in r:
                t = bx.tract_2020(row[0][:11])
                if t in want_t:
                    v = TJ[t]; v[0] += int(row[i62]); v[1] += int(row[i61])
    tpop, tll = {}, {}
    with open(bx.fetch(CENPOP), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            g = r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]
            tpop[g] = float(r["POPULATION"])
            if g in want_t:
                tll[g] = (float(r["LATITUDE"]), float(r["LONGITUDE"]))
    zt = collections.defaultdict(list)
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            if r["GEOID_ZCTA5_20"] and t_unit.get(r["GEOID_TRACT_20"]) in pcounty and float(r["AREALAND_TRACT_20"] or 0) > 0:
                zt[r["GEOID_ZCTA5_20"]].append((r["GEOID_TRACT_20"], float(r["AREALAND_PART"]) / float(r["AREALAND_TRACT_20"])))

    def zip_cells(z):
        """{county: [(piece, subarea, w)]}: a ZIP's piece tracts by health care jobs (then population) x land share."""
        z = ZIP_FIX.get((z or "")[:5], (z or "")[:5]); ts = zt.get(z); out = collections.defaultdict(list)
        if not ts:
            return out
        ws = [(t, TJ[t][0] * s) for t, s in ts]
        if sum(w for _, w in ws) <= 0:
            ws = [(t, tpop.get(t, 0.0) * s) for t, s in ts]
        if sum(w for _, w in ws) <= 0:
            ws = list(ts)
        tot = sum(w for _, w in ws)
        for t, w in ws:
            if w > 0:
                p = t_unit[t]; out[pcounty[p]].append((p, t_sa.get(t), w / tot))
        return out

    keys = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys.csv"))):
        if r["key_id"] in ("jobs_62", "jobs_31-33", "jobs_54", "jobs_total"):
            keys[r["key_id"]][r["piece_id"]] = float(r["share"])

    # 1. hospitals: the county file's hospitals at their CMS ZIP (matched by name within the county)
    pos = collections.defaultdict(list)                       # county -> [(name words, zip)]
    with open(bx.fetch(POS), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            if r["PRVDR_CTGRY_CD"] == "01" and r["PGM_TRMNTN_CD"] == "00":
                c = r["FIPS_STATE_CD"].zfill(2) + r["FIPS_CNTY_CD"].zfill(3)
                pos[c].append((words(r["FAC_NAME"]), r["ZIP_CD"], r["FAC_NAME"]))
    nh, unmatched = 0, []
    ct_old = {}                                               # Connecticut planning region -> old counties in POS
    for c, ks in usa_cty.items():
        if c.startswith("09"):
            ct_old[c] = ks
    for name, c, beds, teach in det["hospitals"]:
        if c not in pieces:
            continue
        cand = [x for k in ct_old.get(c, [c]) for x in pos.get(k, [])]
        w = words(name)
        best = max(cand, key=lambda x: (len(w & x[0]) / max(1, len(w | x[0]))), default=None)
        cells = None
        if name in NAME_ZIP:
            cells = zip_cells(NAME_ZIP[name]).get(c)
        elif best and w & best[0]:
            cells = zip_cells(best[1]).get(c)
        if not cells:
            unmatched.append(name)                            # by the county's health care jobs key
            kv = [keys["jobs_62"].get(p, 0.0) for p in pieces[c]]
            cells = [(p, None, k / sum(kv) if sum(kv) else 1.0 / len(pieces[c])) for p, k in zip(pieces[c], kv)]
        else:
            t = sum(x for *_, x in cells); cells = [(p, s, x / t) for p, s, x in cells]; nh += 1
        add(cells, "beds", beds); add(cells, "tbeds", beds * (2 if teach else 1)); add(cells, "majteach", 1 if teach else 0)

    # 2. NIH grants by county x district, spread by health care and education jobs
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
        return hit[0] if hit else None
    tcd = {t: cd_of(t) for t in want_t}
    spread = 0.0
    for c, ks in usa_cty.items():
        for uc in ks:
            for d, amt in nih(uc, bk.ST[uc[:2]].upper()).items():
                if amt <= 0:
                    continue
                ts = [t for t in pool[uc] if tcd.get(t) == d]
                if not ts:
                    ts = list(pool[uc]); spread += amt
                w = [(t, TJ[t][0] + TJ[t][1]) for t in ts]
                tot = sum(x for _, x in w)
                if tot <= 0:
                    w = [(t, tpop.get(t, 0.0)) for t in ts]; tot = sum(x for _, x in w)
                if tot > 0:
                    add([(t_unit[t], t_sa.get(t), x / tot) for t, x in w if t_unit.get(t) in pcounty and pcounty[t_unit[t]] == c], "nih", amt)

    # 3. physicians (MD, DO): each NPI once, split equally across its practice ZIPs
    zips = collections.defaultdict(set)
    with open(bx.fetch(DAC), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            if (r.get("Cred") or "").strip() in ("MD", "DO"):
                zips[r["NPI"]].add((r.get("ZIP Code") or "")[:5])
    nphys = 0
    for npi, zs in zips.items():
        for z in zs:
            for c, cells in zip_cells(z).items():
                add(cells, "phys", 1.0 / len(zs)); nphys += 1

    # 4. QCEW 2025 jobs by sector (as for Base)
    q = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_pieces_detail.csv"))):
        if r["emplvl"] not in ("", None):
            q[r["piece_id"]][r["naics_sector"]] = float(r["emplvl"])
    sp.fill_qcew(q, a.pillars)
    qall = {r["unit_id"]: float(r["emplvl"]) for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv")))
            if r["level"] == "total" and r["emplvl"] not in ("", None)}
    SUBKEY = {"q62": "jobs_62", "q3133": "jobs_31-33", "q54": "jobs_54", "qall": "u_jobs", "pop": "u_pop"}
    for p in pcounty:
        vals = {"q62": q[p].get("62", 0.0), "q3133": q[p].get("31-33", 0.0), "q54": q[p].get("54", 0.0), "qall": qall.get(p, 0.0),
                "pop": pop25[p]}
        for k, v in vals.items():
            raw[p][k] = v
            for j, s in enumerate(sub_of_piece.get(p, [])):
                ks = (sk.get(SUBKEY[k]) or sk["u_pop"]).get(p)
                raw[s][k] = v * (ks[j] if ks else 0.0)

    FBK = {"q62": "jobs_62", "q3133": "jobs_31-33", "q54": "jobs_54", "qall": "jobs_total", "beds": "jobs_62", "tbeds": "jobs_62",
           "majteach": "jobs_62", "nih": "jobs_62", "phys": "jobs_62"}
    SRC = {"p_care": "q62", "carejobs": "q62", "hospjobs": "q62", "fill": "q62", "p_hosp": "tbeds", "beds": "beds",
           "tbeds": "tbeds", "majteach": "majteach", "p_nih": "nih", "nih": "nih", "pharma": "q3133", "devices": "q3133",
           "biotech": "q54", "p_phys": "phys", "phys": "phys", "pop": "pop", "jobs": "qall", "alloc": "qall"}
    DERIVED = {"pts", "p_ls", "lsjobs"}
    assert set(fields) == set(SRC) | DERIVED, set(fields) ^ (set(SRC) | DERIVED)
    rows, srows, fb = {}, {}, collections.Counter()
    for u in units:
        c = u["county_fips"]
        if c in hc["rows"] and c not in split:
            rows[u["unit_id"]] = hc["rows"][c]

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
        parts = [out[x][FI["pharma"]] + out[x][FI["devices"]] + out[x][FI["biotech"]] for x in areas]; pt = sum(parts)
        for k, x in enumerate(areas):
            o = out[x]; share = parts[k] / pt if pt else 1.0 / len(areas)    # life sciences: the piece's share of its parts
            o[FI["lsjobs"]] = (row[FI["lsjobs"]] or 0.0) * share; o[FI["p_ls"]] = (row[FI["p_ls"]] or 0.0) * share
            o[FI["pts"]] = sum(o[FI[k_]] for k_ in ("p_care", "p_hosp", "p_nih", "p_ls", "p_phys"))
        return out
    rnd = lambda o: [round(x, 6 if abs(x) >= 1 else 10) for x in o]
    for c, ps in split.items():
        if c in hc["rows"]:
            for p, o in build(hc["rows"][c], ps, [pop25[p] for p in ps], c).items():
                rows[p] = rnd(o)
    for p, ss in sub_of_piece.items():
        if p in rows and ss:
            for s, o in build(rows[p], ss, [raw[s]["pop"] for s in ss], None).items():
                srows[s] = rnd(o)
    worst = max(abs(sum(rows[p][i] for p in ps) - hc["rows"][c][i]) / abs(hc["rows"][c][i])
                for c, ps in split.items() if c in hc["rows"] for i in range(len(fields)) if hc["rows"][c][i])
    res = {"pillar": "health", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; pieces of the "
           "split counties and their subareas from QCEW sectors, hospitals by ZIP, NIH grants by district and physicians by ZIP",
           "fields": fields, "field_labels": hc.get("field_labels", {}), "weights": hc.get("weights"),
           "method": {f: SRC.get(f, "derived (life sciences: share of its parts; pts: sum)") for f in fields}, "rows": rows,
           "subareas": srows}
    if "totals" in hc:
        res["totals"] = hc["totals"]
    p = os.path.join(HERE, "health_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"health_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); largest piece-sum "
          f"gap {worst:.1e}; hospitals in county pieces placed by ZIP {nh} (unmatched, shared by health care jobs: {len(unmatched)} {unmatched}); "
          f"NIH $ without a matching district {spread / 1e6:.0f}M; physician ZIP placements {nphys:,}; fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
