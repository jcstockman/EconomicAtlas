"""Geography pilot (docs/specs/geography-pilot.md, 2026-12-11): the owner's rules redrawn bottom-up in five metros, so
every level nests exactly: community area < sub-district < district < sub-metro.

Rules (decided 2026-12-11, from the geography review):
  weights      community areas on residents; sub-districts, districts and sub-metros on activity = residents + jobs / 3,
               scaled so each metro's total equals its residents (LODES 2024 jobs at the workplace)
  frame        sub-metros (metros of 2.5M+) start from the release 2.1 natural plan; a city that fits under 4.5M is moved
               whole into the sub-metro holding most of it if it is a principal city (named in the CBSA title), else
               each of its county parts goes whole to the sub-metro holding most of that part (counties win for suburbs)
  cells        sub-districts never cross a frame, state or county line, except that a principal city of 4.5M or less is
               one cell across its counties (principal cities win over counties)
  communities  rebuilt inside each cell and town: a town (incorporated place, governing town or township; CDPs and the
               unincorporated county remainder as soft units) that fits its density's ceiling is one area; bigger ones
               keep today's community areas clipped to the town, cut to the ceiling or merged to the floor; areas below
               the floor join a touching area of the cell (same county first). Targets by settlement type of the area's
               residents: urban 15k (8-25k), dense suburb and suburb 20k (10-35k), exurb 15k (8-25k), rural 10k (5-20k).
               Today's special land-use areas (parks, airports, bases, campuses) are kept as they are.
  sub-districts whole towns: a town up to 1.25 x 250k activity stays whole, bigger ones are cut into about 175k parts; the
               unincorporated county remainder is cut the same way; parts under 80k join a touching sub-district of the
               cell (same town, then same county, then the smallest result)
  districts    target by metro size (activity): under 1M 300k, 1-2.5M 400k, 2.5-5M 500k, 5M+ 650k; floor max(200k, 0.6 T),
               ceiling min(900k, 1.4 T). The core (first-named principal city, if 4.5M or less) is drawn first, from its
               own sub-districts only: one district if it fits, else round(A / T) districts. Other principal cities and
               towns that fit stay whole. Counties at or over the floor are walls; smaller counties join neighbours.
               Agglomerative: the smallest district below its target joins the touching neighbour of least cost
               (size, settlement-mix difference, distance), never across a state or frame line.
Compactness (v2) is weighed against whole towns throughout: see COMPACT_MIN, W_TOWN, W_COMPACT.
Writes regions/pilot/out/: pilot_tracts.csv (tract -> new community, sub-district, district, sub-metro), pilot_areas.csv
(every new area with residents, jobs, activity, settlement shares, members), pilot_metrics.csv (old against new).
usage: python3 pilot_redraw.py --cache DIR [--metros 35620,12060,38060,29820,36420]
"""
import argparse, collections, csv, math, os, pickle, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
OUT = os.path.join(HERE, "out")
WJ = 1 / 3
TYPE_T = {"urban": (15e3, 8e3, 25e3), "dense_suburb": (20e3, 10e3, 35e3), "suburb": (20e3, 10e3, 35e3),
          "exurb": (15e3, 8e3, 25e3), "rural": (10e3, 5e3, 20e3), "small_town": (20e3, 10e3, 35e3), "": (20e3, 10e3, 35e3)}
# sub-district sizes by metro tier (activity at 3:1): 2.5M+ metros (those with sub-metros) about 150k (cut at 175k,
# 80-250k, a compact town whole to 1.25 x 250k); smaller metros, whose districts are 300-400k, about 100k (cut at
# 115k, 55-170k, whole to 1.25 x 170k)
SD_TIERS = {"large": (175e3, 80e3, 250e3), "small": (115e3, 55e3, 170e3)}
SM_MAX = 4.5e6
URBANISH = ("urban", "dense_suburb")
OUTLYING_KM = 25   # an outlying sub-district's centre is this far from every urban-majority sub-district
OUTLYING_MAX = 60e3   # and has under this much activity (residents + jobs/3)
# compactness (2026-12-11, "slightly loosen keep-towns-whole in favour of compactness"): C = A^2 / (2 pi I), the settled
# land squared over its moment of inertia about its centre (1 for a disc, near 0 for long or scattered shapes), from
# tract internal points, each tract a disc of its land but at most its residents / 100 per square mile, so empty
# desert, forest and farmland do not decide a shape. A town stays whole only when its shape scores
# COMPACT_MIN or more; merges weigh a town line (W_TOWN) against the compactness lost (W_COMPACT).
COMPACT_MIN, W_TOWN, W_COMPACT = 0.30, 0.6, 2.0
W_COMPACT_D = float(os.environ.get("W_COMPACT_D", 8.0))   # compactness weighs more in the district merge (national run: 0.636 -> 0.646 for 3 more towns split)


def msum(ms):
    a = x = y = q = 0.0
    for m in ms:
        a += m[0]; x += m[1]; y += m[2]; q += m[3]
    return (a, x, y, q)


def cidx(m):
    a, x, y, q = m
    if a <= 0:
        return 1.0
    i = q - (x * x + y * y) / a
    return min(1.0, a * a / (2 * math.pi * i)) if i > 0 else 1.0


def district_target(p):
    return 300e3 if p < 1e6 else 400e3 if p < 2.5e6 else 500e3 if p < 5e6 else 650e3


