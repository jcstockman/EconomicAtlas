"""Method fixes from the five-reviewer audit, part B (2026-12-05): four pillars converted in place.

  Health Care (regroup 3.2 -> 3.3)
      Regional health jobs are now measured per metro, not per county: a CBSA's health care jobs less the benchmark rate
      for its whole population (the same curve through the median county, flat above 500,000 residents), shared among its
      counties by their health care jobs. County by county, a suburb with a big hospital earned regional jobs for serving
      its own metro, and a core county lost them to the suburbs' deficit. Counties outside a CBSA are their own area.
      Atlas units and subareas take their county's regional jobs by their health care jobs.
  Government & Defense (regroup 3.1 -> 3.2)
      Federal contracts no longer count work that other pillars already score: contract obligations for manufacturing
      (NAICS 31-33), information (51) and professional, scientific and technical services (54) are left out (owner
      decision, 2026-12-05). Each county keeps its FY2025 obligations less those three sectors (USAspending, place of
      performance), at most its previous value (which already left out the FFRDC operators, mostly NAICS 54). Units scale
      with their county.
  Finance & Capital (1.1 -> 1.2)
      Bank headquarters (17%) leave the score: a holding company's head office books its banks' assets wherever they
      operate, and the deposits component already places the branches. Its weight is shared among the other components in
      proportion (owner decision "Distribute"): jobs 30.7, deposits 25.6, investment advisers 25.6, risk capital 18.1. The
      headquarters assets stay as context (hq_assets).
  Talent (regroup 3.1 -> 3.2)
      Skilled occupations are counted where the workers live, like the degree holders: employed residents in management,
      business and financial; computer, engineering and science; and health care practitioner and technical occupations
      (ACS 2020-24 C24010, tract sums). The OEWS workplace jobs it replaces were allocated from metros to counties and
      counted again what the jobs pillars score. Points 1,000 x 30% x the area's share; no longer allocated.
Leaves a file that already has its new version as it is. Run after dissolve_innovation.py (and build_professional.py).
usage: python3 apply_review_b.py --cache DIR --geo DIR [--backup DIR]   (geo: the atlas's data/geo, for crosswalk.json)
"""
import argparse, collections, csv, json, math, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(R, "pieces")); sys.path.insert(0, os.path.join(R, "keys"))
import build_crosswalk as bx  # noqa: E402

FY25 = [{"start_date": "2024-10-01", "end_date": "2025-09-30"}]
USA = "https://api.usaspending.gov/api/v2/search/spending_by_geography/"
IND_NAICS = ["31", "32", "33", "51", "54"]
SKILLED = ["004", "007", "016", "040", "043", "052"]   # C24010: male and female management/business/financial, computer/engineering/science, health practitioners
NAME = {"health": "Health Care", "public": "Government & Defense", "finance": "Finance & Capital", "labor": "Talent"}
VER = {"health": ("3.2", "3.3"), "public": ("3.1", "3.2"), "finance": ("1.1", "1.2"), "labor": ("3.1", "3.2")}


def rnd(x):
    return round(x, 6 if abs(x) >= 1 else 10)


def path(pid, nm):
    return os.path.join(HERE, f"{pid}_{nm}.json") if pid == "finance" else os.path.join(HERE, "regroup", f"{pid}_{nm}.json")


def note(uf, text):
    n = uf.get("notes")
    return n + [text] if isinstance(n, list) else (str(n or "") + " " + text).strip()


def usa_counties(key, naics):
    import build_regroup as brg

    def run():
        g = brg.post_json(USA, {"scope": "place_of_performance", "geo_layer": "county",
                                "filters": {"time_period": FY25, "award_type_codes": ["A", "B", "C", "D"], "naics_codes": naics}})
        return {"r": {r["shape_code"]: r["aggregated_amount"] or 0.0 for r in g["results"] if r.get("shape_code")}}
    return bx.cached(f"usaspending contracts by county FY2025 naics {json.dumps(naics, sort_keys=True)} {key}", run, "USAspending contracts by county and NAICS")["r"]


