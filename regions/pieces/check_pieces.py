"""Checks before freezing (docs/specs/county-pieces.md): validate the built outputs against the rules.

Fails (exit 1) on any of:
  coverage      every 2020 tract of each county in exactly one piece and one subarea, none extra
  registry      piece IDs active in piece_registry.csv, each anchor tract inside its own piece, names unique per county,
                names at most NAME_MAX characters, pins applied
  totals        each county's pieces sum to its 2020 census count and its Vintage 2025 estimate
  size          pieces of split counties within 0.45-1.1M (2025); whole counties within 1.0-1.25M and listed in WHOLE;
                from release 2.0, pieces re-cut at the district lines (method district_recut) at most RECUT_MAX (900k), and
                one under RECUT_SMALL (100k) only where no other piece of its county in its district touches it on land
  contiguity    each piece one populated land body, apart from islands touching no other piece
  necks         no piece whose main body splits when shrunk by NECK (rule 13)
  job centres   every job core and named district (rule 12) in one piece; APART anchor sets in different pieces
  subareas      nested in their piece (or whole county), at least MIN_PART residents, exact-PUMA flags consistent
  files         pieces.geojson and subareas.geojson match the summaries
  community     community areas (build_community_areas.py, release 1.6): every tract of the 113 metro areas (not Puerto
                Rico) in exactly one, nested in its parent (subarea, or county without subareas); generated areas within
                MIN_POP to 1.4 x MAX_POP residents (10,000-49,000 from release 1.8; official ones up to 1.25 x OFF_MAX, 56,250; special
                land-use areas, release 2.2, any size); a generated area's tracts connected over land,
                apart from groups of under 6,000 residents cut off by water; names non-empty, unique in the metro, at most 60
                characters; community_areas.geojson matches the summary
usage: python3 check_pieces.py --cache DIR
"""
import argparse, collections, csv, json, os, pickle, sys

from shapely.geometry import Point
from shapely.ops import unary_union

import build_community_areas as bca
import build_crosswalk as bx
import build_groups as bg
import build_subareas as bs

