"""Public Finance (docs/specs/pillar-expansion.md, stage 6; 2026-12-05).

A context view (ID fiscal; described, not scored): what local governments raise, from whom, what they spend it on and
what they owe. Source: the 2022 Census of Governments, finance (individual unit file: every county, municipality,
township, special district and school district government, fiscal years ending July 2021 - June 2022). State
governments are left out: their finances cannot be placed. Item codes -> fields: cog_items.py. Summing an area's
governments counts money passed between local governments once (revenue from other local governments and payments to
them are left out), as in Census's local totals.

Where each government's money goes (amounts in $ thousands, as in the source):
  to counties    county governments, townships and special districts: the county Census places them in (special
                 districts of "New York City", county 061, by the five boroughs' residents); municipalities: by their
                 residents in each county (ACS 2020-24 B01003, place by county part); school districts matched to their
                 Census boundaries (by name within the state, among the districts with blocks in that county) by
                 their 2020 residents in each county where blocks are read for all its counties, else the county
                 Census places them in
  to pieces and  in counties split into pieces or subareas: municipalities, towns and townships, and matched school
  subareas       districts by their 2020 block residents in each tract (block assignment files); county governments,
                 special districts and unmatched school districts by tract residents (2025 estimates)
Population 2022 (for amounts per resident): county estimates (vintage 2025); pieces and subareas take their county's
2022 figure times their share of its 2025 residents.
Writes fiscal_counties.json, fiscal_units.json and fiscal_detail.json (largest governments per county) next to this
script (published as data/pillars/fiscal/).
usage: python3 build_fiscal.py --cache DIR
"""
import argparse, collections, csv, hashlib, io, json, os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402
import cog_items as ci  # noqa: E402

VERSION = "1.0"
COG = "https://www2.census.gov/programs-surveys/gov-finances/tables/2022/2022_Individual_Unit_File.zip"
EST = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv"
GAZ_SD = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_{t}_national.zip"
NYC = ["36005", "36047", "36061", "36081", "36085"]
TYPES = {"1": "county", "2": "municipality", "3": "township", "4": "special district", "5": "school district"}
MONEY = ["rev_gen", "rev_own", "tax", "tax_prop", "tax_gsales", "tax_ssales", "tax_inc", "tax_other", "charges", "misc", "aid_fed",
         "aid_state", "rev_util", "rev_liquor", "exp_dir", "exp_gen", "cap", "cap_gen"] + list(ci.FUNC) + \
        ["x_interest", "x_utility", "x_liquor", "x_to_state", "debt_lt", "debt_lt_beg", "debt_issued", "debt_retired", "debt_st"]
F = MONEY + ["pop22", "n_county", "n_muni", "n_town", "n_special", "n_school"]
NK = {"1": "n_county", "2": "n_muni", "3": "n_town", "4": "n_special", "5": "n_school"}
FL = {"x_k12": "elementary and secondary education", "x_higher": "higher education", "x_oth_edu": "other education", "x_library": "libraries",
      "x_welfare": "public welfare", "x_hospital": "hospitals", "x_health": "health", "x_highway": "highways", "x_air": "airports",
      "x_parking": "parking", "x_port": "sea and inland ports", "x_transit_sub": "transit subsidies", "x_police": "police",
      "x_fire": "fire protection", "x_correction": "corrections", "x_inspect": "protective inspection and regulation",
      "x_natres": "natural resources", "x_parks": "parks and recreation", "x_housing": "housing and community development",
      "x_sewer": "sewerage", "x_solid": "solid waste", "x_finadmin": "financial administration", "x_judicial": "judicial and legal",
      "x_buildings": "general public buildings", "x_oth_admin": "other administration", "x_other": "other and unallocable"}
