"""Tract-level additions to Climate & Environment and Housing & Demographics (docs/specs/layers.md, Pillar review: new
data, 2026-12-01). Each new field is a sum over 2020 census tracts, so atlas units are the sums of their tracts and every
county the sum of its units; the fields are appended to the county and atlas-unit files of the two context layers.

Climate & Environment
  pm_w, pm_p     modelled fine particulate matter: residents (ACS 2020-2024, B01001) x the
                 tract's mean daily PM2.5 2021-2022 (CDC/EPA downscaler, "Daily Census Tract-Level PM2.5 Concentrations,
                 2021-2022", data.cdc.gov vpk8-vfhm), and the residents of tracts with an estimate; the area's value is the
                 population-weighted mean. The downscaler covers the contiguous states only.
  nfc_n, nfc_paid  NFIP flood insurance claims with a loss in 2000-2025 and the amount paid on them (building, contents
                 and increased cost of compliance), OpenFEMA FIMA NFIP Redacted Claims v3, by the claim's census block
                 group. Claims on 2010 tracts are moved to atlas units by housing units (regions/units/crosswalk_tract2010_unit
                 shares) and to the units' 2020 tracts by residents; claims with no tract go to the tracts of their county in proportion to the located claims there.
Housing & Demographics
  hm_app, hm_orig, hm_den, hm_amt  home-purchase mortgage applications with a decision in 2024 (originated, approved
                 but not accepted, denied), originations, denials and the amount originated ($), HMDA 2024 (CFPB data
                 browser), by census tract; applications without a tract go to their county's tracts in proportion to
                 the located ones. Race and ethnicity fields are not read.
Run after build_climate_units.py and build_housing_units.py (it rewrites their unit files); it drops and re-appends its own
fields, so it can be run again. Connecticut: sources on planning-region tract codes are matched to the atlas tracts on their tract number, as for PLACES.
usage: python3 add_tract_fields.py --cache DIR --pillars DIR --nfip DIR --hmda FILE
       (pillars: the published data/pillars, for the county files; nfip: the claims download, nfip_claims_v3_2000_2025.jsonl in
       the cache, one [block group, county, state, year, building, contents, ICC] row per claim, fetched by state and year
       from the OpenFEMA API; hmda: hmda_2024_purchase_by_tract.json in the cache, the per-tract sums streamed by state). Writes climate_counties.json, climate_units.json, housing_counties.json and housing_units.json
       next to this script.
"""
import argparse, collections, csv, glob, json, os, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
import build_crosswalk as bx  # noqa: E402

PM_API = "https://data.cdc.gov/resource/vpk8-vfhm.json"
STATES = ["01", "04", "05", "06", "08", "09", "10", "11", "12", "13", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26",
          "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "42", "44", "45", "46", "47", "48",
          "49", "50", "51", "53", "54", "55", "56"]
ABBR = {"AL": "01", "AK": "02", "AZ": "04", "AR": "05", "CA": "06", "CO": "08", "CT": "09", "DE": "10", "DC": "11", "FL": "12", "GA": "13",
        "HI": "15", "ID": "16", "IL": "17", "IN": "18", "IA": "19", "KS": "20", "KY": "21", "LA": "22", "ME": "23", "MD": "24", "MA": "25",
        "MI": "26", "MN": "27", "MS": "28", "MO": "29", "MT": "30", "NE": "31", "NV": "32", "NH": "33", "NJ": "34", "NM": "35", "NY": "36",
        "NC": "37", "ND": "38", "OH": "39", "OK": "40", "OR": "41", "PA": "42", "RI": "44", "SC": "45", "SD": "46", "TN": "47", "TX": "48",
        "UT": "49", "VT": "50", "VA": "51", "WA": "53", "WV": "54", "WI": "55", "WY": "56"}
LABELS = {
    "pm_w": "Residents x mean daily PM2.5 2021-2022, ug/m3 (CDC/EPA downscaler, census tracts)",
    "pm_p": "Residents of tracts with a modelled PM2.5 estimate (ACS 2020-2024)",
    "nfc_n": "NFIP flood insurance claims with a loss in 2000-2025 (OpenFEMA v3, by census tract)",
    "nfc_paid": "Amount paid on NFIP claims with a loss in 2000-2025, $ (building, contents, ICC)",
    "hu": "Housing units (ACS 2020-2024; as the Housing layer)",
    "hm_app": "Home-purchase mortgage applications with a decision, 2024 (HMDA)",
    "hm_orig": "Home-purchase mortgages originated, 2024 (HMDA)",
    "hm_den": "Home-purchase mortgage applications denied, 2024 (HMDA)",
    "hm_amt": "Amount of home-purchase mortgages originated, 2024, $ (HMDA)",
}


