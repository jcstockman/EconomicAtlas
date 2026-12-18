# Typology exploration (2026-12-18)

Prototypes the owner asked for: business centres typed by function and position, a lower-density layer of employment
districts, jobs-housing roles of districts and sub-districts, neighbourhood types of community areas, momentum-based growth
types, and settlement-type review cases. Nothing here feeds the atlas yet.

Run in this order (`--cache` is the build cache):
- `add_centres.py` -> `out/centres_added.csv` (round 2: local centres at lower thresholds by metro size; after `employment_districts.py`)
- `centre_features.py` -> `out/centre_features.csv`; `classify_centres.py` -> `out/centre_types.csv`
- `employment_districts.py` -> `out/employment_districts.csv`, `out/employment_district_tracts.csv`
- `jobs_housing.py` -> `out/jobs_housing_districts.csv`, `out/jobs_housing_subdistricts.csv`, `out/jobs_housing_communities.csv`
- `neighbourhood_types.py` -> `out/neighbourhood_types.csv` (no race, ethnicity, birthplace, vote or religion field is read)
- `momentum_types.py` -> `out/momentum_types_counties.csv`, `out/momentum_types_cbsas.csv`
- `settlement_review.py` -> `out/settlement_review.csv` (after `neighbourhood_types.py`)
- `settlement_v2.py` -> `out/settlement_v2_tracts.csv`, `out/settlement_v2_changes.csv` (round 2: satellite towns; dense single-family tracts to dense suburb)
- `review_geo.py --out review`, `review_data.py review` and `review_comm.py APP_DIR review` -> the review page's `geo.json`, `data.json`, `hoods.json`, `comm/<cbsa>.json`

Round 2 (2026-12-18) follows the owner's notes: more satellite job centres at lower thresholds, jobs-housing at a more local level, a satellite-town class and a dense-suburb fix for dense single-family areas.

Review page: `review/index.html`, a private artifact with a notes store (collection `notes`; one document per item, and
`tab-<tab>` for notes on a typology as a whole). Each script's docstring gives its rules and thresholds.
