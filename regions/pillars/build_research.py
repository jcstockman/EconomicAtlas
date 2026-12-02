"""Universities & Research: a new pillar (Capacities; docs/specs/layers.md, Adopted pillar map), built on atlas units.

One script writes the county file, its detail and the atlas-unit file. The components are the adopted ones:
  university R&D             p_rd, rd, rd_raw, inst  NSF HERD FY2024 total R&D by institution (the 906 institutions of
                                                     Innovation's county file), dollars^0.75 per institution (sqrt until 2026-12-01), rescaled to the
                                                     national total
  nonprofit research         p_np, np, nih, np_oth   federal research grants FY2025 to non-university nonprofits:
                                                     NIH project grants and cooperative agreements to nonprofits (as in
                                                     Innovation), plus the research programs of NSF, NASA, DOE, DoD, NOAA,
                                                     NIST, USDA NIFA and AHRQ (by assistance listing; NSF and DoD awards
                                                     all), to recipients whose SAM registration is nonprofit and neither
                                                     higher education nor government (USAspending recipient profiles);
                                                     placed by place of performance for recipients of $5M+, else at the
                                                     recipient's address
  higher education (35%)     p_he, hejobs            college and university jobs (QCEW 2025 NAICS 6112 + 6113, private,
                                                     state and local; suppressed cells filled), as in Labor's county file
  context                    enr, pop, jobs          on-campus students (IPEDS, as in Labor); 2025 population; QCEW jobs
  pts                                                the sum of the component points (1,000 nationally)
Weights (version 2.0, 2026-12-01 pillar review): university R&D and nonprofit research share 65% in proportion to their
national dollars (so a dollar of research counts the same wherever it is performed: about 54% and 11%), with the
square root taken per institution for both (nonprofit recipients of $5M+ by place of performance); higher education
35%. Version 1 gave nonprofits a fixed 20%, so each nonprofit dollar counted about eight times a university dollar.
Structure: the effective number of research institutions (HERD R&D by institution, inverse Herfindahl), with the
institutions as the classes of the detail file.
Atlas units: whole counties keep their rows. Pieces of split counties (and the subareas of every county piece) take
HERD institutions at their IPEDS coordinates (as in Innovation), NIH nonprofit grants as Innovation's atlas-unit file
places them (by congressional district), the other nonprofit research at the recipients' address ZIP codes, college jobs
and students as Labor's atlas-unit file places them (IPEDS campuses), and population and jobs as Base's. Where a source
has nothing in a county's pieces, population is used. Pieces add up exactly to their county in every field.
Writes research_counties.json, research_detail.json and research_units.json next to this script
(published as data/pillars/research/counties.json, detail.json and units.json).
Needs innovation_units.json, labor_units.json and base_units.json next to this script (make innovation labor base).
usage: python3 build_research.py --cache DIR --pillars DIR [--geo DIR]   (geo: the atlas's data/geo, default DIR/../geo)
needs shapely.
"""
import argparse, collections, csv, io, json, math, os, re, sys, time, urllib.error, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys")); sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402
from build_innovation_units import HD, HERD_PT, USA_COUNTIES, words  # noqa: E402

W = {"rd": 0.45, "np": 0.20, "he": 0.35}
API = "https://api.usaspending.gov/api/v2/"
FY = [{"start_date": "2024-10-01", "end_date": "2025-09-30"}]
SETS = {   # federal research programs other than NIH (NIH nonprofits come from Innovation's county file)
    "NSF": {"agencies": [{"type": "awarding", "tier": "toptier", "name": "National Science Foundation"}]},
    "NASA": {"program_numbers": ["43.001", "43.002", "43.003", "43.007", "43.012"]},
    "DOE": {"program_numbers": ["81.049", "81.086", "81.087", "81.089", "81.113", "81.121", "81.122", "81.135"]},
    "DoD": {"program_numbers": ["12.300", "12.351", "12.431", "12.420", "12.630", "12.800", "12.910"]},
    "NOAA, NIST": {"program_numbers": ["11.417", "11.431", "11.432", "11.478", "11.609"]},
    "NIFA, AHRQ": {"program_numbers": ["10.310", "93.226"]}}
