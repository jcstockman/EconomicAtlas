"""Pieces release 2.2: special land-use areas carved out of the community areas (docs/specs/community-areas.md, release
2.2). Large parks and institutional land (airports, bases, campuses, prisons, cemeteries; tract_land_use.csv,
build_land_use.py) become community areas of their own, so their few residents and many jobs no longer blur a
neighbourhood's figures.

  qualifying tracts  the Census Bureau's special land-use tracts (tract numbers 9800-9899: parks, airports, bases,
                     industrial and port land and the like, with few or no residents), and any other tract of 1 km2+ of
                     land with 75%+ of it in parks or institutional land and under 1,000 residents (2020)
  special areas      qualifying tracts connected on land (tract_land.py, LAND_KM+ shared on land) inside one parent
                     (subarea, or county without subareas) and one community area's metro, holding MIN_KM2+ of land.
                     Each takes a new community ID under its parent (the next unused number), kind "special", its land use
                     (the class with most land; "other" for industrial, port and rail land without a landmark) and the
                     name of its largest landmark (special_area_names.csv, by tract: name and land use after a local
                     review, override them)
  the rest           a community area that loses tracts keeps its ID on its largest remaining connected part (by
                     residents); another part of MIN_POP+ residents becomes an area of its own (new ID, the old name with
                     the part's main place), a smaller one joins the touching area of the same parent it shares most
                     boundary with while that stays within 1.4 x MAX_POP, or, where none does, stays with the largest
                     part (under ISLAND residents) or becomes an area of its own (kind "reduced by a special area"); a generated area left under MIN_POP joins the smallest touching area of its parent within
                     the cap, or stays, as kind "reduced by a special area"
Districts and sub-metros are unchanged: every new area lies in its old area's district (regions/metros/district_blocks.csv
gains a row per new area, and loses those of areas that are gone).
Rewrites crosswalk_tract_community.csv, community_areas_summary.csv (new column land_use), community_areas.geojson,
../metros/district_blocks.csv; writes special_map.csv (tract_geoid, old_id, new_id) for files keyed by community IDs.
usage: python3 carve_special_areas.py --cache DIR
"""
import argparse, collections, csv, json, math, os, sys

from shapely.ops import unary_union

import build_community_areas as bca
import build_crosswalk as bx

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, "..", "metros")
sys.path.insert(0, M)
SHARE, MAX_RES, TRACT_KM2, MIN_KM2, LAND_KM, MIN_POP = 0.75, 1_000, 1.0, 1.0, 0.15, 10_000
CLASSES = ["military", "airport", "prison", "campus", "hospital", "cemetery", "civic", "park"]


def rd(p):
    return list(csv.DictReader(open(p)))


