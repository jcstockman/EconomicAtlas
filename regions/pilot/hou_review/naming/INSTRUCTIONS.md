# Houston community-area naming pass (2026-12-21)

The Metro Economic Atlas divides the Houston metro (Harris, Fort Bend, Montgomery, Brazoria, Galveston and the outer counties) into community areas of
roughly 8,000-35,000 residents. Many carry mechanical names: compass suffixes in brackets ("Southwest Galveston (West)",
"Cove (Southeast)", "Woods of Wimbledon (East)"), compass prefixes ("Far Northeast Harris (Northeast)", "Southeast
Spring (West)") or colon qualifiers ("Greater Greenspoint: Glen Forest"). Houston's official super neighbourhoods are
used where an area follows one; elsewhere use recognised subdivisions, master-planned communities and city names.
The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"places" gives the city or CDP shares; "official" names an official neighbourhood set the area follows, when any
(e.g. Houston super neighbourhoods); "touching" lists the current names of areas that touch
it. Use the point and bbox to place each area on the street grid. You may use web search to check neighbourhood
boundaries (City of Houston super neighbourhood maps, civic clubs, master-planned communities, city and
subdivision names, local usage);
do not fill in forms or log in anywhere. `all_names.txt` lists every community area name in the metro.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good: a real place
   or neighbourhood name, even one that starts with a compass word ("North Shore", "South Houston", "West University Place").
2. Prefer one recognised neighbourhood, village, tract or planned-community name (e.g. "Montrose", "Meyerland", "Garden Oaks",
   "Timbergrove", "Memorial Villages", "Cinco Ranch", "Bridgeland", "Towne Lake", "Clear Lake", "Pecan Park"). Two names joined
   with " & " are fine when the area spans both. Never more than two names.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, boulevard, college or station in parentheses instead of a compass point, e.g.
   "Pasadena (Strawberry Park)", "Pearland (Shadow Creek)", "Baytown (Lee College)". Use a compass word only as a
   last resort, and then a single one ("Conroe (East)").
4. No two areas in the whole Houston metro may share a name (check `all_names.txt` for names outside your brief);
   within your brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation ; "St." for Saint.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as
   "Freedmen's Town" or "Chinatown" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases, ports; kind "special") keep a plain place name ("Bush Intercontinental Airport",
   "Hobby Airport", "Port of Houston", "Johnson Space Center").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
