"""The adopted pillar regroup (docs/specs/layers.md, Adopted pillar map; Pillars on atlas units, 14).

Rebuilds six pillars with the adopted components, for counties and atlas units at once. Each pillar starts from its
v1 county file (data/pillars/<id>/counties_v1.json, else counties.json) and its v2.0 atlas-unit file
(regions/pillars/<id>_units.json); new or changed fields come from the sources named below. Weights: Health Care
30/30/15/25 (decided 2026-11-29); the others keep the remaining v1 weights in proportion.
  Talent (labor)                 bachelor's+ adults, skilled occupations (all six OEWS groups, as v1), dynamism; 1/3 each.
                                 Employment and wage mass are Base's; higher education is Universities & Research's.
  Innovation & Venture           invention 45, risk capital 27.5, formation 27.5. Research (HERD, NIH nonprofits) is
                                 Universities & Research's; the tech workforce is Talent's (OEWS).
  Infrastructure                 air 17.5, cargo 10, freight 17.5, ports 15, logistics 15, transit 10, broadband 7.5,
                                 rescaled to 100. Generating capacity leaves (one power measure: Industrial's net
                                 generation). Freight: each FAF zone's tons and value are shared to its counties by
                                 private jobs in NAICS 42 and 48-49 only (QCEW 2025), not 21 and 31-33. Since
                                 2026-12-01 the port sqrt is per port complex (PORT_COMPLEX: San Pedro Bay, Galveston
                                 Bay, the Lower Mississippi, ...), and transit is sqrt per metro or micropolitan system
                                 (linear before). Step 4 (2026-12-01): the 101 land ports of entry with truck traffic
                                 join the ports (BTS inbound trucks, latest 12 months, 2 TEU each, in the container half).
  Industrial & Energy            manufacturing jobs and output less pharmaceuticals and medical devices (3254, 3391:
                                 Health Care's; refining out of output since 2026-12-01) 22.5 + 22.5; agriculture 12.5;
                                 extraction 12.5; refining 7.5; net generation (EIA-923, in proportion to MWh since
                                 2026-12-01; sqrt per plant before) 12.5; clean-energy build-out 10: wind, solar,
                                 storage and geothermal nameplate MW in service since 2021 or under construction
                                 (EIA-860 2025), sqrt per plant.
  Government & Defense (public)  federal civilian 27.8, military 22.2, state government 16.7, federal contracts 22.2,
                                 federal labs 11.1. State government less schools, colleges and universities (6111,
                                 6112, 6113) and hospitals (622), state-owned (QCEW 2025; suppressed county cells filled
                                 from the state remainder by public institutions' IPEDS staff and state hospital beds).
                                 Federal civilian jobs less federal hospitals (622, own code 1: Health Care counts them).
                                 Contracts less the contracts of the FFRDC operators and Johns Hopkins APL (the labs stay
                                 here, as their R&D). Grants leave (Universities & Research).
  Health Care (health)           regional health jobs 30: health care jobs (621 private, 622 all) above the rate per
                                 resident expected for the county's population (a log-log curve through the median
                                 county, flat above 500,000 residents); regional Medicare stays 30: fee-for-service
                                 inpatient cases by patients living 50 km or more from the hospital, beyond 500 km only
                                 at hospitals with a major medical school affiliation (CMS Hospital Service Area File
                                 2025; suppressed cells of 1-10 counted as 3); physicians 15; life sciences 25 (3254,
                                 3391, 541714). NIH is Universities & Research's; hospital beds are context.
Atlas units: whole counties keep their county rows. Pieces of split counties and subareas take each county value x
their share: unchanged fields by their v2.0 unit values; new fields from placed sources (FAF key jobs from the QCEW piece
file; pharma and devices from Health's unit file; build-out plants at their coordinates; state colleges and hospitals by
Labor's college jobs and Health's hospital jobs; operator contracts at their lab sites; regional health jobs from each
area's own jobs and population against the rate expected for its county's population; Medicare stays, all and
regional, at the hospitals' ZIP codes).
Pieces add up to their county in every field.
Writes regroup/<id>_counties.json and regroup/<id>_units.json next to this script.
usage: python3 build_regroup.py --cache DIR --pillars DIR [--geo DIR]
needs shapely and openpyxl.
"""
import argparse, collections, csv, io, json, math, os, re, statistics, sys, time, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys")); sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402
from build_industrial_units import EIA860, xlsx_rows, zmember, num  # noqa: E402

QCEW_IND = "https://data.bls.gov/cew/data/api/2025/a/industry/{n}.csv"
BTS_TRUCKS = ("https://data.bts.gov/resource/keg4-3bc2.json?$select=port_name,state,port_code,border,measure,sum(value)%20as%20v,"
              "max(latitude)%20as%20lat,max(longitude)%20as%20lon&$where=date%20%3E=%20%272025-11-01T00:00:00%27%20AND%20date%20%3C=%20"
              "%272026-10-01T00:00:00%27%20AND%20measure=%27Trucks%27&$group=port_name,state,port_code,border,measure&$limit=5000")
HSAF = "https://data.cms.gov/sites/default/files/2026-06/5c0137be-b61d-4493-af6b-63a79b4a314c/Hospital_Service_Area_2025.csv"
POS = "https://data.cms.gov/sites/default/files/2025-08/ab6b6f06-c7e6-49f1-a93d-c4564dfa394f/Hospital_and_Other_data_Q2_2025.csv"
USA = "https://api.usaspending.gov/api/v2/search/spending_by_geography/"
HSAF_SUPPRESSED = 3.0
BFS = "https://www.census.gov/econ/bfs/csv/bfs_monthly.csv"   # Business Formation Statistics, states: BA_BA, BA_HBA
SAGDP = "https://apps.bea.gov/regional/zip/SAGDP.zip"   # state GDP by industry (SAGDP2: line 31, petroleum and coal products)
CLEAN = {"WND", "SUN", "MWH", "GEO"}
OPERABLE, BUILDING = {"OP", "SB", "OA", "OS"}, {"U", "V", "TS"}
# FFRDC operators: registered recipient name (matched exactly, ignoring "The", punctuation and LLC/Inc), optional
# recipient IDs (UEI) to keep when the name also covers non-FFRDC business, and the labs in public_labs.csv they run
OPERATORS = {
    "NATIONAL TECHNOLOGY & ENGINEERING SOLUTIONS OF SANDIA": (None, ["Sandia National Laboratories"]),
    "TRIAD NATIONAL SECURITY": (None, []), "UT-BATTELLE": (None, []), "BATTELLE ENERGY ALLIANCE": (None, []),
    "BATTELLE MEMORIAL INSTITUTE": ({"CWKJEXDG79A7"}, []),            # Pacific Northwest National Laboratory only
    "BATTELLE SAVANNAH RIVER ALLIANCE": (None, []), "ALLIANCE FOR ENERGY INNOVATION": (None, []),   # NREL (2025 operator)
    "ALLIANCE FOR SUSTAINABLE ENERGY": (None, []), "LEIDOS BIOMEDICAL RESEARCH": (None, []), "JEFFERSON SCIENCE ASSOCIATES": (None, []),
    "INSTITUTE FOR DEFENSE ANALYSES": (None, ["Center for Communications and Computing"]),
    "LAWRENCE LIVERMORE NATIONAL SECURITY": (None, ["Lawrence Livermore National Laboratory"]),
    "CALIFORNIA INSTITUTE OF TECHNOLOGY": (None, ["Jet Propulsion Laboratory"]),
    "MASSACHUSETTS INSTITUTE OF TECHNOLOGY": (None, ["Lincoln Laboratory"]),
    "MITRE CORPORATION": (None, ["National Security Engineering Center", "Center for Enterprise Modernization",
                                 "Center for Advanced Aviation System Development", "CMS Alliance to Modernize Healthcare",
                                 "Homeland Security Systems Engineering and Development Institute", "National Cybersecurity Center of Excellence"]),
    "AEROSPACE CORPORATION": (None, ["Aerospace Federally Funded Research and Development Center"]),
    "UCHICAGO ARGONNE": (None, ["Argonne National Laboratory"]), "BROOKHAVEN SCIENCE ASSOCIATES": (None, ["Brookhaven National Laboratory"]),
    "FERMI FORWARD DISCOVERY GROUP": (None, ["Fermi National Accelerator Laboratory"]),
    "FERMI RESEARCH ALLIANCE": (None, ["Fermi National Accelerator Laboratory"]),
    "REGENTS OF THE UNIVERSITY OF CALIFORNIA": (None, ["Lawrence Berkeley National Laboratory"]),
    "LELAND STANFORD JUNIOR UNIVERSITY": (None, []), "CARNEGIE MELLON UNIVERSITY": (None, ["Software Engineering Institute"]),
    "RAND CORPORATION": (None, ["National Defense Research Institute", "Project Air Force", "Arroyo Center"]),
    "CNA CORPORATION": (None, []),
    # (review 2026-12-01) a university-affiliated research centre whose costs are in its university's HERD R&D (Johns
    # Hopkins: $4.1B, placed in Baltimore city): its contracts come out of Government & Defense like an FFRDC's
    "JOHNS HOPKINS UNIVERSITY APPLIED PHYSICS LABORATORY": (None, ["Applied Physics Laboratory"])}
