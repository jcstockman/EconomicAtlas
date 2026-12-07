"""Pilot (2026-12-07): districts of about 1M and over split into smaller districts built from subareas.

Building blocks inside a district: the subareas of each atlas unit that has them (PUMA parts of county pieces and of
whole counties with two or more), and whole units otherwise. A district of SPLIT_AT or more is cut into k contiguous
parts (k = ceil(pop / PART_AIM)), chosen among every contiguous labelling of its blocks (exhaustive for two parts; larger
k by repeated halving) by
    score = commuting kept inside the parts (share of the district's two-way LODES flows between its blocks)
            - W_BAL x imbalance (|largest - smallest| / district) - W_UNIT x units cut - W_BND x share of inner boundary cut
with every part of PART_MIN or more. Between SPLIT_AT and KEEP_BELOW the district stays whole when no split gives both
parts PART_KEEP or more (discretion for districts just at the line). Subregions are unchanged: splits stay inside one
district. Names are provisional: the two largest blocks' names.

usage: python3 pilot_districts.py --cache DIR --metros 12060,19100,... --out DIR
"""
import argparse, collections, csv, gzip, itertools, json, math, os, sys

import numpy as np
import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

SPLIT_AT, KEEP_BELOW = 950_000, 1_050_000
PART_AIM, PART_MIN, PART_MAX, PART_KEEP = 650_000, 350_000, 900_000, 400_000
W_BAL, W_UNIT, W_BND, W_CMP = 0.6, 0.08, 0.15, float(os.environ.get("PILOT_WCMP", "0.06"))
RESTARTS = 60
from build_metros import ABBR as ST  # noqa: E402  state FIPS -> LODES abbreviation


