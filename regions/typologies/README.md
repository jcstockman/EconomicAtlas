# Typologies (production build)

The reviewed typologies (prototypes and review record: `regions/pilot/typologies/`; plan:
`docs/specs/typologies-integration.md`). Release A puts the business centres and employment districts in the Metro
Viewer and moves jobs reported at payroll addresses everywhere the atlas counts jobs.

Run order (`make typologies CACHE=...`, before `make keys`):

1. `fetch_ccd.py` (once, `--fetch`): NCES Common Core of Data 2023 schools and school districts (Urban Institute
   Education Data Portal API) into the cache.
2. `payroll_adjust.py`: school-district and college-system offices, home-care agencies and payroll or staffing firms
   that report staff at one address; the jobs above the tract's own share go to where they are worked (a district's
   schools by teachers, a college system's campuses, a nearby campus, or the county by residents or jobs). Writes
   `out/payroll_sources.csv` and three cache files: the full move (`typ_payroll_delta.pkl`, read by the allocation keys
   and jobs-housing), the removals alone (`typ_payroll_removed.pkl`, read by the cluster builds: moved-in jobs are
   worked across homes and schools, not in a cluster) and the earnings bands moved with the jobs
   (`typ_payroll_bands.pkl`, for the pay index).
3. `regions/metros/build_job_centres.py`: the dense centres, on Gazetteer land, less the payroll removals.
4. `employment_districts.py`, `add_centres.py`, `centre_features.py`, `classify_centres.py`.
5. Names: `names.csv` is the curated record. After a rebuild that re-numbers items, `carry_names.py --prev
   releases/<v>` carries names by job overlap; `naming_briefs.py` and an agent pass (`naming/INSTRUCTIONS.md`) or hand
   fixes (`naming/<pass>/hand_fixes.csv`), merged by `apply_names.py`, name the rest. Dense centres keep their curated
   names in `regions/metros/job_centre_names.csv` (by top tract; `carry_centre_names.py` carries them when a centre's
   top tract changes).
6. `check_typologies.py`: payroll moves balance, every item named and unique in its metro, one CBD per metro, types
   valid, no tract in two clusters, no birthplace, vote or religion field read (race and ethnicity may be used since 2026-12-19).
7. `regions/atlas/build_map_layers.py --typologies-only` writes the centres and districts into the Metro Viewer's
   per-metro layer files (`layer_features.py`).

Release B (`make types CACHE=...`, after `make atlas`; the nine-class settlement type is built inside `make atlas`):

8. `settlement_v2.py`: the nine-class settlement type, called by `regions/atlas/build_indicators.py` (`refine()`), which
   writes `settlement2_type` at every level and the `settlement` block of `indicators.json`; run alone it writes
   `out/settlement_v2_tracts.csv` for review. The six-class type stays the one the other builds use.
9. `jobs_housing.py` (LODES 8 OD 2024, payroll-adjusted jobs), `neighbourhood_types.py` (ACS 2020-2024 housing age,
   building type, ages, seasonal homes; the one typology built from context measures), `local_momentum.py` (LODES WAC
   2019 and 2024) and `momentum_types.py` (pillar momentum by county and CBSA: the reference for the Economic Base
   grade, which the viewer computes at every level from the summed pillar jobs).
10. `build_types_json.py`: `out/types.json`, published as `data/places/types.json` (neighbourhood type, jobs-housing
    role and self-containment grade, local momentum grade and driver).
11. `check_typologies.py --types`: every community area typed, every sub-district graded, nine settlement classes.

Releases are frozen in `releases/<v>/` (names and memberships), as the geography is: `releases/review/` is the state
the review page showed (round 7c), `releases/A/` the first atlas release, `releases/B/` the second.

Set `TYP_NOPAYROLL=1` to build without the payroll move.
