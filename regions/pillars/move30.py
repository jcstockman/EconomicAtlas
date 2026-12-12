"""Geography release 3.0 (regions/pieces/release30.py): move the pillar and context files (regions/pillars/*_units.json,
regroup/*_units.json) onto the 3.0 atlas units and sub-districts without rebuilding each pillar.

Release 3.0 re-cuts the atlas units of the 111 metro areas at the new district lines (county x district) and replaces the
PUMA subareas by sub-districts, so most metro units and every subarea change. Values move at tract level:
  fine areas    a 2.2 subarea where the file holds subarea rows (the pillars' own placement, finer than units), else
                the 2.2 unit
  shares        each fine area's additive fields are shared among its tracts by LODES jobs at the workplace (pillar
                files) or 2025 residents (context views: climate, environment, fiscal, housing, mobility, outcomes,
                politics); modelled
  units         a 3.0 unit whose tracts are exactly a 2.2 unit's keeps that unit's row as it was; every other 3.0 unit is
                the sum of its tracts' shares; a non-additive field comes from the 2.2 unit holding most of its weight
  sub-districts the "subareas" rows become the 3.0 sub-districts, each the sum of its tracts' shares
  classes       (research) institution counts by class shared the same way, kept to three decimals
Unit rows are rescaled so each old unit keeps its totals. Rows of 2.2 units that no longer exist are dropped; additive totals are checked (within 0.2%) before a file is written.
Reads regions/pilot/base22/crosswalk_tract_unit.csv and regions/pieces/releases/2.2/crosswalk_tract_subarea.csv (2.2),
regions/units/crosswalk_tract_unit.csv and regions/pieces/crosswalk_tract_subarea.csv (3.0, after build_units.py).
usage: python3 move30.py --cache DIR   (idempotent: a file already on 3.0 units is left alone)
"""
import argparse, collections, csv, glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
SKIP = {"base"}   # rebuilt from the data files (make base)
CONTEXT = {"climate", "environment", "fiscal", "housing", "mobility", "outcomes", "politics"}


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def rd(p):
    return list(csv.DictReader(open(p, newline="")))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args()
    # the geography moved from (2.2 -> 3.0 by default; 3.1: OLD=3.0, base30 units and the frozen 3.0 sub-districts)
    old = os.environ.get("OLD_RELEASE", "2.2"); new = os.environ.get("NEW_RELEASE", "3.0")
    ou = {r["tract_geoid"]: r["unit_id"] for r in rd(os.path.join(R, "pilot", "base" + old.replace(".", ""), "crosswalk_tract_unit.csv"))}
    osa = {r["tract_geoid"]: r["subarea_id"] for r in rd(os.path.join(R, "pieces", "releases", old, "crosswalk_tract_subarea.csv")) if r["subarea_id"]}
    nu = {r["tract_geoid"]: r["unit_id"] for r in rd(os.path.join(R, "units", "crosswalk_tract_unit.csv"))}
    nsd = {r["tract_geoid"]: r["subarea_id"] for r in rd(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")) if r["subarea_id"] and r["tract_geoid"][:2] != "72"}
    p25 = {r["tract_geoid"]: float(r["pop2025_est"]) for r in rd(os.path.join(R, "pieces", "tract_pop2025_metro.csv"))}
    jobs = {r["t"]: float(r["jobs"]) for r in rd(os.path.join(a.cache, "pilot_tracts.csv"))}
    om = collections.defaultdict(set); nm_ = collections.defaultdict(set)
    for t, u in ou.items():
        om[u].add(t)
    for t, u in nu.items():
        nm_[u].add(t)
    same = {u for u, ts in nm_.items() if u in om and om[u] == ts}
    moved = {t for t, u in nu.items() if u not in same}          # tracts whose unit changed
    new_units = {nu[t] for t in moved}; old_units = {ou[t] for t in moved}
    print(f"3.0 units: {len(nm_)}; unchanged {len(same)}; re-cut {len(new_units)} from {len(old_units)} 2.2 units; "
          f"{len(set(nsd.values()))} sub-districts")
    files = sorted(glob.glob(os.path.join(HERE, "*_units.json")) + glob.glob(os.path.join(HERE, "regroup", "*_units.json")))
    for f in files:
        name = os.path.basename(f)[:-len("_units.json")]
        d = json.load(open(f)); rows = d.get("rows")
        if name in SKIP or not isinstance(rows, dict):
            continue
        if d.get("geography_release") == new or (new == "3.0" and any("-SD" in k for k in (d.get("subareas") or {}))) or \
                not (old_units - new_units) & set(rows) and all(u in rows for u in new_units if any(o in rows for o in old_units)) and \
                not any(k in d.get("subareas", {}) for k in list(osa.values())[:50]):
            print(f"{os.path.relpath(f, HERE)}: already on 3.0"); continue
        fields = d["fields"]; add = set(d["additive"]) if d.get("additive") else set(fields)
        ia = [i for i, x in enumerate(fields) if x in add]
        S = d.get("subareas") or {}
        w = (lambda t: p25.get(t, 0.0) + 0.01) if name in CONTEXT else (lambda t: jobs.get(t, 0.0) + 0.01)
        # a 2.2 unit with subarea rows is shared from them only: a subarea missing from the file holds nothing (zero)
        with_s = {ou[t] for t in ou if osa.get(t) in S}
        fine = lambda t: osa[t] if osa.get(t) and ou[t] in with_s else ou[t]
        val = lambda k: S[k] if k in S else rows.get(k)
        W = collections.Counter()   # every tract of a fine area counts in its weight
        for t in ou:
            W[fine(t)] += w(t)
        acc_u = collections.defaultdict(lambda: [0.0] * len(fields)); acc_s = collections.defaultdict(lambda: [0.0] * len(fields))
        lead = collections.defaultdict(collections.Counter)
        C = d.get("classes") if isinstance(d.get("classes"), dict) else None
        cu = collections.defaultdict(collections.Counter); cs = collections.defaultdict(collections.Counter)
        has_u, has_s = set(), set()
        # unit rows: tract shares rescaled so each old unit keeps its own totals (a file's sub-district rows need not
        # add up exactly to its unit rows); a field the shares miss in an old unit falls back to unit-level shares
        Wu = collections.Counter()
        for t in ou:
            Wu[ou[t]] += w(t)
        den = collections.defaultdict(lambda: [0.0] * len(fields))
        for t in moved:
            k = fine(t); v = val(k)
            if v is None or not W[k]:
                continue
            for i in ia:
                if num(v[i]):
                    den[ou[t]][i] += v[i] * w(t) / W[k]
        for t in set(moved) | set(nsd):
            k = fine(t); v = val(k)
            if t in moved:
                o = ou[t]; ro = rows.get(o); has_u.add(nu[t]); lead[nu[t]][o] += w(t)
                if ro is not None and Wu[o]:
                    row = acc_u[nu[t]]
                    for i in ia:
                        if not num(ro[i]):
                            continue
                        x = v[i] * w(t) / W[k] if v is not None and W[k] and num(v[i]) else 0.0
                        dn = den[o][i]
                        row[i] += x * ro[i] / dn if abs(dn) > 1e-9 * (abs(ro[i]) + 1) else ro[i] * w(t) / Wu[o]
            if v is None or not W[k]:
                continue
            sh = w(t) / W[k]
            targets = []
            if t in moved:
                targets.append((None, nu[t], cu))
            if t in nsd:
                targets.append((acc_s, nsd[t], cs)); has_s.add(nsd[t])
            for acc, key, cc in targets:
                if acc is not None:
                    row = acc[key]
                    for i in ia:
                        if num(v[i]):
                            row[i] += v[i] * sh
                if C and k in C:
                    for inst, x in C[k].items():
                        cc[key][inst] += x * sh
        tot0 = [sum(rows[o][i] for o in rows if num(rows[o][i])) for i in ia]
        abs0 = [sum(abs(rows[o][i]) for o in rows if num(rows[o][i])) for i in ia]   # scale for fields that net out (migration)
        for o in old_units:
            rows.pop(o, None)
        for u in has_u:
            rows[u] = [round(acc_u[u][i], 6) if i in ia else None for i in range(len(fields))]
        # non-additive fields from the 2.2 unit holding most of the weight
        rows0 = json.load(open(f))["rows"]
        for u in has_u:
            lu = lead[u].most_common(1)[0][0]
            for i in range(len(fields)):
                if i not in ia:
                    rows[u][i] = rows0.get(lu, [None] * len(fields))[i]
        # points are the sum of their p_ components (rescaled one by one above)
        if "pts" in fields:
            ip = fields.index("pts"); comp = [j for j, x in enumerate(fields) if x.startswith("p_") and j in ia]
            if comp and ip in ia:
                for u in has_u:
                    if num(rows[u][ip]):
                        rows[u][ip] = round(sum(rows[u][j] or 0.0 for j in comp), 6)
        tot1 = [sum(rows[o][i] for o in rows if num(rows[o][i])) for i in ia]
        gap = max((abs(x - y) / z for x, y, z in zip(tot0, tot1, abs0) if z), default=0.0)
        assert gap < 0.002, (name, gap)
        d["rows"] = dict(sorted(rows.items()))
        if S:
            d["subareas"] = {k: [round(x, 6) if i in ia else None for i, x in enumerate(acc_s[k])] for k in sorted(has_s)}
        if C:
            C2 = {k: v for k, v in C.items() if k in d["rows"] and k not in new_units}
            for k, cc in list(cu.items()) + list(cs.items()):
                kept = {inst: round(x, 3) for inst, x in cc.items() if x >= 0.0005}
                if kept:
                    C2[k] = dict(sorted(kept.items(), key=lambda kv: -kv[1]))
            d["classes"] = C2
        if isinstance(d.get("levels"), dict) and isinstance(d["levels"].get("unit"), dict):
            for o in old_units - new_units:
                d["levels"]["unit"].pop(o, None)
        d["geography_release"] = new
        json.dump(d, open(f, "w"), separators=(",", ":"))
        print(f"{os.path.relpath(f, HERE)}: {len(has_u)} re-cut units, {len(has_s) if S else 0} sub-districts "
              f"({'residents' if name in CONTEXT else 'jobs'}, modelled); totals within {gap:.1e}")


if __name__ == "__main__":
    main()