def main():
    global W_BAL, W_CMP, RESTARTS
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--metros", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; os.makedirs(a.out, exist_ok=True)
    allD = list(csv.DictReader(open(os.path.join(HERE, "districts.csv"))))
    keep = {d["cbsa"] for d in allD} if a.metros == "all" else set(a.metros.split(","))
    D = {d["district_id"]: d for d in allD if d["cbsa"] in keep}
    xw = [r for r in csv.DictReader(open(os.path.join(HERE, "crosswalk_unit_metro.csv"))) if r["district_id"] in D]
    upop = {r["unit_id"]: float(r["pop2025"]) for r in xw}; udist = {r["unit_id"]: r["district_id"] for r in xw}
    ushape = {f["properties"]["unit_id"]: shape(f["geometry"]) for f in json.load(open(os.path.join(HERE, "metro_units.geojson")))["features"]}
    uname = {f["properties"]["unit_id"]: f["properties"]["name"] for f in json.load(open(os.path.join(HERE, "metro_units.geojson")))["features"]}
    SA = {f["properties"]["subarea_id"]: f for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]}
    sapop = {r["subarea_id"]: float(r["pop2025"]) for r in csv.DictReader(open(os.path.join(R, "atlas", "indicators_subareas.csv")))}
    by_unit = collections.defaultdict(list)
    for s, f in SA.items():
        by_unit[f["properties"]["piece_id"]].append(s)
    # blocks
    blk = {}   # id -> dict(dist, unit, pop, geom, name)
    for u, d in udist.items():
        if by_unit.get(u):
            for s in by_unit[u]:
                blk[s] = {"dist": d, "unit": u, "pop": sapop[s], "geom": shapely.make_valid(shape(SA[s]["geometry"])), "name": SA[s]["properties"]["name"]}
        else:
            blk[u] = {"dist": d, "unit": u, "pop": upop[u], "geom": shapely.make_valid(ushape[u]), "name": uname.get(u, u)}
    # tracts -> blocks
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv"))) if r["subarea_id"]}
    t_b = {}
    for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))):
        t = r["tract_geoid"]; b = t_sa.get(t) if t_sa.get(t) in blk else r["unit_id"] if r["unit_id"] in blk else None
        if b:
            t_b[t] = b
    # commuting between blocks (LODES main and aux: jobs in the state, residents in or out of it)
    def flows():
        F = collections.Counter(); sts = sorted({t[:2] for t in t_b} & set(ST))   # Puerto Rico: no LODES
        for s2 in sts:
            for part in ("main", "aux"):
                p = None
                for yr in ("2024", "2023", "2022", "2021"):
                    q = os.path.join(a.cache, f"{ST[s2]}_od_{part}_JT00_{yr}.csv.gz")
                    if os.path.exists(q):
                        p = q; break
                if not p:
                    p = bx.fetch(f"https://lehd.ces.census.gov/data/lodes/LODES8/{ST[s2]}/od/{ST[s2]}_od_{part}_JT00_2024.csv.gz")
                with gzip.open(p, "rt") as fh:
                    rd = csv.reader(fh); next(rd)
                    for w, h, n, *_ in rd:
                        bw, bh = t_b.get(w[:11]), t_b.get(h[:11])
                        if bw and bh and bw != bh and blk[bw]["dist"] == blk[bh]["dist"]:
                            F["|".join(sorted((bw, bh)))] += int(n)
                print(f"  flows {s2} {part}: {len(F):,} pairs", flush=True)
        return dict(F)
    F = bx.cached("pilot district block flows v1 " + a.metros, flows, "LODES 8 OD between district blocks (pilot)")
    F = {tuple(k.split("|")): v for k, v in F.items()}
    out_rows, feats = [], []
    reg_of = lambda d: D[d]["cbsa"] if os.environ.get("PILOT_LEVEL") == "metro" else (D[d]["subregion_id"] or D[d]["cbsa"])
    regions = collections.defaultdict(list)
    for d in D:
        regions[reg_of(d)].append(d)
    from pyproj import Transformer
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
    for b in blk:
        blk[b]["g5070"] = shapely.make_valid(shapely.transform(blk[b]["geom"], lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1]))))
    for rg, ds in sorted(regions.items()):
        bs = sorted(b for b in blk if blk[b]["dist"] in ds)
        P = sum(blk[b]["pop"] for b in bs)
        big = [d for d in ds if sum(blk[b]["pop"] for b in bs if blk[b]["dist"] == d) >= SPLIT_AT]
        if big:
            k = max(len(ds), math.ceil(P / PART_MAX), round(P / PART_AIM))
            parts, info = redistrict(bs, k, blk, F, seed=hash(rg) % 1000)
            note = f"region redrawn: {len(ds)} districts -> {len(parts)} ({info})"
        else:
            parts = [[b for b in bs if blk[b]["dist"] == d] for d in sorted(ds)]; note = "unchanged"
        for i, g in enumerate(sorted(parts, key=lambda g: -max(blk[b]["geom"].centroid.y for b in g))):
            gp = sum(blk[b]["pop"] for b in g); same = [d for d in ds if set(g) == {b for b in bs if blk[b]["dist"] == d}]
            ids = same[0] if same else f"{rg}-{i + 1:02d}"
            nm = D[same[0]]["name"] if same else name_of(g, blk)
            units = sorted({blk[b]["unit"] for b in g})
            out_rows.append({"district_id": ids, "parent_district": "; ".join(sorted({blk[b]["dist"] for b in g})), "cbsa": D[ds[0]]["cbsa"], "subregion_id": D[ds[0]]["subregion_id"],
                             "name": nm, "pop2025": round(gp), "blocks": len(g), "units": len(units), "note": note, "pp": round(pp_of(g, blk), 3),
                             "members": "; ".join(blk[b]["name"] for b in sorted(g, key=lambda b: -blk[b]["pop"])), "members_ids": list(g)})
            geom = unary_union([blk[b]["geom"].buffer(0.0003) for b in g]).buffer(-0.0003).simplify(0.002, preserve_topology=True)
            feats.append({"type": "Feature", "properties": {"district_id": ids, "parent": out_rows[-1]["parent_district"], "cbsa": D[ds[0]]["cbsa"], "name": nm,
                                                            "pop2025": round(gp), "split": not same},
                          "geometry": json.loads(json.dumps(mapping(geom)), parse_float=lambda x: round(float(x), 4))})
    # sub-metros (PILOT_LEVEL=metro): the new districts of each metro that has sub-metros regrouped by the same method,
    # as many as it has now, 0.6-3.5M each
    if os.environ.get("PILOT_LEVEL") == "metro":
        SUB = collections.defaultdict(set)
        for d in D.values():
            if d["subregion_id"]:
                SUB[d["cbsa"]].add(d["subregion_id"])
        sfeats = []
        for c, subs in sorted(SUB.items()):
            rows = [r for r in out_rows if r["cbsa"] == c]
            if all(r["note"] == "unchanged" for r in rows):   # districts not redrawn: today's sub-metros stay
                continue
            pb = {}
            for r, f in zip(out_rows, feats):
                if r["cbsa"] != c:
                    continue
                g = [b for b in r["members_ids"]]
                pb[r["district_id"]] = {"pop": r["pop2025"], "geom": unary_union([blk[b]["geom"] for b in g]), "g5070": unary_union([blk[b]["g5070"] for b in g]),
                                        "unit": r["district_id"], "name": r["name"], "dist": c, "ids": g}
            dof = {b: k_ for k_, v in pb.items() for b in v["ids"]}
            Fd = collections.Counter()
            for (x, y), v in F.items():
                if x in dof and y in dof and dof[x] != dof[y]:
                    Fd[tuple(sorted((dof[x], dof[y])))] += v
            keep = (W_BAL, W_CMP, RESTARTS); W_BAL, W_CMP, RESTARTS = 1.0, float(os.environ.get("PILOT_SUB_WCMP", "1.0")), 300
            ksub = max(2, round(sum(v["pop"] for v in pb.values()) / 1_800_000))
            groups, info = redistrict(sorted(pb), ksub, pb, dict(Fd), seed=7, lo=1_000_000, hi=3_000_000, bounded=True)
            W_BAL, W_CMP, RESTARTS = keep
            for i, g in enumerate(sorted(groups, key=lambda g: -max(pb[x]["geom"].centroid.y for x in g))):
                sid = f"{c}-S{i + 1:02d}"; gp = sum(pb[x]["pop"] for x in g)
                for r in out_rows:
                    if r["district_id"] in g:
                        r["subregion_id"] = sid
                for f in feats:
                    if f["properties"]["district_id"] in g:
                        f["properties"]["sub"] = sid
                geom = unary_union([pb[x]["geom"].buffer(0.0005) for x in g]).buffer(-0.0005).simplify(0.002, preserve_topology=True)
                sfeats.append({"type": "Feature", "properties": {"subregion_id": sid, "cbsa": c, "pop2025": gp, "districts": len(g),
                                                                 "name": name_of(g, pb)}, "geometry": json.loads(json.dumps(mapping(geom)), parse_float=lambda x: round(float(x), 4))})
                print(f"   {sid} {gp / 1e6:.2f}M {len(g)} districts pp {pp_of(g, pb):.2f}  {name_of(g, pb)[:60]}")
        json.dump({"type": "FeatureCollection", "features": sfeats}, open(os.path.join(a.out, "subregions_pilot.geojson"), "w"), separators=(",", ":"))
    for r in out_rows:
        r.pop("members_ids", None)
    with open(os.path.join(a.out, "districts_pilot.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out_rows[0])); w.writeheader(); w.writerows(out_rows)
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(a.out, "districts_pilot.geojson"), "w"), separators=(",", ":"))
    for c in sorted(keep):
        old = [d for d in D.values() if d["cbsa"] == c]; new = [r for r in out_rows if r["cbsa"] == c]
        if not new:
            continue
        print(f"{c}: {len(old)} districts -> {len(new)}; largest {max(r['pop2025'] for r in new) / 1e6:.2f}M, smallest {min(r['pop2025'] for r in new) / 1e6:.2f}M")
        for r in new:
            if r["note"] != "unchanged":
                print(f"   {r['district_id']:12} {r['pop2025'] / 1e6:.2f}M {r['blocks']:2} blocks {r['units']} units pp {r['pp']:.2f}  {r['name'][:46]:46} {r['note']}")


