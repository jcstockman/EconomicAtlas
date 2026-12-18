"""Community-area files for the Metro Viewer, one per metro area (docs/specs/community-areas.md, phase 2).

Reads the community areas (regions/pieces: crosswalk_tract_community.csv, community_areas_summary.csv,
community_areas.geojson) and their indicators (indicators_communities.csv, from build_indicators.py: tract sums, no QCEW
or BEA), and writes communities/<cbsa>.json next to this script, one per metro area:
  fields     indicator ids with values (the catalogue order of indicators.json)
  n          per field, how many of all community areas have a value (for ranks)
  flagged    the ACS rate and ratio indicators that carry a reliability flag
  areas      {community_id: {n name, p parent, k kind (special: a special land-use area, release 2.2, ranked and classed
             with the others for counts only), u its land use (special areas), o [city, official units] (official areas only), s settlement type (index into indicators.json's settlement types),
             l land in square miles, v values (in field order), r ranks among all community areas (1 = highest; none
             for a value more than half of them share),
             f flags (one digit per flagged indicator: 0 reliable, 1 use with care, 2 unreliable),
             sm smoothed values of the flagged indicators (experimental: empirical Bayes towards the parent area's rate)}}
  modelled   {field: "jobs" (the parent's QCEW jobs shared by LODES workplace jobs) or "model" (pay, output, income shared
             by keys: experimental)} for the QCEW and BEA indicators (release 1.9)
  geo        the shapes (GeoJSON, coordinates to 4 decimals, about 11 m, collapsed rings dropped), property id
  q          per field, the national septile breaks over all community areas [min, 1/7 ... 6/7, max] (the viewer's
             national colour classes for counts, which one metro's file cannot give)
and the peers (loaded only for a profile), in bundles of metros communities/peers-<nn>.json ({cbsa: document}; index.json
names each metro's bundle; release 2.2, as an artifact version holds at most 511 files):
  peers      {set: {community_id: [peer id, distance, field index it differs most in (-1: none by over 0.5), ...]}}: the 6 most similar
             community areas anywhere, by the Metro Viewer's method (js/metro-view.js PEER_SETS: z-scores over all
             community areas, incomes, home values and density on a log scale, root mean squared difference over the
             indicators both have, at least 80% of this area's; overall_r and people_r add the four largest race and
             ethnicity shares, for the viewer's "Compare by race and ethnicity" switch)
  pn         {peer id: [name, cbsa]} for the peers in other metro areas
communities/all.json: every area's values (ids, metro, land, settlement type, values in field order), for scales over
all metros; and communities/index.json: the metro areas with their area counts and file names, the fields, flag thresholds and notes.

Reliability (ACS 2020-2024 margins of error at 90%, from the same table-based summary files): a component's margin is
the root sum of squares of its tract and variable margins, counting only the largest margin among cells whose estimate
is zero (Census Bureau, Understanding and Using ACS Data, 2020, ch. 8); a rate's margin is
sqrt(MOE_num^2 - p^2 MOE_den^2) / den (the ratio form, with +, where that is negative) and a ratio's
sqrt(MOE_num^2 + R^2 MOE_den^2) / den. CV = (MOE / 1.645) / value: up to 0.15 reliable, 0.15-0.30 use with care, over 0.30
unreliable (a zero value with a margin counts as unreliable). Medians (household income, home value), the Gini index,
CDC PLACES (model-based), life expectancy and upward mobility (their own models) and the settlement shares carry no
flag. Tracts that the summary file leaves out (14 in Suffolk County, NY, filled from the county remainder) add no margin.
usage: python3 build_community_files.py --cache DIR
"""
import argparse, collections, csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path[:0] = [HERE, os.path.join(R, "pieces"), os.path.join(R, "keys")]
import build_crosswalk as bx  # noqa: E402
import build_keys as bk  # noqa: E402
import build_indicators as bi  # noqa: E402

