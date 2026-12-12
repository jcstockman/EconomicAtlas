"""print each sub-district of given metros in a coherence-run output with its main towns (residents)"""
import collections, csv, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__))
d, cache, metros = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
raw = pickle.load(open(os.path.join(HERE, d, "raw31.pkl"), "rb"))
T = {r["t"]: r for r in csv.DictReader(open(os.path.join(cache, "pilot_tracts.csv")))}
for m in metros:
    g = collections.defaultdict(collections.Counter); dd = {}
    for r in raw:
        if r["cbsa"] == m:
            t = T[r["tract_geoid"]]; g[r["sd"]][t["jname"] or ("rest of " + t["county"])] += float(t["pop"]); dd[r["sd"]] = r["district"]
    print("==", m)
    for s in sorted(g, key=lambda s: dd[s]):
        print(f"  D{dd[s][-6:]} {sum(g[s].values())/1e3:5.0f}k  " + "; ".join(f"{k} {v/1e3:.0f}k" for k, v in g[s].most_common(6)))
