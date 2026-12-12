"""Stage C of the outcomes and pillar additions (docs/specs/outcomes-pillars-additions.md; owner decisions 2026-12-12):
two pillars converted in place, like apply_review_b.py.

  Professional Services (1.1 -> 1.2)
      Two components join regional professional jobs and pay (weights 35 / 35 / 15 / 15):
        federal contracts (15)  p_con, contracts   USAspending FY2025 contract obligations (types A-D) by place of
                                                   performance with NAICS 54, less computer systems design (5415,
                                                   Technology & Information) and biotechnology R&D (541714, Health
                                                   Care), and less the contracts of the FFRDC operators (their labs count
                                                   in Government & Defense). Government & Defense has left NAICS 54
                                                   contracts out since review B (2026-12-05), so no dollar counts twice.
        larger firms (15)       p_firm, firms20    establishments with 20 or more employees in the same industries (NAICS 54
                                                   less 5415 and 541714; County Business Patterns 2023, size classes
                                                   20-49 to 1,000+): firms big enough to serve clients beyond the local
                                                   market
      Connecticut: USAspending still reports its eight old counties; each is shared to the planning regions by the
      region's share of its 2020 tracts. Atlas units take their county's contracts and firms by their professional jobs
      (as every other Professional field), subareas the same within their parent.
  Health Care (regroup 3.3 -> 3.4)
      Hospital beds (10%) come back as a component, p_beds: acute-care, children's and critical-access beds (CMS Provider
      of Services, the beds field the file already carries); the other weights scale by 0.9 (regional jobs 24.3,
      non-resident stays 24.3, physicians 12.15, life sciences 20.25, invention 9). The regroup (2026-11-29) had made beds
      context; the owner restored them (2026-12-12).
Leaves a file that already has its new version as it is. Run after apply_review_b.py.
usage: python3 apply_stage_c.py --cache DIR
"""
import argparse, collections, csv, io, json, os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
import build_crosswalk as bx  # noqa: E402

CBP = "https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip"
SIZE20 = ["n20_49", "n50_99", "n100_249", "n250_499", "n500_999", "n1000"]
USA = "https://api.usaspending.gov/api/v2/search/spending_by_geography/"
FY25 = [{"start_date": "2024-10-01", "end_date": "2025-09-30"}]
PRO_W = {"reg": 0.35, "pay": 0.35, "con": 0.15, "firm": 0.15}
BEDS_W = 0.10


def rnd(x):
    return round(x, 6 if abs(x) >= 1 else 10)


def firms20():
    """{county: establishments with 20+ employees in NAICS 54 less 5415 and 541714} (CBP 2023)."""
    z = zipfile.ZipFile(bx.fetch(CBP))
    v = lambda x: 0 if x in ("N", "", None) else int(x)
    by = collections.defaultdict(lambda: collections.Counter())
    with z.open(z.namelist()[0]) as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin-1")):
            if r["naics"] in ("54----", "5415//", "541714") and r["fipscty"] != "999":
                by[r["fipstate"] + r["fipscty"]][r["naics"]] += sum(v(r[c]) for c in SIZE20)
    return {c: max(0, n["54----"] - n["5415//"] - n["541714"]) for c, n in by.items()}


def contracts54():
    """{county: FY2025 contract obligations with NAICS 54 less 5415 and 541714, less FFRDC operators' contracts}."""
    import build_regroup as brg

    def run():
        g = brg.post_json(USA, {"scope": "place_of_performance", "geo_layer": "county",
                                "filters": {"time_period": FY25, "award_type_codes": ["A", "B", "C", "D"],
                                            "naics_codes": {"require": ["54"], "exclude": ["5415", "541714"]}}})
        return {"r": {r["shape_code"]: r["aggregated_amount"] or 0.0 for r in g["results"] if r.get("shape_code")}}
    raw = bx.cached("usaspending contracts by county FY2025 naics 54 less 5415 541714", run, "USAspending NAICS 54 contracts by county")["r"]
    op = collections.Counter()
    for name, (ueis, _) in brg.OPERATORS.items():
        for c, x in brg.operator_contracts(name, ueis).items():
            op[c] += x
    out = {c: max(0.0, x - op.get(c, 0.0)) for c, x in raw.items()}
    # Connecticut: old counties -> planning regions by 2020 tracts
    bx._ct_load(); share = collections.defaultdict(collections.Counter)
    for t, reg in bx._CTY.items():
        share[t[:5]][reg] += 1
    for old, regs in share.items():
        x = out.pop(old, 0.0); n = sum(regs.values())
        for reg, k in regs.items():
            out[reg] = out.get(reg, 0.0) + x * k / n
    return out, sum(raw.values()), sum(min(op.get(c, 0.0), x) for c, x in raw.items())


