"""Redrawn districts (geography release 1.9.1; docs/specs/subregions-districts.md): in every CBSA outside Puerto Rico (and
any where build_metros.py leaves a district of SPLIT_AT, 0.95M, or more) the districts are drawn again from smaller blocks,
and the subregions regrouped from the new districts. Release 1.9.1: districts down to PART_MIN (250k, was 350k), drawn
from whole subareas wherever that fits the limits (subareas first, below), so districts nest the subareas; a rebuild that
changes the rules runs with REDRAW_FRESH=1 (draws afresh, the frozen file still naming today's areas for the IDs). Run by build_metros.py after it writes its
unit-level results; it rewrites them in place.

Blocks: the community areas (regions/pieces/community_areas.geojson, 10-35k; official neighbourhoods to 45k). Their 2025
populations are the atlas indicators': tract 2025 estimates summed and rounded by largest remainder within the parent
subarea (itself the unit's estimate shared among its subareas the same way) or unit, so figures here and in the indicator
tables agree. Puerto Rico (no community areas) keeps its release 1.8 districts on subareas or whole units.
Frozen assignment: district_blocks.csv (block -> district, subregion; read from next to this script, written with the
other outputs) holds the released districts. A CBSA it covers keeps them: only the repair pass below runs, moving
single boundary blocks until every district is within the limits. A CBSA it does not cover is drawn afresh:
Local coherence first (review of 2026-12-07): blocks touch where their tracts share a boundary (tract_land.py: on land, or
across water); they are joined on land where the shared boundary has 0.15 km+ of land or the water between them is under
WIDE_KM (0.5 km: a bridged river); parks, islands and water tracts do not join land. Coherent parts: blocks joined on land
within one state; a part under REG_MIN (200k) joins the touching part it shares most commuting with.
Districts: k = max(districts today, ceil(pop / PART_MAX), round(pop / PART_AIM)) shared among the parts (each part
max(1, ceil(pop / PART_MAX), round(pop / PART_AIM)), any left over to the part whose districts stay largest, if they stay
PART_MIN or more); a part with one district is one district (a part of REG_MIN up to PART_MIN is the exception to the
floor); in the others k contiguous groups, each PART_MIN-PART_MAX (0.25-0.9M), first of whole subareas (or whole units
without subareas), and only where no such grouping fits the limits of community areas, from restarts of
population-weighted k-means on block centres (made contiguous), each improved by moving single boundary blocks while the
objective rises, then repaired (any group still outside the limits takes or gives single boundary blocks, the best-scoring
move first):
    J = commuting kept inside the groups (share of the CBSA's two-way LODES flows between its blocks)
        - C_BAL x imbalance - W_CMP x mean isoperimetric excess - C_UNIT x extra (unit, group) pairs
        - C_SUB x extra (subarea, group) pairs - C_STATE x extra (state, group) pairs
        - C_WATER x share of each group's residents off its largest land-joined part (summed) - a size penalty
Subregions (release 2.1): natural sub-metros, the districts grouped as subregion_plan.csv lists (curated unions of two or
more districts: boroughs, counties, valleys), wherever the CBSA's districts are frozen. Otherwise (before 2.1, or a
CBSA without a plan): the new districts grouped by the same method into round(pop / 1.8M) (2+) groups of
1-3M, with the compactness term bounded (1 - Polsby-Popper) and weighted more, and the state and water terms on the
districts' touching and land pairs.
A unit can lie in more than one district ("split"): crosswalk_unit_metro.csv gives it the district and subregion holding
most of its people and split=True; crosswalk_subarea_metro.csv places each subarea of a split unit the same way (split=True
when it is itself divided); crosswalk_community_metro.csv places every community area.

IDs (metro_registry.csv, column basis=communities; blocks for Puerto Rico): a new district or subregion keeps the ID of a
current one it matches (90%+ of the 2025 tract-estimate population of each in the other), else takes the next free number
in its CBSA; IDs not kept are marked "redrawn". On later rebuilds an ID drawn on today's blocks follows its anchor block
(the group's largest).
Names: metro_names.csv by ID; the automatic name is the two largest blocks'.
Writes (into the output directory) district_blocks.csv, crosswalk_subarea_metro.csv and crosswalk_community_metro.csv
besides the files it rewrites.

usage: python3 redraw_districts.py --cache DIR [--out DIR]   (normally run by build_metros.py)
"""
import argparse, collections, copy, csv, gzip, hashlib, json, math, os, pickle, random, sys, zlib

import numpy as np
import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

SPLIT_AT = 950_000
PART_AIM, PART_MIN, PART_MAX = 650_000, 250_000, 900_000   # floor 350k until release 1.9.1
SUB_AIM, SUB_MIN, SUB_MAX = 1_800_000, 1_000_000, 3_000_000
W_BAL, W_UNIT, W_CMP = 0.6, 0.08, 0.06          # districts
SUB_W_BAL, SUB_W_CMP = 1.0, 1.0                  # subregions (compactness bounded)
RESTARTS, SUB_RESTARTS = 60, 300
W_SIZE = 10.0                                    # size penalty per typical group size outside the limits
KEEP_ID = 0.9
VERSION = "1.9.1"
# release 1.9 (local coherence): districts from community areas, coherent parts first (land within one state; water of
# WIDE_KM or more divides), each part under REG_MIN joined to the touching part it shares most commuting with; a part of
# REG_MIN up to PART_MIN stands as one district
WIDE_KM, REG_MIN, BRIDGE_KM = 0.5, 200_000, 2.0
C_BAL, C_UNIT, C_SUB, C_STATE, C_WATER = 0.2, 0.15, 0.5, 0.3, 1.0   # subarea term 0.05 until 1.9.1
COUNTY_PARTS = 1   # counties of PART_MIN+ drawn on their own (1) or not (0)
C_SUB_STATE = 1.0   # subregions: a state line weighs as much as a group's residents all across wide water
for _k in [k for k in os.environ.get("REDRAW_SET", "").split(",") if k]:   # trials: NAME=VALUE overrides
    globals()[_k.split("=")[0]] = type(globals()[_k.split("=")[0]])(_k.split("=")[1])
PR = {"41980", "72999"}   # Puerto Rico (build_metros.PR_SAN_JUAN, PR_REST): no community areas; keeps its 1.8 districts


def redraw_cbsas(rows):
    """CBSAs whose districts are drawn here: a unit-built district of SPLIT_AT or more, or (release 1.9) two or more
    districts outside Puerto Rico. rows: dicts with cbsa and pop2025, one per unit-built district"""
    return {r["cbsa"] for r in rows if int(r["pop2025"]) >= SPLIT_AT} | {r["cbsa"] for r in rows if r["cbsa"] not in PR}   # 1.9.1: every metro


def load_plan():
    """subregion_plan.csv (release 2.1): natural sub-metros as curated unions of districts: {cbsa: {district: key}}, names"""
    plan, names = collections.defaultdict(dict), {}
    p = os.path.join(HERE, "subregion_plan.csv")
    for r in (csv.DictReader(open(p)) if os.path.exists(p) else []):
        plan[r["cbsa"]][r["district_id"]] = r["submetro"]; names[(r["cbsa"], r["submetro"])] = r["name"]
    return plan, names


