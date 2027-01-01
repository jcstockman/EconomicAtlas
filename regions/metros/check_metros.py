"""Checks on the built subregions and districts (docs/specs/subregions-districts.md); exits non-zero on any failure.

  coverage    every atlas unit in a covered CBSA (COVER+, OMB 2023, Vintage 2025) is in the crosswalk exactly once, no other unit is
  nesting     each district lies in one CBSA and (in CBSAs of 2.5M+, or 1.5-2.5M given sub-metros) one subregion; subregions only there
  sizes       subregions 0.6-3.5M (natural sub-metros of subregion_plan.csv, release 2.1: two or more districts, PLAN_LO-PLAN_HI
              0.5-4.5M); districts in the district view 0.35-1.5M (0.25M+ where drawn from community areas; 0.2M+ for a part standing alone,
              size_exception=True), and none of 0.95M+ (those are redrawn)
  view        district view = subregion over 1.5M (CBSAs of 2.5M+; a natural sub-metro: two or more districts), or two or more
              districts (CBSAs under 2.5M)
  contiguity  every district and subregion is contiguous (adjacency as in the build: units' shapes within ADJ_BUF;
              subareas' shapes, with water links; community areas' tract boundaries on land or across water)
  totals      populations add up: units (community areas, or subareas of split units) -> districts -> subregions -> CBSA
  split       a unit is split (crosswalk_unit_metro.csv split=True) exactly when its blocks (community areas in CBSAs drawn
              from them: crosswalk_community_metro.csv; else subareas) lie in more than one district or subregion; its row
              names the district holding most people; crosswalk_subarea_metro.csv places every subarea of a split unit
              (the district holding most of its people; split=True when its community areas lie in more than one)
  registry    every ID in use is active in metro_registry.csv and every active ID is in use
  files       GeoJSON features match the summary tables
  names       every area has a curated name (metro_names.csv), unique within its CBSA except a subregion that is a single
              district, which shares that district's name

usage: python3 check_metros.py --cache DIR [--dir DIR]
"""
import argparse, collections, csv, json, os, sys

import networkx as nx
from shapely.geometry import shape

import build_metros as bm
import redraw_districts as rdd

HERE = bm.HERE


PLAN_LO, PLAN_HI = 450_000, 4_500_000   # natural sub-metros (release 2.1): a soft range; two or more districts is the rule
# named exceptions (owner): sub-metros allowed under PLAN_LO with one district. 38900-S04 Clackamas County (430k), owner's
# choice of 2026-12-28 in the Portland review (geography release 3.29): a county sub-metro 4% under the soft floor
# 32820-S02 North Mississippi (278k, one district), owner's choice of 2027-01-01 in the Memphis review (geography release 3.48):
# the Mississippi side of the Memphis state line, a named state-line exception under MID_PLAN_LO
SM_EXCEPT = {"38900-S04", "32820-S02"}
# mid-size metros (owner, 2026-12-28): a covered metro of MID_LO-2.5M may have sub-metros where it divides naturally (a state line,
# water, or county sectors around a core county), added metro by metro in its review; each of MID_PLAN_LO+ residents with two or
# more districts (a part set off by a state line or water may have one district: a named exception in SM_EXCEPT)
MID_LO, MID_PLAN_LO = 1_500_000, 350_000
# named metros under MID_LO given sub-metros (owner, 2027-01-01, after the screen of the 69 covered metros under 1.5M): Little
# Rock, Baton Rouge, Birmingham and Memphis, where the split shows the sharpest contrast (core county vs suburban ring; for
# Memphis the Tennessee / Mississippi-Arkansas state line, a named state-line exception under MID_PLAN_LO); checked as mid-size
MID_NAMED = {"32820"}   # Little Rock (30780) dropped after its review; Baton Rouge and Birmingham dropped before theirs: the remaining reviews skip sub-metros (owner, 2027-01-01)
# 3.5 separation rule (owner, 2026-12-20): a part of a sub-metro across a state line, or on an island linked only by bridges
# and ferries, stands as its own sub-metro at 450,000+ residents, with one district if need be (floor 500k -> 450k)


