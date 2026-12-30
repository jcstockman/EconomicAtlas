# Cleveland community-area naming pass (2026-12-30)

The Metro Economic Atlas divides the Cleveland metro (Cleveland, OH: Cuyahoga, Lorain, Lake, Medina, Geauga and Ashtabula
counties) into community areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass suffixes in
brackets, compass prefixes or doubled lists. In Cleveland use its recognised neighbourhoods (e.g. Downtown, Ohio City,
Tremont, Detroit-Shoreway, Gordon Square, Edgewater, Cudell, West Boulevard, Clark-Fulton, Stockyards, Brooklyn Centre,
Old Brooklyn, Jefferson, Kamm's Corners, Puritas-Longmead, Bellaire-Puritas, West Park, Hopkins, Midtown, AsiaTown,
Hough, Fairfax, University Circle, Little Italy, Glenville, St. Clair-Superior, Collinwood, North Shore Collinwood,
Euclid-Green, Slavic Village, Broadway, Union-Miles, Mount Pleasant, Lee-Harvard, Buckeye-Shaker, Kinsman, Central,
Goodrich-Kirtland Park, Clarkwood, Lee-Seville). Elsewhere use cities, villages and townships (e.g. Lakewood, Rocky River,
Bay Village, Westlake, Fairview Park, North Olmsted, Olmsted Falls, Berea, Brook Park, Middleburg Heights, Parma, Parma
Heights, Seven Hills, Independence, Brooklyn, Cuyahoga Heights, Garfield Heights, Maple Heights, Bedford, Bedford Heights,
Warrensville Heights, Shaker Heights, Cleveland Heights, University Heights, South Euclid, Lyndhurst, Mayfield Heights,
Richmond Heights, Highland Heights, Beachwood, Pepper Pike, Orange, Solon, Chagrin Falls, Euclid, East Cleveland,
Strongsville, North Royalton, Broadview Heights, Brecksville, Mentor, Willoughby, Eastlake, Wickliffe, Painesville,
Madison, Chardon, Chesterland, Burton, Middlefield, Ashtabula, Conneaut, Geneva, Jefferson, Lorain, Elyria, Avon, Avon
Lake, North Ridgeville, Sheffield Lake, Amherst, Oberlin, Wellington, Medina, Brunswick, Wadsworth, Lodi).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Cleveland Hopkins Airport",
   "Cuyahoga Valley National Park").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Cleveland notes: the city's statistical planning areas (above) are recognised names; prefer them to compass labels.
Suburbs split into several areas (Parma, Lakewood, Strongsville, Mentor, Elyria, Lorain, Medina) take a recognised
neighbourhood, landmark or road in parentheses rather than a compass point. Special land-use areas keep a plain place
name ("Cleveland Hopkins International Airport", "Cuyahoga Valley National Park").
