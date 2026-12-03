"""Economic Base county rows: the BEA fields rebuilt from BEA's county files (BEA 2025 refresh, 2026-12-02).

The Economic Base county file (published as data/pillars/base/counties.json) came from the v1 pipeline, which is not in
this repository. This script rebuilds its BEA fields for the latest year BEA publishes, so a new county GDP and income
release is taken in here, and keeps the other fields (Census V2025 population, ACS, QCEW jobs and wages) as published.

  Y = the latest year in BEA's CAGDP2 file (2025 in the release of 2026-12-02); P = Y - 1; B = 2019 (the year before the
  pandemic, which QCEW's jobs19 also uses).
  gdp           CAGDP2 line 1, GDP in current dollars, year Y, $ millions
  pi            CAINC4 line 10, personal income, year Y, $ millions
  rgdpB/P/Y     CAGDP9 line 1, real GDP in thousands of chained 2017 dollars
  piB / piY     CAINC4 line 10, personal income, $ thousands
  popY          CAINC4 line 20, population (BEA, Census midyear), the denominator of income per resident
  rpiY          piY / (regional price parity / 100), $ thousands at national prices. The parity is each county's in the
                previous file (100 x pi / rpi there: BEA's 2024 all-items RPP of the metro area, or of the state's
                nonmetropolitan portion), until BEA publishes newer parities (MARPP and SARPP ran to 2024 on 2026-12-02).
Rules, as in the v1 file (checked: from BEA's 2024 release this script reproduces the 2024 file exactly, apart from the
combined areas, within 0.01% (v1 split them by slightly different shares), and the two Alaska areas in 2019, see below):
  - BEA's combined areas (Virginia's independent cities with a county, Kalawao with Maui; notes.combos) are split: GDP
    fields by the members' share of 2025 covered wages (QCEW, wages25), income and population by their share of 2025
    population (pop). Split values are rounded to 0.1.
  - An area BEA does not publish for an early year: Chugach and Copper River (Alaska, 2019) take Valdez-Cordova's value
    split by their shares in 2020, the first year BEA has both (v1 scaled their latest value by the state's change);
    Connecticut's planning regions (BEA has them from 2024 only) take their latest value x the state's ratio between the
    two years.
Writes base_counties.json next to this script (published as data/pillars/base/counties.json).
usage: python3 build_base_counties.py --cache DIR [--prev FILE] [--zips DIR (test: read BEA zips from DIR)]
"""
import argparse, csv, io, json, os, sys, zipfile
from decimal import Decimal, ROUND_HALF_EVEN

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(R, "pieces"))
import build_crosswalk as bx  # noqa: E402

URL = "https://apps.bea.gov/regional/zip/{t}.zip"
PREV = os.path.join(HERE, "inputs", "base_counties_2024.json")   # the published file of 2026-11 (BEA 2024)
B = "2019"
KEEP = ["pop", "pop1664", "jobs", "ad25", "jobs19", "jobs24", "jobs25", "wages24", "wages25"]   # not BEA: kept as published
SPLIT_PARENT = {"02261": ["02063", "02066"]}   # Valdez-Cordova, split in 2019 (BEA has the two from 2020)
GDP_LIKE = ("gdp", "rgdp")


