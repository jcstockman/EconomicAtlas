# Louisville community-area naming pass (2027-01-01)

The Metro Economic Atlas divides the Louisville metro (Louisville/Jefferson County, KY-IN: Jefferson, Bullitt, Oldham,
Shelby, Spencer, Henry, Nelson and Meade counties in Kentucky; Clark, Floyd, Harrison and Washington in Indiana) into
community areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass suffixes in brackets, compass
prefixes, colon qualifiers, doubled lists, and Louisville Metro planning-district labels ("Northwest Core", "West Core",
"Southeast Core", "Central Preston", "Central Bardstown: Dravo", "South-Central Dixie", "East Metro", "North Floyd's Fork").
In Louisville use its recognised neighbourhoods and areas (e.g. Downtown, NuLu, Butchertown, Phoenix Hill, Old Louisville,
Limerick, Smoketown, Shelby Park, Germantown, Schnitzelburg, Highlands, Cherokee Triangle, Crescent Hill, Clifton,
Bonnycastle, Belknap, Deer Park, Hikes Point, Bon Air, Audubon Park, Beechmont, Iroquois, Kenwood Hill, South Louisville,
Wyandotte, Taylor Berry, Portland, Shawnee, Russell, California, Chickasaw, Park DuValle, Algonquin, Parkland, Park Hill,
Shively, Pleasure Ridge Park, Valley Station, Fairdale, Okolona, Fern Creek, Highview, Buechel, Newburg, Camp Taylor,
Indian Hills, Prospect, Anchorage, Lyndon, St. Matthews, Hurstbourne, Jeffersontown, Middletown, Douglass Hills,
Anchorage, Worthington Hills, Norton Commons, Fisherville). Elsewhere use cities, towns and communities (e.g. Shepherdsville,
Mount Washington, Hillview, Lebanon Junction, Bardstown, New Haven, Taylorsville, La Grange, Crestwood, Buckner, Pewee
Valley, Goshen, Shelbyville, Simpsonville, Eminence, New Castle, Brandenburg, Muldraugh, Ekron, Jeffersonville,
Clarksville, Sellersburg, Charlestown, Utica, Borden, New Albany, Floyds Knobs, Georgetown, Greenville, Lanesville,
Corydon, Palmyra, Elizabeth, Salem, Pekin).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Louisville Muhammad Ali International Airport",
   "Fort Knox", "Iroquois Park").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Louisville notes: the Louisville Metro planning-district labels above are not names residents use: replace them with
recognised neighbourhoods. Areas split into several parts (Louisville neighbourhoods, New Albany, Jeffersonville,
Shepherdsville, Mount Washington, Salem) take a recognised neighbourhood, landmark or road in parentheses rather than a
compass point. "Buck Grove" (Meade County) is a small crossroads standing in for most of Meade County: prefer Brandenburg,
Muldraugh, Ekron or other Meade County places. Special land-use areas keep a plain place name ("Louisville Muhammad Ali
International Airport" may be shortened to "Louisville Airport & UPS Worldport", as now).
