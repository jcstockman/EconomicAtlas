"""Coherence run: carry the local review of the first run (out31/review) over to the rerun with the ring test (out31b).
A rerun sub-district or district that holds 90% of a first-run area's activity and 90% of its own in it (two-way)
takes that area's reviewed name (or its 3.0 name); community renames carry as they are (community IDs do not change);
a move carries when its target sub-district maps to one rerun sub-district holding 60%+ of it; flags carry with the
mapped ID where there is one. Rerun areas with no match are listed for a second naming pass.
Writes out31b/review/carried.csv (same columns as the review files) and out31b/review/unnamed.csv.
usage: python3 carry31.py
"""
import collections, csv, glob, os

HERE = os.path.dirname(os.path.abspath(__file__))
A, B = os.path.join(HERE, "out31"), os.path.join(HERE, os.environ.get("OUT31", "out31b"))


def main():
    ta = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(A, "tracts31.csv")))}
    tb = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(B, "tracts31.csv")))}
    import pickle
    act = {r["tract_geoid"]: r["act"] for r in pickle.load(open(os.path.join(B, "raw31.pkl"), "rb"))}
    amap = {}   # (level, rerun id) -> first-run id
    tgt = {}    # first-run sd -> rerun sd holding 60%+
    for lvl, col in (("sd", "subdistrict_id"), ("district", "district_id")):
        aa = collections.Counter(); bb = collections.Counter(); ov = collections.Counter()
        for t, r in tb.items():
            a, b = ta[t][col], r[col]; v = act[t]
            aa[a] += v; bb[b] += v; ov[(a, b)] += v
        for (a, b), v in ov.items():
            if v >= 0.9 * aa[a] and v >= 0.9 * bb[b]:
                amap[(lvl, b)] = a
            if lvl == "sd" and v >= 0.6 * aa[a]:
                tgt[a] = b
    rev = []
    for p in sorted(glob.glob(os.path.join(A, "review", "group*.csv"))):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            rev.append({k.strip(): (v or "").strip() for k, v in r.items() if k})
    names = {(r["level"], r["id"]): r["name"] for r in rev if r.get("action") in ("name", "rename") and r.get("level") in ("sd", "district")}
    # names of a later, fully named run (NAMES_FROM, e.g. out31c/final): matched the same way, they come first
    nf = os.environ.get("NAMES_FROM")
    amap2, names2 = {}, {}
    if nf:
        tn = {r["tract_geoid"]: r for r in csv.DictReader(open(os.path.join(HERE, nf, "tracts31.csv")))}
        names2 = {(r["level"], r["id"]): r["name"] for r in csv.DictReader(open(os.path.join(HERE, nf, "names31.csv"))) if r["name"] != "FIXME"}
        for lvl, col in (("sd", "subdistrict_id"), ("district", "district_id")):
            aa = collections.Counter(); bb = collections.Counter(); ov = collections.Counter()
            for t, r in tb.items():
                a, b = tn[t][col], r[col]; v = act[t]
                aa[a] += v; bb[b] += v; ov[(a, b)] += v
            for (a, b), v in ov.items():
                if v >= 0.9 * aa[a] and v >= 0.9 * bb[b]:
                    amap2[(lvl, b)] = a
    out = []
    areas = list(csv.DictReader(open(os.path.join(B, "areas31.csv"))))
    unnamed = []
    for x in areas:
        lvl = "sd" if x["level"] == "sd" else "district"
        a = amap.get((lvl, x["id"]))
        nm = names.get((lvl, a)) if a else None
        a2 = amap2.get((lvl, x["id"]))
        if a2 and names2.get((lvl, a2)):
            nm, a = names2[(lvl, a2)], f"{nf}:{a2}"
        if nm:
            out.append(dict(cbsa=x["cbsa"], level=lvl, id=x["id"], action="name" if not x["kept"] == "1" else "rename", name=nm, move_to="", note=f"carried from {a}"))
        elif x["kept"] != "1":
            unnamed.append(dict(cbsa=x["cbsa"], level=lvl, id=x["id"], act=x["act"], from30=x["from30"], first_run=a or ""))
    nmov = nflag = 0
    for r in rev:
        if r.get("action") == "rename" and r.get("level") == "community":
            out.append(dict(r))
        elif r.get("action") == "move" and r.get("move_to") in tgt:
            q = dict(r); q["move_to"] = tgt[r["move_to"]]; q["note"] = (q.get("note", "") + f" [target {r['move_to']}]")[:240]; out.append(q); nmov += 1
        elif r.get("action") == "flag":
            q = dict(r); lvl = r.get("level")
            inv = {v: k[1] for k, v in amap.items() if k[0] == lvl}
            if r.get("id") in inv:
                q["id"] = inv[r["id"]]
            q["note"] = (q.get("note", "") + f" [first run {r.get('id')}]")[:300]; out.append(q); nflag += 1
    os.makedirs(os.path.join(B, "review"), exist_ok=True)
    cols = ["cbsa", "level", "id", "action", "name", "move_to", "note"]
    w = csv.DictWriter(open(os.path.join(B, "review", "group_carried.csv"), "w"), fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(out)
    w = csv.DictWriter(open(os.path.join(B, "review", "unnamed.csv"), "w"), fieldnames=list(unnamed[0]) if unnamed else ["id"]); w.writeheader(); w.writerows(unnamed)
    print(f"names carried {sum(1 for o in out if o['action'] in ('name', 'rename') and o['level'] != 'community')}, community renames "
          f"{sum(1 for o in out if o['level'] == 'community' and o['action'] == 'rename')}, moves {nmov} of {sum(1 for r in rev if r.get('action') == 'move')}, "
          f"flags {nflag}; new areas still unnamed {len(unnamed)}")


if __name__ == "__main__":
    main()
