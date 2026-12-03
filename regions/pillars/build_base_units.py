"""Economic Base on atlas units (docs/specs/layers.md, Pillars on atlas units).

Economic Base is the first pillar rebuilt on atlas units (Context layer: the size of each economy, shown, not ranked).
Until now the atlas showed it on atlas units with one interim key per field (data/geo/units.json). This script builds it
natively, field by field, with the adopted allocation method for the field's own year:
  whole-county units   the county's row, unchanged (base_counties.json from build_base_counties.py, else the
                       published data/pillars/base/counties.json)
  county pieces        the county's value x the piece's share of the county from the matching allocation:
    gdp                          BEA CAGDP2 GDP Y, allocated by industry          (regions/data/bea_pieces_detail.csv)
    rgdpY / Y-1 / 2019           BEA CAGDP9 real GDP, allocated by industry       (bea_pieces_detail.csv, bea_<Y-1>_.., bea_2019_..)
    pi, piY, rpiY / pi2019       BEA CAINC4 personal income, allocated by component (Y / 2019)
    (Y is BEA's latest county year, from base_counties.json: 2025 since the release of 2026-12-02; 2024 before)
    jobs, jobs25 / jobs24 / jobs19   QCEW total jobs, allocated sector by sector (qcew_2025 / 2024 / 2019_units.csv)
    wages25 / wages24            QCEW total wages, allocated sector by sector (2025 / 2024)
    pop, popY                    2025 population from the sub-county estimates (regions/units/atlas_units.csv)
    pop1664                      ACS 16 and over less 65 and over, summed from tracts (regions/atlas/components_units.csv)
    ad25                         ACS adults 25 and over, summed from tracts
  A year missing for a county (Connecticut's planning regions in QCEW 2019) takes the nearest year's shares.
Also writes Base's sector structure on atlas units (moved from Labor in the adopted pillar map): QCEW 2025 jobs by
sector in the columns of data/pillars/labor/sectors.json; pieces take the county's (filled) sector jobs by their share of
the sector-by-sector allocation (a sector withheld at the county: by the piece's share of the withheld residual).
Pieces add up exactly to their county in every field. Puerto Rico is left out, as in the county file.
Writes base_units.json next to this script (published as data/pillars/base/units.json).
usage: python3 build_base_units.py --pillars DIR     (DIR: the atlas's data/pillars, for the county rows)
"""
import argparse, collections, csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
D = os.path.join(R, "data")


def qcew_tot(year, measure):
    """{piece: total value} from a QCEW units file (total, all ownerships)."""
    out = {}
    for r in csv.DictReader(open(os.path.join(D, f"qcew_{year}_units.csv"))):
        if r["level"] == "total" and "-" in r["unit_id"] and r[measure] not in ("", None):
            out[r["unit_id"]] = float(r[measure])
    return out


