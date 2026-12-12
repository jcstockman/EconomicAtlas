"""3.0 against the coherence run (coherence31.py): by level, nationally and per metro.
  compactness  population-weighted mean of C = A^2 / 2 pi I over settled land (as in the 3.0 comparisons)
  towns split  towns (incorporated places, governing towns) of 30k+ that fit under the level's ceiling but have under 90%
               of their residents in one area
  PUMA kept    activity-weighted share of each 2020 PUMA that lies in its main area (how far areas follow PUMA lines)
  size CV      coefficient of variation of activity (parity: lower is more even)
  pieces       areas whose tracts do not form one connected piece over land (water under 0.5 km bridged)
usage: python3 eval31.py --cache DIR      (reads out31/raw31.pkl; writes out31/eval31.csv)
"""
import argparse, collections, csv, math, os, pickle, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import pilot_redraw as pr  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args()
    sys.path.insert(0, os.path.join(R, "metros")); sys.path.insert(0, os.path.join(R, "pieces"))
    import build_crosswalk as bx
    bx.CACHE = a.cache
    import tract_land as tl
    pairs, gaps = tl.pairs(), tl.gaps()
    raw = pickle.load(open(os.path.join(HERE, os.environ.get("OUT31", "out31"), "raw31.pkl"), "rb"))
    T = {r["t"]: r for r in csv.DictReader(open(os.path.join(a.cache, "pilot_tracts.csv")))}
    for r in T.values():
        for k in ("pop", "jobs", "land", "x", "y"):
            r[k] = float(r[k])
    puma = {}
    with open(os.path.join(a.cache, "2020_Census_Tract_to_2020_PUMA.txt"), encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            puma[r["STATEFP"] + r["COUNTYFP"] + r["TRACTCE"]] = r["STATEFP"] + r["PUMA5CE"]
    adj = collections.defaultdict(set)
    for (x, y), (land, _) in pairs.items():
        if land >= 0.15:
            adj[x].add(y); adj[y].add(x)
    for (x, y), d in gaps.items():
        if d < 0.5:
            adj[x].add(y); adj[y].add(x)
    bym = collections.defaultdict(list)
    for r in raw:
        bym[r["cbsa"]].append(r)
    LV = [("sub-districts", "sd30", "sd", 312e3), ("districts", "d30", "district", 950e3)]
    out = []; nat = collections.defaultdict(lambda: collections.defaultdict(list))
    for m, rs in sorted(bym.items()):
        kx = 111.32 * math.cos(math.radians(sum(T[r["tract_geoid"]]["y"] for r in rs) / len(rs)))
        for lab, k0, k1, hi in LV:
            row = dict(cbsa=m, level=lab)
            for ver, key in (("3.0", k0), ("3.1", k1)):
                grp = collections.defaultdict(list)
                for r in rs:
                    grp[r[key]].append(r["tract_geoid"])
                cs = []
                for ts in grp.values():
                    mm = pr.msum((lambda q: (q, q * T[t]["x"] * kx, q * T[t]["y"] * 111.32, q * ((T[t]["x"] * kx) ** 2 + (T[t]["y"] * 111.32) ** 2) + q * q / (2 * math.pi)))(min(T[t]["land"], T[t]["pop"] / 100) * 2.59) for t in ts)
                    cs.append((pr.cidx(mm), sum(T[t]["pop"] for t in ts)))
                comp = sum(c * p for c, p in cs) / max(1, sum(p for c, p in cs))
                JP = collections.Counter(); JA = collections.defaultdict(collections.Counter)
                PA = collections.defaultdict(collections.Counter)
                act = collections.Counter()
                for r in rs:
                    t = r["tract_geoid"]; j = T[t]["jur"]
                    if j:
                        JP[j] += T[t]["pop"]; JA[j][r[key]] += T[t]["pop"]
                    PA[puma.get(t)][r[key]] += r["act"]; act[r[key]] += r["act"]
                fit = [j for j, p in JP.items() if 30e3 <= p <= hi]
                split = sum(1 for j in fit if JA[j].most_common(1)[0][1] / JP[j] < 0.9)
                pk = sum(c.most_common(1)[0][1] for c in PA.values()) / max(1, sum(sum(c.values()) for c in PA.values()))
                xs = list(act.values()); mu = sum(xs) / len(xs)
                cv = (sum((x - mu) ** 2 for x in xs) / len(xs)) ** 0.5 / mu
                pieces = 0
                for ts in grp.values():
                    st = set(ts)
                    if len(pr.comps(st, lambda x: adj[x] & st)) > 1 and sum(T[t]["pop"] for t in ts) > 0:
                        pieces += 1
                row.update({f"n_{ver}": len(grp), f"compact_{ver}": round(comp, 3), f"split_{ver}": split, f"fit": len(fit),
                            f"puma_{ver}": round(pk, 3), f"cv_{ver}": round(cv, 3), f"pieces_{ver}": pieces})
                for k, v in ((f"n_{ver}", len(grp)), (f"split_{ver}", split), (f"pieces_{ver}", pieces)):
                    nat[lab][k].append(v)
                nat[lab][f"compact_{ver}"].append((comp, sum(T[r["tract_geoid"]]["pop"] for r in rs)))
                nat[lab][f"puma_{ver}"].append((pk, sum(r["act"] for r in rs)))
                nat[lab][f"cv_{ver}"].append((cv, len(grp)))
            out.append(row)
    w = csv.DictWriter(open(os.path.join(HERE, os.environ.get("OUT31", "out31"), "eval31.csv"), "w"), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    for lab, d in nat.items():
        wm = lambda xs: sum(v * w for v, w in xs) / sum(w for v, w in xs)
        print(f"{lab:14s} count {sum(d['n_3.0'])} -> {sum(d['n_3.1'])}; compactness {wm(d['compact_3.0']):.3f} -> {wm(d['compact_3.1']):.3f}; "
              f"towns split {sum(d['split_3.0'])} -> {sum(d['split_3.1'])}; PUMA kept {wm(d['puma_3.0']):.3f} -> {wm(d['puma_3.1']):.3f}; "
              f"size CV {wm(d['cv_3.0']):.2f} -> {wm(d['cv_3.1']):.2f}; in pieces {sum(d['pieces_3.0'])} -> {sum(d['pieces_3.1'])}")


if __name__ == "__main__":
    main()