class G:
    """tracts of one metro, their adjacency and helpers"""

    def __init__(self, rows, pairs, gaps, title):
        self.T = {r["t"]: r for r in rows}
        P = sum(r["pop"] for r in rows); J = sum(r["jobs"] for r in rows); f = P / (P + WJ * J)
        for r in rows:
            r["act"] = (r["pop"] + WJ * r["jobs"]) * f
        self.P = P
        self.adj = collections.defaultdict(set)
        for (a, b), (land, _) in pairs.items():
            if a in self.T and b in self.T and land >= 0.15:
                self.adj[a].add(b); self.adj[b].add(a)
        for (a, b), km in gaps.items():   # bridged water: joined when the water is under 0.5 km, touching to 2 km
            if a in self.T and b in self.T and km < 0.5:
                self.adj[a].add(b); self.adj[b].add(a)
        self.touch = collections.defaultdict(set)
        for (a, b), km in gaps.items():
            if a in self.T and b in self.T and km <= 2.0:
                self.touch[a].add(b); self.touch[b].add(a)
        names = [n.strip() for n in title.split(",")[0].split("-") if n.strip()]
        byname = collections.defaultdict(float); idof = {}
        for r in rows:
            if r["jur"]:
                byname[r["jname"]] += r["pop"]; idof[r["jname"]] = r["jur"]
        self.principal = []
        for n in names:
            cand = [k for k in byname if re.sub(r" (city|town|village|borough|CDP)$", "", k) == n]
            if cand:
                self.principal.append(idof[max(cand, key=lambda k: byname[k])])
        self.core = self.principal[0] if self.principal else None

    def nbrs(self, t, strict=False):
        return self.adj[t] if strict else self.adj[t] | self.touch[t]


def comps(nodes, nb):
    nodes = set(nodes); out = []
    while nodes:
        s = nodes.pop(); g = {s}; st = [s]
        while st:
            u = st.pop()
            for v in nb(u) & nodes:
                nodes.discard(v); g.add(v); st.append(v)
        out.append(g)
    return out


def split_balanced(units, k, w, xy, nb):
    """cut a set of units into k contiguous parts of about equal weight: recursive bisection, trying both axes and the
    cut points around the weight target, with stray pieces of a cut handed to the touching part; the most even wins"""
    units = set(units)
    if k <= 1 or len(units) <= 1:
        return [units]
    ys = [xy(u)[1] for u in units]; kx = math.cos(math.radians(sum(ys) / len(ys)))
    tot = sum(w(u) for u in units); k1 = k // 2; goal = tot * k1 / k
    xs = [xy(u)[0] for u in units]
    long_ax = 0 if (max(xs) - min(xs)) * kx >= (max(ys) - min(ys)) else 1
    best = {}
    for axis in (long_ax, 1 - long_ax):
        order = sorted(units, key=lambda u: xy(u)[axis] * (kx if axis == 0 else 1)); acc = 0.0; cum = []
        for u in order:
            acc += w(u); cum.append(acc)
        n0 = min(range(len(order) - 1), key=lambda n: abs(cum[n] - goal)) if len(order) > 1 else 0
        for n in range(max(0, n0 - 2), min(len(order) - 1, n0 + 3)):
            a = set(order[:n + 1]); b = units - a
            for side, other in ((a, b), (b, a)):   # keep each side connected: smaller components go to the other side
                cs = comps(side, lambda u: nb(u) & side)
                if len(cs) > 1:
                    cs.sort(key=lambda c: -sum(w(u) for u in c))
                    for c in cs[1:]:
                        if any(nb(u) & other for u in c):
                            side -= c; other |= c
            if not a or not b:
                continue
            err = abs(sum(w(u) for u in a) - goal)
            if axis not in best or err < best[axis][0]:
                best[axis] = (err, a, b)
    if not best:
        return [units]
    # the longer axis keeps parts compact; the other is used only when the longer one cannot cut within 15% of the goal
    pick = best[long_ax] if long_ax in best and best[long_ax][0] <= 0.15 * goal else min(best.values(), key=lambda x: x[0])
    _, a, b = pick
    return split_balanced(a, k1, w, xy, nb) + split_balanced(b, k - k1, w, xy, nb)


def dominant(ts, T):
    c = collections.Counter()
    for t in ts:
        c[T[t]["st"]] += T[t]["pop"]
    return c.most_common(1)[0][0] if c else ""


