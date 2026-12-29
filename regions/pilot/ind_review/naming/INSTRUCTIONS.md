# Indianapolis community-area naming pass (2026-12-29)

The Metro Economic Atlas divides the Indianapolis metro (Indianapolis-Carmel-Greenwood, IN: Marion, Hamilton, Hendricks,
Johnson, Madison, Hancock, Boone, Morgan, Shelby, Brown and Tipton counties) into community areas of roughly 8,000-35,000
residents. Some carry mechanical names: compass suffixes in brackets, compass prefixes or doubled lists. In Indianapolis
use its recognised neighbourhoods, townships and areas (e.g. Downtown, Mass Ave, Fountain Square, Lockerbie Square,
Old Northside, Herron-Morton Place, Fall Creek Place, Mapleton-Fall Creek, Butler-Tarkington, Meridian-Kessler, Broad
Ripple, SoBro, Keystone at the Crossing, Nora, Castleton, Glendale, Irvington, Near Eastside, Martindale-Brightwood,
Haughville, Near Westside, Stringtown, Garfield Park, Bates-Hendricks, University Heights, Southport, Homecroft,
Eagle Creek, Traders Point, Augusta, College Park, Lafayette Square, Speedway, Beech Grove, Lawrence, Fort Benjamin
Harrison, Oaklandon, Geist, Warren Park, Cumberland, Wanamaker, Acton, New Augusta, Clermont, West Newton, Camby).
Elsewhere use cities, towns, townships and CDPs (e.g. Carmel, Fishers, Noblesville, Westfield, Cicero, Arcadia,
Sheridan, Anderson, Pendleton, Lapel, Elwood, Alexandria, Chesterfield, Frankton, Greenfield, McCordsville, Fortville,
New Palestine, Brownsburg, Avon, Plainfield, Danville, Pittsboro, Zionsville, Whitestown, Lebanon, Thorntown, Greenwood,
Franklin, Bargersville, Whiteland, New Whiteland, Edinburgh, Mooresville, Martinsville, Nashville, Shelbyville, Tipton).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Indianapolis International Airport",
   "Camp Atterbury").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Indianapolis notes: Indianapolis township names (Pike, Washington, Lawrence, Warren, Wayne, Decatur, Perry, Franklin,
Center) are recognised and may serve as names or qualifiers, but prefer neighbourhood names inside them. Cities split into
several areas (Carmel, Fishers, Noblesville, Westfield, Anderson, Greenwood, Lawrence) take a recognised neighbourhood,
landmark or road in parentheses rather than a compass point. Special land-use areas keep a plain place name
("Indianapolis International Airport", "Fort Benjamin Harrison State Park").
