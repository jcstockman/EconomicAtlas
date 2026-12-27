# CSA integration: detail for outer member areas (draft plan, 2026-12-27)

Owner's request (2026-12-27): integrate the CSA geographies, beginning with New York. Choices: **detail + CSA sub-metros**
(outer counties get community areas, sub-districts and districts; sub-metros drawn across the whole CSA), and outer
districts **join a covered metro, with an option to switch them on or off in maps and lists**.

## New York CSA (408)

| Outer member | County | Residents 2025 | Jobs (QCEW) | Tracts |
|---|---|---|---|---|
| Trenton-Princeton | Mercer NJ 34021 | 399k | 261k | 84 |
| Kingston | Ulster NY 36111 | 183k | 61k | 50 |
| Monticello | Sullivan NY 36105 | 81k | 31k | 31 |
| Hemlock Farms | Pike PA 42103 | 63k | 12k | 25 |

Rough sizes by the existing rules: Mercer about 20 community areas, 3 sub-districts, 1 district; Ulster about 9, 2, 1;
Sullivan and Pike about 4 and 3 community areas, one sub-district each, together one district (each alone is under
the 100k district floor).

## Data model (proposed)

- The outer counties' tracts go into the geography table under a **pseudo-CBSA per CSA** (`99` + the CSA code padded to
  three digits: New York CSA 408 -> `99408`, titled "New York CSA: outer areas"), as Puerto Rico's rest is `72999`. IDs
  follow the usual pattern (`99408-D01`, `99408-SD001`, community areas `<sub-district>-NN`).
- Each outer district carries **`attach_cbsa`**: the covered metro it joins (Mercer -> New York 35620; Ulster, Sullivan,
  Pike -> Poughkeepsie 39100, or Pike -> New York).
- Because the outer areas keep their own code, **official metro totals and ranks do not change**: every metro-level sum
  (indicators, pillars, typologies, QCEW and BEA shares) stays on OMB's definition. The pseudo-CBSAs are left out of
  metro lists, ranks and the picker.
- **Toggle** (Metro Viewer, per browser and in links): "CSA outer areas" on shows the attached districts and their
  sub-districts and community areas on the map, in the area list and in Lists, greyed apart from the metro's own; off
  hides them. The CSA view always shows them.
- **CSA sub-metros**: a `csa_submetros.csv` grouping of districts across the CSA (New York's sub-metros as they are; a
  small covered metro as one sub-metro; outer districts joining their attached metro's), with an indicator level
  `csa_subregions` summed from atlas units. The Sub-Metros level turns on in the CSA view.

## Inputs to extend

Tract tables now built for covered metros only, to be extended to the outer counties' tracts: 2025 tract estimates
(`pieces/tract_pop2025_metro.csv`), the pilot tract table (`pilot_tracts.csv`: jobs, settlement, places), community-area
inputs (places, features), community files (ACS, PLACES, life expectancy, mobility sums), allocation keys for any county
pieces, typologies and make-up. Then the usual install and downstream runs.

## Stages

1. Inputs for the New York CSA's outer tracts; a draft of community areas, sub-districts and districts; CSA sub-metros;
   review page and naming pass (as in the metro reviews).
2. Install as a geography release with the pseudo-CBSA; downstream; viewer toggle and CSA sub-metros; checks.
3. The other 75 CSAs, in batches.
