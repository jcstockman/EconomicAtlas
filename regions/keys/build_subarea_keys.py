"""Allocation keys for the subareas inside county pieces (docs/specs/allocation-keys.md, Subareas).

Subareas (regions/pieces/subareas.geojson, crosswalk_tract_subarea.csv) cut each county piece along 2020 PUMA lines; each
is a set of whole 2020 tracts. ACS and population figures are summed from tracts exactly (build_indicators.py), but
QCEW and BEA figures exist only for counties and, through the keys, for pieces. This script computes the same keys as
build_keys.py one level down, with subareas as the areas, so a piece's figure can be shared among its subareas exactly
as a county's is shared among its pieces:
  workplace   LODES WAC jobs (all, private, by sector), wage-weighted jobs (pay index from the earnings bands,
              calibrated to each county's QCEW pay), ACS-calibrated federal and state government jobs, ZIP Code
              Business Patterns establishments
  residence   ACS 5-year tract aggregates (income, transfers, population, rent and home value), withheld aggregates
              imputed within each area as in build_keys.py
Writes keys_subareas.csv next to this script: subarea_id, piece_id, key_id, value (shares are taken within each piece
by the users of the file). Every subarea of every piece is listed, also in counties kept whole as one piece.
usage: python3 build_subarea_keys.py --cache DIR
"""
import argparse, collections, csv, io, os

import build_keys as bk

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "..", "pieces")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bk.bx.CACHE = a.cache; bk.bx.fix_hash_seed()
    sub_of, piece_of_sub = {}, {}
    for r in csv.DictReader(open(os.path.join(P, "crosswalk_tract_subarea.csv"))):
        sub_of[r["tract_geoid"]] = r["subarea_id"]; piece_of_sub[r["subarea_id"]] = r["piece_id"]
    counties = sorted({s[:5] for s in piece_of_sub})
    keys = collections.defaultdict(collections.Counter)
    lk, bands = bk.lodes_keys(sub_of)
    for k, d in lk.items():
        keys[k].update(d)
    pay = {}
    for c in counties:
        q = [r for r in csv.DictReader(io.StringIO(open(bk.bx.fetch(bk.QCEW.format(fips=c), f"qcew_2024_a_{c}.csv")).read()))
             if r["own_code"] == "0" and r["industry_code"] == "10"]
        pay[c] = float(q[0]["avg_annual_pay"]) / 12
    index, _ = bk.pay_index(bands, {s: s[:5] for s in bands}, pay)
    for k, d in bk.wage_keys(keys, index).items():
        keys[k].update(d)
    for k, d in bk.gov_keys({c: {c} for c in counties}, lambda b: sub_of.get(b[:11])).items():
        keys[k] = collections.Counter(d)
    ek, _ = bk.zbp_keys(sub_of)
    for k, d in ek.items():
        keys[k].update(d)
    rk, _, _ = bk.acs_keys(sub_of)
    for k, d in rk.items():
        keys[k].update(d)
    rows = [{"subarea_id": s, "piece_id": piece_of_sub[s], "key_id": k, "value": round(keys[k][s], 4)}
            for k in sorted(keys) for s in sorted(piece_of_sub)]
    out = os.path.join(HERE, "keys_subareas.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"keys_subareas.csv: {len(piece_of_sub)} subareas in {len(set(piece_of_sub.values()))} pieces, {len(keys)} keys")


if __name__ == "__main__":
    main()
