# Naming review: Metro Economic Atlas (geography 3.3, typologies release B)

Reviewer 5 of 5: names. This is a review only. Nothing in the repository was edited.

## Summary

I scanned 19,586 displayed names with scripts:
- 95 sub-metros, 617 districts, 2,158 sub-districts and 13,736 community areas
- 520 county pieces (atlas units)
- 483 dense business centres, 466 local centres and 1,511 employment districts

The typology names are the curated ones in `regions/typologies/names.csv`, which is what the Metro Viewer layers show. The `name` columns in `typologies/out/centres_added.csv` and `employment_districts.csv` are stale automatic names. They hold 22 and 187 within-metro duplicates, so nothing should read names from those files.

I checked names against three sources:
- the `places` column, which is computed from tract places
- the 2020 Census place gazetteer, for spelling and for the distance from each unit's centroid to the place it cites
- my own geographic knowledge, flagged as such where used

I checked a stratified sample of 56 names by hand: 18 community areas, 12 sub-districts, 14 districts, 8 pieces and the centre pairs.

**Overall.** The district and sub-district names are mostly good. The serious problems cluster in four places:
1. **County-piece names** often cite towns in another county. The piece takes the name of a cross-county sub-district or district, or keeps a stale registry name. **38 pieces** are affected, about 26 of them badly (for example, Treasure Island is named "East Oakland & Alameda").
2. **Sub-district and district names** cite a town that belongs to a neighbouring area. **14 confirmed**, probably left over from the moves in the 3.1/3.2 fixes. Examples: "Georgetown & Brushy Creek", "Lake Minnetonka, Rogers & Champlin", "Grand Prairie & Best Southwest".
3. **Community-area names** cite a town the area does not contain. This mostly comes from splitting an "A & B" area into compass halves. In **319 areas** a cited town holds none of the area's residents; in **39 areas** no named place is inside at all.
4. **Compass machinery is still visible to users.**
   - 38% of community areas carry a compass bracket.
   - 2,105 stack a compass prefix on a compass suffix, as in "Northeast Gilbert (Southwest)".
   - 354 have two or more directions in one bracket, including "Central City (West, West)" and "North Las Vegas (Southwest, Southeast, Southeast)".
   - 26 still carry a number, as in "Austin (Northwest 2)" and "Near Heights (East) 1". This contradicts the 1.7.2 note that none are numbered.

One displayed name is corrupted by encoding: **"PiÃ±on Hills & Wrightwood"**.

## Findings ranked

IDs refer to rows in `naming_proposals.csv` (the `finding` column). Severity: high means wrong or misleading to a reader; medium means confusing or against the house rules; low means style.

### High

**H1. Mojibake in a displayed name (1 name; 2 places entries).**
- `06071-03-07104-02` "PiÃ±on Hills & Wrightwood" should be "Piñon Hills & Wrightwood".
- The `places` column has the same fault for "La CaÃ±ada Flintridge city" and "PiÃ±on Hills CDP". The gazetteer was decoded as Latin-1 somewhere upstream. Fix the decode rather than hand-editing.

**H2. County-piece names cite places outside the piece (38 pieces: 26 high, 12 medium).**
- `release30.py rename()` names a new piece from its top three sub-districts. When the piece is a sliver of a cross-county sub-district, it inherits names from the other county.
- A kept piece keeps its registry name after a re-cut.
- These names appear wherever an atlas unit is listed.

| id | current | holds | proposed |
|---|---|---|---|
| 06075-03 | East Oakland & Alameda | Treasure Island (SF) | Treasure Island |
| 48167-02 | Dayton, Cleveland & Liberty | Bolivar Peninsula | Bolivar Peninsula |
| 53033-18 | Tacoma & Vashon | Vashon | Vashon & Maury Island |
| 41051-03 | Beaverton, Aloha & Cedar Mill | Portland SW Hills | Southwest Hills (Multnomah County) |
| 12115-03 | South Bradenton, Bayshore Gardens & Palma | Longboat Key | Longboat Key (Sarasota County) |
| 12033-02 | Navarre, Midway & Gulf Breeze | Pensacola Beach | Pensacola Beach |
| 29047-04 | Riverside & Weatherby Lake | North Kansas City | North Kansas City |
| 31055-03 | Papillion, La Vista & Ralston | Ralston | Ralston |
| 45019-03 | Goose Creek, Hanahan & Ladson | one North Charleston area | North Charleston: Woodstock |
| 45015-03 | Charleston: Downtown & James Island | Berkeley Co. part of Charleston | Charleston: Daniel Island & Cainhoy |
| 48167-01 | Pearland, Galveston & Friendswood | League City, Galveston, Texas City | League City, Galveston & Texas City |
| 24033-07 | Bowie, Mitchellville & Westphalia | 405k: Bowie 14%, Clinton, Suitland, Ft Washington | Central & Southern Prince George's |

All 38 are listed in the CSV. There are 18 more pieces named exactly like a sub-district they hold less than half of. Most of those are fine, because they are the county part of the town (Naperville, Elgin, Bethlehem). Two atlas units in one Charleston district are both "North Charleston" (45019-05 and 45035-02); add the county.

**H3. Sub-district and district names cite a town held by a neighbouring area (14 confirmed).**

I verified each one: the cited place appears among the residents of another sub-district.

| id | current | the cited town is in | proposed |
|---|---|---|---|
| 12420-SD002 | Georgetown & Brushy Creek | Round Rock SD | Georgetown, Santa Rita Ranch & Jarrell |
| 14460-SD047 | Salem, Hampstead & Plaistow | Derry, Londonderry & Windham SD | Raymond, Hampstead & Plaistow |
| 25540-SD018 | Glastonbury & Rocky Hill | Newington & Wethersfield SD | Glastonbury |
| 31080-SD025 | Palmdale, Castaic & Sun Village | Santa Clarita SD | Palmdale, Acton & Sun Village |
| 31080-SD125 | Azusa, Duarte & Sierra Madre | Arcadia & Monrovia SD | Azusa, Duarte & Citrus |
| 33460-SD036 | Lake Minnetonka, Rogers & Champlin | Maple Grove SD | Lake Minnetonka, Medina & Corcoran |
| 37100-SD010 | Simi Valley, Moorpark & Oak Park | Thousand Oaks SD | Simi Valley & Moorpark |
| 38060-SD037 | Buckeye, Citrus Park & Wickenburg | Avondale & Tolleson SD | Buckeye, Wickenburg & Gila Bend |
| 40140-SD055 | Temescal Valley, Mead Valley & Woodcrest | Corona SD | Mead Valley, Woodcrest & Good Hope |
| 41620-SD018 | Murray, Holladay & South Salt Lake | SLC: Downtown & West Side SD | Murray & Holladay |
| 46520-SD020 | Waipahu, Waikele & Mililani Mauka | Wahiawa, Schofield & Wheeler SD | Waipahu, Waipio & Waikele |
| 38860-SD011 | Sanford, Kennebunk & Waterboro | Biddeford, Saco & OOB SD | Sanford, Waterboro & Buxton |
| 19100-D63 (and piece 48113-16) | Grand Prairie & Best Southwest | Grand Prairie: East Side etc. | Best Southwest Cities |
| 40140-D39 (and piece 06065-17) | Lake Elsinore & Temescal Valley | Corona district | Lake Elsinore, Wildomar & Mead Valley |

Four more are medium (finding M1): Moncks Corner & Sangaree; Bowie, Mitchellville & Westphalia; Hanover Township, Mountain Top & Freeland; Union & Walton.

**H4. Community areas named after a town they do not contain (systemic; 43 named in the CSV).**

Counts:
- **319** non-official community areas have a name part that is a tract place elsewhere in the metro but holds none of this area's residents.
- **146** of those are compass halves of a split "A & B" area, like "Wrentham & Plainville (South)", which holds only Plainville.
- In **39** areas no named place is inside at all.
- Another **345** areas with no place-majority tracts cite a metro place. These are weaker evidence, because small towns may not be the majority in any tract. In 188 of them the cited place's centroid is more than 4 km beyond its own radius.

