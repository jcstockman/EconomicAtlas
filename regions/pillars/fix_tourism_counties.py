"""Corrections to the published Tourism county file (data/pillars/tourism/counties.json, v1.0 -> v1.0.1, 2026-11-30).

The v1 county file placed some major-league venues in the wrong county. Found while placing venues in subareas
(docs/specs/layers.md, Pillars on atlas units, Tourism), each correction moves the venue's seats offered per season
(capacity x home games) to the county the venue is in, and moves the matching culture points with them: the seats half
of Culture and sports is seats x 1000 x weight(cult) x 0.5 / national seats, so p_cult and pts change by the same amount
in both counties, and the national total stays at 1,000 points.
  Marin -> San Francisco  Oracle Park (Giants, 41,915 x 81) and Chase Center (Warriors, 18,064 x 41): the county file
                          has all 4,088,435 seats in Marin and none in San Francisco
  Essex -> Hudson         Sports Illustrated Stadium, Harrison (Red Bulls, 25,000 x 17 = 425,000): counted in Essex with
                          the Prudential Center (16,514 x 41 = 677,074), which is in Newark
  Kings -> New York       Madison Square Garden (Knicks, 19,812 x 41 = 812,292): counted in Brooklyn with the Barclays
                          Center; the Rangers' games at the Garden were already in New York County

Method changes (v1.0.1 -> v1.1, 2026-12-01, pillar review):
  outdoor economy   each state's BEA outdoor recreation value added (the v1 state totals) is shared to its counties by
                    QCEW 2025 jobs in the outdoor industries only: nature parks and similar (712190) and historical
                    sites (712120), all owners (review 2026-12-01: v1.1 used all of 712, so museums and zoos, scored in
                    Culture, gave Manhattan 22% of New York State's outdoor value added), golf
                    courses (713910), skiing facilities (713920), marinas (713930), RV parks and campgrounds (721211),
                    recreational camps (721214) and scenic and sightseeing transportation (487), private. v1 used all of
                    712 + 713, so casinos, fitness centres and amusement parks drove the key. Suppressed cells: the
                    state's undisclosed remainder (the nation's, for suppressed states) is shared by establishments.
  visitor excess    NAICS 71 + 722 jobs above what the county's daytime population and income predict (v1: the median
                    jobs per resident of its population class). Daytime population = residents + jobs - k x employed
                    residents (k = national QCEW jobs / ACS employed residents, so commuting nets out nationally);
                    income = ACS 2020-2024 aggregate household income per resident. The
                    benchmark is the median jobs per daytime resident of counties in the same daytime-population class
                    (v1's classes), scaled by (income / the class's median income) ^ e, with e the within-class income
                    elasticity among counties with lodging jobs per resident below the median (local-serving places).
                    A city's restaurants feeding commuters, or a rich suburb's, no longer count as visitor-serving.
Reads the original as counties_v1.json next to the published file (copied there on the first run), writes the corrected
counties.json there and tourism_counties.json next to this script. Needs outcomes_counties.json next to this script.
usage: python3 fix_tourism_counties.py --pillars DIR --cache DIR
"""
import argparse, collections, csv, io, json, math, os, shutil, statistics, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pieces"))
import build_crosswalk as bx  # noqa: E402

QCEW_IND = "https://data.bls.gov/cew/data/api/2025/a/industry/{n}.csv"
OUTDOOR = {"712190": None, "712120": None, "713910": "5", "713920": "5", "713930": "5", "721211": "5", "721214": "5", "487": "5"}   # NAICS: owner (None = all)

