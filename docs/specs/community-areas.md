# Community areas: a Metro Viewer level below subareas

Status: phase 1 (geography) built, 2026-12-02: 8,769 community areas cover all 55,303 tracts of the 113 metro areas
(Puerto Rico left out), median 25,192 residents and 6 tracts; geography release 1.6.1 (`regions/pieces/releases/1.6.1/`;
1.6 had the official areas over 100,000 whole).
Phase 2 (data) built, 2026-12-02: 42 indicators from tract sums, reliability flags and 111 per-metro files
(`regions/atlas/communities/`). Phase 3 (the Metro Viewer level) built, 2026-12-02 (atlas v226). Builds on `county-pieces.md` (pieces and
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

## Phase 1 as built (releases 1.6 and 1.6.1, 2026-12-02)

`regions/pieces/build_community_areas.py` writes `crosswalk_tract_community.csv` (tract, community area, parent, unit,
metro, 2020 residents, the tract's place or town, the official area it falls in), `community_areas_summary.csv` (ID,
name, how the name was made, parent, kind, residents, tracts, land parts, Polsby-Popper, residents-weighted centre, top
places) and `community_areas.geojson` (14 MB; split per metro in phase 2). `check_pieces.py` checks them before a
release (check "community").

- **Inputs:** 2020 blocks of the 632 counties (TIGERweb, one query per county: residents and internal points); the 2020
  block assignment files (incorporated place or CDP, and county subdivision); county subdivisions that are active
  governments (2020 Gazetteer, FUNCSTAT A: New England and New York towns, townships in New Jersey, Pennsylvania, the
  Midwest); the 2020 cartographic tract boundaries (clipped to the shoreline) for which tracts touch; Chicago's
  community areas and New York City's 2020 NTAs (city open data); USGS GNIS populated places and the 2020 ZCTA-tract
  relationship file, for names only.
- **A tract's place:** the incorporated place or CDP holding at least half of its 2020 residents; outside places, the town
  or township holding half. 44,701 tracts lie in a place and 3,490 more in a town or township.
- **Touching:** tracts touch when their land polygons share a line, inside the same parent. 145 parts of parents that
  touch nothing else in it (islands, water-only tracts, a tract cut off by another parent) are linked to the nearest tract.
- **Grouping (generated areas):** connected runs of tracts of the same place start as groups. A group over 40,000 is split
  into round(residents / 25,000) contiguous parts: seeds far apart, the smallest part takes its nearest free neighbour
  in turn, then boundary tracts move to a smaller neighbouring part while that evens them out; if a part still falls
  outside 15,000–40,000, up to 60 other first seeds are tried and the best kept. A group under 15,000 joins a
  neighbour: first one where the result stays within 40,000, then one it touches by land rather than by a link across
  water, then one of the same place, then the smallest. Repeated until sizes hold. A parent under 30,000 stays whole.
  This replaces the max-p regionalization on commuting ties sketched below: places carry most of the signal and the
  greedy rules keep the build at 45 seconds; commuting ties were not needed.
- **Official sets:** each tract of Cook County and of New York City goes to the official area holding most of its
  residents (block points in the area polygons; NYC parks, cemeteries and airports, which have no residents, are left
  out). Inside a parent, an official area's tracts are one community area, even across water (City Island, Broad
  Channel). A part of an official area cut off by a subarea line stays a part when it holds 15,000+ or half of the
  area's residents; otherwise it joins a neighbouring area of its parent. All 77 Chicago community areas and 197
  residential NTAs nest well: 6 are split across subareas, and 16,791 of 11.56 million residents (0.15%) end up in
  another area. Tracts of the parents outside those sets are grouped as above.
- **Official areas over 100,000 (release 1.6.1):** split into ceil(residents / 40,000) contiguous parts as generated groups
  are, named after the area with a compass word from its own centre: Elmhurst, Near North Side, Bensonhurst, Lake View,
  Jackson Heights and Upper West Side (Central) each become three parts of 29,900–37,100 residents ("Lake View
  (Northwest)", "Upper West Side (Central, Northeast)"). 18 parts replace 6 areas (182 tracts, 816,000 residents change
  area); the largest official area left is Austin (Chicago) at 96,557.
- **Names (how many, release 1.6):** official name (276); a place or town holding half the residents and 90% of its own metro
  residents inside the area, "A & B" with a second holding a quarter (1,672); a part of a split place, "<compass>
  <place>" from the place's residents-weighted centre, "Central" within 0.3 of its spread and "Far" beyond 1.5, or
  "<place> (<compass>)" where the plain form would be another city ("Las Vegas (North)", not North Las Vegas) or the
  place name starts with a direction (4,902); places of a fifth each or more, "A, B & C" up to 45 characters, townships
  as "East & West Brandywine Townships" (1,116); the GNIS populated place nearest the centre (730); "<compass>
  <county>" (61). Names repeated in a metro add the nearest unused GNIS place (": Anderson Mill"), then the ZIP code
  area holding most residents ("Central Austin (78705)"), then a number (7 left). GNIS names are filtered to plain ones
  (no historical, numbered, mobile-home, RV, estates or apartment names, at most three words). `community_names.csv`
  overrides by ID (empty for now).