def convert(pid, fn, backup):
    """fn(cf, uf) -> (new counties file, new units file, printout); writes both unless already converted."""
    cf, uf = json.load(open(path(pid, "counties"))), json.load(open(path(pid, "units")))
    old, new = VER[pid]
    if cf["version"] == new:
        print(f"{NAME[pid]:20} already v{new}: left as it is"); return
    assert cf["version"] == old, (pid, cf["version"])
    if backup:
        os.makedirs(backup, exist_ok=True)
        for nm in ("counties", "units"):
            shutil.copy(path(pid, nm), os.path.join(backup, f"{pid}_{nm}.json"))
    ncf, nuf, msg = fn(cf, uf)
    ncf["version"] = new; nuf["version"] = new + " (atlas units)"
    for d in (ncf, nuf):   # every row's points add to 1,000 across counties and units
        F = d["fields"]; ip = F.index("pts"); comp = [i for i, f in enumerate(F) if f.startswith("p_")]
        for rows in (d["rows"], d.get("subareas") or {}):
            for r in rows.values():
                assert abs(sum(r[i] for i in comp) - r[ip]) < 1e-4
    cs = sum(r[0] for r in ncf["rows"].values()); us = sum(r[0] for r in nuf["rows"].values())
    json.dump(ncf, open(path(pid, "counties"), "w"), separators=(",", ":"))
    json.dump(nuf, open(path(pid, "units"), "w"), separators=(",", ":"))
    print(f"{NAME[pid]:20} v{new}: counties {cs:.3f}, units {us:.3f} pts; {msg}")


def rebuild_rows(F, rows, change):
    """rows {key: list}; change(key, dict) edits the dict in place; pts = sum of p_ fields; rounded lists back."""
    out = {}
    for k, r in rows.items():
        d = dict(zip(F, r)); change(k, d); d["pts"] = sum(d[f] for f in F if f.startswith("p_"))
        out[k] = [rnd(d[f]) if isinstance(d[f], float) else d[f] for f in F]
    return out


def health(geo):
    cbsa_of = {c: v[2] for c, v in json.load(open(os.path.join(geo, "crosswalk.json")))["counties"].items() if v[2]}

    def fn(cf, uf):
        F = cf["fields"]; I = {f: i for i, f in enumerate(F)}; W = cf["weights"]
        m = cf["size_class_median"]   # the benchmark curve at 25k, 150k, 500k (flat above), 2M residents
        hb = (math.log(m["1"]) - math.log(m["0"])) / (math.log(1.5e5) - math.log(2.5e4)); ha = math.log(m["0"]) - hb * math.log(2.5e4)
        rate_of = lambda p: math.exp(ha + hb * math.log(min(max(p, 1.0), 5e5)))
        assert abs(rate_of(5e5) / m["2"] - 1) < 1e-6 and abs(rate_of(2e6) / m["3"] - 1) < 1e-6
        rows = cf["rows"]; grp = collections.defaultdict(list)
        for c in rows:
            grp[cbsa_of.get(c) or c].append(c)
        reg = {}
        for g, cs in grp.items():
            J = sum(rows[c][I["carejobs"]] for c in cs); P = sum(rows[c][I["pop"]] for c in cs)
            E = max(0.0, J - rate_of(P) * P) if P > 0 else 0.0
            for c in cs:
                reg[c] = E * rows[c][I["carejobs"]] / J if J > 0 else 0.0
        T = sum(reg.values())
        ccare = {c: r[I["carejobs"]] for c, r in rows.items()}

        def chg_c(c, d):
            d["regjobs"] = reg[c]; d["p_reg"] = 1000 * W["reg"] * reg[c] / T

        def chg_u(k, d):
            c = k[:5]; d["regjobs"] = reg.get(c, 0.0) * d["carejobs"] / ccare[c] if ccare.get(c) else 0.0
            d["p_reg"] = 1000 * W["reg"] * d["regjobs"] / T
        ncf = dict(cf); ncf["rows"] = rebuild_rows(F, rows, chg_c); ncf["totals"] = dict(cf["totals"]) | {"regjobs": T}
        lab = "Health care jobs above the rate expected for the population of the area's metro (CBSA; a curve through the median county), shared by health care jobs"
        ncf["field_labels"] = dict(cf["field_labels"]) | {"regjobs": lab}
        nuf = dict(uf); nuf["rows"] = rebuild_rows(F, uf["rows"], chg_u); nuf["subareas"] = rebuild_rows(F, uf.get("subareas", {}), chg_u)
        nuf["totals"] = ncf["totals"]; nuf["field_labels"] = ncf["field_labels"]
        nuf["notes"] = note(uf, "Review B (2026-12-05): regional health jobs per metro (CBSA), shared by health care jobs.")
        old_T = cf["totals"]["regjobs"]
        return ncf, nuf, f"regional health jobs {T / 1e6:.2f}M (were {old_T / 1e6:.2f}M county by county) in {sum(1 for v in reg.values() if v > 0):,} counties"
    return fn