def adjacency(bs, blk):
    G = {b: {} for b in bs}
    for x, y in itertools.combinations(bs, 2):
        gx, gy = blk[x]["geom"], blk[y]["geom"]
        if gx.buffer(0.002).intersects(gy):
            L = gx.boundary.buffer(0.002).intersection(gy.boundary).length
            if L > 0.0005 or gx.distance(gy) < 0.0005:
                G[x][y] = G[y][x] = max(L, 0.0005)
    return G


def connected(g, A):
    g = set(g); s = next(iter(g)); seen = {s}; st = [s]
    while st:
        x = st.pop()
        for y in A[x]:
            if y in g and y not in seen:
                seen.add(y); st.append(y)
    return len(seen) == len(g)


def split(bs, k, blk, F, A=None):
    """the best contiguous split of blocks into k parts (two at a time), or None"""
    A = A or adjacency(bs, blk)
    if k == 1:
        return [bs]
    P = sum(blk[b]["pop"] for b in bs)
    fl = {(x, y): v for (x, y), v in F.items() if x in A and y in A}
    ftot = sum(fl.values()) or 1; Ltot = sum(w for x in A for w in A[x].values()) / 2 or 1
    k1 = k // 2; aim = P * k1 / k
    best = None
    first, rest = bs[0], bs[1:]
    for lab in itertools.product((0, 1), repeat=len(rest)):
        g1 = [first] + [b for b, l in zip(rest, lab) if l == 0]; g2 = [b for b, l in zip(rest, lab) if l == 1]
        if not g2:
            continue
        p1 = sum(blk[b]["pop"] for b in g1); p2 = P - p1
        for ga, gb, pa, pb in ((g1, g2, p1, p2), (g2, g1, p2, p1)):   # ga gets k1 parts
            if pa < PART_MIN * k1 or pb < PART_MIN * (k - k1):
                continue
            if not connected(ga, A) or not connected(gb, A):
                continue
            sa = set(ga)
            fin = sum(v for (x, y), v in fl.items() if (x in sa) == (y in sa)) / ftot
            bal = abs(pa - aim) / P * 2
            ucut = len({blk[b]["unit"] for b in ga} & {blk[b]["unit"] for b in gb})
            bnd = sum(w for x in ga for y, w in A[x].items() if y not in sa) / Ltot
            sc = fin - W_BAL * bal - W_UNIT * ucut - W_BND * bnd
            if best is None or sc > best[0]:
                best = (sc, ga, gb)
            if k1 * 2 == k:
                break   # an even split: the two labellings are the same
    if best is None:
        return None
    _, ga, gb = best
    ra = split(sorted(ga), k1, blk, F, {x: {y: w for y, w in A[x].items() if y in ga} for x in ga})
    rb = split(sorted(gb), k - k1, blk, F, {x: {y: w for y, w in A[x].items() if y in gb} for x in gb})
    return None if ra is None or rb is None else ra + rb


