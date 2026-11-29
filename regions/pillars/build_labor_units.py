"""Labor Market on atlas units (docs/specs/layers.md, Pillars on atlas units).

The tenth pillar rebuilt on atlas units (Capacities: Talent in the adopted map), with its v1 components (as decided for
Health on 2026-11-29: the regroup, which moves employment and wage mass to Base, follows later as one step). Its sector
structure and commuting flows already moved to Base. Whole-county units keep the county's published row
(data/pillars/labor/counties.json). The pieces of split counties, and the subareas of every county piece, take each
county value x their share from the component's source below the county:
  employment mass (18%)     p_emp, emp            QCEW 2025 total jobs, allocated sector by sector as for Base
  wage mass (18%)           p_wages, wages        QCEW 2025 total wages, allocated as for Base
  talent (18%)              p_ba25, ba25          ACS 2020-2024 adults 25+ with a bachelor's or higher, summed from tracts (exact)
  skilled occupations (18%) p_skilled, skilled,   OEWS has no areas below metros: jobs earning more than $3,333 a month at
                            alloc                 the workplace (LODES 8 WAC 2024, CE03)
  dynamism (18%)            p_dyn, dyn_h, dyn_g   QWI has no areas below counties: private jobs at firms aged 0-5 at the
                                                  workplace (LODES 8 WAC 2024, JT02, CFA01-03); fill likewise
  higher education (10%)    p_hied, enr, deg,     each institution at its IPEDS coordinates (HD2024): on-campus 12-month
                            hejobs, online        headcount (EFFY2024 less exclusively distance students, EFFY2024_DIST),
                                                  bachelor's and higher degrees (C2024_A) scaled by the on-campus share, and
                                                  college jobs by on-campus headcount; p_hied as the pillar builds it, a third
                                                  each of the piece's shares of US enrollment, degrees and college jobs
  pop1664                                         ACS 16+ less 65+, summed from tracts (as for Base)
  pts                                             the sum of the component points
Where a source has nothing in a county's pieces, the sector's allocation key is used, then population. Pieces add up
exactly to their county in every field.
Writes labor_units.json next to this script (published as data/pillars/labor/units.json).
usage: python3 build_labor_units.py --cache DIR --pillars DIR [--geo DIR]   (geo: the atlas's data/geo, default DIR/../geo)
needs shapely.
"""
import argparse, collections, csv, gzip, io, json, os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import build_keys as bk  # noqa: E402

IPEDS = "https://nces.ed.gov/ipeds/datacenter/data/{f}.zip"
DEGREE_LEVELS = {"5", "7", "17", "18", "19"}     # bachelor's, master's, doctor's (research, professional, other)


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0        # IPEDS codes missing or not applicable as "." or blank


def zcsv(path):
    z = zipfile.ZipFile(path)
    return csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig", errors="replace"))


