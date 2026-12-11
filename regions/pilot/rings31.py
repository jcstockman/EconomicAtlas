"""ring check: areas whose activity centre lies on a tract outside them with none of their own tracts within 2 km"""
import collections, csv, math, os, pickle, sys
from shapely import STRtree
from shapely.geometry import Point
HERE = os.path.dirname(os.path.abspath(__file__))
d, cache = sys.argv[1], sys.argv[2]
raw = pickle.load(open(os.path.join(HERE, d, "raw31.pkl"), "rb"))
T = {r["t"]: r for r in csv.DictReader(open(os.path.join(cache, "pilot_tracts.csv")))}
bym = collections.defaultdict(list)
for r in raw:
    bym[r["cbsa"]].append(r)
res = collections.Counter(); ex = collections.defaultdict(list)
for m, rs in bym.items():
    kx = 111.32 * math.cos(math.radians(float(T[rs[0]["tract_geoid"]]["y"])))
    tl_ = [r["tract_geoid"] for r in rs]; tree = STRtree([Point(float(T[t]["x"]) * kx, float(T[t]["y"]) * 111.32) for t in tl_])
    for lvl, key in (("sd 3.0", "sd30"), ("sd 3.1", "sd"), ("d 3.0", "d30"), ("d 3.1", "district")):
        g = collections.defaultdict(list)
        for r in rs:
            g[r[key]].append(r)
        for a, xs in g.items():
            A = sum(r["act"] for r in xs) or 1; ts = {r["tract_geoid"] for r in xs}
            cx = sum(float(T[r["tract_geoid"]]["x"]) * r["act"] for r in xs) / A * kx; cy = sum(float(T[r["tract_geoid"]]["y"]) * r["act"] for r in xs) / A * 111.32
            if tl_[int(tree.nearest(Point(cx, cy)))] in ts:
                continue
            if any(tl_[int(i)] in ts for i in tree.query(Point(cx, cy).buffer(float(os.environ.get("RK", 2.0))))):
                continue
            res[lvl] += 1; ex[lvl].append(a)
print(d, dict(res)); print({k: v[:12] for k, v in ex.items() if "3.1" in k})