FY25 = [{"start_date": "2024-10-01", "end_date": "2025-09-30"}]


def onorm(s):
    s = re.sub(r"[^A-Z0-9& ]", " ", (s or "").upper()); s = re.sub(r"^THE\s+|\s+THE$", "", s.strip())
    s = re.sub(r"\s+(LLC|L L C|INC|INCORPORATED|CORP)$", "", s.strip()); return re.sub(r"\s+", " ", s).strip()


def post_json(url, body):
    for t in range(6):
        try:
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=600))
        except Exception:
            if t == 5:
                raise
            time.sleep(2 ** t)


def operator_contracts(name, ueis=None):
    """{county FIPS: FY2025 contract obligations (A-D)} of one FFRDC operator, by place of performance."""
    def run():
        d = post_json("https://api.usaspending.gov/api/v2/search/spending_by_category/recipient/",
                      {"filters": {"time_period": FY25, "award_type_codes": ["A", "B", "C", "D"], "recipient_search_text": [name]}, "limit": 50})
        keep = sorted({r["uei"] for r in d["results"] if r.get("uei") and onorm(r["name"]) == onorm(name) and (ueis is None or r["uei"] in ueis)})
        out = collections.Counter()
        for u in keep:
            g = post_json(USA, {"scope": "place_of_performance", "geo_layer": "county",
                                "filters": {"time_period": FY25, "award_type_codes": ["A", "B", "C", "D"], "recipient_search_text": [u]}})
            for r in g["results"]:
                out[r["shape_code"]] += r["aggregated_amount"] or 0.0
        return {"r": dict(out), "ueis": keep}
    return bx.cached(f"usaspending operator contracts by uei {name} {sorted(ueis) if ueis else ''} FY2025", run, "USAspending FFRDC operator contracts")["r"]