LAB = {"rev_gen": "General revenue (own sources + federal and state aid), $ thousands", "rev_own": "General revenue from own sources",
       "tax": "Taxes", "tax_prop": "Property taxes", "tax_gsales": "General sales taxes", "tax_ssales": "Selective sales taxes (fuel, utilities, tobacco, hotels...)",
       "tax_inc": "Income taxes (individual and corporate)", "tax_other": "Other taxes (licences, documentary, death and gift, other)",
       "charges": "Current charges (hospitals, sewerage, airports, school lunches...)", "misc": "Miscellaneous general revenue (interest, special assessments, fines, rents...)",
       "aid_fed": "Aid from the federal government", "aid_state": "Aid from the state government", "rev_util": "Utility revenue (water, electric, gas, transit)",
       "rev_liquor": "Liquor store revenue", "exp_dir": "Direct expenditure (general, utility, liquor)", "exp_gen": "Direct general expenditure",
       "cap": "Construction (all)", "cap_gen": "Construction (general)", "x_interest": "Interest on general debt", "x_utility": "Utility expenditure",
       "x_liquor": "Liquor store expenditure", "x_to_state": "Payments to the state government", "debt_lt": "Long-term debt outstanding, end of fiscal year",
       "debt_lt_beg": "Long-term debt outstanding, start of fiscal year", "debt_issued": "Long-term debt issued", "debt_retired": "Long-term debt retired",
       "debt_st": "Short-term debt outstanding, end of fiscal year", "pop22": "Residents 2022 (county estimates; pieces and subareas by their 2025 share)",
       "n_county": "County governments based here", "n_muni": "Municipal governments based here", "n_town": "Town and township governments based here",
       "n_special": "Special district governments based here", "n_school": "Independent school district governments based here"} | \
      {k: "Direct general expenditure: " + v for k, v in FL.items()}
GENERIC = set("SCHOOL SCHOOLS DISTRICT DISTRICTS PUBLIC UNIFIED INDEPENDENT CONSOLIDATED COMMUNITY CITY COUNTY UNION ELEMENTARY HIGH JOINT "
              "REGIONAL CENTRAL NO NUMBER THE OF SYSTEM BOARD EDUCATION AREA TOWNSHIP BOROUGH VILLAGE TOWN AND UNIT GRADE GRADED SPECIAL "
              "MUNICIPAL CONSOLIDATION INDEPENDENCE COUNTYWIDE PARISH FREE".split())
NOT_K12 = {"COLLEGE", "COLLEGES", "INTERMEDIATE", "VOCATIONAL", "TECHNICAL", "BOCES", "CAREER", "EDUCATIONAL", "SERVICES"}
EXP = {"SCH": "SCHOOL", "SCHS": "SCHOOLS", "DIST": "DISTRICT", "DST": "DISTRICT", "IND": "INDEPENDENT", "CO": "COUNTY", "CNTY": "COUNTY",
       "UNIF": "UNIFIED", "UN": "UNION", "ELEM": "ELEMENTARY", "CONS": "CONSOLIDATED", "PUB": "PUBLIC", "TWP": "TOWNSHIP", "JT": "JOINT",
       "REG": "REGIONAL", "COMM": "COMMUNITY", "CMNTY": "COMMUNITY", "VLY": "VALLEY", "MT": "MOUNT", "FT": "FORT", "ST": "SAINT",
       "SPGS": "SPRINGS", "HTS": "HEIGHTS", "INDEP": "INDEPENDENT", "DT": "DISTRICT", "BR": "BRANCH", "UF": "UNION", "SD": "DISTRICT", "CTR": "CENTER", "CEN": "CENTRAL", "CTRL": "CENTRAL", "TWSP": "TOWNSHIP", "SPRGS": "SPRINGS"}


def rnd(x):
    return None if x is None else round(x, 2 if abs(x) >= 1 else 6)


def core(name):
    """Name -> (alphabetic core tokens, numbers) for matching school districts."""
    t = re.sub(r"[^A-Z0-9 ]", " ", name.upper().replace("&", " AND ").replace("-", " ")).split()
    t = [EXP.get(w, w) for w in t]
    if "ISD" in t:
        t = [w for w in t if w != "ISD"] + ["INDEPENDENT", "SCHOOL", "DISTRICT"]
    words = frozenset(w for w in t if not w.isdigit() and w not in GENERIC and len(w) > 1)
    nums = frozenset(w.lstrip("0") for w in t if w.isdigit())
    return words, nums


