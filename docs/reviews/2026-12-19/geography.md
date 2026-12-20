# Local geography review: Metro Economic Atlas, geography release 3.3

Reviewer 5 of 5 (local geography). Scope: the 110 covered metros outside Puerto Rico, at four levels: 95 sub-metros, 612 districts, 2,158 sub-districts and 13,736 community areas (13,331 residential, 405 special). This is a review only. Nothing in the repository or any artifact was changed.

## Summary

The ladder is sound at the structural level:
- Nesting is exact. Every tract has one community area, one sub-district, one district and one sub-metro, and the CSV parent links agree with the tract crosswalk (0 mismatches).
- No community area crosses a county line, and no sub-district crosses a state line.
- No district is over its ceiling.
- Most units are compact. Polsby-Popper (PP) medians are 0.44 for community areas, 0.39 for sub-districts and 0.36 for districts.

Most of what remains wrong falls into five patterns:

1. **Stray tracts.** Eight residential community areas hold a tract that does not touch the rest of the area: 0.65k to 2.2k residents, 0.4 to 5.3 km away. One whole community area (Brunswick MD, 11.4k residents) sits 7 km from the rest of its sub-district. These are plain assignment errors and are easy to fix.
2. **Core cities drawn badly in mid-size metros.**
   - A one-sub-district "Central X" district surrounded by a horseshoe district 3 to 4.5 times its size: Denver, Indianapolis, Austin.
   - A ring district wrapped round the core: Bakersfield, Springfield MO, Lexington.
   - A principal city that fits under the district ceiling split between two districts that take in rural counties: Lexington-Fayette, Madison, Little Rock.

   The 3.1 rings test (activity centre outside the area) catches only some of these.
3. **Independent towns placed in a neighbouring city's units.** Lakewood OH has 12.8k residents in the "City of Cleveland" district. Decatur GA sits in an Atlanta downtown sub-district. Wauwatosa sits in "City of Milwaukee". Grand Prairie's 132k Dallas County residents sit in "Dallas: West & Southwest".
4. **Size outliers and single-child levels.**
   - Gig Harbor is a 74k district (target 500k).
   - 42 districts hold a single sub-district.
   - 19 sub-districts hold a single community area.
   - 13 sub-districts are below their size band, down to 10k (Micco).
   - Districts within one metro differ in size by more than 3 times in 20 metros.
5. **"Towns whole" not met at community level.** 60 towns of 5–35k are split between residential community areas, with 3k+ residents in the second part. Four special sites are each split into two community areas inside one sub-district (Philadelphia Navy Yard, Pittsburgh North Shore, two in Boston). Two Detroit sites have the same split, one of them across a sub-district line.

Los Angeles, the reference metro, is mostly clean. It still has one stray tract, in "Calabasas & Hidden Hills", left by the 3.3 rebuild.

## Findings ranked by severity

### High

**H1. Residential community areas containing a detached stray tract (8 non-island cases).** These tracts touch nothing else in their area, not even across water. They were measured with tract adjacency (`tract_land_v2.pkl`, any shared edge) and the distance between the shapes.

| Metro | Community area (ID) | Stray tract | Residents | Gap | What the tract is |
|---|---|---|---|---|---|
| Columbus | Grandview Heights & Marble Cliff (18140-SD007-06), in sub-district Upper Arlington & Grandview Heights (18140-SD038) | 39049008330 | 1,797 | 1.9 km | Columbus official area "Greenlawn/Frank Road", south of Franklinton |
| Charlotte | Mint Hill (16740-SD011-05) | 37119005616 | 2,034 | 2.5 km | Charlotte official area "Northeast Middle & Outer" |
| Los Angeles | Calabasas & Hidden Hills (31080-SD010-02) | 06037113235 | 1,686 | 5.3 km | LA County "Lake Manor"; probably left by the 3.3 tract rebuild |
| Toledo | Oregon (39095-00303-07) | 39095005602 | 948 | 3.6 km | |
| Little Rock | Sherwood (30780-SD004-07) | 05119002600 | 909 | 4.2 km | A North Little Rock city tract |
| Virginia Beach | Bay Island (47260-SD006-02) | 51810045000 | 1,345 | 4.2 km | |
| Fresno | Sunnyside (23420-SD013-02) | 06019001418 | 2,182 | 0.65 km | |
| Washington | George Mason (51059-01-60001-01) | 51059440504 | 653 | 0.36 km | |

