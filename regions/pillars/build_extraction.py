"""Energy & Resources: extraction placed where it is produced (2026-12-07; layers.md, "Extraction at the wells").

BEA's county GDP books oil and gas extraction partly where the producing companies have offices: Harris County (Houston)
held 5.8% of US extraction GDP, as much as Midland, from mostly office jobs. The extraction component now keeps BEA's
2025 state totals by subsector (SAGDP2) and places each within its state:
  oil and gas extraction (211) and support activities for mining (213)
      by the county's oil and gas output value in 2025: oil and condensate x the US crude first purchase price
      ($63.41/bbl, EIA) + gas x Henry Hub ($3.52/MMBtu x 1.037 MMBtu/Mcf, EIA)
  mining except oil and gas (212: coal, metals, stone, sand and gravel)
      by the county's QCEW 2025 private NAICS 212 jobs; suppressed county cells share the state's undisclosed jobs in
      proportion to their establishments
A state with no county output (or no 212 jobs) keeps the old county shares of BEA extraction GDP for that part.
County output, by state (the state agencies' own county figures where their sites can be read by a script):
  Texas         RRC monthly production by county (crude, condensate, total gas), the six 2025 months published as PDFs
                (January to May, July; the page links only the latest month): their sum sets the county shares
  North Dakota  DMR monthly oil and gas by county (countymot.pdf, countymgt.pdf), 2025
  Colorado      ECMC Monthly Production by County, 2025 (oil produced; natural and coalbed gas produced)
  Pennsylvania  DEP well production report, 2025 (12 unconventional months and the conventional year), by county
  Wyoming       WOGCC production by county, 2025
  Utah          DOGM oil and gas production by county, 2025
  California    CalGEM Supervisor's annual report, Table 1 (2024, the latest; state-water offshore to its county)
  Alaska        EIA: North Slope crude to the North Slope Borough, the rest (Cook Inlet) to the Kenai Peninsula Borough
  other states  EPA GHGRP Subpart W, reporting year 2023 (the latest in Envirofacts): each operator-basin's oil and gas
                sold, shared among its sub-basins' counties by producing wells. New Mexico's county report is behind a
                human-verification page, Louisiana's moved to a host not reachable here, Oklahoma's production is kept by
                its Tax Commission; these, West Virginia, Ohio and the smaller producers use EPA's figures
Atlas units: whole counties keep their county row; pieces and subareas keep their county's previous split of extraction
(keyed mining jobs), scaled to the new county value.
Converts regroup/energy_{counties,units}.json in place (4.1 -> 4.2) and writes extraction_detail.json (county output and
sources). Run after build_regroup.py and dissolve_innovation.py.
usage: python3 build_extraction.py --cache DIR --geo DIR   (geo: the atlas's data/geo, for crosswalk.json)
"""
import argparse, collections, csv, http.cookiejar, io, json, os, re, subprocess, sys, tempfile, time, urllib.parse, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

VERSION = ("4.1", "4.2")
UA = "EconomicAtlas-build/1.0"
P_OIL, P_GAS = 63.41, 3.52 * 1.037          # EIA 2025: crude first purchase $/bbl; Henry Hub $/MMBtu x MMBtu/Mcf
TX_PDF = ["iglpohqn/2025-01", "rqglrnbx/2025-02", "ykdnyvh2/2025-03", "ouccna4d/2025-04", "iyudolmq/2025-05", "dr5d3lb5/2025-07"]
AK = {"02185": 414.0, "02122": 8.0}         # EIA 2025: North Slope 414 kb/d of Alaska's 422
SAGDP = "https://apps.bea.gov/regional/zip/SAGDP.zip"
QCEW212 = "https://data.bls.gov/cew/data/api/2025/a/industry/212.csv"
USPS = dict(AL="01", AK="02", AZ="04", AR="05", CA="06", CO="08", CT="09", DE="10", DC="11", FL="12", GA="13", HI="15", ID="16", IL="17",
            IN="18", IA="19", KS="20", KY="21", LA="22", ME="23", MD="24", MA="25", MI="26", MN="27", MS="28", MO="29", MT="30", NE="31",
            NV="32", NH="33", NJ="34", NM="35", NY="36", NC="37", ND="38", OH="39", OK="40", OR="41", PA="42", RI="44", SC="45", SD="46",
            TN="47", TX="48", UT="49", VT="50", VA="51", WA="53", WV="54", WI="55", WY="56")