def build(g, sm_frame):
    T = g.T
    SD_T, SD_LO, SD_HI = SD_TIERS["large" if g.P >= 2.5e6 else "small"]; SD_WHOLE = 1.25 * SD_HI
    lat0 = sum(r["y"] for r in T.values()) / len(T); kx = 111.32 * math.cos(math.radians(lat0))
    mom = {}
    for t, r in T.items():
        a = min(r["land"], r["pop"] / 100.0) * 2.59; X = r["x"] * kx; Y = r["y"] * 111.32   # settled land: at most pop / 100 sq mi
        mom[t] = (a, a * X, a * Y, a * (X * X + Y * Y) + a * a / (2 * math.pi))
    tc = lambda ts: cidx(msum(mom[t] for t in ts))
    big_principal = {j for j in g.principal if sum(r["pop"] for r in T.values() if r["jur"] == j) <= SM_MAX}
    # ---- frame: sub-metros, with towns kept whole (principal cities across counties, suburbs within each county; a
    # principal city of a district's size or more keeps the curated sub-metro lines)
    frame = {t: (sm_frame.get(t) or "M") for t in T}
    if any(v != "M" for v in frame.values()):
        groups = collections.defaultdict(list)
        for t, r in T.items():
            if r["jur"]:
                key = (r["jur"],) if r["jur"] in big_principal else (r["jur"], r["county"])
                groups[key].append(t)
        for key, ts in groups.items():
            if sum(T[t]["pop"] for t in ts) > SM_MAX:
                continue
            # a principal city big enough for districts of its own follows the curated sub-metro lines (Los Angeles's
            # valleys, Chicago's sides, Houston): kept whole it would swallow the sub-metros drawn inside it
            if key[0] in big_principal and len(key) == 1 and sum(T[t]["pop"] for t in ts) >= district_target(g.P):
                continue
            c = collections.Counter()
            for t in ts:
                c[frame[t]] += T[t]["pop"]
            best = c.most_common(1)[0][0]
            for t in ts:
                frame[t] = best
    # ---- enclaves: towns ringed only by the core city (or by it and other enclaves) are integrated into the core, whole
    enclave = set()
    if g.core in big_principal:
        jt = collections.defaultdict(set)
        for t, r in T.items():
            if r["jur"] and r["jur"] != g.core:
                jt[r["jur"]].add(t)
        cand = set(jt)
        changed = True
        while changed:
            changed = False
            for j in list(cand):
                out = {n for t in jt[j] for n in g.nbrs(t)} - jt[j]
                if not out or any(T[n]["jur"] != g.core and T[n]["jur"] not in cand for n in out):
                    cand.discard(j); changed = True
        enclave = cand
        core_frame = collections.Counter(frame[t] for t, r in T.items() if r["jur"] == g.core).most_common(1)[0][0]
        for j in enclave:
            for t in jt[j]:
                frame[t] = core_frame
        g.enclaves = sorted(next(T[t]["jname"] for t in jt[j]) for j in enclave)
    # ---- cells
    # a principal city's built-up area is one cell; only its largest connected piece counts (with the enclaves it rings),
    # and detached parts (Kingwood and Clear Lake in Houston) are drawn with their county
    built = collections.defaultdict(set)
    for t, r in T.items():
        if r["jur"] in big_principal and r["st"] not in ("exurb", "rural"):
            built[(frame[t], r["jur"])].add(t)
    detached = set()
    for (f_, j), ts in built.items():
        if j == g.core:
            ts = ts | {t for t, r in T.items() if r["jur"] in enclave}
        cs = sorted(comps(ts, lambda x: g.nbrs(x) & ts), key=lambda c: -sum(T[t]["pop"] for t in c))
        for c in cs[1:]:
            c = {t for t in c if T[t]["jur"] == j}
            detached |= c
            # it takes the sub-metro of the areas around it, so it can join a district it touches
            around = collections.Counter(frame[n] for t in c for n in g.nbrs(t) if n not in c and T[n]["jur"] != j)
            if around:
                f2 = around.most_common(1)[0][0]
                for t in c:
                    frame[t] = f2
    # every sub-metro in one piece: a part cut off from its sub-metro (Culver City once Los Angeles is kept whole) takes
    # the sub-metro around it; islands with no neighbour stay
    for _ in range(3):
        moved = False
        byf = collections.defaultdict(set)
        for t in T:
            byf[frame[t]].add(t)
        for f_, ts in byf.items():
            if f_ == "M":
                continue
            cs = sorted(comps(ts, lambda x: g.nbrs(x) & ts), key=lambda c: -sum(T[t]["pop"] + 1 for t in c))
            for c in cs[1:]:
                around = collections.Counter(frame[n] for t in c for n in g.nbrs(t) if n not in ts)
                if around:
                    f2 = around.most_common(1)[0][0]
                    for t in c:
                        frame[t] = f2
                    moved = True
        if not moved:
            break
    def cellkey(t):
        r = T[t]
        if r["jur"] in enclave:
            return (frame[t], g.core)
        # the core is the built-up principal city: its exurban and rural fringe (annexed farmland, desert, forest) is
        # drawn with the county around it, so it can join the suburbs it touches (compactness over whole towns)
        core_like = r["jur"] in big_principal and r["st"] not in ("exurb", "rural") and t not in detached
        return (frame[t], r["jur"] if core_like else (r["t"][:2], r["county"]))
    cell = {t: cellkey(t) for t in T}
    # soft unit for communities: town, else CDP, else the county remainder
    def ukey(t):
        r = T[t]
        return r["jur"] or ("C" + r["place"] if r["place"] else "U" + r["county"])
    # ---- community areas
    comm = {}; cid = 0
    def new_area(ts):
        nonlocal cid
        cid += 1
        for t in ts:
            comm[t] = cid
        return cid
    pop = lambda ts: sum(T[t]["pop"] for t in ts)
    xy = lambda t: (T[t]["x"], T[t]["y"])
    # specials: today's special areas, clipped to cells
    sp = collections.defaultdict(list)
    for t, r in T.items():
        if r["special"]:
            sp[(r["comm"], cell[t])].append(t)
    special_ids = set()
    for ts in sp.values():
        special_ids.add(new_area(ts))
    res = [t for t in T if not T[t]["special"]]
    pieces = collections.defaultdict(list)
    for t in res:
        pieces[(cell[t], ukey(t))].append(t)
    for (ce, u), ts in pieces.items():
        for comp in comps(ts, lambda x: g.nbrs(x) & set(ts)):
            P = pop(comp); tg, lo, hi = TYPE_T[dominant(comp, T)]
            if P <= hi or (not u.startswith(("C", "U")) and P <= 35e3 and tc(comp) >= COMPACT_MIN):   # a compact town under 35k stays whole
                new_area(comp); continue
            parts = collections.defaultdict(set)
            for t in comp:
                parts[T[t]["comm"]].add(t)
            work = []
            for p in parts.values():
                work += comps(p, lambda x: g.nbrs(x) & p)
            out = []
            while work:
                p = work.pop()
                sp_ = split_balanced(p, math.ceil(pop(p) / tg), lambda t: T[t]["pop"], xy, lambda x: g.nbrs(x) & p) if pop(p) > hi and len(p) > 1 else [p]
                if len(sp_) > 1:
                    work += sp_
                else:
                    out.append(p)
            changed = True
            while changed:   # merge parts under the floor inside the town
                changed = False
                out.sort(key=pop)
                for i, p in enumerate(out):
                    if pop(p) >= lo:
                        continue
                    nb = [q for q in out if q is not p and any(g.nbrs(t) & q for t in p)]
                    if not nb:
                        continue
                    q = min(nb, key=lambda q: (pop(q) + pop(p) > hi, pop(q)))
                    q |= p; out.remove(p); changed = True; break
            for p in out:
                new_area(p)
    # small areas join a touching area of the cell (same county first, then small towns first, then smallest)
    def members(i):
        return [t for t, c in comm.items() if c == i]
    changed = True
    while changed:
        changed = False
        by = collections.defaultdict(list)
        for t, c in comm.items():
            by[c].append(t)
        small = sorted((pop(ts), c) for c, ts in by.items() if c not in special_ids and pop(ts) < TYPE_T[dominant(ts, T)][1])
        for P, c in small:
            ts = by[c]; ce = cell[ts[0]]
            nb = {comm[n] for t in ts for n in g.nbrs(t) if n in comm and comm[n] != c and cell[n] == ce and comm[n] not in special_ids}
            if not nb:
                continue
            cty = T[ts[0]]["county"]; hi = TYPE_T[dominant(ts, T)][2]
            q = min(nb, key=lambda q: (T[by[q][0]]["county"] != cty, pop(by[q]) + P > hi, pop(by[q])))
            for t in ts:
                comm[t] = q
            changed = True; break
    # empty areas (water, uninhabited islands) and isolated fragments under the floor join the nearest area of the cell
    def centre(ts):
        w = sum(T[t]["pop"] + 1 for t in ts)
        return (sum(T[t]["x"] * (T[t]["pop"] + 1) for t in ts) / w, sum(T[t]["y"] * (T[t]["pop"] + 1) for t in ts) / w)
    by0 = collections.defaultdict(list)
    for t, c in comm.items():
        by0[c].append(t)
    for c, ts in sorted(by0.items(), key=lambda kv: pop(kv[1])):
        if c in special_ids or pop(ts) >= max(1.0, TYPE_T[dominant(ts, T)][1] * 0.25):
            continue
        ce = cell[ts[0]]; x0, y0 = centre(ts)
        others = [(q, centre(qs)) for q, qs in by0.items() if q != c and qs and cell[qs[0]] == ce and q not in special_ids and pop(qs) >= 1]
        if not others:
            continue
        q = min(others, key=lambda o: (o[1][0] - x0) ** 2 + (o[1][1] - y0) ** 2)[0]
        for t in ts:
            comm[t] = q
        by0[q] += ts; by0[c] = []
    # ---- sub-districts from community areas
    by = collections.defaultdict(list)
    for t, c in comm.items():
        by[c].append(t)
    act = lambda ts: sum(T[t]["act"] for t in ts)
    # adjacency of community areas from each area's main connected piece only: stray tracts (empty water placed by
    # nearness, island fragments) would otherwise link areas that do not touch
    main_t = set()
    for c, ts in by.items():
        st = set(ts)
        main_t |= max(comps(st, lambda x: g.nbrs(x) & st), key=lambda q: (sum(T[t]["pop"] for t in q), len(q)))
    cm_nb = collections.defaultdict(set)
    for t, c in comm.items():
        if t not in main_t:
            continue
        for n in g.nbrs(t):
            if n in comm and comm[n] != c and n in main_t:
                cm_nb[c].add(comm[n])
    def skey(c):
        ts = by[c]; j = collections.Counter()
        for t in ts:
            r = T[t]; j[r["jur"] or ("C" + r["place"] if r["place"] else "U" + r["county"])] += r["pop"] + 1e-6   # CDPs group like towns
        return j.most_common(1)[0][0]
    cm_xy = {c: (sum(T[t]["x"] * (T[t]["pop"] + 1) for t in ts) / sum(T[t]["pop"] + 1 for t in ts),
                 sum(T[t]["y"] * (T[t]["pop"] + 1) for t in ts) / sum(T[t]["pop"] + 1 for t in ts)) for c, ts in by.items()}
    cm_act = {c: act(ts) for c, ts in by.items()}
    cm_mom = {c: msum(mom[t] for t in ts) for c, ts in by.items()}
    gc = lambda cs: cidx(msum(cm_mom[c] for c in cs))
    sd_groups = []
    Tg = district_target(g.P); lo = max(200e3, 0.6 * Tg); hi = min(900e3, 1.4 * Tg)
    # the core is cut into its districts first, by community areas, so the core districts come out even and compact;
    # its sub-districts are then drawn inside each part
    cm_part = {}
    core_cells = {cell[ts[0]] for c, ts in by.items() if cell[ts[0]][1] == g.core}
    for ce in core_cells:
        cs = {c for c, ts in by.items() if cell[ts[0]] == ce}
        A = sum(cm_act[c] for c in cs)
        if A < lo:
            continue   # a principal city under the district floor is no core of its own: it is drawn like any town
        parts = [cs] if A <= hi else split_balanced(cs, max(1, round(A / Tg)), cm_act.get, cm_xy.get, lambda c: cm_nb[c] & cs)
        for n, p_ in enumerate(parts):
            for c in p_:
                cm_part[c] = (ce, n)
    cells_c = collections.defaultdict(list)
    for c, ts in by.items():
        cells_c[cm_part.get(c, cell[ts[0]])].append(c)
    for ce, cs in cells_c.items():
        keys = collections.defaultdict(set)
        for c in cs:
            keys[skey(c)].add(c)
        Gs = []
        for k, ks in keys.items():
            for comp in comps(ks, lambda c: cm_nb[c] & ks):
                A = sum(cm_act[c] for c in comp)
                whole = SD_WHOLE if not k.startswith(("U", "C")) else SD_HI   # towns to 1.25 x 250k; CDPs and county remainders to 250k
                cut = A > whole or (A > SD_T and gc(comp) < COMPACT_MIN)   # an elongated town is cut rather than kept whole
                Gs += split_balanced(comp, max(2, math.ceil(A / SD_T)), cm_act.get, cm_xy.get, lambda c: cm_nb[c] & comp) if cut else [comp]
        changed = True
        while changed:
            changed = False
            Gs.sort(key=lambda s: sum(cm_act[c] for c in s))
            for s in Gs:
                A = sum(cm_act[c] for c in s)
                if A >= SD_LO:
                    continue
                nbr = set().union(*(cm_nb[c] for c in s)) - s
                cand = [h for h in Gs if h is not s and h & nbr]
                if not cand:
                    continue
                k0 = collections.Counter(skey(c) for c in s).most_common(1)[0][0]
                cty = T[by[next(iter(s))][0]]["county"]
                best = min(cand, key=lambda h: W_TOWN * (k0 not in {skey(c) for c in h}) + 1.0 * (T[by[next(iter(h))][0]]["county"] != cty)
                           + 5.0 * (sum(cm_act[c] for c in h) + A > SD_WHOLE) + W_COMPACT * (1 - gc(h | s)) + sum(cm_act[c] for c in h) / SD_WHOLE)
                if sum(cm_act[c] for c in best) + A > SD_WHOLE and A >= 0.75 * SD_LO:
                    continue   # a town of 60k+ stands alone rather than overfill its neighbour
                if gc(best | s) < 0.2 and A >= 20e3:
                    continue   # a remote piece of 20k+ stands alone rather than scatter its neighbour (size exception)
                best |= s; Gs.remove(s); changed = True; break
        sd_groups += Gs
    # second pass: sub-districts still under the floor (small counties, towns hemmed in by a principal city) join a
    # touching sub-district across the county line, within the frame and state; principal-city cells last
    def sd_meta(s):
        ts = by[next(iter(s))][0]
        return frame[ts], ts[:2], T[ts]["county"], isinstance(cell[ts][1], str)
    changed = True
    while changed:
        changed = False
        sd_groups.sort(key=lambda s: sum(cm_act[c] for c in s))
        for s in sd_groups:
            A = sum(cm_act[c] for c in s)
            if A >= SD_LO:
                continue
            f0, st0, cty0, _ = sd_meta(s)
            nbr = set().union(*(cm_nb[c] for c in s)) - s
            p0 = cm_part.get(next(iter(s)))
            cand = [h for h in sd_groups if h is not s and h & nbr and sd_meta(h)[:2] == (f0, st0)
                    and (p0 is None or cm_part.get(next(iter(h))) in (None, p0)) and (cm_part.get(next(iter(h))) is None or p0 is None or cm_part.get(next(iter(h))) == p0)]
            if not cand:
                continue
            best = min(cand, key=lambda h: 3.0 * sd_meta(h)[3] + 1.0 * (sd_meta(h)[2] != cty0) + 5.0 * (sum(cm_act[c] for c in h) + A > SD_WHOLE)
                       + W_COMPACT * (1 - gc(h | s)) + sum(cm_act[c] for c in h) / SD_WHOLE)
            if sum(cm_act[c] for c in best) + A > SD_WHOLE and A >= 0.75 * SD_LO:
                continue
            if gc(best | s) < 0.2 and A >= 20e3:
                continue
            best |= s; sd_groups.remove(s); changed = True; break
    def sd_xy_of(s):
        w = sum(cm_act[c] + 1 for c in s)
        return (sum(cm_xy[c][0] * (cm_act[c] + 1) for c in s) / w, sum(cm_xy[c][1] * (cm_act[c] + 1) for c in s) / w)
    for s in sorted(list(sd_groups), key=lambda s: sum(cm_act[c] for c in s)):   # orphans: nearest in the frame and state
        A = sum(cm_act[c] for c in s)
        if A >= 0.25 * SD_LO or s not in sd_groups:
            continue
        f0, st0, _, _ = sd_meta(s); x0, y0 = sd_xy_of(s)
        others = [h for h in sd_groups if h is not s and sd_meta(h)[:2] == (f0, st0) and sum(cm_act[c] for c in h) >= 0.25 * SD_LO]
        if others:
            h = min(others, key=lambda h: (sd_xy_of(h)[0] - x0) ** 2 + (sd_xy_of(h)[1] - y0) ** 2)
            h |= s; sd_groups.remove(s)
    # sub-districts the merges overfilled past the whole-town limit are re-cut by community areas
    for s_ in [s_ for s_ in sd_groups if len(s_) > 1 and sum(cm_act[c] for c in s_) > 1.03 * SD_WHOLE]:
        parts = split_balanced(s_, math.ceil(sum(cm_act[c] for c in s_) / SD_T), cm_act.get, cm_xy.get, lambda c: cm_nb[c] & s_)
        if len(parts) > 1:
            sd_groups.remove(s_); sd_groups += [set(p_) for p_ in parts]
    # repair: a detached fragment of a sub-district (left by a cut or an orphan merge) moves to a touching sub-district
    # in the frame, the smallest; islands with no touching neighbour stay where they are
    for _ in range(3):
        moved = False
        for s in list(sd_groups):
            cs = sorted(comps(s, lambda c: cm_nb[c] & s), key=lambda q: -sum(cm_act[c] + 1 for c in q))
            for q in cs[1:]:
                nbr = set().union(*(cm_nb[c] for c in q)) - s
                cand = [h for h in sd_groups if h is not s and h & nbr and sd_meta(h)[0] == sd_meta(q)[0]]
                if cand:
                    h = min(cand, key=lambda h: sum(cm_act[c] for c in h))
                    h |= q; s -= q; moved = True
        sd_groups = [s for s in sd_groups if s]
        if not moved:
            break
    sd_of = {}
    for i, s in enumerate(sd_groups):
        for c in s:
            sd_of[c] = i
    # ---- districts from sub-districts
    sd_ts = {i: [t for c in s for t in by[c]] for i, s in enumerate(sd_groups)}
    sd_act = {i: act(ts) for i, ts in sd_ts.items()}
    sd_nb = collections.defaultdict(set)
    for c, ns in cm_nb.items():
        for n in ns:
            if sd_of[c] != sd_of[n]:
                sd_nb[sd_of[c]].add(sd_of[n])
    def maj(i, f):
        c = collections.Counter()
        for t in sd_ts[i]:
            c[f(T[t])] += T[t]["pop"] + 1e-6
        return c.most_common(1)[0][0]
    sd_frame = {i: frame[sd_ts[i][0]] for i in sd_ts}
    sd_mom = {i: msum(mom[t] for t in sd_ts[i]) for i in sd_ts}
    sd_state = {i: sd_ts[i][0][:2] for i in sd_ts}
    sd_cty = {i: maj(i, lambda r: r["county"]) for i in sd_ts}
    sd_jur = {i: maj(i, lambda r: r["jur"] or "U" + r["county"]) for i in sd_ts}
    sd_urb = {i: sum(T[t]["pop"] for t in sd_ts[i] if T[t]["st"] in URBANISH) / max(pop(sd_ts[i]), 1) for i in sd_ts}
    sd_xy = {i: (sum(T[t]["x"] * (T[t]["act"] + 1) for t in sd_ts[i]) / sum(T[t]["act"] + 1 for t in sd_ts[i]),
                 sum(T[t]["y"] * (T[t]["act"] + 1) for t in sd_ts[i]) / sum(T[t]["act"] + 1 for t in sd_ts[i])) for i in sd_ts}
    cty_act = collections.Counter()
    for i in sd_ts:
        cty_act[(sd_frame[i], sd_cty[i])] += sd_act[i]
    sd_part = {i: collections.Counter(cm_part.get(c) for c in sd_groups[i]).most_common(1)[0][0] for i in sd_ts}
    is_core = {i: sd_part[i] is not None for i in sd_ts}
    # outlying towns: small, mostly exurban or rural sub-districts far from the urban body sit out the district build and
    # afterwards join the touching district whose nearest sub-district is closest (a stand-in for nearest by road)
    def km(a, b):
        return math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 111.32
    urb_sd = [i for i in sd_ts if sd_urb[i] >= 0.5]
    outlying = set()
    if urb_sd:
        for i in sd_ts:
            if not is_core[i] and sd_urb[i] < 0.25 and sd_act[i] < OUTLYING_MAX and (
                    min(km(sd_xy[i], sd_xy[j]) for j in urb_sd) > OUTLYING_KM or cidx(sd_mom[i]) < 0.1):   # far, or itself scattered
                outlying.add(i)
        fa = collections.Counter(); fo = collections.Counter()
        for i in sd_ts:
            fa[sd_frame[i]] += sd_act[i]; fo[sd_frame[i]] += sd_act[i] * (i in outlying)
        outlying = {i for i in outlying if fa[sd_frame[i]] - fo[sd_frame[i]] >= lo and fo[sd_frame[i]] <= 0.2 * fa[sd_frame[i]]}
        grew = True
        while grew:   # a small sub-district reached only through outlying ones is outlying too
            grew = False
            for i in sd_ts:
                if i not in outlying and not is_core[i] and sd_act[i] < OUTLYING_MAX and sd_nb[i] and sd_nb[i] <= outlying:
                    outlying.add(i); grew = True
    # blocks: core groups first, then towns of several sub-districts that fit, else single sub-districts
    blocks = []
    core_sd = [i for i in sd_ts if is_core[i]]
    if core_sd:
        parts = collections.defaultdict(set)
        for i in core_sd:
            parts[sd_part[i]].add(i)
        for p in parts.values():
            blocks.append({"sd": set(p), "core": True})
    town = collections.defaultdict(set)
    for i in sd_ts:
        if not is_core[i] and not sd_jur[i].startswith("U"):
            town[(sd_frame[i], sd_jur[i])].add(i)
    used = (set().union(*(b["sd"] for b in blocks)) if blocks else set()) | outlying
    for k, s in town.items():
        s = s - outlying
        if len(s) > 1 and sum(sd_act[i] for i in s) <= hi and cidx(msum(sd_mom[i] for i in s)) >= COMPACT_MIN:
            for comp in comps(s, lambda i: sd_nb[i] & s):
                blocks.append({"sd": comp, "core": False}); used |= comp
    for i in sd_ts:
        if i not in used:
            blocks.append({"sd": {i}, "core": False})
    def binfo(b):
        s = b["sd"]; A = sum(sd_act[i] for i in s)
        b["A"] = A; b["frame"] = sd_frame[next(iter(s))]
        b["state"] = collections.Counter(sd_state[i] for i in s).most_common(1)[0][0]
        b["cty"] = collections.Counter({sd_cty[i]: sd_act[i] for i in s}).most_common(1)[0][0]
        b["urb"] = sum(sd_urb[i] * sd_act[i] for i in s) / max(A, 1)
        b["xy"] = (sum(sd_xy[i][0] * sd_act[i] for i in s) / max(A, 1), sum(sd_xy[i][1] * sd_act[i] for i in s) / max(A, 1))
        b["mom"] = msum(sd_mom[i] for i in s)
        return b
    for b in blocks:
        binfo(b)
    def wall(b):   # a county at or over the floor in this frame is drawn on its own
        return cty_act[(b["frame"], b["cty"])] >= lo
    def touching(b, c):
        return any(sd_nb[i] & c["sd"] for i in b["sd"])
    def allowed(b, c):
        if b["frame"] != c["frame"] or b["core"] or c["core"]:
            return False
        if b["state"] != c["state"] and (b["A"] >= lo and c["A"] >= lo):
            return False
        if b["cty"] != c["cty"] and wall(b) and wall(c):
            return False
        return True
    def cost(b, c):
        d = math.hypot((b["xy"][0] - c["xy"][0]) * math.cos(math.radians(b["xy"][1])), b["xy"][1] - c["xy"][1]) * 111
        return ((b["A"] + c["A"]) / Tg + 1.0 * abs(b["urb"] - c["urb"]) + 0.005 * d + (0.5 if b["cty"] != c["cty"] else 0)
                + W_COMPACT_D * (1 - cidx(msum([b["mom"], c["mom"]]))))
    while True:
        open_ = sorted([b for b in blocks if not b["core"] and b["A"] < 0.85 * Tg], key=lambda b: b["A"])
        merged = False
        for b in open_:
            cand = [c for c in blocks if c is not b and allowed(b, c) and touching(b, c)]
            fit = [c for c in cand if b["A"] + c["A"] <= (hi if b["A"] < lo else 1.15 * Tg)]
            if not fit and b["A"] < lo:
                fit = [c for c in cand if b["A"] + c["A"] <= 1.15 * hi]
            if not fit:
                continue
            c = min(fit, key=lambda c: cost(b, c))
            c["sd"] |= b["sd"]; binfo(c); blocks.remove(b); merged = True; break
        if not merged:
            break
    def recut():
        # a core that took in hemmed-in leftovers and went over the ceiling is re-cut evenly with its sister core parts
        cores = collections.defaultdict(list)
        for b in blocks:
            if b["core"]:
                cores[next(sd_part[i][0] for i in b["sd"] if sd_part[i] is not None)].append(b)
        for ce, bs in cores.items():
            if any(b["A"] > hi for b in bs):
                u = set().union(*(b["sd"] for b in bs)); A = sum(b["A"] for b in bs)
                parts = split_balanced(u, max(len(bs) + 1, round(A / Tg)), sd_act.get, sd_xy.get, lambda i: sd_nb[i] & u)
                if len(parts) > len(bs):
                    for b in bs:
                        blocks.remove(b)
                    for p_ in parts:
                        blocks.append(binfo({"sd": set(p_), "core": True}))
        for b in [b for b in blocks if not b["core"] and b["A"] > hi and len(b["sd"]) > 1]:   # still over the ceiling: re-cut
            parts = split_balanced(b["sd"], max(2, round(b["A"] / Tg)), sd_act.get, sd_xy.get, lambda i: sd_nb[i] & b["sd"])
            if len(parts) > 1:
                blocks.remove(b)
                for p_ in parts:
                    blocks.append(binfo({"sd": set(p_), "core": False}))
    recut()   # districts over the ceiling are re-cut before the leftovers look for a home
    # leftovers under the floor with no other way out (enclaves and suburbs hemmed in by the principal city) join the
    # touching core district; any still under the floor join their touching neighbour in the frame, whatever the walls
    for strict in (True, False):
        for b in sorted([b for b in blocks if not b["core"] and b["A"] < lo], key=lambda b: b["A"]):
            if b not in blocks or b["A"] >= lo:
                continue
            if strict and any(c is not b and not c["core"] and allowed(b, c) and touching(b, c) for c in blocks):
                continue   # the core takes only blocks with no other way out
            hemmed = not any(c is not b and not c["core"] and c["frame"] == b["frame"] and touching(b, c) for c in blocks)
            if hemmed and b["A"] >= 200e3:
                continue   # a hemmed-in area of 200k+ stands as its own district (size exception) rather than join the core
            cand = [c for c in blocks if c is not b and c["frame"] == b["frame"] and touching(b, c) and (c["core"] or not strict)
                    and (strict or c["A"] + b["A"] <= 2 * hi)]   # past the ceiling, the pair is re-cut in balanced parts below
            if cand:
                c = min(cand, key=lambda c: (c["core"], c["A"]))   # the core is the last resort
                c["sd"] |= b["sd"]; binfo(c); blocks.remove(b)
    recut()
    for b in sorted([b for b in blocks if b["A"] < 0.25 * lo], key=lambda b: b["A"]):   # isolated: the nearest district
        others = [c for c in blocks if c is not b and c["frame"] == b["frame"] and c["A"] >= 0.25 * lo]
        others = [c for c in others if touching(b, c)] or others   # a touching district first
        if others:
            c = min(others, key=lambda c: (c["xy"][0] - b["xy"][0]) ** 2 + (c["xy"][1] - b["xy"][1]) ** 2)
            c["sd"] |= b["sd"]; binfo(c); blocks.remove(b)
    # repair: a detached fragment of a district moves to a touching district in the frame, the smallest
    for _ in range(3):
        moved = False
        for b in list(blocks):
            cs = sorted(comps(b["sd"], lambda i: sd_nb[i] & b["sd"]), key=lambda q: -sum(sd_act[i] + 1 for i in q))
            for q in cs[1:]:
                cand = [c for c in blocks if c is not b and c["frame"] == b["frame"] and any(sd_nb[i] & c["sd"] for i in q)]
                if cand:
                    c = min(cand, key=lambda c: c["A"])
                    c["sd"] |= q; b["sd"] -= q; binfo(c); moved = True
            if b["sd"]:
                binfo(b)
        blocks[:] = [b for b in blocks if b["sd"]]
        if not moved:
            break
    recut()
    attached = []
    todo = set(outlying)
    while todo:
        step = []
        for i in todo:
            cand = [b for b in blocks if b["frame"] == sd_frame[i] and sd_nb[i] & b["sd"]]
            if cand:
                cand = [b for b in cand if b["A"] + sd_act[i] <= hi] or cand   # a district with room first
                b = min(cand, key=lambda b: min(km(sd_xy[i], sd_xy[j]) for j in b["sd"]))
                step.append((i, b, min(km(sd_xy[i], sd_xy[j]) for j in b["sd"])))
        if not step:   # cut off by water or another frame: the nearest district in the frame
            for i in todo:
                cand = [b for b in blocks if b["frame"] == sd_frame[i]] or blocks
                b = min(cand, key=lambda b: min(km(sd_xy[i], sd_xy[j]) for j in b["sd"]))
                step.append((i, b, 0))
        i, b, _ = min(step, key=lambda x: x[2])   # closest first, so chains of outlying towns attach in order
        b["sd"].add(i); b["A"] += sd_act[i]; todo.discard(i); attached.append((i, b))
    for b in {id(b): b for _, b in attached}.values():
        binfo(b)
    recut()   # a district the outlying towns pushed past the ceiling is re-cut with them
    # every sub-metro shows two or more districts (release 2.1): one left with a single district of twice the floor or
    # more is cut in two
    for f_ in {b["frame"] for b in blocks if b["frame"] != "M"}:
        fb = [b for b in blocks if b["frame"] == f_]
        if len(fb) == 1 and fb[0]["A"] >= 2 * lo and len(fb[0]["sd"]) > 1:
            b0 = fb[0]; u = b0["sd"]
            parts = split_balanced(u, 2, sd_act.get, sd_xy.get, lambda i: sd_nb[i] & u)
            if len(parts) == 2:
                blocks.remove(b0)
                for p_ in parts:
                    blocks.append(binfo({"sd": set(p_), "core": b0["core"]}))
    g.sd_nb = sd_nb
    g.outlying = [(i, sd_jur[i], round(sd_act[i]), round(min(km(sd_xy[i], sd_xy[j]) for j in urb_sd))) for i, _ in attached]
    return frame, comm, special_ids, by, sd_groups, sd_of, blocks, (Tg, lo, hi)