- **Results (1.6.1):** generated areas 8,307, all within 15,000–40,000 (5th–95th percentile 18,000–35,600); 174 whole parents
  (42 under 15,000: small metro counties and subareas); 270 official areas, 2,482 to 96,557 residents (16 under 15,000,
  121 over 40,000: NYC's NTAs average 42,000), and 18 parts of the six largest. Of the 1,574 places
  and towns of 15,000–40,000 residents in a metro, 1,256 are kept in one area; most others are cut by subarea lines.
  Polsby-Popper median 0.29 (1st percentile 0.14; the lowest are coastal and island areas). 25 populated island groups
  sit in an area they do not touch; no other area is non-contiguous (a tract in two parts, such as an air base, counts
  as one).
- **Open:** whether to split more official areas (121 remain over 40,000; Austin and Borough Park are over 90,000); more cities' neighbourhood sets (the
  candidates above), which would replace compass, GNIS and ZIP names there; hand names for the 7 numbered names and
  for weak GNIS picks.

## Method (as scoped)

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

## Phase 2 as built (2026-12-02)

- **Indicators:** `regions/atlas/build_indicators.py` adds a community level (`indicators_communities.csv`,
  `components_communities.csv`), summed from tracts exactly as subareas are: population (2020 count, April 2020 base,
  2025 estimate), land, every ACS 2020–2024 component, life expectancy and upward mobility (weighted sums), CDC PLACES and
  settlement type. That gives 42 of the 66 indicators. The 24 built on QCEW or BEA (jobs, wages, sectors, GDP, personal
  income) are left out. The 2025 estimate uses the sub-county tract estimates, now made for every metro county
  (`regions/pieces/tract_pop2025_metro.csv`), and is rounded within each parent, so a parent's areas add up to it. The
  build checks that population, ACS population and land add up to the parents, and the subarea tables and
  `indicators.json` stayed the same byte for byte.
- **Reliability flags:** `regions/atlas/build_community_files.py` flags 22 ACS rate and ratio indicators from the
  summary files' 90% margins of error. A component's margin is the root sum of squares over its tracts and variables,
  counting only the largest margin among zero estimates (Census Bureau guidance). Rates use the proportion formula,
  ratios the ratio formula, and CV = (MOE / 1.645) / value: up to 0.15 reliable, 0.15–0.30 use with care, over 0.30
  unreliable. Medians, the Gini index, PLACES, life expectancy, mobility and settlement shares carry no flag.
  Shares of areas flagged unreliable: unemployment 9.8% (82% use with care), child poverty 27%, Black 25%, Asian 33%,
  no vehicle 23%, $200k+ households 6.6%, poverty 3.7%, uninsured 3.5%. Population structure, degrees, labour-force
  participation, prime-age employment, owner occupancy, income per resident and commute time are almost all reliable.
- **Per-metro files:** `regions/atlas/communities/<cbsa>.json`, one for each of the 111 metro areas outside Puerto
  Rico (18 MB in all; median 96 KB, New York 1.0 MB). Each holds the fields, their national counts, the flagged
  indicators, per area the name, parent, kind, settlement type, land, values, ranks among all 8,769 community areas
  (1 = highest) and one flag digit per flagged indicator, and the shapes (GeoJSON to 4 decimals). `index.json` lists
  the metros, fields, thresholds and notes. The build checks that every area is in exactly one file with its values
  and shape.

## Phase 3 as built (2026-12-02, atlas v226)

- **Level:** a fifth level button, Community areas, in the Metro Viewer (disabled for the two Puerto Rico areas). The
  map draws the metro's community areas with atlas-unit, subregion and subarea lines for context; the table groups them
  under their parent (subarea, or whole county) with residents in thousands and, uncoloured, the number of areas per
  parent; the breadcrumb runs metro › subregion › district › atlas unit › subarea › community area, and subarea and
  whole-county profiles list their community areas. Deep links: `#metro-<cbsa>-community[-community-<id>]`.
- **Loading:** `data/places/communities/<cbsa>.json` is fetched when the level, a community area, a subarea or an atlas
  unit of that metro is opened (median 99 KB, New York 1.0 MB), and its values go into the viewer's indicator tables,
  so tooltips, shading and the profile work as at other levels. The peers file (`<cbsa>-peers.json`) is fetched only
  when a community area's profile is shown.
- **Profile:** 42 indicators with the metro and US columns. QCEW and BEA rows and the pillar section are left out (a
  line says so). Ranks come from the build (among all 8,769; none where more than half share the value). ACS values
  flagged by the build carry * (use with care, CV 0.15–0.30) or † (unreliable, over 0.30, greyed), explained in a
  tooltip and the profile note. Medians and model-based values are not flagged.
- **Peers:** the 6 most similar community areas anywhere (the four similarity sets, precomputed by the build with the
  viewer's method over all 8,769); a peer in another metro opens that metro at the community level.
- **Shading:** every non-QCEW indicator, settlement type and residents. National classes for counts use the build's
  septiles of all community areas; rates use the atlas units' national classes, as at other levels; This metro works
  as elsewhere. All metros and Similar size are disabled at this level (they would need every metro's file), and
  pillar and QCEW/BEA shades fall back to settlement type.
- **Phones:** on narrow screens the map-and-profile scroll box now keeps at least 88% of the screen height (with five
  level buttons and the header it had shrunk to about 220 px).
- **Tests:** 20 interaction checks (shapes drawn, one file fetched per metro, legends, disabled scales and pillar
  shades, flags, ranks, peers across metros, children lists, fall-backs, Puerto Rico, no horizontal scroll) pass at
  1440 px and 390 px, and the 134 earlier routes still pass.

## What a community area shows (as scoped)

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

- Which other cities' neighbourhood sets nest well enough to adopt (Chicago and New York nest well; the other candidates
  are not yet checked).
- Licences of each city's neighbourhood data (most are open data; each is recorded with its source, as for pieces).
- Whether to show ACS margins of error in the profile or only flag unreliable values (phase 2 computes flags; the
  viewer decides how to show them in phase 3).
