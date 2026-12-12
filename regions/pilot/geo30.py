"""Geography release 3.0, step 1: finalize the national redraw (pilot_redraw.py --metros all) and give its areas release IDs.

Reads regions/pilot/out/pilot_tracts.csv (tract -> working P-IDs) and the redraw inputs (<cache>/pilot_tracts.csv: the
2.2 community, district and sub-metro of every tract), and writes regions/pilot/out/geo30_tracts.csv and
geo30_matches.csv.

Fixes, so that every community area nests in one county and no atlas unit is an empty sliver:
  cross-county   a community area with tracts in two counties is split at the county line; a part under 1,000 residents
                 (2020) joins the touching community area of its county and sub-district with the longest contact
  empty slivers  a tract with no residents whose county has no other residents in its district moves to the touching
                 community area of its own county (water and park tracts placed by nearness in the redraw), or for an
                 island touching nothing of its county, to the area of its county's nearest inhabited tract
IDs (90% rule, 2025 tract-estimate residents: an area keeps the ID of a 2.2 area when each holds 90%+ of the other's):
  districts      <cbsa>-D<nn>: kept, or the next unused number in the CBSA (metro_registry.csv, every status), largest first
  sub-metros     <cbsa>-S<nn>: the same
  sub-districts  <cbsa>-SD<nnn>, a new level: numbered by district, then west to east
  community areas  kept (the 2.2 ID), or <sub-district>-<nn> numbered west to east
usage: python3 geo30.py --cache DIR
"""
import argparse, collections, csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
OUT = os.path.join(HERE, "out")


