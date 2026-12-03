"""County GDP by industry from BEA CAGDP2, filled as in the v1 Industrial file (BEA 2025 refresh, 2026-12-02).

sector_gdp(zip, line, jobs, combos) -> ({county: $ millions}, year): the latest year of CAGDP2 for one industry line
(12 manufacturing, 6 mining, quarrying and oil and gas). Published county cells are used as they are; BEA's combined
areas (Virginia's independent cities with a county, Kalawao with Maui) are split by the members' jobs in the industry;
suppressed cells ((D)) share their state's residual (the state value less every published county and combined area) by
jobs in the industry. Checked against the v1 file on BEA's 2024 release: the same values (to the cent) in all but 4 of
3,144 counties for manufacturing and mining.
"""
import collections, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_base_counties import read  # noqa: E402

CAGDP2 = "https://apps.bea.gov/regional/zip/CAGDP2.zip"


def sector_gdp(zpath, line, jobs, combos, counties):
    t, yrs = read(zpath, "CAGDP2", {line}); Y = yrs[-1]
    get = lambda k: t.get((k, line), {}).get(Y)
    member_of = {m: cb for cb, ms in combos.items() for m in ms}
    out, hidden = {}, collections.defaultdict(list)
    for c in counties:
        cb = member_of.get(c)
        v = get(cb) if cb else get(c)
        if v is None:
            hidden[c[:2]].append(c); continue
        if cb:
            ms = combos[cb]; tj = sum(jobs.get(m, 0.0) for m in ms)
            v = v * (jobs.get(c, 0.0) / tj if tj else 1.0 / len(ms))
        out[c] = v / 1000.0
    for s2, cs in hidden.items():
        pub = sum(v for c, v in out.items() if c[:2] == s2)
        left = max(0.0, (get(s2 + "000") or 0.0) / 1000.0 - pub); tj = sum(jobs.get(c, 0.0) for c in cs)
        for c in cs:
            out[c] = left * jobs.get(c, 0.0) / tj if tj else 0.0
    return {c: round(v, 2) for c, v in out.items()}, Y


def industrial_v1(path, cagdp2_zip):
    """The v1 Industrial county file with manufacturing and mining GDP for BEA's latest year (sector_gdp), their points
    (p_mgdp = 1000 x 0.225 x mgdp / US, p_ext = 1000 x 0.125 x xgdp / US, as v1) and pts recomputed. Farm receipts
    (CAINC45, 2022) and the other components stay as in v1."""
    import json
    d = json.load(open(path)); F = d["fields"]; rows = d["rows"]; ix = {f: i for i, f in enumerate(F)}
    combos = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "inputs", "base_counties_2024.json")))["notes"]["combos"]
    years = {}
    for f, line, jf, w, pf in (("mgdp", "12", "mjobs", d["weights"]["mgdp"], "p_mgdp"), ("xgdp", "6", "minjobs", d["weights"]["ext"], "p_ext")):
        vals, years[f] = sector_gdp(cagdp2_zip, line, {c: r[ix[jf]] for c, r in rows.items()}, combos, list(rows))
        T = sum(vals.values())
        for c, r in rows.items():
            r[ix[f]] = vals[c]; r[ix[pf]] = round(1000 * w * vals[c] / T, 5)
        d["totals"][f] = round(T)
    for r in rows.values():
        r[ix["pts"]] = round(sum(r[i] for f, i in ix.items() if f.startswith("p_")), 5)
    y = years["mgdp"]
    d["field_labels"]["mgdp"] = f"Manufacturing GDP {y}, $ million (BEA)"; d["field_labels"]["xgdp"] = f"Mining, quarrying and oil and gas GDP {y}, $ million (BEA)"
    d["bea_year"] = y
    return d