Clearest cases:
- "South Warren (Northwest)" is Center Line city.
- "Miami Shores (East)" is Biscayne Park.
- "West Falls Church (East)" is Lake Barcroft.
- "Bailey's Crossroads (Northwest)" is Seven Corners.
- "McHenry (Northeast)" is Johnsburg and Pistakee Highlands.
- "North Boynton Beach (East)" is Hypoluxo, Ocean Ridge and San Castle.
- "Affton & Crestwood" is Concord CDP.
- "South Lake Tahoe (South)" is Meyers.
- "Coolidge & North Casa Grande" is Casa Blanca on the Gila River reservation, 31 km from Coolidge.
- "Lapeer & Mayfield Township (East/Southeast)" are other townships 19–22 km from Lapeer.
- "Irving Township (South)" and "Hastings & Castleton Township (South)" are other Barry County townships.
- "Sonterra (Southeast)" is 37 km from Sonterra.
- "Travis Ranch (NE/SE)" are 22–36 km from Travis Ranch.
- "Vineyard (Southwest)" is in the Delta near Walnut Grove.

Near-duplicates across levels:
- Community "Rancho Cucamonga", in the Fontana sub-district with no city residents, versus sub-district "Rancho Cucamonga".
- Community "Concord", 12 km east of the city, versus sub-district "Concord" (Charlotte metro).
- Community "Palm Beach Gardens", in the Jupiter sub-district, versus sub-district "Palm Beach Gardens".
- Community "North Port", in the Venice sub-district, versus sub-district "North Port".
- Community "Columbia" versus sub-district "Columbia" (SC).
- Community "Richfield": its centroid is at Sagamore Hills/Northfield Center, 11 km from Richfield village, which sits in its sibling.
- Community "Highland Lakes" (Hoover and Shoal Creek) sits beside "Highland Lakes & Meadowbrook & Eagle Point", which is the one that actually holds Highland Lakes CDP.
- "Arcadia & Monrovia" (official part) holds Arcadia and Mayflower Village, not Monrovia, and is identical to its parent's name.

### Medium

**M2. Compass names that are broken rather than just plain (112 rows).**
- 26 numbered names: "Austin (Northwest 2)", "Maryvale (West 3)", "Near Heights (East) 1/2", "Arden Arcade (North) 2", "Bedford-Stuyvesant (East, East) (Southeast 2)" and others.
- 12 with a direction repeated in one bracket: "Central City (West, West)", "Bensonhurst (East, East)", "Syracuse (North, North)", "Long Beach (Northeast, East, East)". Proposed: "(Far West)" and so on.
- 70 with three directions, mostly Harlem, East Harlem, Sunset Park, Gravesend, Bushwick, Crown Heights, Astoria, Long Beach, Downey, Norwalk, North Las Vegas and McLane. Some sit on NYC NTA names that already carry a bracket, such as "Astoria (East)-Woodside (North)".
- "Bedford-Stuyvesant (East, East) (Southeast, Northwest)" has two brackets.

**M3. The same place repeated inside one name (11).** Examples:
- "Austin: Lost Creek & Austin: River Hills (East)"
- "Howell & Howell & Handy Townships"
- "Encanto & Encanto: Bronze Boot"
- "East Durham & East Durham: Oak Grove"
- "West Anaheim: Nutwood & West Anaheim"
- "Southeast Dallas: Kleberg & Southeast Dallas"
- "South Elgin (Far Southwest) & South Elgin"
- "Southeast Georgetown & Georgetown (Southeast)" (and its Northwest sibling)
- "East Rancho Cucamonga & Rancho Cucamonga"
- "Southeast Five Forks & Five Forks"

**M4. Census formal names leaking into labels (19).**
- "Boise City" in 13 community names, while every higher level says "Boise".
- "West/East San Buenaventura (Ventura)" in 4 names, while the sub-district is "Ventura". The longest is "West San Buenaventura (Ventura): Pierpont Bay (Southeast)" at 57 characters.
- "(Boston city)", "(Philadelphia city)" and "(Southeast, Dallas city)".

**M5. Spelling, diacritics, Saint and St., capitals (20).**
- "La Canada-Flintridge" should be "La Cañada Flintridge"; its parent already spells it right.
- "Rancho Penasquitos" should be "Rancho Peñasquitos".
- "Aliamanu" (sub-district) and "Āliamanu" (its communities) are inconsistent.
- "Saint" against Census "St.": Saint Amant, Saint Matthews, Saint Augustine South, "St. Augustine Shores & Saint Augustine South", "North Port St. Lucie: Port Saint Lucie (North/South)" and "North O'Fallon: Saint Paul". Overall, St. appears in 203 names and Saint in 18; Mt. in 12 and Mt without a full stop in 3.
- "Dessau Fountains (north)" has a lower-case compass word.
- "Mid-city" should be "Mid-City".
- "Calhoun Isle" (twice) misspells Minneapolis's "Calhoun Isles", and its members include East Bde Maka Ska.
- Outdated: "Fort Barfoot (Fort Pickett)" should be "Fort Pickett", since the name was restored in 2025 (own knowledge).
- Fort Hood and Fort Lee are current again, so they are correct.
- "Jeff Davis, Walmsley & Westover" (Richmond): check the city's current neighbourhood list (own knowledge).
- Lower-case "del" is used correctly (Marina del Rey, Playa del Rey). "Del" is capitalised where the place itself does so (Del City, Del Mar, Del Rey, Del Ray). I found no stray "Del" inside a name, and the Westchester placeholder is gone.

**M6. Typology names: near-duplicates and misleading company names (15).**

Several layers name the same thing twice:
- Tulsa: dense centre J03 "Saint Francis Hospital (Yale Ave)" and E08 "Saint Francis Hospital (61st & Yale)".
- Tampa: J06 "St. Joseph's Hospital & Raymond James Stadium" (45 characters) and L05 "St. Joseph's Hospital & Dale Mabry".
- Arlington: J17 "Arlington Entertainment District" and L06 "AT&T Stadium, Globe Life & Six Flags". The note in names.csv already flags this pair.
- Orlando: J03 "Universal Orlando" and E01 "International Drive & Universal Orlando".
- Riverside: J01 "Hunter Park & UC Riverside" and E17 "UC Riverside".

The same airport is named in two or more items in at least 17 metros, despite the names.csv notes saying "distinct from…":
- Seattle names Sea-Tac in four items.
- Houston names Hobby twice.
- Also Memphis, Buffalo, Greensboro (PTI), New Orleans, Philadelphia, St. Louis, Ontario, Sarasota, Fresno, San Antonio, Winston-Salem and Burbank.

Rule: the airfield item keeps the airport name and the logistics district beside it drops it.

Company names:
- "College Boulevard & Sprint Campus": Sprint no longer exists.
- "Riata Office Park (Apple)".
- "Ford Airport & Patterson Avenue": reads as the carmaker; the airport is Gerald R. Ford.
- Most of the 150 company-named centres and districts are real campuses. The notes flag likely headquarters or payroll inflation for Walmart Home Office, H-E-B HQ, Abbott Park, Cargill, Merck West Point and FedEx Hacks Cross. Burbank Airport District holds payroll-firm jobs. That is a data issue; the names themselves are fair.

**M8. Upper-level names that omit the dominant place (10).**
- Piece 17197-05 "Romeoville, Plainfield & Crest Hill": Bolingbrook is the largest place at 41%.
- Piece 01089-04 "Hazel Green, Harvest & Monrovia": Madison is 30%.
- Piece 45079-03: Columbia is 41%.
- "Forsyth & Stokes Counties": Winston-Salem is 62%.
- "Hamilton County": Chattanooga is 50%.
- "Washington & Madison" (Fayetteville and Springdale make up 70%; the name reads as streets).
- "Ada, Gem & Owyhee": Meridian is 46%.
- "Brentwood": Nolensville is 24%.

### Low

**L1. Compass-only and stacked compass names are the dominant style at community level.**
- About 4,160 community areas (30%) are only "Compass + town (+ compass)".
- 1,875 have prefix and suffix in different directions ("Southwest Castro Valley (Northeast)", "West Columbia (Northeast)").
- At upper levels: 62 sub-districts are "City: compass list" ("North Las Vegas: North", "El Paso: Central", "Indianapolis: North, West & South" for a district), and 38 sub-districts and 33 districts are "Compass + place".
- The house rule is "no compass-only suffixes where avoidable". It is followed at district level, and widely not followed below it.