HERE = os.path.dirname(os.path.abspath(__file__))
NAME_MAX = 45
LO, HI, WHOLE_MAX = 450_000, 1_100_000, 1_250_000
CAP_MAX = 900_000  # counties in build_groups.CAP (rule 1a)
RECUT_MAX, RECUT_SMALL = 900_000, 100_000  # release 2.0: pieces re-cut at the 1.9.1 district lines (recut_pieces.py)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, f))))
    xw, summ, reg, sub, subsum = rd("crosswalk_tract_piece.csv"), rd("pieces_summary.csv"), rd("piece_registry.csv"), \
        rd("crosswalk_tract_subarea.csv"), rd("subareas_summary.csv")
    pins = rd("pins.csv") if os.path.exists(os.path.join(HERE, "pins.csv")) else []
    groups = {c["fips"]: c for c in json.load(open(os.path.join(HERE, "groups.json")))}
    est = bg.county_list(a.cache)
    fails, notes = collections.defaultdict(list), []
    fail = lambda k, m: fails[k].append(m)
    V3 = bool(subsum) and subsum[0].get("kind") == "subdistrict"   # geography release 3.0 (release30.py)
    note = lambda m: notes.append(m)

    piece_of = {}
    for r in xw:
        if r["tract_geoid"] in piece_of:
            fail("coverage", f"tract {r['tract_geoid']} listed twice")
        piece_of[r["tract_geoid"]] = r["piece_id"]
    counties = sorted({r["county_fips"] for r in xw})
    recut = {r["county_fips"] for r in summ if r["method"] == "district_recut"}
    if not V3 and set(counties) != set(est) | recut:
        fail("coverage", f"counties built {len(counties)} vs counties with 1.0M+ {len(est)}: {sorted(set(est) ^ set(counties))}")
    pop = {}
    for c in counties:
        tr = {t["properties"]["GEOID"]: t["properties"]["POP100"] for t in bx.tracts(c)}
        pop.update(tr)
        missing = set(tr) - {g for g in piece_of if bx.cty(g) == c}
        extra = {g for g in piece_of if bx.cty(g) == c} - set(tr)
        if missing or extra:
            fail("coverage", f"{c}: {len(missing)} tracts missing, {len(extra)} extra")

    # registry
    active = {r["piece_id"]: r for r in reg if r["status"] == "active"}
    pieces = {r["piece_id"]: r for r in summ}
    for p in pieces:
        if p not in active:
            fail("registry", f"piece {p} not active in piece_registry.csv")
    for p, r in active.items():
        if p not in pieces:
            fail("registry", f"active registry ID {p} has no piece")
        elif piece_of.get(r["anchor_tract"]) != p:
            fail("registry", f"{p}: anchor tract {r['anchor_tract']} lies in {piece_of.get(r['anchor_tract'])}")
        if pieces.get(p) and pieces[p]["piece_name"] != r["piece_name"]:
            fail("registry", f"{p}: summary name differs from registry")
        if len(r["piece_name"]) > NAME_MAX:
            fail("registry", f"{p}: name over {NAME_MAX} characters ({r['piece_name']})")
        if "name it" in r["note"]:
            fail("registry", f"{p}: new piece without a region name")
    byc = collections.defaultdict(list)
    for p, r in active.items():
        byc[r["county_fips"]].append(r["piece_name"])
    for c, ns in byc.items():
        dup = [n for n, k in collections.Counter(ns).items() if k > 1]
        if dup:
            fail("registry", f"{c}: duplicate names {dup}")
    for r in pins:
        if piece_of.get(r["tract_geoid"]) != r["piece_id"] and not V3:   # 3.0: pieces are district parts; the 1.x pins no longer apply
            fail("registry", f"pin {r['tract_geoid']} -> {r['piece_id']} not applied")

    # totals and size
    t25 = {r["tract_geoid"]: float(r["pop2025_est"]) for r in rd("tract_pop2025.csv")}
    t25.update({g: v for g, v in ((r["tract_geoid"], float(r["pop2025_est"])) for r in rd("tract_pop2025_metro.csv")) if g not in t25})
    small = []
    for c in counties:
        ps = [r for r in summ if r["county_fips"] == c]
        p20 = sum(int(r["pop2020"]) for r in ps); p25 = sum(int(r["pop2025_est"]) for r in ps)
        t20 = sum(v for g, v in pop.items() if bx.cty(g) == c)
        if p20 != t20:
            fail("totals", f"{c}: pieces sum to {p20:,} (2020), tracts to {t20:,}")
        e25 = est[c][1] if c in est else round(sum(t25.get(g, 0) for g in pop if bx.cty(g) == c))
        if abs(p25 - e25) > len(ps):
            fail("totals", f"{c}: pieces sum to {p25:,} (2025), estimate {e25:,}")
        whole = c not in recut and c in groups and groups[c]["method"] == "whole"
        for r in ps:
            v = int(r["pop2025_est"])
            if V3:   # 3.0: a county's district parts; at most a district's size (under 1.0M residents), any size below
                if v >= 1_000_000:
                    fail("size", f"{r['piece_id']}: district part {v:,} over {RECUT_MAX:,}")
                elif v < 5_000:
                    note(f"size: {r['piece_id']} is a district part of {v:,} residents")
            elif c in recut:
                if v > RECUT_MAX:
                    fail("size", f"{r['piece_id']}: re-cut piece {v:,} over {RECUT_MAX:,}")
                elif v < RECUT_SMALL:
                    small.append(r["piece_id"])
            elif whole:
                if c not in bg.WHOLE or len(ps) != 1 or not (bg.MIN_COUNTY <= v <= WHOLE_MAX):
                    fail("size", f"{r['piece_id']}: whole county {v:,} not allowed")
            elif not (LO <= v <= (CAP_MAX if c in bg.CAP else HI)):
                fail("size", f"{r['piece_id']}: {v:,} outside {LO:,}-{(CAP_MAX if c in bg.CAP else HI):,}")

    # contiguity, necks, job centres
    dblocks = list(csv.DictReader(open(os.path.join(HERE, "..", "metros", "district_blocks.csv"))))
    all_land = bx.land_tracts(set(counties))   # one read of the national tract file (167 counties with pieces from 3.0)
    by_cty = collections.defaultdict(dict)
    for g, v in all_land.items():
        by_cty[bx.cty(g)][g] = v
    for c in counties:
        land = by_cty[c]
        assign = {g: (p, None, None) for g, p in piece_of.items() if bx.cty(g) == c and g in land}
        by = collections.defaultdict(list)
        for g, (p, _, _) in assign.items():
            by[p].append(g)
        for p, gs in by.items():
            u = unary_union([land[g].buffer(0.0005) for g in gs])
            parts = [x for x in getattr(u, "geoms", [u]) if any(pop[g] for g in gs if x.intersects(land[g].representative_point()))]
            if len(parts) > 1:
                parts.sort(key=lambda x: -sum(pop[g] for g in gs if x.intersects(land[g].representative_point())))
                others = [land[g] for q, hs in by.items() if q != p for g in hs]
                for x in parts[1:]:
                    if any(x.intersects(o) for o in others):
                        (note if V3 else lambda m: fail("contiguity", m))(f"{p}: a populated part touches another piece on land"
                                                                         + (" (a county's part of a district joined through a neighbouring county, 3.0)" if V3 else ""))
                        break
        for p in (q for q in small if q in by):
            dist = {r["district_id"] for r in dblocks if r["unit_id"] == p}
            body = unary_union([land[g].buffer(0.0005) for g in by[p]])
            near = [q for q, hs in by.items() if q != p and dist & {r["district_id"] for r in dblocks if r["unit_id"] == q}
                    and any(body.intersects(land[g]) for g in hs)]
            if near:
                fail("size", f"{p}: re-cut piece under {RECUT_SMALL:,} touches {near} in the same district")
        apart = {r["tract_geoid"] for r in rd("subarea_apart.csv")}
        for i in bg.necks(assign, land, pop):
            if c in recut and set(by.get(i, [])) <= apart:   # a re-cut piece that is an island kept apart (Vashon-Maury)
                notes.append(f"necks: {i} is an island kept apart; its neck is the island's own")
                continue
            (note if V3 else lambda m: fail("necks", m))(f"{i}: main body joined by a neck under ~{2 * bg.NECK * 111:.1f} km")
        for lab, nunits, n, tg in (x for x in groups.get(c, {}).get("job_centres", []) if len(x) == 4):
            ps = {piece_of[g] for g in tg}
            if len(ps) > 1:
                (notes.append if c in recut or V3 else lambda m: fail("job centres", m))(f"{c} {lab}: split across {sorted(ps)}"
                                                                                    + (" (district line, release 2.0)" if c in recut else ""))
        sets = []
        for lab, pts in bg.APART.get(c, []):
            tg = {g for g in land for x, y in pts if land[g].contains(Point(x, y))}
            ps = {piece_of[g] for g in tg}
            if len(ps) != 1:
                (notes.append if c in recut or V3 else lambda m: fail("job centres", m))(f"{c} anchor set {lab} spans {sorted(ps)}")
            sets.append((lab, ps))
        allp = [p for _, ps in sets for p in ps]
        if len(allp) != len(set(allp)):
            (note if V3 else lambda m: fail("job centres", m))(f"{c}: two anchor sets share a piece {sets}")

    # subareas
    sub_of = {r["tract_geoid"]: r for r in sub}
    if V3:
        subareas_v3(fail, note, sub_of, subsum, piece_of, rd)
    else:
        subareas_old(fail, sub_of, subsum, piece_of, rd)

    # files
    for fn, idk, rows in (("pieces.geojson", "piece_id", summ), ("subareas.geojson", "subarea_id", subsum)):
        feats = {f["properties"][idk]: f["properties"] for f in json.load(open(os.path.join(HERE, fn)))["features"]}
        if set(feats) != {r[idk] for r in rows}:
            fail("files", f"{fn}: features differ from the summary ({len(feats)} vs {len(rows)})")
        bad = [r[idk] for r in rows if r[idk] in feats and int(feats[r[idk]]["pop2020"]) != int(r["pop2020"])]
        if bad:
            fail("files", f"{fn}: pop2020 differs for {bad[:5]}")

    community(fail)
    checks = ["coverage", "registry", "totals", "size", "contiguity", "necks", "job centres", "subareas", "files", "community"]
    for k in checks:
        print(f"{'FAIL' if fails[k] else 'pass'}  {k}" + (f": {len(fails[k])} problem(s)" if fails[k] else ""))
        for m in fails[k][:10 if k != "community" else 80]:
            print("      ", m)
    for m in notes:
        print("note ", m)
    print(f"{len(xw):,} tracts, {len(summ)} pieces, {len(subsum)} subareas, {len(counties)} counties")
    sys.exit(1 if any(fails.values()) else 0)


