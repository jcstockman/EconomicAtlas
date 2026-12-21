# Los Angeles community-area naming pass (2026-12-20)

The Metro Economic Atlas divides the Los Angeles metro (Los Angeles and Orange counties) into community areas of
roughly 8,000-35,000 residents. Many carry mechanical names: compass suffixes in brackets ("Long Beach (North)",
"Downey (Northeast, Southwest)"), compass prefixes ("Far West Santa Ana", "Northeast Mission Viejo") or colon
qualifiers ("Boyle Heights (North): Boston Heights"). The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"places" gives the city or CDP shares; "official" names an official neighbourhood set the area follows, when any
(e.g. LA Times Mapping L.A. neighbourhoods, city planning areas); "touching" lists the current names of areas that touch
it. Use the point and bbox to place each area on the street grid. You may use web search to check neighbourhood
boundaries (city neighbourhood maps, LA Times Mapping L.A., neighbourhood council and village names, local usage);
do not fill in forms or log in anywhere. `all_names.txt` lists every community area name in the metro.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good: a real place
   or neighbourhood name, even one that starts with a compass word ("West Hollywood", "South El Monte", "North Tustin",
   "East Rancho Dominguez", "West Puente Valley").
2. Prefer one recognised neighbourhood, village, tract or planned-community name (e.g. "Bixby Knolls", "Belmont Shore",
   "Wrigley", "Huntington Harbour", "Northwood", "Woodbridge", "Floral Park", "Ladera Ranch", "Talega"). Two names joined
   with " & " are fine when the area spans both. Never more than two names.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, boulevard, college or station in parentheses instead of a compass point, e.g.
   "Pomona (Cal Poly)", "Downey (Firestone Boulevard)", "Torrance (Del Amo)". Use a compass word only as a last resort,
   and then a single one ("Lancaster (East)").
4. No two areas in the whole Los Angeles metro may share a name (check `all_names.txt` for names outside your brief);
   within your brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation (Cañada, Peñasquitos); "St." for Saint.
6. Never name an area by ethnicity, race, religion or politics ("Koreatown", "Little Tokyo", "Little Saigon",
   "Thai Town", "Historic Filipinotown" are acceptable only as the established official neighbourhood names they are;
   do not introduce new ones).
7. Special land-use areas (parks, airports, bases, ports; kind "special") keep a plain place name ("Griffith Park",
   "LAX", "Port of Long Beach", "Edwards Air Force Base").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
