"""Technology & Information (docs/specs/pillar-expansion.md, stage 3; 2026-12-05).

A new Function pillar (ID tech) that takes over from Innovation & Venture (whose invention is split by technology,
formation goes to Talent and risk capital to Finance & Capital: dissolve_innovation.py). A third each:
  tech jobs (1/3)     p_jobs, techjobs   QCEW 2025 private jobs in software publishing (5132), telecommunications (517),
                                         data processing and hosting (518), web search and other information services (519)
                                         and computer systems design (5415)
  tech pay (1/3)      p_pay, techpay     their total wages
  invention (1/3)     p_inv, patents     utility patents granted 2021-2025, fractional by inventor county (Innovation &
                                         Venture's invention), in the CPC classes cpc_pillars.TECH: computing, communication,
                                         electronics, semiconductors, storage, optics, displays, signalling, health ICT
  context             the five industries, patents_all (every class), pop, jobs
Counties: a suppressed QCEW cell of 5132, 517, 518 or 519 takes its state's undisclosed remainder in proportion to the
county's NAICS 51 jobs (Economic Base's sector file, suppressed cells filled), and the four never exceed the county's
NAICS 51 jobs (filled cells are scaled down first). Computer systems design is Professional Services' figure ("compsys",
the same fill). Wages: published cells, else jobs x the state's undisclosed pay per job (then the state's, then the
nation's average). Film, broadcasting and publishing other than software (512, 516, 5131) stay Tourism's; broadband
stays Infrastructure's. "fill" = points from filled jobs and pay.
Atlas units: whole counties keep their county row. Pieces take the information industries by their NAICS 51 jobs and
computer systems design by their NAICS 54 jobs (QCEW piece file), and patents as placed for Innovation & Venture
(inventors by city, shared by degree-holding residents) times their county's technology share; subareas the same within
their piece (subarea keys for private NAICS 51 and 54 jobs; Innovation & Venture's subarea patents). Pieces add up to
their county exactly. The patent flows (assignee headquarters to inventors, co-invention) are Innovation & Venture's,
for all technologies.
Writes tech_counties.json, tech_units.json and tech_detail.json next to this script (published as
data/pillars/tech/counties.json, units.json, detail.json; flows.json is Innovation & Venture's flows file).
usage: python3 build_tech.py --cache DIR --pillars DIR [--geo DIR]   (pillars: the published data/pillars, for Labor's
       sector file and Innovation & Venture's detail; geo: the atlas's data/geo with subareas.json)
"""
import argparse, collections, csv, io, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, HERE)
import build_crosswalk as bx  # noqa: E402
import subarea_parents as sp  # noqa: E402
import cpc_pillars as cp  # noqa: E402
from build_professional import qcew  # noqa: E402

VERSION = "1.0"
W = {"jobs": 1 / 3, "pay": 1 / 3, "inv": 1 / 3}
INFO = [("5132", "soft", "Software publishing"), ("517", "tele", "Telecommunications"), ("518", "data", "Data processing and hosting"),
        ("519", "web", "Web search and other information services")]
IND = INFO + [("5415", "csd", "Computer systems design")]
LAB = {k: t for _, k, t in IND}
F = ["pts", "p_jobs", "p_pay", "p_inv", "techjobs", "techpay", "patents"] + [k for _, k, _ in IND] + ["patents_all", "pop", "jobs", "alloc", "fill"]


