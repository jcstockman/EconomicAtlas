# Typologies into the atlas: integration plan

Drafted 2026-12-18 after seven review rounds on the typology review page
(https://claude.ai/artifact/WJbp8p4fDRHeZ2DvEXpTtT; prototypes in `regions/pilot/typologies/`, see its README).
Owner's request: "Plan atlas integration". Nothing here is built yet; the open decisions are at the end.

## What goes in

| Typology | Unit | Where it shows | Source |
|---|---|---|---|
| Business centres: function x position, size grade | 973 centres (490 dense + 483 local) | Metro Viewer map layer "Business centres" (replaces the untyped one), click panel, legend | LODES 8 WAC 2024, payroll-adjusted |
| Employment districts: 11 types in 3 families, size grade | 1,518 districts | New Metro Viewer map layer "Employment districts", click panel, legend | LODES 8 WAC 2024, payroll-adjusted |
| Settlement type, draft 4 (9 classes) | tract → community, sub-district, district | Metro Viewer "Settlement type" shade and area panels (replaces the 6-class type) | ACS density, LODES, 2020 urban areas |
| Neighbourhood type (15 eras and forms) | community area | Metro Viewer shade "Neighbourhood type", community panel | ACS 2020-24 housing, ages, seasonal homes |
| Jobs-housing role + self-containment grade | community, sub-district, district | Metro Viewer shades "Jobs-housing role", "Work inside the area", area panels | LODES 8 OD 2024, payroll-adjusted jobs |
| Local momentum: 7 grades + driver | community, sub-district | Metro Viewer shade "Job momentum 2019-24", area panels | LODES 8 WAC 2019 and 2024 |
| Metro momentum: 7 grades + driver | metro and micro area, county | Economic Base view, next to the growth pattern | QCEW 2019 and 2025 pillar jobs |

Rules kept: no typology reads birthplace, vote or religion fields (checked by script); since 2026-12-19 typologies may use race and ethnicity (owner's rule; none does yet). The
neighbourhood type is the one typology built from census context measures; that is recorded as an exception to the
rule that context measures stay out of typologies.

## Stages

### 1. Production build (`regions/typologies/`)
- Move the prototype scripts out of `regions/pilot/typologies/` into `regions/typologies/`, with the scratchpad paths
  replaced by `--cache` (centre_features.py still hard-codes them) and one entry point, `build_typologies.py`, running
  in order: fetch_ccd → payroll_adjust → employment_districts → add_centres → centre_features → classify_centres →
  jobs_housing → neighbourhood_types → settlement_v2 → local_momentum → momentum_types.
- Names: `regions/typologies/names.csv` becomes the curated record (from `out/naming/names_all.csv`); later rebuilds
  carry names by job overlap (`carry_names.py`) and list unnamed items for a naming pass instead of shipping
  automatic names.
- Outputs frozen per release like the geography (`regions/typologies/releases/1.0/`), with a VERSION file.
- `check_typologies.py`: payroll moves sum to zero; every centre and district named, names unique per metro; every
  community area typed once per typology; no race, ethnicity, birthplace, vote or religion column read (grep of the
  scripts' inputs); counts within 5% of the last release unless the release notes say why.
- Makefile target `typologies`, after the geography and indicators and before `app`.

### 2. The live centres' river land (fix before the layer changes)
The 490 dense centres (`regions/metros/build_job_centres.py`) still measure density on boundary-file land that counts
rivers and lakes. Switching to Gazetteer land makes 104 more tracts (603k jobs) qualify, so some centres grow and a
few new ones appear. Rebuild them, carry their curated names, name the new ones, then rerun stage 1 on top.

### 3. App data
- Per-metro layer files (`regions/atlas/build_map_layers.py` → `data/layers/<cbsa>.json`): centres get function,
  position, size grade and kind (dense or local); a new `districts` collection holds employment-district outlines with
  type, family and size grade; outlines simplified as now.
- Community files (`build_community_files.py`) and the indicator tables (`build_indicators.py`): new categorical fields
  `settle2`, `hood`, `jh_role`, `jh_self`, `mom_grade`, `mom_driver` at the levels each exists, with label lists the way
  `settlement` has them now.
- Economic Base files: `mom_grade` and `mom_driver` for metros, micro areas and counties.
- `measures.yaml` and the registry: one entry per typology with method, sources and checks; `sources.csv` gains NCES CCD
  2023 (Urban Institute Education Data Portal), IPEDS HD/EFFY 2024 and LODES OD 2024.

### 4. Metro Viewer
- Map detail menu, Economy group: "Business centres" coloured by function (dense solid, local dashed) and
  "Employment districts" coloured by type; legends list only the classes present; clicking either opens a panel
  (jobs, size grade, sector bars, payroll note where jobs were moved).
- Shade menu, a "Types" group: Settlement type, Neighbourhood type, Jobs-housing role, Work inside the area,
  Job momentum 2019-24, each with a categorical legend and counts, falling back as settlement does now where a level
  has no value.
- Area panels: a "Types" block listing each typology for the area, with one-line definitions.
- About page: a Typologies section (methods, payroll adjustment, the neighbourhood-type exception).

### 5. Pillar view
Economic Base gets "Momentum 2019-25" as a second categorical colour-by beside the growth pattern, with the driver in
the panel.

### 6. Release
check-app, the page tests (new ones for both layers, each shade and the momentum colour-by, desktop and phone), publish
as one atlas version, update layers.md, the community-areas spec and the summary doc, commit, then squash-merge on
request.

## Decisions (owner, 2026-12-18)
1. **Payroll adjustment: everywhere.** The atlas's community-level LODES job counts, and the QCEW jobs and modelled pay
   and output shared by them, use the moved jobs too, so numbers and types agree. This changes published job counts in
   7,075 of 13,687 community areas (by 5% or more in 2,839). Added to stage 3: `build_community_files.py` (and the
   sub-district and district sums that read the same LODES counts) take `typ_payroll_delta`; the indicator checks
   compare county totals before and after (unchanged except where a school district's schools cross a county line).
2. **Momentum: both.** Economic Base shows Momentum 2019-25 beside the growth pattern.
3. **Settlement type: replace in the viewer.** The Metro Viewer's settlement shade, legend and panels use the 9 classes;
   the 6-class type stays inside the geography build, Outcomes and Mobility until the next geography release.
4. **Two releases.** Release A: stages 1-4 for business centres (with the river-land fix) and employment districts, plus
   the payroll adjustment of community job counts. Release B: the settlement, neighbourhood, jobs-housing and local
   momentum shades, and Economic Base momentum.

## Release A built (2026-12-18)
Stages 1-4 for the business centres and employment districts, and the payroll adjustment everywhere: see layers.md,
"Typologies release A". check-app 33/33; page tests 61/61 at 1440 and 390 px (two new). Published as atlas v284-v285 (2026-12-18; 234 changed files, 78.5 MB, in two parts).

## Release B built (2026-12-18)
- Settlement type, nine classes: `regions/typologies/settlement_v2.py`, applied inside `build_indicators.py` (new
  `settlement2_type` column at every level; `indicators.json`'s `settlement` block and the community files now carry the
  nine classes; the six-class `settlement_type` and `share_settle_*` stay for the other builds). In the covered metros:
  399 satellite towns; tracts urban 12,431, compact single-family 3,902, dense suburb 7,668, mid-density suburb 10,527,
  suburb 10,183, satellite town 2,241, exurb 5,923, rural 2,428.
- Neighbourhood type (13,736 community areas), jobs-housing role and self-containment grade (13,735 community areas,
  2,158 sub-districts, 612 districts), local momentum (13,736 community areas, 2,158 sub-districts): `make types`,
  `data/places/types.json` (2.0 MB, loaded when a Types shade or an area profile first needs it). The self-containment
  grades use fixed cut-offs by level (districts 40/32/24%, sub-districts 22/15/10%, community areas 8/4/3%) rather than
  the review page's quartiles, so a grade does not move when other areas change.
- Metro Viewer: a "Types" group in Shade by (Neighbourhood type, Jobs-housing role, Work inside the area, Job momentum
  2019-24), each enabled at the levels it is built for and falling back to settlement type elsewhere; categorical
  legends with counts and rules; a types list in every area profile.
- Economic Base: "Job momentum 2019-25" colour-by, computed in the viewer at every level from the pillar momentum file
  (the ten scored pillars' jobs, QCEW 2019 and 2025), with a grade table in the side panel and the grade, change and
  driver in the area profile; `momentum_types.py` is the reference (Dallas County: in step, +8.2%, in both).
- Correction to the plan: the growth pattern is in Prosperity (Outcomes), not Economic Base. Momentum is in Economic
  Base as decided, and its description points to the growth pattern.
- Checks: `check_typologies.py --types` ok; indicator checks ok; check-app 33/33; page tests 68/68 at 1440 and 390 px
  (seven new: each Types shade, the nine settlement classes, Economic Base momentum at CBSA and county level).
- Fix carried in: release A's published community-area and sub-district QCEW figures had been built from an earlier run
  of the allocation keys than the committed `keys_communities.csv` and `keys_subareas.csv`. The rebuild for the nine
  settlement classes brings them in line: 7,087 community areas change (median 0.9%, 95th percentile 8.8%, largest
  27.6%, Downtown Brooklyn & DUMBO (North) 93,246 to 102,351 jobs); totals unchanged; indicator checks pass.
- Frozen in `regions/typologies/releases/B/`. Published as atlas v286-v287 (2026-12-18; 119 changed files, 46 MB, in two parts).
