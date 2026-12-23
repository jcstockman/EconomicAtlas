# Riverside community-area naming pass (2026-12-23)

The Metro Economic Atlas divides the Riverside metro (Riverside-San Bernardino-Ontario, CA: Riverside and San
Bernardino counties) into community areas of roughly 8,000-35,000 residents. Many carry mechanical names: compass
suffixes in brackets ("Desert Hot Springs (West)", "Central Eastvale (Northwest)"), compass prefixes ("Far Northwest
Palm Springs", "Southeast Riverside") or colon qualifiers ("Southeast Riverside: West March"). Use the recognised
neighbourhoods, villages, master-planned communities and unincorporated communities inside cities (e.g. Riverside's
Wood Streets, Magnolia Center, Arlington, La Sierra, Orangecrest, Mission Grove, Canyon Crest; Rancho Cucamonga's Alta
Loma and Etiwanda; Palm Springs' Movie Colony, Racquet Club, Deepwell, Indian Canyons; Victorville's Spring Valley Lake;
Fontana's Sierra Lakes; Temecula's Redhawk, Wolf Creek, Paloma del Sol; Menifee's Sun City; Ontario's Ontario Ranch;
Moreno Valley's Sunnymead and Moreno Valley Ranch; Eastvale's The Ranch). Do not use an indigenous nation's land name
for an area that is not that nation's land.
The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"places" gives the city or CDP shares; "official" names an official neighbourhood set the area follows, when any
(e.g. Riverside neighbourhoods); "touching" lists the current names of areas that touch
it. Use the point and bbox to place each area on the street grid. You may use web search to check neighbourhood
boundaries (city neighbourhood and village maps, CDP and master-planned community names, local usage);
do not fill in forms or log in anywhere. `all_names.txt` lists every community area name in the metro.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good: a real place
   or neighbourhood name, even one that starts with a compass word ("North Palm Springs", "East Highland", "South Fontana").
2. Prefer one recognised neighbourhood, village, tract or planned-community name (e.g. "Alta Loma", "Etiwanda", "Wood Streets",
   "Magnolia Center", "Orangecrest", "Movie Colony", "Spring Valley Lake", "Sierra Lakes", "Redhawk", "Sunnymead", "Ontario Ranch"). Two names joined
   with " & " are fine when the area spans both. Never more than two names.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, boulevard, college or station in parentheses instead of a compass point, e.g.
   "Victorville (Victor Valley College)", "Fontana (Kaiser)", "Hemet (Diamond Valley)". Use a
   compass word only as a last resort, and then a single one ("Hesperia (East)").
4. No two areas in the whole Riverside metro may share a name (check `all_names.txt` for names outside your brief);
   within your brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation ; "St." for Saint.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as
   "Chinatown" or "Little Saigon" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases, ports; kind "special") keep a plain place name ("Ontario International Airport",
   "March Air Reserve Base", "Joshua Tree National Park", "Fort Irwin").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
