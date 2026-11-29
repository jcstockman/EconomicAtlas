"""CBSA checks for a point pillar's county file, in the registry's validation format.

Sums county points to the 2023 CBSAs; rank correlation with population and Corporate Power; R² and elasticity of log
points on log population; sensitivity of the top 25 to moving each weight by ±50% (the others rescaled to keep 1,000).
usage: python3 validate_pillar.py --pillars DIR [--counties FILE]   (the atlas's data/pillars; FILE defaults to
       research_counties.json next to this script; reads cpi_counties.json here and DIR/../geo/crosswalk.json)
"""
import argparse, collections, json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))


def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def corr(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y)); sx = sum((a - mx) ** 2 for a in x); sy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sx * sy)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True); ap.add_argument("--counties"); a = ap.parse_args()
    rc = json.load(open(a.counties or os.path.join(HERE, "research_counties.json"))); F = {f: i for i, f in enumerate(rc["fields"])}
    cpi = json.load(open(os.path.join(HERE, "cpi_counties.json")))
    xw = json.load(open(os.path.join(a.pillars, "..", "geo", "crosswalk.json")))
    XF = xw["fields"].index("cbsa"); cb = {c: v[XF] for c, v in xw["counties"].items() if v[XF]}
    names = {}
    W = rc["weights"]; comp = ["p_" + k for k in W]
    agg = collections.defaultdict(lambda: collections.Counter())
    pop_of = {}
    if "pop" not in F:   # population from Base when the pillar file has none
        b = json.load(open(os.path.join(a.pillars, "base", "counties.json"))); pop_of = {c: v[b["fields"].index("pop")] for c, v in b["rows"].items()}
    for c, v in rc["rows"].items():
        k = cb.get(c)
        if not k:
            continue
        for f in comp:
            agg[k][f] += v[F[f]]
        agg[k]["pop"] += v[F["pop"]] if "pop" in F else pop_of.get(c, 0.0)
    for c, v in cpi["rows"].items():
        if cb.get(c) in agg:
            agg[cb[c]]["cp"] += v[0]
    ks = sorted(k for k in agg if agg[k]["pop"] > 0); pts = [sum(agg[k][f] for f in comp) for k in ks]; pop = [agg[k]["pop"] for k in ks]
    cp = [agg[k]["cp"] for k in ks]
    sp_pop, sp_cpi = corr(ranks(pts), ranks(pop)), corr(ranks(pts), ranks(cp))
    lx = [math.log(p) for p in pop]; ly = [math.log1p(p) for p in pts]
    r2 = corr(lx, ly) ** 2
    pos = [(math.log(q), math.log(p)) for p, q in zip(pts, pop) if p > 0]   # (log population, log points)
    mx2, my2 = sum(x for x, _ in pos) / len(pos), sum(y for _, y in pos) / len(pos)
    el = sum((x - mx2) * (y - my2) for x, y in pos) / sum((x - mx2) ** 2 for x, _ in pos)
    base_top = sorted(range(len(ks)), key=lambda i: -pts[i])[:25]; base_rank = {i: r for r, i in enumerate(sorted(range(len(ks)), key=lambda i: -pts[i]))}
    shifts, top10 = [], []
    for f in comp:
        for m in (0.5, 1.5):
            w = {g: W[g[2:]] * (m if g == f else 1.0) for g in comp}; s = sum(w.values())
            sc = [sum(agg[k][g] * (w[g] / W[g[2:]]) / s for g in comp) for k in ks]
            order = sorted(range(len(ks)), key=lambda i: -sc[i]); rk = {i: r for r, i in enumerate(order)}
            shifts += [abs(rk[i] - base_rank[i]) for i in base_top]
            new10 = set(order[:10]) - set(base_top[:10])
            if new10:
                top10.append(f"{'raising' if m > 1 else 'halving'} {f[2:]} brings in {', '.join(ks[i] for i in new10)}")
    shifts.sort()
    print(json.dumps({"level": "CBSA", "n_cbsa": len(ks), "spearman_pop": round(sp_pop, 3), "spearman_cpi": round(sp_cpi, 3),
                      "r2_logpop": round(r2, 3), "elasticity_pop": round(el, 3), "sens_max_shift": max(shifts),
                      "sens_median_shift": shifts[len(shifts) // 2], "top10_changes": top10,
                      "top25": [[k, round(pts[i], 2)] for i, k in ((i, ks[i]) for i in base_top)]}, indent=1))


if __name__ == "__main__":
    main()
