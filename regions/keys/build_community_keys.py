"""Allocation keys for the community areas (docs/specs/allocation-keys.md, Community areas; geography release 1.9).

Community areas (regions/pieces/community_areas.geojson, crosswalk_tract_community.csv) are sets of whole 2020 tracts inside
one subarea or, where a unit has no subareas, one atlas unit (their parent). ACS and population figures are summed from
tracts exactly (build_indicators.py); QCEW and BEA figures exist only for counties and, through the keys, for units and
subareas. This script computes the keys of build_keys.py once more, with community areas as the areas, so a parent's
figure can be shared among its community areas as a county's is shared among its pieces:
  workplace   LODES 8 WAC jobs (all, private, by NAICS sector): counted directly from the census blocks in the area;
              wage-weighted jobs (jobs x pay index from the LODES earnings bands, the open top band calibrated to each
              county's QCEW 2024 average pay: the BLS annual single file); ACS-calibrated federal and state government
              jobs; ZIP Code Business Patterns establishments
  residence   ACS 5-year tract aggregates (income, transfers, population, rent and home value), withheld aggregates
              imputed within each area as in build_keys.py
Jobs are direct counts. Figures shared down by the other keys (wages, output, establishments) are modelled: the atlas
marks them experimental.
Writes keys_communities.csv next to this script, one row per community area: community_id, parent_id, county_fips, then a
column per key (values; shares are taken within each parent by the users of the file).
usage: python3 build_community_keys.py --cache DIR
"""
import argparse, collections, csv, io, os, zipfile

import build_keys as bk

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "..", "pieces")
SINGLEFILE = "https://data.bls.gov/cew/data/files/2024/csv/2024_annual_singlefile.zip"


def county_pay(counties):
    """QCEW 2024 average monthly pay, all industries, all ownerships, by county"""
    pay = {}
    with zipfile.ZipFile(bk.bx.fetch(SINGLEFILE, "2024_annual_singlefile.zip")) as z:
        with z.open(z.namelist()[0]) as fh:
            for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin-1")):
                if r["area_fips"] in counties and r["own_code"] == "0" and r["industry_code"] == "10":
                    pay[r["area_fips"]] = float(r["avg_annual_pay"]) / 12
    return pay


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True)
    a = ap.parse_args(); bk.bx.CACHE = a.cache; bk.bx.fix_hash_seed()
    com_of, parent, county = {}, {}, {}
    for r in csv.DictReader(open(os.path.join(P, "crosswalk_tract_community.csv"))):
        com_of[r["tract_geoid"]] = r["community_id"]; parent[r["community_id"]] = r["parent_id"]
        county[r["community_id"]] = r["unit_id"][:5]   # 3.0 IDs start with the sub-district; areas never cross a county
    counties = set(county.values())
    keys = collections.defaultdict(collections.Counter)
    lk, bands = bk.lodes_keys(com_of)
    for k, d in lk.items():
        keys[k].update(d)
    pay = county_pay(counties)
    miss = sorted(counties - set(pay))
    assert not miss, f"no QCEW pay for {miss[:5]}"
    bands = {k: v for k, v in bands.items() if sum(v)}
    index, _ = bk.pay_index(bands, {k: county[k] for k in bands}, pay)
    index = collections.defaultdict(lambda: 1.0, index)   # an area without LODES jobs: index 1 (it has no jobs to weight)
    for k, d in bk.wage_keys(keys, index).items():
        keys[k].update(d)
    for k, d in bk.gov_keys({c: {c} for c in counties}, lambda b: com_of.get(b[:11])).items():
        keys[k] = collections.Counter(d)
    ek, _ = bk.zbp_keys(com_of)
    for k, d in ek.items():
        keys[k].update(d)
    rk, _, _ = bk.acs_keys(com_of)
    for k, d in rk.items():
        keys[k].update(d)
    kk = sorted(keys)
    out = os.path.join(HERE, "keys_communities.csv")
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["community_id", "parent_id", "county_fips"] + kk)
        for c in sorted(parent):
            w.writerow([c, parent[c], county[c]] + [round(keys[k][c], 2) for k in kk])
    print(f"keys_communities.csv: {len(parent)} community areas in {len(set(parent.values()))} parents, {len(kk)} keys")


if __name__ == "__main__":
    main()
