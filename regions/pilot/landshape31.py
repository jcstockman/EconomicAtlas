"""land-shape check of a coherence-run output: areas whose shape on full land is ring-like or scattered (C < 0.15)"""
import collections, csv, math, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pilot_redraw as pr
d = sys.argv[1]; cache = sys.argv[2]
raw = pickle.load(open(os.path.join(HERE, d, "raw31.pkl"), "rb"))
T = {r["t"]: r for r in csv.DictReader(open(os.path.join(cache, "pilot_tracts.csv")))}
for lvl, k30, k31 in (("sd", "sd30", "sd"), ("d", "d30", "district")):
    for ver, key in (("3.0", k30), ("3.1", k31)):
        g = collections.defaultdict(list); byc = {}
        for r in raw:
            g[r[key]].append(r["tract_geoid"]); byc[r[key]] = r["cbsa"]
        low = []
        for a, ts in g.items():
            kx = 111.32 * math.cos(math.radians(float(T[ts[0]]["y"])))
            ms = []
            for t in ts:
                al = max(float(T[t]["land"]), 0.01) * 2.59; X = float(T[t]["x"]) * kx; Y = float(T[t]["y"]) * 111.32
                ms.append((al, al * X, al * Y, al * (X * X + Y * Y) + al * al / (2 * math.pi)))
            c = pr.cidx(pr.msum(ms))
            if c < 0.15:
                low.append((byc[a], a, round(c, 3)))
        print(lvl, ver, "land shape < 0.15:", len(low), "of", len(g))