UNIV = re.compile(r"\bUNIVERSIT|\bCOLLEGE\b|INSTITUTE OF TECHNOLOGY|POLYTECHNIC|\bREGENTS\b|SCHOOL OF MINES")
CONSORT = re.compile(r"ASSOCIATION|ASSOCIATED UNIVERSITIES|CORPORATION FOR|CONSORTIUM|UNIVERSITIES SPACE|ALLIANCE")
AFFIL = re.compile(r"\b(TECH|A ?& ?M|STATE)\b.*\bRESEARCH (CORP|FOUNDATION)")   # university research arms: in HERD
MIN_REC, MIN_POP = 1e5, 5e6
# left out of nonprofit research (2026-12-01, pillar review):
#  operators of NSF's federally funded research centres, whose cooperative agreements fund labs that Government & Defense
#  already counts as FFRDC R&D (NCAR, NOIRLab, NSO, NRAO and Green Bank)
FFRDC_GRANTEES = re.compile(r"UNIVERSITY CORPORATION FOR ATMOSPHERIC RESEARCH|ASSOCIATION OF UNIVERSITIES FOR RESEARCH IN ASTRONOMY|"
                            r"^ASSOCIATED UNIVERSITIES,? INC")
#  research institutes that report to HERD, whose R&D the university component already counts (NIH grants included)
#  (only where HERD covers the institute's research, not just a small graduate school: Sloan Kettering and Stowers stay)
HERD_NP = re.compile(r"WOODS HOLE OCEANOGRAPHIC|SCRIPPS RESEARCH|COLD SPRING HARBOR|VAN ANDEL|"
                     r"DESERT RESEARCH INSTITUTE|ICAHN SCHOOL|MOREHOUSE SCHOOL OF MEDICINE|EASTERN VIRGINIA MEDICAL|MGH INSTITUTE")
#  pass-through manufacturing institutes and other awards that are not research done at the recipient
PASS = re.compile(r"BIOINDUSTRIAL MANUFACTURING AND DESIGN ECOSYSTEM|NATIONAL CENTER FOR DEFENSE MANUFACTURING|FLEXTECH ALLIANCE|"
                  r"AMERICAN INSTITUTE OF CHEMICAL ENGINEERS|^SEMI$|TRIBAL ENERGY CONSORTIUM|POWER (&|AND) LIGHT|PWR & LIGHT|ELECTRIC COOPERATIVE")
HERD_CTY = {"Woods Hole Oceanographic Institution": "25001"}   # ZIP 02543 lies mostly in Dukes (the Elizabeth Islands); WHOI is in Falmouth
NIH_EX = {"agencies": [{"type": "awarding", "tier": "subtier", "name": "National Institutes of Health"}], "recipient_type_names": ["nonprofit"]}


def post(path, body):
    for t in range(6):
        try:
            req = urllib.request.Request(API + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=600))
        except Exception:
            if t == 5:
                raise
            time.sleep(2 ** t)


def get(path):
    for t in range(6):
        try:
            return json.load(urllib.request.urlopen(API + path, timeout=120))
        except urllib.error.HTTPError as e:
            if e.code < 500 or t == 5:
                raise
            time.sleep(2 ** t)
        except Exception:
            if t == 5:
                raise
            time.sleep(2 ** t)


def recipients(name, ex):
    """[(recipient_id, uei, name, amount)] of a program set, FY2025 grants, down to MIN_REC."""
    def run():
        out, page = [], 1
        while True:
            d = post("search/spending_by_category/recipient/", {"filters": {"time_period": FY, "award_type_codes": ["04", "05"], **ex},
                                                                "limit": 100, "page": page})
            rs = d["results"]; out += [[r["recipient_id"], r.get("uei"), r["name"], r["amount"] or 0.0] for r in rs]
            if not rs or (rs[-1]["amount"] or 0) < MIN_REC or not d["page_metadata"]["hasNext"]:
                return {"rows": out}
            page += 1
    return bx.cached(f"usaspending research recipients {name} FY2025", run, f"USAspending recipients {name}")["rows"]


