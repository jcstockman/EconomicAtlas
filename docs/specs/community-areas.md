# Community areas: a Metro Viewer level below subareas

Status: scoped, 2026-12-02. Decisions below are agreed; nothing is built yet. Builds on `county-pieces.md` (pieces and
subareas), `subregions-districts.md` (the Metro Viewer's levels) and `atlas-indicators.md` (indicators from additive
components).

## Why

The Metro Viewer drills down metro area → subregion → district → atlas unit → subarea. Subareas are 2020 PUMAs or PUMA
parts: 1,621 of them, median about 125,000 residents and 29 census tracts (5 to 88). That is too coarse to see a
neighbourhood: a subarea in Chicago holds three or four of the city's community areas, and in the suburbs several towns.
A community area fills the gap between the subarea and the tract (about 4,000 residents).

## Decisions (2026-12-02)

1. **Method: generated, snapped to official lines.** Contiguous groups of whole 2020 tracts inside each subarea (or
   county, see 3), sized to the target, that follow city and town boundaries where possible. Where a city publishes
   official neighbourhood areas that nest in our subareas, those are kept as they are: Chicago's 77 community areas and
   New York's 2020 neighbourhood tabulation areas first, then a short list checked city by city (candidates:
   Philadelphia, Seattle, Boston, Minneapolis, Pittsburgh, Washington, San Francisco, Denver, Portland).
2. **Size: 15,000–40,000 residents (2020), median about 25,000**, about 6 tracts, 4–6 per subarea. Official areas may
   fall outside the range; generated ones may not, except where a subarea or county is itself under 15,000 above the
   rest of its parent's areas (then it stays whole).
3. **Coverage: every tract in the 113 metro areas**: the 49,123 tracts inside subareas and the 7,161 tracts in the 450
   metro counties without subareas, where the county is the parent. 56,284 tracts, about 9,000–10,000 community areas.
   Puerto Rico is left out, as it is for subareas.
4. **Names: Census places plus city open data.** A suburban place (incorporated place or CDP, 2020 Gazetteer) that fits
   the size range is its own community area under its own name; a larger place is split and its parts named from the
   city's published neighbourhood names where they exist; a small place joins a neighbour and the area takes both names
   or the larger one. Elsewhere, compass names inside the parent ("Northwest Austin", "Northwest Austin: Anderson
   Mill"). Hand names in a CSV cover what the rules cannot.

## Method (to build)

- **Units:** 2020 tracts, with 2020 population (PL 94-171) and the Vintage 2025 tract estimates (`build_tract_estimates.py`
  already covers subarea counties; it would extend to the 450 others).
- **Seeds and constraints:** place boundaries (2020 tract-to-place shares) as soft constraints; official neighbourhood
  sets as hard constraints where adopted; water and limited-access highways as soft barriers (TIGER) where the
  grouping would otherwise join across them.
- **Grouping:** within each parent, a contiguity-constrained regionalization (max-p style: the most regions that each
  reach 15,000, balanced toward 25,000), on a dissimilarity of place membership first and commuting ties second (LODES,
  as the pieces used), so areas follow towns and stay compact. Checked for contiguity, compactness (Polsby-Popper),
  size and exact coverage.
- **IDs:** `<subarea_id>-NN` inside subareas, `<county_fips>-NN` in counties without subareas. Pieces and subareas do
  not change. Pieces release 1.6.
- **Official sets:** each adopted only if it nests in our subareas (no community area crossing a subarea line by more
  than a sliver of residents); otherwise its lines become soft constraints only.

## What a community area shows

- **Exact (tract sums):** population and every ACS 2020–2024 indicator, LODES jobs, CDC PLACES, settlement type,
  PM2.5, NFIP flood claims, HMDA lending, FEMA NRI hazard losses: most of the 66 indicators. ACS 5-year margins at about
  25,000 residents are wider; indicators whose coefficient of variation passes a threshold are flagged.
- **With care:** life expectancy (USALEEP, 2010 tracts) and upward mobility (Opportunity Atlas), already moved onto
  2020 tracts; noisier at this size.
- **Not shown:** QCEW and BEA figures (jobs, wages, GDP, income by place of work), which would only be the parent's
  shared by a key.
- **Pillars: not in the first round.** Each pillar places its own sources down to subareas; extending that to community
  areas is a second round, starting with the pillars that place point locations (Corporate Power, Health Care,
  Universities & Research, Tourism).

## Viewer

- A new finest level in the Metro Viewer: map, profile, ranks among all community areas of the 113 metros, peers at the
  same level, links up to subarea, unit, district and subregion.
- **Files per metro:** shapes and indicators split by metro area and loaded when the metro opens (about 100–300 KB
  each), since one national file would be 15–25 MB (subareas alone are 4.4 MB for 1,621 shapes).
- Phone layout and accessibility as for the other levels.

## Phases

1. Geography: grouping, the official-set checks city by city, names, checks, release 1.6.
2. Data: indicators from tract sums, per-metro files, margin flags.
3. Viewer: the level, lazy loading, ranks, peers, tests on desktop and phone.
4. Later: pillars at community-area level.

## Open questions

- Which cities' neighbourhood sets nest well enough to adopt (to be checked in phase 1).
- Licences of each city's neighbourhood data (most are open data; each is recorded with its source, as for pieces).
- Whether to show ACS margins of error in the profile or only flag unreliable values.