def main():
    if os.environ.get("PYTHONHASHSEED") != "0":   # set iteration order decides ties: fix it so runs are reproducible
        os.environ["PYTHONHASHSEED"] = "0"
        os.execv(sys.executable, [sys.executable] + sys.argv)
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    ap.add_argument("--metros", default="35620,12060,38060,29820,36420")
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
        r["special"] = r["special"] == "1"
    titles = {r["cbsa"]: r["cbsa_title"] for r in csv.DictReader(open(os.path.join(R, "metros", "districts.csv")))}
    os.makedirs(OUT, exist_ok=True)
    tw = csv.writer(open(os.path.join(OUT, "pilot_tracts.csv"), "w")); tw.writerow(["tract_geoid", "cbsa", "community", "subdistrict", "district", "submetro"])
    areas = []; exc = []
    metros = sorted({r["metro"] for r in rows}) if a.metros == "all" else a.metros.split(",")
    for m in metros:
        mr = [r for r in rows if r["metro"] == m]
        g = G(mr, pairs, gaps, titles[m])
        sm_frame = {r["t"]: r["sm"] for r in mr if r["sm"]}
        frame, comm, special_ids, by, sds, sd_of, blocks, (Tg, lo, hi) = build(g, sm_frame)
        # ids: <cbsa>-P<district>-<sub-district>-<community>, numbered west to east inside each parent
        dist_of_sd = {}
        blocks.sort(key=lambda b: (b["frame"], b["xy"][0]))
        for k, b in enumerate(blocks, 1):
            for i in b["sd"]:
                dist_of_sd[i] = k
        sm_ids = {f: n for n, f in enumerate(sorted({frame[t] for t in frame}), 1)}
        sd_num = {}; cm_num = {}
        for k in range(1, len(blocks) + 1):
            sds_k = sorted([i for i in range(len(sds)) if dist_of_sd[i] == k], key=lambda i: min(g.T[t]["x"] for c in sds[i] for t in by[c]))
            for n, i in enumerate(sds_k, 1):
                sd_num[i] = n
                for n2, c in enumerate(sorted(sds[i], key=lambda c: min(g.T[t]["x"] for t in by[c])), 1):
                    cm_num[c] = n2
        for t in sorted(g.T):
            c = comm[t]; i = sd_of[c]; k = dist_of_sd[i]
            did = f"{m}-P{k:02d}"; sid = f"{did}-{sd_num[i]:02d}"; cmid = f"{sid}-{cm_num[c]:02d}"
            smid = f"{m}-PS{sm_ids[frame[t]]:02d}" if frame[t] != "M" else ""
            tw.writerow([t, m, cmid, sid, did, smid]); g.T[t]["new"] = (cmid, sid, did, smid)
        print(f"   enclaves in the core: {', '.join(getattr(g, 'enclaves', [])) or 'none'}")
        print(f"   outlying towns attached: {', '.join(f'{j} {a/1e3:.0f}k' for _, j, a, _ in g.outlying) or 'none'}")
        for i, j, a_, d in g.outlying:
            k = dist_of_sd[i]; exc.append(dict(cbsa=m, subdistrict=f"{m}-P{k:02d}-{sd_num[i]:02d}", district=f"{m}-P{k:02d}", jur=j, act=a_, km_from_urban=d))
        print(f"{m} {titles[m]}: target {Tg/1e3:.0f}k ({lo/1e3:.0f}-{hi/1e3:.0f}k); community areas {len(by)} "
              f"(today {len({r['comm'] for r in mr})}), sub-districts {len(sds)} (subareas today {len({r['sub'] for r in mr if r['sub']})}), "
              f"districts {len(blocks)} (today {len({r['dist'] for r in mr})}), sub-metros {len(sm_ids) if any(f != 'M' for f in sm_ids) else 0}", flush=True)
        for lvl, idx in (("community", 0), ("subdistrict", 1), ("district", 2), ("submetro", 3)):
            agg = collections.defaultdict(lambda: collections.Counter())
            for t, r in g.T.items():
                k = r["new"][idx]
                if not k:
                    continue
                c = agg[k]; c["pop"] += r["pop"]; c["jobs"] += r["jobs"]; c["act"] += r["act"]; c["st_" + (r["st"] or "rural")] += r["pop"]
                c["special"] += r["special"]; c["tracts"] += 1
            for k, c in agg.items():
                areas.append(dict(level=lvl, id=k, cbsa=m, pop=round(c["pop"]), jobs=round(c["jobs"]), act=round(c["act"]),
                                  urban=round(c["st_urban"] / max(c["pop"], 1), 3), dense=round(c["st_dense_suburb"] / max(c["pop"], 1), 3),
                                  tracts=c["tracts"], special=int(c["special"] == c["tracts"])))
    w = csv.DictWriter(open(os.path.join(OUT, "pilot_areas.csv"), "w"), fieldnames=list(areas[0])); w.writeheader(); w.writerows(areas)
    w = csv.DictWriter(open(os.path.join(OUT, "pilot_shape_exceptions.csv"), "w"), fieldnames=["cbsa", "subdistrict", "district", "jur", "act", "km_from_urban"])
    w.writeheader(); w.writerows(exc)


if __name__ == "__main__":
    main()