# Port complexes (2026-12-01): USACE port areas that share one harbour or channel entrance, or one joint operator; the
# Infrastructure pillar takes the sqrt per complex. Port areas not listed are complexes of their own.
PORT_COMPLEX = {n: g for g, ns in {
    "San Pedro Bay": ["Port of Los Angeles, CA", "Port of Long Beach, CA"],
    "Galveston Bay": ["Houston Port Authority, TX", "Texas City, TX", "Galveston, TX"],
    "Sabine-Neches Waterway": ["Beaumont, TX", "Port Arthur, TX", "Orange County Nav District, TX"],
    "Lower Mississippi River": ["South Louisiana, LA, Port of", "New Orleans, LA", "Port of Greater Baton Rouge, LA",
                                "Plaquemines Port District, LA"],
    "Northwest Seaport Alliance": ["Seattle, WA", "Tacoma, WA"],
    "Lower Columbia River": ["Port of Portland, OR", "Port of Vancouver USA, WA", "Port of Kalama, WA", "Port of Longview, WA"],
    "Delaware River": ["Philadelphia Regional Port, PA", "South Jersey Port Corp, NJ", "Wilmington, DE"],
    "San Francisco Bay": ["Port of Oakland, CA", "Richmond, CA", "San Francisco Port, CA", "Redwood City, CA"],
    "O'ahu": ["Honolulu, O'ahu, HI", "Kalaeloa Barbers Point, HI"],
    "El Paso–Juárez crossings": ["El Paso, Texas (land port)", "Ysleta, Texas (land port)"],
}.items() for n in ns}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    ap.add_argument("--geo")
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    OUT = os.path.join(HERE, "regroup"); os.makedirs(OUT, exist_ok=True)

    def v1(p, f="counties"):
        q = os.path.join(a.pillars, p, f + "_v1.json")
        return json.load(open(q if f == "counties" and os.path.exists(q) else os.path.join(a.pillars, p, f + ".json")))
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
    ucounty = {u["unit_id"]: u["county_fips"] for u in units}
    SJ = json.load(open(os.path.join(geo, "subareas.json"))); sub_of_piece = SJ["subareas"]; sk = SJ["skeys"]
    sa_piece = {s: p for p, ss in sub_of_piece.items() for s in ss}
    xw = list(csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))))
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in xw}; t_cty = {r["tract_geoid"]: r["county_fips"] for r in xw}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    tpop, tpt = {}, {}
    with open(bx.fetch("https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt"), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            g = r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]; tpop[g] = float(r["POPULATION"]); tpt[g] = (float(r["LATITUDE"]), float(r["LONGITUDE"]))
    zt = collections.defaultdict(list)
    with open(bx.fetch(bk.ZCTA_TRACT), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            t = r["GEOID_TRACT_20"]
            if r["GEOID_ZCTA5_20"] and float(r["AREALAND_TRACT_20"] or 0) > 0 and t in t_cty:
                zt[r["GEOID_ZCTA5_20"]].append((t, tpop.get(t, 0.0) * float(r["AREALAND_PART"]) / float(r["AREALAND_TRACT_20"])))
    zw = {}
    for z, ts in zt.items():
        tot = sum(w for _, w in ts)
        zw[z] = [(t, w / tot) for t, w in ts] if tot > 0 else [(t, 1.0 / len(ts)) for t, _ in ts]
    # shapes of every unit (for plants anywhere) and the subareas of pieces
    U, SA = [], collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        U.append((f["properties"]["unit_id"], shape(f["geometry"])))
    utree = STRtree([g for _, g in U])
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))

    def at(lat, lon):
        """(county, unit, subarea) of a point; None outside the units."""
        pt = Point(float(lon), float(lat)); hit = [U[k][0] for k in utree.query(pt) if U[k][1].covers(pt)]
        if not hit:
            return None
        u = hit[0]; c = ucounty.get(u)
        if c is None:
            return None
        sh = [s for s, g in SA.get(u, []) if g.covers(pt)]
        return c, u, (sh[0] if sh else None)

    def closing(cty_rows, fields, old_units, raw, SRC, post, label):
        """Unit rows and subarea rows: whole counties keep the county row; pieces and subareas take each county value x
        their share of the field's source (raw[src][area], or the old unit value of the field named by ('old', f))."""
        FI = {f: i for i, f in enumerate(fields)}; OF = {f: i for i, f in enumerate(old_units["fields"])}
        fb = collections.Counter()

        def val(area, src):
            if isinstance(src, tuple):
                row = old_units["rows"].get(area) if area in old_units["rows"] else old_units["subareas"].get(area)
                return row[OF[src[1]]] if row else 0.0
            return raw[src].get(area, 0.0)

        def build(row, areas, wts, tag):
            out = {x: [0.0] * len(fields) for x in areas}
            for f, src in SRC.items():
                v = row[FI[f]]
                if not v:
                    continue
                vs = [max(0.0, val(x, src)) for x in areas]; t = sum(vs)
                if t > 0:
                    sh = [x / t for x in vs]
                else:
                    tw = sum(wts); sh = [x / tw for x in wts] if tw else [1.0 / len(areas)] * len(areas)
                    if tag:
                        fb[f"{f}<-pop"] += 1
                for x, w in zip(areas, sh):
                    out[x][FI[f]] = v * w
            for x in areas:
                post(out[x], FI)
            return out
        rnd = lambda o: [round(x, 6 if abs(x) >= 1 else 10) for x in o]
        urows, srows = {}, {}
        for u in units:
            c = u["county_fips"]
            if c in cty_rows and c not in split:
                urows[u["unit_id"]] = cty_rows[c]
        for c, ps in split.items():
            if c in cty_rows:
                for p, o in build(cty_rows[c], ps, [pop25[p] for p in ps], c).items():
                    urows[p] = rnd(o)
        for p, ss in sub_of_piece.items():
            if p in urows and ss:
                spop = [pop25[p] * (sk["u_pop"][p][j] if p in sk["u_pop"] else 1.0 / len(ss)) for j in range(len(ss))]
                for s, o in build(urows[p], ss, spop, None).items():
                    srows[s] = rnd(o)
        worst = max((abs(sum(urows[p][i] for p in ps) - cty_rows[c][i]) / abs(cty_rows[c][i])
                     for c, ps in split.items() if c in cty_rows for i in range(len(fields)) if cty_rows[c][i]), default=0.0)
        print(f"  {label}: {len(urows):,} units, {len(srows)} subareas; largest piece-sum gap {worst:.1e}; fallbacks {dict(fb) or 'none'}")
        return urows, srows

    def write(pid, cf, urows, srows, ou, notes):
        cf = dict(cf); json.dump(cf, open(os.path.join(OUT, f"{pid}_counties.json"), "w"), separators=(",", ":"))
        uf = {"pillar": pid, "version": cf["version"] + " (atlas units)", "unit": "atlas unit: whole counties as published; pieces "
              "of the split counties and their subareas by each field's source (see regroup notes)", "fields": cf["fields"],
              "field_labels": cf.get("field_labels", {}), "weights": cf["weights"], "totals": cf["totals"], "notes": notes,
              "rows": urows, "subareas": srows}
        for k in ("classes", "research_mix"):
            if k in ou and k != "research_mix":
                uf[k] = ou[k]
        json.dump(uf, open(os.path.join(OUT, f"{pid}_units.json"), "w"), separators=(",", ":"))

    def rows_dict(cf):
        F = cf["fields"]; return {c: dict(zip(F, v)) for c, v in cf["rows"].items()}

    def to_rows(d, fields):
        return {c: [round(x.get(f, 0.0), 6 if abs(x.get(f, 0.0)) >= 1 else 10) for f in fields] for c, x in d.items()}

    def tot(d, f):
        return sum(x.get(f, 0.0) for x in d.values())

    def ld_units(pid):
        return json.load(open(os.path.join(HERE, f"{pid}_units.json")))

    def rescale(pid, old_cf, keep, new_w, labels_new=None):
        """Points of kept components times new weight / old weight."""
        ow = old_cf["weights"]; return {k: new_w[k] / ow[k] for k in keep}

    # ---------------- Talent ----------------
    lc = v1("labor"); L = rows_dict(lc); W = {"ba25": 1 / 3, "skilled": 1 / 3, "dyn": 1 / 3}; k = (1 / 3) / 0.18
    F = ["pts", "p_ba25", "p_skilled", "p_dyn", "ba25", "skilled", "dyn_h", "dyn_g", "pop1664", "alloc", "fill"]
    NL = {}
    for c, x in L.items():
        n = {f: x[f] for f in ("ba25", "skilled", "dyn_h", "dyn_g", "pop1664")}
        for f in ("p_ba25", "p_skilled", "p_dyn"):
            n[f] = x[f] * k
        n["alloc"] = n["p_skilled"]; n["fill"] = min(x["fill"], x["p_dyn"]) * k
        n["pts"] = n["p_ba25"] + n["p_skilled"] + n["p_dyn"]; NL[c] = n
    T = {f: lc["totals"][f] for f in ("ba25", "skilled", "dyn_h", "dyn_g", "pop1664")}
    cf = {"pillar": "labor", "version": "3.0", "unit": lc["unit"], "fields": F, "weights": W, "totals": T,
          "field_labels": {f: lc["field_labels"].get(f, f) for f in F} | {"pts": "Talent points", "p_ba25": "Degree holders points", "p_skilled": "Skilled occupations points", "p_dyn": "Dynamism points"},
          "rows": to_rows(NL, F)}
    ou = ld_units("labor")
    SRC = {f: ("old", f) for f in ("p_ba25", "p_skilled", "p_dyn", "ba25", "skilled", "dyn_h", "dyn_g", "pop1664")} | {"alloc": ("old", "p_skilled"), "fill": ("old", "p_dyn")}
    post = lambda o, FI: o.__setitem__(FI["pts"], o[FI["p_ba25"]] + o[FI["p_skilled"]] + o[FI["p_dyn"]])
    print("Talent"); ur, sr = closing(cf["rows"], F, ou, {}, SRC, post, "talent")
    write("labor", cf, ur, sr, ou, "Talent: bachelor's+ adults, skilled occupations and dynamism, a third each (regroup 2026-11-29)")

    # ---------------- Innovation & Venture ----------------
    ic = v1("innovation"); I = rows_dict(ic); W = {"inv": 0.45, "form": 0.275, "cap": 0.275}
    F = ["pts", "p_inv", "p_form", "p_cap", "patents", "apps", "apps_hp", "formd", "formd_raw", "sbir", "jobs", "alloc", "fill"]
    # (2026-12-01, review step 8) formation counts high-propensity applications (those likely to become employers: Census BFS
    # BA_HBA), estimated per county as its applications x its state's high-propensity share in 2025 (BFS publishes only all
    # applications by county). Shares run from 22% (Washington) to 39% (New York); Florida's (31%) is above the US 29.7%, so
    # Miami's formation points do not fall: its filings carry the state's employer intent.
    hp = collections.defaultdict(lambda: [0.0, 0.0]); ab = {v.upper(): k for k, v in bk.ST.items()}
    for r in csv.DictReader(open(bx.fetch(BFS), encoding="utf-8")):
        if r["sa"] == "U" and r["naics_sector"] == "TOTAL" and r["year"] == "2025" and r["series"] in ("BA_BA", "BA_HBA") and r["geo"] in ab:
            v = sum(float(r[m]) for m in ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec") if r[m] not in ("", None))
            hp[ab[r["geo"]]][0 if r["series"] == "BA_BA" else 1] += v
    hp_sh = {st: h / b_ for st, (b_, h) in hp.items() if b_ > 0}
    # registered-agent counties (2026-12-01, pillar review): business applications above 50 per 1,000 residents (the 99.5th
    # percentile; Sheridan WY 1,438, Laramie WY 145, Kent DE 128) are mostly companies formed through registered agents, not
    # local businesses. Applications are capped at 50 per 1,000 and Form D capital is cut by the same factor.
    AGENT_CAP = 50.0
    bc = v1("base"); bpi = bc["fields"].index("pop"); bpop = {c: v[bpi] for c, v in bc["rows"].items()}
    NI, agents = {}, {}
    for c, x in I.items():
        n = {f: x[f] for f in ("patents", "apps", "formd", "formd_raw", "sbir", "jobs")}
        pop = bpop.get(c, 0.0); rate = 1000 * n["apps"] / pop if pop > 0 else 0.0
        if rate > AGENT_CAP:
            f = AGENT_CAP / rate; agents[c] = (round(rate, 1), round(n["apps"] * (1 - f)))
            for k in ("apps", "formd", "formd_raw"):
                n[k] *= f
        n["apps_hp"] = n["apps"] * hp_sh.get(c[:2], 0.0)
        n["p_inv"] = x["p_inv"] * W["inv"] / 0.25
        n["alloc"] = 0.0; n["fill"] = 0.0; NI[c] = n
    Ta, Th, Tf, Ts_ = tot(NI, "apps"), tot(NI, "apps_hp"), tot(NI, "formd"), tot(NI, "sbir")
    print(f"  high-propensity share of applications 2025: US {Th / Ta:.1%}; lowest {sorted((round(v, 3), bk.ST[k].upper()) for k, v in hp_sh.items())[:4]}; highest {sorted((round(v, 3), bk.ST[k].upper()) for k, v in hp_sh.items())[-4:]}")
    for c, n in NI.items():
        n["p_form"] = 1000 * W["form"] * n["apps_hp"] / Th; n["p_cap"] = 1000 * W["cap"] * (0.5 * n["formd"] / Tf + 0.5 * n["sbir"] / Ts_)
        n["pts"] = n["p_inv"] + n["p_form"] + n["p_cap"]
    print(f"  registered-agent counties capped at {AGENT_CAP:.0f} applications per 1,000 residents: {len(agents)} "
          f"({sum(v[1] for v in agents.values()):,} applications left out; largest {sorted(agents.items(), key=lambda kv: -kv[1][1])[:5]})")
    T = {f: ic["totals"][f] for f in ("patents", "jobs")} | {"apps": Ta, "apps_hp": Th, "formd": Tf, "sbir": Ts_}
    cf = {"pillar": "innovation", "version": "3.1", "unit": ic["unit"], "fields": F, "weights": W, "totals": T,
          "field_labels": {f: ic["field_labels"].get(f, f) for f in F} | {"pts": "Innovation & Venture points", "apps_hp": "High-propensity business applications 2025 (estimated: county applications x the state's BFS high-propensity share)", "p_form": "Business formation points (high-propensity applications)"}, "rows": to_rows(NI, F)}
    ou = ld_units("innovation")
    SRC = {f: ("old", f) for f in ("p_inv", "p_form", "p_cap", "patents", "apps", "formd", "formd_raw", "sbir", "jobs")} | {"apps_hp": ("old", "apps")}
    post = lambda o, FI: o.__setitem__(FI["pts"], o[FI["p_inv"]] + o[FI["p_form"]] + o[FI["p_cap"]])
    print("Innovation & Venture"); ur, sr = closing(cf["rows"], F, ou, {}, SRC, post, "innovation")
    write("innovation", cf, ur, sr, ou, "Innovation & Venture: invention 45, risk capital 27.5, formation 27.5 (regroup 2026-11-29)")

    # ---------------- Infrastructure ----------------
    xc = v1("infrastructure"); X = rows_dict(xc); xdet = v1("infrastructure", "detail"); ow = xc["weights"]
    xdet["ports"] = [p for p in xdet["ports"] if not p[0].endswith("(land port)")]   # a published detail already carries them
    W = {k: v / 0.925 for k, v in {"air": 0.175, "cargo": 0.1, "frt": 0.175, "port": 0.15, "log": 0.15, "transit": 0.1, "bb": 0.075}.items()}
    sec = v1("labor", "sectors"); si = {s: i for i, s in enumerate(sec["sectors"])}
    fkey = {c: v[si["42"]] + v[si["48-49"]] for c, v in sec["rows"].items()}
    zone = xdet["faf_zone"]; zt_kt, zt_val, zkey = collections.Counter(), collections.Counter(), collections.Counter()
    for c, x in X.items():
        z = zone.get(c); zt_kt[z] += x["frt_ktons"]; zt_val[z] += x["frt_val"]; zkey[z] += fkey.get(c, 0.0)
    F = ["pts", "p_air", "p_cargo", "p_frt", "p_port", "p_log", "p_transit", "p_bb", "enpl", "cargo_lbs", "frt_ktons", "frt_val",
         "port_tons", "port_teu", "logjobs", "upt", "pmt", "bbhh", "hh", "m5g", "area", "pop", "jobs", "alloc", "fill"]
    NX = {}
    for c, x in X.items():
        n = {f: x[f] for f in F if f in x and not f.startswith("p_") and f not in ("pts", "alloc", "fill", "frt_ktons", "frt_val")}
        z = zone.get(c); s = fkey.get(c, 0.0) / zkey[z] if zkey[z] > 0 else (x["frt_ktons"] / zt_kt[z] if zt_kt[z] else 0.0)
        n["frt_ktons"] = zt_kt[z] * s; n["frt_val"] = zt_val[z] * s
        for f in ("air", "cargo", "log"):
            n["p_" + f] = x["p_" + f] * W[f] / ow[f]
        n["fill"] = x["fill"] * W["log"] / ow["log"]
        NX[c] = n
    # (2026-12-01, pillar review) ports: the sqrt is taken per port complex (one harbour or channel entrance, or one joint
    # operator), not per USACE port area, so splitting a harbour between two authorities no longer earns it more points;
    # each port keeps its share of its complex's points in proportion to its tons (TEUs). A port on several counties is
    # split equally among them, as in v1.
    # land border crossings (2026-12-01, step 4): each land port of entry joins the ports as a gateway, its inbound trucks over
    # the latest 12 months (BTS Border Crossing Entry Data) counted as 2 TEU each in the container half (a trailer carries
    # about 2 TEU; inbound only, so about half the two-way flow); no tons. Rail crossings are not counted (BTS reports
    # trains, not containers). Ports that missed every unit (on the river or the line) are moved up to 2 km inland.
    land, land_at = [], {}
    for r in json.load(open(bx.fetch(BTS_TRUCKS, "bts_border_trucks_2025_11_2026_10.json"))):
        if r.get("measure") != "Trucks" or not r.get("lat"):
            continue
        lat, lon, hit = float(r["lat"]), float(r["lon"]), None
        for d in (0.0, 0.005, 0.01, 0.02):
            for dy, dx in ((0, 0), (-d, 0), (d, 0), (0, -d), (0, d), (-d, -d), (-d, d), (d, -d), (d, d)):
                hit = at(lat + dy, lon + dx)
                if hit:
                    break
            if hit:
                break
        if not hit:
            continue
        nm = f"{r['port_name']}, {r['state']} (land port)"
        land.append([nm, [hit[0]], 0.0, 2.0 * float(r["v"])]); land_at[nm] = hit
    ports = xdet["ports"] + land
    gt, ge = collections.Counter(), collections.Counter()
    for nm, cs, t, e in ports:
        g = PORT_COMPLEX.get(nm, nm); gt[g] += t; ge[g] += e
    assert set(PORT_COMPLEX) <= {x[0] for x in ports}, set(PORT_COMPLEX) - {x[0] for x in ports}
    St, Se = sum(math.sqrt(v) for v in gt.values()), sum(math.sqrt(v) for v in ge.values())
    pp, pland, land_teu = collections.Counter(), collections.Counter(), collections.Counter()
    for nm, cs, t, e in ports:
        g = PORT_COMPLEX.get(nm, nm)
        v = 1000 * W["port"] * 0.5 * ((math.sqrt(gt[g]) * t / gt[g] / St if gt[g] else 0.0) + (math.sqrt(ge[g]) * e / ge[g] / Se if ge[g] else 0.0))
        for c in cs:
            pp[c] += v / len(cs)
        if nm in land_at:
            c, u, sa = land_at[nm]
            for ar in (u, sa):
                if ar:
                    pland[ar] += v; land_teu[ar] += e
            land_teu["c:" + c] += e
    json.dump(dict(xdet, ports=sorted(ports, key=lambda p: -(p[2] + p[3] * 10)), land_ports="Land ports of entry (2026-12-01): BTS inbound trucks Nov 2025-Oct 2026 x 2 in the TEU column, no tonnage"),
              open(os.path.join(HERE, "regroup", "infrastructure_detail.json"), "w"), separators=(",", ":"))
    print(f"  land ports: {len(land)} placed, {sum(x[3] for x in land) / 2 / 1e6:.2f}M inbound trucks; largest {sorted(land, key=lambda x: -x[3])[0][0]}")
    # transit: the sqrt per metro or micropolitan area (the urbanized area's system; counties outside CBSAs on their own),
    # shared to its counties in proportion to their trips (passenger miles), as airports and ports are by facility. v1 was
    # linear, so New York's system was 40% of the component and transit 91% of Brooklyn's points.
    import openpyxl, build_subareas as bs
    drows = list(openpyxl.load_workbook(bx.fetch(bs.DELIN), read_only=True).active.iter_rows(values_only=True))
    hi = [i for i, r in enumerate(drows) if r and r[0] == "CBSA Code"][0]
    cbsa = {d["FIPS State Code"] + d["FIPS County Code"]: d["CBSA Code"] for d in (dict(zip(drows[hi], r)) for r in drows[hi + 1:]
                                                                                  if r and r[0] and str(r[0]).isdigit())}
    gu, gp = collections.Counter(), collections.Counter()
    for c, x in X.items():
        gu[cbsa.get(c, c)] += x["upt"]; gp[cbsa.get(c, c)] += x["pmt"]
    Su, Sp = sum(math.sqrt(v) for v in gu.values()), sum(math.sqrt(v) for v in gp.values())
    for c, x in X.items():
        g = cbsa.get(c, c)
        NX[c]["p_port"] = pp.get(c, 0.0); NX[c]["port_teu"] = x["port_teu"] + land_teu.get("c:" + c, 0.0)
        NX[c]["p_transit"] = 1000 * W["transit"] * 0.5 * ((math.sqrt(gu[g]) * x["upt"] / gu[g] / Su if gu[g] else 0.0)
                                                          + (math.sqrt(gp[g]) * x["pmt"] / gp[g] / Sp if gp[g] else 0.0))
    print(f"  ports: {len(xdet['ports'])} port areas in {len(gt)} complexes; transit: {sum(1 for v in gu.values() if v > 0)} systems by CBSA")
    Tkt, Tval, Tbb = tot(NX, "frt_ktons"), tot(NX, "frt_val"), xc["totals"]["bbhh"]
    for n in NX.values():
        n["p_frt"] = 1000 * W["frt"] * 0.5 * (n["frt_ktons"] / Tkt + n["frt_val"] / Tval)
        n["p_bb"] = 1000 * W["bb"] * n["bbhh"] / Tbb
        n["alloc"] = n["p_frt"] + n["p_transit"]
        n["pts"] = sum(n[f] for f in F if f.startswith("p_"))
    T = {f: v for f, v in xc["totals"].items() if f != "mw"} | {"frt_ktons": Tkt, "frt_val": Tval}
    cf = {"pillar": "infrastructure", "version": "3.2", "unit": xc["unit"], "fields": F, "weights": W, "totals": T,
          "field_labels": {f: xc["field_labels"].get(f, f) for f in F} | {"p_bb": "Broadband points", "p_port": "Port points (sqrt per port complex; seaports and land ports of entry)", "port_teu": "Container TEUs 2023 (top seaports) and land-port trucks x 2 (BTS, Nov 2025-Oct 2026)", "p_transit": "Transit points (sqrt per metro or micropolitan system)", "frt_ktons": "Freight originating + terminating 2024, thousand tons (FAF5.7.1, shared by wholesale and transport jobs)"},
          "rows": to_rows(NX, F)}
    ou = ld_units("infrastructure")
    q = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_pieces_detail.csv"))):
        if r["emplvl"] not in ("", None):
            q[r["piece_id"]][r["naics_sector"]] = float(r["emplvl"])
    sp.fill_qcew(q, a.pillars)
    raw = collections.defaultdict(dict)
    for p in pcounty:
        raw["fkey"][p] = q[p].get("42", 0.0) + q[p].get("48-49", 0.0)
        for j, s in enumerate(sub_of_piece.get(p, [])):
            k42 = (sk.get("jobs_private_42") or sk["u_jobs"]).get(p); k48 = (sk.get("jobs_48-49") or sk["u_jobs"]).get(p)
            raw["fkey"][s] = q[p].get("42", 0.0) * (k42[j] if k42 else 0) + q[p].get("48-49", 0.0) * (k48[j] if k48 else 0)
    SRC = {f: ("old", f) for f in F if f not in ("pts", "alloc", "p_bb", "p_frt", "frt_ktons", "frt_val", "fill")}
    SRC |= {"p_frt": "fkey", "frt_ktons": "fkey", "frt_val": "fkey", "p_bb": ("old", "bbhh"), "fill": ("old", "p_log")}
    # ports below counties: seaports by the old unit shares (rescaled to the county's new seaport points), land ports where they are
    OUF = {f: i for i, f in enumerate(ou["fields"])}
    for area, row in list(ou["rows"].items()) + list(ou["subareas"].items()):
        c = ucounty.get(area) or ucounty.get(sa_piece.get(area, ""))
        if not c or c not in X:
            continue
        old_c = X[c]["p_port"] * W["port"] / ow["port"]
        sea_c = NX[c]["p_port"] - sum(v for a, v in pland.items() if (ucounty.get(a) or ucounty.get(sa_piece.get(a, ""))) == c and a in ou["rows"])
        raw["port"][area] = row[OUF["p_port"]] * W["port"] / ow["port"] * (sea_c / old_c if old_c > 0 else 0.0) + pland.get(area, 0.0)
        raw["pteu"][area] = row[OUF["port_teu"]] + land_teu.get(area, 0.0)
    SRC |= {"p_port": "port", "port_teu": "pteu"}

    def post(o, FI):
        o[FI["alloc"]] = o[FI["p_frt"]] + o[FI["p_transit"]]; o[FI["pts"]] = sum(o[FI[f]] for f in F if f.startswith("p_"))
    print("Infrastructure"); ur, sr = closing(cf["rows"], F, ou, raw, SRC, post, "infrastructure")
    write("infrastructure", cf, ur, sr, ou, "Infrastructure: generating capacity removed; broadband 7.5; freight key NAICS 42 and 48-49 (regroup 2026-11-29); sqrt per port complex and per transit system, land ports of entry (2026-12-01)")

    # ---------------- Industrial & Energy ----------------
    import bea_sector   # BEA 2025 refresh (2026-12-02): manufacturing and mining GDP for BEA's latest year
    q_ = os.path.join(a.pillars, "industrial", "counties_v1.json")
    dc = bea_sector.industrial_v1(q_ if os.path.exists(q_) else os.path.join(a.pillars, "industrial", "counties.json"), bx.fetch(bea_sector.CAGDP2)); Y = rows_dict(dc); hc = v1("health"); H = rows_dict(hc); ow = dc["weights"]
    W = {"mjobs": 0.225, "mgdp": 0.225, "ag": 0.125, "ext": 0.125, "gen": 0.125, "ref": 0.075, "clean": 0.10}
    plant = {}
    for r in xlsx_rows(zmember(bx.fetch(EIA860), r"2___Plant_Y2025\.xlsx$"), "Plant", "Plant Code"):
        if r.get("Plant Code") is not None:
            plant[int(r["Plant Code"])] = (r.get("Latitude"), r.get("Longitude"))
    bo = collections.Counter()
    for sheet, ok in (("Operable", OPERABLE), ("Proposed", BUILDING)):
        for r in xlsx_rows(zmember(bx.fetch(EIA860), r"3_1_Generator_Y2025\.xlsx$"), sheet, "Plant Code"):
            es = str(r.get("Energy Source 1") or "").strip(); stt = str(r.get("Status") or "").strip()
            if es not in CLEAN or stt not in ok or r.get("Plant Code") is None:
                continue
            if sheet == "Operable" and not (num(r.get("Operating Year")) >= 2021):
                continue
            bo[int(r["Plant Code"])] += num(r.get("Nameplate Capacity (MW)"))
    raw = collections.defaultdict(lambda: collections.defaultdict(float)); bo_c, bos_c = collections.Counter(), collections.Counter(); nbo = 0
    for pid_, mw in bo.items():
        ll = plant.get(pid_)
        if mw <= 0 or not ll or ll[0] in (None, "") or ll[1] in (None, ""):
            continue
        hit = at(*ll)
        if not hit:
            continue
        c, u, s = hit; bo_c[c] += mw; bos_c[c] += math.sqrt(mw); nbo += 1
        for x in (u, s):
            if x:
                raw["bo"][x] += mw; raw["bos"][x] += math.sqrt(mw)
    Tbos = sum(bos_c.values())
    F = ["pts", "p_mjobs", "p_mgdp", "p_ag", "p_ext", "p_gen", "p_ref", "p_clean", "mjobs", "mgdp", "ag_rec", "minjobs", "xgdp",
         "gen_mwh", "ref_bcd", "bo_mw", "clean_mw", "wind_mw", "solar_mw", "batt_mw", "build_mw", "pop", "jobs", "alloc", "fill"]
    # (2026-12-01, pillar review) net generation counts in proportion to megawatt-hours, not sqrt per plant, which left the
    # largest nuclear stations near zero (Vogtle: 0.85% of US generation, 0.24 points); and refining comes out of
    # manufacturing GDP, since refinery capacity is its own component: each county's petroleum and coal products value added
    # is its state's petroleum and coal products value added (BEA SAGDP2, line 31, BEA's county year: 2025 since 2026-12-02) spread over the state's refinery
    # counties by distillation capacity, at most 90% of the county's manufacturing GDP. (Review 2026-12-01: the national
    # share spread by capacity took 90% of manufacturing GDP in 30 of 82 refinery counties, petrochemicals with it.)
    Tgen = sum(max(0.0, x["gen_mwh"]) for x in Y.values())
    # The county's other manufacturing keeps at least its jobs x the state's value added per job outside refining (QCEW 324
    # jobs: disclosed county cells, the state's undisclosed remainder shared by capacity), so petrochemicals stay.
    st324, stm = {}, {}
    with zipfile.ZipFile(bx.fetch(SAGDP)) as z, z.open(next(n for n in z.namelist() if n.startswith("SAGDP2__ALL_AREAS"))) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin-1")):
            lc, v = (r.get("LineCode") or "").strip(), (r.get(dc["bea_year"]) or "").strip()
            if lc in ("12", "31") and v not in ("", "(D)", "(NA)"):
                (st324 if lc == "31" else stm)[r["GeoFIPS"].strip().strip('"')[:2]] = float(v)
    cap_st, mj_st = collections.Counter(), collections.Counter()
    for c, x in Y.items():
        cap_st[c[:2]] += max(0.0, x["ref_bcd"]); mj_st[c[:2]] += max(0.0, x["mjobs"])
    q324 = [r for r in csv.DictReader(io.TextIOWrapper(open(bx.fetch(QCEW_IND.format(n="324"), "qcew_2025_ind_324.csv"), "rb"), encoding="utf-8")) if r["own_code"] == "5"]
    rj_st = {r["area_fips"][:2]: float(r["annual_avg_emplvl"]) for r in q324 if r["area_fips"].endswith("000") and r["area_fips"][:2].isdigit() and r["disclosure_code"] != "N"}
    rj = {r["area_fips"]: float(r["annual_avg_emplvl"]) for r in q324 if r["area_fips"] in Y and r["disclosure_code"] != "N"}
    for s2 in cap_st:
        hid = [c for c, x in Y.items() if c[:2] == s2 and c not in rj and x["ref_bcd"] > 0]; hc_ = sum(Y[c]["ref_bcd"] for c in hid)
        left = max(0.0, rj_st.get(s2, 0.0) - sum(v for c, v in rj.items() if c[:2] == s2))
        for c in hid:
            rj[c] = left * Y[c]["ref_bcd"] / hc_ if hc_ else 0.0
    npj = {s2: max(0.0, stm.get(s2, 0.0) - st324.get(s2, 0.0)) / max(1.0, mj_st[s2] - rj_st.get(s2, 0.0)) for s2 in cap_st}   # $M per job
    ref_gdp = {}
    for c, x in Y.items():
        s2 = c[:2]
        if not cap_st[s2] or x["ref_bcd"] <= 0:
            ref_gdp[c] = 0.0; continue
        floor = max(0.0, x["mjobs"] - rj.get(c, 0.0)) * npj[s2]
        ref_gdp[c] = max(0.0, min(st324.get(s2, 0.0) * x["ref_bcd"] / cap_st[s2], x["mgdp"] - floor, 0.9 * x["mgdp"]))
    n_cap = sum(1 for c, x in Y.items() if x["ref_bcd"] > 0 and ref_gdp[c] >= 0.9 * x["mgdp"] - 1e-9)
    for c in ("48245", "48355", "48167", "22019", "30111", "48201", "22033"):
        print(f"    {c}: manufacturing GDP ${Y[c]['mgdp'] / 1e3:.2f}B, refining ${ref_gdp[c] / 1e3:.2f}B, refining jobs {rj.get(c, 0):,.0f} of {Y[c]['mjobs']:,.0f}")
    print(f"  refining out of manufacturing GDP: ${sum(ref_gdp.values()) / 1e3:.1f}B of ${sum(v for k, v in st324.items() if cap_st[k]) / 1e3:.1f}B "
          f"(the refinery states' BEA 324); counties at the 90% cap: {n_cap} of {sum(1 for x in Y.values() if x['ref_bcd'] > 0)}")
    NY = {}
    for c, x in Y.items():
        n = {f: x[f] for f in ("ag_rec", "minjobs", "xgdp", "gen_mwh", "ref_bcd", "clean_mw", "wind_mw", "solar_mw", "batt_mw", "build_mw", "pop", "jobs")}
        h = H.get(c, {}); ls = h.get("pharma", 0.0) + h.get("devices", 0.0)
        n["mjobs"] = max(0.0, x["mjobs"] - ls); n["mgdp"] = x["mgdp"] * (n["mjobs"] / x["mjobs"]) if x["mjobs"] > 0 else x["mgdp"]
        n["mgdp"] = max(0.0, n["mgdp"] - ref_gdp[c])
        for f in ("ag", "ext", "ref"):
            n["p_" + f] = x["p_" + f]
        n["p_gen"] = 1000 * W["gen"] * max(0.0, x["gen_mwh"]) / Tgen; n["bo_mw"] = bo_c.get(c, 0.0)
        n["p_clean"] = 1000 * W["clean"] * bos_c.get(c, 0.0) / Tbos; n["alloc"] = 0.0; NY[c] = n
    Tm, Tg = tot(NY, "mjobs"), tot(NY, "mgdp")
    for c, n in NY.items():
        x = Y[c]; n["p_mjobs"] = 1000 * W["mjobs"] * n["mjobs"] / Tm; n["p_mgdp"] = 1000 * W["mgdp"] * n["mgdp"] / Tg
        n["fill"] = x["fill"] * (n["p_mjobs"] / x["p_mjobs"]) if x["p_mjobs"] > 0 else 0.0
        n["pts"] = sum(n[f] for f in F if f.startswith("p_"))
    T = {f: v for f, v in dc["totals"].items()} | {"mjobs": Tm, "mgdp": Tg, "bo_mw": sum(bo_c.values())}
    cf = {"pillar": "industrial", "version": "3.1", "unit": dc["unit"], "fields": F, "weights": W, "totals": T,
          "field_labels": {f: dc["field_labels"].get(f, f) for f in F} | {"mjobs": "Manufacturing jobs 2025, less pharmaceuticals and medical devices (QCEW)",
                                                                          "mgdp": f"Manufacturing GDP {dc['bea_year']}, less pharmaceuticals and medical devices (by jobs) and refining (by distillation capacity) (BEA)",
                                                                          "p_gen": "Net generation points (in proportion to MWh)",
                                                                          "bo_mw": "Clean-energy build-out: MW in service since 2021 or under construction (EIA-860 2025)",
                                                                          "p_clean": "Clean-energy build-out points"}, "rows": to_rows(NY, F)}
    ou = ld_units("industrial"); hu = ld_units("health"); OF = {f: i for i, f in enumerate(ou["fields"])}; HF = {f: i for i, f in enumerate(hu["fields"])}
    for area, row in list(ou["rows"].items()) + list(ou["subareas"].items()):
        hr = hu["rows"].get(area) or hu["subareas"].get(area)
        ls = (hr[HF["pharma"]] + hr[HF["devices"]]) if hr else 0.0
        mj = max(0.0, row[OF["mjobs"]] - ls); raw["mj"][area] = mj
        raw["mg"][area] = row[OF["mgdp"]] * (mj / row[OF["mjobs"]]) if row[OF["mjobs"]] > 0 else row[OF["mgdp"]]
        c_ = ucounty.get(area) or ucounty.get(sa_piece.get(area, ""))   # refining out where the refineries are
        if c_ in Y and Y[c_]["ref_bcd"] > 0 and ref_gdp.get(c_):
            raw["mg"][area] = max(0.0, raw["mg"][area] - ref_gdp[c_] * max(0.0, row[OF["ref_bcd"]]) / Y[c_]["ref_bcd"])
    SRC = {"p_gen": ("old", "gen_mwh")} | {f: ("old", f) for f in ("p_ag", "p_ext", "p_ref", "ag_rec", "minjobs", "xgdp", "gen_mwh", "ref_bcd", "clean_mw",
                                    "wind_mw", "solar_mw", "batt_mw", "build_mw", "pop", "jobs")}
    SRC |= {"p_mjobs": "mj", "mjobs": "mj", "fill": "mj", "p_mgdp": "mg", "mgdp": "mg", "p_clean": "bos", "bo_mw": "bo"}
    post = lambda o, FI: o.__setitem__(FI["pts"], sum(o[FI[f]] for f in F if f.startswith("p_")))
    print(f"Industrial & Energy (build-out plants placed {nbo:,}, {sum(bo_c.values()) / 1e3:,.0f} GW)")
    ur, sr = closing(cf["rows"], F, ou, raw, SRC, post, "industrial")
    # (2026-12-05, docs/specs/pillar-expansion.md stage 1) Industrial & Energy is written as two pillars: Manufacturing
    # (ID industrial) and Energy & Resources (ID energy), each component's points rescaled to its new weight (split_industrial.py)
    import split_industrial
    _uf = {"fields": F, "unit": "atlas unit: whole counties as published; pieces of the split counties and their subareas by each field's source (see regroup notes)",
           "rows": ur, "subareas": sr}
    for pid_, (c_, u_) in split_industrial.split(cf, _uf).items():
        json.dump(c_, open(os.path.join(OUT, f"{pid_}_counties.json"), "w"), separators=(",", ":"))
        json.dump(u_, open(os.path.join(OUT, f"{pid_}_units.json"), "w"), separators=(",", ":"))

    # ---------------- Government & Defense ----------------
    pc = v1("public"); G = rows_dict(pc); ow = pc["weights"]
    W = {k: v / 0.9 for k, v in {"fed": 0.25, "mil": 0.2, "state": 0.15, "con": 0.2, "lab": 0.1}.items()}
    lab = rows_dict(v1("labor"))
    # proxies for state cells QCEW withholds (2026-12-01, pillar review: enrollment and all hospital beds left most of the
    # University of Michigan, Iowa, Texas A&M and Penn State in "state government"): employees of public institutions
    # (IPEDS fall 2023 staff, 4-year for 6113, 2-year for 6112) and beds of state-run hospitals (CMS POS)
    hdz = zipfile.ZipFile(bx.fetch("https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip"))
    ipc = {}
    with hdz.open([n for n in hdz.namelist() if n.lower().endswith(".csv")][0]) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace")):
            if r["CONTROL"] == "1":
                ipc[r["UNITID"]] = (r["COUNTYCD"].zfill(5), "6113" if r["ICLEVEL"] == "1" else "6112")
    eap = zipfile.ZipFile(bx.fetch("https://nces.ed.gov/ipeds/datacenter/data/EAP2023.zip"))
    ip_emp = {"6112": collections.Counter(), "6113": collections.Counter()}
    with eap.open([n for n in eap.namelist() if n.lower().endswith(".csv") and "_rv" not in n.lower()][0]) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace")):
            if r["EAPCAT"] == "10000" and r["UNITID"] in ipc:
                c_, lv_ = ipc[r["UNITID"]]; ip_emp[lv_][c_] += float(r["EAPTOT"] or 0)
    st_beds = collections.Counter()
    with open(bx.fetch(POS), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            if r.get("PRVDR_CTGRY_CD") == "01" and r.get("GNRL_CNTL_TYPE_CD") == "06":
                st_beds[(r.get("FIPS_STATE_CD") or "").zfill(2) + (r.get("FIPS_CNTY_CD") or "").zfill(3)] += float(r.get("BED_CNT") or 0)
    hc62 = {r["area_fips"][:2]: float(r["annual_avg_emplvl"]) for r in csv.DictReader(io.TextIOWrapper(open(bx.fetch(QCEW_IND.format(n="62"), "qcew_2025_ind_62.csv"), "rb"), encoding="utf-8"))
            if r["own_code"] == "2" and r["area_fips"].endswith("000") and r["area_fips"][:2].isdigit() and r["disclosure_code"] != "N"}
    sub = collections.Counter(); qs = {}
    # (review 2026-12-01) state-run schools (6111: Hawaii's single statewide district, 32,674 of the nation's 64,918 jobs) are
    # left out of state government like colleges; where QCEW withholds a state's whole 6113 total (Hawaii, Delaware, DC,
    # Illinois, Wyoming), the state's public four-year institutions' employees on IPEDS stand in for it
    for naics, proxy in (("6111", "pop"), ("6112", "he"), ("6113", "he"), ("622", "beds")):
        rows = list(csv.DictReader(io.TextIOWrapper(open(bx.fetch(QCEW_IND.format(n=naics), f"qcew_2025_ind_{naics}.csv"), "rb"), encoding="utf-8")))
        st = {r["area_fips"][:2]: float(r["annual_avg_emplvl"]) for r in rows if r["own_code"] == "2" and r["area_fips"].endswith("000") and r["area_fips"][:2].isdigit()}
        if naics == "622":   # state hospital totals withheld statewide (Michigan): state-owned health care (NAICS 62) instead
            for s2, v in hc62.items():
                if not st.get(s2):
                    st[s2] = v
        if naics == "6113":   # (two-year colleges are local government in many states, so 6112 is not filled this way)
            ipst = collections.Counter()
            for fa, v in ip_emp[naics].items():
                ipst[fa[:2]] += v
            for s2, v in ipst.items():
                if not st.get(s2):
                    st[s2] = v
        disc, supp = collections.Counter(), collections.defaultdict(list)
        for r in rows:
            fa = r["area_fips"]
            if r["own_code"] != "2" or not fa.isdigit() or fa.endswith("000") or fa not in G:
                continue
            if r["disclosure_code"] == "N":
                supp[fa[:2]].append(fa)
            else:
                disc[fa] += float(r["annual_avg_emplvl"])
        got = collections.Counter()
        for fa, v in disc.items():
            got[fa[:2]] += v; sub[fa] += v
        nf = 0
        for s2, fas in supp.items():
            rem = max(0.0, st.get(s2, 0.0) - got[s2])
            px = [(ip_emp[naics].get(fa, 0.0) if proxy == "he" else G[fa]["pop"] if proxy == "pop" else st_beds.get(fa, 0.0)) for fa in fas]
            if not sum(px):   # no public institution or state hospital on record: the old proxies
                px = [(lab.get(fa, {}).get("hejobs", 0.0) if proxy == "he" else H.get(fa, {}).get("beds", 0.0)) for fa in fas]
            tp = sum(px)
            for fa, w in zip(fas, px):
                sub[fa] += rem * (w / tp if tp else 1.0 / len(fas)); nf += 1
        qs[naics] = (sum(disc.values()), nf)
    # federal hospitals (VA, military: QCEW 622, own code 1, every county cell disclosed) are counted in Health Care's care
    # jobs; (review 2026-12-01) they come out of federal civilian jobs here, as state hospitals come out of state government
    fed_h = collections.Counter()
    for r in csv.DictReader(io.TextIOWrapper(open(bx.fetch(QCEW_IND.format(n="622"), "qcew_2025_ind_622.csv"), "rb"), encoding="utf-8")):
        fa = r["area_fips"]
        if r["own_code"] == "1" and fa.isdigit() and not fa.endswith("000") and fa in G and r["disclosure_code"] != "N":
            fed_h[fa] += float(r["annual_avg_emplvl"])
    opr_c, opr_by = collections.Counter(), {}
    for name, (ueis, _) in OPERATORS.items():
        r = operator_contracts(name, ueis); opr_by[name] = r
        for c, v in r.items():   # net by county (Fermilab's old operator deobligated as the new one took over)
            if c in G:
                opr_c[c] += v / 1e6   # $ million, as the county file's contracts
    F = ["pts", "p_fed", "p_mil", "p_state", "p_con", "p_lab", "fedjobs", "fed_hosp", "postal", "mil", "statejobs", "state_ex", "localjobs",
         "contracts", "opr_con", "labrd", "pop", "jobs", "alloc", "fill"]
    NG = {}
    for c, x in G.items():
        n = {f: x[f] for f in ("fedjobs", "postal", "mil", "localjobs", "labrd", "pop", "jobs")}
        n["state_ex"] = min(x["statejobs"], sub.get(c, 0.0)); n["statejobs"] = x["statejobs"] - n["state_ex"]
        n["fed_hosp"] = min(x["fedjobs"], fed_h.get(c, 0.0)); n["fedjobs"] = x["fedjobs"] - n["fed_hosp"]
        n["opr_con"] = min(max(0.0, x["contracts"]), max(0.0, opr_c.get(c, 0.0))); n["contracts"] = max(0.0, x["contracts"]) - n["opr_con"]
        for f in ("mil", "lab"):
            n["p_" + f] = x["p_" + f] * W[f] / ow[f]
        n["alloc"] = 0.0; NG[c] = n
    Ts, Tc, Tf = tot(NG, "statejobs"), tot(NG, "contracts"), tot(NG, "fedjobs")
    for c, n in NG.items():
        x = G[c]; n["p_state"] = 1000 * W["state"] * n["statejobs"] / Ts; n["p_con"] = 1000 * W["con"] * n["contracts"] / Tc
        n["p_fed"] = 1000 * W["fed"] * n["fedjobs"] / Tf
        n["fill"] = x["fill"] * (n["p_state"] / x["p_state"]) if x["p_state"] > 0 else 0.0
        n["pts"] = sum(n[f] for f in F if f.startswith("p_"))
    T = {f: v for f, v in pc["totals"].items() if f != "grants"} | {"statejobs": Ts, "contracts": Tc, "state_ex": tot(NG, "state_ex"), "opr_con": tot(NG, "opr_con"), "fedjobs": Tf, "fed_hosp": tot(NG, "fed_hosp")}
    cf = {"pillar": "public", "version": "3.1", "unit": pc["unit"], "fields": F, "weights": W, "totals": T,
          "field_labels": {f: pc["field_labels"].get(f, f) for f in F} | {"pts": "Government & Defense points",
                                                                          "statejobs": "State government jobs 2025, less schools, colleges and hospitals (QCEW)",
                                                                          "state_ex": "State schools, colleges, universities and hospitals jobs 2025 (QCEW 6111, 6112, 6113, 622; left out)",
                                                                          "fedjobs": "Federal civilian jobs 2025, excluding the Postal Service and federal hospitals (QCEW)",
                                                                          "fed_hosp": "Federal hospital jobs 2025 (VA and military, QCEW 622; left out: counted in Health Care)",
                                                                          "contracts": "Federal contract obligations FY2025 by place of performance, less FFRDC operators, $ million (USAspending)",
                                                                          "opr_con": "FFRDC operator contracts FY2025, $ million (left out: the labs count as R&D)"}, "rows": to_rows(NG, F)}
    ou = ld_units("public"); lu = ld_units("labor"); OF = {f: i for i, f in enumerate(ou["fields"])}
    LUF, HUF = lu["fields"].index("hejobs"), hu["fields"].index("hospjobs")
    labs = list(csv.DictReader(open(os.path.join(HERE, "public_labs.csv"))))
    site = collections.defaultdict(list)    # (operator, county) -> [(unit, subarea)]
    for name, (_, ls) in OPERATORS.items():
        for l in labs:
            if l["lab"] in ls:
                hit = at(l["lat"], l["lon"])
                if hit and hit[0] == l["county_fips"]:
                    site[(name, hit[0])].append((hit[1], hit[2]))
    site_cty = {c for (_, c) in site}
    oraw = collections.defaultdict(float)
    for name, r in opr_by.items():
        for c, v in r.items():
            if c in split and site.get((name, c)):
                for u, s in site[(name, c)]:
                    oraw[u] += v / 1e6 / len(site[(name, c)])
                    if s:
                        oraw[s] += v / 1e6 / len(site[(name, c)])
    for area, row in list(ou["rows"].items()) + list(ou["subareas"].items()):
        c = ucounty.get(area) or ucounty.get(sa_piece.get(area, ""))
        if not c or c not in G:
            continue
        lr = lu["rows"].get(area) or lu["subareas"].get(area); hr = hu["rows"].get(area) or hu["subareas"].get(area)
        he_c, hj_c = lab[c]["hejobs"] if c in lab else 0.0, H.get(c, {}).get("hospjobs", 0.0)
        s611 = sub.get(c, 0.0)
        ex = 0.0
        if s611:   # the county's excluded state jobs, placed by college jobs and hospital jobs (half each when both)
            a1 = (lr[LUF] / he_c) if lr and he_c else 0.0; a2 = (hr[HUF] / hj_c) if hr and hj_c else 0.0
            ex = s611 * (0.5 * a1 + 0.5 * a2 if he_c and hj_c else a1 or a2)
        raw["st"][area] = max(0.0, row[OF["statejobs"]] - ex); raw["sx"][area] = ex
        raw["fh"][area] = hr[HUF] if hr else 0.0   # federal hospital jobs, placed by hospital jobs
        raw["con"][area] = max(0.0, row[OF["contracts"]] - max(0.0, oraw.get(area, 0.0)))
        # operator money in a county with no lab site in its pieces (Stanford's SLAC contracts coded to Santa Clara): by contracts
        raw["opr"][area] = max(0.0, oraw.get(area, 0.0)) if c in site_cty else max(0.0, row[OF["contracts"]])
    SRC = {f: ("old", f) for f in ("p_fed", "p_mil", "p_lab", "fedjobs", "postal", "mil", "localjobs", "labrd", "pop", "jobs")}
    SRC |= {"fed_hosp": "fh", "p_state": "st", "statejobs": "st", "fill": "st", "state_ex": "sx", "p_con": "con", "contracts": "con", "opr_con": "opr"}
    post = lambda o, FI: o.__setitem__(FI["pts"], sum(o[FI[f]] for f in F if f.startswith("p_")))
    print(f"Government & Defense (state 6112/6113/622 disclosed jobs {', '.join(f'{k} {v[0]:,.0f} (+{v[1]} filled)' for k, v in qs.items())}; "
          f"operator contracts ${tot(NG, 'opr_con') / 1e3:.1f}B left out)")
    ur, sr = closing(cf["rows"], F, ou, raw, SRC, post, "public")
    write("public", cf, ur, sr, ou, "Government & Defense: state less 6112/6113/622; contracts less FFRDC operators; grants out (regroup 2026-11-29)")

    # ---------------- Health Care ----------------
    W = {"reg": 0.30, "stay": 0.30, "phys": 0.15, "ls": 0.25}; ow = hc["weights"]
    # (2026-12-01, pillar review) the benchmark rate of health care jobs per resident is a smooth curve in population, not
    # four size classes (the median jumped from 19.3 to 32.3 per 1,000 at 50,000 residents): log(rate) on log(population)
    # across counties of 5,000+ with health jobs, shifted so the curve runs through the median county
    xy = [(math.log(x["pop"]), math.log(x["carejobs"] / x["pop"])) for x in H.values() if x["pop"] >= 5000 and x["carejobs"] > 0]
    mx_, my_ = statistics.mean(a for a, _ in xy), statistics.mean(b for _, b in xy)
    hb = sum((a - mx_) * (b - my_) for a, b in xy) / sum((a - mx_) ** 2 for a, _ in xy); ha = my_ - hb * mx_
    ha += statistics.median(b - (ha + hb * a) for a, b in xy)
    RATE_FLAT = 5e5   # (review 2026-12-01) the curve is held flat above 500,000 residents: extrapolated, it asked more of the largest
                      # counties than any of them has (Harris, Dallas, Cook, Los Angeles and Maricopa all got no regional jobs)
    rate_of = lambda p: math.exp(ha + hb * math.log(min(max(p, 1.0), RATE_FLAT)))
    med = {k: rate_of(p) for k, p in ((0, 2.5e4), (1, 1.5e5), (2, 5e5), (3, 2e6))}   # for the printout: the curve at typical sizes
    ccn_zip, ccn_major = {}, set()
    with open(bx.fetch(POS), encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            ccn_zip[r["PRVDR_NUM"]] = (r.get("ZIP_CD") or "")[:5]
            if (r.get("MDCL_SCHL_AFLTN_CD") or "").strip() == "1":   # major medical school affiliation
                ccn_major.add(r["PRVDR_NUM"])
    zc = {z: collections.Counter() for z in zw}
    zpt = {}
    for z, ts in zw.items():
        la = lo = tw = 0.0
        for t, w in ts:
            zc[z][t_cty[t]] += w
            if t in tpt:
                pw = w * max(tpop.get(t, 0.0), 1.0); la += tpt[t][0] * pw; lo += tpt[t][1] * pw; tw += pw
        if tw:
            zpt[z] = (la / tw, lo / tw)
    def km(a, b):
        p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1]); dp = p2 - p1
        return 12742 * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))
    NR_KM = 50.0   # (2026-12-01) a stay counts as regional when the patient lives 50 km or more from the hospital: "outside the
                   # county" counted 54% of its volume from the hospital's own metro (98% for Manhattan)
    NR_FAR = 500.0  # (review 2026-12-01) beyond 500 km a stay counts only at a hospital with a major medical school affiliation
                    # (CMS POS): far stays at other hospitals are mostly seasonal residents and visitors (out-of-state homes made
                    # 75% of Lee FL's and 79% of Clark NV's 50 km+ stays), referral patients go to the academic centres
    nr_c, all_c = collections.Counter(), collections.Counter(); nr_cell, all_cell = collections.defaultdict(float), collections.defaultdict(float); miss = 0.0
    far_drop = 0.0
    with open(bx.fetch(HSAF), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            n = HSAF_SUPPRESSED if r["TOTAL_CASES"] == "*" else num(r["TOTAL_CASES"])
            hz = ccn_zip.get(r["MEDICARE_PROV_NUM"]); hts = zw.get(hz or "")
            if not hts:
                miss += n; continue
            pzip = (r["ZIP_CD_OF_RESIDENCE"] or "")[:5]; pz = zc.get(pzip, {})
            dk = km(zpt[pzip], zpt[hz]) if pzip in zpt and hz in zpt else None
            far = None if dk is None else (1.0 if NR_KM <= dk and (dk < NR_FAR or r["MEDICARE_PROV_NUM"] in ccn_major) else 0.0)
            if dk is not None and dk >= NR_FAR and not far:
                far_drop += n
            for t, w in hts:   # the hospital's ZIP, by its tracts
                c = t_cty[t]; nr = n * w * (far if far is not None else (1.0 - pz.get(c, 0.0))); all_c[c] += n * w; nr_c[c] += nr
                u = t_unit.get(t)
                if u in pcounty:
                    nr_cell[u] += nr; all_cell[u] += n * w
                    s = t_sa.get(t)
                    if s:
                        nr_cell[s] += nr; all_cell[s] += n * w
    F = ["pts", "p_reg", "p_stay", "p_phys", "p_ls", "carejobs", "regjobs", "stays", "stays_nr", "hospjobs", "beds", "tbeds", "majteach",
         "lsjobs", "pharma", "devices", "biotech", "phys", "pop", "jobs", "alloc", "fill"]
    NH = {}
    for c, x in H.items():
        n = {f: x[f] for f in ("carejobs", "hospjobs", "beds", "tbeds", "majteach", "lsjobs", "pharma", "devices", "biotech", "phys", "pop", "jobs")}
        n["regjobs"] = max(0.0, x["carejobs"] - rate_of(x["pop"]) * x["pop"]) if x["pop"] > 0 else 0.0
        n["stays"] = all_c.get(c, 0.0); n["stays_nr"] = nr_c.get(c, 0.0)
        n["p_phys"] = x["p_phys"] * W["phys"] / ow["phys"]; n["p_ls"] = x["p_ls"] * W["ls"] / ow["ls"]
        n["fill"] = min(x["fill"], x["p_ls"]) * W["ls"] / ow["ls"]; n["alloc"] = 0.0; NH[c] = n
    Tr, Tn = tot(NH, "regjobs"), tot(NH, "stays_nr")
    for n in NH.values():
        n["p_reg"] = 1000 * W["reg"] * n["regjobs"] / Tr; n["p_stay"] = 1000 * W["stay"] * n["stays_nr"] / Tn
        n["pts"] = n["p_reg"] + n["p_stay"] + n["p_phys"] + n["p_ls"]
    T = {f: v for f, v in hc["totals"].items() if f != "nih"} | {"regjobs": Tr, "stays_nr": Tn, "stays": tot(NH, "stays")}
    cf = {"pillar": "health", "version": "3.1", "unit": hc["unit"], "fields": F, "weights": W, "totals": T, "size_class_median": {str(k): v for k, v in med.items()},
          "field_labels": {f: hc["field_labels"].get(f, f) for f in F} | {"pts": "Health Care points", "p_reg": "Regional health jobs points",
                                                                          "p_stay": "Non-resident Medicare stays points",
                                                                          "regjobs": "Health care jobs above the rate expected for the county's population (a curve through the median county)",
                                                                          "stays": "Medicare inpatient cases at the area's hospitals (CMS HSAF 2025)",
                                                                          "stays_nr": "Medicare inpatient cases by patients living 50 km or more from the hospital; beyond 500 km at major teaching hospitals only (CMS HSAF 2025)"},
          "rows": to_rows(NH, F)}
    ou = hu; OF = {f: i for i, f in enumerate(ou["fields"])}
    for area, row in list(ou["rows"].items()) + list(ou["subareas"].items()):
        c = ucounty.get(area) or ucounty.get(sa_piece.get(area, ""))
        if not c or c not in H or H[c]["pop"] <= 0:
            continue
        raw["rg"][area] = max(0.0, row[OF["carejobs"]] - rate_of(H[c]["pop"]) * row[OF["pop"]])
        raw["nr"][area] = nr_cell.get(area, 0.0); raw["hst"][area] = all_cell.get(area, 0.0)
    SRC = {f: ("old", f) for f in ("p_phys", "p_ls", "carejobs", "hospjobs", "beds", "tbeds", "majteach", "lsjobs", "pharma", "devices",
                                    "biotech", "phys", "pop", "jobs")}
    SRC |= {"p_reg": "rg", "regjobs": "rg", "p_stay": "nr", "stays_nr": "nr", "stays": "hst", "fill": ("old", "p_ls")}
    post = lambda o, FI: o.__setitem__(FI["pts"], o[FI["p_reg"]] + o[FI["p_stay"]] + o[FI["p_phys"]] + o[FI["p_ls"]])
    print(f"Health Care (benchmark per 1,000 residents at 25k, 150k, 500k, 2M: {', '.join(f'{1000 * med[k]:.1f}' for k in sorted(med))}; Medicare cases "
          f"{sum(all_c.values()) / 1e6:.2f}M placed, {Tn / 1e6:.2f}M regional (50 km or more; beyond 500 km at major teaching hospitals only: {far_drop / 1e3:.0f}k left out), {miss / 1e3:.0f}k unplaced)")
    ur, sr = closing(cf["rows"], F, ou, raw, SRC, post, "health")
    write("health", cf, ur, sr, ou, "Health Care: regional health jobs 30, non-resident Medicare stays 30, physicians 15, life sciences 25 (regroup 2026-11-29)")


if __name__ == "__main__":
    main()
