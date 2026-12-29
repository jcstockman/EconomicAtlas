# Columbus community-area naming pass (2026-12-29)

The Metro Economic Atlas divides the Columbus metro (Columbus, OH: Franklin, Delaware, Licking, Fairfield, Union,
Pickaway, Madison, Morrow, Perry and Hocking counties) into community areas of roughly 8,000-35,000 residents. Some carry
mechanical names: compass suffixes in brackets, compass prefixes or doubled lists. In Columbus use its recognised
neighbourhoods and planning areas (e.g. Downtown, Short North, Italian Village, Victorian Village, Harrison West,
University District, Clintonville, Old North Columbus, Weinland Park, Milo-Grogan, Linden, North Linden, South Linden,
Near East, King-Lincoln Bronzeville, Olde Towne East, Franklin Park, Driving Park, Near South, Merion Village,
German Village, Brewery District, Schumacher Place, Southern Orchards, Hilltop, Franklinton, Westgate, Westland,
Lincoln Village, Eastmoor, Walnut Ridge, Eastland, Brice, Mideast, Northland, Sharon Woods, Beechwold, Worthington Hills,
Polaris, Rocky Fork-Blacklick, Far East, Far North, Far Northwest, Far South, Greater Hilltop). Elsewhere use cities,
villages, townships and CDPs (e.g. Bexley, Whitehall, Reynoldsburg, Gahanna, New Albany, Westerville, Worthington,
Upper Arlington, Grandview Heights, Hilliard, Dublin, Grove City, Groveport, Obetz, Canal Winchester, Pickerington,
Lancaster, Baltimore, Lithopolis, Carroll, Circleville, Ashville, Delaware, Powell, Sunbury, Galena, Lewis Center,
Orange Township, Genoa Township, Liberty Township, Marysville, Plain City, Jerome Township, London, West Jefferson,
Mount Sterling, Newark, Heath, Granville, Johnstown, Pataskala, Hebron, Buckeye Lake, Utica, Mount Gilead, Cardington,
New Lexington, Logan, Nelsonville area, Dumontville, Huber Ridge, Blacklick Estates, Lincoln Village).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("John Glenn International Airport",
   "Rickenbacker").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Columbus notes: cities split into several areas (Columbus planning areas, Westerville, Reynoldsburg, Pickerington,
Dublin, Hilliard, Grove City, Newark, Lancaster) take a recognised neighbourhood, landmark or road in parentheses rather
than a compass point. "Dumontville" is a small CDP: replace it where it stands for a larger area. Planning-area names
such as "Northland", "Far East" or "Rocky Fork-Blacklick" may stay where they fit but should not repeat with compass
suffixes. Special land-use areas keep a plain place name ("John Glenn International Airport", "Rickenbacker").
