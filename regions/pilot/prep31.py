"""Geography release 3.1 (coherence run, docs/specs/geography-pilot.md): release IDs and the installer's inputs.

Reads out31d/final/tracts31.csv and names31.csv (the reviewed candidate) and the installed 3.0 files, and writes
out31r/ in the shape regions/pieces/release30.py reads (PILOT_OUT=out31r):
  geo30_tracts.csv   tract -> county, community area, sub-district, district, sub-metro, with release IDs
  names30.csv        level, id, name, source (community, subdistrict, district, submetro)
  geo30_matches.csv  identity rows (IDs are final already)
  pilot_shape_exceptions.csv   header only (the coherence run records no outlying-town exceptions)
IDs: community areas and sub-metros are unchanged (3.0 IDs). A sub-district or district that kept 90% of a 3.0 area's
activity both ways already carries its 3.0 ID; every other one takes the next number never used in its metro:
sub-districts <cbsa>-SD<nnn> after the highest 3.0 number (numbered by district, then west to east), districts
<cbsa>-D<nn> after the highest in metro_registry.csv (every status; largest first).
usage: python3 prep31.py
"""
import collections, csv, os, re

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
# 3.2 (fix32.py, prep32.py) reuses this with IN_DIR=out32/final, OUT_DIR=out32r, BASE_GEO=out31r/geo30_tracts.csv
F = os.path.join(HERE, os.environ.get("IN_DIR", "out31d/final")); O = os.path.join(HERE, os.environ.get("OUT_DIR", "out31r"))
BASE_GEO = os.path.join(HERE, os.environ.get("BASE_GEO", "out/geo30_tracts.csv"))
KEEP_SRC = os.environ.get("KEEP_SRC", "3.0"); NEW_LABEL = os.environ.get("NEW_LABEL", "3.1 review")