def rnd(x):
    return round(x, 6 if abs(x) >= 1 else 10)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--pillars", required=True); ap.add_argument("--geo")
    a = ap.parse_args(); bx.CACHE = a.cache
    geo = a.geo or os.path.join(a.pillars, "..", "geo")
    sec = json.load(open(os.path.join(a.pillars, "labor", "sectors.json"))); i51 = sec["sectors"].index("51")
    j51 = {c: float(v[i51]) for c, v in sec["rows"].items()}
    counties = sorted(j51)
    pro = json.load(open(os.path.join(HERE, "professional_counties.json"))); PF = {f: i for i, f in enumerate(pro["fields"])}
    ic = json.load(open(os.path.join(HERE, "regroup", "innovation_counties.json"))); IF = {f: i for i, f in enumerate(ic["fields"])}
    iu = json.load(open(os.path.join(HERE, "regroup", "innovation_units.json")))
    idet = json.load(open(os.path.join(a.pillars, "innovation", "detail.json")))
    base = json.load(open(os.path.join(a.pillars, "base", "counties.json"))); BF = base["fields"]
    pop = {c: r[BF.index("pop")] for c, r in base["rows"].items()}
    jobs = {c: r[IF["jobs"]] for c, r in ic["rows"].items()}

    # the four information industries: published cells, else the state's undisclosed remainder by NAICS 51 jobs
    cj, cw, filled = collections.defaultdict(dict), collections.defaultdict(dict), collections.defaultdict(dict)
    by_st = collections.defaultdict(list)
    for c in counties:
        by_st[c[:2]].append(c)
    for n, k, _ in INFO:
        cty, st = qcew(n)
        disc = {c: v for c, v in cty.items() if v}
        uj = sum(v[0] for v in disc.values()); uw = sum(v[1] for v in disc.values()); us_wpj = uw / uj
        for s, cs in by_st.items():
            tot = st.get(s); dj = sum(disc[c][0] for c in cs if c in disc); dw = sum(disc[c][1] for c in cs if c in disc)
            und = [c for c in cs if c not in disc and j51.get(c, 0) > 0]
            rem_j = max(0.0, tot[0] - dj) if tot else 0.0; rem_w = max(0.0, tot[1] - dw) if tot else 0.0
            wpj = rem_w / rem_j if rem_j > 0 else (tot[1] / tot[0] if tot and tot[0] else us_wpj)
            b = sum(j51[c] for c in und)
            for c in cs:
                if c in disc:
                    cj[c][k], cw[c][k] = disc[c]; filled[c][k] = False
                else:
                    x = rem_j * j51.get(c, 0) / b if b > 0 else 0.0
                    cj[c][k], cw[c][k] = x, x * wpj; filled[c][k] = True
    for c in counties:   # the four never exceed the county's NAICS 51 jobs
        T = j51[c]; s_d = sum(cj[c][k] for _, k, _ in INFO if not filled[c][k]); s_f = sum(cj[c][k] for _, k, _ in INFO if filled[c][k])
        if s_d + s_f > T:
            f_f = max(0.0, T - s_d) / s_f if s_f > 0 else 1.0; f_d = min(1.0, T / s_d) if s_d > 0 else 1.0
            for _, k, _ in INFO:
                f = f_f if filled[c][k] else f_d; cj[c][k] *= f; cw[c][k] *= f
    # computer systems design: Professional Services' fill; its pay at the national pay per job of the published cells
    cty, st = qcew("5415"); disc = {c: v for c, v in cty.items() if v}
    csd_wpj = sum(v[1] for v in disc.values()) / sum(v[0] for v in disc.values())
    for c in counties:
        x = pro["rows"][c][PF["compsys"]] if c in pro["rows"] else 0.0
        cj[c]["csd"] = x; filled[c]["csd"] = c not in disc
        cw[c]["csd"] = disc[c][1] * x / disc[c][0] if c in disc and disc[c][0] > 0 else x * csd_wpj

    NC = {}
    for c in counties:
        n = {k: cj[c][k] for _, k, _ in IND}
        n["techjobs"] = sum(n[k] for _, k, _ in IND); n["techpay"] = sum(cw[c][k] for _, k, _ in IND)
        fj = sum(cj[c][k] for _, k, _ in IND if filled[c][k]); fw = sum(cw[c][k] for _, k, _ in IND if filled[c][k])
        n["_fj"] = fj / n["techjobs"] if n["techjobs"] > 0 else 0.0; n["_fw"] = fw / n["techpay"] if n["techpay"] > 0 else 0.0
        pa = ic["rows"][c][IF["patents"]] if c in ic["rows"] else 0.0
        sp_ = cp.split(idet["classes"].get(c, {})); st_ = sum(sp_.values())
        n["patents_all"] = pa; n["patents"] = pa * sp_["tech"] / st_ if st_ > 0 else 0.0
        n["pop"] = pop.get(c, 0.0); n["jobs"] = jobs.get(c, 0.0); NC[c] = n
    Tj, Tp, Ti = (sum(n[f] for n in NC.values()) for f in ("techjobs", "techpay", "patents"))
    for n in NC.values():
        n["p_jobs"] = 1000 * W["jobs"] * n["techjobs"] / Tj; n["p_pay"] = 1000 * W["pay"] * n["techpay"] / Tp; n["p_inv"] = 1000 * W["inv"] * n["patents"] / Ti
        n["pts"] = n["p_jobs"] + n["p_pay"] + n["p_inv"]; n["alloc"] = 0.0; n["fill"] = n["p_jobs"] * n["_fj"] + n["p_pay"] * n["_fw"]
    T = {f: sum(n[f] for n in NC.values()) for f in ("techjobs", "techpay", "patents", "patents_all", "pop", "jobs")} | {k: sum(n[k] for n in NC.values()) for _, k, _ in IND}
    labels = {"pts": "Technology & Information points", "p_jobs": "Tech jobs points", "p_pay": "Tech pay points", "p_inv": "Technology invention points",
              "techjobs": "Tech jobs 2025: software publishing, telecommunications, data processing and hosting, web search and other information, computer systems design (QCEW private)",
              "techpay": "Tech pay 2025, $ (QCEW total wages)",
              "patents": "Utility patents granted 2021-2025 in computing, communication and electronics classes (CPC), fractional by inventor county",
              "patents_all": "Utility patents granted 2021-2025, all classes (Innovation & Venture's invention)", "pop": "Population 2025",
              "jobs": "Covered jobs 2025 (QCEW)", "alloc": "Points allocated by key (none)",
              "fill": "Points from jobs and pay in suppressed QCEW cells (filled from the state remainder)"} | {k: LAB[k] + " jobs 2025 (QCEW)" for _, k, _ in IND}
    cf = {"pillar": "tech", "version": VERSION, "unit": "county (2023 boundaries)", "fields": F, "weights": W, "totals": T, "field_labels": labels,
          "rows": {c: [rnd(n[f]) for f in F] for c, n in NC.items()}}
    det = {"classes": {c: {LAB[k]: round(n[k], 1) for _, k, _ in IND if n[k] > 0.05} for c, n in NC.items()},
           "class_labels": {t: t for t in LAB.values()},
           "patent_classes": {c: {k: v for k, v in cl.items() if cp.owner(k) == "tech"} for c, cl in idet["classes"].items()},
           "patent_class_labels": cp.TECH}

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
    IUF = iu["fields"].index("patents")
    upat = {k: r[IUF] for k, r in list(iu["rows"].items()) + list(iu["subareas"].items())}
    FI = {f: i for i, f in enumerate(F)}
    INFO_F = [k for _, k, _ in INFO]

    def shares(v):
        t = sum(v); return [x / t for x in v] if t > 0 else None

    def build(row, areas, k51, k54, kpat, apop, ajobs):
        n = len(areas); eq = [1 / n] * n
        s51 = shares(k51) or shares(apop) or eq; s54 = shares(k54) or s51; spat = shares(kpat) or s51
        out = {x: [0.0] * len(F) for x in areas}
        info_j = sum(row[FI[k]] for k in INFO_F); csd_j = row[FI["csd"]]
        info_pay = row[FI["techpay"]] * info_j / row[FI["techjobs"]] if row[FI["techjobs"]] > 0 else 0.0
        csd_pay = row[FI["techpay"]] - info_pay
        for j, x in enumerate(areas):
            o = out[x]
            for k in INFO_F:
                o[FI[k]] = row[FI[k]] * s51[j]
            o[FI["csd"]] = csd_j * s54[j]
            o[FI["techjobs"]] = info_j * s51[j] + csd_j * s54[j]
            o[FI["techpay"]] = info_pay * s51[j] + csd_pay * s54[j]
            for f in ("patents", "patents_all", "p_inv"):
                o[FI[f]] = row[FI[f]] * spat[j]
            jsh = o[FI["techjobs"]] / row[FI["techjobs"]] if row[FI["techjobs"]] > 0 else s51[j]
            psh = o[FI["techpay"]] / row[FI["techpay"]] if row[FI["techpay"]] > 0 else s51[j]
            o[FI["p_jobs"]] = row[FI["p_jobs"]] * jsh; o[FI["p_pay"]] = row[FI["p_pay"]] * psh
            o[FI["fill"]] = row[FI["fill"]] * (0.5 * jsh + 0.5 * psh) if row[FI["fill"]] else 0.0
            o[FI["pts"]] = o[FI["p_jobs"]] + o[FI["p_pay"]] + o[FI["p_inv"]]
        for f, vals in (("pop", apop), ("jobs", ajobs)):
            sh = shares(vals) or eq
            for j, x in enumerate(areas):
                out[x][FI[f]] = row[FI[f]] * sh[j]
        return {x: [rnd(v) for v in o] for x, o in out.items()}
    urows, srows = {}, {}
    for u in units:
        c = u["county_fips"]
        if c in cf["rows"] and c not in split:
            urows[u["unit_id"]] = cf["rows"][c]
    for c, ps in split.items():
        if c in cf["rows"]:
            urows.update(build(cf["rows"][c], ps, [q[p].get("51", 0.0) for p in ps], [q[p].get("54", 0.0) for p in ps],
                               [upat.get(p, 0.0) for p in ps], [pop25[p] for p in ps], [qall.get(p, 0.0) for p in ps]))
    k51s = sk.get("jobs_private_51") or sk["u_jobs"]; k54s = sk.get("jobs_private_54") or sk["u_jobs"]
    for p, ss in sub_of.items():
        if p in urows and ss:
            eq = [1 / len(ss)] * len(ss)
            kp = sk["u_pop"].get(p) or eq; kj = (sk.get("jobs_total") or {}).get(p) or sk["u_jobs"].get(p) or eq
            srows.update(build(urows[p], ss, list(k51s.get(p) or eq), list(k54s.get(p) or eq), [upat.get(s, 0.0) for s in ss],
                               [pop25.get(p, 0) * x for x in kp], list(kj)))
    worst = max((abs(sum(urows[p][i] for p in ps) - cf["rows"][c][i]) / abs(cf["rows"][c][i]) for c, ps in split.items()
                 if c in cf["rows"] for i in range(len(F)) if cf["rows"][c][i]), default=0.0)
    sworst = max((abs(sum(srows[s][i] for s in ss) - urows[p][i]) / abs(urows[p][i]) for p, ss in sub_of.items()
                  if p in urows and ss for i in range(len(F)) if urows[p][i]), default=0.0)
    uf = {"pillar": "tech", "version": VERSION + " (atlas units)", "unit": "atlas unit: whole counties as published; pieces of split counties and their "
          "subareas by NAICS 51 and 54 jobs and Innovation & Venture's placed patents", "fields": F, "field_labels": labels, "weights": W, "totals": T,
          "notes": "Technology & Information (pillar expansion stage 3, 2026-12-05)", "rows": urows, "subareas": srows}
    for nm, d in (("counties", cf), ("units", uf), ("detail", det)):
        json.dump(d, open(os.path.join(HERE, f"tech_{nm}.json"), "w"), separators=(",", ":"))
    print(f"Technology & Information: {Tj / 1e6:.2f}M jobs ({', '.join(f'{LAB[k]} {T[k] / 1e3:.0f}k' for _, k, _ in IND)}), pay ${Tp / 1e9:.0f}B; "
          f"technology patents {Ti:,.0f} of {T['patents_all']:,.0f}")
    print(f"  counties {sum(r[0] for r in cf['rows'].values()):.3f} pts; units {len(urows):,} ({sum(r[0] for r in urows.values()):.3f}); subareas {len(srows):,}; "
          f"largest piece gap {worst:.1e}, subarea gap {sworst:.1e}; fill {sum(r[FI['fill']] for r in cf['rows'].values()):.1f} pts")


if __name__ == "__main__":
    main()