def rd(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args()
    sys.path[:0] = [os.path.join(R, "metros"), os.path.join(R, "pieces")]
    import build_crosswalk as bx
    bx.CACHE = a.cache
    import tract_land as tl
    nbr = collections.defaultdict(set)
    for (x, y), (land, _) in tl.pairs().items():
        if land >= 0.15:
            nbr[x].add(y); nbr[y].add(x)
    for (x, y), km in tl.gaps().items():
        if km <= 2.0:
            nbr[x].add(y); nbr[y].add(x)
    inp = {r["t"]: r for r in rd(os.path.join(a.cache, "pilot_tracts.csv"))}
    p20 = {r["tract_geoid"]: int(r["pop2020"]) for r in rd(os.path.join(R, "pieces", "tract_pop2025_metro.csv"))}
    p25 = {r["tract_geoid"]: float(r["pop2025_est"]) for r in rd(os.path.join(R, "pieces", "tract_pop2025_metro.csv"))}
    asg = {r["tract_geoid"]: dict(r) for r in rd(os.path.join(OUT, "pilot_tracts.csv"))}
    cty = {t: inp[t]["county"] for t in asg}
    log = collections.Counter()

    # cross-county community areas: split at the county line
    by = collections.defaultdict(list)
    for t, r in asg.items():
        by[r["community"]].append(t)
    for c, ts in list(by.items()):
        cs = collections.defaultdict(list)
        for t in ts:
            cs[cty[t]].append(t)
        if len(cs) < 2:
            continue
        main_c = max(cs, key=lambda k: sum(p20.get(t, 0) for t in cs[k]))
        for k, part in cs.items():
            if k == main_c:
                continue
            P = sum(p20.get(t, 0) for t in part)
            sd = asg[part[0]]["subdistrict"]
            touch = collections.Counter(asg[n]["community"] for t in part for n in nbr[t]
                                        if n in asg and cty[n] == k and asg[n]["community"] != c and asg[n]["subdistrict"] == sd)
            if P < 1000 and touch:
                dst = touch.most_common(1)[0][0]; log["cross-county part joined"] += 1
            else:
                dst = f"{c}x{k}"; log["cross-county part split off"] += 1
            for t in part:
                asg[t]["community"] = dst

    # empty slivers: a county's only tracts in a district, all without residents
    part_pop = collections.Counter(); part_ts = collections.defaultdict(list)
    for t, r in asg.items():
        part_pop[(cty[t], r["district"])] += p20.get(t, 0); part_ts[(cty[t], r["district"])].append(t)
    for (k, d), P in part_pop.items():
        if P > 0:
            continue
        for t in part_ts[(k, d)]:
            touch = collections.Counter(asg[n]["community"] for n in nbr[t] if n in asg and cty[n] == k and asg[n]["district"] != d)
            if touch:
                dst = touch.most_common(1)[0][0]
                src = next(n for n in nbr[t] if n in asg and asg[n]["community"] == dst)
            else:   # an island touching nothing of its county: the nearest inhabited tract of its county
                x0, y0 = float(inp[t]["x"]), float(inp[t]["y"])
                src = min((n for n in asg if cty[n] == k and p20.get(n, 0) > 0),
                          key=lambda n: (float(inp[n]["x"]) - x0) ** 2 + (float(inp[n]["y"]) - y0) ** 2)
                log["empty island tract moved to the nearest area of its county"] += 1
            for f in ("community", "subdistrict", "district", "submetro"):
                asg[t][f] = asg[src][f]
            log["empty sliver tract moved"] += 1 if touch else 0
    part_pop = collections.Counter()
    for t, r in asg.items():
        part_pop[(cty[t], r["district"])] += p20.get(t, 0)
    small = sorted((v, k) for k, v in part_pop.items() if v < 5000)

    # ---- IDs
    reg = rd(os.path.join(HERE, "base22", "metro_registry.csv"))
    used = collections.defaultdict(set)
    for r in reg:
        lv = "D" if r["level"] == "district" else "S"
        used[(r["id"].split("-")[0], lv)].add(int(r["id"].split("-")[1][1:]))
    old_f = {"district": "dist", "submetro": "sm", "community": "comm"}
    def match(level):
        new = collections.defaultdict(float); old = collections.defaultdict(float); both = collections.defaultdict(float)
        for t, r in asg.items():
            n = r[level]; o = inp[t][old_f[level]]
            if not n:
                continue
            w = p25.get(t, 0.0) + 1e-9
            new[n] += w
            if o:
                old[o] += w; both[(n, o)] += w
        m = {}
        for (n, o), w in both.items():
            if w >= 0.9 * new[n] and w >= 0.9 * old[o]:
                m[n] = (o, w / new[n], w / old[o])
        return m, new
    rows_m = []
    final = {}
    for level, L in (("district", "D"), ("submetro", "S")):
        m, new = match(level)
        for n, (o, s1, s2) in m.items():
            final[(level, n)] = o; rows_m.append(dict(level=level, work_id=n, id=o, kept=1, share_of_new=round(s1, 4), share_of_old=round(s2, 4)))
        for n in sorted([n for n in new if n not in m], key=lambda n: -new[n]):
            cb = n.split("-")[0]; k = max(used[(cb, L)], default=0) + 1; used[(cb, L)].add(k)
            final[(level, n)] = f"{cb}-{L}{k:02d}"; rows_m.append(dict(level=level, work_id=n, id=final[(level, n)], kept=0, share_of_new="", share_of_old=""))
        log[f"{level}s kept"] = len(m); log[f"{level}s new"] = len(new) - len(m)
    # sub-districts: by district, then west to east
    sx = collections.defaultdict(list)
    for t, r in asg.items():
        sx[r["subdistrict"]].append(t)
    cx = lambda ts: sum(float(inp[t]["x"]) * (p25.get(t, 0) + 1) for t in ts) / sum(p25.get(t, 0) + 1 for t in ts)
    bycb = collections.defaultdict(list)
    for s, ts in sx.items():
        bycb[s.split("-")[0]].append(s)
    for cb, ss in bycb.items():
        ss.sort(key=lambda s: (final[("district", asg[sx[s][0]]["district"])], cx(sx[s])))
        for i, s in enumerate(ss, 1):
            final[("subdistrict", s)] = f"{cb}-SD{i:03d}"
            rows_m.append(dict(level="subdistrict", work_id=s, id=final[("subdistrict", s)], kept=0, share_of_new="", share_of_old=""))
    # community areas
    m, new = match("community")
    cxs = collections.defaultdict(list)
    for t, r in asg.items():
        cxs[r["community"]].append(t)
    for n, (o, s1, s2) in m.items():
        final[("community", n)] = o; rows_m.append(dict(level="community", work_id=n, id=o, kept=1, share_of_new=round(s1, 4), share_of_old=round(s2, 4)))
    insd = collections.defaultdict(list)
    for n in new:
        if n not in m:
            insd[final[("subdistrict", asg[cxs[n][0]]["subdistrict"])]].append(n)
    for sd, cs in insd.items():
        for i, n in enumerate(sorted(cs, key=lambda n: cx(cxs[n])), 1):
            final[("community", n)] = f"{sd}-{i:02d}"
            rows_m.append(dict(level="community", work_id=n, id=final[("community", n)], kept=0, share_of_new="", share_of_old=""))
    log["community areas kept"] = len(m); log["community areas new"] = len(new) - len(m)
    assert len({v for (lv, _), v in final.items() if lv == "community"}) == len(new)

    with open(os.path.join(OUT, "geo30_tracts.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["tract_geoid", "cbsa", "county_fips", "community_id", "subdistrict_id", "district_id", "subregion_id"])
        for t in sorted(asg):
            r = asg[t]
            w.writerow([t, r["cbsa"], cty[t], final[("community", r["community"])], final[("subdistrict", r["subdistrict"])],
                        final[("district", r["district"])], final[("submetro", r["submetro"])] if r["submetro"] else ""])
    with open(os.path.join(OUT, "geo30_matches.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["level", "work_id", "id", "kept", "share_of_new", "share_of_old"]); w.writeheader()
        w.writerows(sorted(rows_m, key=lambda r: (r["level"], r["id"])))
    for k, v in log.items():
        print(f"{k}: {v}")
    print(f"county x district parts under 5,000 residents (2020): {len(small)}", [(k, v) for v, k in small])


if __name__ == "__main__":
    main()
