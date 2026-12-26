# Baltimore community-area naming pass (2026-12-26)

The Metro Economic Atlas divides the Baltimore metro (Baltimore-Columbia-Towson, MD: Baltimore City and Baltimore,
Anne Arundel, Howard, Carroll, Harford and Queen Anne's counties) into community areas of roughly 8,000-35,000
residents. Many carry mechanical names: compass suffixes in brackets ("Downtown & Seton Hill (Southeast)", "Allendale,
Irvington & S. Hilton (Northeast)", "Hamlet Farms (North)", "Shady Side & Deale (West)"), compass prefixes ("Northwest
Catonsville", "East Dundalk", "Far Southeast Dundalk") or colon qualifiers. Baltimore City's areas follow its Community
Statistical Areas; use the recognised neighbourhoods inside them (e.g. Mount Vernon, Bolton Hill, Seton Hill, Federal
Hill, Locust Point, Otterbein, Inner Harbor, Harbor East, Little Italy, Jonestown, Butchers Hill, Upper Fells Point,
Brewers Hill, Canton, Highlandtown, Greektown, Pigtown, Union Square, Hollins Market, Poppleton, Mondawmin, Edmondson
Village, Ten Hills, Irvington, Morrell Park, Westport, Mount Winans, Lakeland, Curtis Bay, Hamilton, Lauraville, Arcadia,
Waverly, Ednor Gardens, Roland Park, Mount Washington, Cross Keys). Elsewhere use recognised neighbourhoods, CDPs and
planned communities (e.g. Columbia's villages Wilde Lake, Harper's Choice, Long Reach, Owen Brown, Oakland Mills, Kings
Contrivance, Hickory Ridge, River Hill, Town Center; Ellicott City's Dunloggin and St. Johns Lane; Catonsville, Arbutus,
Halethorpe, Rosedale, Overlea, Kingsville, Joppatowne, Fallston, Jarrettsville, Churchville, Forest Hill, Eldersburg,
Hampstead, Manchester, Taneytown, Sykesville, Glen Burnie's Marley and Point Pleasant, Lake Shore, Gambrills, Davidsonville,
Cape St. Claire, Broadneck, Stevensville, Kent Island).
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
   area spans both. Never more than two names. A hyphenated official name ("Edmondson-Westside", "Coldstream Homestead Montebello") counts as one name.
3. When a city or neighbourhood is split into several areas and no distinct recognised names exist for the parts,
   qualify it with a landmark, park, avenue, college or station in parentheses instead of a compass point. Use a
   compass word only as a last resort, and then a single one.
4. No two areas in the whole metro may share a name (check `all_names.txt` for names outside your brief); within your
   brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation.
6. Never name an area by ethnicity, race, religion or politics (an established neighbourhood name such as "Little
   Saigon" is acceptable only as the established name it is; do not introduce new ones).
7. Special land-use areas (parks, airports, bases; kind "special") keep a plain place name ("BWI Airport",
   "Aberdeen Proving Ground").
8. `confidence`: high, medium or low. `check`: yes when a local should confirm it. `reason`: under 15 words.

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
