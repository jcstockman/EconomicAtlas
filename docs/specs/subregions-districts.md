# Subregions and districts

**Geography release 3.2 (2026-12-12):** the 205 flags of the 3.1 local review settled by checked hand edits (123 fixed, 82 closed with reasons): 615 districts (610 outside Puerto Rico), 2,156 sub-districts, 95 sub-metros (`geography-pilot.md`, "Geography release 3.2").

**Geography release 3.1 (2026-12-11):** sub-districts and districts rebuilt bottom-up from the 3.0 community areas for local coherence (PUMAs as a weak signal, looser size parity, no rings round core cities; `geography-pilot.md`, "Coherence run" and "Geography release 3.1"): 610 districts (605 outside Puerto Rico; floor max(120k, 0.4 × target)), 2,153 sub-districts (median 101k), the same 95 sub-metros.

**Geography release 3.0 (2026-12-11):** districts and sub-metros were redrawn in all 111 metro areas by the rules in `geography-pilot.md` (residents plus a third of jobs; cores first; towns whole; targets by metro size): 551 districts (546 outside Puerto Rico), 95 sub-metros (93 keep their 2.1 IDs), and a new level of 1,844 **sub-districts** between districts and community areas, replacing the PUMA subareas. Atlas units are county × district again, so no unit is split. The sections below describe earlier releases.

Status: built, 2026-11-27 (`regions/metros/`, from atlas units on pieces release 1.3; first built on 1.0.1). The four decisions at the end were taken as proposed; results are under **Built**.

**Display name (2026-12-04):** the viewer calls subregions **Sub-Metros** since atlas v238 ("Metro Divisions" in v237): labels and headings; "sub-metros" in running text; map and table badges SM1, SM2…. IDs, data files, URLs (`#metro-35620-subregion`) and these specs keep "subregion". OMB's metropolitan divisions are a different geography, shown at the pillar views' **Divisions** level.

**Release 1.8 (2026-12-07):** in the 42 metro areas where a district would reach 0.95M, districts are now drawn from subareas and can cut atlas units (see "Release 1.8" below); the statement that both levels are unions of atlas units holds for the other 71.

Two levels sit between atlas units (`docs/specs/atlas-units.md`) and CBSAs in the 57 largest metros: **subregions** in the 26 CBSAs of 2.5M+, and **districts** (an optional finer view) in those subregions and in mid-size CBSAs. Both are unions of atlas units, so every figure the atlas holds for units (QCEW, BEA, ACS, LODES) adds up to them with no new allocation.

The plan (*Metro Economic Atlas: Index Framework and Integration Plan*, sub-metropolitan units, decided 2026-11-21) set the rules below. They were written when pieces covered counties of 1.5M+ at 0.4–1.5M; pieces now cover counties of 1.0M+ at about 0.8M (0.45–1.1M), which simplifies districts. Overrides of the plan are marked **Change** with the reason.

## Ladder

tract → county / county piece (atlas unit) → district (optional view) → subregion → CBSA / OMB metropolitan division (overlay) → CSA → flow region / megaregion.

Outside the covered metros both new levels fall through to the CBSA (a county outside any CBSA falls through to itself). Delineations: OMB July 2023 (Census `list1_2023.xlsx`), which already uses Connecticut's planning regions; populations: Vintage 2025.

## Facts (Vintage 2025, OMB 2023)

- 26 CBSAs of 2.5M+ hold 145.8M residents; 13 have OMB metropolitan divisions. 30 CBSAs of 1.0–2.5M hold 49.2M; 9 of them are 2.0–2.5M. These match the plan's counts.
- Five divisions exceed the 3.5M subregion cap: New York–Jersey City–White Plains 12.3M, Los Angeles–Long Beach–Glendale 9.69M, Chicago–Naperville–Schaumburg 7.21M, Dallas–Plano–Irving 5.74M, Atlanta–Sandy Springs–Roswell 5.04M. Four counties exceed it on their own: Los Angeles 9.69M, Cook 5.19M, Harris 5.05M, Maricopa 4.69M; they can only be split with pieces.
- Two divisions fall under the 0.6M floor: San Rafael 0.25M, Rockingham County–Strafford County NH 0.46M.
- 13 of the 26 have no divisions, among them Houston 7.90M, Phoenix 5.23M and Riverside–San Bernardino 4.77M.
- The 26 CBSAs contain 113 pieces and 67 other counties of 0.35M+ (180 units that can stand as districts), plus 15.5M residents in smaller counties.

## Subregions (plan rules kept)

1. **Where:** every CBSA of 2.5M+ (26). Nested in the CBSA. The nine CBSAs of 2.0–2.5M get districts, not subregions.
2. **Size:** 0.6–3.5M, aiming at 1–2.5M.
3. **Built from** whole counties or county pieces (atlas units), starting from OMB divisions:
   - a division of 0.6–3.5M is a subregion;
   - a division over 3.5M is split into subregions by grouping its units on LODES commuting (the pieces method: modularity with compactness, contiguity, job centres whole);
   - a division under 0.6M joins the neighbouring division its residents commute to most (San Rafael joins San Francisco–San Mateo–Redwood City; Rockingham–Strafford joins Cambridge–Newton–Framingham);
   - a CBSA without divisions is grouped the same way from its units.
4. **Counties named in no division** join the non-core subregion their residents commute to most. (In the 2023 delineation every county of a divided CBSA is in a division, so the rule has no case to apply to.)
5. **Merges kept from the plan:** Outer Virginia into Northern Virginia & Jefferson WV; Adams & Broomfield into Denver, Jefferson, Adams & Broomfield. Re-checked on Vintage 2025 figures before freezing. **Outcome:** the Arlington–Alexandria–Reston division (3.25M, all of Northern and outer Virginia with Jefferson WV) is within the limits and stays one subregion, which is the plan's merge. Adams & Broomfield form one district, and the subregion is the plan's Denver, Jefferson, Adams & Broomfield (1.99M, with Park, Clear Creek and Gilpin), beside South Metro Denver (Arapahoe, Douglas, Elbert; 1.10M). The first build, with the pieces' compactness weight, had put Jefferson with Douglas instead (see How subregions are made).
6. **Change: subregions are unions of districts.** The plan's ladder puts districts under subregions; the build makes it exact by grouping districts (not raw units) into subregions, so no district crosses a subregion line.

## Districts

