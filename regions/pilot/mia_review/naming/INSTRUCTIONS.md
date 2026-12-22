# Miami community-area naming pass (2026-12-22)

The Metro Economic Atlas divides the Miami metro (Miami-Fort Lauderdale-West Palm Beach, FL: Miami-Dade, Broward and
Palm Beach counties) into community areas of roughly 8,000-35,000 residents. Many carry mechanical names: compass
suffixes in brackets ("Little Haiti (North)", "Flagami (West)", "Far South Palm Beach (Northeast)"), compass prefixes
("Northwest Hialeah", "Far West Palm Beach") or colon qualifiers ("North Fort Lauderdale: Coral Hills (North)"). The
City of Miami's neighbourhoods are used where an area follows them; elsewhere use recognised neighbourhoods, cities,
CDPs, planned communities and subdivisions (many of south Florida's are well known: Kings Point, Century Village,
Boca West, Country Walk). The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"places" gives the city or CDP shares; "official" names an official neighbourhood set the area follows, when any
(e.g. City of Miami neighbourhoods); "touching" lists the current names of areas that touch
it. Use the point and bbox to place each area on the street grid. You may use web search to check neighbourhood
boundaries (City of Miami neighbourhood maps, city and county boundaries, CDP, planned-community and subdivision names, local usage);
do not fill in forms or log in anywhere. `all_names.txt` lists every community area name in the metro.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good: a real place
   or neighbourhood name, even one that starts with a compass word ("North Miami", "West Park", "South Miami Heights").
2. Prefer one recognised neighbourhood, village, tract or planned-community name (e.g. "Wynwood", "Allapattah", "Coconut Grove", "The Roads",
   "Shenandoah", "Westchester", "Kendall Lakes", "Ives Estates", "Victoria Park", "Imperial Point", "Boca West", "Lake Clarke Shores"). Two names joined
   with " & " are fine when the area spans both. Never more than two names.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, boulevard, college or station in parentheses instead of a compass point, e.g.
   "Hialeah (Westland Mall)", "Pembroke Pines (C.B. Smith Park)", "Boca Raton (FAU)". Use a compass word only
   as a last resort, and then a single one ("Hialeah (East)").
4. No two areas in the whole Miami metro may share a name (check `all_names.txt` for names outside your brief);
   within your brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation ; "St." for Saint.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as
   "Chinatown" or "Little Saigon" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases, ports; kind "special") keep a plain place name ("Miami International Airport",
   "PortMiami", "Everglades", "Loxahatchee National Wildlife Refuge").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
