"""Mobility & Land Use (docs/specs/pillar-expansion.md, stage 5; 2026-12-05).

A context view (ID mobility; described, not scored): how people get to work, how far, and how densely places are built.
Counts that add up, for counties, atlas units and the subareas of pieces, summed from census tracts:
  workers, drove (alone), carpool, transit, bike, walk, wfh   ACS 2020-24 B08301 (001, 003, 004, 010, 018, 019, 021):
                                                              workers 16+ by means of transportation to work
  commuters, travel_min                                       B08013 aggregate travel time to work, and the workers not
                                                              working from home in the tracts that report it (its
                                                              denominator, as in the atlas indicators)
  long60, c_base                                              B08303 (012, 013; 001): commutes of an hour or more, of
                                                              workers not working from home
  hh_veh, hh_noveh                                            B08201 (001, 002): households, and those with no vehicle
  pop, land                                                   2025 population (sub-county estimates) and land area (2020
                                                              tracts), from the atlas components
  jobs                                                        QCEW 2025 covered jobs (Infrastructure's file)
  upt, pmt                                                    transit trips and passenger miles (NTD, Infrastructure's file)
  st_*                                                        residents by the settlement type of their tract (Outcomes)
Tracts take their county and unit from regions/units/crosswalk_tract_unit.csv (Connecticut tracts belong to planning
regions); tracts the ACS leaves out take their county's remainder (keys/build_keys.acs_table). Whole-county units keep
their county row. Commuting flows are Talent's LODES file (data/pillars/labor/flows.json), shown here.
Writes mobility_counties.json and mobility_units.json next to this script (published as data/pillars/mobility/).
usage: python3 build_mobility.py --cache DIR --pillars DIR
"""
import argparse, collections, csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402

VERSION = "1.0"
ACS = {"workers": ("B08301", ["001"]), "drove": ("B08301", ["003"]), "carpool": ("B08301", ["004"]), "transit": ("B08301", ["010"]),
       "bike": ("B08301", ["018"]), "walk": ("B08301", ["019"]), "wfh": ("B08301", ["021"]), "travel_min": ("B08013", ["001"]),
       "long60": ("B08303", ["012", "013"]), "c_base": ("B08303", ["001"]), "hh_veh": ("B08201", ["001"]), "hh_noveh": ("B08201", ["002"])}
ST = ["st_urban", "st_dense_suburb", "st_suburb", "st_exurb", "st_small_town", "st_rural"]
F = ["pop", "land", "jobs", "workers", "drove", "carpool", "transit", "bike", "walk", "wfh", "commuters", "travel_min", "long60", "c_base", "hh_veh",
     "hh_noveh", "upt", "pmt"] + ST
LAB = {"pop": "Population 2025", "land": "Land area, square miles (2020 tracts)", "jobs": "Covered jobs 2025 (QCEW)",
       "workers": "Workers 16+ (ACS 2020-24 B08301)", "drove": "Drove alone to work", "carpool": "Carpooled", "transit": "Public transportation",
       "bike": "Bicycle", "walk": "Walked", "wfh": "Worked from home", "commuters": "Workers not working from home, in tracts reporting travel time",
       "travel_min": "Aggregate travel time to work, minutes (B08013)", "long60": "Commutes of 60 minutes or more (B08303)", "c_base": "Workers not working from home (B08303 total)",
       "hh_veh": "Households (B08201)", "hh_noveh": "Households with no vehicle", "upt": "Transit trips, 2024 (NTD, Infrastructure)",
       "pmt": "Transit passenger miles, 2024 (NTD, Infrastructure)"} | {k: "Residents in " + k[3:].replace("_", " ") + " tracts (settlement type, Outcomes)" for k in ST}


