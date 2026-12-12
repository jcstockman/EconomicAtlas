"""Stage G of the outcomes and pillar additions (docs/specs/outcomes-pillars-additions.md; owner decision 2026-12-12:
pillar job momentum, not 2019 points): for each scored pillar, the jobs and pay of its own industries in 2019 and 2025.
Context, shown in each pillar view; points are not changed.

Industries (QCEW annual averages, county by industry, data.bls.gov CEW open data API; private ownership unless noted):
  industrial     manufacturing 31-33 less pharmaceuticals 3254 and medical devices 3391 (Health Care's)
  energy         agriculture 11, mining, oil and gas 21, power generation 2211, petroleum and coal products 324
  professional   54 less computer systems design 5415 (Technology's) and biotechnology R&D 541714 (Health Care's)
  tech           information 51 and computer systems design 5415
  finance        finance and insurance 52
  health         health care 62, pharmaceuticals 3254, medical devices 3391, biotechnology R&D 541714
  research       colleges and universities 6113 (all ownerships) and scientific R&D 5417 less 541714
  tourism        arts, entertainment and recreation 71 and accommodation 721
  infrastructure transportation and warehousing 48-49 and wholesale trade 42
  public         federal and state government (ownerships 1 and 2), all industries
  cpi            management of companies 55 (headquarters)
Fields per pillar p: p_j19, p_j25 (jobs), p_w19, p_w25 (total wages, $): additive. A county cell BLS withholds takes its
state's remainder (state row less published counties) by establishments, in each year, as the pillars fill 2025 cells,
so counties sum to the state rows; a withheld state row takes the national remainder by establishments. p_f19, p_f25 count
the filled jobs, so the viewer can leave out growth that rests mostly on filled cells. Connecticut's 2019 figures are for its old counties,
2025's for planning regions: each planning region takes its 2025 value with the state's 2019-25 change (2019 = 2025 ÷
state ratio), as Economic Base does; any other county without a 2019 cell does the same.
Atlas units: whole counties take their county's values; the pieces of a split county share them by their 2025 jobs
(QCEW piece file, all sectors), so a piece shows its county's growth; subareas share their piece's by LODES jobs.
Writes momentum_counties.json and momentum_units.json next to this script (published as data/pillars/momentum/).
usage: python3 build_momentum.py --cache DIR
"""
import argparse, collections, csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

API = "https://data.bls.gov/cew/data/api/{y}/a/industry/{n}.csv"
P = {  # pillar: ([(industry, ownerships)] added, [(industry, ownerships)] subtracted)
    "industrial": ([("31-33", "5")], [("3254", "5"), ("3391", "5")]),
    "energy": ([("11", "5"), ("21", "5"), ("2211", "5"), ("324", "5")], []),
    "professional": ([("54", "5")], [("5415", "5"), ("541714", "5")]),
    "tech": ([("51", "5"), ("5415", "5")], []),
    "finance": ([("52", "5")], []),
    "health": ([("62", "5"), ("3254", "5"), ("3391", "5"), ("541714", "5")], []),
    "research": ([("6113", "1235"), ("5417", "5")], [("541714", "5")]),
    "tourism": ([("71", "5"), ("721", "5")], []),
    "infrastructure": ([("48-49", "5"), ("42", "5")], []),
    "public": ([("10", "12")], []),
    "cpi": ([("55", "5")], []),
}
F = [f"{p}_{x}" for p in P for x in ("j19", "j25", "w19", "w25", "f19", "f25")]   # f: jobs filled (withheld cells, state change)


