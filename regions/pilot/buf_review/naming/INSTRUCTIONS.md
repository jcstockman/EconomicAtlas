# Buffalo community-area naming pass (2027-01-02)

The Metro Economic Atlas divides the Buffalo metro (Buffalo-Cheektowaga, NY: Erie and Niagara counties) into community
areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass suffixes in brackets ("Kensington-Bailey
(East)", "Southeast Amherst (Northwest)", "West Seneca (West)", "Broadway Fillmore (Northeast)", "West Niagara Falls
(Southeast)"), compass prefixes ("North Amherst", "Northeast Hamburg", "West Tonawanda Town"), colon qualifiers
("Northwest Cheektowaga: Walden"), and repeated places ("Harris Hill" in two areas, "Porter" in two, "Lake Erie Beach" in
two). In Buffalo use its recognised neighbourhoods (e.g. Downtown, Allentown, Elmwood Village, Parkside, North Park,
Central Park, Hertel, Riverside, Black Rock, Grant-Amherst, West Side, Lower West Side, Columbus, Prospect Hill, Fruit
Belt, Masten Park, Hamlin Park, Cold Spring, Delavan-Grider, Kensington-Bailey, Kenfield, Fillmore-Leroy, University
Heights, Schiller Park, Genesee-Moselle, MLK Park, Broadway-Fillmore, Polonia, Lovejoy, Kaisertown, Seneca-Cazenovia,
South Buffalo, Old First Ward, Valley, Hydraulics, Larkinville, South Park, Cazenovia Park, Lackawanna). Elsewhere use
towns, villages, hamlets and CDPs (e.g. Amherst's Snyder, Eggertsville, Williamsville, Getzville, East Amherst, Harris
Hill; Tonawanda's Kenmore, Sheridan Parkside, Brighton, Green Acres; Cheektowaga's Cleveland Hill, Pine Hill, Airport,
Walden, Sloan, Bellevue, Forks; Depew, Lancaster, Bowmansville, Clarence, Clarence Center, Akron, Newstead, Alden, West
Seneca, Gardenville, Orchard Park, Hamburg, Lake View, Blasdell, Woodlawn, Athol Springs, Boston, Eden, Angola, Derby,
Evans, North Collins, Springville, East Aurora, Elma, Marilla, Grand Island, Niagara Falls's LaSalle, DeVeaux, Hyde Park,
Highland Avenue, Town of Niagara, Lewiston, Youngstown, Porter, Ransomville, Wilson, Cambria, Sanborn, Lockport, Newfane,
Olcott, Barker, Middleport, Gasport, Pendleton, Wheatfield, North Tonawanda).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Buffalo Niagara International Airport",
   "Wende Correctional Facility"; the two parts of the Tonawanda Seneca Reservation may keep their county in brackets).
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.





Buffalo notes: towns and cities split into several parts (Amherst, Cheektowaga, Tonawanda town, West Seneca, Hamburg,
Niagara Falls) take a recognised hamlet, village, CDP or neighbourhood as the name (Snyder, Williamsville, Getzville,
Sloan, Kenmore, Sheridan Parkside, Gardenville, Lake View, LaSalle) rather than a compass point; no colon qualifiers.
Buffalo's split neighbourhoods take a neighbouring recognised name or a landmark rather than a compass point. Special
land-use areas keep a plain place name.
