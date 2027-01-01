# Fresno community-area naming pass (2027-01-01)

The Metro Economic Atlas divides the Fresno metro (Fresno, CA: Fresno and Madera counties) into community areas of roughly
8,000-35,000 residents. Many carry mechanical names: compass suffixes in brackets, some garbled lists of several compass
points ("McLane (West, Northeast, Northwest)", "Bullard (West, East)"), compass prefixes, colon qualifiers and Fresno
planning-area labels (Bullard, Hoover, McLane, Roosevelt, Woodward Park, Fresno High-Roeding, West, Edison, Southwest). In
Fresno use its recognised neighbourhoods and areas (e.g. Downtown, Chinatown, Lowell, Jefferson, Tower District, Fresno
High, Roeding Park, Fig Garden, Old Fig Garden, Van Ness Extension, Sunnyside, Fancher Creek, Tarpey Village, Mayfair,
McLane, Hoover, Fresno State, Bullard, Herndon, Highway City, Pinedale, Woodward Park, Copper River, Riverview, Edison,
Kearney Park, West Fresno, El Dorado Park, Calwa, Malaga). Elsewhere use cities, towns and communities (e.g. Clovis, Old Town
Clovis, Loma Vista, Harlan Ranch, Sanger, Reedley, Orange Cove, Parlier, Fowler, Selma, Kingsburg, Del Rey, Caruthers,
Riverdale, Laton, Easton, Kerman, Biola, San Joaquin, Tranquillity, Mendota, Firebaugh, Huron, Coalinga, Friant, Prather,
Auberry, Tollhouse, Shaver Lake, Madera, Madera Ranchos, Bonadelle Ranchos, Chowchilla, Fairmead, Berenda, Oakhurst,
Coarsegold, Yosemite Lakes, North Fork, Bass Lake, Raymond, O'Neals).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Fresno Yosemite International Airport",
   "Lemoore Naval Air Station", "Kings Canyon").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.


Fresno notes: the Fresno planning-area labels (Bullard, Hoover, McLane, Roosevelt, Woodward Park, Fresno High-Roeding) are
broad districts, not neighbourhood names; where an area is one of several parts of a planning area, use a recognised
neighbourhood, park, school, college or street in its place or in parentheses. Garbled multi-compass names must go.
Areas split into several parts (Clovis, Madera, Sanger) take a landmark or road in parentheses rather than a compass point.
Special land-use areas keep a plain place name.
