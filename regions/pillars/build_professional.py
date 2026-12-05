"""Professional Services (docs/specs/pillar-expansion.md, stage 2; 2026-12-05).

A new Function pillar (ID professional): services sold to firms elsewhere, such as law, accounting, architecture and
engineering, design, consulting, research and advertising. Its jobs are QCEW 2025 private NAICS 54 less computer
systems design (5415: Technology & Information's, from stage 3) and biotechnology R&D (541714: Health Care's life
sciences). Management of companies (55) stays out: headquarters are Corporate Power's.

  regional professional jobs (50)  p_reg, regjobs   professional jobs above the rate per resident expected for the
                                                    population of the county's metro area (CBSA; counties outside one
                                                    alone): log(rate) on log(population) across counties of 5,000+ with
                                                    professional jobs, shifted through the median county and held flat
                                                    above 500,000 residents; each metro's excess is shared to its counties
                                                    by their professional jobs (since review B, 2026-12-05; before, county
                                                    by county). Health Care's regional jobs method.
  regional professional pay (50)   p_pay, regpay    those jobs x the county's average professional pay (QCEW total wages)
  context                          profjobs, profpay, the eight industries (legal ... other), compsys and biotech (left
                                   out), labjobs (left out: estimated staff of privately run federal labs, which count in
                                   Government & Defense; review B), pop, jobs
Counties: NAICS 54 jobs are Economic Base's (Labor's sector file: suppressed county cells filled from the county's
undisclosed jobs). The 4-digit industries (5411-5419) are QCEW's county cells; a suppressed cell takes its state's
undisclosed remainder in proportion to the county's NAICS 54 jobs, and each county's industries are then scaled to its
NAICS 54 jobs (filled cells first). Biotechnology R&D is Health Care's figure, taken out of scientific R&D (5417).
Wages: published cells, else jobs x the state's undisclosed pay per job in that industry (the state's, then the
nation's, average when nothing is undisclosed). "fill" = points x the share of the county's professional jobs from
filled cells.
Atlas units: whole counties keep their county row. Pieces take each county value x their share of the county's NAICS 54
jobs (the QCEW piece file); regional jobs and pay by each piece's own professional jobs and residents against the rate
expected for its county's population (split counties are all above the 500,000 at which the rate is flat, so this is
also the metro's rate), so pieces add up exactly to their county; subareas the same
within their piece, by the subarea NAICS 54 job key.
Writes professional_counties.json, professional_units.json and professional_detail.json next to this script
(published as data/pillars/professional/counties.json, units.json and detail.json).
usage: python3 build_professional.py --cache DIR --pillars DIR [--geo DIR]   (pillars: the published data/pillars, for
       Labor's sector file and Health Care; geo: the atlas's data/geo with subareas.json)
"""
import argparse, collections, csv, io, json, math, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402

QCEW_IND = "https://data.bls.gov/cew/data/api/2025/a/industry/{n}.csv"
VERSION = "1.1"
# (review 2026-12-05) staff of privately run FFRDCs come out of scientific R&D jobs: the labs count in Government &
# Defense by their R&D. Staff are estimated as the operator's FY2025 obligations in the county ÷ LAB_COST (fully loaded
# cost per employee: LANL, Sandia and LLNL budgets ÷ headcounts are $300k-360k), at most the county's R&D jobs. Labs run
# by universities employ university staff (colleges, NAICS 6113), not private NAICS 54, and are left alone here.
LAB_COST = 330000.0
UNIV_OPS = {"CALIFORNIA INSTITUTE OF TECHNOLOGY", "MASSACHUSETTS INSTITUTE OF TECHNOLOGY", "REGENTS OF THE UNIVERSITY OF CALIFORNIA",
            "LELAND STANFORD JUNIOR UNIVERSITY", "CARNEGIE MELLON UNIVERSITY", "JOHNS HOPKINS UNIVERSITY APPLIED PHYSICS LABORATORY"}
W = {"reg": 0.5, "pay": 0.5}
IND = [("5411", "legal", "Legal services"), ("5412", "acct", "Accounting and tax"), ("5413", "arch", "Architecture and engineering"),
       ("5414", "design", "Specialized design"), ("5415", "compsys", "Computer systems design"), ("5416", "consult", "Management and technical consulting"),
       ("5417", "rnd", "Scientific research and development"), ("5418", "advert", "Advertising and public relations"), ("5419", "other", "Other professional services")]