def run(out, cache):
    PLAN, PNAME = load_plan()
    import build_metros as bm
    rd = lambda f: list(csv.DictReader(open(os.path.join(out, f))))
    D0, S0, XW = rd("districts.csv"), rd("subregions.csv"), rd("crosswalk_unit_metro.csv")
    registry = rd("metro_registry.csv")
    for r in registry:
        r.setdefault("basis", "units"); r["basis"] = r["basis"] or "units"
    RC = redraw_cbsas(D0)
    if not RC:
        return
    CC = RC - PR   # drawn from community areas
    title = {r["cbsa"]: r["cbsa_title"] for r in D0}
    ufeat = {f["properties"]["unit_id"]: f for f in json.load(open(os.path.join(out, "metro_units.geojson")))["features"]}
    upop = {r["unit_id"]: int(r["pop2025"]) for r in XW}
    xw_of = {r["unit_id"]: r for r in XW}
    SA = [f for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]]
    by_unit = collections.defaultdict(list)
    for f in SA:
        by_unit[f["properties"]["piece_id"]].append(f)

    # subarea 2025 populations as the atlas indicators have them: the tract 2025 estimates summed, scaled to the unit's
    # 2025 estimate and rounded by largest remainder (regions/atlas/build_indicators.py)
    import build_tract_estimates as te
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv"))) if r["subarea_id"]}
    tre, s25 = te.load(), collections.Counter()
    for t, s in t_sa.items():
        if t in tre:
            s25[s] += tre[t][3]

    def lr(tot, raw):   # largest remainder: {key: share of raw} scaled to the integer tot
        ks = sorted(raw); rs = sum(raw.values()) or 1
        x = {k: raw[k] * tot / rs for k in ks}; al = {k: int(x[k]) for k in ks}
        for k in sorted(ks, key=lambda k: -(x[k] - al[k]))[:tot - sum(al.values())]:
            al[k] += 1
        return al

    def sub_pops(u, ss):
        return lr(upop[u], {sa: s25[sa] for sa in ss})
    spop = {}
    for u, fs in by_unit.items():
        if u in upop:
            spop.update(sub_pops(u, [f["properties"]["subarea_id"] for f in fs]))

    # blocks. Community areas (regions/pieces/community_areas.geojson) in CC: 2025 populations from the tract estimates
    # (tract_pop2025_metro.csv) rounded by largest remainder within their parent subarea or unit, as the atlas
    # indicators have them. Puerto Rico: subareas, or whole units.
    tcom = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_community.csv")))}
    trm = {r["tract_geoid"]: float(r["pop2025_est"]) for r in csv.DictReader(open(os.path.join(R, "pieces", "tract_pop2025_metro.csv")))}
    cfeat = {f["properties"]["community_id"]: f for f in json.load(open(os.path.join(R, "pieces", "community_areas.geojson")))["features"]}
    c25, cpar = collections.Counter(), collections.defaultdict(set)
    for t, r in tcom.items():
        if xw_of.get(r["unit_id"], {}).get("cbsa") in CC:
            c25[r["community_id"]] += trm[t]; cpar[r["parent_id"]].add(r["community_id"])
    cinfo = {r["community_id"]: r for r in tcom.values()}
    blk = {}
    for p, ks in cpar.items():
        al = lr(spop[p] if p in spop else upop[p], {k: c25[k] for k in ks})
        for k in ks:
            u = cinfo[k]["unit_id"]
            blk[k] = {"cbsa": xw_of[u]["cbsa"], "unit": u, "cty": u[:5], "sub": p, "pop": al[k], "geom": shapely.make_valid(shape(cfeat[k]["geometry"])),
                      "name": cfeat[k]["properties"]["name"]}
    miss = [u for u, r in xw_of.items() if r["cbsa"] in CC and not any(True for k in cpar.get(u, ())) and u not in by_unit]
    assert not miss, f"units of redrawn CBSAs without community areas: {miss[:5]}"
    for u, r in xw_of.items():
        if r["cbsa"] not in RC - CC:
            continue
        base = {"cbsa": r["cbsa"], "unit": u}
        if by_unit.get(u):
            for f in by_unit[u]:
                s = f["properties"]["subarea_id"]
                blk[s] = dict(base, sub=s, pop=spop[s], geom=shapely.make_valid(shape(f["geometry"])), name=f["properties"]["name"])
        else:
            blk[u] = dict(base, sub=u, pop=upop[u], geom=shapely.make_valid(shape(ufeat[u]["geometry"])), name=ufeat[u]["properties"]["name"])
    for c in RC:
        bp = sum(v["pop"] for v in blk.values() if v["cbsa"] == c); up = sum(upop[u] for u, r in xw_of.items() if r["cbsa"] == c)
        assert bp == up, (c, bp, up)
    from pyproj import Transformer
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
    for b in blk.values():
        b["g5070"] = shapely.make_valid(shapely.transform(b["geom"], lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1]))))

    # tracts -> blocks; LODES residents -> jobs between blocks of one CBSA, and residents' jobs by home block
    t_b = {}
    for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))):
        t = r["tract_geoid"]; s = t_sa.get(t); k = tcom.get(t, {}).get("community_id")
        b = k if k in blk else s if s in blk else r["unit_id"] if r["unit_id"] in blk else None
        if b:
            t_b[t] = b
    sts = sorted({u["unit_id"][:2] for u in XW} - bm.ACS_FLOW_STATES)
    ods = [bm.od_file(bm.ABBR[s2], part) for s2 in sts for part in ("main", "aux")]
    fkey = hashlib.md5(json.dumps([os.path.basename(p) for p, _ in ods] + [os.path.getsize(p) for p, _ in ods] + sorted(t_b.items())).encode()).hexdigest()
    fcache = os.path.join(cache, f"metro_redraw_flows_{fkey}.pkl")
    if os.path.exists(fcache):
        flows, jobs_of = pickle.load(open(fcache, "rb"))
    else:
        flows, jobs_of = collections.Counter(), collections.Counter()
        for p, yr in ods:
            with gzip.open(p, "rt") as fh:
                rr = csv.reader(fh); next(rr)
                for w, h, n, *_ in rr:
                    bh = t_b.get(h[:11])
                    if bh:
                        jobs_of[bh] += int(n); bw = t_b.get(w[:11])
                        if bw and blk[bw]["cbsa"] == blk[bh]["cbsa"]:
                            flows[(bh, bw)] += int(n)
            print("  redraw OD", os.path.basename(p), flush=True)
        pickle.dump((flows, jobs_of), open(fcache, "wb"))
    two = collections.Counter()   # two-way flows between different blocks
    for (h, w), n in flows.items():
        if h != w:
            two[tuple(sorted((h, w)))] += n

    # local coherence (release 1.9): community blocks' adjacency from tract boundaries (tract_land.py), touching on land or
    # across water (touch: shared boundary in metres), and the land graph: pairs touching on land or across a river
    # narrower than WIDE_KM; parks, islands and water tracts (98xx, 99xx) do not join land
    import tract_land as tl
    touch, landg = collections.defaultdict(dict), collections.defaultdict(set)
    gp = tl.gaps()
    for (t, u), (lk, tk) in tl.pairs().items():
        x, y = t_b.get(t), t_b.get(u)
        if x and y and x != y and blk[x]["cbsa"] == blk[y]["cbsa"] and blk[x]["cbsa"] in CC:
            touch[x][y] = touch[y].get(x, 0.0) + tk * 1000; touch[y][x] = touch[x][y]
            if tl.special(t) or tl.special(u):
                continue
            if lk >= 0.15 or gp.get((t, u), 9.0) < WIDE_KM:
                landg[x].add(y); landg[y].add(x)
    # across wider water (the Narrows, bays): community blocks of one CBSA within BRIDGE_KM of each other that share no tract
    # boundary also touch (bridges, ferries); never on land
    cb = sorted(b for b in blk if blk[b]["cbsa"] in CC); cg = [blk[b]["g5070"] for b in cb]; tree = shapely.STRtree(cg)
    for i, b in enumerate(cb):
        for j in tree.query(cg[i], predicate="dwithin", distance=BRIDGE_KM * 1000):
            y = cb[j]
            if j > i and blk[y]["cbsa"] == blk[b]["cbsa"] and y not in touch[b]:
                touch[b][y] = touch[y][b] = 100.0
    def subarea_first(bs, k_, seed):
        """districts of the part bs (community blocks) drawn from coarse blocks, one per parent (subarea or unit), when
        every district then lies within the limits; their community lists, else None"""
        by_p = collections.defaultdict(list)
        for b in bs:
            by_p[blk[b]["sub"]].append(b)
        if len(by_p) < k_:
            return None
        cb_ = {}
        for p_, ms in by_p.items():
            u = blk[ms[0]]["unit"]
            cb_[p_] = {"cbsa": blk[ms[0]]["cbsa"], "unit": u, "cty": u[:5], "sub": p_, "pop": sum(blk[m]["pop"] for m in ms),
                       "geom": unary_union([blk[m]["geom"] for m in ms]), "g5070": unary_union([blk[m]["g5070"] for m in ms]),
                       "name": max(ms, key=lambda m: blk[m]["pop"])}
        par = {b: blk[b]["sub"] for b in bs}
        F2, A2, L2 = collections.Counter(), collections.defaultdict(dict), collections.defaultdict(set)
        for (a_, b_), v in two.items():
            if a_ in par and b_ in par and par[a_] != par[b_]:
                F2[tuple(sorted((par[a_], par[b_])))] += v
        for a_ in bs:
            for b_, L in touch.get(a_, {}).items():
                if b_ in par and par[a_] != par[b_]:
                    A2[par[a_]][par[b_]] = A2[par[a_]].get(par[b_], 0.0) + L
                    if b_ in landg[a_]:
                        L2[par[a_]].add(par[b_])
        try:
            gg, _ = redistrict(sorted(cb_), k_, cb_, dict(F2), seed=seed, w=W_C, adj=A2, land=L2, ws=C_STATE, ww=C_WATER)
        except SystemExit:
            return None
        if not all(PART_MIN <= sum(cb_[p_]["pop"] for p_ in g_) <= PART_MAX for g_ in gg):
            return None
        return [[m for p_ in g_ for m in by_p[p_]] for g_ in gg]

    def nearest(x, groups):   # the group holding the block nearest to x (touching none: across wide water)
        gx = unary_union([blk[b]["g5070"] for b in x])
        return min(groups, key=lambda y: min(gx.distance(blk[b]["g5070"]) for b in y))
    st_ = lambda b: str(blk[b]["unit"])[:2]
    coh = lambda c: {"adj": touch, "land": landg, "ws": C_STATE, "ww": C_WATER} if c in CC else {}

    def work_inside(bs):
        bs = set(bs); tot = sum(jobs_of[b] for b in bs)
        return round(sum(n for (h, w), n in flows.items() if h in bs and w in bs) / tot, 4) if tot else None

    # districts: from the frozen assignment (district_blocks.csv, read from next to this script) where it covers the CBSA's
    # blocks, only repaired to the limits; drawn afresh otherwise
    fp = os.path.join(HERE, "district_blocks.csv")
    frozen = {r["block_id"]: r for r in csv.DictReader(open(fp))} if os.path.exists(fp) else {}
    FRESH = os.environ.get("REDRAW_FRESH") == "1"   # a release that changes the rules: draw afresh (the frozen file still names today's areas for the IDs)
    groups, fsub, FZ = {}, {}, set()   # cbsa -> list of block lists; block -> frozen subregion; frozen CBSAs
    W_C = (C_BAL, C_UNIT, W_CMP, C_SUB)
    TEST = set(filter(None, os.environ.get("REDRAW_TEST", "").split(",")))
    for c in sorted(RC & TEST if TEST else RC):
        bs = sorted(b for b in blk if blk[b]["cbsa"] == c); P = sum(blk[b]["pop"] for b in bs)
        n0 = sum(1 for r in D0 if r["cbsa"] == c); seed = zlib.crc32(c.encode()) % 1000
        if not (FRESH and c in CC) and all(b in frozen and frozen[b]["cbsa"] == c for b in bs) and len(bs) == sum(1 for r in frozen.values() if r["cbsa"] == c):
            init = {b: frozen[b]["district_id"] for b in bs}; fsub.update({b: frozen[b]["subregion_id"] for b in bs}); FZ.add(c)
            gp = collections.Counter()
            for b in bs:
                gp[init[b]] += blk[b]["pop"]
            lo_ = min(PART_MIN, min(gp.values())) if c in CC and min(gp.values()) >= REG_MIN else PART_MIN   # a frozen part kept whole
            g, info = redistrict(bs, len(set(init.values())), blk, two, init=init, lo=lo_, **({"w": W_C, **coh(c)} if c in CC else {}))
        elif c in CC:
            # coherent parts: blocks joined on land within one state; parts under REG_MIN join the touching part they share
            # most commuting with; the CBSA's districts, k = max(districts today, ceil(pop / PART_MAX), round(pop / PART_AIM)),
            # shared among the parts (each its own share, then any left to the part with the largest districts that stay
            # PART_MIN or more)
            sg = {b: {y for y in landg[b] if y in blk and blk[y]["cbsa"] == c and st_(y) == st_(b)} for b in bs}
            parts = [set(x) for x in components(bs, sg)]
            ppop = lambda x: sum(blk[b]["pop"] for b in x)
            while len(parts) > 1:
                small = [x for x in parts if ppop(x) < REG_MIN]
                if not small:
                    break
                x = min(small, key=ppop); parts.remove(x)
                nbr = [y for y in parts if any(z in y for b in x for z in touch.get(b, {}))]
                fl = lambda y: sum(two.get(tuple(sorted((a_, b_))), 0) for a_ in x for b_ in touch.get(a_, {}) if b_ in y)
                y = max(nbr, key=lambda y: (fl(y), ppop(y))) if nbr else nearest(x, parts); y |= x
            if COUNTY_PARTS:   # within each part: a county of PART_MIN+ on its own; smaller counties together, joined on land;
                cp_ = []           # a group of them under PART_MIN joins the touching group it shares most commuting with
                for x in parts:
                    cpop = collections.Counter()
                    for b in x:
                        cpop[blk[b]["cty"]] += blk[b]["pop"]
                    big = collections.defaultdict(set)
                    for b in x:
                        if cpop[blk[b]["cty"]] >= PART_MIN:
                            big[blk[b]["cty"]].add(b)
                    sm = sorted(b for b in x if cpop[blk[b]["cty"]] < PART_MIN)
                    sub_ = [set(y) for y in components(sm, {b: sg[b] & set(sm) for b in sm})]
                    for ys in big.values():   # a county's pieces apart from its main one (exclaves: Brookline) are small groups
                        cs = sorted(components(ys, {b: set(touch.get(b, {})) & ys for b in ys}), key=lambda y: -ppop(y))
                        sub_ += [set(y) for y in cs]
                    while len(sub_) > 1:
                        small = [y for y in sub_ if ppop(y) < PART_MIN]
                        if not small:
                            break
                        y = min(small, key=ppop); sub_.remove(y)
                        nbr = [z for z in sub_ if any(t in z for b in y for t in touch.get(b, {}))]
                        fl = lambda z: sum(two.get(tuple(sorted((a_, b_))), 0) for a_ in y for b_ in touch.get(a_, {}) if b_ in z)
                        z = max(nbr, key=lambda z: (fl(z), ppop(z))) if nbr else nearest(y, sub_); z |= y
                    cp_ += sub_
                parts = cp_
            parts.sort(key=lambda x: (-ppop(x), min(x)))
            kk = [max(1, math.ceil(ppop(x) / PART_MAX), round(ppop(x) / PART_AIM)) for x in parts]
            K = max(n0, math.ceil(P / PART_MAX), round(P / PART_AIM))
            while sum(kk) < K:
                j = max(range(len(parts)), key=lambda j: ppop(parts[j]) / (kk[j] + 1))
                if ppop(parts[j]) / (kk[j] + 1) < PART_MIN:
                    break
                kk[j] += 1
            g, infos = [], []
            for x, k_ in zip(parts, kk):
                if k_ == 1:
                    g.append(sorted(x)); continue
                # subareas first (1.9.1): drawn from whole subareas (whole units where a unit has none) if that fits the
                # limits, so districts nest the subareas; from community areas otherwise
                gg = subarea_first(sorted(x), k_, seed)
                if gg is None:
                    gg, inf = redistrict(sorted(x), k_, blk, two, seed=seed, w=W_C, **coh(c)); infos.append(inf)
                g += gg
            info = f"{len(parts)} parts ({', '.join(f'{ppop(x) / 1e6:.2f}M' for x in parts[:6])}{', ...' if len(parts) > 6 else ''})"
        else:
            k = max(n0, math.ceil(P / PART_MAX), round(P / PART_AIM))
            g, info = redistrict(bs, k, blk, two, seed=seed)
        groups[c] = sorted((sorted(x) for x in g), key=lambda x: -max(blk[b]["geom"].centroid.y for b in x))
        print(f"  {c} {title[c][:40]}: {n0} districts -> {len(g)} ({info})", flush=True)

    # subregions: the new districts regrouped, where the CBSA has subregions; in CC with the state and water terms on the
    # districts' touching and land pairs (from their blocks'), a district's state being its residents' main state
    subs = {}   # cbsa -> list of lists of district indexes
    plan_name = {}   # (cbsa, frozenset of district indexes) -> curated sub-metro name (subregion_plan.csv, release 2.1)
    for c in sorted(RC & TEST if TEST else RC):
        if not any(r["cbsa"] == c for r in S0):
            continue
        if c in PLAN and c in FZ:   # natural sub-metros: curated unions of the (frozen) districts
            fdid = {i: collections.Counter(frozen[b]["district_id"] for b in g).most_common(1)[0][0] for i, g in enumerate(groups[c])}
            if set(fdid.values()) != set(PLAN[c]) or len(set(fdid.values())) != len(fdid):
                raise SystemExit(f"{c}: subregion_plan.csv districts {sorted(set(PLAN[c]) ^ set(fdid.values()))} do not match the districts")
            byk = collections.defaultdict(list)
            for i, d in fdid.items():
                byk[PLAN[c][d]].append(i)
            subs[c] = sorted((sorted(x) for x in byk.values()), key=lambda x: -max(blk[b]["geom"].centroid.y for i in x for b in groups[c][i]))
            for k, x in byk.items():
                plan_name[(c, frozenset(x))] = PNAME[(c, k)]
            print(f"  {c} subregions: {len(subs[c])} (subregion_plan.csv)", flush=True)
            continue
        pb = {i: {"pop": sum(blk[b]["pop"] for b in g), "unit": i, "geom": unary_union([blk[b]["geom"] for b in g]),
                  "g5070": unary_union([blk[b]["g5070"] for b in g])} for i, g in enumerate(groups[c])}
        dof = {b: i for i, g in enumerate(groups[c]) for b in g}
        Fd = collections.Counter()
        for (x, y), v in two.items():
            if x in dof and y in dof and dof[x] != dof[y]:
                Fd[tuple(sorted((dof[x], dof[y])))] += v
        P = sum(v["pop"] for v in pb.values())
        ks = max(2, round(P / SUB_AIM))
        fz = {i: collections.Counter(fsub.get(b, "") for b in groups[c][i]).most_common(1)[0][0] for i in pb}
        init = fz if c in FZ and all(fz.values()) else None   # frozen: each district in the subregion holding most of its blocks
        kw = {}
        if c in CC:
            dadj, dland = collections.defaultdict(dict), collections.defaultdict(set)
            for x, ys in touch.items():
                for y, L in ys.items():
                    if x in dof and y in dof and dof[x] != dof[y]:
                        dadj[dof[x]][dof[y]] = dadj[dof[x]].get(dof[y], 0.0) + L
                        if y in landg[x]:
                            dland[dof[x]].add(dof[y])
            for i, g_ in enumerate(groups[c]):
                sp = collections.Counter()
                for b in g_:
                    sp[st_(b)] += blk[b]["pop"]
                pb[i]["state"] = sp.most_common(1)[0][0]
            kw = {"adj": dadj, "land": dland, "ws": C_SUB_STATE, "ww": C_WATER}
        g, info = redistrict(sorted(pb), len(set(fz.values())) if init else ks, pb, dict(Fd), seed=7, lo=SUB_MIN, hi=SUB_MAX, bounded=True,
                             w=(C_BAL if c in CC else SUB_W_BAL, 0.0, SUB_W_CMP), restarts=SUB_RESTARTS, init=init, **kw)
        subs[c] = sorted((sorted(x) for x in g), key=lambda x: -max(pb[i]["geom"].centroid.y for i in x))
        print(f"  {c} subregions: {len(g)} ({info})", flush=True)

    if os.environ.get("REDRAW_TEST"):   # trials: dump the groups of the listed CBSAs and stop
        pickle.dump({"groups": groups, "subs": subs, "blk": {b: {k: v for k, v in x.items() if k not in ("geom", "g5070")} for b, x in blk.items()}},
                    open(os.path.join(out, "redraw_test.pkl"), "wb"))
        return

    # IDs
    def bpop(bs):
        return sum(blk[b]["pop"] for b in bs)
    b_t = collections.defaultdict(set)
    for t, b in t_b.items():
        b_t[b].add(t)
    tu = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))}
    tpop = lambda ts: sum(trm.get(t, 0.0) for t in ts)

    def old_tracts(level, c):
        """the CBSA's current areas as tract sets, by registry ID: from the frozen assignment where it covers the CBSA (its
        blocks: community areas, subareas or units), else the unit-built areas (anchor unit -> today's unit-built group)"""
        key = "district_id" if level == "district" else "subregion_id"
        out_ = collections.defaultdict(set)
        if any(r["cbsa"] == c for r in frozen.values()):
            for t, u in tu.items():
                if xw_of.get(u, {}).get("cbsa") != c:
                    continue
                k = tcom.get(t, {}).get("community_id")
                b = k if k in frozen else t_sa.get(t) if t_sa.get(t) in frozen else u if u in frozen else None
                if b and frozen[b][key]:
                    out_[frozen[b][key]].add(t)
            return out_
        temp = collections.defaultdict(set)
        for u, r in xw_of.items():
            if r["cbsa"] == c:
                temp[r[key]].add(u)
        for r in registry:
            if r["level"] == level and r["cbsa"] == c and r["status"] == "active" and r["basis"] == "units":
                a_ = r["anchor_unit"]
                if a_ not in xw_of:
                    alt = [u for u in xw_of if u.startswith(a_[:5]) and xw_of[u]["cbsa"] == c]
                    a_ = max(alt, key=lambda u: upop[u]) if alt else None
                if a_ and xw_of[a_][key] in temp:
                    us = temp.pop(xw_of[a_][key])
                    out_[r["id"]] = {t for t, u in tu.items() if u in us}
        return out_

    def assign(level, c, gs):
        L = level[0].upper(); ids = {}
        rows = [r for r in registry if r["level"] == level and r["cbsa"] == c]
        holder = {b: i for i, g in enumerate(gs) for b in g}
        basis = "communities" if c in CC else "blocks"
        for r in sorted(rows, key=lambda r: r["id"]):   # IDs drawn on today's blocks follow their anchor block (a rebuild
            if not (FRESH and c in CC) and r["status"] == "active" and r["basis"] == basis and r["anchor_unit"] in holder:   # from the frozen file; drawn afresh: the 90% match)
                i = holder[r["anchor_unit"]]
                if i in ids:
                    r["status"] = "retired"
                else:
                    ids[i] = r["id"]
        gts = [set().union(*(b_t[b] for b in g)) for g in gs]
        olds = old_tracts(level, c)
        for r in sorted(rows, key=lambda r: r["id"]):   # others: kept by a near-identical new area (90%+ of the residents of
            if r["status"] != "active" or r["id"] in ids.values():   # each in the other), else marked redrawn
                continue
            ot = olds.get(r["id"], set()); po = tpop(ot)
            hit = [i for i, ts in enumerate(gts) if i not in ids and po and tpop(ts & ot) >= KEEP_ID * max(tpop(ts), po)]
            if hit:
                ids[hit[0]] = r["id"]; r.update(basis=basis, anchor_unit=max(gs[hit[0]], key=lambda b: blk[b]["pop"]))
            else:
                r["status"] = "redrawn"
        used = {int(r["id"].split("-" + L)[-1]) for r in rows}
        for i in sorted(set(range(len(gs))) - set(ids), key=lambda i: -bpop(gs[i])):
            n = max(used, default=0) + 1; used.add(n); ids[i] = f"{c}-{L}{n:02d}"
            registry.append({"id": ids[i], "level": level, "cbsa": c, "anchor_unit": max(gs[i], key=lambda b: blk[b]["pop"]),
                             "status": "active", "since_version": VERSION, "basis": basis})
        return ids

    np_ = os.path.join(HERE, "metro_names.csv")
    curated = {r["id"]: r["name"] for r in csv.DictReader(open(np_))} if os.path.exists(np_) else {}
    auto = lambda bs: name_of(bs, blk)
    rows_d = [dict(r, size_exception=False) for r in D0 if r["cbsa"] not in RC]
    rows_s = [r for r in S0 if r["cbsa"] not in RC]
    dist_of_block, sub_of_block, dgeo, sgeo = {}, {}, {}, {}
    for c in sorted(RC):
        did = assign("district", c, groups[c])
        sids = assign("subregion", c, [[b for i in x for b in groups[c][i]] for x in subs[c]]) if c in subs else {}
        sub_of = {i: sids[j] for j, x in enumerate(subs.get(c, [])) for i in x}
        for j, x in enumerate(subs.get(c, [])):
            bs = [b for i in x for b in groups[c][i]]; p = bpop(bs)
            pn = plan_name.get((c, frozenset(x)))
            rows_s.append({"subregion_id": sids[j], "cbsa": c, "cbsa_title": title[c], "name": pn or curated.get(sids[j], auto(bs)),
                           "name_source": "curated" if pn or sids[j] in curated else "automatic", "auto_name": auto(bs), "pop2025": p,
                           "units": len({blk[b]["unit"] for b in bs}), "districts": len(x),
                           "district_view": len(x) >= 2 if pn else p > bm.VIEW_MIN, "work_inside": work_inside(bs)})
            sgeo[sids[j]] = bs
            for b in bs:
                sub_of_block[b] = sids[j]
        sview = {r["subregion_id"]: r["district_view"] for r in rows_s}
        for i, g in enumerate(groups[c]):
            s = sub_of.get(i, ""); p = bpop(g)
            rows_d.append({"district_id": did[i], "cbsa": c, "cbsa_title": title[c], "subregion_id": s, "name": curated.get(did[i], auto(g)),
                           "name_source": "curated" if did[i] in curated else "automatic", "auto_name": auto(g), "pop2025": p,
                           "units": len({blk[b]["unit"] for b in g}), "district_view": sview[s] if s else len(groups[c]) >= 2,
                           "work_inside": work_inside(g), "size_exception": c in CC and p < PART_MIN,
                           "members": "; ".join(blk[b]["name"] for b in sorted(g, key=lambda b: -blk[b]["pop"]))})
            dgeo[did[i]] = g
            for b in g:
                dist_of_block[b] = did[i]
    dview = {r["district_id"]: r["district_view"] for r in rows_d}

    # crosswalks: units and subareas (the district and subregion holding most of their people; split flag; subareas listed
    # for the split units), community areas (each in one district)
    xs, xc = [], []
    for r in XW:
        r["split"] = False
        if r["cbsa"] not in RC:
            continue
        bs = [b for b in blk if blk[b]["unit"] == r["unit_id"]]
        dp, sp = collections.Counter(), collections.Counter()
        for b in bs:
            dp[dist_of_block[b]] += blk[b]["pop"]; sp[sub_of_block.get(b, "")] += blk[b]["pop"]
        r["district_id"] = dp.most_common(1)[0][0]; r["subregion_id"] = sp.most_common(1)[0][0]
        r["district_view"] = dview[r["district_id"]]; r["split"] = len(dp) > 1 or len(sp) > 1
        if r["split"]:
            bys = collections.defaultdict(list)
            for b in bs:
                if blk[b]["sub"] != r["unit_id"]:
                    bys[blk[b]["sub"]].append(b)
            for sa in sorted(bys):
                dq, sq = collections.Counter(), collections.Counter()
                for b in bys[sa]:
                    dq[dist_of_block[b]] += blk[b]["pop"]; sq[sub_of_block.get(b, "")] += blk[b]["pop"]
                d_ = dq.most_common(1)[0][0]
                xs.append({"subarea_id": sa, "unit_id": r["unit_id"], "cbsa": r["cbsa"], "subregion_id": sq.most_common(1)[0][0],
                           "district_id": d_, "district_view": dview[d_], "pop2025": sum(dq.values()), "split": len(dq) > 1 or len(sq) > 1})
    for b in sorted(blk):
        if blk[b]["cbsa"] in CC:
            xc.append({"community_id": b, "parent_id": blk[b]["sub"], "unit_id": blk[b]["unit"], "cbsa": blk[b]["cbsa"],
                       "subregion_id": sub_of_block.get(b, ""), "district_id": dist_of_block[b], "district_view": dview[dist_of_block[b]],
                       "pop2025": blk[b]["pop"]})
    for fn, rows in (("crosswalk_unit_metro.csv", XW), ("crosswalk_subarea_metro.csv", xs), ("crosswalk_community_metro.csv", xc),
                     ("districts.csv", sorted(rows_d, key=lambda r: r["district_id"])), ("subregions.csv", sorted(rows_s, key=lambda r: r["subregion_id"]))):
        hdr = list(rows[0]) if rows else {   # no unit split between districts (pieces release 2.0): header only
            "crosswalk_subarea_metro.csv": ["subarea_id", "unit_id", "cbsa", "subregion_id", "district_id", "district_view", "pop2025", "split"]}[fn]
        with open(os.path.join(out, fn), "w", newline="") as fh:
            w = csv.DictWriter(fh, hdr); w.writeheader(); w.writerows(rows)
    with open(os.path.join(out, "district_blocks.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["block_id", "unit_id", "cbsa", "district_id", "subregion_id"]); w.writeheader()
        w.writerows({"block_id": b, "unit_id": blk[b]["unit"], "cbsa": blk[b]["cbsa"], "district_id": dist_of_block[b],
                     "subregion_id": sub_of_block.get(b, "")} for b in sorted(blk))
    with open(os.path.join(out, "metro_registry.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["id", "level", "cbsa", "anchor_unit", "status", "since_version", "basis"]); w.writeheader()
        w.writerows(sorted(registry, key=lambda r: r["id"]))

    # shapes
    for fn, key, rows, gg in (("districts.geojson", "district_id", rows_d, dgeo), ("subregions.geojson", "subregion_id", rows_s, sgeo)):
        old = {f["properties"][key]: f for f in json.load(open(os.path.join(out, fn)))["features"]}
        feats = []
        for r in sorted(rows, key=lambda r: r[key]):
            if r[key] in gg:
                geom = unary_union([blk[b]["geom"].buffer(0.002) for b in gg[r[key]]]).buffer(-0.002).simplify(0.001)
                feats.append({"type": "Feature", "properties": r, "geometry": bm.bx_round(mapping(geom))})
            else:
                feats.append(old[r[key]])
        json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(out, fn), "w"), separators=(",", ":"))
    for u, f in ufeat.items():
        f["properties"]["district_id"] = xw_of[u]["district_id"]; f["properties"]["split"] = xw_of[u]["split"]
    json.dump({"type": "FeatureCollection", "features": list(ufeat.values())}, open(os.path.join(out, "metro_units.geojson"), "w"), separators=(",", ":"))
    nd = [r for r in rows_d if r["cbsa"] in RC]
    print(f"redrawn: {len(RC)} CBSAs, {len(nd)} districts ({min(r['pop2025'] for r in nd):,}-{max(r['pop2025'] for r in nd):,}), "
          f"{sum(len(v) for v in subs.values())} subregions; {sum(1 for r in XW if r['split'])} units split, {len(xs)} subarea rows")
    miss = [r["district_id"] for r in nd if r["name_source"] != "curated"] + [r["subregion_id"] for r in rows_s if r["cbsa"] in RC and r["name_source"] != "curated"]
    print(f"redrawn areas without a curated name: {len(miss)} {miss[:10]}")


def adjacency(bs, blk, adj=None):
    G = {b: {} for b in bs}
    if adj is not None:   # given touching pairs (from tract boundaries): no shape test
        for x in bs:
            for y, L in adj.get(x, {}).items():
                if y in G:
                    G[x][y] = G[y][x] = max(L, 0.0005)
        bs_ = bs
    else:
        bs_ = None
    geoms = [blk[b]["geom"] for b in bs]; tree = shapely.STRtree(geoms)
    for i, x in enumerate(bs if bs_ is None else []):
        gx = geoms[i]
        for j in tree.query(gx.buffer(0.002)):
            if j <= i:
                continue
            y = bs[j]; gy = geoms[j]
            if gx.buffer(0.002).intersects(gy):
                L = gx.boundary.buffer(0.002).intersection(gy.boundary).length
                if L > 0.0005 or gx.distance(gy) < 0.0005:
                    G[x][y] = G[y][x] = max(L, 0.0005)
    # across water (Marin to San Francisco, islands): while the blocks fall apart, the smallest part is linked to the
    # nearest block outside it
    while True:
        comps = sorted(components(bs, G), key=len)
        if len(comps) < 2:
            return G
        part = comps[0]; rest = [b for b in bs if b not in part]
        x, y = min(((x, y) for x in part for y in rest), key=lambda t: blk[t[0]]["geom"].distance(blk[t[1]]["geom"]))
        G[x][y] = G[y][x] = 0.0005


def pp_of(g, blk):
    """Polsby-Popper compactness of a group of blocks: 4 pi area / perimeter^2 (1 = circle)"""
    u = unary_union([blk[b]["g5070"].buffer(60) for b in g]).buffer(-60)
    return 4 * math.pi * u.area / (u.length ** 2) if u.length else 0.0


def redistrict(bs, k, blk, F, seed=0, lo=None, hi=None, bounded=False, w=None, restarts=None, init=None, adj=None, land=None, ws=0.0, ww=0.0):
    """Contiguous groups of blocks, k of them, each lo..hi (default PART_MIN..PART_MAX): restarts of population-weighted
    k-means on block centres made contiguous, each improved by moving single boundary blocks while the objective rises, then repaired (any group still outside the limits
takes or gives single boundary blocks, the best-scoring move first):
    J = commuting kept inside - W_BAL x imbalance - W_CMP x mean isoperimetric excess (perimeter^2 / 4 pi area - 1,
    perimeters from block perimeters less the shared edges inside a group; bounded: x / (1 + x) = 1 - Polsby-Popper)
    - W_UNIT x extra (unit, group) pairs - a size penalty outside lo..hi. Moves are scored incrementally.
    Local coherence (review 2026-12-07; ws, ww > 0): adj, the blocks' touching pairs from tract boundaries (on land or across
    water, not the PUMA shapes, which run into rivers and bays), replaces the shape adjacency; land, the pairs that touch on
    land; - ws x extra (state, group) pairs - ww x the share of each group's residents not connected on land to its largest
    part (summed over groups)."""
    lo = lo or PART_MIN; hi = hi or PART_MAX
    wb, wu, wc, wv = (tuple(w) + (0.0,))[:4] if w else (W_BAL, W_UNIT, W_CMP, 0.0)
    A = adjacency(bs, blk, adj)
    for x in A:   # shared boundary lengths in metres
        for y in list(A[x]):
            A[x][y] = blk[x]["g5070"].boundary.buffer(60).intersection(blk[y]["g5070"].boundary).length or 100.0
    per = {b: blk[b]["g5070"].length for b in bs}; area = {b: blk[b]["g5070"].area for b in bs}
    cen = {b: np.array(blk[b]["g5070"].representative_point().coords[0]) for b in bs}
    pop = {b: blk[b]["pop"] for b in bs}; P = sum(pop.values()); unit = {b: blk[b]["unit"] for b in bs}
    unit = {b: blk[b].get("cty", unit[b]) for b in bs}   # community blocks: counties (a county's pieces count as one)
    sub = {b: blk[b].get("sub", b) for b in bs}; nsub = len(set(sub.values()))
    nb = collections.defaultdict(dict); ftot = 0.0
    for (x, y), v in F.items():
        if x in A and y in A:
            nb[x][y] = nb[x].get(y, 0) + v; nb[y][x] = nb[y].get(x, 0) + v; ftot += v
    ftot = ftot or 1.0
    nu = len(set(unit.values()))
    stt = {b: blk[b].get("state", str(blk[b]["unit"])[:2]) for b in bs}; nst = len(set(stt.values()))
    LG = {b: (land or {}).get(b, set()) for b in bs}

    def offland(ms):   # share of a group's residents outside its largest land-connected part
        if not ww or not ms:
            return 0.0
        cs = components(ms, LG); t = sum(pop[x] for x in ms) or 1.0
        return 1.0 - max(sum(pop[x] for x in c) for c in cs) / t
    restarts = restarts or (RESTARTS if len(bs) <= 60 else max(24, RESTARTS // 2))

    def pen(p):   # against a typical group's size, so many groups do not dilute it; steep, as the limits are firm
        return (max(0, lo - p) + max(0, p - hi)) / (P / k) * W_SIZE

    def iso(pr, ar):
        x = pr * pr / (4 * math.pi * ar) - 1 if ar > 0 else 0.0
        return x / (1 + x) if bounded else x

    def state(lab):
        S = {"pop": collections.Counter(), "per": collections.Counter(), "area": collections.Counter(), "uc": collections.Counter(), "fin": 0.0,
             "sc": collections.Counter(), "vc": collections.Counter(), "off": {}}
        mem = collections.defaultdict(set)
        for b, l in lab.items():
            S["pop"][l] += pop[b]; S["per"][l] += per[b]; S["area"][l] += area[b]; S["uc"][(unit[b], l)] += 1; S["sc"][(stt[b], l)] += 1
            S["vc"][(sub[b], l)] += 1
            mem[l].add(b)
            for y, w_ in A[b].items():
                if lab[y] == l:
                    S["per"][l] -= w_   # each shared edge inside a group: once from each side
            for y, v in nb[b].items():
                if lab[y] == l and b < y:
                    S["fin"] += v
        S["off"] = {l: offland(m) for l, m in mem.items()}
        return S

    def total(S):
        ls = list(S["pop"])
        return (S["fin"] / ftot - wb * sum(abs(S["pop"][l] - P / k) for l in ls) / P - wc * sum(iso(S["per"][l], S["area"][l]) for l in ls) / k
                - wu * (sum(1 for v in S["uc"].values() if v > 0) - nu) - sum(pen(S["pop"][l]) for l in ls)
                - ws * (sum(1 for v in S["sc"].values() if v > 0) - nst) - ww * sum(S["off"].values())
                - wv * (sum(1 for v in S["vc"].values() if v > 0) - nsub))

    def delta(lab, S, b, l0, l1, members=None):
        """change in J when b moves from l0 to l1"""
        dfin = (sum(v for y, v in nb[b].items() if lab[y] == l1) - sum(v for y, v in nb[b].items() if lab[y] == l0 and y != b)) / ftot
        p0, p1 = S["pop"][l0], S["pop"][l1]
        dbal = (abs(p0 - pop[b] - P / k) + abs(p1 + pop[b] - P / k) - abs(p0 - P / k) - abs(p1 - P / k)) / P
        s0 = sum(w_ for y, w_ in A[b].items() if lab[y] == l0 and y != b); s1 = sum(w_ for y, w_ in A[b].items() if lab[y] == l1)
        pr0, pr1 = S["per"][l0] - per[b] + 2 * s0, S["per"][l1] + per[b] - 2 * s1
        ar0, ar1 = S["area"][l0] - area[b], S["area"][l1] + area[b]
        diso = (iso(pr0, ar0) + iso(pr1, ar1) - iso(S["per"][l0], S["area"][l0]) - iso(S["per"][l1], S["area"][l1])) / k
        du = (1 if S["uc"][(unit[b], l1)] == 0 else 0) - (1 if S["uc"][(unit[b], l0)] == 1 else 0)
        dpen = pen(p0 - pop[b]) + pen(p1 + pop[b]) - pen(p0) - pen(p1)
        dst = (1 if S["sc"][(stt[b], l1)] == 0 else 0) - (1 if S["sc"][(stt[b], l0)] == 1 else 0)
        dv_ = (1 if S["vc"][(sub[b], l1)] == 0 else 0) - (1 if S["vc"][(sub[b], l0)] == 1 else 0)
        o0 = o1 = None; doff = 0.0
        if ww and members is not None:
            o0, o1 = offland(members[l0] - {b}), offland(members[l1] | {b})
            doff = o0 + o1 - S["off"].get(l0, 0.0) - S["off"].get(l1, 0.0)
        return dfin - wb * dbal - wc * diso - wu * du - dpen - ws * dst - ww * doff - wv * dv_, (pr0, pr1, ar0, ar1, o0, o1)

    def contiguous_fix(lab):
        for _ in range(50):
            changed = False
            for l in set(lab.values()):
                comps = components([b for b in bs if lab[b] == l], A)
                if len(comps) > 1:
                    comps.sort(key=lambda c: -sum(pop[b] for b in c))
                    for c in comps[1:]:
                        for b in c:
                            opts = [lab[y] for y in A[b] if lab[y] != l]
                            if opts:
                                lab[b] = max(set(opts), key=opts.count); changed = True
            if not changed:
                return lab
        return lab

    def move(lab, S, members, b, l0, l1, aux):
        pr0, pr1, ar0, ar1, o0, o1 = aux
        S["pop"][l0] -= pop[b]; S["pop"][l1] += pop[b]; S["per"][l0], S["per"][l1] = pr0, pr1; S["area"][l0], S["area"][l1] = ar0, ar1
        S["uc"][(unit[b], l0)] -= 1; S["uc"][(unit[b], l1)] += 1; S["sc"][(stt[b], l0)] -= 1; S["sc"][(stt[b], l1)] += 1
        S["vc"][(sub[b], l0)] -= 1; S["vc"][(sub[b], l1)] += 1
        if ww:
            S["off"][l0] = o0 if o0 is not None else offland(members[l0] - {b})
            S["off"][l1] = o1 if o1 is not None else offland(members[l1] | {b})
        S["fin"] += (sum(v for y, v in nb[b].items() if lab[y] == l1) - sum(v for y, v in nb[b].items() if lab[y] == l0 and y != b))
        lab[b] = l1; members[l0].discard(b); members[l1].add(b)

    def repair(lab):
        """groups still outside lo..hi: the best single boundary move that brings one nearer the limits, keeping the
        other group within them and both contiguous, repeated"""
        S = state(lab); members = collections.defaultdict(set)
        for b, l in lab.items():
            members[l].add(b)
        for _ in range(500):
            bad = [l for l in sorted(S["pop"]) if not lo <= S["pop"][l] <= hi]
            if not bad:
                break
            for l in bad:   # the first group outside the limits that has a move
                under = S["pop"][l] < lo; opts, multi = [], []
                for b in (bs if under else sorted(members[l])):
                    l0 = lab[b]
                    if under and (l0 == l or l not in {lab[y] for y in A[b]}):
                        continue
                    for l1 in ([l] if under else sorted({lab[y] for y in A[b]} - {l})):
                        src, dst = (l0, l) if under else (l, l1)
                        if len(members[src]) == 1 or (under and S["pop"][src] - pop[b] < lo) or (not under and S["pop"][dst] + pop[b] > hi):
                            continue
                        cs = components(members[src] - {b}, A)
                        if len(cs) > 1:   # b holds src together: it may move with the parts it would cut off (below)
                            cs.sort(key=lambda c: -sum(pop[x] for x in c))
                            carry = [b] + sorted(x for c in cs[1:] for x in c); cp = sum(pop[x] for x in carry)
                            if (under and S["pop"][src] - cp >= lo) or (not under and S["pop"][dst] + cp <= hi):
                                multi.append((b, src, dst, carry))
                            continue
                        dv, aux = delta(lab, S, b, src, dst, members); opts.append((dv, b, src, dst, aux))
                if opts or multi:
                    break
            if os.environ.get("REDRAW_DEBUG"):
                print("    repair", l, "under" if under else "over", {k: S["pop"][k] for k in S["pop"]}, len(opts), len(multi), flush=True)
            if not opts and multi:   # no single move: a block with the parts it would cut off, the best-scoring set
                def score(m):
                    L2, S2, M2 = dict(lab), copy.deepcopy(S), copy.deepcopy(members)
                    for x in m[3]:
                        _, ax = delta(L2, S2, x, m[1], m[2], M2); move(L2, S2, M2, x, m[1], m[2], ax)
                    return total(S2)
                b, src, dst, carry = max(multi, key=score)
                for x in carry:
                    _, ax = delta(lab, S, x, src, dst, members); move(lab, S, members, x, src, dst, ax)
                continue
            if not opts:
                break
            dv, b, src, dst, aux = max(opts, key=lambda t: t[0])
            move(lab, S, members, b, src, dst, aux)
        return lab, total(S)

    rnd = random.Random(seed); best = (None, dict(init)) if init else None   # init: a given labelling, only repaired
    for _ in range(0 if init else restarts):
        seeds = [rnd.choice(bs)]
        while len(seeds) < k:   # k-means++ seeding on block centres, weighted by population
            d2 = np.array([min(float(((cen[b] - cen[s_]) ** 2).sum()) for s_ in seeds) * pop[b] for b in bs])
            seeds.append(bs[int(np.searchsorted(np.cumsum(d2), rnd.random() * d2.sum()))])
        C = np.array([cen[s_] for s_ in seeds]); X = np.array([cen[b] for b in bs]); W = np.array([pop[b] for b in bs])
        for _ in range(15):
            L = ((X[:, None, :] - C[None, :, :]) ** 2).sum(-1).argmin(1)
            C = np.array([np.average(X[L == i], axis=0, weights=W[L == i]) if (L == i).any() else C[i] for i in range(k)])
        lab = contiguous_fix({b: int(l) for b, l in zip(bs, L)})
        if len(set(lab.values())) < k:
            continue
        S = state(lab); members = collections.defaultdict(set)
        for b, l in lab.items():
            members[l].add(b)
        improved = True; passes = 0
        while improved and passes < 40:
            improved = False; passes += 1
            for b in rnd.sample(bs, len(bs)):
                l0 = lab[b]
                if len(members[l0]) == 1:
                    continue
                cands = {lab[y] for y in A[b]} - {l0}
                if not cands:
                    continue
                (dv, aux), l1 = max(((delta(lab, S, b, l0, l1, members), l1) for l1 in sorted(cands)), key=lambda t: t[0][0])
                if dv <= 1e-9 or len(components(members[l0] - {b}, A)) > 1:
                    continue
                move(lab, S, members, b, l0, l1, aux); improved = True
        cur = total(S)
        if best is None or cur > best[0]:
            best = (cur, dict(lab))
    if best is None:
        raise SystemExit(f"redistrict: no contiguous grouping into {k}")
    best = repair(dict(best[1]))[::-1]
    G = collections.defaultdict(list)
    for b, l in best[1].items():
        G[l].append(b)
    gs = list(G.values())
    return gs, f"objective {best[0]:.3f}, sizes {min(sum(pop[b] for b in g) for g in gs):,}-{max(sum(pop[b] for b in g) for g in gs):,}, " \
               f"compactness {np.mean([pp_of(g, blk) for g in gs]):.2f}"


def components(g, A):
    g = set(g); out = []
    while g:
        s = g.pop(); seen = {s}; st = [s]
        while st:
            x = st.pop()
            for y in A[x]:
                if y in g:
                    g.discard(y); seen.add(y); st.append(y)
        out.append(seen)
    return out


def name_of(g, blk):
    nm = [blk[b]["name"] for b in sorted(g, key=lambda b: -blk[b]["pop"])]
    return nm[0] if len(nm) == 1 else " / ".join(nm[:2]) + (f" (+{len(nm) - 2})" if len(nm) > 2 else "")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--out", default=HERE)
    a = ap.parse_args(); bx.CACHE = a.cache
    run(a.out, a.cache)