def main():
    ap = argparse.ArgumentParser()
    for x in ("cache", "pillars", "nfip", "hmda"):
        ap.add_argument("--" + x, required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"}
    unit_of = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))) if r["unit_id"] in units}
    tracts = set(unit_of)
    import build_keys as bk
    pop = {g: (d.get("B01001_001") or 0.0) for g, d in bk.acs_table("B01001", tracts).items()}   # residents, ACS 2020-2024
    ct = collections.defaultdict(list)
    for g in tracts:
        if g.startswith("09"):
            ct[g[5:]].append(g)
    def norm(g):
        g = (g or "")[:11]
        if g.startswith("09") and g not in tracts and len(ct.get(g[5:], [])) == 1:
            return ct[g[5:]][0]
        return g
    by_cty = collections.defaultdict(list)
    for g in tracts:
        by_cty[units[unit_of[g]]["county_fips"]].append(g)
    T = collections.defaultdict(lambda: collections.Counter())   # tract -> field -> value
    notes = collections.Counter()

    # PM2.5: tract means over 2021-2022, one query per state
    for st in STATES:
        q = urllib.parse.urlencode({"$select": "ctfips,avg(ds_pm_pred) as pm", "$where": f"statefips='{st}'", "$group": "ctfips", "$limit": 50000})
        rows = json.load(open(bx.fetch(f"{PM_API}?{q}", f"cdc_pm25_tract_2021_2022_{st}.json")))
        for r in rows:
            g = norm(r["ctfips"])
            if g in tracts and r.get("pm") is not None:
                T[g]["pm_w"] += pop.get(g, 0.0) * float(r["pm"]); T[g]["pm_p"] += pop.get(g, 0.0)
            else:
                notes["PM2.5 tracts not in the atlas"] += 1
    # NFIP claims
    t10 = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract2010_unit.csv"))):
        t10[r["tract2010_geoid"]].append((r["unit_id"], float(r["hu_share"] or 0)))
    unit_tracts = collections.defaultdict(list)
    for g, u in unit_of.items():
        unit_tracts[u].append(g)
    w_of = lambda g: pop.get(g, 0.0) or 1.0   # within a unit, a 2010 tract's claims follow 2020 tracts' residents
    unplaced = collections.defaultdict(lambda: [0, 0.0])
    def add_claim(g, cty, n, paid):
        if g in tracts:
            T[g]["nfc_n"] += n; T[g]["nfc_paid"] += paid; notes["NFIP claims on 2020 tracts"] += n; return
        if g in t10:    # a 2010 tract: to the units it overlaps by housing units, then to their 2020 tracts in that tract's county
            for u, sh in t10[g]:
                gs = [x for x in unit_tracts.get(u, []) if x[:5] == g[:5]] or unit_tracts.get(u, [])
                tw = sum(w_of(x) for x in gs) or 1.0
                for x in gs:
                    T[x]["nfc_n"] += n * sh * w_of(x) / tw; T[x]["nfc_paid"] += paid * sh * w_of(x) / tw
            notes["NFIP claims on 2010 tracts"] += n; return
        unplaced[cty][0] += n; unplaced[cty][1] += paid
    files = [a.nfip] if os.path.isfile(a.nfip) else glob.glob(os.path.join(a.nfip, "*.jsonl"))
    for f in files:
        for line in open(f):
            geoid, cty, st, yr, b, c, icc = json.loads(line)
            add_claim(norm(geoid), (cty or "")[:5], 1, float(b or 0) + float(c or 0) + float(icc or 0))
    for cty, (n, paid) in unplaced.items():
        gs = by_cty.get(cty) or [g for g in tracts if g[:5] == cty]
        loc = sum(T[g]["nfc_n"] for g in gs)
        for g in gs:
            s = T[g]["nfc_n"] / loc if loc else 1.0 / len(gs)
            T[g]["nfc_n"] += n * s; T[g]["nfc_paid"] += paid * s
        notes["NFIP claims without a tract, shared in their county" if gs else "NFIP claims outside the atlas"] += n
    print(f"NFIP: {len(files)} files; {dict((k, int(v)) for k, v in notes.items() if k.startswith('NFIP'))}")
    # HMDA
    H = json.load(open(a.hmda)); hun = collections.defaultdict(lambda: [0, 0, 0, 0.0])
    for st, rows in H.items():
        for g, (app, orig, den, amt) in rows.items():
            if g.startswith("c"):
                hun[g[1:]] = [x + y for x, y in zip(hun[g[1:]], (app, orig, den, amt))]; continue
            g = norm(g)
            if g in tracts:
                T[g]["hm_app"] += app; T[g]["hm_orig"] += orig; T[g]["hm_den"] += den; T[g]["hm_amt"] += amt
            else:
                hun[g[:5]] = [x + y for x, y in zip(hun[g[:5]], (app, orig, den, amt))]
    for cty, vals in hun.items():
        gs = by_cty.get(cty, []); loc = sum(T[g]["hm_app"] for g in gs)
        for g in gs:
            s = T[g]["hm_app"] / loc if loc else 1.0 / len(gs)
            for f, v in zip(("hm_app", "hm_orig", "hm_den", "hm_amt"), vals):
                T[g][f] += v * s
        notes["HMDA applications without an atlas tract, shared in their county" if gs else "HMDA applications outside the atlas"] += vals[0]

    # sums to units and counties; append to the two layers' files
    U = collections.defaultdict(collections.Counter)
    for g, vals in T.items():
        U[unit_of[g]].update(vals)
    C = collections.defaultdict(collections.Counter)
    for u, vals in U.items():
        C[units[u]["county_fips"]].update(vals)
    rnd = lambda f, v: round(v, 1) if f in ("pm_w",) else (round(v) if abs(v) >= 100 else round(v, 3))
    # housing units (ACS 2020-2024, the Housing layer's hu) go to the climate files too: flood claims per 1,000 homes divide
    # by them (review 2026-12-01: the NFIP file's residential structures ran from 0.14 to 2.95 per housing unit)
    hcf = json.load(open(os.path.join(a.pillars, "housing", "counties.json"))); huf = json.load(open(os.path.join(HERE, "housing_units.json")))
    for d, rows in ((hcf, C), (huf, U)):
        i = d["fields"].index("hu")
        for k, r in d["rows"].items():
            rows[k]["hu"] = r[i]
    for pillar, fs in (("climate", ["pm_w", "pm_p", "nfc_n", "nfc_paid", "hu"]), ("housing", ["hm_app", "hm_orig", "hm_den", "hm_amt"])):
        cf = json.load(open(os.path.join(a.pillars, pillar, "counties.json")))
        uf = json.load(open(os.path.join(HERE, f"{pillar}_units.json")))
        for d, rows in ((cf, C), (uf, U)):
            keep = [f for f in d["fields"] if f not in fs]
            idx = [d["fields"].index(f) for f in keep]
            d["rows"] = {k: [r[i] for i in idx] + [rnd(f, rows.get(k, {}).get(f, 0.0)) for f in fs] for k, r in d["rows"].items()}
            d["fields"] = keep + fs
            d.setdefault("field_labels", {}).update({f: LABELS[f] for f in fs})
            if "additive" in d:
                d["additive"] = [f for f in d["additive"] if f not in fs] + fs
            if "totals" in d:
                d["totals"].update({f: round(sum(r[d["fields"].index(f)] for r in d["rows"].values()), 1) for f in fs})
            d["step4"] = "2026-12-01: " + ", ".join(fs) + " appended from census tracts (regions/pillars/add_tract_fields.py)"
        json.dump(cf, open(os.path.join(HERE, f"{pillar}_counties.json"), "w"), separators=(",", ":"))
        json.dump(uf, open(os.path.join(HERE, f"{pillar}_units.json"), "w"), separators=(",", ":"))
        tot = {f: sum(v.get(f, 0) for v in C.values()) for f in fs}
        print(f"{pillar}: {len(cf['rows']):,} counties, {len(uf['rows']):,} units; totals " + ", ".join(f"{f} {tot[f]:,.0f}" for f in fs))
    print("notes:", {k: int(v) for k, v in notes.items()})


if __name__ == "__main__":
    main()
