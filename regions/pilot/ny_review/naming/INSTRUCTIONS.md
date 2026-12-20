# New York community-area naming pass (2026-12-20)

The Metro Economic Atlas divides the New York metro into community areas of roughly 8,000-35,000 residents. In New York
City most are parts of the city's Neighborhood Tabulation Areas (NTAs) and carry mechanical names with compass suffixes,
e.g. "Mount Eden-Claremont (West, Southwest)", "Gravesend (East)-Homecrest (South, Northeast)", "Sunset Park (Central,
Northeast, West)". The owner wants names that residents would recognise.

Your brief (`brief_<group>.txt`) has one line per community area:
`id | current name | borough or county | sub-district | pop | kind | point lat,lon | bbox | places | official | touching`.
"official" names the NTA the area belongs to; "touching" lists the current names of areas that touch it (some across
water). Use the point and bbox to place each area on the street grid. You may use web search to check neighbourhood
boundaries (NYC DCP neighbourhood maps, community board pages, local usage); do not fill in forms or log in anywhere.

Write `names_<group>.csv` (UTF-8, header exactly):
`id,current,proposed,confidence,check,reason`

Rules
1. Every id in your brief gets exactly one row. `proposed` may equal `current` when it is already good (a plain,
   recognised neighbourhood name such as "Brooklyn Heights").
2. Prefer one recognised neighbourhood or micro-neighbourhood name (e.g. "Windsor Terrace", "Fort Hamilton",
   "Greenwood Heights", "Melrose", "Pomonok"). Two names joined with " & " are fine when the area spans both
   ("Cobble Hill & Boerum Hill"). Never more than two names.
3. When an NTA is split into several areas and no distinct recognised names exist for the parts, qualify the
   neighbourhood with a landmark, park, avenue or station in parentheses instead of a compass point, e.g.
   "Bay Ridge (Shore Road)", "Sunset Park (Industry City)", "Flatbush (Church Avenue)". Use a compass word only as a
   last resort, and then a single one ("Ridgewood (North)").
4. No two areas in the whole New York metro may share a name; within your brief make every proposed name unique.
5. At most 40 characters. Use the usual local spelling and capitalisation; "St." for Saint as the Census does.
6. Never name an area by ethnicity, race, religion or politics (no "Little ...", "Chinatown" is acceptable only as the
   established neighbourhood name it is; no "Hasidic", "Orthodox" etc.).
7. Special land-use areas (parks, airports, cemeteries; kind "special") keep a plain place name (e.g. "Flushing Meadows
   Corona Park", "JFK Airport").
8. `confidence`: high (you are sure the name fits the area), medium, low. `check`: yes when a local should confirm it.
   `reason`: under 15 words, e.g. "south of Prospect Park, east of Ocean Pkwy: Kensington".

Reply with only: rows written, how many changed, how many flagged check=yes, and up to five notable findings.
