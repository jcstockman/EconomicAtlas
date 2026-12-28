# New York CSA: outer areas (draft, 2026-12-27)

The CSA's four outer members drafted as areas of their own (docs/specs/csa-integration.md).

- `outer_inputs.py --cache DIR`: tract inputs for Mercer, Ulster, Sullivan and Pike (TIGERweb 2020 blocks, block
  assignment towns and places, a draft 2025 estimate, LODES 2024 jobs, land, points, touching tracts) ->
  `outer_tracts.csv`, `outer_adjacency.csv`.
- `draft.py`: community areas (towns of 12-50k whole, Trenton and Hamilton split, small towns grouped), sub-districts,
  districts, names -> `draft_tracts.csv`, `draft_areas.csv`.
- `build_page.py --cache DIR --app APPDIR`: the review page's data (`page/csa_ny.json`); `page/index.html` is the review
  page, https://claude.ai/artifact/1g5wTdrQoaiaibAdkZ1oxv (notes in its `notes` collection).
