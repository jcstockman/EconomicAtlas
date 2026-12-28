# San Antonio community-area naming pass (2026-12-27)

The Metro Economic Atlas divides the San Antonio metro (San Antonio-New Braunfels, TX: Bexar, Comal, Guadalupe, Wilson,
Medina, Atascosa, Kendall and Bandera counties) into community areas of roughly 8,000-35,000 residents. Many carry
mechanical names: compass suffixes in brackets ("Far West (Southwest)", "Westside (Southeast, Southwest)", "Grass Pond
Colony (Central)", "Castroville (Northeast)"), planning-area labels with colons ("Near Northeast: Fratt (West)",
"NW San Antonio: Cross Mountain (South)", "Greater Airport Area: North Loop"), compass prefixes ("Southeast New Braunfels
(Northwest)", "Far Northeast Bexar") or doubled names ("Ditto & Pleasanton & Jourdanton"). In San Antonio use its
recognised neighbourhoods and areas (e.g. Downtown, King William, Lavaca, Southtown, Monte Vista, Tobin Hill, Alamo
Heights, Olmos Park, Terrell Hills, Mahncke Park, Government Hill, Dignowity Hill, Denver Heights, Highland Park,
Harlandale, Mission Reach, Brooks, Southside, Palm Heights, Prospect Hill, Woodlawn Lake, Jefferson, Deco District,
Los Angeles Heights, Beacon Hill, Balcones Heights, Leon Valley, Castle Hills, Shavano Park, Hollywood Park, Medical
Center, South Texas Medical Center, Oak Hills, Wurzbach, Thousand Oaks, Uptown Broadway, Shearer Hills, Northwood,
Oak Park, Stone Oak, Encino Park, Hill Country Village, The Dominion, Fair Oaks Ranch, Westover Hills, Alamo Ranch,
Culebra, Potranco, Westwood Village, Kelly, Port San Antonio, Lackland, Valley Hi, Pearsall Park, Southwest Research,
Camelot, Northeast Lakeview, Lake Pointe, Judson, Wetmore, Windcrest, Kirby, St. Hedwig, Converse, Live Oak,
Universal City, Randolph, Selma, Schertz, Cibolo). Elsewhere use towns, CDPs and recognised areas (e.g. Gruene, Canyon
Lake, Startzville, Spring Branch, Bulverde, Garden Ridge, McQueeney, Marion, Geronimo, Kingsbury, Santa Clara, Zuehl,
La Vernia, Stockdale, Poth, Floresville, Pleasanton, Jourdanton, Poteet, Lytle, Somerset, Von Ormy, Castroville, La Coste,
Rio Medina, Mico, Natalia, Devine, Hondo, D'Hanis, Lakehills, Pipe Creek, Bandera, Comfort, Kendalia, Sisterdale,
Waring, Boerne).
The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"places" gives the city or CDP shares; "official" names an official neighbourhood set the area follows, when any;
"touching" lists the current names of areas that touch it. Use the point and bbox to place each area on the street
grid. You may use web search to check neighbourhood boundaries (city planning-area maps, CDP and planned-community
names, local usage); do not fill in forms or log in anywhere. `all_names.txt` lists every community area name in the
metro.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good: a real place
   or neighbourhood name, even one that starts with a compass word ("North Park", "East Village", "South Park").
2. Prefer one recognised neighbourhood, CDP or planned-community name. Two names joined with " & " are fine when the
   area spans both. Never more than two names. A hyphenated official name counts as one name.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, avenue, college or station in parentheses instead of a compass point. Use a
   compass word only as a last resort, and then a single one.
4. No two areas in the whole metro may share a name (check `all_names.txt` for names outside your brief); within your
   brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as "Little
   Saigon" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("San Antonio International Airport",
   "Brown Creek Correctional Institution").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

San Antonio notes: the city's planning-area names ("Near Northeast", "North Central", "Far West", "West Northwest",
"Greater Airport Area") are statistical labels: replace them with neighbourhood names where residents use those.
"Westside", "Eastside" and "Southside" are real but large: qualify a part by a neighbourhood, park or landmark. Joint
Base San Antonio parts (Fort Sam Houston, Lackland, Randolph, Camp Bullis) keep their base names.