**L2. Length.** Rules: 44 characters for geography (fix32 check) and 40 for typology L and E items.
- 50 community names are over 44 characters, up to 60 ("Carson & Rancho Dominguez (Southwest): Avalon Village (West)"). 275 are over 40 and 1,426 over 32; 1.7.2 had none over 32.
- 8 sub-districts are over 44 ("San Diego: Rancho Bernardo, Scripps Ranch & Sabre Springs" is 57; "Annandale, West Falls Church & Bailey's Crossroads" is 50).
- 2 pieces are 45 characters.
- 4 dense centres exceed the 40 used for L and E names.

**L3. Ampersand-list style.**
- 74 community names and 17 piece names use "A & B & C" ("Carrboro & Hillsborough & Chapel Hill", "Sunbury & Hyatts & Powell & North Westerville").
- 16 names mix the two forms ("Jackson & Clinton, Byram & Crystal Springs", "Meridian & Kuna & Eagle, Star & Garden City").
- 12 districts and 17 pieces have four or more parts.

**L4. County naming has four styles at district level:**
- bare county names: 48 ("Cherokee & Bartow", "Henry, Newton & Walton")
- a "Counties" suffix: 7 ("Forsyth & Stokes Counties")
- "X County": 83
- bare county names mixed with towns: 56

Bare names collide with towns ("Washington", "Fairfield", "Gloucester") and with "Parish" (Ascension & Iberville). Pick one style, for example "X County" for one county and "X & Y Counties" for two.

**L5. Parent and child share a name where the child is only part of the parent (6).**
- Community "Torrance" among 10 "Torrance (…)" siblings in sub-district "Torrance".
- "West Covina", "Greece", "Arcadia & Monrovia", "Covington & Atoka" and "Milford & Mount Repose". The last two repeat their parent while their siblings carry the parts.
- 17 more are whole-parent cases, which are acceptable.
- Two single-sub-district districts (Santa Clarita, St. Petersburg) share their child's name, which is also fine.

**L6. Officially named neighbourhoods that coincide with another municipality.**
- Phoenix's "Paradise Valley" villages: 8 areas named like the town of Paradise Valley.
- "Covina (Charter Oak)".
- "Hollywood (West): West Hollywood" (Hollywood, FL).
- These are official, so keep them, but the profile should name the city ("Phoenix: Paradise Valley").

**L7. ID collisions (naming integrity).** 10 community-area IDs are identical to piece IDs: 19049-02, 27171-01, 29043-01, 29043-02, 29165-02 and others. For example, community "Clever" and piece "Ozark" are both `29043-01`. Any lookup that is not typed by level will show the wrong name.

**L8. Generic sub-metro names.** "Outer Counties", "West Metro", "North County", "West Valley" and "Chicago South Side" (shown as "Chicago: Chicago South Side") are fine locally, but they repeat the metro and are vague in a national list.

## Systemic patterns and counts

| pattern | level | count | share |
|---|---|---|---|
| name cites a tract place that holds none of the area's residents | community (non-official) | 319 areas (467 parts) | 2.3% |
| no named place inside at all | community | 39 | 0.3% |
| no place-majority tract, name cites a metro place | community | 345 (188 more than 4 km beyond the place) | 2.5% |
| cites a town held by a neighbouring area | sub-district / district | 12 / 2 confirmed (+4 medium) | 0.6% |
| cites places outside the piece | county piece | 38 (26 severe) | 7.3% |
| omits the dominant place (40%+ and 30k+, excluding big-city parts) | piece / district / sub-district | 3 / 7 / 1 notable | — |
| compass bracket | community | 5,276 | 38.4% |
| compass prefix and compass bracket | community | 2,105 (1,875 in different directions) | 15.3% |
| two or more directions in one bracket | community | 354 (70 with three) | 2.6% |
| numbered tie-breaker | community | 26 | 0.2% |
| over 44 characters | community / sub-district / piece / centre | 50 / 8 / 2 / 1 | — |
| over 32 characters | community | 1,426 | 10.4% |
| "A & B & C" | community / piece | 74 / 17 | — |
| same place repeated in one name | community | 11 | — |
| Census formal name (Boise City, San Buenaventura, "city)") | community | 20 | — |
| Saint against Census St. | community | 7 | — |
| diacritic or encoding errors | community / sub-district | 4 / 1 | — |
| duplicate names in metro and level | piece | 1 pair (North Charleston); none at other levels | — |
| identical name, unrelated areas in one metro | community vs sub-district | 5 | — |
| parent and child identical, child only part of parent | community | 6 | — |
| same airport or hospital in two or more typology items | centres / E | 17 metros / 2 hospitals | — |
| company-named centres and districts | J / L / E | 150 (about 8 flagged as HQ or payroll artefacts in notes) | — |
| stale automatic names in out/ CSVs | L / E | 466 / 1,511 (22 / 187 duplicates) | — |

## Sample check (56 names, against places, children and tracts)

| result | count | names |
|---|---|---|
| correct | 40 | community: East Rowlett, Medford Township, Brown County, Jamaica Estates-Holliswood, Downtown Mesquite, Houston: Norchester, North Sparks, South Brockton, Como & Ridglea Hills, Northwest San Antonio: Beckmann; sub-district: Washington, North & South Strabane, Rock Hill, Canton, Yazoo City & Holmes County, Lawrence, El Dorado Hills & Cameron Park, Raleigh: Midtown & North Raleigh, Washington: Columbia Heights & Dupont Circle, East Hampton, Southampton & Sag Harbor, Brownstown, Trenton & Woodhaven, Chester, Upper Chichester & Village Green; district: Crenshaw, South LA & Watts, Ocean County, St. Paul, West Orange, Apopka & Winter Park, Western Henrico, Hanover & Goochland, Waukegan, Gurnee & Round Lake, Fort Pierce & Lakewood Park, Richmond & El Cerrito, Columbia, Kershaw & Fairfield, Honolulu: Waikiki & Manoa; piece: Pasadena & the Foothill Cities, Bensonhurst, Coney Island & Sheepshead Bay, South Seattle & West Seattle, Irving, Coppell & Farmers Branch, Hollywood & Mid-City; and the 5 centre pairs, where the location is right but the name is duplicated |
| style only (compass stacking) | 6 | West Raleigh (Northwest), Central Eastvale (Northeast), North Las Vegas (West, Northeast), East Concord (Southeast), Southwest Castro Valley (Northeast), West Columbia (Northeast) |
| omits a significant place | 4 | McLeansville, Gibsonville & Pleasant Garden (Forest Oaks 33%), Brentwood (Nolensville), Hazel Green, Harvest & Monrovia (Madison 30%), San Francisco: North & West (vague) |
| wrong or misleading | 4 | Goose Creek, Hanahan & Ladson (piece), Mount Pleasant (East) (Greenwood/Edinburgh), Southeast Five Forks & Five Forks (redundant), Fairfield, Pickaway, Perry & Hocking (bare county list; Lancaster is the main place) |
| ambiguous | 2 | Ascension & Iberville (no "Parishes"), Ada, Gem & Owyhee |

## Method notes and caveats

- In 3.x the `places` column uses each tract's majority place (top 3, as a share of residents who live in a place). A small town that is not the majority in any tract does not appear. "Cites a place not inside" is therefore strong when the place is a majority place elsewhere in the metro (my test). Rows built only on a missing places value are marked low confidence.
- Neighbourhood names that happen to match a town elsewhere were excluded as false positives: NYC's Inwood, Norwood, Riverdale and Mount Hope, Pittsburgh's Oakland, Orlando's Conway, SF's Richmond, and Phoenix's Paradise Valley.
- Proposed names marked "[local review]", or with low confidence, need a local check. The other proposals use only places and children shown in the data.
- Gazetteer: a 2020 Census place file already in the session scratchpad, used read-only.

## Appendix: all proposed renames

There are 292 rows in `naming_proposals.csv`, with columns `finding, severity, id, level, current, proposed, reason, confidence`:
- 1 H1, 38 H2, 14 H3, 43 H4
- 4 M1, 112 M2, 11 M3, 19 M4, 20 M5, 15 M6, 10 M8
- 3 M7 and 2 L9 (low)

Systemic low items (L1–L4, L8) are counted above but not listed one by one. Renaming 4,000+ compass names is a policy decision, not a list of renames.