STATE_SRC = {"48": "Texas RRC", "38": "North Dakota DMR", "08": "Colorado ECMC", "42": "Pennsylvania DEP", "56": "Wyoming WOGCC",
             "49": "Utah DOGM", "06": "CalGEM (2024)", "02": "EIA (North Slope / Cook Inlet)"}


# ---------------- fetching (cached parsed results) ----------------
def opener():
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def get(op, url, data=None, referer=None, tries=4):
    for t in range(tries):
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode(data, doseq=True).encode() if isinstance(data, dict) else data,
                                         headers={"User-Agent": "Mozilla/5.0 " + UA, **({"Referer": referer} if referer else {})})
            with op.open(req, timeout=900) as r:
                return r.read()
        except Exception:
            if t == tries - 1:
                raise
            time.sleep(2 ** t)


def pdftext(b):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(b); f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True, check=True).stdout


def num(s):
    s = s.replace(",", "").strip()
    return float(s) if s and s not in ("-",) else 0.0


def tx():
    out = collections.defaultdict(lambda: [0.0, 0.0])
    for p in TX_PDF:
        t = pdftext(get(opener(), f"https://www.rrc.texas.gov/media/{p}-monthly-production-county-oil.pdf"))
        for line in t.splitlines():
            m = re.match(r"^\s*([A-Z][A-Z .'-]+?)\s{2,}([\d,]+)\s+([\d,]+)\s+([\d,]+)\s*$", line)
            if m and "COUNTY" not in m.group(1) and "TOTAL" not in m.group(1):
                o = out[m.group(1).strip()]; o[0] += num(m.group(3)) + num(m.group(4)); o[1] += num(m.group(2))
    return {"months": len(TX_PDF), "rows": dict(out)}


def nd():
    res = {}
    for k, f in ((0, "countymot.pdf"), (1, "countymgt.pdf")):
        t = pdftext(get(opener(), f"https://www.dmr.nd.gov/oilgas/stats/{f}")); head = None
        for line in t.splitlines():
            if line.strip().startswith("Date "):
                head = re.sub(r"Golden Valley", "Golden_Valley", line.strip()[5:]).split()
                head = [h.replace("_", " ") for h in head]
                continue
            m = re.match(r"^\s*(\d{1,2})-2025\s+(.*)$", line)
            if m and head:
                vals = [num(v) for v in m.group(2).split()]
                if len(vals) == len(head):
                    for h, v in zip(head, vals):
                        res.setdefault(h.upper(), [0.0, 0.0])[k] += v
    return {"rows": res}


def co():
    op = opener()
    with op.open(urllib.request.Request("https://ecmc.state.co.us/production/ReportPortal", headers={"User-Agent": "Mozilla/5.0 " + UA}), timeout=300) as r:
        s = r.read().decode("utf-8", "ignore"); act = urllib.parse.urljoin(r.geturl(), "./reportPortal.aspx")   # the session id is in the path
    f = lambda n: re.search(r'name="%s" id="[^"]*" value="([^"]*)"' % re.escape(n), s).group(1)
    data = {"__VIEWSTATE": f("__VIEWSTATE"), "__VIEWSTATEGENERATOR": f("__VIEWSTATEGENERATOR"), "__EVENTVALIDATION": f("__EVENTVALIDATION"),
            "__EVENTTARGET": "", "__EVENTARGUMENT": "", "ctl00$mainContent$tbxYear": "2025", "ctl00$mainContent$btnSubmit": "Submit"}
    h = get(op, act, data).decode("utf-8", "ignore"); res = {}
    for k, g in ((0, "0"), (1, "2")):   # gv0 oil produced, gv2 natural and coalbed gas produced
        i = h.find(f'id="mainContent_gv{g}"'); tbl = h[i:h.find("</table>", i)]
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", tbl, re.S):
            cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
            if len(cells) == 14 and cells[0] and cells[0] != "County" and "TOTAL" not in cells[0].upper():
                res.setdefault(cells[0].upper(), [0.0, 0.0])[k] = num(cells[13])
    return {"rows": res}


