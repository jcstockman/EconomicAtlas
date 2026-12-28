# Cincinnati community-area naming pass (2026-12-28)

The Metro Economic Atlas divides the Cincinnati metro (Cincinnati, OH-KY-IN: Hamilton, Butler, Warren, Clermont and Brown
counties in Ohio; Boone, Kenton, Campbell, Grant, Gallatin, Pendleton and Bracken counties in Kentucky; Dearborn and
Ohio counties in Indiana) into community areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass
suffixes in brackets ("Reading (North)"), compass prefixes or doubled lists. In the city of Cincinnati use its 52
official neighbourhoods (e.g. Downtown, Over-the-Rhine, West End, Pendleton, Mount Adams, Clifton, CUF, Corryville,
Avondale, Walnut Hills, Evanston, East Walnut Hills, Hyde Park, Oakley, Mount Lookout, Columbia-Tusculum, East End,
Linwood, Madisonville, Kennedy Heights, Pleasant Ridge, Westwood, East Price Hill, West Price Hill, Lower Price Hill,
Sedamsville, Riverside, Sayler Park, Mount Airy, College Hill, Northside, Camp Washington, Spring Grove Village,
Winton Hills, Bond Hill, Roselawn, Carthage, Hartwell, Mount Washington, California). Elsewhere use cities, villages,
townships and CDPs (e.g. Norwood, St. Bernard, Elmwood Place, Cheviot, Delhi, Green Township, Colerain, Springfield
Township, Finneytown, Mount Healthy, Blue Ash, Montgomery, Indian Hill, Mariemont, Anderson, Mason, Lebanon, West Chester,
Liberty Township, Fairfield, Hamilton, Middletown, Oxford, Milford, Loveland, Batavia, Amelia, Covington, Newport,
Bellevue, Fort Thomas, Fort Mitchell, Erlanger, Florence, Burlington, Hebron, Union, Independence, Alexandria,
Lawrenceburg, Greendale, Aurora).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Cincinnati/Northern Kentucky International Airport",
   "Spring Grove Cemetery").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

Cincinnati notes: townships split into several areas (Colerain, Green, Delhi, Union, Liberty, West Chester, Hamilton
Township) take a recognised neighbourhood, village or road in parentheses (e.g. "Colerain (Northgate)") rather than a
compass point.