def public():
    def fn(cf, uf):
        F = cf["fields"]; I = {f: i for i, f in enumerate(F)}; W = cf["weights"]
        tot = usa_counties("all less 524114", {"exclude": ["524114"]})
        ind = usa_counties("31-33 51 54", {"require": IND_NAICS})
        rows = cf["rows"]; new, fac = {}, {}
        for c, r in rows.items():
            o = r[I["contracts"]]; keep = max(0.0, (tot.get(c, 0.0) - ind.get(c, 0.0)) / 1e6)
            new[c] = min(o, keep); fac[c] = new[c] / o if o > 0 else 0.0
        T = sum(new.values()); T0 = sum(r[I["contracts"]] for r in rows.values())

        def chg_c(c, d):
            d["contracts"] = new[c]; d["p_con"] = 1000 * W["con"] * new[c] / T

        def chg_u(k, d):
            d["contracts"] = d["contracts"] * fac.get(k[:5], 0.0); d["p_con"] = 1000 * W["con"] * d["contracts"] / T
        ncf = dict(cf); ncf["rows"] = rebuild_rows(F, rows, chg_c); ncf["totals"] = dict(cf["totals"]) | {"contracts": T}
        lab = ("Federal contract obligations FY2025 by place of performance, less manufacturing (NAICS 31-33), information (51) and "
               "professional, scientific and technical services (54), and less FFRDC operators, $ million (USAspending)")
        ncf["field_labels"] = dict(cf["field_labels"]) | {"contracts": lab}
        nuf = dict(uf); nuf["rows"] = rebuild_rows(F, uf["rows"], chg_u); nuf["subareas"] = rebuild_rows(F, uf.get("subareas", {}), chg_u)
        nuf["totals"] = ncf["totals"]; nuf["field_labels"] = ncf["field_labels"]
        nuf["notes"] = note(uf, "Review B (2026-12-05): contracts less NAICS 31-33, 51 and 54 (scored by Manufacturing, Technology and Professional Services).")
        return ncf, nuf, f"contracts ${T / 1e3:.1f}B (were ${T0 / 1e3:.1f}B; NAICS 31-33, 51, 54 ${sum(ind.values()) / 1e9:.1f}B of ${sum(tot.values()) / 1e9:.1f}B)"
    return fn


def finance():
    def fn(cf, uf):
        F0 = cf["fields"]; W0 = cf["weights"]; k = 1.0 / (1.0 - W0["hq"])
        F = [f for f in F0 if f != "p_hq"]; W = {f: v * k for f, v in W0.items() if f != "hq"}
        assert abs(sum(W.values()) - 1) < 1e-9

        def conv(rows):
            out = {}
            for key, r in rows.items():
                d = dict(zip(F0, r))
                for f in F:
                    if f.startswith("p_") or f in ("alloc", "fill"):
                        d[f] = d[f] * k
                d["pts"] = sum(d[f] for f in F if f.startswith("p_"))
                out[key] = [rnd(d[f]) if isinstance(d[f], float) else d[f] for f in F]
            return out
        lab = dict(cf["field_labels"]); lab.pop("p_hq", None)
        lab["hq_assets"] = (lab.get("hq_assets") or "Bank holding company assets at headquarters") + " (context; not scored since review B, 2026-12-05)"
        ncf = dict(cf); ncf["fields"] = F; ncf["weights"] = W; ncf["rows"] = conv(cf["rows"]); ncf["field_labels"] = lab
        nuf = dict(uf); nuf["fields"] = F; nuf["weights"] = W; nuf["rows"] = conv(uf["rows"]); nuf["subareas"] = conv(uf.get("subareas", {}))
        nuf["field_labels"] = lab
        nuf["notes"] = note(uf, "Review B (2026-12-05): bank headquarters out of the score; its 17% shared among the other components.")
        return ncf, nuf, "weights " + ", ".join(f"{f} {v:.4f}" for f, v in W.items())
    return fn