def pa():
    op = opener(); s = get(op, "https://greenport.pa.gov/ReportExtracts/OG/OilGasWellProdReport").decode("utf-8", "ignore")
    tok = re.search(r'name="__RequestVerificationToken" type="hidden" value="([^"]+)"', s).group(1)
    ids = [v for v, t in re.findall(r'<option value="(\d+)">([^<]*)</option>', s) if re.search(r"\b2025\b", t)]
    assert len(ids) == 13, ids   # twelve unconventional months and the conventional year
    b = get(op, "https://greenport.pa.gov/ReportExtracts/OG/ExportOGProdReport",
            {"__RequestVerificationToken": tok, "RptPeriodsid": ids, "Operator": "", "perNum": ""},
            referer="https://greenport.pa.gov/ReportExtracts/OG/OilGasWellProdReport")
    res = {}
    for r in csv.DictReader(io.StringIO(b.decode("utf-8", "ignore"))):
        o = res.setdefault((r["COUNTY"] or "").upper(), [0.0, 0.0])
        o[0] += num(r["OIL_QUANTITY"] or "0") + num(r["CONDENSATE_QUANTITY"] or "0"); o[1] += num(r["GAS_QUANTITY"] or "0")
    return {"rows": res}


def wy():
    op = opener(); s = get(op, "https://pipeline.wyo.gov/ProdByCountyYear.cfm?oops=1").decode("latin-1")
    res = {}
    for v, n in re.findall(r'<OPTION VALUE="(\d+)">([^<]*)', s):
        if v in ("0", "49"):
            continue
        t = " ".join(re.sub(r"<[^>]+>", " | ", get(op, "https://pipeline.wyo.gov/CountyByMin.cfm?RequestTimeout=2000", {"BCODE": v, "cSales": "N", "nYR": "2025"},
                                                       referer="https://pipeline.wyo.gov/ProdByCountyYear.cfm?oops=1").decode("latin-1")).split())

        def row(lbl):
            m = re.search(re.escape(lbl) + r" \| \| \| &nbsp; \|((?: \| [\d,]+ \|){12})", t)
            return sum(num(x) for x in re.findall(r"[\d,]+", m.group(1))) if m else 0.0
        res[n.strip().upper()] = [row("Oil BBLS"), row("Gas MCF")]; time.sleep(0.5)
    return {"rows": res}


def ut():
    op = opener(); get(op, "https://oilgas.ogm.utah.gov/oilgasweb/data-center/dc-main.xhtml"); res = {}
    for k, pg in ((0, "oil"), (1, "gas")):
        t = " ".join(re.sub(r"<[^>]+>", " | ", get(op, f"https://oilgas.ogm.utah.gov/oilgasweb/statistics/{pg}-prod-by-cnty.xhtml").decode("utf-8", "ignore")).split())
        i0 = t.find("Counties"); yrs = re.findall(r"\b(20\d\d)\b", t[i0:t.find("Cumulative", i0)])
        assert "2025" in yrs, yrs
        j, n = yrs.index("2025"), len(yrs) + 1   # the years, then lifetime
        tok = [x.strip() for x in t[t.find("Cumulative", i0):].split("|") if x.strip()]
        for q in range(len(tok) - n):
            if re.fullmatch(r"[A-Z][A-Z ]+", tok[q]) and all(re.fullmatch(r"[\d,]+", x) for x in tok[q + 1:q + 1 + n]):
                res.setdefault(tok[q], [0.0, 0.0])[k] = num(tok[q + 1 + j])
    return {"rows": res}


def ca():
    t = pdftext(get(opener(), "https://www.conservation.ca.gov/calgem/Documents/CalGEM%20Supervisor%20Annual%20Report%202024.pdf"))
    i = t.find("Table 1: Oil and Gas Production by County", t.find("Table 1 shows")); res = {}
    for line in t[i:t.find("Table 2", i)].splitlines():
        m = re.match(r"^\s*([A-Z][A-Za-z .]+?)\s{2,}([\d,.]+|-)\s+([\d,.]+|-)\s*$", line)
        if m and m.group(1).strip() != "Total":
            c = re.sub(r"\s+Offshore$", "", m.group(1).strip()).upper(); o = res.setdefault(c, [0.0, 0.0])
            o[0] += num(m.group(2)); o[1] += num(m.group(3))
    return {"year": 2024, "rows": res}


