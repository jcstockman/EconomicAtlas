"""Tract features and contiguity-constrained regionalization for community areas (docs/specs/community-areas.md, release 1.7).

Ported from the 2026-12-02 coherence review's prototype (regionalize.py, features.py), which measured it against the
release 1.6 grouping in the 1,913 parents without official areas: share of tract variation between areas 0.437 against
0.330, compactness 0.422 against 0.396, places of 12,000-50,000 kept whole 92% against 80%.

  tract_features  12 features describing economic, housing and demographic character, never race or ethnicity: log
                  density, log median household income, poverty, bachelor's or higher, owner-occupied, under 18, 65+,
                  log median home value, homes built 2000 or later, working from home, households without a vehicle,
                  labour-force participation (ACS 2020-2024 tracts; density from the 2020 count). Standardized
                  nationally (residents-weighted), clipped at +-4; gaps filled from neighbours, then the parent. Tracts
                  dominated by group quarters (fewer than 0.15 households per resident: dorms, bases, prisons) take
                  their parent's average, so they join by geography rather than pull a grouping toward them
  ward_regions    contiguity-constrained Ward agglomeration with a residents floor and cap and a heterogeneity stopping
                  rule, then boundary tracts move where that lowers the within-area sum of squares
  place_aware_regions   places first, features to decide the rest (see its docstring)
"""
import collections, heapq, math

import numpy as np

FEATURES = ["log_density", "log_med_income", "poverty", "bach_plus", "owner", "under18", "age65",
            "log_home_value", "built_2000plus", "wfh", "no_vehicle", "lfpr"]
TABLES = ["B01001", "B19013", "B19025", "B11001", "B17001", "B15003", "B25003", "B25077", "B25034", "B08301", "B08201", "B23025"]