1. **Where:** in subregions over 1.5M, and in CBSAs of 1.0–2.5M that yield two or more districts. Elsewhere the district level falls through to the subregion or CBSA.
2. **Size:** 0.35–1.5M.
3. **Change: a district is an atlas unit of 0.35M+, or a group of smaller counties.** Every piece (0.45–1.1M) and every county of 0.35M+ is a district on its own; counties under 0.35M join, by LODES commuting, an adjacent district in the same subregion (or CBSA), or form their own district once a contiguous group reaches 0.35M. The plan seeded districts from planned pieces (max(2, round(pop ÷ 1.2M)) per county of 1.5M+); the built pieces replace that seeding, and splitting or merging pieces again would make districts disagree with the units every figure is built on.
4. **Change: mid-size CBSAs by rule, not by list.** The plan kept 14 mid-size CBSAs whole. Under the current pieces two of them now split by rule: Raleigh (Wake County is two pieces) and Salt Lake City (Salt Lake County is two pieces). The rule "a CBSA of 1.0–2.5M gets districts when it yields two or more" is applied as written, and the list is whatever the rule gives.
5. **Change: expected count.** The plan counted 181 districts (143 in the large CBSAs, 70 depending on tract pieces). With pieces at about 0.8M, districts in the large CBSAs start from 180 units of 0.35M+ before small counties are grouped, so roughly 190–200 there; the exact count comes from the build.

## Release 1.8 (2026-12-07): districts of about 1M and over broken up