def pp_of(g, blk):
    """Polsby-Popper compactness of a group of blocks: 4 pi area / perimeter^2 (1 = circle)"""
    u = unary_union([blk[b]["g5070"].buffer(60) for b in g]).buffer(-60)
    return 4 * math.pi * u.area / (u.length ** 2) if u.length else 0.0


def redistrict(bs, k, blk, F, seed=0, lo=None, hi=None, bounded=False):
    """Contiguous groups of blocks, k of them, each lo..hi (default PART_MIN..PART_MAX): restarts of population-weighted
    k-means on block centres made contiguous, each improved by moving single boundary blocks while the objective rises:
    J = commuting kept inside - W_BAL x imbalance - W_CMP x mean isoperimetric excess (perimeter^2 / 4 pi area - 1,
    perimeters from block perimeters less the shared edges inside a group) - W_UNIT x extra (unit, group) pairs
    - a size penalty outside lo..hi. Moves are scored incrementally (only the two groups touched change)."""
    import random
    lo = lo or PART_MIN; hi = hi or PART_MAX
    A = adjacency(bs, blk)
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
    restarts = RESTARTS if len(bs) <= 60 else max(24, RESTARTS // 2)

    def pen(p):   # against a typical group's size, so many groups do not dilute it
        return (max(0, lo - p) + max(0, p - hi)) / (P / k) * 2

    def iso(pr, ar):   # isoperimetric excess; bounded: 1 - Polsby-Popper (0-1), so one awkward shape cannot outweigh size
        x = pr * pr / (4 * math.pi * ar) - 1 if ar > 0 else 0.0
        return x / (1 + x) if bounded else x

    def state(lab):
        S = {"pop": collections.Counter(), "per": collections.Counter(), "area": collections.Counter(), "uc": collections.Counter(), "fin": 0.0}
        for b, l in lab.items():
            S["pop"][l] += pop[b]; S["per"][l] += per[b]; S["area"][l] += area[b]; S["uc"][(unit[b], l)] += 1
            for y, w in A[b].items():
                if lab[y] == l:
                    S["per"][l] -= w   # each shared edge inside a group: once from each side
            for y, v in nb[b].items():
                if lab[y] == l and b < y:
                    S["fin"] += v
        return S

    def total(S):
        ls = list(S["pop"])
        return (S["fin"] / ftot - W_BAL * sum(abs(S["pop"][l] - P / k) for l in ls) / P - W_CMP * sum(iso(S["per"][l], S["area"][l]) for l in ls) / k
                - W_UNIT * (sum(1 for v in S["uc"].values() if v > 0) - nu) - sum(pen(S["pop"][l]) for l in ls))

    def delta(lab, S, b, l0, l1):
        """change in J when b moves from l0 to l1"""
        dfin = (sum(v for y, v in nb[b].items() if lab[y] == l1) - sum(v for y, v in nb[b].items() if lab[y] == l0 and y != b)) / ftot
        p0, p1 = S["pop"][l0], S["pop"][l1]
        dbal = (abs(p0 - pop[b] - P / k) + abs(p1 + pop[b] - P / k) - abs(p0 - P / k) - abs(p1 - P / k)) / P
        s0 = sum(w for y, w in A[b].items() if lab[y] == l0 and y != b); s1 = sum(w for y, w in A[b].items() if lab[y] == l1)
        pr0, pr1 = S["per"][l0] - per[b] + 2 * s0, S["per"][l1] + per[b] - 2 * s1
        ar0, ar1 = S["area"][l0] - area[b], S["area"][l1] + area[b]
        diso = (iso(pr0, ar0) + iso(pr1, ar1) - iso(S["per"][l0], S["area"][l0]) - iso(S["per"][l1], S["area"][l1])) / k
        du = (1 if S["uc"][(unit[b], l1)] == 0 else 0) - (1 if S["uc"][(unit[b], l0)] == 1 else 0)
        dpen = pen(p0 - pop[b]) + pen(p1 + pop[b]) - pen(p0) - pen(p1)
        return dfin - W_BAL * dbal - W_CMP * diso - W_UNIT * du - dpen, (pr0, pr1, ar0, ar1, s0, s1)

    def contiguous_fix(lab):
        for _ in range(50):
            changed = False
            for l in set(lab.values()):
                g = [b for b in bs if lab[b] == l]
                comps = components(g, A)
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

    rnd = random.Random(seed); best = None
    for r in range(restarts):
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
                scored = sorted(((delta(lab, S, b, l0, l1), l1) for l1 in cands), key=lambda t: -t[0][0])
                (dv, aux), l1 = scored[0]
                if dv <= 1e-9 or len(components(members[l0] - {b}, A)) > 1:
                    continue
                pr0, pr1, ar0, ar1, s0, s1 = aux
                S["pop"][l0] -= pop[b]; S["pop"][l1] += pop[b]; S["per"][l0], S["per"][l1] = pr0, pr1; S["area"][l0], S["area"][l1] = ar0, ar1
                S["uc"][(unit[b], l0)] -= 1; S["uc"][(unit[b], l1)] += 1
                S["fin"] += (sum(v for y, v in nb[b].items() if lab[y] == l1) - sum(v for y, v in nb[b].items() if lab[y] == l0 and y != b))
                lab[b] = l1; members[l0].discard(b); members[l1].add(b); improved = True
        cur = total(S)
        if best is None or cur > best[0]:
            best = (cur, dict(lab))
    lab = best[1]; G = collections.defaultdict(list)
    for b, l in lab.items():
        G[l].append(b)
    return list(G.values()), f"objective {best[0]:.3f}"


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
    return nm[0] if len(nm) == 1 else f"{nm[0]} & {nm[1]}" + (" +%d" % (len(nm) - 2) if len(nm) > 2 else "")


if __name__ == "__main__":
    main()