HERE = os.path.dirname(os.path.abspath(__file__))
MOVES = [  # (from county, to county, seats, what)
    ("06041", "06075", None, "Oracle Park and Chase Center, San Francisco (all of Marin's seats)"),
    ("34013", "34017", 425_000, "Sports Illustrated Stadium (New York Red Bulls), Harrison"),
    ("36047", "36061", 812_292, "Madison Square Garden (Knicks, 19,812 x 41), Manhattan"),
]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache
    d = os.path.join(a.pillars, "tourism"); pub, orig = os.path.join(d, "counties.json"), os.path.join(d, "counties_v1.json")
    if not os.path.exists(orig):
        if "corrections" in json.load(open(pub)):
            raise SystemExit("counties.json is already corrected and counties_v1.json is missing")
        shutil.copyfile(pub, orig)
    t = json.load(open(orig)); F = {f: i for i, f in enumerate(t["fields"])}
    seat_pt = 1000 * t["weights"]["cult"] * 0.5 / t["totals"]["seats"]
    log = []
    for src, dst, seats, what in MOVES:
        s, r = t["rows"][src], t["rows"][dst]
        n = s[F["seats"]] if seats is None else seats
        assert 0 < n <= s[F["seats"]], (src, n)
        p = n * seat_pt
        for row, sign in ((s, -1), (r, 1)):
            row[F["seats"]] += sign * n
            row[F["p_cult"]] = round(row[F["p_cult"]] + sign * p, 5)
            row[F["pts"]] = round(row[F["pts"]] + sign * p, 5)
        log.append({"from": src, "to": dst, "seats": n, "points": round(p, 5), "what": what})
    t["corrections"] = log
    method(t, F)
    t["version"] = "1.1"
    total = sum(v[F["pts"]] for v in t["rows"].values())
    assert abs(total - 1000) < 1e-3, total
    for out in (pub, os.path.join(HERE, "tourism_counties.json")):
        json.dump(t, open(out, "w"), separators=(",", ":"))
    for m in log:
        print(f"{m['from']} -> {m['to']}: {m['seats']:,} seats, {m['points']:.3f} points ({m['what']})")
    print(f"national points {total:.5f}")


def outdoor_jobs(counties):
    """{county: QCEW 2025 jobs in the outdoor industries}, suppressed cells filled by establishments."""
    out = collections.Counter()
    for n, own in OUTDOOR.items():
        rows = list(csv.DictReader(io.TextIOWrapper(open(bx.fetch(QCEW_IND.format(n=n), f"qcew_2025_ind_{n}.csv"), "rb"), encoding="utf-8")))
        owns = [own] if own else sorted({r["own_code"] for r in rows if r["own_code"] != "0"})
        for o in owns:
            rr = [r for r in rows if r["own_code"] == o]
            nat = sum(float(r["annual_avg_emplvl"]) for r in rr if r["area_fips"] == "US000")
            st = {r["area_fips"][:2]: r for r in rr if r["area_fips"].endswith("000") and r["area_fips"][:2] not in ("US", "72", "78")}
            cty = [r for r in rr if r["area_fips"][:2] in st and not r["area_fips"].endswith("000") and r["area_fips"][2:] != "999"]
            disc = lambda r: r["disclosure_code"] != "N"
            stv = {s2: float(r["annual_avg_emplvl"]) for s2, r in st.items() if disc(r)}
            hid = [s2 for s2, r in st.items() if not disc(r)]; he = sum(float(st[s2]["annual_avg_estabs"]) for s2 in hid)
            rem = max(0.0, nat - sum(stv.values()))
            for s2 in hid:
                stv[s2] = rem * float(st[s2]["annual_avg_estabs"]) / he if he else 0.0
            by = collections.defaultdict(list)
            for r in cty:
                by[r["area_fips"][:2]].append(r)
            for s2, rs in by.items():
                known = sum(float(r["annual_avg_emplvl"]) for r in rs if disc(r))
                hide = [r for r in rs if not disc(r)]; e = sum(float(r["annual_avg_estabs"]) for r in hide)
                left = max(0.0, stv.get(s2, 0.0) - known)
                for r in rs:
                    c = r["area_fips"]
                    if c in counties:
                        out[c] += float(r["annual_avg_emplvl"]) if disc(r) else (left * float(r["annual_avg_estabs"]) / e if e else 0.0)
    return out