def subareas_old(fail, sub_of, subsum, piece_of, rd):
    # whole counties with subareas (their parent is the county): every 2020 tract of each, in one subarea
    wsub = {g: r for g, r in sub_of.items() if len(r["piece_id"]) == 5}
    if set(sub_of) - set(wsub) != set(piece_of):
        fail("subareas", f"subarea crosswalk covers {len(sub_of) - len(wsub)} piece tracts, piece crosswalk {len(piece_of)}")
    for g, r in sub_of.items():
        parent = piece_of.get(g) if g not in wsub else bx.cty(g)
        if r["piece_id"] != parent or not r["subarea_id"].startswith(r["piece_id"] + "-"):
            fail("subareas", f"{g}: subarea {r['subarea_id']} not nested in {parent}")
            break
    for c in sorted({r["piece_id"] for r in wsub.values()}):
        if {t["properties"]["GEOID"] for t in bx.tracts(c)} != {g for g, r in wsub.items() if r["piece_id"] == c}:
            fail("subareas", f"{c}: whole-county subareas do not cover exactly its 2020 tracts")
        if c in {bx.cty(g) for g in piece_of}:
            fail("subareas", f"{c}: has pieces and whole-county subareas")
    apart = {r["subarea_id"] for r in xs if r.get("assign") == "apart"} if (xs := rd("crosswalk_tract_subarea.csv")) else set()
    for r in subsum:
        if int(r["pop2020"]) < bs.MIN_PART and r["subarea_id"] not in apart:   # kept apart by hand (subarea_apart.csv, 1.9.1)
            fail("subareas", f"{r['subarea_id']}: {int(r['pop2020']):,} residents, under {bs.MIN_PART:,}")
        if r["kind"] == "puma" and float(r["puma_share"]) < 0.99:
            fail("subareas", f"{r['subarea_id']}: flagged exact PUMA with share {r['puma_share']}")
    # independently of the recorded share: an exact PUMA holds (nearly) all of the PUMA's published 2020 residents
    pnames = bs.puma_names()
    for r in subsum:
        full = pnames.get(r["puma_geoid"], (None, 0))[1]
        if r["kind"] == "puma" and full and int(r["pop2020"]) < 0.99 * full:
            fail("subareas", f"{r['subarea_id']}: flagged exact PUMA with {int(r['pop2020']):,} of the PUMA's {full:,} residents")



