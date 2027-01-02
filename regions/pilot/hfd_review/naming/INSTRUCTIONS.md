# Hartford community-area naming pass (2027-01-02)

The Metro Economic Atlas divides the Hartford metro (Hartford-West Hartford-East Hartford, CT: the Capitol and Lower
Connecticut River Valley planning regions, which Connecticut uses in place of counties) into community areas of roughly
8,000-35,000 residents. Some carry mechanical names: compass suffixes in brackets ("Northwest New Britain (Northeast)",
"East Hartford (West)", "Central Middletown (Southeast)", "Simsbury (East)"), compass prefixes ("North Enfield", "Central
Southington", "West Avon"), colon qualifiers ("Manchester: Buckland"), and overlapping or misplaced names ("Bloomfield &
Blue Hills" beside Hartford's "Blue Hills"; "Granby & West Simsbury"; "East Granby & Salmon Brook", Salmon Brook being a
part of Granby). In Hartford use its official neighbourhoods (Asylum Hill, Barry Square, Behind the Rocks, Blue Hills,
Clay-Arsenal, Downtown, Frog Hollow, North East, North Meadows, Northeast, Parkville, Sheldon-Charter Oak, South End, South
Green, South Meadows, Southwest, Upper Albany, West End). Elsewhere use towns, villages, CDPs and well-known sections (e.g.
West Hartford Center, Elmwood, Bishops Corner, Newington, Wethersfield, Rocky Hill, New Britain's Belvedere, Stanley
Quarter, Little Poland, Kensington, Berlin, East Berlin, Plainville, Southington, Plantsville, Milldale, Marion, East
Hartford's Hockanum, Burnside, Silver Lane, Manchester's Buckland, Manchester Green, Highland Park, Glastonbury Center, South
Glastonbury, Buckingham, Avon, West Avon, Farmington, Unionville, Simsbury, Tariffville, Weatogue, West Simsbury, Granby,
North Granby, East Granby, Canton, Collinsville, Enfield, Thompsonville, Hazardville, Windsor Locks, Suffield, West
Suffield, East Windsor, Broad Brook, Middletown's Westfield, Highland, South Farms, Wesleyan, Cromwell, Portland, East
Hampton, Haddam, East Haddam, Moodus).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Bradley International Airport",
   "Hartford North Meadows").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.




Hartford notes: towns split into several parts (West Hartford, New Britain, Southington, East Hartford, Manchester,
Glastonbury, Middletown) take a recognised section, village or landmark as the name or in parentheses ("West Hartford
(Elmwood)", "Plantsville & Marion", "New Britain (Belvedere)") rather than a compass point; no colon qualifiers. Where an
area is a whole town, the town's plain name is best. Special land-use areas keep a plain place name.
