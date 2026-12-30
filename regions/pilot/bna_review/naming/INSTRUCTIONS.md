# Nashville community-area naming pass (2026-12-29)

The Metro Economic Atlas divides the Nashville metro (Nashville-Davidson--Murfreesboro--Franklin, TN: Davidson,
Rutherford, Williamson, Sumner, Wilson, Maury, Robertson, Dickson, Cheatham, Macon, Hickman, Smith, Cannon and Trousdale
counties) into community areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass suffixes in
brackets, compass prefixes or doubled lists. In Nashville use its recognised neighbourhoods and planning communities
(e.g. Downtown, The Gulch, SoBro, Germantown, Salemtown, North Nashville, Midtown, Music Row, Edgehill, Hillsboro Village,
Belmont-Hillsboro, 12South, Sylvan Park, The Nations, Charlotte Park, West Nashville, Belle Meade, Green Hills, Forest
Hills, Oak Hill, Crieve Hall, Berry Hill, Woodbine, Wedgewood-Houston, Melrose, Radnor, Paragon Mills, Haywood, Antioch,
Cane Ridge, Priest Lake, Una, Donelson, Hermitage, Old Hickory, Inglewood, East Nashville, Lockeland Springs, Cleveland
Park, McFerrin Park, Madison, Rivergate, Bordeaux, Whites Creek, Joelton, Bellevue, Pegram, Goodlettsville). Elsewhere use
cities, towns and CDPs (e.g. Murfreesboro, Smyrna, La Vergne, Blackman, Christiana, Rockvale, Eagleville, Woodbury,
Franklin, Brentwood, Nolensville, Thompson's Station, Spring Hill, Fairview, Leipers Fork, Arrington, College Grove,
Columbia, Mount Pleasant, Culleoka, Hendersonville, Gallatin, Portland, White House, Millersville, Westmoreland,
Springfield, Greenbrier, Coopertown, Adams, Cross Plains, Lebanon, Mount Juliet, Watertown, Gladeville, Green Hill,
Dickson, Burns, White Bluff, Centerville, Ashland City, Kingston Springs, Pleasant View, Lafayette, Carthage, Gordonsville,
Hartsville).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Nashville International Airport",
   "Radnor Lake").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Nashville notes: Nashville's planning communities (Antioch, Bellevue, Bordeaux-Whites Creek, Donelson, Green Hills-Midtown,
Madison, Southeast, West Nashville and others) may stand as names but should not repeat with compass suffixes; prefer
recognised neighbourhoods inside them. Cities split into several areas (Murfreesboro, Franklin, Smyrna, Hendersonville,
Gallatin, Lebanon, Mount Juliet, Columbia, Spring Hill) take a recognised neighbourhood, landmark or road in parentheses
rather than a compass point. Special land-use areas keep a plain place name ("Nashville International Airport",
"Percy Priest Lake").