def cells(y, n):
    """({(county, own): [jobs, wages]}, {(state, own): [jobs, wages]}) for one industry and year. A withheld county cell
    takes the state's remainder (the state row less the published counties) by its share of the withheld cells'
    establishments, as the pillars fill their 2025 cells."""
    pub, sup, st, us = {}, collections.defaultdict(list), {}, {}
    est = collections.Counter()   # (state, own) -> establishments in its county rows
    with open(bx.fetch(API.format(y=y, n=n.replace("-", "_")), f"qcew-{y}-a-{n}.csv"), encoding="utf-8-sig") as fh:   # the API names ranges 31_33, 48_49
        for r in csv.DictReader(fh):
            a, o = r["area_fips"], r["own_code"]
            if a == "US000" and r["disclosure_code"] != "N":
                us[o] = [float(r["annual_avg_emplvl"] or 0), float(r["total_annual_wages"] or 0)]
            if len(a) != 5 or not a.isdigit() or a[:2] in ("72", "78") or a[:2] > "56":
                continue
            j, w, e = float(r["annual_avg_emplvl"] or 0), float(r["total_annual_wages"] or 0), float(r["annual_avg_estabs"] or 0)
            if not a.endswith("000") and not a.endswith("999"):
                est[(a[:2], o)] += e
            if a.endswith("000"):
                st[(a[:2], o)] = [j, w] if r["disclosure_code"] != "N" else None
            elif a.endswith("999"):
                continue
            elif r["disclosure_code"] == "N":
                sup[(a[:2], o)].append((a, e))
            else:
                pub[(a, o)] = [j, w]
    # a withheld state row: its published counties plus a share of the national remainder (the national row less the
    # published states and the published counties of withheld states), by the establishments of its withheld counties
    for o, U in us.items():
        miss = sorted({ss for (ss, oo) in est if oo == o and not st.get((ss, o))})
        if not miss:
            continue
        pc = {ss: [sum(v[k] for (c, oo), v in pub.items() if c[:2] == ss and oo == o) for k in (0, 1)] for ss in miss}
        se = {ss: sum(e for _, e in sup.get((ss, o), [])) for ss in miss}
        pj = sum(v[0] for (ss, oo), v in st.items() if v and oo == o) + sum(x[0] for x in pc.values())
        pw = sum(v[1] for (ss, oo), v in st.items() if v and oo == o) + sum(x[1] for x in pc.values())
        rj, rw = max(0.0, U[0] - pj), max(0.0, U[1] - pw); te = sum(se.values())
        for ss in miss:
            sh = se[ss] / te if te > 0 else 0.0
            st[(ss, o)] = [pc[ss][0] + rj * sh, pc[ss][1] + rw * sh]
    out = dict(pub)
    for (ss, o), cs in sup.items():
        S = st.get((ss, o))
        if not S:
            continue
        pj = sum(v[0] for (c, oo), v in pub.items() if c[:2] == ss and oo == o); pw = sum(v[1] for (c, oo), v in pub.items() if c[:2] == ss and oo == o)
        rj, rw = max(0.0, S[0] - pj), max(0.0, S[1] - pw); te = sum(e for _, e in cs)
        for c, e in cs:
            sh = e / te if te > 0 else 1.0 / len(cs)
            out[(c, o)] = [rj * sh, rw * sh]
    return out, {k: v for k, v in st.items() if v}, set(pub)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args(); bx.CACHE = a.cache
    units = {u["unit_id"]: u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"}
    counties = sorted({u["county_fips"] for u in units.values()})
    C = {}   # (industry, year) -> (county cells, state rows)
    for inc, exc in P.values():
        for n, _ in inc + exc:
            for y in (2019, 2025):
                if (n, y) not in C:
                    C[(n, y)] = cells(y, n)
    had19 = {c for (n, y), (cs, _, _) in C.items() if y == 2019 for c, _ in cs}   # counties BLS reported in 2019
    rows = {c: [0.0] * len(F) for c in counties}; I = {f: i for i, f in enumerate(F)}
    notes = collections.Counter()
    for p, (inc, exc) in P.items():
        val = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])   # county -> j19, j25, w19, w25
        stv = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])   # state rows, the same
        fil = collections.defaultdict(lambda: [0.0, 0.0])               # county -> filled jobs 2019, 2025
        sub = collections.defaultdict(lambda: [0.0] * 8)   # county -> published j19, j25, w19, w25; filled j19, j25, w19, w25
        usr = [0.0, 0.0, 0.0, 0.0]                         # national: added jobs 2019, 2025; subtracted jobs 2019, 2025
        for sign, lst in ((1, inc), (-1, exc)):
            for n, owns in lst:
                (c19, s19, p19), (c25, s25, p25) = C[(n, 2019)], C[(n, 2025)]
                for yi, sts in ((0, s19), (1, s25)):
                    for (ss, o), (j, w) in sts.items():
                        if o in owns:
                            stv[ss][yi] += sign * j; stv[ss][2 + yi] += sign * w; usr[yi + (0 if sign > 0 else 2)] += j
                for key in set(c19) | set(c25):
                    c, o = key
                    if o not in owns:
                        continue
                    for yi, cs, pb in ((0, c19, p19), (1, c25, p25)):
                        x = cs.get(key)
                        if not x:
                            continue
                        if sign > 0:
                            val[c][yi] += x[0]; val[c][2 + yi] += x[1]
                            if key not in pb:
                                fil[c][yi] += x[0]   # jobs filled from the state remainder
                        else:
                            b = 0 if key in pb else 4
                            sub[c][b + yi] += x[0]; sub[c][b + 2 + yi] += x[1]
        # subtract: published cells in full; filled cells at most the national ratio of the subtracted industries to the
        # added ones times what is left (a withheld 5415 cell filled by establishments could otherwise empty a county)
        for c, x in sub.items():
            v = val[c]
            for yi in (0, 1):
                ratio = usr[2 + yi] / usr[yi] if usr[yi] > 0 else 0.0
                left_j = max(0.0, v[yi] - x[yi]); left_w = max(0.0, v[2 + yi] - x[2 + yi])
                fj = min(x[4 + yi], ratio * left_j); fw = x[6 + yi] * (fj / x[4 + yi]) if x[4 + yi] > 0 else 0.0
                v[yi] = left_j - fj; v[2 + yi] = max(0.0, left_w - fw)
        for c in counties:
            v = val.get(c, [0.0, 0.0, 0.0, 0.0])
            if c not in had19:   # Connecticut's planning regions, counties created since 2019: the state's 2019-25 change
                s = stv[c[:2]]
                v = [v[1] * s[0] / s[1] if s[1] > 0 else 0.0, v[1], v[3] * s[2] / s[3] if s[3] > 0 else 0.0, v[3]]
                notes[f"{p}: counties from the state's change"] += 1
            for i, x in enumerate(("j19", "j25", "w19", "w25")):
                rows[c][I[f"{p}_{x}"]] = max(0.0, v[i])
            f = fil.get(c, [0.0, 0.0])
            if c not in had19:   # 2019 from the state's change: as reliable as its 2025 cells
                f = [v[0] * (f[1] / v[1] if v[1] > 0 else 0.0), f[1]]
            rows[c][I[f"{p}_f19"]], rows[c][I[f"{p}_f25"]] = min(f[0], max(0.0, v[0])), min(f[1], max(0.0, v[1]))
    # atlas units: pieces by their 2025 QCEW jobs (all sectors), subareas by LODES jobs within their piece
    pj = collections.Counter()
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_pieces_detail.csv"))):
        pj[r["piece_id"]] += float(r["emplvl"] or 0)
    by_c = collections.defaultdict(list)
    for u in units.values():
        by_c[u["county_fips"]].append(u["unit_id"])
    urows = {}
    for c, us in by_c.items():
        base = rows.get(c, [0.0] * len(F))
        if len(us) == 1:
            urows[us[0]] = list(base); continue
        tot = sum(pj[u] for u in us)
        for u in us:
            sh = pj[u] / tot if tot > 0 else 1.0 / len(us)
            urows[u] = [x * sh for x in base]
    subs = {}
    sj = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "pieces", "subareas_summary.csv"))):
        sj[r["piece_id"]][r["subarea_id"]] = float(r["jobs_lodes"] or 0)
    for u, ss in sj.items():
        if u not in urows:
            continue
        tot = sum(ss.values())
        for s, j in ss.items():
            sh = j / tot if tot > 0 else 1.0 / len(ss)
            subs[s] = [x * sh for x in urows[u]]
    rnd = lambda v: [round(x) for x in v]
    T = {f: sum(r[I[f]] for r in rows.values()) for f in F}
    meta = {"pillar": "momentum", "kind": "context", "fields": F, "additive": F, "totals": {k: round(v) for k, v in T.items()},
            "industries": {p: {"add": inc, "subtract": exc} for p, (inc, exc) in P.items()},
            "source": "BLS QCEW annual averages 2019 and 2025, county by industry (data.bls.gov CEW open data API)",
            "notes": dict(notes)}
    json.dump(dict(meta, version="1.0", unit="county (2023 FIPS), 50 states and DC", rows={c: rnd(v) for c, v in rows.items()}),
              open(os.path.join(HERE, "momentum_counties.json"), "w"), separators=(",", ":"))
    json.dump(dict(meta, version="1.0 (atlas units)", unit="atlas unit; pieces by 2025 jobs, subareas by LODES jobs",
                   rows={u: rnd(v) for u, v in sorted(urows.items())}, subareas={s: rnd(v) for s, v in sorted(subs.items())}),
              open(os.path.join(HERE, "momentum_units.json"), "w"), separators=(",", ":"))
    for p in P:
        j19, j25, w19, w25 = (T[f"{p}_{x}"] for x in ("j19", "j25", "w19", "w25"))
        f19, f25 = T[f"{p}_f19"], T[f"{p}_f25"]
        print(f"  {p:15s} filled {f19 / j19:.0%}/{f25 / j25:.0%} jobs {j19 / 1e3:9,.0f}k -> {j25 / 1e3:9,.0f}k ({j25 / j19 - 1:+.1%}); pay per job {(w25 / j25) / (w19 / j19) - 1:+.1%}")
    print(f"momentum: {len(rows):,} counties, {len(urows):,} units, {len(subs):,} subareas; {dict(notes)}")


if __name__ == "__main__":
    main()