def tract_features(tracts, pop, land, adj, parent, acs_table):
    """{tract: np.array of 12 standardized features}. acs_table(table, tracts) -> {tract: {'B01001_001': value, ...}}."""
    T = sorted(tracts); idx = {t: i for i, t in enumerate(T)}; n = len(T)
    A = {tb: acs_table(tb, set(T)) for tb in TABLES}
    nan = math.nan

    def g(tb, t, *cols):
        d = A[tb].get(t)
        if d is None:
            return nan
        vs = [d.get(f"{tb}_{c:03d}") for c in cols]
        return nan if any(v is None for v in vs) else float(sum(vs))

    def ratio(a, b, minb):
        return a / b if b == b and a == a and b >= minb else nan
    raw = np.full((n, len(FEATURES)), np.nan); mean_inc = np.full(n, np.nan); acspop = np.zeros(n); hh = np.zeros(n)
    for t in T:
        i = idx[t]
        ap = g("B01001", t, 1); acspop[i] = ap if ap == ap else 0; h = g("B11001", t, 1); hh[i] = h if h == h else 0
        dens = pop.get(t, 0) / max(land.get(t, 0.0), 0.01)
        med, val = g("B19013", t, 1), g("B25077", t, 1); ok = ap == ap and ap >= 100
        mean_inc[i] = ratio(g("B19025", t, 1), h, 20)
        raw[i] = [math.log10(1 + dens),
                  math.log(med) if med == med and med > 0 and ok else nan,
                  ratio(g("B17001", t, 2), g("B17001", t, 1), 100),
                  ratio(g("B15003", t, 22, 23, 24, 25), g("B15003", t, 1), 75),
                  ratio(g("B25003", t, 2), g("B25003", t, 1), 40),
                  ratio(g("B01001", t, 3, 4, 5, 6, 27, 28, 29, 30), ap, 100),
                  ratio(g("B01001", t, 20, 21, 22, 23, 24, 25, 44, 45, 46, 47, 48, 49), ap, 100),
                  math.log(val) if val == val and val > 0 and ok else nan,
                  ratio(g("B25034", t, 2, 3, 4), g("B25034", t, 1), 40),
                  ratio(g("B08301", t, 21), g("B08301", t, 1), 50),
                  ratio(g("B08201", t, 2), g("B08201", t, 1), 40),
                  ratio(g("B23025", t, 2), g("B23025", t, 1), 80)]
    w = np.array([float(pop.get(t, 0)) for t in T])
    mi, vi = FEATURES.index("log_med_income"), FEATURES.index("log_home_value")
    both = ~np.isnan(raw[:, mi]) & ~np.isnan(mean_inc) & (mean_inc > 0)
    lr = np.median(raw[both, mi] - np.log(mean_inc[both]))           # median income missing: from mean income
    fill = np.isnan(raw[:, mi]) & ~np.isnan(mean_inc) & (mean_inc > 0) & (acspop >= 100)
    raw[fill, mi] = np.log(mean_inc[fill]) + lr
    both = ~np.isnan(raw[:, vi]) & ~np.isnan(raw[:, mi])              # home value missing (renter tracts): from income
    b = np.polyfit(raw[both, mi], raw[both, vi], 1)
    fv = np.isnan(raw[:, vi]) & ~np.isnan(raw[:, mi]); raw[fv, vi] = np.polyval(b, raw[fv, mi])
    Z = np.full_like(raw, np.nan)
    for j in range(len(FEATURES)):
        m = ~np.isnan(raw[:, j]) & (w > 0)
        mu = np.average(raw[m, j], weights=w[m]); sd = math.sqrt(np.average((raw[m, j] - mu) ** 2, weights=w[m]))
        Z[:, j] = np.clip((raw[:, j] - mu) / sd, -4, 4)
    gq = (acspop > 200) & (hh < 0.15 * acspop)                          # group quarters: neutral, joined by geography
    Z[gq] = np.nan
    for _ in range(4):                                                   # gaps: neighbours' residents-weighted mean
        nz = Z.copy()
        for i in np.where(np.isnan(Z).any(axis=1))[0]:
            nb = [idx[u] for u in adj.get(T[i], ()) if u in idx]
            for j in range(len(FEATURES)):
                if np.isnan(Z[i, j]):
                    vs = [(Z[k, j], max(w[k], 1)) for k in nb if not np.isnan(Z[k, j])]
                    if vs and not gq[i]:
                        nz[i, j] = sum(v * x for v, x in vs) / sum(x for _, x in vs)
        Z = nz
    par = collections.defaultdict(list)
    for t in T:
        par[parent[t]].append(idx[t])
    for ii in par.values():                                              # then the parent's mean, then 0
        ii = np.array(ii)
        for j in range(len(FEATURES)):
            col = Z[ii, j]; m = ~np.isnan(col)
            Z[ii[~m], j] = np.average(col[m], weights=np.maximum(w[ii][m], 1)) if m.any() else 0.0
    return {t: Z[idx[t]] for t in T}, int(gq.sum())


def components(nodes, adj):
    nodes = set(nodes); seen = set(); out = []
    for s in sorted(nodes):
        if s in seen:
            continue
        comp = [s]; seen.add(s); st = [s]
        while st:
            x = st.pop()
            for y in adj[x]:
                if y in nodes and y not in seen:
                    seen.add(y); comp.append(y); st.append(y)
        out.append(comp)
    return out


def design(Z, ii, xy, area_km2, k_ref, lam=2.0):
    """Clustering matrix: the 12 features plus lam x coordinates / L, L the side of a typical area (km)."""
    X = np.array([Z[i] for i in ii])
    P = np.array([xy[i] for i in ii]); P = P - P.mean(0)
    L = math.sqrt(max(area_km2, 1) / max(k_ref, 1))
    return {i: np.r_[X[k], lam * P[k] / L] for k, i in enumerate(ii)}