def read(zpath, table, lines):
    """{(fips, line): {year: value or None}} from the table's all-areas file."""
    z = zipfile.ZipFile(zpath)
    name = [n for n in z.namelist() if n.startswith(f"{table}__ALL_AREAS_") and n.endswith(".csv")][0]
    out = {}
    with z.open(name) as fh:
        r = csv.reader(io.TextIOWrapper(fh, encoding="latin-1")); h = [c.strip() for c in next(r)]
        yi = [(i, c) for i, c in enumerate(h) if c.isdigit()]
        for row in r:
            if len(row) < len(h) or row[4].strip() not in lines:
                continue
            vals = {}
            for i, y in yi:
                try:
                    vals[y] = float(row[i].strip())
                except ValueError:
                    vals[y] = None
            out[(row[0].strip().strip('"').strip(), row[4].strip())] = vals
    return out, [y for _, y in yi]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); ap.add_argument("--prev", default=PREV)
    ap.add_argument("--zips", help="test only: read the BEA zips from this folder instead of the cache")
    ap.add_argument("--out", default=os.path.join(HERE, "base_counties.json"))
    a = ap.parse_args(); bx.CACHE = a.cache
    zp = (lambda t: os.path.join(a.zips, t + ".zip")) if a.zips else (lambda t: bx.fetch(URL.format(t=t)))
    g2, yrs = read(zp("CAGDP2"), "CAGDP2", {"1"}); g9, _ = read(zp("CAGDP9"), "CAGDP9", {"1"}); c4, _ = read(zp("CAINC4"), "CAINC4", {"10", "20"})
    Y = yrs[-1]; P = str(int(Y) - 1)
    prev = json.load(open(a.prev)); PF = prev["fields"]; rows = prev["rows"]; combos = prev["notes"]["combos"]
    pv = lambda c, f: rows[c][PF.index(f)]
    # each county's price parity, from the previous file (100 x pi / rpi there)
    pif = next(f for f in PF if f.startswith("pi") and f[2:].isdigit() and int(f[2:]) > int(B))
    rpf = next(f for f in PF if f.startswith("rpi"))
    rpp = {c: 100.0 * pv(c, pif) / pv(c, rpf) if pv(c, rpf) else None for c in rows}
    member_of = {m: cb for cb, ms in combos.items() for m in ms}
    tot = lambda ms, f: sum(pv(m, f) for m in ms)

    def raw(t, key, line, y):
        """BEA value for a county or its combined area (split), with the early-year rules; (value, split?)."""
        cb = member_of.get(key)
        if cb:
            v = t.get((cb, line), {}).get(y)
            if v is None:
                return None, True
            ms = combos[cb]; f = "wages25" if t is not c4 else "pop"
            sh = pv(key, f) / tot(ms, f) if tot(ms, f) else 1.0 / len(ms)
            return v * sh, True
        v = t.get((key, line), {}).get(y)
        if v is not None:
            return v, False
        for par, kids in SPLIT_PARENT.items():
            if key in kids:
                pvv = t.get((par, line), {}).get(y)
                first = next(yy for yy in yrs if all(t.get((k, line), {}).get(yy) is not None for k in kids))
                ks = sum(t[(k, line)][first] for k in kids)
                return (pvv * t[(key, line)][first] / ks if pvv is not None and ks else None), True
        st = key[:2] + "000"; latest = t.get((key, line), {}).get(Y)
        s0, s1 = t.get((st, line), {}).get(y), t.get((st, line), {}).get(Y)
        if latest is not None and s0 and s1:
            return latest * s0 / s1, True   # Connecticut's planning regions before BEA has them
        return None, False

    def val(t, key, line, y, div=1.0):
        v, split = raw(t, key, line, y)
        if v is None:
            return None
        if div != 1.0 and not split:   # thousands to millions, exact halves to even (as v1)
            return float((Decimal(repr(v)) / Decimal(repr(div))).quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN))
        v /= div
        return round(v, 1) if split or div != 1.0 else v

    F = ["gdp", "pi"] + KEEP + [f"rgdp{B}", f"rgdp{P}", f"rgdp{Y}", f"pi{B}", f"pi{Y}", f"pop{Y}", f"rpi{Y}"]
    out_rows, missing = {}, {}
    for c in rows:
        r = {"gdp": val(g2, c, "1", Y, 1000.0), "pi": val(c4, c, "10", Y, 1000.0)}
        r |= {k: pv(c, k) for k in KEEP}
        for y in (B, P, Y):
            r[f"rgdp{y}"] = val(g9, c, "1", y)
        r[f"pi{B}"] = val(c4, c, "10", B); r[f"pi{Y}"] = val(c4, c, "10", Y); r[f"pop{Y}"] = val(c4, c, "20", Y)
        r[f"rpi{Y}"] = round(r[f"pi{Y}"] / (rpp[c] / 100.0), 1) if r[f"pi{Y}"] is not None and rpp[c] else (0.0 if r[f"pi{Y}"] == 0 else None)
        for k, v in r.items():
            if v is None:
                missing.setdefault(k, []).append(c); r[k] = 0.0
        out_rows[c] = [r[k] for k in F]
    lab = {"gdp": f"GDP, current $ millions (BEA, {Y})", "pi": f"Personal income, $ millions (BEA, {Y})",
           f"rgdp{B}": f"Real GDP {B}, thousands of chained 2017 $ (BEA CAGDP9)", f"rgdp{P}": f"Real GDP {P}, thousands of chained 2017 $",
           f"rgdp{Y}": f"Real GDP {Y}, thousands of chained 2017 $", f"pi{B}": f"Personal income {B}, $ thousands (BEA CAINC4)",
           f"pi{Y}": f"Personal income {Y}, $ thousands", f"pop{Y}": f"Population {Y} (BEA CAINC4, Census midyear)",
           f"rpi{Y}": f"Real personal income {Y}, $ thousands at national prices (personal income ÷ regional price parity 2024 of the metro area or the state’s nonmetropolitan portion)"}
    labels = {k: lab.get(k, prev["field_labels"].get(k, k)) for k in F}
    doc = {k: v for k, v in prev.items() if k not in ("rows", "fields", "field_labels", "growth_note")}
    doc |= {"fields": F, "field_labels": labels, "rows": out_rows,
            "growth_note": f"Growth: jobs and wages from QCEW (2019, 2024, 2025), real GDP from BEA county GDP in chained 2017 dollars "
                           f"({B}, {P}, {Y}), personal income from BEA ({B}, {Y}; nominal). Real income: BEA regional price parities 2024 "
                           f"(all items; {Y} parities not yet published) for metropolitan statistical areas, and for each state’s nonmetropolitan "
                           f"portion for counties in micropolitan areas or outside CBSAs. Virginia’s combined BEA areas are split by the base "
                           f"file’s county shares (GDP by 2025 covered wages, income by population)."}
    doc["notes"] = dict(prev["notes"]); doc["notes"]["bea_year"] = Y
    doc["notes"]["bea_combos"] = "BEA combines some Virginia independent cities with counties, and Kalawao with Maui. GDP is split by QCEW wages, personal income by population."
    json.dump(doc, open(a.out, "w"), separators=(",", ":"), ensure_ascii=False)
    print(f"base counties: {len(out_rows)} rows, BEA year {Y} (growth {B}, {P}); missing values (set to 0): "
          f"{ {k: (len(v), v[:6]) for k, v in missing.items()} }")
    us = lambda f: sum(v[F.index(f)] for v in out_rows.values())
    print(f"  US: GDP {Y} ${us('gdp') / 1e6:.3f}T, personal income ${us('pi') / 1e6:.3f}T; real GDP {P}-{Y} {us(f'rgdp{Y}') / us(f'rgdp{P}') - 1:+.2%}, "
          f"{B}-{Y} {us(f'rgdp{Y}') / us(f'rgdp{B}') - 1:+.2%}; personal income {B}-{Y} {us(f'pi{Y}') / us(f'pi{B}') - 1:+.2%}")


if __name__ == "__main__":
    main()
