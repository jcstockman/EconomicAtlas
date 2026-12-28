# Las Vegas community-area naming pass (2026-12-28)

The Metro Economic Atlas divides the Las Vegas metro (Las Vegas-Henderson-North Las Vegas, NV: Clark County) into
community areas of roughly 8,000-35,000 residents. Most carry mechanical names: compass suffixes in brackets ("Angel Park
(East, Northeast)", "Rancho (Northwest)", "Tule Springs (South)"), compass prefixes ("East Henderson", "Northwest
Paradise", "Far East Henderson") or colon labels ("North Las Vegas: North", "Henderson: Northeast"). Use recognised
neighbourhoods, master-planned communities, villages and landmarks (e.g. Downtown, Fremont East, Arts District, Huntridge,
Scotch 80s, Rancho Circle, Twin Lakes, Charleston Heights, Westside, Meadows, Peccole Ranch, Canyon Gate, Desert Shores,
The Lakes, Summerlin (its villages: The Hills, The Trails, Sun City Summerlin, The Ridges, Red Rock Country Club, Siena,
The Vistas, Willows, Mesa Ridge, Sagebrush, Stonebridge, Reverence), Centennial Hills, Providence, Skye Canyon, Tule
Springs, Lone Mountain, La Madre, Aliante, Eldorado, Craig Ranch, Valley Vista, Sunrise Manor, Nellis, Whitney,
Hollywood, Paradise, the Strip, University District (UNLV), Winchester, Spring Valley, Chinatown, Enterprise, Mountain's
Edge, Southern Highlands, Rhodes Ranch, Silverado Ranch, Henderson (its areas: Green Valley, Green Valley Ranch,
Anthem, Seven Hills, MacDonald Ranch, Inspirada, Cadence, Lake Las Vegas, Whitney Ranch, Pittman, Downtown Henderson,
Old Vegas Ranch), Boulder City, Mesquite, Laughlin, Moapa Valley (Logandale, Overton), Indian Springs, Sandy Valley,
Searchlight, Blue Diamond, Mount Charleston).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Harry Reid International Airport",
   "Nellis Air Force Base").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.

Las Vegas notes: much of the valley is unincorporated towns (Paradise, Enterprise, Spring Valley, Sunrise Manor,
Whitney, Winchester) split into many areas; give each part a recognised neighbourhood, master-planned community, casino
corridor or major road in parentheses (e.g. "Spring Valley (Rainbow)", "Enterprise (Southern Highlands)") rather than a
compass point. Keep "Las Vegas:", "Henderson:" or "North Las Vegas:" prefixes only where the city name is needed to make a
name clear; drop them when the neighbourhood alone is recognised and unique.