def rnd(x):
    return None if x is None else round(x, 3 if abs(x) >= 1 else 8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    xw = list(csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))))
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in xw}; t_cty = {r["tract_geoid"]: r["county_fips"] for r in xw}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    tracts = set(t_unit)
    units = [u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"]
    ucty = {u["unit_id"]: u["county_fips"] for u in units}
    split = collections.Counter(u["county_fips"] for u in units if u["unit_type"] == "piece")
    C, U, SA = (collections.defaultdict(lambda: collections.defaultdict(float)) for _ in range(3))
    seen = {k: (set(), set(), set()) for k in ACS}
    tabs = collections.defaultdict(list)
    for k, (t, vs) in ACS.items():
        tabs[t].append((k, vs))
    per = {}
    for t, items in sorted(tabs.items()):
        data = bk.acs_table(t, tracts); per[t] = data
        for k, vs in items:
            for g, d in data.items():
                vals = [d.get(f"{t}_{v}") for v in vs]
                if any(x is None for x in vals):
                    continue
                x = sum(vals); c, u, s = t_cty[g], t_unit[g], t_sa.get(g)
                C[c][k] += x; U[u][k] += x; seen[k][0].add(c); seen[k][1].add(u)
                if s:
                    SA[s][k] += x; seen[k][2].add(s)
        print(f"ACS {t}: {len(data):,} tracts", flush=True)
    for g, d in per["B08013"].items():   # commuters in tracts with an aggregate travel time
        w = per["B08301"].get(g, {})
        if d.get("B08013_001") is not None and w.get("B08301_001") is not None and w.get("B08301_021") is not None:
            x = w["B08301_001"] - w["B08301_021"]; C[t_cty[g]]["commuters"] += x; U[t_unit[g]]["commuters"] += x
            if t_sa.get(g):
                SA[t_sa[g]]["commuters"] += x
    # population and land from the atlas components; jobs and transit from Infrastructure; settlement from Outcomes
    A = os.path.join(R, "atlas")
    for fn, D_ in (("components_units.csv", U), ("components_subareas.csv", SA)):
        idk = "unit_id" if "units" in fn else "subarea_id"
        for r in csv.DictReader(open(os.path.join(A, fn))):
            k = r.get(idk) or r.get("unit_id")
            D_[k]["pop"] = float(r["pop2025"] or 0); D_[k]["land"] = float(r["land_sqmi"] or 0)
    for u, d in U.items():
        c = ucty.get(u)
        if c:
            C[c]["pop"] += d.get("pop", 0.0); C[c]["land"] += d.get("land", 0.0)
    for pid, keys in (("infrastructure", ("jobs", "upt", "pmt")), ("indices", tuple(ST))):
        cf = json.load(open(os.path.join(a.pillars, pid, "counties.json"))); uf = json.load(open(os.path.join(a.pillars, pid, "units.json")))
        for src, dst in ((cf["rows"], C), (uf["rows"], U), (uf.get("subareas", {}), SA)):
            fi = {f: i for i, f in enumerate(cf["fields"] if src is cf["rows"] else uf["fields"])}
            for k, v in src.items():
                for f in keys:
                    if f in fi and v[fi[f]] is not None:
                        dst[k][f] = float(v[fi[f]])
    counties = sorted(c for c in C if c[:2] != "72")
    row = lambda d: [rnd(d.get(f, 0.0)) for f in F]
    cf = {"pillar": "mobility", "version": VERSION, "unit": "county (2023 boundaries)", "fields": F, "field_labels": LAB, "additive": F,
          "totals": {f: round(sum(C[c].get(f, 0.0) for c in counties), 1) for f in F}, "rows": {c: row(C[c]) for c in counties}}
    urows = {}
    for u in units:
        k = u["unit_id"]
        urows[k] = row(U[k]) if split[u["county_fips"]] > 0 else cf["rows"].get(u["county_fips"], row({}))
    srows = {s: row(d) for s, d in SA.items()}
    uf = {"pillar": "mobility", "version": VERSION + " (atlas units)", "unit": "atlas unit: whole counties as their county row; pieces and subareas summed from tracts",
          "fields": F, "field_labels": LAB, "additive": F, "totals": cf["totals"], "rows": urows, "subareas": srows}
    for nm, d in (("counties", cf), ("units", uf)):
        json.dump(d, open(os.path.join(HERE, f"mobility_{nm}.json"), "w"), separators=(",", ":"))
    # checks: pieces add to their counties (tract sums), national shares
    FI = {f: i for i, f in enumerate(F)}
    worst = 0.0
    for c in split:
        ps = [u["unit_id"] for u in units if u["county_fips"] == c and u["unit_type"] == "piece"]
        for f in ("workers", "transit", "wfh", "hh_noveh", "travel_min"):
            cv = cf["rows"][c][FI[f]]
            if cv:
                worst = max(worst, abs(sum(urows[p][FI[f]] for p in ps) - cv) / cv)
    T = cf["totals"]
    print(f"Mobility & Land Use: {len(counties):,} counties, {len(urows):,} units, {len(srows):,} subareas; workers {T['workers'] / 1e6:.1f}M: drove alone "
          f"{T['drove'] / T['workers']:.1%}, carpool {T['carpool'] / T['workers']:.1%}, transit {T['transit'] / T['workers']:.1%}, walk {T['walk'] / T['workers']:.1%}, "
          f"bike {T['bike'] / T['workers']:.2%}, home {T['wfh'] / T['workers']:.1%}; mean commute {T['travel_min'] / T['commuters']:.1f} min; 60+ min "
          f"{T['long60'] / T['c_base']:.1%}; no vehicle {T['hh_noveh'] / T['hh_veh']:.1%}; largest piece-vs-county gap {worst:.1e}")


if __name__ == "__main__":
    main()
