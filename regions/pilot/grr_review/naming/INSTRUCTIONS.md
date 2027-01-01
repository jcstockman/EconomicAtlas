# Grand Rapids community-area naming pass (2027-01-01)

The Metro Economic Atlas divides the Grand Rapids metro (Grand Rapids-Wyoming-Kentwood, MI: Kent, Ottawa, Barry, Ionia and
Montcalm counties) into community areas of roughly 5,000-30,000 residents. Some carry mechanical names: compass suffixes in
brackets ("Northeast Wyoming (Northwest)", "McBride (West)", "Holland Township (East)"), compass prefixes, doubled lists
("Bloomer & Montcalm Townships & McBride", "Boston & Odessa Townships & Orleans"), near-duplicate township lists
("Boston & Odessa Townships", "Orangeville & Barry Townships" beside "Yankee Springs & Orangeville Townships"), and
organisation names standing in for neighbourhoods ("Millbrook Community Bridgeworks", "Seeds of Promise & Grandville
Avenue"). In Grand Rapids use its recognised neighbourhoods (e.g. Heritage Hill, Downtown, Midtown, Belknap Lookout,
Creston, Highland Park, North End, Fulton Heights, East Hills, Eastown, Uptown, Baxter, Madison Area, Oakdale, Alger Heights,
Garfield Park, Burton Heights, Roosevelt Park, Black Hills, John Ball Park, West Grand, Westside Connection, Stocking, Shawmut
Hills, Millbrook, Ken-O-Sha Park, Southeast End, Southeast Community, Ridgemoor). Elsewhere use cities, villages, townships,
CDPs and communities (e.g. Wyoming, Godfrey-Lee, Rogers Heights, Kentwood, Cutlerville, Byron Center, Grandville, Walker,
Standale, Comstock Park, Alpine, Rockford, Sparta, Cedar Springs, Lowell, Ada, Cascade, Forest Hills, East Grand Rapids,
Caledonia, Dutton, Gaines, Holland, Park Township, Zeeland, Jenison, Hudsonville, Georgetown, Allendale, Coopersville, Grand
Haven, Spring Lake, Ferrysburg, Hastings, Middleville, Nashville, Delton, Ionia, Belding, Portland, Lake Odessa, Saranac,
Greenville, Carson City, Stanton, Howard City, Lakeview, Six Lakes, Edmore, Sheridan).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Gerald R. Ford International Airport",
   "Bellamy Creek & Ionia Prisons").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.



Grand Rapids notes: cities split into several parts (Wyoming, Kentwood, Holland Township, Georgetown Township) take a
recognised neighbourhood, CDP, school district or landmark in parentheses or as the name (e.g. Godfrey-Lee, Rogers Heights,
Jenison) rather than a compass point. In the rural counties, where a township list is long or repeated, prefer the city or
village that holds most of the residents ("Carson City & Crystal", "Lake Odessa", "Nashville & Castleton"), two names at
most. Special land-use areas keep a plain place name.