```csv
id,level,current,proposed,reason
06071-03-07104-02,community,PiÃ±on Hills & Wrightwood,Piñon Hills & Wrightwood,mojibake (UTF-8 read as Latin-1) in a displayed name; places column has the same fault (also La CaÃ±ada Flintridge)
06075-03,piece,East Oakland & Alameda,Treasure Island,SF County piece holds only Treasure Island (2.7k); name cites Oakland and Alameda
12033-02,piece,"Navarre, Midway & Gulf Breeze",Pensacola Beach,"Escambia piece is Pensacola Beach only; Navarre, Midway and Gulf Breeze are in Santa Rosa County"
12057-08,piece,Wesley Chapel & Land O' Lakes,Pebble Creek,Hillsborough piece is Pebble Creek only; Wesley Chapel and Land O' Lakes are in Pasco County
12097-02,piece,"Meadow Woods, Lake Nona & Oak Ridge",Northwest Kissimmee,"Osceola piece holds one Kissimmee-area community; Meadow Woods, Lake Nona and Oak Ridge are in Orange County"
12115-03,piece,"South Bradenton, Bayshore Gardens & Palma",Longboat Key (Sarasota County),"Sarasota piece is Longboat Key only; South Bradenton, Bayshore Gardens and Palma Sola are in Manatee County"
19153-06,piece,"Indianola, Norwalk & Winterset",Airport & Southeast West Des Moines,"Polk IA piece = Des Moines airport and SE West Des Moines; Indianola, Norwalk, Winterset are in Warren/Madison counties"
28049-02,piece,"Pearl, Brandon & Fannin",East Jackson,"Hinds piece is East Jackson only; Pearl, Brandon and Fannin are in Rankin County"
29047-04,piece,Riverside & Weatherby Lake,North Kansas City,Clay County piece is North Kansas City only; Riverside and Weatherby Lake are in Platte County
31055-03,piece,"Papillion, La Vista & Ralston",Ralston,Douglas NE piece is Ralston only; Papillion and La Vista are in Sarpy County
40027-03,piece,"Far West Oklahoma City, El Reno & Piedmont",Oklahoma City (Cleveland County West),Cleveland County piece is a south OKC slice; El Reno and Piedmont are in Canadian County
41051-03,piece,"Beaverton, Aloha & Cedar Mill",Southwest Hills (Multnomah County),"Multnomah piece is Portland's SW Hills; Beaverton, Aloha, Cedar Mill are in Washington County"
41051-06,piece,"Lake Oswego, West Linn & Oregon City",Lake Oswego (Multnomah County),Multnomah piece is the Lake Oswego part only; West Linn and Oregon City are in Clackamas
45015-03,piece,Charleston: Downtown & James Island,Charleston: Daniel Island & Cainhoy,"Berkeley County piece is the Berkeley part of Charleston city, not Downtown or James Island"
45019-03,piece,"Goose Creek, Hanahan & Ladson",North Charleston: Woodstock,Charleston County piece is one North Charleston community; Goose Creek and Hanahan are in Berkeley County
47037-07,piece,Hendersonville & Goodlettsville,Goodlettsville (Davidson County),Davidson piece is the Goodlettsville part only; Hendersonville is in Sumner County
48167-02,piece,"Dayton, Cleveland & Liberty",Bolivar Peninsula,"Galveston County piece is Bolivar Peninsula only; Dayton, Cleveland and Liberty are in Liberty County"
48491-06,piece,Pflugerville & Wells Branch,Southwest Round Rock,Williamson piece holds West Round Rock (South); Pflugerville and Wells Branch are in Travis County
53033-18,piece,Tacoma & Vashon,Vashon & Maury Island,King County piece is Vashon only; Tacoma is in Pierce County
08005-04,piece,Denver: University Park & Hampden,Glendale & Holly Hills,"Arapahoe piece = Glendale, Holly Hills, SW Aurora; University Park and Hampden are in Denver"
26081-04,piece,"Walker, Grand Haven & Spring Lake",Walker,Kent piece is Walker only; Grand Haven and Spring Lake are in Ottawa County
39049-13,piece,"Reynoldsburg, Pataskala & Johnstown",Reynoldsburg (Franklin County),Franklin piece is the Reynoldsburg part only; Pataskala and Johnstown are in Licking County
37063-04,piece,Carrboro & Hillsborough & Chapel Hill,South Durham & East Chapel Hill,Durham piece (9k) holds Durham and the Durham-County part of Chapel Hill; Carrboro and Hillsborough are in Orange County
48167-01,piece,"Pearland, Galveston & Friendswood","League City, Galveston & Texas City","Galveston piece: League City 32%, Galveston 15%, Texas City 14%; Pearland is in Brazoria/Harris"
48113-16,piece,Grand Prairie & Best Southwest,Best Southwest Cities,"Dallas piece = DeSoto, Cedar Hill, Lancaster, Duncanville; Grand Prairie is elsewhere (see district 19100-D63)"
06065-17,piece,Lake Elsinore & Temescal Valley,"Lake Elsinore, Wildomar & Mead Valley","Temescal Valley is in the Corona sub-district, not this piece (see 40140-D39)"
24033-07,piece,"Bowie, Mitchellville & Westphalia",Central & Southern Prince George's,"405k piece: Bowie 14%, Clinton 11%, Suitland, Fort Washington, Oxon Hill; named after one northern sub-district and a CDP it lacks"
25005-01,piece,"Attleboro, Taunton & Somerset","Taunton, Attleboro & North Attleborough","Somerset is not in this piece (places Taunton, Attleboro, N. Attleborough, Easton, Mansfield, Seekonk)"
20173-03,piece,"Newton, Bel Aire & Valley Center","Bel Aire, Valley Center & Maize",Sedgwick piece; Newton is in Harvey County
20173-04,piece,"Derby, Mulvane & Wellington","Derby, Haysville & Mulvane",Sedgwick piece; Wellington is in Sumner County
36001-02,piece,"Bethlehem, Guilderland & Cobleskill","Bethlehem, Guilderland & the Hilltowns",Albany County piece; Cobleskill is in Schoharie County
39045-01,piece,"Lancaster, Pickerington & New Lexington",Lancaster & Pickerington,Fairfield County piece; New Lexington is in Perry County
40113-03,piece,"Skiatook, Pawhuska & Cleveland","Pawhuska, Skiatook & Hominy",Osage piece; Cleveland is in Pawnee County
28049-01,piece,"Jackson & Clinton, Byram & Crystal Springs","Jackson, Clinton, Byram & Raymond","Hinds piece; Crystal Springs is in Copiah County; also mixed ""A & B, C & D"" punctuation"
31055-02,piece,"Elkhorn, Blair & Wahoo",Elkhorn & Northwest Douglas County,Douglas NE piece; Blair (Washington Co.) and Wahoo (Saunders Co.) are outside it
29077-03,piece,"Strafford, Rogersville & Marshfield",Strafford & East Springfield,"Greene piece = Strafford 60%, Springfield 40%; Marshfield is in Webster County"
42129-02,piece,"Charleroi, Monessen & Donora",Rostraver & Monessen,Westmoreland piece; Charleroi and Donora are in Washington County
45079-04,piece,Lower Richland & St. Matthews,Lower Richland & Fort Jackson,Richland piece; St. Matthews is in Calhoun County
48453-07,piece,"Pflugerville, Hutto & Manor","Pflugerville, Manor & Wells Branch",Travis piece; Hutto is in Williamson County
45019-05,piece,North Charleston,North Charleston (Charleston County),"two atlas units in one metro and district are both ""North Charleston"" (also 45035-02)"
45035-02,piece,North Charleston,North Charleston (Dorchester County),duplicate unit name in the metro
12420-SD002,subdistrict,Georgetown & Brushy Creek,"Georgetown, Santa Rita Ranch & Jarrell",Brushy Creek is a community of the Round Rock sub-district
14460-SD047,subdistrict,"Salem, Hampstead & Plaistow","Raymond, Hampstead & Plaistow","Salem NH is in the Derry, Londonderry & Windham sub-district"
25540-SD018,subdistrict,Glastonbury & Rocky Hill,Glastonbury,Rocky Hill is in the Newington & Wethersfield sub-district; this one is Glastonbury only
31080-SD025,subdistrict,"Palmdale, Castaic & Sun Village","Palmdale, Acton & Sun Village","Castaic is in the Santa Clarita sub-district (community ""Valencia & Castaic & Val Verde"")"
31080-SD125,subdistrict,"Azusa, Duarte & Sierra Madre","Azusa, Duarte & Citrus",Sierra Madre is a community of the Arcadia & Monrovia sub-district
33460-SD036,subdistrict,"Lake Minnetonka, Rogers & Champlin","Lake Minnetonka, Medina & Corcoran",Rogers and Champlin are in the Maple Grove sub-district
37100-SD010,subdistrict,"Simi Valley, Moorpark & Oak Park",Simi Valley & Moorpark,Oak Park is in the Thousand Oaks sub-district (Conejo Valley)
38060-SD037,subdistrict,"Buckeye, Citrus Park & Wickenburg","Buckeye, Wickenburg & Gila Bend",Citrus Park is in the Avondale & Tolleson sub-district
40140-SD055,subdistrict,"Temescal Valley, Mead Valley & Woodcrest","Mead Valley, Woodcrest & Good Hope",Temescal Valley is in the Corona sub-district
41620-SD018,subdistrict,"Murray, Holladay & South Salt Lake",Murray & Holladay,South Salt Lake is in the Salt Lake City: Downtown & West Side sub-district
46520-SD020,subdistrict,"Waipahu, Waikele & Mililani Mauka","Waipahu, Waipio & Waikele","Mililani Mauka is in the Wahiawa, Schofield & Wheeler sub-district"
38860-SD011,subdistrict,"Sanford, Kennebunk & Waterboro","Sanford, Waterboro & Buxton","Kennebunk is in the Biddeford, Saco & Old Orchard Beach sub-district"
19100-D63,district,Grand Prairie & Best Southwest,Best Southwest Cities,"district = DeSoto, Cedar Hill, Lancaster, Duncanville; Grand Prairie has its own sub-districts elsewhere"
40140-D39,district,Lake Elsinore & Temescal Valley,"Lake Elsinore, Wildomar & Mead Valley",Temescal Valley is in the Corona district
16700-SD002,subdistrict,Moncks Corner & Sangaree,"Moncks Corner, Cane Bay & Nexton","no Sangaree community or place inside; children are Cane Bay, Nexton, Jedburg, Moncks Corner"
47900-SD071,subdistrict,"Bowie, Mitchellville & Westphalia","Bowie, Kettering & Westphalia",Mitchellville CDP is not a majority place of any tract here; Kettering 10% is
42540-SD008,subdistrict,"Hanover Township, Mountain Top & Freeland","Hanover Township, Mountain Top & Butler","Freeland is not inside (places Hanover, Mountain Top, Butler, Bear Creek)"
17140-SD030,subdistrict,Union & Walton,Walton & Union,Walton is the main place (45%); Union is only a partial community
38060-SD004-03,community,Coolidge & North Casa Grande,Casa Blanca (Gila River),holds only Casa Blanca CDP (Gila River Indian Community); Coolidge is 31 km away
16980-SD038-06,community,McHenry (Northeast),Johnsburg & Pistakee Highlands,"places Johnsburg 60%, Pistakee Highlands 40%; no McHenry"
19820-SD029-01,community,South Warren (Northwest),Center Line,Center Line city 100%; not part of Warren
33100-SD014-06,community,North Boynton Beach (East),"Hypoluxo, Ocean Ridge & San Castle",no Boynton Beach residents; the three places hold all
33100-SD022-06,community,Miami Shores (East),Biscayne Park,Biscayne Park village 100%; not Miami Shores
47900-SD022-04,community,West Falls Church (East),Lake Barcroft,Lake Barcroft CDP 100%; not West Falls Church
47900-SD022-06,community,Bailey's Crossroads (Northwest),Seven Corners,Seven Corners CDP 100%; not Bailey's Crossroads
41180-SD008-03,community,Affton & Crestwood,Concord (St. Louis County),Concord CDP 100%; Affton and Crestwood are other areas
40900-SD007-07,community,South Lake Tahoe (South),Meyers & Christmas Valley,Meyers CDP 100%; south of South Lake Tahoe city
42660-SD007-04,community,South Lake Stevens & Snohomish,Cavalero & Bunk Foss,"Cavalero 69%, Bunk Foss 31%; neither Lake Stevens nor Snohomish"
17900-SD006-05,community,Oak Grove (East),South Congaree,South Congaree town 100%; Oak Grove not inside
30460-SD004-02,community,Versailles (East),Midway & Northeast Woodford,Midway city 100%; Versailles not inside
30780-SD004-04,community,Maumelle & Sherwood,Gibson & North Pulaski,Gibson CDP 100%; Maumelle (13 km) and Sherwood are other areas
30780-SD001-01,community,East End (West),Alexander,Alexander city 100%; East End CDP 13 km away
32820-SD003-01,community,Hernando (West),Lynchburg & West DeSoto,Lynchburg CDP 100%; Hernando 13 km away
28140-SD018-03,community,Louisburg (Northwest),South Spring Hill,Spring Hill city 100%; Louisburg 10 km away
19820-SD022-07,community,Lapeer & Mayfield Township (Southeast),"Attica, Almont & Arcadia Townships","places Attica 32%, Almont 28%, Arcadia 21%; Lapeer 19 km away"
19820-SD022-08,community,Lapeer & Mayfield Township (East),Imlay City & Imlay Township,"Imlay City 35%, Burnside 35%, Imlay Twp 30%; Lapeer 22 km away"
24340-SD006-01,community,Irving Township (South),Yankee Springs & Orangeville Townships,"Yankee Springs 61%, Orangeville 39%; no Irving Township"
24340-SD006-05,community,Hastings & Castleton Township (South),Johnstown & Assyria Townships,"Johnstown 58%, Assyria 42%; Hastings 18 km away"
33460-SD013-08,community,Elko New Market,Credit River & Spring Lake Townships,"places Spring Lake Twp 58%, Credit River 42%; Elko New Market 13 km away"
35620-SD106-08,community,Holiday City-Berkeley (Southeast),South Toms River & Holiday City South,"places S. Toms River, Holiday Heights, Holiday City South; Holiday City-Berkeley not inside"
13820-SD011-04,community,Highland Lakes,South Hoover & Shoal Creek,"Hoover 65%, Shoal Creek 35%; Highland Lakes CDP is in sibling 13820-SD011-03"
12540-SD003-02,community,Cottonwood & Downtown Bakersfield,Benton Park & Old Stine,"unincorporated Benton Park 70%, Old Stine 30%; not Downtown Bakersfield"
26420-SD019-05,community,Humble (West),Houston: IAH Airport Area,"Houston city 100%; Humble city is in sibling ""Humble (East)"""
31080-SD046-01,community,South Tustin (Southwest),Irvine: Westpark,Irvine city 100%; South Tustin is a different place
22220-SD001-08,community,Lowell (East),Southeast Rogers,Rogers city 100%; Lowell is a separate city 10 km away
33100-SD039-02,community,Oakland Park (North),Fort Lauderdale: Coral Ridge,Fort Lauderdale city 100%; not Oakland Park
46140-SD007-01,community,Collinsville (Southwest),Turley & Skiatook Area,"Skiatook 42%, Tulsa 29%, Turley 29%; Collinsville not inside"
47900-SD027-09,community,Mitchellville,Woodmore & Marlboro Meadows,"places Woodmore 43%, Bowie 29%, Marlboro Meadows 28%; Mitchellville CDP not inside"
10420-SD005-04,community,Richfield,Sagamore Hills & Northfield Center,"centroid 41.31,-81.55 is Sagamore Hills/Northfield Center, 11 km from Richfield; Richfield village is in sibling -02"
16740-SD004-05,community,Concord,Mount Pleasant & East Cabarrus,"centroid 12 km east of Concord (no Concord residents); also clashes with sub-district ""Concord"""
40140-SD008-02,community,Rancho Cucamonga,West Fontana (unincorporated),"in the Fontana sub-district, no city residents; clashes with sub-district ""Rancho Cucamonga"""
12420-SD004-10,community,Sonterra (Southeast),Coupland & Southeast Taylor,Sonterra CDP is 37 km away (north Williamson)
19100-SD003-10,community,Travis Ranch (Northeast),North Terrell & Northeast Kaufman County,Travis Ranch CDP is 22 km away
19100-SD003-12,community,Travis Ranch (Southeast),East Kaufman County,Travis Ranch CDP is 36 km away
40900-SD015-01,community,Vineyard (Southwest),Walnut Grove & the Delta,Vineyard CDP is 31 km away; centroid near Walnut Grove
33100-SD027-04,community,Palm Beach Gardens,North Palm Beach Gardens & Juno Ridge,"in the Jupiter sub-district; same name as sub-district 33100-SD062 ""Palm Beach Gardens"""
35840-SD006-03,community,North Port,Wellen Park,"in the Venice sub-district; same name as sub-district 35840-SD007 ""North Port"""
45079-01401-06,community,Columbia,Northeast Columbia,"a 21k slice of Columbia city in the Killian sub-district named bare ""Columbia"", like sub-district 17900-SD005"
31080-SD027-09,community,Arcadia & Monrovia,Arcadia & Mayflower Village,"official part: Arcadia 60%, Mayflower Village 40%; Monrovia not inside; identical to parent sub-district name"
32820-SD010-01,community,Covington & Atoka,[local review: Munford/Brighton area],"no places; named after its parent and both siblings (""Atoka"", ""Covington (...)"")"
17140-SD009-03,community,Milford & Mount Repose,[local review],"no places; repeats parent ""Milford & Mount Repose"" while siblings are ""Milford"" and ""Mount Repose"""
04013-12-00118-02,community,"Central City (West, West)",Central City (Far West),same compass word repeated in the bracket
06037-09-03703-06,community,"Lancaster & Del Sur (West, West)",Lancaster & Del Sur (Far West),same compass word repeated in the bracket
06037-11-03753-04,community,"Downey (Northeast, Northeast)",Downey (Far Northeast),same compass word repeated in the bracket
16980-SD012-01,community,Austin (Northwest 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
19100-SD013-06,community,North Dallas (South 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
19100-SD015-04,community,Northeast Dallas: Gifford (Southeast 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
21340-SD008-05,community,Northeast El Paso (Northeast 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
23420-SD012-02,community,Downtown Fresno (West 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
23420-SD013-03,community,Roosevelt (East 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
26420-SD028-01,community,Sharpstown: Townpark (West 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
26420-SD029-01,community,Sharpstown: Townpark (East 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
29820-SD013-03,community,"North Las Vegas (Southwest, Southeast, Southeast)",[local review],same compass word repeated in the bracket
29820-SD014-06,community,North Las Vegas (East 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
31080-SD002-04,community,Torrance (West 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
31080-SD028-03,community,El Monte (West 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
31080-SD037-03,community,South Gate (Northwest 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
31080-SD079-06,community,"Long Beach (Northeast, East, East)",[local review],same compass word repeated in the bracket
32003-01-00401-03,community,"North Las Vegas (Northwest, Northwest)",North Las Vegas (Far Northwest),same compass word repeated in the bracket
32820-SD004-02,community,Cordova (Northwest 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
33340-SD016-05,community,West Allis (East 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
35001-01-00704-01,community,Near Heights (East) 1,[local review: neighbourhood name],numbered tie-breaker left in a published name
35001-01-00705-05,community,Near Heights (East) 2,[local review: neighbourhood name],numbered tie-breaker left in a published name
35620-SD033-09,community,"Bensonhurst (East, West, West)",[local review],same compass word repeated in the bracket
35620-SD034-03,community,"Gravesend (West, Northeast, Northeast)",[local review],same compass word repeated in the bracket
35620-SD043-08,community,"East Harlem (South, East, East)",[local review],same compass word repeated in the bracket
35620-SD056-01,community,"Sunset Park (West, Southwest, Southwest)",[local review],same compass word repeated in the bracket
35620-SD056-02,community,"Sunset Park (Central, Southwest, Southwest)",[local review],same compass word repeated in the bracket
35620-SD061-10,community,"Bedford-Stuyvesant (East, East) (Southeast, Northwest)","Bedford-Stuyvesant (Far East) (Southeast, Northwest)",same compass word repeated in the bracket
35620-SD128-03,community,Prospect Lefferts Gardens (West 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
35620-SD128-04,community,"Crown Heights (North, West, West)",[local review],same compass word repeated in the bracket
35620-SD128-10,community,"Bedford-Stuyvesant (West, South, South)",[local review],same compass word repeated in the bracket
35620-SD131-01,community,"Bedford-Stuyvesant (East, East) (Southeast 2)",[local review: neighbourhood name],numbered tie-breaker left in a published name
36047-03-04311-08,community,"Bensonhurst (East, East)",Bensonhurst (Far East),same compass word repeated in the bracket
36061-03-04111-03,community,"East Harlem (North, North)",East Harlem (Far North),same compass word repeated in the bracket
36067-00701-04,community,"Syracuse (North, North)",Syracuse (Far North),same compass word repeated in the bracket
36081-04-04406-03,community,"Forest Hills (North, North)",Forest Hills (Far North),same compass word repeated in the bracket
36740-SD004-01,community,Poinciana (Northwest 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
38060-SD030-01,community,Maryvale (West 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
38060-SD030-02,community,Maryvale (West 3),[local review: neighbourhood name],numbered tie-breaker left in a published name
40900-SD008-07,community,Arden Arcade (North) 2,[local review: neighbourhood name],numbered tie-breaker left in a published name
41620-SD008-01,community,West Valley City (West 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
41700-SD005-02,community,"West Northwest (Southeast, Southeast)",West Northwest (Far Southeast),same compass word repeated in the bracket
44700-SD001-03,community,Northwest Stockton (Northwest 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
44700-SD002-02,community,Northwest Stockton (Southeast 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
46520-SD010-04,community,Ewa (Northeast 2),[local review: neighbourhood name],numbered tie-breaker left in a published name
48141-03308-04,community,"East El Paso (Northeast, Northeast)",East El Paso (Far Northeast),same compass word repeated in the bracket
21340-SD002-01,community,"East El Paso (West, Northeast, Northwest)",[local review],three stacked compass words (split of a split of a split)
21340-SD003-01,community,"East El Paso (West, Northeast, Southeast)",[local review],three stacked compass words (split of a split of a split)
23420-SD011-03,community,"McLane (West, Southwest, Northwest)",[local review],three stacked compass words (split of a split of a split)
23420-SD011-05,community,"McLane (West, Southwest, Southeast)",[local review],three stacked compass words (split of a split of a split)
23420-SD011-06,community,"McLane (West, Northeast, Northwest)",[local review],three stacked compass words (split of a split of a split)
23420-SD011-08,community,"McLane (West, Northeast, Southeast)",[local review],three stacked compass words (split of a split of a split)
29820-SD011-01,community,"North Las Vegas (Southwest, Northwest, North)",[local review],three stacked compass words (split of a split of a split)
29820-SD011-03,community,"North Las Vegas (Northwest, Southeast, West)",[local review],three stacked compass words (split of a split of a split)
29820-SD013-01,community,"North Las Vegas (Southwest, Northwest, South)",[local review],three stacked compass words (split of a split of a split)
29820-SD013-02,community,"North Las Vegas (Southwest, Southeast, Northwest)",[local review],three stacked compass words (split of a split of a split)
29820-SD013-03,community,"North Las Vegas (Southwest, Southeast, Southeast)",[local review],three stacked compass words (split of a split of a split)
29820-SD013-04,community,"North Las Vegas (Southeast, Northeast, West)",[local review],three stacked compass words (split of a split of a split)
29820-SD013-05,community,"North Las Vegas (Southeast, Northeast, North)",[local review],three stacked compass words (split of a split of a split)
29820-SD013-06,community,"North Las Vegas (Southeast, Northeast, Southeast)",[local review],three stacked compass words (split of a split of a split)
29820-SD014-01,community,"North Las Vegas (Northwest, Southeast, East)",[local review],three stacked compass words (split of a split of a split)
31080-SD039-03,community,"Downey (Southwest, North, Northwest)",[local review],three stacked compass words (split of a split of a split)
31080-SD039-05,community,"Downey (Southwest, North, Southeast)",[local review],three stacked compass words (split of a split of a split)
31080-SD051-04,community,"Norwalk (South, Northeast, Northwest)",[local review],three stacked compass words (split of a split of a split)
31080-SD051-06,community,"Norwalk (South, Northeast, Southeast)",[local review],three stacked compass words (split of a split of a split)
31080-SD077-08,community,"Long Beach (Northeast, Northwest, South)",[local review],three stacked compass words (split of a split of a split)
31080-SD077-09,community,"Long Beach (Northeast, Northwest, North)",[local review],three stacked compass words (split of a split of a split)
31080-SD077-10,community,"Long Beach (Northeast, East, West)",[local review],three stacked compass words (split of a split of a split)
31080-SD079-06,community,"Long Beach (Northeast, East, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD007-07,community,"Astoria (Central, South, Southwest)",[local review],three stacked compass words (split of a split of a split)
35620-SD007-08,community,"Astoria (Central, North, Southwest)",[local review],three stacked compass words (split of a split of a split)
35620-SD007-09,community,"Astoria (Central, South, Northeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD007-10,community,"Astoria (Central, North, Northeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD033-08,community,"Gravesend (West, Southwest, West)",[local review],three stacked compass words (split of a split of a split)
35620-SD033-09,community,"Bensonhurst (East, West, West)",[local review],three stacked compass words (split of a split of a split)
35620-SD033-10,community,"Gravesend (West, Southwest, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD033-13,community,"Bensonhurst (East, West, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD033-14,community,"Gravesend (West, Northeast, West)",[local review],three stacked compass words (split of a split of a split)
35620-SD034-02,community,"Gravesend (West, Northeast, Southeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD034-03,community,"Gravesend (West, Northeast, Northeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD038-08,community,"Forest Hills (North, South, West)",[local review],three stacked compass words (split of a split of a split)
35620-SD038-09,community,"Forest Hills (North, South, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD042-03,community,"Harlem (North, South, West)",[local review],three stacked compass words (split of a split of a split)
35620-SD042-04,community,"Harlem (North, South, North)",[local review],three stacked compass words (split of a split of a split)
35620-SD042-07,community,"Harlem (North, South, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD043-03,community,"East Harlem (South, West, South)",[local review],three stacked compass words (split of a split of a split)
35620-SD043-04,community,"East Harlem (South, West, North)",[local review],three stacked compass words (split of a split of a split)
35620-SD043-05,community,"East Harlem (South, East, Southwest)",[local review],three stacked compass words (split of a split of a split)
35620-SD043-06,community,"East Harlem (South, East, Northwest)",[local review],three stacked compass words (split of a split of a split)
35620-SD043-07,community,"East Harlem (North, South, Southwest)",[local review],three stacked compass words (split of a split of a split)
35620-SD043-08,community,"East Harlem (South, East, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD043-09,community,"East Harlem (North, South, Northeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD056-01,community,"Sunset Park (West, Southwest, Southwest)",[local review],three stacked compass words (split of a split of a split)
35620-SD056-02,community,"Sunset Park (Central, Southwest, Southwest)",[local review],three stacked compass words (split of a split of a split)
35620-SD056-03,community,"Sunset Park (West, Southwest, Central)",[local review],three stacked compass words (split of a split of a split)
35620-SD056-05,community,"Sunset Park (Central, Southwest, Northeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD056-06,community,"Sunset Park (Central, Northeast, West)",[local review],three stacked compass words (split of a split of a split)
35620-SD057-03,community,"Sunset Park (Central, Northeast, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD058-01,community,"Sunset Park (West, Southwest, Northeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD061-01,community,"Bedford-Stuyvesant (West, South, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD061-07,community,"Bushwick (West, Southwest, West)",[local review],three stacked compass words (split of a split of a split)
35620-SD061-09,community,"Bushwick (West, Southwest, East)",[local review],three stacked compass words (split of a split of a split)
35620-SD128-04,community,"Crown Heights (North, West, West)",[local review],three stacked compass words (split of a split of a split)
35620-SD128-06,community,"Bedford-Stuyvesant (West, South, Northwest)",[local review],three stacked compass words (split of a split of a split)
35620-SD128-08,community,"Crown Heights (North, West, Southeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD128-09,community,"Crown Heights (North, West, Northeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD128-10,community,"Bedford-Stuyvesant (West, South, South)",[local review],three stacked compass words (split of a split of a split)
35620-SD131-04,community,"Bushwick (East, Southeast, North)",[local review],three stacked compass words (split of a split of a split)
35620-SD131-05,community,"Bushwick (East, Southeast, South)",[local review],three stacked compass words (split of a split of a split)
36047-01-04308-04,community,"Crown Heights (North, East, Southwest)",[local review],three stacked compass words (split of a split of a split)
36047-01-04308-05,community,"Crown Heights (North, East, Northeast)",[local review],three stacked compass words (split of a split of a split)
35620-SD061-10,community,"Bedford-Stuyvesant (East, East) (Southeast, Northwest)",[local review],"two compass brackets: ""(East, East) (Southeast, Northwest)"""
12420-SD007-01,community,Austin: Lost Creek & Austin: River Hills (East),Austin: Lost Creek & River Hills (East),the same place repeated inside one name
16980-SD022-07,community,South Elgin (Far Southwest) & South Elgin,South Elgin (Southwest),the same place repeated inside one name
19100-SD012-01,community,Southeast Dallas: Kleberg & Southeast Dallas,Southeast Dallas: Kleberg,the same place repeated inside one name
19820-SD019-05,community,Howell & Howell & Handy Townships,"Howell, Howell Township & Handy Township",the same place repeated inside one name
20500-SD007-01,community,East Durham & East Durham: Oak Grove,East Durham: Oak Grove,the same place repeated inside one name
31080-SD040-07,community,West Anaheim: Nutwood & West Anaheim,West Anaheim: Nutwood,the same place repeated inside one name
38060-SD026-05,community,Encanto & Encanto: Bronze Boot,Encanto: Bronze Boot,the same place repeated inside one name
24860-SD005-03,community,Southeast Five Forks & Five Forks,Five Forks (Southeast),the same place repeated inside one name
40140-SD007-05,community,East Rancho Cucamonga & Rancho Cucamonga,East Rancho Cucamonga & West Ontario,the same place repeated inside one name
12420-SD002-06,community,Southeast Georgetown & Georgetown (Northwest),Georgetown (Northwest),"redundant ""Southeast Georgetown & Georgetown"""
12420-SD002-09,community,Southeast Georgetown & Georgetown (Southeast),Georgetown (Southeast),"redundant ""Southeast Georgetown & Georgetown"""
14260-SD005-01,community,Far South Boise City,Far South Boise,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
14260-SD005-02,community,South Boise City,South Boise,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
14260-SD007-01,community,Far West Boise City,Far West Boise,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
14260-SD008-01,community,Northwest Boise City,Northwest Boise,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
14260-SD008-02,community,North Boise City,North Boise,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
14260-SD009-01,community,Southeast Boise City,Southeast Boise,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
16001-00701-04,community,West Boise City (Southwest),West Boise (Southwest),"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
16001-00702-01,community,West Boise City (North),West Boise (North),"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
16001-00702-04,community,West Boise City (Southeast),West Boise (Southeast),"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
16001-00702-05,community,West Boise City: Perkins,West Boise: Perkins,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
16001-00800-01,community,Southwest Boise City,Southwest Boise,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
16001-00800-02,community,Downtown Boise City,Downtown Boise,"Census LSAD-style ""Boise City""; sub-districts, districts and pieces say ""Boise"""
06111-11104-01,community,West San Buenaventura (Ventura),West Ventura,"Census formal name; the city and its sub-district are ""Ventura"""
06111-11104-02,community,East San Buenaventura (Ventura): West Saticoy,West Saticoy,"Census formal name; the city and its sub-district are ""Ventura"""
37100-SD001-01,community,West San Buenaventura (Ventura): Pierpont Bay (Northwest),Pierpont Bay (Northwest),"Census formal name; the city and its sub-district are ""Ventura"""
37100-SD001-02,community,West San Buenaventura (Ventura): Pierpont Bay (Southeast),Pierpont Bay (Southeast),"Census formal name; the city and its sub-district are ""Ventura"""
25025-00801-06,community,Fenway & Longwood (Boston city),Fenway & Longwood,"Census LSAD word (""city"") left in the name"
42101-02-03227-09,community,Overbrook (Philadelphia city),Overbrook,"Census LSAD word (""city"") left in the name"
48113-03-02312-05,community,"Northwest Dallas (Southeast, Dallas city)",Northwest Dallas (Southeast),"Census LSAD word (""city"") left in the name"
06037-18-03709-02,community,La Canada-Flintridge,La Cañada Flintridge,official spelling has ñ and no hyphen (parent sub-district already uses it)
06073-03-07311-04,community,Rancho Penasquitos (West),Rancho Peñasquitos (West),official San Diego community name has ñ
06073-07-07326-10,community,Rancho Penasquitos (East),Rancho Peñasquitos (East),official San Diego community name has ñ
46520-SD015,subdistrict,"Moanalua, Aliamanu & Hickam","Moanalua, Āliamanu & Hickam",its communities spell Āliamanu with a kahakō; pick one form for all levels (Hawaiian names elsewhere have none)
27260-SD017-04,community,Saint Augustine South,St. Augustine South,"Census place is ""St. Augustine South"""
27260-SD018-02,community,St. Augustine Shores & Saint Augustine South,St. Augustine Shores & St. Augustine South,"""St."" and ""Saint"" mixed in one name"
38940-SD005-04,community,North Port St. Lucie: Port Saint Lucie (North),North Port St. Lucie (North),"""St."" and ""Saint"" mixed; the sub-name repeats the city"
38940-SD007-01,community,North Port St. Lucie: Port Saint Lucie (South),North Port St. Lucie (South),"""St."" and ""Saint"" mixed; the sub-name repeats the city"
45017-01,community,Saint Matthews,St. Matthews,"Census place ""St. Matthews town"""
22005-05,community,Saint Amant,St. Amant,"Census place ""St. Amant CDP"""
41180-SD003-02,community,North O'Fallon: Saint Paul (West),North O'Fallon: St. Paul (West),"the city is St. Paul, MO"
41180-SD003-03,community,O'Fallon & West St. Peters,North O'Fallon: St. Paul (East),"the city is St. Paul, MO"
26900-SD011-01,community,St Vincent / Greenbriar,St. Vincent & Greenbriar,"""St"" without full stop and "" / "" separator"
12420-SD004-04,community,Dessau Fountains (north),Dessau Fountains (North),lower-case compass word
31080-SD008-04,community,Mid-city & Faircrest Heights (West),Mid-City & Faircrest Heights (West),"LA neighbourhood is ""Mid-City"" (parent sub-district spells it so)"
31080-SD009-01,community,Mid-city & Faircrest Heights (East),Mid-City & Faircrest Heights (East),"LA neighbourhood is ""Mid-City"""
27053-02-01610-01,community,Calhoun Isle: Calhoun Beach,Lowry Hill & the Isles,"""Calhoun Isle"" misspells the city's ""Calhoun Isles""; members include East Bde Maka Ska (lake renamed 2018)"
27053-02-01611-01,community,Calhoun Isle,Lowry Hill East & South Uptown,"bare ""Calhoun Isle"" repeats sibling; its members are Lowry Hill East and South Uptown"
51053-02,community,Fort Barfoot (Fort Pickett),Fort Pickett,Fort Barfoot was renamed back to Fort Pickett in 2025 (own knowledge)
51760-76002-05,community,"Jeff Davis, Walmsley & Westover",[check city list: Jeff Davis],the Jefferson Davis Highway name has been retired in parts of Virginia; check Richmond's current neighbourhood list (own knowledge)
46140-E08,empdistrict,Saint Francis Hospital (61st & Yale),61st & Yale Medical Offices,"dense centre 46140-J03 is already ""Saint Francis Hospital (Yale Ave)""; two items name one hospital"
45300-J06,centre,St. Joseph's Hospital & Raymond James Stadium,St. Joseph's Hospital,"L05 ""St. Joseph's Hospital & Dale Mabry"" also names the hospital; J06 is 45 characters (L/E limit 40)"
45300-L05,centre_local,St. Joseph's Hospital & Dale Mabry,Dale Mabry & Raymond James Stadium,stadium is by Dale Mabry; leave the hospital to J06
42660-E02,empdistrict,Kent Valley & Sea-Tac Airport,Kent Valley Industrial Area,"Sea-Tac is also J09 ""Sea-Tac Airport"", E ""Sea-Tac Airport Terminal"" and ""Sea-Tac Airport South & Des Moines"""
36740-E01,empdistrict,International Drive & Universal Orlando,International Drive Resort Area,"dense centre 36740-J03 is ""Universal Orlando"""
31080-E21,empdistrict,Sun Valley & Hollywood Burbank Airport,Sun Valley & Pacoima Industrial,"E39 is ""Hollywood Burbank Airport"""
26420-E07,empdistrict,Hobby Airport & South Houston,South Houston & Gulfgate Industrial,"E28 is ""William P. Hobby Airport"""
32820-E01,empdistrict,Memphis Airport & FedEx World Hub,FedEx World Hub & Airways Logistics,"another district is ""Memphis International Airport"""
15380-E05,empdistrict,Buffalo Airport & Lancaster Corridor,Cheektowaga & Lancaster Corridor,"E10 is ""Buffalo Niagara International Airport"""
24660-E01,empdistrict,PTI Airport & Piedmont Centre,Piedmont Centre & Airport Logistics,"E06 is ""Piedmont Triad International Airport"""
19100-L06,centre_local,"AT&T Stadium, Globe Life & Six Flags",[merge with or rename vs J17],"dense centre J17 ""Arlington Entertainment District"" covers the same stadiums (1.9 km); note in names.csv flags it"
40140-J01,centre,Hunter Park & UC Riverside,Hunter Park & University Avenue,"E17 is ""UC Riverside"""
28140-J02,centre,College Boulevard & Sprint Campus,College Boulevard Corridor,Sprint no longer exists (T-Mobile merger 2020; campus sold); outdated company name (own knowledge)
12420-J05,centre,Riata Office Park (Apple),Riata Office Park,company in brackets is not used elsewhere; Apple's main Austin campus is on Parmer Lane (own knowledge)
24340-E02,empdistrict,Ford Airport & Patterson Avenue,Gerald R. Ford Airport & Patterson Avenue,"""Ford Airport"" reads as the carmaker"
06037-01-03768-02,community,Torrance,Central Torrance,"part of the city carries the bare city name, same as its parent sub-district and beside ""<city> (compass)"" siblings"
31080-SD059-08,community,West Covina,Central West Covina,"part of the city carries the bare city name, same as its parent sub-district and beside ""<city> (compass)"" siblings"
36055-00904-05,community,Greece,Greece (Central),"part of the city carries the bare city name, same as its parent sub-district and beside ""<city> (compass)"" siblings"
17197-05,piece,"Romeoville, Plainfield & Crest Hill","Bolingbrook, Romeoville & Plainfield","Bolingbrook is 41% of the piece and the largest place, yet absent"
01089-04,piece,"Hazel Green, Harvest & Monrovia","Madison, Hazel Green & Harvest","Madison is 30% and largest, absent"
45079-03,piece,"St. Andrews, Killian & Forest Acres","Northeast Columbia, St. Andrews & Killian","Columbia city is 41% of residents, absent"
49180-D06,district,Forsyth & Stokes Counties,"Winston-Salem, Forsyth & Stokes",Winston-Salem is 62%
16860-D04,district,Hamilton County,Chattanooga & Hamilton County,Chattanooga is 50%
22220-D03,district,Washington & Madison,"Fayetteville, Springdale & Madison County","""Washington & Madison"" reads as streets/presidents; Fayetteville 40%, Springdale 30%"
14260-D04,district,"Ada, Gem & Owyhee","Meridian, Eagle & Kuna",Meridian is 46% (Idaho's 2nd city) behind three county names
34980-SD026,subdistrict,Brentwood,Brentwood & Nolensville,Nolensville is 24% and two of four children
16740-S09,subregion,Mecklenburg,Charlotte & Mecklenburg,Charlotte is 81%
18140-D13,district,"Fairfield, Pickaway, Perry & Hocking","Lancaster, Circleville & Hocking",four bare county names; Fairfield also names a Cincinnati-area city
```
