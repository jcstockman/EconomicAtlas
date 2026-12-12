# Community areas: a Metro Viewer level below subareas

**Geography release 3.2 (2026-12-12):** 13,737 community areas (three new where a tract move would have crossed a county line; tract moves and renames from the flag fixes). See `geography-pilot.md`.

**Geography release 3.1 (2026-12-11):** the same 13,736 community areas, with 1,441 renamed by the local review and a few fragments moved to a touching area; they now nest in the 3.1 sub-districts. See `geography-pilot.md`.

**Geography release 3.0 (2026-12-11):** 13,736 community areas (median 15.7k residents; 405 special land-use areas), sized by settlement type (urban 15k, suburban 20k, exurban 15k, rural 10k; towns under 35k whole) and nested in the new sub-districts; kept 2.2 areas keep their IDs and names, new ones are `<sub-district>-<nn>`. See `geography-pilot.md`.

Status: release 1.8 (2026-12-07; 1.7 on 2026-12-02): 10,442 community areas cover all 55,303 tracts of the 111 metro areas outside Puerto
Rico. They are official neighbourhoods in 61 city sets, and elsewhere tracts grouped by likeness within towns, without
crossing water. Median 20,930 residents, mostly 10,000–35,000 (`regions/pieces/releases/1.8/`; see "Release 1.8"
below; 1.7 had 8,690 areas, median 24,283, mostly 12,000–50,000). Phase 1 (geography, releases 1.6 and 1.6.1), phase 2 (data: indicators from tract sums, reliability flags,
per-metro files in `regions/atlas/communities/`) and phase 3 (the Metro Viewer level, atlas v226; scales over all
metros, v227; 1.7 in v228) are built. Builds on `county-pieces.md` (pieces and subareas), `subregions-districts.md` (the
Metro Viewer's levels) and `atlas-indicators.md` (indicators from additive components). The sections on decisions and
phases 1–3 describe 1.6 and 1.6.1 as built at the time.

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
  settlement type. That gives 46 of the 70 indicators (42 of 66 until 2026-12-04). The 24 built on QCEW or BEA (jobs, wages, sectors, GDP, personal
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
  indicators, per area the name, parent, kind, settlement type, land, values, ranks among all community areas (8,769 in 1.6.1, 8,674 in 1.7)
  (1 = highest) and one flag digit per flagged indicator, and the shapes (GeoJSON to 4 decimals). The peers files hold six
  sets since 2026-12-04: the four of the viewer and `overall_r`, `people_r`, which add the Hispanic, White, Black and Asian
  shares (the viewer's "Compare by race and ethnicity" switch). `index.json` lists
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
  so tooltips, shading and the profile work as at other levels. The peers bundle (`peers-<nn>.json`, several metros per file; release 2.2) is fetched only
  when a community area's profile is shown.
- **Profile:** 46 indicators with the metro and US columns. QCEW and BEA rows and the pillar section are left out (a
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

## Scales over all metros (atlas v227, 2026-12-02)

- **All metros and Similar size** now work at the community level. The build writes `communities/all.json`: every area's
  values in one compact file (about 0.9 MB compressed), with its metro, land area and settlement type. The viewer fetches it
  the first time one of those scales, or a per-resident national scale, is chosen at this level. Until it arrives, the
  map shows National classes.
- **Peers** come precomputed in bundles of metros, `peers-<nn>.json` (`{cbsa: {peers, pn}}`, up to 2 MB, named in `index.json` as each metro's fourth entry), as [id, distance, metro] triples, with the names of peers in other
  metros, so a profile needs no other metro's file.

## Release 1.7 (2026-12-02): reviewed and rebuilt for coherence

The user asked for community areas that follow coherent local economic, housing and demographic patterns, use official
neighbourhoods where they exist, and avoid splitting tracts. Equal sizes matter less. Release 1.7 rebuilds the
geography to that brief. The pieces and subareas do not change: 0 tracts moved piece or subarea.

### Reviews of 1.6.1

Four reviews ran in parallel, one quantitative, one local and two on official sets. Their reports were working files
and are not in the repository. What they found:

- **Coherence (quantitative).** The split of each parent into areas explains R² 0.330 of tract-to-tract variation, on 12
  standardised features with no race or ethnicity. Random contiguous groupings explain 0.290, and a
  contiguity-constrained Ward clustering explains 0.519. So 1.6.1 captured only 18% of what a feature-aware grouping
  can gain over random. Two steps caused the loss:
  - Large places were split by balanced region growing, which did no better than random in 47% of cases.
  - Small places merged with a neighbour picked by size. In 49% of cases another neighbour was more similar.
  - Following place lines was the strength (whole places were the most coherent class), so 1.7 keeps it.
- **Local geography (16 metros, about 470 landmarks).**
  - Compass names were measured from the city's residents-weighted centre, not from downtown. 13 of 16 downtowns had no
    "Downtown" name, and compass words landed on real districts with compass names: South and East Boston were swapped,
    and "South Los Angeles" went on Westchester.
  - Rivers and bays were crossed, because tracts touching across water counted as neighbours: Lady Bird Lake, Buffalo
    Bayou, the Trinity, the Duwamish, Commencement Bay and Biscayne Bay.
- **Official sets (east and west).** About 70 candidate sets were downloaded and checked for nesting, size and licence.
  58 were adopted, plus Chicago and New York (below).

### Method (`build_community_areas.py`, `community_regions.py`)

1. **Official sets: 60.** These are `inputs/official/registry.csv` (58 sets, slimmed to the name and group fields,
   coordinates to 5 decimals) plus Chicago's community areas and New York's 2020 NTAs as before. Each row records the
   source URL, the licence as stated, the file it was downloaded as and a note.
   - **Membership.** A tract goes to the unit holding most of its 2020 residents (block points), when the set holds at
     least half of them.
   - **Parent lines.** A part of a unit cut by a parent line stays when it holds half the unit's residents or 10,000.
   - **Small units.** Units under 10,000 join their most similar neighbour in the same set: the lowest Ward cost on the
     tract features, doubled across a group line such as a planning district or NPU.
   - **Large units.** Units over 60,000 are split by Ward clustering, as big places are.
   - **Leftovers.** Units still under 10,000 after merging (no land neighbour in their set) are released and grouped
     like other tracts.
   - **Locking.** The remaining official units are passed to the grouping as fixed groups.
2. **Land-only touching.** Two tracts touch only if their shared boundary runs at least 0.15 km over land. The test
   removes TIGER/Line 2020 AREAWATER polygons of 2 ha or more, buffered by 0.0005°, from the shared line.
   - **Small cut-off parts.** A part of a parent cut off by water with fewer than 6,000 residents joins the nearest tract
     of an already settled part (253 links, mostly islands and water-only tracts).
   - **Large cut-off parts.** Larger parts make their own areas. A part under 12,000 is labelled "cut off by water" (82).
3. **Features.** The 12 tract features, with no race or ethnicity (ACS 2020–2024):
   - density (log);
   - median household income (log);
   - poverty rate;
   - bachelor's share;
   - owner share;
   - shares under 18 and 65+;
   - median home value (log);
   - share of homes built since 2000;
   - share working from home;
   - share of households without a vehicle;
   - labour force participation.
   Tracts mostly in group quarters (households under 0.15 × residents) are made neutral so that dorms and prisons do not
   pull areas apart.
4. **Grouping: place-aware Ward clustering.** Places of 12,000–50,000 stay whole. Larger places are split, and smaller
   places and tracts outside places are merged with their most similar neighbour, with a penalty for crossing a place
   line (GAMMA 1.0). Merging stops when an area's within-area spread would exceed 0.5 national SD, within bounds of
   12,000–50,000 residents. The design matrix is the features plus twice the coordinates scaled by the parent's size,
   so areas stay compact.
5. **Names.**
   - **Official units** keep their official name, tidied (case, "City of", cluster lists). Generic names such as
     "Downtown", "Central" or "North" take the city ("Downtown Pittsburgh"). Merged units take the group name when the
     merge fills the group, else "A & B" with downtown first. Parts of split units are "<unit> (<compass>)".
   - **Generated areas** take place names as before. The tract with the most jobs per square mile (10,000 or more) in a
     place of 100,000+ is named "Downtown <city>".
   - **Compass words** are measured from downtown and never produce a district name that is itself a compass phrase
     (South Boston, West Philadelphia and about 60 others).
   - **Ties** are broken by a GNIS place (stricter filter), then unused compass points among siblings, then a number.
   - **Hand names.** `community_names.csv` (anchor tract, name, note) overrides; it is empty.

### Results (release 1.7)

- **Coverage.** 8,674 community areas cover all 55,303 tracts of the 111 metro areas outside Puerto Rico. 761 areas
  were retired and 666 added. 30,396 tracts changed area. IDs keep the form `<parent>-NN`.
- **Kinds:**

  | Kind | Areas |
  |---|---|
  | generated | 6,273 |
  | official | 1,009 |
  | official merged | 675 |
  | official part | 473 |
  | whole parent | 162 |
  | cut off by water | 82 |

  2,157 areas come from official sets, all 60 of which are used: LA County 339, NYC 261, Chicago 89, Houston 84,
  Philadelphia 76 and down to Hartford 7.
- **Size.** Median 24,283 residents and 6 tracts. The 10th–90th percentile range is 13,653–42,639, and the full range
  2,024–70,200: small whole parents at the bottom, official units up to 1.25 × 60,000 at the top.
- **Coherence.** R² within parents is 0.403, up from 0.321 for 1.6.1 measured the same way.
- **Compactness.** Polsby-Popper median 0.437, up from 0.29, with 2.9% of areas under 0.2.
- **Names.** 4 are numbered, and 267 are longer than 32 characters.
- **Checks.** `check_pieces.py` community check:
  - generated areas within 12,000 to 1.4 × 50,000;
  - official areas at most 1.25 × 60,000;
  - names unique per metro and at most 60 characters;
  - land connectivity, where only groups under 6,000 may sit apart from the rest of their area.

  The check passes, and so does the rest of `check_pieces.py`.
- **Viewer (atlas v228).**
  - Profiles name the kind and, for official areas, the city and member units ("New York City: Elmhurst").
  - The per-metro files carry `o` [city, units].
  - The key text now describes the method.

### Sets not used, and caveats

- **Not reached or not usable:**
  - Fort Worth NPAs: query errors (still on 2026-12-04; the layer returns nothing to query, identify or find).
  - Jacksonville: no polygons on the city's map server; its neighbourhoods are on the city's ArcGIS Online since release 1.7.4.
  - Miami NET areas: connection reset, so Miami's 107 neighbourhoods are merged instead.
  - Charlotte's Quality of Life NPAs: CC BY-NC-SA, not used. Charlotte's community planning areas are used instead.
  - Des Moines: all rights reserved.
- **Copies** (both replaced by the cities' own sources in release 1.7.3).
  - Providence is a 2013 copy of the city's neighbourhoods (click_that_hood), because data.providenceri.gov is still
    refused after the hosts were allowed.
  - San Francisco is the SF GIS weekly mirror of DataSF's Analysis Neighborhoods, because data.sf.gov redirects to a
    blocked domain.
- **Licences.** Few sets state a licence. The registry records what each source says. Most are city open-data
  portals, under open-data terms or a disclaimer.

## Release 1.7.1 (2026-12-03): Miami, Fort Worth and Jacksonville

- **Miami: NET areas.** The city's 11 Neighborhood Enhancement Team areas, published on its own ArcGIS Online, now group its 107 neighbourhoods (`inputs/official/miami__groups.geojson`, from `Net_office_map` layer 1; staff names dropped; no licence stated). Small neighbourhoods merge within their NET area first, and a merge that fills a NET area takes its name: Model City, Little Haiti, Upper Eastside. 30 tracts change area and one area is retired, leaving 8,673. The city's own server for this layer (maps.miamigov.com) still resets the connection.
- **Fort Worth and Jacksonville: names only.** Neither city publishes a usable neighbourhood boundary set:
  - Fort Worth's Neighborhood Profile Areas (`CIVIC/NPA/MapServer/0`) fail on every query, and the layer draws nothing on export (checked 2026-12-03).
  - Jacksonville publishes no neighbourhood or planning-district polygons; its whole server (maps.coj.net) was scanned.
  - The ArcGIS Online copies for Jacksonville are commercial products (Precisely, LiveBy) and are not used.

  A new file, `inputs/official/name_sets.csv`, lists official neighbourhood names for such cities. Generated areas that are part of the city take those names instead of a compass name; downtown keeps "Downtown":
  - **Fort Worth:** the 124 registered neighbourhood associations, as polygons (HOAs are left out; organizations cover 41% of the city's land). An area takes the associations holding 15%+ of its residents each (2020 block points, up to two): 15 areas, such as Westcliff, Fairmount, Rosemont and Carter Riverside. The rest of the city keeps compass names.
  - **Jacksonville:** the city's 82 neighbourhood name points (`Promises/PromisesKept/MapServer/21`; their fields follow Precisely's schema, and only names and locations are used). An area takes up to two points nearest its residents' centre: 24 areas, such as Riverside & Avondale, Murray Hill, Mandarin and Beauclerc.
- **Build.** `build_community_areas.py --reuse --refresh-official` recomputes only the official membership. All checks pass, and the release is `regions/pieces/releases/1.7.1/` (atlas v230).

## Release 1.7.2 (2026-12-03): hand names

`regions/pieces/community_names.csv` now holds 258 hand names, each anchored on the area's most populous tract, with the old name in the note. They cover the 4 numbered names (Las Vegas's Twin Lakes parts) and every name over 32 characters (254). The rules:
- **A known neighbourhood where the location supports it.** For example:
  - Roosevelt Island, Hudson Heights, Fort George and Rochdale Village (New York);
  - Oak Park (Sacramento) and Elmwood & Claremont (Berkeley);
  - Las Olas Isles and Galt Ocean Mile (Fort Lauderdale);
  - Great Neck and Pungo (Virginia Beach).
- **Otherwise, the official unit with one compass word.** For example, "Yorkville (North)", "Lenox Hill (Southwest)", "Antioch-Priest Lake (Northwest)" and "Bedford-Stuyvesant (North)".
- **Otherwise, the USGS place alone**, without the compass-and-city prefix ("Tortolita", "Broadmoor").
- **"NE/NW/SE/SW" abbreviations** where only compass words are available ("NE Colorado Springs (West)").

No name is now over 32 characters, none is numbered, and names stay unique within each metro. The boundaries are unchanged (0 tracts move). A hand name follows its anchor tract through later rebuilds. The release check still allows names up to 60 characters, so new long names will need hand names when they appear.

## Release 1.7.3 (2026-12-04): official copies for Providence and San Francisco

- **Providence:** the city's 25 neighbourhoods now come from the City of Providence GIS (`PVD_Boundaries` FeatureServer layer 1 on the city's ArcGIS Online, account PVDGIS_Admin; no licence stated). They replace the 2013 click_that_hood copy. The names are the same, and the shapes differ by under 0.3% of any neighbourhood's area.
- **San Francisco:** the 41 Analysis Neighborhoods now come from DataSF itself (data.sf.gov, dataset j2bu-swwd, PDDL 1.0). They replace the SF GIS weekly mirror. data.sfgov.org now redirects to data.sf.gov, and that host was added to the environment's allowlist on 2026-12-04. The names are the same, and the shapes differ by under 0.4%.
- **Effect:** no tract changes area or official unit, and every output is byte-identical; only the sources in `inputs/official/registry.csv` change. The release (`regions/pieces/releases/1.7.3/`) records the new registry. The atlas is unchanged (v231).

## Release 1.7.4 (2026-12-04): Jacksonville's neighbourhoods

- **Source.** The city's 206 neighbourhoods are published on JaxGIS, the City of Jacksonville's ArcGIS Online (`All_Neighborhoods` layer 0, edited 2026-07; the owner is the GIS coordinator of the city's IT department; no licence stated, the site's use disclaimer applies). They are not on the city's map server (maps.coj.net), which is why release 1.7.1 found none. They are coded by planning district (A18 Gilmore, U15 Tallyrand). The city's six planning districts (the `cpac` layer: Urban Core, Greater Arlington/Beaches, Southeast, Southwest, Northwest, North) group them as Miami's NET areas do (`inputs/official/jacksonville__groups.geojson`; names and numbers only, without the layer's staff contacts).
- **Names.** The city's name field stops at 21 characters, so some names are cut off, and a few are misspelled. `jacksonville.geojson` keeps the city's text in `NAME_CITY` and uses 24 fixes:
  - names completed where the city's name points give them (Golden Glades/The Woods), otherwise cut to the last whole part (Beacon Hills, Love Grove, Tiger Hole, Jacksonville Farms);
  - misspellings corrected where the points or the usual spelling agree: Forest for Forrest (Argyle, Sherwood, Pine, San Jose and others), Chimney Lakes, Hyde Park, Miramar, Sandalwood, Marietta, Atlantic Highlands, Greenfield Manor, Glynlea.
- **Coverage.** The neighbourhoods cover 58% of the planning districts' land: much of outer Duval is not in any. 204 tracts are in the set. Duval County now has 54 areas (37 before): 49 official (5 single neighbourhoods and 44 merged ones, 137 neighbourhoods in all) and 5 generated (9% of residents), which keep the city's name points (`name_sets.csv`) or compass names. One 1.7.2 hand name was changed: Loretto is now an official unit 8 km away, so the generated area there is "Greenland (South)", after its nearest official unit.
- **Effect.** 160 tracts, all in Duval, change area; 17 areas are added, none outside Duval changes, and there are 8,690 in all. Every check of `check_pieces.py` passes. Release: `regions/pieces/releases/1.7.4/` (atlas v236).
- **Fort Worth, checked again.** The Neighborhood Profile Areas layer (`CIVIC/NPA/MapServer/0`) still returns nothing to query, identify or find. No other layer on the city's map server (146 services scanned), on its ArcGIS Online or in its open-data portal (data.fortworthtexas.gov, an ArcGIS Hub that links back to the map server) covers the city with neighbourhoods. The redistricting "communities of interest" are resident submissions that overlap and leave gaps, and the 13 neighbourhood alliances cover only parts of the city. A second city server (mapitwest.fortworthtexas.gov) is not reachable from this environment. Fort Worth keeps names only.

## Release 1.8 (2026-12-07): smaller areas, 10,000–35,000

Decided 2026-12-07 after a pilot in five metros (Atlanta, Dallas–Fort Worth, Los Angeles, Louisville, Austin): community areas of 10,000–35,000 residents, with official neighbourhoods kept whole up to 45,000.
- **Rules.** Generated areas: `MIN_POP, MAX_POP` = 10,000, 35,000 (were 12,000, 50,000). Official units: `OFF_MIN, OFF_MAX` = 10,000, 45,000 (were 10,000, 60,000): a larger unit is split, a smaller one merges with its most similar neighbour as before. The method is otherwise that of release 1.7.
- **Oversized areas.** The clustering may still leave a generated area over the cap when a small remainder has to join it. An area over 1.4 × 35,000 is now split again by the clustering, or, where that keeps it whole (one place, as Bonita Springs or St. Louis Park), cut across its longest axis into the two connected halves nearest in residents, each 10,000 or more (`bisect`). Five areas were split this way.
- **Results.** 10,442 areas (8,690 in 1.7): 7,717 generated, 890 official, 692 official merged, 952 official parts, 131 whole parents, 60 cut off by water. Residents: median 20,930, p10 11,945, p90 32,755. No generated area is under 10,000; 288 (3.7%) are over 35,000, all under 49,000. Compactness median 0.44 (Polsby–Popper), 2.7% under 0.2. Grouping coherence R² 0.459.
- **Names.** Names follow the 1.7 rules and the hand names (`community_names.csv`, by a tract inside the area). Two hand names repeated in a metro once their areas split; the other half of each is now named by hand: Paradise Valley (Southwest) in Phoenix, Dessau Fountains (north) in Austin.
- **Checks.** `check_pieces.py` reads the bounds from the build: generated areas within `MIN_POP`–1.4 × `MAX_POP` (10,000–49,000), official ones at most 1.25 × `OFF_MAX` (56,250). All checks pass. Release: `regions/pieces/releases/1.8/`.
- **IDs.** Community IDs are positional within their parent and change between releases, as before; `community_changes.csv` in the release lists the tracts that moved.

## Release 1.9 (2026-12-08): finer data, labelled

- **Districts from community areas.** Districts are now drawn from community areas (subregions-districts.md, Release 1.9), so every community area lies in one district and one sub-metro.
- **Jobs (direct).** `regions/keys/build_community_keys.py` counts LODES 8 workplace jobs (all, private, federal, state and local, by NAICS sector) in each community area's census blocks. A community area's QCEW jobs are its parent's (subarea or unit) shared by those counts, so the job figures and sector shares are shown and ranked ("LODES-shared").
- **Modelled (experimental).** QCEW pay and establishments and BEA GDP and income are the parent's shared by the community keys (wage-weighted jobs with the QCEW-calibrated pay index, ZIP Code Business Patterns establishments, ACS residence income), as for subareas one level up. The Metro Viewer shows them greyed, marked "(modelled)", and does not rank them or use them for similarity.
- **Smoothed rates (experimental).** Beside each ACS rate flagged use with care or unreliable, the profile shows a smoothed value: the rate shrunk towards its parent's (the sum over the parent's community areas) by empirical Bayes, w = τ² ÷ (τ² + se²), where se comes from the ACS margin and τ² (the spread of true rates about their parents') is estimated by moments within each metro area, floored at a tenth of the mean sampling variance. Unemployment and child poverty move most; poverty and income shares, which vary more between areas, little. The raw value, its flag and rank are unchanged.
- **Files.** `communities/<cbsa>.json` gains `modelled` ({field: "jobs" or "model"}) and per area `sm` (smoothed values in the flagged order); `components_communities.csv` gains the QCEW and BEA columns.

## Release 2.2 (2026-12-08): land use and special land-use areas

Owner request: detail in the Metro Viewer and large parks and institutional land accounted for at the community-area level. Owner decisions: measure and carve out; government sources only; job-density business centres.
- **Land use per tract** (`regions/pieces/build_land_use.py` -> `tract_land_use.csv`, every tract of the 111 covered metros outside Puerto Rico). Sources, all public domain: TIGER/Line 2020 area landmarks (parks of every tier, golf courses, zoos; universities and schools; hospitals and nursing homes; airports; cemeteries; jails and prisons; government, convention and cultural centres), TIGER/Line 2020 military installations, and PAD-US 4.0 lands held in fee or designated. PAD-US easements are left out: agricultural and conservation easements are private land, not parks (around Lancaster, PA they cover 1,260 km2 against 376 km2 held in fee). Classes, in priority where they overlap: military, airport, prison, campus, hospital, cemetery, civic, park. Each tract's land is its cartographic boundary polygon (shoreline-clipped), measured in Albers. Parks and open space are 24.5% of the covered tracts' land, military 2.3%, the rest under 0.2% each.
- **Special land-use areas** (`carve_special_areas.py`, pieces release 2.2). A tract qualifies if it is one of the Census Bureau's special land-use tracts (numbers 9800-9899) or has 1 km2+ of land, 75%+ of it parks or institutional land, and under 1,000 residents. Qualifying tracts connected on land inside one parent form a special area if they hold 1 km2+ of land. **402** special areas: 123 parks, 105 industrial, port or rail land, 77 airports, 44 bases, 20 prisons, 20 campuses, 6 cemeteries, 4 hospital campuses, 3 civic sites; 467 tracts, 217,984 residents (base, campus and prison housing). Each takes a new ID under its parent, kind `special` and a `land_use` column. Names and land uses come from a local review of every area (`special_area_names.csv`, by tract): "Central Park", "JFK Airport", "Port Newark-Elizabeth", "Fort Barfoot (Fort Pickett)".
- **The rest.** An area that loses tracts keeps its ID on its largest remaining connected part. A part of 10,000+ residents becomes an area of its own; a smaller one joins the touching area of its parent it shares most boundary with, within 49,000. Where none touches, a part of under 6,000 stays with its area, and a larger one becomes an area of kind `reduced by a special area` (3). A generated area left under 10,000 joins its smallest neighbour in the parent (7). Districts and sub-metros are unchanged: every new area lies in its old area's district.
- **Result:** 10,843 community areas (10,441 residential, 402 special). All checks pass. Release 2.2 also freezes `tract_land_use.csv` and `special_area_names.csv`.
- **In the data:** three new indicators at every level, from tract land use: parks and open space share of land, institutional share of land, and residents per square mile of residential land (net density: land less parks and institutional land). Special areas are ranked and classed with the others for counts only: their residents' rates are shown but kept out of the ranks, the national classes and the peer sets, and the viewer hatches them when shading by a rate.

## What a community area shows (as scoped)

- **Exact (tract sums):** population and every ACS 2020–2024 indicator, LODES jobs, CDC PLACES, settlement type,
  PM2.5, NFIP flood claims, HMDA lending, FEMA NRI hazard losses: most of the 70 indicators. ACS 5-year margins at about
  25,000 residents are wider; indicators whose coefficient of variation passes a threshold are flagged.
- **With care:** life expectancy (USALEEP, 2010 tracts) and upward mobility (Opportunity Atlas), already moved onto
  2020 tracts; noisier at this size.
- **Not shown:** QCEW and BEA figures (jobs, wages, GDP, income by place of work), which would only be the parent's
  shared by a key. (Release 1.9 shows them, jobs shared by LODES counts and the rest labelled modelled.)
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

- A boundary set for Fort Worth (if the city repairs its Neighborhood Profile Areas layer; Jacksonville's came in release 1.7.4).
- Local review of the hand names (release 1.7.2), above all the compass-only ones.
- Hand names for the 4 numbered names and for long joined names (267 over 32 characters).
- Whether to show ACS margins of error in the profile or only flag unreliable values (phase 2 computes flags; the
  viewer decides how to show them in phase 3).