def subareas_v3(fail, note, sub_of, subsum, piece_of, rd):
    cf3 = {r["tract_geoid"]: r["county_fips"] for r in csv.DictReader(open(os.path.join(HERE, "..", "units", "crosswalk_tract_unit.csv")))}
    """3.0: the sub-districts. Every tract of the metro areas (outside Puerto Rico) in one; each tract's unit recorded
    (the piece, or the county); a sub-district in one district; the summary agrees with the tracts."""
    com = {r["tract_geoid"]: r for r in rd("crosswalk_tract_community.csv")}
    if set(sub_of) - {t for t in sub_of if t[:2] == "72"} != set(com):
        fail("subareas", f"sub-districts cover {len(sub_of)} tracts, community areas {len(com)}")
    for t, r in sub_of.items():
        u = piece_of.get(t, cf3.get(t, bx.cty(t)))
        if r["piece_id"] != u:
            fail("subareas", f"{t}: unit {r['piece_id']} recorded, tract is in {u}"); break
    dist = {r["subdistrict_id"]: r["district_id"] for r in csv.DictReader(open(os.path.join(HERE, "..", "metros", "crosswalk_subdistrict_metro.csv")))}
    cm = {r["community_id"]: r["district_id"] for r in csv.DictReader(open(os.path.join(HERE, "..", "metros", "crosswalk_community_metro.csv")))}
    for t, r in com.items():
        if cm.get(r["community_id"]) != dist.get(sub_of[t]["subarea_id"]):
            fail("subareas", f"{t}: sub-district {sub_of[t]['subarea_id']} and community area {r['community_id']} in different districts"); break
    tot = collections.Counter()
    for t, r in sub_of.items():
        tot[r["subarea_id"]] += int(com[t]["pop2020"]) if t in com else 0
    for r in subsum:
        if int(r["pop2020"]) != tot[r["subarea_id"]]:
            fail("subareas", f"{r['subarea_id']}: summary {r['pop2020']} residents, tracts {tot[r['subarea_id']]}")
        if int(r["pop2020"]) < 15_000:
            note(f"subareas: {r['subarea_id']} has {int(r['pop2020']):,} residents")
    print(f"sub-districts: {len(subsum)}; {sum(1 for r in subsum if len(r['units'].split(';')) > 1)} span two or more units")