def ward_regions(nodes, adj, X, pop, min_pop=12000, max_pop=50000, stop_het=0.5, refine=True, max_passes=20, het_dims=12):
    """Contiguity-constrained Ward regionalization of nodes. A: merges involving a cluster under min_pop, cheapest first,
    within max_pop when possible; B: further merges within max_pop while the merged cluster's RMS within-SD over the first
    het_dims features stays at or under stop_het; C: boundary moves that lower the within sum of squares. Returns
    {node: label}."""
    nodes = list(nodes); ns = set(nodes)
    p = min(len(next(iter(X.values()))), het_dims) if X else het_dims
    cl, of = {}, {}
    for x in nodes:
        wx = max(pop[x], 1.0); f = X[x][:het_dims]
        cl[x] = [wx, pop[x], wx * X[x], wx * float(f @ f), [x]]; of[x] = x
    nb = {x: {y for y in adj[x] if y in ns} for x in nodes}
    nxt = [10 ** 9]

    def cost(a, b):
        Wa, _, Sa, _, _ = cl[a]; Wb, _, Sb, _, _ = cl[b]; d = Sa / Wa - Sb / Wb
        return Wa * Wb / (Wa + Wb) * float(d @ d)

    def het_after(a, b):
        W = cl[a][0] + cl[b][0]; S = (cl[a][2] + cl[b][2])[:het_dims]; SS = cl[a][3] + cl[b][3]
        return math.sqrt(max(SS - float(S @ S) / W, 0) / W / p)

    def merge(a, b):
        c = nxt[0]; nxt[0] += 1
        A, B = cl.pop(a), cl.pop(b)
        cl[c] = [A[0] + B[0], A[1] + B[1], A[2] + B[2], A[3] + B[3], A[4] + B[4]]
        for x in cl[c][4]:
            of[x] = c
        nb[c] = (nb.pop(a) | nb.pop(b)) - {a, b}
        for y in nb[c]:
            nb[y].discard(a); nb[y].discard(b); nb[y].add(c)
        return c

    def push_a(h, a, b):
        if cl[a][1] < min_pop or cl[b][1] < min_pop:
            heapq.heappush(h, (cl[a][1] + cl[b][1] > max_pop, cost(a, b), str(a), str(b), a, b))
    h = []
    for a in list(cl):
        for b in nb[a]:
            if str(a) < str(b):
                push_a(h, a, b)
    while h:
        _, _, _, _, a, b = heapq.heappop(h)
        if a not in cl or b not in cl or not (cl[a][1] < min_pop or cl[b][1] < min_pop):
            continue
        m = merge(a, b)
        for y in nb[m]:
            push_a(h, m, y)
    if stop_het is not None:
        h = []
        for a in list(cl):
            for b in nb[a]:
                if str(a) < str(b) and cl[a][1] + cl[b][1] <= max_pop:
                    heapq.heappush(h, (cost(a, b), str(a), str(b), a, b))
        while h:
            _, _, _, a, b = heapq.heappop(h)
            if a not in cl or b not in cl or het_after(a, b) > stop_het:
                continue
            m = merge(a, b)
            for y in nb[m]:
                if cl[m][1] + cl[y][1] <= max_pop:
                    heapq.heappush(h, (cost(m, y), str(m), str(y), m, y))
    lab = {x: of[x] for x in nodes}
    if refine:
        lab = local_search(nodes, adj, X, pop, lab, min_pop, max_pop, max_passes)
    return lab