def epa():
    rows, n = [], 0
    while True:
        b = get(opener(), f"https://data.epa.gov/efservice/ghg.ef_w_facility_overview/reporting_year/equals/2023/{n}:{n + 9999}/JSON")
        d = json.loads(b); rows += d
        if len(d) < 10000:
            break
        n += 10000
    fac, sub = {}, collections.defaultdict(list)
    for r in rows:
        if not (r.get("industry_segment") or "").startswith("Onshore petroleum and natural gas production"):
            continue
        if r.get("table_num") == "Table AA.1.i":
            fac[r["facility_id"]] = (r.get("oil_prod_cal_year_for_sales") or 0.0, r.get("gas_prod_cal_year_for_sales") or 0.0)
        elif r.get("table_num") == "Table AA.1.ii" and r.get("sub_basin_county"):
            m = re.match(r"^(.*), ([A-Z]{2}) \((\d+)\)$", r["sub_basin_county"].strip())
            if m and m.group(2) in USPS:
                sub[r["facility_id"]].append((USPS[m.group(2)] + m.group(3).zfill(3), r.get("well_producing_end_of_year") or 0))
    res = collections.defaultdict(lambda: [0.0, 0.0])
    for f, (o, g) in fac.items():
        ss = sub.get(f) or []; w = sum(x for _, x in ss)
        for c, x in ss:
            sh = x / w if w > 0 else 1.0 / len(ss)
            res[c][0] += o * sh; res[c][1] += g * sh
    return {"year": 2023, "facilities": len(fac), "rows": dict(res)}


