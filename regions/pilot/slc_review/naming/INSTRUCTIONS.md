# Salt Lake City community-area naming pass (2027-01-01)

The Metro Economic Atlas divides the Salt Lake City metro (Salt Lake City, UT: Salt Lake and Tooele counties) into community
areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass suffixes in brackets (some doubled, such as
"West Valley City (West, East)"), compass prefixes, colon qualifiers, "metro Township" and "Community" labels. In Salt Lake
City use its recognised neighbourhoods and areas (e.g. Downtown, Central City, Central Ninth, Granary District, Marmalade,
Capitol Hill, The Avenues, Federal Heights, University, Yalecrest, East Bench, Foothill, Sugar House, Liberty Wells,
Ballpark, People's Freeway, Glendale, Poplar Grove, Fairpark, Jordan Meadows, Westpointe, Rose Park, Wingpointe). Elsewhere
use cities, townships and communities (e.g. South Salt Lake, Millcreek, Olympus Cove, Canyon Rim, Holladay, Murray,
Cottonwood Heights, Midvale, Union, Sandy, Granite, White City, Draper, South Mountain, Taylorsville, West Valley City,
Hunter, Granger, Chesterfield, Kearns, Magna, West Jordan, Copper Hills, Jordan Landing, South Jordan, Daybreak, Riverton,
Herriman, Rosecrest, Bluffdale, Tooele, Grantsville, Stansbury Park, Erda, Lake Point, Stockton, Wendover, Dugway).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Salt Lake City International Airport",
   "South Valley Regional Airport", "Great Salt Lake").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Salt Lake City notes: areas split into several parts (Salt Lake City neighbourhoods, West Valley City, West Jordan, South
Jordan, Herriman, Riverton, Sandy, Murray, Millcreek, Magna, Kearns, Taylorsville, Draper, Tooele) take a recognised
neighbourhood, community, planned community (e.g. Daybreak) or landmark in parentheses rather than a compass point; use
Salt Lake County's community and township names where the city has none. Drop "metro Township" and "Community" from names.
Special land-use areas keep a plain place name.
