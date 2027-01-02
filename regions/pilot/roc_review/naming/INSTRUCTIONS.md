# Rochester community-area naming pass (2027-01-02)

The Metro Economic Atlas divides the Rochester metro (Rochester, NY: Monroe, Ontario, Wayne, Livingston and Orleans
counties) into community areas of roughly 6,000-30,000 residents. Some carry mechanical names: compass suffixes in
brackets ("Brighton (East)", "Maplewood & Charlotte (Northeast)", "14621 (Central)", "Greece (Central)"), compass prefixes
("Northwest Greece", "Southwest Webster", "Central Penfield", "North Perinton", "South Irondequoit"), and repeated or
overlapping places ("Avon" in two areas, "Geneva" in two, "West Henrietta & Northeast Henrietta" beside "Northeast
Henrietta", "North Gates & Gates"). In the city of Rochester use its recognised neighbourhoods and sectors (e.g. Charlotte,
Maplewood, Edgerton, Lyell-Otis, Dutchtown, Lake Avenue, Downtown, Corn Hill, Cascade, 19th Ward, Plymouth-Exchange, South
Wedge, Park Avenue, Neighborhood of the Arts, Swillburg, Upper Monroe, Beechwood, Browncroft, Culver-Winton, North Winton
Village, Marketview Heights, Northland-Lyceum, Homestead Heights, Thomson, El Camino, Upper Falls, Hudson, Sector 10,
Genesee-Jefferson, Mount Hope, Highland Park). Elsewhere use towns, villages, hamlets and CDPs (e.g. Greece's Paddy Hill,
North Greece, Barnard, Stone Road, Ridge Road, Dewey, Latta Road, Braddock Bay; Irondequoit's Sea Breeze, Titus, Point
Pleasant; Webster village, West Webster, Union Hill; Penfield, Fairport, Bushnell's Basin, Egypt, East Rochester, Pittsford
village, Mendon, Henrietta, West Henrietta, Riverton, Rush, Brighton's Twelve Corners, Meridian Centre, Elmwood; Gates,
Chili, North Chili, Churchville, Spencerport, Hilton, Brockport, Avon, Caledonia, Lima, Geneseo, Canandaigua, Geneva,
Victor, Farmington).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Greater Rochester International Airport",
   "Durand Eastman Park").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.







Rochester notes: towns split into several areas (Greece, Brighton, Irondequoit, Penfield, Webster, Perinton, Henrietta)
take a recognised hamlet, village, CDP, corridor or landmark as the name (Twelve Corners, Sea Breeze, Fairport, Egypt, West
Webster, Paddy Hill) rather than a compass point; each place name at most once. In the city, a split neighbourhood takes a
neighbouring recognised name rather than a compass point; ZIP-code names ("14621") only as a last resort. Special land-use
areas keep a plain place name.
