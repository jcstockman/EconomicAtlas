"""Redrawn districts (geography release 1.8; docs/specs/subregions-districts.md): in every CBSA where build_metros.py leaves
a district of SPLIT_AT (0.95M) or more, the CBSA's districts are drawn again from smaller blocks, and its subregions
regrouped from the new districts. Run by build_metros.py after it writes its unit-level results; it rewrites them in place.

Blocks: the subareas (regions/pieces/subareas.geojson: PUMA parts) of every unit that has them, whole units otherwise.
Their 2025 populations are the atlas indicators': tract 2025 estimates summed, scaled to the unit's estimate and rounded
by largest remainder, so district figures here and in the indicator tables agree.
Frozen assignment: district_blocks.csv (block -> district, subregion; read from next to this script, written with the
other outputs) holds the released districts. A CBSA it covers keeps them: only the repair pass below runs, moving
single boundary blocks until every district is within the limits. A CBSA it does not cover is drawn afresh:
Districts: k contiguous groups of blocks, k = max(districts today, ceil(pop / PART_MAX), round(pop / PART_AIM)), each
PART_MIN-PART_MAX (0.35-0.9M), from restarts of population-weighted k-means on block centres (made contiguous), each
improved by moving single boundary blocks while the objective rises, then repaired (any group still outside the limits
takes or gives single boundary blocks, the best-scoring move first):
    J = commuting kept inside the groups (share of the CBSA's two-way LODES flows between its blocks)
        - W_BAL x imbalance - W_CMP x mean isoperimetric excess - W_UNIT x extra (unit, group) pairs - a size penalty
Subregions (CBSAs that have them): the new districts grouped by the same method into round(pop / 1.8M) (2+) groups of
1-3M, with the compactness term bounded (1 - Polsby-Popper) and weighted more.
A unit can now lie in more than one district ("split"): crosswalk_unit_metro.csv gives it the district and subregion
holding most of its people and split=True, and crosswalk_subarea_metro.csv places each subarea of a split unit.

IDs (metro_registry.csv, column basis=blocks): a new district or subregion keeps the ID of a unit-built one it matches
(90%+ of the population of each in the other), else takes the next free number in its CBSA; IDs of unit-built areas
not kept are marked "redrawn". On later rebuilds a blocks-based ID follows its anchor block (the group's largest).
Names: metro_names.csv by ID; the automatic name is the two largest blocks'.
Writes (into the output directory) district_blocks.csv and crosswalk_subarea_metro.csv besides the files it rewrites.

usage: python3 redraw_districts.py --cache DIR [--out DIR]   (normally run by build_metros.py)
"""
import argparse, collections, csv, gzip, hashlib, json, math, os, pickle, random, sys, zlib

import numpy as np
import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

SPLIT_AT = 950_000
PART_AIM, PART_MIN, PART_MAX = 650_000, 350_000, 900_000
SUB_AIM, SUB_MIN, SUB_MAX = 1_800_000, 1_000_000, 3_000_000
W_BAL, W_UNIT, W_CMP = 0.6, 0.08, 0.06          # districts
SUB_W_BAL, SUB_W_CMP = 1.0, 1.0                  # subregions (compactness bounded)
RESTARTS, SUB_RESTARTS = 60, 300
W_SIZE = 10.0                                    # size penalty per typical group size outside the limits
KEEP_ID = 0.9
VERSION = "1.8"


def redraw_cbsas(rows):
    """CBSAs whose unit-built districts include one of SPLIT_AT or more"""
    return {r["cbsa"] for r in rows if int(r["pop2025"]) >= SPLIT_AT}


