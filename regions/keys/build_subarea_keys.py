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
by the users of the file). From release 3.0 the subareas are sub-districts, which can span units: a sub-district has a
row per unit it covers (its part in that unit), so users add a sub-district's parts. Every subarea of every piece is listed, also in counties kept whole as one piece.
usage: python3 build_subarea_keys.py --cache DIR
"""
import argparse, collections, csv, io, os

import build_keys as bk

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "..", "pieces")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bk.bx.CACHE = a.cache; bk.bx.fix_hash_seed()
    # an area is a subarea's part in one unit: a 3.0 sub-district can span units (a group of small counties), and each
    # part's keys are shares of its own unit's figure
    sub_of, piece_of_sub, sa_of = {}, {}, {}
    for r in csv.DictReader(open(os.path.join(P, "crosswalk_tract_subarea.csv"))):
        k = r["subarea_id"] + "|" + r["piece_id"]
        sub_of[r["tract_geoid"]] = k; piece_of_sub[k] = r["piece_id"]; sa_of[k] = r["subarea_id"]
    counties = sorted({u[:5] for u in piece_of_sub.values()})
    keys = collections.defaultdict(collections.Counter)
    lk, bands = bk.lodes_keys(sub_of)
    for k, d in lk.items():
        keys[k].update(d)
    pay = {}
    for c in counties:
        q = [r for r in csv.DictReader(io.StringIO(open(bk.bx.fetch(bk.QCEW.format(fips=c), f"qcew_2024_a_{c}.csv")).read()))
             if r["own_code"] == "0" and r["industry_code"] == "10"]
        pay[c] = float(q[0]["avg_annual_pay"]) / 12
    index, _ = bk.pay_index(bands, {s: piece_of_sub[s][:5] for s in bands}, pay)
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
    rows = [{"subarea_id": sa_of[s], "piece_id": piece_of_sub[s], "key_id": k, "value": round(keys[k][s], 4)}
            for k in sorted(keys) for s in sorted(piece_of_sub)]
    out = os.path.join(HERE, "keys_subareas.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"keys_subareas.csv: {len(set(sa_of.values()))} subareas ({len(piece_of_sub)} unit parts) in {len(set(piece_of_sub.values()))} units, {len(keys)} keys")


if __name__ == "__main__":
    main()