- **Why it matters:** each shows on the map as an island of a distant area, and its residents' indicators are pooled with a place they are not part of. The Columbus and Charlotte tracts also carry the official neighbourhood they belong to, which conflicts with where they were placed.
- **Fix:** move each tract to the touching community area of its own official area or place (Columbus: Greenlawn/Frank Road area; Charlotte: the adjoining Charlotte area; Sherwood's tract: North Little Rock). Add a check that fails on any non-island detached part of a residential area, instead of passing it as a note.

**H2. Brunswick MD is detached from its sub-district.** Community area 47900-SD013-01 "Brunswick (Southwest)" (11,402 residents; tracts 24021775302 and 24021775400) belongs to sub-district 47900-SD089 "Frederick & Ballenger Creek". It lies 7.2 km south-west of Frederick and touches nothing else in it. It touches 47900-SD090 (Thurmont, Walkersville & Middletown) and SD092 (across the Potomac). SD089's PP is 0.18 because of it.
- **Fix:** move it to 47900-SD090 (the district does not change).

**H3. Lakewood OH is split, and part of it is in the City of Cleveland.** "East Lakewood (East)" (17410-SD022-02; 12,786 residents, all in Lakewood city) is in sub-district 17410-SD015 "Cleveland: West Park & Detroit-Shoreway" and district 17410-D14 "City of Cleveland". The rest of Lakewood (36k) forms 17410-SD030 "Lakewood", which is in district D16 (West Shore). Lakewood is an independent inner-ring city of 49k that fits any sub-district. The "City of Cleveland" label is also wrong as a result.
- **Fix:** move 17410-SD022-02 to SD030 (Lakewood becomes 49k and whole) and to district D16.

**H4. Downtown district inside a horseshoe district (cores split unevenly).** In each case the core city's downtown sub-district stands alone as a district, and a single sibling district wraps round it from one side of the city to the other.
- **Denver.** 19740-D17 Central Denver (155k; one sub-district) is surrounded by 19740-D14 "Denver: East, Southeast & Southwest". D14 has 596k residents and PP 0.083, the third-lowest of all 612 districts. It runs from Harvey Park (south-west) through Wash Park and Hampden to Park Hill and Green Valley Ranch (north-east). Sub-district SD028 (Capitol Hill, Wash Park & Hampden) is 286k, while SD030 is 84k.
- **Indianapolis.** 26900-D17 Central Indianapolis (168k; one sub-district) is surrounded by 26900-D15 "North, West & South" (524k). D15 runs from Washington and Pike Townships in the north, through the West Side, to Decatur and Perry Townships in the south.
- **Austin.** 12420-D22 Central Austin (162k; one sub-district) sits beside 12420-D16 "South Austin, West Austin & Lake Travis" (735k; about 92% of the 800k ceiling). D16 wraps the core from Lake Travis and Steiner Ranch round the south to Montopolis and Del Valle.

Within each city the two districts differ by 3.4 to 4.5 times. All three are mid-size metros of 2–3M. The maps are in `review5/geo/den.png`, `ind.png` and `aus.png`.
- **Fix:** cut each core city into two or three sector districts of similar size, for example Denver north/south of about 375k each, and Indianapolis Center plus north and south sectors. Or attach the downtown sub-district to the sector it faces. Add a "horseshoe" test: flag a district with low PP whose hull holds a sibling district.

**H5. Ring and crescent districts round small cores.**
- **Bakersfield.** 12540-D08 "Oildale, East Niles, Arvin & Shafter" (246k) surrounds 12540-D07 Bakersfield. Its activity centre falls 5.7 km outside it, inside D07. It takes in East Niles (a county pocket almost enclosed by the city) and Oildale. Its sub-district "Arvin, Lamont, Shafter & Taft" (120k) runs from Shafter in the north-west round to Arvin in the south-east.
- **Springfield MO.** 44180-D04 "Republic, Nixa & Bolivar" (226k) wraps the city on the west, north and south. It runs from Bolivar (Polk County, about 45 km north) to Nixa (south). Ozark, next to Nixa, is instead in 44180-D06 (117k, a size exception). 44180-D05 Springfield City (158k) is a single sub-district.
- **Lexington.** 30460-D05 "Jessamine, Woodford & Scott" (147k) is a crescent of three counties (south, west, north) whose activity centre lies 3.3 km outside it.
- **San Antonio.** 41700-D26 Medina & Bandera has its activity centre 5.3 km outside it.
- **Fix (Bakersfield):** put East Niles and Oildale with the core, and draw the outer district as north-west (Shafter, Wasco and Delano, which also absorbs the 96k Delano & Wasco district) and south (Arvin, Lamont, Taft).
- **Fix (Springfield):** pair north (Bolivar, Willard) and south (Nixa, Ozark).

### Medium

**M1. Principal cities under the district ceiling split between districts.**

| City | Residents (ceiling) | Districts it is split between |
|---|---|---|
| Lexington-Fayette (a consolidated city-county) | 330k (480k) | 30460-D04 with Winchester and Paris (Clark and Bourbon counties; 272k), and 30460-D06 South Lexington (115k; one sub-district; size exception) |
| Madison WI | 290k (480k) | 31540-D05 with Fitchburg and rural Green County, and 31540-D04 with Sun Prairie and Columbia County |
| Little Rock | 205k (480k) | 30780-D08, and 30780-D07 with Saline County and Maumelle (across the Arkansas River) |

This breaks rule 3 ("every town that fits stays whole") and "cores first" from 3.0. It also produces urban cores paired with rural counties: Madison D05 is 33% exurban or rural.
- **Fix:** one core district each, with outer-county districts round it. Lexington's surrounding counties could form two districts of about 100–150k.

**M2. Gig Harbor & Key Peninsula is a 74k district.** District 42660-D33 (activity 69k against a 500k target, 15%) has a single sub-district and is below the 100k minimum that `check_metros.py` sets. It passes only because it is flagged as a size exception. The peninsula's only land link is to Kitsap County, outside the metro; inside the metro it joins Tacoma by the Narrows Bridge.
- **Fix:** join it to 42660-D30 Tacoma & Fife (303k → 377k).
- Delano & Wasco (12540-D09, 96k) is the other district under 100k. See H5 for a home for it.

**M3. Towns that fit split between sub-districts.** 23 towns under 150k (large metros) or 100k (others) have 3k+ residents in a second sub-district. Examples:
- **Pearland TX** (122k; the Houston limit to stay whole is 312k): 26420-SD097 Central & East Pearland (63k) and SD096 West Pearland & Manvel (45k).
- **Franklin TN** (97k): 23k in 34980-SD025 Spring Hill & Thompson's Station.
- **West Palm Beach** (129k): 25k ("West Palm Beach (Far West, North)", 33100-SD026-10) in 33100-SD060 The Acreage & the Glades, an exurban unit.
- **Conway AR** (74k): 17k in 30780-SD015 Vilonia & Greenbrier.
- **New Braunfels** (121k): spread over three sub-districts.
- **Ocoee** (60k): 10k in Horizon West.
- **North Port** (96k): 12k in Venice.

The full list is in `towns.txt` (scratch).
- **Fix:** move the named community areas to the town's main sub-district where the sizes allow it.

**M4. Other incorporated towns inside units named for a city.**
- **Decatur GA** (24k, an independent city in DeKalb County) is in 12060-SD061 "Atlanta: Downtown, Midtown & Grant Park". It is the only non-Atlanta place in that unit, and it makes the sub-district cross the Fulton/DeKalb line.
- **Wauwatosa** (49k) is in 33340-SD015 and district 33340-D06 "City of Milwaukee".
- **Grand Prairie's Dallas County part** (132k, 19100-SD024 "Grand Prairie: East Side") is in 19100-D64 "Dallas: West & Southwest". Meanwhile 19100-D63 "Grand Prairie & Best Southwest" holds no Grand Prairie residents.
- Smaller cases:
  - Boerne & Kendall County (53k) in 41700-D19 "San Antonio: North & Northeast Side".
  - Key Biscayne (15k) in the "City of Miami" district.
  - South Salt Lake (26k) in "Salt Lake City: Downtown & West Side".

Enclaves (Hamtramck, Beech Grove, University Park) are consistent with the 3.0 enclave rule and are fine.
- **Fix:** move Decatur to a DeKalb sub-district. Rename the "City of …" districts, or move the suburbs out. Swap the Grand Prairie and D63 names.

**M5. Kansas City's Northland is split across the Missouri River and the state line.** Platte County MO (114k) is split: 66k (SD033 Platte City & KCI Area, SD034 Riverside & Weatherby Lake) is in 28140-D15 with Wyandotte and Leavenworth KS, across both the Missouri River and the state line. The other 48k is in D14 with Clay County. 28140-D17 also crosses the state line, joining Cass MO with Miami County and south Johnson County KS. Platte and Clay counties make up KC's Northland.
- **Fix:** a Northland district of Platte and Clay, and a Kansas-side district of Wyandotte and Leavenworth.

**M6. Towns under 35k split between residential community areas.** 74 towns of 5–35k are split; in 60 of them the second part holds 3k+ residents (`review5/geo/small_towns_split.csv`). The rule is "a town under 35k stays one area". Some splits follow the v2 compactness loosening, especially Northeast and Michigan townships, but many are plain cuts. Examples:
- Twentynine Palms (27k) is in three areas, two of them named "Twentynine Palms & Joshua Tree" and "Joshua Tree & Twentynine Palms".
- Northampton Township PA (26k) and Lower Paxton (28k) are each in two areas.
- Wallingford CT (25k) is in two.
- Moon Township (15k) is in two.
- Erlanger KY (15k) is in two.
- **Fix:** where the town plus its smallest pieces fit under 35k, re-merge; otherwise record the reason.

**M7. Duplicate or empty special and generated areas.**
- One special site cut into two community areas inside the same sub-district:
  - Navy Yard, Stadiums & South Philly Port: 42101-02-03231-09 and 37980-SD027-03 "(East)", both in 37980-SD070.
  - North Shore Riverfront & Chateau (Pittsburgh SD027).
  - Castle Island & Conley Terminal (Boston SD067).
  - West Roxbury Cemeteries (Boston SD064).
  - Ford World Headquarters Grounds (Detroit SD009).
  - North Taylor Industrial Area East and West (Detroit SD034).
  - GM Factory Zero is split across Detroit SD026 and SD032.
- A generated community area with no residents: 47900-SD011-07 "North Alexandria: Del Ray (East)" (tract 51510980000, 0 residents, 0.6 km²). The 3.1 repair of "an empty water tract in Alexandria" seems to have left it as its own area.
- **Fix:** merge each pair. Fold the empty area into its touching Alexandria area.

**M8. Special land-use areas with many residents, or a downtown classed as special.**
- UMD College Park Campus: 15.3k residents, half of College Park.
- Port Newark & Newark Airport: 6.0k residents, from tract 34013980100.
- East Bay & Ironton Industrial Area (Provo): 5.3k residents.
- Downtown Houston Core (48201980700): 2.4k residents and 72.7k jobs, labelled special "other".

Labelling these "special" or "industrial" hides real neighbourhoods and the main CBD of Houston.
- **Fix:** treat tracts with 1,500+ residents as residential, or give them a "campus or institutional housing" kind. Make Downtown Houston an ordinary area.

### Low

**L1. Very small sub-districts.** 13 are below their size band and 19 hold a single community area:
- 37340-SD011 Micco: 10k, a CDP, one area.
- 34980-SD024 Cannon County: 15k.
- 18140-SD035 Columbus: Far West & Lake Darby: 20k, one area.
- 42540-SD011 Dunmore & Moosic: 27k.
- 31140-SD001 Meade County: 31k.
- 26900-SD035 Geist & Fall Creek: 34k.
- 17410-SD030 Lakewood: 36k (fixed by H3).

**Fix:** merge Micco into 37340-SD009 and Lake Darby into a touching Columbus sub-district.

**L2. Oversized sub-districts.**
- 38060-SD057 Scottsdale & Fountain Hills: 328k activity, above the 300k limit.
- 45300-SD023 St. Petersburg: 302k. It is the only sub-district in its district, while Tampa has three; splitting it north and south would make the sub-district level useful there.
- 10740-SD012 Albuquerque: Near Heights & East Mountains: 229k, above the 210k limit, and mixes urban Albuquerque with the rural East Mountains.

**L3. Single-sub-district districts.** 42 districts hold one sub-district, so their district and sub-district views are identical. Examples: Central Denver, Central Indianapolis, Central Austin, St. Petersburg, Springfield City, City of Albany, South Lexington. Many are fine for whole cities, but most mid-size cores (see H4) would be better split.

**L4. Fulshear community area: one tract of 70.5k.** Community area 48157-01-04906-03 Fulshear, which is also sub-district 26420-SD080, is a single tract. That tract grows from 24.7k residents (2020) to a 70.5k estimate (2025), 2.9 times. This is twice the community ceiling, and the estimate looks high for a city of about 45k. Celina (North) (×3.1) and Melissa (×2.0) show the same effect. Flagged for the data reviewer; geographically it cannot be split while it is one tract.

**L5. Within-metro district spread.** The largest district is more than 3 times the smallest in 20 metros:

| Metro | Spread | Cause |
|---|---|---|
| Seattle | 10× | Gig Harbor |
| Bakersfield | 4.8× | |
| Los Angeles | 4.3× | |
| Dallas-Fort Worth | 4.3× | 19100-D54 Downtown, North & East Dallas (803k activity, 84% of the 950k ceiling) against D63 (186k) |

**L6. Water and island joins (known, mostly acceptable).**
- Queen Anne's County (54k, across the 7 km Bay Bridge) is in 12580-D06 Anne Arundel & Queen Anne's (PP 0.12).
- Vashon (King County, 11k) is in 42660-SD003 "Tacoma & Vashon", which crosses a county line.
- Smaller cases: Sanibel, Jamestown RI, Block Island, Fox Island, Pine Island, Catalina.

All are documented island notes. Queen Anne's is the only one large enough to consider an Eastern Shore unit for, but the metro has no other Eastern Shore county.

**L7. Small things.**
- Garden City ID (13k, wedged between Boise neighbourhoods) is in the Ada suburban district 14260-D04, not Boise.
- The Atlanta city DeKalb remnant (7k) is in the DeKalb district.
- Two-sub-metro metros are lopsided: Tampa (Pinellas 0.95M against 2.47M) and Denver (1.94M against 1.15M).
- Yukon, El Reno & Piedmont (36420-D19) is about 158k activity against a 160k floor, with no size-exception flag.

## Systemic patterns

1. **The core-city drawing depends on the metro.** In large metros the cores are cut into balanced sectors (Dallas, Fort Worth, Houston, Chicago, Pittsburgh as one city). Mid-size metros show three failure shapes: (a) a one-sub-district downtown plus a horseshoe (Denver, Indianapolis, Austin); (b) a ring district round the core (Bakersfield, Springfield, Lexington, Boise's Ada district); (c) a core split with rural counties attached (Lexington, Madison, Little Rock).
   - **Cause:** the 3.1 bottom-up merge, with "no core is cut top-down", detects rings only when the activity centre falls outside the area. That test found only 5 districts and 10 sub-districts in this release, and it misses horseshoes whose centre lies inside their own body.
   - **Suggested rule:** a principal city at or under the district ceiling is one district. Above it, sectors must be within 1.5× of each other.
2. **The contiguity check tolerates strays.** Eight residential areas and one sub-district have non-island detached parts (H1, H2). The repo's checks report island parts as notes, and these were evidently treated the same way. A strict "no detached residential part on land" check would have caught all of them.
3. **The 3.1 floors produced single-child levels.** The lower floors (−20%) give 42 districts with one sub-district and 19 sub-districts with one community area. Size spread within a metro roughly doubled (CV 0.20 → 0.31 for districts, per the spec). This hurts the drill-down: the next level shows the same shape.
4. **Inner-ring suburbs drift into city-named units.** This happens where the merge cost favours a city neighbour: Lakewood, Decatur, Wauwatosa, Grand Prairie, Key Biscayne, South Salt Lake. It affects both geography and names.
5. **Township (MCD) towns in the Northeast, Pennsylvania and Michigan are often cut at community level.** Many of the 60 split small towns are townships, where the v2 compactness rule cut elongated towns. This is defensible, but it conflicts with the "under 35k whole" rule the owner chose.
6. **Special areas get compass duplicates.** When a special site loses part of its area at a parent edit, the leftover keeps a "(East)" twin in the same parent instead of being merged (M7).

## What I checked, and what was fine

**Method.** Scripts are in `scratchpad/review5/geo/` (`load.py`, `metrics.py`, `towns.py`, `gap.py`, `rings.py`, `wrap.py`, `water.py`, `svgmap.py`):
- A master tract table joined the crosswalks with pilot inputs (jurisdiction, place, settlement type, jobs), using 2025 residents.
- Tract polygons came from `community_inputs.pkl` and adjacency from `tract_land_v2.pkl`.
- PP was computed on dissolved shapes in a local Lambert azimuthal equal-area projection per metro.
- Activity is residents plus a third of jobs, scaled to metro residents, matching rule 1.
- Maps were drawn as SVG and rasterised with Playwright for Denver, Indianapolis, Austin, Bakersfield, Springfield MO, Lexington, Cleveland, Boise, Tacoma, Pittsburgh, Dallas-Fort Worth, Tampa Bay and Kansas City (`*.png`).
- Three app views were checked against the data (`app/den_district.png`, `app/cle_subarea.png`, `app/bak_district.png`): what the viewer draws matches the data.

**Checks that passed:**
- **Nesting.** Community area ⊂ sub-district ⊂ district ⊂ sub-metro holds for every tract. The parent links in `community_areas_summary.csv`, `crosswalk_subdistrict_metro.csv` and `districts.csv` agree with the tracts.
- **Lines.** No community area crosses a county line. No sub-district crosses a state line. The 16 districts that cross a state line are expected border metros, except Kansas City (M5).
- **District sizes.**
  - 0 over the ceiling.
  - 12 under the floor: 11 flagged as size exceptions, plus Oklahoma City's Yukon district, which is marginal.
  - Median 358k residents.
- **Sub-district sizes.** Median 100k; 13 under and 3 over their bands.
- **Community area sizes.** Median 16.3k. Only 5 residential areas are over 45k, and 54 are under 5k, mostly city fragments and coastal pieces.
- **Compactness.** Only 81 residential community areas have PP under 0.15, mostly coastal ones. The low district and sub-district PPs are mostly coastline and city-limit shapes (Tampa, Boston, New Orleans, Oxnard with San Nicolas Island). Los Angeles itself has lower PP (0.30 for districts) than the national mean (0.37), because of its coast and mountains.
- **Contiguity even across water.** Only 9 districts have residents off their main piece. All are documented islands: Queen Anne's, Vashon, Sanibel and Captiva, Jamestown, City Island, Fox Island, Catalina, Block Island, Pine Island.
- **Rivers and bays.**
  - Pittsburgh's core district is the city across its rivers, with sensible North Hills, South Hills and Mon Valley districts.
  - The Tampa Bay districts do not cross the bay. Pinellas is its own sub-metro, and New Tampa follows the city corridor.
  - Dallas-Fort Worth follows county lines, with Dallas and Fort Worth cut into sectors.
- **Special areas.** The 405 special areas are mostly fine as parks, airports and bases. Splits along county lines (Hartsfield-Jackson, Dulles, Fort Knox, Tonawanda Seneca) follow the county rule and are fine.
- **Small counties.** Only 5 counties under 150k are split by districts, and 1 county under 60k by sub-districts.

## Scratch outputs (for follow-up)

All under `/tmp/claude-0/-home-user-EconomicAtlas/c0111f4e-2fb8-526e-8c11-1d498c943f69/scratchpad/review5/geo/`:

| File | Contents |
|---|---|
| `detached.csv` | Detached pieces at every level |
| `rings.csv` | Units whose activity centre falls outside them |
| `small_towns_split.csv` | Towns under 35k split between community areas |
| `towns.txt` | Towns split by sub-districts and districts |
| `water_split.csv` | Units joined only across water |
| `wrap_district_id.csv`, `wrap_sd.csv` | Share of each unit's border taken by one sibling |
| `*.png` | Maps |
