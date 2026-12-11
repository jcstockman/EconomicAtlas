"""compare coherence-run variants: counts, smallest areas, areas under a reference floor, rings (activity centre outside)"""
import collections, csv, math, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pilot_redraw as pr
from shapely import STRtree
from shapely.geometry import Point
cache = sys.argv[1]; dirs = sys.argv[2:]
T = {r["t"]: r for r in csv.DictReader(open(os.path.join(cache, "pilot_tracts.csv")))}
for d in dirs:
    raw = pickle.load(open(os.path.join(HERE, d, "raw31.pkl"), "rb"))
    bym = collections.defaultdict(list)
    for r in raw:
        bym[r["cbsa"]].append(r)
    out = collections.Counter(); smallest = {"sd": [], "d": []}
    for m, rs in bym.items():
        P = sum(r["pop"] for r in rs); Tg = pr.district_target(P); big = P >= 2.5e6
        kx = 111.32 * math.cos(math.radians(float(T[rs[0]["tract_geoid"]]["y"])))
        tl_ = [r["tract_geoid"] for r in rs]; tree = STRtree([Point(float(T[t]["x"]) * kx, float(T[t]["y"]) * 111.32) for t in tl_])
        for lvl, key, ref in (("sd", "sd", 60e3 if big else 40e3), ("d", "district", max(150e3, 0.5 * Tg))):
            g = collections.defaultdict(list)
            for r in rs:
                g[r[key]].append(r)
            out[lvl + " n"] += len(g)
            for a, xs in g.items():
                A = sum(r["act"] for r in xs); smallest[lvl].append(A)
                if A < ref:
                    out[lvl + " under 3.1 floor"] += 1
                if A < 0.6 * ref:
                    out[lvl + " under 60% of it"] += 1
                ts = {r["tract_geoid"] for r in xs}
                cx = sum(float(T[r["tract_geoid"]]["x"]) * r["act"] for r in xs) / A * kx; cy = sum(float(T[r["tract_geoid"]]["y"]) * r["act"] for r in xs) / A * 111.32
                if tl_[int(tree.nearest(Point(cx, cy)))] not in ts and not any(tl_[int(i)] in ts for i in tree.query(Point(cx, cy).buffer(0.5))):
                    out[lvl + " rings"] += 1
    sm = {k: sorted(v) for k, v in smallest.items()}
    print(d, dict(sorted(out.items())), "| smallest sd", [round(x / 1e3) for x in sm["sd"][:4]], "d", [round(x / 1e3) for x in sm["d"][:4]],
          "| median sd", round(sm["sd"][len(sm["sd"]) // 2] / 1e3), "d", round(sm["d"][len(sm["d"]) // 2] / 1e3))
