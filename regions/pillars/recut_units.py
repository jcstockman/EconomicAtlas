"""Atlas units re-cut in pieces release 2.0 (regions/pieces/recut_pieces.py): move the pillar and context files
(regions/pillars/*_units.json, regroup/*_units.json) onto the 2.0 units without rebuilding each pillar.

Each re-cut unit is whole subareas of the 1.9.1 units, and in every file that holds subarea rows a unit's row is the sum of
its subareas' rows (checked here before anything is written: every additive field of every 1.9.1 unit with subareas
within 0.2%). So:
  subareas      rows keep their values under their new IDs (recut_map.csv, kind subarea)
  units, files with subareas     a re-cut unit's additive fields are the sum of its subareas' rows (exact, not modelled);
                each other field is copied from the 1.9.1 unit holding most of its residents
  units, files without subareas  (climate, housing; base is rebuilt by build_base_units.py) additive fields are shared
                from the 1.9.1 units by 2025 residents (recut_map.csv, kind unit: residents of each old -> new part);
                modelled. Housing medians are recomputed by build_housing_units.py --levels-only
  classes       (research) a re-cut unit's institutions are the sum of its subareas'
Rows of units that no longer exist (the five whole counties re-cut, retired IDs) are dropped.
usage: python3 recut_units.py   (idempotent: a file whose rows already hold every 2.0 unit is left alone)
"""
import collections, csv, glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
SKIP = {"base"}   # rebuilt from the data files (make base)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def main():
    rm = list(csv.reader(open(os.path.join(R, "pieces", "recut_map.csv"))))[1:]
    upart = collections.defaultdict(dict)   # new unit -> {old unit: 2025 residents of the old unit in it}
    for k, o, n, p in rm:
        if k == "unit":
            upart[n][o] = float(p)
    sub_new = {o: n for k, o, n, _ in rm if k == "subarea"}
    old_units = {o for d in upart.values() for o in d}
    oshare = collections.defaultdict(float)
    for n, d in upart.items():
        for o, p in d.items():
            oshare[o] += p
    subs_of = collections.defaultdict(set)   # 2.0 unit -> its 2.0 subareas
    for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv"))):
        if r["subarea_id"] and (r["piece_id"] in upart):
            subs_of[r["piece_id"]].add(r["subarea_id"])
    par19 = {}
    for r in csv.DictReader(open(os.path.join(R, "pieces", "releases", "1.9.1", "crosswalk_tract_subarea.csv"))):
        if r["subarea_id"]:
            par19[r["subarea_id"]] = r["piece_id"] or r["county_fips"]
    files = sorted(glob.glob(os.path.join(HERE, "*_units.json")) + glob.glob(os.path.join(HERE, "regroup", "*_units.json")))
    for f in files:
        name = os.path.basename(f)[:-len("_units.json")]
        d = json.load(open(f))
        rows = d.get("rows")
        if name in SKIP or not isinstance(rows, dict):
            continue
        if all(n in rows for n in upart if any(o in rows for o in upart[n])) and not (old_units - set(upart)) & set(rows):
            print(f"{os.path.relpath(f, HERE)}: already on 2.0 units"); continue
        fields = d["fields"]; add = set(d["additive"]) if d.get("additive") else set(fields)
        ia = [i for i, x in enumerate(fields) if x in add]
        S = d.get("subareas")
        lead = {n: max(dd, key=dd.get) for n, dd in upart.items()}   # the old unit holding most of a new unit's residents
        if S:
            # check: a 1.9.1 unit's additive fields are the sum of its subareas
            by = collections.defaultdict(list)
            for s in S:
                by[par19.get(s)].append(s)
            worst = 0.0
            for u, ss in by.items():
                if u in rows and u in old_units:
                    for i in ia:
                        v = rows[u][i]
                        if num(v) and v:
                            sm = sum(S[s][i] for s in ss if num(S[s][i]))
                            worst = max(worst, abs(sm - v) / abs(v))
            assert worst < 0.002, (name, worst)
            S2 = {sub_new.get(s, s): v for s, v in S.items()}
            new_rows = {}
            for n in upart:
                ss = [s for s in subs_of[n] if s in S2]
                if not ss:
                    continue
                base = rows.get(lead[n])
                row = []
                for i, x in enumerate(fields):
                    if i in ia:
                        vs = [S2[s][i] for s in ss if num(S2[s][i])]
                        row.append(round(sum(vs), 6) if vs else None)
                    else:
                        row.append(base[i] if base else None)
                new_rows[n] = row
            d["subareas"] = dict(sorted(S2.items()))
            how = "subarea sums"
        else:
            new_rows = {}
            for n, dd in upart.items():
                if not any(o in rows for o in dd):
                    continue
                row = []
                for i, x in enumerate(fields):
                    if i in ia:
                        vs = [rows[o][i] * p / oshare[o] for o, p in dd.items() if o in rows and num(rows[o][i]) and oshare[o]]
                        row.append(round(sum(vs), 6) if vs else None)
                    else:
                        row.append(rows[lead[n]][i] if lead[n] in rows else None)
                new_rows[n] = row
            how = "shared by residents (modelled)"
        # totals stay: every additive field sums as before
        tot0 = [sum(rows[o][i] for o in old_units if o in rows and num(rows[o][i])) for i in ia]
        for o in old_units:
            rows.pop(o, None)
        rows.update(new_rows)
        tot1 = [sum(new_rows[n][i] for n in new_rows if num(new_rows[n][i])) for i in ia]
        gap = max((abs(a - b) / abs(a) for a, b in zip(tot0, tot1) if a), default=0.0)
        assert gap < 0.002, (name, gap)
        d["rows"] = dict(sorted(rows.items()))
        if isinstance(d.get("classes"), dict):
            C = {sub_new.get(k, k): v for k, v in d["classes"].items() if k not in old_units}
            for n in upart:
                acc = collections.Counter()
                for s in subs_of[n]:
                    for inst, v in C.get(s, {}).items():
                        acc[inst] += v
                if acc:
                    C[n] = dict(sorted(acc.items(), key=lambda kv: -kv[1]))
            d["classes"] = C
        if isinstance(d.get("levels"), dict) and isinstance(d["levels"].get("unit"), dict):
            L = d["levels"]["unit"]
            for o in old_units:
                L.pop(o, None)
        json.dump(d, open(f, "w"), separators=(",", ":"))
        print(f"{os.path.relpath(f, HERE)}: {len(new_rows)} re-cut units ({how}); totals within {gap:.1e}")


if __name__ == "__main__":
    main()