def convert(pid, cpath, upath, new_ver, fn):
    cf, uf = json.load(open(cpath)), json.load(open(upath))
    if cf["version"] == new_ver:
        print(f"{pid}: already v{new_ver}, left as it is"); return
    ncf, nuf, msg = fn(cf, uf)
    ncf["version"] = new_ver; nuf["version"] = new_ver + " (atlas units)"
    for d in (ncf, nuf):
        F = d["fields"]; ip = F.index("pts"); comp = [i for i, f in enumerate(F) if f.startswith("p_")]
        for rows in (d["rows"], d.get("subareas") or {}):
            for r in rows.values():
                assert abs(sum(r[i] for i in comp) - r[ip]) < 1e-4
    json.dump(ncf, open(cpath, "w"), separators=(",", ":")); json.dump(nuf, open(upath, "w"), separators=(",", ":"))
    print(f"{pid} v{new_ver}: counties {sum(r[0] for r in ncf['rows'].values()):.3f}, units {sum(r[0] for r in nuf['rows'].values()):.3f} pts; {msg}")


def professional(cf, uf):
    F0 = cf["fields"]; I0 = {f: i for i, f in enumerate(F0)}
    F = F0[:3] + ["p_con", "p_firm"] + F0[3:7] + ["contracts", "firms20"] + F0[7:]
    fr = firms20(); con, con_raw, con_op = contracts54()
    rows = cf["rows"]
    Tc = sum(con.get(c, 0.0) for c in rows); Tf = sum(fr.get(c, 0) for c in rows)
    ow = cf["weights"]

    def new_row(r, c_val, f_val):
        d = dict(zip(F0, r))
        d["p_reg"] *= PRO_W["reg"] / ow["reg"]; d["p_pay"] *= PRO_W["pay"] / ow["pay"]; d["fill"] *= (PRO_W["reg"] + PRO_W["pay"]) / (ow["reg"] + ow["pay"])
        d["contracts"], d["firms20"] = c_val, f_val
        d["p_con"] = 1000 * PRO_W["con"] * c_val / Tc; d["p_firm"] = 1000 * PRO_W["firm"] * f_val / Tf
        d["pts"] = d["p_reg"] + d["p_pay"] + d["p_con"] + d["p_firm"]
        return [rnd(float(d[f])) for f in F]
    ncf = dict(cf); ncf["fields"] = F; ncf["weights"] = dict(PRO_W)
    ncf["rows"] = {c: new_row(r, con.get(c, 0.0), float(fr.get(c, 0))) for c, r in rows.items()}
    lab = {"p_con": "Federal professional-service contracts points", "p_firm": "Larger professional firms points",
           "contracts": "Federal contract obligations FY2025 by place of performance, NAICS 54 less 5415 and 541714, less FFRDC operators, $ (USAspending)",
           "firms20": "Professional establishments with 20+ employees, NAICS 54 less 5415 and 541714 (County Business Patterns 2023)"}
    ncf["field_labels"] = dict(cf["field_labels"]) | lab
    ncf["totals"] = dict(cf["totals"]) | {"contracts": Tc, "firms20": Tf}
    # atlas units and subareas: county values shared by professional jobs
    pj = {c: r[I0["profjobs"]] for c, r in rows.items()}
    units = {u["unit_id"]: u["county_fips"] for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv")))}
    cnt = collections.Counter(units[k] for k in uf["rows"] if k in units)

    def share(c, n, j):
        return (j / pj[c]) if pj.get(c) else (1.0 / n)
    nu = {}
    for k, r in uf["rows"].items():
        c = units.get(k, k[:5]); s = share(c, cnt[c] or 1, r[I0["profjobs"]])
        nu[k] = new_row(r, con.get(c, 0.0) * s, fr.get(c, 0) * s)
    ns = {}
    UI = {f: i for i, f in enumerate(F)}
    sub = collections.defaultdict(list)
    par = {}
    for p, ss in json.load(open(os.path.join(os.environ.get("GEO", ""), "subareas.json")))["subareas"].items() if os.environ.get("GEO") else []:
        for s in ss:
            par[s] = p
    for k, r in (uf.get("subareas") or {}).items():
        sub[par.get(k)].append(k)
    for p, ks in sub.items():
        pr = nu.get(p) if p else None
        pjobs = sum(uf["subareas"][k][I0["profjobs"]] for k in ks)
        for k in ks:
            r = uf["subareas"][k]
            if pr is None:
                c = k[:5]; s = share(c, 1, r[I0["profjobs"]]); cv, fv = con.get(c, 0.0) * s, fr.get(c, 0) * s
            else:
                s = r[I0["profjobs"]] / pjobs if pjobs > 0 else 1.0 / len(ks)
                cv, fv = pr[UI["contracts"]] * s, pr[UI["firms20"]] * s
            ns[k] = new_row(r, cv, fv)
    nuf = dict(uf); nuf["fields"] = F; nuf["weights"] = dict(PRO_W); nuf["rows"] = nu; nuf["subareas"] = ns
    nuf["field_labels"] = ncf["field_labels"]; nuf["totals"] = ncf["totals"]
    nuf["notes"] = (str(uf.get("notes") or "") + " Stage C (2026-12-12): federal NAICS 54 contracts 15 and larger firms 15 join regional jobs 35 and pay 35.").strip()
    return ncf, nuf, (f"contracts ${Tc / 1e9:.1f}B (NAICS 54 less 5415/541714 ${con_raw / 1e9:.1f}B, FFRDC operators ${con_op / 1e9:.1f}B out); "
                      f"firms with 20+ employees {Tf:,.0f}; {len(ns):,} subareas")


def health(cf, uf):
    F0 = cf["fields"]; ow = cf["weights"]
    F = F0[:F0.index("p_inv") + 1] + ["p_beds"] + F0[F0.index("p_inv") + 1:]
    Tb = sum(r[F0.index("beds")] for r in cf["rows"].values())
    W = {k: v * (1 - BEDS_W) for k, v in ow.items()} | {"beds": BEDS_W}

    def new_row(r):
        d = dict(zip(F0, r))
        for f in F0:
            if f.startswith("p_"):
                d[f] *= 1 - BEDS_W
        d["fill"] *= 1 - BEDS_W
        d["p_beds"] = 1000 * BEDS_W * d["beds"] / Tb
        d["pts"] = sum(d[f] for f in F if f.startswith("p_"))
        return [rnd(float(d[f])) for f in F]
    ncf = dict(cf); ncf["fields"] = F; ncf["weights"] = W; ncf["rows"] = {c: new_row(r) for c, r in cf["rows"].items()}
    ncf["field_labels"] = dict(cf["field_labels"]) | {"p_beds": "Hospital beds points (CMS Provider of Services: acute-care, children's and critical-access beds)"}
    nuf = dict(uf); nuf["fields"] = F; nuf["weights"] = W
    nuf["rows"] = {k: new_row(r) for k, r in uf["rows"].items()}; nuf["subareas"] = {k: new_row(r) for k, r in (uf.get("subareas") or {}).items()}
    nuf["field_labels"] = ncf["field_labels"]
    nuf["notes"] = (str(uf.get("notes") or "") + " Stage C (2026-12-12): hospital beds 10% (owner decision); the other weights x 0.9.").strip()
    return ncf, nuf, f"beds {Tb:,.0f}; weights {', '.join(f'{k} {v:.4f}' for k, v in W.items())}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--geo", required=True)
    a = ap.parse_args(); bx.CACHE = a.cache; os.environ["GEO"] = a.geo
    convert("professional", os.path.join(HERE, "professional_counties.json"), os.path.join(HERE, "professional_units.json"), "1.2", professional)
    convert("health", os.path.join(HERE, "regroup", "health_counties.json"), os.path.join(HERE, "regroup", "health_units.json"), "3.4", health)


if __name__ == "__main__":
    main()
