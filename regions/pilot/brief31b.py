"""Second naming pass of the coherence run: briefs for areas still unnamed after carrying the review (out31b/final,
names = FIXME), with each area's contents after the review's moves and every name already used in its metro."""
import collections, csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, ".."); F = os.path.join(HERE, os.environ.get("OUT31", "out31b"), "final")
cn = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(R, "pieces", "community_areas_summary.csv")))}
smn = {r["subregion_id"]: r["name"] for r in csv.DictReader(open(os.path.join(R, "metros", "subregions.csv")))}
title = {r["cbsa"]: r["cbsa_title"] for r in csv.DictReader(open(os.path.join(R, "metros", "districts.csv")))}
nm = {(r["level"], r["id"]): r["name"] for r in csv.DictReader(open(os.path.join(F, "names31.csv")))}
rows = list(csv.DictReader(open(os.path.join(F, "tracts31.csv"))))
pop = collections.Counter()
for r in csv.DictReader(open(os.path.join(R, "pieces", "community_areas_summary.csv"))):
    pop[r["community_id"]] = float(r["pop2020"] or 0)
tree = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(set)))
for r in rows:
    tree[r["cbsa"]][r["district_id"]][r["subdistrict_id"]].add(r["community_id"])
smof = {r["district_id"]: r["subregion_id"] for r in rows}
out = {}
for m, ds in sorted(tree.items()):
    need = [("district", d) for d in ds if nm[("district", d)] == "FIXME"] + [("sd", s) for d in ds for s in ds[d] if nm[("sd", s)] == "FIXME"]
    if not need:
        continue
    L = [f"### {m} {title[m]}", "Names already used (sub-districts): " + "; ".join(sorted(nm[("sd", s)] for d in ds for s in ds[d] if nm[("sd", s)] != "FIXME")),
         "Names already used (districts and sub-metros): " + "; ".join(sorted({nm[("district", d)] for d in ds if nm[("district", d)] != "FIXME"} | {smn[s] for s in {smof[d] for d in ds} if s}))]
    for lvl, i in need:
        if lvl == "district":
            parts = [(s, sum(pop[c] for c in ds[i][s])) for s in ds[i]]
            L.append(f"NAME district {i} ({sum(p for _, p in parts)/1e3:.0f}k residents) | sub-districts: " + "; ".join(f"{nm[('sd', s)]} {p/1e3:.0f}k" for s, p in sorted(parts, key=lambda z: -z[1])))
        else:
            d = next(d for d in ds if i in ds[d])
            cs = sorted(ds[d][i], key=lambda c: -pop[c])
            L.append(f"NAME sd {i} ({sum(pop[c] for c in cs)/1e3:.0f}k; in district {nm[('district', d)]}) | community areas: "
                     + "; ".join(f"{nm[('community', c)]} {pop[c]/1e3:.0f}k" + (f" [{cn[c]['places'][:60]}]" if cn[c].get("places") else "") for c in cs))
    out[m] = "\n".join(L)
os.makedirs(os.path.join(HERE, os.environ.get("OUT31", "out31b"), "briefs2"), exist_ok=True)
ms = sorted(out); NG = int(os.environ.get("NGROUPS", 2))
tot = sum(len(out[m]) for m in ms); groups = [[] for _ in range(NG)]; acc = 0
for m in ms:
    groups[min(NG - 1, int(acc / tot * NG))].append(m); acc += len(out[m])
for g, sel in enumerate(groups, 1):
    open(os.path.join(HERE, os.environ.get("OUT31", "out31b"), "briefs2", f"names{g}.txt"), "w").write("\n\n".join(out[m] for m in sel) + "\n")
    print(g, len(sel), sum(len(out[m]) for m in sel))