Asked for 2026-12-07 ("break up districts approximately 1 mn and over, with discretion"), piloted in Atlanta, Dallas–Fort Worth, Los Angeles, Louisville and Austin, then taken nationally with the owner's decisions: split at 0.95M, curated names, official neighbourhoods up to 45k (community areas), districts redrawn across each metro.
- **Where.** A CBSA is redrawn when `build_metros.py` leaves any district of 0.95M or more (`SPLIT_AT`): 42 of the 113 metro areas. The others keep their unit-built districts and sub-metros unchanged.
- **Blocks.** Districts in a redrawn CBSA are built from the subareas (PUMA parts) of every unit that has them, and from whole units otherwise, so a district boundary can now cut a county or county piece. Block populations are the atlas indicators' subarea estimates (tract 2025 estimates, scaled to the unit and rounded by largest remainder), so district figures agree with the indicator tables to the person.
- **Districts.** `regions/metros/redraw_districts.py`, run by `build_metros.py` after its unit-level pass: k = max(districts today, ⌈pop ÷ 0.9M⌉, round(pop ÷ 0.65M)) contiguous groups of 0.35–0.9M. Restarts of population-weighted k-means on block centres, made contiguous, then single boundary moves while the objective rises: commuting kept inside (LODES 8, two-way flows between blocks) − 0.6 × imbalance − 0.06 × mean isoperimetric excess − 0.08 × extra (unit, district) pairs − a steep size penalty; then a repair pass moves boundary blocks until every district is within the limits. Water: a part of the metro cut off from the rest (Marin, islands) is linked to the nearest block outside it. Result: **240 districts** in the 42 metros (median 638k, 355k–898k; median work-inside 33%), 365 in all, 271 in the district view.
- **Sub-metros.** In redrawn CBSAs of 2.5M+, the new districts are regrouped into round(pop ÷ 1.8M) sub-metros of 1–3M by the same method, with compactness bounded (1 − Polsby–Popper) and weighted more: **67 sub-metros** there (1.12M–2.25M), 85 in all.
- **Split units.** 72 atlas units now lie in two or more districts. `crosswalk_unit_metro.csv` gives each the district and sub-metro holding most of its people and `split=True`; `crosswalk_subarea_metro.csv` places each subarea of a split unit. Indicators, Housing's level medians and the Metro Viewer add split units by subarea; the pillar views share a split unit's values among its districts by its subareas (the pillar's own subarea values where its unit file has them, otherwise the same allocation keys one level down; `units.json` `parts`).
- **Listed facilities.** The area panels list named facilities (hospitals, banking headquarters, advisers, nonprofits, labs, refineries, power plants, parks, theme park complexes, airports, ports) from detail files that place each in a county. `regions/atlas/build_list_places.py` (`make lists`) places the 2,993 of them in counties with pieces or subareas in their block (subarea, else unit), from the sources the pillar builders place their points with (CMS ZIPs, FDIC headquarters cities, Form ADV and USAspending addresses, hand-placed sites, EIA-860 and FAA points, NPS boundaries); 2,909 are placed (`data/geo/list_places.json`). At the atlas levels a facility is listed in the one area holding it (or, for parks, labs and complexes that cover ground or have several sites, by its share there), so a unit split between districts no longer lists its facilities in each, and a county piece now lists its own (before, pieces listed none). The 84 not located keep their county, as before.
- **Frozen assignment.** `district_blocks.csv` records the released block → district → sub-metro assignment. A rebuild starts from it and only repairs it to the limits, so a small change in an input does not reshuffle districts (the optimisation has many near-equal solutions: changing the subarea population source alone moved about 100 of 240 districts before the assignment was frozen). A CBSA newly crossing 0.95M, which the file does not cover, is drawn afresh.
- **IDs.** Registry rows gain `basis` (units or blocks). A redrawn area keeps the ID of a unit-built area it matches (90%+ of the residents of each in the other: 60 districts and 10 sub-metros, among them Buckhead & North Fulton and Baltimore City); 180 districts and 57 sub-metros take new IDs (since 1.8); 129 unit-built district IDs and 53 sub-metro IDs are marked `redrawn`. Blocks-based IDs follow their anchor block (the largest).
- **Names.** All 237 new areas have curated names (`metro_names.csv`), written per metro from the member subareas and checked for uniqueness in the metro: counties where a district is one county ("Cobb County", "Kane County"), else parts of counties and cities ("North Gwinnett, Lawrenceville & Barrow", "Central & Eastern San Francisco"), regional names in local use ("Antelope Valley", "Northern Kentucky & Dearborn"). After the repair pass moved Bloom & Rich Townships (Chicago Heights) into the Lake County, Indiana district, it was renamed "Hammond, Gary & Chicago Heights".
- **Checks.** `check_metros.py` adds: no district of 0.95M+; contiguity of redrawn areas on the redraw's block adjacency; split units (a unit is split exactly when its subareas lie in two or more districts or sub-metros, all its subareas listed, populations adding up). All checks pass. A rebuild against the registry and `district_blocks.csv` reproduces every output byte for byte.

## Release 1.9 (2026-12-08): districts from community areas, local coherence

Asked for 2026-12-07 ("some of the districts from the last pass need revision, New York for example": local coherence with more weight on water and state lines and less on equal population; coherence of the sub-metro, district and community-area ladder; finer granularity, with experimental or inferential methods labelled as such). Reviewed with diagnostics and a pilot in nine metros, then taken nationally with the owner's decisions: adopt the coherent-parts method, in every metro with districts, sub-metros kept at 1–3M.
- **Where.** Every CBSA where `build_metros.py` leaves two or more districts, or one of 0.95M+, outside Puerto Rico: **62 metro areas** (42 in 1.8). Puerto Rico keeps its 1.8 districts (no community areas); the other metros keep their single unit-built district.
- **Blocks.** Community areas (10–35k; official neighbourhoods to 45k), so a district nests the community areas exactly and its boundary can follow neighbourhoods inside a subarea. Block populations are the indicators' (tract 2025 estimates rounded within the parent subarea or unit).
- **Adjacency.** From 2020 tract boundaries (`tract_land.py`): two areas touch where their tracts share a boundary, on land or across water, or lie within 2 km across water (the Narrows, bays). They are *joined on land* where the shared boundary has 0.15 km+ of land, or the water between them is under 0.5 km (a bridged river); parks, islands and water tracts (98xx, 99xx) do not join land.
- **Coherent parts.** Each CBSA is first cut into parts: areas joined on land within one state. A part under 200k joins the touching part it shares most commuting with (the nearest when it touches none). Inside each part, a county of 350k+ (250k+ since 1.9.1) is drawn on its own, so its districts never cross its line (added after the pilot, when the optimiser still mixed New York's boroughs; kept by the owner, 2026-12-08); smaller counties are drawn together (a group under 350k joins its touching neighbour with most commuting), and a county's detached pieces (Brookline) join the part they touch. The CBSA's district count, k = max(districts today, ⌈pop ÷ 0.9M⌉, round(pop ÷ 0.65M)), is shared among the parts.
- **Districts.** Within a part, as in 1.8 (restarts of k-means, single boundary moves, repair to 0.35–0.9M), with the objective rebalanced towards local coherence: commuting kept inside − 0.2 × imbalance (was 0.6) − 0.06 × compactness − 0.15 × extra (county, district) pairs − 0.05 × extra (subarea, district) pairs − 0.3 × extra (state, district) pairs − 1.0 × share of residents off the district's largest land-joined part − the size penalty. A part of 200–350k cut off by water or a state line stands as one district (`size_exception`: Marin 254k, the Mississippi side of Memphis 278k, Southern Indiana 312k). The repair pass now tries every district outside the limits and can move a community area together with the parts it would cut off.
- **Sub-metros.** Regrouped from the districts as before (round(pop ÷ 1.8M), 1–3M, compactness bounded), with the state term at 1.0 and the water term at 1.0 on the districts' touching and land pairs.
- **Result.** 332 districts in the 62 metros (median 594k, 254k–896k), **386 in all** (247 in the district view); **86 sub-metros**. Outside Puerto Rico, districts with 2%+ of residents across wide water fall from 24 to 17 and those crossing a state line from 19 to 11; New York has none of either (5 and 3 before, plus 4 sub-metros): its districts follow the boroughs and counties (Manhattan in three, Brooklyn and Queens in four each, the Bronx in two, Staten Island its own), and Staten Island's sub-metro is Brooklyn's, across the Narrows. The remaining flags are single-district metros (Augusta, Chattanooga, the Space Coast) and districts that must cross water (New Orleans' West Bank, Kent Island).
- **Split areas.** 123 atlas units lie in two or more districts; a subarea can now be split too. `crosswalk_community_metro.csv` places every community area; `crosswalk_subarea_metro.csv` places every subarea of a split unit (its majority district, `split=True` when divided); indicators, Housing's level medians, the pillar views (`units.json` `parts`) and the listed facilities add a split subarea, or a split unit without subareas, by its community areas (QCEW, BEA and pillar values by the same keys two levels down: modelled).
- **IDs and names.** A district or sub-metro keeps the ID of a current one it matches (90%+ of the 2025 tract-estimate residents of each in the other); registry `basis=communities`. 307 new areas were named by hand from briefs (member community areas, counties, overlap with the released names), unique in each metro; two kept names that no longer fit were corrected (Will County; Hamilton County, Indianapolis).
- **Frozen assignment.** `district_blocks.csv` now holds community areas; a rebuild reproduces every output.
- **Checks.** `check_metros.py`: sizes allow the recorded exceptions; contiguity on the community areas' tract adjacency (with the 2 km water links); split units and subareas against their community areas. All pass, as do `check_indicators.py` (additivity with community members), `check_app.py` and the smoke tests.

## Release 1.9.1 (2026-12-08): districts down to 250k, subareas nested

Asked for 2026-12-08 ("allow districts down to 250k where it adds local coherence, especially in mid-size and smaller metros; then reconcile subareas"), with the owner's decisions: the 250k floor reaches the smaller metros too; subareas reconciled both ways (districts follow subareas, and the subareas still cut are re-cut).
- **Floor.** Districts may be 250k–0.9M (were 0.35–0.9M). The county rule follows: a county of 250k+ is drawn on its own, and a group of smaller counties of 250k+ stands as its own part; a part of 200–250k cut off by water or a state line stands alone (`size_exception`: Augusta's South Carolina side, 211k).
- **Every metro.** All 111 metro areas outside Puerto Rico are drawn from community areas. A metro gains districts only where its parts give them (the district count rule is unchanged): 16 metros of 0.5–0.9M that had one district now have two or more (a 250k+ county and the rest, or the two sides of a state line), (Albany, Albuquerque, Augusta, Bakersfield, Baton Rouge, Boise, Charleston, Columbia, Durham–Chapel Hill, Northwest Arkansas, Harrisburg, Kiryas Joel–Poughkeepsie, Little Rock, McAllen, Ogden, Winston-Salem); ten larger metros gain one or two districts where a 250k+ county now stands alone (Atlanta, Charlotte, Chicago, Cincinnati, Jacksonville, Oklahoma City, Raleigh, St. Louis, Virginia Beach, Washington).
- **Subareas first.** Inside each part that needs several districts, districts are drawn first from whole subareas (whole units where a unit has none), and only where no such grouping fits the limits from community areas; the subarea term rises to 0.5. Districts now cut no subarea (40 in 1.9).
- **Subareas re-cut (pieces release 1.9.1).** Two small parts that districts cannot share with their subarea are kept apart as their own subareas (`regions/pieces/subarea_apart.csv`): Cohasset (25021-00904b, 8.4k; a detached part of Norfolk County joined on land only to Plymouth County) and Vashon Island (53033-03-23308b, 11k; ferries to West Seattle and Tacoma). Their old subareas become "Weymouth, Braintree & Randolph" and "Federal Way & Des Moines". 1,623 subareas; community areas unchanged except their IDs in those two subareas.
- **Result.** 409 districts in the 111 metros (median 581k; 74 under 350k), 414 in all (295 in the district view); 86 sub-metros. Districts across wide water: 18 (17 in 1.9), across state lines: 10 (11); a crosswalk of every community area, subarea and district now nests exactly: community area ⊂ subarea ⊂ district ⊂ sub-metro.
- **IDs and names.** A fresh redraw matches IDs only by the 90% rule (no longer following anchor blocks, which kept a few names on areas that had moved). 220 areas changed by more than 10% and took new IDs; 259 areas were named by hand (84 of them reusing names written for an earlier run of the same areas), and three kept names that no longer fit were corrected (Loudoun & Jefferson; Suffolk County; West End & West Fontana). Pillar and context values of the two re-cut subareas are shared between their parts by the community keys (`regions/pillars/split_subareas.py`: jobs for the pillars, residents for the context views; modelled, about 20,000 residents).

## Pieces release 2.0 (2026-12-08): no split units

The atlas units were re-cut at the 1.9.1 district lines (`docs/specs/county-pieces.md`, Release 2.0), so the districts and sub-metros are unchanged but no unit is split any more: `crosswalk_subarea_metro.csv` is empty (header only), every unit has `split` False, and `units.json` has no `parts`. The frozen `district_blocks.csv` and the registry anchors were renamed to the 2.0 community IDs by `recut_pieces.py`; `build_metros.py` (frozen redraw) reproduces the 414 districts and 86 sub-metros, and every check passes.

## Release 2.1 (2026-12-08): natural sub-metros

Owner request: sub-metros that reflect natural subdivisions (New York's boroughs, Los Angeles's valleys), with a less rigid size, each still large enough for two or more districts.
- **Method.** Districts are unchanged. In the 26 metro areas of 2.5M+, sub-metros are curated unions of districts in `regions/metros/subregion_plan.csv` (`cbsa, district_id, submetro, name, note`), read by `redraw_districts.py` in place of the commuting regrouping (frozen districts only). A local review, metro by metro, grouped districts by boroughs and big cities (or clear halves of them), counties, valleys and regions with names residents use, then official planning regions, with commuting as supporting evidence; contiguous on land or across 2 km or less of bridged water; a state line crossed only where the area is one (Northwest Indiana with the Southland, Southern New Jersey, Clark County WA, York County SC, New Castle DE with Chester County).
- **Rules and checks.** Two or more districts each; a soft 0.5-4.5M (`check_metros.py` PLAN_LO, PLAN_HI); every sub-metro shows its districts (district view = two or more districts), so 381 districts are in the view (295 before). Names come from the plan (curated); the old subregion rows of these metros left `metro_names.csv`.
- **Owner decisions.** Natural subdivisions over the 1-3M band. Staten Island joins Brooklyn: 28% of its resident workers commute to Brooklyn districts, 26% to Manhattan, under 5% to any New Jersey district.
- **Result.** 95 sub-metros (86 before), from 0.67M (Metro East, St. Louis) to 3.16M (Brooklyn & Staten Island). Residents working inside their sub-metro: 51.2% (population-weighted), against 54.2% for the commuting-drawn set, the price of natural lines and more sub-metros.
  - New York: Brooklyn & Staten Island (3.16M, 5); Queens (2.36M, 4); Bergen & Hudson (1.71M, 3); Manhattan (1.66M, 3); Suffolk County (1.55M, 2); Essex & Union (1.50M, 2); Lower Hudson Valley (1.47M, 3); The Bronx (1.41M, 2); Nassau County (1.40M, 2); Middlesex, Somerset & Hunterdon (1.37M, 2); Monmouth & Ocean (1.32M, 2); Passaic, Morris & Sussex (1.20M, 2)
  - Los Angeles: North Orange County (1.93M, 3); San Gabriel Valley (1.88M, 3); South LA (1.54M, 2); Westside & South Bay (1.46M, 2); Central LA & Eastside (1.32M, 2); San Fernando Valley (1.31M, 2); Irvine & South Orange County (1.22M, 2); Santa Clarita & Antelope Valley (1.11M, 2); Long Beach & Gateway Cities (1.08M, 2)
  - Chicago: Chicago North & West Sides (1.81M, 3); Southland & Northwest Indiana (1.49M, 2); DuPage & Kane (1.46M, 3); Chicago South Side (1.42M, 2); North & Northwest Cook (1.21M, 2); Lake & McHenry (1.04M, 2); Will & Kendall (1.01M, 2)
  - Dallas: Dallas County (2.66M, 4); Tarrant County (2.25M, 3); Collin County (1.30M, 2); Outer Counties (1.20M, 2); Denton County (1.07M, 2)
  - Houston: Central Houston (2.16M, 3); North Harris & Montgomery (2.11M, 3); Fort Bend & West Harris (1.71M, 3); East Harris & Bay Area (1.13M, 2); Galveston & Brazoria (0.79M, 2)
  - Atlanta: Cobb, Cherokee & West Metro (1.90M, 3); Fulton & DeKalb (1.87M, 3); Gwinnett & Forsyth (1.41M, 3); Southern Crescent (1.30M, 3)
  - Washington: Fairfax, Loudoun & Arlington (2.13M, 4); DC & Prince George's (1.84M, 3); Montgomery & Frederick (1.38M, 3); Prince William & Fredericksburg (1.12M, 2)
  - Miami: Miami-Dade (2.80M, 5); Broward (2.01M, 3); Palm Beach (1.58M, 2)
  - Philadelphia: Philadelphia & Delaware County (2.16M, 3); Montgomery & Bucks (1.53M, 2); South Jersey (1.40M, 3); Wilmington & Chester County (1.25M, 2)
  - Phoenix: Phoenix, Tempe & Scottsdale (1.93M, 3); East Valley & Pinal County (1.73M, 3); West Valley (1.57M, 2)
  - Boston: Boston & Cambridge (1.54M, 2); Essex & Southeast NH (1.29M, 2); Norfolk & Plymouth (1.22M, 2); Lowell & MetroWest (0.98M, 2)
  - Riverside: Riverside County (2.54M, 4); San Bernardino County (2.22M, 3)
  - San Francisco: San Francisco, Peninsula & Marin (1.82M, 3); Alameda County (1.64M, 3); Contra Costa County (1.17M, 2)
  - Detroit: Wayne County (1.77M, 3); Oakland & Livingston (1.49M, 2); Macomb & St. Clair (1.14M, 2)
  - Seattle: Eastside & Snohomish County (1.54M, 2); Pierce County & South King (1.47M, 3); Seattle, Renton & Burien (1.15M, 2)
  - Minneapolis: Minneapolis & West Metro (2.36M, 4); St. Paul & East Metro (1.43M, 3)
  - Tampa: Hillsborough, Pasco & Hernando (2.47M, 3); Pinellas (0.95M, 2)
  - San Diego: Central, South Bay & East County (2.14M, 3); North County (1.14M, 2)
  - Denver: Denver, North & West Metro (1.99M, 3); South Metro Denver (1.10M, 2)
  - Orlando: Orange County (1.53M, 2); Seminole, Lake & Osceola (1.43M, 3)
  - Charlotte: Mecklenburg (1.23M, 2); Cabarrus, Iredell & Gaston (0.96M, 2); York, Lancaster & Union (0.74M, 2)
  - Baltimore: Baltimore City, County & Harford (1.68M, 3); Anne Arundel, Howard & Carroll (1.17M, 2)
  - St. Louis: St. Louis City & County (1.27M, 3); St. Charles & Jefferson (0.87M, 2); Metro East (0.67M, 2)
  - San Antonio: Central & West San Antonio (1.45M, 2); North San Antonio & New Braunfels (1.36M, 2)
  - Austin: Williamson & North Austin (1.42M, 2); Central Austin & Hays (1.20M, 2)
  - Portland: Portland & Vancouver (1.34M, 2); Washington & Clackamas Counties (1.20M, 2)
- **Mismatches flagged by the review** (districts that straddle a natural line; districts were not changed): Los Angeles's central district and the Westside are one district each, so they pair with the Eastside and the South Bay; the northeast San Fernando Valley sits in the Santa Clarita district; Pacific Palisades and Brentwood sit in the West Valley district; Chicago's D36 and D34 take in near west suburbs (Melrose Park, Cicero, Berwyn); Seattle keeps the city whole at the cost of splitting South King County; Atlanta's D27 rings the east and south. Low-confidence groupings worth the owner's eye: Orlando's Seminole, Lake & Osceola (three counties joined through Lake), Dallas-Fort Worth's Outer Counties (Ellis and Parker with Kaufman and Rockwall), and Charlotte's three smaller sub-metros.

## Mid-size metros (owner, 2026-12-28): sub-metros from 1.5M where a metro divides naturally

Sub-metros were only drawn in the covered metros of 2.5M+. From 2026-12-28 a covered metro of **1.5-2.5M** gets them too, where it
divides naturally into 2-4 contiguous parts: a state line or water (Providence and Bristol County MA, Kansas City's Kansas side,
Hampton Roads' Peninsula, Northern Kentucky) or county sectors around a core county. Metros where one county holds about 75%+ of
residents (Las Vegas, San Jose, Raleigh) keep none. Each sub-metro has **350k+** residents and **two or more districts**; a part set
off by a state line or water may have one district, as a named exception (`SM_EXCEPT`). They are added metro by metro in the
geography reviews, first Sacramento (draft: Sacramento & Yolo County 752k, Sacramento County Suburbs 1.09M, Placer & El Dorado
Counties 634k). `regions/metros/check_metros.py` treats a metro of 1.5-2.5M with sub-metros as it does a 2.5M+ one (`MID_LO`,
`MID_PLAN_LO`); the Metro Viewer shows sub-metros wherever a metro has them.

## Metros under 1.5M (owner, 2027-01-01): four named metros get sub-metros

A screen of the 69 covered metros under 1.5M against the mid-size test (a natural division into parts of 350k+, each with two or
more districts) found about ten that could qualify: four where today's districts already fit (Little Rock, Albany, North
Port-Sarasota, Baton Rouge), six that would need district redraws (Charleston SC, Birmingham, Allentown, Greenville SC, Tulsa,
Richmond) and near misses with a part under 350k (Louisville, Memphis, Bridgeport, Boise, Grand Rapids). Ranked by what the split
shows that the metro average hides (2024 presidential margin and median household income of each part), the owner chose four:

- **Little Rock** (30780): Pulaski County (405k, D+28, $67k) / Faulkner, Saline, Lonoke and the rest (373k, R+41, $73k); districts fit. After its review the owner kept today's boundaries (2027-01-01): Little Rock keeps no sub-metros and leaves `MID_NAMED`.

Later the same day the owner skipped sub-metros for the remaining reviews (Baton Rouge and Birmingham included): those reviews cover districts, sub-districts and names only. Memphis, already installed (release 3.48), is the one metro under 1.5M with sub-metros; `MID_NAMED` holds only 32820.
- **Baton Rouge** (12940): East Baton Rouge (456k, D+18, $67k) / Livingston, Ascension and the rest (433k, R+41, $80k); one district crosses the river.
- **Birmingham** (13820): Jefferson County (666k, D+16) / Shelby, St. Clair and the rest (532k, R+57); needs a fourth district.
- **Memphis** (32820): Tennessee (1.02M, D+26) / DeSoto and the Arkansas side (324k, R+15): the state line, a named exception under the 350k floor.

Left out as low value: Sarasota-Bradenton and Allentown (two halves near twins), Albany (would part Troy from Albany), Louisville
(Southern Indiana is already its own district), Bridgeport; Charleston, Tulsa, Boise and Greenville were medium value. They are added
in each metro's review; `check_metros.py` checks them as mid-size metros (`MID_NAMED`).

## Build and outputs (same machinery as pieces)

- `regions/metros/build_metros.py`: districts, then subregions, from atlas units, LODES county-to-county and piece-to-piece commuting, OMB 2023 delineations and Vintage 2025 populations; contiguity on land; compactness term; job centres stay whole (they already sit inside pieces).
- Registry with stable IDs and anchor-tied names, as for pieces: subregion `<CBSA code>-S<nn>`, district `<CBSA code>-D<nn>`. Names: established names where they exist (OMB division titles, county names), otherwise direction plus anchor places.
- Outputs: `crosswalk_unit_metro.csv` (atlas unit → district → subregion → CBSA / division / CSA), summaries and GeoJSON for both levels, and a checks script (nesting, size limits, contiguity, every unit in a covered CBSA assigned exactly once). Figures for districts and subregions are sums of unit figures, never re-allocated.
- Released with the pieces' versioning: the metros build pins the pieces release it reads.

## Decisions (taken as proposed, 2026-11-27)

1. **District = piece** (proposed) or merge pieces back toward the plan's ~1.2M districts. Proposed: keep pieces as districts; merging would discard the finer geography the pieces now give and leave two competing ~1M layers.
2. **Mid-size CBSAs by rule** (proposed: Raleigh and Salt Lake City then get districts) or keep the plan's list of 14 whole CBSAs as written.
3. **Splitting the five oversized divisions and the 13 undivided CBSAs** by commuting (proposed) or by hand with local planning regions (for example, LA by SPA groups, Houston by H-GAC subregions) where a source exists and fits the sizes.
4. **Small divisions:** San Rafael (0.25M) and Rockingham–Strafford (0.46M) join their neighbour by commuting (proposed), or stay as named exceptions below the floor.

## Built

`python3 regions/metros/build_metros.py --cache DIR`, then `check_metros.py --cache DIR` (coverage, nesting, sizes, view rule, contiguity, totals, registry, files, names: all pass). The build is deterministic (fixed hash seed) and a rebuild against the registry reproduces every output byte for byte.

**Inputs.** Atlas units (`regions/units`); OMB July 2023 delineation (`list1_2023.xlsx`); LODES 8 OD main and aux, all jobs (JT00), 2024 for 39 states and 2021 for Michigan (latest published), residents to jobs, tract to unit. Adjacency: unit shapes buffered by 0.01° (about 1 km; shapes are simplified and some neighbours face each other across rivers), within the CBSA; a part cut off from the rest of its CBSA links to its nearest unit. Inputs are logged and pinned in `regions/pieces/inputs/manifest.csv` (629 inputs).

**How districts are made.** Within each region (an OMB division after the two small ones joined their neighbours, or the whole CBSA where it has no divisions or is under 2.5M), every unit of 0.35M+ starts as a district. First, a unit under 0.35M that lies inside the outline of one larger neighbour (90%+ of its area, the neighbour's holes filled) joins that neighbour: only Manassas and Manassas Park, both inside Prince William County, meet this test, and they join the Prince William district rather than the Fairfax district that commuting had given them. Then groups under 0.35M, smallest first, join the adjacent group their residents commute to most, never past 1.5M. Where that greedy order still leaves a district outside 0.35–1.5M, the region is grouped by the pieces' engine (modularity with the compactness term, contiguous, no two 0.35M+ units together), trying each feasible number of districts and keeping the best score. On pieces release 1.0.1 only Indianapolis needed this (the greedy joins piled eight counties onto a whole Marion County, 1.80M); since release 1.1 splits Marion, no region needs it: Indianapolis has North & East Indianapolis & Suburbs (0.88M), Downtown & South Indianapolis, Hendricks & Johnson (0.93M) and Hamilton & Tipton (0.40M).

**How subregions are made.** A division of 0.6–3.5M is one subregion. A larger division, and every CBSA of 2.5M+ without divisions (at least two subregions), is grouped from its districts by the same engine, first within the aim of 1.0–2.5M, then 0.6–2.5M, then 0.6–3.5M, trying every number of subregions the band allows and keeping the best-scoring valid grouping. Every split region found a grouping within the aim, except St. Louis under its pin (below). The compactness weight is 0.25 here, not the pieces' 1.0: between large counties the shared boundary length is mostly empty land, and at full weight it outweighed commuting. Lowering it changed exactly two metros against the first build: Pinal joins the East Valley (41% of its workers commute there; 2.26M, beside West Valley & Central Phoenix, 1.85M), and Denver gets the plan's split. Weight 0.5 changed nothing. (A first build that fixed the number at pop ÷ 1.75M and used the 0.6–3.5M limits directly gave lopsided results, such as Phoenix at 3.17 / 1.12 / 0.93M, and was dropped.)

**Rule variants tested and not adopted** (2026-11-27, against all 56 CBSAs): dropping the 1.0M floor of the aim (almost every split became a large core plus a small leftover: Denver 2.48 / 0.61M, Austin, Portland, San Diego, Orlando); after the greedy joins, moving each small county to the adjacent district most of its out-commuters reach (about 20 moves, mixed: Lincoln and Warren MO jumped to the St. Louis County district, leaving St. Charles alone, and Suffolk VA could not move without breaking contiguity); joining the strongest commuting tie first instead of the smallest county first (pulled districts into their cores: Norfolk, Virginia Beach, Chesapeake and Portsmouth became one district, Kansas City's Northland disappeared, Atlanta needed the fallback). `build_metros.py --set NAME=VALUE --out DIR` rebuilds with a changed rule constant into another folder, from cached flows in seconds.

**Local adjustments** (`metro_pins.csv`: level, unit_id, with_unit, name, reason; checked by the same size, contiguity and nesting checks). A district pin puts its two units in one group before the small counties are joined (so the joins work around it); a subregion pin groups the two units' districts as one node before the subregions are made:
- Hampton Roads: Suffolk, Isle of Wight, Surry and Gates join the Chesapeake–Portsmouth district (Chesapeake, Portsmouth & Western Tidewater, 0.56M), leaving the Virginia Peninsula (0.55M). Suffolk sends 44% of its workers to the Southside cities and 13% to the Peninsula; the smallest-first joins had carried it to the Peninsula through Isle of Wight, whose workers split between the two.
- St. Louis (since pieces release 1.1, which splits St. Louis County):
  - Districts: St. Louis City & North County (0.79M; 32% of the city's workers go to the North & Central piece, 16% to West & South County, 2% to Metro East); Metro East (Madison, St. Clair, Monroe and four smaller Illinois counties, 0.67M); West & South County, Jefferson & Franklin (0.82M); St. Charles, Lincoln & Warren (0.54M). Pins: the city starts with the North & Central piece, and Madison and Monroe with St. Clair. Without them the Metro East counties, which commute into downtown, draw the city and the piece into one 1.45M district.
  - Subregions: St. Louis City, North County & Metro East (1.45M) and West County & Missouri Suburbs (1.36M); pin: St. Charles with the West & South piece. By commuting alone the grouping pairs the two St. Louis County pieces and the city (1.61M) and leaves St. Charles with Metro East (1.20M), the wrap-around around the core; it keeps 70% of commuting inside subregions against 63% here.
  - On release 1.0.1 (St. Louis County whole) the pins were Monroe to Metro East and St. Charles with St. Louis County.
- Kept on review: Riverside–San Bernardino's Deserts & Mountains (High Desert with the Coachella Valley; the Coachella Valley sends at most 4% of its workers to any other district, so no grouping has a commuting basis); the Minneapolis west-suburbs district reaching round Anoka (Sherburne sends 34% of its workers into it against 11% to Anoka's district, Mille Lacs 25% against 10%); Atlanta city split between districts (it spans Fulton and DeKalb counties).

**Counts (Vintage 2025).**

| | Plan | Built |
|---|---|---|
| CBSAs covered | 56 (26 of 2.5M+) | 56 (26 of 2.5M+), 539 atlas units |
| Subregions | 94 | 81, 0.72–3.25M; 65 within 1.0–2.5M, 9 whole divisions above it, 7 below 1.0M |
| Districts in the 26 large CBSAs | 143 | 192, of which 145 in the district view |
| Mid-size CBSAs with districts | 16 (38 districts) | 20 (48 districts): the plan's 16 plus Raleigh, Salt Lake City, Hartford (pieces 1.1) and Buffalo (pieces 1.3) |
| Mid-size CBSAs kept whole | 14 | 10: Birmingham, Fresno, Grand Rapids, Greenville, Louisville, Memphis, Omaha, Rochester, Tucson, Tulsa |
| Districts in the district view | 181 | 193, 0.36–1.39M |

Subregions are fewer than planned because subregions now group whole districts (0.35–1.5M) rather than raw units, and because whole divisions of 2.5–3.5M (Nassau–Suffolk 2.95M, Cambridge–Newton–Framingham 2.96M, Arlington–Alexandria–Reston 3.25M, Anaheim–Santa Ana–Irvine 3.15M, Oakland–Fremont–Berkeley 2.81M, Miami 2.80M, Fort Worth–Arlington–Grapevine 2.74M, Warren–Troy–Farmington Hills 2.62M, Lakewood–New Brunswick 2.56M) stay whole, as the plan's rule says.

**IDs and names.** `<CBSA>-S<nn>` and `<CBSA>-D<nn>`, numbered by size at first build and tied in `metro_registry.csv` to an anchor unit (the group's largest), kept across rebuilds as for pieces; when an anchor county is later split into pieces, its largest piece becomes the anchor (so Fort Bend's subregion and the larger halves of Bergen, Prince George's, Marion and the Capitol Region kept their IDs in 1.1). Names are curated in `metro_names.csv` (id, level, name, confidence, note), keyed by ID so they survive rebuilds; the build writes the curated name to `name`, keeps the automatic one in `auto_name` and marks `name_source`, and the checks fail if an area lacks a curated name or two areas in a CBSA share one. The first set came from a review of all 323 names, 2026-11-27 (all subregions and 139 districts renamed; 261 at high confidence, 48 medium, 2 low). Rules:
- single-county district: "X County", with the state only where needed ("Lake County, IL"); places known by another name keep it (Denver, Baltimore City, Staten Island, District of Columbia; "Boston, Chelsea & Revere" for Suffolk County MA);
- several counties: "A, B & C", or an established regional name where it fits the composition (East Bay, East Valley, Northland, Long Island);
- a whole OMB division: its everyday name in place of the OMB title (Long Island, Central Jersey, East Bay, Orange County, Northern Virginia, Northwest Indiana); the OMB title is in the note;
- a mid-size CBSA that is one district: "Greater X" (Greater Louisville), or a common name (Buffalo Niagara, Rhode Island, Pima County);
- county pieces keep their reviewed names, except Dallas–Fort Worth D10, renamed "South Denton: Carrollton & The Colony" because Frisco names D09;
- a subregion that is a single district shares that district's name.
A second review (2026-11-27) of the 50 medium- and low-confidence names renamed 20 (for example Atlanta's "DeKalb, Clayton & I-20 East" to "DeKalb, Clayton, Rockdale & Newton", Minneapolis's "North & West Suburbs & Exurbs" to "Suburban Hennepin, Scott, Wright & Carver", Washington's "Loudoun & Lower Shenandoah Valley" to "Loudoun, Jefferson & Warren") and rated 46 of the 50 high. Four stay medium, for a local to confirm: Charlotte S01 "North & West Charlotte, Gaston & Cabarrus" (a Lake Norman name is possible), San Antonio D02 "West & South Bexar, Medina & Wilson", Indianapolis D03 "West & South Indianapolis, Hendricks & Johnson" (whether "Downtown" belongs in it) and New York D19 "White Plains, Northern Westchester & Putnam" (Port Chester and Rye). A third review (2026-11-27, against local usage) settled them, and all 331 names are now high confidence:
- **Charlotte S01 and San Antonio D02 are kept.** Locals use "Lake Norman" only for the lakeside towns, which leaves out Gaston, Cabarrus and Rowan. Alamo Ranch and the Far West Side are unincorporated Bexar County, and the "Side" names are for areas inside the city.
- **Indianapolis D03 becomes "Downtown, West & South Indianapolis, Hendricks & Johnson"**, using its piece's full name, so the district holding Downtown says so.
- **New York D19 becomes "Northern & Central Westchester & Putnam"**, its piece's name. It covers White Plains, the Sound Shore towns and the northern towns, and pairs with "Southern Westchester: Yonkers & New Rochelle".

**Files** (`regions/metros/`): `crosswalk_unit_metro.csv` (unit_id, unit_type, county_fips, cbsa, division, csa, subregion_id, district_id, district_view, pop2025, pieces_release); `districts.csv` and `subregions.csv` (ID, CBSA, name, pop2025, unit and district counts, district_view); `districts.geojson`, `subregions.geojson` (dissolved unit shapes); `metro_registry.csv`.

**Pieces release 1.1 (2026-11-27).** Rebuilt on the new atlas units (536 in the covered CBSAs): new districts South Bergen & Meadowlands / North & West Bergen (New York), Southern Prince George's & Charles / Northern Prince George's (Washington), Hartford, New Britain & Middletown / East of the River & North Capitol (Hartford, now with a district view), Indianapolis as above, and St. Louis as above; St. Louis's subregions and two districts took new IDs (41180-D02 and -S02 retired). Every other district and subregion is unchanged. 247 districts, 188 in the district view; 81 subregions; all checks pass.

**Open.** The subregion and district IDs were tidied once before any release (St. Louis S01/S02 and Denver S02 then named the adjusted areas). The metros build is not yet part of a numbered release.

**Map.** `regions/map.html`, Metro areas view: pick one of the 57 CBSAs; districts are filled by subregion (categorical slots in ID order) with subregion boundaries drawn heavier, numbered as in the table, with optional county and piece lines, zoom, and shading by work inside or residents. Districts outside the district view are greyed in the table. `districts.csv` and `subregions.csv` carry `work_inside` (employed residents whose LODES job is in the same area, cross-state commuting included) and districts carry `members` (unit names, largest first); `metro_units.geojson` holds the covered units' shapes for the map.

**Pieces release 1.2 (2026-11-27).** Districts follow the reshaped pieces in King, Tarrant, Orange CA, Harris, San Diego and Miami-Dade; their composition by unit changes only in San Diego (Mid-City, Kearny Mesa & East County replaces La Jolla, Poway & Encinitas as a district, 41740-D05; subregions Central, South Bay & East County and North County & North San Diego regroup), Dallas-Fort Worth (Wise joins Northeast Tarrant, Alliance & Wise) and Houston (subregions Inner Houston & Fort Bend and West Houston: Cypress, Memorial & Katy). District names that repeat a piece's name follow the piece. 247 districts, 188 in the district view; 81 subregions; all checks pass.

**Pieces release 1.3 (2026-11-27).** New districts from the new splits: St. Petersburg & South Pinellas and Clearwater & North Pinellas (Tampa); Buffalo & Southtowns and Amherst, Cheektowaga, Tonawanda & Niagara (Buffalo, now with a district view); Milwaukee North Side, Ozaukee & Washington and Milwaukee South Side & South Suburbs. Cook's districts follow its reshaped pieces (names updated; subregions South & Southwest Suburbs, Will & Grundy and Downtown, North Side & North Shore). Pierce and DuPage are now whole-county pieces, their districts unchanged. District names that repeat a piece's name follow the seven review renames. 250 districts, 193 in the district view; 81 subregions; all checks pass.

**Puerto Rico and San Juan (2026-11-27).** San Juan-Bayamón-Caguas (2.02M) is the 57th CBSA covered.
- **Commuting:** LODES does not cover Puerto Rico, so its commuting comes from the ACS 2016–2020 county-to-county flows (table 1, workers 16+; 670,799 workers between its 40 municipios). These are enough because every Puerto Rico unit is a whole municipio.
- **Districts:** the rules are unchanged, and no municipio reaches 0.35M, so all are joined by commuting into three districts, shown in the district view:
  - **D01** "San Juan, Carolina & the Northeast" (917k, 90% work inside)
  - **D02** "Bayamón, North Coast & Central Mountains" (620k, 61%)
  - **D03** "Caguas, Cayey & Humacao" (487k, 72%)
- **No subregions:** the metro is under 2.5M.
- **Names:** a local review kept all three, now high confidence. "The Northeast" follows the National Weather Service's Northeast zone and the Corredor Ecológico del Noreste; "North Coast" and "Central Mountains" are the tourism regions' English names; "Valle del Turabo" would cover only part of D03.
- **Other metros:** unchanged. All checks pass (57 CBSAs, 253 districts, 196 in the view, 81 subregions). Work-inside shares for San Juan use the ACS flows (2016–2020), not LODES 2024.

**The rest of Puerto Rico (2026-11-27).** Puerto Rico's other metros are all far below the 1.0M cover (Ponce 0.26M, Aguadilla 0.25M, Mayagüez 0.21M, Arecibo 0.18M, Guayama 0.06M), so the rest of the island, the 38 municipios outside San Juan-Bayamón-Caguas (1.16M), is one region of its own. It has the code `72999`, which is not an OMB area, and is districted like a mid-size CBSA, by ACS 2016–2020 commuting.
- **Districts:**
  - **D01** "Mayagüez, Aguadilla & Arecibo" (718k, 22 municipios, 90% work inside): the west, the north around Arecibo, and the inland towns.
  - **D02** "Ponce, Guayama, Vieques & Culebra" (443k, 16, 90%): the south coast from Guánica to Arroyo, with Vieques and Culebra.
- **Islands:** Vieques and Culebra are pinned to Patillas, the nearest unit of the region; their own neighbours, Ceiba and Fajardo, are in the San Juan metro.
- **Adjacency fix:** an island is now linked to the nearest unit already connected to the largest part. Before, the two islands, being nearer each other than the mainland, were linked only to each other. This changed nothing elsewhere.
- **Names:** a local review kept D01, because locals and the Health Department divide the area around Mayagüez, Aguadilla and Arecibo, and "Porta del Sol" would leave out a third of it. It renamed D02 from "Ponce, Guayama & the Island Municipalities": "Vieques & Culebra" is the fixed local pair, while "island municipalities" is an official description readers would not recognise. Both are now high confidence.
- **Totals:** all checks pass. 58 areas (57 CBSAs and this region), 255 districts (198 in the view), 81 subregions. With San Juan, every Puerto Rico municipio is in a district.

**Puerto Rico boundary review (2026-11-28).** A review of all 78 municipios checked where each one's out-commuters work (ACS 2016–2020 flows, also recomputed without San Juan city, which draws workers from the whole island) and local ties. The boundaries hold, with one move:
- **Naguabo** (23k) is pinned to Humacao's district (D03). Its out-commuters split evenly: 2,327 to D01 and 2,308 to D03. Without San Juan city, D03 leads 53% to 46%. Humacao is its largest destination and its hospital town, and they share a senate district.
- **Effect:** the move raises work-inside in both districts. D01 is now 917k and D03 487k.
- **Close calls left as they are:**
  - Aguas Buenas: as many workers to San Juan as to Caguas.
  - Toa Baja and Cataño: 66% and 79% to D01.
  - The mountain towns Comerío, Barranquitas and Orocovis: moving any of them to D03 lowers work-inside.
  - Gurabo: D03 leads once San Juan city is left out.
  - Nothing in the rest-of-island region is close.
- **Anchors:** Bayamón and Caguas send most of their out-commuters to San Juan, but they anchor their own districts and stay.

**Expansion to 500k+ (2026-11-30).** The Metro Viewer now covers every CBSA of 500k+ (OMB July 2023, Vintage 2025): 112 CBSAs and the rest of Puerto Rico, 113 metro areas (`COVER` in `build_metros.py`; 1.0M+ until now). The 55 new CBSAs (22.9M residents in those of 750k–1M, 17.8M in those of 500–750k) are districted by the same rule, so a metro is one district unless it has two groups of 0.35M+:
- **Districts:** 314 (206 in the district view), 59 new. Of the new metros, 51 are one district and four are two: Allentown-Bethlehem-Easton (Lehigh & Carbon; Northampton & Warren), New Orleans (Jefferson & River Parishes; New Orleans & St. Bernard), North Port-Bradenton-Sarasota (Sarasota County; Manatee County) and Urban Honolulu (Urban Honolulu & Windward Oahu; Leeward, Central & North Shore Oahu). No new metro reaches 2.5M, so subregions stay at 81.
- **Names:** single-district metros are named for the whole metro, as before (Greater Birmingham, Pima County): "Greater <city>" or the county or regional name in local use (Capital Region, Treasure Valley, Pikes Peak Region, Northwest Arkansas, Space Coast, Mid-Hudson Valley). All 59 are curated in `metro_names.csv`.
- **Unchanged:** the 255 districts and 81 subregions of the 58 earlier metro areas, their IDs, members and names. LODES OD now reads all 50 states and DC (`ABBR`). All checks pass.
- **Puerto Rico:** its other metros are still below the cover (Ponce 0.26M), so the rest of the island stays one region.

**Review fixes (2026-11-30).**
- **Baltimore:** subregion 12580-S01 is renamed "Baltimore City, Anne Arundel, Howard & Queen Anne's". Queen Anne's County, across the Chesapeake Bay Bridge, was a member but missing from the name. It is a member because most of its out-commuters work in Anne Arundel.
- **Districts across water:** a few districts join counties across open water when commuting does: Queen Anne's with Anne Arundel over the Bay Bridge, and Puerto Rico's Vieques and Culebra (above). Districts are grouped by commuting, so these joins stay.
