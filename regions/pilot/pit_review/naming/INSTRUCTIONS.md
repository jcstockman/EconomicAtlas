# Pittsburgh community-area naming pass (2026-12-28)

The Metro Economic Atlas divides the Pittsburgh metro (Pittsburgh, PA: Allegheny, Westmoreland, Washington, Butler,
Beaver, Fayette, Lawrence and Armstrong counties) into community areas of roughly 8,000-35,000 residents. Some carry
mechanical names: compass suffixes in brackets ("West Deer Township (Northwest)", "Robinson Township (Northwest)"),
compass prefixes ("North Penn Hills Township", "Southwest Penn Hills Township") or doubled lists. In the city of
Pittsburgh use its official neighbourhoods (e.g. Downtown, Strip District, Lawrenceville, Polish Hill, Bloomfield,
Garfield, East Liberty, Shadyside, Squirrel Hill, Greenfield, Hazelwood, Oakland, Hill District, Point Breeze, Highland
Park, Morningside, Stanton Heights, Homewood, Larimer, North Shore, Allegheny West, Manchester, Central Northside,
Troy Hill, Spring Garden, Brighton Heights, Perry North, Perry South, Observatory Hill, South Side Flats, South Side
Slopes, Mount Washington, Duquesne Heights, Beechview, Brookline, Carrick, Overbrook, Banksville, Greentree, Sheraden,
Elliott, Crafton Heights, Westwood, West End). Elsewhere use boroughs, townships, cities and CDPs (e.g. Penn Hills,
Monroeville, Plum, Wilkinsburg, McKeesport, West Mifflin, Munhall, Homestead, Mount Lebanon, Bethel Park, Upper St.
Clair, Moon, Robinson, Coraopolis, Sewickley, Ross, Shaler, McCandless, Hampton, Fox Chapel, O'Hara, Cranberry,
Zelienople, Butler, Kittanning, Ford City, New Castle, Ellwood City, Beaver, Aliquippa, Ambridge, Beaver Falls,
Greensburg, Latrobe, Jeannette, Murrysville, New Kensington, Irwin, North Huntingdon, Uniontown, Connellsville,
Washington, Canonsburg, Peters, Charleroi, Monessen).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Pittsburgh International Airport",
   "State Correctional Institution Greene").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

Pittsburgh notes: townships split into several areas ("Penn Hills", "Robinson", "West Deer", "Hempfield") take a
recognised village, neighbourhood or road within them in parentheses (e.g. "Penn Hills (Rosedale)", "Hempfield
(Grapeville)") or a plain village name (Universal, Bairdford, Gibsonia), not a compass point. Keep Pennsylvania's
township wording only where it is the usual name ("Robinson Township" is fine, "Moon" alone is also fine).
