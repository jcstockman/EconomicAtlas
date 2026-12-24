# Detroit community-area naming pass (2026-12-24)

The Metro Economic Atlas divides the Detroit metro (Detroit-Warren-Dearborn, MI: Wayne, Oakland, Macomb, Livingston, St.
Clair and Lapeer counties) into community areas of roughly 8,000-35,000 residents. Some carry mechanical names: compass
suffixes in brackets ("South Westland (Northwest)", "North Taylor Industrial Area (East)") or compass prefixes
("Northwest Dearborn Heights", "Central St. Clair Shores"). Detroit's areas already follow the city's neighbourhood
clusters. Elsewhere use recognised subdivisions, sections, historic districts and named areas (e.g. Dearborn's Fordson,
East Dearborn and Springwells Park; Westland's Norwayne; Dearborn Heights' Annapolis Park; Taylor's Heritage Park;
St. Clair Shores' Nautical Mile and Lakeshore Village; Royal Oak's Northwood; Troy's Somerset; Pontiac's Seminole
Hills; Canton's Cherry Hill). Michigan townships are real places: a whole township keeps its plain name ("Independence
Township"); a township split in two may use its village or a landmark ("Clarkston", "Lake Orion").
The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"places" gives the city or CDP shares; "official" names an official neighbourhood set the area follows, when any
(e.g. Detroit neighbourhood clusters); "touching" lists the current names of areas that touch
it. Use the point and bbox to place each area on the street grid. You may use web search to check neighbourhood
boundaries (city neighbourhood and village maps, CDP and master-planned community names, local usage);
do not fill in forms or log in anywhere. `all_names.txt` lists every community area name in the metro.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good: a real place
   or neighbourhood name, even one that starts with a compass word ("East Dearborn", "West Bloomfield", "South Lyon").
2. Prefer one recognised neighbourhood, village, tract or planned-community name (e.g. "Fordson", "Norwayne", "Annapolis Park",
   "Heritage Park", "Nautical Mile", "Lakeshore Village", "Northwood", "Seminole Hills", "Cherry Hill", "Clarkston"). Two names joined
   with " & " are fine when the area spans both. Never more than two names.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, boulevard, college or station in parentheses instead of a compass point, e.g.
   "Westland (Westland Mall)", "Taylor (Southland)", "Warren (GM Tech Center)". Use a compass word only
   as a last resort, and then a single one ("Taylor (North)").
4. No two areas in the whole Detroit metro may share a name (check `all_names.txt` for names outside your brief);
   within your brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation ; "St." for Saint.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as
   "Chinatown" or "Little Saigon" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases, ports; kind "special") keep a plain place name ("Detroit Metropolitan Airport",
   "Belle Isle Park", "Selfridge Air National Guard Base", "Detroit Assembly Complex").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