def bea_line(fname, table, line):
    out = {}
    for r in csv.DictReader(open(os.path.join(D, fname))):
        if r["table"] == table and r["line"] == line and "-" in r["unit_id"] and r["value"] not in ("", None):
            out[r["unit_id"]] = float(r["value"])
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pillars", required=True)
    a = ap.parse_args()
    # the county rows: base_counties.json (build_base_counties.py, BEA's latest year) when built, else the published file
    q = os.path.join(HERE, "base_counties.json")
    base = json.load(open(q if os.path.exists(q) else os.path.join(a.pillars, "base", "counties.json")))
    Y = base.get("notes", {}).get("bea_year", "2024"); P = str(int(Y) - 1)
    sec = json.load(open(os.path.join(a.pillars, "labor", "sectors.json")))
    units = [u for u in csv.DictReader(open(os.path.join(R, "units", "atlas_units.csv"))) if u["state_fips"] != "72"]
    comp = {r["unit_id"]: r for r in csv.DictReader(open(os.path.join(R, "atlas", "components_units.csv")))}
    pieces = collections.defaultdict(list)
    for u in units:
        if u["unit_type"] == "piece":
            pieces[u["county_fips"]].append(u["unit_id"])
    split = {c: sorted(ps) for c, ps in pieces.items() if len(ps) > 1}

    # piece values from each source (any scale: only shares within the county are used)
    f = lambda r, k: float(r[k]) if r[k] not in ("", None) else 0.0
    src = {
        f"bea_gdp_{Y}": bea_line("bea_pieces_detail.csv", "CAGDP2", "1"),
        f"bea_rgdp_{Y}": bea_line("bea_pieces_detail.csv", "CAGDP9", "1"), f"bea_rgdp_{P}": bea_line(f"bea_{P}_pieces_detail.csv", "CAGDP9", "1"),
        "bea_rgdp_2019": bea_line("bea_2019_pieces_detail.csv", "CAGDP9", "1"),
        f"bea_pi_{Y}": bea_line("bea_pieces_detail.csv", "CAINC4", "10"), "bea_pi_2019": bea_line("bea_2019_pieces_detail.csv", "CAINC4", "10"),
        "qcew_jobs_2025": qcew_tot("2025", "emplvl"), "qcew_jobs_2024": qcew_tot("2024", "emplvl"), "qcew_jobs_2019": qcew_tot("2019", "emplvl"),
        "qcew_wages_2025": qcew_tot("2025", "total_wages"), "qcew_wages_2024": qcew_tot("2024", "total_wages"),
        "pop2025": {u["unit_id"]: float(u["pop2025_est"]) for u in units},
        "acs_pop1664": {k: max(0.0, f(r, "acs_pop16") - f(r, "acs_65plus")) for k, r in comp.items()},
        "acs_pop25": {k: f(r, "acs_pop25") for k, r in comp.items()},
    }
    FIELD_SRC = {"gdp": [f"bea_gdp_{Y}"], "pi": [f"bea_pi_{Y}"], "pop": ["pop2025"], "pop1664": ["acs_pop1664"],
                 "jobs": ["qcew_jobs_2025", "qcew_jobs_2024"], "ad25": ["acs_pop25"],
                 "jobs19": ["qcew_jobs_2019", "qcew_jobs_2024"], "jobs24": ["qcew_jobs_2024"], "jobs25": ["qcew_jobs_2025", "qcew_jobs_2024"],
                 "wages24": ["qcew_wages_2024"], "wages25": ["qcew_wages_2025", "qcew_wages_2024"],
                 "rgdp2019": ["bea_rgdp_2019", f"bea_rgdp_{Y}"], f"rgdp{P}": [f"bea_rgdp_{P}", f"bea_rgdp_{Y}"], f"rgdp{Y}": [f"bea_rgdp_{Y}"],
                 "pi2019": ["bea_pi_2019", f"bea_pi_{Y}"], f"pi{Y}": [f"bea_pi_{Y}"], f"pop{Y}": ["pop2025"], f"rpi{Y}": [f"bea_pi_{Y}"]}
    fields = base["fields"]
    assert set(fields) == set(FIELD_SRC), set(fields) ^ set(FIELD_SRC)

    def shares(c, names):
        """The piece shares of county c from the first source that covers all its pieces with a positive total."""
        ps = split[c]
        for n in names:
            vs = [src[n].get(p) for p in ps]
            if all(v is not None for v in vs) and sum(vs) > 0:
                t = sum(vs); return [v / t for v in vs], n
        vs = [src["pop2025"][p] for p in ps]; t = sum(vs)
        return [v / t for v in vs], "pop2025"

    rows, used = {}, collections.Counter()
    for u in units:
        c, k = u["county_fips"], u["unit_id"]
        if c not in base["rows"]:
            continue
        if c not in split:
            rows[k] = base["rows"][c]; continue
    for c, ps in split.items():
        row = base["rows"][c]
        out = [[None] * len(fields) for _ in ps]
        for i, fld in enumerate(fields):
            sh, n = shares(c, FIELD_SRC[fld]); used[(fld, n)] += 1
            for j in range(len(ps)):
                out[j][i] = None if row[i] is None else round(row[i] * sh[j], 4)
        for j, p in enumerate(ps):
            rows[p] = out[j]

    # sector structure: QCEW 2025 jobs by sector (labor's sectors.json columns)
    det = collections.defaultdict(dict)   # piece -> sector -> jobs
    for r in csv.DictReader(open(os.path.join(D, "qcew_2025_pieces_detail.csv"))):
        if r["emplvl"] not in ("", None):
            det[r["piece_id"]][r["naics_sector"]] = float(r["emplvl"])
    gov = collections.Counter()
    for r in csv.DictReader(open(os.path.join(D, "qcew_2025_units.csv"))):
        if r["level"] == "ownership" and r["own_code"] in ("1", "2", "3") and r["emplvl"] not in ("", None):
            gov[r["unit_id"]] += float(r["emplvl"])
    srows, sec_fb = {}, 0
    for u in units:
        c, k = u["county_fips"], u["unit_id"]
        if c in sec["rows"] and c not in split:
            srows[k] = sec["rows"][c]
    for c, ps in split.items():
        crow = sec["rows"].get(c)
        if crow is None:
            continue
        out = [[0.0] * len(sec["sectors"]) for _ in ps]
        for i, s in enumerate(sec["sectors"]):
            if s == "GOV":
                vs = [gov.get(p, 0.0) for p in ps]
            else:
                vs = [det[p].get(s) for p in ps]
                if any(v is None for v in vs) or sum(vs) <= 0:
                    vs = [det[p].get("withheld") for p in ps]
                    if any(v is None for v in vs) or sum(vs) <= 0:
                        vs = [src["qcew_jobs_2025"].get(p, 0.0) for p in ps]; sec_fb += 1
            t = sum(vs) or 1
            for j in range(len(ps)):
                out[j][i] = round(crow[i] * vs[j] / t, 2)
        for j, p in enumerate(ps):
            srows[p] = out[j]

    # checks: pieces add up to their county in every field
    worst = 0.0
    for c, ps in split.items():
        for i in range(len(fields)):
            cv = base["rows"][c][i]
            if cv:
                worst = max(worst, abs(sum(rows[p][i] for p in ps) - cv) / abs(cv))
    out = {"pillar": "base", "version": "2.0 (atlas units)", "unit": "atlas unit: whole counties as published; pieces of the 55 split counties allocated field by field",
           "fields": fields, "field_labels": base.get("field_labels", {}),
           "method": {fld: FIELD_SRC[fld][0] for fld in fields},
           "rows": rows,
           "sectors": {"sectors": sec["sectors"], "labels": sec["labels"], "unit": "atlas unit jobs by sector, QCEW 2025 annual average", "rows": srows}}
    if "notes" in base:
        out["notes"] = base["notes"]
    p = os.path.join(HERE, "base_units.json")
    json.dump(out, open(p, "w"), separators=(",", ":"))
    fb = sorted({f"{fld}<-{n}" for (fld, n) in used if n != FIELD_SRC[fld][0]})
    print(f"base_units.json: {len(rows):,} units ({sum(len(v) for v in split.values())} pieces of {len(split)} split counties), "
          f"{len(fields)} fields, {len(srows):,} sector rows; {os.path.getsize(p) / 1e3:.0f} KB; largest piece-sum gap {worst:.1e}; "
          f"fallback shares: {fb or 'none'}; sector fallbacks {sec_fb}")


if __name__ == "__main__":
    main()
