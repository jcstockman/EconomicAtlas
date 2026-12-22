# Phoenix community-area naming pass (2026-12-22)

The Metro Economic Atlas divides the Phoenix metro (Phoenix-Mesa-Chandler, AZ: Maricopa and Pinal counties) into
community areas of roughly 8,000-35,000 residents. Many carry mechanical names: compass suffixes in brackets
("Ahwatukee Foothills (Northeast)", "Deer Valley (South)"), compass prefixes ("Northeast Glendale", "Far North
Glendale") or colon qualifiers ("North Glendale: Sunset Vista (Southeast)", "South Mountain: Cimarron"). The City of
Phoenix's urban villages (Ahwatukee Foothills, Alhambra, Camelback East, Central City, Deer Valley, Desert View,
Encanto, Estrella, Laveen, Maryvale, North Gateway, North Mountain, Paradise Valley, Rio Vista, South Mountain) are
too large to name areas alone: use the neighbourhoods, historic districts and master-planned communities inside them
(e.g. Arcadia, Willo, Coronado, Garfield, Sunnyslope, Moon Valley, Desert Ridge, Tramonto). Elsewhere use recognised
neighbourhoods, cities, CDPs and master-planned communities (the Valley's are well known: Verrado, Eastmark, Power
Ranch, Anthem, Sun City Grand, Ocotillo, Arrowhead Ranch). The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"places" gives the city or CDP shares; "official" names an official neighbourhood set the area follows, when any
(e.g. City of Phoenix urban villages); "touching" lists the current names of areas that touch
it. Use the point and bbox to place each area on the street grid. You may use web search to check neighbourhood
boundaries (City of Phoenix village and neighbourhood maps, city and county boundaries, CDP, master-planned community and subdivision names, local usage);
do not fill in forms or log in anywhere. `all_names.txt` lists every community area name in the metro.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good: a real place
   or neighbourhood name, even one that starts with a compass word ("Sun City West", "North Gateway", "West Valley").
2. Prefer one recognised neighbourhood, village, tract or planned-community name (e.g. "Arcadia", "Sunnyslope", "Coronado", "Moon Valley",
   "Desert Ridge", "Ocotillo", "Eastmark", "Verrado", "Arrowhead Ranch", "Las Sendas", "McCormick Ranch", "Dobson Ranch"). Two names joined
   with " & " are fine when the area spans both. Never more than two names.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, boulevard, college or station in parentheses instead of a compass point, e.g.
   "Glendale (Westgate)", "Mesa (Superstition Springs)", "Tempe (ASU)". Use a compass word only
   as a last resort, and then a single one ("Mesa (East)").
4. No two areas in the whole Phoenix metro may share a name (check `all_names.txt` for names outside your brief);
   within your brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation ; "St." for Saint.
6. Never name an area by ethnicity, race, religion or politics (a tribal nation's own name for its land, such as "Gila River Indian Community" or "Salt River Pima-Maricopa", is a place name and acceptable) (an established neighbourhood name such as
   "Chinatown" or "Little Saigon" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases, ports; kind "special") keep a plain place name ("Phoenix Sky Harbor Airport",
   "Luke Air Force Base", "South Mountain Park", "Gila River Indian Community").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
