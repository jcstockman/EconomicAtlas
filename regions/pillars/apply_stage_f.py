"""Stage F of the outcomes and pillar additions (docs/specs/outcomes-pillars-additions.md): SBA small-business lending,
added in place to Finance & Capital (1.2 -> 1.3) as context fields. Points and weights do not change.

Fields (additive), fiscal years 2024-2026 (October 2023 - September 2026) together, from the SBA 7(a) and 504 FOIA loan
files on data.sba.gov (as of 2026-09-30; U.S. Government Works):
  s7_n, s7_amt     7(a) loans approved: count and gross approval ($)
  s7_sm            7(a) loans of $150,000 or less (the SBA's small-loan line): count
  s5_n, s5_amt     504 loans approved: count and gross approval ($, the CDC debenture; the bank's first lien is not in it)
Only ZIP code, state, county, amount and fiscal year are read: borrower names, streets, lenders and the files' other
columns are not. Each loan goes to its borrower's ZIP code read as a 2020 ZCTA, shared to the ZCTA's tracts by the
residents in the overlap (ACS 2020-24 residents x shared land share, as for economic connectedness), then to atlas units and
subareas by their tracts; a ZIP that is not a ZCTA (PO boxes, business ZIPs) goes to the project county named in the file,
shared to its tracts by residents. Counties are the sums of their units. Puerto Rico and the territories are left out.
Leaves a file that already has the new version as it is.
usage: python3 apply_stage_f.py --cache DIR
"""
import argparse, collections, csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402
from build_extraction import USPS  # noqa: E402

VERSION = ("1.2", "1.3")
BASE = "https://data.sba.gov/sites/default/files/uploaded_resources/"
F7, F5 = "FOIA_7a_FY2020_Present_asof_260930.csv", "FOIA_504_FY2010_Present_asof_260930.csv"
ZCTA_REL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tract20_natl.txt"
YEARS = {2024, 2025, 2026}
NEW = ["s7_n", "s7_amt", "s7_sm", "s5_n", "s5_amt"]
LABELS = {"s7_n": "SBA 7(a) loans approved, FY2024-2026", "s7_amt": "SBA 7(a) gross approvals, FY2024-2026 ($)",
          "s7_sm": "SBA 7(a) loans of $150,000 or less, FY2024-2026", "s5_n": "SBA 504 loans approved, FY2024-2026",
          "s5_amt": "SBA 504 gross approvals (CDC debentures), FY2024-2026 ($)"}