def local_search(nodes, adj, X, pop, lab, min_pop, max_pop, max_passes=20):
    ns = set(nodes)
    st = collections.defaultdict(lambda: [0.0, 0.0, 0.0, set()])
    for x in nodes:
        s = st[lab[x]]; wx = max(pop[x], 1.0)
        s[0] += wx; s[1] += pop[x]; s[2] = s[2] + wx * X[x]; s[3].add(x)
    for _ in range(max_passes):
        moved = 0
        for x in sorted(nodes):
            a = lab[x]; A = st[a]; wx = max(pop[x], 1.0)
            if len(A[3]) == 1 or (A[1] - pop[x] < min_pop <= A[1]):
                continue
            cands = sorted({lab[y] for y in adj[x] if y in ns and lab[y] != a}, key=str)
            if not cands:
                continue
            mua = A[2] / A[0]
            rem = wx * A[0] / (A[0] - wx) * float((X[x] - mua) @ (X[x] - mua))
            best, bd = None, -1e-9
            for b in cands:
                B = st[b]
                if B[1] + pop[x] > max_pop and B[1] + pop[x] > A[1]:
                    continue
                mub = B[2] / B[0]
                d = wx * B[0] / (B[0] + wx) * float((X[x] - mub) @ (X[x] - mub)) - rem
                if d < bd:
                    best, bd = b, d
            if best is None or len(components(A[3] - {x}, adj)) != 1:
                continue
            B = st[best]
            A[0] -= wx; A[1] -= pop[x]; A[2] = A[2] - wx * X[x]; A[3].discard(x)
            B[0] += wx; B[1] += pop[x]; B[2] = B[2] + wx * X[x]; B[3].add(x)
            lab[x] = best; moved += 1
        if not moved:
            break
    return lab