def profile(rid):
    def run():
        try:
            r = get(f"recipient/{rid}/")
        except urllib.error.HTTPError as e:   # a few recipient ids have no profile: left unclassified (dropped)
            return {"types": [], "loc": {}, "error": e.code}
        return {"types": r.get("business_types") or [], "loc": r.get("location") or {}}
    return bx.cached(f"usaspending recipient {rid}", run, "USAspending recipient profiles")


def pop_counties(name, ex, uei):
    """{county FIPS: amount} of one recipient's FY2025 grants in a program set, by place of performance."""
    def run():
        d = post("search/spending_by_geography/", {"scope": "place_of_performance", "geo_layer": "county",
                                                   "filters": {"time_period": FY, "award_type_codes": ["04", "05"],
                                                               "recipient_search_text": [uei], **ex}})
        return {"r": {r["shape_code"]: r["aggregated_amount"] or 0.0 for r in d["results"]}}
    return bx.cached(f"usaspending research pop {name} {uei} FY2025", run, "USAspending place of performance")["r"]


def v1_counties(pillars, pid):
    """The v1 county file (counties_v1.json since the regroup replaced counties.json), else counties.json."""
    q = os.path.join(pillars, pid, "counties_v1.json")
    return q if os.path.exists(q) else os.path.join(pillars, pid, "counties.json")


EXP = 0.75   # (2026-12-01, review step 8) dollars ** 0.75 per institution or recipient: the square root gave the 446 institutions
             # under $5M 8.6% of university R&D points for 0.58% of the dollars, so many small campuses outweighed large ones