OUT = os.path.join(HERE, "communities")
CARE, UNRELIABLE = 0.15, 0.30
# the Metro Viewer's similarity sets (js/metro-view.js PEER_SETS; keep in step); the QCEW and BEA indicators drop out here
# (at this level they are the parent's, shared by keys)
PEER_SETS = {
    "overall": ["density_2025", "pop_change_2020_25", "median_hh_income", "poverty_rate", "share_bachelors", "share_65plus", "share_under18",
                "share_foreign_born", "share_owner_occupied", "unemployment_rate", "jobs_per_employed_resident", "life_expectancy", "gini_income",
                "share_settle_urban", "share_settle_rural"],
    "economy": ["acs_income_per_resident", "lf_participation", "share_work_home", "mean_commute_min", "jobs_per_employed_resident", "qcew_avg_weekly_wage",
                "gdp_per_job", "unemployment_rate", "prime_age_employment", "share_jobs_government"] + [f"share_jobs_{s}" for s in
                ("1011", "1012", "1013", "1021", "1022", "1023", "1024", "1025", "1026", "1027")],
    "people": ["density_2025", "share_under18", "share_65plus", "share_foreign_born", "share_bachelors", "share_owner_occupied", "median_home_value",
               "share_rent_burdened", "share_no_vehicle", "share_work_home", "mean_commute_min", "share_settle_urban", "share_settle_dense_suburb",
               "share_settle_suburb", "share_settle_exurb", "share_settle_rural"],
    "outcomes": ["median_hh_income", "poverty_rate", "child_poverty_rate", "gini_income", "prime_age_employment", "share_uninsured", "life_expectancy",
                 "upward_mobility", "places_obesity", "places_diabetes", "places_smoking", "places_mental_distress", "places_poor_health"],
    # (2026-12-07) presidential votes and religion: margins, turnout and the larger traditions' shares (religion figures are
    # county rates, so community areas within one county share them); the Black Protestant share stays out of the comparison,
    # as the race and ethnicity shares do unless the switch adds them
    "politics": ["pres_margin_2024", "pres_margin_2020", "turnout_2024", "rel_adherents", "rel_evangelical", "rel_catholic", "rel_mainline", "rel_lds", "rel_jewish", "rel_muslim", "rel_congregations"],
}
# with race and ethnicity (the viewer's "Compare by race and ethnicity" switch, on by default): Overall and People and
# housing add the four largest groups' shares. The three smallest groups (American Indian and Alaska Native, Native
# Hawaiian and Pacific Islander, some other race) are unreliable in almost every community area, and two or more races
# needs care or is unreliable in nearly nine in ten, so they stay out (2026-12-04)
PEER_RACE = ["share_hispanic", "share_nh_white", "share_nh_black", "share_nh_asian"]
PEER_SETS["overall_r"] = PEER_SETS["overall"] + PEER_RACE
PEER_SETS["people_r"] = PEER_SETS["people"] + PEER_RACE
PEER_BUNDLE = 2_000_000   # bytes per peers bundle
LOGV = {"density_2025", "median_hh_income", "acs_income_per_resident", "median_home_value", "qcew_avg_weekly_wage", "gdp_per_job",
        "jobs_per_employed_resident"}


