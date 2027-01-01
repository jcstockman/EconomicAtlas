# Richmond community-area naming pass (2027-01-01)

The Metro Economic Atlas divides the Richmond metro (Richmond, VA: the cities of Richmond, Petersburg, Colonial Heights and
Hopewell; Henrico, Chesterfield, Hanover, Goochland, Powhatan, Amelia, New Kent, King William, King and Queen, Charles City,
Prince George, Dinwiddie and Sussex counties) into community areas of roughly 8,000-35,000 residents. Some carry mechanical
names: compass suffixes in brackets, compass prefixes, colon qualifiers, doubled lists, and small crossroads or subdivision
names standing in for larger areas ("Burgess", "Otterdale", "Carps Corner", "Fair Woods", "Plain View", "Lanes Corner",
"Roaches Corner", "Jessup Farm Acres", "Falling Creek Farms"). In Richmond use its recognised neighbourhoods and areas (e.g.
Downtown, Shockoe Bottom, Shockoe Slip, Church Hill, Fulton, Union Hill, Jackson Ward, Monroe Ward, Carver, The Fan, Museum
District, Carytown, Byrd Park, Randolph, Oregon Hill, Scott's Addition, Northside, Ginter Park, Bellevue, Highland Park,
Barton Heights, Brookland Park, Manchester, Blackwell, Swansboro, Woodland Heights, Forest Hill, Westover Hills, Stratford
Hills, Southside, Broad Rock, Hioaks, Huguenot, Westhampton, Windsor Farms, Near West End, Far West End). In Henrico use
Short Pump, Tuckahoe, Gayton, Innsbrook, Wyndham, Glen Allen, Lakeside, Laurel, Dumbarton, Chamberlayne, Highland Springs,
Sandston, Varina, Montrose, Fair Oaks, Ridge, Westwood, Three Chopt. In Chesterfield use Midlothian, Bon Air, Brandermill,
Woodlake, Swift Creek, Chester, Enon, Ettrick, Matoaca, Meadowbrook, Bellwood, Bensley, Chesterfield Courthouse, Salisbury,
Robious, Stonehenge, Winterpock, Moseley. Elsewhere use cities, towns and communities (e.g. Mechanicsville, Atlee, Ashland,
Montpelier, Hanover Courthouse, Goochland, Crozier, Manakin-Sabot, Centerville, Powhatan, Amelia Court House, New Kent,
Quinton, Providence Forge, West Point, King William, Aylett, Charles City, Petersburg, Colonial Heights, Hopewell, Prince
George, Disputanta, Dinwiddie, McKenney, Waverly, Stony Creek).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Richmond International Airport",
   "Fort Gregg-Adams", "Fort Barfoot").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Richmond notes: areas split into several parts (Richmond neighbourhoods, Mechanicsville, Tuckahoe, Midlothian, Bon Air,
Prince George) take a recognised neighbourhood, landmark or road in parentheses rather than a compass point. Fort Lee is now
Fort Gregg-Adams and Fort Pickett is Fort Barfoot; use the current names. Special land-use areas keep a plain place name.
