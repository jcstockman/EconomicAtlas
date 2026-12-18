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
- `local_momentum.py` -> `out/local_momentum_communities.csv`, `out/local_momentum_subdistricts.csv` (LODES 8 jobs 2019 against 2024 by community area and sub-district; the owner's note asking for momentum at smaller units)
- `settlement_v2.py` -> `out/settlement_v2_tracts.csv`, `out/settlement_v2_changes.csv` (round 2: satellite towns; dense single-family tracts to dense suburb)
- `review_geo.py --out review`, `review_data.py review` and `review_comm.py APP_DIR review` -> the review page's `geo.json`, `data.json`, `hoods.json`, `comm/<cbsa>.json`

Round 2 (2026-12-18) follows the owner's notes: more satellite job centres at lower thresholds, jobs-housing at a more local level, a satellite-town class and a dense-suburb fix for dense single-family areas.

Review page: `review/index.html`, a private artifact with a notes store (collection `notes`; one document per item, and
`tab-<tab>` for notes on a typology as a whole). Each script's docstring gives its rules and thresholds.

## Naming and review pass (2026-12-18)

`naming_briefs.py` wrote five briefs (`out/naming/brief_<k>.txt`, metros balanced by items); five agents followed
`out/naming/INSTRUCTIONS.md` and wrote `out/naming/names_<k>.csv`; `apply_names.py` merged and checked them
(`out/naming/names_all.csv`: all 536 local centres and 494 employment districts named, names unique within their metro,
40 characters or fewer). Rules changed from their findings: school-district offices (education 30%+ with no campus or
hospital land) are a reporting flag (`classify_centres.py`); a university with hospital land is eds & meds; position bands
scale with metro size; six small metros' CBD anchors moved to their downtowns (`centre_features.py`); satellite towns are
built-up tracts in a Census urban area of their own (`settlement_v2.py`, which replaced the 8 km detached-part rule).
Reviewers' type corrections that name a valid class are applied on the review page (`review_data.py`).
Open from the reviews: overlapping local and curated centres to merge; large job sites with no item (Kennedy Space Center,
the Tahoe Reno Industrial Center, Port Hueneme); single-company campuses still typed Office or Manufacturing; the same
river-land understatement in the live atlas's 490 dense centres.

## Round 7: employment districts, more types and lower thresholds (2026-12-18)

Owner's note (Madison): "Additional types and/or lower thresholds on employment districts".
- Thresholds: tracts need 300+ jobs (was 500) and 40%+ industrial jobs (was 50%); districts need 2,500 / 4,000 / 6,000 jobs
  by metro size (was 4,000 / 6,000 / 8,000).
- Three families that never merge: airport tracts (own districts, so O'Hare no longer swallows Elk Grove Village),
  industrial, and new workplace districts (1.5x more jobs than residents, below local-centre density).
- New types: Utilities & energy; Business park, Medical campus, Institutional, Retail & services, Mixed employment.
- Result: 1,507 districts (85 airport, 819 industrial, 603 workplace), 23.4M jobs, in all 111 metros (was 494, 10.8M).
  Madison: 9 (was 2), incl. Epic's Verona campus as a business park. Local centres: 515 (was 536).
- `carry_names.py` carries round-4 names to the renumbered items by job overlap (L 509/515, E 418/1,507); the rest
  are automatic. Round-4 type corrections now apply only to industrial districts.
- Thresholds can be overridden with ED_* environment variables for tests.

### Round 7 naming pass (2026-12-18)
- `naming_briefs_r7.py` → `out/naming/r7/brief_1..5.txt` (the 1,089 districts left with automatic names), five agents
  per `out/naming/r7/INSTRUCTIONS.md` → `names_1..5.csv`; `apply_names_r7.py` checks (one row per id, 40 characters,
  no compass suffix, unique in the metro, type within the district's family) and merges into `out/naming/names_all.csv`.
- `out/naming/r7/hand_fixes.csv`: 18 airport names moved (carried round-4 airport names had landed on the industrial
  areas beside the new airport districts) and the six local centres the carry left unmatched.
- 13 type flags; five suggest a type from another family (JAX and MCO airports, IBM Armonk, Westfield Montgomery,
  Georgesville Road), shown as "type?" because a family change needs a rule change.
- Reviewers' recurring findings: school-district, county and HQ payroll addresses (e.g. Walmart Home Office, Lowe's,
  Ford World HQ, Round Rock and Mansfield ISDs) and home-care agencies inflate institutional, health and office
  districts; some airport tracts are not in any district (San Antonio, Huntsville and Springfield airport land sits
  in industrial districts) because their districts fell under the size minimum.

## Round 7b: type rules and payroll addresses (2026-12-18)

Owner: "Update type rules as needed; where possible and/or high-impact attempt to distribute jobs from payroll addresses".
- `payroll_adjust.py` (run first): school-district or college-system offices, home-care agencies and payroll or staffing
  firms that report staff at one address; the jobs above the tract's own share move within the county (by residents for
  schools and home care, by jobs for staffing). 425 addresses, 2.0M jobs (297 education offices 1.54M, e.g. Clark County,
  Fairfax, Miami-Dade, Broward, Dallas and Houston ISDs; 100 home-care agencies 0.38M, mostly New York's; 28 staffing firms
  0.10M). Universities are protected by IPEDS: no research or medical institution within 3 km, and the education jobs
  must exceed 1.5 per student at institutions within 1.5 km. Headquarters and public administration stay as reported.
  `typ_common.adjusted()` / `payroll_delta()` apply it in employment_districts.py, add_centres.py, centre_features.py
  and jobs_housing.py (jobs only); local momentum still uses the reported addresses. TYP_NOPAYROLL=1 turns it off.
- Type rules: airport tracts (30%+ or 10+ km2 of airport land) form districts at any job density and need only 1,000
  jobs (JAX, MCO, San Antonio, Kansas City and Pittsburgh airports now their own districts); 20%+ airport land makes any
  district an Airport; an industrial-family district under 30% industrial, or with more retail than industrial, takes a
  workplace type (IBM Armonk → Business park, Westfield Montgomery → Retail & services, Georgesville Road → Mixed
  employment); new Corporate campus type (management of companies 25%+: Walmart Home Office, Costco, Lowe's, General Mills).
- Result: 1,517 districts (128 airport), 23.4M jobs; 483 local centres (was 515: some lost their payroll jobs).
- CBD fixes in centre_features.py are now keyed by tract, so renumbered local centres keep them.
- Names: carried by job overlap (`carry_names.py round7`, then `round7b`); 93 new items named by an agent
  (`out/naming/r7b`), 12 airport districts by hand (`out/naming/r7c`).
- Open: Utilities & energy has no district (utilities never reach 25% of a district); Albert Whitted Airport reads as
  downtown St. Petersburg; Crown Heights & Bed-Stuy (35620-L01, 125k jobs) still holds home-care agencies below the
  per-tract threshold; university-system payroll addresses away from campus (e.g. University of Arkansas, east
  Fayetteville) are spread by residents, not moved to the campus.

## Round 7c: education jobs to where they are worked (2026-12-18)

Owner: "Better ways to spread education jobs than residents alone?" → "proceed with 2 and 3" (college systems to
campuses; actual school locations).
- `fetch_ccd.py`: NCES Common Core of Data 2023 school and school-district directories (teachers per school, district
  offices) from the Urban Institute Education Data Portal API, cached per state.
- `payroll_adjust.py` now sends each education payroll address to: its school district's schools by teachers (district
  office within 3 km, or a district teaching mostly in the county with staff 0.4-2.5x the jobs; capped at 1.25x staff;
  a district's county comes from its schools, since some CCD office geocodes are wrong), a college system's campuses by
  enrolment (IPEDS administrative unit within 1 km), a 10,000+ student campus within 15 km in the county, else the
  county's public schools by teachers. 290 of 297 education addresses go to a named school district (1.45M jobs), 6 to
  a university campus (e.g. University of Arkansas, Clemson), 1 to county schools. 37 of them send some jobs to schools
  across a county line.
- Rebuilt: 1,518 employment districts (23.3M jobs), 488 local centres; 37 renumbered or new items named
  (`out/naming/r7d`, carry from `round7c`).
- Fixed: Connecticut metros (Bridgeport, Hartford, New Haven) had empty outlines on the review map; `review_geo.py` now
  maps planning-region tracts to their 2020 county files.