def cmp_(x):
    return x ** EXP


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    ap.add_argument("--geo")
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    inno = json.load(open(v1_counties(a.pillars, "innovation")))
    idet = json.load(open(os.path.join(a.pillars, "innovation", "detail.json")))
    lab = json.load(open(v1_counties(a.pillars, "labor")))
    base = json.load(open(v1_counties(a.pillars, "base")))
    IF = {f: i for i, f in enumerate(inno["fields"])}; LF = {f: i for i, f in enumerate(lab["fields"])}
    BF = {f: i for i, f in enumerate(base["fields"])}
    counties = sorted(lab["rows"])
    xw = list(csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))))
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in xw}; t_cty = {r["tract_geoid"]: r["county_fips"] for r in xw}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}

    # ZIP -> tracts (2020 ZCTA relationship file) by population x land share
    tpop = {}
    with open(bx.fetch("https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt"), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            tpop[r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]] = float(r["POPULATION"])
    zt = collections.defaultdict(list)
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            if r["GEOID_ZCTA5_20"] and float(r["AREALAND_TRACT_20"] or 0) > 0:
                t = r["GEOID_TRACT_20"]
                zt[r["GEOID_ZCTA5_20"]].append((t, tpop.get(t, 0.0) * float(r["AREALAND_PART"]) / float(r["AREALAND_TRACT_20"])))

    def zip_tracts(z):
        ts = [(t, w) for t, w in zt.get((z or "")[:5], []) if t in t_cty]
        tot = sum(w for _, w in ts)
        return [(t, w / tot) for t, w in ts] if tot > 0 else [(t, 1.0 / len(ts)) for t, _ in ts]

    # 1. non-NIH nonprofit research: recipients of the research programs, classified by their SAM registration
    rec = {}
    for sname, ex in SETS.items():
        for rid, uei, name, amt in recipients(sname, ex):
            e = rec.setdefault(rid, {"uei": uei, "name": name, "by": collections.Counter()}); e["by"][sname] += amt
    kept, n_univ_name, n_drop, dropped_amt = [], 0, collections.Counter(), collections.Counter()
    for rid, e in rec.items():
        tot = sum(e["by"].values())
        if tot < MIN_REC:
            continue
        if (UNIV.search(e["name"] or "") and not CONSORT.search(e["name"] or "")) or AFFIL.search(e["name"] or ""):
            n_univ_name += 1; continue
        nm = (e["name"] or "").upper().strip()
        why = "FFRDC operator" if FFRDC_GRANTEES.search(nm) else "HERD reporter" if HERD_NP.search(nm) else "pass-through or not research" if PASS.search(nm) else None
        if why:
            n_drop[why] += 1; dropped_amt[why] += tot; continue
        pr = profile(rid); ty = set(pr["types"])
        if "nonprofit" not in ty or any("higher_education" in t for t in ty) or any("government" in t for t in ty):
            n_drop["not nonprofit" if "nonprofit" not in ty else "higher education" if any("higher_education" in t for t in ty) else "government"] += 1
            continue
        loc = pr["loc"]; z = (loc.get("zip") or "")[:5]
        if loc.get("country_code") not in (None, "USA"):
            continue
        e.update(rid=rid, tot=tot, zip=z, tracts=zip_tracts(z)); kept.append(e)
    oth_c = collections.Counter(); oth_addr = []   # (tracts, amount) placed at the address, for the pieces
    oth_sq = collections.Counter()   # sqrt per recipient (2026-12-01): each recipient's money times sqrt(total) / total
    detail_np = collections.Counter(); unplaced = 0.0
    for e in kept:
        acty = collections.Counter()
        for t, w in e["tracts"]:
            acty[t_cty[t]] += w
        placed = collections.Counter()
        if e["tot"] >= MIN_POP and e["uei"]:
            for sname, amt in e["by"].items():
                if amt >= 1e6:
                    for c, v in pop_counties(sname, SETS[sname], e["uei"]).items():
                        if c in lab["rows"] and v > 0:
                            placed[c] += v
        rest = max(0.0, e["tot"] - sum(placed.values()))
        if placed:   # what place of performance leaves out is abroad or unlocated (AURA's work in Chile): not at the address
            unplaced += rest; rest = 0.0
        for c, v in placed.items():
            oth_c[c] += v; detail_np[(e["name"], c)] += v; oth_sq[c] += v * cmp_(e["tot"]) / e["tot"]
        if rest > 0:
            if not acty:
                unplaced += rest; continue
            for c, w in acty.items():
                oth_c[c] += rest * w; detail_np[(e["name"], c)] += rest * w; oth_sq[c] += rest * w * cmp_(e["tot"]) / e["tot"]
            oth_addr.append((e["tracts"], rest))
        for c, v in placed.items():   # place-of-performance money in a county with the recipient's address goes to that address
            if c in acty:
                oth_addr.append(([(t, w / acty[c]) for t, w in e["tracts"] if t_cty[t] == c], v))

    # 2. HERD institutions, dollars^0.75 per institution, rescaled
    inst = [(n, HERD_CTY.get(n, c), rd) for n, c, rd in idet["institutions"] if rd > 0]
    raw_tot = sum(rd for *_, rd in inst); sq_tot = sum(cmp_(rd) for *_, rd in inst)
    rd_c, rdraw_c, ninst, cls = collections.Counter(), collections.Counter(), collections.Counter(), collections.defaultdict(dict)
    for n, c, rd in inst:
        rd_c[c] += cmp_(rd) * raw_tot / sq_tot; rdraw_c[c] += rd; ninst[c] += 1; cls[c][n] = round(rd / 1e3, 1)

    # 3. the county file
    nih_c = {c: v[IF["nih_np"]] for c, v in inno["rows"].items()}
    # NIH grants to HERD-reporting institutes (counted in university R&D) come out, by place of performance
    nih_herd = collections.Counter()
    for rid, uei, name, amt in recipients("NIH nonprofits", NIH_EX):
        if uei and HERD_NP.search((name or "").upper()):
            for c, v in pop_counties("NIH", NIH_EX, uei).items():
                if c in nih_c and v > 0:
                    nih_herd[c] += v
    for c, v in nih_herd.items():
        nih_c[c] = max(0.0, nih_c[c] - v)
    dropped_amt["HERD reporter (NIH)"] = sum(nih_herd.values())
    # NIH on the same footing as the rest (sqrt per recipient): recipients of $5M+ by their place of performance, the rest of
    # each county's NIH money at the average sqrt(total) / total of the smaller recipients
    nih_big_raw, nih_big_sq, s_sq, s_raw = collections.Counter(), collections.Counter(), 0.0, 0.0
    for rid, uei, name, amt in recipients("NIH nonprofits", NIH_EX):
        nm = (name or "").upper()
        if not amt or amt <= 0 or HERD_NP.search(nm) or FFRDC_GRANTEES.search(nm) or PASS.search(nm):
            continue
        if amt >= MIN_POP and uei:
            for c, v in pop_counties("NIH", NIH_EX, uei).items():
                if c in nih_c and v > 0:
                    nih_big_raw[c] += v; nih_big_sq[c] += v * cmp_(amt) / amt
        else:
            s_sq += cmp_(amt); s_raw += amt
    f_small = s_sq / s_raw if s_raw else 0.0
    nih_sq = {c: nih_big_sq.get(c, 0.0) * (min(1.0, v / nih_big_raw[c]) if nih_big_raw.get(c) else 0.0) + max(0.0, v - nih_big_raw.get(c, 0.0)) * f_small
              for c, v in nih_c.items()}
    # (2026-12-01, pillar review) dollar parity: university R&D and nonprofit research share one weight (65%), each institution
    # or recipient counting as sqrt(dollars); a nonprofit dollar earned about 8 times a university dollar under the old fixed
    # 45/20 split, which favoured hospitals run as independent nonprofits over research volume
    rd_sq = collections.Counter()
    for n, c, rd in inst:
        rd_sq[c] += cmp_(rd)
    np_sq = {c: nih_sq.get(c, 0.0) + oth_sq.get(c, 0.0) for c in counties}
    Srd, Snp = sum(rd_sq.values()), sum(np_sq.values())
    W = {"rd": 0.65 * Srd / (Srd + Snp), "np": 0.65 * Snp / (Srd + Snp), "he": 0.35}
    T = {"rd": sum(rd_c.values()), "rd_raw": raw_tot, "nih": sum(nih_c.values()), "np_oth": sum(oth_c.values()),
         "hejobs": lab["totals"]["hejobs"], "enr": lab["totals"]["enr"]}
    T["np"] = T["nih"] + T["np_oth"]
    fields = ["pts", "p_rd", "p_np", "p_he", "rd", "rd_raw", "inst", "np", "nih", "np_oth", "hejobs", "enr", "pop", "jobs"]
    rows = {}
    for c in counties:
        nih, oth = nih_c.get(c, 0.0), oth_c.get(c, 0.0)
        he, enr = lab["rows"][c][LF["hejobs"]], lab["rows"][c][LF["enr"]]
        p_rd = 1000 * W["rd"] * rd_sq.get(c, 0.0) / Srd; p_np = 1000 * W["np"] * np_sq.get(c, 0.0) / Snp; p_he = 1000 * W["he"] * he / T["hejobs"]
        b = base["rows"].get(c)
        rows[c] = [round(x, 6 if abs(x) >= 1 else 10) for x in
                   [p_rd + p_np + p_he, p_rd, p_np, p_he, rd_c.get(c, 0.0), rdraw_c.get(c, 0.0), ninst.get(c, 0), nih + oth, nih, oth,
                    he, enr, b[BF["pop"]] if b else 0.0, lab["rows"][c][LF["emp"]]]]
    T["pop"] = sum(r[fields.index("pop")] for r in rows.values()); T["jobs"] = sum(r[fields.index("jobs")] for r in rows.values())
    labels = {"pts": "Universities & Research points", "p_rd": "University R&D points", "p_np": "Nonprofit research points",
              "p_he": "Higher education points", "rd": "HERD R&D FY2024, dollars^0.75 per institution, rescaled ($)",
              "rd_raw": "HERD R&D FY2024 ($)", "inst": "HERD institutions", "np": "Federal research grants to nonprofits FY2025 ($)",
              "nih": "NIH grants to nonprofits FY2025 ($)", "np_oth": "Other federal research grants to nonprofits FY2025 ($)",
              "hejobs": "College and university jobs 2025 (QCEW 6112 + 6113)", "enr": "College students on campus (IPEDS 2023-24)",
              "pop": "Population 2025", "jobs": "Covered jobs 2025"}
    cf = {"pillar": "research", "version": "2.0", "unit": "county (2023 FIPS), 50 states and DC", "fields": fields,
          "weights": W, "field_labels": labels, "totals": T, "rows": rows}
    json.dump(cf, open(os.path.join(HERE, "research_counties.json"), "w"), separators=(",", ":"))
    det = {"institutions": [[n, c, rd] for n, c, rd in sorted(inst, key=lambda x: -x[2])],
           "nonprofits": [[n, c, round(v)] for (n, c), v in sorted(detail_np.items(), key=lambda x: -x[1]) if v >= 1e6],
           "classes": {c: v for c, v in cls.items()}}
    json.dump(det, open(os.path.join(HERE, "research_detail.json"), "w"), separators=(",", ":"))

    # 4. atlas units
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
    SJ = json.load(open(os.path.join(geo, "subareas.json"))); sub_of_piece = SJ["subareas"]; sk = SJ["skeys"]
    raw = collections.defaultdict(lambda: collections.defaultdict(float)); ucls = collections.defaultdict(dict)

    def add(cells, src, v):
        for p, s, w in cells:
            raw[p][src] += v * w
            if s:
                raw[s][src] += v * w
    P, SA = [], collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            P.append((f["properties"]["unit_id"], f["properties"]["county_fips"], shape(f["geometry"])))
    tree = STRtree([g for *_, g in P])
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))

    def at_point(lat, lon, c):
        pt = Point(lon, lat); hit = [P[k][0] for k in tree.query(pt) if P[k][1] == c and P[k][2].covers(pt)]
        if not hit:
            return None
        u = hit[0]; sh = [s for s, g in SA.get(u, []) if g.covers(pt)]
        s = sh[0] if sh else (min(SA[u], key=lambda t: t[1].distance(pt))[0] if SA.get(u) else None)
        return [(u, s, 1.0)]
    hd = collections.defaultdict(list)
    z = zipfile.ZipFile(bx.fetch(HD))
    for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig", errors="replace")):
        try:
            hd[r["COUNTYCD"].zfill(5)].append((words(r["INSTNM"]), float(r["LATITUDE"]), float(r["LONGITUD"])))
        except (ValueError, KeyError):
            pass
    unherd = []
    for name, c, rd in inst:
        if c not in pieces:
            continue
        cand = [x for k in USA_COUNTIES.get(c, [c]) for x in hd.get(k, [])] + (hd.get(c, []) if c in USA_COUNTIES else [])
        w = words(name); best = max(cand, key=lambda x: len(w & x[0]) / max(1, len(w | x[0])), default=None)
        if name in HERD_PT:
            cells = at_point(*HERD_PT[name], c)
        else:
            cells = at_point(best[1], best[2], c) if best and len(w & best[0]) >= max(1, len(w) // 2) else None
        if not cells:   # Innovation's unplaced institution (Cold Spring Harbor) is split by population, as there
            unherd.append(name); cells = [(p, None, pop25[p] / sum(pop25[q] for q in pieces[c])) for p in pieces[c]]
        add(cells, "rd", cmp_(rd)); add(cells, "rd_raw", rd); add(cells, "inst", 1.0)
        for p, s, wt in cells:
            for x in (p, s):
                if x:
                    ucls[x][name] = round(ucls[x].get(name, 0.0) + rd * wt / 1e3, 1)
    for tracts, v in oth_addr:
        add([(t_unit[t], t_sa.get(t), w) for t, w in tracts if t_unit.get(t) in pcounty], "np_oth", v)
    iu = json.load(open(os.path.join(HERE, "innovation_units.json"))); lu = json.load(open(os.path.join(HERE, "labor_units.json")))
    bu = json.load(open(os.path.join(HERE, "base_units.json")))
    iui, lui, bui = iu["fields"].index("nih_np"), {f: lu["fields"].index(f) for f in ("hejobs", "enr")}, \
        {f: bu["fields"].index(f) for f in ("pop", "jobs")}
    for p in pcounty:
        raw[p]["nih"] = iu["rows"][p][iui]; raw[p]["hejobs"] = lu["rows"][p][lui["hejobs"]]; raw[p]["enr"] = lu["rows"][p][lui["enr"]]
        raw[p]["pop"] = bu["rows"][p][bui["pop"]]; raw[p]["jobs"] = bu["rows"][p][bui["jobs"]]
        for j, s in enumerate(sub_of_piece.get(p, [])):
            raw[s]["nih"] = iu["subareas"][s][iui]; raw[s]["hejobs"] = lu["subareas"][s][lui["hejobs"]]
            raw[s]["enr"] = lu["subareas"][s][lui["enr"]]
            raw[s]["pop"] = raw[p]["pop"] * sk["u_pop"][p][j]; raw[s]["jobs"] = raw[p]["jobs"] * sk["u_jobs"][p][j]
    SRC = {"p_rd": "rd", "rd": "rd", "rd_raw": "rd_raw", "inst": "inst", "nih": "nih", "np_oth": "np_oth",
           "p_he": "hejobs", "hejobs": "hejobs", "enr": "enr", "pop": "pop", "jobs": "jobs"}
    FI = {f: i for i, f in enumerate(fields)}
    urows, srows, fb = {}, {}, collections.Counter()
    for u in units:
        if u["county_fips"] in rows and u["county_fips"] not in split:
            urows[u["unit_id"]] = rows[u["county_fips"]]

    def build(row, areas, wts, tag):
        out = {x: [0.0] * len(fields) for x in areas}
        for f, src in SRC.items():
            v = row[FI[f]]
            if not v:
                continue
            vs = [raw[x][src] for x in areas]; t = sum(vs)
            if t > 0:
                sh = [x / t for x in vs]
            else:
                tw = sum(wts); sh = [x / tw for x in wts] if tw else [1.0 / len(areas)] * len(areas)
                if tag:
                    fb[f"{f}<-pop"] += 1
            for x, w in zip(areas, sh):
                out[x][FI[f]] = v * w
        for x in areas:
            o = out[x]; o[FI["np"]] = o[FI["nih"]] + o[FI["np_oth"]]
            o[FI["p_np"]] = row[FI["p_np"]] * (o[FI["np"]] / row[FI["np"]]) if row[FI["np"]] else 0.0
            o[FI["pts"]] = o[FI["p_rd"]] + o[FI["p_np"]] + o[FI["p_he"]]
        return out
    rnd = lambda o: [round(x, 6 if abs(x) >= 1 else 10) for x in o]
    for c, ps in split.items():
        if c in rows:
            for p, o in build(rows[c], ps, [pop25[p] for p in ps], c).items():
                urows[p] = rnd(o)
    for p, ss in sub_of_piece.items():
        if p in urows and ss:
            for s, o in build(urows[p], ss, [raw[s]["pop"] for s in ss], None).items():
                srows[s] = rnd(o)
    worst = max(abs(sum(urows[p][i] for p in ps) - rows[c][i]) / abs(rows[c][i])
                for c, ps in split.items() if c in rows for i in range(len(fields)) if rows[c][i])
    uf = {"pillar": "research", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; pieces of "
          "the split counties and their subareas from HERD campuses, nonprofit research by district and address, IPEDS campuses",
          "fields": fields, "field_labels": labels, "weights": W, "totals": T,
          "method": {f: SRC.get(f, {"np": "nih + np_oth", "p_np": "np share", "pts": "sum of the component points"}.get(f)) for f in fields},
          "rows": urows, "subareas": srows, "classes": {k: v for k, v in ucls.items()}}
    json.dump(uf, open(os.path.join(HERE, "research_units.json"), "w"), separators=(",", ":"))
    print(f"research_counties.json: {len(rows):,} counties; HERD {len(inst)} institutions ${raw_tot / 1e9:.1f}B; nonprofit research "
          f"${T['np'] / 1e9:.2f}B (NIH ${T['nih'] / 1e9:.2f}B, other ${T['np_oth'] / 1e9:.2f}B from {len(kept)} recipients; "
          f"{n_univ_name} universities and their research arms by name, dropped {dict(n_drop)} (${ {k: round(v / 1e6, 1) for k, v in dropped_amt.items()} }M), abroad or unplaced ${unplaced / 1e6:.1f}M); college jobs {T['hejobs']:,.0f}")
    print(f"research_units.json: {len(urows):,} units, {len(srows)} subareas; largest piece-sum gap {worst:.1e}; HERD split by "
          f"population: {unherd or 'none'}; fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
