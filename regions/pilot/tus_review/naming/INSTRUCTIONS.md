# Tucson community-area naming pass (2027-01-02)

The Metro Economic Atlas divides the Tucson metro (Pima County, AZ) into community areas of roughly 8,000-35,000
residents. Many carry mechanical names: compass suffixes in brackets, sometimes stacked ("Southeast Tucson (Northwest,
West)", "Northeast Tucson (West)", "East Tucson (Southwest)", "South Marana (Southeast)", "Northwest Catalina Foothills
(East)"), compass prefixes ("North Sahuarita", "Northwest Oro Valley", "Far East Tucson (North)"), colon qualifiers ("North
Tucson: Kleindale", "East Tucson: Craycroft", "Northwest Casas Adobes: Tortolita (North)"), and repeated places ("Vail" in
four areas, "Corona de Tucson & Vail" in three). In Tucson use its recognised neighbourhoods, wards and areas (e.g.
Downtown, El Presidio, Barrio Viejo, Armory Park, Dunbar Spring, Menlo Park, Barrio Hollywood, Sam Hughes, University,
West University, Jefferson Park, Feldman's, Amphi, Keeling, Mountain View, Richland Heights, Grant-Stone, Limberlost,
Northwest Tucson, Miracle Manor, El Rio, Ocotillo, Midtown, Palo Verde, Miramonte, Broadmoor, Colonia Solana, El
Encanto, Sunshine Mile, Reid Park, Julia Keen, Pueblo Gardens, Bravo Park, Midvale Park, Drexel-Alvernon, Sunnyside,
Elvira, Littletown, Pascua Yaqui, South Park, Santa Rita Park, Pio Decimo, Rincon Heights, Wilmot, Kingston Knolls,
Harold Bell Wright, Bear Canyon, Sabino Canyon, Tanque Verde, Rita Ranch, Civano, Houghton, Pantano, Poinciana). Elsewhere
use towns, CDPs and communities (Marana's Continental Ranch, Dove Mountain, Gladden Farms, Tortolita, Cortaro; Oro
Valley's Rancho Vistoso, La Cholla Airpark, Catalina; Casas Adobes, Flowing Wells, Catalina Foothills, Tucson Estates,
Drexel Heights, Valencia West, Three Points, Picture Rocks, Avra Valley, Sahuarita, Rancho Sahuarita, Quail Creek, Green
Valley, Summit, Corona de Tucson, Vail, Rincon Valley, Sells, Ajo, Arivaca).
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
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("Tucson International Airport",
   "Davis-Monthan Air Force Base", "Arizona State Prison & USP Tucson").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.






Tucson notes: parts of the city and of the towns and CDPs split into several areas take a recognised neighbourhood,
ward, planned community or landmark as the name (Sam Hughes, Midvale Park, Rita Ranch, Rancho Vistoso, Continental
Ranch, Dove Mountain, Quail Creek) rather than a compass point; no colon qualifiers and no stacked compass words. Each
area takes its own name: "Vail" and "Corona de Tucson" each at most once. Special land-use areas keep a plain place name.