def peers(ids, fields, val, n=6, skip=()):
    """{set: {id: [[peer, distance, field differing most], ...]}} over all community areas (numpy, in chunks)."""
    import numpy as np
    out = {}
    for name, ks in PEER_SETS.items():
        ks = [k for k in ks if k in fields and k not in skip]; js = [fields.index(k) for k in ks]
        X = np.array([[np.nan if val[i][j] is None else float(val[i][j]) for j in js] for i in ids], dtype=float)
        for c, k in enumerate(ks):
            if k in LOGV:
                col = X[:, c]; X[:, c] = np.where(col > 0, np.log(np.where(col > 0, col, 1)), np.nan)
        mu, sd = np.nanmean(X, 0), np.nanstd(X, 0, ddof=1); sd[~(sd > 0)] = 1
        Z = (X - mu) / sd; ok = ~np.isnan(Z); Z0 = np.where(ok, Z, 0.0)
        res = {}
        for a in range(0, len(ids), 200):
            A, Aok = Z0[a:a + 200], ok[a:a + 200]
            both = Aok[:, None, :] & ok[None, :, :]
            d2 = np.where(both, (A[:, None, :] - Z0[None, :, :]) ** 2, 0.0)
            m = both.sum(2); need = np.maximum(1, np.ceil(0.8 * Aok.sum(1)))[:, None]
            dist = np.where(m >= need, np.sqrt(d2.sum(2) / np.maximum(m, 1)), np.inf)
            for r in range(A.shape[0]):
                i = a + r; dist[r, i] = np.inf
                top = np.argsort(dist[r], kind="stable")[:n]
                lst = []
                for t in top:
                    if not np.isfinite(dist[r, t]):
                        break
                    diff = np.where(both[r, t], Z0[t] - A[r], 0.0); jx = int(np.argmax(np.abs(diff)))
                    lst += [ids[t], round(float(dist[r, t]), 2), fields.index(ks[jx]) if abs(diff[jx]) > 0.5 else -1]
                res[ids[i]] = lst
        out[name] = res
        print(f"peers {name}: {len(ks)} indicators", flush=True)
    return out
SPECIAL = {"acs_commuters": [("B08301", "001"), ("B08301", "021")]}   # workers less those working at home


