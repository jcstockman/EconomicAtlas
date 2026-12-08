"""Subareas re-cut in pieces release 1.9.1 (regions/pieces/subarea_apart.csv): share a pillar file's subarea values between the
old subarea and the part kept apart, without rebuilding the pillar.

Two small parts cut off by water were kept apart as subareas of their own so that districts nest the subareas: Cohasset
(25021-00904b, from 25021-00904) and Vashon Island (53033-03-23308b, from 53033-03-23308). The pillar and context files
(regions/pillars/*_units.json, regroup/*_units.json) hold one row per subarea, built when the subarea was whole. Here each
additive field of the old row (the file's "additive" list, or every field where it has none: points, counts and weighted
sums) is shared between the two parts by the community-area keys (regions/keys/keys_communities.csv: LODES jobs for the
pillars, residents for the context views, whose fields are residence counts), and every other field is copied. The split is
modelled (about 20,000 residents in all); a rebuild of the pillar places each source exactly.
usage: python3 split_subareas.py   (idempotent: a file that already has the new subarea is left alone)
"""
import csv, glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
CONTEXT = {"environment", "politics", "mobility", "outcomes", "fiscal"}   # residence-based views: shared by residents


def main():
    apart = {}
    for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv"))):
        if r["assign"] == "apart":
            apart[r["subarea_id"]] = r["subarea_id"][:-1]   # new subarea -> the subarea it came from
    keys = {r["community_id"]: r for r in csv.DictReader(open(os.path.join(R, "keys", "keys_communities.csv")))}
    share = {}   # (new subarea, key) -> its share of old + new
    for new, old in apart.items():
        for k in ("jobs_total", "res_population"):
            v = {p: sum(float(r[k]) for r in keys.values() if r["parent_id"] == p) for p in (new, old)}
            share[(new, k)] = v[new] / (v[new] + v[old]) if v[new] + v[old] else 0.0
    for f in sorted(glob.glob(os.path.join(HERE, "*_units.json")) + glob.glob(os.path.join(HERE, "regroup", "*_units.json"))):
        d = json.load(open(f))
        S = d.get("subareas")
        if not S:
            continue
        name = os.path.basename(f)[:-len("_units.json")]
        fields = d["fields"]; add = set(d["additive"]) if d.get("additive") else set(fields)
        k = "res_population" if name in CONTEXT else "jobs_total"
        done = []
        for new, old in sorted(apart.items()):
            if new in S or old not in S:
                continue
            s = share[(new, k)]; row = S[old]
            nr, orow = [], []
            for fld, v in zip(fields, row):
                if isinstance(v, (int, float)) and not isinstance(v, bool) and fld in add:
                    a = v * s; nr.append(round(a, 6)); orow.append(round(v - a, 6))
                else:
                    nr.append(v); orow.append(v)
            S[old], S[new] = orow, nr; done.append(f"{new} {s:.3f}")
        if done:
            d["subareas"] = dict(sorted(S.items()))
            json.dump(d, open(f, "w"), separators=(",", ":"))
            print(f"{os.path.relpath(f, HERE)}: {', '.join(done)} ({k})")


if __name__ == "__main__":
    main()