def norm(s):
    return re.sub(r"[^A-Z]", "", str(s or "").upper().replace("SAINT", "ST").replace(" COUNTY", "").replace(" PARISH", "")
                  .replace(" BOROUGH", "").replace(" CITY AND BOROUGH", "").replace(" CENSUS AREA", "").replace(" MUNICIPALITY", ""))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    cp, up = os.path.join(HERE, "finance_counties.json"), os.path.join(HERE, "finance_units.json")
    cf, uf = json.load(open(cp)), json.load(open(up))
    if cf["version"] == VERSION[1]:
        print(f"Finance & Capital already v{VERSION[1]}: left as it is"); return
    assert cf["version"] == VERSION[0], cf["version"]
    PC = os.path.join(R, "pieces")
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv")))}
    piece = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))
             if r["unit_id"] in units and units[r["unit_id"]]["state_fips"] != "72"}   # every 2020 tract -> its atlas unit
    sub = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(PC, "crosswalk_tract_subarea.csv"))) if r["subarea_id"]}
    sys.path.insert(0, os.path.join(R, "keys")); import build_keys as bk   # noqa: E402
    pop = {t: (d.get("B01003_001") or 0.0) for t, d in bk.acs_table("B01003", set(piece)).items()}   # residents, ACS 2020-24
    # ZCTA -> [(tract, weight)]
    zt = collections.defaultdict(list)
    with open(bx.fetch(ZCTA_REL), encoding="utf-8-sig") as fh:
        rd = csv.reader(fh, delimiter="|"); h = next(rd); ix = {k.lstrip("﻿"): i for i, k in enumerate(h)}
        for row in rd:
            z, t = row[ix["GEOID_ZCTA5_20"]], row[ix["GEOID_TRACT_20"]]
            if z and t in piece and not t.startswith("72"):
                lt = float(row[ix["AREALAND_TRACT_20"]] or 0); lp = float(row[ix["AREALAND_PART"]] or 0)
                zt[z].append((t, pop.get(t, 0.0) * (lp / lt if lt > 0 else 0.0)))
    # county (state, name) -> [(tract, residents)]
    names = {}
    for u in units.values():
        names.setdefault((u["state_fips"], norm(u["county"])), u["county_fips"])
    ct = collections.defaultdict(list)
    for t, p in pop.items():
        if t in piece:
            ct[t[:5]].append((t, p))
    acc = collections.defaultdict(lambda: dict.fromkeys(NEW, 0.0)); notes = collections.Counter()

    def put(ws, vals):
        tot = sum(w for _, w in ws)
        if tot <= 0:
            ws = [(t, 1.0) for t, _ in ws]; tot = float(len(ws))
        for t, w in ws:
            s = w / tot
            for k, v in vals.items():
                acc[piece[t]][k] += v * s
                if t in sub:
                    acc["SA:" + sub[t]][k] += v * s

    def read(fname, prog):
        with open(bx.fetch(BASE + fname, fname), encoding="utf-8-sig", errors="replace", newline="") as fh:
            for r in csv.DictReader(fh):
                try:
                    fy = int(r["ApprovalFY"])
                except (TypeError, ValueError):
                    continue
                if fy not in YEARS:
                    continue
                amt = float(r["GrossApproval"] or 0)
                vals = {"s7_n": 1, "s7_amt": amt, "s7_sm": 1 if amt <= 150000 else 0} if prog == "7a" else {"s5_n": 1, "s5_amt": amt}
                st = USPS.get((r.get("BorrState") or "").strip().upper())
                if not st:
                    notes[f"{prog} loans outside the 50 states and DC"] += 1; continue
                z = re.sub(r"\D", "", r.get("BorrZip") or "")[:5].zfill(5)
                ws = [(t, w) for t, w in zt.get(z, []) if t[:2] == st] or zt.get(z, [])
                if ws:
                    notes[f"{prog} loans by ZIP"] += 1; put(ws, vals); continue
                pst = USPS.get((r.get("ProjectState") or "").strip().upper()) or st
                c = names.get((pst, norm(r.get("ProjectCounty"))))
                if c and ct.get(c):
                    notes[f"{prog} loans by project county"] += 1; put(ct[c], vals); continue
                notes[f"{prog} loans not placed"] += 1; notes[f"{prog} $ not placed"] += amt
    read(F7, "7a"); read(F5, "504")

    F0 = uf["fields"]; assert not set(NEW) & set(F0)
    rnd = lambda k, v: round(v) if k.endswith("amt") else round(v, 2)
    for u, row in uf["rows"].items():
        row.extend(rnd(k, acc[u][k]) if u in acc else 0 for k in NEW)
    for s, row in uf.get("subareas", {}).items():
        row.extend(rnd(k, acc["SA:" + s][k]) if ("SA:" + s) in acc else 0 for k in NEW)
    cty = collections.defaultdict(lambda: dict.fromkeys(NEW, 0.0))
    for u, v in acc.items():
        if not u.startswith("SA:"):
            for k in NEW:
                cty[units[u]["county_fips"]][k] += v[k]
    for c, row in cf["rows"].items():
        row.extend(rnd(k, cty[c][k]) if c in cty else 0 for k in NEW)
    lost = [c for c in cty if c not in cf["rows"]]
    assert not lost, lost[:5]
    T = {k: sum(v[k] for u, v in acc.items() if not u.startswith("SA:")) for k in NEW}
    note = ("Stage F (2026-12-12, version 1.3): SBA small-business lending as context fields, not scored: 7(a) and 504 loans "
            "approved in fiscal years 2024-2026 (SBA FOIA loan files, as of 2026-09-30), placed by the borrower's ZIP code "
            "(2020 ZCTA, shared to tracts by residents in the overlap; else the project county). Points and weights unchanged.")
    for d in (cf, uf):
        d["version"] = VERSION[1] + (" (atlas units)" if d is uf else ""); d["fields"] = F0 + NEW
        d.setdefault("field_labels", {}).update(LABELS); d.setdefault("totals", {}).update({k: round(v) for k, v in T.items()})
        if isinstance(d.get("notes"), list):
            d["notes"].append(note)
        else:
            d["notes"] = (d.get("notes", "") + " " + note).strip()
    json.dump(cf, open(cp, "w"), separators=(",", ":")); json.dump(uf, open(up, "w"), separators=(",", ":"))
    print(f"Finance & Capital {VERSION[0]} -> {VERSION[1]}: 7(a) {T['s7_n']:,.0f} loans ${T['s7_amt'] / 1e9:,.1f}B "
          f"({T['s7_sm'] / T['s7_n']:.0%} at $150k or less); 504 {T['s5_n']:,.0f} loans ${T['s5_amt'] / 1e9:,.1f}B; "
          f"{dict((k, round(v)) for k, v in notes.items())}")


if __name__ == "__main__":
    main()