def acs_cells(table, tracts):
    """{tract: {var: (estimate, margin)}} from an ACS table-based summary file; margin 0 where the estimate is controlled
    (annotation -555555555 or *****), None where there is no margin."""
    out = {}
    def num(v):
        if v in ("", "null"):
            return None
        if v.startswith("*") or v == "-555555555":
            return "ctrl"
        x = float(v)
        return x if x >= 0 else None
    with open(bx.fetch(bk.ACS.format(t=table.lower()), f"acsdt5y2024-{table.lower()}.dat"), encoding="latin-1") as fh:
        head = fh.readline().rstrip("\n").split("|")
        for line in fh:
            if not line.startswith("1400000US"):
                continue
            f = line.rstrip("\n").split("|"); g = bx.tract_2020(f[0][9:])
            if g not in tracts:
                continue
            row = dict(zip(head[1:], f[1:])); d = {}
            for h in head[1:]:
                if "_E" in h:
                    v = h.split("_E")[1]; e, m = num(row[h]), num(row.get(h.replace("_E", "_M"), ""))
                    d[v] = (None if e == "ctrl" else e, 0.0 if m == "ctrl" else m)
            out[g] = d
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    P = os.path.join(R, "pieces")
    comm_of = {r["tract_geoid"]: r["community_id"] for r in csv.DictReader(open(os.path.join(P, "crosswalk_tract_community.csv")))}
    head = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(P, "community_areas_summary.csv")))}
    ind = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "indicators_communities.csv")))}
    comp = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "components_communities.csv")))}
    order = [i for _, ids in bi.THEMES for i in ids]
    cat = {c[0]: c for c in bi.CATALOGUE}
    fields = [i for i in order if any(ind[k][i] != "" for k in ind)]
    import tract_sources as tsrc

    # margins of the ACS components behind rate and ratio indicators
    spec = {n: [(t, v) for v in vs] for n, (t, vs) in bi.ACS_COMP.items()}; spec.update(SPECIAL)
    flagged = [i for i in fields if cat[i][3] in ("rate", "ratio") and cat[i][4] in spec and cat[i][5] in spec]
    need = sorted({n for i in flagged for n in (cat[i][4], cat[i][5])})
    tables = sorted({t for n in need for t, _ in spec[n]})
    cells = {t: acs_cells(t, set(comm_of)) for t in tables}
    print(f"margins from {len(tables)} ACS tables for {len(need)} components, {len(flagged)} indicators", flush=True)
    moe = collections.defaultdict(dict)   # community: {component: margin}
    for n in need:
        sq, zmax = collections.Counter(), collections.Counter()
        for g, k in comm_of.items():
            for t, v in spec[n]:
                e, m = cells[t].get(g, {}).get(v, (None, None))
                if m is None:
                    continue
                if e == 0:
                    zmax[k] = max(zmax[k], m)
                else:
                    sq[k] += m * m
        for k in head:
            moe[k][n] = math.sqrt(sq[k] + zmax[k] ** 2)
    flags, tally = {}, collections.defaultdict(collections.Counter)
    est = {}   # (community, indicator) -> (rate or ratio, standard error, numerator, denominator)
    for k in head:
        out = []
        for i in flagged:
            nu, de = cat[i][4], cat[i][5]
            x, y = comp[k][nu], comp[k][de]
            if x == "" or y == "" or not float(y):
                out.append("0"); continue
            x, y = float(x), float(y); v = x / y; mn, md = moe[k][nu], moe[k][de]
            if cat[i][3] == "rate":
                rad = mn * mn - v * v * md * md
                m = math.sqrt(rad if rad >= 0 else mn * mn + v * v * md * md) / y
            else:
                m = math.sqrt(mn * mn + v * v * md * md) / y
            est[(k, i)] = (v, m / 1.645, x, y)
            cv = (m / 1.645) / v if v else (math.inf if m else 0.0)
            f = "2" if cv > UNRELIABLE else "1" if cv > CARE else "0"
            out.append(f); tally[i][f] += 1
        flags[k] = "".join(out)

    # smoothed rates (experimental; release 1.9): each flagged rate or ratio shrunk towards its parent's (the subarea or
    # unit holding the area: sums over its areas) by empirical Bayes, w = tau^2 / (tau^2 + se^2), with tau^2, the spread of
    # the areas' true values about their parents', estimated by moments within each metro area (variance of the
    # differences less the mean sampling variance, floored at a tenth of the latter)
    par_sum = collections.defaultdict(lambda: [0.0, 0.0])
    for (k, i), (v, se, x, y) in est.items():
        q = par_sum[(head[k]["parent_id"], i)]; q[0] += x; q[1] += y
    by_mi = collections.defaultdict(list)
    for (k, i), (v, se, x, y) in est.items():
        q = par_sum[(head[k]["parent_id"], i)]
        by_mi[(head[k]["metro"], i)].append((k, v, se, q[0] / q[1] if q[1] else v))
    smooth = collections.defaultdict(dict)
    for (mt, i), xs in by_mi.items():
        d2 = sum((v - pr) ** 2 for _, v, _, pr in xs) / len(xs); s2 = sum(se * se for _, _, se, _ in xs) / len(xs)
        tau2 = max(d2 - s2, 0.1 * s2)
        for k, v, se, pr in xs:
            w = tau2 / (tau2 + se * se) if tau2 + se * se > 0 else 1.0
            smooth[k][i] = pr + w * (v - pr)
    # national ranks (1 = highest) among all community areas with a value
    val = {k: [None if ind[k][i] == "" else (float(ind[k][i]) if "." in ind[k][i] else int(ind[k][i])) for i in fields] for k in head}
    ranks = {k: [None] * len(fields) for k in head}; ncount = []
    # special land-use areas (release 2.2: parks, airports, bases, campuses... carved out of the neighbourhoods): ranked and
    # classed with the others for counts only, so their residents' rates do not count among residential areas'
    special = {k for k in head if head[k]["kind"] == "special"}
    cnt = [cat[i][3] == "count" for i in fields]
    rk_ok = lambda k, j: cnt[j] or k not in special
    for j in range(len(fields)):
        have = sorted((v[j], k) for k, v in val.items() if v[j] is not None and rk_ok(k, j))
        ncount.append(len(have)); have.reverse()
        prev, r = None, 0
        tie = collections.Counter(x for x, _ in have)
        for pos, (x, k) in enumerate(have, 1):
            if x != prev:
                r, prev = pos, x
            ranks[k][j] = r if tie[x] <= len(have) / 2 else None   # a value most areas share (0% small town) is not ranked, as in the viewer

    ids = sorted(head)
    pe = peers([k for k in ids if k not in special], fields, val, skip={i for i in fields if any(n.startswith("qcew_") or n in bi.BEA_COMP for n in (cat[i][4], cat[i][5]))})
    for sname in pe:   # special land-use areas: no peers
        for k in special:
            pe[sname][k] = []
    import numpy as np
    qb = []
    for j in range(len(fields)):
        xs = np.array([val[k][j] for k in ids if val[k][j] is not None and rk_ok(k, j)], dtype=float)
        qb.append([round(float(x), 4) for x in np.quantile(xs, [i / 7 for i in range(8)])] if len(xs) else None)

    # shapes, rounded to 0.0001 degrees, without the rings the rounding collapses (d3 cannot draw them; build_atlas_places.py)
    import build_atlas_places as bap
    geo, dropped = {}, 0
    for f in json.load(open(os.path.join(P, "community_areas.geojson")))["features"]:
        g, d = bap.clean({"type": f["geometry"]["type"], "coordinates": bap.rnd(f["geometry"]["coordinates"])})
        geo[f["properties"]["community_id"]] = g; dropped += d
    print(f"shapes: {dropped} ring(s) collapsed by rounding dropped", flush=True)
    mname = {r["cbsa"]: r["name"] for r in csv.DictReader(open(os.path.join(HERE, "indicators_metros.csv")))}
    settle = {t: j for j, t in enumerate(bi.sv2.SETTLEMENT2)}   # the nine-class type (typologies release B, 2026-12-18)
    # official neighbourhood sets (release 1.7): the city each set belongs to, for "o": [city, member units] on official areas
    setcity = {"chicago": "Chicago", "nyc": "New York City"}
    setcity.update({r["set_id"]: r["city"] for r in csv.DictReader(open(os.path.join(P, "inputs", "official", "registry.csv")))})
    offo = lambda h: {"o": [setcity.get(h["official_set"], h["official_set"]), h["official_units"]]} if h.get("official_set") else {}
    def sm_of(k):   # smoothed values in the flagged order, display units and rounding as the indicator's
        out = []
        for i in flagged:
            x = smooth[k].get(i)
            out.append(None if x is None or val[k][fields.index(i)] is None else round(x * cat[i][6], 2))
        return out
    # QCEW and BEA indicators (release 1.9): a community area's jobs are its parent's QCEW jobs shared by LODES jobs counted
    # at its workplaces; pay, output and income are modelled (the parent's, shared by wage-weighted jobs and residents'
    # income keys): experimental
    qb_comp = lambda n: n.startswith("qcew_") or n in bi.BEA_COMP
    modelled = {i: ("jobs" if all(n.startswith("qcew_jobs") or not qb_comp(n) for n in (cat[i][4], cat[i][5])) else "model")
                for i in fields if qb_comp(cat[i][4]) or qb_comp(cat[i][5])}
    os.makedirs(OUT, exist_ok=True)
    by_m = collections.defaultdict(list)
    for k, h in head.items():
        by_m[h["metro"]].append(k)
    index, sizes, peer_docs = {}, [], {}
    for m in sorted(by_m):
        ks = sorted(by_m[m])
        doc = {"cbsa": m, "name": mname.get(m, m), "fields": fields, "n": ncount, "flagged": flagged, "modelled": modelled,
               "areas": {k: {"n": head[k]["name"], "p": head[k]["parent_id"], "k": head[k]["kind"], **({"u": head[k]["land_use"]} if head[k].get("land_use") else {}),
                             "s": settle.get(ind[k]["settlement2_type"]), "l": round(float(comp[k]["land_sqmi"] or 0), 3),
                             "v": val[k], "r": ranks[k], "f": flags[k], "sm": sm_of(k), **offo(head[k])} for k in ks},
               "q": qb,
               "geo": {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"id": k}, "geometry": geo[k]} for k in ks if k in geo]}}
        peer_docs[m] = {"peers": {sname: {k: pe[sname][k] for k in ks} for sname in pe},
                        "pn": {x: [head[x]["name"], head[x]["metro"]] for sname in pe for k in ks for x in pe[sname][k][0::3] if head[x]["metro"] != m}}
        fn = os.path.join(OUT, f"{m}.json")
        json.dump(doc, open(fn, "w"), separators=(",", ":"), ensure_ascii=False)
        sizes.append((os.path.getsize(fn), m)); index[m] = [mname.get(m, m), len(ks), f"{m}.json"]
    # peers in bundles of metros (release 2.2: an artifact version holds at most 511 files): peers-<nn>.json, {cbsa: the metro's
    # peers document}, metros in CBSA order up to PEER_BUNDLE bytes; index.json gives each metro its bundle
    for f in os.listdir(OUT):
        if f.endswith("-peers.json") or (f.startswith("peers-") and f.endswith(".json")):
            os.remove(os.path.join(OUT, f))
    bundles, cur, size = [], {}, 0
    for m in sorted(peer_docs):
        n = len(json.dumps(peer_docs[m], separators=(",", ":"), ensure_ascii=False).encode())
        if cur and size + n > PEER_BUNDLE:
            bundles.append(cur); cur, size = {}, 0
        cur[m] = peer_docs[m]; size += n
    bundles.append(cur)
    for i, b in enumerate(bundles, 1):
        json.dump(b, open(os.path.join(OUT, f"peers-{i:02d}.json"), "w"), separators=(",", ":"), ensure_ascii=False)
        for m in b:
            index[m].append(f"peers-{i:02d}.json")
    # every area's values in one compact file, for the viewer's All metros, Similar size and per-resident national scales
    json.dump({"fields": fields, "ids": ids, "m": [head[k]["metro"] for k in ids], "l": [round(float(comp[k]["land_sqmi"] or 0), 3) for k in ids],
               "s": [settle.get(ind[k]["settlement2_type"]) for k in ids], "v": [val[k] for k in ids]},
              open(os.path.join(OUT, "all.json"), "w"), separators=(",", ":"))
    json.dump({"metros": index, "fields": fields, "flagged": flagged, "modelled": modelled, "thresholds": {"care": CARE, "unreliable": UNRELIABLE},
               "notes": "Community areas (regions/pieces, release " + open(os.path.join(P, "VERSION")).read().strip() + "): indicators summed "
                        "from 2020 tracts. QCEW jobs are the parent area's, shared by the LODES jobs counted at the area's workplaces; QCEW "
                        "pay and BEA output and income are modelled (the parent's, shared by keys): experimental. Flags: coefficient of "
                        "variation of the ACS 2020-2024 estimate (90% margins of error), over 0.15 use with care, over 0.30 unreliable. "
                        "Smoothed (sm, experimental): each flagged rate shrunk towards its parent area's by empirical Bayes."},
              open(os.path.join(OUT, "index.json"), "w"), separators=(",", ":"))

    # checks: every area in one file, values as in the table, shapes for all
    seen = collections.Counter()
    for m in by_m:
        d = json.load(open(os.path.join(OUT, f"{m}.json"))); pp = json.load(open(os.path.join(OUT, index[m][3])))[m]
        assert all(set(pp["peers"][x]) == set(d["areas"]) for x in PEER_SETS), m
        for k, x in d["areas"].items():
            seen[k] += 1
            assert x["v"] == val[k] and len(x["f"]) == len(flagged) == len(x["sm"]), k
        assert len(d["geo"]["features"]) == len(d["areas"]), m
    assert set(seen) == set(head) and max(seen.values()) == 1
    sizes.sort()
    print(f"{len(by_m)} metro files, {len(head):,} areas, {sum(s for s, _ in sizes) / 1e6:.1f} MB; median {sizes[len(sizes) // 2][0] / 1e3:.0f} KB, "
          f"largest {sizes[-1][1]} {sizes[-1][0] / 1e3:.0f} KB")
    print("flags (share of areas: use with care / unreliable):")
    for i in flagged:
        t = tally[i]; n = sum(t.values()) or 1
        print(f"  {i:28} {t['1'] / n:6.1%} {t['2'] / n:6.1%}")


if __name__ == "__main__":
    main()
