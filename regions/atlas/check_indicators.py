"""Checks on the atlas indicator tables (docs/specs/atlas-indicators.md); exits non-zero on a failed check.

  additivity  district, subregion and metro counts equal the sums of their units (population, jobs, households)
  acs         for whole-county units, each ACS indicator from summed tracts against the ACS's own county estimate
              (same tables, county summary level); reports the median and 95th-percentile difference
  medians     estimated median household income and home value against the published county medians (B19013, B25077)
  Gini        the Gini index estimated from income brackets against the published county Gini (B19083)
  consistency population change against the two counts, industry shares adding to 100%, no share over 100% (2026-12-19)
Writes check_indicators.csv (every county x indicator comparison).
usage: python3 check_indicators.py --cache DIR
"""
import argparse, collections, csv, os, statistics, sys

import build_indicators as bi

HERE = bi.HERE


def county_acs(table):
    return bi.bk.acs_geo(table.lower(), ("0500000US",))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bi.bx.CACHE = a.cache; bi.bx.fix_hash_seed()
    rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, f))))
    units = {r["unit_id"]: r for r in rd("indicators_units.csv")}
    fails = collections.defaultdict(list)

    # additivity
    xw = list(csv.DictReader(open(os.path.join(bi.R, "metros", "crosswalk_unit_metro.csv"))))
    xsp = os.path.join(bi.R, "metros", "crosswalk_subarea_metro.csv")
    xs = list(csv.DictReader(open(xsp))) if os.path.exists(xsp) else []
    xcp = os.path.join(bi.R, "metros", "crosswalk_community_metro.csv")
    xc = list(csv.DictReader(open(xcp))) if os.path.exists(xcp) else []
    split_u = {r["unit_id"] for r in xw if r.get("split") == "True"} | {r["unit_id"] for r in xs}
    split_s = {r["subarea_id"] for r in xs if r.get("split") == "True"}
    # (kept 2.2 community IDs such as 35043-02 can equal a 3.0 unit piece ID, so members are looked up by level)
    vals = {"u": units, "s": {r["subarea_id"]: r for r in rd("indicators_subareas.csv")}, "c": {r["community_id"]: r for r in rd("indicators_communities.csv")}}
    for lvl, key in (("districts", "district_id"), ("subregions", "subregion_id"), ("metros", "cbsa")):
        mem = collections.defaultdict(list)
        for r in xw:   # units split between districts add by their subareas, or by community areas where those are split too
            if r[key] and (key == "cbsa" or r["unit_id"] not in split_u):
                mem[r[key]].append(("u", r["unit_id"]))
        for r in (xs if key != "cbsa" else []):
            if r[key] and r["subarea_id"] not in split_s:
                mem[r[key]].append(("s", r["subarea_id"]))
        for r in (xc if key != "cbsa" else []):
            if r[key] and (r["parent_id"] in split_s or (r["parent_id"] == r["unit_id"] and r["unit_id"] in split_u)):
                mem[r[key]].append(("c", r["community_id"]))
        for r in rd(f"indicators_{lvl}.csv"):
            for i in ("pop2025", "households", "qcew_jobs"):
                if r[i] == "" or any(vals[lv][m][i] == "" for lv, m in mem[r[key]]):
                    continue
                s = sum(float(vals[lv][m][i]) for lv, m in mem[r[key]])
                if abs(s - float(r[i])) > len(mem[r[key]]):  # rounding per unit
                    fails["additivity"].append(f"{lvl} {r[key]} {i}: {r[i]} vs {s:,.0f}")

    # ACS: tract sums against county estimates, whole-county units
    cat = {c[0]: c for c in bi.CATALOGUE}
    tables = sorted({t for t, _ in bi.ACS_COMP.values()} | {"B19013", "B25077", "B19083"})
    cdata = {t: county_acs(t) for t in tables}
    rows, diffs, gini_bias = [], collections.defaultdict(list), []
    for k, u in units.items():
        if u["unit_type"] != "county":
            continue
        c = {}
        for name, (t, vs) in bi.ACS_COMP.items():
            d = cdata[t].get(k)
            c[name] = None if d is None else sum(d.get(f"{t}_E{v}", 0) for v in vs)
        b08013, b08301 = cdata["B08013"].get(k), cdata["B08301"].get(k)
        c["acs_commuters"] = None if not b08301 else b08301["B08301_E001"] - b08301["B08301_E021"]
        for iid, _, _, kind, nu, de, sc, src, _ in bi.CATALOGUE:
            if not src.startswith("ACS") or kind == "count":
                continue
            if kind == "gini":   # against the published county Gini (B19083), computed by the Census Bureau from microdata
                pv = cdata["B19083"].get(k, {}).get("B19083_E001")
                if not pv or u[iid] == "":
                    continue
                d = float(u[iid]) - pv
                diffs[iid].append(abs(d)); rows.append({"unit_id": k, "indicator": iid, "atlas": u[iid], "published": pv, "diff": round(d, 4), "diff_unit": "index"})
                gini_bias.append(d)
                continue
            if kind == "median":
                pub = cdata["B19013" if "inc" in nu else "B25077"].get(k, {})
                pv = pub.get("B19013_E001" if "inc" in nu else "B25077_E001")
                if not pv or u[iid] == "":
                    continue
                d = (float(u[iid]) - pv) / pv * 100
                diffs[iid].append(abs(d)); rows.append({"unit_id": k, "indicator": iid, "atlas": u[iid], "published": round(pv), "diff": round(d, 2), "diff_unit": "% of published"})
                continue
            if c.get(nu) is None or not c.get(de) or u[iid] == "":
                continue
            pv = c[nu] / c[de] * sc
            d = float(u[iid]) - pv
            diffs[iid].append(abs(d)); rows.append({"unit_id": k, "indicator": iid, "atlas": u[iid], "published": round(pv, 2), "diff": round(d, 2), "diff_unit": "points" if cat[iid][2] == "%" else cat[iid][2]})
    with open(os.path.join(HERE, "check_indicators.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"{'indicator':28} {'counties':>8} {'median |diff|':>14} {'p95 |diff|':>11}  unit")
    for iid, v in sorted(diffs.items()):
        v = sorted(v); p95 = v[int(0.95 * (len(v) - 1))]
        unit = "% of published" if cat[iid][3] == "median" else ("points" if cat[iid][2] == "%" else cat[iid][2])
        print(f"{iid:28} {len(v):8d} {statistics.median(v):14.2f} {p95:11.2f}  {unit}")
        # tract sums should reproduce county rates closely; medians from brackets within a few percent
        lim = 5.0 if cat[iid][3] == "median" else 0.02 if cat[iid][3] == "gini" else 1.0
        if p95 > lim:
            fails["acs"].append(f"{iid} p95 {p95:.2f} > {lim}")
    if gini_bias:
        print(f"Gini from brackets minus published: median {statistics.median(gini_bias):+.4f} ")
    # (2026-12-19 review) consistency: growth against the two population counts; industry shares adding to 100%; no
    # share over 100%. pop_change uses the Census estimates base (April 2020), which differs from the census count by a few
    # points at most; a gap over 3 points means a wrong base.
    sect = ["share_jobs_government"] + [f"share_jobs_{s}" for s in bi.SUPERSECTORS]
    pct = [c[0] for c in bi.CATALOGUE if c[2] == "%" and c[3] == "rate"]
    est = bi.county_estimates()   # a whole county's base can differ from its 2020 count (prison and group-quarters revisions)
    c20 = {r["unit_id"]: float(r["pop2020"]) for r in rd("indicators_units.csv") if r["pop2020"]}
    c20.update({r["county_fips"]: float(r["pop2020"]) for r in rd("indicators_counties.csv") if r["pop2020"]})
    slack = lambda k: abs(est[k][0] / c20[k] - 1) * 100 if k in est and c20.get(k) else 0.0
    for lvl in ("metros", "subregions", "districts", "counties", "units", "subareas", "communities"):
        for r in rd(f"indicators_{lvl}.csv"):
            k = r[list(r)[0]]
            if r.get("pop_change_2020_25") not in ("", None) and r.get("pop2020") and r.get("pop2025") and float(r["pop2020"]) > 5000:
                g = 100 * (float(r["pop2025"]) / float(r["pop2020"]) - 1)
                if abs(float(r["pop_change_2020_25"]) - g) > 3 + slack(k):
                    fails["consistency"].append(f"{lvl} {k} pop change {r['pop_change_2020_25']} vs counts {g:.1f}")
            vs = [r.get(x) for x in sect if x in r]
            if vs and all(v not in ("", None) for v in vs) and r.get("qcew_jobs") and float(r["qcew_jobs"]) >= 100:
                t = sum(float(v) for v in vs)
                if abs(t - 100) > 1.5:
                    fails["consistency"].append(f"{lvl} {k} industry shares sum {t:.1f}")
            for x in pct:
                if r.get(x) not in ("", None) and float(r[x]) > 100.5:
                    fails["consistency"].append(f"{lvl} {k} {x} {r[x]}")
    for n in ("additivity", "acs", "consistency"):
        print(f"{'FAIL' if fails[n] else 'ok  '} {n}" + (f": {fails[n][:4]}" if fails[n] else ""))
    sys.exit(1 if any(fails.values()) else 0)


if __name__ == "__main__":
    main()