def wr(p, rows, cols=None):
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols or list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    import tract_land
    L = {r["tract_geoid"]: r for r in rd(os.path.join(HERE, "tract_land_use.csv"))}
    cw = rd(os.path.join(HERE, "crosswalk_tract_community.csv"))
    tc = {r["tract_geoid"]: r for r in cw}
    summ = rd(os.path.join(HERE, "community_areas_summary.csv"))
    S = {r["community_id"]: r for r in summ}
    if any(r["kind"] == "special" for r in summ):
        raise SystemExit("special areas already carved (community_areas_summary.csv)")
    pop = {t: int(r["pop2020"]) for t, r in tc.items()}
    land = lambda t: int(L[t]["land_m2"]) if t in L else 0
    share = lambda t: int(L[t]["nonres_m2"]) / max(1, land(t)) if t in L else 0.0
    q = {t for t in tc if t[5:7] == "98" or (share(t) >= SHARE and pop[t] < MAX_RES and land(t) >= TRACT_KM2 * 1e6)}
    adj = collections.defaultdict(set)
    for (x, y), (kl, _) in tract_land.pairs().items():
        if kl >= LAND_KM and x in tc and y in tc:
            adj[x].add(y); adj[y].add(x)
    def comps(ts):
        ts = set(ts); out = []
        for s0 in sorted(ts):
            if s0 not in ts:
                continue
            ts.discard(s0); c = {s0}; st = [s0]
            while st:
                x = st.pop()
                for y in sorted(adj[x]):
                    if y in ts:
                        ts.discard(y); c.add(y); st.append(y)
            out.append(c)
        return out
    byp = collections.defaultdict(list)
    for t in sorted(q):
        byp[(tc[t]["parent_id"], tc[t]["metro"])].append(t)
    groups = [c for k in sorted(byp) for c in comps(byp[k]) if sum(land(t) for t in c) >= MIN_KM2 * 1e6]
    curated = {}
    p = os.path.join(HERE, "special_area_names.csv")
    for r in (rd(p) if os.path.exists(p) else []):
        curated[r["tract_geoid"]] = r
    used = collections.defaultdict(set)
    for k in S:
        used[S[k]["parent_id"]].add(int(k.rsplit("-", 1)[1]))
    def new_id(parent):
        n = max(used[parent], default=0) + 1; used[parent].add(n); return f"{parent}-{n:02d}"
    new_of = {}   # tract -> new community id (moved tracts only)
    special = {}  # id -> info
    for c in groups:
        par = tc[next(iter(c))]["parent_id"]; k = new_id(par)
        cls = collections.Counter()
        for t in c:
            for x in CLASSES:
                cls[x] += int(L[t][f"{x}_m2"]) if t in L else 0
        lu = cls.most_common(1)[0][0] if cls and cls.most_common(1)[0][1] > 0.25 * sum(land(t) for t in c) else "other"
        big = max(c, key=lambda t: (int(L[t]["nonres_m2"]) if t in L else 0, land(t), t))
        cur_ = next((curated[t] for t in sorted(c, key=lambda t: (t != big, t)) if t in curated), {})
        nm = cur_.get("name") or (L[big]["top_name"] if big in L else "")
        lu = cur_.get("land_use") or lu
        old = collections.Counter(tc[t]["community_id"] for t in c).most_common(1)[0][0]
        if not nm:
            nm = f"{S[old]['name']} ({ {'other': 'industrial and port land'}.get(lu, lu)})"
        special[k] = {"g": sorted(c), "parent": par, "land_use": lu, "name": nm, "old": old, "metro": tc[big]["metro"], "big": big,
                      "rule": "special: curated" if cur_ else "special: landmark" if L.get(big, {}).get("top_name") else "special: area"}
        for t in c:
            new_of[t] = k
    # the rest of each area touched
    byc = collections.defaultdict(list)
    for t, r in tc.items():
        byc[r["community_id"]].append(t)
    gone, parts_new, merged, stuck, reduced = [], {}, 0, 0, set()
    CAP = 1.4 * bca.MAX_POP
    cpop = collections.Counter()
    for t, r in tc.items():
        cpop[new_of.get(t, r["community_id"])] += pop[t]
    def move(ts, to):
        for t in ts:
            cpop[new_of.get(t, tc[t]["community_id"])] -= pop[t]; new_of[t] = to; cpop[to] += pop[t]
    def touching(ts, k):
        nb = collections.Counter()
        for t in ts:
            for y in adj[t]:
                cy = new_of.get(y, tc[y]["community_id"])
                if y not in ts and cy != k and cy not in special and tc[y]["parent_id"] == S[k]["parent_id"]:
                    nb[cy] += 1
        return nb
    touched = sorted({tc[t]["community_id"] for t in new_of})
    for k in touched:
        rem = [t for t in byc[k] if t not in new_of]
        if not rem:
            gone.append(k); continue
        cs = sorted(comps(rem), key=lambda c: (-sum(pop[t] for t in c), min(c)))
        for c in cs[1:]:
            P = sum(pop[t] for t in c)
            if P >= MIN_POP:
                nk = new_id(S[k]["parent_id"]); plc = collections.Counter(tc[t]["place"] for t in c).most_common(1)[0][0]
                parts_new[nk] = {"g": sorted(c), "from": k, "name": f"{S[k]['name']} ({plc})" if plc else f"{S[k]['name']} (part)"}
                for t in c:
                    new_of[t] = nk
                continue
            nb = [(n, x) for x, n in touching(c, k).items() if cpop[x] + P <= CAP]
            if nb:
                to = max(nb)[1]; merged += 1; move(c, to)
            elif P >= bca.ISLAND:   # too large to ride along cut off: an area of its own, kind "reduced by a special area"
                nk = new_id(S[k]["parent_id"]); plc = collections.Counter(tc[t]["place"] for t in c).most_common(1)[0][0]
                parts_new[nk] = {"g": sorted(c), "from": k, "name": f"{S[k]['name']} ({plc})" if plc else f"{S[k]['name']} (part)", "reduced": True}
                for t in c:
                    new_of[t] = nk
                cpop[k] -= P; cpop[nk] += P
            else:
                stuck += 1
    # an area left under MIN_POP joins the smallest touching area of its parent that stays within the cap, or stays as it is
    # (kind "reduced by a special area")
    for k in touched:
        if k in gone or S[k]["kind"] != "generated" or cpop[k] >= MIN_POP:
            continue
        ts = {t for t in byc[k] if new_of.get(t, k) == k}
        nb = [(cpop[x], x) for x in touching(ts, k) if cpop[x] + cpop[k] <= CAP and S.get(x, {}).get("kind") in ("generated", None)]
        if nb:
            move(ts, min(nb)[1]); gone.append(k); merged += 1
        else:
            reduced.add(k)
    # rewrite the crosswalk
    moves = []
    for r in cw:
        t = r["tract_geoid"]
        if t in new_of and new_of[t] != r["community_id"]:
            moves.append({"tract_geoid": t, "old_id": r["community_id"], "new_id": new_of[t]})
            r["community_id"] = new_of[t]
    wr(os.path.join(HERE, "crosswalk_tract_community.csv"), sorted(cw, key=lambda r: r["tract_geoid"]))
    wr(os.path.join(HERE, "special_map.csv"), moves)
    mem = collections.defaultdict(list)
    for r in cw:
        mem[r["community_id"]].append(r["tract_geoid"])
    geo = bx.land_tracts(sorted({bx.cty(t) for t in tc}))
    cols = list(summ[0]) + ["land_use"]
    out = {}
    for r in summ:
        if r["community_id"] in gone:
            continue
        out[r["community_id"]] = dict(r, land_use="")
    def fill(k, base, name, rule, kind, lu):
        g = mem[k]; poly = unary_union([geo[t] for t in g if t in geo])
        cen = poly.representative_point() if not poly.is_empty else None
        pr = poly.area * (111.32 ** 2) * math.cos(math.radians(cen.y)) if cen else 0
        out[k] = dict(base, community_id=k, name=name, name_rule=rule, kind=kind, official_set="", official_units="",
                      pop2020=sum(pop[t] for t in g), tracts=len(g), parts=len(getattr(poly, "geoms", [poly])), polsby_popper="", het="",
                      water_links=0, lat=round(cen.y, 5) if cen else "", lon=round(cen.x, 5) if cen else "", land_use=lu,
                      places="; ".join(f"{x}" for x, _ in collections.Counter(tc[t]["place"] for t in g if tc[t]["place"]).most_common(3)))
    for k, s in special.items():
        fill(k, S[s["old"]], s["name"], s["rule"], "special", s["land_use"])
    for k, s in parts_new.items():
        fill(k, S[s["from"]], s["name"], "split by a special area", "reduced by a special area" if s.get("reduced") else S[s["from"]]["kind"], "")
    changed = {m["old_id"] for m in moves} | {m["new_id"] for m in moves}
    for k in sorted(changed - set(special) - set(parts_new) - set(gone)):
        g = mem[k]; out[k]["pop2020"] = sum(pop[t] for t in g); out[k]["tracts"] = len(g)
        if k in reduced:
            out[k]["kind"] = "reduced by a special area"
    rows = sorted(out.values(), key=lambda r: r["community_id"])
    wr(os.path.join(HERE, "community_areas_summary.csv"), rows, cols)
    gj = json.load(open(os.path.join(HERE, "community_areas.geojson")))
    feats = [f for f in gj["features"] if f["properties"]["community_id"] not in changed and f["properties"]["community_id"] not in gone]
    for k in sorted(changed - set(gone)):
        poly = unary_union([geo[t] for t in mem[k] if t in geo])
        feats.append({"type": "Feature", "properties": {"community_id": k, "name": out[k]["name"], "pop2020": out[k]["pop2020"]},
                      "geometry": json.loads(json.dumps(poly.simplify(0.0002, preserve_topology=True).__geo_interface__), parse_float=lambda x: round(float(x), 5))})
    feats.sort(key=lambda f: f["properties"]["community_id"])
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(HERE, "community_areas.geojson"), "w"), separators=(",", ":"))
    # districts: each new area in the district (and sub-metro) of the area it came from
    db = rd(os.path.join(M, "district_blocks.csv")); dbk = {r["block_id"]: r for r in db}
    src = {k: s["old"] for k, s in special.items()}; src.update({k: s["from"] for k, s in parts_new.items()})
    db = [r for r in db if r["block_id"] not in gone]
    for k, o in sorted(src.items()):
        b = dict(dbk[o]); b["block_id"] = k; db.append(b)
    db.sort(key=lambda r: r["block_id"])
    wr(os.path.join(M, "district_blocks.csv"), db)
    # registry anchors on an area that is gone follow its tracts
    to = {}
    for k in gone:
        c = collections.Counter(m["new_id"] for m in moves if m["old_id"] == k)
        to[k] = c.most_common(1)[0][0] if c else ""
    mreg = rd(os.path.join(M, "metro_registry.csv"))
    for r in mreg:
        if r["anchor_unit"] in to and to[r["anchor_unit"]]:
            r["anchor_unit"] = to[r["anchor_unit"]]
    wr(os.path.join(M, "metro_registry.csv"), mreg)
    lu = collections.Counter(s["land_use"] for s in special.values())
    print(f"special areas: {len(special)} from {sum(len(s['g']) for s in special.values())} tracts "
          f"({sum(pop[t] for s in special.values() for t in s['g']):,} residents); land use {dict(lu.most_common())}; areas emptied {len(gone)}, "
          f"parts made areas {len(parts_new)}, parts merged {merged}, left with their area {stuck}, reduced {len(reduced)}; tracts moved {len(moves)}")


if __name__ == "__main__":
    main()