NET = [k for _, k, _ in IND if k != "compsys"]
LAB = {k: t for _, k, t in IND} | {"rnd": "Scientific research and development (less biotechnology)"}
RATE_FLAT = 5e5
F = ["pts", "p_reg", "p_pay", "profjobs", "regjobs", "profpay", "regpay"] + NET + ["labjobs", "compsys", "biotech", "pop", "jobs", "alloc", "fill"]


def rnd(x):
    return round(x, 6 if abs(x) >= 1 else 10)


def qcew(n):
    """{county: (jobs, wages) or None if suppressed}, {state: (jobs, wages)} for private NAICS n."""
    p = bx.fetch(QCEW_IND.format(n=n), f"qcew_2025_ind_{n}.csv")
    cty, st = {}, {}
    for r in csv.DictReader(io.TextIOWrapper(open(p, "rb"), encoding="utf-8")):
        a = r["area_fips"]
        if r["own_code"] != "5" or not a[:2].isdigit():
            continue
        v = (float(r["annual_avg_emplvl"]), float(r["total_annual_wages"]))
        if a.endswith("000"):
            st[a[:2]] = v if r["disclosure_code"] != "N" else None
        elif not a.endswith("999"):
            cty[a] = None if r["disclosure_code"] == "N" else v
    return cty, st


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True); ap.add_argument("--geo")
    a = ap.parse_args(); bx.CACHE = a.cache
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    sec = json.load(open(os.path.join(a.pillars, "labor", "sectors.json"))); i54 = sec["sectors"].index("54")
    j54 = {c: float(v[i54]) for c, v in sec["rows"].items()}
    hc = json.load(open(os.path.join(a.pillars, "health", "counties.json"))); HF = {f: i for i, f in enumerate(hc["fields"])}
    bio = {c: r[HF["biotech"]] for c, r in hc["rows"].items()}
    pop = {c: r[HF["pop"]] for c, r in hc["rows"].items()}; jobs = {c: r[HF["jobs"]] for c, r in hc["rows"].items()}
    counties = sorted(j54)

    # 4-digit industries: published cells; suppressed cells share the state's undisclosed remainder by NAICS 54 jobs
    cj, cw, filled = collections.defaultdict(dict), collections.defaultdict(dict), collections.defaultdict(dict)
    us_wpj = {}
    for n, k, _ in IND:
        cty, st = qcew(n)
        disc = {c: v for c, v in cty.items() if v}
        us_j = sum(v[0] for v in disc.values()); us_w = sum(v[1] for v in disc.values()); us_wpj[k] = us_w / us_j if us_j else 0.0
        by_st = collections.defaultdict(list)
        for c in counties:
            by_st[c[:2]].append(c)
        for s, cs in by_st.items():
            tot = st.get(s)
            dj = sum(disc[c][0] for c in cs if c in disc); dw = sum(disc[c][1] for c in cs if c in disc)
            und = [c for c in cs if c not in disc and j54.get(c, 0) > 0]
            rem_j = max(0.0, tot[0] - dj) if tot else 0.0; rem_w = max(0.0, tot[1] - dw) if tot else 0.0
            wpj = rem_w / rem_j if rem_j > 0 else (tot[1] / tot[0] if tot and tot[0] else us_wpj[k])
            base = sum(j54[c] for c in und)
            for c in cs:
                if c in disc:
                    cj[c][k], cw[c][k] = disc[c]; filled[c][k] = False
                else:
                    x = rem_j * j54.get(c, 0) / base if base > 0 else 0.0
                    cj[c][k], cw[c][k] = x, x * wpj; filled[c][k] = True
    # each county's industries scaled to its NAICS 54 jobs (filled cells absorb the difference first)
    for c in counties:
        T = j54[c]; s_d = sum(cj[c][k] for k in cj[c] if not filled[c][k]); s_f = sum(cj[c][k] for k in cj[c] if filled[c][k])
        if T <= 0:
            for k in cj[c]:
                cj[c][k] = cw[c][k] = 0.0
            continue
        if s_f > 0 and T >= s_d:
            f = (T - s_d) / s_f
            for k in cj[c]:
                if filled[c][k]:
                    cw[c][k] *= f; cj[c][k] *= f
        else:
            t = s_d + s_f; f = T / t if t > 0 else 0.0
            for k in cj[c]:
                cw[c][k] *= f; cj[c][k] *= f
        if s_d + s_f <= 0:   # no industry detail at all: the national mix
            for n, k, _ in IND:
                cj[c][k] = T / len(IND); cw[c][k] = cj[c][k] * us_wpj[k]

    NC = {}
    for c in counties:
        n = {k: cj[c][k] for k in NET}; b = min(bio.get(c, 0.0), cj[c]["rnd"])
        wr = cw[c]["rnd"] / cj[c]["rnd"] if cj[c]["rnd"] > 0 else 0.0
        n["rnd"] = cj[c]["rnd"] - b
        n["compsys"] = cj[c]["compsys"]; n["biotech"] = bio.get(c, 0.0)
        n["profjobs"] = sum(n[k] for k in NET)
        n["profpay"] = sum(cw[c][k] for k in NET if k != "rnd") + wr * n["rnd"]
        fj = sum(n[k] for k in NET if filled[c].get(k))
        n["_fsh"] = fj / n["profjobs"] if n["profjobs"] > 0 else 0.0
        n["pop"] = pop.get(c, 0.0); n["jobs"] = jobs.get(c, 0.0); n["_wr"] = wr; n["labjobs"] = 0.0; NC[c] = n
    import build_regroup as brg   # FFRDC operators and their obligations by county (cached USAspending queries)
    staff = collections.Counter()
    for name, (ueis, _) in brg.OPERATORS.items():
        if name not in UNIV_OPS:
            for c, v in brg.operator_contracts(name, ueis).items():
                staff[c] += v / LAB_COST
    for c, st in staff.items():
        if c in NC and st > 0:
            n = NC[c]; cut = min(st, n["rnd"])
            n["rnd"] -= cut; n["profjobs"] -= cut; n["profpay"] = max(0.0, n["profpay"] - n["_wr"] * cut); n["labjobs"] = cut
    xy = [(math.log(x["pop"]), math.log(x["profjobs"] / x["pop"])) for x in NC.values() if x["pop"] >= 5000 and x["profjobs"] > 0]
    mx, my = statistics.mean(p for p, _ in xy), statistics.mean(q for _, q in xy)
    hb = sum((p - mx) * (q - my) for p, q in xy) / sum((p - mx) ** 2 for p, _ in xy); ha = my - hb * mx
    ha += statistics.median(q - (ha + hb * p) for p, q in xy)
    rate_of = lambda p: math.exp(ha + hb * math.log(min(max(p, 1.0), RATE_FLAT)))
    # (review 2026-12-05) the excess is measured for each metro area as one labour market and shared to its counties by
    # their professional jobs: a county-by-county excess dropped each county's shortfall, so metros of many counties
    # gained. Counties outside CBSAs stand alone.
    cbsa_of = {c: v[2] for c, v in json.load(open(os.path.join(geo, "crosswalk.json")))["counties"].items() if v[2]}
    grp = collections.defaultdict(list)
    for c in NC:
        grp[cbsa_of.get(c) or c].append(c)
    for g, cs in grp.items():
        J, P = sum(NC[c]["profjobs"] for c in cs), sum(NC[c]["pop"] for c in cs)
        E = max(0.0, J - rate_of(P) * P) if P > 0 else 0.0
        for c in cs:
            NC[c]["regjobs"] = E * NC[c]["profjobs"] / J if J > 0 else 0.0
    for n in NC.values():
        n["regpay"] = n["regjobs"] * (n["profpay"] / n["profjobs"]) if n["profjobs"] > 0 else 0.0
    Tr, Tp = sum(n["regjobs"] for n in NC.values()), sum(n["regpay"] for n in NC.values())
    for n in NC.values():
        n["p_reg"] = 1000 * W["reg"] * n["regjobs"] / Tr; n["p_pay"] = 1000 * W["pay"] * n["regpay"] / Tp
        n["pts"] = n["p_reg"] + n["p_pay"]; n["alloc"] = 0.0; n["fill"] = n["pts"] * n["_fsh"]
    tot = lambda f: sum(n[f] for n in NC.values())
    T = {f: tot(f) for f in ("profjobs", "regjobs", "profpay", "regpay", "labjobs", "compsys", "biotech", "pop", "jobs")}
    labels = {"pts": "Professional Services points", "p_reg": "Regional professional jobs points", "p_pay": "Regional professional pay points",
              "profjobs": "Professional services jobs 2025: private NAICS 54 less computer systems design (5415) and biotechnology R&D (541714) (QCEW)",
              "regjobs": "Professional jobs above the rate expected for the metro area's population (a curve through the median county, flat above 500,000), shared to its counties by their professional jobs; counties outside CBSAs alone",
              "labjobs": "Staff of privately run FFRDCs taken out of scientific R&D (operator obligations ÷ $330k; left out: Government & Defense counts the labs)",
              "profpay": "Professional services pay 2025, $ (QCEW total wages)", "regpay": "Regional professional jobs x the area's average professional pay, $",
              "compsys": "Computer systems design jobs (5415; left out: Technology & Information)", "biotech": "Biotechnology R&D jobs (541714; left out: Health Care)",
              "pop": "Population 2025", "jobs": "Covered jobs 2025 (QCEW)", "alloc": "Points allocated by key (none)",
              "fill": "Points from professional jobs in suppressed QCEW cells (filled from the state remainder)"} | {k: LAB[k] + " jobs 2025 (QCEW)" for k in NET}
    med = {p: round(1000 * rate_of(p), 2) for p in (2.5e4, 1.5e5, 5e5, 2e6)}
    cf = {"pillar": "professional", "version": VERSION, "unit": "county (2023 boundaries)", "fields": F, "weights": W, "totals": T, "field_labels": labels,
          "benchmark_per_1000": {str(int(k)): v for k, v in med.items()},
          "rows": {c: [rnd(n[f]) for f in F] for c, n in NC.items()}}
    det = {"classes": {c: {LAB[k]: round(n[k], 1) for k in NET if n[k] > 0.05} for c, n in NC.items()}, "class_labels": {LAB[k]: LAB[k] for k in NET}}

    # ---- atlas units ----
    units = [u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"]
    pieces = collections.defaultdict(list)
    for u in units:
        if u["unit_type"] == "piece":
            pieces[u["county_fips"]].append(u["unit_id"])
    for c in sp.parents():
        pieces.setdefault(c, [c])
    split = {c: sorted(ps) for c, ps in pieces.items() if len(ps) > 1}
    pop25 = {u["unit_id"]: float(u["pop2025_est"]) for u in units}
    SJ = json.load(open(os.path.join(geo, "subareas.json"))); sub_of = SJ["subareas"]; sk = SJ["skeys"]
    q = collections.defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_pieces_detail.csv"))):
        if r["emplvl"] not in ("", None):
            q[r["piece_id"]][r["naics_sector"]] = float(r["emplvl"])
    sp.fill_qcew(q, a.pillars)
    qall = {r["unit_id"]: float(r["emplvl"]) for r in csv.DictReader(open(os.path.join(R, "data", "qcew_2025_units.csv")))
            if r["level"] == "total" and r["own_code"] == "0"}
    FI = {f: i for i, f in enumerate(F)}
    SHARE = [f for f in F if f not in ("pts", "p_reg", "p_pay", "regjobs", "regpay", "pop", "jobs", "alloc", "fill")]

    def build(row, areas, k54, apop, ajobs, cpop):
        """rows for areas of one parent (county or piece): shares of NAICS 54 jobs; regional jobs against the county rate."""
        out = {x: [0.0] * len(F) for x in areas}
        t54 = sum(k54); sh = [x / t54 for x in k54] if t54 > 0 else [p / sum(apop) for p in apop] if sum(apop) > 0 else [1 / len(areas)] * len(areas)
        for f in SHARE:
            for x, s in zip(areas, sh):
                out[x][FI[f]] = row[FI[f]] * s
        rg = [max(0.0, out[x][FI["profjobs"]] - rate_of(cpop) * p) for x, p in zip(areas, apop)]; tr = sum(rg)
        rs = [r / tr for r in rg] if tr > 0 else sh
        for x, s, p, j in zip(areas, rs, apop, ajobs):
            o = out[x]
            for f in ("regjobs", "regpay", "p_reg", "p_pay", "fill"):
                o[FI[f]] = row[FI[f]] * s
            o[FI["pop"]] = p; o[FI["jobs"]] = j
            o[FI["pts"]] = o[FI["p_reg"]] + o[FI["p_pay"]]
        # population and jobs exactly to the parent
        for f, vals in (("pop", apop), ("jobs", ajobs)):
            t = sum(vals)
            for x, v in zip(areas, vals):
                out[x][FI[f]] = row[FI[f]] * v / t if t > 0 else row[FI[f]] / len(areas)
        return {x: [rnd(v) for v in o] for x, o in out.items()}
    urows, srows = {}, {}
    for u in units:
        c = u["county_fips"]
        if c in cf["rows"] and c not in split:
            urows[u["unit_id"]] = cf["rows"][c]
    for c, ps in split.items():
        if c in cf["rows"]:
            urows.update(build(cf["rows"][c], ps, [q[p].get("54", 0.0) for p in ps], [pop25[p] for p in ps], [qall.get(p, 0.0) for p in ps], pop[c]))
    k54s = sk.get("jobs_private_54") or sk["u_jobs"]
    for p, ss in sub_of.items():
        if p in urows and ss:
            c = p[:5]
            kk = k54s.get(p) or [1 / len(ss)] * len(ss); kp = sk["u_pop"].get(p) or [1 / len(ss)] * len(ss); kj = sk["jobs_total"].get(p) if "jobs_total" in sk else None
            kj = kj or sk["u_jobs"].get(p) or kk
            srows.update(build(urows[p], ss, list(kk), [pop25.get(p, 0) * x for x in kp], list(kj), pop.get(c, 0.0)))
    worst = max((abs(sum(urows[p][i] for p in ps) - cf["rows"][c][i]) / abs(cf["rows"][c][i]) for c, ps in split.items()
                 if c in cf["rows"] for i in range(len(F)) if cf["rows"][c][i]), default=0.0)
    sworst = max((abs(sum(srows[s][i] for s in ss) - urows[p][i]) / abs(urows[p][i]) for p, ss in sub_of.items()
                  if p in urows and ss for i in range(len(F)) if urows[p][i]), default=0.0)
    uf = {"pillar": "professional", "version": VERSION + " (atlas units)", "unit": "atlas unit: whole counties as published; pieces of split "
          "counties and their subareas by their NAICS 54 jobs, regional jobs and pay against the county's expected rate", "fields": F,
          "field_labels": labels, "weights": W, "totals": T, "notes": "Professional Services (pillar expansion stage 2, 2026-12-05)",
          "rows": urows, "subareas": srows}
    for nm, d in (("counties", cf), ("units", uf), ("detail", det)):
        json.dump(d, open(os.path.join(HERE, f"professional_{nm}.json"), "w"), separators=(",", ":"))
    print(f"Professional Services: {T['profjobs'] / 1e6:.2f}M jobs (NAICS 54 {sum(j54.values()) / 1e6:.2f}M less computer systems design "
          f"{T['compsys'] / 1e6:.2f}M and biotech {T['biotech'] / 1e3:.0f}k), {T['regjobs'] / 1e6:.2f}M regional; pay ${T['profpay'] / 1e9:.0f}B, "
          f"regional ${T['regpay'] / 1e9:.0f}B; benchmark per 1,000 at 25k/150k/500k/2M: {list(med.values())}")
    print(f"  counties {sum(r[0] for r in cf['rows'].values()):.3f} pts; units {len(urows):,} ({sum(r[0] for r in urows.values()):.3f}); "
          f"subareas {len(srows):,}; largest piece gap {worst:.1e}, subarea gap {sworst:.1e}; fill {sum(r[FI['fill']] for r in cf['rows'].values()):.1f} pts")


if __name__ == "__main__":
    main()