def main():
    global HERE
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    ap.add_argument("--dir", default=bm.HERE, help="check the outputs in this directory (default: next to this script)")
    a = ap.parse_args(); bm.bx.CACHE = a.cache; HERE = a.dir
    U = os.path.join(bm.HERE, "..", "units")
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(U, "atlas_units.csv")))}
    upop = {k: int(u["pop2025_est"]) for k, u in units.items()}
    rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, f))))
    xw, D, S, reg = rd("crosswalk_unit_metro.csv"), rd("districts.csv"), rd("subregions.csv"), rd("metro_registry.csv")
    xs = rd("crosswalk_subarea_metro.csv") if os.path.exists(os.path.join(HERE, "crosswalk_subarea_metro.csv")) else []
    nsub_rows = len(xs)
    xc = rd("crosswalk_community_metro.csv") if os.path.exists(os.path.join(HERE, "crosswalk_community_metro.csv")) else []
    com_rows = collections.defaultdict(list)
    for r in xc:
        com_rows[r["unit_id"]].append(r)
    ccb = {r["cbsa"] for r in xc}
    cbsa_of = {d["FIPS State Code"] + d["FIPS County Code"]: d["CBSA Code"] for d in bm.delineation()}
    cunits = collections.defaultdict(set)
    for k, u in units.items():
        if u["county_fips"] in cbsa_of:
            cunits[cbsa_of[u["county_fips"]]].add(k)
    cpop = {c: sum(upop[k] for k in ks) for c, ks in cunits.items()}
    covered = {c for c in cunits if cpop[c] >= bm.COVER}; big = {c for c in covered if cpop[c] >= bm.BIG}
    mid = {r["cbsa"] for r in S if r["cbsa"] in covered and (MID_LO <= cpop[r["cbsa"]] < bm.BIG or r["cbsa"] in MID_NAMED)}   # mid-size metros given sub-metros
    big |= mid
    fails = collections.defaultdict(list)
    V3 = bool(D) and "subdistricts" in D[0]   # geography release 3.0 (regions/pieces/release30.py)
    notes = []

    ids = [r["unit_id"] for r in xw]
    want = set().union(*(cunits[c] for c in covered))
    if len(ids) != len(set(ids)) or set(ids) != want:
        fails["coverage"].append(f"{len(ids)} rows, {len(set(ids))} units; missing {sorted(want - set(ids))[:5]}, extra {sorted(set(ids) - want)[:5]}")
    for r in xw:
        if r["cbsa"] != cbsa_of.get(r["county_fips"]):
            fails["coverage"].append(f"{r['unit_id']} cbsa {r['cbsa']}")

    # blocks: whole units, and the subareas of split units
    sub_rows = collections.defaultdict(list)
    for r in xs:
        sub_rows[r["unit_id"]].append(r)
    SA = {f["properties"]["subarea_id"]: f for f in json.load(open(os.path.join(bm.HERE, "..", "pieces", "subareas.geojson")))["features"]}
    bpop = dict(upop)
    blocks = []
    for r in xw:
        split = r.get("split") == "True"
        if r["cbsa"] in ccb:   # blocks: community areas
            cs = com_rows[r["unit_id"]]; dp = collections.Counter()
            if not cs or sum(int(x["pop2025"]) for x in cs) != upop[r["unit_id"]]:
                fails["totals"].append(f"{r['unit_id']}: community populations do not add up"); continue
            for x in cs:
                dp[x["district_id"]] += int(x["pop2025"]); bpop[x["community_id"]] = int(x["pop2025"])
                blocks.append(dict(x, county_fips=r["county_fips"], block=x["community_id"]))
            if split != (len({(x["district_id"], x["subregion_id"]) for x in cs}) > 1) or dp.most_common(1)[0][0] != r["district_id"]:
                fails["split"].append(f"{r['unit_id']} split={r.get('split')}, row district {r['district_id']}, communities in {sorted(dp)}")
            subs_u = {s_ for s_, f in SA.items() if f["properties"]["piece_id"] == r["unit_id"]}
            rs = {x["subarea_id"]: x for x in sub_rows.get(r["unit_id"], [])}
            if set(rs) != (subs_u if split else set()):
                fails["split"].append(f"{r['unit_id']}: subarea rows {len(rs)} for {len(subs_u) if split else 0} subareas")
            for sa, x in rs.items():
                q = collections.Counter()
                for y in cs:
                    if y["parent_id"] == sa:
                        q[y["district_id"]] += int(y["pop2025"])
                if sum(q.values()) != int(x["pop2025"]) or q.most_common(1)[0][0] != x["district_id"] or (x["split"] == "True") != (len(q) > 1):
                    fails["split"].append(f"{sa}: subarea row does not match its community areas")
            continue
        if split != bool(sub_rows.get(r["unit_id"])):
            fails["split"].append(f"{r['unit_id']} split={r.get('split')} with {len(sub_rows.get(r['unit_id'], []))} subarea rows")
        if split:
            rs = sub_rows[r["unit_id"]]
            if {x["subarea_id"] for x in rs} != {s_ for s_, f in SA.items() if f["properties"]["piece_id"] == r["unit_id"]}:
                fails["split"].append(f"{r['unit_id']}: subarea rows do not cover its subareas")
            if len({(x["district_id"], x["subregion_id"]) for x in rs}) < 2 or sum(int(x["pop2025"]) for x in rs) != upop[r["unit_id"]]:
                fails["split"].append(f"{r['unit_id']}: not split, or subarea populations do not add up")
            dp = collections.Counter()
            for x in rs:
                dp[x["district_id"]] += int(x["pop2025"]); bpop[x["subarea_id"]] = int(x["pop2025"])
                blocks.append(dict(x, county_fips=r["county_fips"], block=x["subarea_id"]))
            if dp.most_common(1)[0][0] != r["district_id"]:
                fails["split"].append(f"{r['unit_id']}: row district {r['district_id']} is not its largest part")
        else:
            blocks.append(dict(r, block=r["unit_id"]))
    dmem, smem = collections.defaultdict(set), collections.defaultdict(set)
    d_s, d_c, s_c = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
    for r in blocks:
        dmem[r["district_id"]].add(r["block"]); d_c[r["district_id"]].add(r["cbsa"]); d_s[r["district_id"]].add(r["subregion_id"])
        if r["subregion_id"]:
            smem[r["subregion_id"]].add(r["block"]); s_c[r["subregion_id"]].add(r["cbsa"])
        if (r["cbsa"] in big) != bool(r["subregion_id"]):
            fails["nesting"].append(f"{r['block']}: subregion '{r['subregion_id']}' in CBSA {r['cbsa']}")
    for d in dmem:
        if len(d_c[d]) > 1 or len(d_s[d]) > 1:
            fails["nesting"].append(f"{d} spans {sorted(d_c[d])} / {sorted(d_s[d])}")
    for s in smem:
        if len(s_c[s]) > 1:
            fails["nesting"].append(f"{s} spans {sorted(s_c[s])}")

    spop = {r["subregion_id"]: int(r["pop2025"]) for r in S}
    ndist = collections.Counter(r["cbsa"] for r in D)
    nsd = collections.Counter(r["subregion_id"] for r in D if r["subregion_id"])
    plan, _ = rdd.load_plan()
    sview = {}
    for r in S:
        s_, p_ = r["subregion_id"], spop[r["subregion_id"]]
        lo_ = MID_PLAN_LO if r["cbsa"] in mid else PLAN_LO
        if r["cbsa"] in plan:   # natural sub-metros (release 2.1)
            if r["cbsa"] in mid and (nsd[s_] < 2 and s_ not in SM_EXCEPT or not (lo_ <= p_ or s_ in SM_EXCEPT) or p_ > PLAN_HI):
                fails["sizes"].append(f"{s_} {p_:,}, {nsd[s_]} districts (mid-size metro)")
            elif V3 and nsd[s_] < 2 and (lo_ <= p_ <= PLAN_HI or s_ in SM_EXCEPT):   # 3.0: too small for two districts of the metro's floor
                notes.append(f"sizes: sub-metro {s_} ({r['name']}, {p_:,}) has one district")
            elif nsd[s_] < 2 or not lo_ <= p_ <= PLAN_HI:
                fails["sizes"].append(f"{s_} {p_:,}, {nsd[s_]} districts")
            sview[s_] = nsd[s_] >= 2
        else:
            if not bm.S_LO <= p_ <= bm.S_HI:
                fails["sizes"].append(f"{s_} {p_:,}")
            sview[s_] = p_ > bm.VIEW_MIN
        if (r["district_view"] == "True") != sview[s_]:
            fails["view"].append(s_)
    for r in D:
        view = r["district_view"] == "True"
        lo = rdd.REG_MIN if r.get("size_exception") == "True" else rdd.PART_MIN if r["cbsa"] in ccb else bm.D_LO   # 1.9: a part of 200k+ alone; 1.9.1: 250k floor
        if V3:   # 3.0: sizes by metro size at 3:1 (residents + jobs/3); residents under 1.0M, a floor only where not an exception
            p_ = int(r["pop2025"])
            # (3.1, floors 20% lower: residents from 100k; the activity floor is checked as size_exception by the installer)
            if p_ >= 1_000_000 or (p_ < (100_000 if open(os.path.join(bm.HERE, "..", "pieces", "VERSION")).read().strip() >= "3.1" else 150_000)
                                   and r.get("size_exception") != "True"):
                fails["sizes"].append(f"{r['district_id']} {p_:,}")
        elif (view and not lo <= int(r["pop2025"]) <= bm.D_HI) or int(r["pop2025"]) >= rdd.SPLIT_AT:
            fails["sizes"].append(f"{r['district_id']} {int(r['pop2025']):,}")
        expect = sview[r["subregion_id"]] if r["subregion_id"] else ndist[r["cbsa"]] >= 2
        if view != expect:
            fails["view"].append(r["district_id"])

    geo = {f["properties"]["unit_id"]: shape(f["geometry"]) for f in json.load(open(os.path.join(U, "atlas_units.geojson")))["features"]
           if f["properties"]["unit_id"] in want}
    adj, _ = bm.adjacency(geo, {c: cunits[c] for c in covered}, upop, sorted(covered))
    # redrawn CBSAs: blocks as in the redraw (every subarea of a unit that has them) and its adjacency (with water links)
    redrawn = {r["cbsa"] for r in reg if r.get("basis") in ("blocks", "communities")} - ccb
    mug = {f["properties"]["unit_id"]: shape(f["geometry"]) for f in json.load(open(os.path.join(HERE, "metro_units.geojson")))["features"]}
    xs_of = {r["subarea_id"]: r for r in xs}
    by_piece = collections.defaultdict(list)
    for s_, f in SA.items():
        by_piece[f["properties"]["piece_id"]].append(s_)
    for c in sorted(redrawn):
        bl = {}
        for r in xw:
            if r["cbsa"] != c:
                continue
            for s_ in by_piece.get(r["unit_id"], []):
                x = xs_of.get(s_, r); bl[s_] = {"geom": shape(SA[s_]["geometry"]), "d": x["district_id"], "s": x["subregion_id"]}
            if not by_piece.get(r["unit_id"]):
                bl[r["unit_id"]] = {"geom": mug[r["unit_id"]], "d": r["district_id"], "s": r["subregion_id"]}
        A = rdd.adjacency(sorted(bl), bl)
        for name, key in (("district", "d"), ("subregion", "s")):
            for g in sorted({v[key] for v in bl.values()} - {""}):
                ks = [b for b, v in bl.items() if v[key] == g]
                if len(rdd.components(ks, A)) > 1:
                    fails["contiguity"].append(f"{name} {g}")
    if ccb:   # community blocks: touching pairs from tract boundaries, as in the redraw
        import tract_land as tl
        t_c = {r["tract_geoid"]: r["community_id"] for r in csv.DictReader(open(os.path.join(bm.HERE, "..", "pieces", "crosswalk_tract_community.csv")))}
        cof = {r["community_id"]: r for r in xc}
        cs_kind = {r["community_id"]: r["kind"] for r in csv.DictReader(open(os.path.join(bm.HERE, "..", "pieces", "community_areas_summary.csv")))}
        touch = collections.defaultdict(dict)
        for (t, u), (lk, tk) in tl.pairs().items():
            x, y = t_c.get(t), t_c.get(u)
            if x in cof and y in cof and x != y and cof[x]["cbsa"] == cof[y]["cbsa"]:
                touch[x][y] = touch[y][x] = 1.0
        cg = {f["properties"]["community_id"]: shape(f["geometry"]) for f in json.load(open(os.path.join(bm.HERE, "..", "pieces", "community_areas.geojson")))["features"]
              if f["properties"]["community_id"] in cof}
        import numpy as np, shapely
        from pyproj import Transformer
        tf = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
        ks_ = sorted(cg); g5 = [shapely.transform(shapely.make_valid(cg[k]), lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1]))) for k in ks_]
        tree = shapely.STRtree(g5)
        for i, k in enumerate(ks_):   # across wider water: within BRIDGE_KM, as in the redraw
            for j in tree.query(g5[i], predicate="dwithin", distance=rdd.BRIDGE_KM * 1000):
                if j > i and cof[ks_[j]]["cbsa"] == cof[k]["cbsa"]:
                    touch[k][ks_[j]] = touch[ks_[j]][k] = 1.0
        for c in sorted(ccb):
            bl = {k: {"geom": cg[k], "d": x["district_id"], "s": x["subregion_id"]} for k, x in cof.items() if x["cbsa"] == c}
            A = rdd.adjacency(sorted(bl), bl, touch)
            for name, key in (("district", "d"), ("subregion", "s")):
                for g in sorted({v[key] for v in bl.values()} - {""}):
                    cs = rdd.components([b for b, v in bl.items() if v[key] == g], A)
                    # a special land-use area cut off from the rest of its district (release 2.2: the unpopulated Northwestern
                    # Hawaiian Islands) rides with it, as cut-off groups of under 6,000 residents do in the community check
                    cs = [x for x in cs if not (len(x) == 1 and cs_kind.get(next(iter(x))) == "special" and float(cof[next(iter(x))]["pop2025"] or 0) < 6000)] if len(cs) > 1 else cs
                    # (3.1: an island group of several community areas counts too, e.g. Santa Catalina's Avalon and the rest of the island)
                    if V3 and len(cs) > 1 and all(sum(float(cof[k]["pop2025"] or 0) for k in x) < 15000 for x in sorted(cs, key=lambda x: -sum(float(cof[k]["pop2025"] or 0) for k in x))[1:]):
                        notes.append(f"contiguity: {name} {g} holds an island group across water ({', '.join(k for x in sorted(cs, key=lambda x: -sum(float(cof[k]['pop2025'] or 0) for k in x))[1:] for k in sorted(x))})")
                        continue   # 3.0: an island of under 15,000 residents rides with the district it ferries or bridges to (Vashon, Sanibel)
                    if len(cs) > 1:
                        fails["contiguity"].append(f"{name} {g}")
    for name, mem in (("district", dmem), ("subregion", smem)):
        for g, ks in mem.items():
            if g.split("-")[0] in redrawn or g.split("-")[0] in ccb:
                continue
            G = nx.Graph(); G.add_nodes_from(ks); G.add_edges_from((k, m) for k in ks for m in adj[k] if m in ks)
            if not nx.is_connected(G):
                fails["contiguity"].append(f"{name} {g}")

    for r in D:
        if int(r["pop2025"]) != sum(bpop[k] for k in dmem[r["district_id"]]):
            fails["totals"].append(r["district_id"])
    for r in S:
        if spop[r["subregion_id"]] != sum(int(x["pop2025"]) for x in D if x["subregion_id"] == r["subregion_id"]):
            fails["totals"].append(r["subregion_id"])
    for c in big:
        if sum(spop[s] for s in smem if c in s_c[s]) != cpop[c]:
            fails["totals"].append(f"CBSA {c}")

    active = {r["id"] for r in reg if r["status"] == "active"}
    used = set(dmem) | set(smem)
    if used != active or {r["district_id"] for r in D} != set(dmem) or {r["subregion_id"] for r in S} != set(smem):
        fails["registry"].append(f"in use not active {sorted(used - active)[:5]}; active not in use {sorted(active - used)[:5]}")

    for f, rows, key in (("districts.geojson", D, "district_id"), ("subregions.geojson", S, "subregion_id")):
        got = sorted(x["properties"][key] for x in json.load(open(os.path.join(HERE, f)))["features"])
        if got != sorted(r[key] for r in rows):
            fails["files"].append(f)

    seen = collections.defaultdict(list)
    for r in S:
        seen[(r["cbsa"], r["name"])].append(("s", r["subregion_id"], frozenset(smem[r["subregion_id"]])))
    for r in D:
        seen[(r["cbsa"], r["name"])].append(("d", r["district_id"], frozenset(dmem[r["district_id"]])))
        if r["name_source"] != "curated" or not r["name"].strip():
            fails["names"].append(f"{r['district_id']} has no curated name")
    for r in S:
        if r["name_source"] != "curated" or not r["name"].strip():
            fails["names"].append(f"{r['subregion_id']} has no curated name")
    for (c, n), xs in seen.items():
        if len(xs) > 1 and not (len(xs) == 2 and {x[0] for x in xs} == {"s", "d"} and xs[0][2] == xs[1][2]):
            fails["names"].append(f"'{n}' used by {[x[1] for x in xs]}")

    if V3:   # sub-districts: each in one district, populations adding up from community areas
        sx = rd("crosswalk_subdistrict_metro.csv"); sp = collections.Counter(); sd_d = collections.defaultdict(set)
        for r in xc:
            sp[r["parent_id"]] += int(r["pop2025"]); sd_d[r["parent_id"]].add(r["district_id"])
        for r in sx:
            if sd_d[r["subdistrict_id"]] != {r["district_id"]} or sp[r["subdistrict_id"]] != int(r["pop2025"]):
                fails["nesting"].append(f"sub-district {r['subdistrict_id']}")
        if {r["subdistrict_id"] for r in sx} != set(sp):
            fails["nesting"].append("sub-districts and community-area parents differ")
        seen2 = collections.Counter((r["cbsa"], r["name"]) for r in sx)
        for (c, n), k in seen2.items():
            if k > 1:
                fails["names"].append(f"sub-district name '{n}' used {k} times in {c}")
    names = ["coverage", "nesting", "sizes", "view", "contiguity", "totals", "split", "registry", "files", "names"]
    for n in names:
        print(f"{'FAIL' if fails[n] else 'ok  '} {n}" + (f": {len(fails[n])} - {fails[n][:3]}" if fails[n] else ""))
    for m in notes:
        print("note", m)
    print(f"CBSAs {len(covered)} ({len(big) - len(mid)} of 2.5M+, {len(mid)} mid-size with sub-metros; {len(ccb)} drawn from {len(xc):,} community areas), units {len(ids)} "
          f"({sum(r.get('split') == 'True' for r in xw)} split; {nsub_rows} subarea rows), districts {len(D)} "
          f"({sum(r['district_view'] == 'True' for r in D)} in the view), subregions {len(S)}")
    sys.exit(1 if any(fails.values()) else 0)


if __name__ == "__main__":
    main()