def labor():
    import build_keys as bk

    def fn(cf, uf):
        F = cf["fields"]; W = cf["weights"]
        xw = list(csv.DictReader(open(os.path.join(R, "units", "crosswalk_tract_unit.csv"))))
        t_unit = {r["tract_geoid"]: r["unit_id"] for r in xw}; t_cty = {r["tract_geoid"]: r["county_fips"] for r in xw}
        t_sa = {r["tract_geoid"]: r["subarea_id"] for r in csv.DictReader(open(os.path.join(R, "pieces", "crosswalk_tract_subarea.csv")))}
        data = bk.acs_table("C24010", set(t_unit))
        C, U, SA = collections.Counter(), collections.Counter(), collections.Counter(); emp = collections.Counter()
        for g, d in data.items():
            x = sum(d.get(f"C24010_{v}") or 0.0 for v in SKILLED)
            C[t_cty[g]] += x; U[t_unit[g]] += x; emp[t_cty[g]] += d.get("C24010_001") or 0.0
            if t_sa.get(g):
                SA[t_sa[g]] += x
        T = sum(C[c] for c in cf["rows"]); T0 = cf["totals"]["skilled"]
        whole = set(uf["rows"]) & set(cf["rows"])
        val = lambda k, sub=False: (SA[k] if sub else (C[k] if k in whole else U[k]))

        def chg(lvl):
            def f(k, d):
                d["alloc"] = 0.0; d["skilled"] = C[k] if lvl == "c" else val(k, lvl == "s"); d["p_skilled"] = 1000 * W["skilled"] * d["skilled"] / T
            return f
        ncf = dict(cf); ncf["rows"] = rebuild_rows(F, cf["rows"], chg("c"))
        lab = dict(cf["field_labels"]) | {"skilled": "Employed residents in management, business and financial; computer, engineering and science; and health "
                                                     "care practitioner occupations (ACS 2020–24 C24010)", "alloc": "Points from allocated values (none since review B)"}
        ncf["field_labels"] = lab; ncf["totals"] = dict(cf["totals"]) | {"skilled": T}
        nuf = dict(uf); nuf["rows"] = rebuild_rows(F, uf["rows"], chg("u")); nuf["subareas"] = rebuild_rows(F, uf.get("subareas", {}), chg("s"))
        nuf["field_labels"] = lab; nuf["totals"] = ncf["totals"]
        nuf["notes"] = note(uf, "Review B (2026-12-05): skilled occupations from ACS C24010 residents (tract sums), not OEWS jobs.")
        miss = [k for k in uf.get("subareas", {}) if k not in SA]
        assert not miss, ("subareas with no tracts", miss[:5])
        sh = T / sum(emp[c] for c in cf["rows"])
        return ncf, nuf, f"skilled residents {T / 1e6:.2f}M ({100 * sh:.1f}% of employed residents; OEWS jobs were {T0 / 1e6:.2f}M)"
    return fn


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--geo", required=True); ap.add_argument("--backup")
    a = ap.parse_args(); bx.CACHE = a.cache
    convert("health", health(a.geo), a.backup)
    convert("public", public(), a.backup)
    convert("finance", finance(), a.backup)
    convert("labor", labor(), a.backup)


if __name__ == "__main__":
    main()