def place_aware_regions(nodes, adj, X, pop, place, min_pop=12000, max_pop=50000, stop_het=0.5, gamma=1.0, het_dims=12, fixed=None):
    """Places first, features to decide the rest, inside one parent.
    1. Units: connected runs of tracts of the same place (or town); a tract outside places is its own unit; `fixed`
       ({key: [tracts]}: official neighbourhoods, prepared beforehand) are locked units, never split or merged away.
    2. A place unit over max_pop is split by ward_regions (floor, cap, stopping rule).
    3. A unit of min_pop-max_pop stays whole.
    4. Units under min_pop take their most similar neighbour (Ward cost, x (1 + gamma) across a place line), within the
       cap when possible; groups of tracts outside places then keep merging while the spread stays under stop_het.
    Returns ({node: label}, {label: (place key of the largest unit, locked key or None)})."""
    nodes = list(nodes); ns = set(nodes); fixed = fixed or {}
    fx = {x: k for k, xs in fixed.items() for x in xs if x in ns}
    key = lambda x: ("F:" + fx[x]) if x in fx else (("P:" + place[x]) if place.get(x) else None)
    units, seen = [], set()
    for x in sorted(nodes):
        if x in seen:
            continue
        kx = key(x)
        if kx is None:
            units.append(([x], None)); seen.add(x); continue
        comp = [x]; seen.add(x); st = [x]
        while st:
            y = st.pop()
            for z in adj[y]:
                if z in ns and z not in seen and key(z) == kx:
                    seen.add(z); comp.append(z); st.append(z)
        if kx.startswith("F:"):   # a locked unit stays one even where water or another parent's land cuts it
            comp = [z for z in nodes if fx.get(z) == fx[x]]; seen.update(comp)
        units.append((comp, kx))
    clusters = []
    for comp, kx in units:
        if kx and kx.startswith("P:") and sum(pop[x] for x in comp) > max_pop:
            lab = ward_regions(comp, adj, X, pop, min_pop=min_pop, max_pop=max_pop, stop_het=stop_het, het_dims=het_dims)
            by = collections.defaultdict(list)
            for x in comp:
                by[lab[x]].append(x)
            clusters += [(v, kx) for _, v in sorted(by.items(), key=lambda kv: min(kv[1]))]
        else:
            clusters.append((comp, kx))
    p = het_dims
    cl, of = {}, {}
    for cid, (mem, kx) in enumerate(clusters):
        W = sum(max(pop[x], 1.0) for x in mem); S = sum(max(pop[x], 1.0) * X[x] for x in mem)
        SS = sum(max(pop[x], 1.0) * float(X[x][:het_dims] @ X[x][:het_dims]) for x in mem)
        cl[cid] = {"W": W, "P": sum(pop[x] for x in mem), "S": S, "SS": SS, "m": list(mem), "lab": kx,
                   "lock": kx if kx and kx.startswith("F:") else None, "noplace": kx is None}
        for x in mem:
            of[x] = cid
    nb = collections.defaultdict(set)
    for x in nodes:
        for y in adj[x]:
            if y in ns and of[y] != of[x]:
                nb[of[x]].add(of[y])
    nxt = [len(clusters)]

    def cost(a, b):
        A, B = cl[a], cl[b]; d = A["S"] / A["W"] - B["S"] / B["W"]
        c = A["W"] * B["W"] / (A["W"] + B["W"]) * float(d @ d)
        return c * (1 + gamma) if A["lab"] != B["lab"] else c

    def het_after(a, b):
        W = cl[a]["W"] + cl[b]["W"]; S = (cl[a]["S"] + cl[b]["S"])[:het_dims]; SS = cl[a]["SS"] + cl[b]["SS"]
        return math.sqrt(max(SS - float(S @ S) / W, 0) / W / p)

    def merge(a, b):
        c = nxt[0]; nxt[0] += 1
        A, B = cl.pop(a), cl.pop(b)
        big = A if (A["lock"] and not B["lock"]) or (bool(A["lock"]) == bool(B["lock"]) and A["P"] >= B["P"]) else B
        cl[c] = {"W": A["W"] + B["W"], "P": A["P"] + B["P"], "S": A["S"] + B["S"], "SS": A["SS"] + B["SS"], "m": A["m"] + B["m"],
                 "lab": big["lab"], "lock": A["lock"] or B["lock"], "noplace": A["noplace"] and B["noplace"]}
        for x in cl[c]["m"]:
            of[x] = c
        nb[c] = (nb.pop(a, set()) | nb.pop(b, set())) - {a, b}
        for y in nb[c]:
            nb[y].discard(a); nb[y].discard(b); nb[y].add(c)
        return c
    small = lambda a: cl[a]["P"] < min_pop and not cl[a]["lock"]

    def push_a(h, a, b):
        if (small(a) or small(b)) and not (cl[a]["lock"] and cl[b]["lock"]):
            heapq.heappush(h, (cl[a]["P"] + cl[b]["P"] > max_pop, cost(a, b), a, b))
    h = []
    for a in list(cl):
        for b in nb[a]:
            if a < b:
                push_a(h, a, b)
    while h:
        _, _, a, b = heapq.heappop(h)
        if a not in cl or b not in cl or not (small(a) or small(b)):
            continue
        if (cl[a]["lock"] and not small(b)) or (cl[b]["lock"] and not small(a)):
            continue
        m = merge(a, b)
        for y in nb[m]:
            push_a(h, m, y)
    if stop_het is not None:
        okb = lambda a, b: cl[a]["noplace"] and cl[b]["noplace"] and cl[a]["P"] + cl[b]["P"] <= max_pop
        h = [(cost(a, b), a, b) for a in list(cl) for b in nb[a] if a < b and okb(a, b)]
        heapq.heapify(h)
        while h:
            _, a, b = heapq.heappop(h)
            if a not in cl or b not in cl or het_after(a, b) > stop_het:
                continue
            m = merge(a, b)
            for y in nb[m]:
                if okb(m, y):
                    heapq.heappush(h, (cost(m, y), m, y))
    return {x: of[x] for x in nodes}, {c: (v["lab"], v["lock"]) for c, v in cl.items()}


def het(Zs, ws):
    """Residents-weighted RMS over features of the within-area SD (national SD units)."""
    X = np.array(Zs); w = np.maximum(np.array(ws, dtype=float), 1.0)
    mu = (w[:, None] * X).sum(0) / w.sum()
    return math.sqrt(float((w[:, None] * (X - mu) ** 2).sum()) / w.sum() / X.shape[1])