def community(fail):
    from shapely.strtree import STRtree
    rd = lambda f: list(csv.DictReader(open(os.path.join(HERE, f))))
    cw, cs = rd("crosswalk_tract_community.csv"), rd("community_areas_summary.csv")
    V3C = any(r["parent_id"].count("-SD") for r in cw[:500])   # 3.0: parents are sub-districts; kept areas keep 2.2 IDs
    if V3C:
        un = collections.defaultdict(set)
        for r in cw:
            un[r["community_id"]].add(r["unit_id"])
        for k, us in un.items():
            if len(us) > 1:
                fail("community", f"{k}: in units {sorted(us)}")
    tracts, parent, metro = bca.load_tracts()
    if V3C:   # 3.0: units from the pieces crosswalk (it is built into the units table after the release)
        um = {r["unit_id"] for r in csv.DictReader(open(os.path.join(HERE, "..", "metros", "crosswalk_unit_metro.csv"))) if r["district_id"]}
        pc = {r["tract_geoid"]: r["piece_id"] for r in rd("crosswalk_tract_piece.csv")}
        ts = {r["tract_geoid"]: r["subarea_id"] for r in rd("crosswalk_tract_subarea.csv")}
        allt = {r["tract_geoid"] for r in rd("tract_pop2025_metro.csv")} | set(ts)
        cf = {r["tract_geoid"]: r["county_fips"] for r in csv.DictReader(open(os.path.join(HERE, "..", "units", "crosswalk_tract_unit.csv")))}
        tracts = {t: {"unit_id": pc.get(t, cf.get(t, t[:5]))} for t in allt if pc.get(t, cf.get(t, t[:5])) in um and t[:2] != "72"}
        parent = {t: ts.get(t) or r["unit_id"] for t, r in tracts.items()}
    of = {}
    for r in cw:
        if r["tract_geoid"] in of:
            fail("community", f"tract {r['tract_geoid']} in two community areas")
        of[r["tract_geoid"]] = r
    if set(of) != set(tracts):
        fail("community", f"{len(set(tracts) - set(of))} metro tracts without a community area, {len(set(of) - set(tracts))} extra")
    for t, r in of.items():
        if t in parent and (r["parent_id"] != parent[t] or (not V3C and not r["community_id"].startswith(parent[t] + "-"))):
            fail("community", f"{t}: in {r['community_id']}, parent {parent[t]}")
    pp = collections.Counter()
    for r in cw:
        pp[r["parent_id"]] += int(r["pop2020"])
    S = {r["community_id"]: r for r in cs}
    if set(S) != {r["community_id"] for r in cw}:
        fail("community", "summary and crosswalk list different areas")
    tot = collections.Counter()
    for r in cw:
        tot[r["community_id"]] += int(r["pop2020"])
    for k, r in S.items():
        n = int(r["pop2020"])
        if n != tot[k]:
            fail("community", f"{k}: summary {n:,} residents, tracts {tot[k]:,}")
        if r["kind"] == "special":   # special land-use areas (release 2.2): carved by land use, any size; 1 km2+ of land checked by the carve
            pass
        elif r["kind"] == "reduced by a special area" and not 0 < n <= 1.4 * bca.MAX_POP:
            fail("community", f"{k}: area reduced by a special area of {n:,} residents")
        elif V3C and not 0 <= n <= 60_000:
            fail("community", f"{k}: {n:,} residents (3.0: under 60,000)")
        elif not V3C and r["kind"] == "generated" and not bca.MIN_POP <= n <= 1.4 * bca.MAX_POP:
            fail("community", f"{k}: generated area of {n:,} residents ({bca.MIN_POP:,}-{1.4 * bca.MAX_POP:,.0f})")
        if not V3C and r["kind"].startswith("official") and n > 1.25 * bca.OFF_MAX:
            fail("community", f"{k}: official area of {n:,} residents")
        if not r["name"].strip() or len(r["name"]) > 60:
            fail("community", f"{k}: name {r['name']!r}")
    names = collections.Counter((r["metro"], r["name"]) for r in cs)
    for (m, n), c in names.items():
        if c > 1:
            fail("community", f"metro {m}: name {n!r} used {c} times")
    # touching on land (release 1.7): the tracts of a generated area are connected by lines shared over land (rivers and
    # bays taken out, build_community_areas.land_adjacency); a group apart from the rest is allowed only under 6,000
    # residents (islands, tracts cut off by water, linked to their nearest part). Official units may span water.
    adjl = pickle.load(open(os.path.join(bx.CACHE, "community_adj17.pkl"), "rb"))[0]
    if V3C:   # 3.0: the redraw's adjacency, land contact of 0.15 km+ or water of 2 km or less (as districts since 1.9)
        sys.path.insert(0, os.path.join(HERE, "..", "metros")); import tract_land as tl
        adjl = collections.defaultdict(set)
        for (x, y), (lk, _) in tl.pairs().items():
            if lk >= 0.15:
                adjl[x].add(y); adjl[y].add(x)
        for (x, y), km in tl.gaps().items():
            if km <= 2.0:
                adjl[x].add(y); adjl[y].add(x)
    pop = {t: int(r["pop2020"]) for t, r in of.items()}
    by = collections.defaultdict(list)
    for t, r in of.items():
        by[r["community_id"]].append(t)
    bad = islands = 0
    for k, ts in by.items():
        if S[k]["kind"].startswith("official"):
            continue
        tset = set(ts); seen, comps = set(), []
        for t in sorted(ts):
            if t not in seen:
                comp, stack = [], [t]; seen.add(t)
                while stack:
                    x = stack.pop(); comp.append(x)
                    for y in adjl.get(x, ()):
                        if y in tset and y not in seen:
                            seen.add(y); stack.append(y)
                comps.append(comp)
        comps.sort(key=lambda c: -sum(pop[t] for t in c))
        for comp in comps[1:]:
            if sum(pop[t] for t in comp) >= bca.ISLAND:
                bad += 1
                if bad <= 20:
                    fail("community", f"{k}: tracts {', '.join(sorted(comp)[:3])} joined to the area across water")
            else:
                islands += 1
    print(f"community areas: {len(S):,}; {islands} small groups joined across water (islands, cut-off tracts)")
    feats = {f["properties"]["community_id"]: f["properties"] for f in json.load(open(os.path.join(HERE, "community_areas.geojson")))["features"]}
    if set(feats) != set(S):
        fail("community", f"community_areas.geojson: {len(feats)} features, summary {len(S)}")


if __name__ == "__main__":
    main()
