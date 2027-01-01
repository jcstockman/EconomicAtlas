# Birmingham community-area naming pass (2027-01-01)

The Metro Economic Atlas divides the Birmingham metro (Birmingham, AL: Jefferson, Shelby, St. Clair, Walker, Blount, Chilton
and Bibb counties) into community areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass suffixes in
brackets, compass prefixes, doubled lists ("Roebuck & Huffman & Birmingham", "Highland Lakes & Meadowbrook & Eagle Point")
and small crossroads or subdivision names standing in for larger areas ("Partridge Crossroads", "Collins Chapel",
"Chulavista", "Margaret", "Hopkins"). In Birmingham use its recognised neighbourhoods and communities (e.g. Downtown,
Southside, Five Points South, Lakeview, Glen Iris, Highland Park, Forest Park, Crestwood, Crestline, Avondale, Woodlawn,
East Lake, Roebuck, Huffman, Center Point, North Birmingham, Norwood, Druid Hills, Fountain Heights, Smithfield, Titusville,
West End, Ensley, Wylam, Pratt City, Airport Highlands, Kingston, South East Lake, Red Mountain, Redmont, Oxmoor). Elsewhere
use cities, towns and communities (e.g. Mountain Brook, Homewood, Vestavia Hills, Hoover, Riverchase, Ross Bridge, Bluff
Park, Inverness, Greystone, Highland Lakes, Meadowbrook, Pelham, Helena, Alabaster, Calera, Chelsea, Columbiana, Harpersville,
Montevallo, Bessemer, Fairfield, Hueytown, Pleasant Grove, McCalla, Adamsville, Forestdale, Fultondale, Gardendale, Mount
Olive, Kimberly, Morris, Warrior, Tarrant, Pinson, Clay, Trussville, Irondale, Leeds, Moody, Odenville, Springville,
Margaret, Pell City, Ashville, Oneonta, Cleveland, Locust Fork, Hayden, Jasper, Cordova, Dora, Sumiton, Carbon Hill, Clanton,
Thorsby, Jemison, Maplesville, Brent, Centreville, West Blocton).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Birmingham-Shuttlesworth International Airport",
   "Oak Mountain State Park", "Lake Purdy").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Birmingham notes: areas split into several parts (Oneonta, Clanton, Hoover, Vestavia Hills, Pelham, Center Point, Jasper)
take a recognised neighbourhood, community or landmark in parentheses rather than a compass point; where a crossroads name
stands in for a larger rural area, prefer the town or towns that hold most of its residents. Special land-use areas keep a
plain place name.
