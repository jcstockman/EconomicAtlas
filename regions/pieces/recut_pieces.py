"""Pieces release 2.0: atlas units re-cut at the district lines (docs/specs/county-pieces.md, Release 2.0).

Since geography release 1.9.1 the districts (regions/metros) are drawn from community areas and nest the subareas, but a
district can still cut an atlas unit: 106 units (101 county pieces and 5 whole counties) lay in two or more districts. Here
each such unit is re-cut into its district parts, so every atlas unit lies in one district:
  parts     a split unit's subareas grouped by the district holding them (subareas nest in districts, so a part is a set
            of whole subareas, and of whole tracts and community areas)
  small     a part under SMALL (100k, 2025) joins a touching unit or part of the same county in the same district, the
            largest; one with none stands alone (Cohasset, Vashon Island, Brookline)
  IDs       a part holding its old piece's registry anchor tract keeps the piece ID (the largest such where parts merge);
            the others take the next unused number in their county (a whole county re-cut becomes a county with pieces,
            all new). Subareas and community areas keep their own suffixes under their new parent: <piece>-<PUMA5CE>[a],
            <parent>-<nn>
  names     a kept piece keeps its name; a new piece is named from its two or three largest subareas (hand names may
            follow in piece_registry.csv)
Reads the 1.9.1 outputs here and the districts (../metros/crosswalk_community_metro.csv, crosswalk_unit_metro.csv) and
rewrites in place: crosswalk_tract_piece.csv, piece_registry.csv, pieces_summary.csv, crosswalk_tract_subarea.csv,
subareas_summary.csv, subareas.geojson, subarea_names.csv, crosswalk_tract_community.csv, community_areas_summary.csv,
community_areas.geojson, and in ../metros district_blocks.csv and metro_registry.csv (community IDs). Writes
recut_map.csv (old unit or subarea or community ID -> new ID) for migrating files keyed by them.
Then: build_demographics.py and build_geojson.py (pieces shapes), check_pieces.py, release.py --version 2.0.
usage: python3 recut_pieces.py --cache DIR     (a no-op once no unit is split)
"""
import argparse, collections, csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
M = os.path.join(R, "metros")
sys.path[:0] = [HERE, M]
import build_crosswalk as bx  # noqa: E402

SMALL = 100_000
VERSION = "2.0"


def rd(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def wr(p, rows, cols=None):
    raw = open(p, newline="").read(4096) if os.path.exists(p) else ""
    nl = "\r\n" if "\r\n" in raw else "\n"
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols or list(rows[0]), lineterminator=nl); w.writeheader(); w.writerows(rows)