def rd(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    rows = rd(os.path.join(F, "tracts31.csv"))
    nm = {(r["level"], r["id"]): r for r in rd(os.path.join(F, "names31.csv"))}
    g30 = {r["tract_geoid"]: r for r in rd(BASE_GEO)}
    tpop = {r["tract_geoid"]: float(r["pop2025_est"]) for r in rd(os.path.join(R, "pieces", "tract_pop2025_metro.csv"))}
    cn = {r["community_id"]: r for r in rd(os.path.join(R, "pieces", "community_areas_summary.csv"))}
    smn = {r["subregion_id"]: r["name"] for r in rd(os.path.join(R, "metros", "subregions.csv"))}
    smsrc = {}
    p_sm = os.path.join(R, "pilot", os.environ.get("IN_DIR", ""), "submetro_names.csv")   # 3.5: new or renamed sub-metros
    if os.environ.get("IN_DIR") and os.path.exists(p_sm):
        for r in rd(p_sm):
            if smn.get(r["id"]) != r["name"]:
                smn[r["id"]] = r["name"]; smsrc[r["id"]] = os.environ.get("NEW_LABEL", "new")
    reg = rd(os.path.join(R, "metros", "metro_registry.csv"))
    sdmax = collections.Counter()
    for r in g30.values():
        m = re.match(r"(\d{5})-SD(\d+)$", r["subdistrict_id"])
        sdmax[m.group(1)] = max(sdmax[m.group(1)], int(m.group(2)))
    dmax = collections.Counter()
    for r in reg:
        m = re.match(r"(\d{5})-D(\d+)$", r["id"])
        if m:
            dmax[m.group(1)] = max(dmax[m.group(1)], int(m.group(2)))
    pop = collections.Counter(); lon = collections.defaultdict(list)
    for r in rows:
        p = tpop.get(r["tract_geoid"], 0.0)
        pop[("d", r["district_id"])] += p; pop[("sd", r["subdistrict_id"])] += p
        lon[r["subdistrict_id"]].append(float(cn.get(r["community_id"], {}).get("lon") or 0))
    dmap = {}
    for m in sorted({r["cbsa"] for r in rows}):
        new = sorted({r["district_id"] for r in rows if r["cbsa"] == m and "-DM" in r["district_id"]}, key=lambda d: -pop[("d", d)])
        for d in new:
            dmax[m] += 1; dmap[d] = f"{m}-D{dmax[m]:02d}"
    did = lambda d: dmap.get(d, d)
    sdmap = {}
    for m in sorted({r["cbsa"] for r in rows}):
        new = sorted({(did(r["district_id"]), r["subdistrict_id"]) for r in rows if r["cbsa"] == m and "-SDM" in r["subdistrict_id"]},
                     key=lambda x: (x[0], min(lon[x[1]])))
        for _, s in new:
            sdmax[m] += 1; sdmap[s] = f"{m}-SD{sdmax[m]:03d}"
    sid = lambda s: sdmap.get(s, s)
    # empty slivers (as in 3.0's geo30.py): a county's part in a district with no 2025 residents (a water or park community
    # placed by nearness) moves to the sub-district of the touching inhabited tract of its county, else of the county's
    # largest part, so that no atlas unit is empty
    import sys
    sys.path[:0] = [os.path.join(R, "metros"), os.path.join(R, "pieces")]
    import build_crosswalk as bx
    bx.CACHE = os.environ.get("CACHE", "")
    import tract_land as tl
    nbr = collections.defaultdict(set)
    for (x, y), (land, _) in tl.pairs().items():
        nbr[x].add(y); nbr[y].add(x)
    for (x, y), d in tl.gaps().items():
        if d <= 2.0:
            nbr[x].add(y); nbr[y].add(x)
    cur = {r["tract_geoid"]: r for r in rows}
    cty = lambda t: g30[t]["county_fips"]   # Connecticut: planning regions, not the tract code's county
    for _ in range(3):
        part = collections.Counter()
        for t, r in cur.items():
            part[(cty(t), did(r["district_id"]))] += tpop.get(t, 0.0)
        moved = 0
        for t, r in cur.items():
            k = (cty(t), did(r["district_id"]))
            if part[k] > 0:
                continue
            cands = [n for n in nbr[t] if n in cur and cty(n) == cty(t) and part[(cty(n), did(cur[n]["district_id"]))] > 0]
            if not cands:
                big = max((x for x in part if x[0] == cty(t) and part[x] > 0), key=lambda x: part[x], default=None)
                cands = [n for n, q in cur.items() if big and cty(n) == cty(t) and did(q["district_id"]) == big[1]]
            if cands:
                n = max(cands, key=lambda n: tpop.get(n, 0.0))
                c = r["community_id"]
                for q in cur.values():
                    if q["community_id"] == c:
                        q["subdistrict_id"], q["district_id"] = cur[n]["subdistrict_id"], cur[n]["district_id"]
                moved += 1
        if not moved:
            break
        print("empty slivers moved:", moved)
    # frame and contiguity repair (release 3.1): coherence31.py attaches outlying towns to a touching district without
    # checking its sub-metro, which put three sub-districts (Columbia County OR, Wilson County TX, one in the Philadelphia
    # metro) in a district of another sub-metro; such a sub-district moves, whole, to the touching district of its own
    # sub-metro with the fewest residents; then a district's detached part (by land, water under 0.5 km bridged) moves,
    # by whole sub-districts, to the touching district of the same sub-metro with the fewest residents
    strict = collections.defaultdict(set)
    for (x, y), (land, _) in tl.pairs().items():
        if land >= 0.15:
            strict[x].add(y); strict[y].add(x)
    for (x, y), d in tl.gaps().items():
        if d < 0.5:
            strict[x].add(y); strict[y].add(x)
    def comps(nodes, nb):
        nodes = set(nodes); out = []
        while nodes:
            q = [nodes.pop()]; g = set(q)
            while q:
                u = q.pop()
                for v in nb(u) & nodes:
                    nodes.discard(v); g.add(v); q.append(v)
            out.append(g)
        return out
    def regroup():
        D = collections.defaultdict(set); SDt = collections.defaultdict(set)
        for t, r in cur.items():
            D[r["district_id"]].add(t); SDt[r["subdistrict_id"]].add(t)
        return D, SDt
    def move_sd(sd_ts, frame_):
        D, _ = regroup()
        dpop = {d: sum(tpop.get(t, 0.0) for t in ts) for d, ts in D.items()}
        own = cur[next(iter(sd_ts))]["district_id"]
        cand = {cur[n]["district_id"] for t in sd_ts for n in nbr[t] if n in cur and n not in sd_ts
                and cur[n]["subregion_id"] == frame_ and cur[n]["district_id"] != own}
        if not cand:
            return False
        d2 = min(cand, key=lambda d: dpop[d])
        for t in sd_ts:
            cur[t]["district_id"] = d2
        return True
    fixed = 0
    D, SDt = regroup()
    for d, ts in D.items():
        fr = collections.Counter()
        for t in ts:
            fr[cur[t]["subregion_id"]] += tpop.get(t, 0.0) + 0.01
        if len(fr) > 1:
            main = fr.most_common(1)[0][0]
            for sdi in {cur[t]["subdistrict_id"] for t in ts if cur[t]["subregion_id"] != main}:
                fixed += move_sd(SDt[sdi], cur[next(iter(SDt[sdi]))]["subregion_id"])
    for _ in range(3):
        D, SDt = regroup(); moved = 0
        for d, ts in D.items():
            cs = sorted(comps(ts, lambda x: strict[x] & ts), key=lambda c: -sum(tpop.get(t, 0.0) + 0.01 for t in c))
            for c in cs[1:]:
                for sdi in {cur[t]["subdistrict_id"] for t in c}:
                    if SDt[sdi] <= c:
                        moved += move_sd(SDt[sdi], cur[next(iter(SDt[sdi]))]["subregion_id"])
        fixed += moved
        if not moved:
            break
    # fragments smaller than a sub-district: a district's cut-off part (any shared edge, water up to 2 km bridged, as in
    # check_metros.py) of under 15,000 residents moves, by whole community areas, to the touching sub-district of another
    # district in the same sub-metro with the longest contact
    loose = collections.defaultdict(collections.Counter)
    for (x, y), (land, _) in tl.pairs().items():
        loose[x][y] += land + 0.01; loose[y][x] += land + 0.01
    for (x, y), d in tl.gaps().items():
        if d <= 2.0:
            loose[x][y] += 0.01; loose[y][x] += 0.01
    cmoved = 0
    D, SDt = regroup()
    for d, ts in D.items():
        cs = sorted(comps(ts, lambda x: set(loose[x]) & ts), key=lambda c: -sum(tpop.get(t, 0.0) + 0.01 for t in c))
        for c in cs[1:]:
            if sum(tpop.get(t, 0.0) for t in c) >= 15000:
                continue
            contact = collections.Counter()
            for t in c:
                for n, w in loose[t].items():
                    if n in cur and n not in ts and cur[n]["subregion_id"] == cur[t]["subregion_id"]:
                        contact[cur[n]["subdistrict_id"], cur[n]["district_id"]] += w
            if not contact:
                continue
            (s2, d2), _ = contact.most_common(1)[0]
            for cid in {cur[t]["community_id"] for t in c}:
                for q in cur.values():
                    if q["community_id"] == cid:
                        q["subdistrict_id"], q["district_id"] = s2, d2
                cmoved += 1
    print("sub-districts moved by the frame and contiguity repair:", fixed, "; community areas moved off cut-off fragments:", cmoved)
    os.makedirs(O, exist_ok=True)
    with open(os.path.join(O, "geo30_tracts.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["tract_geoid", "cbsa", "county_fips", "community_id", "subdistrict_id", "district_id", "subregion_id"])
        for r in rows:
            q = cur[r["tract_geoid"]]
            w.writerow([r["tract_geoid"], r["cbsa"], g30[r["tract_geoid"]]["county_fips"], r["community_id"], sid(q["subdistrict_id"]), did(q["district_id"]), r["subregion_id"]])
    src = lambda k: "kept" if nm[k]["source"] in (KEEP_SRC,) else nm[k]["source"]
    out = []
    for (lv, i), r in sorted(nm.items()):
        if lv == "community":
            out.append({"level": "community", "id": i, "name": r["name"], "source": src((lv, i))})
        elif lv == "sd":
            out.append({"level": "subdistrict", "id": sid(i), "name": r["name"], "source": "kept" if "-SDM" not in i and r["source"] == KEEP_SRC else NEW_LABEL})
        else:
            out.append({"level": "district", "id": did(i), "name": r["name"], "source": "kept" if "-DM" not in i and r["source"] == KEEP_SRC else NEW_LABEL})
    for s in sorted({r["subregion_id"] for r in rows if r["subregion_id"]}):
        out.append({"level": "submetro", "id": s, "name": smn[s], "source": smsrc.get(s, "kept")})
    with open(os.path.join(O, "names30.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["level", "id", "name", "source"], lineterminator="\n"); w.writeheader(); w.writerows(out)
    with open(os.path.join(O, "geo30_matches.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["level", "work_id", "id", "kept", "share_of_new", "share_of_old"])
    with open(os.path.join(O, "pilot_shape_exceptions.csv"), "w", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerow(["cbsa", "subdistrict", "district", "jur", "act", "km_from_urban"])
    with open(os.path.join(O, "id_map31.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["level", "candidate_id", "release_id"])
        for a, b in sorted(sdmap.items()):
            w.writerow(["subdistrict", a, b])
        for a, b in sorted(dmap.items()):
            w.writerow(["district", a, b])
    print(f"sub-districts: {len({sid(r['subdistrict_id']) for r in rows})} ({len(sdmap)} new IDs); districts: {len({did(r['district_id']) for r in rows})} "
          f"({len(dmap)} new IDs); names {len(out)}")


if __name__ == "__main__":
    main()
