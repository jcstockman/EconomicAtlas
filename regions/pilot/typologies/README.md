# Typology exploration (2026-12-18)

Prototypes the owner asked for: business centres typed by function and position, a lower-density layer of employment
districts, jobs-housing roles of districts and sub-districts, neighbourhood types of community areas, momentum-based growth
types, and settlement-type review cases. Nothing here feeds the atlas yet.

Run in this order (`--cache` is the build cache):
- `centre_features.py` -> `out/centre_features.csv`; `classify_centres.py` -> `out/centre_types.csv`
- `employment_districts.py` -> `out/employment_districts.csv`, `out/employment_district_tracts.csv`
- `jobs_housing.py` -> `out/jobs_housing_districts.csv`, `out/jobs_housing_subdistricts.csv`
- `neighbourhood_types.py` -> `out/neighbourhood_types.csv` (no race, ethnicity, birthplace, vote or religion field is read)
- `momentum_types.py` -> `out/momentum_types_counties.csv`, `out/momentum_types_cbsas.csv`
- `settlement_review.py` -> `out/settlement_review.csv` (after `neighbourhood_types.py`)
- `review_geo.py --out review` and `review_data.py review` -> the review page's `geo.json`, `data.json`, `hoods.json`

Review page: `review/index.html`, a private artifact with a notes store (collection `notes`; one document per item, and
`tab-<tab>` for notes on a typology as a whole). Each script's docstring gives its rules and thresholds.