def v1_counties(pillars, pid):
    """The v1 county file (counties_v1.json since the regroup replaced counties.json), else counties.json."""
    q = os.path.join(pillars, pid, "counties_v1.json")
    return q if os.path.exists(q) else os.path.join(pillars, pid, "counties.json")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True)
    ap.add_argument("--geo")
    a = ap.parse_args(); bx.CACHE = a.cache; bx.fix_hash_seed()
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    lc = json.load(open(v1_counties(a.pillars, "labor")))
    fields = lc["fields"]; FI = {f: i for i, f in enumerate(fields)}; T = lc["totals"]
    units = [u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"]
    pieces = collections.defaultdict(list)
    for u in units:
        if u["unit_type"] == "piece":
            pieces[u["county_fips"]].append(u["unit_id"])
    pieces = {c: sorted(ps) for c, ps in pieces.items()}
    for c in sp.parents():   # whole counties with subareas: their own parent, like a county kept whole as one piece
        pieces.setdefault(c, [c])
    split = {c: ps for c, ps in pieces.items() if len(ps) > 1}
    pcounty = {p: c for c, ps in pieces.items() for p in ps}
    pop25 = {u["unit_id"]: float(u["pop2025_est"]) for u in units}
    t_unit = {r["tract_geoid"]: r["unit_id"] for r in csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv")))}
    t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
    SJ = json.load(open(os.path.join(geo, "subareas.json"))); sub_of_piece = SJ["subareas"]; sk = SJ["skeys"]
    raw = collections.defaultdict(lambda: collections.defaultdict(float))

    def add(cells, src, v):
        for p, s, w in cells or []:
            raw[p][src] += v * w
            if s:
                raw[s][src] += v * w

    # 1. LODES 8 WAC 2024 blocks: high-earning jobs (CE03) and private jobs at young firms (CFA01-03)
    for ss in sorted({c[:2] for c in pieces}):
        st = bk.ST[ss]; yr = bk.LODES_YEAR.get(st, "2024")
        for jt, cols, src in (("JT00", ("CE03",), "ce03"), ("JT02", ("CFA01", "CFA02", "CFA03"), "young")):
            with gzip.open(bx.fetch(bk.LODES.format(st=st, jt=jt, yr=yr)), "rt") as fh:
                r = csv.reader(fh); h = next(r); ix = [h.index(c) for c in cols]
                for row in r:
                    t = bx.tract_2020(row[0][:11]); p = t_unit.get(t)
                    if p in pcounty:
                        add([(p, t_sa.get(t), 1.0)], src, sum(int(row[i]) for i in ix))

    # 2. ACS tract sums: bachelor's+ and 16-64 (the atlas components, units and subareas)
    subs = {s for ss in sub_of_piece.values() for s in ss}
    for fn in ("components_units.csv", "components_subareas.csv"):
        for r in csv.DictReader(open(os.path.join(R, "atlas", fn))):
            k = r.get("unit_id") or r.get("subarea_id")
            if k in pcounty or k in subs:
                f = lambda x: float(r[x]) if r.get(x) not in ("", None) else 0.0
                raw[k]["ba"] = f("acs_bachelors_plus"); raw[k]["p1664"] = max(0.0, f("acs_pop16") - f("acs_65plus"))

    # 3. colleges at their IPEDS coordinates
    P, SA = [], collections.defaultdict(list)
    for f in json.load(open(os.path.join(R, "units", "atlas_units.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            P.append((f["properties"]["unit_id"], shape(f["geometry"])))
    tree = STRtree([g for _, g in P])
    for f in json.load(open(os.path.join(R, "pieces", "subareas.geojson")))["features"]:
        if f["properties"]["county_fips"] in pieces:
            SA[f["properties"]["piece_id"]].append((f["properties"]["subarea_id"], shape(f["geometry"])))
    enr, dist, deg = {}, {}, collections.Counter()
    for r in zcsv(bx.fetch(IPEDS.format(f="EFFY2024"))):
        if r["EFFYALEV"] == "1":
            enr[r["UNITID"]] = fnum(r["EFYTOTLT"])
    for r in zcsv(bx.fetch(IPEDS.format(f="EFFY2024_DIST"))):
        if r["EFFYDLEV"] == "1":
            dist[r["UNITID"]] = fnum(r["EFYDEEXC"])
    for r in zcsv(bx.fetch(IPEDS.format(f="C2024_A"))):
        if r["CIPCODE"] == "99" and r["MAJORNUM"] == "1" and r["AWLEVEL"] in DEGREE_LEVELS:
            deg[r["UNITID"]] += fnum(r["CTOTALT"])
    ncol = 0
    for r in zcsv(bx.fetch(IPEDS.format(f="HD2024"))):
        u = r["UNITID"]; e = enr.get(u, 0.0)
        if e <= 0 or r.get("DEGGRANT") != "1":
            continue
        try:
            pt = Point(float(r["LONGITUD"]), float(r["LATITUDE"]))
        except ValueError:
            continue
        hit = [P[k][0] for k in tree.query(pt) if P[k][1].covers(pt)]
        if not hit:
            continue
        p = hit[0]
        sh = [x for x, g in SA.get(p, []) if g.covers(pt)]
        s = sh[0] if sh else (min(SA[p], key=lambda t: t[1].distance(pt))[0] if SA.get(p) else None)
        on = max(0.0, e - dist.get(u, 0.0)); share = on / e if e else 0.0
        cells = [(p, s, 1.0)]
        add(cells, "enr", on); add(cells, "deg", deg[u] * share); add(cells, "online", dist.get(u, 0.0)); ncol += 1

    # 4. QCEW 2025 total jobs and wages (as for Base)
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv"))):
        if r["level"] == "total" and r["unit_id"] in pcounty and r["emplvl"] not in ("", None):
            p = r["unit_id"]; raw[p]["qjobs"] = float(r["emplvl"]); raw[p]["qwages"] = float(r["total_wages"] or 0)
    for p in pcounty:
        raw[p]["pop"] = pop25[p]
        for j, s in enumerate(sub_of_piece.get(p, [])):
            for src, key in (("qjobs", "u_jobs"), ("qwages", "u_wages"), ("pop", "u_pop")):
                ks = (sk.get(key) or sk["u_pop"]).get(p)
                raw[s][src] = raw[p][src] * (ks[j] if ks else 0.0)

    keys = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "keys", "keys.csv"))):
        if r["key_id"] in ("jobs_total", "wages_total", "jobs_private_total", "jobs_61"):
            keys[r["key_id"]][r["piece_id"]] = float(r["share"])
    FBK = {"qjobs": "jobs_total", "qwages": "wages_total", "ce03": "wages_total", "young": "jobs_private_total", "enr": "jobs_61",
           "deg": "jobs_61", "online": "jobs_61"}
    SRC = {"p_emp": "qjobs", "emp": "qjobs", "p_wages": "qwages", "wages": "qwages", "p_ba25": "ba", "ba25": "ba",
           "p_skilled": "ce03", "skilled": "ce03", "alloc": "ce03", "dyn_h": "young", "dyn_g": "young", "fill": "young",
           "enr": "enr", "deg": "deg", "hejobs": "enr", "online": "online", "pop1664": "p1664"}
    DERIVED = {"pts", "p_dyn", "p_hied"}
    assert set(fields) == set(SRC) | DERIVED, set(fields) ^ (set(SRC) | DERIVED)
    W = lc["weights"]
    rows, srows, fb = {}, {}, collections.Counter()
    for u in units:
        c = u["county_fips"]
        if c in lc["rows"] and c not in split:
            rows[u["unit_id"]] = lc["rows"][c]

    def shares(areas, src, wts, use_keys):
        vs = [raw[x][src] for x in areas]; t = sum(vs)
        if t > 0:
            return [v / t for v in vs], None
        if use_keys and src in FBK:
            kv = [keys[FBK[src]].get(x) for x in areas]
            if None not in kv and sum(kv) > 0:
                return [v / sum(kv) for v in kv], "key"
        t = sum(wts)
        return ([w / t for w in wts] if t else [1.0 / len(areas)] * len(areas)), "pop"

    def build(row, areas, wts, tag):
        out = {x: [0.0] * len(fields) for x in areas}
        for f, src in SRC.items():
            v = row[FI[f]]
            if v:
                sh, how = shares(areas, src, wts, tag is not None)
                if how and tag:
                    fb[f"{f}<-{how}"] += 1
                for x, w in zip(areas, sh):
                    out[x][FI[f]] = v * w
        # the two composite components, rebuilt from their parts as the pillar does, then closed to the county exactly
        dyn = [500 * W["dyn"] * 2 * 0.5 * (out[x][FI["dyn_h"]] / T["dyn_h"] + out[x][FI["dyn_g"]] / T["dyn_g"]) for x in areas]
        hied = [1000 * W["hied"] / 3 * (out[x][FI["enr"]] / T["enr"] + out[x][FI["deg"]] / T["deg"] + out[x][FI["hejobs"]] / T["hejobs"])
                for x in areas]
        for comp, vals in (("p_dyn", dyn), ("p_hied", hied)):
            t = sum(vals); cv = row[FI[comp]] or 0.0
            for x, v in zip(areas, vals):
                out[x][FI[comp]] = cv * v / t if t else cv / len(areas)
        for x in areas:
            out[x][FI["pts"]] = sum(out[x][FI[k]] for k in ("p_emp", "p_wages", "p_ba25", "p_skilled", "p_dyn", "p_hied"))
        return out
    rnd = lambda o: [round(x, 6 if abs(x) >= 1 else 10) for x in o]
    for c, ps in split.items():
        if c in lc["rows"]:
            for p, o in build(lc["rows"][c], ps, [pop25[p] for p in ps], c).items():
                rows[p] = rnd(o)
    for p, ss in sub_of_piece.items():
        if p in rows and ss:
            for s, o in build(rows[p], ss, [raw[s]["pop"] for s in ss], None).items():
                srows[s] = rnd(o)
    worst = max(abs(sum(rows[p][i] for p in ps) - lc["rows"][c][i]) / abs(lc["rows"][c][i])
                for c, ps in split.items() if c in lc["rows"] for i in range(len(fields)) if lc["rows"][c][i])
    res = {"pillar": "labor", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; pieces of the "
           "split counties and their subareas from QCEW as for Base, ACS tracts, LODES earnings and firm age, and colleges placed",
           "fields": fields, "field_labels": lc.get("field_labels", {}), "weights": W,
           "method": {f: SRC.get(f, "derived from its parts, closed to the county") for f in fields}, "rows": rows, "subareas": srows}
    for k in ("totals", "notes"):
        if k in lc:
            res[k] = lc[k]
    p = os.path.join(HERE, "labor_units.json")
    json.dump(res, open(p, "w"), separators=(",", ":"))
    print(f"labor_units.json: {len(rows):,} units, {len(srows)} subareas ({os.path.getsize(p) / 1e3:.0f} KB); largest piece-sum "
          f"gap {worst:.1e}; colleges placed in county pieces {ncol}; fallbacks {dict(fb) or 'none'}")


if __name__ == "__main__":
    main()