def method(t, F):
    """v1.1: outdoor economy keyed to the outdoor industries; visitor excess over a daytime-population and income benchmark."""
    rows, W, T = t["rows"], t["weights"], t["totals"]
    # outdoor economy
    key = outdoor_jobs(set(rows))
    st_va, st_key = collections.Counter(), collections.Counter()
    for c, r in rows.items():
        st_va[c[:2]] += r[F["outva"]]; st_key[c[:2]] += key.get(c, 0.0)
    for c, r in rows.items():
        if st_key[c[:2]] > 0:
            r[F["outva"]] = st_va[c[:2]] * key.get(c, 0.0) / st_key[c[:2]]
    To = sum(r[F["outva"]] for r in rows.values())
    # visitor excess
    oc = json.load(open(os.path.join(HERE, "outcomes_counties.json"))); OF = {f: i for i, f in enumerate(oc["fields"])}
    emp = {c: max(0.0, o[OF["clf"]] - o[OF["unemp"]]) for c, o in oc["rows"].items()}
    inc = {c: o[OF["inc_agg"]] / o[OF["acs_pop"]] for c, o in oc["rows"].items() if o[OF["acs_pop"]] > 0 and o[OF["inc_agg"]] > 0}
    k = sum(r[F["jobs"]] for r in rows.values()) / sum(emp.get(c, 0.0) for c in rows)
    day = {c: max(0.5 * r[F["pop"]], r[F["pop"]] + r[F["jobs"]] - k * emp.get(c, 0.0)) for c, r in rows.items()}
    lodge = statistics.median(r[F["lodge"]] / r[F["pop"]] for r in rows.values() if r[F["pop"]] > 0)
    CL = t["excess_benchmark"]["classes"]
    cls = lambda v: max(j for j, lo in enumerate(CL) if v >= lo)
    inc_med = statistics.median(inc.values())
    obs = {c: (cls(day[c]), (r[F["arts"]] + r[F["food"]]) / day[c], inc.get(c, inc_med)) for c, r in rows.items() if day[c] > 0}
    inc_cl = {j: statistics.median(x[2] for x in obs.values() if x[0] == j) for j in range(len(CL))}
    # income elasticity within classes, among local-serving counties (lodging jobs per resident below the median)
    pts = [(x[0], math.log(x[2] / inc_cl[x[0]]), math.log(x[1])) for c, x in obs.items()
           if x[1] > 0 and c in inc and rows[c][F["lodge"]] / rows[c][F["pop"]] < lodge]
    ym = {j: statistics.fmean([p[2] for p in pts if p[0] == j] or [0.0]) for j in range(len(CL))}
    xm = {j: statistics.fmean([p[1] for p in pts if p[0] == j] or [0.0]) for j in range(len(CL))}
    ce = sum((p[1] - xm[p[0]]) * (p[2] - ym[p[0]]) for p in pts) / sum((p[1] - xm[p[0]]) ** 2 for p in pts)
    n = len(pts)
    med_cl = {j: statistics.median([x[1] / (x[2] / inc_cl[j]) ** ce for x in obs.values() if x[0] == j]) for j in range(len(CL))}
    rate = {c: med_cl[x[0]] * (x[2] / inc_cl[x[0]]) ** ce for c, x in obs.items()}
    for c in rows:
        rate.setdefault(c, 0.0)
    for c, r in rows.items():
        r[F["exc"]] = max(0.0, r[F["arts"]] + r[F["food"]] - rate[c] * day[c])
    Te = sum(r[F["exc"]] for r in rows.values())
    for c, r in rows.items():
        r[F["p_out"]] = 1000 * W["out"] * r[F["outva"]] / To; r[F["alloc"]] = r[F["p_out"]]
        r[F["p_exc"]] = 1000 * W["exc"] * r[F["exc"]] / Te
        r[F["pts"]] = sum(r[F[f]] for f in ("p_lodge", "p_exc", "p_home", "p_dest", "p_out", "p_cult", "p_crea"))
        for f in ("pts", "p_out", "alloc", "p_exc", "outva", "exc"):
            r[F[f]] = round(r[F[f]], 5)
    T["outva"], T["exc"] = round(To, 3), round(Te, 1)
    t["excess_benchmark"] = {"model": "jobs per daytime resident = class median x (income per resident / class median income) ^ elasticity",
                             "classes": CL, "class_rate": [round(med_cl[j], 5) for j in range(len(CL))],
                             "class_income": [round(inc_cl[j], 1) for j in range(len(CL))], "elasticity": round(ce, 4), "k": round(k, 5),
                             "fit_counties": n, "rate": {c: round(v, 6) for c, v in rate.items()},
                             "note": "NAICS 71 + 722 jobs per daytime resident: the median of counties in the same daytime-population class, "
                                     "adjusted for income with the within-class elasticity among counties with lodging jobs per resident "
                                     "below the median"}
    t["field_labels"]["exc"] = "NAICS 71 + 722 jobs above the level daytime population and income predict"
    t["field_labels"]["outva"] = ("Outdoor recreation value added 2024, $ million (BEA ORSA by state, shared by QCEW jobs in nature parks, "
                                  "golf, skiing, marinas, campgrounds and scenic transport)")
    print(f"outdoor key {sum(key.values()):,.0f} jobs; income elasticity {ce:.3f} ({n} counties), class rates "
          f"{', '.join(f'{1000 * med_cl[j]:.1f}' for j in range(len(CL)))} per 1,000 daytime residents, k {k:.3f}; "
          f"excess jobs {Te:,.0f}")


if __name__ == "__main__":
    main()
