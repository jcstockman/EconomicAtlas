"""Local coherence run (candidate geography 3.1, 2026-12-11; docs/specs/geography-pilot.md, "Coherence run").

Owner's brief: "a local coherence run, including a naming check. PUMAs may provide a weak signal for local groupings.
Allow loosened parity between units in favor of geographic coherence, build bottom-up."

Starts from the released 3.0 geography (regions/pilot/out/geo30_tracts.csv): its community areas (reviewed and named)
are the bottom level and its sub-metros the frame; sub-districts and districts are rebuilt bottom-up by agglomeration:
  seeds         sub-districts from community areas, districts from the new sub-districts; there is no top-down cut
                (3.0 cut the core city into round(A / T) districts first)
  merging       the touching pair of least cost merges first, while one side is under the level's target; above the
                floor only coherent pairs (cost under COHERENT) still merge, so sizes may differ widely
  cost          size (A + B) / T, weak) + town line (W_TOWN) + county line + PUMA (W_PUMA x (1 - overlap): the share of
                activity two groups have in common 2020 PUMAs, a weak signal of local groupings) + settlement mix
                (difference in urban / dense-suburb share) + compactness lost (W_CMP x drop in C = A^2 / 2 pi I)
  lines         as in 3.0: sub-districts stay inside their 3.0 cell (frame, state, county, or a principal city's built-up
                area, enclaves with it); districts inside their sub-metro and state, counties at or over the district
                floor are walls; outlying towns (3.0 rule) join the nearest touching district last
  sizes         loosened: sub-districts 60-300k in metros of 2.5M+ (about 150k aimed at), 40-210k in smaller ones (about
                100k); districts from max(150k, 0.5 T) to min(950k, 1.6 T), T as in 3.0 (300-650k by metro size)
Writes regions/pilot/out31/: tracts31.csv (tract -> community, sub-district, district, sub-metro, as 3.0 IDs where an
area keeps 90% of a 3.0 area's activity both ways, else provisional NEW-<n>), areas31.csv, metrics31.csv.
usage: python3 coherence31.py --cache DIR [--metros all|cbsa,...]
"""
import argparse, collections, csv, heapq, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import pilot_redraw as pr  # noqa: E402

OUT = os.path.join(HERE, "out31")
SD_BANDS = {"large": (150e3, float(os.environ.get("SD_FLOOR_L", 60e3)), 300e3),
            "small": (100e3, float(os.environ.get("SD_FLOOR_S", 40e3)), 210e3)}   # target, floor, ceiling (activity)
# district floor: max(D_FLOOR_ABS, D_FLOOR_REL x target)
D_FLOOR_ABS, D_FLOOR_REL = float(os.environ.get("D_FLOOR_ABS", 150e3)), float(os.environ.get("D_FLOOR_REL", 0.5))
W_TOWN, W_CTY, W_PUMA, W_MIX, W_SIZE = 1.0, 1.0, 0.5, 1.0, 0.6
W_CMP = {"sd": 3.0, "d": 6.0}
COHERENT = float(os.environ.get("COHERENT", 1.25))   # above the floor, a pair merges only if its cost is under this
# shape on full land (every tract its whole land area): rings round a core city and areas strung across mountains or
# desert score low; a merge whose land shape falls under LAND_MIN and is clearly worse than both parts is refused
LAND_MIN = {"sd": 0.20, "d": 0.15}
HOLE_KM = float(os.environ.get("HOLE_KM", 0.5))
SECTOR = {"sd": 75.0, "d": 100.0}; SECTOR_KM = 40.0