def run(out, cache):
    import build_metros as bm
    rd = lambda f: list(csv.DictReader(open(os.path.join(out, f))))
    D0, S0, XW = rd("districts.csv"), rd("subregions.csv"), rd("crosswalk_unit_metro.csv")
    registry = rd("metro_registry.csv")
    for r in registry:
        r.setdefault("basis", "units"); r["basis"] = r["basis"] or "units"
    RC = redraw_cbsas(D0)
    if not RC:
        return
    D0d = {r["district_id"]: r for r in D0}
    title = {r["cbsa"]: r["cbsa_title"] for r in D0}
    ufeat = {f["properties"]["unit_id"]: f for f in json.load(open(os.path.join(out, "metro_units.geojson")))["features"]}
    upop = {r["unit_id"]: int(r["pop2025"]) for r in XW}
    xw_of = {r["unit_id"]: r for r in XW}
    SA = [f for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]]
    by_unit = collections.defaultdict(list)
    for f in SA:
        by_unit[f["properties"]["piece_id"]].append(f)

    # blocks of the redrawn CBSAs. Subarea 2025 populations as the atlas indicators have them: the tract 2025 estimates
    # summed, scaled to the unit's 2025 estimate and rounded by largest remainder (regions/atlas/build_indicators.py)
    import build_tract_estimates as te
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv"))) if r["subarea_id"]}
    tre, s25 = te.load(), collections.Counter()
    for t, s in t_sa.items():
        if t in tre:
            s25[s] += tre[t][3]

    def sub_pops(u, ss):
        ss = sorted(ss); tot = upop[u]; raw = sum(s25[sa] for sa in ss) or 1
        x = {sa: s25[sa] * tot / raw for sa in ss}; al = {sa: int(x[sa]) for sa in ss}
        for sa in sorted(ss, key=lambda sa: -(x[sa] - al[sa]))[:tot - sum(al.values())]:
            al[sa] += 1
        return al
    blk = {}
    for u, r in xw_of.items():
        if r["cbsa"] not in RC:
            continue
        base = {"cbsa": r["cbsa"], "unit": u, "d0": r["district_id"]}
        if by_unit.get(u):
            fs = by_unit[u]; ps = sub_pops(u, [f["properties"]["subarea_id"] for f in fs])
            for f in fs:
                s = f["properties"]["subarea_id"]
                blk[s] = dict(base, pop=ps[s], geom=shapely.make_valid(shape(f["geometry"])), name=f["properties"]["name"])
        else:
            blk[u] = dict(base, pop=upop[u], geom=shapely.make_valid(shape(ufeat[u]["geometry"])), name=ufeat[u]["properties"]["name"])
    from pyproj import Transformer
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
    for b in blk.values():
        b["g5070"] = shapely.make_valid(shapely.transform(b["geom"], lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1]))))

    # tracts -> blocks; LODES residents -> jobs between blocks of one CBSA, and residents' jobs by home block
    t_b = {}
    for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))):
        t = r["tract_geoid"]; s = t_sa.get(t)
        b = s if s in blk else r["unit_id"] if r["unit_id"] in blk else None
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

    # local coherence (review pilot, 2026-12-07): block adjacency from tract boundaries, on land or across water
    PILOT = set(filter(None, os.environ.get("REDRAW_PILOT", "").split(",")))
    PW = [float(x) for x in os.environ.get("REDRAW_W", "0.2,0.15,0.3,0.5").split(",")]   # balance, unit, state, water
    touch, landg = collections.defaultdict(dict), collections.defaultdict(set)
    if PILOT:
        import tract_land as tl
        gp = tl.gaps(); WIDE = float(os.environ.get("REDRAW_WIDE_KM", "0.5"))
        for (t, u), (lk, tk) in tl.pairs().items():
            x, y = t_b.get(t), t_b.get(u)
            if x and y and x != y and blk[x]["cbsa"] == blk[y]["cbsa"]:
                touch[x][y] = touch[y].get(x, 0.0) + tk * 1000; touch[y][x] = touch[x][y]
                if tl.special(t) or tl.special(u):   # parks, islands and water tracts do not join land
                    continue
                if lk >= 0.15 or gp.get((t, u), 9.0) < WIDE:   # on land, or across a narrow (bridged) river
                    landg[x].add(y); landg[y].add(x)

    def work_inside(bs):
        bs = set(bs); tot = sum(jobs_of[b] for b in bs)
        return round(sum(n for (h, w), n in flows.items() if h in bs and w in bs) / tot, 4) if tot else None

    # districts: from the frozen assignment (district_blocks.csv, read from next to this script) where it covers the CBSA's
    # blocks, only repaired to the limits; drawn afresh otherwise
    fp = os.path.join(HERE, "district_blocks.csv")
    frozen = {r["block_id"]: r for r in csv.DictReader(open(fp))} if os.path.exists(fp) else {}
    groups, fsub = {}, {}   # cbsa -> list of block lists; block -> frozen subregion
    for c in sorted(RC):
        bs = sorted(b for b in blk if blk[b]["cbsa"] == c); P = sum(blk[b]["pop"] for b in bs)
        n0 = sum(1 for r in D0 if r["cbsa"] == c)
        if c in PILOT and os.environ.get("REDRAW_REGIONS"):
            # coherent parts first: blocks joined on land (or across a narrow river) within one state; a part under REG_MIN
            # joins the touching part it shares most commuting with; each part then gets its own districts (a part of
            # REG_MIN up to PART_MIN stands as one district, an exception to the floor)
            REG_MIN = int(os.environ.get("REDRAW_REG_MIN", "200000"))
            st_ = lambda b: str(blk[b]["unit"])[:2]
            sg = {b: {y for y in landg[b] if y in blk and blk[y]["cbsa"] == c and st_(y) == st_(b)} for b in bs}
            parts = [set(x) for x in components(bs, sg)]
            while True:
                small = [x for x in parts if sum(blk[b]["pop"] for b in x) < REG_MIN]
                if not small or len(parts) == 1:
                    break
                x = min(small, key=lambda x: sum(blk[b]["pop"] for b in x)); parts.remove(x)
                nbr = [y for y in parts if any(z in y for b in x for z in touch.get(b, {}))] or parts
                fl = lambda y: sum(v for (a_, b_), v in two.items() if (a_ in x and b_ in y) or (a_ in y and b_ in x))
                y = max(nbr, key=fl); y |= x
            g, infos = [], []
            for x in sorted(parts, key=lambda x: -sum(blk[b]["pop"] for b in x)):
                xb = sorted(x); Px = sum(blk[b]["pop"] for b in xb)
                kk = max(1, math.ceil(Px / PART_MAX), round(Px / PART_AIM))
                if kk == 1:
                    g.append(xb); continue
                gg, inf = redistrict(xb, kk, blk, two, seed=zlib.crc32(c.encode()) % 1000, adj=touch, land=landg, ws=PW[2], ww=PW[3],
                                     w=(PW[0], PW[1], W_CMP)); g += gg; infos.append(inf)
            info = f"{len(parts)} coherent parts; " + "; ".join(infos[:1])
        elif c in PILOT:
            k = max(math.ceil(P / PART_MAX), round(P / PART_AIM))
            g, info = redistrict(bs, k, blk, two, seed=zlib.crc32(c.encode()) % 1000, adj=touch, land=landg, ws=PW[2], ww=PW[3],
                                 w=(PW[0], PW[1], W_CMP), lo=int(os.environ.get("REDRAW_LO", PART_MIN)))
        elif all(b in frozen and frozen[b]["cbsa"] == c for b in bs) and len(bs) == sum(1 for r in frozen.values() if r["cbsa"] == c):
            init = {b: frozen[b]["district_id"] for b in bs}; fsub.update({b: frozen[b]["subregion_id"] for b in bs})
            g, info = redistrict(bs, len(set(init.values())), blk, two, init=init)
        else:
            k = max(n0, math.ceil(P / PART_MAX), round(P / PART_AIM))
            g, info = redistrict(bs, k, blk, two, seed=zlib.crc32(c.encode()) % 1000)
        groups[c] = sorted((sorted(x) for x in g), key=lambda x: -max(blk[b]["geom"].centroid.y for b in x))
        print(f"  {c} {title[c][:40]}: {n0} districts -> {len(g)} ({info})", flush=True)

    # subregions: the new districts regrouped, where the CBSA has subregions
    subs = {}   # cbsa -> list of lists of district indexes
    for c in sorted(RC):
        if not any(r["cbsa"] == c for r in S0):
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
        init = fz if all(fz.values()) and c not in PILOT else None   # frozen: each district in the subregion holding most of its blocks
        if c in PILOT:   # districts' touching and land pairs from their blocks'; a district's state is its residents' main state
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
                    sp[str(blk[b]["unit"])[:2]] += blk[b]["pop"]
                pb[i]["state"] = sp.most_common(1)[0][0]
            g, info = redistrict(sorted(pb), ks, pb, dict(Fd), seed=7, lo=SUB_MIN, hi=SUB_MAX, bounded=True,
                                 w=(PW[0], 0.0, SUB_W_CMP), restarts=SUB_RESTARTS, adj=dadj, land=dland, ws=PW[2], ww=PW[3])
        else:
            g, info = redistrict(sorted(pb), len(set(fz.values())) if init else ks, pb, dict(Fd), seed=7, lo=SUB_MIN, hi=SUB_MAX, bounded=True,
                                 w=(SUB_W_BAL, 0.0, SUB_W_CMP), restarts=SUB_RESTARTS, init=init)
        subs[c] = sorted((sorted(x) for x in g), key=lambda x: -max(pb[i]["geom"].centroid.y for i in x))
        print(f"  {c} subregions: {len(g)} ({info})", flush=True)

    # IDs
    def bpop(bs):
        return sum(blk[b]["pop"] for b in bs)

    def old_members(level, c):
        """unit-built areas of the CBSA as block sets, by their registry ID (anchor unit -> today's unit-built group)"""
        key = "district_id" if level == "district" else "subregion_id"
        temp = collections.defaultdict(set)
        for b, v in blk.items():
            if v["cbsa"] == c:
                temp[xw_of[v["unit"]][key]].add(b)
        out_ = {}
        for r in registry:
            if r["level"] == level and r["cbsa"] == c and r["status"] == "active" and r["basis"] == "units":
                a_ = r["anchor_unit"]
                if a_ not in xw_of:
                    alt = [u for u in xw_of if u.startswith(a_[:5]) and xw_of[u]["cbsa"] == c]
                    a_ = max(alt, key=lambda u: upop[u]) if alt else None
                if a_ and xw_of[a_][key] in temp and temp[xw_of[a_][key]] not in out_.values():
                    out_[r["id"]] = temp[xw_of[a_][key]]
        return out_

    def assign(level, c, gs):
        L = level[0].upper(); ids = {}
        rows = [r for r in registry if r["level"] == level and r["cbsa"] == c]
        holder = {b: i for i, g in enumerate(gs) for b in g}
        for r in sorted(rows, key=lambda r: r["id"]):   # blocks-based IDs follow their anchor block
            if r["status"] == "active" and r["basis"] == "blocks":
                i = holder.get(r["anchor_unit"])
                if i is None or i in ids:
                    r["status"] = "retired"
                else:
                    ids[i] = r["id"]
        olds = old_members(level, c)
        for rid, ob in olds.items():   # unit-built IDs: kept by a near-identical new group, else marked redrawn
            r = next(x for x in rows if x["id"] == rid)
            hit = [i for i, g in enumerate(gs) if i not in ids and bpop(set(g) & ob) >= KEEP_ID * max(bpop(g), bpop(ob))]
            if hit:
                ids[hit[0]] = rid; r.update(basis="blocks", anchor_unit=max(gs[hit[0]], key=lambda b: blk[b]["pop"]))
            else:
                r["status"] = "redrawn"
        used = {int(r["id"].split("-" + L)[-1]) for r in rows}
        for i in sorted(set(range(len(gs))) - set(ids), key=lambda i: -bpop(gs[i])):
            n = max(used, default=0) + 1; used.add(n); ids[i] = f"{c}-{L}{n:02d}"
            registry.append({"id": ids[i], "level": level, "cbsa": c, "anchor_unit": max(gs[i], key=lambda b: blk[b]["pop"]),
                             "status": "active", "since_version": VERSION, "basis": "blocks"})
        return ids

    np_ = os.path.join(HERE, "metro_names.csv")
    curated = {r["id"]: r["name"] for r in csv.DictReader(open(np_))} if os.path.exists(np_) else {}
    auto = lambda bs: name_of(bs, blk)
    rows_d = [r for r in D0 if r["cbsa"] not in RC]
    rows_s = [r for r in S0 if r["cbsa"] not in RC]
    dist_of_block, sub_of_block, dgeo, sgeo = {}, {}, {}, {}
    for c in sorted(RC):
        did = assign("district", c, groups[c])
        sids = assign("subregion", c, [[b for i in x for b in groups[c][i]] for x in subs[c]]) if c in subs else {}
        sub_of = {i: sids[j] for j, x in enumerate(subs.get(c, [])) for i in x}
        for j, x in enumerate(subs.get(c, [])):
            bs = [b for i in x for b in groups[c][i]]; p = bpop(bs)
            rows_s.append({"subregion_id": sids[j], "cbsa": c, "cbsa_title": title[c], "name": curated.get(sids[j], auto(bs)),
                           "name_source": "curated" if sids[j] in curated else "automatic", "auto_name": auto(bs), "pop2025": p,
                           "units": len({blk[b]["unit"] for b in bs}), "districts": len(x), "district_view": p > bm.VIEW_MIN, "work_inside": work_inside(bs)})
            sgeo[sids[j]] = bs
            for b in bs:
                sub_of_block[b] = sids[j]
        sview = {r["subregion_id"]: r["district_view"] for r in rows_s}
        for i, g in enumerate(groups[c]):
            s = sub_of.get(i, ""); p = bpop(g)
            rows_d.append({"district_id": did[i], "cbsa": c, "cbsa_title": title[c], "subregion_id": s, "name": curated.get(did[i], auto(g)),
                           "name_source": "curated" if did[i] in curated else "automatic", "auto_name": auto(g), "pop2025": p,
                           "units": len({blk[b]["unit"] for b in g}), "district_view": sview[s] if s else len(groups[c]) >= 2,
                           "work_inside": work_inside(g), "members": "; ".join(blk[b]["name"] for b in sorted(g, key=lambda b: -blk[b]["pop"]))})
            dgeo[did[i]] = g
            for b in g:
                dist_of_block[b] = did[i]
    dview = {r["district_id"]: r["district_view"] for r in rows_d}

    # crosswalks: units (district and subregion holding most of the unit's people; split flag), subareas of split units
    xs = []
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
            for b in sorted(bs):
                xs.append({"subarea_id": b, "unit_id": r["unit_id"], "cbsa": r["cbsa"], "subregion_id": sub_of_block.get(b, ""),
                           "district_id": dist_of_block[b], "district_view": dview[dist_of_block[b]], "pop2025": blk[b]["pop"]})
    for fn, rows in (("crosswalk_unit_metro.csv", XW), ("crosswalk_subarea_metro.csv", xs),
                     ("districts.csv", sorted(rows_d, key=lambda r: r["district_id"])), ("subregions.csv", sorted(rows_s, key=lambda r: r["subregion_id"]))):
        with open(os.path.join(out, fn), "w", newline="") as fh:
            w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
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
    wb, wu, wc = w or (W_BAL, W_UNIT, W_CMP)
    A = adjacency(bs, blk, adj)
    for x in A:   # shared boundary lengths in metres
        for y in list(A[x]):
            A[x][y] = blk[x]["g5070"].boundary.buffer(60).intersection(blk[y]["g5070"].boundary).length or 100.0
    per = {b: blk[b]["g5070"].length for b in bs}; area = {b: blk[b]["g5070"].area for b in bs}
    cen = {b: np.array(blk[b]["g5070"].representative_point().coords[0]) for b in bs}
    pop = {b: blk[b]["pop"] for b in bs}; P = sum(pop.values()); unit = {b: blk[b]["unit"] for b in bs}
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
             "sc": collections.Counter(), "off": {}}
        mem = collections.defaultdict(set)
        for b, l in lab.items():
            S["pop"][l] += pop[b]; S["per"][l] += per[b]; S["area"][l] += area[b]; S["uc"][(unit[b], l)] += 1; S["sc"][(stt[b], l)] += 1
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
                - ws * (sum(1 for v in S["sc"].values() if v > 0) - nst) - ww * sum(S["off"].values()))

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
        o0 = o1 = None; doff = 0.0
        if ww and members is not None:
            o0, o1 = offland(members[l0] - {b}), offland(members[l1] | {b})
            doff = o0 + o1 - S["off"].get(l0, 0.0) - S["off"].get(l1, 0.0)
        return dfin - wb * dbal - wc * diso - wu * du - dpen - ws * dst - ww * doff, (pr0, pr1, ar0, ar1, o0, o1)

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
            l = bad[0]; under = S["pop"][l] < lo; opts = []
            for b in (bs if under else sorted(members[l])):
                l0 = lab[b]
                if under and (l0 == l or l not in {lab[y] for y in A[b]}):
                    continue
                for l1 in ([l] if under else sorted({lab[y] for y in A[b]} - {l})):
                    src, dst = (l0, l) if under else (l, l1)
                    if len(members[src]) == 1 or (under and S["pop"][src] - pop[b] < lo) or (not under and S["pop"][dst] + pop[b] > hi):
                        continue
                    if len(components(members[src] - {b}, A)) > 1:
                        continue
                    dv, aux = delta(lab, S, b, src, dst, members); opts.append((dv, b, src, dst, aux))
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