NEW_COUNTY = {"25021": "Norfolk, Massachusetts", "35001": "Bernalillo, New Mexico", "39061": "Hamilton, Ohio",
              "40109": "Oklahoma, Oklahoma", "47157": "Shelby, Tennessee"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    import tract_land as tl
    xw = {r["unit_id"]: r for r in rd(os.path.join(M, "crosswalk_unit_metro.csv"))}
    split = {k for k, r in xw.items() if r.get("split") == "True"}
    if not split:
        print("no unit is split by a district: nothing to do"); return
    tu = {r["tract_geoid"]: r for r in rd(os.path.join(R, "units", "crosswalk_tract_unit.csv"))}
    ts = {r["tract_geoid"]: r for r in rd(os.path.join(HERE, "crosswalk_tract_subarea.csv"))}
    tc = {r["tract_geoid"]: r for r in rd(os.path.join(HERE, "crosswalk_tract_community.csv"))}
    cm = {r["community_id"]: r for r in rd(os.path.join(M, "crosswalk_community_metro.csv"))}
    tp = {r["tract_geoid"]: float(r["pop2025_est"]) for r in rd(os.path.join(HERE, "tract_pop2025_metro.csv"))}
    reg = rd(os.path.join(HERE, "piece_registry.csv"))

    # blocks: (unit, district) for the split units' tracts, the unit for every other metro unit
    blk = {}
    for t, r in tu.items():
        u = r["unit_id"]
        if u in split:
            blk[t] = (u, cm[tc[t]["community_id"]]["district_id"])
        elif u in xw:
            blk[t] = (u, xw[u]["district_id"])
    pop = collections.Counter()
    for t, b in blk.items():
        pop[b] += tp.get(t, 0.0)
    adj = collections.defaultdict(set)
    for (x, y), _ in tl.pairs().items():
        if x in blk and y in blk and blk[x] != blk[y] and tu[x]["county_fips"] == tu[y]["county_fips"]:
            adj[blk[x]].add(blk[y]); adj[blk[y]].add(blk[x])
    # small parts join the largest touching block of the same county and district
    into = {}
    parts = sorted((b for b in pop if b[0] in split), key=lambda b: pop[b])
    for b in parts:
        if pop[b] >= SMALL:
            continue
        nb = [x for x in adj[b] if x[1] == b[1] and x not in into]
        if nb:
            into[b] = max(nb, key=lambda x: pop[x])
    root = lambda b: root(into[b]) if b in into else b
    groups = collections.defaultdict(set)   # root block -> tracts
    for t, b in blk.items():
        if b[0] in split or any(root(p) == b for p in into):
            groups[root(b)].add(t)
    affected = set(groups)   # blocks whose unit changes (re-cut parts and the units small parts joined)

    # IDs
    anchor = {r["anchor_tract"]: r["piece_id"] for r in reg if r["status"] == "active"}
    used = collections.defaultdict(set)
    for r in reg:
        used[r["county_fips"]].add(int(r["piece_id"].split("-")[1]))
    new_id, taken = {}, set()
    order = sorted(groups, key=lambda b: -sum(tp.get(t, 0) for t in groups[b]))
    for b in order:   # kept IDs first: a group holding a piece's anchor tract, the largest group first
        cands = [anchor[t] for t in groups[b] if t in anchor and anchor[t] not in taken and "-" in b[0]]
        if cands:
            pid = max(cands, key=lambda p: sum(tp.get(t, 0) for t in groups[b] if tu[t]["unit_id"] == p))
            new_id[b] = pid; taken.add(pid)
    for b in order:
        if b in new_id:
            continue
        c = tu[next(iter(groups[b]))]["county_fips"]
        n = max(used[c], default=0) + 1; used[c].add(n); new_id[b] = f"{c}-{n:02d}"
    unit_new = {}   # tract -> new unit id (affected tracts only)
    for b, tsx in groups.items():
        for t in tsx:
            unit_new[t] = new_id[b]
    # whole counties re-cut become counties with pieces: all their units' tracts are now in the pieces crosswalk
    recut_counties = {tu[t]["county_fips"] for t in unit_new if tu[t]["unit_type"] == "county"}

    # names: subarea names of each new piece
    ssum = {r["subarea_id"]: r for r in rd(os.path.join(HERE, "subareas_summary.csv"))}
    def sub_name_list(tsx):
        sp = collections.Counter()
        for t in tsx:
            sp[ts[t]["subarea_id"]] += tp.get(t, 0)
        return [ssum[s]["name"] for s, _ in sp.most_common()]
    def join(ns):
        ns = ns[:3] if len(", ".join(ns[:3])) <= 45 else ns[:2]
        return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " & " + ns[-1]
    pname = {r["piece_id"]: r["piece_name"] for r in reg}
    newname = {}
    for b in groups:
        pid = new_id[b]
        newname[pid] = pname[pid] if pid in pname else join(sub_name_list(groups[b]))

    # map of IDs: subareas and community areas keep their suffixes under their new parent
    sub_new, com_new = {}, {}
    for t, nu in unit_new.items():
        s = ts[t]["subarea_id"]; ou = tu[t]["unit_id"]
        if s and s not in sub_new:
            assert s.startswith(ou + "-"), (s, ou)
            sub_new[s] = nu + s[len(ou):]
    # two parts of one PUMA cut by an old piece line can land in the same new piece: they stay two subareas, lettered
    # a, b (largest first), as build_subareas.py letters PUMA parts within one parent
    clash = collections.defaultdict(list)
    for s, n in sub_new.items():
        clash[n].append(s)
    for n, ss in clash.items():
        if len(ss) > 1:
            assert not n[-1].isalpha(), (n, ss)
            for i, s in enumerate(sorted(ss, key=lambda s: -float(ssum[s]["pop2025_est"]))):
                sub_new[s] = n + "abcdefgh"[i]
    assert len(set(sub_new.values())) == len(sub_new)
    for t, nu in unit_new.items():
        r = tc.get(t)
        if not r:
            continue
        k, p = r["community_id"], r["parent_id"]
        if k not in com_new:
            np_ = sub_new.get(p, p)
            assert k.startswith(p + "-"), (k, p)
            com_new[k] = np_ + k[len(p):]

    # pieces crosswalk and registry
    pxw = rd(os.path.join(HERE, "crosswalk_tract_piece.csv"))
    have = {r["tract_geoid"] for r in pxw}
    for t in sorted(unit_new):
        if t not in have:   # tracts of whole counties now re-cut
            pxw.append({"tract_geoid": t, "county_fips": tu[t]["county_fips"], "piece_id": "", "piece_name": "", "method": "",
                        "source_id": "", "assign": "nested", "pop2020_share": "1.0"})
    for r in pxw:
        t = r["tract_geoid"]
        if t in unit_new:
            r.update(piece_id=unit_new[t], piece_name=newname[unit_new[t]])
            if unit_new[t] != tu[t]["unit_id"] or r["method"] in ("", "whole"):
                r.update(method="district_recut", source_id="districts_1.9.1")
    pxw.sort(key=lambda r: (r["county_fips"], r["piece_id"], r["tract_geoid"]))
    wr(os.path.join(HERE, "crosswalk_tract_piece.csv"), pxw)
    ids_now = {r["piece_id"] for r in pxw}
    regd = {r["piece_id"]: r for r in reg}
    for pid in sorted(set(unit_new.values())):
        tsx = [t for t, v in unit_new.items() if v == pid]
        if pid not in regd:
            at = max(tsx, key=lambda t: tp.get(t, 0))
            reg.append({"piece_id": pid, "county_fips": tu[at]["county_fips"], "anchor_tract": at, "piece_name": newname[pid],
                        "status": "active", "since_version": VERSION, "note": "2.0: a district part of a unit re-cut at the 1.9.1 district lines"})
        else:
            regd[pid]["note"] = (regd[pid]["note"] + "; " if regd[pid]["note"] else "") + "2.0: re-cut at the 1.9.1 district lines"
    for r in reg:
        if r["status"] == "active" and r["piece_id"] not in ids_now:
            r["status"] = "retired"; r["note"] = (r["note"] + "; " if r["note"] else "") + "2.0: retired in the district re-cut"
    reg.sort(key=lambda r: r["piece_id"])
    wr(os.path.join(HERE, "piece_registry.csv"), reg)

    # pieces summary: re-cut pieces from their tracts (components: subarea names)
    psum = rd(os.path.join(HERE, "pieces_summary.csv"))
    cols = list(psum[0])
    keep = [r for r in psum if r["piece_id"] not in set(unit_new.values()) and r["piece_id"] not in {tu[t]["unit_id"] for t in unit_new}]
    t20 = {r["tract_geoid"]: int(r["pop2020"]) for r in rd(os.path.join(HERE, "tract_pop2025_metro.csv"))}
    cname = {r["county_fips"]: r["county"] for r in psum}
    cname.update(NEW_COUNTY)  # whole counties re-cut: not in the 1.9.1 summary
    for pid in sorted(set(unit_new.values())):
        tsx = [t for t, v in unit_new.items() if v == pid]; c = tu[tsx[0]]["county_fips"]
        keep.append({"piece_id": pid, "county_fips": c, "county": cname.get(c, ""), "piece_name": newname[pid],
                     "piece_components": " / ".join(sub_name_list(tsx)[:3]), "method": "district_recut",
                     "pop2020": sum(t20.get(t, 0) for t in tsx), "pop2025_est": round(sum(tp.get(t, 0) for t in tsx))})
    keep.sort(key=lambda r: r["piece_id"])
    wr(os.path.join(HERE, "pieces_summary.csv"), keep, cols)

    # subareas
    rows = rd(os.path.join(HERE, "crosswalk_tract_subarea.csv"))
    for r in rows:
        t = r["tract_geoid"]
        if t in unit_new:
            r["piece_id"] = unit_new[t]; r["subarea_id"] = sub_new.get(r["subarea_id"], r["subarea_id"])
    wr(os.path.join(HERE, "crosswalk_tract_subarea.csv"), rows)
    srows = rd(os.path.join(HERE, "subareas_summary.csv"))
    for r in srows:
        if r["subarea_id"] in sub_new:
            r["piece_id"] = sub_new[r["subarea_id"]].rsplit("-", 1)[0]; r["subarea_id"] = sub_new[r["subarea_id"]]
    srows.sort(key=lambda r: r["subarea_id"])
    wr(os.path.join(HERE, "subareas_summary.csv"), srows)
    sg = json.load(open(os.path.join(HERE, "subareas.geojson")))
    for f in sg["features"]:
        p = f["properties"]
        if p["subarea_id"] in sub_new:
            p["subarea_id"] = sub_new[p["subarea_id"]]; p["piece_id"] = p["subarea_id"].rsplit("-", 1)[0]
            p["piece_name"] = newname.get(p["piece_id"], p.get("piece_name"))
        p["neighbors"] = [sub_new.get(x, x) for x in p.get("neighbors", [])] if isinstance(p.get("neighbors"), list) else p.get("neighbors")
    sg["features"].sort(key=lambda f: f["properties"]["subarea_id"])
    json.dump(sg, open(os.path.join(HERE, "subareas.geojson"), "w"), separators=(",", ":"))
    sn = rd(os.path.join(HERE, "subarea_names.csv"))
    for r in sn:
        r["subarea_id"] = sub_new.get(r["subarea_id"], r["subarea_id"])
    wr(os.path.join(HERE, "subarea_names.csv"), sn)

    # community areas
    crows = rd(os.path.join(HERE, "crosswalk_tract_community.csv"))
    for r in crows:
        t = r["tract_geoid"]
        if t in unit_new:
            r["community_id"] = com_new.get(r["community_id"], r["community_id"]); r["parent_id"] = sub_new.get(r["parent_id"], r["parent_id"])
            r["unit_id"] = unit_new[t]
    crows.sort(key=lambda r: r["tract_geoid"])
    wr(os.path.join(HERE, "crosswalk_tract_community.csv"), crows)
    cs = rd(os.path.join(HERE, "community_areas_summary.csv"))
    for r in cs:
        if r["community_id"] in com_new:
            r["parent_id"] = sub_new.get(r["parent_id"], r["parent_id"]); r["community_id"] = com_new[r["community_id"]]
    cs.sort(key=lambda r: r["community_id"])
    wr(os.path.join(HERE, "community_areas_summary.csv"), cs)
    cg = json.load(open(os.path.join(HERE, "community_areas.geojson")))
    for f in cg["features"]:
        f["properties"]["community_id"] = com_new.get(f["properties"]["community_id"], f["properties"]["community_id"])
    cg["features"].sort(key=lambda f: f["properties"]["community_id"])
    json.dump(cg, open(os.path.join(HERE, "community_areas.geojson"), "w"), separators=(",", ":"))

    # metros: the frozen assignment and the registry's anchor blocks are community IDs
    db = rd(os.path.join(M, "district_blocks.csv"))
    ucom = {r["community_id"]: r["unit_id"] for r in crows}
    for r in db:
        r["block_id"] = com_new.get(r["block_id"], r["block_id"])
        if r["block_id"] in ucom:
            r["unit_id"] = ucom[r["block_id"]]
    db.sort(key=lambda r: r["block_id"])
    wr(os.path.join(M, "district_blocks.csv"), db)
    mreg = rd(os.path.join(M, "metro_registry.csv"))
    for r in mreg:
        r["anchor_unit"] = com_new.get(r["anchor_unit"], r["anchor_unit"])
    wr(os.path.join(M, "metro_registry.csv"), mreg)

    # the ID map, for files keyed by these IDs
    with open(os.path.join(HERE, "recut_map.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["kind", "old_id", "new_id", "pop2025"])
        upop = collections.Counter()
        for t, nu in unit_new.items():
            upop[(tu[t]["unit_id"], nu)] += tp.get(t, 0)
        for (o, n), p in sorted(upop.items()):
            w.writerow(["unit", o, n, round(p)])
        for o, n in sorted(sub_new.items()):
            w.writerow(["subarea", o, n, ""])
        for o, n in sorted(com_new.items()):
            w.writerow(["community", o, n, ""])
    nu = len(set(unit_new.values())); ou = len({tu[t]["unit_id"] for t in unit_new})
    print(f"re-cut: {len(split)} split units ({len(recut_counties)} whole counties) and {ou - len(split)} joined -> {nu} units; "
          f"{sum(1 for b in parts if b in into)} small parts joined; {sum(1 for v in set(unit_new.values()) if v not in pname)} new piece IDs; "
          f"{len(sub_new)} subareas and {len(com_new)} community areas renamed")


if __name__ == "__main__":
    main()