# ---------------- assembling ----------------
def norm(s):
    return re.sub(r"[^A-Z]", "", s.upper().replace("SAINT", "ST"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--geo", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    cp, up = os.path.join(HERE, "regroup", "energy_counties.json"), os.path.join(HERE, "regroup", "energy_units.json")
    cf, uf = json.load(open(cp)), json.load(open(up))
    if cf["version"] == VERSION[1]:
        print(f"Energy & Resources already v{VERSION[1]}: left as it is"); return
    assert cf["version"] == VERSION[0], cf["version"]
    xw = json.load(open(os.path.join(a.geo, "crosswalk.json")))["counties"]
    byname = {(v[1], norm(v[0])): c for c, v in xw.items()}
    named = {"48": tx, "38": nd, "08": co, "42": pa, "56": wy, "49": ut, "06": ca}
    prod, unmatched = {}, []   # county -> [oil bbl, gas mcf]
    for st, fn in named.items():
        d = bx.cached(f"extraction county production {fn.__name__} 2025 v1", fn, f"county oil and gas production ({STATE_SRC[st]})")
        assert d["rows"], f"no county rows for {STATE_SRC[st]}"
        k = 12 / d["months"] if "months" in d else 1.0   # Texas: six months, scaled to a year for the output value
        for name, (o, g) in d["rows"].items():
            c = byname.get((st, norm(name)))
            if c is None:
                if o or g:
                    unmatched.append((st, name, o, g))
                continue
            p = prod.setdefault(c, [0.0, 0.0]); p[0] += o * k; p[1] += g * k
    tot_ak = sum(AK.values())
    for c, v in AK.items():
        prod[c] = [154.033e6 * v / tot_ak, 0.0]   # EIA 2025 Alaska crude, thousand bbl
    e = bx.cached("extraction county production epa subpart W 2023 v1", epa, "EPA GHGRP Subpart W sub-basins, RY2023")
    epa_rows = {c: v for c, v in e["rows"].items()}
    have = set(named) | {"02"}
    for c, (o, g) in epa_rows.items():
        if c[:2] not in have and c in xw:
            prod[c] = [o, g]
    if unmatched:
        print("  unmatched county names (left out):", [(s, n, round(o), round(g)) for s, n, o, g in unmatched][:20])
    val = {c: (o * P_OIL + g * P_GAS) / 1e6 for c, (o, g) in prod.items()}   # $ million

    # BEA state GDP by subsector, 2025
    Z = zipfile.ZipFile(bx.fetch(SAGDP)); nm = [x for x in Z.namelist() if "SAGDP2" in x and "ALL" in x.upper()][0]
    rows = list(csv.reader(io.TextIOWrapper(Z.open(nm), encoding="latin-1"))); h = rows[0]; iy = h.index("2025")
    sg = collections.defaultdict(dict)
    for r in rows[1:]:
        if len(r) > iy and r[4] in ("7", "8", "9") and r[0].strip().strip('"')[2:] == "000" and r[0].strip().strip('"')[:2] not in ("00", "91", "92", "93", "94", "95", "96", "97", "98"):
            try:
                sg[r[0].strip().strip('"')[:2]][r[4]] = float(r[iy])
            except ValueError:
                sg[r[0].strip().strip('"')[:2]][r[4]] = 0.0
    # QCEW 2025 county NAICS 212 jobs, suppressed cells from the state remainder by establishments
    q = [r for r in csv.DictReader(open(bx.fetch(QCEW212, "qcew-2025-a-212.csv"))) if r["own_code"] == "5"]
    stj = {r["area_fips"][:2]: float(r["annual_avg_emplvl"]) for r in q if r["agglvl_code"] == "55"}
    cq = [r for r in q if r["agglvl_code"] == "75" and not r["area_fips"].endswith("999")]
    j212 = {}
    for st in stj:
        rs = [r for r in cq if r["area_fips"][:2] == st]
        pub = sum(float(r["annual_avg_emplvl"]) for r in rs if r["disclosure_code"] != "N")
        sup = [r for r in rs if r["disclosure_code"] == "N"]; es = sum(float(r["annual_avg_estabs"]) for r in sup)
        rem = max(0.0, stj[st] - pub)
        for r in rs:
            j212[r["area_fips"]] = float(r["annual_avg_emplvl"]) if r["disclosure_code"] != "N" else (rem * float(r["annual_avg_estabs"]) / es if es else 0.0)

    F = cf["fields"]; I = {f: i for i, f in enumerate(F)}; W = cf["weights"]
    old = {c: r[I["xgdp"]] or 0.0 for c, r in cf["rows"].items()}
    new, src, fb = {}, {}, []
    for st, g in sg.items():
        cs = [c for c in cf["rows"] if c[:2] == st]
        if not cs:
            continue
        og = g.get("7", 0.0) + g.get("9", 0.0); mn = g.get("8", 0.0)
        v = {c: val.get(c, 0.0) for c in cs}; tv = sum(v.values())
        jj = {c: j212.get(c, 0.0) for c in cs}; tj = sum(jj.values()); to = sum(old[c] for c in cs)
        if og > 0 and tv <= 0:
            fb.append((st, "211+213", og))
        if mn > 0 and tj <= 0:
            fb.append((st, "212", mn))
        for c in cs:
            a1 = og * (v[c] / tv if tv > 0 else (old[c] / to if to > 0 else 0.0))
            a2 = mn * (jj[c] / tj if tj > 0 else (old[c] / to if to > 0 else 0.0))
            new[c] = a1 + a2
        for c in cs:
            src[c] = STATE_SRC.get(st, "EPA GHGRP Subpart W (2023)") if tv > 0 else "BEA county GDP shares (no county output)"
    T = sum(new.values())
    print(f"  extraction GDP: state totals ${T / 1e3:.1f}B (county file ${sum(old.values()) / 1e3:.1f}B); fallbacks {[(s, p, round(x)) for s, p, x in fb]}")

    NF = F[:F.index("xgdp") + 1] + ["og_val"] + F[F.index("xgdp") + 1:]
    # counties
    crows = {}
    for c, r in cf["rows"].items():
        d = dict(zip(F, r)); d["xgdp"] = new.get(c, 0.0); d["p_ext"] = 1000 * W["ext"] * d["xgdp"] / T; d["og_val"] = val.get(c, 0.0)
        d["pts"] = sum(d[f] for f in NF if f.startswith("p_"))
        crows[c] = [round(d[f], 6 if abs(d[f]) >= 1 else 10) if isinstance(d[f], float) else d[f] for f in NF]
    # units and subareas: the county's previous split (xgdp), scaled; population where the county had none
    UI = I
    grp = collections.defaultdict(list)
    for k in uf["rows"]:
        grp[k[:5]].append(k)

    def urow(k, r, parent_old, parent_new, parent_og, share_pop):
        d = dict(zip(F, r)); ox = d["xgdp"] or 0.0
        s = ox / parent_old if parent_old > 0 else share_pop
        d["xgdp"] = parent_new * s; d["og_val"] = parent_og * s; d["p_ext"] = 1000 * W["ext"] * d["xgdp"] / T
        d["pts"] = sum(d[f] for f in NF if f.startswith("p_"))
        return [round(d[f], 6 if abs(d[f]) >= 1 else 10) if isinstance(d[f], float) else d[f] for f in NF]
    nu, ns = {}, {}
    for c, ks in grp.items():
        if c not in crows and c not in new:
            for k in ks:
                nu[k] = urow(k, uf["rows"][k], 0, 0, 0, 0)
            continue
        if ks == [c]:
            nu[c] = crows[c]; continue
        po = sum(uf["rows"][k][UI["xgdp"]] or 0.0 for k in ks); pp = sum(uf["rows"][k][UI["pop"]] or 0.0 for k in ks)
        for k in ks:
            nu[k] = urow(k, uf["rows"][k], po, new.get(c, 0.0), val.get(c, 0.0), (uf["rows"][k][UI["pop"]] or 0.0) / pp if pp else 1 / len(ks))
    par = json.load(open(os.path.join(a.geo, "subareas.json")))["subareas"]   # parent (whole county or piece) -> subareas
    par = {p: [x for x in ss if x in uf.get("subareas", {})] for p, ss in par.items()}
    for p, ss in par.items():
        prow = dict(zip(NF, nu[p])) if p in nu else None
        if prow is None:
            continue
        po = sum(uf["subareas"][s][UI["xgdp"]] or 0.0 for s in ss); pp = sum(uf["subareas"][s][UI["pop"]] or 0.0 for s in ss)
        for s in ss:
            ns[s] = urow(s, uf["subareas"][s], po, prow["xgdp"], prow["og_val"], (uf["subareas"][s][UI["pop"]] or 0.0) / pp if pp else 1 / len(ss))
    lab = dict(cf["field_labels"]) | {
        "xgdp": "Mining, quarrying and oil and gas GDP 2025, $ million: BEA state totals placed in each state by county oil and gas output "
                "value (oil and gas extraction, support activities) and county NAICS 212 jobs (other mining)",
        "og_val": "Oil and gas output value 2025, $ million (county production x EIA 2025 prices; state agencies, else EPA GHGRP 2023)",
        "p_ext": "Extraction points (placed where oil, gas and minerals are produced)"}
    ncf = dict(cf); ncf.update(version=VERSION[1], fields=NF, field_labels=lab, rows=crows)
    ncf["totals"] = dict(cf["totals"]) | {"xgdp": T, "og_val": sum(val.get(c, 0.0) for c in crows)}
    nuf = dict(uf); nuf.update(version=VERSION[1] + " (atlas units)", fields=NF, field_labels=lab, totals=ncf["totals"], rows=nu, subareas=ns)
    note = "Extraction at the wells (2026-12-07): BEA state extraction GDP placed by county oil and gas output and NAICS 212 jobs (build_extraction.py)."
    nuf["notes"] = (uf["notes"] + " " + note) if isinstance(uf.get("notes"), str) else (uf.get("notes") or []) + [note]
    for d in (ncf, nuf):
        ip = NF.index("pts"); comp = [i for i, f in enumerate(NF) if f.startswith("p_")]
        for rr in (d["rows"], d.get("subareas") or {}):
            for k, r in rr.items():
                assert abs(sum(r[i] for i in comp) - r[ip]) < 1e-4, k
    det = {"note": __doc__.split("\n\n")[0], "prices": {"oil_usd_bbl": P_OIL, "gas_usd_mcf": round(P_GAS, 4)},
           "fields": ["oil_bbl", "gas_mcf", "og_val_musd", "xgdp_old", "xgdp_new", "source"],
           "counties": {c: [round(prod.get(c, [0, 0])[0]), round(prod.get(c, [0, 0])[1]), round(val.get(c, 0.0), 3), round(old.get(c, 0.0), 3),
                            round(new.get(c, 0.0), 3), src.get(c, "")] for c in crows if prod.get(c) or old.get(c) or new.get(c)},
           "state_gdp": {s: g for s, g in sg.items()}, "fallbacks": fb}
    json.dump(ncf, open(cp, "w"), separators=(",", ":")); json.dump(nuf, open(up, "w"), separators=(",", ":"))
    json.dump(det, open(os.path.join(HERE, "extraction_detail.json"), "w"), separators=(",", ":"))
    cs = sum(r[0] for r in crows.values()); us = sum(r[0] for r in nu.values())
    top = sorted(crows, key=lambda c: -new.get(c, 0))[:10]
    print(f"Energy & Resources v{VERSION[1]}: counties {cs:.3f}, units {us:.3f} pts; oil and gas output ${ncf['totals']['og_val'] / 1e3:.0f}B in "
          f"{sum(1 for v in val.values() if v > 0):,} counties; top extraction: " + ", ".join(f"{xw[c][0]} {new[c] / 1e3:.1f}B (was {old[c] / 1e3:.1f})" for c in top))


if __name__ == "__main__":
    main()