def blocks_of(c20):
    k = hashlib.md5(("tigerweb blocks2020 county " + c20).encode()).hexdigest()
    p = os.path.join(bx.CACHE, k + ".json")
    if os.path.exists(p):
        return json.load(open(p))["blocks"]
    from build_community_areas import county_blocks   # fetched from TIGERweb only when not cached
    return county_blocks(c20)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache

    # governments and their finances
    z = zipfile.ZipFile(bx.fetch(COG)); nm = {os.path.basename(n): n for n in z.namelist()}
    pid = {}
    for l in io.TextIOWrapper(z.open(nm["Fin_PID_2022.txt"]), encoding="latin-1"):
        if len(l) > 12 and l[2] in TYPES:
            pid[l[:12]] = {"name": l[12:76].strip(), "cname": l[76:111].strip(), "place": l[111:116].strip(), "level": l[138:140].strip()}
    dat_name = next(n for n in nm if n.endswith("modp.txt") or n.startswith("2022FinEstDAT"))
    G = collections.defaultdict(lambda: collections.defaultdict(float)); unc = collections.Counter()
    for l in io.TextIOWrapper(z.open(nm[dat_name]), encoding="latin-1"):
        i = l[:12]
        if i not in pid:
            continue
        v = float(l[15:27])
        for f, s in ci.classify(l[12:15]):
            if f == "unclassified":
                unc[l[12:15]] += v
            G[i][f] += s * v
    print(f"governments: {len(pid):,} local ({', '.join(f'{TYPES[t]} {sum(1 for k in pid if k[2] == t):,}' for t in TYPES)}); "
          f"with finances {len(G):,}; unclassified codes {dict(unc)}", flush=True)

    # geography
    xw = list(csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))))
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in xw if r["county_fips"][:2] != "72"}
    t_cty = {r["tract_geoid"]: r["county_fips"] for r in xw if r["tract_geoid"] in t_unit}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    t_pop = {r["tract_geoid"]: float(r["pop2025_est"] or 0) for r in csv.DictReader(open(os.path.join(R, "pieces", "tract_pop2025.csv")))}
    units = [u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"]
    counties = sorted({u["county_fips"] for u in units})
    piece_cty = {u["county_fips"] for u in units if u["unit_type"] == "piece"}
    split = piece_cty | {t_cty[t] for t in t_sa if t in t_cty}
    c_tracts = collections.defaultdict(list)
    for t, c in t_cty.items():
        c_tracts[c].append(t)
    pop22 = {}
    for r in csv.DictReader(open(bx.fetch(EST), encoding="latin-1")):
        if r["SUMLEV"] == "050":
            pop22[r["STATE"] + r["COUNTY"]] = float(r["POPESTIMATE2022"])
    c25 = collections.Counter()
    for t, c in t_cty.items():
        c25[c] += t_pop.get(t, 0.0)

    # municipalities by county part (ACS 2020-24 B01003, summary level 155)
    part = collections.defaultdict(dict)
    with open(bx.fetch(bk.ACS.format(t="b01003"), "acsdt5y2024-b01003.dat"), encoding="latin-1") as fh:
        for line in fh:
            if line.startswith("1550000US"):
                g, v = line.split("|")[:2]; g = g[9:]
                part[g[:7]][g[:2] + g[7:10]] = float(v or 0)

    # school districts: Census boundaries (names, and the 2020 counties their blocks are in)
    sd_name, sd_kind = {}, {}
    for t in ("unsd", "elsd", "scsd"):
        with zipfile.ZipFile(bx.fetch(GAZ_SD.format(t=t))) as zz, zz.open(zz.namelist()[0]) as fh:
            r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="\t"); next(r)
            for row in r:
                g = row[1].strip(); sd_name[t + g] = row[2].strip(); sd_kind[t + g] = t
    split20 = {t[:5] for c in split for t in c_tracts[c]}     # 2020 counties whose blocks are read
    states = sorted({c[:2] for c in counties})
    sd_cty20 = collections.defaultdict(collections.Counter)  # sd -> {2020 county: blocks}
    bkey = {}                                                 # block (in split counties) -> {"pl": place, "mcd": cousub, "sd": [sds]}
    for ss in states:
        up = bk.ST[ss].upper()
        with zipfile.ZipFile(bx.fetch(bk.BAF.format(ss=ss, ST=up))) as zz:
            names = zz.namelist()
            for t, fn in (("unsd", "SDUNI"), ("elsd", "SDELM"), ("scsd", "SDSEC")):
                f = f"BlockAssign_ST{ss}_{up}_{fn}.txt"
                if f not in names:
                    continue
                with zz.open(f) as fh:
                    r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
                    for bl, d in r:
                        if d:
                            sd = t + ss + d; sd_cty20[sd][bl[:5]] += 1
                            if bl[:5] in split20:
                                bkey.setdefault(bl, {}).setdefault("sd", []).append(sd)
            if not any(c[:2] == ss for c in split20):
                continue
            with zz.open(f"BlockAssign_ST{ss}_{up}_INCPLACE_CDP.txt") as fh:
                r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
                for bl, pl in r:
                    if pl and bl[:5] in split20:
                        bkey.setdefault(bl, {})["pl"] = ss + pl
            f = f"BlockAssign_ST{ss}_{up}_MCD.txt"
            if f in names:
                with zz.open(f) as fh:
                    r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1"), delimiter="|"); next(r)
                    for bl, co, cs in r:
                        if cs and bl[:5] in split20:
                            bkey.setdefault(bl, {})["mcd"] = ss + cs
    # block residents in split counties -> per geography, residents by tract
    geo_t = collections.defaultdict(collections.Counter)     # ("pl"|"mcd"|"sd", code) -> {tract: 2020 residents}
    sd_pop20 = collections.defaultdict(collections.Counter)  # sd -> {atlas county: residents} (split counties only)
    for c20 in sorted(split20):
        for g, p, *_ in blocks_of(c20):
            t = g[:11]
            if t not in t_cty or not p:
                continue
            d = bkey.get(g, {})
            if "pl" in d:
                geo_t[("pl", d["pl"])][t] += p
            if "mcd" in d:
                geo_t[("mcd", d["mcd"])][t] += p
            for sd in d.get("sd", []):
                geo_t[("sd", sd)][t] += p; sd_pop20[sd][t_cty[t]] += p
    print(f"blocks read in {len(split20)} 2020 counties ({len(split)} split atlas counties); geographies with residents: "
          f"{sum(1 for k in geo_t if k[0] == 'pl'):,} places, {sum(1 for k in geo_t if k[0] == 'mcd'):,} towns and townships, "
          f"{sum(1 for k in geo_t if k[0] == 'sd'):,} school districts", flush=True)

    # school district matching: name within the state, among Census districts with blocks in the government's county
    c20_to_c = collections.defaultdict(collections.Counter)
    for t, c in t_cty.items():
        c20_to_c[t[:5]][c] += 1
    sd_cty = {sd: {c for c20 in cc for c in c20_to_c[c20]} for sd, cc in sd_cty20.items()}
    by_cty = collections.defaultdict(list)
    for sd, cs in sd_cty.items():
        for c in cs:
            by_cty[c].append(sd)
    LEVEL = {"01": "elsd", "02": "scsd", "03": "unsd"}
    sd_match, used = {}, collections.Counter()
    for i, p in pid.items():
        if i[2] != "5" or NOT_K12 & set(re.sub(r"[^A-Z ]", " ", p["name"].upper()).split()):
            continue
        c = i[:2] + i[3:6]; w, n = core(p["name"])
        best = []
        for sd in by_cty.get(c, []):
            w2, n2 = core(sd_name[sd])
            if not w and not w2:
                s = 1.0 if n and n == n2 else 0.0
            else:
                s = len(w & w2) / len(w | w2) if (w | w2) else 0.0
                if n and n2 and n & n2:
                    s += 0.25
                elif n and n2:
                    s -= 0.25
            if LEVEL.get(p["level"]) == sd_kind[sd]:
                s += 0.05
            best.append((s, sd))
        best.sort(reverse=True)
        if best and best[0][0] >= 0.6:
            top = [sd for s_, sd in best if s_ >= best[0][0] - 0.06]
            if len({core(sd_name[sd])[0] for sd in top}) == 1:   # one name (a government over several boundaries, e.g. elementary and high)
                sd_match[i] = top
        if i not in sd_match and w:   # one name inside the other (Miami-Dade / Dade, Savannah-Chatham / Chatham)
            inside = [sd for _, sd in best if core(sd_name[sd])[0] and (core(sd_name[sd])[0] <= w or w <= core(sd_name[sd])[0])]
            if inside and len({core(sd_name[sd])[0] for sd in inside}) == 1:
                sd_match[i] = inside
        for sd in sd_match.get(i, []):
            used[sd] += 1
    rv = lambda i: G[i].get("rev_gen", 0.0) + G[i].get("rev_util", 0.0)
    tot5 = sum(rv(i) for i in pid if i[2] == "5"); m5 = sum(rv(i) for i in sd_match)
    print(f"school districts matched to Census boundaries: {len(sd_match):,} of {sum(1 for i in pid if i[2] == '5'):,} "
          f"({m5 / tot5:.1%} of their revenue); boundaries matched twice: {sum(1 for v in used.values() if v > 1)}", flush=True)

    # county shares, then tract weights inside split counties
    def county_shares(i):
        t, c = i[2], i[:2] + i[3:6]; p = pid[i]
        if t == "2" and p["place"]:
            pc = {k: v for k, v in part.get(i[:2] + p["place"], {}).items() if k in c25 and v > 0}
            if pc:
                s = sum(pc.values()); return {k: v / s for k, v in pc.items()}
        if t in "345" and c == "36061" and p["cname"].upper() == "NEW YORK CITY":
            s = sum(pop22[k] for k in NYC); return {k: pop22[k] / s for k in NYC}
        if t == "5" and i in sd_match:
            cs = set().union(*(sd_cty[sd] for sd in sd_match[i])); pp = collections.Counter()
            for sd in sd_match[i]:
                pp.update(sd_pop20[sd])
            if len(cs) > 1 and cs <= split and sum(pp.values()) > 0:
                s = sum(pp.values()); return {k: v / s for k, v in pp.items() if v > 0}
        return {c: 1.0}

    def tract_weights(i, c):
        t, p = i[2], pid[i]; keys = []
        if t == "2" and p["place"]:
            keys = [("pl", i[:2] + p["place"]), ("mcd", i[:2] + p["place"])]
        elif t == "3" and p["place"]:
            keys = [("mcd", i[:2] + p["place"]), ("pl", i[:2] + p["place"])]
        elif t == "5" and i in sd_match:
            keys = [tuple(("sd", sd) for sd in sd_match[i])]
        for k in keys:
            w = collections.Counter()
            for kk in (k if isinstance(k[0], tuple) else (k,)):
                w.update({tr: v for tr, v in geo_t.get(kk, {}).items() if t_cty[tr] == c})
            if sum(w.values()) > 0:
                s = sum(w.values()); return {tr: v / s for tr, v in w.items()}, True
        w = {tr: t_pop.get(tr, 0.0) for tr in c_tracts[c]}; s = sum(w.values()) or 1.0
        return {tr: v / s for tr, v in w.items()}, False

    C = collections.defaultdict(lambda: collections.defaultdict(float))
    TR = collections.defaultdict(lambda: collections.defaultdict(float))
    detail = collections.defaultdict(list); placed = collections.Counter(); home = {}
    for i in pid:
        g = G.get(i, {}); cs = county_shares(i)
        top_c = max(cs, key=cs.get); C[top_c][NK[i[2]]] += 1
        for c, s in cs.items():
            for f in MONEY:
                if g.get(f):
                    C[c][f] += g[f] * s
            if g.get("rev_gen") or g.get("exp_dir"):
                detail[c].append([pid[i]["name"], i[2], round(g.get("rev_gen", 0.0) * s), round(g.get("exp_dir", 0.0) * s),
                                  round(g.get("debt_lt", 0.0) * s), round(s, 4)])
            if c in split:
                w, geo = tract_weights(i, c); placed["by boundary" if geo else "by residents"] += g.get("rev_gen", 0.0) * s
                for tr, x in w.items():
                    for f in MONEY:
                        if g.get(f):
                            TR[tr][f] += g[f] * s * x
                if c == top_c:
                    home[i] = max(w, key=w.get)
    for tr, c in t_cty.items():
        if c in split and c25[c] > 0:
            TR[tr]["pop22"] = pop22.get(c, 0.0) * t_pop.get(tr, 0.0) / c25[c]
    for i, tr in home.items():
        TR[tr][NK[i[2]]] += 1
    for c in counties:
        C[c]["pop22"] = pop22.get(c, 0.0)
    print(f"revenue placed in split counties: {placed['by boundary'] / 1e6:.1f}B by government boundaries, "
          f"{placed['by residents'] / 1e6:.1f}B by residents", flush=True)

    U = collections.defaultdict(lambda: collections.defaultdict(float)); SA = collections.defaultdict(lambda: collections.defaultdict(float))
    for tr, d in TR.items():
        for f, v in d.items():
            U[t_unit[tr]][f] += v
            if t_sa.get(tr):
                SA[t_sa[tr]][f] += v
    row = lambda d: [rnd(d.get(f, 0.0)) for f in F]
    tot = {f: round(sum(C[c].get(f, 0.0) for c in counties), 1) for f in F}
    note = ("Census of Governments 2022, finance: local governments (counties, municipalities, townships, special districts, school "
            "districts), fiscal years ending by June 2022; amounts in $ thousands. Money passed between local governments is counted once.")
    cf = {"pillar": "fiscal", "version": VERSION, "unit": "county (2023 boundaries)", "fields": F, "field_labels": LAB, "additive": F,
          "totals": tot, "notes": note, "rows": {c: row(C[c]) for c in counties}}
    urows = {u["unit_id"]: (row(U[u["unit_id"]]) if u["county_fips"] in piece_cty else cf["rows"][u["county_fips"]]) for u in units}
    uf = {"pillar": "fiscal", "version": VERSION + " (atlas units)", "unit": "atlas unit: whole counties as their county row; pieces and subareas from their governments' residents",
          "fields": F, "field_labels": LAB, "additive": F, "totals": tot, "notes": note, "rows": urows, "subareas": {s: row(d) for s, d in SA.items()}}
    det = {"version": VERSION, "fields": ["name", "type", "rev_gen", "exp_dir", "debt_lt", "share"], "types": TYPES,
           "note": "Largest local governments by general revenue in each county ($ thousands; a government in several counties by its share).",
           "counties": {c: sorted(v, key=lambda r: -max(r[2], r[3]))[:10] for c, v in detail.items() if c in cf["rows"]}}
    for nm_, d in (("counties", cf), ("units", uf), ("detail", det)):
        json.dump(d, open(os.path.join(HERE, f"fiscal_{nm_}.json"), "w"), separators=(",", ":"))

    # checks: pieces and subareas add to their counties; national totals
    FI = {f: i for i, f in enumerate(F)}; worst = 0.0
    for c in piece_cty:
        ps = [u["unit_id"] for u in units if u["county_fips"] == c]
        for f in ("rev_gen", "tax_prop", "x_k12", "debt_lt", "pop22", "n_muni"):
            cv = cf["rows"][c][FI[f]]
            if cv:
                worst = max(worst, abs(sum(urows[p][FI[f]] for p in ps) - cv) / cv)
    sa_cty = collections.defaultdict(list)
    for tr, s in t_sa.items():
        if tr in t_cty and s not in sa_cty[t_cty[tr]]:
            sa_cty[t_cty[tr]].append(s)
    wsa = 0.0
    for c, ss in sa_cty.items():
        if c in piece_cty:
            continue
        cv = cf["rows"][c][FI["rev_gen"]]
        if cv:
            wsa = max(wsa, abs(sum(uf["subareas"][s][FI["rev_gen"]] for s in ss if s in uf["subareas"]) - cv) / cv)
    T = tot; P = T["pop22"]
    print(f"Public Finance: {len(counties):,} counties, {len(urows):,} units, {len(uf['subareas']):,} subareas; general revenue "
          f"${T['rev_gen'] / 1e6:,.1f}B (${T['rev_gen'] * 1e3 / P:,.0f} per resident), taxes ${T['tax'] / 1e6:,.1f}B (property "
          f"{T['tax_prop'] / T['tax']:.1%}), state and federal aid {(T['aid_state'] + T['aid_fed']) / T['rev_gen']:.1%} of general revenue; "
          f"direct general expenditure ${T['exp_gen'] / 1e6:,.1f}B (schools {T['x_k12'] / T['exp_gen']:.1%}); long-term debt "
          f"${T['debt_lt'] / 1e6:,.1f}B (${T['debt_lt'] * 1e3 / P:,.0f} per resident); largest piece gap {worst:.1e}, subarea gap {wsa:.1e}")


if __name__ == "__main__":
    main()
