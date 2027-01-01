# Memphis community-area naming pass (2027-01-01)

The Metro Economic Atlas divides the Memphis metro (Memphis, TN-MS-AR: Shelby, Tipton and Fayette counties in Tennessee; DeSoto,
Tate, Tunica, Marshall and Benton in Mississippi; Crittenden in Arkansas) into community areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass suffixes in
brackets, compass prefixes or doubled lists. In Memphis use its recognised neighbourhoods and areas (e.g. Downtown, South Main, Harbor Town, Mud Island,
Uptown, Pinch District, Medical District, Midtown, Cooper-Young, Overton Square, Central Gardens, Evergreen, Crosstown,
Binghampton, Orange Mound, Chickasaw Gardens, High Point Terrace, East Memphis, Poplar-Perkins, White Station, University
District, Highland Heights, Berclair, Nutbush, Jackson, Raleigh, Frayser, Hollywood, North Memphis, Klondike, Smokey City,
South Memphis, Soulsville, Riverside, Westwood, Whitehaven, Parkway Village, Oakhaven, Fox Meadows, Mall of Memphis,
Hickory Hill, Southwind, Windyke, Cordova, Shelby Farms, Berclair, Sycamore View). Elsewhere use cities, towns and
communities (e.g. Bartlett, Germantown, Collierville, Lakeland, Arlington, Millington, Atoka, Munford, Covington, Brighton,
Oakland, Somerville, Piperton, Rossville, Gallaway, Southaven, Horn Lake, Olive Branch, Hernando, Walls, Nesbit, Lake
Cormorant, Senatobia, Coldwater, Tunica, Robinsonville, Holly Springs, Byhalia, Potts Camp, Ashland, West Memphis, Marion,
Earle).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Memphis International Airport",
   "Shelby Farms Park", "NSA Mid-South").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Memphis notes: Memphis neighbourhoods (above) are preferred to compass labels. Areas split into several parts (Memphis,
Cordova, Hickory Hill, Bartlett, Southaven, Olive Branch, Hernando) take a recognised neighbourhood, landmark or road in
parentheses rather than a compass point. Special land-use areas keep a plain place name ("Memphis International Airport").