def km(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 111.32


class Grp:
    __slots__ = ("m", "A", "mom", "puma", "town", "cty", "urb", "xy", "alive", "frame", "state", "core", "tw", "lm", "ts")


def agglomerate(seeds, nb, T_, LO, HI, wcmp, allowed, extra=lambda a, b: 0.0, whole=lambda a, b: False, land_min=0.0,
                hole=lambda a, b: False):
    """seeds: {id: Grp}; nb: {id: set(ids)}; merges in place, returns {id: Grp} of survivors"""
    def clone(s):
        c = Grp()
        for f in Grp.__slots__:
            if hasattr(s, f):
                v = getattr(s, f)
                setattr(c, f, set(v) if isinstance(v, set) else dict(v) if isinstance(v, dict) else v)
        return c
    G = {k: clone(s) for k, s in seeds.items()}; N = {k: set(nb.get(k, ())) & set(G) for k in G}
    def mix(a, b):
        A = a.A + b.A
        mom = pr.msum([a.mom, b.mom])
        c0 = (pr.cidx(a.mom) * a.A + pr.cidx(b.mom) * b.A) / max(A, 1)
        loss = max(0.0, c0 - pr.cidx(mom))
        ov = sum(min(v / max(a.A, 1), b.puma.get(p, 0) / max(b.A, 1)) for p, v in a.puma.items())
        return (W_SIZE * A / T_ + W_TOWN * (a.town != b.town) + W_CTY * (a.cty != b.cty) + W_PUMA * (1 - ov)
                + W_MIX * abs(a.urb - b.urb) + wcmp * loss + extra(a, b))
    def ok(a, b):
        if a.A + b.A > HI or not allowed(a, b):
            return None
        cl = pr.cidx(pr.msum([a.lm, b.lm]))
        if cl < land_min and cl < min(pr.cidx(a.lm), pr.cidx(b.lm)) - 0.05:
            return None
        if hole(a, b):   # a ring or crescent round another area: its centre of activity lies outside it
            return None
        c = mix(a, b)
        if whole(a, b):   # two parts of a town that fits under the ceiling: the town is made whole first
            return c - W_SIZE * (a.A + b.A) / T_
        if min(a.A, b.A) >= T_:
            return None
        if min(a.A, b.A) >= LO and c >= COHERENT:
            return None
        return c
    h = []; ver = collections.Counter()
    def push(i):
        for j in N[i]:
            if i < j or True:
                c = ok(G[i], G[j])
                if c is not None:
                    # under-floor groups first: their merges are needed, the rest are optional
                    heapq.heappush(h, (0 if (min(G[i].A, G[j].A) < LO or whole(G[i], G[j])) else 1, c, i, j, ver[i], ver[j]))
    for i in G:
        push(i)
    while h:
        _, c, i, j, vi, vj = heapq.heappop(h)
        if i not in G or j not in G or ver[i] != vi or ver[j] != vj:
            continue
        a, b = G[i], G[j]
        if ok(a, b) is None:
            continue
        a.m |= b.m; a.ts |= b.ts; a.A += b.A; a.mom = pr.msum([a.mom, b.mom]); a.lm = pr.msum([a.lm, b.lm])
        for p, v in b.puma.items():
            a.puma[p] = a.puma.get(p, 0) + v
        for p, v in b.tw.items():
            a.tw[p] = a.tw.get(p, 0) + v
        a.urb = (a.urb * (a.A - b.A) + b.urb * b.A) / max(a.A, 1)
        a.xy = ((a.xy[0] * (a.A - b.A) + b.xy[0] * b.A) / max(a.A, 1), (a.xy[1] * (a.A - b.A) + b.xy[1] * b.A) / max(a.A, 1))
        if b.A > (a.A - b.A):   # the larger part names the town and county
            a.town, a.cty = b.town, b.cty
        del G[j]
        N[i] = (N[i] | N[j]) - {i, j}
        for k in N[j]:
            if k in N:
                N[k].discard(j)
                if k != i:
                    N[k].add(i)
        del N[j]
        ver[i] += 1
        push(i)
    return G, N


def main():
    if os.environ.get("PYTHONHASHSEED") != "0":
        os.environ["PYTHONHASHSEED"] = "0"
        os.execv(sys.executable, [sys.executable] + sys.argv)
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--metros", default="all"); ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(R, "metros")); sys.path.insert(0, os.path.join(R, "pieces"))
    import build_crosswalk as bx
    bx.CACHE = a.cache
    import tract_land as tl
    pairs, gaps = tl.pairs(), tl.gaps()
    rows = list(csv.DictReader(open(os.path.join(a.cache, "pilot_tracts.csv"))))
    for r in rows:
        for k in ("pop", "jobs", "land", "x", "y"):
            r[k] = float(r[k])
    g30 = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(HERE, "out", "geo30_tracts.csv")))}
    puma = {}
    with open(os.path.join(a.cache, "2020_Census_Tract_to_2020_PUMA.txt"), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            puma[r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]] = r["STATEFP"] + r["PUMA5CE"]
    titles = {r["cbsa"]: r["cbsa_title"] for r in csv.DictReader(open(os.path.join(R, "metros", "districts.csv")))}
    OUTD = a.out; os.makedirs(OUTD, exist_ok=True)
    metros = sorted({r["metro"] for r in rows}) if a.metros == "all" else a.metros.split(",")
    out_rows, metrics = [], []
    for m in metros:
        mr = [r for r in rows if r["metro"] == m and r["t"] in g30]
        g = pr.G(mr, pairs, gaps, titles[m]); T = g.T
        big = g.P >= 2.5e6
        SDT, SDLO, SDHI = SD_BANDS["large" if big else "small"]
        Tg = pr.district_target(g.P); DLO = max(D_FLOOR_ABS, D_FLOOR_REL * Tg); DHI = min(950e3, 1.6 * Tg)
        lat0 = sum(r["y"] for r in T.values()) / len(T); kx = 111.32 * math.cos(math.radians(lat0))
        mom = {}; lmom = {}
        for t, r in T.items():
            ar = min(r["land"], r["pop"] / 100.0) * 2.59; X = r["x"] * kx; Y = r["y"] * 111.32
            mom[t] = (ar, ar * X, ar * Y, ar * (X * X + Y * Y) + ar * ar / (2 * math.pi))
            al = max(r["land"], 0.01) * 2.59
            lmom[t] = (al, al * X, al * Y, al * (X * X + Y * Y) + al * al / (2 * math.pi))
        # ring test: the merged group's activity centre falls on a tract outside it, with none of its own tracts within
        # HOLE_KM: a ring or crescent round a city (or a group strung round a bay or mountain)
        from shapely import STRtree
        from shapely.geometry import Point
        tl_ = sorted(T); pts = [Point(T[t]["x"] * kx, T[t]["y"] * 111.32) for t in tl_]; tree = STRtree(pts)
        def hole(x, y):
            A = x.A + y.A
            cx = (x.xy[0] * x.A + y.xy[0] * y.A) / A * kx; cy = (x.xy[1] * x.A + y.xy[1] * y.A) / A * 111.32
            near = tl_[int(tree.nearest(Point(cx, cy)))]
            if near in x.ts or near in y.ts:
                return False
            for i in tree.query(Point(cx, cy).buffer(HOLE_KM)):
                if tl_[int(i)] in x.ts or tl_[int(i)] in y.ts:
                    return False
            return True
        # sectors round principal cities (100k+): two pieces lying in directions from a city's centre more than SECTOR
        # degrees apart, both within SECTOR_KM of it, do not merge (crescents and horseshoes round the city)
        centres = []
        for j in g.principal:
            ts_ = [t for t in T if T[t]["jur"] == j]
            Pj = sum(T[t]["pop"] for t in ts_)
            if Pj >= 100e3:
                w_ = sum(T[t]["act"] for t in ts_)
                centres.append((j, sum(T[t]["x"] * T[t]["act"] for t in ts_) / w_, sum(T[t]["y"] * T[t]["act"] for t in ts_) / w_))
        def sector_bad(x, y, maxdeg):
            for j, cx0, cy0 in centres:
                if x.town == j or y.town == j:
                    continue
                angs = []
                for q in (x, y):
                    dx = (q.xy[0] - cx0) * kx; dy = (q.xy[1] - cy0) * 111.32
                    if math.hypot(dx, dy) > SECTOR_KM:
                        break
                    angs.append(math.degrees(math.atan2(dy, dx)))
                else:
                    dd = abs(angs[0] - angs[1]) % 360
                    if min(dd, 360 - dd) > maxdeg:
                        return True
            return False
        frame = {t: (g30[t]["subregion_id"] or "M") for t in T}
        comm = {t: g30[t]["community_id"] for t in T}
        sd30 = {t: g30[t]["subdistrict_id"] for t in T}
        d30 = {t: g30[t]["district_id"] for t in T}
        by = collections.defaultdict(list)
        for t, c in comm.items():
            by[c].append(t)
        # cells: each 3.0 sub-district lies in one cell (frame, state, county or principal city with its enclaves), so a
        # community's cell is its 3.0 sub-district's: the majority of (frame, principal city or county) over its tracts
        bigp = {j for j in g.principal if sum(r["pop"] for r in T.values() if r["jur"] == j) <= pr.SM_MAX}
        def ck(t):
            r = T[t]
            return (frame[t], r["jur"]) if r["jur"] in bigp and r["st"] not in ("exurb", "rural") else (frame[t], t[:5])
        sdcell = {}
        tmp = collections.defaultdict(collections.Counter)
        for t in T:
            tmp[sd30[t]][ck(t)] += T[t]["pop"] + 1e-6
        for s, c in tmp.items():
            sdcell[s] = c.most_common(1)[0][0]
        # community adjacency from main pieces (as in 3.0)
        main_t = set()
        for c, ts in by.items():
            st = set(ts)
            main_t |= max(pr.comps(st, lambda x: g.nbrs(x) & st), key=lambda q: (sum(T[t]["pop"] for t in q), len(q)))
        cnb = collections.defaultdict(set)
        for t in main_t:
            for n in g.nbrs(t):
                if n in main_t and comm[n] != comm[t]:
                    cnb[comm[t]].add(comm[n])
        def mk(ts, key):
            G_ = Grp(); G_.m = {key}; G_.ts = set(ts); G_.A = sum(T[t]["act"] for t in ts) or 1.0
            G_.mom = pr.msum(mom[t] for t in ts); G_.lm = pr.msum(lmom[t] for t in ts); G_.puma = collections.Counter()
            tc = collections.Counter(); cc = collections.Counter()
            for t in ts:
                G_.puma[puma.get(t, "?")] += T[t]["act"]
                r = T[t]; tc[r["jur"] or ("C" + r["place"] if r["place"] else "U" + r["county"])] += r["pop"] + 1e-6
                cc[t[:5]] += r["pop"] + 1e-6
            G_.puma = dict(G_.puma); G_.town = tc.most_common(1)[0][0]; G_.cty = cc.most_common(1)[0][0]
            G_.tw = {k: v for k, v in tc.items() if not k.startswith(("U", "C"))}
            P = sum(T[t]["pop"] for t in ts)
            G_.urb = sum(T[t]["pop"] for t in ts if T[t]["st"] in pr.URBANISH) / max(P, 1)
            w = sum(T[t]["act"] + 1 for t in ts)
            G_.xy = (sum(T[t]["x"] * (T[t]["act"] + 1) for t in ts) / w, sum(T[t]["y"] * (T[t]["act"] + 1) for t in ts) / w)
            G_.frame = frame[ts[0]]; G_.state = ts[0][:2]
            return G_
        # ---- sub-districts: within cells first, then under-floor leftovers across county lines in the frame and state
        seeds = {c: mk(ts, c) for c, ts in by.items()}
        # a town that fits is made whole first: two groups that each hold 2,000+ of its residents merge before any other
        # pair (towns by residents: 30k+ towns are what the split counts measure)
        town_pop = collections.Counter()
        for t, r in T.items():
            if r["jur"]:
                town_pop[r["jur"]] += r["pop"]
        def shared(x, y, cap):
            return any(min(v, y.tw.get(k, 0)) >= 2000 and town_pop[k] <= cap for k, v in x.tw.items())
        sd_whole = lambda x, y: shared(x, y, 0.9 * SDHI)
        ccell = {c: sdcell[sd30[by[c][0]]] for c in by}
        G1, N1 = agglomerate(seeds, cnb, SDT, SDLO, SDHI, W_CMP["sd"], lambda x, y: ccell[next(iter(x.m))] == ccell[next(iter(y.m))],
                             whole=sd_whole, land_min=LAND_MIN["sd"], hole=lambda x, y: hole(x, y) or sector_bad(x, y, SECTOR["sd"]))
        G1, N1 = agglomerate(G1, N1, SDT, SDLO, SDHI * 1.15, W_CMP["sd"],
                             lambda x, y: x.frame == y.frame and x.state == y.state and min(x.A, y.A) < SDLO, land_min=LAND_MIN["sd"], hole=lambda x, y: hole(x, y) or sector_bad(x, y, SECTOR["sd"]))
        for k in sorted(G1, key=lambda k: G1[k].A):   # orphans under a quarter of the floor: nearest in the frame
            if k in G1 and G1[k].A < 0.25 * SDLO:
                oth = [j for j in G1 if j != k and G1[j].frame == G1[k].frame and G1[j].A >= 0.25 * SDLO]
                if oth:
                    j = min(oth, key=lambda j: km(G1[j].xy, G1[k].xy)); G1[j].m |= G1[k].m; G1[j].A += G1[k].A
                    G1[j].mom = pr.msum([G1[j].mom, G1[k].mom]); G1[j].lm = pr.msum([G1[j].lm, G1[k].lm]); del G1[k]
        sd_of = {}
        for k, s in G1.items():
            for c in s.m:
                sd_of[c] = k
        # ---- districts from sub-districts
        sdnb = collections.defaultdict(set)
        for c, ns in cnb.items():
            for n in ns:
                if sd_of[c] != sd_of[n]:
                    sdnb[sd_of[c]].add(sd_of[n])
        sdts = {k: [t for c in s.m for t in by[c]] for k, s in G1.items()}
        seeds2 = {k: mk(ts, k) for k, ts in sdts.items()}
        cty_act = collections.Counter()
        for k, s in seeds2.items():
            cty_act[(s.frame, s.cty)] += s.A
        urb_sd = [k for k, s in seeds2.items() if s.urb >= 0.5]
        outlying = set()
        if urb_sd:
            for k, s in seeds2.items():
                if s.town not in bigp and s.urb < 0.25 and s.A < pr.OUTLYING_MAX and (
                        min(km(s.xy, seeds2[j].xy) for j in urb_sd) > pr.OUTLYING_KM or pr.cidx(s.mom) < 0.1):
                    outlying.add(k)
        def allowed_d(x, y):
            if x.frame != y.frame:
                return False
            if x.state != y.state and min(x.A, y.A) >= DLO:
                return False
            if x.cty != y.cty and cty_act[(x.frame, x.cty)] >= DLO and cty_act[(y.frame, y.cty)] >= DLO:
                return False
            return True
        core_pen = lambda x, y: 1.0 * ((x.town in bigp) != (y.town in bigp))   # a principal city keeps to itself first
        inner = {k: s for k, s in seeds2.items() if k not in outlying}
        jact = collections.Counter()
        for k, s_ in seeds2.items():
            jact[(s_.frame, s_.town)] += s_.A
        d_whole = lambda x, y: shared(x, y, 0.9 * DHI) and allowed_d(x, y)
        nb_in = {k: sdnb[k] & set(inner) for k in inner}
        G2, N2 = agglomerate(inner, nb_in, Tg, DLO, DHI, W_CMP["d"], allowed_d, core_pen, whole=d_whole, land_min=LAND_MIN["d"], hole=lambda x, y: hole(x, y) or sector_bad(x, y, SECTOR["d"]))
        G2, N2 = agglomerate(G2, N2, Tg, DLO, DHI * 1.1, W_CMP["d"], lambda x, y: x.frame == y.frame and min(x.A, y.A) < DLO, core_pen, land_min=LAND_MIN["d"], hole=lambda x, y: hole(x, y) or sector_bad(x, y, SECTOR["d"]))
        # still under the floor (hemmed in by big neighbours): join the touching district in the frame with most residents
        # in common PUMAs and the shortest shared line, at any size; a pair over the ceiling is re-cut in two below.
        # Areas joined to the rest only across water (islands) stay as size exceptions.
        for k in sorted([k for k in G2 if G2[k].A < DLO], key=lambda k: G2[k].A):
            if k not in G2 or G2[k].A >= DLO:
                continue
            cand = [j for j in N2.get(k, ()) if j in G2 and G2[j].frame == G2[k].frame]
            if not cand:
                continue
            x = G2[k]
            j = max(cand, key=lambda j: sum(min(v / x.A, G2[j].puma.get(p, 0) / G2[j].A) for p, v in x.puma.items()) - G2[j].A / DHI)
            y = G2[j]; y.m |= x.m; y.A += x.A; y.mom = pr.msum([y.mom, x.mom])
            for p, v in x.puma.items():
                y.puma[p] = y.puma.get(p, 0) + v
            N2[j] = (N2[j] | N2[k]) - {j, k}
            for q in N2[k]:
                if q in N2:
                    N2[q].discard(k)
                    if q != j:
                        N2[q].add(j)
            del G2[k]; del N2[k]
        d_of = {}
        for k, d in G2.items():
            for i in d.m:
                d_of[i] = k
        todo = set(outlying)
        while todo:   # outlying towns: closest first, to the touching district whose nearest sub-district is closest
            best = None
            for i in todo:
                for j in sdnb[i]:
                    if j in d_of:
                        dd = km(seeds2[i].xy, seeds2[j].xy)
                        if best is None or dd < best[0]:
                            best = (dd, i, d_of[j])
            if best is None:
                for i in todo:
                    cand = [k for k in G2 if G2[k].frame == seeds2[i].frame] or list(G2)
                    k = min(cand, key=lambda k: km(G2[k].xy, seeds2[i].xy)); best = (0, i, k); break
            _, i, k = best
            G2[k].m.add(i); G2[k].A += seeds2[i].A; G2[k].mom = pr.msum([G2[k].mom, seeds2[i].mom]); d_of[i] = k; todo.discard(i)
        # districts still over the ceiling, and sub-metros left with one district of twice the floor, are cut in two
        for k in list(G2):
            d = G2[k]; f_n = sum(1 for x in G2.values() if x.frame == d.frame)
            if (d.A > DHI and len(d.m) > 1) or (d.frame != "M" and f_n == 1 and d.A >= 2 * DLO and len(d.m) > 1):
                parts = pr.split_balanced(d.m, max(2, round(d.A / Tg)) if d.A > DHI else 2, lambda i: seeds2[i].A, lambda i: seeds2[i].xy, lambda i: sdnb[i] & d.m)
                if len(parts) > 1:
                    del G2[k]
                    for n, p_ in enumerate(parts):
                        G2[f"{k}.{n}"] = mk([t for i in p_ for t in sdts[i]], f"{k}.{n}"); G2[f"{k}.{n}"].m = set(p_)
        # rings left by the forced steps (under-floor joins, outlying towns, cuts): a district whose activity centre lies
        # outside it is cut in two balanced parts, repeatedly while a part is still a ring and both halves keep 60% of the floor
        for _ in range(3):
            for k in list(G2):
                d = G2[k]
                if len(d.m) < 2:
                    continue
                x = mk([t for i in d.m for t in sdts[i]], k); x.m = set(d.m)
                half = Grp(); half.A = 0.0; half.ts = set(); half.xy = x.xy
                if not hole(x, half):
                    continue
                parts = pr.split_balanced(d.m, 2, lambda i: seeds2[i].A, lambda i: seeds2[i].xy, lambda i: sdnb[i] & d.m)
                if len(parts) == 2 and min(sum(seeds2[i].A for i in p_) for p_ in parts) >= 0.6 * DLO:
                    del G2[k]
                    for n, p_ in enumerate(parts):
                        G2[f"{k}.r{n}"] = mk([t for i in p_ for t in sdts[i]], f"{k}.r{n}"); G2[f"{k}.r{n}"].m = set(p_)
        # repair: detached fragments of a district move to the smallest touching district in the frame
        for _ in range(3):
            d_of = {i: k for k, d in G2.items() for i in d.m}; moved = False
            for k, d in list(G2.items()):
                cs = sorted(pr.comps(d.m, lambda i: sdnb[i] & d.m), key=lambda q: -sum(seeds2[i].A for i in q))
                for q in cs[1:]:
                    cand = {d_of[j] for i in q for j in sdnb[i] if d_of.get(j) not in (None, k) and G2[d_of[j]].frame == d.frame}
                    if cand:
                        k2 = min(cand, key=lambda x: G2[x].A); G2[k2].m |= q; d.m -= q; moved = True
            for k in [k for k, d in G2.items() if not d.m]:
                del G2[k]
            if not moved:
                break
        for k, d in G2.items():
            d.A = sum(seeds2[i].A for i in d.m)
        d_of = {i: k for k, d in G2.items() for i in d.m}
        for t in T:
            c = comm[t]; s = sd_of[c]
            out_rows.append(dict(tract_geoid=t, cbsa=m, community_id=c, sd=s, district=d_of[s], subregion_id=g30[t]["subregion_id"],
                                 sd30=sd30[t], d30=d30[t], act=T[t]["act"], pop=T[t]["pop"]))
        sa = sorted(s.A for s in G1.values()); da = sorted(d.A for d in G2.values())
        cv = lambda xs: (sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / len(xs)) ** 0.5 / (sum(xs) / len(xs)) if xs else 0
        metrics.append(dict(cbsa=m, title=titles[m], pop=round(g.P), sd30=len(set(sd30.values())), sd31=len(G1), d30=len(set(d30.values())), d31=len(G2),
                            sd_min=round(sa[0]), sd_max=round(sa[-1]), sd_cv=round(cv(sa), 3), d_min=round(da[0]), d_max=round(da[-1]), d_cv=round(cv(da), 3)))
        print(f"{m} {titles[m][:34]:34s} sub-districts {len(set(sd30.values()))}->{len(G1)} ({sa[0]/1e3:.0f}-{sa[-1]/1e3:.0f}k)  "
              f"districts {len(set(d30.values()))}->{len(G2)} ({da[0]/1e3:.0f}-{da[-1]/1e3:.0f}k; band {DLO/1e3:.0f}-{DHI/1e3:.0f}k)", flush=True)
    import pickle
    pickle.dump(out_rows, open(os.path.join(OUTD, "raw31.pkl"), "wb"))
    w = csv.DictWriter(open(os.path.join(OUTD, "metrics31.csv"), "w"), fieldnames=list(metrics[0])); w.writeheader(); w.writerows(metrics)


if __name__ == "__main__":
    main()
